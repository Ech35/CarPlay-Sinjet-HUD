"""Original CA0 boot/time, native route raster/movement requests, timed notices.

Execute original instructions; MCU clocks/RTC, RTOS and GUI device I/O are
explicit mock boundaries. Nothing is transmitted to a vehicle or real HUD.
"""
from pathlib import Path
from hashlib import sha256
import json,struct
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB,CS_MODE_MCLASS
from native import *
CFG=0x2000a00c;TIME=0x200000fc;NAV=0x2002c700;GFX=0x2002dd38;PAGE=0x2002c668
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS)
result={}

def boot(rom,uid):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    u.mem_map(0x08000000,0x100000);u.mem_write(BASE,rom)
    u.mem_write(0x08007fe4,struct.pack('<I',2))
    u.mem_map(0x20000000,0x40000);u.mem_write(0x20000000,initial_ram(rom))
    u.mem_write(CFG,b'\xa5'*0xb4);u.mem_map(0x1fff7000,0x1000);u.mem_write(0x1fff7a10,uid)
    u.mem_map(0x40023000,0x1000);u.reg_write(UC_ARM_REG_SP,SP)
    calls=[];phase=['boot']
    def step(cpu,pc,size,data):
        i=next(md.disasm(bytes(cpu.mem_read(pc,size)),pc))
        if i.mnemonic not in ('bl','blx') or not i.op_str.startswith('#'):return
        target=int(i.op_str[1:],0)
        if 0x08020600<=target<0x08020740 or target==0x0803dcc4 or 0x080df3a8<=target<0x080e0000:return
        a=[cpu.reg_read(r) for r in ARGS];v=0
        if target==0x08034dfc:v=0x7a3
        elif target==0x0803df94:v=12345
        elif target==0x080a3690:v=GUI
        elif target==0x0803e1dc:
            h,m=cpu.mem_read(TIME,2);cpu.mem_write(a[0],f'{h:02d}:{m:02d}'.encode()+b'\0')
        if target==0x080a3038:calls.append({'phase':phase[0],'kind':'text','slot':a[1],'text':bytes(cpu.mem_read(a[2],64)).split(b'\0')[0].decode()})
        elif target in (0x080a2800,0x080a31ec):calls.append({'phase':phase[0],'kind':hex(target),'args':a})
        cpu.reg_write(UC_ARM_REG_R0,v);cpu.reg_write(UC_ARM_REG_PC,(pc+size)|1)
    u.hook_add(UC_HOOK_CODE,step)
    u.reg_write(UC_ARM_REG_LR,STOP|1);u.emu_start(0x08084005,STOP,count=100000)
    assert u.reg_read(UC_ARM_REG_PC)==STOP
    config=bytes(u.mem_read(CFG,0xb4))
    assert struct.unpack_from('<HH',config,0x28)==(300,160)
    phase[0]='no_time';u.emu_start(0x080b95a3,0x080b95de,count=10000)
    assert not [c for c in calls if c['phase']=='no_time']
    phase[0]='receive_time';packet=bytes([1,7,8,30,15,0xea,7,12,20]);u.mem_write(0x20031000,packet)
    for r,v in zip(ARGS,(1,0x20031000,len(packet))):u.reg_write(r,v)
    u.reg_write(UC_ARM_REG_LR,STOP|1);u.emu_start(0x08071231,STOP,count=30000)
    assert u.reg_read(UC_ARM_REG_PC)==STOP and u.mem_read(TIME,3)==bytes([8,30,15])
    assert struct.unpack('<I',u.mem_read(TIME+4,4))[0]==1
    phase[0]='clock';u.emu_start(0x080b95a3,0x080b95de,count=10000)
    return config,[c for c in calls if c['phase']=='clock']

