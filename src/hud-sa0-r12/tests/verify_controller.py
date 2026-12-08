"""Run the retained 42 R11 controller cases against the actual public R12 PAK.
CAN/clock/heap/GUI are simulated; the firmware instructions execute unchanged.
"""
from pathlib import Path
import json,struct,sys
import controller_fixture as fixture
from controller_fixture import CPU,CFG,PTR
scope=vars(fixture)
HERE,ROOT=fixture.HERE,fixture.ROOT
PAYLOAD=bytes.fromhex('a011223344556677')
cases=[]

def record(name,**info):
    cases.append({'name':name,**info})

def seed(enabled=2,first=3,fail=False):
    c=CPU(boot=False,fail=fail);c.byte(CFG+0x41,enabled)
    c.now=1000;c.key(first);c.rpm(0);c.rx(0x9e,PAYLOAD);c.now=1100
    return c

def drive(c,end,rpm=800,speed=0,key=2,payload=PAYLOAD,keys=True,rpms=True,
          switches=True,mutator=None,echo=False,step=5):
    for t in range(c.now,end+1,step):
        c.now=t
        if keys and t%100==0:c.key(key)
        if rpms and t%20==0:c.rpm(rpm,speed)
        if switches and t%50==0:c.rx(0x9e,payload)
        if mutator:mutator(c,t)
        before=len(c.frames);c.tick()
        if echo:
            for f in c.frames[before:]:c.rx(0x9e,bytes.fromhex(f['data']))

def counts(c):
    pressed=sum(bool(bytes.fromhex(f['data'])[0]&4) for f in c.frames)
    return pressed,len(c.frames)-pressed

def completed(c,n=440):
    assert counts(c)==(n,3),(counts(c),c.state().phase,c.state().reason)
    assert c.state().phase==4 and c.state().reason==1
    assert all(b['tick']-a['tick']>=5 for a,b in zip(c.frames,c.frames[1:]))
    assert all(bytes.fromhex(f['data'])[1:]==PAYLOAD[1:] for f in c.frames)

# Actual firmware loader and existing setting serializer, not C-level mocks.
c=CPU();record('actual_boot_scatter_load',expanded_bytes=len(scope['RAM']))
for original,expected in ((0,0),(1,0),(2,2),(255,0)):
    c=CPU(boot=False);c.byte(CFG+0x41,original);c.run('r11_loaded')
    assert c.u.mem_read(CFG+0x41,1)==bytes([expected]) and not c.frames
record('default_off_and_saved_opt_in_migration',values=[0,1,2,255])
c=CPU(boot=False);c.run('r11_toggle');n=c.run(0x080702fe,scope['INPUT'],4096)
saved=bytes(c.u.mem_read(scope['INPUT'],n));d=CPU(boot=False)
d.u.mem_write(scope['INPUT'],saved);d.run(0x080702cc,scope['INPUT'],n);d.run('r11_loaded')
assert d.u.mem_read(CFG+0x41,1)==b'\x02' and not d.frames
d.run('r11_toggle');assert d.u.mem_read(CFG+0x41,1)==b'\0'
record('native_configuration_save_restore',serialized_bytes=n)

c=seed();drive(c,4500);completed(c)
assert c.state().window==1 and c.state().start_tick==1100
record('normal_start_one_2p2s_press_and_three_releases',press_frames=440,release_frames=3,
       first_tick=c.frames[0]['tick'],last_press_tick=c.frames[439]['tick'])
before=len(c.frames);c.now=4505;drive(c,6000,rpm=0);c.now=6005;drive(c,9000)
assert len(c.frames)==before
record('red_light_stop_restart_does_not_repeat')

# The new window starts at RPM, even after a long ON-only wait.
c=seed(first=0);c.now=1500;c.key(0);c.now=1600;c.key(2)
drive(c,25000,rpm=0)
assert not c.frames and c.state().phase==5 and c.state().window==0
c.now=25020;drive(c,29000);completed(c)
assert c.state().start_tick==25020
record('ON_wait_23s_then_engine_start_still_works',window_start=25020)

for value in (0,499,500):
    c=seed();drive(c,17000,rpm=value)
    assert not c.frames and c.state().window==0
record('rpm_at_or_below_500_does_not_start',values=[0,499,500])
c=seed();drive(c,4500,rpm=501);completed(c)
record('rpm_501_is_sufficient')
c=seed()
def invalid(c,t):c.rx(0x202,b'\xff\xff'+bytes(6))
drive(c,17000,mutator=invalid)
assert not c.frames
record('explicit_invalid_rpm_FFFF_rejected')
c=seed()
def no_ceiling(c,t):c.rx(0x202,bytes.fromhex('fffe000000000000'))
drive(c,4500,mutator=no_ceiling);completed(c)
assert c.state().rpm==16383
record('no_extra_rpm_ceiling_as_requested',synthetic_raw='FFFE',decoded_rpm=16383)

# All speed representations, including its former sentinel, are irrelevant.
for raw in (200,12000,0x8000,0xffff):
    c=seed();drive(c,4500,speed=raw);completed(c)
