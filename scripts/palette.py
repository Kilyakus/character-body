PALETTE_OWNER=True
# Shared palette v1
import bpy,json,functools
_SKIN='Цвет · Кожа'
_FACE_SKIN='Тон '+'кожи'
def _palette_id(name):
 return _SKIN if name in (_SKIN,_FACE_SKIN,'Цвет · Тон кожи') else name

def _hex(v):
 if isinstance(v,dict):v=v.get('color',v.get('value'))
 if isinstance(v,str):
  h=v.strip().lstrip('#').lower()
  if len(h)==6 and all(x in '0123456789abcdef' for x in h):return h
 if isinstance(v,(list,tuple)) and len(v)==3:
  return ''.join('%02x'%round(255*(12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055)) for x in (min(1,max(0,float(y))) for y in v))

def _linear(h):
 return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in (int(h[i:i+2],16)/255 for i in (0,2,4)))

@functools.lru_cache(maxsize=4)
def _palette_rows(body,face):
 rows={};props={};aliases={}
 for src,raw in [('Тело',body),('Лицо',face)]:
  if not raw:continue
  schema=json.loads(raw)
  for r in schema['controls']:
   if r.get('source') not in (None,'property') and not r.get('appearance'):continue
   name=r['name'];props[name]=r
   if r.get('type')!='color' and not r.get('appearance'):continue
   key=r.get('sharedKey') or _palette_id(name);aliases[name]=key
   group=r.get('paletteGroup') or r.get('group') or src
   if key==_SKIN:group='Основное'
   elif src=='Тело':group='Тело'
   elif group in ('Радужка и белки','Кожа и радужки','Белки глаз'):group='Глаза'
   elif group=='Зубы и язык':group='Полость рта'
   elif group=='Свет и рельеф':group='Эффекты'
   elif group in ('Цвет и детали','Кожа и материалы'):group='Лицо и макияж'
   entry=rows.setdefault(key,[name,group,r,[]]);values=list(r.get('presets') or [])
   if key==_SKIN:values+=schema.get('skinPalette',[])
   for value in values:
    h=_hex(value)
    if h and h not in entry[3]:entry[3].append(h)
 return rows,props

def palette_data(obj):return _palette_rows(obj.get('BodySchema',''),obj.get('FaceSchema',''))

def palette_groups(obj):
 rows,props=palette_data(obj);groups={};used=set()
 for key,(name,group,r,swatches) in rows.items():
  if name not in obj or r.get('type')!='color':continue
  base=name.removeprefix('Цвет · ');amount=None
  for candidate in (r.get('intensity'), 'Окраска · '+base,'Сила · '+base,base):
   if candidate and candidate!=name and candidate in obj and candidate not in used and props.get(candidate,{}).get('type')=='slider':
    amount=candidate;used.add(candidate);break
  groups.setdefault(group,[]).append((name,amount,swatches,r.get('label') or base))
 for name,group,r,_ in rows.values():
  if r.get('type')!='color' and name in obj and name not in used:groups.setdefault(group,[]).append((name,None,[],r.get('label',name)))
 return groups

def set_swatch(obj,name,h):
 if not any(n==name and h in samples for n,_,_,samples in palette_data(obj)[0].values()):return False
 obj[name][:]=_linear(h);obj.update_tag();return True

class SKIN_OT_sample(bpy.types.Operator):
 bl_idname='skin.apply_sample';bl_label='Применить цвет';bl_options={'UNDO'}
 target:bpy.props.StringProperty();hexcode:bpy.props.StringProperty()
 @classmethod
 def description(cls,ctx,props):return props.target+' · #'+props.hexcode.upper()
 def execute(self,ctx):
  if not set_swatch(bpy.data.objects['Body'],self.target,self.hexcode):return {'CANCELLED'}
  ctx.view_layer.update()
  for a in ctx.screen.areas:a.tag_redraw()
  return {'FINISHED'}

class SKIN_PT_palette(bpy.types.Panel):
 bl_idname='SKIN_PT_palette';bl_label='Палитра персонажа';bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Цвета'
 def draw(self,ctx):
  obj=bpy.data.objects.get('Body')
  if not obj:return
  groups=palette_groups(obj)
  for group in sorted(groups,key=lambda x:x!='Основное'):
   header,col=self.layout.panel('skin_palette_'+group,default_closed=group!='Основное');header.label(text=group)
   if not col:continue
   for name,amount,samples,label in groups[group]:
    if name=='Цвет · Левый глаз' and obj.get('Одинаковый цвет глаз'):continue
    if name=='Цвет · Левый белок' and obj.get('Одинаковый цвет белков'):continue
    row=col.row(align=True);picker=row.row(align=True);base=name.removeprefix('Цвет · ')
    if base=='Вульва':row.enabled=bool(obj.get('Вульва'))
    if base in ('Линия роста волос','Контровой свет','Краевые блики','Обводка лица','Блёстки') and base in obj:picker.enabled=bool(obj[base])
    picker.prop(obj,'["'+name+'"]',text=label,slider=True)
    if amount:row.prop(obj,'["'+amount+'"]',text='Тени и свет' if name==_SKIN else 'Сила',slider=True)
    if samples:
     grid=col.grid_flow(columns=6,even_columns=True,align=True)
     for h in samples:
      icon=_icons.get(h);op=grid.operator('skin.apply_sample',text='' if icon else h,icon_value=icon.icon_id if icon else 0);op.target=name;op.hexcode=h

def register_palette():
 global _icons
 import bpy.utils.previews
 ns=bpy.app.driver_namespace;old=ns.pop('character.palette.icons',None)
 if old is not None:bpy.utils.previews.remove(old)
 _icons=bpy.utils.previews.new();ns['character.palette.icons']=_icons
 for n,_,_,samples in palette_data(bpy.data.objects['Body'])[0].values():
  for h in samples:
   if h in _icons:continue
   icon=_icons.new(h);icon.icon_size=(32,32);icon.icon_pixels_float=(*_linear(h),1.)*1024
 for cls in (SKIN_OT_sample,SKIN_PT_palette):
  old=getattr(bpy.types,cls.__name__,None)
  if old:bpy.utils.unregister_class(old)
  bpy.utils.register_class(cls)
if 'BodySchema' not in bpy.data.objects['Body'] or PALETTE_OWNER:register_palette()
