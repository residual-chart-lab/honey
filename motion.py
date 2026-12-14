"""Twelve proper poses of a tetrahedron. A pose lists the vertices in socket order."""

from functools import lru_cache
from itertools import permutations, product
PORTS = "ABCD"
BASE = ("ABCD", "BADC", "CDAB", "DCBA")  # Klein four
def pose(front, q):
    row = BASE[PORTS.index(front)]
    n = q % 3
    return row[0] + row[1+n:] + row[1:1+n]

def phase(row):
    return next(i for i in range(3) if row == pose(row[0], i))

def turn(row, front, spin):
    if type(spin) is not int or spin not in (-1, 0, 1) or front not in tuple(PORTS):
        raise ValueError("Use one of A B C D and spin -1, 0 or 1")
    return pose(front, phase(row) + spin)

def observe(h, row):
    return (h + (phase(row) - h + 1) % 3 - 1) % 9

def suggest(row, h):
    return row[1 + ((h + 1) // 3) % 3]

def flip(path):
    # F_k = C - 2 S_k. Keep the last gap too, for a direct difference.
    prefix = [(0, 0)]
    for dx, dy in path:
        x, y = prefix[-1]
        prefix.append((x + dx, y + dy))
    a,b = prefix[-1]
    return [(a-2*x,b-2*y) for x,y in prefix]

def recover(rows):
    return [tuple((x-y)//2 for x,y in zip(a,b,strict=True))
            for a,b in zip(rows,rows[1:])]

def edges(phases):
    tri = [(0,0), (1,0), (1,1)]
    return [(tri[b][0]-tri[a][0],tri[b][1]-tri[a][1])
            for a,b in zip(phases,phases[1:])]

STRIDE=3**15

@lru_cache(maxsize=12)
def table(row):
    """All possible vectors of last read phases given this final pose."""
    codes=set()
    for order in permutations(row[1:]):
        for values in product(range(3),repeat=3):
            last=[0]*16
            for p,q in zip((*order,row[0]),(*values,phase(row))):
                bit=1<<PORTS.index(p)
                for m in range(1,16):
                    if m&bit: last[m]=q
            codes.add(tuple(last))
    items=sorted(codes)
    return items,{v:i for i,v in enumerate(items)}

def pack(row,hs):
    high=table(row)[1][tuple(h%3 for h in hs)]
    return high*STRIDE+sum((h//3)*3**i for i,h in enumerate(hs[1:]))

def unpack(row,code):
    high,k=divmod(code,STRIDE)
    last=table(row)[0][high]
    return [0]+[last[m]+3*(k//3**(m-1)%3) for m in range(1,16)]

def advance(old,new,code):
    bit=1<<PORTS.index(new[0])
    hs=unpack(old,code)
    return pack(new,[observe(h,new) if m&bit else h for m,h in enumerate(hs)])
