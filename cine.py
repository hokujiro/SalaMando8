"""Entrada audiovisual, contrato declarativo del montaje y exportación local."""
import array
import json
import math
import os
from pathlib import Path
import random
import shutil
import signal
import subprocess
import tempfile
import time
import wave
import re

BLENDER='/Applications/Blender.app/Contents/MacOS/Blender'
FFMPEG='/opt/homebrew/bin/ffmpeg'
PROBE='/opt/homebrew/bin/ffprobe'
FORMATS=['-protocol_whitelist','file','-format_whitelist','mov,mp4,m4a,3gp,3g2,mj2,matroska,webm']
SETS=('calle','taller','queseria','tienda','estudio','plaza','sala','rotulo')
VIEWS=('frente','general','detalle','alto','baile','producto','lateral')
MOVES=('acercar','orbita','barrido','alejar','fija')
SHAPES=('caja','cilindro','esfera','cono','aro','mesa','silla','queso','botella','planta','cartel','rueda','estante')
SPEC="""Devuelve SOLO un JSON válido, sin markdown, con la dirección de un videoclip 3D original.
El motor crea decorados en Blender y anima al ritmo. Respeta el encargo y plasma los informes del equipo.
Esquema obligatorio (claves y tipos literales):
{"bpm":130,"bajo":[0,3,7,5],"colorCamiseta":"#ce3232",
"espacios":[{"nombre":"Nombre del local","tipo":"calle","color":"#b83925","fondo":"#fff2dc",
"lema":"Texto breve","productos":[{"nombre":"Curado","precio":"18,90 €/kg"}],
"objetos":[{"forma":"caja","pos":[1,0,1],"tam":[1,1,1],"color":"#332288","texto":"","giro":0}]}],
"planos":[{"espacio":0,"vista":"frente","movimiento":"acercar","pulsos":8,"bailarin":"normal","voz":"Frase original"}]}
Entre 1 y 10 espacios. Tipos %s. calle incluye fachada con el nombre, acera y bloques, taller tiene muebles de tubo soldado, queseria tiene vitrina con cuñas y precios, tienda incluye mostrador, sala tiene paredes, plaza es exterior, estudio es libre y rotulo es una cartela gráfica. Usa espacios distintos para exterior e interior. Personaliza cada uno. Productos opcionales, hasta 6. Hasta 32 objetos por espacio. Formas %s. pos y tam son centro y dimensiones XYZ en metros, x entre -4 y 4, y entre -2 y 3 (la cámara mira hacia +y), suelo z=0. giro en grados sobre z. En taller y queseria ya hay muebles, añade detalles. Para otros temas construye tus modelos combinando objetos. Textos cortos y legibles. Precios con unidades.
Entre 2 y 60 planos con índices espacio desde 0. Vista %s. Movimiento %s. bailarin normal, mini o ninguno. En rotulo usa frente y ninguno. La cámara detalle apunta al primer objeto libre o al mostrador, producto al género. Las duraciones relativas en pulsos de 1 a 64 se escalan al total. Crea suficientes cortes variados para cubrir el vídeo. La voz es opcional, solo frases originales muy breves. No reutilices música, imágenes ni marcas de agua. Bajo de 4 u 8 semitonos de 0 a 12 y bpm entre 70 y 180. No devuelvas código."""%(', '.join(SETS),', '.join(SHAPES),', '.join(VIEWS),', '.join(MOVES))


class FilmError(ValueError):
    pass


def require(ok, message='El montaje no tiene el formato solicitado.'):
    if not ok:
        raise FilmError(message)


def string(v,n,optional=False):
    require(type(v) is str and (optional or v.strip()) and len(v)<=n and '\0' not in v)
    v.encode()
    return v.strip()


def integer(v,a,b):
    require(type(v) is int and a<=v<=b)
    return v


def color(v):
    require(isinstance(v,str) and re.fullmatch('#[0-9a-fA-F]{6}',v))
    return v


def sequence(items,minn,maxn):
    require(type(items) is list and minn<=len(items)<=maxn)
    return items


def validate(spec):
    require(type(spec) is dict)
    integer(spec['bpm'],70,180)
    color(spec['colorCamiseta'])
    for n in sequence(spec['bajo'],4,8):
        integer(n,0,12)
    spaces=sequence(spec['espacios'],1,10)
    for s in spaces:
        require(s['tipo'] in SETS)
        string(s['nombre'],72)
        string(s.get('lema',''),100,True)
        color(s['color'])
        color(s['fondo'])
        for p in sequence(s.get('productos',[]),0,6):
            string(p['nombre'],48)
            string(p.get('precio',''),32,True)
        for obj in sequence(s.get('objetos',[]),0,32):
            require(obj['forma'] in SHAPES)
            color(obj['color'])
            string(obj.get('texto',''),64,True)
            for key,lo,hi in [('pos',-10,10),('tam',.005,12)]:
                for n in sequence(obj[key],3,3):
                    require(type(n) in (float,int) and lo<=n<=hi)
            require(type(obj.get('giro',0)) in (int,float) and -360<=obj.get('giro',0)<=360)
    for p in sequence(spec['planos'],2,60):
        integer(p['espacio'],0,len(spaces)-1)
        require(p['vista'] in VIEWS and p['movimiento'] in MOVES and p['bailarin'] in ('ninguno','normal','mini'))
        require(type(p['pulsos']) in (int,float) and 1<=p['pulsos']<=64)
        string(p.get('voz',''),100,True)
    return spec


