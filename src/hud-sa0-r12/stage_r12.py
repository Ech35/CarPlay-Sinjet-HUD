"""Patch the pinned R11 PAK without rebuilding any i-stop instructions.

Append one bounded display wrapper in verified FF space, redirect the existing
page-hook BL, and update the date/PAK integrity fields. No boot-stream, RAM
layout, resource bytes, CAN hooks, settings or Bluetooth protocol is changed.
"""
from pathlib import Path
from hashlib import sha256, md5
import json, struct, subprocess, sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'dist/sa0-r12/r12'
BASELINE=ROOT/'dist/sa0-r12/r11'
TOOLS=ROOT/'tools'
sys.path[:0]=[str(TOOLS)]
from common import zig_path
from hud_pak_tool import parse_records,record_header_checksum,record_header_valid
from elftools.elf.elffile import ELFFile
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB,CS_MODE_MCLASS
from keystone import Ks,KS_ARCH_ARM,KS_MODE_THUMB

BASE=0x08020200
VERSION=20231010
PIN='e5230506bb3464427dd6b5de51a0d2d3614a41815a15e089e8c732019689e008'
SOURCE=BASELINE/'baseline-r11.pak'
TARGET=ROOT/'dist/sa0-r12/mcu_HUDBASA0_231010_R12.pak'
OUT=WORK
STANDALONE=TARGET
EXT_LIMIT=0x080dfa9c
HOOK=0x080dfc1c

def sum8(data):
    n=sum(data)&255
    return 0 if n==255 else n

