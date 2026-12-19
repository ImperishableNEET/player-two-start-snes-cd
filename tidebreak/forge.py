from pathlib import Path
import os,sys,math,random,base64,json,tempfile
import numpy as np
from PIL import Image,ImageDraw
D=Path(__file__).resolve().parent
os.chdir(D.parent)
sys.path.insert(0,str(D.parent))
import build_r3000,sdk,bridge_rom,snes_build
r=random.Random(33)
# 16 hand-picked material ramps with a violet shadow floor
pal=[]
for end in ['abc6db','53618e','ff7543','00ffff','ffcb55','ff325f','b786ff','42a0c1','ffeac7','ff9470','e85283','963e85','673985','452871','213461','ffffff']:
 for k in range(16):
  pal.extend(int(a+(b-a)*(k/15)**1.28) for a,b in zip((8,7,24),bytes.fromhex(end)))
raw=bytearray(pal)
for j in range(8):
 raw.extend(i if i in (63,79,95,255) else (i&240)+max(1,(i%16)*(16-j)//16) for i in range(256))
raw.extend((i&240)+min(11,2+(i%16)*3//5) for i in range(256))
def canvas(w,h,c=0):
 global im,d,B,L
 im=Image.new('L',(w,h),c);d=ImageDraw.Draw(im);B=d.rectangle;L=d.line
def add(col=False):
 raw.extend((im.transpose(Image.Transpose.TRANSPOSE) if col else im).tobytes())
# Each byte is a row, most significant of five pixels first.
glyphs=dict(zip('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ/', '''
0e11131519110e 040c040404040e 0e11010204081f 1e01010e01011e 02060a121f0202
1f10101e01011e 0e10101e11110e 1f010204080808 0e11110e11110e 0e11110f01010e
0e11111f111111 1e11111e11111e 0f10101010100f 1e11111111111e 1f10101e10101f
1f10101e101010 0f10101711110f 1111111f111111 0e04040404040e 0702020212120c
11121418141211 1010101010101f 111b1515111111 11191513111111 0e11111111110e
1e11111e101010 0e11111115120d 1e11111e141211 0f10100e01011e 1f040404040404
1111111111110e 11111111110a04 11111115151b11 11110a040a1111 11110a04040404
1f01020408101f 01010204081010
'''.split()))
def text(x,y,t,n,c):
 scale=max(1,n//8)
 for k,ch in enumerate(t):
  for j,row in enumerate(bytes.fromhex(glyphs.get(ch,''))):
   for i in range(5):
    if row&(16>>i):
     a=x+scale*(6*k+i)-(6*len(t)-1)*scale//2
     b=y+j*scale-7*scale//2
     B((a,b,a+scale-1,b+scale-1),c)
canvas(1024,128)
for y in range(128):
 f=min(1,y/103)
 L((0,y,1023,y), (13-int(f*5))*16+min(15,9+int(f*5%1*7)))
for i in range(360):
 x,y=r.randrange(1024),r.randrange(64);d.point((x,y),r.choice([15,12,109]))
for x in [52,1076]:
 for y in range(16,83):
  v=int((33**2-(y-49)**2)**.5)
  if y<49 or y%5>int((y-49)/13): L((x-v,y,x+v,y),255 if y<34 else 143 if y<54 else 79)
for i in range(94):
 x,y=r.randrange(1024),r.randrange(35,95);L((x,y,x+r.randrange(6,65),y),r.choice([173,174,158]))
for j in range(2):
 for x in range(0,1024,3):
  h=int(90-7*math.cos(x*.047)-4*math.sin(x*.15))+j*9-r.randrange(5)
  B((x,h,x+2,127),201-j*16)
for i in range(120):
 x=r.randrange(1024);y=r.randrange(68,104);w=r.randrange(3,12)
 B((x,y,x+w,127),22)
 for h in range(y+3,109,4):L((x+1,h,x+r.randrange(2,w),h),r.choice([27,28,75,40]))
 if i%4==0:L((x,y,x,y-12),22);d.point((x,y-12),95)
add(True)
canvas(64,64)
for y in range(64):
 for x in range(0,64,3):
  L((x,y,x+r.randrange(3,11),y),r.choice([21,23,25,116,118,119,120,121,54]))
add()
for style in range(9):
 canvas(64,64,21)
 for y in range(64):
  for x in range(64):
   im.putpixel((x,y),r.choice([23,24,24,25,26]) if y%16 else 18)
 for x in range(0,64,16):
  B((x,0,x+2,63),18);L((x+3,0,x+3,63),29)
  for y in [4,59]: B((x+5,y,x+6,y+1),12)
 c=[63,79,95,63,79,63,95,79,63][style]
 for y in (1,54):
  B((0,y,63,y+7),18);B((0,y+1,63,y+2),c-6);B((2,y+2,61,y+3),c)
 if style in [0,1,2,6,8]:
  B((6,12,57,49),18);B((8,14,55,47),c-10)
  text(32,30,['01','02','03','','','','X','','GO'][style],31,c)
  for x in range(9,56,5):L((x,44,x+2,44),c)
 if style in [3,4,7]:
  for y in range(10,51,6):
   B((6,y,57,y+3),18);L((8,y,55,y),11)
   if style==4:
    for x in range(-8,72,16):L((x+y%16,y,x+6+y%16,y+5),79,5)
 if style==5:
  for x in range(4,64,12):B((x,9,x+6,51),19);B((x+2,10,x+4,50),63)
 add(True)
canvas(64,64)
for a in [0,1]:
 def p(x,y):return (63-x if a else x,y)
 for rad,c in [(3,18),(1,12)]:
  L([p(31,36),p(15,24),p(6,28),p(2,15)],c,rad*2)
 x=52 if a else 11
 B((x-7,21,x+6,34),20);B((x-6,23,x+5,30),10)
 B((x-4,32,x+3,37),61);B((x-2,33,x+1,40),255)
d.ellipse((16,15,47,47),fill=18,outline=13,width=2)
d.ellipse((20,19,43,42),fill=85,outline=42,width=3)
d.ellipse((24,23,39,38),fill=95);B((26,29,37,32),255)
def runs(rows):
 result=[]
 for y,row in enumerate(rows):
  x=0
  while x<len(row):
   if not row[x]: x+=1;continue
   start=x
   while x<len(row) and row[x]: x+=1
   result.append((y,start,x))
 return result
drone=runs(np.asarray(im).T)
add(True)
canvas(96,64)
for x,y,w,h,c in [(32,1,32,58,17),(34,3,28,52,10),(38,5,20,45,23),(43,4,10,34,18),(46,6,4,26,63),(22,18,52,43,18),(25,20,46,35,8),(30,22,36,31,26),(34,25,28,22,18),(38,28,20,14,54)]:
 B((x,y,x+w-1,y+h-1),c)
for x in (27,66):
 B((x,9,x+3,21),18);B((x+1,10,x+2,13),63)
for i in range(5):B((40+i*4,30,41+i*4,39),63)
for x in [7,66]:
 B((x,35,x+22,63),18);B((x+2,37,x+20,62),9)
 for y in range(40,61,5):L((x+4,y,x+18,y),20,3)
 B((x+4,37,x+17,39),79)
for x in (12,70):
 for j in range(4):
  L((x+j*4,46,x+j*4+2,55),27,2)
 B((x,59,x+12,60),47)
for j in range(3):L((36,46+j*4,60,46+j*4),18,2)
gun=runs(np.asarray(im))
raw.extend(np.pad(np.asarray(im),((0,0),(0,32))).tobytes())
# Bake contrasting instrument strips. All lettering is drawn on the guest.
def lettering(x,y,word,color):
 for i,ch in enumerate(word):
  for j,bits in enumerate(bytes.fromhex(glyphs.get(ch,''))):
   for k in range(5):
    if bits&(16>>k):
     u=x+i*8+k;v=y+j+(j//3)
     B((u,v,u+1,v+(j in (2,5))),color)
for i in range(10):
 canvas(128,18,18)
 color=63 if i in (0,7) else 79
 B((0,0,2,17),color)
 if 1<=i<=5:
  lettering(8,4,'SENTRIES',255)
  text(85,9,str(i),16,79)
  for j in range(5):B((98+j*5,5,100+j*5,12),95 if j<i else 25)
 elif i==0:lettering(8,4,'EAST GATE OPEN',63)
 elif i==6:lettering(8,4,'TB / 01',79)
 elif i==7:lettering(6,4,'CHANNEL SECURED',63)
 elif i==8:lettering(6,4,'START TO REPLAY',255)
 else:lettering(5,4,'E',79)
 add()
t=np.arange(4096)/16000
rng=np.random.default_rng(32)
for s in [np.sin(500*(1-np.exp(-t*16)))+.55*rng.normal(size=len(t)),rng.normal(size=len(t)),np.sin(2*np.pi*(260*t+870*t*t))]:
 raw.extend(np.clip(s*110*np.exp(-13*t),-127,127).astype('i1').tobytes())
(D/'tables.h').write_text('static const int sine[1024]={'+','.join(str(round(4096*math.sin(i*math.pi/512))) for i in range(1024))+'};\nstatic const int az[320]={'+','.join(str(round(math.atan((i-160)/161)*512/math.pi)) for i in range(320))+'};\n#define SECTORS '+str((len(raw)+2047)//2048))
def score():
 # Original 16-bar stereo electronic score
 sr=44100;beat=.48;n=int(sr*beat);mix=np.zeros((64*n,2))
 def note(i,length,midi,vol,kind,pan=.5):
  t=np.arange(int(length*n))/sr;f=440*2**((midi-69)/12);a=2*np.pi*t*f
  if kind==0:s=np.sin(a+1.4*np.sin(a*2)*np.exp(-t*10))*np.exp(-5*t)
  if kind==1:s=(np.sin(a)+.45*np.sin(2.004*a)+.4*np.sin(.997*a))*np.minimum(1,t*4)*np.minimum(1,(t[-1]-t)*4)
  if kind==2:s=np.sin(300*t+32*(1-np.exp(-t*31)))*np.exp(-10*t)
  if kind==3:s=rng.normal(size=len(t))*np.exp(-35*t)
  if kind==4:s=(np.sin(a+2*np.sin(a)*np.exp(-4*t))+.4*np.sin(2*a))*np.exp(-6*t)
  j=int(n*i);v=s*vol*np.minimum(1,(t[-1]-t)*80)
  for c in range(2):
   for delay,g in [(0,1),(.75,.23 if kind==0 else 0),(1.5,.1 if kind==0 else 0)]:
    if g:mix[(j+int(delay*n)+np.arange(len(t)))%len(mix),c]+=v*g*(pan if c else 1-pan)
 for b in range(16):
  root=[38,34,41,36,38,34,31,36][b%8];m=3 if root in (38,31) else 4
  for k in range(4):
   i=b*4+k;note(i,.8,0,.58,2);note(i+.5,.3,0,.1,3)
   if k%2:note(i,.4,0,.23,3)
   note(i+.25,.7,root+12*(k==3),.34,4)
  for k,a in enumerate([0,7,12+m,19]):note(b*4,4,root+12+a,.085,1,.2+.2*k)
  for k,a in enumerate([0,7,12,12+m,19,12,7,m]):
   if b%4!=3 or k<5:note(b*4+k*.5,1,root+24+a+12*(b>=8),.13,0,.3+.4*(k%2))
 return (np.tanh(mix*1.6)*31000).astype('<i2').tobytes()
with (D/'tables.h').open('a') as h:
 # Q32 floors allow exact DDA steps by shifting and exact signed projections
 # by taking the high word of a product with the strict upper reciprocal.
 h.write('\nstatic const unsigned int reciprocal[8193]={0,0,'+','.join(str((1<<32)//i)+'u' for i in range(2,8193))+'};\n')
 h.write('static const unsigned int texStep[1025]={0,'+','.join(str((64<<16)//i) for i in range(1,1025))+'};\n')
 for name,items in [('droneRuns',drone),('gunRuns',gun)]:
  h.write('\nstatic const unsigned char '+name+'[][3]={'+','.join('{%d,%d,%d}'%row for row in items)+'};\n')
zig=os.environ.get('ZIG','zig')
import subprocess
from schedule_mips import schedule_branch_slots
with tempfile.TemporaryDirectory() as tmp:
 asm=Path(tmp)/'tide.s'
 flags=['-target','mipsel-freestanding-none','-mcpu=mips1+soft_float+noabicalls','-mabi=32','-msoft-float','-mno-abicalls','-G0','-fno-pic','-fno-pie','-ffreestanding','-fno-stack-protector','-mno-check-zero-division','-fwrapv','-mllvm','-disable-mips-delay-filler','-O2','-g0','-Wall','-Wextra']
 subprocess.run([zig,'cc',*flags,'-I','sdk','-S',D/'tide.c','-o',asm],check=True)
 scheduled,count=schedule_branch_slots(asm.read_text(encoding='utf8'))
 asm.write_text(scheduled,encoding='utf8')
 print('Scheduled branch slots',count)
 code,_=build_r3000.build(zig,Path(tmp),asm)
track=D/'score.pcm'
track.write_bytes(score())
disc=sdk.pack_disc('TIDEBREAK / Offshore Division',3638,code,bridge_rom.supervisor_rom(),raw,data_lba=48,audio_tracks=[track.read_bytes()])
(D/'Tidebreak.ptscd').write_bytes(disc)
html=Path('shell.html').read_text(encoding='utf8')
html=html.replace('/*snes*/','/*\n'+'\n'.join(Path(f).read_text() for f in ['LICENSE-FS32','LICENSE-N32'])+'*/\n'+snes_build.snes_script())
for part in ['cpu','machine','cd-audio','r3000','r3000-bus','pts2-host','cartridge-ui','drive-ui','sample-voice','panel']:
 js=Path(part+'.js').read_text(encoding='utf8')
 if part=='panel':
  js=js.replace('if(g.axes[1]<-.45)', 'if(g.axes[0]<-.42)p[i]|=64;if(g.axes[0]>.42)p[i]|=128;if(g.axes[1]<-.45)').replace('mount(decode(images[3]),ASSET_CHECK)','mount(decode(images[0]),0)').replace('Fly through 20 rings. Use any other port’s keys to join mid-flight. Gamepads work too.','Destroy five sentries. Pass the red gate in the east.')
  js=js.replace(' return p\n}', ' return mousePad(p)\n}').replace('function pause(v){','function pause(v){if(v)releaseMouse();').replace('const version=++mountVersion;', 'resetMouse();const version=++mountVersion;')
  js=js.replace('wireDrive();',(D/'mouse.js').read_text(encoding='utf8')+'\nwireDrive();')
  start=js.index('window.onkeydown=e=>{')
  end=js.index('document.onvisibilitychange=',start)
  js=js[:start]+'''const bindings={KeyW:'ArrowUp',KeyS:'ArrowDown',KeyQ:'ArrowLeft',KeyR:'ArrowRight',KeyF:'KeyX',KeyZ:'KeyX',ControlLeft:'KeyX',ControlRight:'KeyX',KeyE:'KeyC',Space:'KeyC'};
const held=new Map();
window.onkeydown=e=>{
 if(e.code==='KeyX'||e.metaKey||e.altKey||e.target.tagName==='INPUT')return;
 const k=bindings[e.code]||e.code;
 if(!map[0].includes(k))return;
 e.preventDefault();
 held.set(e.code,k);keys.add(k);
 if(!e.repeat){if(k==='Enter')start();else unlock()}
};
window.onkeyup=e=>{
 const k=held.get(e.code);held.delete(e.code);
 if(k&&![...held.values()].includes(k))keys.delete(k);
};
window.onblur=()=>{held.clear();keys.clear()};
'''+js[end:]
 html=html.replace('/*'+part+'*/',js)
html=html.replace('/*images*/',json.dumps([base64.b64encode(disc).decode()]))
html=html[:html.index('<main>')]+(D/'face.html').read_text(encoding='utf8').replace('id="hidden">','id="hidden">'+html[html.index('<aside>'):html.index('</aside>')].replace('id="start"','').replace('id="help"','').replace('id="reset"','').replace('id="full"','').replace('id="pause"','').replace('id="sound"','')+'</aside>')+html[html.index('<script>'):]
html=html[:html.index('<title>')]+'<title>Tidebreak | SNES-CD</title>'+html[html.index('</title>')+8:]
(D/'Play Tidebreak.html').write_text(html,encoding='utf8')
print(len(code),len(raw),len(disc))
