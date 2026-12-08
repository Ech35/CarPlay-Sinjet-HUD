"""Execute the real R12 page wrapper; audit the moving route icon and glyphs.

The packaged Thumb page code runs with bounded heap/GUI calls. Route movement
and native geometry are executed, not treated as a static bottom-position car.
TTF ink checks use Pillow/FreeType as a measurement aid, not the physical HUD
or the complete factory rasterizer. The GPT illustration is never a test input.
"""
from pathlib import Path
from io import BytesIO
from hashlib import sha256,md5
import struct,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stage_r12 as b
HERE,ROOT=b.WORK,b.ROOT
from PIL import ImageFont
from native_geometry import Native
from unicorn import UC_HOOK_CODE
from hud_pak_tool import parse_records,record_header_valid

import controller_fixture
scope=vars(controller_fixture)
CPU=scope['CPU']
blob=b.TARGET.read_bytes();old=b.SOURCE.read_bytes();records=parse_records(blob)
rom=(HERE/'system_r12.bin').read_bytes();ram=(HERE/'initialized_ram_r12.bin').read_bytes()
report=json.loads((HERE/'reports/build.json').read_text(encoding='utf-8'))
original_style=ram[0x1388:0x1388+56]
assert original_style[16:19]==b'\x18'*3
font_record=next(r for r in records if r.name=='font.ttf')
font_data=blob[font_record.payload_start:font_record.end]
font=ImageFont.truetype(BytesIO(font_data),20)
glyphs=[]
for number in range(256):
    value=str(number);bbox=font.getmask(value,mode='L').getbbox()
    right=bbox[2] if bbox else 0
    assert right<=32 and 284-(251+right)>=2,(value,bbox)
    glyphs.append({'value':value,'advance_px':font.getlength(value),'ink_right_px':right,
                   'gap_to_route_car_px':284-251-right})

def rect(w):return list(w[3:7])
def intersects(a,z):
    return max(a[0],z[0])<min(a[0]+a[2],z[0]+z[2]) and max(a[1],z[1])<min(a[1]+a[3],z[1]+z[3])

c=CPU(boot=False);themes=[]
for name,p,n in [('标准',0x2000187c,72),('BM',0x2000219c,73),('MI',0x20002adc,73),('标准再次',0x2000187c,72)]:
    old_page=c.run('r11_page',p)
    before=[tuple(struct.unpack('<HHIhhhhIIII',c.u.mem_read(old_page+i*32,32))) for i in range(n+4)]
    page=c.run('r12_page',p);assert page==old_page
    after=[tuple(struct.unpack('<HHIhhhhIIII',c.u.mem_read(page+i*32,32))) for i in range(n+4)]
    value=next(w for w in after if w[2]==0x46)
    style=bytes(c.u.mem_read(value[9],56))
    if name!='MI':
        assert rect(value)==[251,109,32,24] and style[16:19]==b'\x14'*3
        assert [struct.unpack_from('<HH',style,24+8*i) for i in range(3)]==[(32,24)]*3
        for i,w in enumerate(after):
            expected=list(before[i])
            if w[2]==0x46:expected[5]=32
            assert list(w)==expected
        # Check every color/alignment/string-ID/height field outside the six
        # changed width bytes and three font bytes against the shared stock style.
        allowed={16,17,18,24,25,32,33,40,41}
        assert all(a==z or i in allowed for i,(a,z) in enumerate(zip(style,original_style)))
    else:
        assert rect(value)==[149,93,42,24] and value[9]==0x20001388
        assert style==original_style and before==after
    assert bytes(c.u.mem_read(0x20001388,56))==original_style
    footer=[rect(w) for w in after if 0xd0<=w[2]<=0xd3]
    assert footer==[[76,144,62,16],[142,144,44,16],[190,144,76,16],[66,144,9,16]]
    icon=next(w for w in after if w[2]==0x45)
    if name!='MI':assert rect(icon)==[226,111,25,18]
    route={hex(w[2]):rect(w) for w in after if w[2] in (0xb4,0xb5,0xb6)}
    assert route['0xb4']==[287,35,8,117] and route['0xb6']==[284,136,14,14]
    themes.append({'theme':name,'cruise_rect':rect(value),'font_all_states':list(style[16:19]),
                   'cruise_icon_rect':rect(icon),'route':route,'footer':footer})

# Run the exact wrapper through the stock page-hook trampoline too. Footer
# fields and the R11 controller private style are allocated by native callers.
hook_cpu=CPU(boot=False)
hook_cpu.word(0x20000214,0x20008ce0);hook_cpu.byte(0x2002c681,7);hook_cpu.word(0x2002c840,1)
hook_cpu.run(0x0809f0bc,7,0x2000187c)
assert bytes(hook_cpu.u.mem_read(hook_cpu.word(scope['PTR'])+52+16,3))==b'\x14'*3

