import subprocess,os,json,concurrent.futures as cf,urllib.request,re
N='/workspace/nox'; S=N+'/state/k1x_dl'; W=N+'/pkg_web'; PB=N+'/venv_pkg/bin'; G=N+'/pkg_git'; os.makedirs(G,exist_ok=True)
env=dict(os.environ,PATH=N+'/tools/node/bin:'+os.environ['PATH'])
def rec(*a): open(S+'/dl4_receipts.tsv','a').write('\t'.join(map(str,a))+'\n')
NPM=['@ag-ui/client','@ag-ui/core','@blocknote/core','@assistant-ui/react','boardgame-io','@cosmos.gl/graph','@dnd-kit/core','@excalidraw/excalidraw','file-type','@fontsource/doto','masonry-layout','@paper-design/shaders','@rive-app/canvas','@rjsf/core','@schedule-x/calendar','@shoelace-style/shoelace','@theatre/core','@huggingface/transformers','@vidstack/react','node-red']
def npm(n):
    r=subprocess.run(['nice','-n','19','npm','pack',n,'--silent','--pack-destination',W],capture_output=True,text=True,env=env,cwd=W,timeout=300)
    f=(r.stdout.strip().splitlines() or [''])[-1]; h=''
    if f and os.path.exists(os.path.join(W,f)): h=subprocess.run(['sha256sum',os.path.join(W,f)],capture_output=True,text=True).stdout[:16]
    lic=subprocess.run(['npm','view',n,'license','--silent'],capture_output=True,text=True,env=env,timeout=60).stdout.strip()[:40]
    rec('npm',n,f,h,lic,r.returncode,r.stderr[-60:].replace('\n',' '))
with cf.ThreadPoolExecutor(12) as ex: list(ex.map(npm,NPM))
PIP=['onnx-asr','piper-tts','lingua-language-detector','model2vec','ragas','vosk','feedparser','ruff','yt-dlp','opencv-python-headless','radicale','jupyterlab','jupyterlite-core','gradio','streamlit']
for p in PIP:
    r=subprocess.run(['nice','-n','19',PB+'/pip','install','-q','--disable-pip-version-check','-c',S+'/constraints.txt',p],capture_output=True,text=True,timeout=900)
    v=subprocess.run([PB+'/pip','show',p],capture_output=True,text=True).stdout; ver=re.search(r'Version: (\S+)',v); lic=re.search(r'License[^:]*: (.*)',v)
    rec('pip',p,ver.group(1) if ver else 'MISSING',lic.group(1)[:40] if lic else '?',r.returncode,r.stderr[-60:].replace('\n',' '))
for u in ['https://github.com/ggml-org/whisper.cpp','https://github.com/comfyanonymous/ComfyUI']:
    n=os.path.basename(u)
    if not os.path.isdir(G+'/'+n):
        r=subprocess.run(['git','clone','-q','--depth','1',u,G+'/'+n],capture_output=True,text=True,timeout=600)
    c=subprocess.run(['git','-C',G+'/'+n,'rev-parse','--short','HEAD'],capture_output=True,text=True).stdout.strip()
    rec('git',n,c,'', '',0 if c else 1,'')
try:
    a=json.load(urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/jgm/pandoc/releases/latest',headers={'User-Agent':'k1x'}),timeout=30))
    asset=[x for x in a['assets'] if re.search(r'linux-amd64\.tar\.gz$',x['name'])][0]
    out=N+'/pkg/pandoc_'+asset['name']; os.makedirs(N+'/pkg',exist_ok=True)
    subprocess.call(['curl','-sL','-o',out,asset['browser_download_url']]); h=subprocess.run(['sha256sum',out],capture_output=True,text=True).stdout[:16]
    rec('gh','pandoc',a['tag_name'],h,'GPL-2.0',0,asset['name'])
except Exception as e: rec('gh','pandoc','FAIL','','',1,str(e)[:60])
open(S+'/dl4_done','w').write('done')
