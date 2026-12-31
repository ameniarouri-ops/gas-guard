#include <cassert>
#include <cstdio>
#include "../firmware/logic.h"
static State feed(Detector& d,int raw,int count,bool reset=false){
  State s=d.state; while(count--) s=d.update(raw,reset); return s;
}
int main(){
  {Detector d;assert(d.state==FAULT);assert(feed(d,500,4)==FAULT);assert(feed(d,500,1)==SAFE);}
  {Detector d;feed(d,500,5);assert(feed(d,3000,1)==SAFE);}
  {Detector d;feed(d,500,5);assert(feed(d,3000,6)==ALARM);assert(feed(d,500,10)==ALARM);assert(feed(d,500,1,true)==SAFE);}
  {Detector d;feed(d,500,5);feed(d,3000,5);assert(feed(d,3000,1,true)==ALARM);}
  {Detector d;feed(d,500,5);assert(feed(d,0,3)==FAULT);assert(feed(d,500,8)==FAULT);assert(feed(d,500,1,true)==SAFE);}
  {Detector d;feed(d,500,5);assert(feed(d,4095,5)==ALARM);}
  {Detector d;feed(d,1999,10);assert(d.state==SAFE);}
  puts("All detector tests passed");
}
