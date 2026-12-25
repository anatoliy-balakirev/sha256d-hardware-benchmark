"""Reproducible reference data. Uses only Python's standard library."""
from pathlib import Path
import hashlib
import sys

def sha256d(m):
    return hashlib.sha256(hashlib.sha256(m).digest()).hexdigest()

def step(x):
    x ^= (x << 13) & 0xffffffff
    x ^= x >> 17
    return x ^ ((x << 5) & 0xffffffff)

def corpus():
    yield bytes(80)                            # warm-up, not in activity window
    x = 0x12345678
    for _ in range(128):
        m = bytearray()
        for _ in range(20):
            m += x.to_bytes(4, 'big')
            x = step(x)
        yield bytes(m)
    yield bytes([255])*80
    yield bytes(range(80))
    yield bytes.fromhex('aa55')*40
    for i in range(32):
        yield (1 << (i*20)).to_bytes(80, 'big')

if __name__ == '__main__':
    d = Path(sys.argv[1] if len(sys.argv)>1 else 'build')
    d.mkdir(parents=True,exist_ok=True)
    msgs = list(corpus())
    (d/'vectors.hex').write_text(''.join(m.hex()+sha256d(m)+'\n' for m in msgs))
    print(f'{len(msgs)} double-SHA-256 tests. Digest at index 16: {sha256d(msgs[16])}')

