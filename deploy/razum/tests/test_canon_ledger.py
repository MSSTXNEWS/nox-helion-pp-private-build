# -*- coding: utf-8 -*-
"""Канон v10: NX10-B13-01/02/03 — сбой в четырёх точках, повтор тем же ключом, независимый ключ L, потерянный ответ, неизвестный внешний исход."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ledger as L

class T(unittest.TestCase):
    def test_four_crash_points(self):
        for pt in L.POINTS:
            d = tempfile.mkdtemp(); a = L.OpLedger(d); acked = []
            with self.assertRaises(L.Crash):
                a.run("K", "результат-1", crash_at=pt, reply=acked.append)
            issued = list(a.acks()); a.close()                                    # «рестарт процесса»: новый экземпляр на тех же файлах
            b = L.OpLedger(d)
            r = b.run("K", "результат-1")                                          # повтор тем же ключом
            self.assertEqual(r["state"], "COMMITTED", pt); self.assertEqual(b.effect_count("K"), 1, pt)
            self.assertTrue(b.verify("K"), pt)                                     # SHA артефакта на диске == записанный
            self.assertEqual(b.lookup("K")["sha"], L.sha("результат-1")); self.assertEqual(b.lookup("K")["receipt_id"], r["receipt_id"])
            for key, rid, sh in issued:                                            # все ранее выданные подтверждения восстанавливаются тем же SHA
                self.assertEqual((b.lookup(key)["receipt_id"], b.lookup(key)["sha"]), (rid, sh), pt)
            r2 = b.run("K", "результат-1"); self.assertEqual(r2["receipt_id"], r["receipt_id"]); self.assertEqual(b.effect_count("K"), 1)
            l = b.run("L", "другое"); self.assertEqual(b.effect_count("L"), 1); self.assertEqual(b.effect_count(), 2); self.assertNotEqual(l["receipt_id"], r["receipt_id"])

    def test_lost_reply_after_save(self):
        a = L.OpLedger(tempfile.mkdtemp())
        def lost(rc): raise ConnectionError("клиент отвалился")
        with self.assertRaises(ConnectionError): a.run("K", "x", reply=lost)
        self.assertEqual(a.lookup("K")["state"], "COMMITTED")                       # записано, ответ потерян
        r = a.run("K", "x"); self.assertTrue(r["replay"]); self.assertEqual(a.effect_count(), 1)   # повтор: тот же эффект и квитанция
        self.assertEqual(a.run("K", "другое содержимое")["state"], "CONFLICT"); self.assertEqual(a.effect_count(), 1)

    def test_unknown_external_goes_to_reconcile(self):
        d = tempfile.mkdtemp(); a = L.OpLedger(d); calls = []
        with self.assertRaises(L.Crash): a.run_external("EXT", lambda: calls.append(1) or {"ok": 1}, crash_after_call=True)
        a.close(); b = L.OpLedger(d)
        r = b.run_external("EXT", lambda: calls.append(1) or {"ok": 1})              # слепой повтор запрещён
        self.assertEqual(calls, [1]); self.assertEqual(r["state"], "UNKNOWN"); self.assertEqual(b.pending_reconcile(), ["EXT"])
        self.assertEqual(b.reconcile("EXT", None)["state"], "UNKNOWN"); self.assertEqual(b.pending_reconcile(), ["EXT"])   # недоказано -> остаётся
        self.assertEqual(b.reconcile("EXT", True)["state"], "COMMITTED"); self.assertEqual(b.pending_reconcile(), [])

    def test_verify_detects_tampered_artifact(self):                                 # вывод о сохранности не по таблице очереди
        d = tempfile.mkdtemp(); a = L.OpLedger(d); a.run("K", "abc")
        open(f"{d}/artifacts/{L.sha('abc')}", "wb").write("подмена".encode()); self.assertFalse(a.verify("K"))

if __name__ == "__main__": unittest.main()
