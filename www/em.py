import subprocess
from PIL import Image, ImageFilter, ImageChops
def art(name,i,w=480,h=360):
    subprocess.run(['/home/claude/design/next/dune_art/dune','13',str(i),str(w*13//10),str(h*13//10),'0','/tmp/e.ppm'],check=True)
    g=Image.open('/tmp/e.ppm').resize((w,h),Image.LANCZOS).convert('L'); g.save(name+'.jpg',quality=86)
    m=g.point(lambda v:0 if v<205 else min(255,(v-205)*12)); m=ImageChops.lighter(m,m.filter(ImageFilter.GaussianBlur(w/60)))
    a=Image.new('RGBA',(w,h),(255,255,255,0)); a.putalpha(m); a.save(name+'.png')
N='services dispatch downloads install training mind projects board universe cinema books atelier council music voice studios2 tasks2 new roles worlds'.split()
for i,n in enumerate(N,1): art('e_'+n,i)
c=Image.new('RGB',(5*480,4*360))
for k,n in enumerate(N): c.paste(Image.open('e_'+n+'.jpg'),((k%5)*480,(k//5)*360))
c.resize((1600,960)).save('emb.png')
# soften the lit doorway: darker base under the light, light fades downwards
ramp=Image.linear_gradient('L').resize((480,360)).point(lambda v:int(240-v*.55))
for n in N:
    g=Image.open('e_'+n+'.jpg').convert('L'); a=Image.open('e_'+n+'.png').split()[3]
    hard=g.point(lambda v:255 if v>205 else 0)
    Image.composite(g.point(lambda v:int(v*.22)),g,hard).save('e_'+n+'.jpg',quality=86)
    o=Image.new('RGBA',(480,360),(255,255,255,0)); o.putalpha(ImageChops.multiply(a,ramp)); o.save('e_'+n+'.png')
