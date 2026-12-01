#!/usr/bin/env python3
"""Incremental Alpha 3 source patch. Fail closed on unexpected anchors; no flash."""
from pathlib import Path
import argparse, datetime, shutil, sys, re
p=argparse.ArgumentParser();p.add_argument('--source',required=True);a=p.parse_args()
root=Path(a.source).expanduser().resolve();folder=root/'examples/companion_radio';here=Path(__file__).resolve().parent
paths={k:folder/v for k,v in {'h':'MyMesh.h','c':'MyMesh.cpp','u':'ui-new/UITask.cpp','uh':'ui-new/UITask.h'}.items()}
s={k:v.read_text() for k,v in paths.items()}
logic=folder/'Alpha3Logic.h'
def one(k,old,new):
    if s[k].count(old)!=1:raise SystemExit('STOP: unexpected '+k+' anchor '+repr(old)+' count='+str(s[k].count(old)))
    s[k]=s[k].replace(old,new,1)
def region(k,start,end,fn):
    if s[k].count(start)!=1:raise SystemExit('STOP: region start '+start)
    i=s[k].index(start);j=s[k].find(end,i+len(start));
    if j<0:raise SystemExit('STOP: region end '+end)
    s[k]=s[k][:i]+fn(s[k][i:j])+s[k][j:]
if 'FAKETEC_OUTBOX_ALPHA3' in s['c']:
    if 'FAKETEC_ALPHA3_UI' in s['u'] and 'Alpha3Taps alpha3Taps' in s['uh'] and 'Alpha3Groups<MAX_HASH_SIZE' in s['h'] and logic.exists() and logic.read_bytes()==(here/'Alpha3Logic.h').read_bytes():print('Alpha 3 already installed');sys.exit(0)
    raise SystemExit('STOP: partial Alpha 3; restore backup')
if 'FAKETEC_OUTBOX_ALPHA2' not in s['c'] or 'FAKETEC_OUTBOX_ALPHA2_UI' not in s['u'] or 'FAKETEC_RELAY_PERSIST_V055' not in s['c'] or logic.exists():raise SystemExit('STOP: clean Alpha 2 on v0.5.5 required')
# Mesh: leave native DM engine untouched; add opt-in separate bounded group queue.
one('h','#include "OutboxV056.h"','#include "OutboxV056.h"\n#include "Alpha3Logic.h"')
one('h','  OutboxV056 outbox_v056;', '''  OutboxV056 outbox_v056;
  Alpha3Groups<MAX_HASH_SIZE,5+MAX_TEXT_LEN> group_v056;
  void serviceGroupV056(uint32_t now);
  uint8_t groupPathEvidenceV056(const mesh::Packet* pkt);
  bool handleGroupOutboxV056(const char* arg,char* reply,uint32_t now);''')
one('h','  int outboxCount() const { return outbox_v056.count(); }','''  int outboxCount() const { return outbox_v056.count(); }
  unsigned groupOutboxCount() const {return group_v056.count();}
  bool groupOutboxEnabled() const {return group_v056.enabled;}
  bool groupOutboxAny() const {return group_v056.any;}
  void setGroupOutboxEnabled(bool on){group_v056.enabled=on;}
  void setGroupOutboxAny(bool any){group_v056.any=any;}
  using GroupItemV056=Alpha3Groups<MAX_HASH_SIZE,5+MAX_TEXT_LEN>::Item;
  const GroupItemV056* getGroupOutboxSlot(unsigned n) const {return n<3&&group_v056.items[n].used?&group_v056.items[n]:nullptr;}
  bool groupOutboxRequest(uint16_t id){auto i=group_v056.find(id);return i&&group_v056.request(*i,_ms->getMillis());}
  bool groupOutboxCancel(uint16_t id){auto i=group_v056.find(id);if(!i)return false;i->used=false;return true;}
  const char* groupOutboxState(const GroupItemV056& i) const {return group_v056.state(i,_ms->getMillis());}
  unsigned groupOutboxConfirmed() const {return group_v056.confirmed;}
  bool sendGroupMessage(uint32_t ts,mesh::GroupChannel& ch,const char* sender,const char* text,int len){return sendGroupMessageWatched(ts,ch,sender,text,len);}''')