def write_json(path,obj):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False))
    tmp.replace(path)


def run(args,stop,timeout=120,cwd=None,progress=None):
    if stop.is_set():
        raise FilmError('Operación interrumpida.')
    with tempfile.TemporaryFile() as output:
        with subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,
                              cwd=cwd,start_new_session=True) as proc:
            deadline=time.monotonic()+timeout
            try:
                while proc.poll() is None:
                    if stop.wait(.15) or time.monotonic()>deadline or output.tell()>64_000_000:
                        raise FilmError('Operación interrumpida o fuera de tiempo.')
                    if progress:
                        progress()
            finally:
                if proc.poll() is None:
                    try:
                        os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    proc.wait()
            output.seek(0)
            if proc.returncode:
                if cwd:
                    (Path(cwd)/'render.log').write_bytes(output.read()[-6000:])
                raise FilmError('Falló '+Path(args[0]).name+'. Revisa el formato, el espacio disponible y la instalación.')
            return output.read()


def metadata(path,stop):
    raw=run([PROBE,'-v','error',*FORMATS,'-show_entries','stream=codec_type,width,height,avg_frame_rate:format=duration','-of','json',str(path)],stop,25)
    obj=json.loads(raw)
    v=next((x for x in obj['streams'] if x['codec_type']=='video'),{})
    duration=float(obj.get('format',{}).get('duration',0))
    require(.5<=duration<=600 and 16<=v.get('width',0)<=8192 and 16<=v.get('height',0)<=8192,
            'Elige un MP4, MOV o WebM de entre medio segundo y diez minutos.')
    return dict(width=v['width'],height=v['height'],seconds=round(duration,3),audio=any(s['codec_type']=='audio' for s in obj['streams']))


def contact(path,dest,info,stop):
    w,h=(240,360) if info['height']>info['width'] else (352,216)
    vf=('fps=%.9f:start_time=0,scale=%d:%d:force_original_aspect_ratio=decrease,'
        'pad=%d:%d:(ow-iw)/2:(oh-ih)/2,setsar=1,tile=4x4:padding=3:color=0x242436')%(16/info['seconds'],w,h,w,h)
    tmp=dest.with_suffix('.tmp.jpg')
    run([FFMPEG,'-loglevel','error','-y',*FORMATS,'-i',str(path),'-an','-vf',vf,'-frames:v','1','-q:v','3',str(tmp)],stop,240)
    require(tmp.is_file(),'No se pudieron extraer fotogramas.')
    tmp.replace(dest)


def analyse(folder,stop,path=None,dest=None):
    path=path or folder/'entrada.video'
    info=metadata(path,stop)
    contact(path,dest or folder/'muestra.jpg',info,stop)
    # Puntos de corte y envolvente de energía, sin enviar la pista de audio al proveedor.
    raw=run([FFMPEG,'-hide_banner',*FORMATS,'-i',str(path),'-an','-t','180','-vf',
             "fps=12,scale=128:-2,select='gt(scene,0.27)',showinfo",'-f','null','-'],stop,180)
    info['cortes']=[round(float(t),2) for t in re.findall(rb'pts_time:([0-9.]+)',raw)[:120]]
    if info['audio']:
        samples=array.array('h',run([FFMPEG,'-loglevel','error',*FORMATS,'-i',str(path),'-vn','-t','120','-ar','8000','-ac','1','-f','s16le','-'],stop))
        power=[sum(abs(x) for x in samples[i:i+80]) for i in range(0,len(samples),80)]
        pulse=[max(0,b-a) for a,b in zip(power,power[1:])]
        if len(pulse)>400 and max(pulse)>0:
            lag=max(range(34,75),key=lambda j:sum(a*b for a,b in zip(pulse,pulse[j:])))
            info['bpmAprox']=round(6000/lag)
    return info


def track(path,spec):
    # Dos compases en bucle. Osciladores, envolventes de percusión y bajo elegidos por el equipo.
    rate=24000
    rng=random.Random(137)
    beat=round(rate*60/spec['bpm'])
    buf=array.array('h')
    tau=2*math.pi
    for i in range(beat*8):
        b=i//beat
        t=(i%beat)/rate
        sub=2*(i%beat)//beat
        f=55*2**(spec['bajo'][b%len(spec['bajo'])]/12)
        u=(i%(beat//2))/rate
        drum=math.sin(tau*(49*t+2.7*(1-math.exp(-45*t))))*math.exp(-13*t)
        noise=rng.uniform(-1,1)
        bass=(math.sin(tau*f*t)+.25*math.sin(3*tau*f*t))*math.exp(-4*t)*(1-math.exp(-35*t))
        hat=noise*(.3 if sub else .11)*math.exp(-64*u)
        claps=noise*(b%2)*math.exp(-22*t)
        synth=sum(math.sin(tau*f*j*u) for j in (4,6,9 if b%4 else 8))*math.exp(-19*u)*min(1,u*190)
        buf.append(int(26500*math.tanh(.86*drum+hat+.69*bass+.47*claps+.14*synth)))
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,rate,len(buf),'NONE','NONE'))
        out.writeframes(buf.tobytes())


