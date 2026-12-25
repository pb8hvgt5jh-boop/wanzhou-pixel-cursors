from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from scipy import ndimage
import struct,math,hashlib,zipfile,json,shutil
R=Path(__file__).resolve().parent;P=R/'Wanzhou-Pixel-Polished-Cursors';P.mkdir(exist_ok=True)
sources=[R/'assets'/f'pose-sheet-{i}.png' for i in (1,2,3)]
poses=[['idle','blink','wave','think','hop','run1'],['run2','left','wave2','sit','pout','smile'],['halfblink','breath','wavehalf','wavemid','runpass','crouch']]
sprites={}
for src,names in zip(sources,poses):
 im=Image.open(src).convert('RGBA')
 arr=np.array(im);labels,n=ndimage.label(arr[:,:,3]>=155,structure=np.ones((3,3)))
 sizes=np.bincount(labels.ravel())
 comps=ndimage.find_objects(labels)
 chosen=[]
 for i in np.argsort(sizes[1:])[-18:]+1:
  yy,xx=comps[i-1]
  chosen.append((float((yy.start+yy.stop)/2),float((xx.start+xx.stop)/2),i,(xx.start,yy.start,xx.stop,yy.stop)))
 chosen.sort()
 for row,k in enumerate('ABC'):
  group=sorted(chosen[row*6:(row+1)*6],key=lambda z:z[1])
  for col,(_,_,i,b) in enumerate(group):
   x1,y1,x2,y2=b;aa=arr[y1:y2,x1:x2].copy()
   # preserve the generated artwork, retain only the isolated main sprite;
   # convert antialiased transparency to hard native pixel alpha.
   aa[:,:,3]=np.where(labels[y1:y2,x1:x2]==i,255,0)
   sprites[k,names[col]]=Image.fromarray(aa,'RGBA')
