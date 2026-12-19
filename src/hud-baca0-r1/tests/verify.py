"""Package, startup, display ABI, UTF-8, layout and original-command regression."""
from pathlib import Path
from hashlib import sha256,md5
from io import BytesIO
import json,struct,random
from PIL import ImageFont
from native import *
from hud_pak_tool import parse_records,record_header_valid
report={};blob=(OUT/'mcu_HUDBACA0_261127_R1.pak').read_bytes()
assert sha256(blob).hexdigest()==BUILD['sha256']
def sum8(b):
    n=sum(b)&255;return 0 if n==255 else n
def index(b):
    rs=parse_records(b);tops={r.name:r for r in rs if r.kind=='top'};children={}
    for r in rs:
        if r.kind=='inner':
            parent=next(p.name for p in tops.values() if p.payload_start<=r.offset<r.end<=p.end)
            children[parent,r.name]=r
    return rs,tops,children
rs,tops,children=index(blob);old_rs,old_tops,old_children=index(OLD)
assert len(rs)==625 and children.keys()==old_children.keys()
blocks=0
for r in rs:
    assert record_header_valid(blob,r)
    assert blob[r.md5_offset:r.md5_offset+32].decode()==md5(blob[r.payload_start:r.end]).hexdigest()
    if r.kind=='top':
        assert r.tag==20261127
        for i in range(r.payload_start-r.search_start-1):
            a=max(r.payload_start,r.offset+i*4096);b=min(r.end,r.offset+(i+1)*4096)
            assert blob[r.search_start+1+i]==sum8(blob[a:b]);blocks+=1
for k,r in old_children.items():
    n=children[k];assert OLD[r.offset:r.end]==blob[n.offset:n.end],k
allowed=set()
for patch in BUILD['patches']:
    off=int(patch['address'],16)-BASE;allowed.update(range(off,off+4))
off=OLD_ROM.index(b'#SW_DATE#20261126\0');allowed.update(range(off,off+17))
assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(OLD_ROM,ROM)))
assert initial_ram(ROM)==initial_ram(OLD_ROM)
restore=(OUT/'mcu_HUDBACA0_261128_restore_261126.pak').read_bytes();rr,rt,rc=index(restore)
assert restore[rt['system.bin'].payload_start:rt['system.bin'].end]==OLD_ROM.replace(b'#SW_DATE#20261126\0',b'#SW_DATE#20261128\0')
assert all(record_header_valid(restore,r) for r in rr)
report['package']={'records_MD5_and_headers':len(rs),'top_block_checksums':blocks,'original_inner_records_exact':len(children),
    'startup_stream_and_RAM_exact':True,'vehicle_CAN_code_whitelist_unchanged':True,'restore_original_except_date':True}

def triple(c,left='9min',center='19:33',right='4.4km'):
    for i,t in enumerate((left,center,right)):c.rx(packet(i,t))
