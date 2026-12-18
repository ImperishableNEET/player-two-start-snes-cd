#include "pts_cd.h"
#include "tables.h"
typedef unsigned char U;
typedef uint32_t W;
#define ADD(p) ((W)(uintptr_t)(p))
#define CMD(c,...) do{const W args[]={__VA_ARGS__};pts_submit(c,args,sizeof(args)/4);}while(0)
#define SIN(a) sine[(a)&1023]
#define ABS(x) ((x)<0?-(x):(x))
#define MIN(a,b) ((a)<(b)?(a):(b))
#define MAX(a,b) ((a)>(b)?(a):(b))
static union {
 struct {U pal[768],shade[9][256],sky[1024][128],sea[4096],tex[9][64][64],bot[64][64],gun[64][96],font[10][768],sound[3][4096];} a;
 U bytes[SECTORS*2048];
} assets;
#define A assets.a
static U fb[200][320];
typedef struct {W mode,dst,src,pal,len,u,v,du,dv;} Job;
static Job jobs[128];
static int n;
static void flush(void){if(n){CMD(PTS_INDEXED_BATCH,ADD(jobs),n);n=0;}}
static void column(int x,int top,int bottom,U*src,int shade,int log){
 if(bottom<=0||top>=200||bottom<=top)return;
 int step=(1<<(log+16))/(bottom-top),y=MAX(0,top);
 jobs[n++]=(Job){log<<8,ADD(&fb[y][x]),ADD(src),ADD(A.shade[shade]),MIN(bottom,200)-y,(y-top)*step,0,step,0};
 if(n==128)flush();
}
static void label(int x,int y,const char*s,int col){
 for(;*s;s++,x+=8)for(int j=0;j<10;j++)for(int i=0;i<8;i++)
 if(A.font[j][(*s-32)*8+i]){fb[y+j+1][x+i+1]=1;fb[y+j][x+i]=col;}
}
static int px=640,py=1920,z,eye=116,ang,dx,dy,t,gate,lift,remain=5,flash,won,vel,old,walking;
static int bot[5][3]={{6,7,1},{11,5,1},{12,10,1},{4,12,1},{14,7,1}};
static void fx(int i){CMD(PTS_SAMPLE_PLAY,i,i*4096,4096,16000,200,0,128);}
typedef struct {int lo,hi,mat;} Cell;
static Cell world[15][20];
static void put(int x,int y,int lo,int hi,int mat){world[y][x]=(Cell){lo,hi,mat};}
static void build(void){
 for(int x=1;x<19;x++)for(int y=1;y<14;y++){
  if((y==1||y==13)&&x%3==1)put(x,y,0,450+x%4*140,3);
  if(x==1&&(y==4||y==10))put(x,y,0,600,1);
  if(x==16&&y!=7&&y!=8)put(x,y,0,520,3);
  if(x==8&&y>=3&&y<=11)put(x,y,265,328,4);
  if(x==9&&(y==5||y==10))put(x,y,0,580,0);
  if(y==3&&x>=3&&x<=7)put(x,y,0,64*(x-2),4);
  if(y==11&&x>=8&&x<=11)put(x,y,0,328,4);
  if((x==5||x==11||x==14)&&(y==4||y==11)&&!world[y][x].hi)put(x,y,0,x==5?420:650,x==5?1:2);
  if((x==3||x==6||x==13)&&(y==5||y==9))put(x,y,0,x==6?175:110,3);
  if(x==18&&(y==6||y==9))put(x,y,0,630,8);
 }
}
static int floorAt(int x,int y){
 if(x<300||x>4800||y<300||y>3530)return 9999;
 Cell c=world[y>>8][x>>8];return c.lo>z+170?0:c.hi;
}
static int pass(int x,int y){
 for(int a=-38;a<=38;a+=76)for(int b=-38;b<=38;b+=76)
 if(floorAt(x+a,y+b)>z+70)return 0;
 return 1;
}
typedef struct {int d,y0,y1;} Clip;
static Clip clips[320][10];
static int planes[320];
static int visible(int x,int y,int dist){
 for(int i=planes[x]-1;i>=0;i--){
  Clip c=clips[x][i];if(c.d>=dist)break;
  if(y>=c.y0&&y<c.y1)return 0;
 }
 return 1;
}
typedef struct {int d,end,h,l,mat,u,side;} Hit;
static void cast(int x){
 int rx=dx-dy*(x-160)/161,ry=dy+dx*(x-160)/161;
 int ix=px>>8,iy=py>>8,sx=rx<0?-1:1,sy=ry<0?-1:1;
 int ax=1048576/MAX(1,ABS(rx)),ay=1048576/MAX(1,ABS(ry));
 int tx=(ax*(sx<0?(px&255):256-(px&255)))>>8,ty=(ay*(sy<0?(py&255):256-(py&255)))>>8;
 Hit hits[10];int k=0,dist=1,side=0;
 planes[x]=0;
 for(;;){
  Cell c=world[iy][ix];
  if(c.hi&&c.lo<c.hi){
   int u=side?px+((rx*dist)>>12):py+((ry*dist)>>12);
   hits[k++]=(Hit){MAX(8,dist),MIN(tx,ty),c.hi,c.lo,c.mat,(u>>2)&63,side};
   if(k==10||(!c.lo&&c.hi>eye+200))break;
  }
  if(tx<ty){ix+=sx;dist=tx;tx+=ax;side=0;}else{iy+=sy;dist=ty;ty+=ay;side=1;}
  if((unsigned)ix>=20||(unsigned)iy>=15)break;
 }
 while(k){
  Hit h=hits[--k];int top=100+(eye-h.h)*161/h.d,boty=100+(eye-h.l)*161/h.d;
  int shade=MIN(7,(h.d>>9)+h.side*2);
  int far=100+(eye-(eye>h.h?h.h:h.l))*161/MAX(1,h.end);
  // Mirror wall bands about the water plane.
  int a=100+(eye+h.l)*161/h.d,b=100+(eye+h.h)*161/h.d;
  if(a<200&&b>a){
   int ripple=(SIN(x*33+t*6)+SIN(x*13-t*9))>>10;
   jobs[n++]=(Job){6<<8,ADD(&fb[a][x]),ADD(A.tex[h.mat][(h.u+ripple)&63]),ADD(A.shade[8]),MIN(b,200)-a,(64<<16)-1,0,-(64<<16)/(b-a),0};
   if(n==128)flush();
  }
  if(eye>h.h)column(x,far,top,A.tex[3][h.u],shade,6);
  if(eye<h.l)column(x,boty,far,A.tex[3][h.u],6,6);
  column(x,top,boty,A.tex[h.mat][h.u],shade,6);
  clips[x][planes[x]++]=(Clip){h.d,MIN(top,far),MAX(boty,far)};
 }
}
static int target,burst,boomy;
static void drones(void){
 target=-1;
 int order[5],ds[5],xs[5],count=0;
 for(int i=0;i<5;i++)if(bot[i][2]){
  int a=bot[i][0]*256+128-px,b=bot[i][1]*256+128-py;
  int d=(a*dx+b*dy)>>12;if(d<60)continue;
  int cx=160+(((b*dx-a*dy)>>12)*161)/d;
  int j=count++;
  while(j&&ds[j-1]<d){ds[j]=ds[j-1];xs[j]=xs[j-1];order[j]=order[j-1];j--;}
  order[j]=i;ds[j]=d;xs[j]=cx;
 }
 for(int i=0;i<count;i++){
  int d=ds[i],cx=xs[i],id=order[i],s=MIN(176,32000/d);
  int cy=100+(eye-125-(SIN(t*6+id*234)>>8))*161/d;
  int l=cx-s/2,b=cy-s/2;
  for(int x=MAX(0,l);x<MIN(320,l+s);x++){
   int u=(x-l)*64/s;
   for(int y=MAX(0,b);y<MIN(200,b+s);y++){
    if(!visible(x,y,d))continue;
    U c=A.bot[(y-b)*64/s][u];if(c)fb[y][x]=c;
   }
  }
  if(ABS(cx-160)<MAX(12,s/3)&&visible(160,cy,d)&&cy>=0&&cy<200){target=id;if(!burst)boomy=cy;}
 }
}
// Distant wind farm, drawn behind the DDA silhouettes.
static void turbines(void){
 for(int i=0;i<9;i++){
  int bearing=((i*113+28-ang+512)&1023)-512;
  if(ABS(bearing)>150)continue;
  int cx=160+161*SIN(bearing)/SIN(256+bearing),cy=52+(i%3)*8;
  if(cx>=1&&cx<319)for(int y=cy;y<95;y++){
   fb[y][cx]=19;fb[y][cx+1]=24;if(y>cy+19)fb[y][cx-1]=19;
  }
  for(int blade=0;blade<3;blade++){
   int theta=t*2+i*117+blade*341;
   for(int j=0;j<25-i%3*4;j++){
    int x=cx+(SIN(theta)*j>>12),y=cy+(SIN(theta+256)*j>>12);
    if((unsigned)x<319){fb[y][x]=18;if(j<13)fb[y][x+1]=21;}
   }
  }
  if((unsigned)cx<319)fb[cy][cx]=(t&32)?95:47;
 }
}
static void render(void){
 // Perspective water spans, with a moving sun path in world space.
 for(int y=101;y<200;y++){
  int d=eye*161/(y-100),du=-dy*d/40,dv=dx*d/40;
  jobs[n++]=(Job){1,ADD(fb[y]),ADD(A.sea),ADD(A.shade[MIN(7,d>>9)]),320,
   (px<<14)+dx*d*4-160*du+t*3600,(py<<14)+dy*d*4-160*dv+SIN(y*19+t*4)*32,du,dv};
 }
 flush();
 for(int x=0;x<320;x++){
  int a=(ang+az[x])&1023;
  jobs[n++]=(Job){7<<8,ADD(&fb[0][x]),ADD(A.sky[a]),ADD(A.shade[0]),101,0,0,65536,0};
  if(n==128)flush();
  int arc=ABS(a-52);
  if(arc<40){
   int len=MIN(99,MAX(4,85-arc*2+(SIN(x*57+t*6)>>8)));
   jobs[n++]=(Job){7<<8,ADD(&fb[101][x]),ADD(A.sky[(a+(SIN(x*101+t*7)>>10))&1023]),ADD(A.shade[8]),len,100<<16,0,-65536,0};
  }
  if(n==128)flush();
 }
 flush();
 turbines();
 for(int x=0;x<320;x++)cast(x);
 flush();drones();
 if(burst>0){
  int age=24-burst;
  for(int i=0;i<54;i++){
   int r=(age*(6+i%15))>>3;
   int bx=160+(SIN(i*379)*r>>12),by=boomy+(SIN(i*379+256)*r>>12)+age*age/25;
   if((unsigned)bx<318&&(unsigned)by<198)fb[by][bx]=fb[by+1][bx]=fb[by][bx+1]=age<6?255:(i%2?79:47);
  }
 }
 for(int j=-16;j<=16;j++)for(int i=-16;i<=16;i++){
  int r=i*i+j*j;
  if(r<250)fb[174+j][25+i]=r>218?56:(!i||!j||(r>54&&r<70))?23:18;
 }
 for(int i=0;i<5;i++)if(bot[i][2]){
  int a=bot[i][0]*256+128-px,b=bot[i][1]*256+128-py;
  int x=25+((b*dx-a*dy)>>20),y=174-((a*dx+b*dy)>>20);
  if((x-25)*(x-25)+(y-174)*(y-174)<214)fb[y][x]=fb[y+1][x]=fb[y][x+1]=95;
 }
 fb[174][25]=fb[173][25]=fb[174][24]=fb[174][26]=63;
 int sway=walking?SIN(t*14)>>9:0;
 for(int y=0;y<64;y++)for(int x=0;x<96;x++){
  U c=A.gun[y][x];int v=y+144+(flash?6:0)+(ABS(sway)>>1);
  if(c&&v<200)fb[v][112+x+sway]=c;
 }
 if(flash)for(int i=0;i<42;i++){
  int w=1+((i*13+t)%9)*i/34;
  for(int j=-w;j<=w;j++)fb[106+i][160+j]=ABS(j)<w/2?255:79;
 }
 for(int j=-6;j<=6;j++)if(ABS(j)>2)fb[100+j][160]=fb[100][160+j]=target>=0?95:63;
 char str[]="SENTRIES  5";str[10]='0'+remain;
 label(9,7,remain?str:"GATE OPEN",remain?255:63);
 label(241,7,"TB / 01",79);
 for(int i=-40;i<=40;i++){
  int a=(ang+i*2)&1023;
  if(!(a&15))for(int h=0;h<(a%64?2:4);h++)fb[9+h][160+i]=12;
  if(!a)label(156+i,14,"E",79);
 }
 if(won){label(96,67,"CHANNEL SECURED",63);label(92,80,"START TO REPLAY",255);}
 CMD(PTS_INDEXED_FRAME,ADD(fb),ADD(A.pal),320,200);PTS_MMIO[0]=PTS_FLIP;
}
void pts_main(void){
 CMD(PTS_DISPLAY_MODE,320);CMD(PTS_PPU_COMPOSE,0,65535);
 CMD(PTS_READ_SECTORS,48,SECTORS,ADD(assets.bytes));
 while(PTS_MMIO[PTS_CD_BUSY])pts_wait_frame();
 CMD(PTS_DMA,0,ADD(A.sound),2,0,12288);CMD(PTS_CD_PLAY,2,0,1);
 build();int prev=PTS_MMIO[0];
 for(;;){
  t=PTS_MMIO[0];int dt=t-prev;prev=t;dt=MAX(1,MIN(dt,6));
  int p=PTS_SHARED(uint16_t,0);
  lift=MIN(328,MAX(0,164+(SIN(t*3)>>4)));
  put(12,11,0,lift,5);
  if(!remain)gate=MIN(400,gate+dt*5);
  for(int y=7;y<=8;y++)put(16,y,gate,420,6);
  ang=(ang+dt*((p&3)?2:4)*(!!(p&128)-!!(p&64)))&1023;dx=SIN(ang+256);dy=SIN(ang);
  int f=!!(p&16)-!!(p&32),s=!!(p&2048)-!!(p&1024);
  walking=f||s;
  int nx=px+((dx*f-dy*s)*dt*11>>12),ny=py+((dy*f+dx*s)*dt*11>>12);
  if(pass(nx,py))px=nx;
  if(pass(px,ny))py=ny;
  Cell here=world[py>>8][px>>8];
  int ground=floorAt(px,py);
  if((p&256)&&!(old&256)&&z<=ground+2)vel=19;
  for(int j=0;j<dt;j++){z+=vel;vel--;
   if(here.lo&&ground==0&&z+170>=here.lo){z=here.lo-171;vel=0;}
   if(z<=ground){z=ground;vel=0;}}
  eye=z+116+(walking?SIN(t*15)>>10:0);
  flash=MAX(0,flash-dt);burst=MAX(0,burst-dt);
  if(px>17*256&&!remain)won=1;
  if(won&&(p&8)&&!(old&8)){won=gate=z=vel=ang=0;px=640;py=1920;remain=5;for(int i=0;i<5;i++)bot[i][2]=1;}
  // Telemetry lives in the guest RAM top page below the stack reservation.
  volatile int *trace=(volatile int*)0x001e0000;
  trace[0]=px;trace[1]=py;trace[2]=z;trace[3]=ang;trace[4]=remain;trace[5]=won;trace[6]=lift;trace[7]=gate;
  int mask=0;for(int i=0;i<5;i++)if(bot[i][2])mask|=1<<i;trace[8]=mask;
  render();
  if((p&3)&&!flash){
   flash=8;fx(0);
   if(target>=0){burst=24;bot[target][2]=0;remain--;fx(1);if(!remain)fx(2);}
  }
  old=p;
 }
}
