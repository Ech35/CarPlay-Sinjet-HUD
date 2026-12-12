"""Build FB0 R2a from the pinned R1; preserve all FB0 vehicle/CAN code.

Keep the original startup RAM stream, size and BSS exact. The original group-5
lookup hook publishes one bounded writable heap clone in the four theme tables.
ROM contains templates only. Other theme pages and the source styles stay exact.
"""
from pathlib import Path
from hashlib import sha256,md5
import sys,struct,json,subprocess,os,shutil,argparse
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
TOOLS=ROOT/'tools'
sys.path.insert(0,str(TOOLS))
from hud_pak_tool import parse_records,record_header_checksum,record_header_valid
from fb_common import initial_ram
from elftools.elf.elffile import ELFFile
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
BASE=0x08020200;VERSION=20201016;LIMIT=0x080e0000
SOURCE=ROOT/'inputs/mcu_HUDBAFB0_201013.pak'
PIN='27358bfb627fbc8cb295a5776e324996bce295ca58e7179762880c5e3f89143d'
OUT=ROOT/'dist/fb0-r2a';OUT.mkdir(parents=True,exist_ok=True)
def align(n,a=4096):return (n+a-1)//a*a
def sum8(b):
    v=sum(b)&255;return 0 if v==255 else v
def pack(name,tag,payload):
    name=name.encode();fixed=48+len(name);n=1
    while n!=align(fixed+n+len(payload))//4096:n=align(fixed+n+len(payload))//4096
    size=fixed+n+len(payload)
    head=struct.pack('<I4sIB',size,b'\x66\x60\x23\x84',tag,len(name))+name+b'\0'+md5(payload).hexdigest().encode()+b'\0'
    return head+bytes([sum8(head)])+b'\xfe'*n+payload
def generate(ram):
    lines=['typedef unsigned char u8;typedef unsigned short u16;typedef unsigned int u32;',
           'struct Widget {u16 kind,flags;u32 id;short x,y,w,h;u32 reserved,image,text,tail;};']
    for i,(width,al) in enumerate([(80,1),(66,2),(80,4)]):
        b=bytearray(ram[0x728:0x760]);struct.pack_into('<H',b,0,0x60+i);b[2]=al
        for j in range(3):struct.pack_into('<HH',b,24+8*j,width,16)
        lines.append('const u8 ft%d[56] __attribute__((aligned(4)))={%s};'%(i,','.join(map(str,b))))
    b=bytearray(ram[0x648:0x680])
    for j in range(3):struct.pack_into('<HH',b,24+8*j,30,20)
    lines.append('const u8 cruise[56] __attribute__((aligned(4)))={%s};'%','.join(map(str,b)))
    # FB0 native ratio setter: kind 9, byte 12 = 0x11 (vertical),
    # unsigned halfword at byte 14 = current pixel height. Kind 8 is not a bar.
    lines+=['const u32 blue[4]={0xff5386f6,0xff5386f6,0xff5386f6,17};',
            'const u32 gray[4]={0xffb7b7b7,0xffb7b7b7,0xffb7b7b7,17};',
            'const u16 car[6]={0x402e,0x402e,0x402e,0,0,0};',
            '__attribute__((used)) const struct Widget fb_page[]={']
    for off in range(0x954,0x1054,32):
        fields=list(struct.unpack_from('<HHIhhhhIIII',ram,off));assert fields[0]
        if off==0xc34:fields[3]=252;fields[5]=30;fields[9]='(u32)cruise'
        lines.append('{'+','.join(str(x) if isinstance(x,str) else hex(x) if x>=0 else str(x) for x in fields)+'},')
    for i,(x,w) in enumerate([(12,80),(103,66),(190,80)]):
        lines.append(f'{{6,0,{0xd0+i},{x},144,{w},16,0,0,(u32)ft{i},0}},')
    lines+=['{9,0,0xd4,288,36,6,100,0,(u32)blue,0,0},',
            '{9,0,0xd5,288,36,6,100,0,(u32)gray,0,0},',
            '{1,0,0xd6,284,140,14,14,0,(u32)car,0,0},','{0}};']
    (OUT/'page.c').write_text('\n'.join(lines)+'\n',encoding='ascii')
