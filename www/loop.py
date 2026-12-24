import subprocess, os
from PIL import Image, ImageFilter
D='/home/claude/design/next/dune_art/dune'; N=90
for name,sc,w,h,depth in [('hall',7,960,540,.34),('vault',11,640,480,.3),('reactor',12,640,480,.3)]:
    F=[]
    for i in range(N):
        subprocess.run([D,str(sc),'3',str(w),str(h),'0',f'/tmp/{name}.ppm'],check=True,env=dict(os.environ,DOLLY=str(depth*i/N)))
        g=Image.open(f'/tmp/{name}.ppm').convert('L')
        m=g.point(lambda v:0 if v<205 else min(255,(v-205)*12)); m=Image.fromarray(__import__('numpy').array(m))
        m=__import__('PIL.ImageChops').ImageChops.lighter(m,m.filter(ImageFilter.GaussianBlur(w/45)))
        a=Image.merge('RGB',(g.point(lambda v:min(255,int(v*1.05)+25)),g.point(lambda v:int(v*.68)+12),g.point(lambda v:int(v*.32))))
        F.append(Image.composite(a,g.convert('RGB'),m))
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','15','-i','-','-vf','fps=30','-c:v','libx264','-crf','28','-pix_fmt','yuv420p','-movflags','+faststart',name+'.mp4'],stdin=subprocess.PIPE)
    for i in range(N):   # camera only moves forward; two copies half a cycle apart hide the restart
        k=abs(2*i/N-1); p.stdin.write(Image.blend(F[i],F[(i+N//2)%N],k).tobytes())
    p.stdin.close(); p.wait(); print(name,os.path.getsize(name+'.mp4'),flush=True)
