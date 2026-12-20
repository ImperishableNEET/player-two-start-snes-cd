#include "pts_cd.h"
#include "layout.h"
typedef uint32_t U;
#define PTR(p) ((U)(uintptr_t)(p))
#define CMD(c,...) do { const U a[]={__VA_ARGS__}; pts_submit(c,a,sizeof(a)/4); } while(0)
_Alignas(4) static unsigned char reef[REEF_BYTES], dome[DOME_BYTES], fb[200][320];

#define SEA 4608
#define END (SEA+36*208)
#define ABS(n) ((n)<0?-(n):(n))
#define JUMP 257
#define RUN 514
static int x=42,y=99,fx,fy,vx,vy,face,progress,won,air,old;
static int grounded,grace,buffer,hp=3,hurt,checkpoint,clock,cam,pearls;
static unsigned char dead[36],taken[64];
static const int lanes[]={100,64,132,82,54,120,78,135,58,104,144,64,120,53,95,139,71,112,52,133,84,125,60,96};
static const int heights[]={168,152,136,168,136,104,152,120,152,
 168,136,104,136,152,120,152,120,136,
 168,152,120,104,136,152,120,104,136,
 168,136,120,152,120,104,136,152,168};
static void sound(int slot) {
 CMD(PTS_SAMPLE_PLAY,slot,slot*2048,2048,16000,195,0,128);
}
static void sprite(int x0,int y0,const unsigned char *pixels,int width,int height,int flip) {
 int left=x0<0?-x0:0,right=x0+width>320?320-x0:width;
 int first=y0<0?-y0:0,last=y0+height>200?200-y0:height;
 if(left>=right||first>=last)return;
 int step=flip?-1:1;
 int start=flip?width-1-left:left;
 for(int j=first;j<last;j++){
  const unsigned char *src=pixels+j*width+start;
  unsigned char *dst=fb[y0+j]+(x0+left);
  for(int i=0;i<right-left;i++){
   unsigned char c=src[i*step];
   if(c)dst[i]=c;
  }
 }
}
static int clamp(int x,int a,int b){return x<a?a:x>b?b:x;}

