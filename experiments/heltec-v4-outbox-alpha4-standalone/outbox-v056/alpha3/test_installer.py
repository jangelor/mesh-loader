"""Synthetic anchor fixtures only. Not a full source or target compile."""
import ast,pathlib,tempfile,subprocess,sys
here=pathlib.Path(__file__).resolve().parent
patch=ast.parse((here/'upgrade_alpha3.py').read_text()); anchors={}
for n in ast.walk(patch):
    if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='one':
        k,old=map(ast.literal_eval,n.args[:2]);anchors.setdefault(k,[]).append(old)
# Region anchors need contiguous context; use fixture fragments of the known old patterns.
menu='''      const char* items[QUICK_ACTION_COUNT] = {"Link Check", "Inbox", "Quick Msgs", "Find repeaters", "Advertise", the_mesh.isAdHocRelayEnabled()?"Ad hoc relay ON":"Ad hoc relay OFF", "Outbox", "Back"};'''
recent='''    if (recent_menu_open) {
      if (c == KEY_NEXT || c == KEY_RIGHT) {
        recent_menu_selection = (recent_menu_selection + 1) % QUICK_ACTION_COUNT;
      }
      if (c == KEY_ENTER) {
        if (recent_menu_selection == 0) { startLinkCheck(); }
        else if (recent_menu_selection == 1) { _task->openInbox(); }
        else if (recent_menu_selection == 2) { _task->openQuickMsgs(); }
        else if (recent_menu_selection == 3) { _page=HomePage::DISCOVERY; }
        else if (recent_menu_selection == 4) { _page=HomePage::ADVERT; }
        else if (recent_menu_selection == OUTBOX_ACTION) { obOpen=true; }
      }
    }
    if (c == KEY_ENTER && _page == HomePage::FIRST) {}'''
button='''#elif defined(PIN_USER_BTN)
  int ev = user_btn.check();
  #ifdef UI_HAS_NAV_INPUT
  if (ev == BUTTON_EVENT_CLICK) { c = checkDisplayOn(KEY_ENTER); }
  #else
  if (ev == BUTTON_EVENT_CLICK) { c = checkDisplayOn(KEY_NEXT); }
  #endif'''
anchors['u']=[x for x in anchors['u'] if x not in recent and x!='#elif defined(PIN_USER_BTN)\n  int ev = user_btn.check();\n  #ifdef UI_HAS_NAV_INPUT']+[menu,recent,button]
for k in anchors:anchors[k]=list(dict.fromkeys(anchors[k]))
with tempfile.TemporaryDirectory() as t:
 root=pathlib.Path(t);d=root/'examples/companion_radio';(d/'ui-new').mkdir(parents=True)
 names={'h':d/'MyMesh.h','c':d/'MyMesh.cpp','u':d/'ui-new/UITask.cpp','uh':d/'ui-new/UITask.h'}
 for k,p in names.items():p.write_text('\n\n'.join(anchors[k])+'\n')
 with names['c'].open('a') as f:f.write('\n// FAKETEC_RELAY_PERSIST_V055\n')
 orig={k:v.read_bytes() for k,v in names.items()};cmd=[sys.executable,str(here/'upgrade_alpha3.py'),'--source',str(root)]
 names['u'].write_text(names['u'].read_text().replace('RELAY_ACTION = 5','RELAY_ACTION = 99'))
 before={k:v.read_bytes() for k,v in names.items()};r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode and 'unexpected u anchor' in r.stderr,(r.stdout,r.stderr);assert all(v.read_bytes()==before[k] for k,v in names.items())
 names['u'].write_bytes(orig['u']);r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,(r.stdout,r.stderr)
 backups=list(root.glob('outbox-alpha3-backup-*'));assert len(backups)==1;assert all((backups[0]/v.name).read_bytes()==orig[k] for k,v in names.items())
 now={k:v.read_bytes() for k,v in names.items()};r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0 and 'already installed' in r.stdout,(r.stdout,r.stderr);assert all(v.read_bytes()==now[k] for k,v in names.items())
 u=names['u'].read_text();assert 'recent_menu_selection == 3) { startLinkCheck();' in u and 'recent_menu_selection == 0) { _task->openQuickMsgs();' in u and 'alpha3Taps.poll' in u
 print('Alpha 3 installer synthetic anchors PASS (failure leaves unchanged, backup, menu remap, idempotent rebuild)')
