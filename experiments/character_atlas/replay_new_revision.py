"""Read the live outputs of the question journal for two rules in an unrelated project task."""
import json
import os
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent

import interest_journal as journal

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder) / "db"
    output = Path(folder) / "receipts"
    q = journal.grant(root,"atlas-demo","INDEPENDENT-LAYOUT",approved=True,now=0,interval=3600)
    easy = [journal.tick(root, now=i*3600) for i in range(4)][-1]
    journal.correct(root,q,32,"Требование владельца к отступу изменилось.",now=20000)
    strict = [journal.tick(root, now=20000+i*3600) for i in range(4)][-1]
    items = [journal.export_atlas(root,r["receipt_sha256"],output) for r in (easy,strict)]
    assert items[0]["event_id"] != items[1]["event_id"]
    assert items[0]["artifact_sha256"] == items[1]["artifact_sha256"]
    assert [item["outcome"] for item in items] == ["confirmed","refuted"]
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
        tab = browser.new_page()
        tab.goto((ROOT/"NOX_Atlas.html").as_uri())
        tab.locator(".import details > summary").click()
        log=[]
        for item in items:
            tab.locator("#importJson").set_input_files(str(output/(item["event_id"]+".json")))
            tab.locator("#importSvg").set_input_files(str(output/item["artifact_name"]))
            tab.locator("#importReceipt").click()
            tab.wait_for_function("document.querySelector('#importReceipt').disabled === false")
            log.append({"event":item["event_id"],"outcome":item["outcome"],
                        "rule":item.get("geometry_rule"),"measurement":tab.locator("#importNote").inner_text(),
                        "choice":tab.locator("#picked").inner_text(),"count":tab.locator("#count").inner_text()})
        browser.close()
        print(json.dumps(log,ensure_ascii=False,indent=2))
        assert [r["count"] for r in log] == ["(2)","(3)"]
        assert log[0]["choice"] != log[1]["choice"]