# Watch both smartphone and Quick Msg calls through MyMesh wrapper. Preserve normal send acceptance.
one('c','// FAKETEC_OUTBOX_ALPHA2','// FAKETEC_OUTBOX_ALPHA2\n// FAKETEC_OUTBOX_ALPHA3')
one('c','  pkt->calculatePacketHash(channel_relay_hash);\n  channel_relay_started_ms = millis();','''  pkt->calculatePacketHash(channel_relay_hash);
  uint8_t key[32]={};static_assert(sizeof(channel.secret)<=sizeof(key),"group secret length");memcpy(key,channel.secret,sizeof(channel.secret));
  if(group_v056.enabled && outbox_v056.enabled) group_v056.add(findChannelIdx(channel),key,data,5+prefix_len+text_len,channel_relay_hash,_ms->getMillis());
  const uint32_t now=_ms->getMillis();
  if(!outbox_v056.gated||OutboxV056::reached(now+15000u,outbox_v056.notBefore))outbox_v056.gate(now,15000u);
  channel_relay_started_ms = millis();''')
one('c','void MyMesh::logTx(mesh::Packet* packet, int len) {','''void MyMesh::logTx(mesh::Packet* packet, int len) {
  if(packet->getPayloadType()==PAYLOAD_TYPE_GRP_TXT){uint8_t h[MAX_HASH_SIZE];packet->calculatePacketHash(h);group_v056.tx(h,true,_ms->getMillis());}''')
one('c','void MyMesh::logTxFail(mesh::Packet* packet, int len) {','''void MyMesh::logTxFail(mesh::Packet* packet, int len) {
  if(packet->getPayloadType()==PAYLOAD_TYPE_GRP_TXT){uint8_t h[MAX_HASH_SIZE];packet->calculatePacketHash(h);group_v056.tx(h,false,_ms->getMillis());}''')
one('c','void MyMesh::logRx(mesh::Packet* packet, int len, float score) {','''void MyMesh::logRx(mesh::Packet* packet, int len, float score) {
  if(group_v056.count()&&packet->isRouteFlood()&&packet->getPayloadType()==PAYLOAD_TYPE_GRP_TXT&&packet->getPathHashCount()){
    uint8_t h[MAX_HASH_SIZE];packet->calculatePacketHash(h);
    // First check hashes, then classify the forwarding path (avoid scans for unrelated traffic).
    bool match=false;for(const auto& i:group_v056.items)if(i.used)for(unsigned j=0;j<i.hashes;j++)if((i.txmask&(1u<<j))&&!memcmp(i.hash[j],h,MAX_HASH_SIZE))match=true;
    if(match&&group_v056.echo(h,groupPathEvidenceV056(packet)))updateChannelRelayStatus(CHANNEL_RELAY_SEEN);
  }''')
# Legacy monitor remains informational: suppress its generic success status in strict mode unless evidence qualifies.
one('c','  if (memcmp(h, channel_relay_hash, MAX_HASH_SIZE) == 0)\n    updateChannelRelayStatus(CHANNEL_RELAY_SEEN);','''  if (memcmp(h, channel_relay_hash, MAX_HASH_SIZE) == 0 &&
      (!group_v056.enabled || group_v056.any || groupPathEvidenceV056(packet)==Alpha3PathEvidence::REPEATER))
    updateChannelRelayStatus(CHANNEL_RELAY_SEEN);''')