record('speed_bytes_never_gate_or_invalidate_rpm',raw_values=[200,12000,0x8000,0xffff])
c=seed()
def moving(c,t):
    if t>=2500:c.rpm(800,12000)
drive(c,4500,mutator=moving);completed(c)
record('acceleration_during_press_does_not_cancel')

pressed_payload=bytes([PAYLOAD[0]|4])+PAYLOAD[1:]
c=seed();c.rx(0x9e,pressed_payload);drive(c,4500,payload=pressed_payload);completed(c)
record('button_already_down_does_not_skip_and_release_clears_bit')
c=seed()
def manual(c,t):
    if t>=2500:c.rx(0x9e,pressed_payload)
drive(c,4500,mutator=manual);completed(c)
record('button_down_during_press_and_release_does_not_cancel')
c=seed();drive(c,4500,echo=True);completed(c)
record('synthetic_transmit_loopback_does_not_cancel_or_block_release')

c=seed();drive(c,4000,switches=False)
assert not c.frames and c.state().start_tick==1100
c.now=4005;drive(c,8000);completed(c)
assert c.frames[0]['tick']>=5050
record('switch_stream_recovery_within_window_waits_for_stability')
c=seed();drive(c,17000,switches=False)
assert not c.frames and c.state().phase==4 and c.state().reason==4
c.now=17005;drive(c,22000);assert not c.frames
record('15s_window_timeout_does_not_retry_on_late_data')
c=seed();drive(c,14495,switches=False);c.now=14500;drive(c,18500);completed(c)
assert c.frames[0]['tick']==15500 and c.frames[-1]['tick']>16100
record('press_started_before_deadline_can_finish_after_deadline')

c=seed()
def unstable(c,t):
    if 1500<=t<=2500:c.rpm(500)
drive(c,6500,mutator=unstable);completed(c)
assert c.frames[0]['tick']>=3505 and c.state().start_tick==1100
record('unstable_rpm_resets_stability_but_not_window')

for which in ('switch','key','rpm'):
    c=seed();drive(c,2495);c.now=2500
    drive(c,7000,switches=which!='switch',keys=which!='key',rpms=which!='rpm')
    total=len(c.frames);c.now=7005;drive(c,10000)
    assert c.state().phase==4 and len(c.frames)==total and counts(c)[0]<440
    if which=='rpm':assert counts(c)[1]==3
    record('stale_'+which+'_cancels_without_resume',frames=total,releases=counts(c)[1])

for which in ('disable','rpm_zero','rpm_500'):
    c=seed()
    def cancel(c,t):
        if which=='disable' and t==2500:c.run('r11_toggle')
        if which=='rpm_zero' and t>=2500:c.rpm(0)
        if which=='rpm_500' and t>=2500:c.rpm(500)
    drive(c,7000,mutator=cancel)
    assert c.state().phase==4 and counts(c)[1]==3 and counts(c)[0]<440
    assert not any(f['tick']>=2500 and bytes.fromhex(f['data'])[0]&4 for f in c.frames)
    record(which+'_during_press_sends_three_releases',frames=len(c.frames))

# OFF takes effect immediately; debounce changes only the new-cycle permission.
c=seed()
def off(c,t):
    if t>=2500:c.key(0)
drive(c,3500,mutator=off)
assert not any(f['tick']>=2500 for f in c.frames)
record('power_off_stops_immediately_without_sending_while_OFF')

c=seed();drive(c,4500);before=len(c.frames)
c.now=5000;c.key(1);c.now=5025;c.key(2);c.now=5050;c.key(3)
c.now=5100;drive(c,10000)
assert len(c.frames)==before and c.state().cycle==1
record('single_ACC_glitch_cannot_rearm_even_with_following_START')

c=seed();drive(c,4500);before=len(c.frames)
for t in range(5000,5501,100):c.now=t;c.key(0)
assert c.state().cycle==0 and c.state().off_pending==2
c.now=5600;c.key(2);c.rpm(0);c.now=5700;drive(c,9500)
assert counts(c)==(880,6) and len(c.frames)>before
record('confirmed_500ms_OFF_allows_next_cycle',total_press_frames=880)

c=seed();drive(c,4500);before=len(c.frames)
for t in range(5000,7000,200):
    c.now=t;c.key(1);c.now=t+100;c.key(2)
c.now=7100;drive(c,11000);assert len(c.frames)==before
record('separate_short_OFF_pulses_do_not_accumulate')
c=seed();drive(c,4500);before=len(c.frames)
c.now=5000;c.key(0);c.now=7000;c.key(0);c.now=7100;c.key(2)
c.now=7200;drive(c,11000);assert len(c.frames)==before
record('missing_OFF_stream_breaks_confirmation')

c=seed(first=2);drive(c,18000);assert not c.frames
record('late_HUD_boot_seeing_only_ON_does_not_invent_start')
c=seed(enabled=0);drive(c,4500);c.run('r11_toggle');c.now=4505;drive(c,11000)
assert not c.frames
record('mid_cycle_enable_deferred_to_next_start')
c=seed();drive(c,4500);before=len(c.frames);c.run('r11_toggle')
c.now=4505;drive(c,7000);assert len(c.frames)==before
record('disable_after_completion_does_not_toggle_vehicle_back')
c=seed(fail=True);drive(c,7000);assert not c.frames and not c.word(PTR)
record('allocation_failure_sends_nothing')

