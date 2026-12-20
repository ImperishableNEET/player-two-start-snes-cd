()=>{
 const state=new Int32Array(deck.mem.buffer,0x1e0000,11);
 const lanes=[100,64,132,82,54,120,78,135,58,104,144,64,120,53,95,139,71,112,52,133,84,125,60,96];
 let release=0,ticks=0,prev=0,retries=0,old=0,furthest=0,stuck=0;
 let kick=0;
 window.inputs=[];
 while(ticks++<18000){
  const [x,y,mask,air,won,ground,vx,vy]=state;
  if(won)return [ticks,retries,...state];
  if(x<prev-100){retries++; console.log("Retry at "+prev+" "+ticks)}
  if(Math.floor(x/500)>Math.floor(furthest/500))console.log("At "+x+" tick "+ticks);
  if(x>furthest){furthest=x;stuck=0}
  else if(++stuck>3200)return ['stuck',furthest,...state];
  prev=x;
  let p=130;
  if(!air){
   const i=Math.min(23,Math.floor((x+19)/192));
   const target=i===3||i===18?150:i===10?51:lanes[i];
   const delta=y-target;
   if(ticks>=kick+10&&delta>5&&vy>=-150)kick=ticks;
   if(kick&&ticks<kick+5)p|=1|(delta>33?16:delta<16?32:0);
   if(Math.abs(delta)>21&&x%192<103)p&=~128;
  }else{
   const i=Math.floor((x-4608)/208),u=(x-4608)%208;
   p|=32; // Pass through upper ledges on this lower-route test.
   const launch=98+(retries%5)*6;
   if(!ground||u>=launch&&i<35)p|=1;
   if(ground&&(old&1))release=ticks+4;
   if(ticks<release)p&=~1;
  }
  inputs.push(p);old=p;
  deck.tick([p,0,0,0]);
 }
 return ['limit',...state]
}