# Group service gets idle slots only; no racing heartbeat or existing DM service.
one('c','  if (!item) {\n    // Optional local presence.', '''  if (!item) {
    group_v056.maintain(now);
    if(outbox_v056.enabled&&!outbox_v056.paused&&(!outbox_v056.gated||OutboxV056::reached(now,outbox_v056.notBefore))&&group_v056.ready(now)){serviceGroupV056(now);return;}
    // Optional local presence.''')
one('c','  outbox_v056.maintain(now);\n  if (_cli_rescue', '  outbox_v056.maintain(now);\n  group_v056.maintain(now);\n  if (_cli_rescue')
methods=r'''uint8_t MyMesh::groupPathEvidenceV056(const mesh::Packet* pkt){
  Alpha3PathEvidence evidence;
  unsigned width=pkt->getPathHashSize(),count=pkt->getPathHashCount();
  if(!width||width>3)return Alpha3PathEvidence::UNKNOWN;
  for(unsigned hop=0;hop<count;hop++){
    const uint8_t* prefix=pkt->path+hop*width;
    unsigned matches=self_id.isHashMatch(prefix,width)?1:0;bool rpt=false,comp=matches!=0;
    ContactInfo ct;auto it=startContactsIterator();while(it.hasNext(this,ct)){
      if(!ct.type||!ct.id.isHashMatch(prefix,width))continue;
      if(ct.id.matches(self_id))continue;
      ++matches;rpt|=ct.type==ADV_TYPE_REPEATER;comp|=ct.type==ADV_TYPE_CHAT;
    }
    evidence.hop(matches,rpt,comp);
  }
  return evidence.result();
}
void MyMesh::serviceGroupV056(uint32_t now){
  auto i=group_v056.ready(now);if(!i)return;
  ChannelDetails ch;uint8_t key[32]={};
  if(!getChannel(i->channel,ch)){i->used=false;return;}
  static_assert(sizeof(ch.channel.secret)<=sizeof(key),"group secret length");memcpy(key,ch.channel.secret,sizeof(ch.channel.secret));
  if(memcmp(key,i->key,32)){i->used=false;return;} // channel removed or rekeyed; never transmit to changed channel
  uint8_t data[5+MAX_TEXT_LEN];memcpy(data,i->data,i->len);data[4]=(i->attempt+1)&3;
  auto pkt=createGroupDatagram(PAYLOAD_TYPE_GRP_TXT,ch.channel,data,i->len);
  if(!pkt){i->due=now+30000u;outbox_v056.gate(now,15000u);return;}
  uint8_t h[MAX_HASH_SIZE];pkt->calculatePacketHash(h);++i->attempt;group_v056.allocated(*i,h,now);
  outbox_v056.gate(now,30000u);sendFloodScoped(ch.channel,pkt);
}
bool MyMesh::handleGroupOutboxV056(const char* arg,char* reply,uint32_t now){
  while(*arg==' ')++arg;
  if(!strcmp(arg,"on"))group_v056.enabled=true;
  else if(!strcmp(arg,"off"))group_v056.enabled=false;
  else if(!strcmp(arg,"confirm repeater"))group_v056.any=false;
  else if(!strcmp(arg,"confirm any"))group_v056.any=true;
  else if(!strcmp(arg,"clear confirm")){for(auto& i:group_v056.items)i.used=false;}
  else if(!strcmp(arg,"list")){unsigned pos=0;reply[0]=0;for(auto& i:group_v056.items)if(i.used&&pos<90){int n=snprintf(reply+pos,130-pos,"G%u ch%d R%u %s; ",(unsigned)i.id,i.channel,(unsigned)i.attempt,group_v056.state(i,now));if(n<0||(unsigned)n>=130-pos)break;pos+=n;}if(!pos)strcpy(reply,"No pending groups");return true;}
  else if(!strcmp(arg,"retry all")){unsigned n=0;for(auto& i:group_v056.items)if(i.used&&group_v056.request(i,now))++n;snprintf(reply,130,"%u group retries scheduled (paced)",n);return true;}
  else if(!strncmp(arg,"show ",5)||!strncmp(arg,"retry ",6)||!strncmp(arg,"cancel ",7)){
    bool show=!strncmp(arg,"show ",5),cancel=!strncmp(arg,"cancel ",7);const char* num=arg+(show?5:cancel?7:6);if(*num=='G'||*num=='g')++num;char* end=nullptr;unsigned long id=strtoul(num,&end,10);auto i=(end!=num&&!*end&&id>0&&id<=65535)?group_v056.find((uint16_t)id):nullptr;
    if(!i){strcpy(reply,"Unknown group ID");return true;}if(cancel){i->used=false;strcpy(reply,"Group retry cancelled");return true;}
    if(show){uint32_t wait=Alpha3Groups<MAX_HASH_SIZE,5+MAX_TEXT_LEN>::reached(now,i->due)?0:i->due-now;snprintf(reply,130,"G%u ch%d retry %u/3 %s age %lus next %lus",(unsigned)i->id,i->channel,(unsigned)i->attempt,group_v056.state(*i,now),(unsigned long)((now-i->born)/1000),(unsigned long)(wait/1000));return true;}
    strcpy(reply,group_v056.request(*i,now)?"Group retry scheduled (paced)":"Queued or retry limit");return true;
  } else if(*arg&&strcmp(arg,"status")){strcpy(reply,"group on/off/list/show/retry/cancel/confirm repeater|any/clear confirm");return true;}
  snprintf(reply,130,"Group %s %s %u/3 echo %lu expiry %lu full %lu RAM",group_v056.enabled?"ON":"OFF",group_v056.any?"ANY":"RPT",group_v056.count(),(unsigned long)group_v056.confirmed,(unsigned long)group_v056.expired,(unsigned long)group_v056.full);return true;
}

'''
one('c','void MyMesh::serviceOutboxV056() {',methods+'void MyMesh::serviceOutboxV056() {')
one('c','    if(!strcmp(arg,"pause")) outbox_v056.paused=true;','''    if(!strncmp(arg,"group",5)&&(arg[5]==0||arg[5]==' '))return handleGroupOutboxV056(arg+5,reply,now);
    if(!strcmp(arg,"pause")) outbox_v056.paused=true;''')