assert len(sprites)==54
palette={'A':('#f5cb66','#9edcff'),'B':('#f69abf','#d4a4ed'),'C':('#8cbdff','#ffe29d')}
names={'A':'艾尔妲','B':'林德薇恩','C':'德蕾琪娜'}
# every pose, y displacement in native 48px logical canvas, time in 1/60 sec, effect.
def step(p,y=0,t=8,e='',dx=0):return (p,y,t,e,dx)
# Careful timing: idle uses a held pose and brief blink; dynamic motion uses
# 3–5 jiffy beats (12–20 fps), with in-betweens and easing rather than frame duplication.
idle=[step('idle',0,24),step('breath',0,15),step('breath',-1,8),step('breath',0,10),step('idle',0,12),step('halfblink',0,3),step('blink',0,4),step('halfblink',0,3),step('idle',0,24)]
think=[step('think',0,17),step('think',-2,8),step('think',-2,6),step('think',0,13),step('think',0,16)]
run=[step('run1',0,4),step('runpass',-1,4),step('run2',-2,4),step('runpass',-1,4),step('run1',0,4),step('runpass',-1,4),step('run2',-2,4),step('runpass',-1,4)]
left=[step('left',0,4,'',0),step('left',-1,4,'',-1),step('left',-2,4,'',0),step('left',-1,4,'',1),step('left',0,4,'',0),step('left',-1,4,'',-1),step('left',-2,4,'',0),step('left',-1,4,'',1)]
hop=[step('idle',0,16),step('wavehalf',1,4),step('crouch',0,4),step('hop',-1,3),step('hop',-3,3),step('hop',-5,3),step('hop',-5,4),step('hop',-3,3),step('hop',-1,3),step('crouch',0,4),step('wavehalf',1,4),step('idle',0,16)]
wave=[step('idle',0,14),step('wavehalf',0,6),step('wavemid',0,5),step('wave',0,5,'heart1'),step('wave2',0,5,'heart2'),step('wavemid',0,5,'heart3'),step('wave',0,5,'heart4'),step('wave2',0,5),step('wavemid',0,5),step('wavehalf',0,5),step('idle',0,17)]
wait=[step('sit',0,6,'dot0'),step('sit',0,6,'dot1'),step('sit',0,6,'dot1'),step('sit',-1,6,'dot2'),step('sit',-1,6,'dot2'),step('sit',0,6,'dot3'),step('sit',0,6,'dot3'),step('sit',0,6,'dot0')]
pout=[step('pout',0,12),step('pout',0,4,'',-1),step('pout',0,4,'',1),step('pout',0,4,'',-1),step('pout',0,4,'',0),step('blink',0,7),step('halfblink',0,4),step('idle',0,20),step('halfblink',0,4),step('pout',0,8)]
roles=[
 ('Arrow','A','arrow','普通选择','呼吸 · 自然眨眼',idle),
 ('Help','B','help','帮助选择','歪头 · 思考',think),
 ('AppStarting','B','app','后台运行','小跑 · 加载',run),
 ('Wait','C','wait','忙碌等待','坐等 · 沙漏',wait),
 ('Crosshair','A','cross','精确选择','稳住 · 审视',think),
 ('IBeam','A','text','文本选择','轻呼吸 · 专注',think),
 ('NWPen','B','pen','手写输入','思考 · 灵感',[step('think',0,18),step('think',-1,6),step('wavehalf',0,6),step('smile',0,9,'star1'),step('smile',0,7,'star2'),step('wavehalf',0,5),step('think',0,18)]),
 ('No','C','no','不可用','委屈 · 轻摇头',pout),
 ('SizeNS','A','ns','垂直调整','蓄力 · 轻跳',hop),
 ('SizeWE','B','we','水平调整','轻盈小步',left),
 ('SizeNWSE','C','nwse','斜向 ↘','向右小跑',run),
 ('SizeNESW','C','nesw','斜向 ↗','向左小跑',left),
 ('SizeAll','A','all','移动','循环保形步态',run),
 ('UpArrow','B','up','候选选择','开心轻跃',hop),
 ('Hand','B','hand','链接选择','挥手过渡 · 爱心',wave),
 ('Pin','C','pin','位置选择','轻跃定位',hop),
 ('Person','C','person','人员选择','招手 · 微笑',wave),
]
# Actual cursor canvases are 32/48/64 pixels. No smooth resizing is used;
# glyphs and sprites stay sharp, with a tight top-left hotspot.
INK='#292334';WHITE='#fff8eb';RED='#eb5c79'
def drawglyph(im,g,k,j):
 d=ImageDraw.Draw(im);c=palette[k][0]
 def line(seq,fill=WHITE,w=1):d.line(seq,fill=INK,width=w+2);d.line(seq,fill=fill,width=w)
 def poly(seq,fill=WHITE):d.polygon(seq,fill=fill,outline=INK,width=1)
 def hour(x,y,phase):
  # Hourglass has a real narrowing waist instead of a box.
  poly([(x,y),(x+10,y),(x+10,y+2),(x+7,y+5),(x+6,y+6),(x+10,y+10),(x+10,y+12),(x,y+12),(x,y+10),(x+4,y+6),(x+4,y+5),(x,y+2)],WHITE)
  d.line([(x+1,y+1),(x+9,y+1)],fill=c,width=1)
  d.line([(x+1,y+11),(x+9,y+11)],fill=c,width=1)
  if phase%8<4:d.line([(x+3,y+3),(x+7,y+3)],fill='#e6b34e',width=1)
  if phase%8<2:d.point((x+5,y+4),fill='#e6b34e')
  d.point((x+5,y+5+phase%4),fill='#e6b34e')
  d.line([(x+3,y+10),(x+7,y+10)],fill='#e6b34e',width=1)
  if phase%8>=4:d.line([(x+4,y+9),(x+6,y+9)],fill='#e6b34e',width=1)
 if g in ('arrow','help','app'):
  poly([(2,2),(2,16),(6,12),(10,17),(12,15),(9,10),(14,10)],c)
  d.line([(3,4),(3,13),(6,10)],fill=WHITE,width=1)
  d.line([(8,12),(10,15)],fill=palette[k][1],width=1)
  if g=='help':
   line([(16,4),(17,2),(20,2),(22,4),(21,6),(18,8),(18,10)],c,2);d.point((18,13),fill=INK)
  if g=='app':hour(3,22,j)
  return 2,2
 if g=='wait':
  hour(2,2,j);return 7,8
 if g=='cross':
  line([(7,6),(7,12)],c);line([(7,18),(7,24)],c)
  line([(0,15),(4,15)],c);line([(10,15),(14,15)],c);d.rectangle((6,14,8,16),fill=c,outline=INK);return 7,15
 if g=='text':
  line([(3,6),(11,6)],WHITE);line([(7,6),(7,30)],WHITE);line([(3,30),(11,30)],WHITE);return 7,18
 if g=='pen':
  poly([(2,27),(5,19),(14,10),(18,14),(9,23)],WHITE);poly([(2,27),(4,22),(7,25)],c);return 2,27
 if g=='no':
  d.ellipse((1,4,14,17),fill=INK);d.ellipse((3,6,12,15),fill=WHITE);line([(4,14),(11,7)],RED,2);return 7,10
 if g=='hand':
  poly([(5,2),(8,2),(8,11),(10,8),(12,10),(14,10),(15,13),(14,19),(12,23),(6,23),(3,18),(1,14),(3,12),(5,14)],WHITE);return 6,2
 if g=='up':
  poly([(7,2),(0,13),(4,13),(4,23),(10,23),(10,13),(14,13)],c);return 7,2
 if g=='pin':
  d.ellipse((1,2,13,14),fill=c,outline=INK,width=1);poly([(3,10),(7,21),(11,10)],c);d.ellipse((5,6,9,10),fill=WHITE,outline=INK);return 7,20
 if g=='person':
  d.ellipse((3,2,12,11),fill=c,outline=INK);d.rounded_rectangle((1,12,14,22),radius=3,fill=c,outline=INK);return 7,3
 x,y=7,16
 ang={'ns':[90,270],'we':[0,180],'nwse':[45,225],'nesw':[-45,135],'all':[0,90,180,270]}[g]
 for a in ang:
  dx,dy=math.cos(math.radians(a)),math.sin(math.radians(a));ex,ey=round(x+6*dx),round(y+6*dy)
  line([(x,y),(ex,ey)],WHITE)
  poly([(ex,ey),(round(ex-4*dx+3*dy),round(ey-4*dy-3*dx)),(round(ex-4*dx-3*dy),round(ey-4*dy+3*dx))],c)
 return x,y
