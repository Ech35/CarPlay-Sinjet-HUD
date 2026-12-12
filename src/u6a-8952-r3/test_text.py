"""R23 顶部文字经真实 TLV、导航队列和 ATT 分片的确定性测试，不接真实蓝牙。"""
from pathlib import Path
import ast,ctypes as C,json,struct,datetime

WORK=Path(__file__).resolve().parents[1];source=Path(__file__).resolve().parent/'test_core.py';nodes=[]
for node in ast.parse(source.read_text(encoding='utf-8')).body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='cases' for t in node.targets):break
    nodes.append(node)
s={'__file__':str(source)};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),'exec'),s)
Rig,tlv,message,route,maneuver,text_lines=[s[k] for k in ('Rig','tlv','message','route','maneuver','text_lines')]
api=s['api'];P=s['P'];U=s['U'];T=s['T']
mode=api('u5_core_set_text_mode',[P,U],C.c_int)
zone=api('u5_core_set_text_zone',[P,C.c_int,C.c_int],None)
clear=api('u5_core_clear_display',[P],None)
busy=api('hc_write_busy',[P,U,T]);tick=api('hc_tick',[P,T]);phase=api('hc_phase',[P],C.c_int)
class Text(C.Structure):
    _fields_=[(n,U) for n in ('mode','effective','available','fallback','reason','sent')]+[('offset',C.c_int32),('phone',U),('line',C.c_char*121)]
get=api('u5_core_text_status',[P,C.POINTER(Text)],None)
def status(r):x=Text();get(r.c,C.byref(x));return x
def line(r):return status(r).line.decode('utf-8')
ETA=int(datetime.datetime(2026,12,4,7,42,tzinfo=datetime.timezone.utc).timestamp())
def metrics(r,distance=None,duration=None,eta=None,state=None,component=0x7f01):
    p=tlv(0,struct.pack('>H',component))
    if distance is not None:p+=tlv(7,struct.pack('>I',distance))
    if duration is not None:p+=tlv(6,struct.pack('>Q',duration))
    if eta is not None:p+=tlv(5,struct.pack('>Q',eta))
    if state is not None:p+=tlv(1,bytes([state]))
    r.put(message(0x5201,p))
def rig(description='左转进入人民大道',road='人民大道'):
    r=Rig(first=1,indices=(0,),state=1,description=description,road=road)
    r.put(route(None,None,None,current_road='中山路'));metrics(r,12345,5100,ETA);r.drain();return r
def collect(r,initial=b''):
    buf=C.create_string_buffer(20);pending=bytearray(initial);out=[]
    for _ in range(300):
        while len(pending)>=3 and len(pending)>=pending[2]+4:
            size=pending[2]+4;frame=bytes(pending[:size]);del pending[:size]
            assert frame[:2]==b'\xff\x55' and frame[-1]==sum(frame[2:-1])&255;out.append(frame)
        n=s['chunk'](r.c,r.now,buf,20)
        if not n:break
        pending+=buf.raw[:n];s['written'](r.c,s['generation'](r.c),1,r.now);r.now+=16
    assert not pending
    return out
def first_text(r,accept):
    buf=C.create_string_buffer(20)
    for _ in range(80):
        n=s['chunk'](r.c,r.now,buf,20);assert n
        raw=buf.raw[:n]
        is_text=raw[:2]==b'\xff\x55' and raw[3:5]==b'\1\5'
        if is_text:
            (s['written'] if accept else busy)(r.c,s['generation'](r.c),1,r.now) if accept else busy(r.c,s['generation'](r.c),r.now)
            r.now+=16;return raw
        s['written'](r.c,s['generation'](r.c),1,r.now);r.now+=16
    raise AssertionError('no text frame')