# UI: menu order, separate group page within Outbox, header SNR meter and global tap decoder.
one('uh','  void userLedHandler();','''  Alpha3Taps alpha3Taps;
  bool alpha3Adverted=false;uint32_t alpha3AdvertAt=0;
  void alpha3Gesture(int taps);
  void userLedHandler();''')
# MyMesh already included by AbstractUITask; include directly to avoid ordering assumptions.
one('uh','#pragma once','#pragma once\n#include "../Alpha3Logic.h"')
one('u','  static constexpr uint8_t RELAY_ACTION = 5;','  static constexpr uint8_t RELAY_ACTION = 4;')
one('u','  static constexpr uint8_t OUTBOX_ACTION = 6;','  static constexpr uint8_t OUTBOX_ACTION = 2;')
one('u','  // FAKETEC_OUTBOX_ALPHA2_UI','''  // FAKETEC_OUTBOX_ALPHA2_UI
  // FAKETEC_ALPHA3_UI
  Alpha3Signal meter;
  char meterName[16]={};
  uint8_t groupRow=0,groupAction=0;uint16_t groupShown=0,groupSelected=0;''')
# Replace full initializer, independent of whitespace of prior persistence source.
def menu(x):
    return '''      char inboxLabel[22], outboxLabel[22];
      snprintf(inboxLabel,sizeof(inboxLabel),"Inbox (%u)",(unsigned)_task->getMsgCount());
      snprintf(outboxLabel,sizeof(outboxLabel),"Outbox (%u)",(unsigned)the_mesh.outboxCount()+the_mesh.groupOutboxCount());
      const char* items[QUICK_ACTION_COUNT] = {"Quick Msgs",inboxLabel,outboxLabel,"Link Check",the_mesh.isAdHocRelayEnabled()?"Ad hoc relay ON":"Ad hoc relay OFF","Find repeaters","Advertise","Back"'''
