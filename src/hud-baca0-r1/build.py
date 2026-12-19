"""Build CA0 261127 R1 from the original bylinxx 261126 icon-expanded PAK.

Four display-only hooks, clock enable and date are the only old-ROM changes.
Keep startup RAM, all original icons, CAN and factory settings exact.
"""
from pathlib import Path
from hashlib import md5,sha256
import sys,struct,json,argparse,subprocess,os,shutil
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from hud_pak_tool import parse_records,record_header_valid
from common import initial_ram,BASE
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
from elftools.elf.elffile import ELFFile
VERSION=20261127;LIMIT=0x080e0000
SOURCE=ROOT/'inputs/mcu_HUDBACA0_261126.pak'
PIN='01c94418d62952c3623261897c83d72b13f7077820eb2f6aeec208f9b5784b2f'
OUT=ROOT/'dist/ca0-r1';OUT.mkdir(parents=True,exist_ok=True)
SITES={0x080840d8:('ca_clock_hook','08674867'),0x0809e82c:('ca_page_hook','02460020'),
       0x08071230:('ca_receive_hook','2de9f047'),0x080b9748:('ca_tick_hook','7c480068')}
def align(n):return (n+4095)//4096*4096
def sum8(data):
    value=sum(data)&255;return 0 if value==255 else value
def pack(name,version,payload):
    encoded=name.encode();fixed=48+len(encoded);n=1
    while n!=align(fixed+n+len(payload))//4096:n=align(fixed+n+len(payload))//4096
    size=fixed+n+len(payload)
    head=struct.pack('<I4sIB',size,b'\x66\x60\x23\x84',version,len(encoded))+encoded+b'\0'+md5(payload).hexdigest().encode()+b'\0'
    start=len(head)+1+n
    table=bytes(sum8(payload[max(start,i*4096)-start:min(size,(i+1)*4096)-start]) for i in range(n))
    return head+bytes([sum8(head)])+table+payload
def image(blob,rom,version):
    out=bytearray()
    for r in parse_records(blob):
        if r.kind!='top':continue
        payload=rom if r.name=='system.bin' else blob[r.payload_start:r.end]
        out.extend(pack(r.name,version,payload));out.extend(b'\xff'*(align(len(out))-len(out)))
    assert all(record_header_valid(out,r) for r in parse_records(out))
    return bytes(out)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--zig');args=ap.parse_args()
    blob=SOURCE.read_bytes();assert sha256(blob).hexdigest()==PIN
    r=next(r for r in parse_records(blob) if r.kind=='top' and r.name=='system.bin')
    old=blob[r.payload_start:r.end];assert BASE+len(old)==0x080df3a8
    ram=initial_ram(old);assert ram[0x217c:0x219c]==bytes(32)
    assert struct.pack('<I',0x20002180) not in old
    (OUT/'initialized-ram.bin').write_bytes(ram)
    ld='''ENTRY(ca_receive_hook)
SECTIONS { . = 0x080df3a8; .text : { KEEP(*(.text.hooks)) *(.text*) KEEP(*(.rodata*)) }
/DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) *(.ARM.attributes*) } }
native_alloc = 0x0809c691; native_copy = 0x08020601; native_clear = 0x08020651;
native_gui = 0x080a3691; native_text = 0x080a3039; native_show = 0x080a2801;
native_flush = 0x080a31ed; native_clock_resume = 0x080840dd;
native_page_resume = 0x0809e831; native_receive_resume = 0x08071235; native_tick_resume = 0x080b974d;
'''
    (OUT/'display.ld').write_text(ld,encoding='ascii')
    zig=args.zig or os.environ.get('ZIG') or shutil.which('zig')
    if not zig:raise SystemExit('Provide Zig 0.13.0 with --zig or ZIG')
    subprocess.run([str(zig),'cc','-target','thumb-freestanding-eabi','-mcpu=cortex_m4','-mthumb','-mfloat-abi=soft',
        '-Oz','-g','-ffreestanding','-fno-builtin','-fno-stack-protector','-nostdlib','-Wl,--gc-sections','-Wl,-e,ca_receive_hook',
        '-T',str(OUT/'display.ld'),'-o',str(OUT/'display.elf'),str(HERE/'display.c'),str(HERE/'hooks.s'),str(HERE/'utf8.s')],check=True)
    with (OUT/'display.elf').open('rb') as f:
        elf=ELFFile(f);section=elf.get_section_by_name('.text');code=section.data()
        assert section['sh_addr']==BASE+len(old)
        syms={s.name:s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols() if s.name}
        assert not any(s['sh_size'] for s in elf.iter_sections() if s.name in ('.data','.bss'))
    result=bytearray(old);patches=[];ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
    for site,(name,pin) in SITES.items():
        off=site-BASE;assert result[off:off+4].hex()==pin,(hex(site),result[off:off+4].hex())
        branch,_=ks.asm(f'b.w #{syms[name]&~1:#x}',addr=site,as_bytes=True);assert len(branch)==4
        result[off:off+4]=branch;patches.append({'address':hex(site),'symbol':name,'before':pin,'after':branch.hex()})
    assert result.count(b'#SW_DATE#20261126\0')==1
    result=result.replace(b'#SW_DATE#20261126\0',b'#SW_DATE#20261127\0')
    result.extend(code);result.extend(bytes((-len(result))%4));assert BASE+len(result)<=LIMIT
    pak=image(blob,bytes(result),VERSION);name='mcu_HUDBACA0_261127_R1.pak'
    (OUT/name).write_bytes(pak);(OUT/'system_r1.bin').write_bytes(result)
    (OUT/'mcu_HUDBACA0_261128_restore_261126.pak').write_bytes(image(blob,old.replace(b'#SW_DATE#20261126\0',b'#SW_DATE#20261128\0'),20261128))
    size=struct.unpack_from('<I',code,syms['ca_state_size']-(BASE+len(old)))[0]
    report={'model':'HUDBACA0','version':VERSION,'baseline_sha256':PIN,'sha256':sha256(pak).hexdigest(),'bytes':len(pak),
        'system_end':hex(BASE+len(result)),'application_limit':hex(LIMIT),'free_application_bytes':LIMIT-BASE-len(result),
        'extension_bytes':len(code),'heap_bytes':size,'symbols':{n:hex(v) for n,v in syms.items() if n.startswith('ca_') or n.startswith('native_') or n=='text_ok'},
        'patches':patches,'startup_ram_unchanged':True,'CAN_and_vehicle_control_unchanged':True,
        'original_native_clock_route_message_reused':True,'bottom_protocol':2,'physical_hardware_tested':False}
    (OUT/'build.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:report[k] for k in ['model','version','sha256','bytes','extension_bytes','system_end','free_application_bytes','heap_bytes']}))
if __name__=='__main__':main()
