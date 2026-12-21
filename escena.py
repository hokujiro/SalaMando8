"""Solo se importa dentro del proceso restringido de Blender."""
import bpy
import json
from pathlib import Path
from mathutils import Vector

root=Path(__file__).parent
config=json.loads((root/'escena.json').read_text())
dest=root/'salida'
opts=config['opts']
end=24*opts['seconds']
mode=config['mode']
scene=bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene.frame_start=1
scene.frame_end=end
scene.render.fps=24
for index,src in enumerate(config['modules']):
    scope=dict(scene=scene,bpy=bpy,total_frames=end)
    exec(compile(src,'modulo-%d.py'%(index+1),'exec'),scope)
scene.frame_set(1)
bpy.context.view_layer.update()
# Inventario para el siguiente módulo. Evita reenviar el código de toda la escena en cada consulta.
(dest/'inventario.json').write_text(json.dumps([dict(nombre=o.name,tipo=o.type,
    pos=[round(v,2) for v in o.matrix_world.translation],dim=[round(v,2) for v in o.dimensions]) for o in list(scene.objects)[:80]]))
objects=[ob for ob in scene.objects if ob.type in ('MESH','FONT','CURVE','SURFACE') and not ob.hide_render]
if not objects:raise ValueError('Falta geometría visible.')
if not scene.camera:
    points=[o.matrix_world@Vector(p) for o in objects for p in o.bound_box]
    lo,hi=[Vector([op(p[d] for p in points) for d in range(3)]) for op in (min,max)]
    center=(lo+hi)*.5
    distance=max((hi-lo).length,1)
    bpy.ops.object.camera_add(location=center+Vector((1,-2,1))*distance)
    scene.camera=bpy.context.object
    scene.camera.rotation_euler=(center-scene.camera.location).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.lens=34
    scene.camera.data.clip_end=distance*10+100
if not any(o.type=='LIGHT' for o in scene.objects):
    bpy.ops.object.light_add(type='SUN',rotation=(.45,-.5,-.4))
    bpy.context.object.data.energy=3
    scene.world=bpy.data.worlds.new('Ambiente')
    scene.world.color=(.4,.4,.4)
r=scene.render
r.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=2 if mode!='final' else 4
scene.cycles.max_bounces=3
scene.cycles.use_denoising=False
r.fps=24
r.resolution_percentage=100
s=288 if mode=='preview' else min(opts['size'],360) if mode=='pilot' else opts['size']
long=round(s*8/9)*2
r.resolution_x,r.resolution_y={'vertical':(s,long),'horizontal':(long,s),'cuadrado':(s,s)}[opts['format']]
r.image_settings.file_format='JPEG'
r.image_settings.quality=93
r.film_transparent=False
r.use_border=False
scene.frame_start=1
scene.frame_end=end
r.filepath='//fotogramas/#####'
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'escenas.blend'),compress=False)
if mode=='final':
    r.filepath=str(dest)+'/#####'
    bpy.ops.render.render(animation=True)
else:
    count=24*min(opts['seconds'],12)
    frames=config['frames'] if mode=='preview' else [1+round(i*(end-1)/(count-1)) for i in range(count)]
    for n,frame in enumerate(frames,1):
        scene.frame_set(frame)
        r.filepath=str(dest/('%05d.jpg'%n))
        bpy.ops.render.render(write_still=True)