region('u','      const char* items[QUICK_ACTION_COUNT] = {','};',menu)
# Dispatch remap using regex scoped to recent-menu handling; original 0 link,1 inbox,2 quick,3 find,4 advert.
def remap(x):
    return re.sub(r'recent_menu_selection == ([0-4])\b',lambda m:'recent_menu_selection == '+str({0:3,1:1,2:0,3:5,4:6}[int(m.group(1))]),x)
region('u','    if (recent_menu_open) {\n      if (c == KEY_NEXT || c == KEY_RIGHT) {','    if (c == KEY_ENTER &&',remap)
# Double-click in Quick Actions back, outbox back via explicit dispatch before old handler.
one('u','    if (recent_menu_open) {\n      if (c == KEY_NEXT || c == KEY_RIGHT) {','''    if (recent_menu_open) {
      if(c==KEY_PREV||c==KEY_LEFT){recent_menu_open=false;_page=HomePage::FIRST;return true;}
      if (c == KEY_NEXT || c == KEY_RIGHT) {''')
one('u','    if (obOpen) {\n      const bool next=c==KEY_NEXT||c==KEY_RIGHT, prev=c==KEY_PREV||c==KEY_LEFT;','''    if (obOpen) {
      const bool next=c==KEY_NEXT||c==KEY_RIGHT, prev=c==KEY_PREV||c==KEY_LEFT;
      if(obMode==5||obMode==6||obMode==7){
        if(prev){if(obMode==7)obMode=6;else if(obMode==6)obMode=5;else obMode=0;return true;}
        if(obMode==7){if(c==KEY_ENTER){the_mesh.groupOutboxCancel(groupSelected);obMode=5;}else if(next)obMode=6;return true;}
        if(obMode==6){if(next)groupAction=(groupAction+1)%3;else if(c==KEY_ENTER){if(groupAction==0){bool ok=the_mesh.groupOutboxRequest(groupSelected);obMode=5;_task->showAlert(ok?"Group retry queued":"Limit or queued",1200);}else if(groupAction==1)obMode=7;else obMode=5;}return true;}
        if(next){groupShown=0;groupRow=(groupRow+1)%6;return true;}
        if(c==KEY_ENTER){if(groupRow<3){auto i=the_mesh.getGroupOutboxSlot(groupRow);if(i&&i->id==groupShown){groupSelected=i->id;groupAction=0;obMode=6;}}else if(groupRow==3)the_mesh.setGroupOutboxEnabled(!the_mesh.groupOutboxEnabled());else if(groupRow==4)the_mesh.setGroupOutboxAny(!the_mesh.groupOutboxAny());else obMode=0;}return true;
      }
      if(prev){if(obMode==3||obMode==4)obMode=1;else if(obMode)obMode=0;else{obOpen=false;recent_menu_open=true;recent_menu_selection=OUTBOX_ACTION;}return true;}''')
