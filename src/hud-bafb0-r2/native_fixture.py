"""Execute the BAFB0 Thumb paths and independently check the complete package.

SPI reads, allocation and GUI scheduling are simulated. The actual icon draw,
picture mapping/setter, name formatter, PAK reader and MD5 code are executed.
These checks do not replace a physical HUD/bootloader/vehicle test.
"""
from hashlib import md5, sha256
import json
import struct

from fb_common import BASE,initial_ram
SECTOR=4096
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *

ARGS=(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
SAVED=(UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,
       UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11)
STACK,STOP=0x2003E000,0x080FF000
SCRATCH,OBJECT,PICTURE,GROUP,HEAP=0x20008000,0x20009000,0x20009100,0x2000C000,0x20010000
FLASH,THEME,NAV,NAV_UI=0x200260F0,0x20023CCC,0x20027770,0x20027718
CAPACITY=0x800000


class HudCpu:
    def __init__(self,rom,package,version):
        self.uc=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
        self.uc.mem_map(0x08020000,0xE0000)
        self.uc.mem_write(BASE,rom)
        self.uc.mem_map(0x20000000,0x40000)
        self.uc.mem_write(0x20000000,initial_ram(rom))
        self.uc.mem_write(FLASH+4,struct.pack('<IIII',CAPACITY,1,version,version))
        self.spi=bytearray((b'\xff'*SECTOR+package).ljust(CAPACITY,b'\xff'))
        self.gui=[]
        self.native_emitter=False
        for address in (0x08086EE0,0x08086E08,0x08086370,0x08086C60,0x080903E4,
                        0x08061234,0x080838F0,0x080822C4,0x080985D8,0x08021A7C):
            self.uc.hook_add(UC_HOOK_CODE,self.external,begin=address,end=address)

    def external(self,uc,address,size,data):
        args=tuple(uc.reg_read(r) for r in ARGS)
        result=0
        if address==0x08086EE0:
            result=GROUP
            uc.mem_write(GROUP,bytes(0xf9c))
            uc.mem_write(GROUP,struct.pack('<H',0xf90))
            uc.mem_write(GROUP+0xf94,struct.pack('<I',4))
        elif address==0x08086E08 and self.native_emitter:
            return
        elif address in (0x08086E08,0x08086370,0x08086C60,0x080903E4,0x08061234):
            self.gui.append((address,args))
        elif address==0x080838F0:
            dest,start,count,_=args
            assert 0<=start<=start+count<=CAPACITY,(hex(start),count)
            uc.mem_write(dest,bytes(self.spi[start:start+count]))
            result=1
        elif address==0x080822C4:
            assert args[0]<=0x8000
            result=HEAP
        # Mock hardware/scheduler/libc logging boundaries only; clobber volatile
        # registers as a normal ARM caller may do, to catch ABI mistakes.
        for r in (UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R12):
            uc.reg_write(r,0xcccccccc)
        uc.reg_write(UC_ARM_REG_R0,result)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))

    def run(self,start,*args,stop=STOP,count=5_000_000,check_saved=True):
        for r,v in zip(ARGS,(*args,0,0,0,0)):self.uc.reg_write(r,v)
        saved={r:0x55550000+i for i,r in enumerate(SAVED)}
        if check_saved:
            for r,v in saved.items():self.uc.reg_write(r,v)
        self.uc.reg_write(UC_ARM_REG_SP,STACK)
        self.uc.reg_write(UC_ARM_REG_LR,STOP|1)
        self.uc.emu_start(start|1,stop,count=count)
        assert self.uc.reg_read(UC_ARM_REG_PC)==stop,(hex(start),hex(self.uc.reg_read(UC_ARM_REG_PC)))
        assert self.uc.reg_read(UC_ARM_REG_SP)==STACK,hex(start)
        if check_saved:
            assert all(self.uc.reg_read(r)==v for r,v in saved.items()),hex(start)
        return self.uc.reg_read(UC_ARM_REG_R0)

    def draw(self,icon,theme=0):
        self.gui.clear()
        self.uc.mem_write(THEME+0x24,bytes([theme]))
        self.uc.mem_write(NAV_UI+0x28,bytes(4))
        result=self.run(0x08090394,icon)
        ids=[a[3] for address,a in self.gui if address==0x08086E08]
        visibility=[a[3] for address,a in self.gui if address==0x08086370]
        for address,a in self.gui:
            if address in (0x08086E08,0x08086370):assert a[:3]==(GROUP,5,0x3b)
        flag,=struct.unpack('<I',self.uc.mem_read(NAV_UI+0x28,4))
        assert result==1 and flag==1
        assert [a for address,a in self.gui if address==0x08086C60]==[(0x2766,GROUP,0xcccccccc,0xcccccccc)]
        return ids,visibility

    def receive(self,icon,previous_icon=255,previous_distance=0,distance=0x10203):
        self.gui.clear()
        self.uc.mem_write(SCRATCH,b'\x01\0'+bytes([icon])+struct.pack('<I',distance)+b'\0\0')
        self.uc.mem_write(NAV,bytes([previous_icon])+bytes(3)+struct.pack('<I',previous_distance))
        self.uc.reg_write(UC_ARM_REG_R4,SCRATCH)
        self.uc.reg_write(UC_ARM_REG_R9,0)
        self.run(0x0805c990,stop=0x0805c9da,check_saved=False)
        assert self.uc.mem_read(NAV,1)==bytes([icon])
        assert self.uc.mem_read(NAV+4,4)==struct.pack('<I',distance)
        return (list(self.gui),self.uc.reg_read(UC_ARM_REG_R9))

    def descriptor(self,logical):
        ptr=self.run(0x08060bf8,logical)
        return bytes(self.uc.mem_read(ptr,8)) if ptr else None

    def set_picture(self,logical,initial=(0,0,0),null_object=False,null_style=False):
        self.gui.clear()
        self.uc.mem_write(OBJECT+0x14,struct.pack('<I',0 if null_style else PICTURE))
        self.uc.mem_write(PICTURE,struct.pack('<HHH',*initial))
        self.run(0x0805b974,0 if null_object else OBJECT,logical)
        return struct.unpack('<HHH',self.uc.mem_read(PICTURE,6)),list(self.gui)

    def name(self,resource,capacity=256):
        self.uc.mem_write(SCRATCH,b'\xa5'*260)
        result=self.run(0x080653b8,resource,SCRATCH,capacity)
        assert self.uc.mem_read(SCRATCH+256,4)==b'\xa5'*4
        text=bytes(self.uc.mem_read(SCRATCH,256)).split(b'\0')[0]
        return result,text

    def locate(self,name):
        self.uc.mem_write(SCRATCH,name.encode('ascii')+b'\0')
        self.uc.mem_write(SCRATCH+256,bytes(4))
        assert self.run(0x08060948,SCRATCH,SCRATCH+256)==1,name
        ptr,=struct.unpack('<I',self.uc.mem_read(SCRATCH+256,4))
        return ptr-SECTOR

    def md5_record(self,record):
        address=SECTOR+record.offset
        header=self.spi[address:address+record.payload_start-record.offset]
        self.uc.mem_write(SCRATCH,bytes(header))
        # Execute native text-MD5 decoder, chunked SPI reader, MD5 transform,
        # finalizer and comparator; only SPI/alloc/free/logging are substituted.
        return self.run(0x08059808,address,SCRATCH,count=100_000_000)