c=CPU(boot=False);c.byte(CFG+0x41,2)
for ide,rtr,dlc in ((4,0,8),(0,2,8),(0,0,7)):
    c.rx(0x50,bytes([3])+bytes(7),ide,rtr,dlc)
c.rx(0x50,b'\xff'*8);assert not c.word(PTR) and not c.frames
record('extended_remote_short_and_all_FF_frames_rejected')

c=CPU(boot=False);c.byte(CFG+0x41,2)
c.key(2,full=True);c.rpm(0);c.rx(0x9e,PAYLOAD,full=True)
c.now=1100;c.key(3,full=True);drive(c,4700)
assert bytes(c.u.mem_read(0x2000998d,8))==PAYLOAD and c.frames and len(c.exports)==3
record('native_receive_hook_preserves_raw_cache',native_export_calls=3)

c=seed();c.now=0xfffff000;c.key(0)
for t in range(c.now,c.now+601,100):c.now=t;c.key(0)
c.now+=100;c.key(3);drive(c,0x100000000+1000)
assert counts(c)==(440,3) and c.state().phase==4
record('32bit_clock_wrap_preserves_window_and_long_press')
c=seed();drive(c,2495)
state=c.word(PTR);c.u.mem_write(state+32,struct.pack('<H',450));c.now=2500
drive(c,4000)
assert counts(c)[0]<440 and counts(c)[1]==3
record('press_submission_count_cap_still_enforced')
c=seed();drive(c,5000,step=25);completed(c,n=88)
record('slower_scheduler_does_not_catch_up_or_overrun',press_frames=88)

# Native R10a blank line and selection markers remain unchanged.
for enabled in (0,2):
    for phase in range(6):
        c=seed(enabled=enabled);c.u.mem_write(c.word(PTR)+36,bytes([phase]))
        c.calls=[];c.run(0x080a8b44)
        assert next(x[2] for x in c.calls if x[:2]==('text',0x1a)).strip()==''
        expected=[('visible',0x1e,0x74,int(enabled==2)),('visible',0x1e,0x75,int(enabled==0)),
                  ('visible',0x1e,0x76,0)]
        assert [x for x in c.calls if x[0]=='visible']==expected
record('blank_menu_third_line_never_selected',state_combinations=12)

# Retained native menu-list branches, theme clone and cruise geometry.
from itertools import product
c=CPU(boot=False);reference=CPU(boot=False)
reference.u.mem_write(scope['build'].BASE,(ROOT/'dist/sa0-r12/r11/system_r7.bin').read_bytes())
for model,status,tpms,word,optional in product((0,0x10,0x11,255),(0,1),(0,1),(0,1),(0,1)):
    for machine in (c,reference):
        machine.byte(0x2002c3d0,model);machine.word(0x2002c3d4,status)
        machine.byte(0x2002cae0,tpms);machine.word(0x2002cae8,word);machine.word(0x2000a074,optional)
    reference.run(0x080a17cc);old_count=reference.word(0x2002ca88)
    old_entries=bytes(reference.u.mem_read(0x2002ca5c,old_count))
    c.run(0x080a17cc);count=c.word(0x2002ca88)
    assert bytes(c.u.mem_read(0x2002ca5c,count))==old_entries+bytes([13]) and count<44
    assert c.u.mem_read(0x2002ca5c+count,1)==bytes([40])
record('native_menu_builder',branch_combinations=64)
c=CPU(boot=False)
for source,n in ((0x2000187c,72),(0x2000219c,73),(0x20002adc,73),(0x2000187c,72)):
    page=c.run('r12_page',source);assert page!=source
    widgets=[struct.unpack('<HHIhhhhIIII',c.u.mem_read(page+i*32,32)) for i in range(n+4)]
    value=next(w for w in widgets if w[2]==0x46)
    if source==0x20002adc:assert value[3:7]==(149,93,42,24) and value[9]==0x20001388
    else:
        assert value[3:7]==(251,109,32,24)
        assert [struct.unpack('<H',c.u.mem_read(value[9]+24+8*i,2))[0] for i in range(3)]==[32]*3
    assert bytes(c.u.mem_read(value[9]+16,3))==(b'\x18'*3 if source==0x20002adc else b'\x14'*3)
    assert [w[2] for w in widgets[-4:]]==[0xd0,0xd1,0xd2,0xd3]
assert sorted(c.allocations)==[112,2824]
record('three_theme_cruise_and_footer_clone',heap_bytes=sum(c.allocations))

result={'version':20231010,'sha256':scope['sha256'](scope['blob']).hexdigest(),
        'case_count':len(cases),'cases':cases,'packaged_thumb_executed':True,
        'CAN_clock_heap_GUI_boundaries_simulated':True,'physical_vehicle_tested':False,
        'off_feedback_not_claimed':True}
(HERE/'reports/execution.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'case_count':len(cases),'all_passed':True,'physical_vehicle_tested':False},ensure_ascii=False))
