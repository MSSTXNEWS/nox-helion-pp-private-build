"""Pinned Silero on real speech and digital silence, through the studio's make_vad.

Set NOX_MICRO_DIR, NOX_VAD_TEST_WAV (upstream tests/data/test.wav), install onnxruntime/numpy.
"""

import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import voice
from voice_ext import split_frames


@unittest.skipUnless(
    os.environ.get("NOX_VAD_TEST_WAV"),
    "set NOX_VAD_TEST_WAV for the real audio fixture",
)
class TestPinnedVoiceActivity(unittest.TestCase):
    def test_real_cpu_speech_silence_and_frame_boundaries(self):
        recording = Path(os.environ["NOX_VAD_TEST_WAV"])
        with wave.open(str(recording), "rb") as stream:
            self.assertEqual(
                (stream.getnchannels(), stream.getframerate(), stream.getsampwidth()),
                (1, 16000, 2),
            )
            pcm = stream.readframes(stream.getnframes())
        evidence = {
            "fixture_sha256": hashlib.sha256(recording.read_bytes()).hexdigest()
        }
        for kind, data in (("speech", pcm), ("silence", bytes(len(pcm)))):
            runs = []
            for size in (480, 512):
                detector, role = voice.make_vad()
                self.assertEqual(role, "silero")
                scores = [
                    score
                    for frame in split_frames(data, [size])
                    for score in detector.feed_scores(frame)
                ]
                runs.append(scores)
            self.assertEqual(runs[0], runs[1])
            active = sum(score > 0.5 for score in scores)
            if kind == "speech":
                self.assertGreater(active, 0)
            else:
                self.assertEqual(active, 0)
            detector, role = voice.make_vad()
            self.assertEqual(role, "silero")
            duplex = voice.Duplex(detector)
            completed = 0
            for frame in split_frames(data, [480]):
                for event, payload in duplex.feed(frame):
                    if event == "utterance":
                        self.assertTrue(payload)
                        completed += 1
                        duplex.thinking_done(speak=False)
            self.assertTrue(completed > 0 if kind == "speech" else completed == 0)
            evidence[kind] = {
                "windows": len(scores),
                "active": active,
                "completed_utterances_for_480": completed,
                "min": min(scores),
                "max": max(scores),
                "same_scores_for_480_and_512": True,
            }
        if os.environ.get("NOX_VAD_TEST_EVIDENCE"):
            Path(os.environ["NOX_VAD_TEST_EVIDENCE"]).write_text(
                json.dumps(evidence, indent=2) + "\n"
            )


if __name__ == "__main__":
    unittest.main()