cases=[];formats=[]
r=rig()
try:
    expected=['左转进入人民大道','左转进入人民大道','当前：中山路','前方：人民大道','剩余12.3公里','1小时25分 · 15:42到达']
    for i,value in enumerate(expected):
        assert mode(r.c,i)>=0;r.drain();assert line(r)==value,(i,line(r))
        assert status(r).mode==i and not status(r).fallback
    assert mode(r.c,6)==-1 and status(r).mode==5
    cases.append('six_modes_and_reject_unknown_mode')
    before=status(r).sent
    for _ in range(4):s['refresh'](r.c);assert not text_lines(r.drain())
    assert status(r).sent==before;cases.append('unchanged_top_line_not_replayed_by_one_second_navigation_refresh')
    metrics(r,eta=ETA+60);fs=r.drain();assert text_lines(fs)==['1小时25分 · 15:43到达']
    assert not s['turns'](fs);cases.append('eta_only_delta_updates_text_without_resending_turn')
    metrics(r,duration=1500);assert text_lines(r.drain())==['25分钟 · 15:43到达']
    metrics(r,eta=0);r.drain();assert line(r)==expected[0] and status(r).fallback and status(r).reason==6
    metrics(r,eta=ETA);r.drain();assert line(r)=='25分钟 · 15:42到达' and not status(r).fallback
    cases.append('separate_eta_duration_deltas_and_missing_value_fallback_then_restore')
    for seconds,expected_duration in [(0,'不足1分钟'),(59,'不足1分钟'),(60,'1分钟'),(61,'1分钟'),
            (90,'1分钟'),(269,'4分钟'),(270,'4分钟'),(299,'4分钟'),(300,'5分钟'),
            (3599,'59分钟'),(3600,'1小时'),(3659,'1小时'),(3660,'1小时1分'),
            (5099,'1小时24分'),(5100,'1小时25分'),(25*3600+600,'25小时10分'),
            (14*86400-1,'335小时59分'),(14*86400,'336小时')]:
        metrics(r,duration=seconds,eta=ETA);r.drain();value=f'{expected_duration} · 15:42到达';assert line(r)==value
        formats.append(value)
    cases.append('duration_uses_completed_minutes_and_long_trip_keeps_hours_without_day_labels')
    for offset,arrival in [(0,'15:42'),(29,'15:42'),(30,'15:42'),(59,'15:42'),(60,'15:43')]:
        metrics(r,duration=270,eta=ETA+offset);r.drain()
        assert line(r)==f'4分钟 · {arrival}到达'
    cases.append('arrival_drops_seconds_and_keeps_the_raw_eta_minute')
    metrics(r,duration=14*86400+1);r.drain();assert status(r).fallback and status(r).reason==5
    metrics(r,duration=5100,eta=0xffffffffffffffff);r.drain();assert status(r).reason==6
    metrics(r,duration=5100,eta=ETA);r.drain()
    zone(r.c,-300,1);r.drain();assert line(r)=='1小时25分 · 02:42到达' and status(r).phone
    zone(r.c,330,1);r.drain();assert line(r)=='1小时25分 · 13:12到达'
    zone(r.c,480,0);r.drain();metrics(r,eta=ETA+10*3600);r.drain()
    assert line(r)=='1小时25分 · 01:42到达' and '明日' not in line(r)
    cases.append('phone_timezone_default_china_and_midnight_without_date_annotation')
    mode(r.c,4);r.drain()
    for d,value in [(0,'剩余0米'),(1,'剩余1米'),(850,'剩余850米'),(999,'剩余999米'),(1000,'剩余1.0公里'),(1050,'剩余1.1公里'),(12345,'剩余12.3公里'),(1234567,'剩余1234.6公里')]:
        metrics(r,distance=d);r.drain();assert line(r)==value;formats.append(value)
    metrics(r,distance=0xffffffff);r.drain();assert status(r).fallback and status(r).reason==4
    metrics(r,distance=1500);r.drain();assert line(r)=='剩余1.5公里'
    cases.append('whole_route_distance_meter_kilometer_units_and_invalid_sentinel')
    metrics(r,duration=5100,eta=ETA);mode(r.c,5);r.drain();before=line(r)
    r.now+=60000;s['refresh'](r.c);r.drain();assert line(r)==before
    metrics(r,duration=60,eta=ETA,component=0x1234);r.drain();assert line(r)==before
    bad=message(0x5201,tlv(6,b'\0'*7));r.put(bad);r.drain();assert line(r)==before
    cases.append('no_invented_second_countdown_and_unrelated_or_invalid_fields_do_not_replace_valid_cache')
    metrics(r,duration=700,eta=ETA+300,state=5);r.drain();assert not status(r).available
    metrics(r,duration=500,eta=ETA+400);r.drain();assert not status(r).available
    metrics(r,state=1);r.drain();assert status(r).fallback and line(r)==expected[0]
    metrics(r,duration=600,eta=ETA);r.drain();assert line(r)=='10分钟 · 15:42到达'
    cases.append('reroute_discards_old_trip_estimates_and_waits_for_new_normal_route_values')
    s['end'](r.c);r.drain();assert not status(r).available and status(r).mode==5
    r.put(maneuver(0,1,description='重新起步'));r.put(route((0,),50,1));r.drain()
    assert line(r)=='重新起步' and status(r).fallback
    cases.append('end_and_new_session_keep_selected_mode_without_leaking_trip_values')
finally:r.close()
r=rig(description=None,road='人民大道')
try:
    mode(r.c,1);r.drain();assert line(r)=='前方：人民大道' and status(r).fallback
    r.put(maneuver(0,None,description='行驶到东门'));r.drain();assert line(r)=='行驶到东门' and not status(r).fallback
    mode(r.c,2);r.drain();r.put(route(None,None,None,current_road=' '));r.drain()
    assert line(r)=='行驶到东门' and status(r).fallback
    mode(r.c,3);r.drain();r.put(maneuver(0,None,road=''));r.drain()
    assert line(r)=='行驶到东门' and status(r).reason==3
    cases.append('per_mode_missing_text_and_automatic_smart_fallback')
finally:r.close()
r=rig(description='左转')
try:
    for selected in (4,2,3,5):mode(r.c,selected)
    assert text_lines(r.drain())==['1小时25分 · 15:42到达']
    cases.append('rapid_mode_changes_replace_unsent_text_with_latest_choice')
    mode(r.c,1);r.drain();r.put(maneuver(0,None,description='左'*20))
    first=first_text(r,True);assert len(first)==20
    r.put(maneuver(0,None,description='左转'))
    fs=collect(r,first);assert text_lines(fs)==['左'*20,'左转'],text_lines(fs)
    cases.append('accepted_partial_text_finishes_then_latest_restores_even_if_equal_to_previous_wire')
    r.put(maneuver(0,None,description='右转进入道路'))
    first_text(r,False);r.put(maneuver(0,None,description='左转'))
    assert not text_lines(r.drain())
    assert not tick(r.c,r.now+3000) and phase(r.c)==5
    cases.append('busy_unaccepted_stale_text_removed_when_latest_matches_committed_text')
    clear(r.c);r.drain();mode(r.c,5);zone(r.c,-300,1)
    assert not r.drain();cases.append('preference_or_timezone_change_cannot_reactivate_a_cleared_navigation_display')
finally:r.close()
report={'cases':cases,'count':len(cases),'format_samples':formats,'physical_radio_used':False,
        'notes':['Incremental TLVs preserve unmentioned fields.','Only committed identical text is deduplicated.','No date labels or second countdown.']}
(Path(__file__).resolve().parent/'text-tests.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('R23:',len(cases),'top-text behavior cases passed')
