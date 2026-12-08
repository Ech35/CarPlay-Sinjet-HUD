"""R10 initialized-data packing; no RAM addresses or table pointers move.

0..127: literal run of token+1 bytes.
128..255: copy (token&127)+3 bytes from a LE16 backward distance.
Distance zero means a zero run. The matching Thumb decoder is in hooks.s.
Keep this format independent of PAK transport/block checksums.
"""


def decode(src, size):
    out, p = bytearray(), 0
    while len(out) < size:
        token = src[p]
        p += 1
        if token < 128:
            length = token + 1
            out.extend(src[p:p + length])
            p += length
        else:
            length = (token & 127) + 3
            distance = int.from_bytes(src[p:p + 2], 'little')
            p += 2
            assert distance <= len(out)
            if distance:
                for _ in range(length):
                    out.append(out[-distance])
            else:
                out.extend(bytes(length))
    assert len(out) == size
    return bytes(out), p


def encode(data):
    n = len(data)
    costs, choices = [0] * (n + 1), [None] * n
    for p in range(n - 1, -1, -1):
        best, choice = 10 ** 9, None
        for length in range(1, min(128, n - p) + 1):
            value = 1 + length + costs[p + length]
            if value < best:
                best, choice = value, (length, -1)
        maximum = min(130, n - p)
        longest, distance = 0, 0
        if maximum >= 3:
            if data[p:p + 3] == b'\0\0\0':
                longest = 3
                while longest < maximum and data[p + longest] == 0:
                    longest += 1
            start, end = max(0, p - 65535), p + 2
            needle = data[p:p + 3]
            # Bound compression work on very repetitive GUI tables. Trying the
            # most recent 64 occurrences is sufficient; decompression remains
            # exact regardless of whether this finds the global best distance.
            attempts = 0
            while longest < maximum and attempts < 64:
                attempts += 1
                q = data.rfind(needle, start, end)
                if q < 0:
                    break
                lo, hi = 3, maximum
                while lo < hi:
                    middle = (lo + hi + 1) // 2
                    if data[q:q + middle] == data[p:p + middle]:
                        lo = middle
                    else:
                        hi = middle - 1
                if lo > longest:
                    longest, distance = lo, p - q
                end = q + 2
        for length in range(3, longest + 1):
            value = 3 + costs[p + length]
            if value < best:
                best, choice = value, (length, distance)
        costs[p], choices[p] = best, choice
    out, p = bytearray(), 0
    while p < n:
        length, distance = choices[p]
        if distance < 0:
            out.append(length - 1)
            out.extend(data[p:p + length])
        else:
            out.append(128 | (length - 3))
            out.extend(distance.to_bytes(2, 'little'))
        p += length
    result = bytes(out)
    assert len(result) == costs[0]
    assert decode(result, n) == (data, len(result))
    return result


if __name__ == '__main__':
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    ram = (root / 'work/sa0-apk-compat-audit/initialized_ram.bin').read_bytes()
    result = encode(ram)
    (Path(__file__).parent / 'boot_packed.bin').write_bytes(result)
    print({'ram_bytes': len(ram), 'packed_bytes': len(result),
           'freed_bytes': 0x080dfc08 - 0x080dc840 - len(result)})
