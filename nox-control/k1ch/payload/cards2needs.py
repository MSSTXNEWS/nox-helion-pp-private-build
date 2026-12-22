import json,os,re,sys
root=os.environ.get("NOX_ROOT","/workspace/nox"); nd=os.path.join(root,"staging","needs"); os.makedirs(nd,exist_ok=True)
src=sys.argv[1]; d=json.load(open(src,encoding="utf-8")); cards=d["cards"]
WEBK=re.compile(r"веб|web|экран|интерфейс|меню|карточ|дизайн|ui\b|панел|страниц|чат|мобил|кино|студи|навигац",re.I)
PAUSE=re.compile(r"персон|AGORA|PAU-|Concordia|XENOGENESIS|цифров\w+ личност",re.I)
n=w=o=p=0
for c in cards:
    t=(c.get("title") or "")+" "+(c.get("category") or "")
    cid=re.sub(r"[^\w.-]","_",str(c["id"]))
    if PAUSE.search(t): p+=1; continue
    web = c.get("origin")=="WEB_WOW_NEW_80" or bool(WEBK.search(t))
    need={"id":"CARD-"+cid,"kind":"html" if web else "plan","title":c.get("title"),"category":c.get("category"),
      "priority":c.get("priority"),"acceptance":c.get("acceptance"),"steps":c.get("steps"),"mechanism":c.get("specific_mechanism"),
      "target":("web/generated/cards/%s.html"%cid) if web else ("ops/generated/cards/%s.md"%cid),
      "style":"графит + янтарь, без неона и бирюзы, без внешних ссылок, адаптив 390px, один файл; нет данных -> писать «Нет данных»" if web else "краткий проверяемый план реализации: файлы, шаги, критерий приёмки; без выдумок"}
    fp=os.path.join(nd,"CARD-%s.json"%cid)
    if not os.path.exists(fp): json.dump(need,open(fp,"w",encoding="utf-8"),ensure_ascii=False)
    n+=1; w+=web; o+=(not web)
print(json.dumps({"cards":len(cards),"needs_written":n,"web":w,"plan":o,"paused_skipped":p},ensure_ascii=False))
