import hashlib, os, sys, tempfile, unittest
from pathlib import Path
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import strata_manifest as S
OK = dict(pack="ultra", ple="q8", tokenizer_pinned=True)
class T(unittest.TestCase):
    def test_disk_sets_and_source_pins(self):
        self.assertEqual(S.disk_sets(), {"balanced+q4": 34.16, "balanced+q8": 44.40, "ultra+q4": 39.60, "ultra+q8": 49.84}); m = S.load()
        self.assertEqual(m["source"]["engine_commit"], "f73230dbdb1834a02c9aca7eb00b7eb1f5c150a0"); self.assertEqual(m["source"]["min_version"], "0.2.26"); self.assertIsNone(m["source"]["release_binary"]["sha256"])
        self.assertTrue(all(f["sha256_status"].startswith("CARD_CLAIMED") for g in ("packs", "ple", "optional") for f in m[g].values()))
    def test_without_ple_incomplete_and_optional_not_required_for_text_only(self):
        r = S.resolve(dict(pack="ultra", tokenizer_pinned=True)); self.assertEqual(r["status"], "ARTIFACT_INCOMPLETE"); self.assertTrue(any("PLE" in x for x in r["missing"]))
        t = S.resolve(OK); self.assertEqual(t["status"], "COMPLETE"); self.assertEqual(t["disk_gb_total"], 49.84); self.assertFalse(any(f["role"].startswith("optional") for f in t["files"]))
        self.assertIsNone(t["fit_claim"]); self.assertEqual(t["categories"]["device_vram"], "UNMEASURED"); self.assertEqual(S.resolve(dict(pack="ultra", ple="q8"))["status"], "ARTIFACT_INCOMPLETE")   # tokenizer в closure
    def test_exactly_one_pack_one_ple_and_counterexamples(self):
        self.assertEqual(S.resolve(dict(OK, ple=["q4", "q8"]))["status"], "INVALID"); self.assertEqual(S.resolve(dict(OK, pack=["ultra", "balanced"]))["status"], "INVALID")
        self.assertEqual(S.resolve(dict(OK, pack="compact"))["status"], "INVALID")
        self.assertEqual(S.resolve(dict(OK, vision=True))["status"], "INVALID")                                  # vision без probe
        self.assertEqual(S.resolve(dict(OK, vision=True, vision_probe_receipt="r1"))["status"], "COMPLETE")
        self.assertEqual(S.resolve(dict(OK, mtp=True))["status"], "INVALID"); self.assertEqual(S.resolve(dict(OK, mtp=True, runtime_kernels=["mtp"]))["disk_gb_total"], 50.22)
        self.assertEqual(S.resolve(dict(OK, loop=True))["status"], "INVALID"); self.assertEqual(S.resolve(dict(OK, loop=True, loop_explicit=True))["disk_gb_total"], 49.99)
        self.assertEqual(S.resolve(dict(OK, tokenizer_from="balanced"))["status"], "INVALID")                    # tokenizer от другого pack
        self.assertEqual(S.resolve(dict(OK, mtp=True, runtime_kernels=["mtp"], vision=True, vision_probe_receipt="x", loop=True, loop_explicit=True))["disk_gb_total"], 51.26)
    def test_listing_dry_run(self):
        m = S.load(); pres = {m["packs"]["ultra"]["file"]: {}, m["ple"]["q8"]["file"]: {}}; self.assertEqual(S.validate_listing(dict(pack="ultra", ple="q8"), pres)["status"], "ARTIFACT_INCOMPLETE")
        listing = S.validate_listing(OK, pres); self.assertEqual(listing["status"], "LISTING_ONLY"); self.assertFalse(listing["verified_local"])
        self.assertEqual(S.validate_listing(dict(pack="ultra", ple="q8"), {m["packs"]["ultra"]["file"]: {}})["status"], "ARTIFACT_INCOMPLETE")
        self.assertEqual(S.validate_listing(dict(pack="ultra", ple="q8"), {m["packs"]["ultra"]["file"]: {"sha256": "bad"}, m["ple"]["q8"]["file"]: {}})["status"], "BLOCKED")
        self.assertIn("owner_consent", S.download_plan(dict(pack="ultra", ple="q8"))["gate"]); self.assertEqual(len(S.download_plan(dict(pack="ultra", ple="q8"))["files"]), 2)
    def test_profiles_separate_and_pins_ignored_by_loader(self):
        pr = S.mode_profiles(); self.assertEqual(len(pr["vision"]["files"]), 3); self.assertEqual(len(pr["text_only"]["files"]), 2)
        with open(os.path.join(HERE, "..", "..", "model_pins.json"), encoding="utf-8") as f:
            d = __import__("json").load(f)
        self.assertIn("_qwen4_strata_v4", d)
        self.assertEqual({k: v for k, v in d.items() if not k.startswith("_") and isinstance(v, dict)}, {})     # load_pins() эти sha не применяет как эталоны
    def stage(self, directory):
        m = S.load()
        revision = "a" * 40
        profile = dict(OK, revision=revision)
        m["model"]["revision"] = revision
        closure = [{"file": "tokenizer.json", "role": "tokenizer"},
                   {"file": "chat_template.jinja", "role": "template"}]
        m["tokenizer_template"]["files"] = closure
        entries = [m["packs"]["ultra"], m["ple"]["q8"], *closure]
        for e in entries:
            content = ("fixture " + e["file"]).encode()
            (directory / e["file"]).write_bytes(content)
            e.update(revision=revision, bytes=len(content), sha256=hashlib.sha256(content).hexdigest(),
                     sha256_status="SOURCE_PINNED")
        return profile, m, entries

    def test_local_unpinned_card_cannot_verify(self):
        r = S.verify_local(OK, "/missing", S.load())
        self.assertFalse(r["verified_local"])
        self.assertIn("model_revision_not_pinned", r["errors"])
        self.assertIn("tokenizer_template_not_pinned", r["errors"])

    def test_local_checks_artifact_bytes_and_hash(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            profile, m, entries = self.stage(root)
            r = S.verify_local(profile, root, m)
            self.assertEqual(r["status"], "VERIFIED_LOCAL")
            self.assertTrue(r["verified_local"])
            self.assertEqual(len(r["files"]), 4)
            file = root / entries[0]["file"]
            file.write_bytes(b"x" * entries[0]["bytes"])
            r = S.verify_local(profile, root, m)
            self.assertIn("artifact_sha256_mismatch:" + file.name, r["errors"])
            file.write_bytes(b"short")
            self.assertIn("artifact_size_or_type_mismatch:" + file.name,
                          S.verify_local(profile, root, m)["errors"])

    def test_local_requires_actual_tokenizer_and_template(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            profile, m, entries = self.stage(root)
            (root / entries[-1]["file"]).unlink()
            r = S.verify_local(profile, root, m)
            self.assertFalse(r["verified_local"])
            self.assertIn("artifact_unavailable:chat_template.jinja", r["errors"])
            m["tokenizer_template"]["files"].pop()
            self.assertIn("tokenizer_template_not_pinned", S.verify_local(profile, root, m)["errors"])

    def test_local_rejects_card_metadata_revision_mismatch_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            profile, m, entries = self.stage(root)
            e = entries[0]
            e["sha256_status"] = "CARD_CLAIMED_UNVERIFIED"
            self.assertEqual(S.verify_local(profile, root, m)["status"], "ARTIFACT_INCOMPLETE")
            e["sha256_status"] = "SOURCE_PINNED"
            e["revision"] = "b" * 40
            self.assertEqual(S.verify_local(profile, root, m)["status"], "ARTIFACT_INCOMPLETE")
            e["revision"] = profile["revision"]
            file = root / e["file"]
            file.rename(root / "copied.bin")
            file.symlink_to(root / "copied.bin")
            self.assertIn("artifact_unavailable:" + file.name,
                          S.verify_local(profile, root, m)["errors"])

if __name__ == "__main__": unittest.main()