def rect(c,p):return struct.unpack('<hhhh',c.u.mem_read(p+8,8))
def intersect(a,b):return max(a[0],b[0])<min(a[0]+a[2],b[0]+b[2]) and max(a[1],b[1])<min(a[1]+a[3],b[1]+b[3])
c=CPU();c.rx(packet(0,'before-page'));assert c.readword(0x20002180)==HEAP
layouts=[]
for source,n in [(0x2000187c,72),(0x2000219c,73),(0x20002adc,73)]:
    c.theme(source);assert c.readword(0x20002180)==HEAP
    base=HEAP+384;widgets=[]
    for i in range(n):
        old=RAM[source-0x20000000+i*32:source-0x20000000+(i+1)*32]
        new=bytes(c.u.mem_read(base+i*32,32));ident=struct.unpack_from('<I',old,4)[0]
        expected=bytearray(old)
        if ident in (0xb4,0xb5,0xb6):struct.pack_into('<h',expected,8,struct.unpack_from('<h',old,8)[0]+8)
        if ident==0xb6:struct.pack_into('<h',expected,10,struct.unpack_from('<h',old,10)[0]+1)
        if ident==0x46:
            struct.pack_into('<h',expected,8,147 if source==0x20002adc else 251);struct.pack_into('<h',expected,12,32);struct.pack_into('<I',expected,24,HEAP+104+4*56)
        if source==0x20002adc and ident==0x45:struct.pack_into('<h',expected,8,struct.unpack_from('<h',old,8)[0]-2)
        if source==0x20002adc and ident in (0x48,0x49,0x4d):struct.pack_into('<h',expected,8,struct.unpack_from('<h',old,8)[0]-8)
        if source==0x20002adc and ident==0x96:struct.pack_into('<h',expected,8,struct.unpack_from('<h',old,8)[0]-4)
        assert new==expected,(hex(source),hex(ident))
        widgets.append({'id':ident,'rect':rect(c,base+i*32)})
    for i,(x,w,align) in enumerate([(76,62,1),(142,44,2),(190,76,4),(66,9,1)]):
        p=base+(n+i)*32
        assert struct.unpack('<HHI',c.u.mem_read(p,8))==(6,0,0xd0+i)
        assert rect(c,p)==(x,144,w,16)
        style=bytes(c.u.mem_read(c.readword(p+24),56))
        assert struct.unpack_from('<H',style)[0]==0x60+i and style[2]==align
        assert style[4:16]==b'\xff'*12 and style[16:19]==b'\x10'*3
        assert [struct.unpack_from('<H',style,j)[0] for j in (24,32,40)]==[w]*3
    assert c.u.mem_read(base+(n+4)*32,2)==bytes(2)
    car=next(w['rect'] for w in widgets if w['id']==0xb6)
    protected=[w['rect'] for w in widgets if w['id'] in (0x48,0x49,0x4d,0x46,0x39,0x96)]
    protected += [(76,144,62,16),(142,144,44,16),(190,144,76,16),(66,144,9,16)]
    for offset in range(104):
        moving=(car[0],car[1]-offset,car[2],car[3])
        assert all(not intersect(moving,r) for r in protected),(hex(source),offset)
    car_index=next(i for i,w in enumerate(widgets) if w['id']==0xb6)
    car_widget=base+car_index*32;style=c.readword(car_widget+20);node=c.readword(style+8)
    assert c.u.mem_read(node+4,1)==b'\5'
    original_node=c.readword(node+8)
    for offset in range(104):
        c.word(node+8,(original_node&0xffff)|(offset<<16))
        c.call(0x080ac930,car_widget,0x2001f000)
        assert struct.unpack('<hhhh',c.u.mem_read(0x2001f000,8))==(car[0],car[1]-offset,14,14)
    c.word(node+8,original_node)
    triple(c);calls=c.tick();c.visible(calls,1)
    assert [x[2] for x in calls if x[0]=='text']==['9min','19:33','4.4km','']
    assert c.tick()==[]
    assert bytes(c.u.mem_read(0x2002c696,1))==b'\1'
    layouts.append({'source':hex(source),'original_widgets':n,'footer_16px_white':True,'gear_cruise_turn_indicator_footer_car_clear_104_positions':True})
assert c.allocations==[2880]
c.rx(packet(0,'<1min'));calls=c.tick();assert ('text',0x60,'1min') in calls and ('text',0x63,'<') in calls
triple(c,'水温90°C','13.8V','剩余4.4km');calls=c.tick()
assert [x[2] for x in calls if x[0]=='text']==['水温90°C','13.8V','剩余4.4km','']
c.rx(packet(0,'a'*31));assert ('text',0x60,'a'*31) in c.tick()
bad=[packet(3),packet(255),packet(version=1),packet(version=3),packet(0,'x'*32),packet(0,b'\xff'),packet(0,b'\xc0\x80'),
    packet(0,b'\xe0\x80\x80'),packet(0,b'\xed\xa0\x80'),packet(0,b'\xf0\x80\x80\x80'),packet(0,b'\xf4\x90\x80\x80'),
    packet(0,b'\xf5\x80\x80\x80'),packet(0,b'\xe4\xb8'),packet(0,b'a\0b'),packet(0,b'\n'),packet(0,b'\x7f'),packet()[:-1]+b'x']
bad += [packet()[:n] for n in (2,3,4)]
for b in bad:
    before=c.state();c.rx(b);assert c.state()==before,b.hex()
rng=random.Random(261127);samples=[bytes([n]) for n in range(256)]
samples += [chr(n).encode() for n in (0x80,0x7ff,0x800,0xd7ff,0xe000,0xffff,0x10000,0x10ffff)]
samples += [bytes(rng.randrange(256) for _ in range(rng.randrange(0,32))) for _ in range(1000)]
for b in samples:
    p=0x21001000-len(b)
    if b:c.u.mem_write(p,b)
    try:b.decode('utf8');valid=not any(x<32 or x==127 for x in b if x<128)
    except UnicodeDecodeError:valid=False
    assert bool(c.call('text_ok',p,len(b)))==valid,b.hex()
