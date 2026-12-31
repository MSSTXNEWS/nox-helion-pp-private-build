import json, os, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pyarrow as pa, pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import get_data


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, obj):
        b = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/search"):
            return self.send({"results": [{"title": "t", "url": "http://x", "content": "Paris is the capital."}]})
        self.send([{"is_processing": False}] * 6)

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        system, user = (m["content"] for m in req["messages"])
        if "поисковый запрос" in system:
            text = "capital of France"
        elif "найденное" in system:
            text = "Столицей Франции является город Париж, это подтверждает первый источник [1].\nОтвет: B"
        elif "Переведи" in system:
            text = "У Пети 2 яблока, ему дали ещё 3. Сколько теперь яблок у мальчика Пети?"
        elif "Реши задачу" in system:
            text = "Складываем яблоки: два плюс три даёт пять яблок у Пети в итоге.\nОтвет: 5"
        elif "проверяющий" in system:
            text = "9"
        elif "Python" in system:
            text = "Складываем числа.\n```python\ndef add(a, b):\n    return a + b\n```"
        elif "заголовками" in user:
            text = "## Начало\nСначала соберите всё нужное для работы.\n## Ход\nДелайте по порядку.\n## Вывод\nГотово."
        else:
            text = "Сначала проверьте исходные данные, затем выполните действие и сверьте полученный результат."
        self.send({"choices": [{"message": {"content": text}, "finish_reason": "stop"}]})


def test_build_drops_exam_overlap_and_gpt_translations(tmp_path):
    exam = "Natalia sold clips to 48 of her friends in April and then sold half as many in May"
    names = {}
    for n in ("exam_mmlu", "exam_heval", "exam_math500"):
        names[n] = str(tmp_path / f"{n}.jsonl")
        open(names[n], "w").close()
    data = {"exam_gsm8k": [{"question": exam, "answer": "#### 72"}],
            "gsm8k": [{"question": exam, "answer": "x #### 72"},
                      {"question": "Peter has 2 apples and gets 3 more", "answer": "2+3 #### 5"}],
            "ru": [{"source": "d0rj/dolphin-ru", "conversations": [{"role": "user", "content": "а"},
                                                                   {"role": "assistant", "content": "б"}]},
                   {"source": "d0rj/boolq-ru", "conversations": [{"role": "human", "content": "Вода мокрая?"},
                                                                 {"role": "gpt", "content": "Да"}]}]}
    for n, v in data.items():
        names[n] = str(tmp_path / f"{n}.parquet")
        pq.write_table(pa.Table.from_pylist(v), names[n])
    get_data.CONVERT = {k: get_data.CONVERT[k] for k in ("gsm8k", "ru")}
    rep = get_data.build(None, str(tmp_path), names)
    assert rep["gsm8k"] == {"ready": 1, "seeds": 1, "dropped": 1}
    assert rep["ru"]["ready"] == 1


def test_conveyor_runs_verifies_and_resumes(tmp_path):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}"
    os.makedirs(tmp_path / "seeds")
    seeds = [{"kind": "math_ru", "q": "Peter has 2 apples and gets 3 more", "answer": "5"},
             {"kind": "math_ru", "q": "Peter has 2 apples and gets 3 more?", "answer": "6"},
             {"kind": "code", "q": "Add", "tests": "assert add(2, 3) == 5"},
             {"kind": "code", "q": "Mul", "tests": "assert add(2, 3) == 6"},
             {"kind": "rag_mc", "q": "Capital of France?", "choices": ["Rome", "Paris", "Oslo", "Bern"], "answer": "B"},
             {"kind": "rag_mc", "q": "Capital of Italy?", "choices": ["Rome", "Paris", "Oslo", "Bern"], "answer": "A"},
             {"kind": "dialog", "q": "Как сделать копию файла?"}]
    (tmp_path / "seeds" / "a.jsonl").write_text("".join(json.dumps(s) + "\n" for s in seeds))
    cfg = tmp_path / "t.json"
    cfg.write_text(json.dumps([{"name": "a", "url": url, "slots": 3}, {"name": "b", "url": url, "slots": 3}]))
    cmd = [sys.executable, os.path.join(HERE, "conveyor.py"), "--root", str(tmp_path), "--teachers", str(cfg),
           "--target", "5000", "--search", url + "/search", "--search-gap", "0"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=200)
    assert "CONVEYOR_END" in r.stdout, r.stdout + r.stderr
    out = [json.loads(x) for x in open(tmp_path / "train" / "teach.jsonl")]
    kinds = [x["kind"] for x in out]
    assert kinds.count("math_ru") == 1 and kinds.count("dialog") == 1
    if "песочницы нет" not in r.stdout:
        assert kinds.count("code") == 1
    portions = [x["messages"] for x in out if x["kind"] == "portion"]
    assert portions and all(m[1]["content"].endswith(("<z_more>", "<z_done>")) for m in portions)
    assert kinds.count("rag_mc") == 1
    rag = next(x for x in out if x["kind"] == "rag_mc")["messages"]
    assert [m["role"] for m in rag] == ["system", "user", "assistant", "tool", "assistant"]
    assert "parts" in kinds
    n = len(out)
    r2 = subprocess.run(cmd, capture_output=True, text=True, timeout=200)
    assert f"CONVEYOR_END {n}" in r2.stdout, r2.stdout
    srv.shutdown()
