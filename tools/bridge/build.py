import json,pathlib
d=pathlib.Path(__file__).parent; r=d.parent.parent
h=(d/'page.html').read_text()
def js(s): return s.replace('</script','<\\/script')
adv=json.load(open(r/'data/advisors_free.json'))
adv={'providers':[{k:p.get(k) for k in ('name','model','trains_on_data')} for p in adv['providers']]}
h=h.replace('/*GSCSS*/',(r/'vendor/gridstack/gridstack.min.css').read_text()).replace('/*GSJS*/',js((r/'vendor/gridstack/gridstack-all.js').read_text())).replace('/*ADV*/',js(json.dumps(adv,ensure_ascii=False))).replace('/*APP*/',js((d/'app.js').read_text()))
(r/'apps/bridge/index.html').write_text(h); pathlib.Path('/mnt/user-data/outputs/NOX_Мостик.html').write_text(h); print(len(h))
