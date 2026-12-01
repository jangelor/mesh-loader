#!/usr/bin/env python3
"""Incremental UI patch; requires successfully installed Alpha 1. No flash."""
from pathlib import Path
import argparse, shutil, datetime, sys
p=argparse.ArgumentParser(); p.add_argument('--source',required=True); a=p.parse_args()
root=Path(a.source).expanduser().resolve(); f=root/'examples/companion_radio'; here=Path(__file__).resolve().parent
paths={k:f/v for k,v in {'h':'MyMesh.h','c':'MyMesh.cpp','ob':'OutboxV056.h','u':'ui-new/UITask.cpp','uh':'ui-new/UITask.h'}.items()}
s={k:v.read_text() for k,v in paths.items()}
def one(k,old,new):
    if s[k].count(old)!=1: raise SystemExit('STOP: unexpected '+k+' anchor '+repr(old))
    s[k]=s[k].replace(old,new,1)
if 'FAKETEC_OUTBOX_ALPHA2' in s['c']:
    if all(x in s[k] for k,x in [('h','getOutboxSlot'),('u','FAKETEC_OUTBOX_ALPHA2_UI'),('uh','onOutboxDelayedAck')]) and s['ob']==(here/'OutboxV056.h').read_text():
        print('Alpha 2 already installed; rebuilding.'); sys.exit(0)
    raise SystemExit('STOP: partial or different Alpha 2 installation.')
if 'FAKETEC_OUTBOX_V056' not in s['c'] or 'FAKETEC_RELAY_PERSIST_V055' not in s['c'] or 'OutboxV056 outbox_v056;' not in s['h']:
    raise SystemExit('STOP: tested Alpha 1 on v0.5.5 required.')
# Match exact known Alpha 1 queue header (not a future custom build).
import hashlib
if hashlib.sha256(paths['ob'].read_bytes()).hexdigest()!='b158ef98e69a8b5aedaa930d810cd43e9acb4e28e212fc9086c725532a6e65ac':
    raise SystemExit('STOP: installed Alpha 1 queue header differs. No files changed.')
one('h','      virtual void onACKRecv(uint32_t ack_crc) { }','''      virtual void onACKRecv(uint32_t ack_crc) { }
      virtual void onOutboxDelayedAck() { }''')
one('h','  int sendMessage(const ContactInfo& recipient, uint32_t timestamp, uint8_t attempt, const char* text, uint32_t& expected_ack, uint32_t& est_timeout);','''  int sendMessage(const ContactInfo& recipient, uint32_t timestamp, uint8_t attempt, const char* text, uint32_t& expected_ack, uint32_t& est_timeout);
  int outboxCount() const { return outbox_v056.count(); }
  bool outboxPaused() const { return outbox_v056.paused; }
  bool outboxEnabled() const { return outbox_v056.enabled; }
  void outboxPause(bool p) { outbox_v056.paused=p; }
  const OutboxV056::Item* getOutboxSlot(unsigned slot) const { return slot<OutboxV056::CAP && outbox_v056.items[slot].used ? &outbox_v056.items[slot] : nullptr; }
  const OutboxV056::Receipt* getOutboxReceipt(unsigned i) const {return outbox_v056.receipt(i);}
  unsigned outboxHistoryCount() const {return outbox_v056.historyCount;}
  uint32_t outboxNow() const {return _ms->getMillis();}
  uint32_t outboxWait(const OutboxV056::Item& i) const {return outbox_v056.waitMs(i,_ms->getMillis());}
  const char* outboxState(const OutboxV056::Item& i) const {return outbox_v056.state(i,_ms->getMillis(),_mgr->getOutboundTotal()>0);}
  const char* outboxName(const uint8_t* key) {auto c=lookupContactByPubKey(key,PUB_KEY_SIZE);return c?c->name:"Unknown";}
  bool outboxRequest(uint16_t id,bool flood) {return outbox_v056.request(id,flood,_ms->getMillis());}
  unsigned outboxRetryAll() {unsigned n=0;for(auto &i:outbox_v056.items)if(i.used&&outboxRequest(i.id,false))++n;return n;}
  bool outboxCancel(uint16_t id) {auto i=outbox_v056.find(id);if(!i)return false;i->used=false;return true;}''')
