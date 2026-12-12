"""Minimal R2c -> R3 repack; preserve iAP2 hooks, scripts, kernel and metadata.

Rebuild only three existing files. Compare every filesystem entry, including
modes, symlinks and untouched contents. Never rebuild the radio/iAP2 patches.
"""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from tempfile import TemporaryDirectory
import sys,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'src'))
from elftools.elf.elffile import ELFFile
from PySquashfsImage import SquashFsImage
from repack_u5 import make_tar,metadata,package_update,parse_update,rebuild_squashfs
BASE=ROOT/'inputs/8952_26052617.8952.1_HUD_R2c.img'
PIN='c324634e3391aa292b39325f144001540e22cafface2770f5af84277edf16def'
OUT=ROOT/'dist/u6a-r3';OUT.mkdir(parents=True,exist_ok=True)
def inventory(data):
    return {f.path.lstrip('/') or '.':(metadata(f),f.read_bytes() if f.is_file else None) for f in SquashFsImage.from_bytes(data)}
def arm(data):
    e=ELFFile(BytesIO(data));assert e.elfclass==32 and e.little_endian and e['e_machine']=='EM_ARM'
    assert not any(s['p_type']=='PT_INTERP' for s in e.iter_segments())
    for s in e.iter_segments():
        if s['p_type']=='PT_LOAD':assert s['p_filesz']<=s['p_memsz'] and s['p_offset']+s['p_filesz']<=len(data)
def main():
    old=BASE.read_bytes();assert sha256(old).hexdigest()==PIN
    entries=parse_update(old);assert b'ly_project_name = "ly8952";' in entries[0].data
    before=inventory(entries[1].data)
    changed={'app/u6hud_ble':(HERE/'u6hud_ble').read_bytes(),'ota/www/index.html':(HERE/'index.html').read_bytes(),
             'ota/www/cgi-bin/u6diag.cgi':(HERE/'u6diag.cgi').read_bytes()}
    arm(changed['app/u6hud_ble']);arm(changed['ota/www/cgi-bin/u6diag.cgi'])
    for key in ['app/libiap.so','app/lylinkapp','app/lyLink.sh','ota/www/cgi-bin/u6hud_ble.cgi']:assert key in before
    with TemporaryDirectory(prefix='squash-r3-',dir=HERE) as temp:
        temp=Path(temp);tar=temp/'customer.tar';fs=temp/'customer.squash'
        expected,pseudo=make_tar(entries[1].data,tar,changed,{})
        rebuilt=rebuild_squashfs(entries[1].data,tar,fs,expected,pseudo)
        assert len(rebuilt)<=len(entries[1].data)
        result=package_update(entries,rebuilt.ljust(len(entries[1].data),b'\0'))
    final=parse_update(result);assert len(result)==len(old) and final[0]==entries[0] and final[2:]==entries[2:]
    after=inventory(final[1].data);assert before.keys()==after.keys()
    assert {k for k in before if before[k]!=after[k]}==changed.keys()
    for key,data in changed.items():assert after[key]==(before[key][0],data)
    for k in ['app/u6hud_ble','ota/www/cgi-bin/u6diag.cgi']:assert after[k][0][0]&0o777==0o755
    p=OUT/'8952_26052617.8952.1_HUD_R3.img';p.write_bytes(result)
    info={'module':'ly8952','version':'U6A_R3','base_version':'26052617.8952.1','baseline_sha256':PIN,'bytes':len(result),
          'sha256':sha256(result).hexdigest(),'customer_used':len(rebuilt),'customer_capacity':len(entries[1].data),
          'changed_files':list(changed),'iAP2_CarPlay_and_boot_scripts_exact_R2c':True,'all_other_paths_modes_contents_unchanged':True,
          'native_archive_checksums_verified':True,'physical_hardware_tested':False}
    (OUT/'package.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(info,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
