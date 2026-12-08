"""Lossless encoder for the stock ARM scatter-load decoder at 0x08021948.

Only the packed representation changes. The build must execute the original
decoder and compare every initialized RAM byte before accepting this stream.
The distance is one byte; overlapping copies have the decoder's exact meaning.
"""


def decode(data, size):
    out = bytearray()
    p = 0
    while len(out) < size:
        control = data[p]
        p += 1
        literals, count = control & 7, control >> 4
        if not literals:
            literals = data[p]
            p += 1
        if not count:
            count = data[p]
            p += 1
        assert literals >= 1
        out.extend(data[p:p + literals - 1])
        p += literals - 1
        if control & 8:
            distance = data[p]
            p += 1
            assert 0 < distance <= len(out)
            for _ in range(count + 2):
                out.append(out[-distance])
        else:
            out.extend(bytes(count))
    assert len(out) == size
    return bytes(out), p


def encode(data):
    """Choose minimum encoded length within this decoder's token grammar."""
    n = len(data)
    dp = [10 ** 9] * (n + 1)
    tail = [10 ** 9] * (n + 1)
    match_choice = [None] * (n + 1)
    literal_choice = [0] * (n + 1)
    dp[n], tail[n], match_choice[n] = 0, 1, (0, 0)
    zeros = 0
    for p in range(n - 1, -1, -1):
        zeros = min(255, zeros + 1) if data[p] == 0 else 0
        best_cost, choice = 10 ** 9, None
        for count in range(1, zeros + 1):
            cost = (count > 15) + dp[p + count]
            if cost < best_cost:
                best_cost, choice = cost, (count, 0)
        # Only the longest available match is needed: its distance also encodes
        # every shorter match, with the same one-byte distance cost.
        longest, distance = 0, 0
        if p and p + 3 <= n:
            start, end = max(0, p - 255), p + 2
            needle = data[p:p + 3]
            while True:
                q = data.rfind(needle, start, end)
                if q < 0:
                    break
                lo, hi = 3, min(257, n - p)
                while lo < hi:
                    middle = (lo + hi + 1) // 2
                    if data[q:q + middle] == data[p:p + middle]:
                        lo = middle
                    else:
                        hi = middle - 1
                if lo > longest:
                    longest, distance = lo, p - q
                if longest == min(257, n - p):
                    break
                end = q + 2
        for count in range(3, longest + 1):
            cost = 1 + (count > 17) + dp[p + count]
            if cost < best_cost:
                best_cost, choice = cost, (count, distance)
        result, chosen_literals = best_cost + 1, 0
        for literals in range(1, min(254, n - p) + 1):
            cost = 1 + literals + (literals > 6) + tail[p + literals]
            if cost < result:
                result, chosen_literals = cost, literals
        dp[p], literal_choice[p] = result, chosen_literals
        # A zero-length zero-run is useful after a nonempty literal prefix.
        if 1 + dp[p] < best_cost:
            tail[p], match_choice[p] = 1 + dp[p], (0, 0)
        else:
            tail[p], match_choice[p] = best_cost, choice
    out = bytearray()
    p = 0
    while p < n:
        literals = literal_choice[p]
        count, distance = match_choice[p + literals]
        # The l=0 case must use a real match, not a circular literal-only token.
        assert literals or count
        field_l = literals + 1
        field_m = count - 2 if distance else count
        control = (field_l if field_l <= 7 else 0)
        control |= (field_m << 4) if 1 <= field_m <= 15 else 0
        control |= 8 if distance else 0
        out.append(control)
        if field_l > 7:
            out.append(field_l)
        if not 1 <= field_m <= 15:
            out.append(field_m)
        out.extend(data[p:p + literals])
        if distance:
            out.append(distance)
        p += literals + count
    result = bytes(out)
    assert len(result) == dp[0], (len(result), dp[0])
    assert decode(result, n) == (data, len(result))
    return result


if __name__ == '__main__':
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    original = (root / 'work/sa0-apk-compat-audit/initialized_ram.bin').read_bytes()
    packed = encode(original)
    (Path(__file__).resolve().parent / 'ram_repacked.bin').write_bytes(packed)
    print({'initialized_bytes': len(original), 'packed_bytes': len(packed),
           'old_packed_capacity': 0x080dfc08 - 0x080dc840,
           'reclaimed_bytes': 0x080dfc08 - 0x080dc840 - len(packed)})
