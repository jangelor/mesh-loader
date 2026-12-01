#!/usr/bin/env python3
from pathlib import Path
import sys, shutil
root=Path(sys.argv[1]); target=root/'examples/companion_radio/Alpha3Logic.h'
new=(Path(__file__).resolve().parent/'alpha3/Alpha3Logic.h').read_bytes()
old=new.replace(b'bool enabled=true, any=false;',b'bool enabled=false, any=false;')
assert new!=old
if target.exists():
    current=target.read_bytes()
    if current==new: print('Group default already ON')
    elif current==old:
        backup=target.with_name('Alpha3Logic.h.group-off.bak')
        if backup.exists() and backup.read_bytes()!=old: sys.exit('STOP: existing group-default backup differs')
        if not backup.exists(): shutil.copy2(target,backup)
        target.write_bytes(new)
        print('Group default ON; strict repeater retained; backup:',backup)
    else: sys.exit('STOP: installed Alpha3Logic.h differs from expected source; no changes made')
else: print('Group default will be installed with Alpha 3')
