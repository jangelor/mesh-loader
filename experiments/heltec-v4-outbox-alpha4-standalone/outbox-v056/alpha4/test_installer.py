"""Anchor fixture and installer behavior tests; not an embedded build."""
from pathlib import Path
import ast, tempfile, subprocess, sys
here=Path(__file__).resolve().parent
src=ast.parse((here/'upgrade_alpha4.py').read_text());a={k:[] for k in ['u','uh','c','h']}
for node in ast.walk(src):
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='one':
        k,old=map(ast.literal_eval,node.args[:2]);a[k].append(old)
# Add exact upstream / Alpha 3 regions from the checked source; synthetic file
# intentionally tests installer patterns, not C++ compilation.
head='#include "target.h"'
body=[x for x in a['u'] if x!=head]
body += ['''    display.drawTextEllipsized(0,2,display.width()-94,filtered_name);
    alpha3DrawMeter(display);''','''  void alpha3DrawMeter(DisplayDriver& display){
    const int x=display.width()-92;
    display.setColor(UIColor::title_txt);
  }
  void startLinkCheck() {''','''      if (c == KEY_ENTER) {
        recent_menu_open = false;
        if (recent_menu_selection == 3) {
          startLinkCheck();
        }''', '''  else if(taps==5){uint32_t now=millis();if(alpha3Adverted&&now-alpha3AdvertAt<30000u){showAlert("Advert cooldown",1200);return;}alpha3Adverted=true;alpha3AdvertAt=now;showAlert(the_mesh.advert()?"Local advert queued":"Advert failed",1500);}''']
a['u']=[head,'class HomeScreen : public UIScreen {','// FAKETEC_ALPHA3_UI']+body+['#if ENV_INCLUDE_GPS == 1\nGPS,\n#endif','#if ENV_INCLUDE_GPS == 1\n// GPS render\n#endif','#if ENV_INCLUDE_GPS == 1\n// GPS input\n#endif','void UITask::begin(']
a['c']=[x for x in a['c'] if x!='bool MyMesh::advert() {']+['// FAKETEC_OUTBOX_ALPHA3','''bool MyMesh::advert() {
  mesh::Packet* pkt;
  if (_prefs.advert_loc_policy == ADVERT_LOC_NONE) {
    pkt = createSelfAdvert(_prefs.node_name);
  } else {
    pkt = createSelfAdvert(_prefs.node_name, sensors.node_lat, sensors.node_lon);
  }
  if (pkt) {
    sendZeroHop(pkt);
    return true;
  } else {
    return false;
  }
}''']
with tempfile.TemporaryDirectory() as t:
    root=Path(t);d=root/'examples/companion_radio';(d/'ui-new').mkdir(parents=True);(d/'Alpha3Logic.h').touch()
    paths={'u':d/'ui-new/UITask.cpp','uh':d/'ui-new/UITask.h','c':d/'MyMesh.cpp','h':d/'MyMesh.h'}
    for k,p in paths.items():p.write_text('\n\n'.join(a[k])+'\n')
    orig={k:p.read_bytes() for k,p in paths.items()};cmd=[sys.executable,str(here/'upgrade_alpha4.py'),'--source',str(root)]
    def call(*args):return subprocess.run(cmd+list(args),capture_output=True,text=True)
    r=call('--check');assert r.returncode==0,(r.stdout,r.stderr);assert all(p.read_bytes()==orig[k] for k,p in paths.items());assert not list(root.glob('outbox-alpha4-backup-*'))
    paths['u'].write_text(paths['u'].read_text().replace('recent_menu_selection == 6','recent_menu_selection == 99'));bad={k:p.read_bytes() for k,p in paths.items()};r=call();assert r.returncode!=0 and 'no Alpha 4 source changes' in r.stderr,(r.stdout,r.stderr);assert all(p.read_bytes()==bad[k] for k,p in paths.items())
    paths['u'].write_bytes(orig['u']);r=call();assert r.returncode==0,(r.stdout,r.stderr)
    after={k:p.read_bytes() for k,p in paths.items()};b=list(root.glob('outbox-alpha4-backup-*'));assert len(b)==1;assert all((b[0]/p.name).read_bytes()==orig[k] for k,p in paths.items())
    u=paths['u'].read_text();c=paths['c'].read_text();assert 'else if(taps==5){h->alpha4OpenAdvert(false);}' in u;assert 'alpha4OpenAdvert(true)' in u;assert 'recent_menu_open = (recent_menu_selection == RELAY_ACTION);' in u;assert u.count('&& !FAKETEC_UI_NO_GPS')==3;assert 'TAP_GUIDE,\n#ifndef UI_NO_HIBERNATE' in u;assert 'sendFloodScoped(default_scope,pkt,0)' in c;assert 'else sendZeroHop(pkt);' in c;assert 'alpha3DrawMeter' not in u
    r=call();assert r.returncode==0 and 'already installed' in r.stdout,(r.stdout,r.stderr);assert all(p.read_bytes()==after[k] for k,p in paths.items())
print('Alpha 4 installer PASS: dry run, mismatch guard, backups, menu safety, GPS gates, rebuild')