uids=[bytes.fromhex('0102030405060708090a0b0c')]+[OLD_ROM[a-BASE:a-BASE+12] for a in (0x080bc088,0x080bc094,0x080bc0a0,0x080bc0ac)]
uids.append(bytes([uids[1][0]^1])+uids[1][1:])
boots=[];config=None
for n,uid in enumerate(uids):
    old,old_calls=boot(OLD_ROM,uid);new,calls=boot(ROM,uid)
    assert struct.unpack_from('<I',new,0x64)[0]==1
    assert old[:0x64]+old[0x68:]==new[:0x64]+new[0x68:]
    assert calls[0]=={'phase':'clock','kind':'text','slot':0x40,'text':'08:30'}
    assert calls[1]['args'][1:]==[0xc0,0xb0,1]
    boots.append({'case':n,'old_clock_enabled':struct.unpack_from('<I',old,0x64)[0],'new_clock_enabled':1,
                  'no_time_no_display':True,'received_time_draws_HHMM':True,'other_configuration_exact':True})
    config=new
result['boot_and_clock']={'UID_cases':boots,'native_RTC_path_preserved':True,'hardware_clock_and_GUI_mocked':True}

class Native(CPU):
    def __init__(self):
        self.extra_heap=0x20018000;self.events=[];self.shaped=[]
        super().__init__()
        self.u.mem_write(CFG,config);self.u.mem_write(PAGE+0x18,b'\7\7')
        self.word(NAV+8,0);self.word(NAV+12,0)
        for pc in (0x080bb9c8,0x08022c4c,0x08056a90,0x0809ed50,0x080a359c,0x080a2988,
                   0x080a2dec,0x080a2cf8,0x08056ab0,0x080b7c8c,0x080a34d0,
                   0x0808b708,0x080a28c4,0x0808b5a0):
            self.u.hook_add(UC_HOOK_CODE,self.feature_boundary,begin=pc,end=pc)
    def stub(self,u,pc,size,data):
        if pc==0x0809c690:
            a=u.reg_read(UC_ARM_REG_R0);v=self.extra_heap;self.extra_heap+=(a+7)&~7
            assert self.extra_heap<0x20026000;self.ret(v)
        else:super().stub(u,pc,size,data)
    def feature_boundary(self,u,pc,size,data):
        a=[u.reg_read(r) for r in ARGS];v=0
        self.events.append((pc,a,self.readword(u.reg_read(UC_ARM_REG_SP))))
        if pc==0x080bb9c8:v=self.now
        elif pc==0x08056ab0:
            assert self.text(a[2])=='%s:%s'
            body=self.readword(u.reg_read(UC_ARM_REG_SP));s=self.text(a[3])+':'+self.text(body)
            u.mem_write(a[0],s.encode()+b'\0');v=len(s.encode())
        elif pc==0x0808b708:
            self.shaped.append(self.text(a[0]));self.word(GFX+0x2b0,1)
        self.ret(v)

progress=[]
for theme in range(3):
    n=Native();n.byte(0x20026b28,theme);n.u.mem_write(INPUT,b'\0\x10\x27\0')
    n.call(0x08071178,INPUT,4)
    assert n.readword(GFX+0x90)==1 and n.readword(GFX+0x29c)==10000
    for percent in range(101):
        remaining=10000-percent*100;n.u.mem_write(INPUT,b'\1\2'+struct.pack('<II',remaining,10000))
        before=len(n.events);n.call(0x08071230,1,INPUT,10)
        assert (n.readword(NAV+8),n.readword(NAV+12))==(remaining,10000)
        ratios=[e for e in n.events[before:] if e[0]==0x080a2dec]
        movement=[e for e in n.events[before:] if e[0]==0x080a2cf8]
        if remaining:
            assert ratios[-1][1][1:]==[7,0xb5,10000] and ratios[-1][2]==10000-remaining
            assert movement[-1][1][1:]==[7,0xb6,10000] and movement[-1][2]==10000-remaining
        else:
            # Original CA0 keeps the last requested ratio on a zero-remaining
            # frame; navigation end/clear owns final removal, not an invented 100%.
            assert not ratios and not movement
    n.u.mem_write(INPUT,b'\0\x10\x27\0');n.call(0x08082e70,INPUT,4,0x20030000,8,fifth=117)
    pixels=list(struct.unpack('<936I',n.u.mem_read(0x20030000,8*117*4)))
    mask=[sum(1<<x for x in range(8) if pixels[y*8+x]) for y in range(117)]
    assert mask[:2]==[60,126] and mask[-2:]==[126,60]
    assert set(pixels)<={0,0xff5386f6,0xffb7b7b7}
    n.call(0x08071178,INPUT,0)
    assert n.readword(GFX+0x90)==n.readword(GFX+0x29c)==0
    progress.append({'theme':theme,'remaining_distance_cases':101,'native_ratio_and_car_requests':100,
                     'original_zero_remaining_behavior_preserved':True,'actual_round_raster_8x117':True,'clear':True})
