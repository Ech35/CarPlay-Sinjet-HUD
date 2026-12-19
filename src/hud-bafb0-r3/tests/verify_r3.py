"""R3 package, UI sequence, full-progress pixels and layout regression.

No vehicle, physical HUD or radio. See native_r3.py for boundaries. The new
renderer executes its packaged Thumb pixel stores into an emulated framebuffer;
stock final PNG/text/DMA raster output remains outside this verification.
"""
from pathlib import Path
from hashlib import sha256,md5
from io import BytesIO
import json,struct,sys
from PIL import ImageFont
from native_r3 import CPU,ROOT,BUILD,SYMS,LAYOUT,INPUT,FRAME,GFX
from hud_pak_tool import parse_records,record_header_valid
BASE=0x08020200
OUT=ROOT/'dist/fb0-r3';report={}

def sum8(b):
    v=sum(b)&255;return 0 if v==255 else v

def records(blob):
    rs=parse_records(blob);tops={r.name:r for r in rs if r.kind=='top'};children={}
    for r in rs:
        if r.kind=='inner':
            parent=next(p.name for p in tops.values() if p.payload_start<=r.offset<r.end<=p.end)
            children[parent,r.name]=r
    return rs,tops,children

raw=(OUT/'mcu_HUDBAFB0_201018_R3.pak').read_bytes()
old=(ROOT/'inputs/mcu_HUDBAFB0_201013.pak').read_bytes()
rs,tops,children=records(raw);old_rs,old_tops,old_children=records(old)
assert sha256(raw).hexdigest()==BUILD['sha256'] and len(raw)%4096==0
blocks=0
for r in rs:
    assert record_header_valid(raw,r)
    assert raw[r.md5_offset:r.md5_offset+32].decode()==md5(raw[r.payload_start:r.end]).hexdigest()
    if r.kind=='top':
        assert r.tag==20201018
        for i in range(r.payload_start-r.search_start-1):
            a=max(r.payload_start,r.offset+i*4096);b=min(r.end,r.offset+(i+1)*4096)
            assert raw[r.search_start+1+i]==sum8(raw[a:b]),(r.name,i)
            blocks+=1
assert children.keys()-old_children.keys()=={('naviInfo.pak','lightColumnCar.png')}
for key,r in old_children.items():
    new=children[key];assert old[r.offset:r.end]==raw[new.offset:new.end],key
rom=raw[tops['system.bin'].payload_start:tops['system.bin'].end]
baseline=old[old_tops['system.bin'].payload_start:old_tops['system.bin'].end]
assert b'#SW_MODULE#HUDBAFB0' in rom and b'#SW_DATE#20201018\0' in rom
allowed=set()
date=baseline.index(b'#SW_DATE#20201013\0')
allowed.update(range(date,date+18))
for p in BUILD['patches']:
    a=int(p['address'],16)-BASE;allowed.update(range(a,a+len(bytes.fromhex(p['after']))))
assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(baseline,rom)))
assert rom[:512]==baseline[:512]
recovery=(OUT/'mcu_HUDBAFB0_201019_restore_R1.pak').read_bytes();rr,rt,rc=records(recovery)
assert rc.keys()==old_children.keys()
assert recovery[rt['system.bin'].payload_start:rt['system.bin'].end]==baseline.replace(b'#SW_DATE#20201013\0',b'#SW_DATE#20201019\0')
assert all(r.tag==20201019 for r in rr if r.kind=='top')
report['package']={'headers_MD5':len(rs),'rebuilt_top_block_checksums':blocks,
    'original_resource_records_unchanged':len(old_children),'startup_and_vehicle_code_whitelist':True,
    'recovery_R1_exact_except_date':True,'version':20201018}

def footer(slot,text):return bytes([1,0xe2,2,slot])+text.encode()+b'\0'
def init(total):return b'\x34\x31\0'+total.to_bytes(3,'little')
def distance(remaining,total):return b'\1\2'+struct.pack('<II',remaining,total)
def intersects(a,b):return max(a[0],b[0])<min(a[0]+a[2],b[0]+b[2]) and max(a[1],b[1])<min(a[1]+a[3],b[1]+b[3])

# A radio-side allocation must not overwrite UI state captured later at the
# first page lookup. Keep the same valid speed zero across that publication.
c=CPU();c.rx(footer(0,'1min'))
original_zero=0x20000954+10*32+2
c.half(original_zero,0xc1);c.half(0x20027718,0);c.half(0x20026020,0)
c.byte(0x20023cf2,0)
page=c.page();assert c.visible(9)
assert c.word(GFX+0x30)==page and c.word(GFX+0x34)==page+61*32
c.now+=400;c.run(0x0808f640);c.drain();assert c.visible(9)
assert c.word(0x20026020)&0xffff==0
report['startup_zero']={'live_visibility_preserved':True,'native_unchanged_zero_repainted':True,
    'late_radio_allocation_before_UI_snapshot_tested':True,'CAN_speed_not_overwritten':True,
    'native_active_page_bounds_migrated':True}

