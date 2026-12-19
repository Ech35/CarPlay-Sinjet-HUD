"""Pinned CA0 original startup decoder; never relocates initialized RAM."""
import struct
BASE=0x08020200
def initial_ram(rom):
    source,dest,size,decoder=struct.unpack_from('<4I',rom,0x080dbfc0-BASE)
    assert (source,dest,size,decoder)==(0x080dbfe0,0x20000000,0xa00c,0x08021948)
    cursor=source-BASE;out=bytearray()
    while len(out)<size:
        control=rom[cursor];cursor+=1;literals=control&7
        if not literals:literals=rom[cursor];cursor+=1
        count=control>>4
        if not count:count=rom[cursor];cursor+=1
        assert literals>=1
        out.extend(rom[cursor:cursor+literals-1]);cursor+=literals-1
        if control&8:
            distance=rom[cursor];cursor+=1;assert 0<distance<=len(out)
            for _ in range(count+2):out.append(out[-distance])
        else:out.extend(bytes(count))
        assert len(out)<=size
    assert BASE+cursor==0x080df23c
    return bytes(out)
