import subprocess, math, os
from PIL import Image, ImageFilter, ImageChops
D='/home/claude/design/next/dune_art/dune'
for name,sc,w,h in [('hall',7,960,540),('vault',11,640,480),('reactor',12,640,480)]:
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','15','-i','-','-vf','minterpolate=fps=30:mi_mode=blend','-c:v','libx264','-crf','27','-pix_fmt','yuv420p','-movflags','+faststart',name+'.mp4'],stdin=subprocess.PIPE)
    for i in range(75):
        env=dict(os.environ,DOLLY=str(0.07*(1-math.cos(2*math.pi*i/75))))
        subprocess.run([D,str(sc),'3',str(w),str(h),'0',name+'.ppm'],check=True,env=env)
        g=Image.open(name+'.ppm').convert('L')
        m=g.point(lambda v:0 if v<205 else min(255,(v-205)*12))
        m=ImageChops.lighter(m,m.filter(ImageFilter.GaussianBlur(w/45)).point(lambda v:int(v*(.8+.6*math.sin(6.283*i/25)**2))))
        a=Image.merge('RGB',(g.point(lambda v:min(255,int(v*1.05)+25)),g.point(lambda v:int(v*.68)+12),g.point(lambda v:int(v*.32))))
        p.stdin.write(Image.composite(a,g.convert('RGB'),m).tobytes())
    p.stdin.close(); p.wait(); os.remove(name+'.ppm'); print(name,os.path.getsize(name+'.mp4'),flush=True)