result['native_progress']=progress

notices=[]
for theme in range(3):
    for lanes in (7,8):
        n=Native();n.byte(0x20026b28,theme)
        title='前方'.encode();body=f'{lanes}条车道'.encode();p=bytes([16,len(title)])+title+bytes([len(body)])+body
        n.u.mem_write(INPUT,p);n.call(0x0808b608,INPUT,len(p))
        assert n.shaped==[f'前方:{lanes}条车道'] and n.readword(GFX+0x2ac)==1000
        n.now=4799;n.call(0x0808b7dc);assert n.readword(GFX+0x2ac)==1000
        n.now=4800;n.call(0x0808b7dc);assert n.readword(GFX+0x2ac)==0
        assert any(e[0]==0x080a28c4 and e[1][1:]==[0xc0,0xb7,0] for e in n.events)
        assert n.u.mem_read(PAGE+0x18,2)==b'\7\7'
        notices.append({'theme':theme,'lanes':lanes,'text':n.shaped[0],'auto_hide_ms':3800,'navigation_page_preserved':True})
result['native_notices']=notices

# Exercise the original 0x34 message dispatcher, not only its leaf handlers.
n=Native();n.u.mem_write(INPUT,bytes.fromhex('343100102700'));n.call(0x0808b874,INPUT,6)
assert n.readword(GFX+0x90)==1 and n.readword(GFX+0x29c)==10000
title='前方'.encode();body='7条车道'.encode();wire=bytes([0x34,0x34,16,len(title)])+title+bytes([len(body)])+body
n.u.mem_write(INPUT,wire);n.call(0x0808b874,INPUT,len(wire));assert n.shaped==['前方:7条车道']
n.u.mem_write(INPUT,b'\x34\x31');n.call(0x0808b874,INPUT,2);assert n.readword(GFX+0x90)==0
result['native_34_dispatch']={'route_init_message_clear':True}

# Compare the stock navigation command side effects while executing the new
# interceptor. External stock draw calls are observations, not rendered pixels.
def command(original,wire,theme):
    c=CPU(original=original);c.byte(0x20026b28,theme);c.u.mem_write(NAV,bytes(0x35c))
    c.u.mem_write(INPUT,wire);events=[]
    def observe(u,pc,size,data):
        ins=next(md.disasm(bytes(u.mem_read(pc,size)),pc))
        if ins.mnemonic not in ('bl','blx') or not ins.op_str.startswith('#'):return
        target=int(ins.op_str[1:],0)
        if 0x080df3a8<=target<0x080e0000:return
        a=[u.reg_read(r) for r in ARGS];events.append((target,a,c.readword(u.reg_read(UC_ARM_REG_SP))))
        u.reg_write(UC_ARM_REG_R0,1000 if target==0x080bb9c8 else 0)
        u.reg_write(UC_ARM_REG_PC,(pc+size)|1)
    c.u.hook_add(UC_HOOK_CODE,observe)
    c.call(0x08071230,1,INPUT,len(wire))
    return bytes(c.u.mem_read(NAV,0x35c)),events
wire_cases=0
for theme in range(4):
    for action in range(256):
        wire=bytes([1,0,action])+struct.pack('<I',100)
        assert command(False,wire,theme)==command(True,wire,theme),(theme,action)
        wire_cases+=1
result['original_action_theme_command_cases_unchanged']=wire_cases
result.update({'model':'HUDBACA0','version':20261127,'sha256':BUILD['sha256'],
    'actual_packaged_Thumb_executed':True,'physical_hardware_tested':False,
    'boundaries':['hardware RTC and clocks','RTOS/GUI message device output','final font/PNG/DMA output','CAN vehicle']})
(OUT/'native-features-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'boot_UID_cases':len(boots),'route_theme_cases':len(progress),'notice_cases':len(notices),'physical_hardware_tested':False}))
