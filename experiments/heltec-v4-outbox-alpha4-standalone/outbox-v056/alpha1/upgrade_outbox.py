#!/usr/bin/env python3
"""Fail-closed patch for v0.5.5 relay-persistence companion; no hardware flash."""
from pathlib import Path
import argparse, shutil, subprocess
p=argparse.ArgumentParser();p.add_argument('--source',required=True);a=p.parse_args()
root=Path(a.source).expanduser().resolve(); folder=root/'examples/companion_radio'
hp=folder/'MyMesh.h';cp=folder/'MyMesh.cpp'; dest=folder/'OutboxV056.h'
h=hp.read_text();c=cp.read_text()
if 'FAKETEC_RELAY_PERSIST_V055' not in c or '_ad_hoc_relay_enabled' not in h: raise SystemExit('STOP: v0.5.5 relay-persistence source required. Do not use an older tree.')
if dest.exists() or 'FAKETEC_OUTBOX_V056' in c: raise SystemExit('STOP: Outbox already applied or partially installed; inspect source.')
# A v0.5.5 source archive may have no .git metadata. Never invent a Git revision.
# Require additional structural checks for such snapshots, followed by all exact anchors below.
if (root/'.git').exists():
    try:
        base=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    except subprocess.CalledProcessError:
        raise SystemExit('STOP: Git metadata is present but unreadable. No source changes made.')
    if base!='81dbae592ffad40b4212bc0b37e82b38da08f4bc':
        raise SystemExit('STOP: unexpected upstream HEAD '+base+'; inspect before adapting. No source changes made.')
else:
    checks={
        folder/'NodePrefs.h': ('adhoc_relay_remember', 'adhoc_relay_last', 'def("adhoc_remember", adhoc_relay_remember)', 'def("adhoc_last", adhoc_relay_last)'),
        hp: ('bool setAdHocRelayEnabled(bool enabled);', 'bool setAdHocRelayRemember(bool enabled);', 'bool isAdHocRelayRemembered() const'),
        cp: ('bool MyMesh::setAdHocRelayEnabled(bool enabled)', 'bool MyMesh::setAdHocRelayRemember(bool enabled)', '_prefs.adhoc_relay_remember'),
        root/'src/helpers/BaseChatMesh.h': ('sendMessage(const ContactInfo& recipient, uint32_t timestamp, uint8_t attempt, const char* text, uint32_t& expected_ack, uint32_t& est_timeout)', 'lookupContactByPubKey'),
        root/'src/helpers/BaseChatMesh.cpp': ('BaseChatMesh::composeMsgPacket(', 'temp[4] = (attempt & 3);', 'temp[len++] = attempt;', 'BaseChatMesh::sendMessage('),
    }
    for path, anchors in checks.items():
        if not path.is_file(): raise SystemExit('STOP: source snapshot missing '+str(path))
        source=path.read_text()
        for anchor in anchors:
            if anchor not in source: raise SystemExit('STOP: incompatible source snapshot: '+str(path)+' missing '+repr(anchor))
    print('Snapshot: v0.5.5 persistence and native DM API signatures confirmed. Exact upstream Git SHA unavailable; checking all patch anchors.')
def one(s,old,new):
    if s.count(old)!=1: raise SystemExit('STOP: unexpected anchor '+repr(old))
    return s.replace(old,new,1)
h=one(h,'class MyMesh : public BaseChatMesh, public DataStoreHost {','''#include "OutboxV056.h"
class MyMesh : public BaseChatMesh, public DataStoreHost {
  OutboxV056 outbox_v056;
  void serviceOutboxV056();''')
h=one(h,'  void loop();','''  void loop();
  int sendMessage(const ContactInfo& recipient, uint32_t timestamp, uint8_t attempt, const char* text, uint32_t& expected_ack, uint32_t& est_timeout);''')
