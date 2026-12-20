"""Build Crystal Sea with Pillow, NumPy and the kit's Zig 0.13 toolchain."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
import bridge_rom
import build_r3000
import sdk
import snes_build

sprites = HERE / "sprites"
sprites.mkdir(exist_ok=True)

def initial_sheets():
    path = sprites / "swimmer.png"
    if not path.exists():
        sheet = Image.new("RGBA", (144, 24))
        for f in range(6):
            frame = Image.new("RGBA", (24, 24))
            d = ImageDraw.Draw(frame)
            d.ellipse((3, 3, 20, 17), "#18203b")
            d.ellipse((6, 3, 20, 15), "#f7bd68")
            d.ellipse((10, 6, 19, 12), "#327998")
            d.line((13, 7, 17, 7), "#eafff8", 2)
            d.rounded_rectangle((4, 12, 16, 21), 3, "#c54f66")
            d.line((13, 13, 20, 14+f%3), "#ffdda0", 3)
            leg = f%2*2
            d.line((8, 19, 4+f%3, 21+leg if f<4 else 23), "#58d8cb", 3)
            d.line((12, 19, 14-leg, 22), "#ffe39a", 3)
            sheet.paste(frame, (f*24, 0))
        sheet.save(path)
    path = sprites / "lens.png"
    if not path.exists():
        sheet = Image.new("RGBA", (32, 16))
        d = ImageDraw.Draw(sheet)
        for i in (0,16):
            d.polygon([(i+8,0),(i+15,7),(i+8,15),(i,7)], "#27426c")
            d.polygon([(i+8,2),(i+13,7),(i+8,13),(i+2,7)], "#91faff" if i else "#ffe19a")
            d.line((i+7,4,i+4,7), "#ffffff", 2)
        sheet.save(path)

def sheet(name, w, h, count):
    im = Image.open(sprites / name).convert("RGBA")
    if im.size != (w*count,h):
        raise ValueError(f"{name} must be {w*count}x{h}")
    return [im.crop((w*i,0,w*(i+1),h)) for i in range(count)]

def score(roots):
    rate=44100
    beat=rate//2
    mix=np.zeros((16*beat,2))
    for i in range(16):
        root=roots[i//4]
        for key,delay,length,gain,pan in [(root,0,2,.20,.5),(root+12+[0,7,3,10][i%4],0,1.6,.19,.3),(root+24+[7,0,10,3][i%4],.5,1,.09,.75)]:
            t=np.arange(int(beat*length))/rate
            phase=2*np.pi*t*440*2**((key-69)/12)
            note=(np.sin(phase)+.28*np.sin(phase*2))*np.minimum(t*55,1)*np.exp(-4*t)*gain
            indexes=(int((i+delay)*beat)+np.arange(len(t)))%len(mix)
            mix[indexes,0]+=note*(1-pan)
            mix[indexes,1]+=note*pan
    return (mix*32767).astype("<i2").tobytes()

def aligned(blob):
    return blob + bytes((-len(blob))%2048)

def replace_once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError(f"Unexpected player template near {anchor[:50]!r}")
    return text.replace(anchor, replacement, 1)


def player_panel(js):
    # Only adapt the bundled demo. Leave the shared emulator untouched.
    js=replace_once(js,"mount(decode(images[3]),ASSET_CHECK)","mount(decode(images[0]),0)")
    js=replace_once(js,"Fly through 20 rings. Use any other port’s keys to join mid-flight. Gamepads work too.",
                    "Five pearls restore a heart. Red flags mark checkpoints.")
    js=js[:js.index("const map=[")]+js[js.index("function save(){"):]
    js=js[:js.index("window.onkeydown=e=>{")]+(HERE/"controls.js").read_text(encoding="utf8")+js[js.index("document.onvisibilitychange="):]
    js=replace_once(js,"pulse=0;keys.clear();","pulse=0;pressed.clear();sectionPulse=0;")
    js=replace_once(js,"deck.tick(pads());save();","const previousFlips=deck.flips;deck.tick(pads());save();")
    return replace_once(js,"  paintDeck();\n  if(deck.state", "  if(deck.flips!==previousFlips)paintDeck();\n  if(deck.state")


def main():
    initial_sheets()
    swimmer=sheet("swimmer.png",24,24,6)
    lens=sheet("lens.png",16,16,2)
    from level import artwork
    tiles=artwork(sprites)
    enemies=sheet("critters.png",24,24,4)
    digits=[]
    for i in range(10):
        glyph=Image.new("RGBA",(10,12))
        ImageDraw.Draw(glyph).text((1,-2),str(i),font=ImageFont.load_default(size=12),fill="white")
        digits.append(glyph)
    from scenery import panorama, details, labels
    bars=labels()
    tiles.extend(details())
    # sea.c copies these regions without transparency checks.
    for i in [*range(6), *range(10,31)]:
        if tiles[i].getchannel("A").getextrema()[0] < 128:
            raise ValueError(f"Terrain tile {i} needs a masked blit")
    for bar in bars:
        alpha=bar.getchannel("A")
        if alpha.crop((8,1,152,19)).getextrema()[0]<128 or any(
                alpha.crop((0,y,160,y+1)).getextrema()[1]>=128 for y in (0,19)):
            raise ValueError("HUD mask changed, check statusBar in sea.c")
    scenes=[panorama(i) for i in range(7)]
    items=[*swimmer,*lens,*bars,*tiles,*enemies,*digits]
    atlas=Image.new("RGB",(512,1400+24*len(items)))
    for i,image in enumerate(scenes):
        atlas.paste(image,(0,200*i))
    for i,image in enumerate(items):
        atlas.paste(image.convert("RGB"),(0,1400+i*24))
    pal=atlas.quantize(colors=255).getpalette()[:765]
    target=Image.new("P",(1,1))
    target.putpalette(pal+pal[:3])
    def indexed(im):
        values=np.asarray(im.convert("RGB").quantize(palette=target,dither=Image.Dither.NONE),dtype=np.uint16)
        values=np.minimum(values,254)+1
        if im.mode=="RGBA":
            values[np.asarray(im.getchannel("A"))<128]=0
        return values.astype(np.uint8).tobytes()
    # Derive anticipation and landing poses after palette selection. Custom
    # sheets keep their original layout and need no additional drawings.
    def pose(image, width, height, bottom=24):
        result=Image.new("RGBA",(24,24))
        result.paste(image.resize((width,height),Image.Resampling.NEAREST),
                     ((24-width)//2,bottom-height))
        return result
    swimmer.extend([pose(swimmer[4],24,20),pose(swimmer[5],20,22)])
    enemies.extend([pose(enemies[0],24,16,20),pose(enemies[1],18,24),
                    pose(enemies[3],24,17)])
    effects=b""
    t=np.arange(2048)/16000
    for f in (880,220,410,125):
        wave=100*np.sin(2*np.pi*(f*t+(1650 if f==410 else 420)*t*t))*np.minimum(400*t,1)*np.exp(-23*t)
        effects+=wave.astype(np.int8).tobytes()
    data=bytes(3)+bytes(pal)
    defines={}
    from scenery import spring_bubbles
    sections={"SPRING":b"".join(map(indexed,spring_bubbles())),"DIGITS":b"".join(map(indexed,digits)),"TILES":b"".join(map(indexed,tiles)),"ENEMY":b"".join(map(indexed,enemies)),"SWIM":b"".join(map(indexed,swimmer)),"LENS":b"".join(map(indexed,lens)),
              "STATUS":b"".join(map(indexed,bars)),"FX":effects,"SCENE":b"".join(map(indexed,scenes[:3]))}
    for key,blob in sections.items():
        data+=bytes((-len(data))%4)
        defines["REEF_"+key]=len(data)
        data+=blob
    data=aligned(data)
    inside=aligned(b"".join(map(indexed,scenes[3:])))
    defines.update(REEF_BYTES=len(data),DOME_BYTES=len(inside))
    defines["BUBBLE"]=indexed(Image.new("RGB",(1,1),"#c6fff4"))[0]
    zig=os.environ.get("ZIG","zig")
    with tempfile.TemporaryDirectory() as scratch:
        tmp=Path(scratch)
        (tmp/"layout.h").write_text("".join(f"#define {k} {v}\n" for k,v in defines.items()))
        asm=tmp/"sea.s"
        subprocess.run([zig,"cc","-target","mipsel-freestanding-none",
                        "-mcpu=mips1+soft_float+noabicalls","-mabi=32","-msoft-float",
                        "-mno-abicalls","-G0","-fno-pic","-fno-pie","-ffreestanding",
                        "-fno-stack-protector","-mno-check-zero-division","-mllvm","-disable-mips-delay-filler",
                        "-O2","-I","sdk","-I",tmp,"-S",HERE/"sea.c","-o",asm],check=True)
        code,_=build_r3000.build(zig,tmp,asm)
    disc=sdk.pack_disc("CRYSTAL SEA",6412,code,bridge_rom.supervisor_rom(),data+inside,
                       data_lba=48,audio_tracks=[score([38,41,33,45]),score([41,45,48,36])])
    html=(ROOT/"shell.html").read_text(encoding="utf8")
    html=html.replace("/*snes*/","/*\n"+ "\n".join(Path(f).read_text() for f in ("LICENSE-FS32","LICENSE-N32"))+"*/\n"+snes_build.snes_script())
    for part in ("cpu","machine","cd-audio","r3000","r3000-bus","pts2-host","cartridge-ui","drive-ui","sample-voice","panel"):
        js=Path(part+".js").read_text(encoding="utf8")
        if part=="panel":
            js=player_panel(js)
        html=html.replace("/*"+part+"*/",js)
    html=html.replace("/*images*/",json.dumps([base64.b64encode(disc).decode()]))
    face=(HERE/"face.html").read_text(encoding="utf8")
    aside=html[html.index("<aside>"):html.index("</aside>")].replace('id="start"','').replace('id="help"','').replace('id="reset"','').replace('id="full"','').replace('id="pause"','').replace('id="sound"','')
    html=html[:html.index("<main>")]+face.replace('id="hidden">','id="hidden">'+aside+"</aside>")+html[html.index("<script>"):]
    html=html[:html.index("<title>")]+"<title>Crystal Sea | SNES-CD</title>"+html[html.index("</title>")+8:]
    (HERE/"Crystal-Sea.ptscd").write_bytes(disc)
    (HERE/"index.html").write_text(html,encoding="utf8")

if __name__=="__main__":
    main()


