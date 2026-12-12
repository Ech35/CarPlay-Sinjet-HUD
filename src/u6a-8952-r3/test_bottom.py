"""R23 footer behavior through real navigation TLVs and encoded BLE frames."""
from pathlib import Path
import ast,ctypes as C,json,struct,datetime
WORK=Path(__file__).resolve().parents[1];source=Path(__file__).resolve().parent/'test_core.py';nodes=[]
for node in ast.parse(source.read_text(encoding='utf8')).body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='cases' for t in node.targets):break
    nodes.append(node)
s={'__file__':str(source)};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),'exec'),s)
Rig,tlv,message,route=[s[x] for x in ('Rig','tlv','message','route')]
api=s['api'];P=s['P'];U=s['U'];T=s['T']
enable=api('u5_core_set_bottom',[P,C.c_int],C.c_int)
zone=api('u5_core_set_text_zone',[P,C.c_int,C.c_int],None)
busy=api('hc_write_busy',[P,U,T])
class Status(C.Structure):
    _fields_=[('enabled',U),('present',U),('sent',U),('duration',C.c_char*32),('arrival',C.c_char*32),('distance',C.c_char*32)]
get=api('u5_core_bottom_status',[P,C.POINTER(Status)],None)
ETA=int(datetime.datetime(2026,12,4,7,42,tzinfo=datetime.timezone.utc).timestamp())
def status(r):o=Status();get(r.c,C.byref(o));return o
def metrics(r,duration=None,eta=None,distance=None,state=None):
    p=tlv(0,b'\x7f\1')
    for tag,v,fmt in [(6,duration,'>Q'),(5,eta,'>Q'),(7,distance,'>I')]:
        if v is not None:p+=tlv(tag,struct.pack(fmt,v))
    if state is not None:p+=tlv(1,bytes([state]))
    r.put(message(0x5201,p))
def frames(fs):
    out=[]
    for f in fs:
        if f[3:5]!=b'\1\xe2':continue
        p=f[3:-1];assert 5<=len(p)<=36 and p[2]==2 and p[3]<3 and p[-1]==0
        out.append((p[3],p[4:-1].decode('utf8')))
    return out

def rig():
    r=Rig(first=1,indices=(0,),state=1);r.drain();metrics(r,5100,ETA,120500);r.drain();return r