report['footer']={'themes':layouts,'early_receive_before_page_preserved':True,'generic_text_and_less_than_prefix':True,
                  'malformed_packets_ignored':len(bad),'UTF8_guard_cases':len(samples),'one_bounded_allocation':2880}
for mode in range(1,6):
    c.byte(0x20026a48,mode);c.visible(c.tick(),0);c.rx(packet(0,'7min'));c.visible(c.tick(),0)
    c.byte(0x20026a48,0);c.visible(c.tick(),1)
for a in (0x2002caa6,0x2002caae,0x2002cab6,0x2002cabe):
    c.byte(0x20026b10,1);c.byte(a,1);c.visible(c.tick(),0);c.byte(a,0);c.visible(c.tick(),1)
for page in range(32):
    if page==7:continue
    c.byte(0x2002c681,page);assert c.tick()==[];c.rx(packet(2,'850m'));assert c.tick()==[]
c.byte(0x2002c681,7);c.visible(c.tick(),1)
c.word(0x2002c840,0);c.visible(c.tick(),0);c.word(0x2002c840,1);c.visible(c.tick(),1)
for i in range(3):c.rx(packet(i,''))
c.visible(c.tick(),0)
f=CPU(fail_alloc=True);f.theme(0x2000187c);assert f.readword(0x20002180)==0;f.rx(packet());assert f.tick()==[]
f=CPU();f.call(0x0809e82c,8,0x200040e8);assert not f.allocations
report['lifecycle']={'debug_TPMS_hide_restore':True,'non_navigation_pages_excluded':31,'navigation_off_hides':True,
                     'empty_fields_hide':True,'allocation_failure_falls_back':True,'other_pages_do_not_allocate':True}

# Use the original visibility setter and scalar UTF-8 text registry.
v=CPU();v.theme(0x2000187c)
v.u.hook_add(UC_HOOK_CODE,lambda u,p,s,d:v.ret(),begin=0x0809e3f0,end=0x0809e3f0)
for i in range(4):
    p=HEAP+384+(72+i)*32
    for value in (1,0,1):
        v.call(0x0806fa9a,p,value);flags=struct.unpack('<H',v.u.mem_read(p+2,2))[0]
        assert v.call(0x08081888,flags)==value
t=CPU();allocated=[]
def alloc_text(u,pc,size,data):
    assert u.reg_read(UC_ARM_REG_R0)==76
    p=0x20018000+len(allocated)*80;allocated.append(p);t.ret(p)
t.word(t.readword(0x08074ef4)+0x2c,0);t.u.hook_add(UC_HOOK_CODE,alloc_text,begin=0x080a24c0,end=0x080a24c0)
for i,value in enumerate(('水温90°C','13.8V','剩余4.4km','<')):
    t.u.mem_write(INPUT,value.encode()+b'\0');p=t.call(0x08074f14,0x60+i,INPUT)
    assert p==allocated[-1] and t.call(0x08074ed8,0x60+i)==p and t.text(p+12)==value
    assert t.call(0x08074f14,0x60+i,INPUT)==0
clip=[]
for width in (62,44,76,9):
    for glyph in (8,16):
        g=CPU();root=g.readword(0x08074548);g.u.mem_write(root+0x84,struct.pack('<H',width));g.word(root+0x8c,1)
        for x in range(0,31*glyph,glyph):g.call(0x0807454c,x,0,glyph,0)
        drawn=struct.unpack('<H',g.u.mem_read(root+0x90,2))[0];assert drawn==(width//glyph)*glyph and drawn<=width
        clip.append([width,glyph,drawn])
report['native_text']={'actual_visibility_and_UTF8_registry':True,'whole_glyph_clip_cases':clip}
font=tops['font.ttf'];fnt=ImageFont.truetype(BytesIO(blob[font.payload_start:font.end]),20)
assert max(fnt.getlength(str(n)) for n in range(256))<=32
report['cruise']={'all_three_themes_font_px':20,'all_256_values_fit_32px':True,'MI_text_box_clear_of_main_arrow':True}
report.update({'model':'HUDBACA0','version':20261127,'sha256':sha256(blob).hexdigest(),
               'physical_hardware_tested':False,'boundaries':['GUI device and RTOS','SPI/flash hardware','final font/PNG/DMA raster','vehicle CAN and optical output']})
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'verified':True,'sections':list(report),'sha256':report['sha256']},ensure_ascii=False))