one('c','// FAKETEC_OUTBOX_V056','// FAKETEC_OUTBOX_V056\n// FAKETEC_OUTBOX_ALPHA2')
one('c','  auto item = outbox_v056.ready(now);\n  if (!item) return;','''  auto item = outbox_v056.ready(now);
  if (!item) {
    // Optional local presence. Do not spend airtime while a retry is ready.
    if (outbox_v056.heartbeatReady(now)) {
      bool ok=advert(); // existing native zero-hop self advertisement
      uint32_t jitter=((uint32_t)self_id.pub_key[0]*257u+outbox_v056.heartbeatSent*7919u)%60000u;
      outbox_v056.heartbeatResult(ok,now,jitter);
    }
    return;
  }''')
one('c','      outbox_v056.complete(*item);','''      bool delayed=item->retries>0;
      outbox_v056.complete(*item,_ms->getMillis(),getRTCClock()->getCurrentTime());''')
one('c','      if (_listener) { _listener->onACKRecv(token); if(appToken!=token) _listener->onACKRecv(appToken); }','''      if (_listener) { _listener->onACKRecv(token); if(appToken!=token) _listener->onACKRecv(appToken); if(delayed)_listener->onOutboxDelayedAck(); }''')
one('c','else if(!strcmp(arg,"retry all")) {for(auto &x:outbox_v056.items)if(x.used)outbox_v056.request(x.id,false,now);}', '''else if(!strcmp(arg,"retry all")) {unsigned n=outboxRetryAll();snprintf(reply,130,"%u scheduled (paced)%s",n,outbox_v056.paused?"; PAUSED":!outbox_v056.enabled?"; OFF":"");return true;}
    else if(!strcmp(arg,"history")) {
      unsigned pos=0;reply[0]=0;
      for(unsigned n=0;n<outbox_v056.historyCount;n++) {auto r=outbox_v056.receipt(n);int l=snprintf(reply+pos,130-pos,"#%u %.9s ACK %lus; ",(unsigned)r->id,outboxName(r->key),(unsigned long)(r->delayMs/1000));if(l<0||(unsigned)l>=130-pos)break;pos+=l;}
      if(!pos)strcpy(reply,"No recent ACKs");return true;
    } else if(!strncmp(arg,"receipt ",8)) {
      char* end=nullptr;unsigned long index=strtoul(arg+8,&end,10);auto r=(!*end&&end!=arg+8&&index>0&&index<=outbox_v056.historyCount)?outbox_v056.receipt(index-1):nullptr;
      if(!r)strcpy(reply,"receipt 1 = newest ACK");else snprintf(reply,130,"#%u %.12s sent %lu ACK %lu delay %lus retries %u",(unsigned)r->id,outboxName(r->key),(unsigned long)r->timestamp,(unsigned long)r->ackEpoch,(unsigned long)(r->delayMs/1000),(unsigned)r->retries);return true;
    } else if(!strncmp(arg,"heartbeat",9)&&(arg[9]==0||arg[9]==' ')) {
      const char* v=arg+9;while(*v==' ')++v;
      if(!strcmp(v,"off"))outbox_v056.setHeartbeat(0,now);
      else if(*v) {char* end=nullptr;unsigned long sec=strtoul(v,&end,10);if(end==v||*end||sec<300||sec>3600){strcpy(reply,"heartbeat off or 300..3600 seconds");return true;}outbox_v056.setHeartbeat(sec,now);}
      snprintf(reply,130,"Heartbeat %lus; local only; queued %lu; RAM",(unsigned long)(outbox_v056.heartbeatMs/1000),(unsigned long)outbox_v056.heartbeatSent);return true;
    }''')
one('c','if(show) {snprintf(reply,130,"#%u age %lus retry %u/%u sent epoch %lu",(unsigned)x->id,(unsigned long)((now-x->born)/1000),(unsigned)x->retries,(unsigned)OutboxV056::LIMIT,(unsigned long)x->timestamp);return true;}','''if(show) {snprintf(reply,130,"#%u %.12s age %lus retry %u %s next %lus sent %lu heard %ld",(unsigned)x->id,outboxName(x->key),(unsigned long)((now-x->born)/1000),(unsigned)x->retries,outboxState(*x),(unsigned long)((outboxWait(*x)+999)/1000),(unsigned long)x->timestamp,x->heard?(long)((now-x->heardAt)/1000):-1L);return true;}''')
one('c','outbox list/show/retry/flood/cancel/clear confirm/pause/resume/on/off','outbox list/show/retry/flood/cancel/history/receipt/heartbeat/pause/resume/on/off/clear confirm')
# HomeScreen overlay: fixed slot indexes, displayed ID checked before action.
one('u','  static constexpr uint8_t QUICK_ACTION_COUNT = 7;','''  static constexpr uint8_t QUICK_ACTION_COUNT = 8;
  static constexpr uint8_t OUTBOX_ACTION = 6;
  // FAKETEC_OUTBOX_ALPHA2_UI
  bool obOpen=false;
  uint8_t obRow=0, obMode=0, obOption=0, obHistory=0;
  uint16_t obSelected=0, obDisplayed=0;''')