def effect(im,e,j,k):
 d=ImageDraw.Draw(im);c=palette[k][1]
 if e.startswith('heart'):
  stage=int(e[-1]);x=38;y=7-stage
  d.polygon([(x,y),(x+2,y-2),(x+4,y),(x+6,y-2),(x+8,y),(x+8,y+2),(x+4,y+6),(x,y+2)],fill='#fa9ec8',outline=INK)
  d.point((x+2,y),fill='#fff2fa')
 elif e.startswith('star'):
  stage=int(e[-1]);x=42;y=8-stage*2
  d.polygon([(x,y-4),(x+1,y-1),(x+4,y),(x+1,y+1),(x,y+4),(x-1,y+1),(x-4,y),(x-1,y-1)],fill=c,outline=INK)
 elif e.startswith('dot'):
  n=int(e[-1])
  for i in range(n):
   d.rectangle((36+i*3,10,37+i*3,11),fill=palette[k][0],outline=INK)
def frame(role,j,size):
 name,k,g,zh,desc,steps=role;pose,dy,t,ef,dx=steps[j]
 # Re-rasterize individual sprite at actual cursor size with nearest-neighbor.
 # Keep native sprite height relative to its standing sprite, not per-pose stretching.
 ratio=size/48
 idle=sprites[k,'idle']
 baseH={'A':44,'B':42,'C':40}[k]
 s=baseH/idle.height*ratio
 raw=sprites[k,pose]
 rw=max(1,round(raw.width*s));rh=max(1,round(raw.height*s))
 art=raw.resize((rw,rh),Image.Resampling.NEAREST)
 im=Image.new('RGBA',(size,size))
 # At standard 32 px the character fills 26–28px. The functional glyph sits immediately beside/over hair.
 cx=round(((25.5 if g in ('arrow','app','help','wait','hand','pin','person','up') else 27)+dx)*ratio)
 bottom=round((47+dy)*ratio)
 x=cx-rw//2;y=max(0,bottom-rh)
 # constrain artwork to canvas, and preserve full body.
 x=max(0,min(size-rw,x));y=max(0,min(size-rh,y))
 im.alpha_composite(art,(x,y))
 # simple pixel glyphs authored on 48-grid, then nearest-neighbor rasterized.
 glyph=Image.new('RGBA',(48,48));hot=drawglyph(glyph,g,k,j);effect(glyph,ef,j,k)
 glyph=glyph.resize((size,size),Image.Resampling.NEAREST)
 im.alpha_composite(glyph)
 # rounding the logical marker to nearest opaque cursor pixel avoids DPI drift.
 hx,hy=hot;tx=hx*ratio;ty=hy*ratio;ga=glyph.getchannel('A')
 candidates=[(xx,yy) for xx in range(max(0,int(tx)-1),min(size,int(tx)+2)) for yy in range(max(0,int(ty)-1),min(size,int(ty)+2))]
 xh,yh=min(candidates,key=lambda q:(ga.getpixel(q)<150,(q[0]+.5-tx)**2+(q[1]+.5-ty)**2))
 return im,(xh,yh)
