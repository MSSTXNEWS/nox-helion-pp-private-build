import asyncio
import unittest
from nox_loadmap import LANES, LoadMap


class MapTest(unittest.IsolatedAsyncioTestCase):
    async def test_ten_concurrent_turns_then_cancel_backlog(self):
        lm = LoadMap()
        go = asyncio.Event()
        async def job(lane):
            async with lm.activity(lane, "turn"):
                async with lm.activity("verify", "child"):
                    await go.wait()
        original = [asyncio.create_task(job(lane)) for lane in list(LANES) if lane != "health"]
        original.append(asyncio.create_task(job("answer")))
        await asyncio.sleep(0)
        self.assertEqual(len(lm.snapshot()["lanes"]), 10)
        waiting = asyncio.create_task(job("search"))
        await asyncio.sleep(0)
        self.assertEqual(next(r for r in lm.snapshot()["lanes"] if r["id"] == "search")["waiting"], 1)
        async with lm.activity("health", "diagnostic"):
            self.assertTrue(any(r["active"] for r in lm.snapshot()["lanes"]))
        waiting.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await waiting
        go.set()
        await asyncio.gather(*original)
        rows = lm.snapshot()["lanes"]
        self.assertTrue(all(r["active"] == r["waiting"] == 0 for r in rows))
        self.assertEqual(sum(r["done"] for r in rows), 21)
        self.assertEqual(sum(r["cancelled"] for r in rows), 1)

    async def test_failure_releases_slot(self):
        lm = LoadMap(1)
        with self.assertRaises(ValueError):
            async with lm.activity("answer", "turn"):
                raise ValueError("local failure")
        async with lm.activity("answer", "next"):
            pass
        row = lm.snapshot()["lanes"][0]
        self.assertEqual((row["failed"], row["done"], row["active"]), (1, 1, 0))