one('u','for(int n=0;n<10;n++){obRow=(obRow+(next?1:9))%10;', 'for(int n=0;n<11;n++){obRow=(obRow+1)%11;')
one('u','else if(obRow==8){obMode=2;obHistory=0;}else{obOpen=false;', 'else if(obRow==8){obMode=2;obHistory=0;}else if(obRow==9){obMode=5;groupRow=0;groupShown=0;}else{obOpen=false;')
one('u','obRow==8?"ACK history":"Back"','obRow==8?"ACK history":obRow==9?"Group Outbox":"Back"')
one('u','      snprintf(line,sizeof(line),"OUTBOX %d/6",the_mesh.outboxCount());display.drawTextCentered(display.width()/2,19,line);','''      snprintf(line,sizeof(line),"DM:%d GRP:%u",the_mesh.outboxCount(),the_mesh.groupOutboxCount());display.drawTextCentered(display.width()/2,19,line);
      if(obMode==5||obMode==6||obMode==7){
        display.setCursor(0,30);
        if(obMode==7){display.print("Cancel group retry?");display.setCursor(0,52);display.print("Hold yes / 2 Back");return 1000;}
        if(obMode==6){const char* actions[]={"Retry group","Cancel group","Back"};display.print(actions[groupAction]);display.setCursor(0,52);display.print("1:Next 2:Back Hold");return 1000;}
        groupShown=0;
        if(groupRow<3){auto i=the_mesh.getGroupOutboxSlot(groupRow);if(i){groupShown=i->id;snprintf(line,sizeof(line),"G%u CH%d R%u/3",(unsigned)i->id,i->channel,(unsigned)i->attempt);display.print(line);display.setCursor(0,41);display.print(the_mesh.groupOutboxState(*i));}else display.print("Empty group slot");}
        else if(groupRow==3)display.print(the_mesh.groupOutboxEnabled()?"Group retry ON":"Group retry OFF");
        else if(groupRow==4)display.print(the_mesh.groupOutboxAny()?"Confirm ANY":"Confirm RPT");else display.print("Back");
        display.setCursor(0,52);display.print("1:Next 2:Back Hold");return 1000;
      }''')
one('u','"MSG:%u H:%u OB:%u", (unsigned)_task->getMsgCount(), repeater_count, (unsigned)the_mesh.outboxCount()', '"MSG:%u H:%u OB:%u", (unsigned)_task->getMsgCount(), repeater_count, (unsigned)the_mesh.outboxCount()+the_mesh.groupOutboxCount()')
# Signals: direct advert only, latest paired scan measurement preferred for 10 min.
one('u','      d->snr_in = radio_driver.getLastSNR();','''      d->snr_in = radio_driver.getLastSNR();
      if(d->type==ADV_TYPE_REPEATER && packet->getPathHashCount()==0){
        const int best=bestLinkIndex();
        if(best>=0){const auto& sample=discovered[best];meter.sample(sample.snr_in,sample.snr_out,true,millis());}
      }''')
# HomeScreen methods are public here, immediately before startLinkCheck (v0.5.1 anchor).
one('u','  void startLinkCheck() {','''  void alpha3Reset(){_page=HomePage::FIRST;recent_menu_open=false;obOpen=false;obMode=0;link_check_open=false;_shutdown_init=false;}
  void alpha3Passive(const ContactInfo& ct,uint8_t path_len){
    if(ct.type!=ADV_TYPE_REPEATER || (path_len&63u)!=0 || path_len==0xFF)return;
    if(meter.paired&&meter.fresh(millis()))return;
    meter.sample(radio_driver.getLastSNR(),0,false,millis());snprintf(meterName,sizeof(meterName),"%.15s",ct.name);
  }
  void alpha3DrawMeter(DisplayDriver& display){
    // Reserve rightmost 54 px for voltage, charging and mute icons.
    const int x=display.width()-92;display.setColor(UIColor::title_txt);
    if(!meter.fresh(millis())){display.setCursor(x,2);display.print("--");return;}
    unsigned d=Alpha3Signal::bars(meter.down),u=meter.paired?Alpha3Signal::bars(meter.up):0;
    display.setCursor(x,2);display.print("D");
    for(unsigned n=0;n<4;n++){int h=2+2*n;if(n<d)display.fillRect(x+6+3*n,10-h,2,h);else display.drawRect(x+6+3*n,10-h,2,h);}
    display.setCursor(x+20,2);display.print("U");
    for(unsigned n=0;n<4;n++){int h=2+2*n;if(n<u)display.fillRect(x+26+3*n,10-h,2,h);else if(meter.paired)display.drawRect(x+26+3*n,10-h,2,h);}
  }
  void startLinkCheck() {''')
