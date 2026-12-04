"""Twenty fixed independent M-skill probes, using new RU/ES examples and mathematical oracles."""
import hashlib
import itertools
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"snapshot"/"deploy"/"razum"))
import abilities_reason as A
import abilities_reason2 as B
import abilities_plan as P

observations=[]

class Independent(unittest.TestCase):
    def record(self,skills,inputs,actual,expected):
        observations.append({"test":self.id(),"skills":skills,"input":inputs,"actual":actual,"expected":expected})

    def test_01_M011_exact_decimal(self):
        text="(2,75 × 4 − 1) ÷ 5"
        actual=str(A.calc(text));self.record(["M011"],text,actual,"2");self.assertEqual(actual,"2")

    def test_02_M003_cancelled_error(self):
        steps=["9 × 7 = 64","64 - 1 = 63"]
        r=A.first_wrong_step(steps)
        self.record(["M003"],steps,{"index":r["index"],"fix":str(r["fix"])},{"index":0,"fix":"63"})
        self.assertEqual((r["index"],r["fix"]),(0,63))

    def test_03_M012_units(self):
        inputs=[(1.9,"kg"),(450,"g")]
        r=A.qsum(inputs,"g")
        self.record(["M012"],inputs,str(r),"2350");self.assertEqual(r,2350)
        with self.assertRaises(A.DimensionError):A.qsum([(3,"m"),(6,"kg")],"m")

    def test_04_M010_finite_domain_and_contradiction(self):
        r=B.solve_domains({"cajas":range(9),"paquetes":range(9)},["3*cajas+2*paquetes==17","cajas<paquetes"])
        truth=[{"cajas":x,"paquetes":y} for x in range(9) for y in range(9) if 3*x+2*y==17 and x<y]
        bad=B.solve_domains({"ящики":range(9),"пакеты":range(9)},["ящики+пакеты==7","ящики+пакеты==8"])
        self.record(["M010"],["3*cajas+2*paquetes=17, cajas<paquetes","ящики+пакеты=7 and =8"],[r,bad],truth)
        self.assertTrue(r["sat"] and r["model"] in truth and not bad["sat"])

    def test_05_M010_truth_table_and_renaming(self):
        rng=random.Random(20261204)
        for k in range(80):
            clauses=[[rng.choice([-1,1])*rng.randrange(1,5) for _ in range(rng.randrange(1,5))] for __ in range(rng.randrange(1,9))]
            truth=any(all(any(bits[abs(l)-1]==(l>0) for l in c) for c in clauses) for bits in itertools.product((False,True),repeat=4))
            rename={1:5,2:7,3:11,4:13}
            changed=[[(1 if l>0 else -1)*rename[abs(l)] for l in c] for c in reversed(clauses)]
            for variant in (clauses,changed):
                self.assertEqual(B.dpll(variant)["sat"],truth,variant)
        self.record(["M010"],{"seed":20261204,"formulas":80,"permutations":2},"160 truth-table agreements","160 truth-table agreements")

    def test_06_M014_intervention(self):
        graph=B.CausalGraph({"сырьё":8,"calor":3,"merma":(["сырьё","calor"],lambda x,y:x-y),
                            "entregado":(["merma"],lambda n:2*n),"archivo":"ok"})
        r=graph.evaluate({"calor":1})
        expected={"сырьё":8,"calor":1,"merma":7,"entregado":14,"archivo":"ok"}
        self.record(["M014"],{"intervention":{"calor":1}},r,expected);self.assertEqual(r,expected)

    def test_07_M014_descendants(self):
        g=B.CausalGraph({"semilla":2,"tallo":(["semilla"],lambda a:a+1),
                        "fruto":(["tallo"],lambda a:a*3),"отдельно":5})
        expected=["fruto","tallo"]
        try:r=g.descendants("semilla")
        except Exception as e:
            self.record(["M014"],"descendants semilla",type(e).__name__,expected);raise
        self.record(["M014"],"descendants semilla",r,expected);self.assertEqual(r,expected)

    def test_08_M004_preserve_underdetermined(self):
        g=B.HypTree({"red":{"ping":"нет"},"corte":{"corriente":"нет"},"cache":{"ping":"да"}})
        alive=g.observe("ping","нет")
        self.record(["M004"],{"observation":{"ping":"нет"}},alive,["corte","red"])
        self.assertEqual(alive,["corte","red"])

    def test_09_M006_order_and_conflict(self):
        rows=[{"masa_g":27000,"firma":"Ana"},{"masa_g":27000,"firma":"Ana"},{"masa_g":99}]
        r=B.consistency(rows)
        expected=["firma","masa_g"]
        self.record(["M006"],rows,r,{"needs_review":expected,"final_ok":False})
        self.assertEqual(r["needs_review"],expected);self.assertFalse(r["final_ok"])
        self.assertEqual(r,B.consistency(list(reversed(rows))))

    def test_10_M006_no_evidence(self):
        r=B.consistency([])
        self.record(["M006"],[],r,{"final_ok":False})
        self.assertFalse(r["final_ok"],"zero candidate passes provide no agreement evidence")

    def test_11_M025_ru_es_question_drift(self):
        fixtures=[("Через сколько дней будет готов отчёт?","Цена составляет 280 евро."),
                  ("¿Cuándo estará listo el informe?","El precio es 280 euros.")]
        results=[A.question_drift(q,a) for q,a in fixtures]
        self.record(["M025"],fixtures,results,[False,False])
        self.assertEqual([r["ok"] for r in results],[False,False])

    def test_12_M039_ru_es_atomic_claims(self):
        examples=[("Лусия передала файл и Пабло подписал квитанцию",["Лусия передала файл"]),
                  ("Lucía entregó el archivo y Pablo firmó el recibo",["Lucía entregó el archivo"])]
        r=[A.atomize(s,v) for s,v in examples]
        observed=[[v["status"] for v in x] for x in r]
        self.record(["M039"],examples,r,[["accepted","open"],["accepted","open"]])
        self.assertEqual(observed,[["accepted","open"],["accepted","open"]])

    def test_13_M071_rollback_preserves_real_sentinel(self):
        p=P.PlanState();p.run("metadata",{"etiqueta":"<нет>","dato":17})
        p.run("fallo",{"etiqueta":"otro"},ok=False)
        expected={"etiqueta":"<нет>","dato":17}
        self.record(["M071"],{"existing":expected,"failed_write":{"etiqueta":"otro"}},p.state,expected)
        self.assertEqual(p.state,expected)

    def test_14_M072_revised_unknown_answer(self):
        p=P.BranchPlan("permiso",{"sí":["enviar"],"no":["archivar"]})
        p.deliver("sí");r=p.deliver("pendiente")
        self.record(["M072"],["sí","pendiente"],{"returned":r,"retained_active":p.active},{"retained_active":None})
        self.assertIsNone(p.active,"new unresolved answer must invalidate previous active branch")

    def test_15_M073_missing_precondition(self):
        steps=[{"name":"enviar","needs":["presupuesto","firma"]},{"name":"проверить","needs":["presupuesto"]}]
        r=P.ready_steps(steps,["presupuesto"])
        self.record(["M073"],steps,r,["deferred","ready"])
        self.assertEqual([x["state"] for x in r],["deferred","ready"]);self.assertEqual(r[0]["missing"],["firma"])

    def test_16_M079_unexpected_actual_cost(self):
        r=P.cost_variance({"эскиз":2,"сборка":3},{"эскиз":2,"сборка":3,"повтор":7})
        self.record(["M079"],{"forecast":{"эскиз":2,"сборка":3},"actual":{"эскиз":2,"сборка":3,"повтор":7}},r,{"total_delta":7,"overrun_source":"повтор"})
        self.assertEqual((r["total_delta"],r["overrun_source"]),(7,"повтор"))

    def test_17_M080_plan_order(self):
        plan=[{"step":"publicar","uses":["firma"],"makes":["versión"]},{"step":"подписать","uses":["clave"],"makes":["firma"]}]
        r=P.review_order(plan)
        self.record(["M080"],plan,r,{"ok":False,"issues":2})
        self.assertFalse(r["ok"]);self.assertEqual(len(r["issues"]),2)

    def test_18_M082_timezone(self):
        r=P.deadline_display("2026-12-03T19:30:00Z","Europe/Madrid")
        self.record(["M082"],["2026-12-03T19:30:00Z","Europe/Madrid"],r,"2026-12-03T20:30:00+01:00")
        self.assertEqual(r,"2026-12-03T20:30:00+01:00")

    def test_19_M092_graph_permutation(self):
        tasks={"макет":(3,[]),"datos":(5,[]),"firma":(2,["datos"]),"публикация":(4,["макет","firma"])}
        expected={"макет":(0,3),"datos":(0,5),"firma":(5,7),"публикация":(7,11)}
        r=P.schedule(tasks)
        self.record(["M092"],tasks,r,expected)
        self.assertEqual(r,expected);self.assertEqual(P.schedule(dict(reversed(list(tasks.items())))),expected)

    def test_20_M093_single_model_exceeds_capacity(self):
        r=P.resource_plan({"local-modelo":(65,7)},capacity=48,switch_cost=2)
        self.record(["M093"],{"models":{"local-modelo":[65,7]},"capacity":48},r,"blocked or conflict when an individual model cannot fit")
        self.assertTrue(r.get("conflict") or r.get("mode") not in ("parallel","sequential"),
                        "sequential execution still cannot fit a 65-unit model in 48")

if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Independent))
    out={"n":result.testsRun,"passed":result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),
         "failures":[{"id":t.id(),"error":e} for t,e in result.failures],
         "errors":[{"id":t.id(),"error":e} for t,e in result.errors],"observations":observations,
         "upstream":"e4c59c948cceedc5abad94d82fe877d3daf7f22b","model_weights_used":False}
    trace_metadata=[]
    for record in out["failures"]+out["errors"]:
        original=record["error"]
        if len(original)>4000:
            trace_metadata.append({"test":record["id"],"sha256":hashlib.sha256(original.encode()).hexdigest(),"original_chars":len(original)})
            record["error"]=original[:2000]+"\n[traceback shortened]\n"+original[-1000:]
    if trace_metadata: out["trace_truncation"]=trace_metadata
    Path(__file__).with_name("independent_reason_plan.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
    sys.exit(0 if result.wasSuccessful() else 1)
