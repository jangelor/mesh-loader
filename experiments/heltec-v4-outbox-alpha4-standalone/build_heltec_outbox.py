#!/usr/bin/env python3
"""Port the tested Alpha 4 shared companion files into an isolated V4 OLED tree.
Never flashes hardware. Python 3.8 compatible."""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
HOME=Path.home()
ENV='heltec_v4_companion_radio_ble'
UPSTREAM='81dbae592ffad40b4212bc0b37e82b38da08f4bc'
HELTEC_RELEASE='heltec-v4-companion-v055-relay-test1'
HELTEC_COMMIT='a7c11620a015adf89a76716e385177130671008d'
FOLDER=Path('examples/companion_radio')
FILES=['MyMesh.h','MyMesh.cpp','NodePrefs.h','OutboxV056.h','Alpha3Logic.h','ui-new/UITask.cpp','ui-new/UITask.h']
# Git blob IDs retrieved from pinned upstream; check board, hardware and native APIs.
BLOBS={'boards/heltec_v4.json':'0d3a52cd0729dc66e8c4f424ab80f444bb346ec3','variants/heltec_v4/platformio.ini':'76e8e714e68952c36bc43e712662be6b5e735f26','variants/heltec_v4/target.cpp':'8483f276891eea73956480cf3327b1c377e164d0','variants/heltec_v4/target.h':'5d668186b2b1ebbc18129261d52c8a9d7a1aeab3','examples/companion_radio/main.cpp':'839d495833602f3315c810c6d24034283faff499','src/helpers/BaseChatMesh.cpp':'28592415ca98e5cc655970cf5c2183958a180244','src/helpers/BaseChatMesh.h':'835384b7415f933cce4781b351c012f6ca8321b8'}
def blob(data):return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def validate_base(root):
    if not (root/'platformio.ini').is_file():raise RuntimeError('Missing PlatformIO source: '+str(root))
    for rel,want in BLOBS.items():
        p=root/rel
        if not p.is_file() or blob(p.read_bytes())!=want:
            raise RuntimeError('Not the expected pinned standalone source: '+str(p))
    # Ensure the root config does not redirect to a loader-specific partition layout.
    board=json.loads((root/'boards/heltec_v4.json').read_text())
    if board['build']['mcu']!='esp32s3' or board['upload']['flash_size']!='16MB' or board['build']['arduino']['partitions']!='default_16MB.csv':raise RuntimeError('Wrong board or layout')
    ini=(root/'platformio.ini').read_text()
    if '0xA0000' in ini or 'loader_partition' in ini:raise RuntimeError('Loader-specific root configuration')
    return root

def validate_donor(root):
    d=root/FOLDER
    for name in FILES:
        if not (d/name).is_file():raise RuntimeError('Missing Alpha 4 donor file: '+str(d/name))
    for rel,marks in {'MyMesh.cpp':['FAKETEC_RELAY_PERSIST_V055','FAKETEC_OUTBOX_V056','FAKETEC_OUTBOX_ALPHA2','FAKETEC_OUTBOX_ALPHA3','bool MyMesh::advert(bool flood)'],'ui-new/UITask.cpp':['FAKETEC_ALPHA4_UI','alpha4DrawSignal','alpha4OpenAdvert','HomePage::TAP_GUIDE'],'NodePrefs.h':['adhoc_relay_remember','adhoc_relay_last']}.items():
        for mark in marks:
            if mark not in (d/rel).read_text():raise RuntimeError('Missing Alpha 4 marker '+mark+' in '+rel)
    for rel,archive in [('OutboxV056.h','alpha2/OutboxV056.h'),('Alpha3Logic.h','alpha3/Alpha3Logic.h')]:
        data=(d/rel).read_bytes();expected=(HERE/'outbox-v056'/archive).read_bytes()
        if rel=='Alpha3Logic.h' and data==expected.replace(b'bool enabled=true, any=false;',b'bool enabled=false, any=false;'):
            print('Donor group default OFF; copied target will use released group-ON header')
        elif data!=expected:raise RuntimeError('Donor '+rel+' differs from the released Alpha 4 engine; inspect before porting')
    for rel in ('src/helpers/BaseChatMesh.cpp','src/helpers/BaseChatMesh.h'):
        if blob((root/rel).read_bytes())!=BLOBS[rel]:raise RuntimeError('Native API mismatch in donor: '+rel)
    return d

def candidates():
    for start in [HOME/'heltec-v4-standalone-relay-cli', HOME/'mesh-loader-standalone-relay', HOME/'mesh-loader-blefix']:
        if not start.is_dir():continue
        for base in [start,start/'source',start/'meshcore',start/'modules/meshcore',start/'build/heltec-v4-companion-v05-standalone-relay',start/'build/heltec-v4-companion-v05-standalone']:
            if (base/'platformio.ini').is_file():yield base
        # Older tools used a variable build folder; inspect bounded known source locations.
        for p in start.glob('*/platformio.ini'):yield p.parent
        for p in start.glob('build/*/platformio.ini'):yield p.parent

def choose_base(explicit,donor):
    if explicit:return validate_base(explicit)
    seen=set()
    for p in list(candidates())+[donor]:
        p=p.resolve()
        if p in seen:continue
        seen.add(p)
        try:return validate_base(p)
        except RuntimeError as exc:print('Skipping:',exc)
    raise RuntimeError('No matching standalone base. Supply --heltec-source pointing to pinned MeshCore 1.18 checkout or snapshot.')

