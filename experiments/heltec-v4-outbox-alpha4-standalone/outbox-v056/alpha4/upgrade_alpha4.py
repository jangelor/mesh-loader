#!/usr/bin/env python3
"""Alpha 4 incremental UI polish. Requires Alpha 3 Fix 1 source; no flashing."""
from pathlib import Path
import argparse, datetime, shutil, re, sys, tempfile, os
p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--check',action='store_true');a=p.parse_args()
root=Path(a.source).expanduser().resolve();d=root/'examples/companion_radio'
paths={'u':d/'ui-new/UITask.cpp','uh':d/'ui-new/UITask.h','c':d/'MyMesh.cpp','h':d/'MyMesh.h'}
s={k:v.read_text() for k,v in paths.items()};original=s.copy()
MARK='FAKETEC_ALPHA4_UI'
def stop(msg):raise SystemExit('STOP: '+msg+' (no Alpha 4 source changes written)')
def one(k,old,new):
    n=s[k].count(old)
    if n!=1:stop(k+' expected one anchor, got '+str(n)+': '+repr(old[:180]))
    s[k]=s[k].replace(old,new,1)
def regex(k,pattern,replacement):
    new,n=re.subn(pattern,lambda m:replacement(m) if callable(replacement) else replacement,s[k],flags=re.M)
    if n!=1:stop(k+' expected one regex anchor, got '+str(n)+': '+pattern[:180])
    s[k]=new
if MARK in s['u']:
    if all(x in s['u'] for x in ['alpha4OpenAdvert','alpha4DrawSignal','HomePage::TAP_GUIDE','FAKETEC_UI_NO_GPS']) and 'bool MyMesh::advert(bool flood)' in s['c'] and 'bool advert(bool flood = false);' in s['h']:
        print('Alpha 4 already installed');sys.exit(0)
    stop('partial Alpha 4 detected; restore backup')
if 'FAKETEC_ALPHA3_UI' not in s['u'] or 'FAKETEC_OUTBOX_ALPHA3' not in s['c'] or not (d/'Alpha3Logic.h').exists():stop('Alpha 3 Fix 1 source required')
# Hide the menu on GPS-less ProMicro without removing hardware support from other variants.
# Explicit override for a ProMicro with an actual GPS module: -DFAKETEC_UI_NO_GPS=0.
one('u','#include "target.h"','#include "target.h"\n\n// FAKETEC_ALPHA4_UI: UI capability override; GPS core and other targets unchanged.\n#ifndef FAKETEC_UI_NO_GPS\n  #if defined(PROMICRO)\n    #define FAKETEC_UI_NO_GPS 1\n  #else\n    #define FAKETEC_UI_NO_GPS 0\n  #endif\n#endif')
# All references to HomePage::GPS are inside HomeScreen; gate its enum, render, input.
start=s['u'].index('class HomeScreen : public UIScreen {');end=s['u'].index('void UITask::begin(')
section=s['u'][start:end];old='#if ENV_INCLUDE_GPS == 1'
if section.count(old)!=3:stop('expected exactly three HomeScreen GPS page gates, got '+str(section.count(old)))
section=section.replace(old,'#if ENV_INCLUDE_GPS == 1 && !FAKETEC_UI_NO_GPS');s['u']=s['u'][:start]+section+s['u'][end:]
one('u','#ifndef UI_NO_HIBERNATE\n    SHUTDOWN,','    TAP_GUIDE,\n#ifndef UI_NO_HIBERNATE\n    SHUTDOWN,')
one('u','''    if (c == KEY_ENTER && _page == HomePage::SENSORS) {
      _task->toggleGPS();
      next_sensors_refresh=0;''','''    if (c == KEY_ENTER && _page == HomePage::SENSORS) {
      if(!FAKETEC_UI_NO_GPS)_task->toggleGPS();
      next_sensors_refresh=0;''')
one('u','  Alpha3Signal meter;','''  Alpha3Signal meter;
  bool alpha4AdvertOpen=false, alpha4AdvertFromQuick=false, alpha4AdvertSent=false;
  uint8_t alpha4AdvertChoice=0;
  uint32_t alpha4AdvertLast=0;''')
# Restore title width dynamically, accounting for battery voltage and status icons.
# Alpha 3 Fix 1 used 94px reserve; handle whitespace changes, not arbitrary source.
regex('u',r'^    display\.drawTextEllipsized\(0,\s*2,\s*display\.width\(\)\s*-\s*94,\s*filtered_name\);\s*\n    alpha3DrawMeter\(display\);', '''    char alpha4Voltage[10];
    const uint16_t alpha4Mv=_task->getBattMilliVolts();
    if(alpha4Mv)snprintf(alpha4Voltage,sizeof(alpha4Voltage),"%.2fV",(float)alpha4Mv/1000.0f);
    else snprintf(alpha4Voltage,sizeof(alpha4Voltage),"--.--V");
    int alpha4NameWidth=display.width()-display.getTextWidth(alpha4Voltage)-4;
    if(board.isExternalPowered())alpha4NameWidth-=11;
#ifdef PIN_BUZZER
    if(_task->isBuzzerQuiet())alpha4NameWidth-=10;
#endif
    if(alpha4NameWidth>0)display.drawTextEllipsized(0,2,alpha4NameWidth,filtered_name);''')