# Wrap normal text sends (not CLI or room data); retain original API and app response.
c=one(c,'void MyMesh::loop() {','''// FAKETEC_OUTBOX_V056
int MyMesh::sendMessage(const ContactInfo& recipient, uint32_t timestamp, uint8_t attempt, const char* text, uint32_t& expected_ack, uint32_t& est_timeout) {
  int result = BaseChatMesh::sendMessage(recipient,timestamp,attempt,text,expected_ack,est_timeout);
  if (result != MSG_SEND_FAILED) {
    if (recipient.type == ADV_TYPE_CHAT && attempt < 248 && strlen(text) <= MAX_TEXT_LEN-2)
      outbox_v056.sent(recipient.id.pub_key,timestamp,attempt,text,expected_ack,est_timeout,_ms->getMillis());
    else outbox_v056.gate(_ms->getMillis(),est_timeout+15000u);
  }
  return result;
}

void MyMesh::serviceOutboxV056() {
  uint32_t now = _ms->getMillis();
  outbox_v056.maintain(now);
  if (_cli_rescue || _mgr->getOutboundTotal() > 0) return;
  auto item = outbox_v056.ready(now);
  if (!item) return;
  ContactInfo* contact = lookupContactByPubKey(item->key, PUB_KEY_SIZE);
  if (!contact || contact->type != ADV_TYPE_CHAT || item->attempt >= 254) {
    outbox_v056.retryResult(*item,false,0,0,now); return;
  }
  ContactInfo route = *contact;
  // After two unconfirmed background retries, try the native scoped flood route.
  if (item->flood || item->retries == 2) route.out_path_len = OUT_PATH_UNKNOWN;
  uint32_t ack=0, timeout=0;
  int rc=BaseChatMesh::sendMessage(route,item->timestamp,item->attempt+1,item->text,ack,timeout);
  outbox_v056.retryResult(*item,rc != MSG_SEND_FAILED,ack,timeout,now);
}

void MyMesh::loop() {''')
c=one(c,'  BaseChatMesh::loop();\n','  BaseChatMesh::loop();\n  serviceOutboxV056();\n')
# Track known contacts, incoming authenticated text, learned path.
for anchor,var in [('void MyMesh::onDiscoveredContact(ContactInfo &contact, bool is_new, uint8_t path_len, const uint8_t* path) {','contact'),('void MyMesh::onContactPathUpdated(const ContactInfo &contact) {','contact'),('void MyMesh::onMessageRecv(const ContactInfo &from, mesh::Packet *pkt, uint32_t sender_timestamp,\n                           const char *text) {','from')]:
    c=one(c,anchor,anchor+f'\n  outbox_v056.activity({var}.id.pub_key, _ms->getMillis());')
