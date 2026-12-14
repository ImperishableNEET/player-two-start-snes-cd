import struct,base64,json
from sdk import pack_disc
from snes_build import snes_script
from bridge_rom import supervisor_rom
from pathlib import Path
from art import *
S=2048
code=bytearray();labels={};refs=[]
def op(*args):code.extend(bytes(args)+(4-len(args))*b'\0')
def imm(r,v):op(1,r,v&255,v>>8)
def val(r,v):
 if type(v)==str:op(5,r,int(v),14)
 else:
  imm(r,v>>16 if v>65535 else v)
  if v>65535:
   imm(6,16);op(7,r,r,6);imm(6,v&65535);op(5,r,r,6)
def labelpc(name):labels[name]=len(code)//4
def jump(name,r=None):
 refs.append((len(code)+(2 if r!=None else 1),name))
 if r==None:op(11)
 else:op(12,r)
def cmd(n,*args):
 for i,a in enumerate(args):
  val(5,a);op(10,5,15,16+4*i)
 imm(5,n);op(10,5,15)
def draw(item,x,y,w=None,h=None,flags=1):
 a,b,c=item;cmd(3,a,b,c,x,y,w or b,h or c,flags)
def inc(r,n):
 imm(6,abs(n));op(2 if n>=0 else 3,r,r,6)
def mask(dst,source,n):imm(6,n);op(4,dst,source,6)
def shr(dst,source,n):imm(6,n);op(8,dst,source,6)
def supervisor():
 b=bytearray()
 def store(a):b.extend([0x8d,a&255,a>>8])
 for i in range(8):
  b.extend([0xad,24+i,0x42]);store(0x6000+i)
 # scoreboard tile IDs are latched at vertical blank
 for i in range(4):
  b.extend([0xa9,36+i*8]);store(0x2116);b.extend([0xa9,0]);store(0x2117)
  for j in range(2):
   b.extend([0xad,64+4*i+j,96]);store(0x2118)
 b.extend([0xcb,0x4c,0,128])
 # branch exceeds 127 bytes on larger builds
 assert len(b)<32768
 return b
