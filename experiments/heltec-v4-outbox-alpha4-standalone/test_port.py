"""Synthetic file-system checks, not a hardware compilation."""
from pathlib import Path
import tempfile, json
import build_heltec_outbox as b
with tempfile.TemporaryDirectory() as td:
    root=Path(td); base=root/'heltec'; donor=root/'fake'; target=root/'output'; gps=root/'gps'
    def put(root,rel,data):
        p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);return p
    for r in [base,donor]:
        put(r,'platformio.ini',b'[platformio]\n')
        for rel in b.BLOBS:
            data=(rel+' fixture').encode()
            if rel=='boards/heltec_v4.json':data=json.dumps({'build':{'mcu':'esp32s3','arduino':{'partitions':'default_16MB.csv'}},'upload':{'flash_size':'16MB'}}).encode()
            put(r,rel,data)
    b.BLOBS={rel:b.blob((base/rel).read_bytes()) for rel in b.BLOBS}
    for rel in b.FILES:put(donor,b.FOLDER/rel,b'fixture\n')
    put(donor,b.FOLDER/'MyMesh.cpp',b'FAKETEC_RELAY_PERSIST_V055 FAKETEC_OUTBOX_V056 FAKETEC_OUTBOX_ALPHA2 FAKETEC_OUTBOX_ALPHA3 bool MyMesh::advert(bool flood)')
    put(donor,b.FOLDER/'NodePrefs.h',b'adhoc_relay_remember adhoc_relay_last')
    ui=b'FAKETEC_ALPHA4_UI alpha4DrawSignal alpha4OpenAdvert HomePage::TAP_GUIDE\n#if defined(PROMICRO)\n'
    put(donor,b.FOLDER/'ui-new/UITask.cpp',ui)
    for rel,archive in [('OutboxV056.h','alpha2/OutboxV056.h'),('Alpha3Logic.h','alpha3/Alpha3Logic.h')]:
        data=(b.HERE/'outbox-v056'/archive).read_bytes()
        if rel=='Alpha3Logic.h':data=data.replace(b'bool enabled=true, any=false;',b'bool enabled=false, any=false;')
        put(donor,b.FOLDER/rel,data)
    put(base,b.FOLDER/'MyMesh.cpp',b'old Heltec companion')
    put(base,'variants/heltec_v4/local-fixture.h',b'preserved')
    b.prepare(donor,base,target,False);b.validate_prepared(target)
    assert (target/'variants/heltec_v4/local-fixture.h').read_bytes()==b'preserved'
    assert b'HELTEC_LORA_V4' in (target/b.FOLDER/'ui-new/UITask.cpp').read_bytes()
    assert (donor/b.FOLDER/'ui-new/UITask.cpp').read_bytes()==ui
    assert (base/b.FOLDER/'MyMesh.cpp').read_bytes()==b'old Heltec companion'
    assert b'bool enabled=true, any=false;' in (target/b.FOLDER/'Alpha3Logic.h').read_bytes()
    b.prepare(donor,base,gps,True);assert (gps/b.FOLDER/'ui-new/UITask.cpp').read_bytes()==ui
    try:b.prepare(donor,base,target,False);raise AssertionError('overwrote target')
    except RuntimeError as e:assert 'already exists' in str(e)
    (target/b.FOLDER/'MyMesh.cpp').write_text('changed')
    try:b.validate_prepared(target);raise AssertionError('accepted modified target')
    except RuntimeError as e:assert 'modified' in str(e)
    (base/'variants/heltec_v4/platformio.ini').write_text('loader')
    try:b.prepare(donor,base,root/'bad',False);raise AssertionError('accepted mismatched base')
    except RuntimeError as e:assert 'pinned standalone' in str(e)
    assert not (root/'bad').exists()
    image=root/'merged.bin';data=bytearray(0x10101);data[0]=0xe9;data[0x8000:0x8002]=b'\xaa\x50';data[0x10000]=0xe9;image.write_bytes(data)
    assert b.inspect_merged(image)==b.sha(image)
    data[0x10000]=0;image.write_bytes(data)
    try:b.inspect_merged(image);raise AssertionError('accepted bad image')
    except RuntimeError as e:assert 'magic' in str(e)
print('Port fixture tests PASS: isolated overlay, donor/base unchanged, group default, optional GPS, collision protection, source hash guard, merged-image format guard.')
