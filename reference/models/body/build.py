from pathlib import Path as P
import json,shutil
from PIL import Image,ImageChops,ImageOps
T=P(__file__).resolve().parent/'Textures';S=T/'1 Source';M=T/'2 Masks';R=T/'3 Runtime'
for p in [S,M,R]:p.mkdir(exist_ok=True,parents=True)
alias=json.loads((S/'aliases.json').read_text())
def img(k):return Image.open(S/alias.get(k,k))
for p in S.rglob('*.png'):
 if 'Calibration' in p.parts or 'Module' in p.parts or 'Color ' in str(p):continue
 a=Image.open(p);q=M/'Alpha'/p.relative_to(S);q.parent.mkdir(exist_ok=True,parents=True)
 if 'A' in a.getbands():a.getchannel('A').save(q)
 elif a.mode=='L':a.save(q)
def mask(k):return Image.open(M/'Alpha'/alias.get(k,k))
a,b=[mask('C1/Nail/'+k+'/_mask.png') for k in ['Hand','Foot']];c=ImageChops.lighter(mask('Nipple/Left.png'),mask('Nipple/Right.png'));Image.merge('RGB',(a,b,c)).save(R/'Zones.png');Image.merge('RGB',(mask('Pussy&Anal/Pussy.png'),mask('Pussy&Anal/Anal.png'),mask('Mask/Skin.png'))).save(R/'Regions.png')
import sys
D=M/'Shading';D.mkdir(exist_ok=True);C=S/'Calibration'
if 'runtime' not in sys.argv:
 for k in ['Accents.png','Protection.png','Profile.json']:shutil.copyfile(C/k,D/k)
 for i in range(1,4):
  a=img('Base.png').getchannel('G')
  for name in [f'C{i}/Skin C{i}']+(['C3/Trans','C3/Skin C3 Trans'] if i==3 else [])+[f'C{i}/Detail']:
   alpha=mask(name+'.png')
   if 'Detail' in name:alpha=alpha.point(lambda x:round(x*[0,1,.4,.64][i]))
   a.paste(img(name+'.png').getchannel('G'),mask=alpha)
  a=ImageChops.subtract(ImageChops.add(a,Image.open(C/f'CorrectionLight{i}.png')),Image.open(C/f'CorrectionDark{i}.png'));ImageOps.invert(a).save(D/f'Shadow{i}.png')
  a.paste(img(f'C{i}/Flat.png').getchannel('G'),mask=mask(f'C{i}/Flat.png'));ImageOps.invert(a).save(D/f'Flat{i}.png')
for k in ['Shadow','Flat']:
 Image.merge('RGB',tuple(Image.open(D/f'{k}{i}.png') for i in range(1,4))).save(R/(k+'.png'))
pr=json.loads((D/'Profile.json').read_text());lut=Image.new('RGB',(256,3));lut.putdata([tuple(c) for row in pr['ramps'] for c in row]);lut.resize((256,768),Image.Resampling.NEAREST).save(R/'Ramp.png');a=Image.open(D/'Accents.png');a.putalpha(Image.open(D/'Protection.png'));a.save(R/'Accents.png')
# Module: three lossless scalar masks, plus the original 16 bit occlusion.
folder=M/'Module';folder.mkdir(exist_ok=True)
if 'runtime' not in sys.argv:
 r,g,b=Image.open(S/'Module/Dick.png').convert('RGB').split()
 ImageChops.subtract(Image.new('L',r.size,230),r).save(folder/'Shadow.png')
 ImageChops.subtract(r,g).save(folder/'Flush.png')
 ImageChops.subtract(g,b,1,8).save(folder/'Detail.png')
 shutil.copyfile(S/'Module/Dick_AO.png',folder/'AO.png')
shadow,flush,detail=[Image.open(folder/(k+'.png')).convert('L') for k in ['Shadow','Flush','Detail']]
Image.merge('RGB',(shadow,flush,detail)).save(R/'ModuleMasks.png');shutil.copyfile(folder/'AO.png',R/'Dick_AO.png')
# Static display cache only, rebuilt from masks.
r=ImageChops.subtract(Image.new('L',shadow.size,230),shadow);g=ImageChops.subtract(r,flush);b=ImageChops.subtract(g,detail,1,8);Image.merge('RGB',(r,g,b)).save(R/'Dick.png')

# Solid / generic FBX: independent display cache. Not an input to the skin shader.
from math import floor
lut=pr['ramps'][0];signal=ImageOps.invert(Image.open(R/'Shadow.png').getchannel('R'));base=Image.merge('RGB',tuple(signal.point([rgb[k] for rgb in lut]) for k in range(3)));ink=Image.open(R/'Accents.png')
def linear(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def srgb(x):return 12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055
# Blend only occupied runs in linear light.
table=[linear(i/255) for i in range(256)];src=ink.load();dst=base.load()
for y in range(4096):
 row=ink.crop((0,y,4096,y+1)).getbbox()
 if not row:continue
 for x in range(row[0],row[2]):
  v=src[x,y];w=v[3]/255
  if not w:continue
  dst[x,y]=v[:3] if w==1 else tuple(round(255*srgb(table[a]*(1-w)+table[b]*w)) for a,b in zip(dst[x,y],v))
from PIL import ImageMath
# Static export and fallback (not used by the shader).
folder=R/'Solid';folder.mkdir(exist_ok=True);area=(1225,354,2912,1722);source=signal.crop(area);target=ImageOps.invert(Image.open(R/'Flat.png').getchannel('R').crop(area));alpha=ink.getchannel('A').crop(area);rgb=ink.convert('RGB').crop(area)
for step in [10]:
 level=ImageMath.lambda_eval(lambda a: ((a['a']*(10-step)+a['b']*step+5)/10),a=source.convert('I'),b=target.convert('I')).convert('L');patch=Image.merge('RGB',tuple(level.point([rgb0[k] for rgb0 in lut]) for k in range(3)));obj=patch.load();rowalpha=alpha.load();pic=rgb.load();box=alpha.getbbox()
 if box:
  for y in range(box[1],box[3]):
   row=alpha.crop((0,y,alpha.width,y+1)).getbbox()
   if not row:continue
   for x in range(row[0],row[2]):
    w=rowalpha[x,y]/255
    if w:obj[x,y]=tuple(round(255*srgb(table[a]*(1-w)+table[b]*w)) for a,b in zip(obj[x,y],pic[x,y]))
 base.paste(patch,area);base.save(folder/f'Preview{step+1:03}.png')
