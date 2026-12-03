import concurrent.futures
from datetime import datetime, timedelta, timezone
import json
import hashlib
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import night_studio as studio
from night_preference import choose

ZONE = ZoneInfo("Europe/Moscow")
DATE = datetime(2026, 12, 3, 2, 15, tzinfo=ZONE)
METRICS = {"workload": 0.5, "progress": 0.5, "event_density": 0.5}


def offline(*args, **kwargs):
    return None, None


class StudioTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        env = patch.dict(os.environ, {"NOX_NIGHT_TZ": ""})
        env.start()
        self.addCleanup(env.stop)

    def run_tick(self, now=DATE, provider=offline, features=METRICS):
        return studio.tick(self.root, now, features=features, brief_provider=provider)

    def enable(self):
        self.assertTrue(studio.set_enabled(True, self.root)["enabled"])

    def test_disabled_has_no_side_effect_and_local_boundaries(self):
        self.assertEqual(self.run_tick()["status"], "disabled")
        self.assertEqual(list(self.root.iterdir()), [])
        self.enable()
        # The owner profile defaults to Moscow: 21:59 UTC is 00:59, 22:00 is 01:00.
        self.assertEqual(
            self.run_tick(datetime(2026, 12, 2, 21, 59, tzinfo=timezone.utc))["status"],
            "outside_hours",
        )
        self.assertEqual(
            self.run_tick(datetime(2026, 12, 3, 3, 0, tzinfo=timezone.utc))["status"],
            "outside_hours",
        )
        self.assertEqual(
            self.run_tick(datetime(2026, 12, 2, 22, 0, tzinfo=timezone.utc))["status"],
            "created",
        )

    def test_daylight_saving_repeated_local_hour_and_open_limit(self):
        self.enable()
        os.environ["NOX_NIGHT_TZ"] = "Europe/Madrid"
        dst_zone = ZoneInfo("Europe/Madrid")
        n1 = datetime(2026, 10, 25, 2, 30, tzinfo=dst_zone, fold=0)
        n2 = datetime(2026, 10, 25, 2, 30, tzinfo=dst_zone, fold=1)
        a = self.run_tick(n1)
        self.assertEqual(self.run_tick(n2)["status"], "awaiting_review")
        self.assertEqual(
            self.run_tick(n1 + timedelta(days=1))["status"], "awaiting_review"
        )
        self.assertEqual(
            studio.review(a["project"]["id"], 4, self.root)["status"], "rated"
        )
        self.assertEqual(self.run_tick(n2)["status"], "already_generated")
        self.assertEqual(self.run_tick(n1 + timedelta(days=1))["status"], "created")

    def test_garbage_review_correction_and_removed_vote(self):
        self.enable()
        created = self.run_tick()
        pid = created["project"]["id"]
        for invalid in [True, 0, 6, 5.0, "мусор", "5"]:
            self.assertEqual(
                studio.review(pid, invalid, self.root)["status"], "invalid_rating"
            )
        self.assertEqual(studio.status(self.root)["open"]["id"], pid)
        a = studio.review(pid, 5, self.root)
        b = studio.review(pid, 1, self.root)
        self.assertEqual(a["after"]["ratings_used"], b["after"]["ratings_used"])
        self.assertEqual(a["after"]["ratings_used"], 1)
        self.assertNotEqual(a["after"]["model_sha256"], b["after"]["model_sha256"])
        self.assertEqual(
            studio.review(pid, None, self.root)["after"]["ratings_used"], 0
        )
        self.assertEqual(
            studio.review("not-a-project", 5, self.root)["status"], "unknown_project"
        )

    def test_corrupted_persisted_artifact_cannot_teach_or_unlock_next_draft(self):
        self.enable()
        pid = self.run_tick()["project"]["id"]
        with sqlite3.connect(studio.paths(self.root)[0]) as db:
            db.execute("UPDATE project SET body=? WHERE id=?", (b"damaged", pid))
        self.assertIsNone(studio.artifact(pid, self.root))
        self.assertEqual(
            studio.review(pid, 5, self.root)["status"], "artifact_unverified"
        )
        self.assertIsNone(studio.status(self.root)["open"]["rating"])
        self.assertEqual(
            self.run_tick(DATE + timedelta(days=1))["status"], "awaiting_review"
        )

    def test_concurrency_integrity_and_recovery(self):
        self.enable()
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            responses = list(pool.map(lambda _: self.run_tick(), range(6)))
        created = [r for r in responses if r["status"] == "created"]
        self.assertEqual(len(created), 1)
        card = created[0]["project"]
        path = Path(created[0]["path"])
        expected = path.read_bytes()
        self.assertEqual(hashlib.sha256(expected).hexdigest(), card["sha256"])
        path.write_bytes(b"bad")
        self.assertEqual(studio.artifact(card["id"], self.root).read_bytes(), expected)
        path.unlink()
        self.assertEqual(Path(self.run_tick()["path"]).read_bytes(), expected)
        self.assertIsNone(studio.artifact("../../outside", self.root))

    def test_source_binding_html_escaping_and_fallback(self):
        self.enable()
        brief = {
            "title": "<img src=x>",
            "summary": "Местный проект",
            "next_step": "Проверьте панель",
            "refs": ["feature:progress"],
        }
        a = self.run_tick(provider=lambda *_, **__: (json.dumps(brief), "ctx-14b-1m"))
        self.assertEqual(a["project"]["source"], "ctx-14b-1m")
        text = Path(a["path"]).read_text()
        self.assertIn("&lt;img src=x&gt;", text)
        self.assertNotIn("<img src=x>", text)
        studio.review(a["project"]["id"], 4, self.root)
        brief["refs"] = ["missing:record"]
        b = self.run_tick(
            DATE + timedelta(days=1), lambda *_, **__: (json.dumps(brief), "ctx-14b-1m")
        )
        self.assertEqual(b["project"]["source"], "local_template")

    def test_all_layouts_and_offline_features(self):
        self.enable()
        # Seed changes alone can select each of the published layouts.
        for features in (
            METRICS,
            {"workload": 1, "progress": 0, "event_density": 0},
            {"workload": 0, "progress": 1, "event_density": 1},
        ):
            expected = choose(features)["style"]
            self.assertIn(expected, studio.STYLES)
            text = studio.render(
                "night-test",
                "2026-12-03",
                expected,
                features,
                {"title": "Проект", "summary": "Обзор", "next_step": "Проверить"},
                "local_template",
            )
            self.assertIn('data-layout="' + expected + '"', text)
        self.assertEqual(
            {
                choose(f)["style"]
                for f in (
                    METRICS,
                    {"workload": 1, "progress": 0, "event_density": 0},
                    {"workload": 0, "progress": 1, "event_density": 1},
                )
            },
            set(studio.STYLES),
        )
        state = self.root / "state"
        (state / "nox_work.json").write_text(
            json.dumps({"open": ["x"] * 4, "done": ["y"] * 6})
        )
        self.assertEqual(
            studio.measured_features(state, DATE.timestamp()),
            {"workload": 0.2, "progress": 0.6, "event_density": None},
        )

    def test_low_reward_requires_evidence_for_all_styles(self):
        self.enable()
        rows = [
            {"id": f"{style}{i}", "style": style, "features": METRICS, "rating": 1}
            for style in studio.STYLES
            for i in range(20)
        ]
        # Simulate already reviewed designs to check the actual learned scores and current-night policy.
        with patch.object(studio, "_ratings", return_value=rows):
            a = self.run_tick()
        self.assertEqual(a["status"], "deferred_low_reward")
        self.assertIsNone(studio.status(self.root)["open"])
        self.assertEqual(self.run_tick()["status"], "deferred_low_reward")
        with patch.object(studio, "_ratings", return_value=rows[:-15]):
            self.assertEqual(
                self.run_tick(DATE + timedelta(days=1))["status"], "created"
            )


if __name__ == "__main__":
    unittest.main()
