#include "OutboxV056.h"
#include <cassert>
int main(){
  OutboxV056 o;uint8_t key[32]={1}, other[32]={2};
  o.sent(key,1700000000,0,"test",11,1000,0);
  auto i=o.find(1);assert(i&&!i->heard);o.activity(other,1000);assert(!i->heard);o.activity(key,1000);assert(i->heard && i->heardAt==1000);assert(!o.ready(15999));assert(o.ready(16000)==i);
  i->retries=6; i->due=16000; assert(!o.ready(16000));assert(!strcmp(o.state(*i,16000,false),"LIMIT"));assert(o.request(1,true,16000)&&i->flood);assert(o.ready(16000)==i);o.retryResult(*i,true,12,1000,16000);assert(i->retries==7&&!i->manual);assert(!o.ready(50000));assert(o.request(1,false,50000));assert(o.ready(50000)==i);o.retryResult(*i,true,13,1000,50000);assert(!o.request(1,false,100000));assert(!o.ready(100000));assert(o.ack(13)==i);o.complete(*i,100000,1700000100);assert(o.count()==0&&o.delivered==1);auto r=o.receipt(0);assert(r&&r->id==1&&r->retries==8&&r->timestamp==1700000000&&r->ackEpoch==1700000100&&r->delayMs==100000);
  assert(!o.heartbeatReady(100000));o.setHeartbeat(900,100000);assert(!o.heartbeatReady(999999));assert(o.heartbeatReady(1000000));o.heartbeatResult(true,1000000,12345);assert(o.heartbeatSent==1&&o.heartbeatDue==1912345);assert(!o.heartbeatReady(1912344));assert(o.heartbeatReady(1912345));o.heartbeatResult(false,1912345,0);assert(o.heartbeatDue==1942345);o.setHeartbeat(0,1942345);assert(!o.heartbeatReady(4000000));
  for(unsigned n=0;n<9;n++){o.sent(key,100+n,0,"test",100+n,1000,1000*n);auto i=o.ack(100+n);assert(i);o.complete(*i,1000*n+100,101+n);}assert(o.historyCount==6&&o.receipt(0)->timestamp==108&&o.receipt(5)->timestamp==103&&!o.receipt(6));
  puts("Alpha 2 manual retry cap, activity, receipts, heartbeat tests PASS");
}