def prepare(donor,base,target,gps):
    d=validate_donor(donor);base=choose_base(base,donor)
    if target.exists():raise RuntimeError('Target already exists; refusing overwrite: '+str(target)+' (use --reuse to build it)')
    if target==donor or target==base or donor in target.parents or base in target.parents:raise RuntimeError('Choose a separate destination outside both source trees')
    target.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix='.heltec-outbox-',dir=str(target.parent)))
    src=temp/'source'
    try:
        shutil.copytree(base,src,ignore=shutil.ignore_patterns('.git','.pio','build','__pycache__','*.uf2','*.bin','*.bak','*backup*','*.sha256','.env','*.pem','*.key'))
        validate_base(src)
        for rel in FILES:
            dest=src/FOLDER/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(d/rel,dest)
        # Use released group-on engine; leave original donor untouched.
        shutil.copy2(HERE/'outbox-v056/alpha3/Alpha3Logic.h',src/FOLDER/'Alpha3Logic.h')
        ui=src/FOLDER/'ui-new/UITask.cpp';text=ui.read_text()
        old='#if defined(PROMICRO)'
        if text.count(old)!=1:raise RuntimeError('Unexpected GPS override anchor; refusing source changes')
        if not gps:text=text.replace(old,'#if defined(PROMICRO) || defined(HELTEC_LORA_V4)',1)
        ui.write_text(text)
        # Preserve native Heltec optional Wi-Fi transport, radio settings and partitions.
        validate_base(src)
        manifest={'upstream':UPSTREAM,'heltec_release':HELTEC_RELEASE,'heltec_release_commit':HELTEC_COMMIT,'base':str(base),'donor':str(donor),'target':ENV,'gps_page':gps,'files':{rel:sha(src/FOLDER/rel) for rel in FILES},'hardware_test':'PENDING'}
        (src/'.heltec-outbox-alpha4.json').write_text(json.dumps(manifest,indent=2)+'\n')
        src.rename(target)
    finally:shutil.rmtree(temp,ignore_errors=True)
    print('Standalone base:',base,'\nAlpha 4 donor:',donor,'\nIsolated source:',target,flush=True)

def validate_prepared(target):
    validate_base(target)
    manifest=json.loads((target/'.heltec-outbox-alpha4.json').read_text())
    if manifest['target']!=ENV or manifest['upstream']!=UPSTREAM:raise RuntimeError('Wrong build manifest')
    for rel,want in manifest['files'].items():
        if sha(target/FOLDER/rel)!=want:raise RuntimeError('Prepared file modified since port: '+rel)
    return manifest

def inspect_merged(path):
    if not 0x10100<=path.stat().st_size<=16*1024*1024:raise RuntimeError('Unexpected merged image size')
    with path.open('rb') as f:
        for offset,magic in [(0,b'\xe9'),(0x8000,b'\xaa\x50'),(0x10000,b'\xe9')]:
            f.seek(offset)
            if f.read(len(magic))!=magic:raise RuntimeError('Invalid image magic at '+hex(offset))
    return sha(path)

def build(target,output):
    manifest=validate_prepared(target)
    cmd=[sys.executable,'-m','platformio','run','-d',str(target),'-e',ENV]
    pio=target/'.pio/build'/ENV
    # No stale binary is accepted as this build's output.
    for name in ['firmware.bin','firmware-merged.bin']:
        p=pio/name
        if p.exists():p.unlink()
    subprocess.run(cmd,check=True)
    subprocess.run(cmd+['-t','mergebin'],check=True)
    app=pio/'firmware.bin';merged=pio/'firmware-merged.bin'
    if not app.is_file() or app.open('rb').read(1)!=b'\xe9':raise RuntimeError('Missing application image')
    inspect_merged(merged)
    # Match embedded app to application-only output, not just magic bytes.
    with merged.open('rb') as f:
        f.seek(0x10000)
        if f.read(app.stat().st_size)!=app.read_bytes():raise RuntimeError('Merged app does not match application binary')
    output.mkdir(parents=True,exist_ok=True)
    prefix='heltec-v4-companion-v056-outbox-alpha4-standalone'
    for source,suffix in [(app,'-app-UNTESTED.bin'),(merged,'-merged-UNTESTED.bin')]:
        dest=output/(prefix+suffix);shutil.copy2(source,dest)
        dest.with_name(dest.name+'.sha256').write_text(sha(dest)+'  '+dest.name+'\n')
        print('Built:',dest)
    manifest.update({'firmware':'COMPILED, FORMAT-CHECKED','hardware_test':'PENDING','merged_offset':'0x0','app_offset':'0x10000','dualboot_compatible':False})
    (output/'BUILD_STATUS.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('SUCCESS. No hardware flashed.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--faketec-source',type=Path,default=HOME/'faketec-v055-persistence')
    p.add_argument('--heltec-source',type=Path)
    p.add_argument('--target',type=Path,default=HOME/'heltec-v4-outbox-alpha4-source')
    p.add_argument('--output',type=Path,default=HOME/'Downloads/heltec-v4-outbox-alpha4-release')
    p.add_argument('--gps',action='store_true',help='Keep GPS page for optional GPS-equipped V4')
    p.add_argument('--prepare-only',action='store_true');p.add_argument('--reuse',action='store_true')
    a=p.parse_args();target=a.target.expanduser().resolve()
    if not a.reuse:prepare(a.faketec_source.expanduser().resolve(),a.heltec_source.expanduser().resolve() if a.heltec_source else None,target,a.gps)
    else:validate_prepared(target)
    if not a.prepare_only:build(target,a.output.expanduser().resolve())
if __name__=='__main__':
    try:main()
    except (RuntimeError,OSError,ValueError,KeyError,subprocess.CalledProcessError) as exc:sys.exit('STOP: '+str(exc))
