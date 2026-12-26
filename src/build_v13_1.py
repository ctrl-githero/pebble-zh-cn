import struct, collections, os
SRC="workspace/your_files/Pebble_简体中文-v13.pbl"
RICKY="workspace/proactivity/font-pack-compare/extracted/PebbleOS 汉化字体包/rickyxu/pebble-zh-CN-notosans-v10.pbl"
OUT="workspace/your_files/Pebble_简体中文-v13.1.pbl"
BASE=4108
TABLE=[]
for i in range(256):
 c=i<<24
 for _ in range(8): c=((c<<1)^0x04c11db7)&0xffffffff if c&0x80000000 else (c<<1)&0xffffffff
 TABLE.append(c)
def crc(data):
 if len(data)%4: data=data+b'\0'*(4-len(data)%4)
 data=b''.join(data[i:i+4][::-1] for i in range(0,len(data),4))
 crc=0xffffffff
 for byte in data: crc=((crc<<8)&0xffffffff)^TABLE[((crc>>24)^byte)&0xff]
 return crc
def load(p):
 d=open(p,'rb').read(); n,=struct.unpack('<I',d[:4]); res={}
 for i in range(n):
  id_,o,s,c=struct.unpack('<IIII',d[12+i*16:28+i*16]); res[id_]=(o,s,c)
 return d,res
def blob(d,res,rid):
 o,s,c=res[rid]; return bytearray(d[BASE+o:BASE+o+s])
def glyphs(b):
 ver,maxh,num,wild,hts,cpb,fis,feat=struct.unpack('<BBHHBBBB',b[:10])
 ooff=fis+hts*4; esz=cpb+(2 if feat&1 else 4); goff=ooff+num*esz
 g={}
 for i in range(num):
  e=b[ooff+i*esz:ooff+(i+1)*esz]
  cp=int.from_bytes(e[:cpb],'little'); go=int.from_bytes(e[cpb:],'little')
  if go:
   w,h,left,top,adv=struct.unpack('<BBbbb',b[goff+go:goff+go+5]); g[cp]=(w,h,left,top,adv,go)
 return g,goff,maxh
def bottom_mode(g):
 cjk=[v for cp,v in g.items() if 0x4e00<=cp<=0x9fff]
 return collections.Counter(v[3]+v[1] for v in cjk).most_common(1)[0][0]
d,res=load(SRC); rd,rres=load(RICKY)
blobs={}
deltas={}
for rid in range(2,12):
 b=blob(d,res,rid); g,goff,maxh=glyphs(b)
 rb=blob(rd,rres,rid); rg,_,_=glyphs(rb)
 delta=bottom_mode(rg)-bottom_mode(g); deltas[rid]=delta
 print(f"res{rid} maxh{maxh} v13 CJK bottom {bottom_mode(g)} Ricky {bottom_mode(rg)} delta {delta}")
 if delta:
  for go in set(v[5] for v in g.values()):
   pos=goff+go+3; val=struct.unpack('<b',b[pos:pos+1])[0]+delta
   assert -128<=val<128, (rid,go,val)
   b[pos]=struct.pack('<b',val)[0]
 blobs[rid]=bytes(b)
blobs[19]=blobs[6]; deltas[19]=deltas[6]
# translation
b=blob(d,res,1)
num,=struct.unpack('<I',b[8:12])
def entries(off): return [list(struct.unpack('<II',b[off+i*8:off+i*8+8])) for i in range(num)]
en=entries(28); zh=entries(7676)
def get(e): return bytes(b[e[1]:e[1]+e[0]]).decode()
changes={}
for i in range(num):
 if get(en[i])=="%a, %b %d": changes[i]="%a %m/%d"   # Sat 12/26, was 12月26日 周六 (overflow)
 if i==0: changes[i]=get(zh[i]).replace("Project-Id-Version: 12","Project-Id-Version: 13")
print("translation changes",[(i,get(en[i]),get(zh[i]),changes[i]) for i in changes])
# rebuild zh strings blob (starts at zh[0] offset, contiguous len+1 each, 4B pad at end)
zh_start=zh[0][1]
new_zh=bytearray(); new_entries=[]
for i in range(num):
 s=changes.get(i,get(zh[i])).encode()
 new_entries.append([len(s),zh_start+len(new_zh)])
 new_zh+=s+b'\0'
while (zh_start+len(new_zh))%4: new_zh+=b'\0'
b=b[:zh_start]+new_zh
for i,(ln,off) in enumerate(new_entries):
 struct.pack_into('<II',b,7676+i*8,ln,off)
blobs[1]=bytes(b)
# assemble data in resource order, shared 19 -> 6
order=[1,2,3,4,5,6,7,8,9,10,11]
data=bytearray(); offsets={}
for rid in order:
 offsets[rid]=len(data); data+=blobs[rid]
offsets[19]=offsets[6]
total=len(data)
header=bytearray(d[:BASE])
struct.pack_into('<I',header,4,crc(bytes(data)))
for i in range(len(res)):
 rid=i+1
 if rid in blobs:
  struct.pack_into('<IIII',header,12+i*16,rid,offsets[rid],len(blobs[rid]),crc(blobs[rid]))
 else:
  struct.pack_into('<IIII',header,12+i*16,rid,total,0,0xffffffff)
open(OUT,'wb').write(header+data)
print(OUT,os.path.getsize(OUT),'deltas',deltas)
