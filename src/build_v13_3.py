import struct, os, math
from PIL import Image, ImageDraw, ImageFont

SRC = "workspace/your_files/Pebble_简体中文-v13.2.pbl"
OUT = "workspace/your_files/Pebble_简体中文-v13.3.pbl"
BASE = 4108
THR_OLD = 144   # v13/v13.1/v13.2 exact-reproduced threshold: ate thin verticals
THR_NEW = 116   # restores sample verticals (中做拟悦增捂朋) at 15px, counters stay open

TABLE = []
for i in range(256):
    c = i << 24
    for _ in range(8):
        c = ((c << 1) ^ 0x04c11db7) & 0xffffffff if c & 0x80000000 else (c << 1) & 0xffffffff
    TABLE.append(c)

def crc(data):
    if len(data) % 4:
        data += b'\0' * (4 - len(data) % 4)
    data = b''.join(data[i:i+4][::-1] for i in range(0, len(data), 4))
    crc = 0xffffffff
    for byte in data:
        crc = ((crc << 8) & 0xffffffff) ^ TABLE[((crc >> 24) ^ byte) & 0xff]
    return crc

def load(p):
    d = open(p, 'rb').read()
    n, = struct.unpack('<I', d[:4])
    res = {}
    for i in range(n):
        id_, o, s, c = struct.unpack('<IIII', d[12+i*16:28+i*16])
        res[id_] = (o, s, c)
    return d, res

def blob(d, res, rid):
    o, s, c = res[rid]
    return bytes(d[BASE+o:BASE+o+s])

FONTS = {}
def font(size, bold):
    if (size, bold) not in FONTS:
        path = '/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc' % ('Bold' if bold else 'Regular')
        FONTS[(size, bold)] = ImageFont.truetype(path, size, index=2)  # SC
    return FONTS[(size, bold)]

def render(cp, size, bold):
    """Return (pts_new, bbox_new, bbox_old) in canvas coords, anchor mm at (size,size)."""
    im = Image.new('L', (size*3, size*3), 0)
    ImageDraw.Draw(im).text((size, size), chr(cp), font=font(size, bold), fill=255, anchor='mm')
    px = im.load()
    pts_new, pts_old = [], []
    for y in range(im.height):
        for x in range(im.width):
            v = px[x, y]
            if v >= THR_NEW:
                pts_new.append((x, y))
                if v >= THR_OLD:
                    pts_old.append((x, y))
    def bbox(pts):
        if not pts:
            return None
        return (min(p[0] for p in pts), min(p[1] for p in pts),
                max(p[0] for p in pts), max(p[1] for p in pts))
    return pts_new, bbox(pts_new), bbox(pts_old)

d, res = load(SRC)
blobs = {1: blob(d, res, 1)}

for rid in range(2, 12):
    b = blob(d, res, rid)
    ver, maxh, num, wild, hts, cpb, fis, feat = struct.unpack('<BBHHBBBB', b[:10])
    ooff = fis + hts * 4
    esz = cpb + (2 if feat & 1 else 4)
    goff = ooff + num * esz
    entries = []
    for i in range(num):
        e = b[ooff+i*esz:ooff+(i+1)*esz]
        cp = int.from_bytes(e[:cpb], 'little')
        go = int.from_bytes(e[cpb:], 'little')
        entries.append((cp, go))
    bold = (rid % 2 == 1)
    records = {}   # record bytes -> offset in glyph area
    glyph_area = bytearray(4)  # original packs start glyph area with 4 zero bytes (offset 0 = missing)
    new_entries = []
    changed = 0
    for cp, go in entries:
        if not go:
            new_entries.append((cp, 0))
            continue
        w, h, left, top, adv = struct.unpack('<BBbbb', b[goff+go:goff+go+5])
        if w == 0 or h == 0:
            rec = b[goff+go:goff+go+5]
        else:
            pts, bb_new, bb_old = render(cp, maxh, bold)
            if bb_new is None or bb_old is None:
                # no ink at either threshold: keep original record verbatim
                rec_len = 5 + ((math.ceil(w*h/8) + 3) // 4) * 4
                rec = b[goff+go:goff+go+rec_len]
            else:
                nw = bb_new[2] - bb_new[0] + 1
                nh = bb_new[3] - bb_new[1] + 1
                nleft = left + (bb_new[0] - bb_old[0])
                ntop = top + (bb_new[1] - bb_old[1])
                assert 0 < nw < 256 and 0 < nh < 256, (rid, cp, nw, nh)
                assert -128 <= nleft < 128 and -128 <= ntop < 128, (rid, cp, nleft, ntop)
                bits = bytearray((nw * nh + 7) // 8)
                for (x, y) in pts:
                    i = (y - bb_new[1]) * nw + (x - bb_new[0])
                    bits[i // 8] |= 1 << (i % 8)
                while len(bits) % 4:
                    bits.append(0)
                rec = struct.pack('<BBbbb', nw, nh, nleft, ntop, adv) + bytes(bits)
                if (nw, nh) != (w, h):
                    changed += 1
        if rec not in records:
            records[rec] = len(glyph_area)
            glyph_area += rec
        new_entries.append((cp, records[rec]))
    out = bytearray(b[:goff])  # header + hash table + entries (offsets rewritten below)
    for i, (cp, go) in enumerate(new_entries):
        e = cp.to_bytes(cpb, 'little') + go.to_bytes(esz - cpb, 'little')
        out[ooff+i*esz:ooff+(i+1)*esz] = e
    out += glyph_area
    blobs[rid] = bytes(out)
    print(f"rid{rid} maxh{maxh} bold{bold} size {len(b)}->{len(out)} bbox-changed {changed}/{num}")

blobs[19] = blobs[6]
order = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
data = bytearray()
offsets = {}
for rid in order:
    offsets[rid] = len(data)
    data += blobs[rid]
offsets[19] = offsets[6]
total = len(data)
header = bytearray(d[:BASE])
struct.pack_into('<I', header, 4, crc(bytes(data)))
for i in range(len(res)):
    rid = i + 1
    if rid in blobs:
        struct.pack_into('<IIII', header, 12+i*16, rid, offsets[rid], len(blobs[rid]), crc(blobs[rid]))
    else:
        struct.pack_into('<IIII', header, 12+i*16, rid, total, 0, 0xffffffff)
open(OUT, 'wb').write(header + data)
print(OUT, os.path.getsize(OUT))