# Match every legitimate attempt token, map to most recent app token.
anchor='ContactInfo*  MyMesh::processAck(const uint8_t *data) {'
c=one(c,anchor,anchor+'''
  uint32_t token=0; memcpy(&token,data,4);
  auto item=outbox_v056.ack(token);
  if (item) {
    ContactInfo* from=lookupContactByPubKey(item->key,PUB_KEY_SIZE);
    if (from && from->type==ADV_TYPE_CHAT) {
      uint32_t appToken=item->appAck;
      uint32_t trip=_ms->getMillis()-item->born;
      // Remove matching stock-table entries only for this contact.
      for(int j=0;j<EXPECTED_ACK_TABLE_SIZE;j++) {
        if(expected_ack_table[j].contact != from) continue;
        for(unsigned k=0;k<item->nacks;k++) if(expected_ack_table[j].ack==item->acks[k]) expected_ack_table[j].ack=0;
      }
      outbox_v056.complete(*item);
      if (_serial && _serial->isConnected()) {
        out_frame[0]=PUSH_CODE_SEND_CONFIRMED;
        memcpy(&out_frame[1],&appToken,4); memcpy(&out_frame[5],&trip,4);
        _serial->writeFrame(out_frame,9);
      }
      if (_listener) { _listener->onACKRecv(token); if(appToken!=token) _listener->onACKRecv(appToken); }
      return from;
    }
  }
''')
# Explicitly prohibit commands via LoRa, even if the supplied timestamp is zero.
anchor='    if (!handleCommand(text, sender_timestamp, reply)) {'
c=one(c,anchor,'''    const char* obcmd=text;
    while (*obcmd==' ') ++obcmd;
    if(strlen(obcmd)>4 && obcmd[2]=='|') obcmd+=3;
    if(strncmp(obcmd,"outbox",6)==0) { strcpy(reply,"Error: local CLI only"); return; }
'''+anchor)
anchor='  if (_prefs.getRadioPrefs()->handleCommand('
c=one(c,anchor,'''  if (strncmp(command,"outbox",6)==0 && (command[6]==0 || command[6]==' ')) {
    if(sender_timestamp!=0) { strcpy(reply,"Error: local CLI only"); return true; }
    const char* arg=command+6; while(*arg==' ') ++arg;
    uint32_t now=_ms->getMillis();
    if(!strcmp(arg,"pause")) outbox_v056.paused=true;
    else if(!strcmp(arg,"resume")) outbox_v056.paused=false;
    else if(!strcmp(arg,"off")) outbox_v056.enabled=false;
    else if(!strcmp(arg,"on")) outbox_v056.enabled=true;
    else if(!strcmp(arg,"clear confirm")) {for(auto &x:outbox_v056.items)x.used=false;}
    else if(!strcmp(arg,"list")) {
      unsigned pos=0; reply[0]=0;
      for(auto &x:outbox_v056.items) if(x.used && pos<100) {
        ContactInfo* ct=lookupContactByPubKey(x.key,PUB_KEY_SIZE);
        int n=snprintf(reply+pos,130-pos,"#%u %.12s %u/%u; ",(unsigned)x.id,ct?ct->name:"?",(unsigned)x.retries,(unsigned)OutboxV056::LIMIT);
        if(n>0 && (unsigned)n<130-pos) pos+=n; else break;
      }
      if(!pos) strcpy(reply,"No pending messages"); return true;
    } else if(!strcmp(arg,"retry all")) {for(auto &x:outbox_v056.items)if(x.used)outbox_v056.request(x.id,false,now);}
    else if(!strncmp(arg,"retry ",6)||!strncmp(arg,"flood ",6)||!strncmp(arg,"cancel ",7)||!strncmp(arg,"show ",5)) {
      bool cancel=!strncmp(arg,"cancel ",7), show=!strncmp(arg,"show ",5), flood=!strncmp(arg,"flood ",6);
      const char* number=arg+(cancel?7:show?5:6); char* end=nullptr; unsigned long id=strtoul(number,&end,10);
      auto x=(end!=number && !*end && id>0 && id<=65535)?outbox_v056.find((uint16_t)id):nullptr;
      if(!x) {strcpy(reply,"Unknown outbox ID");return true;}
      if(show) {snprintf(reply,130,"#%u age %lus retry %u/%u sent epoch %lu",(unsigned)x->id,(unsigned long)((now-x->born)/1000),(unsigned)x->retries,(unsigned)OutboxV056::LIMIT,(unsigned long)x->timestamp);return true;}
      if(cancel) {x->used=false;strcpy(reply,"Cancelled local retries");return true;}
      strcpy(reply,outbox_v056.request(x->id,flood,now)?"Scheduled (paced)":"Retry limit reached");return true;
    } else if(*arg && strcmp(arg,"status")) {strcpy(reply,"outbox list/show/retry/flood/cancel/clear confirm/pause/resume/on/off");return true;}
    snprintf(reply,130,"Outbox %s%s RAM %d/%d; ACK %lu expired %lu full %lu",outbox_v056.enabled?"ON":"OFF",outbox_v056.paused?" PAUSED":"",outbox_v056.count(),OutboxV056::CAP,(unsigned long)outbox_v056.delivered,(unsigned long)outbox_v056.expired,(unsigned long)outbox_v056.full);return true;
  }

'''+anchor)
# Only write after all guards pass; preserve backups.
bak=root/'outbox-v056-backup';bak.mkdir(exist_ok=False)
for f in (hp,cp):shutil.copy2(f,bak/f.name)
hp.write_text(h);cp.write_text(c);shutil.copy2(Path(__file__).with_name('OutboxV056.h'),dest)
print('Applied v0.5.6-outbox-alpha1 (DM, RAM). Previous files in',bak)
