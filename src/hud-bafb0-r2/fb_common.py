"""Pinned FB0 startup stream decoder; no dependency on a desktop project path."""
import struct
BASE=0x08020200
def initial_ram(rom):
    source,destination,size,decoder=struct.unpack_from('<IIII',rom,0x080b240c-BASE)
    assert (source,destination,size,decoder)==(0x080b242c,0x20000000,0x76d4,0x08021428)
    cursor=source-BASE;ram=bytearray()
    while len(ram)<size:
        control=rom[cursor];cursor+=1;literals=control&7
        if not literals:literals=rom[cursor];cursor+=1
        count=control>>4
        if not count:count=rom[cursor];cursor+=1
        assert literals>=1
        ram.extend(rom[cursor:cursor+literals-1]);cursor+=literals-1
        if control&8:
            distance=rom[cursor];cursor+=1;assert 0<distance<=len(ram)
            for _ in range(count+2):ram.append(ram[-distance])
        else:ram.extend(bytes(count))
    assert len(ram)==size and BASE+cursor==0x080b47a1
    return bytes(ram)

from hud_pak_tool import parse_records,record_header_valid
def index_records(blob):
    records = parse_records(blob)
    assert all(r.payload_start is not None and record_header_valid(blob,r) for r in records)
    tops = {r.name:r for r in records if r.kind=='top'}
    children = {}
    for parent in tops.values():
        cursor = parent.payload_start
        for child in (r for r in records if parent.offset < r.offset < parent.end):
            assert child.kind=='inner' and child.offset==cursor
            key=parent.name,child.name
            assert key not in children
            children[key]=child
            cursor=child.end
        assert cursor in (parent.payload_start,parent.end)
    return records,tops,children

