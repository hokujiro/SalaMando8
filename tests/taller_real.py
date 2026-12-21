"""Prueba aislada con dibujo, corrección y comprobación de permisos en Blender real."""
from pathlib import Path
import tempfile,threading,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import taller
from cine import FilmError
stop=threading.Event()
opts=dict(format='vertical',size=360,seconds=4)
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    source='bpy.ops.mesh.primitive_cube_add()'
    one=taller.preview(p,'s1',1,[],source,[1],opts,stop)
    two=taller.preview(p,'s1',2,[],source+'\nbpy.context.object.scale=(.3,.8,1.3)',[1],opts,stop)
    assert (p/one['previews'][0]).read_bytes()!=(p/two['previews'][0]).read_bytes()
    assert (p/one['scene']).stat().st_size>50000
    assert [(o['tipo'],o['dim']) for o in two['objects']]==[('MESH',[0.6,1.6,2.6])],two['objects']
    (p/'privado.txt').write_text('ejemplo')
    guard=Path(d)/'control'
    try:
        # Verificar la política del SO con un programa fijo, incluso sin el filtro de sintaxis.
        import json
        with tempfile.TemporaryDirectory() as stage:
            check="""import os, socket
for task in [lambda:open(%r).read(),lambda:open(%r,'w'),lambda:socket.create_connection(('127.0.0.1',48731),1)]:
    try:task()
    except PermissionError:pass
    else:raise RuntimeError('No se aisló la operación')
bpy.ops.mesh.primitive_cube_add()"""%(str(p/'privado.txt'),str(guard))
            root=Path(stage).resolve()
            (root/'escena.json').write_text(json.dumps(dict(modules=[check],opts=opts,mode='preview',frames=[1])))
            taller.isolated(root,stop,40,None)
            assert not guard.exists()
    except FilmError as exc:raise AssertionError(str(exc)) from exc
    print('OK · dos renders distintos, .blend editable, lectura y escritura externas y conexión de red denegadas.')