# Thin paired horizontal meters in 7px strip, above the body. Upper arrow uplink,
# lower arrow downlink. No text font dependency for arrow glyphs. Stale/unknown
# samples show dashed tracks, including uplink for a direct passive advert.
regex('u',r'^  void alpha3DrawMeter\(DisplayDriver& display\)\{[\s\S]*?^  \}\n  void startLinkCheck\(\) \{', '''  void alpha4DrawSignal(DisplayDriver& display){
    const int x=display.width()-34;
    display.setColor(UIColor::primary_txt);
    const bool fresh=meter.fresh(millis());
    for(int row=0;row<2;row++){
      const bool uplink=row==0;
      const int y=13+row*4;
      // 5x3 pixel arrows, independent of font support.
      display.fillRect(x+2,y-1,1,3);
      display.fillRect(x+1,y,3,1);
      display.fillRect(x,y+(uplink?1:-1),1,1);
      display.fillRect(x+4,y+(uplink?1:-1),1,1);
      const bool known=fresh&&(!uplink||meter.paired);
      const unsigned bars=known?Alpha3Signal::bars(uplink?meter.up:meter.down):0;
      for(unsigned n=0;n<4;n++){
        const int sx=x+7+6*n;
        display.fillRect(sx,y,n<bars?5:1,1);
      }
    }
  }
  void alpha4OpenAdvert(bool fromQuick){
    alpha4AdvertOpen=true;alpha4AdvertFromQuick=fromQuick;alpha4AdvertChoice=0;
    recent_menu_open=false;
  }
  void alpha4CloseAdvert(){
    alpha4AdvertOpen=false;
    if(alpha4AdvertFromQuick){recent_menu_open=true;recent_menu_selection=6;}
  }
  void startLinkCheck() {''')
# Replace centered bulky page dots with compact thin ticks between RLY and meters.
one('u','''    int y = 14;
    int x = display.width() / 2 - 5 * (HomePage::Count-1);
    for (uint8_t i = 0; i < HomePage::Count; i++, x += 10) {
      if (i == _page) {
        display.fillRect(x-1, y-1, 4, 4);
      } else {
        display.fillRect(x, y, 2, 2);
      }
    }''','''    const int tickStart=23;
    const int tickSpace=display.width()-34-tickStart-3;
    const int tickStep=tickSpace/HomePage::Count;
    display.setColor(UIColor::primary_txt);
    for(uint8_t i=0;i<HomePage::Count;i++){
      const int x=tickStart+i*tickStep;
      display.fillRect(x,14,i==_page?(tickStep>3?tickStep-2:2):1,1);
    }
    alpha4DrawSignal(display);''')
# Reset any pending advert selection when navigating globally. No RF from shortcuts.
one('u','void alpha3Reset(){_page=HomePage::FIRST;','void alpha3Reset(){alpha4AdvertOpen=false;_page=HomePage::FIRST;')
regex('u',r'^  else if\(taps==5\)\{[^\n]*\}', '  else if(taps==5){h->alpha4OpenAdvert(false);}')
# Remove unused shortcut-only cooldown fields from UITask. Menu has its own cooldown.
one('uh','  bool alpha3Adverted=false;uint32_t alpha3AdvertAt=0;\n','')
# Shared advert method using the same default transport scope as smartphone flood adverts.
one('h','  bool advert();','  bool advert(bool flood = false);')
one('c','bool MyMesh::advert() {','bool MyMesh::advert(bool flood) {')
regex('c',r'(bool MyMesh::advert\(bool flood\) \{[\s\S]*?  if \(pkt\) \{\n)    sendZeroHop\(pkt\);',lambda m:m.group(1)+'''    if(flood){
      TransportKey default_scope;
      memcpy(&default_scope.key,_prefs.default_scope_key,sizeof(default_scope.key));
      sendFloodScoped(default_scope,pkt,0);
    }else sendZeroHop(pkt);''')
