"""Build SA0 R11 from the pinned, vehicle-tested R7 package.

Leave factory code/resources and the R7 footer extension in place. Repack only
the initialized-data stream at its original address, with a dedicated decoder
selected in the one scatter descriptor. Execute/compare the expanded RAM during
verification. New code must fit before the preexisting clock/footer extensions;
the application boundary 0x080E0000 and all RAM addresses stay unchanged.
"""
from pathlib import Path
from hashlib import sha256, md5
import json
import struct
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'dist/sa0-r12/r11'
TOOLS=ROOT/'tools'
sys.path[:0]=[str(TOOLS)]
from common import zig_path
from hud_pak_tool import parse_records, record_header_checksum, record_header_valid
from elftools.elf.elffile import ELFFile
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB
from boot_codec import encode, decode

BASE=0x08020200
VERSION=20231009
PIN='bb519e85707aa52cdfd3eb5846359b348f06031f406d1e08bcbb037be62649e9'
SOURCE=ROOT/'inputs/sa0-r7.pak'
OUT=WORK
TARGET=WORK/'baseline-r11.pak'
STANDALONE=TARGET
DATA_START=0x080dc840
EXT_LIMIT=0x080dfa9c  # Exact end of the original stream; R3 icon code starts here.


def sum8(data):
    n=sum(data)&255
    return 0 if n==255 else n


