import bpy

import numpy as np
_cache={}
def update_skin():
 obj=bpy.data.objects['Body'];body=obj.data.materials[0].node_tree.nodes['SolidPreview'];tone=tuple(obj['Цвет · Кожа'])
 if _cache.get('tone')==tone and body.image.name=='BodyLive':return .25
 if 'body' not in _cache:
  buf=np.empty((1024,1024,4),'f');bpy.data.images['Skin0.png'].pixels.foreach_get(buf.ravel());_cache['body']=buf
  h=np.empty_like(buf);bpy.data.images['Highlight.png'].pixels.foreach_get(h.ravel());ix=np.where(h[:,:,0]>0);_cache['white']=(ix,h[:,:,0][ix][:,None])
 ratio=np.array(tone,'f')/np.array([.8796224,.7835378,.7758222],'f')
 b=_cache['body'].copy();b[:,:,:3]*=ratio;ix,w=_cache['white'];c=b[:,:,:3];c[ix]+=(1-c[ix])*w;np.clip(b,0,1,out=b)
 im=bpy.data.images.get('BodyLive') or bpy.data.images.new('BodyLive',1024,1024,alpha=True);im.pixels.foreach_set(b.ravel());im.update();body.image=im
 _cache['tone']=tone
 return .2
def restore_skin(*args):
 bpy.data.objects['Body'].data.materials[0].node_tree.nodes['SolidPreview'].image=bpy.data.images['Skin0.png']
 _cache.pop('tone',None)
bpy.app.handlers.save_pre.append(restore_skin)
bpy.app.timers.register(update_skin,first_interval=.4)
