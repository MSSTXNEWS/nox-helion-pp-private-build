"""Run with python -m unittest test_adaptive_council. All fixtures use generated data."""
import asyncio
import hashlib
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import adaptive_council as ac


def report(claims=None, conflicts=None, hypotheses=None, questions=None):
    return {"schema":"nox.council.review/v1", "claims":claims or [], "conflicts":conflicts or [],
            "hypotheses":hypotheses or [], "questions":questions or []}


def claim(id_, text, evidence):
    return {"id":id_, "text":text, "evidence_ids":[evidence]}


class CouncilTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.seen=[]
        self.tasks=set()
        self.fixture=None
        self.server=await asyncio.start_server(self.http, "127.0.0.1", 0)
        self.port=self.server.sockets[0].getsockname()[1]
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.manifest=Path(self.temp.name)/"host.json"
        now=int(time.time())
        self.config={"schema":"nox.council.host/v1","project":"NOX","verifier_port":self.port,
                     "workers":[{"project":"NOX","id":n,"verified":True,"verified_at":now-5,
                                 "expires_at":now+600,"port":self.port} for n in ("w1","w2","w3","w4","w5")]}
        self.config["workers"].extend([
            {**self.config["workers"][0],"verified":False,"id":"unattested"},
            {**self.config["workers"][0],"verified_at":now-100,"expires_at":now-50,"id":"stale"}
        ])
        self.manifest.write_text(json.dumps(self.config))
        self.ctl=patch.dict(os.environ, {"NOX_ADAPTIVE_COUNCIL":"1","NOX_COUNCIL_MANIFEST":str(self.manifest)})
        self.ctl.start()
        self.addCleanup(self.ctl.stop)
        self.host=ac.from_host_env()

    async def asyncTearDown(self):
        self.server.close()
        await self.server.wait_closed()
        for task in list(self.tasks):
            task.cancel()
        if self.tasks:
            await asyncio.gather(*self.tasks,return_exceptions=True)

    async def http(self, reader, writer):
        self.tasks.add(asyncio.current_task())
        try:
            head=await reader.readuntil(b"\r\n\r\n")
            lines=head.split(b"\r\n")
            path=lines[0].split()[1].decode()
            size=int(next(line for line in lines if line.lower().startswith(b"content-length")).split(b":")[1])
            obj=json.loads(await reader.readexactly(size))
            self.seen.append((path,obj))
            if path=="/v1/council/verify":
                exact=(obj["claim_text"],obj["evidence_id"])
                value={"schema":"nox.council.verdict/v1", "project":"NOX","evidence_id":obj["evidence_id"],
                       "claim_sha256":hashlib.sha256(obj["claim_text"].encode()).hexdigest(),
                       "verified":exact in {("27 EUR","receipt"),("29 EUR","estimate"),("VAT 2 EUR","invoice")}}
            elif path=="/v1/council/review":
                value=await self.fixture(obj)
            else:
                raise AssertionError(path)
            raw=json.dumps(value).encode()
            writer.write(f"HTTP/1.1 200 OK\r\nContent-Length: {len(raw)}\r\n\r\n".encode()+raw)
            await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()
            self.tasks.discard(asyncio.current_task())

    async def execute(self, **opts):
        return await ac.adaptive_run("What is due?",self.host.registered,self.host.infer,self.host.verify,**opts)

    async def test_http_waves_conflicts_new_question_dedupe_and_body(self):
        observed=[]
        async def fixture(req):
            if req["worker_id"]=="w2":
                return {"compose_prompt":"unchecked content"}
            if req["wave"]==1:
                return report([claim("a","27 EUR","receipt"),claim("b","29 EUR","estimate"),
                               claim("made_up","777","receipt")],
                              [{"id":"price","claims":["a","b"]}],
                              [{"id":"h","text":"Estimate includes tax"}],
                              [{"id":"q","text":"How much is VAT?"}])
            return report([claim("new-local-"+str(req["wave"]),"VAT 2 EUR","invoice")],
                          questions=[{"id":"changing","text":"How much is VAT?"}])
        self.fixture=fixture
        result=await self.execute(max_models=3,on_wave=observed.append)
        self.assertEqual((result["reason"],result["author"],result["calls"]),("no_gain","body",9))
        self.assertEqual(result["eligible_workers"],["w1","w2","w3"])
        self.assertEqual([w["gain"] for w in observed],[3,1,0])
        self.assertEqual(len(result["claims"]),3)
        self.assertEqual(result["verification_calls"],4)  # three accepted pairs + one rejected pair
        self.assertEqual(len(result["conflicts"]),1)
        self.assertEqual(set(result["conflicts"][0]["claims"]),{x["id"] for x in result["claims"][:2]})
        self.assertEqual(result["waves"][1]["question"]["text"],"How much is VAT?")
        for _,req in (p for p in self.seen if p[0].endswith("review")):
            self.assertNotIn("messages",req)
            self.assertNotIn("prompt",req)
            if req["wave"]==2:
                self.assertEqual(len(req["context"]["claims"]),2)
        self.assertNotIn("777",json.dumps(result))
        self.assertNotIn("compose_prompt",json.dumps(result))

    async def test_stop_timeout_and_partial_wave_do_not_commit_late_data(self):
        started=asyncio.Event()
        async def slow(req):
            started.set()
            await asyncio.sleep(.3)
            return report([claim("a","27 EUR","receipt")])
        self.fixture=slow
        result=await self.execute(max_seconds=.08)
        self.assertEqual((result["reason"], result["claims"]),("deadline",[]))
        started.clear()
        stop=asyncio.Event()
        run=asyncio.create_task(self.execute(max_seconds=2,stop=stop.is_set))
        await started.wait()
        stop.set()
        result=await asyncio.wait_for(run, .5)
        self.assertEqual((result["reason"],result["claims"]),("stopped",[]))

    async def test_project_and_expiry_budget_and_empty_200(self):
        async def empty(req):
            return {}
        self.fixture=empty
        result=await self.execute()
        self.assertEqual(result["reason"],"no_gain")
        self.assertEqual(len(result["eligible_workers"]),5)
        self.assertEqual(len(result["waves"][0]["errors"]),5)
        self.assertEqual(len(self.seen),5)
        self.assertEqual((await self.execute(project="other"))["reason"],"no_verified_workers")
        self.assertEqual(len(self.seen),5)
        async def valid(req):
            return report([claim("a","27 EUR","receipt")],questions=[{"id":"q","text":"What about VAT?"}])
        self.fixture=valid
        result=await self.execute(max_waves=1,max_models=2)
        self.assertEqual((result["reason"],result["calls"]),("wave_limit",2))
        self.assertEqual(len(result["claims"]),1)
        self.manifest.chmod(0o666)
        with self.assertRaises(ValueError):
            ac.from_host_env()
        os.environ["NOX_ADAPTIVE_COUNCIL"]="0"
        self.assertIsNone(ac.from_host_env())

    async def test_verifier_must_bind_exact_claim_and_project(self):
        async def fixture(req):
            return report([claim("a","27 EUR","receipt")])
        self.fixture=fixture
        async def wrong_port_response(port,path,data):
            return {"schema":"nox.council.verdict/v1","verified":True,"claim_sha256":"wrong",
                    "project":"NOX","evidence_id":"receipt"}
        with patch.object(ac,"post_local",wrong_port_response):
            self.assertFalse(await self.host.verify("receipt","27 EUR"))
        self.assertTrue(await self.host.verify("receipt","27 EUR"))
        self.assertFalse(await self.host.verify("receipt","999 EUR"))
        async def verify_nonboolean(e,t):
            return {"verified":True}
        result=await ac.adaptive_run("cost",self.host.registered,self.host.infer,verify_nonboolean,max_models=1)
        self.assertEqual((result["reason"],result["claims"]),("no_gain",[]))


if __name__=="__main__":
    unittest.main()
