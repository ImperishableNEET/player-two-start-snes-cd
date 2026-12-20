from PIL import Image, ImageDraw
from pathlib import Path

def artwork(folder):
    path=folder/'critters.png'
    if not path.exists():
        im=Image.new('RGBA',(96,24))
        for i in range(4):
            d=ImageDraw.Draw(im)
            x=i*24
            if i<2:
                for j in range(4):
                    u=x+5+4*j
                    d.line((u,13,u+(-2 if i else 2),17,u,21-j%2*3),'#ff9bca',2)
                d.pieslice((x+2,1,x+21,23),180,360,'#eb508d','#361944')
                d.arc((x+5,4,x+18,20),190,280,'#ffd6ba',2)
                d.rectangle((x+3,11,x+20,13),'#a6407e')
            else:
                for j in [2,18]:
                    d.line((x+j,19+i%2,x+11,14,x+j,10),'#922d52',3)
                    d.rectangle((x+j-1,6,x+j+3,10),'#ff7549')
                d.ellipse((x+4,8,x+19,19),'#d64c38','#3b193b')
                d.line((x+7,10,x+16,10),'#ffab62',2)
            for j in (8,14):
                d.rectangle((x+j,9,x+j+1,11),'#182033')
                d.point((x+j,9),'white')
        im.save(path)
    icons=[]
    for i in range(10):
        im=Image.new('RGBA',(16,16))
        d=ImageDraw.Draw(im)
        if i<6:
            base,light,shade=[('#265477','#67e7cc','#143357'),('#284766','#458fa0','#132b52'),('#4a426a','#ffce7a','#282442'),('#3e4264','#767799','#20263f'),('#17627c','#92fff6','#15334c'),('#683871','#ff89c2','#361b55')][i]
            d.rectangle((0,0,15,15),base)
            d.rectangle((0,0,15,2),light)
            d.line((0,15,15,15,15,3),shade,2)
            d.line((1,4,1,13),light)
            if i in (0,1):
                d.polygon([(2,4),(9,5),(6,12),(2,10)],'#306284')
                d.line((9,6,12,8,11,12),shade,2)
            else:
                d.line((4,9,8,5,12,9),light,2)
                d.line((5,12,11,12),shade)
        elif i==6:
            d.ellipse((4,4,12,12),'#f4ae46','#6b3b59')
            d.ellipse((5,4,10,10),'#fff6a0')
            d.point((6,6),'white')
        elif i==7:
            d.line((4,0,4,15),'#fdce82',2)
            d.polygon([(5,0),(15,4),(5,8)],'#ff5876')
        elif i==8:
            d.polygon([(1,5),(5,2),(8,5),(11,2),(15,5),(8,13)],'#ff607b')
            d.line((4,5,5,4),'#ffe7bf')
        else:
            d.line((2,8,13,8),'#ffda72',2)
            d.line((8,3,13,8,8,13),'#ffda72',2)
        icons.append(im)
    return icons

