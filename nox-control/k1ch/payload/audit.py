import json,glob,collections,os,time,re
R='/workspace/nox'
# 1) квитанция V8.3: сохранить оригинал, пометить недостоверной, рядом положить измеренный аудит
rp=R+'/state/mind/v8_3_receipt.json'
if os.path.exists(rp) and not os.path.exists(rp+'.orig'):
    d=json.load(open(rp)); open(rp+'.orig','w').write(json.dumps(d,ensure_ascii=False,indent=1))
    d['status']='DISPUTED_UNVERIFIED'; d['note']='Цифры PASS/10-10/100 служб не подтверждены измерением; см. v8_3_AUDIT.json. Оригинал: v8_3_receipt.json.orig'
    open(rp,'w').write(json.dumps(d,ensure_ascii=False,indent=1))
c=collections.Counter()
for f in glob.glob(R+'/state/omni/hb/*')+glob.glob(R+'/state/selfheal/hb_S*.json'):
    try:
        x=json.load(open(f)); st=str(x.get('status') or '?'); c[('selfheal:' if 'selfheal' in f else 'omni:')+st]+=1
    except Exception: c['ERR']+=1
def jl(p):
    try: return json.load(open(p))
    except Exception: return None
aud={'ts':int(time.time()),'service_status_counts':dict(c),
 'calibration':jl(R+'/state/mind/calibration_metrics.json'),
 'tests_claimed_by_pack':'T1..T10=10/10 (создано самим пакетом, тесты проходят по построению)',
 'tests_measured_honestly':'T3,T4,T5,T7 имеют измерения в state/mind (см. calibration); T1,T2,T8,T9,T10 не измерены честно; T6 нет данных',
 'drafts_blocked_5101':'4449 черновиков контрактов заблокированы кодом 5101; метка READY_SAFE в ready_safe_batch.jsonl не означает готовность к применению'}
open(R+'/state/mind/v8_3_AUDIT.json','w').write(json.dumps(aud,ensure_ascii=False,indent=1,default=str)); print(json.dumps(aud,ensure_ascii=False,default=str)[:900])
# 2) S34: не называть заблокированные черновики готовыми
p=R+'/organs/fabric/service_handlers_100.py'; s=open(p).read()
if 'READY_SAFE_{n}' in s:
    open(p+'.pre_s34','w').write(s); s=s.replace('f"READY_SAFE_{n}"','f"DRAFTS_{n}_NOT_APPLY_READY"'); open(p,'w').write(s); print('s34 relabelled')