SIZES=(32,48,64,96)
def cur(frames,sizes):
 hotdata=[];blobs=[];offset=6+16*len(sizes)
 for n in sizes:
  im,h=frames[n];p=im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
  pix=p.tobytes('raw','BGRA');stride=((n+31)//32)*4;mask=bytearray(stride*n)
  alpha=p.getchannel('A').tobytes()
  for y in range(n):
   for x in range(n):
    if alpha[y*n+x]==0:mask[y*stride+x//8]|=128>>(x%8)
  data=struct.pack('<IiiHHIIiiII',40,n,n*2,1,32,0,len(pix)+len(mask),0,0,0,0)+pix+mask
  hotdata.append(struct.pack('<BBBBHHII',n,n,0,0,*h,len(data),offset));blobs.append(data);offset+=len(data)
 return struct.pack('<HHH',0,2,len(sizes))+b''.join(hotdata)+b''.join(blobs)
def chunk(k,b):return k+struct.pack('<I',len(b))+b+(b'\0' if len(b)%2 else b'')
def ani(fs,rate,sizes):
 n=len(fs);chunks=b''.join(chunk(b'icon',cur(f,sizes)) for f in fs)
 # Explicit linear playback sequence, 0 for the four reserved ANI fields.
 data=b'ACON'+chunk(b'anih',struct.pack('<9I',36,n,n,0,0,0,0,1,3))+chunk(b'rate',struct.pack('<'+'I'*n,*rate))+chunk(b'seq ',struct.pack('<'+'I'*n,*range(n)))+chunk(b'LIST',b'fram'+chunks)
 return b'RIFF'+struct.pack('<I',len(data))+data
modes={'Multi':(32,48,64),'Single48':(48,),'Single32':(32,),'Single64':(64,),'Single96':(96,)}
for d in ['Cursors',*modes]:(P/d).mkdir(exist_ok=True)
ALL={}
for role in roles:
 name,k,g,zh,desc,steps=role
 fs=[]
 for j in range(len(steps)):
  f={n:frame(role,j,n) for n in (32,48,64)}
  im,h=f[48];f[96]=(im.resize((96,96),Image.Resampling.NEAREST),tuple(v*2 for v in h))
  fs.append(f)
 # explicitly keep hotspot fixed across animation frames (glyph may animate).
 h={n:fs[0][n][1] for n in SIZES}
 for f in fs:
  for n in SIZES:f[n]=(f[n][0],h[n])
 rate=[x[2] for x in steps]
 sidx=0
 (P/'Cursors'/f'{name}.cur').write_bytes(cur(fs[sidx],modes['Multi']))
 for mode,sz in modes.items():(P/mode/f'{name}.ani').write_bytes(ani(fs,rate,sz))
 ALL[name]=(fs,rate)
# Design previews show actual cursor (1:1 at 48) plus nearest-neighbor 2x, no smoothing.
# Previews use Noto Sans CJK fonts (Linux default paths, overridable).
import os
FONT=os.getenv('CURSOR_FONT_REGULAR','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
BOLD=os.getenv('CURSOR_FONT_BOLD','/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
def font(s,b=False):return ImageFont.truetype(BOLD if b else FONT,s,index=2)
bg=Image.new('RGB',(1200,925),'#f7f5fc');d=ImageDraw.Draw(bg)
d.text((39,24),'挽昼  /  像素小人 V4',font=font(40,True),fill='#241d39')
d.text((42,87),'17 种状态 · 新增过渡帧 · 像素轮廓与紧凑热点 · 32 / 48 / 64 px',font=font(18),fill='#716986')
for i,k in enumerate('ABC'):
 x=42+i*373
 d.rounded_rectangle((x,125,x+350,195),radius=15,fill=['#f8e6c3','#f8dce9','#d9e8ff'][i])
 role=next(q for q in roles if q[1]==k);im=ALL[role[0]][0][0][48][0]
 bg.paste(im,(x+12,136),im);d.text((x+76,143),names[k],font=font(23,True),fill='#2b233a')
for i,role in enumerate(roles):
 name,k,g,zh,desc,steps=role;x=42+i%6*187;y=215+i//6*218
 fill=['#fceddf','#fbe5ee','#e1edff']['ABC'.index(k)]
 d.rounded_rectangle((x,y,x+172,y+202),radius=16,fill=fill,outline='#e7deef',width=1)
 rep={'Hand':3,'Person':3,'SizeNS':5,'Pin':5,'UpArrow':5,'NWPen':3}.get(name,0);icon=ALL[name][0][rep][48][0]
 # Main visual at 2x, actual 48 at lower-right.
 big=icon.resize((96,96),Image.Resampling.NEAREST)
 bg.paste(big,(x+15,y+5),big)
 bg.paste(icon,(x+110,y+67),icon)
 d.text((x+12,y+115),zh,font=font(19,True),fill='#2b233a')
 d.text((x+12,y+150),desc,font=font(15),fill='#695777')
 d.text((x+12,y+174),names[k],font=font(13),fill='#8c7699')
d.text((43,878),'右下角为 48 px 原尺寸；主图为 2 倍最近邻放大。实际指针大小受 Windows 设置影响。',font=font(16),fill='#716986')
bg.save(R/'Wanzhou-Pixel-Polished-Preview.png');bg.save(P/'Preview.png')
# separate movie-like animated GIF, with same cursor hotspot and action state context.
subset=['Arrow','Hand','IBeam','Wait','AppStarting','No']
def select(name,t):
 frames,r=ALL[name];tt=t%sum(r);i=0
 while tt>=r[i]:tt-=r[i];i+=1
 return frames[i][48][0]
gif=[]
for t in range(100):
 pg=Image.new('RGB',(900,475),'#f7f5fc');dd=ImageDraw.Draw(pg)
 dd.text((25,15),'挽昼像素光标  ·  V4 动态',font=font(30,True),fill='#30253e')
 dd.text((27,67),'更多过渡姿态 · 待机呼吸与眨眼 · 小跑、挥手和轻跃',font=font(16),fill='#716986')
 role=next(r for r in roles if r[0]==subset[(t//16)%len(subset)])
 name,k,g,zh,desc,steps=role
 dd.rounded_rectangle((24,107,327,447),radius=22,fill=['#faedda','#fce2ee','#e2ecff']['ABC'.index(k)])
 dd.text((43,122),zh,font=font(24,True),fill='#2f263e')
 now=select(name,t*3);large=now.resize((192,192),Image.Resampling.NEAREST);pg.paste(large,(78,173),large)
 pg.paste(now,(251,357),now);dd.text((44,401),names[k]+' · '+desc,font=font(17),fill='#685472')
 for j,n in enumerate(subset):
  ro=next(r for r in roles if r[0]==n);x=343+j%3*180;y=107+j//3*174
  dd.rounded_rectangle((x,y,x+169,y+161),radius=13,fill=['#faedda','#fce2ee','#e2ecff']['ABC'.index(ro[1])])
  im=select(n,t*3).resize((96,96),Image.Resampling.NEAREST);pg.paste(im,(x+32,y+7),im)
  dd.text((x+11,y+110),ro[3],font=font(17,True),fill='#30253e')
  dd.text((x+11,y+137),ro[4],font=font(12),fill='#695777')
 gif.append(pg)
gif[0].save(R/'Wanzhou-Pixel-Polished-Motion.gif',save_all=True,append_images=gif[1:],duration=50,loop=0,optimize=True,disposal=2)
print('17 polished cursor roles and 5 compatibility variants created')
