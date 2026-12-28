import numpy as np
_cache={}
def skin_rgb(prefix,tone,detail=1.):
 # All mask channels are linear scalar fields. Artwork is straight-alpha sRGB.
 def pixels(suffix):
  im=bpy.data.images[prefix+suffix+'.png'];arr=np.empty((1024,1024,4),'f');im.pixels.foreach_get(arr.ravel());return arr
 key='fields'+prefix
 if key not in _cache:_cache[key]=(pixels('LightMasks'),pixels('AccentMasks'),pixels('Art'))
 light,paint,art=_cache[key];shadow,illum,grain=light[:,:,:3].transpose(2,0,1)
 strength=np.maximum(0,1-shadow+illum/8+(grain-128/255)*.5*detail)
 color=np.asarray(tone,'f');base=np.where(color<=.0031308,color*12.92,1.055*color**(1/2.4)-.055)
 out=np.ones_like(light);rgb=out[:,:,:3];rgb[:]=base*strength[:,:,None]
 rgb[:,:,0]+=(paint[:,:,0]-paint[:,:,1])*.5;rgb[:,:,2]+=(paint[:,:,2]-128/255)*.5*detail
 rgb+=(art[:,:,:3]-rgb)*art[:,:,3:4]
 return out

def update_skin():
 obj=bpy.data.objects['Body'];body=obj.data.materials[0].node_tree.nodes['SolidPreview'];tone=tuple(obj['Цвет · Кожа'])
 if _cache.get('tone')==tone and body.image.name=='BodyLive':return .25
 if 'white' not in _cache:
  h=np.empty((1024,1024,4),'f');bpy.data.images['Highlight.png'].pixels.foreach_get(h.ravel());ix=np.where(h[:,:,0]>0);_cache['white']=(ix,h[:,:,0][ix][:,None])
 b=skin_rgb('Body',tone);ix,w=_cache['white'];c=b[:,:,:3];c[ix]+=(1-c[ix])*w;np.clip(b,0,1,out=b)
 im=bpy.data.images.get('BodyLive') or bpy.data.images.new('BodyLive',1024,1024,alpha=True);im.pixels.foreach_set(b.ravel());im.update();body.image=im
 _cache['tone']=tone
 return .2
def restore_skin(*args):
 bpy.data.objects['Body'].data.materials[0].node_tree.nodes['SolidPreview'].image=bpy.data.images['BodySolid.png']
 _cache.pop('tone',None)
bpy.app.handlers.save_pre.append(restore_skin)
bpy.app.timers.register(update_skin,first_interval=.4)
