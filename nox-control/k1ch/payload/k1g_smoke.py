import json,base64,subprocess,hashlib,urllib.request,time,os,sys
U='http://127.0.0.1:8510'; ST='/workspace/nox/state/k1g'; R={}
def post(path,obj=None,raw=None,t=280):
    d=raw if raw is not None else json.dumps(obj).encode()
    rq=urllib.request.Request(U+path,data=d,headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(rq,timeout=t) as r: return r.status,json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code,json.loads(e.read() or b'{}')
def rb(name): return hashlib.sha256(open(ST+'/media_out/'+name,'rb').read()).hexdigest()
img=open('/workspace/nox/ComfyUI/input/example.png','rb').read(); b64=base64.b64encode(img).decode()
from PIL import Image; R['example_size']=Image.open('/workspace/nox/ComfyUI/input/example.png').size
for k,p,o in (('upscale','/upscale',{'image_b64':b64}),('segment','/segment',{'image_b64':b64})):
    t=time.time(); c,j=post(p,o); j['http']=c; j['sec']=round(time.time()-t,1)
    if j.get('file'): j['readback_sha_ok']= rb(j['file'])==j['sha256']
    R[k]=j; json.dump(R,open(ST+'/smoke1.json','w'))
subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','sine=frequency=220:duration=8','-f','lavfi','-i','sine=frequency=880:duration=8','-filter_complex','amix=inputs=2,volume=2','-ar','44100',ST+'/smoke_mix.wav'],check=True)
a=base64.b64encode(open(ST+'/smoke_mix.wav','rb').read()).decode()
t=time.time(); c,j=post('/stems',{'audio_b64':a}); j['http']=c; j['sec']=round(time.time()-t,1)
if c==200: j['readback_sha_ok']=all(rb(v['file'])==v['sha256'] for v in j['stems'].values())
R['stems']=j; json.dump(R,open(ST+'/smoke1.json','w'))
subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc=size=640x360:rate=25:duration=10','-f','lavfi','-i','sine=frequency=440:duration=10','-c:v','libx264','-c:a','aac','-shortest',ST+'/smoke_src.mp4'],check=True)
c,j=post('/upload?name=smoke_src.mp4',raw=open(ST+'/smoke_src.mp4','rb').read()); R['upload']=dict(http=c,**j)
edl={'source':'smoke_src.mp4','duration':6,'clips':[{'track':'V1','in':1,'out':4},{'track':'V1','in':6,'out':9}],'subtitles':[{'s':0.5,'e':2.5,'t':'NOX smoke один'},{'s':3.2,'e':5.5,'t':'NOX smoke два'}]}
t=time.time(); c,j=post('/video',{'edl':edl}); j['http']=c; j['sec']=round(time.time()-t,1)
if c==200:
    j['readback_sha_ok']=rb(j['file'])==j['sha256']
    j['ffprobe']=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,duration','-of','csv=p=0',ST+'/media_out/'+j['file']],capture_output=True,text=True).stdout.strip()
R['video']=j; R['done']=True; json.dump(R,open(ST+'/smoke1.json','w'),ensure_ascii=False)
