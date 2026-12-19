import json,time,os,traceback,hashlib
N='/workspace/nox'; C=N+'/models/rag_k1v'; os.makedirs(C,exist_ok=True); OUT=N+'/state/voice_smoke'
os.environ['HF_HOME']=C+'/hf'
R={'ts':int(time.time()),'tests':{}}
docs=['The cat sleeps on the sofa.','Quantum entanglement links particles.','Borscht recipe: beets, cabbage, meat.']
q='what is particle entanglement'
def top(sc): return max(range(len(sc)),key=lambda i:sc[i])
def fe():
    from fastembed import TextEmbedding
    m=TextEmbedding('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',cache_dir=C+'/fastembed')
    import numpy as np
    d=np.array(list(m.embed(docs))); qv=np.array(list(m.embed([q])))[0]
    s=(d@qv).tolist(); return {'dim':len(qv),'top':top(s),'ok':top(s)==1}
def m2v():
    from model2vec import StaticModel
    m=StaticModel.from_pretrained('minishlab/potion-multilingual-128M')
    import numpy as np
    d=m.encode(docs); qv=m.encode([q])[0]; s=(d@qv/(np.linalg.norm(d,axis=1)*np.linalg.norm(qv))).tolist()
    return {'dim':len(qv),'top':top(s),'ok':top(s)==1}
def fr():
    from flashrank import Ranker,RerankRequest
    r=Ranker(model_name='ms-marco-MiniLM-L-12-v2',cache_dir=C+'/flashrank')
    out=r.rerank(RerankRequest(query=q,passages=[{'id':i,'text':t} for i,t in enumerate(docs)]))
    return {'top':out[0]['id'],'ok':out[0]['id']==1}
def bm():
    import bm25s
    r=bm25s.BM25(); r.index(bm25s.tokenize(docs)); res,sc=r.retrieve(bm25s.tokenize('запутанность частиц'),k=1)
    return {'top':int(res[0][0]),'ok':int(res[0][0])==1}
for n,f in [('fastembed_minilm_multi',fe),('flashrank_minilm',fr)]:
    s=time.time()
    try: r=f(); R['tests'][n]={'status':'PASS' if r.get('ok') else 'FAIL_QUALITY','res':r,'sec':round(time.time()-s,1)}
    except Exception as e: R['tests'][n]={'status':'FAIL','err':repr(e)[:250],'tb':traceback.format_exc()[-300:]}
    json.dump(R,open(OUT+'/rag_smoke2.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(R,ensure_ascii=False)[:4500])
