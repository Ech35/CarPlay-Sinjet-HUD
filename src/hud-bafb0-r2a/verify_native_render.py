"""Regression: native full-page renderer, including native style/list traversal.

The final pixel painters and image decompression/output boundary are skipped;
all per-widget dispatch, visibility, text lookup and optional image-node walks
execute the actual original FB0 machine code. This catches the delivered R2
defect which the earlier lookup-only fixture missed. No hardware boot claim.
"""
from pathlib import Path
import json,struct,sys
from unicorn import Uc,UcError,UC_ARCH_ARM,UC_MODE_THUMB,UC_MODE_MCLASS,UC_HOOK_CODE,UC_HOOK_MEM_INVALID,UC_PROT_READ,UC_PROT_EXEC
from unicorn.arm_const import *
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'src/hud-bafb0-r2a'))
sys.path.insert(0,str(ROOT/'tools'))
from fb_common import initial_ram,BASE,index_records
from hashlib import sha256
STOP=0x080ff000;STACK=0x2003e000;HEAP=0x20010000
ARGS=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]

class CPU:
    def __init__(self,version):
        self.version=version;self.u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
        if version=='r2':
            # Negative fixture only. The known-bad PAK is never flashed here.
            raw=(ROOT/'inputs/mcu_HUDBAFB0_201014_R2.pak').read_bytes()
            assert sha256(raw).hexdigest()=='3c2a485e3805d86398759c8ba99b5869d5015bb0cd40256b155a82d611b25db8'
            _,tops,_=index_records(raw);record=tops['system.bin']
            self.rom=raw[record.payload_start:record.end]
        else:self.rom=(ROOT/'dist/fb0-r2a/system_r2a.bin').read_bytes()
        self.u.mem_map(0x08020000,0xe0000);self.u.mem_write(BASE,self.rom)
        self.u.mem_protect(0x08020000,0xe0000,UC_PROT_READ|UC_PROT_EXEC)
        self.u.mem_map(0x20000000,0x40000);self.u.mem_write(0x20000000,initial_ram(self.rom))
        self.u.mem_map(0x22000000,0x40000)
        self.put(0x200001e0,0x20006700)
        self.errors=[];self.paint=[];self.alloc=0x20013000
        for pc in [0x080822c4,0x08085f58,0x0805dc2c,0x0805e758,0x0805e8d8,0x08021a7c]:
            self.u.hook_add(UC_HOOK_CODE,self.boundary,begin=pc,end=pc)
        self.u.hook_add(UC_HOOK_MEM_INVALID,self.invalid)
    def put(self,a,v):self.u.mem_write(a,struct.pack('<I',v))
    def word(self,a):return struct.unpack('<I',self.u.mem_read(a,4))[0]
    def boundary(self,u,pc,size,data):
        args=tuple(u.reg_read(x) for x in ARGS);result=0
        if pc==0x080822c4:
            assert args[0]==(2392 if self.version=='r2' else 2396)
            result=HEAP
        elif pc==0x08085f58:
            assert args[0]<=0x100
            result=self.alloc;self.alloc+=(args[0]+7)&~7
            u.mem_write(result,bytes(args[0]))
        elif pc==0x0805dc2c:
            sp=u.reg_read(UC_ARM_REG_SP)
            self.paint.append({'kind':'image','id':self.word(sp+4),'nodes':self.word(sp+12)})
        elif pc==0x0805e758:
            sp=u.reg_read(UC_ARM_REG_SP)
            self.paint.append({'kind':'solid','color':hex(self.word(sp+4))})
        elif pc==0x0805e8d8:
            value=bytes(u.mem_read(args[3],64)).split(b'\0')[0].decode('utf8')
            self.paint.append({'kind':'text','value':value})
        elif pc==0x08021a7c:
            raise AssertionError('Unexpected firmware log at '+hex(pc))
        u.reg_write(UC_ARM_REG_R0,result)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    def invalid(self,u,access,address,size,value,data):
        self.errors.append({'pc':hex(u.reg_read(UC_ARM_REG_PC)),'address':hex(address),'size':size})
        return False
    def run(self,pc,*args):
        for r,v in zip(ARGS,(*args,0,0,0,0)):self.u.reg_write(r,v)
        self.u.reg_write(UC_ARM_REG_SP,STACK);self.u.reg_write(UC_ARM_REG_LR,STOP|1)
        self.u.emu_start(pc|1,STOP,count=2_000_000)
        assert self.u.reg_read(UC_ARM_REG_PC)==STOP
        return self.u.reg_read(UC_ARM_REG_R0)
    def page(self,theme):
        self.put(0x200001e0,0x20006700+0x158*theme)
        page=self.run(0x08065384,5)
        self.run(0x08061388,page)
        return page
    def render(self,page):
        self.paint=[]
        self.run(0x0805d844,page,0x22000000,300,160)
        return list(self.paint)

def main():
    bad=CPU('r2');page=bad.page(0)
    try:bad.render(page)
    except UcError:pass
    # Full-page rendering already cleared bit 0x40 on the first widget, so
    # the same out-of-bounds node value is 0x00810009 (leaf-only: 0x00c10009).
    assert bad.errors==[{'pc':'0x805d8a8','address':'0x81000d','size':1}],bad.errors
    cases=[]
    for theme in range(4):
        c=CPU('r2a');page=c.page(theme)
        # This is the complete shared original page, not just a leaf mock.
        initial=c.render(page)
        assert not c.errors
        assert all(struct.unpack('<H',c.u.mem_read(page+i*32+2,2))[0]&1==0 for i in range(56,62))
        assert not any(x.get('id')==0x402e for x in initial)
        # Populate the real native text list. Do not mock the style->text lookup.
        expected=['10min','19:33','4.3km']
        for i,value in enumerate(expected):
            at=0x20017000+64*i;raw=value.encode()+b'\0';c.u.mem_write(at,raw)
            c.run(0x0805f364,0x60+i,at,len(raw))
        for i in range(56,62):c.u.mem_write(page+i*32+2,struct.pack('<H',0xc1))
        for i,pct in [(59,100),(60,40)]:
            style=c.word(page+i*32+20);c.u.mem_write(style+14,struct.pack('<H',pct))
        active=c.render(page)
        assert not c.errors
        assert [x['value'] for x in active if x['kind']=='text']==expected,active
        assert {'kind':'image','id':0x402e,'nodes':0} in active,active
        assert {'kind':'solid','color':'0xff5386f6'} in active
        assert {'kind':'solid','color':'0xffb7b7b7'} in active
        # Preserve the following original widget while changing style / flags.
        assert c.word(c.word(page+61*32+20)+8)==0
        cases.append({'theme':theme,'native_full_page_hidden_pass':True,'native_full_page_active_pass':True,
            'native_text_values':expected,'car_node_pointer_zero':True,'blue_gray_render_requests':True})
    report={'delivered_R2_reproduced':bad.errors,'R2a_cases':cases,
        'original_per_widget_renderer_executed':True,
        'external_boundaries':['heap allocation','final pixel painters','image decompression/output'],
        'physical_boot_and_folding_tested':False}
    (HERE/'native-render-verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
