"""Rebuild the two legacy HUD link candidates from the pinned public PAKs.
No network, device or vehicle access. Requires Python 3.10+ and keystone-engine 0.9.2.
"""
from pathlib import Path
from hashlib import sha256,md5
import struct,sys
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB
sys.path.append(str(Path(__file__).resolve().parents[2]/'tools'))
from hud_pak_tool import parse_records, record_header_checksum,record_header_valid
BASE=0x08020200
PINS={
 'd35a9f9c27a7af3118286dab0a78883f1b705aa27c5d0390a15a86d2658de9f6':('HUDBASA0',20231010,20231018,'R12a',624),
 'f43a13e9a01c8916542e36a2ab5bf03f76a3940efc5571311077b8f71f9d2ea3':('HUDBACA0',20261127,20261129,'R1a',625),
}
ks=Ks(KS_ARCH_ARM,KS_MODE_THUMB)
def asm(address,code):
    return ks.asm(code,address,as_bytes=True)[0]
def sum8(buf):
    n=sum(buf)&255
    return 0 if n==255 else n
def program(raw,model,old,new):
    marker=b'#SW_DATE#'+str(old).encode()+b'\0'
    assert raw.count(marker)==1 and b'#SW_MODULE#'+model.encode()+b'\0' in raw
    buf=bytearray(raw.replace(marker,b'#SW_DATE#'+str(new).encode()+b'\0'))
    # SA0 has a reserved gap. CA0 can extend into existing sector padding.
    if model=='HUDBASA0':
        pos=0x080df100
        assert set(buf[pos-BASE:pos-BASE+128])=={255}
    else:
        pos=BASE+len(buf)
        assert pos==0x080df8a0
        buf.extend(b'\xff'*128)
    assert BASE+len(buf)<0x080e0000
    # Original power checks run first. Restore only the two accumulated flags.
    # Resume at the original payload test and the original 0x11 comparison.
    nav=asm(pos,'''push {r1}
    ldr r1, =0x2002c3d0
    ldrb r0,[r1]
    orr r0,r0,#16
    strb r0,[r1]
    pop {r1}
    ldrb r0,[r4,#13]
    and r0,r0,#1
    b.w 0x08025efa
    .ltorg''')
    setting=asm(pos+64,'''push {r1}
    ldrb r0,[r4,#11]
    cbnz r0, mark
    ldr r0, =0x20029480
    ldr.w r0,[r0,#204]
    cbnz r0, mark
    ldr r0, =0x2000a00c
    ldrb.w r0,[r0,#32]
    and r0,r0,#15
    cmp r0,#6
    blt resume
mark:
    ldr r1, =0x2002c3d0
    ldrb r0,[r1]
    orr r0,r0,#1
    strb r0,[r1]
resume:
    pop {r1}
    ldr r0, =0x2002c3d0
    ldrb r0,[r0]
    b.w 0x08025f6a
    .ltorg''')
    for i,code in enumerate([nav,setting]):
        assert len(code)<=64
        off=pos-BASE+64*i
        buf[off:off+len(code)]=code
    for addr,dst in [(0x08025ef4,pos),(0x08025f66,pos+64)]:
        newcode=asm(addr,f'b.w {dst}'+('\nnop' if dst==pos else ''))
        assert len(newcode)==(6 if dst==pos else 4)
        buf[addr-BASE:addr-BASE+len(newcode)]=newcode
    return bytes(buf)
def build(data):
    if not __debug__:raise RuntimeError('Please enable Python assertions')
    model,old,new,label,count=PINS[sha256(data).hexdigest()]
    rs=parse_records(data)
    tops=[r for r in rs if r.kind=='top']
    assert len(rs)==count and all(r.tag==old for r in tops)
    r=next(t for t in tops if t.name=='system.bin')
    rom=program(data[r.payload_start:r.end],model,old,new)
    end=r.payload_start+len(rom)
    assert (end+4095)//4096==(r.end+4095)//4096 and not set(data[r.end:end])-{255}
    result=bytearray(data);result[r.payload_start:end]=rom
    struct.pack_into('<I',result,r.offset,end-r.offset)
    result[r.md5_offset:r.md5_offset+32]=md5(rom).hexdigest().encode()
    for i in range(r.payload_start-r.search_start-1):
        a=max(r.payload_start,r.offset+i*4096);z=min(end,r.offset+(i+1)*4096)
        result[r.search_start+1+i]=sum8(result[a:z])
    for t in tops:
        struct.pack_into('<I',result,t.offset+8,new)
        result[t.search_start]=record_header_checksum(result,t)
    checked=parse_records(result)
    assert len(checked)==count and len(result)==len(data)
    for prior,item in zip(rs,checked):
        assert (prior.name,prior.offset,prior.payload_start)==(item.name,item.offset,item.payload_start)
        assert record_header_valid(result,item)
        assert result[item.md5_offset:item.md5_offset+32]==md5(result[item.payload_start:item.end]).hexdigest().encode()
        if item.kind=='top':assert item.tag==new
        if item.name!='system.bin':
            assert data[item.search_start+1:item.end]==result[item.search_start+1:item.end]
    return f'mcu_{model}_{str(new)[2:]}_{label}.pak',bytes(result)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        name,output=build(Path(arg).read_bytes())
        path=Path('dist')/name;path.parent.mkdir(exist_ok=True)
        if path.exists() and path.read_bytes()!=output:raise FileExistsError(path)
        path.write_bytes(output)
        print(sha256(output).hexdigest(),name)

