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

from contenido import comprobar_contenido

API = 'https://api.globalping.io/v1/measurements'
OPERADORAS = {3352: 'Movistar', 12430: 'Vodafone', 12479: 'Orange', 57269: 'Digi'}
RECORDATORIO_H = 6          # mientras siga fallando, se vuelve a avisar cada 6 h
ESTADO = 'estado/estado.json'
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
            print(f"   {OPERADORAS.get(asn, asn)} ({r['probe'].get('city')}): {x.get('statusCode') or x.get('status')} {(x.get('rawOutput') or '')[:120]!r}")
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


def main():
    webs = json.load(open('webs.json', encoding='utf-8'))
    try:
        estado = json.load(open(ESTADO, encoding='utf-8'))
    except (OSError, ValueError):
        estado = {}
    ahora = time.time()
    avisos, resumen = [], ['| Web | Estado |', '|---|---|']

    def anotar(clave, web, fallo, ok_texto):
        """Lleva la cuenta de cada fallo (desde cuándo, último aviso) y decide si avisar."""
        if not fallo:
            if clave in estado:
                print(f'   {clave}: recuperada')
            estado.pop(clave, None)
            resumen.append(f'| {clave} | {ok_texto} |')
            return
        e = estado.setdefault(clave, {'desde': ahora, 'avisado': 0})
        mins = (ahora - e['desde']) / 60
        texto = f"{clave}: {fallo} desde hace {mins:.0f} min ({web['url']})"
        resumen.append(f'| {clave} | **{fallo}** ({mins:.0f} min) |')
        print('   ' + texto)
        if mins >= web.get('margen_min', 0) and ahora - e['avisado'] >= RECORDATORIO_H * 3600:
            e['avisado'] = ahora
            avisos.append(texto)

    for web in webs:
        n = web['nombre']
        print(f'· {n}')
        try:
            fallan, sin_sonda = comprobar(web)
            nota = f" (sin sonda en {', '.join(sin_sonda)})" if sin_sonda else ''
            anotar(n, web, f"no abre en {', '.join(fallan)}" if fallan else None, f'OK{nota}')
        except urllib.error.HTTPError as e:
            print(f'   Globalping no disponible ({e.code}); se reintenta en la próxima')
            resumen.append(f'| {n} | sin comprobar (Globalping {e.code}) |')
        if web.get('contenido'):
            problemas = revisar_contenido(web)
            anotar(f'{n} · fotos', web, '; '.join(problemas) if problemas else None, 'OK (sesiones y portfolio)')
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
