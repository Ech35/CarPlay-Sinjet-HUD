"""Replay packaged FB0 Thumb code, not a Python copy of the new receiver.

Only external heap/GUI scheduling/SPI hardware is simulated. Startup decoder,
page lookup, UTF-8 validator, native command encoding, icon mapper, PAK lookup
and MD5 validator run from the actual candidate. No physical HUD claim.
"""
from pathlib import Path
import sys,struct,json,random
from hashlib import sha256,md5
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from fb_common import BASE,index_records,initial_ram
from native_fixture import HudCpu,HEAP,GROUP,SCRATCH,ARGS
from unicorn import UC_HOOK_CODE,UC_PROT_READ,UC_PROT_EXEC
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
report=json.loads((ROOT/'dist/fb0-r2a/build.json').read_text(encoding='utf8'))
symbols={k:int(v,16) for k,v in report['symbols'].items()}
OUT=ROOT/'dist/fb0-r2a'
blob=(OUT/'mcu_HUDBAFB0_201016_R2a.pak').read_bytes()
old=(ROOT/'inputs/mcu_HUDBAFB0_201013.pak').read_bytes()
records,tops,children=index_records(blob);old_records,old_tops,old_children=index_records(old)
rom=blob[tops['system.bin'].payload_start:tops['system.bin'].end]
before=old[old_tops['system.bin'].payload_start:old_tops['system.bin'].end]
ram=initial_ram(before)

def word(c,a):return struct.unpack('<I',c.uc.mem_read(a,4))[0]
def put(c,a,v):c.uc.mem_write(a,struct.pack('<I',v))
def packet(slot=0,text='9min'):
    b=text.encode('utf8') if isinstance(text,str) else text
    return bytes([1,0xe2,2,slot])+b+b'\0'

class CPU(HudCpu):
    def __init__(self,fail_alloc=False):
        super().__init__(rom,blob,20201016);self.calls=[];self.allocations=[];self.fail_alloc=fail_alloc
        self.uc.mem_map(0x21000000,0x1000)
        self.uc.mem_protect(0x08020000,0xe0000,UC_PROT_READ|UC_PROT_EXEC)
        for a in (0x08086a5c,0x080867d8,0x0809b8c4):self.uc.hook_add(UC_HOOK_CODE,self.external,begin=a,end=a)
        put(self,0x200001e0,0x20006700)
        self.uc.mem_write(0x2002770d,b'\x05');put(self,0x200277ac,1)
    def external(self,u,pc,size,data):
        args=tuple(u.reg_read(r) for r in ARGS)
        if pc==0x080822c4 and args[0]==2396:
            self.allocations.append(args[0])
            u.reg_write(UC_ARM_REG_R0,0 if self.fail_alloc else HEAP);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if pc in (0x08086a5c,0x080867d8,0x0809b8c4):
            if pc==0x08086a5c:
                text=bytes(u.mem_read(args[2],32)).split(b'\0')[0].decode('utf8');self.calls.append(('text',args[1],text))
            if pc==0x080867d8:
                fifth=word(self,u.reg_read(UC_ARM_REG_SP));self.calls.append(('ratio',*args[1:],fifth))
            u.reg_write(UC_ARM_REG_R0,1000 if pc==0x0809b8c4 else 0);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if pc==0x08086370:self.calls.append(('visible',*args[1:]))
        if pc==0x08086c60:self.calls.append(('flush',*args[:2]))
        super().external(u,pc,size,data)
    def rx(self,p,channel=1):
        a=0x21001000-len(p);self.uc.mem_write(a,p)
        return self.run(symbols['fb_receive'],channel,a,len(p))
    def tick(self):
        self.calls=[];self.run(symbols['fb_tick']);return list(self.calls)
    def page(self,theme=0):
        put(self,0x200001e0,0x20006700+0x158*theme)
        return self.run(0x08065384,5)

checks=[]
assert len(records)==len(old_records)+1 and len(tops)==17 and len(blob)%4096==0
assert set(tops)==set(old_tops)
for r in records:
    # Header is parsed independently by index_records; the payload MD5 has a
    # fixed 32-byte ASCII field immediately before NUL/checksum/bitmap.
    head=blob[r.offset:r.payload_start]
    wanted=md5(blob[r.payload_start:r.end]).hexdigest().encode()
    assert wanted in head,(r.name,'payload MD5')
    assert set(blob[r.search_start+1:r.payload_start])=={0xfe}
    assert r.tag==(20201016 if r.kind=='top' else 0x12345678)