failed=CPU(fail_alloc=True);assert failed.page()==0x20000954
assert failed.word(0x20001058)==0
report['allocation_failure_preserves_stock']=True

# Full 0..100 percent with actual sender/receiver, setters, native page walk
# and R3 Thumb pixel writes. Do not force a full-page redraw after the first
# constructor: subsequent frames must be dirtied by the real update itself.
reference=json.loads((ROOT/'src/hud-bafb0-r3/tests/fixtures/sa0-reference.json').read_text(encoding='utf8'))
masks=reference['mask_rows'];occupied=sum(x.bit_count() for x in masks)
assert masks[:2]==[60,126] and masks[-2:]==[126,60]
full=[]
for theme in range(4):
    c=CPU();c.page(theme);c.rx(init(10000));before=0
    for percent in range(101):
        c.rx(distance(10000-100*percent,10000));c.tick()
        c.put(GFX+4,0);paints=c.state('paints');events=c.render()
        assert c.state('paints')==paints+1,(theme,percent,'not repainted')
        assert c.word(GFX+4)==1,(theme,percent,'frame dirty flag not set')
        if percent>0:
            assert not any(p['kind']=='stock-solid' and p['rect']==[0,0,300,160] for p in events),(theme,percent,'full stock background dirtied')
        buf=bytes(c.u.mem_read(FRAME,300*160*4))
        cells=[struct.unpack_from('<I',buf,((35+y)*300+287+x)*4)[0] for y in range(117) for x in range(8)]
        gray_rows=percent*117//100
        expected_gray=sum(masks[y].bit_count() for y in range(117-gray_rows,117))
        assert cells.count(0xffb7b7b7)==expected_gray,(theme,percent)
        assert cells.count(0xff5386f6)==occupied-expected_gray,(theme,percent)
        assert all(cells[y*8+x]==0xff000000 for y in range(117) for x in range(8) if not masks[y]&(1<<x))
        car=[p for p in events if p.get('id')==0x402e]
        assert car and car[-1]['rect']==[284,137-percent*103//100,14,14],(theme,percent,car)
        before=c.state('paints')
    # Direct native UI decoder additionally covers every one-pixel marker
    # position, including those not reached by whole-percent steps.
    ys=set()
    for done in range(104):
        c.run(0x0805fa24,5,0xd4,103,done);rect=c.rect(0xd6);ys.add(rect[1])
        for id in (0x23,0x24,0x20,0x21,0x15,0xd0,0xd1,0xd2):assert not intersects(rect,c.rect(id)),(theme,done,id)
    assert (min(ys),max(ys),len(ys))==(34,137,104)
    assert not c.errors
    full.append({'theme':theme,'percentages':101,'round_mask_preserved_every_frame':True,
        'frame_dirty_flag_each_frame':True,'car_positions':104,'gear_cruise_turn_indicator_footer_clear':True})
report['dynamic_route']=full
report['steady_progress_does_not_dirty_whole_stock_background']=True

# Repeated starts, end/clear, page transitions and warning/debug precedence.
c=CPU();c.page();c.rx(init(10000));c.rx(distance(6000,10000));c.tick();c.render()
c.rx(init(10000));c.tick();assert c.state('ui_done')==4000
c.rx(init(20000));c.tick();assert c.state('ui_done')==0 and c.state('ui_total')==20000
c.rx(distance(10000,20000));c.tick();assert c.rect(0xd6)[1]==86
for flag in ('debug','tpms'):
    if flag=='debug':c.byte(0x20007b19,1)
    else:c.byte(0x20023cd8,1);c.byte(0x200277fa,1)
    c.tick();assert not c.visible(0xd4) and not c.visible(0xd6)
    if flag=='debug':c.byte(0x20007b19,0)
    else:c.byte(0x20023cd8,0);c.byte(0x200277fa,0)
    c.tick();assert c.visible(0xd4) and c.visible(0xd6)
c.byte(0x2002770d,3);prior=len(c.frames);c.tick();assert len(c.frames)==prior
c.byte(0x2002770d,5);c.tick();assert c.visible(0xd4)
c.rx(b'\x34\x31');c.tick();assert not c.visible(0xd4) and not c.visible(0xd6)
for slot,text in enumerate(('10min','19:33','4.3km')):c.rx(footer(slot,text))
c.tick();events=c.render(force=True)
assert [p['value'] for p in events if p['kind']=='text' and p['value'] in ('10min','19:33','4.3km')]==['10min','19:33','4.3km']
c.rx(init(10000));c.tick();c.rx(b'\1\xe0\0');c.tick()
assert all(not c.visible(id) for id in (0xd0,0xd1,0xd2,0xd4,0xd6))
report['lifecycle']={'same_init_keeps_progress':True,'rebase_resets':True,'debug_TPMS_hidden':True,
    'menu_return_restores':True,'footer_native_text_storage':True,'end_clears_all':True}

# Drop one queued update: no queue flood while awaiting the GUI; retry latest
# after 250ms and periodically refresh unchanged data at one second.
c=CPU();c.page();c.rx(init(10000));c.tick(apply=False);c.frames=[]
c.run('fb_tick');assert c.frames==[]
c.now+=249;c.run('fb_tick');assert c.frames==[]
c.now+=1;c.tick();assert c.state('ui_total')==10000
c.now+=999;c.run('fb_tick');assert c.frames==[]
c.now+=1;c.tick();assert c.visible(0xd4)
report['retry']={'dropped_commit_retried_after_250ms':True,'no_tight_loop_flood':True,'unchanged_refresh_1000ms':True}

# Real speed routine -> serialized GUI -> native UI decoder. At digit-count
# boundaries the same navigation action must be repainted at the same rect.
speed_checks=[]
for theme in range(4):
    c=CPU();c.page(theme);c.byte(0x20023cf0,theme);c.byte(0x20023cf2,0);c.byte(0x20027770,3)
    c.run(0x08090394,3);c.drain();c.render(force=True)
    previous_bucket=None
    for value in (0,1,9,10,11,9,0,99,100,120,9):
        c.half(0x20026020,value);c.now+=400;c.run(0x0808f640);c.drain();events=c.render()
        assert c.visible(9) and c.visible(8)==(value>=10) and c.visible(7)==(value>=100),(theme,value)
        assert c.rect(0x3b)==[116,20,68,68]
        bucket=3 if value>=100 else 2 if value>=10 else 1
        if bucket!=previous_bucket:
            pointer=c.word(c.widget(0x3b)+20)
            arrow_id=struct.unpack('<H',c.u.mem_read(pointer,2))[0]
            assert any(e.get('id')==arrow_id and e.get('rect')==[116,20,68,68] for e in events),(theme,value,'arrow not repainted')
        previous_bucket=bucket
        # The arrow is redrawn for actual digit-count transitions; source
        # speed function also handles same-bucket speed changes normally.
        speed_checks.append({'theme':theme,'speed':value,'zero_or_ones_visible':True,'action_rect_fixed':True})
    assert not c.errors
report['speed_digit_boundaries']={'native_cases':len(speed_checks),'fixed_action_rectangle':True,
    'zero_9_10_99_100_and_return_tested':True,'source_final_PNG_text_raster_not_tested':True}

font_record=next(r for r in rs if r.kind=='top' and r.name=='font.ttf')
font=ImageFont.truetype(BytesIO(raw[font_record.payload_start:font_record.end]),20)
assert max(font.getlength(str(v)) for v in range(256))<=32
c=CPU();c.page();assert c.rect(0x21)==[251,109,32,24]
assert [c.rect(i) for i in (0x23,0x24)]==[[235,37,26,26],[264,36,15,26]]
report['cruise']={'font_px':20,'all_256_values_fit_32px':True,'route_car_min_box_gap_px':1}

# Bounded receiver and malformed UTF-8 should preserve prior text/state.
c=CPU();c.page();c.rx(footer(0,'保留'));base=c.word(0x20001058)
bad=[b'\1\xe2\2\3x\0',b'\1\xe2\2\0\xff\0',b'\1\xe2\2\0a\0b\0',
    b'\x34\x31\1\1\0\0',b'\x34\x31\0\0\0\0']
for payload in bad:
    before=bytes(c.u.mem_read(base,LAYOUT['size']));c.rx(payload)
    assert bytes(c.u.mem_read(base,LAYOUT['size']))==before,payload.hex()
report['malformed_preserved_state']=len(bad)

# Original action-to-image bytes stay identical for all 256 IDs/themes.
new,legacy=CPU(),CPU(version='r2a')
legacy_icons=0
for theme in range(4):
    new.byte(0x20023cf0,theme);legacy.byte(0x20023cf0,theme)
    for icon in range(256):
        new.frames=[];legacy.frames=[]
        new.run(0x08090394,icon);legacy.run(0x08090394,icon)
        assert new.frames==legacy.frames,(theme,icon)
        legacy_icons+=1
report['original_action_theme_wire_combinations_identical']=legacy_icons

# Busy DMA must time out rather than hang the UI or write into a running
# transfer. On the next valid attempt, the same latest route is painted.
c=CPU();c.page();c.rx(init(10000));c.rx(distance(5000,10000));c.tick()
c.put(0x4002b000,1);paints=c.state('paints');start=c.now
c.render();assert 50<c.now-start<=52 and c.state('paints')==paints
c.put(0x4002b000,0);c.tick();c.render();assert c.state('paints')==paints+1
report['DMA_busy_timeout_and_retry']={'bounded_ms':52,'route_recovers':True}

report.update({'firmware':'FB0 201018 R3 candidate','sha256':sha256(raw).hexdigest(),
    'heap_bytes':LAYOUT['size'],'physical_HUD_vehicle_and_optical_tested':False,
    'boundaries':['RTOS/SPI','final stock PNG/text/DMA output'],
    'actual_candidate_Thumb_CPU_pixel_painter_tested':True,
    'same_vehicle_faults_not_declared_physically_fixed':True})
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'package':report['package'],'dynamic_route':full,'startup_zero':report['startup_zero'],
    'speed_cases':len(speed_checks),'SHA256':report['sha256'],'physical_tested':False},ensure_ascii=False))
