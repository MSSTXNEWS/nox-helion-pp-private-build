#!/usr/bin/env python3
"""Скачать открытые наборы, убрать пересечения с экзаменом, разложить в готовые примеры и затравки для учителей.
Запуск: python3 get_data.py --root /workspace/zor-9b/data   (повторный запуск докачивает и пересобирает)."""
import argparse, gzip, hashlib, json, os, re, shutil, time, urllib.request

HF = "https://huggingface.co/datasets/{}/resolve/main/{}"
FILES = {  # имя: (репозиторий, путь, лицензия)
    "exam_gsm8k": ("openai/gsm8k", "main/test-00000-of-00001.parquet", "MIT"),
    "exam_mmlu": ("cais/mmlu", "all/test-00000-of-00001.parquet", "MIT"),
    "exam_heval": ("evalplus/humanevalplus", "test.jsonl", "MIT"),
    "exam_math500": ("HuggingFaceH4/MATH-500", "test.jsonl", "MIT"),
    "mmlu_aux": ("cais/mmlu", "all/auxiliary_train-00000-of-00001.parquet", "MIT"),
    "gsm8k": ("openai/gsm8k", "main/train-00000-of-00001.parquet", "MIT"),
    "math": ("nvidia/OpenMathInstruct-2", "data/train_1M-00000-of-00003.parquet", "CC-BY-4.0"),
    "code0": ("nvidia/OpenCodeInstruct", "data/train-00000-of-00050.parquet", "CC-BY-4.0"),
    "code1": ("nvidia/OpenCodeInstruct", "data/train-00001-of-00050.parquet", "CC-BY-4.0"),
    "tools": ("glaiveai/glaive-function-calling-v2", "glaive-function-calling-v2.json", "Apache-2.0"),
    "oasst": ("OpenAssistant/oasst2", "2023-11-05_oasst2_ready.trees.jsonl.gz", "Apache-2.0"),
    "ru": ("d0rj/ru-instruct", "data/train-00000-of-00004.parquet", "Apache-2.0"),
}
RU_SKIP = re.compile(r"orca|hermes|dolphin|alpaca", re.I)  # переводы ответов GPT не берём


def download(url, dst, floor):
    if os.path.exists(dst):
        return
    part = dst + ".part"
    for attempt in range(8):
        try:
            have = os.path.getsize(part) if os.path.exists(part) else 0
            req = urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {})
            with urllib.request.urlopen(req, timeout=120) as r:
                if r.status != 206:
                    have = 0
                need = int(r.headers.get("Content-Length", 0))
                if shutil.disk_usage(os.path.dirname(dst)).free - need < floor:
                    raise SystemExit(f"мало места для {os.path.basename(dst)}: порог {floor >> 30} ГБ")
                with open(part, "ab" if have else "wb") as f:
                    shutil.copyfileobj(r, f, 1 << 20)
            if need and os.path.getsize(part) != have + need:
                raise IOError("обрыв")
            os.replace(part, dst)
            return
        except Exception as e:
            print(f"{os.path.basename(dst)}: попытка {attempt + 1}: {e}", flush=True)
            time.sleep(5 * (attempt + 1))
    raise SystemExit("не скачалось: " + url)


def rows(path):
    if path.endswith(".parquet"):
        import pyarrow.parquet as pq
        for batch in pq.ParquetFile(path).iter_batches(batch_size=2000):
            yield from batch.to_pylist()
    elif path.endswith(".jsonl.gz"):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            yield from map(json.loads, f)
    elif path.endswith(".jsonl"):
        with open(path, encoding="utf-8") as f:
            yield from map(json.loads, f)
    else:
        with open(path, encoding="utf-8") as f:
            yield from json.load(f)


def shingles(text, n=12):
    w = re.findall(r"\w+", text.lower())
    if not w:
        return
    for i in range(max(1, len(w) - n + 1)):
        yield hashlib.blake2b(" ".join(w[i:i + n]).encode(), digest_size=8).digest()


class Guard:
    """Отсев всего, что пересекается с экзаменом, и повторов."""
    def __init__(self):
        self.exam, self.seen = set(), set()

    def add_exam(self, text):
        self.exam.update(shingles(text))

    def ok(self, text):
        if any(s in self.exam for s in shingles(text)):
            return False
        h = hashlib.blake2b(" ".join(re.findall(r"\w+", text.lower())).encode(), digest_size=12).digest()
        if h in self.seen:
            return False
        self.seen.add(h)
        return True


def msg(user, assistant, system=None):
    m = [{"role": "system", "content": system}] if system else []
    return m + [{"role": "user", "content": user}, {"role": "assistant", "content": assistant}]


def num(s):
    s = s.replace(",", "").strip().rstrip(".")
    try:
        return f"{float(s):g}"
    except ValueError:
        return None


def c_gsm8k(r):
    body, _, ans = r["answer"].partition("####")
    body = re.sub(r"<<[^>]*>>", "", body).strip()
    return ({"messages": msg(r["question"], f"{body}\n\nAnswer: {ans.strip()}"), "kind": "math"},
            {"kind": "math_ru", "q": r["question"], "answer": num(ans)})


def c_math(r):
    a = str(r.get("expected_answer", ""))
    return ({"messages": msg(r["problem"], r["generated_solution"]), "kind": "math"},
            {"kind": "math_ru", "q": r["problem"], "answer": num(a)} if num(a) else None)


