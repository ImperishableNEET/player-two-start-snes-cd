import os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np, random, math
random.seed(23)
def canvas(w,h):
 global im,d
 im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
def pack():
 a=np.array(im,dtype=np.uint16)
 return np.where(a[:,:,3]<128,32768,(a[:,:,0]>>3)|(a[:,:,1]>>3<<5)|(a[:,:,2]>>3<<10)).astype('<u2').tobytes()
def text(x,y,t,size,fill,face='consolab',anchor='mm',stroke=0):
 font_name=Path(os.environ['WINDIR'])/'Fonts'/(face+'.ttf') if 'WINDIR' in os.environ else Path(face+'.ttf')
 try:
  font=ImageFont.truetype(str(font_name),size)
 except OSError:
  font=ImageFont.load_default(size=size)
 d.text((x,y),t,fill,font=font,anchor=anchor,stroke_width=stroke,stroke_fill='#251e50')
def gradient(y1,y2,a,b):
 for i in range(y1,y2):
  f=(i-y1)/(y2-y1)
  d.line((0,i,255,i),tuple(int(u*(1-f)+v*f) for u,v in zip(bytes.fromhex(a),bytes.fromhex(b))))
def sky():
 canvas(256,224)
 gradient(0,73,'25266b','b56199');gradient(73,150,'b56199','ffbd72')
 gradient(150,224,'e46777','322960')
 for i in range(72):
  x=random.randrange(256);y=random.randrange(82)
  d.point((x,y),'#ffc4ad')
  if i%9==0:
   d.line((x-1,y,x+1,y),'#ffced7');d.line((x,y-1,x,y+1),'#fff8df')
 d.ellipse((152,89,208,145),'#fff4ba')
 for i in range(9):
  x=random.randrange(256);y=random.randrange(75,140)
  d.polygon([(x-30,y),(x+12,y-2),(x+23,y-4),(x+25,y-2),(x+44,y)],'#ffab89')
 for i in range(290):
  y=random.randrange(151,224);x=random.randrange(256)
  d.line((x,y,x+random.randrange(2,19),y),random.choice(['#ffa279','#ffd387']) if abs(x-180)<(y-130)*.43 else random.choice(['#c65983','#713e79']))
 for z,color in enumerate(['#cc627c','#934478','#542f69']):
  for x in range(-10,280,16):
   h=random.randint(2,22)+max(0,100-abs(x-25))//5
   if abs(x-180)<36:h//=4
   y=149+z*4
   d.polygon([(x-30,y),(x-9,y-h//2),(x,y-h),(x+6,y-h+2),(x+12,y-h//2),(x+38,y)],color)
 return pack()
def coast():
 canvas(256,118)
 for i in range(36):
  x=random.randrange(-12,260);h=int(5+39*math.exp(-((x-58)/40)**2)+16*math.sin(x/53)**4)
  y=94-h+random.randint(-7,7);w=random.randrange(4,15)
  d.polygon([(x-w,95),(x-w+3,y+6),(x,y),(x+w,y+4),(x+w+4,95)],'#231e4b')
  d.polygon([(x,y),(x+w,y+4),(x+w+4,90),(x+w-5,y+6)],'#503063')
  d.line((x,y,x+w,y+4),'#f07c70')
 for x in range(12,107,6):
  y=51+int((x-60)**2/80)+random.randrange(8)
  d.rectangle((x,y,x+6,y+16),'#211f4a');d.polygon([(x-1,y),(x+3,y-5),(x+7,y)],'#542858')
  for j in range(2):d.rectangle((x+j*3+1,y+3,x+j*3+1,y+4),'#ffbd70')
 d.polygon([(48,55),(52,16),(62,16),(68,55)],'#342355')
 for y in range(18,53):
  x=62+(y-16)//7
  d.line((x-6,y,x,y),'#ffb67c' if (y//8)%2 else '#ca4260')
 d.rectangle((48,15,66,18),'#201f46');d.rectangle((51,7,63,14),'#241e4a')
 d.rectangle((53,8,61,13),'#fff7ac');d.line((57,0,57,6),'#251f44')
 d.polygon([(48,7),(57,2),(66,7)],'#722853')
 for i in range(45):
  x=random.randrange(5,100);y=random.randrange(95,112)
  d.line((x,y,x+random.randrange(2,12),y),'#403068')
 return pack()
def plane(col):
 canvas(40,24)
 for pts,c in [
 ([(1,5),(6,5),(10,11),(24,8),(32,9),(36,13),(32,17),(16,17),(2,12)],col),
 ([(14,10),(18,5),(24,5),(28,10)],'#a1eff2'),
 ([(4,13),(32,14),(32,16),(18,18)],'#fff0bd'),
 ([(11,20),(19,12),(28,12),(22,20)],col)]:
  d.polygon(pts,c,outline='#26183b')
 d.line((15,9,29,9),'#ffda87');d.rectangle((9,2,29,4),col,'#221937')
 d.line((10,2,27,2),'#fff6b3');d.line((12,4,15,11),'#261937')
 d.line((28,4,25,11),'#261937');d.line((12,19,22,19),'#ffbb77')
 d.line((36,5,36,20),'#ffe5bb');d.rectangle((33,10,37,14),'#392442')
 d.rectangle((35,11,38,13),'#ffcf54')
 return pack()
def ring():
 canvas(24,34)
 for x,c in [(0,'#743261'),(2,'#ff9025'),(4,'#fff87d')]:
  d.ellipse((x,1+x//2,21-x,32-x//2),outline=c,width=2)
 d.line((2,7,10,7),'white');d.line((6,3,6,11),'white')
 return pack()
def title():
 canvas(240,88)
 text(120,9,'+   A I R   R A L L Y   +',11,'#ffe493',stroke=1)
 for i,c in [(5,'#58294d'),(3,'#c74158'),(0,'#fff4c9')]:
  text(118,37+i,'SUNWARD',40,c,'arialbi',stroke=2 if i==5 else 0)
 d.rounded_rectangle((50,65,190,83),radius=8,fill='#231c49',outline='#ffd495')
 text(120,74,'PRESS  START',13,'#fff1c7')
 return pack()
def label(t,w=100):
 canvas(w,16);text(w//2,8,t,12,'#fff3c4',stroke=1);return pack()
def music():
 # 8-bar stereo loop, synthesized offline into a raw CD audio track
 rate=44100;beat=.375;N=int(beat*rate*32);buf=np.zeros((N,2))
 def note(start,dur,key,gain,pan,kind=0):
  t=np.arange(int(rate*dur*beat))/rate;f=440*2**((key-69)/12);a=2*np.pi*f*t
  wave=np.sin(a)+.26*np.sin(2*a)+.12*np.sin(3*a)
  if kind==1:wave=np.sin(2*np.pi*(47*t+2*(1-np.exp(-t*36))))
  if kind==2:wave=np.random.default_rng(key).normal(size=len(t))
  env=np.minimum(1,t*230)*np.exp(-t*(6 if not kind else 17))*np.minimum(1,(len(t)/rate-t)*50)
  idx=(int(rate*start*beat)+np.arange(len(t)))%N
  buf[idx]+=((wave*env*gain)[:,None]*[1-pan,pan])
 for j,root in enumerate([50,46,53,48,50,46,43,45]):
  chord=[0,3 if j in [0,4,6] else 4,7,12]
  for i in range(8):
   k=j*4+i/2
   note(k,.85,root+12+chord[[0,2,1,3,2,1,2,3][i]],.15,.25+.5*(i%2))
   note(k,.3,60,.028,.6,2)
   if i%2==0:note(k,1.4,root-12,.38,.5)
   if i in [0,3,4]:note(k,1,60,.45,.5,1)
   if i in [2,6]:note(k,.6,65,.10,.5,2)
  for i,n in enumerate([2,3,1,2] if j%2==0 else [3,2,1,0]):
   note(j*4+[0,1.5,2,3][i],1.6,root+24+chord[n],.21,.48)
 return (np.clip(buf,-1,1)*31000).astype('<i2').tobytes()
