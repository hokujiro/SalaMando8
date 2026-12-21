"""Escenografía procedural de Sala. Solo Blender carga este módulo. Sin scripts del modelo."""
import bpy
import bmesh
import math
import sys
import json
from pathlib import Path
from mathutils import Vector

source, target = map(Path,sys.argv[-2:])
data=json.loads(source.read_text())
art=data['arte']
scene=bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene.render.engine='BLENDER_WORKBENCH'
scene.display.render_aa='FXAA'
shade=scene.display.shading
shade.light='STUDIO'
shade.color_type='OBJECT'
shade.show_specular_highlight=True
shade.show_cavity=True
shade.cavity_type='WORLD'
shade.cavity_ridge_factor=.45
shade.cavity_valley_factor=1.5
scene.render.resolution_percentage=100
w,h=data['width'],data['height']
scene.render.resolution_x=w
scene.render.resolution_y=h
scene.render.fps=24
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=93
scene.render.filepath=str(target)+'/#####'
scene.frame_start=1
scene.frame_end=data['planos'][-1]['end']
scene.render.use_file_extension=True
scene.view_settings.view_transform='Standard'
scene.world.color=(.075,.405,.68)
scene.render.use_file_extension=True
font=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
headline=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Impact.ttf')
pi=math.pi
sin,cos=math.sin,math.cos
snow='#fff8e9'
ink='#1c2531'
gray='#a1abb0'
steel='#425568'
glass='#a0dfed'
gold='#ffb924'
paper='#fffcde'
red='#cf1831'
def rgb(color):
    return [int(color[k:k+2],16)**2.2/255**2.2 for k in (1,3,5)]+[1.]