def c_code(r):
    if float(r.get("average_test_score") or 0) < 1.0:
        return None, None
    tests = r.get("unit_tests") or ""
    try:
        tests = "\n".join(json.loads(tests))
    except Exception:
        try:
            import ast
            tests = "\n".join(ast.literal_eval(tests))
        except Exception:
            tests = ""
    seed = {"kind": "code", "q": r["input"], "tests": tests} if tests else None
    return {"messages": msg(r["input"], r["output"]), "kind": "code"}, seed


def c_tools(r):
    turns = re.findall(r"(USER|ASSISTANT|FUNCTION RESPONSE):\s*(.*?)(?=\n*(?:USER|ASSISTANT|FUNCTION RESPONSE):|\Z)",
                       r.get("chat", "").replace("<|endoftext|>", ""), re.S)
    role = {"USER": "user", "ASSISTANT": "assistant", "FUNCTION RESPONSE": "tool"}
    m = [{"role": role[k], "content": v.strip()} for k, v in turns if v.strip()]
    while m and m[-1]["role"] != "assistant":
        m.pop()
    if len(m) < 2:
        return None, None
    system = r.get("system", "").removeprefix("SYSTEM:").strip()
    return ({"messages": ([{"role": "system", "content": system}] if system else []) + m, "kind": "tools"}, None)


def c_oasst(r):
    node, m = r["prompt"], []
    if node.get("lang") not in ("ru", "en"):
        return None, None
    lang = node["lang"]
    while node:
        m.append({"role": "user" if node["role"] == "prompter" else "assistant", "content": node["text"]})
        replies = [x for x in node.get("replies", []) if not x.get("deleted")]
        node = min(replies, key=lambda x: x.get("rank") if x.get("rank") is not None else 99) if replies else None
    while m and m[-1]["role"] != "assistant":
        m.pop()
    if len(m) < 2:
        return None, None
    seed = {"kind": "dialog", "q": m[0]["content"]} if lang == "ru" else None
    # английские диалоги в прямое обучение не берём: цель — русский и код
    return ({"messages": m, "kind": "dialog_ru"} if lang == "ru" else None, seed)


def c_ru(r):
    if RU_SKIP.search(r.get("source") or ""):
        return None, None
    role = {"user": "user", "human": "user", "assistant": "assistant", "gpt": "assistant", "bot": "assistant",
            "system": "system"}
    m = [{"role": role[t["role"]], "content": t["content"]} for t in r["conversations"] if t.get("role") in role]
    if not m or m[-1]["role"] != "assistant":
        return None, None
    return {"messages": m, "kind": "dialog_ru"}, None


def c_mmlu(r):
    """Вопросы на знания с ключом (не из экзамена) — затравки для ответов с поиском."""
    r = r.get("train", r)
    if not r.get("question") or len(r.get("choices") or []) != 4:
        return None, None
    return None, {"kind": "rag_mc", "q": r["question"], "choices": r["choices"], "answer": "ABCD"[int(r["answer"])]}


CONVERT = {"mmlu_aux": (c_mmlu, 30000), "gsm8k": (c_gsm8k, 7500), "math": (c_math, 8000), "code0": (c_code, 7000), "code1": (c_code, 7000),
           "tools": (c_tools, 6000), "oasst": (c_oasst, 8000), "ru": (c_ru, 8000)}


def build(raw, root, names):
    guard = Guard()
    for name in ("exam_gsm8k", "exam_mmlu", "exam_heval", "exam_math500"):
        for r in rows(names[name]):
            guard.add_exam(r.get("question") or r.get("problem") or r.get("prompt") or "")
    os.makedirs(f"{root}/train", exist_ok=True)
    os.makedirs(f"{root}/seeds", exist_ok=True)
    report = {}
    for name, (fn, limit) in CONVERT.items():
        kept = seeds = dropped = 0
        with open(f"{root}/train/ready_{name}.jsonl", "w", encoding="utf-8") as tr, \
             open(f"{root}/seeds/{name}.jsonl", "w", encoding="utf-8") as sd:
            for r in rows(names[name]):
                rec, seed = fn(r)
                first = next((x["content"] for x in rec["messages"] if x["role"] == "user"), "") if rec \
                    else (seed or {}).get("q", "")
                if not first:
                    continue
                if not guard.ok(first):
                    dropped += 1
                    continue
                if rec:
                    tr.write(json.dumps({**rec, "src": name}, ensure_ascii=False) + "\n")
                    kept += 1
                if seed:
                    sd.write(json.dumps({**seed, "src": name}, ensure_ascii=False) + "\n")
                    seeds += 1
                if max(kept, seeds) >= limit:
                    break
        report[name] = {"ready": kept, "seeds": seeds, "dropped": dropped}
        print(name, report[name], flush=True)
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/workspace/zor-9b/data")
    ap.add_argument("--floor-gb", type=float, default=12)
    a = ap.parse_args()
    raw = f"{a.root}/raw"
    os.makedirs(raw, exist_ok=True)
    names = {}
    for name, (repo, path, _) in FILES.items():
        ext = ".jsonl.gz" if path.endswith(".jsonl.gz") else os.path.splitext(path)[1]
        names[name] = f"{raw}/{name}{ext}"
        download(HF.format(repo, path), names[name], int(a.floor_gb * 2 ** 30))
        print("есть", name, os.path.getsize(names[name]) >> 20, "МБ", flush=True)
    report = build(raw, a.root, names)
    with open(f"{a.root}/manifest.json", "w", encoding="utf-8") as f:
        json.dump({"sources": {k: {"repo": v[0], "path": v[1], "license": v[2]} for k, v in FILES.items()},
                   "counts": report}, f, ensure_ascii=False, indent=1)
    print("DATA_OK", flush=True)


if __name__ == "__main__":
    main()
