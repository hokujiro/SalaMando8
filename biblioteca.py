"""Muestras audiovisuales de solo lectura vinculadas al proyecto aprobado."""
from pathlib import Path
import re
import tempfile
import threading
import cine

def assets(j):
    # La ficha de texto de Tommy permite consultar la referencia sin gastar una imagen en cada llamada.
    cards={f['ref']:f['descripcion'] for f in (j.get('plan') or {}).get('fichas',[])}
    result=[]
    for r in j.get('materials',[]):
        if not r.get('preview'):continue
        n=r['numero']
        item={k:r[k] for k in ('numero','name','seconds','audio','width','height','bpmAprox','note') if k in r}
        if r.get('cortes'):item.update(cortes=r['cortes'][:16],total_cortes=len(r['cortes']))
        if n in cards:item['ficha']=cards[n]
        if r.get('seconds'):item['_file']=j['sources'][n-1]['file']
        result.append(item)
    return result

def keys(cfg):
    """Imágenes que acompañan por defecto a un paso visual. Las demás se piden de una en una."""
    rows=[a['numero'] for a in cfg['items']]
    chosen=[n for n in cfg.get('keys',[]) if n in rows]
    return chosen[:3] or rows[:2]

def visible(items):
    return [{k:v for k,v in a.items() if not k.startswith('_')} for a in items]

def picks(folder,items,numbers=None):
    rows={a['numero']:a for a in items}
    if numbers is None:numbers=list(rows)[:5]
    cine.require(type(numbers) is list and len(numbers)<=5)
    files=[]
    for n in numbers:
        cine.require(type(n) is int and n in rows,'La referencia no pertenece al proyecto.')
        path=folder/('ref-%d.jpg'%n)
        cine.require(path.is_file() and not path.is_symlink(),'Falta la muestra de la referencia.')
        files.append(path)
    return files

def sample(folder,items,request,stop):
    n=request['numero']
    path=picks(folder,items,[n])[0]
    row=next(a for a in items if a['numero']==n)
    at=request.get('segundo')
    if at is None:return path
    cine.require(type(at) in (float,int) and 0<=at<row.get('seconds',0),'Segundo de vídeo no válido.')
    cine.require(re.fullmatch('[a-f0-9-]{36}',row['_file']))
    src=folder/row['_file']
    cine.require(src.is_file() and not src.is_symlink())
    dest=folder/('instante-%d-%d.jpg'%(n,int(at*1000)))
    if not dest.is_file():
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            image=Path(temp)/'sample.jpg'
            cine.run([cine.FFMPEG,'-loglevel','error','-ss',str(at),*cine.FORMATS,'-i',str(src),'-frames:v','1',
                      '-vf','scale=1280:1280:force_original_aspect_ratio=decrease','-q:v','3',str(image)],stop,35)
            cine.require(image.is_file(),'No se pudo leer el fotograma.')
            image.replace(dest)
    return dest
