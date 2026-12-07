#!/usr/bin/env python3
"""Offline tests for compiled NOX passport; no K1, models, or S03 touched."""
import copy
import hashlib
import pathlib
import sys
import unittest

DEPLOY=pathlib.Path(__file__).resolve().parents[1]/"deploy"
sys.path.insert(0,str(DEPLOY))
import nox_passport_runtime_v12_7 as passport

class TestNoxPassport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compiled,cls.binary=passport.compile_sources(DEPLOY)
        cls.api=passport.Passport(cls.compiled)

    def test_exact_source_inventory(self):
        self.assertEqual(self.compiled["size"]["entries"],len(self.compiled["entries"]))
        self.assertGreaterEqual(self.compiled["size"]["entries"],4514)
        self.assertEqual(self.compiled["size"]["namespaces"],74)
        self.assertEqual(self.compiled["size"]["models"],91)
        self.assertEqual(self.compiled["size"]["organs"],15)
        self.assertEqual(self.compiled["size"]["micro_roles"],28)
        self.assertEqual(self.compiled["size"]["links"],36)

    def test_legacy_ids_survive(self):
        self.assertEqual(self.api.get("ORG-LYMPH")["id"],"ORG-0007")
        self.assertEqual(self.api.get("ORG-BLOOD")["id"],"ORG-0004")
        self.assertEqual(self.api.get("UC N13-06")["ns"],"UC")

    def test_new_ids_preserve_aliases_and_numeric_codes(self):
        for number in range(29,37):
            ident=f"PAS-{number:04d}"
            row=self.api.get(ident)
            self.assertIsNotNone(row)
            self.assertEqual(self.api.get(row["code64"])["id"],ident)

    def test_numeric_code_lookup(self):
        for ident in ("MOD-001","MIC-020","PIR-012","LYM-029","S01","M202"):
            row=self.api.get(ident)
            self.assertEqual(self.api.get(row["code64"])["id"],ident)

    def test_full_model_id_binding(self):
        self.assertEqual(self.api.model("MOD-001")["name"],"body")
        self.assertTrue(self.api.model("MOD-001")["path"].startswith("models/"))
        self.assertIsNone(self.api.model("ORG-BREATH"))

    def test_micro_model_routing_does_not_dispatch(self):
        x=self.api.plan("MIC-020")
        self.assertEqual(x["role_id"],"MIC-020")
        self.assertFalse(x["may_execute"])
        self.assertIn("MOD-022",x["candidates"])

    def test_all_organs_connected(self):
        for org in self.compiled["organism"]["organs"]:
            self.assertIsNotNone(self.api.organ(org["id"]))
            self.assertEqual(self.api.organ(org["id"])["alias"],org["alias"])

    def test_bin_roundtrip(self):
        decoded=passport.unpack(self.binary)
        self.assertEqual(decoded["source_sha256"],self.compiled["source_sha256"])
        self.assertEqual(len(decoded["entries"]),len(self.compiled["entries"]))

    def test_corrupted_payload_is_rejected(self):
        bad=bytearray(self.binary)
        bad[-13]^=0x40
        with self.assertRaises((ValueError,passport.zlib.error)):
            passport.unpack(bytes(bad))

    def test_old_code_cannot_claim_runtime_pass(self):
        a=self.api.summary()
        self.assertFalse(a["native_s03_written"])
        self.assertFalse(a["native_model_inference_performed"])
        self.assertFalse(a["native_COMBANK_passed"])

    def test_council_must_finish_with_review(self):
        steps=self.compiled["circuit"]["flow"]
        self.assertLess(steps.index("INDEPENDENT_CRITIC"),steps.index("REVISION"))
        self.assertLess(steps.index("REVISION"),steps.index("FINAL_REVIEW"))
        self.assertLess(steps.index("FINAL_REVIEW"),steps.index("PUBLICATION_IF_ACCEPTED"))

    def test_owner_boundaries_are_unchanged(self):
        auth=self.compiled["authority"]
        self.assertEqual(auth["S03"],"EXISTING_OWNER_ONLY")
        self.assertEqual(auth["queue"],"EXISTING_SINGLE_OWNER_ONLY")
        self.assertEqual(auth["cleanup"],"ONE_NOX_LYMPH_TIER1_GUARDED")
        self.assertFalse(auth["subjective_consciousness_proven"])

    def test_deterministic_binary_and_source_sha(self):
        self.assertEqual(self.binary,passport.pack(self.compiled))
        self.assertEqual(passport.unpack(self.binary)["source_sha256"],
                         self.compiled["source_sha256"])

if __name__=="__main__":
    unittest.main(verbosity=2)
