"""Original pixel scenery for the seven districts of Crystal Sea."""
import math
import random
from PIL import Image, ImageDraw, ImageFont

# sky, deep water, distant silhouettes, midground, glints, coral, lamp
RAMPS = [
 ('36cacf','154580','2486ae','135678','97f4da','fa8076','ffe08e'),
 ('5353ae','161739','3c3881','25285a','8fa9fa','ec5bb4','8affea'),
 ('188e96','092d52','126779','104761','7bdfcb','ffab65','e2fd91'),
 ('62bfc1','1d4974','3287a2','1c5270','b9ffdb','ec8b62','fdd277'),
 ('ee9078','503b76','a25a84','62416a','ffcf91','f57183','fff3b1'),
 ('625994','182648','343e78','24335c','9baee7','b176e1','63fff6'),
 ('87d3bf','385788','67a5b2','356587','edffcf','ed8963','ffe780')]
def rgb(v):
    return tuple(bytes.fromhex(v))

def panorama(zone):
    r=random.Random(222+zone)
    sky,deep,far,mid,shine,coral,lamp=map(rgb,RAMPS[zone])
    im=Image.new('RGB',(512,200))
    d=ImageDraw.Draw(im)
    for y in range(200):
        ratio=min(1,(y//5)*5/180)
        d.line((0,y,511,y),tuple(round(a*(1-ratio)+b*ratio) for a,b in zip(sky,deep)))
    for x in range(-128,512,77):
        for y in range(0,105):
            if (x+y)%3==0:
                d.line((x+y,y,x+y+15,y),far)
    for _ in range(120):
        x,y=r.randrange(512),r.randrange(139)
        d.line((x,y,x+r.randrange(3),y),shine)
    if zone==6:
        d.ellipse((184,32,252,100),lamp)
        for y in range(75,105,3):
            d.line((180,y,255,y),sky,2)
    for color,base in ((far,98),(mid,138)):
        for x in range(-18,520,12):
            h=base+r.randint(-22,23)
            d.rounded_rectangle((x,h,x+32,205),12,color)
            d.line((x+4,h+14,x+4,h+33),deep)
    for x in range(16,512,64):
        h=r.randrange(65,115)
        if zone in (2,3,5,6):
            d.rectangle((x,h,x+26,163),mid)
            d.polygon([(x-3,h),(x+13,h-20),(x+29,h)],far)
            d.line((x+13,h-36,x+13,h),mid,2)
            for j in range(3):
                for k in range(3):
                    d.rectangle((x+4+k*7,h+j*10+4,x+6+k*7,h+j*10+7),lamp if r.randrange(5)==0 else far)
        if zone==1:
            length=r.randrange(25,84)
            d.polygon([(x-17,0),(x+15,0),(x,length)],mid)
            d.line((x+13,0,x,length),shine,2)
        for i in range(5):
            bx=x+r.randrange(46)
            by=r.randrange(109,180)
            for j in range(4):
                a=bx+r.randrange(-11,12)
                b=by-r.randrange(7,19)
                d.line((bx,by,a,b),mid,4)
                d.line((bx,by-1,a,b),coral if i==2 else far,2)
                if i==2:d.ellipse((a-2,b-2,a+2,b+2),lamp)
                bx,by=a,b
    if zone>=3:
        for x in range(0,512,128):
            d.arc((x-2,10,x+130,155),180,360,deep,9)
            d.arc((x,13,x+128,152),180,360,shine,2)
            d.rectangle((x,74,x+7,199),deep)
            d.line((x+2,78,x+2,166),far,2)
            for y in (79,123,159):
                d.rectangle((x-2,y,x+9,y+6),mid,outline=far)
                d.point((x+3,y+2),lamp)
            if zone==4:
                for i in range(5):
                    d.ellipse((x+50+i*4,42+i*6,x+68+i*4,60+i*6),mid,outline=coral)
            if zone==5:
                d.line((x+64,0,x+64,64),deep,2)
                d.ellipse((x+57,54,x+71,68),lamp,outline=deep,width=2)
        d.rectangle((0,178,511,199),deep)
        for i in range(75):
            x,y=r.randrange(512),r.randrange(180,200)
            d.line((x,y,x+r.randrange(12),y),far)
    else:
        for x in range(0,512,8):
            y=12+int(3*math.sin(x*.1))
            d.line((x,y,x+6,y+1),shine)
    return im

def details():
    out=[]
    for zone,ramp in enumerate(RAMPS):
        sky,deep,far,mid,shine,coral,lamp=map(rgb,ramp)
        for kind in range(3):
            im=Image.new('RGBA',(16,16))
            d=ImageDraw.Draw(im)
            d.rectangle((0,0,15,15),deep)
            if zone<3:
                d.polygon([(0,1),(10,0),(15,6),(8,14),(1,11)],mid)
                d.line((1,8,1,3,9,1,13,4),far,2)
                d.line((7,9,10,7),far)
                if kind:
                    for x in range(0,16,4):
                        d.ellipse((x-2,0,x+5,4+x%3),coral)
                        d.line((x,0,x+3,0),lamp)
                    if kind==2: im=im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            else:
                d.rectangle((1,1,14,14),mid,outline=far)
                if kind:
                    d.rectangle((0,0,15,4),lamp if kind==1 else '#69fff2')
                    d.line((0,0,15,0),'#fffae8')
                    d.rectangle((1,6,14,12),deep)
                    for x in range(2,12,5):d.line((x,11,x+4,7),coral if kind==1 else shine,2)
                else:
                    d.line((4,5,11,5,11,10),deep,2)
                    d.point((3,3),shine)
            out.append(im)
    for k in range(8):
        im=Image.new('RGBA',(16,16))
        d=ImageDraw.Draw(im)
        if k<2:
            d.polygon([(0,4+k*2),(5,7),(10,4),(15,8),(10,11),(5,9),(0,12-k*2)],'#9be4cd')
            d.point((12,7),'#193464')
        elif k<4:
            d.polygon([(8,1),(14,8),(8,15),(2,8)],'#ec618f',outline='#4a214b')
            d.line((5,8,8,4,11,8),'#fff8c2',2)
            if k==3:d.line((8,0,8,13),'white')
        elif k==4:
            d.line((4,3,8,8,12,3),'#b6faff',2)
            d.line((4,9,8,14,12,9),'#65d9ed',2)
        elif k==5:
            d.line((7,1,7,13),'#fff7a0',2)
            d.line((2,7,13,7),'white',2)
        elif k==6:
            d.ellipse((2,2,12,12),outline='#96e7f1')
            d.line((4,5,6,3),'white')
        else:
            d.polygon([(0,0),(15,0),(15,5),(8,12),(0,5)],'#ffc167')
            d.line((2,2,8,7,13,2),'#fff9cf',2)
        out.append(im)
    return out

def labels():
    result=[]
    for title in ['SUNLIT SHOALS','VIOLET GROTTO','DROWNED SPIRES','GLASS ARCADE','SUNSET GARDENS','DYNAMO HALL','DAWN TOWER','BEACON LIT','SECRET BEACON']:
        im=Image.new('RGBA',(160,20))
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((1,1,158,18),5,'#111932',outline='#75d6c9')
        d.text((8,3),title,font=ImageFont.load_default(size=12),fill='#fff4cb')
        result.append(im)
    return result


def spring_bubbles():
    # Clear centre lets moving scenery show through. The two glints trade places.
    frames=[]
    for phase in range(4):
        im=Image.new("RGBA",(32,24))
        d=ImageDraw.Draw(im)
        d.ellipse((1,0,30,23),outline="#16385b",width=3)
        d.ellipse((2,1,29,22),outline="#60e6eb",width=2)
        d.arc((3,2,28,21),188,287,"#fbffff",2)
        d.arc((4,3,27,20),23,117,"#c495ff",2)
        d.line([(11,14),(15,10),(16,10),(20,14)],"#204868",4)
        d.line([(11,13),(15,9),(16,9),(20,13)],"#fff5aa",2)
        for x,y,r in [(7,5,1+phase%3),(25,18,3-phase%3)]:
            d.line((x-r,y,x+r,y),"white")
            d.line((x,y-r,x,y+r),"white")
        frames.append(im)
    return frames
