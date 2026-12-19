"""Actual Thumb GUI message/dispatcher fixture for the FB0 R3 candidate.

The real sender serializes commands; the real native decoder, setters, widget
walker and R3 pixel painter execute. RTOS, SPI and final stock image/text/DMA
output are boundaries. The new capsule's actual CPU pixel writes are observed.
No Bluetooth or vehicle is accessed.
"""
from pathlib import Path
import json,struct,sys
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_MODE_MCLASS,UC_HOOK_CODE,UC_HOOK_MEM_INVALID,UC_PROT_READ,UC_PROT_EXEC
from unicorn.arm_const import *
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src/hud-bafb0-r3'));sys.path.insert(0,str(ROOT/'tools'))
from fb_common import initial_ram,BASE
from hud_pak_tool import parse_records
BUILD=json.loads((ROOT/'dist/fb0-r3/build.json').read_text(encoding='utf8'))
SYMS={k:int(v,16) for k,v in BUILD['symbols'].items()}
LAYOUT=BUILD['layout']
ARGS=(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
SAVED=(UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11)
STOP=0x080ff000;SP=0x2003e000;GROUP=0x2000c000;INPUT=0x20008000;FRAME=0xc0800000;GFX=0x20007ca0

def public_r2a_rom():
    from hashlib import sha256
    raw=(ROOT/'inputs/mcu_HUDBAFB0_201016_R2a.pak').read_bytes()
    assert sha256(raw).hexdigest()=='45b15b9567fc6d1715cdc32117af502d32f6d54a350749d6beb0af7d1344b793'
    record=next(r for r in parse_records(raw) if r.kind=='top' and r.name=='system.bin')
    return raw[record.payload_start:record.end]

class CPU:
    def __init__(self,fail_alloc=False,version='r3'):
        self.version=version;self.fail_alloc=fail_alloc;self.errors=[];self.logs=[]
        self.frames=[];self.messages=[];self.paint=[];self.allocations=[];self.now=1000
        self.heap=0x20010000;self.apply_gui=True
        self.package=(ROOT/'dist/fb0-r3/mcu_HUDBAFB0_201018_R3.pak').read_bytes()
        self.rom=(ROOT/'dist/fb0-r3/system_r3.bin').read_bytes() if version=='r3' else public_r2a_rom()
        self.u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
        self.u.mem_map(0x08020000,0xe0000);self.u.mem_write(BASE,self.rom)
        self.u.mem_protect(0x08020000,0xe0000,UC_PROT_READ|UC_PROT_EXEC)
        self.u.mem_map(0x20000000,0x40000);self.u.mem_write(0x20000000,initial_ram(self.rom))
        self.u.mem_map(FRAME,0x40000);self.u.mem_map(0x4002b000,0x1000)
        self.u.reg_write(UC_ARM_REG_C1_C0_2,0xf00000);self.u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
        self.put(0x200001e0,0x20006700);self.put(GFX+0x1c,1)
        self.put(GFX+0x30,0x20000954);self.put(GFX+0x34,0x20001054)
        self.byte(GFX+0x2c,5);self.byte(0x2002770d,5);self.put(0x200277ac,1)
        self.put(0x200260f4,0x800000);self.put(0x200260f8,1)
        self.spi=(b'\xff'*4096+self.package).ljust(0x800000,b'\xff')
        self.page_pointer=0x20000954
        for pc in (0x080822c4,0x08085f58,0x08086ee0,0x08086c60,0x0809b8c4,
                0x080838f0,0x080985d8,0x0805dc2c,0x0805e758,0x0805e8d8,
                0x08021a7c,0x0809b228,0x0809b440,0x08098828):
            self.u.hook_add(UC_HOOK_CODE,self.boundary,begin=pc,end=pc)
        self.u.hook_add(UC_HOOK_MEM_INVALID,self.invalid)
    def word(self,a):return struct.unpack('<I',self.u.mem_read(a,4))[0]
    def put(self,a,v):self.u.mem_write(a,struct.pack('<I',v))
    def byte(self,a,v):self.u.mem_write(a,bytes([v]))
    def half(self,a,v):self.u.mem_write(a,struct.pack('<H',v))
    def invalid(self,u,access,address,size,value,data):
        self.errors.append({'pc':hex(u.reg_read(UC_ARM_REG_PC)),'address':hex(address),'size':size});return False
    def ret(self,result=0):
        for r in (UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R12):self.u.reg_write(r,0xcccccccc)
        self.u.reg_write(UC_ARM_REG_R0,result);self.u.reg_write(UC_ARM_REG_PC,self.u.reg_read(UC_ARM_REG_LR))
    def boundary(self,u,pc,size,data):
        a=tuple(u.reg_read(r) for r in ARGS);result=0;sp=u.reg_read(UC_ARM_REG_SP)
        if pc in (0x080822c4,0x08085f58):
            assert 0<a[0]<=0x8000,(hex(pc),a)
            if self.fail_alloc and pc==0x080822c4 and a[0]==LAYOUT['size']:result=0
            else:
                result=self.heap;self.heap+=(a[0]+7)&~7
                assert self.heap<0x2001e000
                self.u.mem_write(result,bytes(a[0]));self.allocations.append([a[0],hex(result)])
        elif pc==0x08086ee0:
            result=GROUP;u.mem_write(GROUP,bytes(0xf9c));self.half(GROUP,0xf90);self.put(GROUP+0xf94,4)
        elif pc==0x08086c60:
            assert a[0]==0x2766
            cursor=self.word(a[1]+0xf94);assert 4<=cursor<=0xf90
            wire=bytes(u.mem_read(a[1]+4,cursor-4));self.frames.append(wire)
        elif pc==0x0809b8c4:result=self.now
        elif pc==0x080838f0:
            assert 0<=a[1]<=a[1]+a[2]<=len(self.spi)
            u.mem_write(a[0],self.spi[a[1]:a[1]+a[2]]);result=1
        elif pc==0x0805dc2c:
            rect=self.word(sp+8)
            self.paint.append({'kind':'image','id':self.word(sp+4),'rect':list(struct.unpack('<hhhh',u.mem_read(rect,8))),'nodes':self.word(sp+12)})
        elif pc==0x0805e758:
            rect=self.word(sp)
            self.paint.append({'kind':'stock-solid','rect':list(struct.unpack('<hhhh',u.mem_read(rect,8))),'color':hex(self.word(sp+4))})
        elif pc==0x0805e8d8:
            self.paint.append({'kind':'text','value':bytes(u.mem_read(a[3],64)).split(b'\0')[0].decode('utf8')})
        elif pc==0x08021a7c:self.logs.append(hex(u.reg_read(UC_ARM_REG_LR)))
        elif pc==0x08098828:self.now+=max(1,a[0])
        self.ret(result)
    def run(self,address,*args,count=3_000_000,check_saved=True):
        if isinstance(address,str):address=SYMS[address]
        for r,value in zip(ARGS,(*args,0,0,0,0)):self.u.reg_write(r,value)
        if len(args)>4:self.put(SP,args[4])
        values={r:0x55550000+i for i,r in enumerate(SAVED)}
        if check_saved:
            for r,value in values.items():self.u.reg_write(r,value)
        self.u.reg_write(UC_ARM_REG_SP,SP);self.u.reg_write(UC_ARM_REG_LR,STOP|1)
        self.u.emu_start(address|1,STOP,count=count)
        assert self.u.reg_read(UC_ARM_REG_PC)==STOP,(hex(address),hex(self.u.reg_read(UC_ARM_REG_PC)))
        assert self.u.reg_read(UC_ARM_REG_SP)==SP,hex(address)
        if check_saved:assert all(self.u.reg_read(r)==v for r,v in values.items()),hex(address)
        return self.u.reg_read(UC_ARM_REG_R0)
    def page(self,theme=0):
        self.put(0x200001e0,0x20006700+theme*0x158)
        self.page_pointer=self.run(0x08065384,5)
        self.run(0x08061388,self.page_pointer)
        return self.page_pointer
    def widget(self,ident):
        p=self.page_pointer
        for idx in range(100):
            if self.u.mem_read(p,1)==b'\0':break
            if self.word(p+4)==ident:return p
            p+=32
        raise KeyError(hex(ident))
    def rect(self,ident):return list(struct.unpack('<hhhh',self.u.mem_read(self.widget(ident)+8,8)))
    def visible(self,ident):return bool(struct.unpack('<H',self.u.mem_read(self.widget(ident)+2,2))[0]&1)
    def rx(self,payload):
        self.u.mem_write(INPUT,payload)
        return self.run('fb_receive',1,INPUT,len(payload))
    def tick(self,apply=True):
        self.run('fb_tick')
        if apply:self.drain()
    def drain(self):
        pending=self.frames;self.frames=[]
        for wire in pending:
            pos=0
            while pos<len(wire):
                length=struct.unpack_from('<H',wire,pos)[0];entry=wire[pos+2:pos+2+length]
                assert length>=2 and len(entry)==length,(wire.hex(),pos,length)
                category,opcode=entry[:2];payload=entry[2:]
                self.messages.append({'category':category,'opcode':opcode,'payload':payload.hex()})
                self.u.mem_write(INPUT,payload)
                self.run(0x08086f7c,self.page_pointer,category,opcode,INPUT,len(payload))
                pos+=2+length
            assert pos==len(wire)
    def render(self,force=False):
        self.paint=[]
        if force:self.run(0x08061388,self.page_pointer)
        self.run(0x0805d844,self.page_pointer,FRAME,300,160)
        return list(self.paint)
    def state(self,name):return self.word(self.word(0x20001058)+LAYOUT[name])

if __name__=='__main__':
    c=CPU();c.page();c.rx(bytes.fromhex('343100102700'))
    c.rx(b'\1\2'+struct.pack('<II',6000,10000));c.tick()
    print(json.dumps({'messages':c.messages,'ui_total':c.state('ui_total'),'ui_done':c.state('ui_done'),
        'band':c.rect(0xd4),'car':c.rect(0xd6),'visible':[c.visible(i) for i in (0xd4,0xd6)]}))
    c.render(force=True)
    print(json.dumps({'paints':c.state('paints'),'errors':c.errors,'logs':c.logs}))
