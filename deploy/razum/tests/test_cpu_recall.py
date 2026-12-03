"""Original Russian/Spanish retrieval probes using the pinned INT8 weights (opt in)."""
import json
import os
from pathlib import Path
import platform
import re
import statistics
import sys
import time
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cpu_recall

PASSAGES = {
    "backup":"Las copias de seguridad del archivo se hacen los domingos.",
    "receipt":"Los recibos de compra se guardan en la carpeta verde.",
    "battery":"La batería del sensor se cambia al inicio del invierno.",
    "printer":"La impresora del piso alto usa tinta azul.",
    "flower":"La planta del balcón necesita agua al atardecer.",
    "gate":"Ключ от ворот передали ночному дежурному.",
    "parcel":"Посылку можно забрать на почте до пятницы.",
    "museum":"Музей закрывается по понедельникам.",
    "train":"Утренний поезд отправляется с третьей платформы.",
    "sync":"Sin red, el teléfono guarda los cambios y los sincroniza al reconectarse.",
    "weight_a":"Для большого груза назначили предел 27 килограммов.",
    "weight_b":"Для малого груза назначили предел 27 граммов.",
}
QUERIES = [
    ("Когда делают запасную копию архива?","backup"),
    ("Где лежат чеки после покупки?","receipt"),
    ("В какое время года заменить источник питания датчика?","battery"),
    ("Какого цвета чернила у принтера наверху?","printer"),
    ("¿Quién tiene la llave de la entrada?","gate"),
    ("¿Hasta cuándo se recoge el paquete postal?","parcel"),
    ("¿Qué día no abre la exposición del museo?","museum"),
    ("¿Desde qué andén sale el tren de la mañana?","train"),
    ("¿A qué hora regamos la planta del balcón?","flower"),
    ("Как телефон сохраняет правки, когда нет Интернета?","sync"),
    ("Какой предел для малого груза?","weight_b"),
    ("¿Qué carga admite veintisiete kilogramos?","weight_a"),
]


def words(s):
    return set(re.findall(r"[^\W_]+",s.casefold()))


def benchmark():
    import onnxruntime
    import tokenizers
    rows = [{"id":k,"text":v} for k,v in PASSAGES.items()]
    start = time.perf_counter()
    cpu_recall._session(cpu_recall.model_dir())
    load_ms = 1000*(time.perf_counter()-start)
    selected = []
    for query, label in QUERIES:
        toks=words(query)
        def literal(k):
            source=words(PASSAGES[k])
            return len(source&toks)/len(source|toks)
        lex=sorted(PASSAGES, key=lambda k:(-literal(k),k))
        start=time.perf_counter()
        res=cpu_recall.rank(query,rows,limit=len(rows))
        elapsed=1000*(time.perf_counter()-start)
        if res["status"]!="ranked":
            raise RuntimeError(res["status"])
        order=[r["id"] for r in res["hits"]]
        selected.append({"query":query,"expected":label,"literal":lex.index(label)+1,"e5":order.index(label)+1,
                         "e5_first":order[0],"ms":round(elapsed,3)})
    times=sorted(r["ms"] for r in selected)
    return {"heldout_from_training": "original local probe; training overlap unknown", "corpus_count":len(rows),
            "queries":len(selected),"top1":{k:sum(r[k]==1 for r in selected) for k in ("literal","e5")},
            "top3":{k:sum(r[k]<=3 for r in selected) for k in ("literal","e5")},
            "weights_checked_and_session_ms":round(load_ms,3),"warm_p50_ms":round(statistics.median(times),3),
            "warm_p95_ms":times[-1],"threads":1,"onnxruntime":onnxruntime.__version__,
            "tokenizers":tokenizers.__version__,"cpu":platform.machine(),"rows":selected}


class RecallTests(unittest.TestCase):
    def test_bounds_before_load(self):
        self.assertEqual(cpu_recall.rank("",[])["status"],"input_out_of_bounds")
        self.assertEqual(cpu_recall.rank("x",[{}]*65)["status"],"input_out_of_bounds")

    @unittest.skipUnless(os.getenv("NOX_TEST_RECALL_REAL")=="1","explicit real-weight test")
    def test_retrieval_and_no_ambiguous_ids_or_silent_truncation(self):
        rows=[{"id":"backup","text":PASSAGES["backup"]},{"id":"museum","text":PASSAGES["museum"]}]
        self.assertEqual(cpu_recall.rank("Где хранятся резервные копии?",rows)["hits"][0]["id"],"backup")
        self.assertEqual(cpu_recall.rank("музей",rows+rows)["status"],"invalid_record_ids")
        result=cpu_recall.rank("музей",rows+[{"id":"large","text":"аб "*2100}])
        self.assertEqual(result["skipped"],1)
        self.assertFalse(result["authoritative"])
        self.assertNotIn("text",result["hits"][0])


if __name__=="__main__":
    if "--benchmark" in sys.argv:
        print(json.dumps(benchmark(),ensure_ascii=False,indent=2))
    else:
        unittest.main()
