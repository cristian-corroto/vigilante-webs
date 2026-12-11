"""Comprobaciones de contenido: que lo importante de una web se vea, no solo
que la portada responda. Se hacen desde el propio runner de GitHub (una vez
por web, no por operadora) y repiten lo que hace el navegador de un cliente.

Cada comprobación devuelve una lista de problemas (vacía si todo va bien)."""
import gzip
import json
import re
import urllib.error
import urllib.request
from urllib.parse import urljoin

CABECERAS = {
    'user-agent': 'Mozilla/5.0 (vigilante-webs)',
    # Como un navegador: pide comprimido. Así se detecta una respuesta mal
    # comprimida (p. ej. gzip sin su cabecera, o comprimido dos veces).
    'accept-encoding': 'gzip',
}


def pedir(url, timeout=30):
    req = urllib.request.Request(url, headers=CABECERAS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        cuerpo = r.read()
        if (r.headers.get('content-encoding') or '').lower() == 'gzip':
            cuerpo = gzip.decompress(cuerpo)
        return r.status, (r.headers.get('content-type') or ''), cuerpo


def es_imagen(cuerpo):
    return (cuerpo[:3] == b'\xff\xd8\xff'                       # JPEG
            or cuerpo[:8] == b'\x89PNG\r\n\x1a\n'                 # PNG
            or (cuerpo[:4] == b'RIFF' and cuerpo[8:12] == b'WEBP')  # WebP
            or cuerpo[4:12] in (b'ftypavif', b'ftypheic'))       # AVIF/HEIC


def foto(base, ruta, que):
    """Descarga una foto y comprueba que es una imagen de verdad."""
    try:
        status, tipo, cuerpo = pedir(urljoin(base, ruta))
    except (urllib.error.URLError, OSError) as e:
        return [f'{que} no descarga ({ruta}): {e}']
    if status != 200 or not tipo.startswith('image/') or len(cuerpo) < 1000 or not es_imagen(cuerpo):
        return [f'{que} no es una imagen válida ({ruta}): HTTP {status}, {tipo}, {len(cuerpo)} B']
    return []


def jothanph(base):
    """Sesiones: cada sesión de la agenda carga su lista de fotos (JSON
    legible) y sus fotos se descargan; además, fotos del portfolio."""
    problemas = []
    status, _, html = pedir(urljoin(base, '/sesiones'))
    html = html.decode('utf-8', 'replace').replace('\\"', '"')
    if status != 200:
        return [f'/sesiones responde HTTP {status}']
    dias = list(dict.fromkeys(re.findall(r'"id":"(ses-[A-Za-z0-9_-]+)"', html)))
    if not dias:
        return ['/sesiones no lista ninguna sesión']

    con_fotos = []
    for d in dias:
        try:
            status, _, cuerpo = pedir(urljoin(base, f'/api/sesiones/{d}'))
            dia = json.loads(cuerpo)['dia']
        except urllib.error.HTTPError as e:
            problemas.append(f'la sesión {d} no carga sus fotos: HTTP {e.code}')
            continue
        except (ValueError, KeyError, OSError) as e:
            problemas.append(f'la sesión {d} devuelve una lista de fotos ilegible ({type(e).__name__})')
            continue
        fotos = [f for s in dia.get('slots', []) for f in s.get('images', [])]
        if fotos:
            con_fotos.append((d, fotos))
    if not problemas and not con_fotos:
        problemas.append('ninguna sesión tiene fotos publicadas')

    # Primera y última foto de la sesión más reciente y de la más antigua.
    for d, fotos in {id(x): x for x in con_fotos[:1] + con_fotos[-1:]}.values():
        for f in (fotos[0], fotos[-1]):
            problemas += foto(base, f['thumb'], f'foto de la sesión {d}')

    portadas = list(dict.fromkeys(re.findall(r'"cover":"(/[^"]+)"', html)))[:2]
    for p in portadas:
        problemas += foto(base, p, 'portada de sesión')

    status, _, inicio = pedir(urljoin(base, '/portfolio'))
    rutas = list(dict.fromkeys(re.findall(r'/imagen\?src=[^"\s]+?w=640[^"\s]*', inicio.decode('utf-8', 'replace'))))
    if not rutas:
        problemas.append('el portfolio no muestra fotos')
    for r in rutas[:2]:
        problemas += foto(base, r.replace('&amp;', '&'), 'foto del portfolio')
    return problemas


COMPROBACIONES = {'jothanph': jothanph}
NO_REVISADO = 'no se pudo revisar el contenido'   # fallo de red desde el runner, no de la web


def comprobar_contenido(web):
    """Problemas de contenido de la web; lista vacía si todo va bien o si la
    web no tiene comprobación de contenido."""
    nombre = web.get('contenido')
    if not nombre:
        return []
    try:
        return COMPROBACIONES[nombre](web['url'])
    except (urllib.error.URLError, OSError) as e:
        return [f'{NO_REVISADO}: {e}']
