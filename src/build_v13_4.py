import struct,os
SRC="workspace/your_files/Pebble_简体中文-CLM-v13.3.pbl"
OUT="workspace/your_files/Pebble_简体中文-CLM-v13.4.pbl"
BASE=4108
TABLE=[]
for i in range(256):
 c=i<<24
 for _ in range(8): c=((c<<1)^0x04c11db7)&0xffffffff if c&0x80000000 else (c<<1)&0xffffffff
 TABLE.append(c)
def crc(data):
 if len(data)%4: data+=b'\0'*(4-len(data)%4)
 data=b''.join(data[i:i+4][::-1] for i in range(0,len(data),4))
 c=0xffffffff
 for byte in data: c=((c<<8)&0xffffffff)^TABLE[((c>>24)^byte)&0xff]
 return c
d=open(SRC,'rb').read(); n,=struct.unpack('<I',d[:4]); res={}
for i in range(n):
 id_,o,s,c=struct.unpack('<IIII',d[12+i*16:28+i*16]); res[id_]=(o,s,c)
def blob(rid):
 o,s,c=res[rid]; return bytes(d[BASE+o:BASE+o+s])
b1=bytearray(blob(1)); num,=struct.unpack('<I',b1[8:12])
entries=[list(struct.unpack('<II',b1[7676+i*8:7676+i*8+8])) for i in range(num)]
start=entries[0][1]; new=bytearray(); ne=[]
for i in range(num):
 e=entries[i]; s=bytes(b1[e[1]:e[1]+e[0]]).decode()
 if i==0:
  s=s.replace("Project-Id-Version: CLM v13.3","Project-Id-Version: 13")
  assert "Name: CLM简体中文" in s and "Language: zh_CN" in s
  print(s)
 enc=s.encode(); ne.append([len(enc),start+len(new)]); new+=enc+b'\0'
while (start+len(new))%4: new+=b'\0'
b1=b1[:start]+new
for i,(ln,off) in enumerate(ne): struct.pack_into('<II',b1,7676+i*8,ln,off)
blobs={1:bytes(b1)}
for rid in range(2,12): blobs[rid]=blob(rid)
data=bytearray(); offsets={}
for rid in range(1,12):
 offsets[rid]=len(data); data+=blobs[rid]
offsets[19]=offsets[6]; total=len(data)
header=bytearray(d[:BASE]); struct.pack_into('<I',header,4,crc(bytes(data)))
for i in range(n):
 rid=i+1
 if rid in blobs: struct.pack_into('<IIII',header,12+i*16,rid,offsets[rid],len(blobs[rid]),crc(blobs[rid]))
 elif rid==19: struct.pack_into('<IIII',header,12+i*16,19,offsets[19],len(blobs[6]),crc(blobs[6]))
 else: struct.pack_into('<IIII',header,12+i*16,rid,total,0,0xffffffff)
open(OUT,'wb').write(header+data); print(OUT,os.path.getsize(OUT))