static int wave(int phase){
 int s=phase&127;
 return (s<64?s:127-s)-32;
}
static int spent=-1,rebounds,boost;
static int landing,stroke,gems,burst,burstX,burstY;
static void sparkle(int px,int py){
 burst=20;burstX=px;burstY=py;sound(0);
}
static int liftAt(int i){
 return i==12||i==16||i==21||i==25||i==29||i==33;
}
static int top(int i){
 return heights[i]+(liftAt(i)?wave(clock+i*17)/2:0);
}
static int width(int i){
 if(i==35)return 208;
 static const unsigned char widths[35]={
  208,176,160,208,144,160,192,160,176,
  192,160,176,144,176,176,160,144,176,
  208,176,160,144,176,192,160,144,176,
  192,176,144,176,176,160,144,176};
 return widths[i];
}
// Panorama and tile rows are word aligned in the disc pack. Camera motion
// can place a tile at any byte offset, so allow unaligned stores there.
typedef U Word __attribute__((may_alias));
typedef U UnalignedWord __attribute__((aligned(1),may_alias));
static void tile(int at,int h,int k){
 if(at<=cam-16||at>=cam+320||h<=-16||h>=200)return;
 int sx=at-cam;
 const unsigned char *pixels=reef+REEF_TILES+256*k;
 // level.artwork and scenery.details generate fully opaque terrain.
 if(k<6||(k>=10&&k<=30)){
  if((unsigned)sx>304){
   // Edge fragments are opaque too. Avoid a masked sprite loop per pixel.
   int left=sx<0?-sx:0,n=(sx>304?320-sx:16)-left;
   for(int j=h<0?-h:0;j<16&&h+j<200;j++){
    const unsigned char *src=pixels+j*16+left;
    unsigned char *dst=fb[h+j]+(sx+left);
    int a=0;
    for(;a+4<=n;a+=4)*(UnalignedWord*)(dst+a)=*(const UnalignedWord*)(src+a);
    for(;a<n;a++)dst[a]=src[a];
   }
   return;
  }
  int last=h>184?200-h:16;
  for(int j=h<0?-h:0;j<last;j++){
   const Word *src=(const Word *)(pixels+16*j);
   UnalignedWord *dst=(UnalignedWord *)(fb[h+j]+sx);
   dst[0]=src[0];dst[1]=src[1];dst[2]=src[2];dst[3]=src[3];
  }
 }else sprite(sx,h,pixels,16,16,0);
}
static void reset(int restart){
 if(restart){
  checkpoint=progress=pearls=won=air=clock=gems=burst=0;
  for(int i=0;i<64;i++)taken[i]=0;
  for(int i=0;i<36;i++)dead[i]=0;
  CMD(PTS_CD_PLAY,2,0,1);
 }
 won=0;burst=landing=boost=0;spent=-1;
 if(restart)rebounds=0;
 x=checkpoint+42;y=air?156:100;
 hp=3;hurt=85;stroke=0;vx=vy=fx=fy=buffer=grace=face=grounded=0;
}
static void damage(int side){
 if(hurt)return;
 if(--hp==0){reset(0);sound(3);return;}
 hurt=95;vx=side*570;vy=-620;sound(3);
}
static void integrate(int *coord,int *fraction,int speed){
 *fraction+=speed;
 *coord+=*fraction>>8;
 *fraction&=255;
}
static int approach(int a,int b,int step){
 return a<b?clamp(a+step,a,b):clamp(a-step,b,a);
}
// Each rocky outcrop occupies a contiguous vertical span. Split arches
// have an open bypass above or below the central rock.
static int crystalFork(int i){return i==3||i==10||i==18;}
static int forkAt(int i){return crystalFork(i)||i==7||i==13||i==21;}
static int roof(int i){return i==0||i==5||i==9||i==15||i==20;}
static int seabed(int i){return i==2||i==7||i==12||i==17||i==23;}
static int radius(int i){return i%8==6?30:i<6?43:34;}
static int ledge(int i){
 switch(i){
  case 3:case 14:case 22:case 31:return 106;
  case 4:case 15:case 23:case 32:return 82;
  case 5:case 16:case 24:case 33:return 65;
  default:return 0;
 }
}
// The bell contracts before a fast upward pulse, then drifts down.
static int bellPhase(int i){return (clock+37*i)&127;}
static int bellY(int i){
 int t=bellPhase(i);
 return t<32?158-4*t:30+(t-32)*4/3;
}
// Later guards wind up for 24 ticks, dash across the landing, then recover.
static int guardPhase(int i){return (clock+11*i)&127;}
static int guardX(int i){
 int t=guardPhase(i);
 if(i<9)return 48+wave(t)/2;
 return t<24?92+t/3:t<48?100-3*(t-24):28+(t-48)*4/5;
}
static int ledgeStart(int i){return i==14||i==23||i==32?64:32;}
static int ledgeEnd(int i){return i==15||i==22||i==31?144:176;}
static void prize(int id,int px,int py){
 if(gems&(1<<id))return;
 if(ABS(x-px)<14&&ABS(y-py)<16){
  gems|=1<<id;sparkle(px,py);
 }else tile(px-8,py-8,33+((clock>>3)&1));
}
static void swim(int dx,int dy,int p){
 int speed=p&RUN?550:224;
 vx=approach(vx,dx*speed,dx?(dx*vx<0?44:26):16);
 // Each new press gives one impulse. Water drag then limits sinking speed.
 int section=x/192;
 int current=section%4==2&&x%192<89;
 vy=clamp(vy+(vy<0?17:11)+(current?6:0),-680,current?420:300);
 if(buffer){
  vy=dy<0?-660:dy>0?-350:-540;
  stroke=18;
  buffer=0;
  sound(2);
 }else if(stroke)stroke--;
 int before=x;
 integrate(&x,&fx,vx);integrate(&y,&fy,vy);
 x=clamp(x,14,SEA);
 if(y<35||y>174){y=clamp(y,35,174);vy=fy=0;}
 for(int i=clamp(section-1,0,23);i<=clamp(section+1,0,23);i++){
  int offset=i*192+116;
  int gap=radius(i);
  if(x>offset-8&&x<offset+56){
   int lo=roof(i)?35:lanes[i]-gap+11;
   int hi=seabed(i)?174:lanes[i]+gap-11;
   if(forkAt(i)){
    if(y<100){lo=35;hi=74;}
    else{lo=126;hi=174;}
   }
   if((y<lo||y>hi)&&(before<=offset-8||before>=offset+56)){
    x=before;vx=fx=0;
   }else if(y<lo||y>hi){y=clamp(y,lo,hi);vy=fy=0;}
   if(i%8==6&&ABS(x-offset-24)<21&&!(progress&(1<<(i/8)))){
    progress|=1<<(i/8);sparkle(x,y);
   }
  }
  if(i%4==3&&ABS(x-i*192-46)<16&&ABS(y-bellY(i))<17)
   damage(x<i*192+46?-1:1);
 }
 if(x>=SEA-12){
  if(progress!=7){x=SEA-12;return;}
  air=1;checkpoint=SEA;x=SEA+18;y=76;vx=vy=0;
  CMD(PTS_CD_PLAY,3,0,1);sound(1);
 }else if(x>checkpoint+1536&&progress&1<<((x/1536)-1))checkpoint=x/1536*1536;
}
// Spring lips are just below the landing. A late landing can touch the
// right rim with a heel. Never catch someone already underneath a platform.
static int hasSpring(int i){return i==4||i==12||i==20||i==21||i==25||i==29;}
static int springX(int i){return SEA+(i+1)*208-20;}
static int springTop(int i){return top(i+1)+6+wave(clock+17*i)/8;}
static void walk(int dx,int p){
 if(boost)boost--;
 if(landing)landing--;
 int speed=p&RUN?810:495;
 int reversing=dx*vx<0;
 if(grounded){
  vx=approach(vx,dx*speed,dx&&reversing?88:27);
 }else if(dx){
  // Brake harder against existing momentum than when accelerating in air.
  vx=approach(vx,dx*speed,reversing?42:24);
 }
 // With the pad centered the jump carries its takeoff momentum.
 if(grounded)grace=5;
 else if(grace)grace--;
 if(buffer&&grace){
  vy=-1200-ABS(vx)*5/24;
  grounded=grace=buffer=0;sound(2);
 }
 if(!boost&&!(p&JUMP)&&vy<-600)vy=-600;
 vy=clamp(vy+((p&JUMP)&&vy<0?43:66),-1600,1480);
 int last=y;
 integrate(&x,&fx,vx);integrate(&y,&fy,vy);
 if(y<32){y=32;vy=fy=0;}
 x=clamp(x,SEA+10,END-14);
 int i=(x-SEA)/208,local=(x-SEA)%208;
 grounded=0;
 for(int j=clamp(i-1,0,35);j<=clamp(i+1,0,35);j++){
  int u=x-SEA-j*208;
  int high=ledge(j);
  if(high&&!(p&32)&&u>=ledgeStart(j)-4&&u<=ledgeEnd(j)+10&&vy>=0&&last<=high-12&&y>=high-12){
   if(vy>650)landing=5;
   grounded=1;y=high-12;vy=fy=0;
  }
  if(u<-6||u>width(j)+6)continue;
  int floor=top(j)-12;
  if(vy>=0&&last<=floor+1&&y>=floor){
   if(vy>650)landing=5;
   grounded=1;y=floor;vy=fy=0;
   if(j%9==0&&checkpoint<SEA+j*208){
    checkpoint=SEA+j*208;hp=3;sound(0);
   }
  }
 }
 if(grounded){spent=-1;boost=0;}
 else if(vy>=0){
  for(int j=i?i-1:0;j<=i;j++){
   if(!hasSpring(j)||spent==j||ABS(x-springX(j))>22)continue;
   int lip=springTop(j)-12;
   if(last>lip+1||y<lip)continue;
   spent=j;rebounds++;grace=buffer=fy=0;y=lip;
   // A hands-off rebound clears the rim. A held jump retains its full arc.
   vy=(p&JUMP)?-1510:-1090;boost=14;
   sparkle(springX(j),lip+20);sound(2);
   break;
  }
 }
 if(i%3==2&&i!=29&&!dead[i]){
  int ex=guardX(i);
  if(ABS(local-ex)<16&&ABS(y-top(i)+12)<19){
   if(vy>=0&&last<=top(i)-24){
    dead[i]=1;vy=p&JUMP?-1140:-810;sparkle(x,y+12);
   }else damage(local<ex?-1:1);
  }
 }
 if(y>219){reset(0);sound(3);}
 if(x>END-65&&grounded){won=1;sound(0);}
}
static inline void copyWords(Word *restrict dst,const Word *restrict src,int count){
 // Keep the freestanding target independent of libc memcpy.
 for(;count>=8;count-=8,src+=8,dst+=8){
  dst[0]=src[0];dst[1]=src[1];dst[2]=src[2];dst[3]=src[3];
  dst[4]=src[4];dst[5]=src[5];dst[6]=src[6];dst[7]=src[7];
 }
 for(int k=0;k<count;k++)dst[k]=src[k];
}
static void statusBar(int index){
 // scenery.labels draws a solid rounded rectangle from (1,1) to
 // (158,18), radius 5. Only its left and right edges need masking.
 const unsigned char *bar=reef+REEF_STATUS+3200*index;
 for(int row=1;row<=18;row++){
  const unsigned char *src=bar+160*row;
  unsigned char *dst=fb[4+row]+5;
  for(int k=0;k<8;k++){
   if(src[k])dst[k]=src[k];
   if(src[152+k])dst[152+k]=src[152+k];
  }
  const Word *in=(const Word *)(src+8);
  UnalignedWord *out=(UnalignedWord *)(dst+8);
  for(int k=0;k<36;k+=4){
   out[k]=in[k];out[k+1]=in[k+1];out[k+2]=in[k+2];out[k+3]=in[k+3];
  }
 }
}
static void draw(int t){
 int zone=air?3+(x-SEA)/1872:x/1536;
 int theme=10+zone*3;
 const int page=512;
 int shift=(cam/4)%page;
 const unsigned char *scene=air?dome+(zone-3)*102400:reef+REEF_SCENE+zone*102400;
 for(int row=0;row<200;row++){
  int scroll=((shift+(air?0:(wave(t+row*2)>>3)+4))&(page-1))>>2;
  const Word *src=(const Word *)(scene+row*page);
  Word *dest=(Word*)fb[row];
  int split=page/4-scroll;
  if(split>=80)copyWords(dest,src+scroll,80);
  else{
   copyWords(dest,src+scroll,split);
   copyWords(dest+split,src,80-split);
  }
 }
 for(int j=0;j<7;j++){
  int sx=((j*91+t/2-cam/2)&511)-24;
  int sy=54+(j*31)%90+wave(t/2+j*7)/5;
  tile(cam+sx,sy,31+((t/10+j)&1));
 }
 int first=air?(cam-SEA)/208:cam/192;
 for(int i=first;i<=first+2&&i<(air?36:24);i++){
  int start=air?SEA+i*208:i*192;
  int px,py;
  if(!air){
   int at=start+116,r=radius(i);
   for(int k=0;k<48;k+=16){
    if(forkAt(i)){
     tile(at+k,84,theme+1);tile(at+k,100,theme+2);
     continue;
    }
    if(!roof(i))for(int h=lanes[i]-r-16;h>-16;h-=16)
     tile(at+k,h,theme+(h==lanes[i]-r-16?2:0));
    if(!seabed(i))for(int h=lanes[i]+r;h<200;h+=16)
     tile(at+k,h,theme+(h==lanes[i]+r?1:0));
   }
   if(crystalFork(i))prize(i/8,at+24,i==10?51:150);
   if(i%8==6&&!(progress&(1<<(i/8))))
    sprite(at+16-cam,lanes[i]-8,reef+REEF_LENS+256*((t/8)&1),16,16,0);
   if(i%4==3){
    int phase=bellPhase(i),cy=bellY(i);
    int pose=phase>=112?4:phase<32?5:(phase>>4)&1;
    sprite(start+34-cam,cy-12,reef+REEF_ENEMY+576*pose,24,24,0);
    if(phase<24)tile(start+38,cy+12+phase,37);
   }
   if(i%4==2)for(int j=0;j<4;j++)tile(start+78,35+(t+j*39)%146,35);
   px=start+73;py=clamp(lanes[i]+(i%2?26:-26),42,164);
   // Offer a healing detour in the channel opposite the direct route.
   if(forkAt(i)){px=at+24;py=(i==10||i==13)?148:54;}
   if(i%8==0)tile(start+20,145,7);
   if(i==23)tile(SEA-28,91,9);
  }else{
   int floor=top(i),w=width(i);
   for(int k=clamp(cam-start,0,w)&~15;k<w&&start+k<cam+320;k+=16){
    tile(start+k,floor,theme+(liftAt(i)?2:1));
    if(!liftAt(i))
     for(int h=floor+16;h<200;h+=16)tile(start+k,h,theme);
   }
   if(hasSpring(i)&&spent!=i){
    int bx=springX(i),by=springTop(i);
    sprite(bx-16-cam,by,reef+REEF_SPRING+768*((clock>>3)&3),32,24,0);
    tile(bx-8+wave(clock*2)/6,by+24+((clock>>1)&15),37);
   }
   int high=ledge(i);
   if(high){
    for(int k=ledgeStart(i);k<ledgeEnd(i);k+=16)tile(start+k,high,5);
    if(i==5||i==16||i==24||i==33)prize(3+i/9,start+104,high-15);
   }
   if(liftAt(i))tile(start+w/2-8,floor+16,38);
   if(i%9==0)tile(start+14,floor-16,7);
   if(i%3==2&&i!=29&&!dead[i]){
    int phase=guardPhase(i),ex=start+guardX(i);
    int dash=i>=9&&phase>=24&&phase<48;
    int pose=i>=9&&phase<24?6:2+((clock>>(dash?2:3))&1);
    sprite(ex-12-cam,floor-24,reef+REEF_ENEMY+576*pose,24,24,dash);
    if(dash)tile(ex+9,floor-14,37);
    if(pose==6&&phase>=12)tile(ex-8,floor-34,36);
   }
   px=start+w-24;py=high?high-16:floor-50;
   if(high)px=start+ledgeEnd(i)-16;
   else if(i<35&&w<=160){px=start+(w+208)/2;py=floor-64;}
   if(i==35){
    for(int h=56;h<floor;h+=16)tile(END-45,h,4);
    sprite(END-45-cam,40,reef+REEF_LENS+256*((t/5)&1),16,16,0);
   }
  }
  int id=i+(air?24:0);
  if(!taken[id]){
   tile(px-8,py-8,6);
   if(!won&&ABS(x-px)<14&&ABS(y-py)<16){
    taken[id]=1;pearls++;if(pearls%5==0&&hp<3)hp++;sparkle(px,py);
   }
  }
 }
 if(!air)for(int i=0;i<21;i++){
  int bx=(i*73+t/3)%319,by=180-(t+i*29)%151;
  fb[by][bx]=fb[by+1][bx+1]=BUBBLE;
 }
 if(burst){
  int d=22-burst;
  for(int j=-1;j<=1;j+=2){
   tile(burstX+j*d-8,burstY-8-d,36);
   tile(burstX+j*d-8,burstY-8+d/2,36);
  }
 }
 if(!air)tile(x+(face?6:-20),y-10-(t%22),37);
 if(air&&grounded&&vx&&((vx<0)!=face))tile(x+(face?5:-19),y,37);
 int frame;
 if(!air)frame=stroke?3-stroke/6:0;
 else if(!grounded)frame=vy<0?2:0;
 else if(landing)frame=6;
 else if(vx&&((vx<0)!=face))frame=7;
 else frame=4+(vx!=0&&((t/(ABS(vx)>500?5:9))&1));
 if(!hurt||!(t&4))sprite(x-cam-12,y-12,reef+REEF_SWIM+576*frame,24,24,face);
 statusBar(won?(gems==127?8:7):zone);
 for(int j=0;j<3;j++)if(progress&(1<<j))
  sprite(218+j*14,6,reef+REEF_LENS,16,16,0);
 for(int j=0;j<7;j++)if(gems&(1<<j))tile(cam+5+14*j,23,33);
 for(int j=0;j<hp;j++)tile(cam+265+16*j,6,8);
 tile(cam+181,5,6);
 for(int j=0;j<2;j++){
  int digit=j?pearls%10:pearls/10;
  sprite(198+j*10,7,reef+REEF_DIGITS+120*digit,10,12,0);
 }
 for(int i=0;i<300;i++)fb[195][i+10]=i<x*300/END?BUBBLE:0;
 CMD(PTS_INDEXED_FRAME,PTR(fb),PTR(reef),320,200);
 PTS_MMIO[0]=PTS_FLIP;
}
void pts_main(void){
 CMD(PTS_DISPLAY_MODE,320);
 CMD(PTS_PPU_COMPOSE,0,65535);
 CMD(PTS_READ_SECTORS,48,REEF_BYTES/2048,PTR(reef));
 while(PTS_MMIO[PTS_CD_BUSY])pts_wait_frame();
 CMD(PTS_DMA,0,PTR(reef+REEF_FX),2,0,8192);
 CMD(PTS_READ_SECTORS,48+REEF_BYTES/2048,DOME_BYTES/2048,PTR(dome));
 while(PTS_MMIO[PTS_CD_BUSY])pts_wait_frame();
 CMD(PTS_CD_PLAY,2,0,1);

 int previous=PTS_MMIO[0];
 for(;;){
  int t=PTS_MMIO[0],p=PTS_SHARED(uint16_t,0);
  int dt=clamp(t-previous,1,5);previous=t;
  if((p&3076)==3076&&(old&3076)!=3076){
   if(air)reset(1);
   else {
    air=1;progress=7;checkpoint=SEA;
    reset(0);
    CMD(PTS_CD_PLAY,3,0,1);
   }
  }else if((p&4)&&!(old&4))reset(0);
  if(won&&(p&8)&&!(old&8))reset(1);
  if((p&JUMP)&&!(old&JUMP))buffer=6;
  int dx=!!(p&128)-!!(p&64),dy=!!(p&32)-!!(p&16);
  if(dx)face=dx<0;
  for(int i=0;i<dt&&!won;i++){
   clock++;if(burst)burst--;
   if(hurt)hurt--;
   if(air)walk(dx,p);else swim(dx,dy,p);
   if(buffer)buffer--;
  }
  cam=air?clamp(x-114,SEA,END-320):clamp(x-114,0,SEA-320);
  volatile int *trace=(volatile int*)0x1e0000;
  trace[0]=x;trace[1]=y;trace[2]=progress;trace[3]=air;trace[4]=won;
  trace[5]=grounded;trace[6]=vx;trace[7]=vy;trace[8]=hp;trace[9]=checkpoint;trace[10]=pearls;trace[11]=gems;trace[12]=rebounds;trace[13]=spent;
  draw(t);old=p;pts_wait_frame();
 }
}






