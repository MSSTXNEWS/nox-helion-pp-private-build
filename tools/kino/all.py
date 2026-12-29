import subprocess,glob,os
from PIL import Image,ImageFilter,ImageChops
import pathlib
R=str(pathlib.Path(__file__).resolve().parents[2]/'vendor/pics')
# имя обложки: (зерно, тип сцены)
M={'home':(3,4),'studios':(12,3),'chat':(21,3),'research':(5,1),'docs':(11,1),'consilium':(7,4),'board':(8,2),'memory':(16,1),'notes':(26,1),'projects':(10,2),'training':(13,0),'dispatcher':(14,2),'writer':(19,1),'video':(9,4),'translate':(17,0),'photo':(18,3),'music':(20,0),'voice':(23,3),'code':(24,2),'studio':(25,0),'legal':(31,1)}
for n,(s,t) in M.items():
    subprocess.run([str(pathlib.Path(__file__).parent/'r'),str(s),str(t),'o.ppm','1920','1200'],check=True)
    im=Image.open('o.ppm').convert('RGB')
    small=im.resize((480,300),Image.BILINEAR).point(lambda v:max(0,v-170)*3).filter(ImageFilter.GaussianBlur(9)).resize(im.size,Image.BILINEAR)
    im=ImageChops.screen(im,small.point(lambda v:int(v*.45)))
    im=im.filter(ImageFilter.UnsharpMask(1.2,60,2))
    im.save(f'{R}/{n}.webp',quality=90,method=4)
S=Image.new('RGB',(1920,7*200*1 if False else 1400),'black')
for i,n in enumerate(M): S.paste(Image.open(f'{R}/{n}.webp').resize((320,200),Image.LANCZOS),((i%6)*320,(i//6)*200))
S.crop((0,0,1920,800)).save('all.jpg',quality=92)
