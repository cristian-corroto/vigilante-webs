"""Comprueba cada web desde las principales operadoras españolas (Globalping)
y falla (GitHub avisa por correo) si alguna no abre durante más de su margen."""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urlsplit

from contenido import NO_REVISADO, comprobar_contenido

API = 'https://api.globalping.io/v1/measurements'
OPERADORAS = {3352: 'Movistar', 12430: 'Vodafone', 12479: 'Orange', 57269: 'Digi'}
RECORDATORIO_H = 6          # mientras siga fallando, se vuelve a avisar cada 6 h
MARGEN_RED_MIN = 30         # si solo falla la red del runner, se espera antes de avisar
ESTADO = 'estado/estado.json'
WEBS = os.environ.get('WEBS', 'webs.json')
TOKEN = os.environ.get('GLOBALPING_TOKEN', '')


def api(url, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None,
                                 headers={'content-type': 'application/json', 'user-agent': 'vigilante-webs'})
    if TOKEN:
        req.add_header('authorization', f'Bearer {TOKEN}')
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def medir(url, asns, sondas=1):
    u = urlsplit(url)
    pedido = {
        'type': 'http', 'target': u.hostname,
        'locations': [{'magic': f'ES+AS{a}', 'limit': sondas} for a in asns],
        'measurementOptions': {'protocol': 'HTTPS', 'request': {'method': 'GET', 'path': u.path or '/'}},
    }
    mid = api(API, pedido)['id']
    for _ in range(30):
        time.sleep(2)
        d = api(f'{API}/{mid}')
        if d['status'] != 'in-progress':
            break
    res = {}
    for r in d['results']:
        asn, x = r['probe']['asn'], r['result']
        ok = x.get('status') == 'finished' and 200 <= (x.get('statusCode') or 0) < 400
        res[asn] = res.get(asn, False) or ok   # basta una sonda que abra
        if not ok:
            motivo = f"HTTP {x['statusCode']}" if x.get('statusCode') else \
                f"{x.get('status')}: {(x.get('rawOutput') or '').strip()[:100]}"
            print(f"   {OPERADORAS.get(asn, asn)} ({r['probe'].get('city')}): {motivo}")
    return res


def comprobar(web):
    res = medir(web['url'], list(OPERADORAS))
    malas = [a for a, ok in res.items() if not ok]
    if malas:   # segunda opinión con otras sondas para no avisar por un fallo de la sonda
        res.update({a: ok for a, ok in medir(web['url'], malas, sondas=2).items()})
    sin_sonda = [OPERADORAS[a] for a in OPERADORAS if a not in res]
    return [OPERADORAS[a] for a, ok in res.items() if not ok], sin_sonda


def revisar_contenido(web):
    problemas = comprobar_contenido(web)
    if problemas:   # segunda opinión: no avisar por un fallo pasajero
        print('   contenido con fallos; se repite en 30 s: ' + '; '.join(problemas))
        time.sleep(30)
        problemas = comprobar_contenido(web)
    return problemas


def registrar(estado, clave, fallo, margen_min, ahora):
    """Lleva la cuenta de cada fallo (desde cuándo y último aviso).

    Devuelve los minutos que lleva fallando (None si está bien) y si toca avisar:
    solo cuando supera su margen y, mientras siga fallando, cada RECORDATORIO_H."""
    if not fallo:
        estado.pop(clave, None)
        return None, False
    e = estado.setdefault(clave, {'desde': ahora, 'avisado': 0})
    mins = (ahora - e['desde']) / 60
    avisar = mins >= margen_min and ahora - e['avisado'] >= RECORDATORIO_H * 3600
    if avisar:
        e['avisado'] = ahora
    return mins, avisar


def margen_contenido(web, problemas):
    """Si las operadoras abren la web y lo único que falla es la conexión desde
    el runner de GitHub, no es lo que ve un cliente: se espera MARGEN_RED_MIN."""
    margen = web.get('margen_min', 0)
    if problemas and all(p.startswith(NO_REVISADO) for p in problemas):
        return max(margen, MARGEN_RED_MIN)
    return margen


def main():
    webs = json.load(open(WEBS, encoding='utf-8'))
    try:
        estado = json.load(open(ESTADO, encoding='utf-8'))
    except (OSError, ValueError):
        estado = {}
    ahora = time.time()
    avisos, resumen = [], ['| Web | Estado |', '|---|---|']

    def anotar(clave, web, fallo, ok_texto):
        if not fallo and clave in estado:
            print(f'   {clave}: recuperada')
        mins, avisar = registrar(estado, clave, fallo, web.get('margen_min', 0), ahora)
        if mins is None:
            print(f'   {clave}: {ok_texto}')
            resumen.append(f'| {clave} | {ok_texto} |')
            return
        texto = f"{clave}: {fallo} desde hace {mins:.0f} min ({web['url']})"
        resumen.append(f'| {clave} | **{fallo}** ({mins:.0f} min) |')
        print('   ' + texto)
        if avisar:
            avisos.append(texto)

    for web in webs:
        n = web['nombre']
        print(f'· {n}')
        try:
            fallan, sin_sonda = comprobar(web)
            nota = f" (sin sonda en {', '.join(sin_sonda)})" if sin_sonda else ''
            anotar(n, web, f"no abre en {', '.join(fallan)}" if fallan else None, f'OK en {len(OPERADORAS) - len(sin_sonda)} operadoras{nota}')
        except (urllib.error.URLError, TimeoutError) as e:   # fallo de Globalping, no de la web
            motivo = getattr(e, 'code', None) or type(e).__name__
            print(f'   Globalping no disponible ({motivo}); se reintenta en la próxima')
            resumen.append(f'| {n} | sin comprobar (Globalping {motivo}) |')
        if web.get('contenido'):
            problemas = revisar_contenido(web)
            anotar(f'{n} · contenido', {**web, 'margen_min': margen_contenido(web, problemas)},
                   '; '.join(problemas) if problemas else None, 'OK')
    os.makedirs(os.path.dirname(ESTADO), exist_ok=True)
    json.dump(estado, open(ESTADO, 'w', encoding='utf-8'))
    hora = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    with open(os.environ.get('GITHUB_STEP_SUMMARY', os.devnull), 'a', encoding='utf-8') as f:
        f.write(f'## Vigilante de webs · {hora}\n\n' + '\n'.join(resumen) + '\n')
        if avisos:
            f.write('\n### Aviso\n' + '\n'.join(f'- {a}' for a in avisos) + '\n')
    if avisos:
        print('\nAVISO:\n' + '\n'.join(avisos), file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
