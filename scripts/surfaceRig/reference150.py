"""Rebase the breast shape family to the original 150 cm attachment in Body."""
from pathlib import Path
import bpy,numpy as np,json,sys

def install(b,d):
 if b.get('BreastRest150'):return
 g=d['growth'];cfg=g['breastScale'];step=g['heightKeys'][0][1];f=1+step*cfg['rate'];keys=b.data.shape_keys.key_blocks
 W=np.zeros(len(b.data.vertices));side=W.copy()
 for ch,sign in zip(d['grab76'][:2],[1,-1]):
  ids=ch['w'][::2];W[ids]=ch['w'][1::2];side[ids]=sign
 w=np.clip(W/.78,0,1);w=w*w*(3-2*w);ix=np.where(w>0)[0];w=w[ix,None]
 # Undo the transverse factor at 150 cm. The prior attachment followed the
 # rib-cage centreline translation, not a dilation about the sternum.
 pivot=np.array([0.,cfg['center'][1]+.042,cfg['center'][2]]);shift=np.zeros((len(ix),3));shift[:,0]=side[ix]*step*.09230038/f
 arr=np.empty((len(W),3),'f');keys[0].data.foreach_get('co',arr.ravel());rest=arr[ix].copy();move=(rest-pivot)*(1/f-1)+shift
 height={k for k,v in g['heightKeys']}
 for key in keys:
  key.data.foreach_get('co',arr.ravel());arr[ix]+=w*(move if key.name in height else (arr[ix]-pivot)*(1/f-1)+shift);key.data.foreach_set('co',arr.ravel())
  if key==keys[0]:b.data.vertices.foreach_set('co',arr.ravel())
 # Ease the close morph at the sternum, pairing its small-size cancellation.
 close=keys['Грудь · Сведение'].data;undo=keys['↳ Авто · Грудь 3'].data;large=keys['Размер груди'].data
 for i in ix:
  x=side[i]*(large[i].co.x+close[i].co.x-keys[0].data[i].co.x)
  if x<.004:
   c=side[i]*(.004*np.exp((x-.004)/.004)-x);close[i].co.x+=c;undo[i].co.x-=c
 b.data.update();b['BreastRest150']=1
if __name__=='__main__':
 src=Path(sys.argv[-1]).resolve();bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False);b=bpy.data.objects['Body'];install(b,json.loads(b['BodySchema']));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(src),compress=True)