def build():
    WORK.mkdir(parents=True,exist_ok=True)
    original=SOURCE.read_bytes();assert sha256(original).hexdigest()==PIN
    records=parse_records(original);tops=[r for r in records if r.kind=='top']
    system=next(r for r in tops if r.name=='system.bin')
    old=original[system.payload_start:system.end]
    assert old==(BASELINE/'system_r11.bin').read_bytes()
    previous=json.loads((BASELINE/'reports/build.json').read_text(encoding='utf-8'))
    assert previous['version']+1==VERSION
    start=(int(previous['extension_end'],16)+3)&~3
    assert start==0x080dedb0 and set(old[start-BASE:EXT_LIMIT-BASE])=={255}
    old_page=int(previous['symbols']['r11_page'],16)
    md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS)
    ins=next(md.disasm(old[HOOK-BASE:HOOK-BASE+4],HOOK))
    assert ins.mnemonic=='bl' and int(ins.op_str[1:],0)==old_page&~1
    linker=f'''ENTRY(r12_page)
SECTIONS {{
 . = {start:#x};
 .text : {{ KEEP(*(.text.r12_page)) KEEP(*(.text*)) KEEP(*(.rodata*)) }}
 /DISCARD/ : {{ *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) *(.ARM.attributes*) }}
}}
r11_page = {old_page:#x};
'''
    (WORK/'r12.ld').write_text(linker,encoding='ascii')
    zig=zig_path()
    subprocess.run([str(zig),'cc','-target','thumb-freestanding-eabi','-mcpu=cortex_m4',
        '-mthumb','-mfloat-abi=soft','-Oz','-g','-ffreestanding','-fno-builtin',
        '-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables',
        '-nostdlib','-Wl,--gc-sections','-Wl,-e,r12_page','-T',str(WORK/'r12.ld'),
        '-o',str(WORK/'r12.elf'),str(HERE/'cruise.c')],check=True,cwd=ROOT)
    with (WORK/'r12.elf').open('rb') as f:
        elf=ELFFile(f);section=elf.get_section_by_name('.text');code=section.data()
        assert section['sh_addr']==start
        syms={s.name:s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols() if s.name}
        assert not any(s['sh_size'] for s in elf.iter_sections() if s.name in ('.data','.bss'))
    end=start+len(code);assert end<=EXT_LIMIT
    rom=bytearray(old);rom[start-BASE:end-BASE]=code
    ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
    patch,_=ks.asm(f'bl #{syms["r12_page"]&~1:#x}',addr=HOOK,as_bytes=True)
    assert len(patch)==4;rom[HOOK-BASE:HOOK-BASE+4]=patch
    before=b'#SW_DATE#20231009\0';after=b'#SW_DATE#20231010\0'
    assert rom.count(before)==1;date=rom.index(before);rom[date:date+len(before)]=after
    allowed=set(range(start-BASE,end-BASE))|set(range(HOOK-BASE,HOOK-BASE+4))|set(range(date,date+len(before)))
    changes=[BASE+i for i,(a,b) in enumerate(zip(old,rom)) if a!=b]
    assert len(old)==len(rom) and all(a-BASE in allowed for a in changes)
    # All existing R11 extension instructions, including the controller, are exact.
    assert rom[int(previous['extension_start'],16)-BASE:int(previous['extension_end'],16)-BASE]==old[int(previous['extension_start'],16)-BASE:int(previous['extension_end'],16)-BASE]
    assert rom[0x080dc820-BASE:start-BASE]==old[0x080dc820-BASE:start-BASE]
    result=bytearray(original);result[system.payload_start:system.end]=rom
    result[system.md5_offset:system.md5_offset+32]=md5(rom).hexdigest().encode('ascii')
    table=system.search_start+1
    for i in range(system.payload_start-table):
        lo=max(system.payload_start,system.offset+i*4096);hi=min(system.end,system.offset+(i+1)*4096)
        result[table+i]=sum8(result[lo:hi])
    for r in tops:
        struct.pack_into('<I',result,r.offset+8,VERSION)
        result[r.search_start]=record_header_checksum(result,r)
    checked=parse_records(result)
    assert len(checked)==624 and len(tops)==20 and all(record_header_valid(result,r) for r in checked)
    for r in records:
        if r.kind=='inner':assert result[r.offset:r.end]==original[r.offset:r.end]
        elif r.name!='system.bin':assert result[r.payload_start:r.end]==original[r.payload_start:r.end]
    assert sha256(SOURCE.read_bytes()).hexdigest()==PIN
    TARGET.parent.mkdir(parents=True,exist_ok=True);(WORK/'reports').mkdir(exist_ok=True)
    TARGET.write_bytes(result);(WORK/'system_r12.bin').write_bytes(rom)
    ram=(BASELINE/'initialized_ram_r11.bin').read_bytes()
    (WORK/'initialized_ram_r12.bin').write_bytes(ram)
    symbols={**previous['symbols'],'r12_page':hex(syms['r12_page'])}
    report={'module':'HUDBASA0','version':VERSION,'release':'231010 R12','baseline':'231009 R11',
        'source_sha256':PIN,'bytes':len(result),'sha256':sha256(result).hexdigest(),'md5':md5(result).hexdigest(),
        'system_bytes':len(rom),'app_end':hex(BASE+len(rom)),'app_limit':'0x080e0000',
        'extension_start':previous['extension_start'],'extension_end':hex(end),
        'new_extension_start':hex(start),'new_extension_bytes':len(code),'extension_remaining':EXT_LIMIT-end,
        'symbols':symbols,'state_bytes':112,'additional_heap_bytes':0,'additional_bss_bytes':0,
        'r11_controller_and_existing_extension_byte_exact':True,'boot_stream_and_initialized_ram_unchanged':True,
        'shared_factory_text_style_unchanged':True,'all_604_inner_records_unchanged':True,
        'other_19_resource_payloads_unchanged':True,'route_and_footer_geometry_unchanged':True,
        'cruise_font_px':{'standard':20,'BM':20,'MI':24},'private_text_width_px':32,
        'text_row_height_px':24,'digit_x':251,'digit_y':109,'font_all_three_states':True,
        'hook':{'site':hex(HOOK),'before':old[HOOK-BASE:HOOK-BASE+4].hex(),'after':bytes(patch).hex()},
        'changed_rom_byte_count':len(changes),'physical_hud_tested':False,
        'baseline_user_feedback':'R11 automatic i-stop close reported normal by user on 2026-12-08; R12 display not yet tested on HUD.'}
    (WORK/'reports/build.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('version','bytes','sha256','new_extension_bytes','extension_remaining','changed_rom_byte_count')},ensure_ascii=False))
    return report

if __name__=='__main__':build()
