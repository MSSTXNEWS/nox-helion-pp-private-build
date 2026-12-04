"""Test the two locally owned Atlas prototypes together in real Chromium."""
import hashlib
import io
import json
import os
import shutil
import wave
import array
import math
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "example"
TARGET = ROOT / "NOX_Atlas.html"

def payload(mime, name, raw):
    return {"name": name, "mimeType": mime, "buffer": raw}


def main():
    fixtures = {d["outcome"]: (d, path) for path in SOURCE.glob("*.json")
                for d in [json.loads(path.read_bytes())]}
    assert set(fixtures) == {"confirmed", "refuted"}
    report = {"html_sha256": hashlib.sha256(TARGET.read_bytes()).hexdigest(), "observations": {}}
    with sync_playwright() as p:
        cmd = os.environ.get("CHROMIUM_PATH") or shutil.which("chromium") or None
        browser = p.chromium.launch(executable_path=cmd, headless=True)
        try:
            def fresh():
                ctx = browser.new_context()
                tab = ctx.new_page()
                tab.goto(TARGET.as_uri())
                tab.locator("#picked").wait_for()
                return ctx, tab

            def observe(page):
                return {key:page.locator("#"+key).inner_text() for key in
                        ("picked","count","mood","importNote")}

            def wav(page, name=None):
                with page.expect_download(timeout=15000) as delivery:
                    page.locator("#download").click()
                raw = Path(delivery.value.path()).read_bytes()
                export = os.environ.get("NOX_ATLAS_WAV_OUTPUT")
                if export and name:
                    out = Path(export)
                    out.mkdir(exist_ok=True, parents=True)
                    (out / name).write_bytes(raw)
                with wave.open(io.BytesIO(raw)) as audio:
                    sr = audio.getframerate()
                    assert audio.getnchannels() == 1 and audio.getsampwidth() == 2
                    pcm = audio.readframes(audio.getnframes())
                return sr, pcm

            def send(page, row, file, svg, use=True):
                picker = page.locator(".import details")
                if picker.count() and not picker.evaluate("(e) => e.open"):
                    picker.locator("summary").click()
                raw = json.dumps(row, ensure_ascii=False).encode()
                page.locator("#importJson").set_input_files(payload("application/json",file.name,raw))
                page.locator("#importSvg").set_input_files(
                    payload("image/svg+xml",row["artifact_name"],svg) if use else [])
                page.locator("#importReceipt").click()
                page.wait_for_function("document.querySelector('#importReceipt').disabled === false")
                return observe(page)

            ctx, page = fresh()
            ref, ref_file = fixtures["refuted"]
            ok, ok_file = fixtures["confirmed"]
            ref_svg = (SOURCE / ref["artifact_name"]).read_bytes()
            ok_svg = (SOURCE / ok["artifact_name"]).read_bytes()
            rs=report["observations"]
            rs["initial"] = observe(page)
            rs["json_only"] = send(page,ok,ok_file,ok_svg,False)
            rs["altered_svg"] = send(page,ok,ok_file,b"<svg/>")
            rs["positive"] = send(page,ok,ok_file,ok_svg)
            sr1, positive_audio = wav(page, "closed.wav")
            _, repeat_audio = wav(page)
            rs["repeat"] = send(page,ok,ok_file,ok_svg)
            rs["negative"] = send(page,ref,ref_file,ref_svg)
            sr2, negative_audio = wav(page, "open.wav")
            assert sr1 == sr2 and len(positive_audio) == len(negative_audio)
            def relative_rms(first, second, start, end=None):
                a = array.array("h", first)[start:end]
                b = array.array("h", second)[start:end]
                return math.sqrt(sum((x-y)**2 for x,y in zip(a,b))/len(a))/32768
            # At 104 bpm the fourth bar begins at 6.92s. Separate audible material from
            # implementation-level rounding differences among OfflineAudioContext renders.
            early = relative_rms(positive_audio,negative_audio,0,6*sr1)
            late = relative_rms(positive_audio,negative_audio,7*sr1)
            repeat = relative_rms(positive_audio,repeat_audio,7*sr1)
            assert late > 0.005 and late > 50 * max(early, repeat, 1e-8)
            report["audio"] = {"sample_rate":sr1,"samples":len(positive_audio)//2,
                "relative_rms_first_6s":early,"relative_rms_from_7s":late,"relative_rms_repeat_from_7s":repeat,
                "confirmed_pcm_sha256":hashlib.sha256(positive_audio).hexdigest(),
                "refuted_pcm_sha256":hashlib.sha256(negative_audio).hexdigest()}
            page.reload()
            rs["after_reload"] = observe(page)
            assert rs["positive"]["picked"] != rs["negative"]["picked"]
            assert rs["positive"]["count"] == rs["repeat"]["count"]
            assert rs["negative"]["picked"] == rs["after_reload"]["picked"]
            assert rs["negative"]["count"] == rs["after_reload"]["count"]
            assert rs["json_only"]["count"] == rs["initial"]["count"] == rs["altered_svg"]["count"]
            ctx.close()
            ctx, page = fresh()
            # A fixture with the instructor's result copied from a different exercise.
            # The SVG and all other JSON fields belong to the negative-overlap example.
            inconsistent = {**ref, "outcome": "confirmed"}
            rs["first_import_with_conflicting_declared_outcome"] = send(page,inconsistent,ref_file,ref_svg)
            assert rs["first_import_with_conflicting_declared_outcome"]["picked"] == rs["initial"]["picked"]
            assert rs["first_import_with_conflicting_declared_outcome"]["count"] == rs["initial"]["count"]
            absent = {k:v for k,v in ok.items() if k != "geometry_rule"}
            absent["event_id"] = "independent-no-rule"
            rs["new_id_without_rule"] = send(page,absent,ok_file,ok_svg)
            assert rs["new_id_without_rule"]["count"] == rs["initial"]["count"]
            def revision(outcome, threshold, sequence):
                return {**ok, "event_id":"independent-" + sequence, "outcome":outcome,
                    "geometry_rule":{"version":"label-box-v1","min_gap":threshold,"revision":2}}
            rs["new_id_wrong_at_32px"] = send(page,revision("confirmed",32,"wrong"),ok_file,ok_svg)
            assert rs["new_id_wrong_at_32px"]["count"] == rs["initial"]["count"]
            rs["new_id_right_at_4px"] = send(page,revision("confirmed",4,"easy"),ok_file,ok_svg)
            rs["new_id_right_at_32px"] = send(page,revision("refuted",32,"strict"),ok_file,ok_svg)
            assert rs["new_id_right_at_4px"]["picked"] != rs["new_id_right_at_32px"]["picked"]
            ctx.close()
        finally:
            browser.close()
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