for key,r in old_children.items():
    n=children[key];assert old[r.offset:r.end]==blob[n.offset:n.end],key
for name,r in tops.items():
    if name not in ['system.bin','naviInfo.pak']:
        o=old_tops[name];assert blob[r.payload_start:r.end]==old[o.payload_start:o.end],name
assert children.keys()-old_children.keys()=={('naviInfo.pak','lightColumnCar.png')}
allowed={i for p in report['patches'] for i in range(int(p['address'],16)-BASE,int(p['address'],16)-BASE+4)}
at=before.index(b'#SW_DATE#20201013')+9;allowed.update(range(at,at+8))
assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,rom)))
assert rom[:512]==before[:512] and initial_ram(rom)==ram
assert '#SW_DATE#20201016'.encode() in rom
checks.append({'all_record_MD5_headers_and_FE_markers':len(records),'original_inner_resources_exact':len(old_children),'original_CAN_code_unchanged':True})

c=CPU();c.uc.mem_write(0x20000000,bytes(len(ram)));c.run(0x08021428,0x080b242c,0x20000000,len(ram))
assert bytes(c.uc.mem_read(0x20000000,len(ram)))==ram
put(c,0x200001e0,0x20006700)
for theme in range(4):
    ptr=c.page(theme);assert HEAP<=ptr<HEAP+2396
    assert word(c,0x20000000+[0x6714,0x686c,0x69c4,0x6b1c][theme])==ptr
    assert c.run(0x08065374,ptr)==ptr+62*32
    assert c.run(0x08064fc2,5,0xd0)==ptr+56*32
    assert c.run(0x08064fc2,5,0xd6)==ptr+61*32
    for i in range(56):
        b=bytes(c.uc.mem_read(ptr+i*32,32));orig=ram[0x954+i*32:0x974+i*32]
        if i!=23:assert b==orig,(theme,i)
    for i in range(56,62):
        w=struct.unpack('<HHIhhhhIIII',c.uc.mem_read(ptr+i*32,32));assert w[1]==0 and w[3]>=0 and w[4]>=0 and w[3]+w[5]<=300 and w[4]+w[6]<=160
        style=w[8] or w[9];assert HEAP<=style<HEAP+2396
assert c.allocations==[2396]
for ident,index in [(0xd4,59),(0xd5,60)]:
    w=ptr+index*32;style=word(c,w+20)
    assert c.uc.mem_read(w,1)==b'\x09' and c.uc.mem_read(style+12,1)==b'\x11'
    for pct in [0,1,40,99,100]:
        # Execute the original GUI ratio decoder/setter, not the new C stub.
        c.run(0x0805fa24,5,ident,100,pct)
        assert struct.unpack('<H',c.uc.mem_read(style+14,2))[0]==pct
failed=CPU(True);assert failed.page()==0x20000954 and word(failed,0x20006714)==0x20000954
assert failed.uc.mem_read(0x20001058,4)==bytes(4)
checks.append({'native_startup_decoder':True,'four_native_page_lookups_and_leaf_finds':True,'native_vertical_bar_setter_10_pixel_boundaries':True,'writable_heap_bytes':2396,'allocation_failure_preserves_stock':True})

c=CPU();ptr=c.page()
assert not any(x[:1]==('text',) for x in c.tick())
for i,t in enumerate(['10min','19:33','4.3km']):assert c.rx(packet(i,t))==1
calls=c.tick();assert [x[2] for x in calls if x[0]=='text']==['10min','19:33','4.3km']
assert c.tick()==[]
for i in range(3):assert ('visible',0xc0,0xd0+i,1) in calls
assert c.rx(bytes.fromhex('343100102700'))==1
assert c.rx(b'\1\2'+struct.pack('<II',6000,10000))==0
calls=c.tick();assert ('ratio',0xc0,0xd4,100,100) in calls and ('ratio',0xc0,0xd5,100,40) in calls
for a in [0x20007b19,0x20023cd8]:
    c.uc.mem_write(a,b'\1')
    if a==0x20023cd8:c.uc.mem_write(0x200277fa,b'\1')
    calls=c.tick();assert ('visible',0xc0,0xd0,0) in calls
    c.uc.mem_write(a,b'\0');assert ('visible',0xc0,0xd0,1) in c.tick()