# Menu is an overlay; opening via the regular page, Quick Actions, or five taps
# never sends a packet. Hold on explicit Zero-hop or Flood selection transmits.
one('u','''    if (obOpen) {
      char line[40]; display.setTextSize(1);''','''    if(alpha4AdvertOpen){
      display.setTextSize(1);display.setColor(UIColor::primary_txt);
      display.drawTextCentered(display.width()/2,19,"ADVERTISE");
      const char* opts[]={"Zero-hop (local)","Flood (mesh)","Back"};
      for(uint8_t i=0;i<3;i++){
        display.setCursor(2,30+11*i);display.print(i==alpha4AdvertChoice?"> ":"  ");display.print(opts[i]);
      }
      return 1000;
    }
    if (obOpen) {
      char line[40]; display.setTextSize(1);''')
one('u','''    if (obOpen) {
      const bool next=c==KEY_NEXT||c==KEY_RIGHT, prev=c==KEY_PREV||c==KEY_LEFT;''','''    if(alpha4AdvertOpen){
      if(c==KEY_PREV||c==KEY_LEFT){alpha4CloseAdvert();return true;}
      if(c==KEY_NEXT||c==KEY_RIGHT){alpha4AdvertChoice=(alpha4AdvertChoice+1)%3;return true;}
      if(c==KEY_ENTER){
        if(alpha4AdvertChoice==2){alpha4CloseAdvert();return true;}
        const uint32_t now=millis();
        if(alpha4AdvertSent&&now-alpha4AdvertLast<30000u){_task->showAlert("Advert cooldown",1200);return true;}
        const bool flood=alpha4AdvertChoice==1;
        const bool ok=the_mesh.advert(flood);
        if(ok){alpha4AdvertSent=true;alpha4AdvertLast=now;alpha4CloseAdvert();}
        _task->showAlert(ok?(flood?"Flood advert queued":"Local advert queued"):"Advert failed",1500);
        return true;
      }
      return true;
    }
    if (obOpen) {
      const bool next=c==KEY_NEXT||c==KEY_RIGHT, prev=c==KEY_PREV||c==KEY_LEFT;''')
# Inline relay hold leaves the menu open and preserves existing save failure handling.
regex('u',r'(^      if \(c == KEY_ENTER\) \{\n)        recent_menu_open = false;\n(        if \(recent_menu_selection == 3\) \{)',lambda m:m.group(1)+'        recent_menu_open = (recent_menu_selection == RELAY_ACTION);\n'+m.group(2))
one('u','''        } else if (recent_menu_selection == 6) {
          _page = HomePage::ADVERT;
          _task->showAlert("Hold to advertise", 1200);''','''        } else if (recent_menu_selection == 6) {
          alpha4OpenAdvert(true);''')
one('u','''    if (c == KEY_ENTER && _page == HomePage::ADVERT) {
      _task->notify(UIEventType::ack);
      if (the_mesh.advert()) {
        _task->showAlert("Advert sent!", 1000);
      } else {
        _task->showAlert("Advert failed..", 1000);
      }
      return true;
    }''','''    if (c == KEY_ENTER && _page == HomePage::ADVERT) {
      alpha4OpenAdvert(false);
      return true;
    }''')
one('u','"advert: " PRESS_LABEL','"options: " PRESS_LABEL')
one('u','''#ifndef UI_NO_HIBERNATE
    } else if (_page == HomePage::SHUTDOWN) {''','''    } else if (_page == HomePage::TAP_GUIDE) {
      display.setTextSize(1);display.setColor(UIColor::primary_txt);
      display.drawTextLeftAlign(0,19,"TAP GUIDE");
      display.drawTextLeftAlign(0,28,"1 Next  2 Back");
      display.drawTextLeftAlign(0,37,"3 Home  4 Link");
      display.drawTextLeftAlign(0,46,"5 Advert menu");
      display.drawTextLeftAlign(0,55,"Hold: Select");
#ifndef UI_NO_HIBERNATE
    } else if (_page == HomePage::SHUTDOWN) {''')
# Verify postconditions prior to writes.
assert 'alpha3DrawMeter' not in s['u'] and s['u'].count('&& !FAKETEC_UI_NO_GPS')==3
assert 'the_mesh.advert()?' not in s['u'] and 'alpha4OpenAdvert(true)' in s['u']
if a.check:print('Alpha 4 dry-run OK. No files changed.');sys.exit(0)
backup=root/('outbox-alpha4-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));backup.mkdir()
for k,v in paths.items():shutil.copy2(v,backup/v.name)
try:
    for k,v in paths.items():
        if s[k]==original[k]:continue
        fd,name=tempfile.mkstemp(prefix='.'+v.name+'.alpha4.',dir=str(v.parent))
        with os.fdopen(fd,'w') as f:f.write(s[k])
        os.chmod(name,v.stat().st_mode & 0o777);os.replace(name,v)
except Exception:
    for k,v in paths.items():shutil.copy2(backup/v.name,v)
    raise
print('Alpha 4 source installed. Backup:',backup)
