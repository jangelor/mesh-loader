"""Anchor fixtures only: verifies patch transaction/guard, not full firmware compile."""
import ast, pathlib, tempfile, subprocess, sys, shutil
here=pathlib.Path(__file__).resolve().parent
# Use Alpha 1 baseline literal anchors from the patch, including the known v055 OLED anchors.
# Fixture includes all exact old strings; do not imply hardware/real-source integration.
patch=ast.parse((here/'upgrade_alpha2.py').read_text()); strings={}
for n in ast.walk(patch):
    if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='one':
        k,old=map(ast.literal_eval,n.args[:2]);strings.setdefault(k,[]).append(old)
with tempfile.TemporaryDirectory() as t:
    root=pathlib.Path(t);d=root/'examples/companion_radio';(d/'ui-new').mkdir(parents=True)
    names={'h':d/'MyMesh.h','c':d/'MyMesh.cpp','u':d/'ui-new/UITask.cpp','uh':d/'ui-new/UITask.h','ob':d/'OutboxV056.h'}
    for k,ss in strings.items():names[k].write_text('\n\n'.join(ss)+'\n')
    with names['c'].open('a') as f:f.write('\n// FAKETEC_RELAY_PERSIST_V055\n')
    with names['h'].open('a') as f:f.write('\nOutboxV056 outbox_v056;\n')
    # Header retrieved from exact Alpha 1 release fixture.
    shutil.copyfile(here/'fixtures/OutboxV056-alpha1.h',names['ob'])
    orig={k:v.read_bytes() for k,v in names.items()}
    # Missing anchor: all files must remain untouched.
    names['u'].write_text(names['u'].read_text().replace('QUICK_ACTION_COUNT = 7','QUICK_ACTION_COUNT = 99'))
    before={k:v.read_bytes() for k,v in names.items()}; cmd=[sys.executable,str(here/'upgrade_alpha2.py'),'--source',str(root)]
    r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode!=0 and 'unexpected u anchor' in r.stderr,(r.stdout,r.stderr)
    assert all(v.read_bytes()==before[k] for k,v in names.items())
    names['u'].write_bytes(orig['u'])
    r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,(r.stdout,r.stderr)
    assert len(list(root.glob('outbox-alpha2-backup-*')))==1
    backup=next(root.glob('outbox-alpha2-backup-*'));assert all((backup/v.name).read_bytes()==orig[k] for k,v in names.items())
    now={k:v.read_bytes() for k,v in names.items()}
    r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0 and 'already installed' in r.stdout,(r.stdout,r.stderr)
    assert all(v.read_bytes()==now[k] for k,v in names.items())
    assert b'FAKETEC_OUTBOX_ALPHA2_UI' in now['u'] and b'FAKETEC_OUTBOX_ALPHA2' in now['c']
    print('Alpha 2 installer anchor fixtures PASS (missing anchor, backup, idempotent rebuild)')
