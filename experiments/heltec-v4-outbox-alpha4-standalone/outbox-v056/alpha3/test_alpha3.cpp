#include "Alpha3Logic.h"
#include <cassert>
#include <cstdio>
int main(){
 for(int n=1;n<=6;n++){Alpha3Taps t;uint32_t now=0;t.poll(false,now);for(int j=0;j<n;j++){now+=50;assert(!t.poll(true,now));now+=31;assert(!t.poll(true,now));now+=50;assert(!t.poll(false,now));now+=31;assert(!t.poll(false,now));}assert(!t.poll(false,now+299));assert(t.poll(false,now+300)==(n<=5?n:0));}
 Alpha3Taps t;t.poll(false,0);t.poll(true,100);t.poll(true,131);assert(t.poll(true,1131)==6);t.poll(false,1200);t.poll(false,1231);assert(t.poll(false,1600)==0);
 Alpha3Signal s;assert(!s.fresh(0));s.sample(-8,2,true,100);assert(s.fresh(600099)&&!s.fresh(600100));assert(s.bars(-8)==1&&s.bars(0)==3&&s.bars(5)==4);
 Alpha3PathEvidence p;p.hop(1,false,true);assert(p.result()==p.RELAY_ONLY);p.hop(2,true,false);assert(p.result()==p.UNKNOWN);p.hop(1,true,false);assert(p.result()==p.REPEATER);
 Alpha3Groups<8,165> g;uint8_t key[32]={1},data[6]={1,2,3,4,0,'X'},h[8]={1},h2[8]={2};assert(g.enabled&&!g.any);g.enabled=false;assert(!g.add(0,key,data,6,h,0));g.enabled=true;auto i=g.add(0,key,data,6,h,0);assert(i&&g.count()==1);assert(!g.echo(h,p.REPEATER));g.tx(h,true,100);assert(!g.echo(h,p.RELAY_ONLY)&&g.count()==1);assert(!g.echo(h,p.UNKNOWN)&&g.count()==1);assert(!g.ready(90099));assert(g.ready(90100)==i);++i->attempt;g.allocated(*i,h2,90100);g.tx(h2,true,90200);assert(g.echo(h,p.REPEATER)&&g.count()==0&&g.confirmed==1);
 i=g.add(0,key,data,6,h,100000);g.tx(h,true,100100);g.any=true;assert(g.echo(h,p.RELAY_ONLY));i=g.add(0,key,data,6,h,200000);g.maintain(1100000);assert(!g.count()&&g.expired==1);g.any=false;i=g.add(0,key,data,6,h,1200000);g.tx(h,true,1200001);for(unsigned n=1;n<=3;n++){assert(g.request(*i,1200000+n*100000));assert(g.ready(1200000+n*100000)==i);i->attempt=n;h2[0]=n+1;g.allocated(*i,h2,1200000+n*100000);g.tx(h2,true,1200001+n*100000);}assert(!g.request(*i,1600000));assert(!g.ready(1600000));assert(g.echo(h,p.REPEATER));
 Alpha3Signal wrap;wrap.sample(1,2,true,0xfffffff0u);assert(wrap.fresh(0x10u));
 puts("Alpha3 gesture, signal, strict path and group queue tests PASS");}
