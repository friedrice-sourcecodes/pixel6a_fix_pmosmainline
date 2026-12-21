#!/usr/bin/env python3
"""Extract a private Bluejay Android runtime from read-only stock images."""
from pathlib import Path
import subprocess
import sys
import os
import tempfile

if len(sys.argv) != 2: raise SystemExit('usage: prepare-private-modem.py PRIVATE_IMAGE_DIRECTORY')
base=Path(sys.argv[1]).resolve()
for image in ('system-b.img', 'vendor-b.img'):
    if not (base / image).is_file(): raise SystemExit('Missing image: '+image)
if (base / 'props.default').exists(): raise SystemExit('props.default already exists')
root=base/'android'
if root.exists(): raise SystemExit('android staging already exists; inspect it first')
os.umask(0o077)
for d in ('system','vendor/bin','vendor/firmware','apex','dev','proc','sys','data','mnt/vendor'):
    (root/d).mkdir(parents=True,exist_ok=True)
system=base/'system-b.img'; vendor=base/'vendor-b.img'

def debug(image, command):
    r=subprocess.run(['debugfs','-R',command,str(image)],capture_output=True)
    if r.returncode or b'File not found' in r.stderr or b'not a directory' in r.stderr:
        raise RuntimeError(command+': '+r.stderr.decode(errors='replace'))
    return r.stdout

for name in ('bin','lib64','lib','etc'):
    debug(system,f'rdump /system/{name} {root}/system')
for name in ('lib64','etc'):
    debug(vendor,f'rdump /{name} {root}/vendor')
for name in ('cbd','rfsd','sh','toybox_vendor'):
    debug(vendor,f'dump /bin/{name} {root}/vendor/bin/{name}')
    (root/'vendor/bin'/name).chmod(0o755)
debug(vendor,f'rdump /firmware/carrierconfig {root}/vendor/firmware')
with tempfile.TemporaryDirectory(dir=base) as scratch:
    for name in ('com.android.runtime','com.android.i18n','com.android.tzdata'):
        archive=Path(scratch)/(name+'.apex')
        debug(system,f'dump /system/apex/{name}.apex {archive}')
        payload=Path(scratch)/(name+'.img')
        with payload.open('wb') as f:
            subprocess.run(['unzip','-p',str(archive),'apex_payload.img'],stdout=f,check=True)
        dest=root/'apex'/name; dest.mkdir()
        debug(payload,f'rdump / {dest}')
        if not any(dest.iterdir()):
            raise RuntimeError('empty APEX extraction: '+name)
for name in ('efs','efs_backup','modem_userdata','modem_img','persist'):
    (root/'mnt/vendor'/name).mkdir(parents=True,exist_ok=True)
for name in ('ssrdump/coredump','radio/image','log/cbd/err','log/rfsd','slog','gps'):
    (root/'data/vendor'/name).mkdir(parents=True,exist_ok=True)
(root/'data/props').mkdir(parents=True,exist_ok=True)
for path,target in ((root/'bin','vendor/bin'),(root/'system/bin/sh','/vendor/bin/sh')):
    if path.is_symlink() or path.exists(): path.unlink()
    path.symlink_to(target)
props=debug(vendor,'cat /build.prop').decode(errors='strict').splitlines()
props=[x for x in props if x and not x.startswith('#') and '=' in x]
props+=['ro.boot.slot_suffix=_a','ro.bootmode=unknown','ro.debuggable=0',
        'vendor.cbd.partition=modem_a','persist.vendor.modem.efs.clear.action=done']
(base/'props.default').write_text('\n'.join(props)+'\n')
print('Private Android files extracted; libprop and toybox links still required.')