one('u','the_mesh.isAdHocRelayEnabled() ? "Ad hoc relay ON" : "Ad hoc relay OFF", "Back"','''the_mesh.isAdHocRelayEnabled() ? "Ad hoc relay ON" : "Ad hoc relay OFF", "Outbox", "Back"''')
render='''    if (obOpen) {
      char line[40]; display.setTextSize(1); display.setColor(UIColor::primary_txt);
      snprintf(line,sizeof(line),"OUTBOX %d/6",the_mesh.outboxCount());display.drawTextCentered(display.width()/2,19,line);
      const auto *it=the_mesh.getOutboxSlot(obRow);
      if(obMode==2){
        const auto *r=the_mesh.getOutboxReceipt(obHistory);
        if(r){snprintf(line,sizeof(line),"#%u ACK %.10s",(unsigned)r->id,the_mesh.outboxName(r->key));display.setCursor(0,30);display.print(line);snprintf(line,sizeof(line),"Delay:%lus R:%u",(unsigned long)(r->delayMs/1000),(unsigned)r->retries);display.setCursor(0,41);display.print(line);}else{display.setCursor(0,30);display.print("No recent ACKs");}
        display.setCursor(0,52);display.print("Click:Next Hold:Back");return 1000;
      }
      if(obMode==4){
        const OutboxV056::Item* x=nullptr;for(unsigned j=0;j<6;j++){auto z=the_mesh.getOutboxSlot(j);if(z&&z->id==obSelected){x=z;break;}}
        if(x){uint32_t utc=x->timestamp%86400u;snprintf(line,sizeof(line),"Sent %02u:%02u UTC",(unsigned)(utc/3600),(unsigned)((utc/60)%60));display.setCursor(0,30);display.print(line);snprintf(line,sizeof(line),"Age:%lum R:%u",(unsigned long)((the_mesh.outboxNow()-x->born)/60000),(unsigned)x->retries);display.setCursor(0,41);display.print(line);if(x->heard)snprintf(line,sizeof(line),"Heard:%lus ago",(unsigned long)((the_mesh.outboxNow()-x->heardAt)/1000));else strcpy(line,"No recent activity");display.setCursor(0,52);display.print(line);}else{display.setCursor(0,30);display.print("No longer pending");}return 1000;
      }
      if(obMode==1 || obMode==3){
        if(obMode==3){display.setCursor(0,30);display.print("Cancel this DM?");display.setCursor(0,41);display.print("Hold:Yes Click:No");return 1000;}
        const char* options[]={"Details","Retry now","Retry flood","Cancel DM","Back"};
        snprintf(line,sizeof(line),"#%u %s",(unsigned)obSelected,options[obOption]);display.setCursor(0,30);display.print(line);display.setCursor(0,52);display.print("1:> 2:< Hold:OK");return 1000;
      }
      obDisplayed=it?it->id:0;
      if(obRow<6){
        if(it){snprintf(line,sizeof(line),"#%u %.9s R%u",(unsigned)it->id,the_mesh.outboxName(it->key),(unsigned)it->retries);display.setCursor(0,30);display.print(line);display.drawTextEllipsized(0,41,display.width(),it->text);snprintf(line,sizeof(line),"%s %lus",the_mesh.outboxState(*it),(unsigned long)((the_mesh.outboxWait(*it)+999)/1000));display.setCursor(0,52);display.print(line);}
        else {display.setCursor(0,30);display.print("Empty slot");display.setCursor(0,52);display.print("Click:Next");}
      }else{
        const char* action=obRow==6?"Retry all":obRow==7?(the_mesh.outboxPaused()?"Resume":"Pause"):obRow==8?"ACK history":"Back";display.setCursor(0,30);display.print(action);display.setCursor(0,52);display.print("1:> 2:< Hold:OK");
      }return 1000;
    }
'''
one('u','    if (recent_menu_open) {\n      const char* items[QUICK_ACTION_COUNT]',render+'    if (recent_menu_open) {\n      const char* items[QUICK_ACTION_COUNT]')
key='''    if (obOpen) {
      const bool next=c==KEY_NEXT||c==KEY_RIGHT, prev=c==KEY_PREV||c==KEY_LEFT;
      if(obMode==4){if(c==KEY_ENTER||next||prev)obMode=1;return true;}
      if(obMode==3){if(c==KEY_ENTER){bool ok=the_mesh.outboxCancel(obSelected);obMode=0;_task->showAlert(ok?"DM cancelled":"DM no longer pending",1200);}else if(next||prev)obMode=1;return true;}
      if(obMode==2){unsigned count=the_mesh.outboxHistoryCount();if(c==KEY_ENTER)obMode=0;else if(count&&(next||prev))obHistory=(obHistory+(next?1:count-1))%count;return true;}
      if(obMode==1){if(next||prev)obOption=(obOption+(next?1:4))%5;else if(c==KEY_ENTER){if(obOption==4)obMode=0;else if(obOption==3)obMode=3;else if(obOption==0)obMode=4;else{bool ok=the_mesh.outboxRequest(obSelected,obOption==2);obMode=0;_task->showAlert(ok?"Retry scheduled":"Limit or no DM",1500);}}return true;}
      if(next||prev){obDisplayed=0;for(int n=0;n<10;n++){obRow=(obRow+(next?1:9))%10;if(obRow>=6||the_mesh.getOutboxSlot(obRow))break;}return true;}
      if(c==KEY_ENTER){if(obRow<6){auto it=the_mesh.getOutboxSlot(obRow);if(it&&it->id==obDisplayed){obSelected=it->id;obOption=0;obMode=1;}}else if(obRow==6){unsigned n=the_mesh.outboxRetryAll();_task->showAlert(n?"Retries scheduled":"No eligible DMs",1500);}else if(obRow==7){the_mesh.outboxPause(!the_mesh.outboxPaused());_task->showAlert(the_mesh.outboxPaused()?"Outbox paused":"Outbox resumed",1200);}else if(obRow==8){obMode=2;obHistory=0;}else{obOpen=false;recent_menu_open=true;recent_menu_selection=OUTBOX_ACTION;}}return true;
    }
'''
one('u','    if (recent_menu_open) {\n      if (c == KEY_NEXT || c == KEY_RIGHT) {',key+'    if (recent_menu_open) {\n      if (c == KEY_NEXT || c == KEY_RIGHT) {')
one('u','        } else if (recent_menu_selection == RELAY_ACTION) {','''        } else if (recent_menu_selection == OUTBOX_ACTION) {
          obOpen=true;obMode=0;obRow=0;obDisplayed=0;while(obRow<6&&!the_mesh.getOutboxSlot(obRow))++obRow;
        } else if (recent_menu_selection == RELAY_ACTION) {''')
one('u','snprintf(tmp, sizeof(tmp), "MSG:%u HEARD:%u", (unsigned)_task->getMsgCount(), repeater_count);','snprintf(tmp, sizeof(tmp), "MSG:%u H:%u OB:%u", (unsigned)_task->getMsgCount(), repeater_count, (unsigned)the_mesh.outboxCount());')
one('uh','  void onACKRecv(uint32_t ack_crc) override;  // FAKETEC_UI_V051_ACK_VOLTAGE','''  void onACKRecv(uint32_t ack_crc) override;  // FAKETEC_UI_V051_ACK_VOLTAGE
  void onOutboxDelayedAck() override;''')
one('u','void UITask::onQueueSizeChanged(int msgcount) {','''void UITask::onOutboxDelayedAck() { showAlert("Delayed DM ACK",2500); }

void UITask::onQueueSizeChanged(int msgcount) {''')
s['ob']=(here/'OutboxV056.h').read_text()
backup=root/('outbox-alpha2-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'));backup.mkdir(exist_ok=False)
for k,v in paths.items(): shutil.copy2(v,backup/v.name)
for k,v in paths.items():v.write_text(s[k])
print('Alpha 2 source installed. Backup:',backup)
