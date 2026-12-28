"""CLM v13.5: align MO reported version with official zh_CN manifest (v9).

Based on v13.4. Only change: Project-Id-Version 13 -> 9 in the MO header
string (resource 1, translation entry 0), following Ricky Xu's v12 fix:
the Pebble phone app auto-replaces an installed zh_CN pack whose reported
version differs from the official manifest. Language stays zh_CN, Name
stays CLM简体中文, fonts and all other translations are byte-identical.
"""
import hashlib
import os
import struct

SRC = os.path.expanduser("~/workspace/your_files/Pebble_简体中文-CLM-v13.4.pbl")
OUT = os.path.expanduser("~/workspace/your_files/Pebble_简体中文-CLM-v13.5.pbl")
BASE = 4108  # pbpack header size (12 + 21*16 table + padding to 4108)

# STM32 CRC-32 (Pebble pbpack variant), same as build_v13_4.py
TABLE = []
for i in range(256):
    c = i << 24
    for _ in range(8):
        c = ((c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if c & 0x80000000 else (c << 1) & 0xFFFFFFFF
    TABLE.append(c)


def crc(data):
    if len(data) % 4:
        data += b"\0" * (4 - len(data) % 4)
    data = b"".join(data[i:i + 4][::-1] for i in range(0, len(data), 4))
    c = 0xFFFFFFFF
    for byte in data:
        c = ((c << 8) & 0xFFFFFFFF) ^ TABLE[((c >> 24) ^ byte) & 0xFF]
    return c


def parse(d):
    n, total_crc, _ = struct.unpack("<III", d[:12])
    res = {}
    for i in range(n):
        rid, off, size, c = struct.unpack("<IIII", d[12 + i * 16:28 + i * 16])
        res[rid] = (off, size, c)
    return n, total_crc, res


def blob(d, res, rid):
    off, size, _ = res[rid]
    return bytes(d[BASE + off:BASE + off + size])


d = open(SRC, "rb").read()
n, total_crc, res = parse(d)
assert n == 21

# --- rebuild MO translation pool with only the header version changed ---
b1 = bytearray(blob(d, res, 1))
magic, rev, num, orig_off, trans_off = struct.unpack("<IIIII", b1[:20])
assert magic == 0x950412DE and num == 956
orig = [struct.unpack("<II", b1[orig_off + i * 8:orig_off + i * 8 + 8]) for i in range(num)]
trans = [struct.unpack("<II", b1[trans_off + i * 8:trans_off + i * 8 + 8]) for i in range(num)]
orig_strs = [bytes(b1[o:o + ln]) for ln, o in orig]
trans_strs = [bytes(b1[o:o + ln]) for ln, o in trans]

header = trans_strs[0].decode()
assert "Project-Id-Version: 13\n" in header, header
assert "Language: zh_CN\n" in header and "Name: CLM简体中文\n" in header
new_header = header.replace("Project-Id-Version: 13\n", "Project-Id-Version: 9\n")
print(new_header)
trans_strs[0] = new_header.encode()

start = trans[0][1]
pool = bytearray()
new_trans = []
for s in trans_strs:
    new_trans.append((len(s), start + len(pool)))
    pool += s + b"\0"
while (start + len(pool)) % 4:
    pool += b"\0"
b1 = b1[:start] + pool
for i, (ln, off) in enumerate(new_trans):
    struct.pack_into("<II", b1, trans_off + i * 8, ln, off)

# --- reassemble pack, fonts untouched ---
blobs = {1: bytes(b1)}
for rid in range(2, 12):
    blobs[rid] = blob(d, res, rid)
data = bytearray()
offsets = {}
for rid in range(1, 12):
    offsets[rid] = len(data)
    data += blobs[rid]
offsets[19] = offsets[6]
total = len(data)

header_bytes = bytearray(d[:BASE])
struct.pack_into("<I", header_bytes, 4, crc(bytes(data)))
for i in range(n):
    rid = i + 1
    if rid in blobs:
        struct.pack_into("<IIII", header_bytes, 12 + i * 16,
                         rid, offsets[rid], len(blobs[rid]), crc(blobs[rid]))
    elif rid == 19:
        struct.pack_into("<IIII", header_bytes, 12 + i * 16,
                         19, offsets[19], len(blobs[6]), crc(blobs[6]))
    else:
        struct.pack_into("<IIII", header_bytes, 12 + i * 16, rid, total, 0, 0xFFFFFFFF)

out = bytes(header_bytes) + bytes(data)
open(OUT, "wb").write(out)
print(OUT, len(out), "sha256", hashlib.sha256(out).hexdigest())

# --- offline verification of the written file ---
v = open(OUT, "rb").read()
vn, vcrc, vres = parse(v)
assert vn == 21 and len(v) == BASE + total
assert crc(v[BASE:]) == vcrc, "total CRC mismatch"
for rid, (off, size, c) in vres.items():
    if size:
        assert crc(v[BASE + off:BASE + off + size]) == c, f"resource {rid} CRC mismatch"
print("total CRC ok:", hex(vcrc), "| per-resource CRC all ok")

# diff vs v13.4: fonts byte-identical, MO strings identical except header
for rid in list(range(2, 12)) + [19]:
    assert blob(v, vres, rid) == blob(d, res, rid), f"font resource {rid} changed"
vb1 = blob(v, vres, 1)
vtrans = [struct.unpack("<II", vb1[trans_off + i * 8:trans_off + i * 8 + 8]) for i in range(num)]
vorig = [struct.unpack("<II", vb1[orig_off + i * 8:orig_off + i * 8 + 8]) for i in range(num)]
assert [bytes(vb1[o:o + ln]) for ln, o in vorig] == orig_strs
vtrans_strs = [bytes(vb1[o:o + ln]) for ln, o in vtrans]
assert vtrans_strs[0].decode() == new_header
old_trans_strs = [bytes(blob(d, res, 1)[o:o + ln]) for ln, o in trans]
assert vtrans_strs[1:] == old_trans_strs[1:], "non-header translation changed"
print(f"fonts 2-11/19 byte-identical; {num} orig + {num - 1} trans strings identical, header only diff")
print("size old/new:", len(d), len(v))