def image(blob,rom,tag,extra=None):
    records=parse_records(blob);out=bytearray()
    for r in (r for r in records if r.kind=='top'):
        payload=blob[r.payload_start:r.end]
        if r.name=='system.bin':payload=rom
        elif extra and r.name=='naviInfo.pak':payload+=pack('lightColumnCar.png',0x12345678,extra)
        out.extend(pack(r.name,tag,payload));out.extend(b'\xff'*(align(len(out))-len(out)))
    rs=parse_records(out);assert all(r.payload_start is not None and record_header_valid(out,r) for r in rs)
    assert {r.tag for r in rs if r.kind=='top'}=={tag}
    return bytes(out)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--zig');args=ap.parse_args()
    blob=SOURCE.read_bytes();assert sha256(blob).hexdigest()==PIN
    rs=parse_records(blob);r=next(r for r in rs if r.kind=='top' and r.name=='system.bin');old=blob[r.payload_start:r.end]
    assert BASE+len(old)==0x080b4844
    ram=initial_ram(old);assert ram[0x1054:0x1074]==bytes(32)
    assert struct.pack('<I',0x20001058) not in old
    generate(ram)
    ld='''ENTRY(fb_receive_hook)
SECTIONS { . = 0x080b4844; .text : { KEEP(*(.text.hooks)) *(.text*) KEEP(*(.rodata*)) }
/DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) *(.ARM.attributes*) } }
native_alloc=0x080822c5; native_clear=0x08020589; native_copy=0x08020539;
native_clock=0x0809b8c5; native_gui=0x08086ee1; native_text=0x08086a5d;
native_show=0x08086371; native_flush=0x08086c61; native_ratio=0x080867d9;
native_receive_resume=0x0805c5b1; native_loop_check=0x0805cc55;
native_page_resume=0x08065389;
old_logical=0x080b47a9; old_name=0x080b47ad;
'''
    (OUT/'display.ld').write_text(ld.replace('=',' = '),encoding='ascii')
    zig=args.zig or os.environ.get('ZIG') or shutil.which('zig')
    if not zig:raise SystemExit('Provide Zig 0.13.0 with --zig or ZIG')
    subprocess.run([str(zig),'cc','-target','thumb-freestanding-eabi','-mcpu=cortex_m4','-mthumb','-mfloat-abi=soft','-Oz','-g','-ffreestanding','-fno-builtin','-fno-stack-protector','-nostdlib','-Wl,--gc-sections','-T',str(OUT/'display.ld'),'-o',str(OUT/'display.elf'),str(HERE/'display.c'),str(OUT/'page.c'),str(HERE/'hooks.s'),str(HERE/'utf8.s')],check=True)
    with (OUT/'display.elf').open('rb') as f:
        e=ELFFile(f);sec=e.get_section_by_name('.text');code=sec.data();assert sec['sh_addr']==BASE+len(old)
        syms={s.name:s['st_value'] for s in e.get_section_by_name('.symtab').iter_symbols() if s.name}
        assert not any(s['sh_size'] for s in e.iter_sections() if s.name in ('.bss','.data'))
    offsets=[0x6714,0x686c,0x69c4,0x6b1c]
    for off in offsets:assert struct.unpack_from('<I',ram,off)[0]==0x20000954
    (OUT/'initialized-ram.bin').write_bytes(ram)
    rom=bytearray(old);rom.extend(code);rom.extend(b'\xff'*(-len(rom)%4));stream=0x080b242c
    assert struct.unpack_from('<IIII',old,0x080b240c-BASE)==(0x080b242c,0x20000000,len(ram),0x08021428)
    ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB);patches=[]
    for site,name,linked in [(0x08065384,'fb_page_hook',False),(0x0805c5ac,'fb_receive_hook',False),(0x080997de,'fb_tick_hook',True),
                             (0x08060bf8,'fb_logical_hook',False),(0x080653b8,'fb_name_hook',False)]:
        patch,_=ks.asm(f'{"bl" if linked else "b.w"} #{syms[name]&~1:#x}',addr=site,as_bytes=True);assert len(patch)==4
        patches.append({'address':hex(site),'before':old[site-BASE:site-BASE+4].hex(),'after':patch.hex(),'symbol':name})
        rom[site-BASE:site-BASE+4]=patch
    assert old[0x0805c5ac-BASE:0x0805c5b0-BASE].hex()=='70b50646'
    marker=b'#SW_DATE#20201013\0';assert rom.count(marker)==1;at=rom.index(marker)
    rom[at:at+len(marker)]=b'#SW_DATE#20201016\0'
    assert BASE+len(rom)<LIMIT
    allowed=set(range(at,at+len(marker)))
    for p in patches:allowed.update(range(int(p['address'],16)-BASE,int(p['address'],16)-BASE+4))
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(old,rom)))
    png=(HERE/'assets/lightColumnCar.png').read_bytes()
    assert sha256(png).hexdigest()=='6d6a9a787a6c5918b267c9623f6afc6be7e014163a024babb42d269631724622'
    result=image(blob,bytes(rom),VERSION,png)
    target=OUT/'mcu_HUDBAFB0_201016_R2a.pak';target.write_bytes(result)
    (OUT/'system_r2a.bin').write_bytes(rom)
    recovery=old.replace(marker,b'#SW_DATE#20201017\0')
    (OUT/'mcu_HUDBAFB0_201017_restore_R1.pak').write_bytes(image(blob,recovery,20201017))
    report={'module':'HUDBAFB0','version':VERSION,'baseline_sha256':PIN,'sha256':sha256(result).hexdigest(),'bytes':len(result),'system_end':hex(BASE+len(rom)),
        'symbols':{k:hex(v) for k,v in syms.items()},'patches':patches,'ram_changed_pointer_offsets':offsets,
        'ram_stream':hex(stream),'ram_bytes':len(ram),'startup_ram_unchanged':True,'page_heap_bytes':2396,'native_decoder':'0x08021428',
        'native_CAN_functions_unchanged':True,'new_clock_or_notifications':False,'physical_hardware_tested':False}
    (OUT/'build.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('version','bytes','sha256','system_end')},ensure_ascii=False))
if __name__=='__main__':main()
