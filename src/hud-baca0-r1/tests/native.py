"""Run packaged CA0 Thumb. GUI device/RTOS/peripheral boundaries are explicit.

No hardware, vehicle or network is used. Stock memory functions, page setter,
UTF-8 and tested receive/route/message code execute as packaged instructions.
"""
from pathlib import Path
import struct,sys,json
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_MODE_MCLASS,UC_HOOK_CODE,UC_HOOK_MEM_INVALID,UC_PROT_READ,UC_PROT_EXEC
from unicorn.arm_const import *
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'src/hud-baca0-r1'))
from hud_pak_tool import parse_records
from common import initial_ram,BASE
OUT=ROOT/'dist/ca0-r1'
BUILD=json.loads((OUT/'build.json').read_text(encoding='utf8'))
SYMS={n:int(v,16) for n,v in BUILD['symbols'].items()}
OLD=(ROOT/'inputs/mcu_HUDBACA0_261126.pak').read_bytes()
r=next(r for r in parse_records(OLD) if r.kind=='top' and r.name=='system.bin')
OLD_ROM=OLD[r.payload_start:r.end]
ROM=(OUT/'system_r1.bin').read_bytes();RAM=initial_ram(ROM)
SP=0x2003e000;STOP=0x080ff000;INPUT=0x21000f00;HEAP=0x20010000;GUI=0x20014000
ARGS=(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
SAVED=(UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11)
class CPU:
    def __init__(self,fail_alloc=False,original=False):
        self.u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS);u=self.u
        self.rom=OLD_ROM if original else ROM
        u.mem_map(0x08020000,0xe0000);u.mem_write(BASE,self.rom)
        u.mem_protect(0x08020000,0xe0000,UC_PROT_READ|UC_PROT_EXEC)
        u.mem_map(0x20000000,0x40000);u.mem_write(0x20000000,initial_ram(self.rom))
        u.mem_map(0x21000000,0x1000)
        u.reg_write(UC_ARM_REG_C1_C0_2,0xf00000);u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
        self.calls=[];self.fail_alloc=fail_alloc;self.allocations=[];self.errors=[];self.now=1000
        self.word(0x20000214,0x20008ce0);self.byte(0x2002c681,7);self.word(0x2002c840,1)
        for pc in [0x0809c690,0x080a3690,0x080a3038,0x080a2800,0x080a31ec]:
            u.hook_add(UC_HOOK_CODE,self.stub,begin=pc,end=pc)
        u.hook_add(UC_HOOK_MEM_INVALID,self.invalid)
    def invalid(self,u,access,address,size,value,data):
        self.errors.append({'pc':hex(u.reg_read(UC_ARM_REG_PC)),'address':hex(address),'size':size});return False
    def word(self,a,v):self.u.mem_write(a,struct.pack('<I',v))
    def byte(self,a,v):self.u.mem_write(a,bytes([v]))
    def readword(self,a):return struct.unpack('<I',self.u.mem_read(a,4))[0]
    def text(self,a):return bytes(self.u.mem_read(a,128)).split(b'\0',1)[0].decode('utf8')
    def ret(self,v=0):
        self.u.reg_write(UC_ARM_REG_R0,v);self.u.reg_write(UC_ARM_REG_PC,self.u.reg_read(UC_ARM_REG_LR))
    def stub(self,u,pc,size,data):
        a=[u.reg_read(r) for r in ARGS];v=0
        if pc==0x0809c690:
            assert a[0]==2880;self.allocations.append(a[0]);v=0 if self.fail_alloc else HEAP
        elif pc==0x080a3690:v=GUI
        elif pc==0x080a3038:self.calls.append(('text',a[1],self.text(a[2])))
        elif pc==0x080a2800:self.calls.append(('visible',a[1],a[2],a[3]))
        elif pc==0x080a31ec:self.calls.append(('flush',a[0],a[1]))
        self.ret(v)
    def call(self,entry,*args,fifth=0,count=200000):
        if isinstance(entry,str):entry=SYMS[entry]
        u=self.u;u.reg_write(UC_ARM_REG_SP,SP);u.reg_write(UC_ARM_REG_LR,STOP|1);self.word(SP,fifth)
        for i,r in enumerate(SAVED):u.reg_write(r,0x55550000+i)
        for r,v in zip(ARGS,(*args,0,0,0,0)):u.reg_write(r,v)
        u.emu_start(entry|1,STOP,count=count)
        assert u.reg_read(UC_ARM_REG_PC)==STOP,(hex(entry),hex(u.reg_read(UC_ARM_REG_PC)))
        assert u.reg_read(UC_ARM_REG_SP)==SP
        assert all(u.reg_read(r)==0x55550000+i for i,r in enumerate(SAVED)),hex(entry)
        return u.reg_read(UC_ARM_REG_R0)
    def theme(self,p):self.call(0x0809e82c,7,p)
    def rx(self,p):
        p=bytes(p);assert 2<=len(p)<=128
        ptr=0x21001000-len(p);self.u.mem_write(ptr,p);self.call(0x08071230,1,ptr,len(p))
    def tick(self):
        before=len(self.calls);self.call('ca_tick');return self.calls[before:]
    def state(self):return bytes(self.u.mem_read(HEAP,104))
    def visible(self,calls,value):
        assert [x for x in calls if x[0]=='visible']==[('visible',0xc0,0xd0+i,value) for i in range(4)],calls
def packet(slot=0,text='9min',version=2):
    raw=text.encode('utf8') if isinstance(text,str) else bytes(text)
    return bytes([1,0xe2,version,slot])+raw+b'\0'