cases=[];r=rig()
try:
    assert status(r).enabled==0
    metrics(r,540,ETA,4400);assert not frames(r.drain())
    cases.append('default_off_never_emits_footer')
    enable(r.c,1);assert frames(r.drain())==[(0,'9min'),(1,'15:42'),(2,'4.4km')]
    for sec,text in [(0,'<1min'),(1,'<1min'),(59,'<1min'),(60,'1min'),(61,'1min'),(90,'1min'),
                     (269,'4min'),(270,'4min'),(299,'4min'),(300,'5min'),
                     (3540,'59min'),(3599,'59min'),(3600,'1h'),(3659,'1h'),
                     (3660,'1h1m'),(5099,'1h24m'),(5100,'1h25m'),(7200,'2h'),
                     (14*86400-1,'335h59m'),(14*86400,'336h'),(335*3600+59*60,'335h59m')]:
        metrics(r,duration=sec);updates=frames(r.drain())
        assert status(r).duration.decode()==text
        assert all(x==(0,text) for x in updates)
    cases.append('min_without_hours_and_m_with_hours_and_under_one_minute')
    for offset,text in [(0,'15:42'),(29,'15:42'),(30,'15:42'),(59,'15:42'),(60,'15:43')]:
        metrics(r,eta=ETA+offset);updates=frames(r.drain())
        assert status(r).arrival.decode()==text and all(x==(1,text) for x in updates)
    metrics(r,eta=ETA);r.drain()
    cases.append('eta_drops_seconds_without_rounding_up_or_subtracting_one_minute')
    for distance,text in [(850,'850m'),(999,'999m'),(1000,'1km'),(120500,'120.5km'),(1250000,'1250km'),(0x00ffffff,'16777.2km')]:
        metrics(r,distance=distance);updates=frames(r.drain())
        assert status(r).distance.decode()==text and all(x==(2,text) for x in updates)
    cases.append('distance_units_unchanged_and_only_right_slot_written')
    before=status(r).sent
    for _ in range(4):s['refresh'](r.c);assert not frames(r.drain())
    assert status(r).sent==before
    cases.append('unchanged_slots_not_replayed_by_navigation_keepalive')
    metrics(r,eta=ETA+60);fs=r.drain()
    assert frames(fs)==[(1,'15:43')] and not s['turns'](fs) and not s['text_lines'](fs)
    zone(r.c,330,1);assert frames(r.drain())==[(1,'13:13')]
    cases.append('eta_and_timezone_update_only_center_independently_of_top_mode')
    metrics(r,eta=0);assert frames(r.drain())==[(1,'')]
    metrics(r,duration=14*86400+1);assert frames(r.drain())==[(0,'')]
    metrics(r,distance=0xffffffff);assert frames(r.drain())==[(2,'')] and status(r).present==0
    cases.append('missing_or_invalid_values_clear_only_their_own_slots')
    metrics(r,5100,ETA,120500);r.drain()
    metrics(r,state=5);assert sorted(frames(r.drain()))==[(0,''),(1,''),(2,'')]
    metrics(r,90,ETA+60,9000);assert not frames(r.drain()) and status(r).present==0
    metrics(r,state=1);assert not frames(r.drain()) and status(r).present==0
    metrics(r,duration=90);assert frames(r.drain())==[(0,'1min')]
    metrics(r,eta=ETA+60);assert frames(r.drain())==[(1,'13:13')]
    metrics(r,distance=9000);assert frames(r.drain())==[(2,'9km')]
    cases.append('reroute_uses_only_new_route_values')
    for sec in [180,240,300]:metrics(r,duration=sec)
    assert frames(r.drain())==[(0,'5min')]
    # Queue different slots simultaneously: none may replace another slot.
    metrics(r,duration=360);metrics(r,eta=ETA+120);metrics(r,distance=12000)
    assert sorted(frames(r.drain()))==[(0,'6min'),(1,'13:14'),(2,'12km')]
    cases.append('latest_value_per_slot_without_dropping_other_slots')
    # An 8-byte transport window deliberately leaves a short footer partial.
    # Its accepted prefix must finish before a newer value can replace it.
    metrics(r,duration=420);buf=C.create_string_buffer(20)
    n=s['chunk'](r.c,r.now,buf,8);assert n==8 and buf.raw[3:5]==b'\1\xe2'
    pending=bytearray(buf.raw[:n]);s['written'](r.c,s['generation'](r.c),1,r.now);r.now+=16
    metrics(r,duration=360);collected=[]
    for _ in range(30):
        n=s['chunk'](r.c,r.now,buf,20)
        if not n:break
        pending+=buf.raw[:n];s['written'](r.c,s['generation'](r.c),1,r.now);r.now+=16
        while len(pending)>=3 and len(pending)>=pending[2]+4:
            size=pending[2]+4;collected.append(bytes(pending[:size]));del pending[:size]
    assert not pending and frames(collected)==[(0,'7min'),(0,'6min')]
    cases.append('partial_field_finishes_then_latest_committed_value_restores')
    metrics(r,duration=480);n=s['chunk'](r.c,r.now,buf,8);assert n==8
    busy(r.c,s['generation'](r.c),r.now);r.now+=16;enable(r.c,0)
    assert sorted(frames(r.drain()))==[(0,''),(1,''),(2,'')]
    metrics(r,duration=540);s['refresh'](r.c);assert not frames(r.drain())
    cases.append('disable_replaces_unsent_text_and_clears_all_three_slots_once')
    enable(r.c,1);r.drain();s['reset'](r.c,1);r.put(route(None,42,None));g=s['generation'](r.c)
    s['found'](r.c,g,r.now);s['connected'](r.c,g,r.now);s['ready'](r.c,g,r.now)
    assert sorted(frames(r.drain()))==[(0,'9min'),(1,'13:14'),(2,'12km')]
    s['end'](r.c);assert sorted(frames(r.drain()))==[(0,''),(1,''),(2,'')] and status(r).present==0
    cases.append('reconnect_restores_latest_and_navigation_end_clears')
finally:r.close()

encode=api('u5_core_bottom_text_frame',[P,C.c_size_t,U,C.c_char_p],C.c_size_t)
valid=['9min','<1min','1h25m','水温90°C','13.8V','通用文字','a'*31,'中'*10]
for i,value in enumerate(valid):
    raw=value.encode('utf8');buf=C.create_string_buffer(64);n=encode(buf,64,i%3,raw)
    assert n==len(raw)+9
    wire=buf.raw[:n];assert wire[-1]==sum(wire[2:-1])&255 and frames([wire])==[(i%3,value)]
    for cap in (0,n-1):assert not encode(buf,cap,i%3,raw)
for raw in (b'a'*32,('中'*11).encode(),b'\xc0\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'a\nb',b'\x7f'):
    assert not encode(C.create_string_buffer(64),64,0,raw)
assert not encode(C.create_string_buffer(64),64,3,b'ok')
cases.append('generic_encoder_supports_utf8_and_rejects_bad_lengths_controls_and_slots')

(Path(__file__).resolve().parent/'bottom-tests.json').write_text(json.dumps({'cases':cases,'case_count':len(cases),
    'protocol':2,'utf8_bytes_per_slot':31,'physical_radio_used':False},indent=2),encoding='utf8')
print('R23 footer:',len(cases),'behavior cases passed')
