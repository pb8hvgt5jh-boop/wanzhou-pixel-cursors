from pathlib import Path
import struct,hashlib,zipfile,json,io
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parent;P=R/'Wanzhou-Pixel-Polished-Cursors'
variants={'Multi':(32,48,64),'Single48':(48,),'Single32':(32,),'Single64':(64,),'Single96':(96,)}
def read_cur(b,allowed):
 a,t,n=struct.unpack_from('<HHH',b);assert (a,t,n)==(0,2,len(allowed))
 end=6+16*n;out={}
 for i,w in enumerate(allowed):
  d,h,co,re,x,y,z,o=struct.unpack_from('<BBBBHHII',b,6+i*16)
  assert (d,h,co,re,o)==(w,w,0,0,end) and 0<=x<w and 0<=y<w
  header=struct.unpack_from('<IiiHHIIiiII',b,o);assert header[:6]==(40,w,2*w,1,32,0)
  stride=((w+31)//32)*4;assert z==40+4*w*w+stride*w
  pix=b[o+40:o+40+4*w*w];mask=b[o+40+4*w*w:o+z]
  im=Image.frombytes('RGBA',(w,w),pix,'raw','BGRA').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
  alpha=im.getchannel('A');assert alpha.getextrema()==(0,255) and set(alpha.tobytes())=={0,255}
  assert alpha.getpixel((x,y))==255,(w,x,y)
  for yy in range(w):
   for xx in range(w):
    assert ((mask[yy*stride+xx//8]>>(7-xx%8))&1)==(pix[(yy*w+xx)*4+3]==0)
  out[w]=(x,y,b[o:o+z],im);end=o+z
 assert end==len(b);return out
def chunks(b):
 i=0
 while i<len(b):
  assert i+8<=len(b)
  k=b[i:i+4];z=struct.unpack_from('<I',b,i+4)[0];assert i+8+z<=len(b)
  yield k,b[i+8:i+8+z];i+=8+z+(z%2)
 assert i==len(b)
def readani(b,sz):
 assert b[:4]==b'RIFF' and b[8:12]==b'ACON' and struct.unpack_from('<I',b,4)[0]==len(b)-8
 d=dict(chunks(b[12:]))
 h,n,s,cx,cy,bit,planes,j,flags=struct.unpack('<9I',d[b'anih'])
 assert (h,cx,cy,bit,planes,flags)==(36,0,0,0,0,3) and n==s
 rates=struct.unpack('<'+'I'*n,d[b'rate']);assert all(rates)
 assert struct.unpack('<'+'I'*n,d[b'seq '])==tuple(range(n))
 assert d[b'LIST'][:4]==b'fram'
 fs=list(chunks(d[b'LIST'][4:]));assert len(fs)==n
 out=[]
 for k,c in fs:assert k==b'icon';out.append(read_cur(c,sz))
 assert len(set(hashlib.sha256(c).hexdigest() for k,c in fs))>1
 for w in sz:assert len(set(f[w][:2] for f in out))==1
 return out,rates
report={}
for f in sorted((P/'Cursors').glob('*.cur')):
 static=read_cur(f.read_bytes(),variants['Multi'])
 anim,rates=readani((P/'Multi'/f.with_suffix('.ani').name).read_bytes(),variants['Multi'])
 for w in variants['Multi']:assert static[w][:3]==anim[0][w][:3]
 for variant,sz in variants.items():
  af=P/variant/f.with_suffix('.ani').name;frames,rt=readani(af.read_bytes(),sz);assert rt==rates
  for i,a in enumerate(frames):
   for w in sz:
    if w==96:
     assert a[w][:2]==tuple(v*2 for v in anim[i][48][:2])
     assert a[w][3].tobytes()==anim[i][48][3].resize((96,96),Image.Resampling.NEAREST).tobytes()
    else:assert a[w][:3]==anim[i][w][:3]
  report[f'{variant}/{af.name}']={'sizes':sz,'frames':len(frames),'duration_s':round(sum(rt)/60,3),'hotspots':{w:frames[0][w][:2] for w in sz},'distinct_48_or_native':len({tuple(hashlib.sha256(x[w][2]).hexdigest() for w in sz) for x in frames})}
assert len(report)==85
(P/'Validation.json').write_text(json.dumps({'checks':report,'native_windows_validation':'Installer tests on actual Windows before changes'},indent=2))
zip=R/'Wanzhou-Pixel-Cursors-v4-Polished.zip'
with zipfile.ZipFile(zip,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for f in sorted(P.rglob('*')):
  if f.is_file():z.write(f,f.relative_to(R))
with zipfile.ZipFile(zip) as z:assert z.testzip() is None and sum(x.endswith('.ani') for x in z.namelist())==85 and sum(x.endswith('.cur') for x in z.namelist())==17
print('All 17 roles, 85 ANI variants and archive validated:',zip.stat().st_size)