def timeline(spec,seconds,pilot):
    shots=spec['planos']
    if pilot and len(shots)>7:
        shots=[shots[round(i*(len(shots)-1)/6)] for i in range(7)]
    weights=sum(s['pulsos'] for s in shots)
    result=[]
    cursor=0
    for s in shots:
        start=round(cursor*seconds*24/weights)
        cursor+=s['pulsos']
        end=round(cursor*seconds*24/weights)
        if end>start:
            result.append(dict(s,start=start+1,end=end))
    return result


def render(folder,spec,opts,pilot,stop,notify,scripts=None):
    secs=min(12,opts['seconds']) if pilot else opts['seconds']
    frames=secs*24
    size=min(360,opts['size']) if pilot else opts['size']
    long=round(size*8/9)*2
    w,h={'vertical':(size,long),'horizontal':(long,size),'cuadrado':(size,size)}[opts['format']]
    require(shutil.disk_usage(folder).free>600_000_000+frames*w*h*.42,'Falta espacio para fotogramas y montaje.')
    shots=timeline(spec,secs,pilot)
    write_json(folder/'rodaje.json',dict(arte=spec,planos=shots,width=w,height=h))
    dest=folder/('piloto.mp4' if pilot else 'final.mp4')
    with tempfile.TemporaryDirectory(dir=folder,prefix='fotogramas-') as tmp:
        tmp=Path(tmp)
        mark=[0]
        def progress(n=None):
            if time.monotonic()-mark[0]>1:
                mark[0]=time.monotonic()
                notify('Blender · %d de %d fotogramas'%(len(list(tmp.glob('*.jpg'))) if n is None else n,frames))
        if scripts:
            from taller import generate
            generate(scripts,opts,stop,tmp,'pilot' if pilot else 'final',progress=progress)
        else:
            run([BLENDER,'--background','--factory-startup','--disable-autoexec','--threads','4','--python-exit-code','12',
             '--python',str(Path(__file__).with_name('plato.py').resolve()),'--',str(folder/'rodaje.json'),str(tmp)],
             stop,7200,folder,progress)
        require(len(list(tmp.glob('*.jpg')))==frames,'Blender no terminó todos los fotogramas.')
        notify('Montando imagen y sonido')
        track(tmp/'base.wav',spec)
        inputs=['-stream_loop','-1','-i',str(tmp/'base.wav')]
        mix=['[1:a]volume=0.64[beat]']
        layers=['[beat]']
        if opts['voice']:
            last=-10
            for shot in shots:
                text=shot.get('voz','').strip()
                start=(shot['start']-1)/24
                if not text or start<last or start>=secs-1:
                    continue
                text=re.sub(r'[^\w áéíóúÁÉÍÓÚüÜñÑ.,¡!¿?]', ' ',text)[:70]
                idx=len(layers)+1
                voice=tmp/(str(idx)+'.aiff')
                # El texto se entrega en un archivo. Nunca se interpreta como argumentos.
                (tmp/'frase.txt').write_text(text)
                run(['/usr/bin/say','-v','Mónica','-r','174','-f',str(tmp/'frase.txt'),'-o',str(voice)],stop,25)
                inputs.extend(['-i',str(voice)])
                mix.append('[%d:a]aformat=channel_layouts=mono,adelay=%d,volume=1.55[v%d]'%(idx,int(start*1000),idx))
                layers.append('[v%d]'%idx)
                last=start+max(2,len(text)/12)
        mix.append(''.join(layers)+'amix=inputs=%d:duration=first:normalize=0,alimiter=limit=0.92,afade=t=out:st=%.3f:d=0.35[a]'%(len(layers),secs-.35))
        run([FFMPEG,'-loglevel','error','-y','-framerate','24','-i',str(tmp/'%05d.jpg'),*inputs,
             '-filter_complex',';'.join(mix),'-map','0:v','-map','[a]','-t',str(secs),'-c:v','libx264','-preset','veryfast',
             '-crf','17','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-ar','48000','-movflags','+faststart',
             str(tmp/'video.mp4')],stop,1800,folder)
        info=metadata(tmp/'video.mp4',stop)
        require(info['audio'] and (info['width'],info['height'])==(w,h) and abs(info['seconds']-secs)<.25,
                'El vídeo no superó el control de formato, duración y audio.')
        contact(tmp/'video.mp4',folder/'revision.jpg',info,stop)
        (tmp/'video.mp4').replace(dest)
        (tmp/'escenas.blend').replace(folder/'escenas.blend')
    return info