def build():
    WORK.mkdir(parents=True,exist_ok=True)
    blob=SOURCE.read_bytes();assert sha256(blob).hexdigest()==PIN
    records=parse_records(blob);tops=[r for r in records if r.kind=='top']
    system=next(r for r in tops if r.name=='system.bin')
    old=blob[system.payload_start:system.end]
    (WORK/'system_r7.bin').write_bytes(old)  # Derived only from the pinned public R7 input.
    assert BASE+len(old)==0x080dffe8
    assert struct.unpack_from('<IIII',old,0x080dc820-BASE)==(DATA_START,0x20000000,0xa00c,0x08021948)
    from ram_codec import decode as decode_original
    ram_size=struct.unpack_from('<I',old,0x080dc828-BASE)[0]
    original_ram,original_used=decode_original(old[DATA_START-BASE:],ram_size)
    assert len(original_ram)==0xa00c and DATA_START+original_used==EXT_LIMIT
    ram=bytearray(original_ram);ram_allowed=set();layout=[]
    for label,p,n in [('标准',0x187c,72),('BM',0x219c,73),('MI',0x2adc,73)]:
        for i in range(n):
            pos=p+i*32;ident=struct.unpack_from('<I',ram,pos+4)[0]
            x,y,w,h=struct.unpack_from('<hhhh',ram,pos+8)
            before=(x,y,w,h)
            if ident in (0xb4,0xb5,0xb6):x+=8
            elif ident==0x46 and label!='MI':x,w=251,36
            else:continue
            struct.pack_into('<hhhh',ram,pos+8,x,y,w,h)
            ram_allowed.update(range(pos+8,pos+16))
            layout.append({'theme':label,'id':hex(ident),'before':before,'after':(x,y,w,h)})
    assert len(layout)==11
    assert all(i in ram_allowed for i,(a,b) in enumerate(zip(original_ram,ram)) if a!=b)
    assert ram[0x217c:0x219c]==bytes(32)
    assert old.count(struct.pack('<I',0x20002184))==0
    packed=encode(bytes(ram));assert decode(packed,len(ram))==(bytes(ram),len(packed))
    ext_start=(DATA_START+len(packed)+3)&~3
    (WORK/'r11.ld').write_text(f'''ENTRY(r11_unpack)
SECTIONS {{
 . = {ext_start:#x};
 .text : {{ KEEP(*(.text.hooks)) KEEP(*(.text*)) KEEP(*(.rodata*)) }}
 /DISCARD/ : {{ *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) *(.ARM.attributes*) }}
}}
native_alloc = 0x0809CF21;
native_clear = 0x08020651;
native_copy = 0x08020601;
native_clock = 0x080BC27D;
native_can = 0x0802502B;
native_menu_render = 0x080A8B45;
native_text = 0x080A38C9;
native_normalize = 0x080A5C4D;
native_export_can = 0x080A0EB5;
old_footer_page = 0x080DFCE1;
''',encoding='ascii')
    zig=zig_path()
    cmd=[str(zig),'cc','-target','thumb-freestanding-eabi','-mcpu=cortex_m4','-mthumb',
         '-mfloat-abi=soft','-Oz','-g','-ffreestanding','-fno-builtin','-fno-stack-protector',
         '-fno-unwind-tables','-fno-asynchronous-unwind-tables','-nostdlib',
         '-Wl,--gc-sections','-Wl,-e,r11_unpack','-T',str(WORK/'r11.ld'),
         '-o',str(WORK/'r11.elf'),str(HERE/'istop.c'),str(HERE/'hooks.s')]
    subprocess.run(cmd,check=True,cwd=ROOT)
    with (WORK/'r11.elf').open('rb') as f:
        elf=ELFFile(f);section=elf.get_section_by_name('.text');code=section.data()
        assert section['sh_addr']==ext_start
        symbols={s.name:s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols() if s.name}
        assert not any(s['sh_size'] for s in elf.iter_sections() if s.name in ('.bss','.data'))
    assert ext_start+len(code)<=EXT_LIMIT,(hex(ext_start),len(code),EXT_LIMIT-ext_start)
    rom=bytearray(old)
    rom[DATA_START-BASE:EXT_LIMIT-BASE]=b'\xff'*(EXT_LIMIT-DATA_START)
    rom[DATA_START-BASE:DATA_START-BASE+len(packed)]=packed
    rom[ext_start-BASE:ext_start-BASE+len(code)]=code
    struct.pack_into('<I',rom,0x080dc82c-BASE,symbols['r11_unpack']&~1)
    ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB);patches=[]
    def patch(site,expected,instruction,purpose):
        start=site-BASE;assert old[start:start+4].hex()==expected,(hex(site),old[start:start+4].hex())
        data,_=ks.asm(instruction,addr=site,as_bytes=True)
        assert len(data)==4
        rom[start:start+4]=data
        patches.append({'site':hex(site),'before':expected,'after':data.hex(),'purpose':purpose})
    def branch(site,expected,symbol,call,purpose):
        patch(site,expected,f'{"bl" if call else "b.w"} #{symbols[symbol]&~1:#x}',purpose)
    # Each exact original instruction is pinned; never patch a guessed offset.
    from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB,CS_MODE_MCLASS
    md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS)
    sites=[(0x080252ae,'r11_can_hook',True,'接收报文观察'),
           (0x08064718,'r11_tick',False,'替换原生休眠启停策略'),
           (0x080a1880,'r11_menu_tail',False,'追加菜单项目13'),
           (0x080a8b20,'r11_toggle',False,'持久开关与取消'),
           (0x080a5c36,'r11_loaded',True,'旧开关值默认关闭迁移'),
           (0x080dfc1c,'r11_page',True,'标准/BM巡航私有文字样式')]
    expected_targets={0x080252ae:0x080a0eb4,0x080a5c36:0x080a5c4c,
                      0x080a8b88:0x080a38c8,0x080dfc1c:0x080dfce0}
    for site,symbol,call,purpose in sites:
        pin=old[site-BASE:site-BASE+4].hex()
        if call:
            ins=next(md.disasm(bytes.fromhex(pin),site))
            assert ins.mnemonic=='bl' and int(ins.op_str[1:],0)==expected_targets[site],(hex(site),ins.mnemonic,ins.op_str)
        else:
            assert pin=={0x08064718:'10b52648',0x080a1880:'c8627047',0x080a8b20:'10b50446'}[site]
        branch(site,pin,symbol,call,purpose)
    marker=b'#SW_DATE#20231002\0';assert rom.count(marker)==1
    date_at=rom.index(marker);rom[date_at:date_at+len(marker)]=b'#SW_DATE#20231009\0'
    allowed=set(range(DATA_START-BASE,EXT_LIMIT-BASE))|set(range(0x080dc82c-BASE,0x080dc830-BASE))|set(range(date_at,date_at+len(marker)))
    for p in patches:allowed.update(range(int(p['site'],16)-BASE,int(p['site'],16)-BASE+4))
    assert len(rom)==len(old) and all(i in allowed for i,(a,b) in enumerate(zip(old,rom)) if a!=b)
    # The pre-existing clock hook and every byte of the footer extension survive,
    # except its one pinned call redirected through the cruise-style wrapper.
    footer=bytearray(old[EXT_LIMIT-BASE:]);footer[0x080dfc1c-EXT_LIMIT:0x080dfc20-EXT_LIMIT]=rom[0x080dfc1c-BASE:0x080dfc20-BASE]
    assert rom[EXT_LIMIT-BASE:]==footer
    result=bytearray(blob);result[system.payload_start:system.end]=rom
    result[system.md5_offset:system.md5_offset+32]=md5(rom).hexdigest().encode('ascii')
    table=system.search_start+1
    for i in range(system.payload_start-table):
        lo=max(system.payload_start,system.offset+i*4096)
        hi=min(system.end,system.offset+(i+1)*4096)
        result[table+i]=sum8(result[lo:hi])
    for r in tops:
        struct.pack_into('<I',result,r.offset+8,VERSION)
        result[r.search_start]=record_header_checksum(result,r)
    checked=parse_records(result)
    assert len(checked)==624 and all(record_header_valid(result,r) for r in checked)
    for r in records:
        if r.kind=='inner':assert result[r.offset:r.end]==blob[r.offset:r.end]
        elif r.name!='system.bin':assert result[r.payload_start:r.end]==blob[r.payload_start:r.end]
    assert sha256(SOURCE.read_bytes()).hexdigest()==PIN
    TARGET.parent.mkdir(parents=True,exist_ok=True);(WORK/'reports').mkdir(exist_ok=True)
    TARGET.write_bytes(result);(WORK/'system_r11.bin').write_bytes(rom)
    (WORK/'initialized_ram_r11.bin').write_bytes(ram);(WORK/'boot_packed.bin').write_bytes(packed)
    (WORK/'extension.bin').write_bytes(code)
    report={'module':'HUDBASA0','version':VERSION,'release':'231009 R11','baseline':'231002 R7',
            'source_sha256':PIN,'bytes':len(result),'sha256':sha256(result).hexdigest(),'md5':md5(result).hexdigest(),
            'system_bytes':len(rom),'app_end':hex(BASE+len(rom)),'app_limit':'0x080e0000',
            'packed_ram_bytes':len(packed),'expanded_ram_bytes':len(ram),'extension_bytes':len(code),
            'extension_start':hex(ext_start),'extension_end':hex(ext_start+len(code)),
            'extension_remaining':EXT_LIMIT-ext_start-len(code),'ram_addresses_unchanged':True,
            'layout':layout,'patches':patches,'symbols':{k:hex(v) for k,v in symbols.items() if k.startswith('r11_')},
            'all_604_inner_records_unchanged':True,'other_19_resource_payloads_unchanged':True,
            'r7_footer_protocol_and_clock_preserved':True,'physical_vehicle_tested':False,
            'status_feedback':'No decoded OFF acknowledgement; bounded button simulation only.',
            'state_bytes':112,'menu_third_line':'factory blank, unchanged from R10a',
            'speed_gate':False,'manual_button_yield':False,'off_confirm_ticks':500,
            'window_starts_on_first_valid_running_rpm':True}
    (WORK/'reports/build.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('version','bytes','sha256','packed_ram_bytes','extension_bytes','extension_remaining')},ensure_ascii=False))
    return report


if __name__=='__main__':build()
