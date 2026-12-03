import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch

import nox_cpu_route as cpu


class CpuRoutes(unittest.TestCase):
    def test_unknown_and_admission(self):
        with patch.dict(os.environ, {"NOX_BRAIN_RAM_FLOOR_BYTES": "4", "NOX_BRAIN_DISK_FLOOR_BYTES": "0"}):
            with patch.object(cpu, "_ram_available", return_value=3):
                self.assertEqual(cpu.admit_cascade("/tmp", "deep")["mode"], "fast")
            with patch.object(cpu, "_ram_available", return_value=None):
                self.assertEqual(cpu.admit_cascade("/tmp", "deep")["mode"], "deep")
            with patch.object(cpu, "_ram_available", return_value=4):
                self.assertEqual(cpu.admit_cascade("/tmp", "deep")["mode"], "deep")

    def test_image_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            inbox = root / "inputs/images"
            inbox.mkdir(parents=True)
            (root / "outside.png").write_bytes(b"private")
            (inbox / "link.png").symlink_to(root / "outside.png")
            for filename in ("../outside.png", str(root / "outside.png"), "link.png", ""):
                with self.subTest(filename=filename), self.assertRaises((OSError, ValueError)):
                    cpu._read_image(root, filename)

    def test_no_weight_fallback(self):
        with patch.dict(os.environ, {"NOX_CPU_MODEL_DIR": "/no-such-nox-bank"}):
            self.assertEqual(cpu.classify_input("Перепроверь отрицание в длинном тексте документа.")["route"], "und")
        self.assertEqual(cpu.classify_input("SQL 4096")["route"], "und")

    @unittest.skipUnless(os.environ.get("NOX_CPU_MODEL_DIR"), "requires the NOX CPU model bundle")
    def test_ambiguous_short_cyrillic(self):
        outcome = cpu.classify_input("Покажи состояние моего проекта и последние изменения.")
        self.assertIn(outcome["route"], {"und", "ru"})

    @unittest.skipUnless(os.environ.get("NOX_CPU_MODEL_DIR") and pathlib.Path("/dev/shm").is_dir(),
                         "requires the NOX CPU model bundle and tmpfs")
    def test_ocr_keeps_both_ram_leases_until_tesseract_exits(self):
        import json
        import shutil
        from PIL import Image
        import nox_storage as storage
        installed=pathlib.Path(os.environ["NOX_CPU_MODEL_DIR"])
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory(dir="/dev/shm") as memory:
            project=pathlib.Path(tmp)
            manifest=project/"config/nox_storage_manifest.json"
            manifest.parent.mkdir()
            entries=[]
            for lang, sha in cpu.OCR_SHA.items():
                file=project/(lang+".traineddata")
                shutil.copyfile(installed/"tessdata"/file.name,file)
                entries.append({"id":"ocr-"+lang,"kind":"weights","local_path":file.name,"bytes":file.stat().st_size,
                                "sha256":sha,"ref":sha,"license":"Apache-2.0"})
            manifest.write_text(json.dumps({"items":entries}))
            inbox=project/"inputs/images"
            inbox.mkdir(parents=True)
            Image.new("RGB",(250,70),"white").save(inbox/"x.png")
            bank=pathlib.Path(memory)/"ram"
            env={"NOX_CPU_STORAGE_MODE":"ram","NOX_STORAGE_MANIFEST":str(manifest),
                 "NOX_RAM_BANK":str(bank),"NOX_RAM_LIMIT_BYTES":str(256*1024**2)}
            run=cpu.subprocess.run
            held=[]
            def assert_leases(args, **kwargs):
                aliases=pathlib.Path(args[args.index("--tessdata-dir")+1])
                for lang, sha in cpu.OCR_SHA.items():
                    self.assertEqual((aliases/(lang+".traineddata")).resolve(strict=True),bank/(sha+".blob"))
                    with self.assertRaisesRegex(storage.StorageError,"ram_lock_timeout"):
                        storage.release_ram(project,"ocr-"+lang,timeout=.01)
                    held.append(lang)
                return run(args,**kwargs)
            with patch.dict(os.environ,env), patch.object(cpu.subprocess,"run",side_effect=assert_leases):
                cpu.read_project_image(project,"x.png")
                self.assertEqual(held,["rus","spa"])
                for lang in cpu.OCR_SHA:
                    storage.release_ram(project,"ocr-"+lang)
                self.assertEqual(list(bank.glob("*.blob")),[])

if __name__ == "__main__":
    unittest.main()