# Preserve existing scan UI. Cooldown only global shortcut, not deliberate menu rescan.
one('u','    display.drawTextEllipsized(0, 2, display.width() - 54, filtered_name);','''    display.drawTextEllipsized(0,2,display.width()-94,filtered_name);
    alpha3DrawMeter(display);''')
one('u','void UITask::onDiscoveredContact(ContactInfo &contact, bool is_new, uint8_t path_len, const uint8_t* path) {','''void UITask::onDiscoveredContact(ContactInfo &contact, bool is_new, uint8_t path_len, const uint8_t* path) {
  if(curr&&home)((HomeScreen*)home)->alpha3Passive(contact,path_len);''')
# Global raw-button polling on one-button FakeTec. Existing joystick/nav branch retained.
old='''  #else
  if (ev == BUTTON_EVENT_CLICK) {
    c = checkDisplayOn(KEY_NEXT);
  } else if (ev == BUTTON_EVENT_LONG_PRESS) {
    c = handleLongPress(KEY_ENTER);
  } else if (ev == BUTTON_EVENT_DOUBLE_CLICK) {
    c = handleDoubleClick(KEY_PREV);
  } else if (ev == BUTTON_EVENT_TRIPLE_CLICK) {
    c = handleTripleClick(KEY_SELECT);
  }
  #endif'''
# Source v0.4 may have patched double/long handlers; use start/end of one-button branch only.
def buttons(x):
    i=x.index('  #else');return x[:i]+'''  #else
  const int gesture=alpha3Taps.poll(user_btn.isPressed(),millis());
  if(gesture==1)c=checkDisplayOn(KEY_NEXT);
  else if(gesture==2)c=checkDisplayOn(KEY_PREV);
  else if(gesture==Alpha3Taps::HOLD){if(millis()-ui_started_at<8000u||checkDisplayOn(KEY_ENTER))c=handleLongPress(KEY_ENTER);}
  else if(gesture>=3&&gesture<=5)alpha3Gesture(gesture);
'''
region('u','#elif defined(PIN_USER_BTN)\n  int ev = user_btn.check();','  #endif',buttons)
# Avoid polling original event parser for single-button input; preserve multi-input code.
one('u','#elif defined(PIN_USER_BTN)\n  int ev = user_btn.check();\n  #ifdef UI_HAS_NAV_INPUT','#elif defined(PIN_USER_BTN)\n  #ifdef UI_HAS_NAV_INPUT\n  int ev = user_btn.check();')
one('u','void UITask::setCurrScreen(UIScreen* c) {','''void UITask::alpha3Gesture(int taps){
  if(!home || !checkDisplayOn(KEY_NEXT))return; // first burst when asleep wakes only
  auto h=(HomeScreen*)home;h->alpha3Reset();setCurrScreen(home);_alert_expiry=0;
  if(taps==4){static bool checked=false;static uint32_t last=0;uint32_t now=millis();if(checked&&now-last<10000u){showAlert("Scan cooldown",1200);return;}checked=true;last=now;h->startLinkCheck();}
  else if(taps==5){uint32_t now=millis();if(alpha3Adverted&&now-alpha3AdvertAt<30000u){showAlert("Advert cooldown",1200);return;}alpha3Adverted=true;alpha3AdvertAt=now;showAlert(the_mesh.advert()?"Local advert queued":"Advert failed",1500);}
  _next_refresh=0;
}

void UITask::setCurrScreen(UIScreen* c) {''')
# More explicit hint for double tap back.
s['u']=s['u'].replace('1:> 2:< Hold:OK','1:Next 2:Back Hold')
# Avoid unnecessary group state for unchanged UI source.
backup=root/('outbox-alpha3-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'));backup.mkdir(exist_ok=False)
for k,v in paths.items():shutil.copy2(v,backup/v.name)
for k,v in paths.items():v.write_text(s[k])
shutil.copy2(here/'Alpha3Logic.h',logic)
print('Alpha 3 source installed. Backup:',backup)