def disc(test=False):
 code.clear();labels.clear();refs.clear()
 data=bytearray()
 def asset(b,w=0,h=0):
  at=8192+len(data);data.extend(b);return at,w,h
 bg=asset(sky(),256,224);land=asset(coast(),256,118)
 ships=[asset(plane(c),40,24) for c in ['#f3383f','#20c9be','#fbbb23','#bb73ff']]
 gate=asset(ring(),24,34);logo=asset(title(),240,88)
 hud=[asset(label('P'+str(i+1),24),24,16) for i in range(4)]
 ready=asset(label('FINISH  /  START TO RETRY',198),198,16)
 best=asset(label('BEST',36),36,16)
 digits=[asset(label(str(i),10),10,16) for i in range(10)]
 testlabel=asset(label('H.A.N.D.S.   /   PORT TEST',216),216,16)
 tiles=bytearray(18512)
 for i,rows in enumerate(['699996','262227','69124f','e1611e','99f111','f8e11e','68e996','f12244','696996','69971e']):
  for y,row in enumerate(rows):
   for x in range(4):
    if int(row,16)&(8>>x):tiles[1024+(i+1)*64+(y+1)*8+x+2]=1
 tiles[18002:18004]=b'\xff\x7f'
 tile=asset(tiles)[0]
 t=np.arange(5500)/22050
 bell=asset((np.sin(2*np.pi*t*np.where(t<.1,660,990))*np.exp(-t*9)*122).astype('i1').tobytes())[0]
 count=(len(data)+S-1)//S
 val(15,0xffff0000);cmd(1,16,count,8192)
 labelpc('read');op(9,1,15,4);jump('read',1)
 cmd(2,0,tile,4,0,len(tiles));cmd(2,0,bell,2,0,len(t));cmd(2,3,0,0,96,4)
 imm(10,0);imm(9,0);imm(11,212);imm(12,112)
 labelpc('again')
 for i in range(4):
  imm(1,116+i*20);op(10,1,14,16+4*i);op(10,14,14,32+i*4)
  op(10,14,14,64+i*4)
 imm(13,20);imm(11,212);imm(12,112)
 jump('initialize',9);jump('frame')
 labelpc('initialize');imm(1,257)
 for i in range(4):op(10,1,14,64+i*4)
 labelpc('frame')
 draw(bg,0,0,flags=0)
 shr(1,10,1);op(3,2,14,1);draw(land,'2',106);inc(2,256);draw(land,'2',106)
 inc(10,1);mask(10,10,511)
 if test:
  cmd(8,60,69,196,69,128,109,0x5db9);draw(testlabel,20,43)
  for i in range(4):
   op(9,1,14,i*2);mask(1,1,65535);jump('on'+str(i),1);jump('off'+str(i))
   labelpc('on'+str(i));draw(ships[i],10+i*61,115)
   labelpc('off'+str(i));draw(hud[i],18+i*61,150)
  cmd(4);op(13);jump('frame')
 else:
  jump('play',9)
  draw(logo,8,23);draw(ships[0],47,114,60,36);draw(gate,181,111)
  draw(best,92,194);op(9,1,14,96);mask(1,1,31)
  imm(2,0)
  for j in [10,10]:
   op(5,3,1,14);inc(3,-10);shr(4,3,31);jump('done'+str(len(refs)),4)
   name=refs[-1][1];inc(2,1);inc(1,-10);labelpc(name)
  for k in [2,1]:
   imm(3,320);op(15,3,k,3);val(4,digits[0][0]);op(2,3,3,4);cmd(3,'3',10,16,150-k*10,194,10,16,1)
  cmd(4);op(13);op(9,1,14);mask(1,1,8);jump('go',1);jump('frame')
  labelpc('go');imm(9,1);cmd(5,1);jump('again')
  labelpc('play')
  for i in range(4):
   draw(hud[i],5+64*i,4)
  draw(gate,'11','12')
  for i in range(4):
   key=str(i)
   op(9,1,14,2*i);mask(1,1,65535)
   if i:
    jump('join'+key,1);jump('active'+key);labelpc('join'+key);imm(2,1);op(10,2,14,80+i*4)
    labelpc('active'+key);op(9,2,14,80+i*4);jump('fly'+key,2);jump('skip'+key)
   labelpc('fly'+key);op(9,2,14,16+i*4)
   mask(3,1,16);shr(3,3,3);op(3,2,2,3)
   mask(3,1,32);shr(3,3,4);op(2,2,2,3)
   for upper in [0,1]:
    lim=195 if upper else 23
    imm(4,lim);op(3,3,4 if upper else 2,2 if upper else 4);shr(3,3,31)
    jump('clamp'+key+str(upper),3);jump('ok'+key+str(upper))
    labelpc('clamp'+key+str(upper));imm(2,lim);labelpc('ok'+key+str(upper))
   op(10,2,14,16+i*4);draw(ships[i],28+i*6,'2')
   imm(3,36+i*6);op(6,3,11,3);jump('skip'+key,3)
   op(3,3,2,12);inc(3,10);shr(3,3,5);jump('skip'+key,3)
   op(9,3,14,32+i*4);inc(3,1);op(10,3,14,32+i*4)
   op(9,4,14,96);op(3,4,4,3);shr(4,4,31);jump('record'+key,4);jump('score'+key)
   labelpc('record'+key);op(10,3,14,96);cmd(2,0,96,3,0,4)
   labelpc('score'+key);op(9,4,14,64+i*4);inc(4,256);
   # Compare high byte with 11 (ones digit overflow).
   shr(1,4,8);imm(6,11);op(6,1,1,6);jump('nocarry'+key,1);inc(4,-2559)
   labelpc('nocarry'+key);op(10,4,14,64+i*4)
   cmd(6,i,0,5500,22050+i*1800,130,0,64+i*42)
   labelpc('skip'+key)
  jump('moving',13);draw(ready,29,85);cmd(4);op(13);op(9,1,14);mask(1,1,8);jump('go',1);jump('frame')
  labelpc('moving');cmd(4);op(13);inc(11,-2);jump('frame',11)
  imm(11,256);inc(13,-1);imm(6,73);op(15,12,13,6);mask(12,12,127);inc(12,40);jump('frame')
 for p,name in refs:struct.pack_into('<H',code,p,labels[name])
 host=supervisor();assert len(code)+len(host)<15*S
 track=b'' if test else music()
 name='Port Check' if test else 'Sunward'
 header=struct.pack('<4s5I8x48s',b'PTS1',len(code),len(host),16+count,len(track)//4,92+test,name.encode())
 return (header.ljust(S,b'\0')+code+host).ljust(16*S,b'\0')+data.ljust(count*S,b'\0')+track
def system_check():
    tracks = []
    for frequency in [220, 330]:
        t = np.arange(44100 * 4) / 44100
        beat = t % .5
        tone = np.sin(2*np.pi*frequency*t)*(1+.12*np.sin(2*np.pi*3*t))
        tone *= np.minimum(1, beat*200)*np.exp(-beat*11)
        bass = np.sin(2*np.pi*frequency*.5*t)*np.exp(-(t%1)*10)*np.minimum(1,(t%1)*250)
        pcm = np.column_stack((.7*tone+.4*bass, .4*tone+.7*bass))
        tracks.append((pcm*6500).astype('<i2').tobytes())
    return pack_disc('System Check', 94, Path('sdk/diagnostic.n32').read_bytes(),
                     supervisor_rom(), audio_tracks=tracks)

def asset_check_discs():
    from bridge_v3_rom import supervisor_rom as asset_supervisor, asset_data
    track = music()
    boot = pack_disc('H.A.N.D.S. Asset Check', 95, Path('sdk/asset_check.n32').read_bytes(),
                     asset_supervisor(), asset_data(variant=0), data_lba=32,
                     audio_tracks=[track], disc_set=0x48414e44)
    second = pack_disc('Asset Check Disc 2', 96, b'', b'', asset_data(variant=1), data_lba=32,
                       audio_tracks=[track], disc_set=0x48414e44, continuation=True)
    return [boot, second]

if __name__=='__main__':
    discs=[disc(),disc(True),system_check(),*asset_check_discs()]
    for n,b in zip(['Sunward','Port Check','System Check','H.A.N.D.S. Asset Check','Asset Check Disc 2'],discs):
        Path(n+'.ptscd').write_bytes(b)
    html=Path('shell.html').read_text(encoding='utf8')
    licenses = '\n'.join(Path(name).read_text(encoding='utf-8') for name in ['LICENSE-FS32','LICENSE-N32'])
    html=html.replace('/*snes*/','/*\n'+licenses.replace('*/','* /')+'\n*/\n'+snes_script())
    for part in ['cpu','machine','cd-audio','r3000','r3000-bus','pts2-host','cartridge-ui','drive-ui','sample-voice','panel']:
        html=html.replace('/*'+part+'*/',Path(part+'.js').read_text(encoding='utf8'))
    encoded=[base64.b64encode(b).decode() for b in discs]
    Path('SNES-CD.html').write_text(html.replace('/*images*/',json.dumps(encoded)),encoding='utf8')