for page in [0,1,2,3,4,6,7,8,9]:
    c.uc.mem_write(0x2002770d,bytes([page]));assert c.tick()==[]
    c.uc.mem_write(0x2002770d,b'\5');assert ('visible',0xc0,0xd0,1) in c.tick()
put(c,0x200277ac,0);assert ('visible',0xc0,0xd4,0) in c.tick()
put(c,0x200277ac,1);c.tick()
assert c.rx(b'\1\xe0\0')==0
calls=c.tick();assert all(('visible',0xc0,w,0) in calls for w in [0xd0,0xd1,0xd2,0xd4,0xd5,0xd6])
checks.append({'three_slots_and_40_percent':True,'no_change_fast_path':True,'menus_debug_tpms_bluetooth_gating':True,'navigation_end_clears_all':True})

for i in range(3):c.rx(packet(i,'保留'))
bad=[packet(3),packet(255),packet(0,b'\xff'),packet(0,b'\xc0\x80'),packet(0,b'\xed\xa0\x80'),packet(0,b'a\0b'),packet(0,b'\n'),packet(0,'x'*32),packet()[:-1]+b'x',b'\1\xe2',b'\1\xe2\2',b'\1\xe2\2\0',b'\x34\x31\x01\x10\0\0',b'\x34\x31\0\0\0\0']
for p in bad:
    before_state=bytes(c.uc.mem_read(HEAP,2396));c.rx(p);assert bytes(c.uc.mem_read(HEAP,2396))==before_state,p.hex()
prior=bytes(c.uc.mem_read(HEAP,2396));c.uc.mem_write(0x200243f1,b'\2');c.rx(packet());assert bytes(c.uc.mem_read(HEAP,2396))==prior
rng=random.Random(8952);samples=[bytes([x]) for x in range(256)]+[bytes(rng.randrange(256) for _ in range(rng.randrange(0,32))) for _ in range(1000)]
for raw in samples:
    a=0x21001000-len(raw)
    if raw:c.uc.mem_write(a,raw)
    try:raw.decode('utf8');valid=not any(x<32 or x==127 for x in raw)
    except UnicodeDecodeError:valid=False
    assert bool(c.run(symbols['text_ok'],a,len(raw)))==valid,raw.hex()
checks.append({'guarded_malformed_packets':len(bad),'utf8_samples':len(samples),'input_priority_preserved':True})

legacy=HudCpu(before,old,20201013);c=CPU()
for theme in range(4):
    for icon in range(256):assert c.draw(icon,theme)==legacy.draw(icon,theme),(theme,icon)
for logical in [0,2,100,0x152,0x2861,0x4000,0x4010,0x402d,0xffff]:
    assert c.descriptor(logical)==legacy.descriptor(logical)
assert c.descriptor(0x402e)==struct.pack('<HHHH',*([0x402e]*4))
assert c.name(0x402e)==(1,b'naviInfo.pak>lightColumnCar.png')
assert c.name(0x402e,4)[0]==0
car=children[('naviInfo.pak','lightColumnCar.png')]
assert c.locate('naviInfo.pak>lightColumnCar.png')==car.offset
assert c.md5_record(car)==1
checks.append({'legacy_theme_icon_combinations_unchanged':1024,'new_car_native_mapping_name_lookup_MD5':True})

recovery=(OUT/'mcu_HUDBAFB0_201017_restore_R1.pak').read_bytes();rs,ts,cs=index_records(recovery)
assert all(r.tag==20201017 for r in rs if r.kind=='top') and cs.keys()==old_children.keys()
rr=recovery[ts['system.bin'].payload_start:ts['system.bin'].end]
assert rr==before.replace(b'#SW_DATE#20201013\0',b'#SW_DATE#20201017\0')
checks.append({'recovery_R1_functionality_exact_higher_date':True})
result={'sha256':sha256(blob).hexdigest(),'checks':checks,'physical_tested':False}
(OUT/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(result,ensure_ascii=False,indent=2))
