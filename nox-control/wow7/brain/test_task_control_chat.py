"""Integration through the real nox_core.py process and the OpenAI-compatible HTTP/SSE endpoint."""
import contextlib
import http.client
import http.server
import threading
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class TaskChatTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        self.token = secrets.token_urlsafe(36)
        task = {"id": "V10E-TEST-01", "task_id": "old-test-01", "test_id": "T-01", "state": "open",
                "title": "Сверить исходную таблицу", "priority": "P0", "depends": [],
                "contract": "Составить таблицу", "acceptance": "Проверить сумму"}
        self.cli("import", {"format": "nox.requirements-change-set/v1", "tasks": [task]})

    def cli(self, action, payload):
        args = [sys.executable, str(HERE / "task_control.py"), "--root", str(self.root), "--project", "NOX",
                "--actor", "test-operator", "--role", "owner", action, "--data", json.dumps(payload)]
        proc = subprocess.run(args, capture_output=True, check=True, timeout=10)
        return json.loads(proc.stdout)["result"]

    @contextlib.contextmanager
    def server(self, role="viewer", enabled=True, overrides=None):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        env = dict(os.environ, NOX_CORE_HOST="127.0.0.1", NOX_CORE_PORT=str(self.port),
                   NOX_STATE=str(self.root / "state"), NOX_RECEIPTS=str(self.root / "receipts"),
                   NOX_TRACE_DIR=str(self.root / "traces"), NOX_TASK_ROOT=str(self.root),
                   NOX_TASK_TOKEN=self.token if enabled else "", NOX_TASK_ACTOR="test-operator",
                   NOX_TASK_ROLE=role, NOX_TASK_PROJECT="NOX", NOX_INTENT="off", NOX_GENOME="off",
                   NOX_BG_DEEP="0", NOX_FAST_URL="http://127.0.0.1:9", NOX_GLM_URL="http://127.0.0.1:9")
        env.update(overrides or {})
        proc = subprocess.Popen([sys.executable, str(HERE / "nox_core.py")], env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    self.fail(proc.stderr.read().decode())
                try:
                    if self.request("/health")[0] == 200:
                        break
                except OSError:
                    time.sleep(.04)
            else:
                self.fail("nox_core.py did not reach /health")
            yield
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
            proc.stderr.close()

    def request(self, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request("GET" if body is None else "POST", path,
                         None if body is None else json.dumps(body, ensure_ascii=False).encode(),
                         {"Content-Type": "application/json", **(headers or {})})
            reply = conn.getresponse()
            raw = reply.read()
            if "text/event-stream" in reply.getheader("Content-Type", ""):
                return reply.status, raw.decode()
            return reply.status, json.loads(raw)
        finally:
            conn.close()

    def chat(self, text, *, auth=True, headers=None, path="/v1/chat/completions", **extra):
        auth_headers = {"Authorization": "Bearer " + self.token} if auth else {}
        return self.request(path, {"messages": [{"role": "user", "content": text}], **extra},
                            {**auth_headers, **(headers or {})})

    @staticmethod
    def content(data):
        return data["choices"][0]["message"]["content"]

    def test_natural_and_slash_stream_through_original_server_and_cli(self):
        with self.server():
            for text, action in (("покажи задачи", "list"), ("Что дальше?", "next"), ("/задачи", "list")):
                status, data = self.chat(text, nox_turn_id="caller-given-id")
                self.assertEqual(status, 200)
                self.assertEqual(data["object"], "chat.completion")
                self.assertEqual(data["nox"]["action"], action)
                self.assertIn("V10E-TEST-01", self.content(data))
                self.assertIn("Сверить исходную таблицу", self.content(data))
                self.assertNotEqual(data["id"], "caller-given-id")
                self.assertEqual(self.request("/v1/core/trace/" + data["id"])[0], 404)
            status, raw = self.chat("/задачи далее", stream=True, path="/chat/completions")
            self.assertEqual(status, 200)
            frames = [s for s in raw.split("\n\n") if s.startswith("data: {")]
            choices = [json.loads(s[6:])["choices"][0] for s in frames]
            self.assertEqual(choices[0]["delta"], {"role": "assistant"})
            self.assertIn("V10E-TEST-01", choices[1]["delta"]["content"])
            self.assertEqual(choices[-1]["finish_reason"], "stop")
            self.assertIn("event: nox_meta\n", raw)
            self.assertTrue(raw.endswith("data: [DONE]\n\n"))
            self.assertEqual(self.request("/v1/core/traces")[1]["traces"], [])
            self.assertEqual(self.cli("status", {})["total"], 1)

    def test_authority_is_bound_to_server_and_role(self):
        with self.server():
            for params in ({"auth": False}, {"headers": {"Authorization": "Bearer wrong"}}):
                code, reply = self.chat("покажи задачи", headers={**params.pop("headers", {}),
                                         "X-Nox-Speaker": "owner"}, user="owner", actor="owner", role="owner",
                                         stream=True, **params)
                self.assertEqual((code, reply["error"]), (401, "unauthorized"))
            code, reply = self.chat('/задачи stop {"request_id":"a"}', role="owner")
            self.assertEqual((code, reply["error"]), (403, "forbidden"))
            self.assertEqual(self.chat('/задачи list {"project":"foreign"}')[0], 403)
            self.assertEqual(self.chat('/задачи list {broken')[0], 400)
            self.assertEqual(self.chat('/задачи show MISSING')[0], 404)
            self.assertEqual(self.chat('/прочитай example.png')[0], 403)
            self.assertEqual(self.chat('/организм статус')[0], 403)
        with self.server(role="owner"):
            self.assertEqual(self.chat('/задачи stop {"request_id":"pause1"}')[0], 200)
            self.assertTrue(self.cli("status", {})["paused"])
        with self.server(enabled=False):
            self.assertEqual(self.chat("что дальше")[0], 503)

    def test_existing_chat_and_stream_bypass_reserved_intents(self):
        with self.server(enabled=False, overrides={"NOX_BRAIN_RAM_FLOOR_BYTES": "0"}):
            text = "Necesito revisar los documentos antes de enviar la solicitud"
            code, data = self.chat(text, auth=False)
            self.assertEqual((code, data["object"]), (200, "chat.completion"))
            self.assertTrue(self.content(data))
            self.assertEqual(self.request("/v1/core/trace/" + data["id"])[0], 200)
            if os.environ.get("NOX_CPU_MODEL_DIR"):
                self.assertEqual(data["nox"]["cpu_route"]["route"], "es")
            code, raw = self.chat("Что дальше происходит в этом рассказе?", auth=False, stream=True)
            self.assertEqual(code, 200)
            self.assertIn("chat.completion.chunk", raw)
            self.assertTrue(raw.endswith("data: [DONE]\n\n"))
            self.assertEqual(self.request("/v1/stop", {"turn_id": "no-such-turn"})[0], 404)

    def test_live_host_health_and_image_boundary(self):
        with self.server(role="owner"):
            status, reply = self.chat("/организм статус")
            self.assertEqual(status, 200)
            metrics = json.loads(self.content(reply))
            self.assertGreater(metrics["disk_free_bytes"], 0)
            self.assertEqual(metrics["heads"]["service"], "nox-core")
            self.assertEqual(metrics["heads"]["organs"], self.request("/health")[1]["organs"])
            self.assertEqual(self.chat("/прочитай ../outside.png")[0], 400)
            self.assertEqual(self.chat("/прочитай phantom.png")[0], 404)

    @unittest.skipUnless(os.environ.get("NOX_CPU_MODEL_DIR"), "operator-installed CPU models required")
    def test_real_ocr_through_chat(self):
        from PIL import Image, ImageDraw, ImageFont
        inbox = self.root / "inputs" / "images"
        inbox.mkdir(parents=True)
        image = Image.new("RGB", (720, 110), "white")
        font = ImageFont.truetype("DejaVuSans.ttf", 42)
        ImageDraw.Draw(image).text((22, 20), "Página 12 de 40", fill="black", font=font)
        image.save(inbox / "page.png")
        with self.server(role="owner"):
            code, reply = self.chat("/прочитай inputs/images/page.png")
            self.assertEqual((code, self.content(reply)), (200, "Página 12 de 40"))
            self.assertEqual(self.request("/v1/core/traces")[1]["traces"], [])


    @contextlib.contextmanager
    def model_server(self, calls, responder=None):
        class Model(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def send(self, mime, payload):
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_GET(self):
                self.send("application/json", b'[{"is_processing":false}]')

            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                calls.append(request)
                if responder:
                    data = responder(self.path, request)
                    self.send("application/json", json.dumps(data).encode())
                    return
                text = "Таблица готова к проверке."
                if request.get("stream"):
                    chunk = json.dumps({"choices": [{"delta": {"content": text}}]})
                    self.send("text/event-stream", ("data: " + chunk + "\n\ndata: [DONE]\n\n").encode())
                else:
                    self.send("application/json", json.dumps({"choices": [{"message": {"content": text}}]}).encode())
        host = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Model)
        worker = threading.Thread(target=host.serve_forever, daemon=True)
        worker.start()
        try:
            yield "http://127.0.0.1:" + str(host.server_port)
        finally:
            host.shutdown()
            host.server_close()
            worker.join()

    def test_resource_admission_changes_real_upstream_and_skips_council(self):
        fast, deep, advisers = [], [], []
        query = "Подумай тщательно, как проверить сумму строк в таблице?"
        with self.model_server(fast) as f, self.model_server(deep) as d, self.model_server(advisers) as c:
            cfg = {"NOX_FAST_URL": f, "NOX_GLM_URL": d, "NOX_ADV_URL": c,
                   "NOX_BRAIN_RAM_FLOOR_BYTES": str(2**62), "NOX_BRAIN_DISK_FLOOR_BYTES": "0"}
            with self.server(overrides=cfg):
                for mode in ("auto", "deep", "max"):
                    before = len(fast)
                    status, reply = self.chat(query, nox_mode=mode)
                    self.assertEqual(status, 200)
                    self.assertEqual(reply["nox"]["cpu_route"]["reason"], "resource_budget")
                    self.assertEqual(reply["nox"]["admission"], {
                        "requested_mode": mode, "mode": "fast", "reason": "ram_below_floor"})
                    trace = self.request("/v1/core/trace/" + reply["id"])[1]
                    self.assertEqual((trace["path_code"], trace["model"]), ("reflex", "fast"))
                    self.assertIn("ram_below_floor", trace["degraded"])
                    self.assertGreater(len(fast), before)
                    self.assertFalse(deep or advisers)
                status, raw = self.chat(query, nox_mode="deep", stream=True)
                self.assertEqual(status, 200)
                self.assertIn('"reason": "ram_below_floor"', raw)
                self.assertTrue(raw.endswith("data: [DONE]\n\n"))
            cfg["NOX_BRAIN_RAM_FLOOR_BYTES"] = "0"
            with self.server(overrides=cfg):
                status, reply = self.chat(query, nox_mode="max")
                self.assertEqual(status, 200)
                self.assertNotIn("admission", reply["nox"])
                self.assertTrue(deep)
                trace = self.request("/v1/core/trace/" + reply["id"])[1]
                self.assertEqual((trace["path_code"], trace["model"]), ("deep", "glm"))

    def test_resubmitted_private_reply_never_reaches_public_model_history(self):
        traffic = []
        with self.model_server(traffic) as url, self.server(overrides={"NOX_FAST_URL":url}):
            messages = [{"role": "user", "content": "Прежняя тема"},
                        {"role": "assistant", "content": "Обычная информация 301"},
                        {"role": "user", "content": "покажи задачи"},
                        {"role": "assistant", "content": "Закрытое название 734"},
                        {"role": "user", "content": "Какая сегодня погода?"}]
            code, data = self.request("/v1/chat/completions", {"messages": messages, "nox_mode": "fast"})
            self.assertEqual(code, 200)
            captured = json.dumps(traffic, ensure_ascii=False)
            self.assertIn("Обычная информация 301", captured)
            self.assertNotIn("Закрытое название 734", captured)
            self.assertNotIn("покажи задачи", captured)


    @unittest.skipUnless((HERE.parent / "act" / "task_runner.py").is_file(), "requires штатный wow7/act")
    def test_original_act_runner_attaches_to_main_and_only_reads_receipt(self):
        native = HERE.parent / "act" / "task_runner.py"
        home = self.root / "act-state"
        card = {"id": "old-test-01", "title": "Локальная проверка чисел", "steps": [
            {"id": "s1", "op": "write_file", "args": {"path": "native.txt", "content":"27"},
             "verify": [{"kind":"file_exists","path":"native.txt"}]}]}
        card_file = self.root / "card.json"
        card_file.write_text(json.dumps(card))
        args = [sys.executable, str(native), "--ws", str(self.root), "--home", str(home),
                "--receipts", str(home / "receipts")]
        subprocess.run([*args, "submit", str(card_file)], capture_output=True, timeout=10, check=True)
        subprocess.run([*args, "run", card["id"]], capture_output=True, timeout=10, check=True)
        def snapshot():
            return {p.relative_to(home): p.read_bytes() for p in home.rglob("*") if p.is_file()}
        baseline = snapshot()
        with self.server(overrides={"NOX_ACT_HOME": str(home)}):
            status, reply = self.chat("/задачи native_status V10E-TEST-01")
            self.assertEqual(status, 200, reply)
            receipt = json.loads(self.content(reply))
            self.assertEqual((receipt["native_id"], receipt["status"], receipt["verified"]),
                             ("old-test-01", "done", True))
            self.assertRegex(receipt["journal_head"], r"^[a-f0-9]{64}$")
            self.assertEqual(self.chat('/задачи run {"id":"old-test-01"}')[0], 400)
            self.assertEqual(snapshot(), baseline)
        missing = self.root / "unprovisioned-act"
        with self.server(overrides={"NOX_ACT_HOME": str(missing)}):
            self.assertEqual(self.chat("/задачи native_status V10E-TEST-01")[0], 409)
            self.assertFalse(missing.exists())


    def test_adaptive_verified_claim_reaches_body_and_live_lanes(self):
        workers, verdicts, body = [], [], []
        def review(path, request):
            self.assertEqual(path, "/v1/council/review")
            self.assertEqual(request["schema"], "nox.council.request/v1")
            return {"schema":"nox.council.review/v1",
                    "claims":[{"id":"claim1","text":"В таблице 27 строк.","evidence_ids":["rowcount"]},
                              {"id":"claim2","text":"В таблице 99 строк.","evidence_ids":["missing"]}],
                    "conflicts":[], "hypotheses":[], "questions":[]}
        def verify(path, request):
            self.assertEqual(path, "/v1/council/verify")
            return {**{k:request[k] for k in ("project","evidence_id","claim_sha256")},
                    "schema":"nox.council.verdict/v1", "verified":request["evidence_id"] == "rowcount"}
        with self.model_server(workers,review) as w, self.model_server(verdicts,verify) as v, self.model_server(body) as b:
            now=int(time.time())
            manifest=self.root/"council.json"
            manifest.write_text(json.dumps({"schema":"nox.council.host/v1","project":"NOX",
                "max_models":2,"max_waves":2,"verifier_port":int(v.rsplit(":",1)[1]),"workers":[{"id":name,"project":"NOX","verified":True,
                "verified_at":now-2,"expires_at":now+100,"port":int(w.rsplit(":",1)[1])}
                for name in ("judge-a","judge-b")]}))
            manifest.chmod(0o600)
            cfg={"NOX_FAST_URL":b,"NOX_GLM_URL":b,"NOX_ADAPTIVE_COUNCIL":"1",
                 "NOX_COUNCIL_MANIFEST":str(manifest),"NOX_BRAIN_RAM_FLOOR_BYTES":"0"}
            with self.server(role="owner", overrides=cfg):
                status, reply = self.chat("Подумай подробно о проверке исходной таблицы", nox_mode="max",
                                          nox_council={"models": 5, "waves": 20})
                self.assertEqual(status,200,reply)
                info = reply["nox"]["council"]
                self.assertEqual(info["author"],"body")
                self.assertEqual(info["calls"],2)
                self.assertEqual(info["requested"], {"models":5,"waves":20})
                self.assertEqual(info["limits"], {"models":2,"waves":2})
                self.assertEqual(info["counts"]["claims"],1)
                self.assertGreaterEqual(len(verdicts),2)
                self.assertEqual({request["worker_id"] for request in workers},{"judge-a","judge-b"})
                synth=next(req for req in body if req.get("stream"))
                latest=synth["messages"][-1]["content"]
                self.assertIn("nox.council.synthesis/v1",latest)
                self.assertIn("В таблице 27 строк.",latest)
                self.assertNotIn("В таблице 99 строк.",latest)
                self.assertEqual(self.content(reply),"Таблица готова к проверке.")
                self.assertEqual(synth["messages"][0]["role"],"system")
                self.assertNotIn("council", synth["messages"][0]["content"])
                status, reply = self.chat("/резонанс")
                live=json.loads(self.content(reply))
                lanes={l["id"]:l for l in live["lanes"]}
                self.assertEqual(len(lanes),10)
                self.assertGreaterEqual(lanes["health"]["active"],1)
                self.assertGreaterEqual(lanes["answer"]["done"],1)
                self.assertGreaterEqual(lanes["council"]["done"],1)
                self.assertGreaterEqual(lanes["verify"]["done"],2)
                status, reply = self.chat("/организм статус")
                self.assertEqual(json.loads(self.content(reply))["loadmap"]["scope"],"current_chat_process")

    def test_council_settings_range_and_turn_replay(self):
        with self.server():
            for bad in ({"models": 6}, {"waves": 21}, {"waves": 0}, {"models": True},
                        {"models": 2}, {"url": "http://remote.example"}):
                status, _ = self.chat("Сравни два числа", nox_council=bad)
                self.assertEqual(status, 400)
            opts = dict(nox_turn_id="budget-test", nox_mode="fast", nox_council={"models":3,"waves":1})
            self.assertEqual(self.chat("Сравни числа", **opts)[0], 200)
            opts["nox_council"] = {"models":3,"waves":2}
            self.assertEqual(self.chat("Сравни числа", **opts)[0], 409)

    def test_disk_inventory_is_live_and_owner_scoped(self):
        with self.server():
            self.assertEqual(self.chat("/диск")[0],403)
            self.assertEqual(self.chat("/резонанс")[0],403)
        with self.server(role="owner"):
            code, reply = self.chat("/диск")
            self.assertEqual(code,200,reply)
            self.assertEqual(json.loads(self.content(reply))["status"],"manifest_missing")
            data = self.root / "notes" / "table.txt"
            data.parent.mkdir()
            data.write_text("private contents")
            config = self.root / "config" / "nox_storage_manifest.json"
            config.parent.mkdir()
            config.write_text(json.dumps({"items":[{"id":"sample","kind":"unique","local_path":"notes/table.txt"}]}))
            code, reply = self.chat("/диск")
            self.assertEqual(code,200,reply)
            inventory=json.loads(self.content(reply))
            self.assertEqual((inventory["status"],inventory["protected"]),("ok",["sample"]))
            self.assertNotIn("private contents",self.content(reply))

    @unittest.skipUnless(os.getenv("NOX_CPU_MODEL_DIR") and Path("/dev/shm").is_dir(), "requires CPU weights and tmpfs")
    def test_cpu_uses_operator_storage_without_legacy_bank_and_rejects_wrong_pin(self):
        import shutil
        from PIL import Image, ImageDraw, ImageFont
        import nox_cpu_route as cpu
        installed=Path(os.environ["NOX_CPU_MODEL_DIR"])
        models=[
            ("langid97","langid97/langid.py",cpu.LANG_SHA,"BSD-2-Clause","4153583eaeeadd88212a69ab5fa61a41283ae59b"),
            ("ocr-rus","tessdata/rus.traineddata",cpu.OCR_SHA["rus"],"Apache-2.0","b146cb2263acbc6383f8e92ea0ce759537687bb8"),
            ("ocr-spa","tessdata/spa.traineddata",cpu.OCR_SHA["spa"],"Apache-2.0","72e901f13ca52cfe34cf239a368b9ed3c0ddaf26")]
        manifest=self.root/"config"/"nox_storage_manifest.json"
        manifest.parent.mkdir()
        items=[]
        for key, src, sha, license_id, ref in models:
            dest=self.root/"model-source"/src
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(installed/src,dest)
            items.append({"id":key,"kind":"weights","bytes":dest.stat().st_size,"sha256":sha,"ref":ref,
                          "license":license_id,"local_path":str(dest.relative_to(self.root)),"offline_required":True})
        manifest.write_text(json.dumps({"items":items}))
        inbox=self.root/"inputs"/"images"
        inbox.mkdir(parents=True)
        image=Image.new("RGB",(700,100),"white")
        ImageDraw.Draw(image).text((20,14),"Задача 27 готова",fill="black",font=ImageFont.truetype("DejaVuSans.ttf",40))
        image.save(inbox/"amount.png")
        with tempfile.TemporaryDirectory(dir="/dev/shm") as tmp:
            ram=Path(tmp)/"bank"
            env={"NOX_CPU_STORAGE_MODE":"ram","NOX_CPU_MODEL_DIR":str(self.root/"absent-bank"),
                 "NOX_RAM_BANK":str(ram),"NOX_RAM_LIMIT_BYTES":str(256*1024**2),
                 "NOX_STORAGE_MANIFEST":str(manifest),"NOX_BRAIN_RAM_FLOOR_BYTES":"0"}
            with self.server(role="owner",overrides=env):
                query="Necesito revisar los documentos antes de enviar la solicitud"
                code, reply=self.chat(query)
                self.assertEqual((code,reply["nox"]["cpu_route"]["route"]),(200,"es"))
                self.assertTrue((ram/(cpu.LANG_SHA+".blob")).is_file())
                code, reply=self.chat("/прочитай amount.png")
                self.assertEqual((code,self.content(reply)),(200,"Задача 27 готова"))
                self.assertEqual({x.name for x in ram.glob("*.blob")},{sha+".blob" for _,_,sha,_,_ in models})
                self.assertEqual(list(ram.glob("nox-tess-*")),[])
                # Replacing a manifest revokes the previously cached in-process detector.
                for row in items:
                    row["sha256"]="f"*64
                manifest.write_text(json.dumps({"items":items}))
                code, reply=self.chat(query)
                self.assertEqual((code,reply["nox"]["cpu_route"]["reason"]),(200,"model_unavailable"))
                self.assertTrue(self.content(reply))
                self.assertEqual(self.chat("/прочитай amount.png")[0],503)
                self.assertFalse((ram/("f"*64 + ".blob")).exists())
