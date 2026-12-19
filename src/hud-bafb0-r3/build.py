"""Build FB0 201018 R3 from the pinned R1; preserve vehicle/CAN code.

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
BASE=0x08020200;VERSION=20201018;LIMIT=0x080e0000
SOURCE=ROOT/'inputs/mcu_HUDBAFB0_201013.pak'
PIN='27358bfb627fbc8cb295a5776e324996bce295ca58e7179762880c5e3f89143d'
OUT=ROOT/'dist/fb0-r3';OUT.mkdir(parents=True,exist_ok=True)
def align(n,a=4096):return (n+a-1)//a*a
def sum8(b):
    v=sum(b)&255;return 0 if v==255 else v
def pack(name,tag,payload,blocks=True):
    name=name.encode();fixed=48+len(name);n=1
    while n!=align(fixed+n+len(payload))//4096:n=align(fixed+n+len(payload))//4096
    size=fixed+n+len(payload)
    head=struct.pack('<I4sIB',size,b'\x66\x60\x23\x84',tag,len(name))+name+b'\0'+md5(payload).hexdigest().encode()+b'\0'
    prefix=head+bytes([sum8(head)])
    start=len(prefix)+n
    sums=bytes(sum8(payload[max(start,i*4096)-start:min(size,(i+1)*4096)-start])
        for i in range(n)) if blocks else b'\xfe'*n
    return prefix+sums+payload
def generate(ram):
    lines=['typedef unsigned char u8;typedef unsigned short u16;typedef unsigned int u32;',
           'struct Widget {u16 kind,flags;u32 id;short x,y,w,h;u32 reserved,image,text,tail;};']
    for i,(width,al) in enumerate([(80,1),(66,2),(80,4)]):
        b=bytearray(ram[0x728:0x760]);struct.pack_into('<H',b,0,0x60+i);b[2]=al
        for j in range(3):struct.pack_into('<HH',b,24+8*j,width,16)
        lines.append('const u8 ft%d[56] __attribute__((aligned(4)))={%s};'%(i,','.join(map(str,b))))
    b=bytearray(ram[0x648:0x680])
    b[16:19]=bytes([20])*3
    for j in range(3):struct.pack_into('<HH',b,24+8*j,32,24)
    lines.append('const u8 cruise[56] __attribute__((aligned(4)))={%s};'%','.join(map(str,b)))
    # One whole reserved band is rendered atomically using the extracted
    # SA0 mask. It includes every old/new 14x14 car location.
    lines+=['const u32 band[4]={0xff000000,0xff000000,0xff000000,0};',
            'const u16 car[6]={0x402e,0x402e,0x402e,0,0,0};',
            '__attribute__((used)) const struct Widget fb_page[]={']
    for off in range(0x954,0x1054,32):
        fields=list(struct.unpack_from('<HHIhhhhIIII',ram,off));assert fields[0]
        lines.append('{'+','.join(str(x) if isinstance(x,str) else hex(x) if x>=0 else str(x) for x in fields)+'},')
    for i,(x,w) in enumerate([(12,80),(103,66),(190,80)]):
        lines.append(f'{{6,0,{0xd0+i},{x},144,{w},16,0,0,(u32)ft{i},0}},')
    lines+=['{9,0,0xd4,284,34,14,118,0,(u32)band,0,0},',
            '{1,0,0xd6,284,137,14,14,0,(u32)car,0,0},','{0}};']
    (OUT/'page.c').write_text('\n'.join(lines)+'\n',encoding='ascii')
def image(blob,rom,tag,extra=None):
    records=parse_records(blob);out=bytearray()
    for r in (r for r in records if r.kind=='top'):
        payload=blob[r.payload_start:r.end]
        if r.name=='system.bin':payload=rom
        elif extra and r.name=='naviInfo.pak':payload+=pack('lightColumnCar.png',0x12345678,extra,False)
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
native_ratio_resume=0x0805bb25; native_speed_resume=0x0808f647;
native_mark_page=0x08061389; native_solid=0x0805e759;
native_draw_icon=0x08090395; native_sleep=0x08098829;
native_is_screen=0x0806a7c5;
native_mutex_take=0x0809b229; native_mutex_give=0x0809b441;
old_logical=0x080b47a9; old_name=0x080b47ad;
'''
    (OUT/'display.ld').write_text(ld.replace('=',' = '),encoding='ascii')
    zig=args.zig or os.environ.get('ZIG') or shutil.which('zig')
    if not zig:raise SystemExit('Provide Zig 0.13.0 with --zig or ZIG')
    subprocess.run([str(zig),'cc','-target','thumb-freestanding-eabi','-mcpu=cortex_m4','-mthumb','-mfloat-abi=soft','-Oz','-g','-ffreestanding','-fno-builtin','-fno-stack-protector','-nostdlib','-Wl,--gc-sections','-Wl,-e,fb_receive_hook','-T',str(OUT/'display.ld'),'-o',str(OUT/'display.elf'),str(HERE/'display.c'),str(OUT/'page.c'),str(HERE/'hooks.s'),str(HERE/'utf8.s')],check=True)
    with (OUT/'display.elf').open('rb') as f:
        e=ELFFile(f);sec=e.get_section_by_name('.text');code=sec.data();assert sec['sh_addr']==BASE+len(old)
        syms={s.name:s['st_value'] for s in e.get_section_by_name('.symtab').iter_symbols() if s.name}
        layout=struct.unpack_from('<8I',code,syms['fb_layout']-sec['sh_addr'])
        assert not any(s['sh_size'] for s in e.iter_sections() if s.name in ('.bss','.data'))
    offsets=[0x6714,0x686c,0x69c4,0x6b1c]
    for off in offsets:assert struct.unpack_from('<I',ram,off)[0]==0x20000954
    (OUT/'initialized-ram.bin').write_bytes(ram)
    rom=bytearray(old);rom.extend(code);rom.extend(b'\xff'*(-len(rom)%4));stream=0x080b242c
    assert struct.unpack_from('<IIII',old,0x080b240c-BASE)==(0x080b242c,0x20000000,len(ram),0x08021428)
    ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB);patches=[]
    patch_list=[(0x08065384,'fb_page_hook',False),(0x0805c5ac,'fb_receive_hook',False),(0x080997de,'fb_tick_hook',True),
        (0x08060bf8,'fb_logical_hook',False),(0x080653b8,'fb_name_hook',False),
        (0x0805bb20,'fb_ratio_hook',False),(0x0808f640,'fb_speed_hook',False)]
    patch_list.extend((site,'fb_paint_hook',True) for site in (0x0805da06,0x0805da24,0x0805da3c))
    for site,name,linked in patch_list:
        patch,_=ks.asm(f'{"bl" if linked else "b.w"} #{syms[name]&~1:#x}',addr=site,as_bytes=True);assert len(patch)==4
        if site==0x0808f640:
            assert old[site-BASE:site-BASE+6].hex()=='70b52ded048b'
            patch+=b'\x00\xbf'
        patches.append({'address':hex(site),'before':old[site-BASE:site-BASE+len(patch)].hex(),'after':patch.hex(),'symbol':name})
        rom[site-BASE:site-BASE+len(patch)]=patch
    assert old[0x0805c5ac-BASE:0x0805c5b0-BASE].hex()=='70b50646'
    marker=b'#SW_DATE#20201013\0';assert rom.count(marker)==1;at=rom.index(marker)
    rom[at:at+len(marker)]=b'#SW_DATE#20201018\0'
    assert BASE+len(rom)<LIMIT
    allowed=set(range(at,at+len(marker)))
    for p in patches:allowed.update(range(int(p['address'],16)-BASE,int(p['address'],16)-BASE+len(bytes.fromhex(p['after']))))
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(old,rom)))
    png=(HERE/'assets/lightColumnCar.png').read_bytes()
    assert sha256(png).hexdigest()=='6d6a9a787a6c5918b267c9623f6afc6be7e014163a024babb42d269631724622'
    result=image(blob,bytes(rom),VERSION,png)
    target=OUT/'mcu_HUDBAFB0_201018_R3.pak';target.write_bytes(result)
    (OUT/'system_r3.bin').write_bytes(rom)
    recovery=old.replace(marker,b'#SW_DATE#20201019\0')
    (OUT/'mcu_HUDBAFB0_201019_restore_R1.pak').write_bytes(image(blob,recovery,20201019))
    report={'module':'HUDBAFB0','version':VERSION,'baseline_sha256':PIN,'sha256':sha256(result).hexdigest(),'bytes':len(result),'system_end':hex(BASE+len(rom)),
        'symbols':{k:hex(v) for k,v in syms.items()},'patches':patches,'ram_changed_pointer_offsets':offsets,
        'ram_stream':hex(stream),'ram_bytes':len(ram),'startup_ram_unchanged':True,'native_decoder':'0x08021428',
        'native_CAN_functions_unchanged':True,'new_clock_or_notifications':False,'physical_hardware_tested':False,
        'page_heap_bytes':layout[0],'layout':dict(zip(('size','text','widgets','ui_total','ui_done','ui_enabled','ui_commits','paints'),layout)),
        'route_mask_reference':'SA0 original raster 0x08083700; 8x117',
        'route_car_reference':'SA0 103-pixel travel; FB0 anchor y=137 to avoid stock turn indicator',
        'all_top_record_block_checksums_rebuilt':True}
    (OUT/'build.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('version','bytes','sha256','system_end')},ensure_ascii=False))
if __name__=='__main__':main()
