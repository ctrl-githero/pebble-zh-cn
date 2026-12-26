import struct,os,collections
SRC="workspace/your_files/Pebble_简体中文-v13.1.pbl"; OUT="workspace/your_files/Pebble_简体中文-v13.2.pbl"; BASE=4108
TABLE=[]
for i in range(256):
 c=i<<24
 for _ in range(8): c=((c<<1)^0x04c11db7)&0xffffffff if c&0x80000000 else (c<<1)&0xffffffff
 TABLE.append(c)
def crc(data):
 if len(data)%4: data+=b'\0'*(4-len(data)%4)
 data=b''.join(data[i:i+4][::-1] for i in range(0,len(data),4)); crc=0xffffffff
 for byte in data: crc=((crc<<8)&0xffffffff)^TABLE[((crc>>24)^byte)&0xff]
 return crc
d=open(SRC,'rb').read(); n,=struct.unpack('<I',d[:4]); res={}
for i in range(n):
 id_,o,s,c=struct.unpack('<IIII',d[12+i*16:28+i*16]); res[id_]=(o,s,c)
def blob(rid):
 o,s,c=res[rid]; return bytearray(d[BASE+o:BASE+o+s])
shifts={2:1,3:1,4:2,5:2,6:3,7:3,8:2,9:2,10:2,11:2}
blobs={}
for rid,delta in shifts.items():
 b=blob(rid); ver,maxh,num,wild,hts,cpb,fis,feat=struct.unpack('<BBHHBBBB',b[:10])
 ooff=fis+hts*4; esz=cpb+(2 if feat&1 else 4); goff=ooff+num*esz; offs=set()
 for i in range(num):
  e=b[ooff+i*esz:ooff+(i+1)*esz]; go=int.from_bytes(e[cpb:],'little')
  if go: offs.add(go)
 for go in offs:
  pos=goff+go+3; val=struct.unpack('<b',b[pos:pos+1])[0]+delta; assert -128<=val<128
  b[pos]=struct.pack('<b',val)[0]
 blobs[rid]=bytes(b); print(rid,'shift',delta,'glyphs',len(offs))
blobs[1]=bytes(blob(1)); blobs[19]=blobs[6]
order=[1,2,3,4,5,6,7,8,9,10,11]; data=bytearray(); offsets={}
for rid in order: offsets[rid]=len(data); data+=blobs[rid]
offsets[19]=offsets[6]; total=len(data); header=bytearray(d[:BASE])
struct.pack_into('<I',header,4,crc(bytes(data)))
for i in range(len(res)):
 rid=i+1
 if rid in blobs: struct.pack_into('<IIII',header,12+i*16,rid,offsets[rid],len(blobs[rid]),crc(blobs[rid]))
 else: struct.pack_into('<IIII',header,12+i*16,rid,total,0,0xffffffff)
open(OUT,'wb').write(header+data); print(OUT,os.path.getsize(OUT))