# If the 112-byte private style/controller block fails while the footer block
# succeeds, the wrapper must not alter the globally shared 24px factory style.
class PrivateFailCPU(CPU):
    def boundary(self,target,args):
        if target==0x0809cf20 and args[0]==112:return 0
        return super().boundary(target,args)
f=PrivateFailCPU(boot=False);page=f.run('r12_page',0x2000187c)
assert page!=0x2000187c and bytes(f.u.mem_read(0x20001388,56))==original_style
assert not f.word(scope['PTR'])
fail=CPU(boot=False,fail=True);assert fail.run('r12_page',0x2000187c)==0x2000187c
assert bytes(fail.u.mem_read(0x20001388,56))==original_style
assert c.run('r12_page',0x20003000)==0x20003000

# Independent execution of the factory path movement and effective bounds.
# Sweep every reachable offset: the car can occupy 104 different Y positions.
cfg=bytearray(256);struct.pack_into('<II',cfg,0x70,1,1)
dynamic=[]
for name,p,n in [('标准',0x187c,72),('BM',0x219c,73),('MI',0x2adc,73)]:
    ws=[(p+i*32,struct.unpack_from('<HHIhhhhIIII',ram,p+i*32)) for i in range(n)]
    car=next(a for a,w in ws if w[2]==0xb6)
    value=[251,109,32,24] if name!='MI' else [149,93,42,24]
    m=Native(rom,ram,bytes(cfg));m.u.hook_add(UC_HOOK_CODE,m.stub,begin=0x0809ec80,end=0x0809ec80)
    ys=set()
    for done in range(1001):
        m.call(0x0806f842,(0x20000000+car,1000,done))
        m.call(0x080ad1e4,(0x20000000+car,0x20033000))
        box=list(struct.unpack('<hhhh',m.u.mem_read(0x20033000,8)));ys.add(box[1])
        assert not intersects(value,box),(name,done,box)
        for footer in ([76,144,62,16],[142,144,44,16],[190,144,76,16]):assert not intersects(footer,box)
    assert min(ys)==33 and max(ys)==136 and len(ys)==104
    dynamic.append({'theme':name,'progress_inputs':1001,'distinct_car_y_positions':104,
                    'cruise_control_overlap':False,'footer_overlap':False})

# Independent PAK preflight, without relying solely on the builder's assertions.
headers=md5s=block_slots=0
retained_block_diagnostics=[]
for r in records:
    assert record_header_valid(blob,r);headers+=1
    if r.kind=='top':
        assert r.tag==20231010
        assert blob[r.md5_offset:r.md5_offset+32].decode('ascii')==md5(blob[r.payload_start:r.end]).hexdigest();md5s+=1
        for i in range(r.payload_start-r.search_start-1):
            lo=max(r.payload_start,r.offset+i*4096);hi=min(r.end,r.offset+(i+1)*4096)
            stored=blob[r.search_start+1+i];calculated=b.sum8(blob[lo:hi])
            if r.name=='system.bin':assert stored==calculated;block_slots+=1
            elif stored!=calculated:
                # Historical FE placeholders/legacy tables are diagnostic only;
                # preserve those resource payloads/tables exactly as in R11.
                assert blob[r.search_start+1+i]==old[r.search_start+1+i]
                retained_block_diagnostics.append({'record':r.name,'slot':i,'stored':stored,'calculated':calculated})
assert b'#SW_MODULE#HUDBASA0' in rom and b'#SW_DATE#20231010\0' in rom
result={'version':20231010,'sha256':sha256(blob).hexdigest(),'themes':themes,
        'all_256_cruise_values_measured':True,'widest_three_digit_ink_px':max(x['ink_right_px'] for x in glyphs),
        'minimum_three_digit_ink_gap_px':min(x['gap_to_route_car_px'] for x in glyphs),
        'font_sha256':sha256(font_data).hexdigest(),'glyph_measurement_engine':'Pillow/FreeType; not complete factory rasterizer',
        'shared_style_preserved_on_success_and_allocation_failure':True,'extra_heap_bytes':0,
        'actual_page_hook_executed':True,'dynamic_route':dynamic,'record_headers':headers,
        'top_md5s':md5s,'modified_system_block_slots':block_slots,
        'retained_resource_block_diagnostic_count':len(retained_block_diagnostics),
        'retained_resource_block_diagnostics':retained_block_diagnostics,
        'physical_or_optical_hud_tested':False}
(HERE/'reports/layout.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'layout_passed':True,'themes':3,'glyph_values':256,'dynamic_car_cases':3003,
                  'minimum_ink_gap_px':result['minimum_three_digit_ink_gap_px'],'headers':headers,
                  'top_md5s':md5s,'block_slots':block_slots},ensure_ascii=False))