def mesh(kind):
    m=bpy.data.meshes.new(kind)
    b=bmesh.new()
    if kind=='caja':
        bmesh.ops.create_cube(b,size=1)
    elif kind=='esfera':
        bmesh.ops.create_uvsphere(b,u_segments=12,v_segments=8,radius=.5)
    elif kind=='aro':
        rings=[]
        for i in range(20):
            row=[]
            for j in range(6):
                a,t=i*pi/10,j*pi/3
                r=.42+.08*cos(t)
                row.append(b.verts.new((cos(a)*r,sin(a)*r,.5*sin(t))))
            rings.append(row)
        for i in range(20):
            for j in range(6):
                b.faces.new([rings[i-1][j-1],rings[i][j-1],rings[i][j],rings[i-1][j]])
    elif kind=='cuña':
        vertices=[b.verts.new((x,y,z)) for z in (-.5,.5) for x,y in [(-.5,-.5),(.5,-.5),(.15,.5)]]
        for face in [(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]:
            b.faces.new([vertices[i] for i in face])
    else:
        bmesh.ops.create_cone(b,cap_ends=True,segments=16,radius1=.5,radius2=.04 if kind=='cono' else .5,depth=1)
    b.to_mesh(m)
    b.free()
    return m

meshes={k:mesh(k) for k in ('caja','esfera','cilindro','cono','aro','cuña')}
def put(name,obj,pos,c=snow,scale=(1,1,1),rot=(0,0,0),parent=None):
    item=bpy.data.objects.new(name,obj)
    collection.objects.link(item)
    item.parent=parent or root
    item.location=pos
    item.scale=scale
    item.rotation_euler=rot
    item.color=rgb(c)
    return item

def box(pos,size,c,shape='caja',rot=(0,0,0),parent=None):
    return put(shape,meshes[shape],pos,c,size,rot,parent)

def text(label,pos,width,height,c=snow,bold=False,parent=None):
    if not label.strip():return
    curve=bpy.data.curves.new('Rotulación','FONT')
    curve.body=label.strip()
    curve.align_x='CENTER'
    curve.align_y='CENTER'
    curve.font=headline if bold else font
    curve.extrude=.004
    curve.resolution_u=3
    o=put(label[:40],curve,pos,c,rot=(pi/2,0,0),parent=parent)
    words.append((o,width,height))

def plaque(label,x,y,z,width,height,bg,fg=snow,heavy=True):
    box((x,y,z),(width,.07,height),bg)
    text(label,(x,y-.044,z),width*.93,height*.76,fg,heavy)

def tube(a,b,r,c,kind='cilindro'):
    a,b=Vector(a),Vector(b)
    return box((a+b)*.5,(r,r,(b-a).length),c,kind,(b-a).to_track_quat('Z','Y').to_euler())

def floor(c):
    box((0,0,-.07),(26,26,.14),c)
    for i in range(-10,11):
        box((i*.76,0,.002),(.012,16,.003),'#929696')
        box((0,i*.76,.002),(16,.012,.003),'#929696')

def metal(x,y,z,width,depth,height,c,seat=False):
    for sign in (-1,1):
        for j in (-1,1):
            X=x+sign*(width*.5-.045)
            Y=y+j*(depth*.5-.045)
            box((X,Y,z+height*.5),(.059,.059,height),c)
            box((X,Y,z+.025),(.075,.075,.05),ink)
            for k in range(3):
                box((X,Y,z+height-.08+k*.012),(.073,.073,.009),gray)
        box((x+sign*(width*.5-.045),y,z+.19),(.052,depth-.05,.05),c)
        if seat:
            box((x+sign*width*.42,y+depth*.45,z+height+.2),(.05,.05,.49),c)
    box((x,y,z+height-.055),(width,depth,.08),c)
    for j in range(5):
        box((x,y+depth*(j-2)/5,z+height),(width+.04,depth/5-.009,.048),'#996342' if seat else '#8699a4')
    if seat:
        box((x,y+depth*.45,z+height+.4),(width,.05,.16),c)
    else:
        tube((x-width*.44,y+.2,z+.19),(x+width*.44,y+.2,z+height-.11),.04,c,'caja')
    box((x,y,z+.01),(width*1.17,depth*1.14,.015),'#717982','esfera')

def cheese(x,y,z,r,c):
    for k in range(2):
        box((x,y,z+k*r*.45),(r,r,r*.44),c,'cilindro')
        box((x,y,z+r*(.03+k*.45)),(r*1.005,r*1.005,r*.29),'#ffdf86','cilindro')
        box((x,y,z+r*(.221+k*.45)),(.61*r,.61*r,.006),c,'cilindro')
    box((x+.05,y-r*.56,z-r*.04),(r*.72,r*.44,r*.38),'#ffe3a3','cuña')
    for j in range(5):
        box((x+.05+(j-2)*r*.11,y-r*.785,z-.05+.04*sin(j*6.9)),(.03,.012,.03),'#cb8f38','esfera')

def build(s):
    c,bg=s['color'],s['fondo']
    title,lema=s['nombre'],s.get('lema','')
    products=s.get('productos') or []
    mode=s['tipo']
    sign=ink if sum(rgb(c)[:3])>1.65 else snow
    if mode=='rotulo':
        box((0,1,2),(36,1,28),bg)
        for i in range(32):
            a=i*pi/16
            box((2.3*sin(a),.3,1.9+2.3*cos(a)),(.09,.08,4.4),c,rot=(0,a,0))
        plaque(title,0,0,2,5,1.1,c,sign)
        plaque(lema,0,-.05,1.18,4,.43,ink,snow,False)
    elif mode in ('calle','plaza'):
        floor('#b2b1ab')
        box((0,-4.3,.01),(32,3.8,.06),'#505258')
        for x in range(-12,13,3):
            box((x,-4.6,.05),(1.65,.14,.01),snow)
        for j in range(-2,3):
            box((j*5,7,5),(4.9,5,9+j%3),('#b18f67','#bbbaa7','#caac95')[j%3])
            for i in range(3):
                for k in range(5):
                    a=j*5+(i-1)*1.48
                    z=1.4+1.85*k
                    box((a,4.45,z),(.91,.18,1.3),'#283a49')
                    box((a,4.32,z+.33),(.92,.08,.56),'#727875')
                    box((a,4.26,z-.67),(1,.19,.09),paper)
        if mode=='calle':
            box((0,2.4,1.97),(8.2,4.7,3.94),bg)
            box((0,2.4,3.96),(8.42,4.94,.18),snow)
            for x,width in [(-2.51,2.13),(0,1.65),(2.51,2.13)]:
                box((x,0,1.36),(width,.16,2.57),ink)
                box((x,-.095,1.37),(width-.11,.07,2.42),'#5f92ad')
                for t in (0,1):
                    box((x+(.29 if t else .13),-.14,1.5),(.05 if t else .15,.015,2.08),glass,rot=(0,.32,0))
                box((x,-.16,.33),(width-.09,.06,.47),c)
                box((x,-.17,2.26),(width,.07,.07),snow)
                if x:
                    label=(products[0 if x<0 else -1]['nombre'] if products else lema)
                    plaque(label,x,-.18,1.47,1.8,.43,snow,c,False)
                else:
                    plaque('ABIERTO',0,-.19,1.65,1,.33,snow,ink,False)
                    box((.62,-.22,1),(.065,.08,.5),gray)
            plaque(title,0,-.09,3.25,7.36,1,c,sign)
            for j in range(26):
                box(((j-12.5)*.28,-.35,2.66),(.28,.65,.14),c if j%2 else snow,rot=(.25,0,0))
            for x in (-3.81,3.81):
                box((x,-.26,1.5),(.14,.28,2.92),snow)
            if any('ques' in a.lower() for a in (title,lema)) or len(products)>2:
                for x in (-1.24,1.24):
                    for j in range(15):
                        a=j*2.39
                        pos=(x+.23*cos(a),-.46+.22*sin(a),.47+j*.137)
                        tube((x,-.45,.04),pos,.01,gray)
                        box(pos,(.39,.38,.45),[red,gold,'#a646cc','#46bb77','#2388eb'][j%5],'esfera')
            else:
                metal(-1.78,-.63,.02,1.37,.71,.83,ink)
                metal(1.63,-.69,.02,.57,.53,.49,c,True)
    else:
        floor('#c7c8c0')
        box((0,3.25,2.8),(16,.28,5.6),bg)
        for x in (-5.1,5.1):
            box((x,.68,2.65),(.2,5.2,5.3),bg)
        if mode!='estudio':
            box((0,3,2.54),(10,.13,.16),c)
            plaque(title,0,2.89,3.3,6,.98,c,sign)
            plaque(lema,0,2.9,2,4.6,.45,snow,ink,False)
            for x in (-3.2,0,3.2):
                box((x,1.4,4.48),(2.84,.39,.2),gray)
                box((x,1.4,4.36),(2.65,.35,.08),snow)
        if mode=='taller':
            for j in range(13):
                box((-3.9+j*.63,3.05,1.21),(.063,.1,2.4),steel)
            for j in range(6):
                box((2.8,2.5,.29+j*.29),(3.1,.53,.08),gray)
                tube((1.45,2.3,.42+j*.29),(4.17,2.3,.42+j*.29),.14,ink)
            metal(-.62,.06,0,2.46,1.13,.97,ink)
            metal(1.54,-.54,0,.65,.59,.56,c,True)
            metal(-2.45,-.66,0,.61,.56,.52,c,True)
            for j in range(6):
                tube((-1.4,.03*j,1.05),(-.26,.04*j,1.05),.067,steel,'caja')
            for j in range(3):
                x=-3.48+j*.39
                box((x,1,1),(.35,.35,1.9),[c,steel,red][j],'cilindro')
                box((x,1,2),(.15,.15,.25),gray,'cilindro')
            box((.19,-.05,1.24),(.64,.54,.48),gold)
            plaque('MIG 200',.19,-.33,1.25,.56,.21,ink,snow,False)
            for j in range(5):
                box((.08+j*.06,-.33,1.09),(.03,.04,.055),ink)
            for j in range(22):
                a=j*2.4
                tube((-.79,-.32,1.055),(-.79+.41*cos(a),-.32+.2*sin(a),1.08+.35*abs(sin(a))),.012,gold)
        if mode in ('queseria','tienda'):
            for j in range(19):
                box(((j-9)*.54,3.09,1.22),(.014,.02,2.43),gray)
            for j in range(5):
                box((0,3.09,j*.53),(10,.02,.013),gray)
            box((0,.24,.39),(6.1,1.73,.78),snow)
            box((0,-.64,.54),(6.1,.1,.2),c)
            box((0,.24,.81),(6.05,1.7,.07),glass)
            for j in (-3,0,3):
                tube((j,-.69,.81),(j,-.28,1.52),.05,gray)
            box((0,-.28,1.52),(6.09,.08,.06),gray)
            box((0,.73,1.82),(6.09,.48,.06),glass)
            for i in range(6):
                product=products[i%len(products)] if products else dict(nombre=title,precio='')
                x=i-2.5
                if mode=='queseria':
                    cheese(x,.06,1.04,.81,['#9c572d','#dd9f17','#513520','#eec650','#c56b24','#925326'][i])
                else:
                    for j in (-1,0,1):
                        box((x+j*.24,.14,1.19),(.212,.45,.69),c if j else gold)
                plaque(product.get('precio',''),x,-.75,.95,.93,.29,red,snow)
                plaque(product['nombre'],x,-.75,1.19,.93,.21,paper,ink,False)
            box((-2.15,1.36,1.12),(1.38,.67,2.24),snow)
            box((-2.15,1.18,2.33),(1,.49,.21),gray)
            plaque('0,000 kg',-2.15,.88,2.34,.86,.27,ink,'#aaffbf',False)
    for obj in s.get('objetos',[]):
        x,y,z=obj['pos']
        a,b,d=obj['tam']
        col=obj['color']
        kind=obj['forma']
        label=obj.get('texto','')
        if kind in ('mesa','silla'):
            metal(x,y,max(0,z-d*.5),a,b,d,col,kind=='silla')
        elif kind=='queso':
            cheese(x,y,z,a,col)
        elif kind=='botella':
            box((x,y,z),(a,b,d*.77),col,'cilindro')
            box((x,y,z+d*.47),(a*.45,b*.45,d*.28),col,'cilindro')
        elif kind=='planta':
            box((x,y,z-d*.25),(a*.61,b*.61,d*.49),col,'cilindro')
            for n in range(7):
                box((x+.24*a*sin(n),y+.24*b*cos(n),z+d*.21),(a*.25,b*.31,d*.58),'#268558','esfera',(.44*cos(n),.5*sin(n),0))
        elif kind=='estante':
            for j in (-1,1):
                box((x+j*a*.49,y,z),(.06,b,d),col)
            for j in range(5):
                box((x,y,z+d*(j-2)*.24),(a,b,.055),col)
        else:
            box((x,y,z),(a,b,d),col,'aro' if kind=='rueda' else 'caja' if kind=='cartel' else kind,
                (pi/2 if kind=='rueda' else 0,0,math.radians(obj.get('giro',0))))
        if label:
            text(label,(x,y-b*.51-.02,z),.94*a,.68*d,snow,True)

root=None
words=[]
for i,s in enumerate(art['espacios']):
    collection=bpy.data.collections.new(s['nombre'])
    scene.collection.children.link(collection)
    root=None
    root=put('Decorado',None,(i*50,0,0))
    build(s)
bpy.context.view_layer.update()
for o,W,H in words:
    f=min(W/max(.001,o.dimensions.x),H/max(.001,o.dimensions.y))
    o.scale=(f,f,f)

# Articulaciones locales y fases de baile cíclicas, independientes de los cortes de cámara.
collection=scene.collection
root=None
dancer=put('Bailarín',None,(0,0,0))
skin='#cb804c'
shirt=art['colorCamiseta']
jeans='#263950'
hip=put('Cadera',None,(0,0,.92),parent=dancer)
torso=put('Tronco',None,(0,0,0),parent=hip)
box((0,0,.029),(.43,.29,.26),jeans,'esfera',parent=hip)
box((0,0,.32),(.51,.32,.61),shirt,'cilindro',parent=torso)
box((0,-.17,.399),(.19,.012,.09),paper,parent=torso)
box((0,0,.66),(.186,.174,.19),skin,'cilindro',parent=torso)
head=put('Cabeza',None,(0,0,.819),parent=torso)
box((0,0,0),(.342,.34,.422),skin,'esfera',parent=head)
box((0,.018,.116),(.368,.386,.216),ink,'esfera',parent=head)
box((0,-.134,.124),(.351,.115,.098),ink,parent=head)
box((0,-.17,-.018),(.057,.071,.07),skin,parent=head)
box((0,-.155,-.088),(.112,.027,.023),'#6b3228',parent=head)
arms=[]
legs=[]
for side in (-1,1):
    box((side*.069,-.161,.04),(.028,.02,.031),ink,parent=head)
    box((side*.074,-.162,.08),(.092,.014,.017),ink,rot=(0,-side*.1,0),parent=head)
    box((side*.169,.008,-.015),(.05,.06,.106),skin,'esfera',parent=head)
    up=put('Brazo',None,(side*.254,0,.54),parent=torso)
    low=put('Codo',None,(0,0,-.34),parent=up)
    box((0,0,-.103),(.185,.2,.26),shirt,'cilindro',parent=up)
    box((0,0,-.27),(.129,.13,.2),skin,'cilindro',parent=up)
    box((0,0,-.151),(.117,.115,.332),skin,'cilindro',parent=low)
    box((0,0,-.355),(.125,.14,.18),skin,'esfera',parent=low)
    arms.append((up,low,side))
    leg=put('Muslo',None,(.114*side,0,.013),parent=hip)
    calf=put('Rodilla',None,(0,0,-.427),parent=leg)
    foot=put('Tobillo',None,(0,0,-.405),parent=calf)
    for bone in (leg,calf):
        box((0,0,-.21),(.192,.197,.47),jeans,'cilindro',parent=bone)
    box((0,-.061,-.026),(.202,.349,.149),ink,'esfera',parent=foot)
    box((0,-.06,-.078),(.199,.338,.039),paper,parent=foot)
    legs.append((leg,calf,foot,side))
box((0,0,.009),(.91,.52,.011),'#525365','esfera',parent=dancer)
camdata=bpy.data.cameras.new('Óptica')
cam=put('Cámara',camdata,(0,0,0))
scene.camera=cam
camdata.sensor_fit='VERTICAL'
camdata.sensor_height=32
camdata.lens=30*min(1,w/h*1.52)
camdata.clip_end=31

def key(o,path,value,n):
    setattr(o,path,value)
    o.keyframe_insert(data_path=path,frame=n)

for n in range(1,scene.frame_end+4,3):
    beat=(n-1)*art['bpm']/60/24*pi
    sway=sin(beat)
    bend=.28+.38*abs(cos(beat))
    key(hip,'location',(.048*sway,0,.086+.833*cos(bend*.5)),n)
    key(torso,'rotation_euler',(.09*abs(sway),sway*.135,.27*sin(beat+.3)),n)
    key(head,'rotation_euler',(.11*cos(beat*2),-.09*sway,.3*sin(beat*.5)),n)
    for up,low,j in arms:
        key(up,'rotation_euler',(-.76-.83*j*sway,-j*(.61+.62*cos(beat*.5)),.25*j),n)
        key(low,'rotation_euler',(-.84-.5*cos(beat+j),.27*j,.24*sway),n)
    for leg,calf,foot,j in legs:
        angle=bend+.7*max(0,sway*j)**4
        key(leg,'rotation_euler',(-angle*.5,-j*.15,.1*j),n)
        key(calf,'rotation_euler',(angle,0,0),n)
        key(foot,'rotation_euler',(-angle*.5,.15*j,0),n)

for i,shot in enumerate(data['planos']):
    k=shot['espacio']
    s=art['espacios'][k]
    mode=s['tipo']
    offset=Vector((50*k,0,0))
    view=shot['vista']
    move=shot['movimiento']
    street=mode in ('calle','plaza')
    actor=shot['bailarin']
    scale={'ninguno':.00001,'mini':.22,'normal':1.}[actor]
    base=Vector((0,-1.47 if street else -1.94,.014))
    if actor=='mini':
        base=Vector((-.5,.06,1.58) if mode=='queseria' else (-.96,-.24,1.09) if mode=='taller' else (0,-1.58,.018))
    C=base+Vector((0,0,scale*.98))
    dist=max(1.,h/w)
    if view=='baile':
        aim,lens=C,Vector((.22,-3.3,.27))*scale if actor!='ninguno' else Vector((0,-6,1))
    elif view=='alto':
        aim,lens=Vector((0,0,.9)),Vector((2.3,-4.75,5.75))
    elif view in ('producto','detalle'):
        aim=Vector((-.42,-.22,1.16))
        if view=='detalle' and s.get('objetos'):aim=Vector(s['objetos'][0]['pos'])
        elif actor=='mini':aim=C
        elif street:aim=Vector((0,-.1,3.2))
        elif mode=='taller':aim=Vector((-.62,-.13,1.07))
        lens=Vector((.15,-1.23,.43)) if actor=='mini' else Vector((.46,-2.14,1.12))
    else:
        aim=Vector((0,.03,2.01 if street else 1.75))
        d=(7.1 if street else 5.95)*dist
        lens=Vector((0,-d,1.04 if view=='general' else .2))
        if view=='lateral':lens=Vector((d*.38,-d*.82,1.47))
    if mode=='rotulo':
        aim,lens=Vector((0,0,1.98)),Vector((0,-5.34*dist,0))
    scene.timeline_markers.new('%02d %s · %s'%(i+1,s['nombre'],view),frame=shot['start'])
    for n in sorted(set(range(shot['start'],shot['end']+1,3))|{shot['end']}):
        u=(n-shot['start'])/max(1,shot['end']-shot['start'])
        dx=1 if i%2 else -1
        t=(u-.5)*dx
        vec=lens.copy()
        if move=='acercar':vec*=1.08-u*.18
        if move=='alejar':vec*=.89+u*.19
        if move=='orbita':vec.rotate(__import__('mathutils').Euler((0,0,.61*t)))
        if move=='barrido':vec.x+=t*vec.length*.32
        loc=aim+vec+offset
        key(cam,'location',loc,n)
        key(cam,'rotation_euler',(-vec).to_track_quat('-Z','Y').to_euler(),n)
        key(dancer,'location',base+offset,n)
        key(dancer,'scale',(scale,)*3,n)
# Evita que la interpolación de un corte arrastre la cámara hacia otro decorado.
for obj in (cam,dancer):
    for layer in obj.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation='LINEAR'
scene.frame_set(1)
scene.render.filepath='//fotogramas/#####'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(target/'escenas.blend'))
scene.render.filepath=str(target)+'/#####'
bpy.ops.render.render(animation=True)
