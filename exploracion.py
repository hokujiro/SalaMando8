"""Miniaturas de las páginas públicas que propone la dirección creativa. Solo HTTPS hacia direcciones globales."""
import html
import ipaddress
import json
import re
import socket
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import cine
from cine import FilmError, require

AGENT=('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) '
       'Version/17.0 Safari/605.1.15')
# Los servicios de vídeo y pines publican la miniatura por oEmbed aunque la página requiera JavaScript.
OEMBED={'tiktok.com':'https://www.tiktok.com/oembed?url=','youtube.com':'https://www.youtube.com/oembed?format=json&url=',
        'youtu.be':'https://www.youtube.com/oembed?format=json&url=','vimeo.com':'https://vimeo.com/api/oembed.json?url=',
        'pinterest.com':'https://www.pinterest.com/oembed.json?url='}
META=re.compile(rb'<meta\s[^>]{0,2000}>',re.I)
PICTURE=re.compile(rb'''(?:property|name)\s*=\s*["'](?:og:image(?::secure_url)?|twitter:image(?::src)?)["']''',re.I)
CONTENT=re.compile(rb'''content\s*=\s*["']([^"']{1,3000})["']''',re.I)


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None


def link(url):
    require(type(url) is str and 0<len(url)<=2000 and url.isprintable() and ' ' not in url,'Enlace no válido.')
    try:parts=urllib.parse.urlsplit(url)
    except ValueError:raise FilmError('Enlace no válido.') from None
    require(parts.scheme=='https' and parts.hostname and not parts.username and parts.port in (None,443),
            'Usa enlaces https públicos sin credenciales.')
    return url


def public(host):
    try:rows=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    except (OSError,UnicodeError):return False
    return bool(rows) and all(ipaddress.ip_address(r[4][0].split('%')[0]).is_global for r in rows)


def get(url,maximum):
    """Cada salto se valida. TLS impide que un nombre público termine en un servicio local sin certificado."""
    for _ in range(5):
        require(public(urllib.parse.urlsplit(link(url)).hostname),'Destino no público.')
        request=urllib.request.Request(url,headers={'User-Agent':AGENT,'Accept-Language':'es,en;q=0.8',
                                       'Accept':'text/html,application/json,image/*;q=0.9,*/*;q=0.5'})
        try:
            with urllib.request.build_opener(Stay()).open(request,timeout=10) as res:
                return res.headers.get_content_type(),res.read(maximum)
        except urllib.error.HTTPError as exc:
            target=exc.headers.get('Location') if exc.code in (301,302,303,307,308) else None
            require(target,'Página no disponible.')
            url=urllib.parse.urljoin(url,target)
        except (OSError,ValueError):
            raise FilmError('Página no disponible.') from None
    raise FilmError('Demasiadas redirecciones.')


def picture(page,base):
    for tag in META.findall(page[:600000]):
        found=PICTURE.search(tag) and CONTENT.search(tag)
        if found:
            return urllib.parse.urljoin(base,html.unescape(found[1].decode('utf-8','replace')))


def thumbnail(url,dest,stop):
    """Guarda un JPEG reducido o devuelve False. Una página inaccesible nunca detiene el encargo."""
    try:
        host=urllib.parse.urlsplit(link(url)).hostname.lower()
        image=data=None
        for domain,endpoint in OEMBED.items():
            if host==domain or host.endswith('.'+domain):
                try:image=json.loads(get(endpoint+urllib.parse.quote(url,safe=''),400000)[1]).get('thumbnail_url')
                except (FilmError,ValueError,AttributeError):pass
                break
        if not image:
            kind,body=get(url,12000000)
            if kind.startswith('image/'):data=body
            else:image=picture(body,url)
        if data is None:
            require(type(image) is str)
            kind,data=get(image,12000000)
            require(kind.startswith('image/'))
        with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
            source,result=Path(temp)/'origen',Path(temp)/'miniatura.jpg'
            source.write_bytes(data)
            # Lado máximo reducido: estas imágenes se adjuntan después a los agentes con visión.
            cine.run([cine.FFMPEG,'-v','error','-y','-protocol_whitelist','file','-f','image2pipe','-i',str(source),
                      '-frames:v','1','-vf',"scale='min(768,iw)':'min(768,ih)':force_original_aspect_ratio=decrease",'-q:v','4',str(result)],stop,40)
            require(result.is_file() and 0<result.stat().st_size<4000000)
            result.replace(dest)
        return True
    except (FilmError,OSError,ValueError,TypeError,AttributeError):
        return False
