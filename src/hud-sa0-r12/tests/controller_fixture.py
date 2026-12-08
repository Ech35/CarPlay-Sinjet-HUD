"""Execute the packaged R10 boot path, CAN policy, menu and page integration.

Only heap/device/GUI boundaries are simulated. Test frames and clock are
synthetic: no connection to a vehicle, Bluetooth radio, or flashing device.
"""
from pathlib import Path
from itertools import product
from hashlib import sha256,md5
import ctypes as ct
import json,random,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stage_r12 as build
from boot_codec import encode,decode

ROOT,HERE=build.ROOT,build.WORK
TOOLS=build.TOOLS
sys.path.insert(0,str(TOOLS))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_MODE_MCLASS,UC_HOOK_CODE
from unicorn.arm_const import *
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB,CS_MODE_MCLASS
from hud_pak_tool import parse_records,record_header_valid

blob=build.TARGET.read_bytes();records=parse_records(blob)
system=next(r for r in records if r.kind=='top' and r.name=='system.bin')
ROM=blob[system.payload_start:system.end]
RAM=(HERE/'initialized_ram_r12.bin').read_bytes()
manifest=json.loads((HERE/'reports/build.json').read_text(encoding='utf-8'))
SYMS={k:int(v,16)&~1 for k,v in manifest['symbols'].items()}
CFG=0x20026b04;PTR=0x20002184;STOP=0x080ff000;INPUT=0x20030000
REGS=(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
SAVED=(UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,
       UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11)

class State(ct.LittleEndianStructure):
    _fields_=[(x,ct.c_uint32) for x in ('key_tick','rpm_tick','switch_tick','start_tick','stable_tick','press_tick','tx_tick')]+[
        ('rpm',ct.c_uint16),('unused_speed',ct.c_uint16),('count',ct.c_uint16)]+[
        (x,ct.c_uint8) for x in ('key','valid','phase','reason','cycle','window','releases','off_pending')]+[
        ('payload',ct.c_uint8*8),('pad',ct.c_uint16),('style',ct.c_uint8*56),('off_tick',ct.c_uint32)]
assert ct.sizeof(State)==112 and State.style.offset==52

ALLOWED={0x08020600,0x08020650,0x0807c97c,0x0807caa8,0x0807c1d4,0x080a5c4c,0x080a8b44,
         0x080dfce0,0x08064718,0x080702cc,0x0807539c,0x080787d0,
         0x080702fe,0x08075554,0x080787b0}
BOUNDARIES={0x0809cf20,0x080a3f20,0x080a38c8,0x080a3090,0x080a3a7c,
            0x080bc27c,0x0802502a,0x080a0eb4}

class CPU:
    def __init__(self,fail=False,boot=True):
        self.u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
        self.u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
        self.u.mem_map(0x08020000,0xe0000);self.u.mem_write(build.BASE,ROM)
        self.u.mem_map(0x20000000,0x40000)
        self.u.mem_map(0xe0000000,0x100000)
        self.u.mem_write(0xe000ed88,struct.pack('<I',0x00f00000))
        self.u.reg_write(UC_ARM_REG_C1_C0_2,0x00f00000)
        self.u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
        self.now=1000;self.heap=0x20011000;self.fail=fail
        self.calls=[];self.frames=[];self.allocations=[];self.exports=[]
        self.md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS)
        if boot:
            _,bss_start,bss_size,_=struct.unpack_from('<IIII',ROM,0x080dc830-build.BASE)
            assert bss_start==0x20000000+len(RAM) and bss_start+bss_size<0x2003c000
            self.u.mem_write(bss_start,b'\xa5'*(bss_size+16))
            self.u.reg_write(UC_ARM_REG_SP,0x2003d000)
            self.u.emu_start(0x08021499,0x080203b4,count=1000000)
            assert self.u.reg_read(UC_ARM_REG_PC)==0x080203b4
            assert bytes(self.u.mem_read(0x20000000,len(RAM)))==RAM
            assert bytes(self.u.mem_read(bss_start,bss_size))==bytes(bss_size)
            assert bytes(self.u.mem_read(bss_start+bss_size,16))==b'\xa5'*16
        else:self.u.mem_write(0x20000000,RAM)
        self.u.hook_add(UC_HOOK_CODE,self.step)
    def word(self,a,v=None):
        if v is not None:self.u.mem_write(a,struct.pack('<I',v))
        return struct.unpack('<I',self.u.mem_read(a,4))[0]
    def byte(self,a,v):self.u.mem_write(a,bytes([v]))
    def args(self):return [self.u.reg_read(r) for r in REGS]
    def text(self,a):return bytes(self.u.mem_read(a,96)).split(b'\0')[0].decode('utf-8')
    def boundary(self,target,args):
        ret=0
        if target==0x0809cf20:
            assert args[0] in (112,2824),args
            self.allocations.append(args[0]);ret=0 if self.fail else self.heap
            if ret:self.heap=(self.heap+args[0]+7)&~7
        elif target==0x080bc27c:ret=(self.now&0xffffffff) or 1
        elif target==0x0802502a:
            assert args[:3]==[0x9e,0,8]
            self.frames.append({'tick':self.now,'data':bytes(self.u.mem_read(args[3],8)).hex()});ret=1
        elif target==0x080a0eb4:
            self.exports.append(bytes(self.u.mem_read(args[0],19)).hex());ret=args[0]
        elif target==0x080a3f20:ret=0x20024000
        elif target==0x080a38c8:self.calls.append(('text',args[1],self.text(args[2])))
        elif target==0x080a3090:self.calls.append(('visible',*args[1:]))
        elif target==0x080a3a7c:self.calls.append(('flush',args[0]))
        return ret
    def step(self,u,address,size,_):
        if address in BOUNDARIES:
            ret=self.boundary(address,self.args())
            u.reg_write(UC_ARM_REG_R0,ret);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if address>=int(manifest['extension_start'],16):return
        if size!=4:return
        first,second=struct.unpack('<HH',u.mem_read(address,4))
        if first&0xf800!=0xf000 or second&0xd000!=0xd000:return
        i=next(self.md.disasm(bytes(u.mem_read(address,size)),address),None)
        if i and i.mnemonic=='bl':
            target=int(i.op_str[1:],0)
            if target in ALLOWED or target in BOUNDARIES or target>=int(manifest['extension_start'],16):return
            if 0x08020200<=target<0x08021948:return
            self.calls.append(('native_stub',hex(target),self.args()))
            u.reg_write(UC_ARM_REG_R0,0);u.reg_write(UC_ARM_REG_PC,(address+size)|1)
    def run(self,entry,*args):
        if isinstance(entry,str):entry=SYMS[entry]
        u=self.u;sp=0x2003d000
        for i,r in enumerate(SAVED):u.reg_write(r,0xabcdef00+i)
        for r,v in zip(REGS,args):u.reg_write(r,v)
        u.reg_write(UC_ARM_REG_SP,sp);u.reg_write(UC_ARM_REG_LR,STOP|1)
        try:u.emu_start(entry|1,STOP,count=200000)
        except Exception as e:
            raise RuntimeError((hex(entry),hex(u.reg_read(UC_ARM_REG_PC)),self.calls[-4:])) from e
        assert u.reg_read(UC_ARM_REG_PC)==STOP,hex(u.reg_read(UC_ARM_REG_PC))
        assert u.reg_read(UC_ARM_REG_SP)==sp
        assert [u.reg_read(r) for r in SAVED]==[0xabcdef00+i for i in range(8)]
        return u.reg_read(UC_ARM_REG_R0)
    def state(self):return State.from_buffer_copy(bytes(self.u.mem_read(self.word(PTR),ct.sizeof(State))))
    def rx(self,ident,data,ide=0,rtr=0,dlc=8,full=False):
        data=bytes(data);assert len(data)==8
        self.u.mem_write(INPUT,struct.pack('<II',ident,0)+bytes([ide,rtr,dlc])+data)
        self.run(0x080252a4 if full else 'r11_observe',INPUT)
    def key(self,key,full=False):self.rx(0x50,bytes([key])+bytes(7),full=full)
    def rpm(self,value,speed=0):self.rx(0x202,struct.pack('>HH',value*4,speed)+bytes(4))
    def tick(self):self.run(0x080646d4)

