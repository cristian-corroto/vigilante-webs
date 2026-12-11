<div align="center">

<img src=".github/readme/portada.webp" alt="Vigilante de webs: que la web responda no significa que funcione. Revisa cada 15 minutos desde Movistar, Vodafone, Orange y Digi, y comprueba el contenido como un cliente." width="100%">

<br>

**Comprueba cada 15 minutos que tus webs abren desde las cuatro grandes operadoras españolas<br>y que el cliente ve lo importante. Si algo falla, avisa por correo. Sin servidores y sin coste.**

<br>

[![Pruebas](https://github.com/cristian-corroto/vigilante-webs/actions/workflows/pruebas.yml/badge.svg)](https://github.com/cristian-corroto/vigilante-webs/actions/workflows/pruebas.yml)
<br>
<img src=".github/readme/insignias/python.svg" alt="Python 3.12, sin dependencias">
<img src=".github/readme/insignias/actions.svg" alt="GitHub Actions, cada 15 minutos">
<img src=".github/readme/insignias/cloudflare.svg" alt="Cloudflare Workers como reloj">
<img src=".github/readme/insignias/globalping.svg" alt="Globalping, 4 operadoras">
<img src=".github/readme/insignias/coste.svg" alt="Coste: 0 euros al mes">
<a href="LICENSE"><img src=".github/readme/insignias/licencia.svg" alt="Licencia MIT"></a>

[El problema](#el-problema) · [Cómo funciona](#cómo-funciona) · [Decisiones técnicas](#decisiones-técnicas) · [Úsalo con tus webs](#úsalo-con-tus-webs) · [Pruebas](#pruebas)

</div>

<br>

## El problema

Una actualización de seguridad cambió cómo el servidor de una web comprimía sus respuestas. Todo parecía en orden: el servidor respondía, la portada cargaba y el monitor de disponibilidad marcaba **100 %**. Pero la galería, donde los clientes de un fotógrafo ven y descargan sus fotos, se había quedado vacía: el navegador recibía datos ilegibles. Nadie se enteró hasta que un cliente avisó de que la web «no funcionaba».

Los monitores habituales tienen dos puntos ciegos:

1. **Solo miran si la página responde**, no si enseña lo que importa al negocio.
2. **Miden desde centros de datos**, casi siempre fuera de España. No ven un fallo que afecte solo a los clientes de una operadora, como los bloqueos de direcciones IP que algunas aplican durante los partidos de fútbol.

Este vigilante cubre los dos: comprueba la web **desde conexiones domésticas** de Movistar, Vodafone, Orange y Digi, y **revisa el contenido** como lo haría un cliente.

## En 30 segundos

- 📡 **Desde España, operadora a operadora.** Sondas de [Globalping](https://globalping.io) en casas reales. Si una web abre en Movistar pero no en Digi, lo dice.
- 👀 **Como un cliente.** Además de la portada, pide los datos y las fotos que pediría el navegador y comprueba que cada foto es una imagen de verdad.
- 🤝 **Sin falsas alarmas.** Antes de avisar, dos sondas más confirman el fallo y el contenido se vuelve a revisar a los 30 segundos. Si el servicio de sondas no responde, esa ronda queda «sin comprobar» y no culpa a la web; si las operadoras abren la web y solo falla la conexión desde GitHub, espera 30 minutos antes de avisar.
- ⏱️ **Avisos con criterio.** Cada web tiene su margen: una tienda avisa al primer fallo, un blog tras 2 horas. Mientras siga caída, recuerda cada 6 horas, sin llenar la bandeja.
- 💸 **0 € al mes.** GitHub Actions, un Worker de Cloudflare y sondas gratuitas. Sin servidores, sin base de datos y sin dependencias de Python.

## Cómo funciona

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/readme/como-funciona-oscuro.webp">
  <img src=".github/readme/como-funciona-claro.webp" alt="Cuatro pasos. 1, reloj: un Cron Trigger de Cloudflare Workers lanza la tarea cada 15 minutos. 2, ejecución: GitHub Actions ejecuta vigilar.py, que lee webs.json. 3A: comprueba que la web abre desde conexiones domésticas de Movistar, Vodafone, Orange y Digi; si falla, lo confirman 2 sondas más. 3B: revisa el contenido como un cliente; si falla, se repite a los 30 segundos. 4, aviso: si el fallo supera el margen de la web, la tarea falla y GitHub envía un correo, con recordatorio cada 6 horas." width="100%">
</picture>

La tarea termina en verde si todo va bien. Si una web supera su margen de fallo, termina en rojo y **GitHub envía el correo de aviso**: no hace falta ningún servicio de notificaciones ni guardar más secretos. Cada ejecución deja además un resumen en la pestaña *Actions*:

| Web | Estado |
|---|---|
| Tienda | OK en 4 operadoras |
| Tienda · contenido | OK |
| Blog | **no abre en Digi** (35 min) |

### Así se ve un fallo

Una ejecución real con dos webs: una que funciona y otra que responde con error a propósito.

<p align="center">
  <img src=".github/readme/ejecucion-real.webp" alt="Terminal: el portfolio abre en las 4 operadoras; la web de prueba responde HTTP 503 en todas. Las primeras cuatro líneas son la primera medición y las ocho siguientes, la confirmación con dos sondas más por operadora. Termina con un aviso y código de salida 1." width="100%">
</p>

<p align="center"><sub>Primero una sonda por operadora; como fallan, se repite con dos sondas más en cada una. Solo entonces avisa.</sub></p>

## Decisiones técnicas

| Decisión | Por qué |
|---|---|
| **Sondas domésticas filtradas por operadora** (Globalping, por número de sistema autónomo) | Un monitor desde un centro de datos no ve lo que ve un cliente en su casa: ni un bloqueo de una operadora ni un fallo de su red. |
| **Segunda opinión antes de dar una operadora por caída** | Una sonda doméstica puede fallar por sí sola (un router reiniciado, mala conexión). Se repite con dos sondas más de esa operadora y basta con que una abra. |
| **Comprobación de contenido aparte** (`contenido.py`) | El fallo que dio origen al proyecto devolvía `200 OK` con la galería vacía. Lo que importa es lo que ve el cliente, no el código HTTP. |
| **Pedir respuestas comprimidas y validar la firma de cada imagen** | Reproduce lo que hace un navegador. Así se detecta una respuesta mal comprimida o una página de error servida como si fuera una foto, aunque el servidor diga `200`. |
| **El aviso es el propio fallo de la tarea** | GitHub ya avisa por correo cuando falla un workflow. Cero integraciones y nada más que configurar. |
| **Estado en la caché de Actions** | Para saber desde cuándo falla una web y cuándo se avisó por última vez basta un JSON pequeño. Sin base de datos ni servidor. |
| **Reloj externo con Cloudflare Workers** | El cron de GitHub Actions no garantiza la hora: en este repositorio lanzó solo 6 ejecuciones programadas en tres días y medio, cuando tocaban más de 300. Un Cron Trigger de Cloudflare lanza la tarea a su hora y el cron de GitHub queda de respaldo. |
| **Minutos 7, 22, 37 y 52** | GitHub aconseja evitar las horas en punto, cuando más carga tiene, y los minutos redondos son los que más tareas acumulan. |
| **Solo la biblioteca estándar de Python** | Nada que instalar ni mantener al día, arranca en segundos y no hay dependencias que puedan traer vulnerabilidades. |
| **Marca de actividad mensual** | GitHub pausa las tareas programadas de los repositorios sin actividad en 60 días. Si pasan 30 sin cambios, la tarea deja una marca para seguir activa. |

### Límites conocidos

- Comprueba desde fuera y por HTTP: no ejecuta JavaScript. Las comprobaciones de contenido piden directamente los datos que pediría el navegador.
- Cada comprobación de contenido se escribe para su web. Son pocas líneas, pero no se generan solas.
- Las sondas de Globalping son voluntarias. Si en un momento no hay sonda de una operadora, el resumen lo indica en vez de darla por buena o por caída.

## Úsalo con tus webs

1. **Haz un fork** de este repositorio y pon tus webs en `webs.json`:

   ```json
   [
     { "nombre": "Tienda", "url": "https://mitienda.es/", "margen_min": 0, "contenido": "tienda" },
     { "nombre": "Blog", "url": "https://miblog.es/", "margen_min": 120 }
   ]
   ```

   `margen_min` son los minutos que puede fallar antes de avisar. `contenido` es opcional (ver abajo).

2. **Activa GitHub Actions** en tu fork. Para probar a mano: *Actions* → *Vigilar webs* → *Run workflow*.
3. **Comprueba que recibes los correos de fallos**: en las notificaciones de tu cuenta de GitHub, apartado *Actions*.
4. **Opcional, el reloj exacto:** despliega `reloj/` en Cloudflare Workers con un token de GitHub limitado a tu repositorio (permiso *Actions*: lectura y escritura). Los pasos están al principio de `reloj/wrangler.toml`.
5. **Opcional:** añade el secreto `GLOBALPING_TOKEN` (cuenta gratuita) si vigilas muchas webs y necesitas más mediciones por hora.

Para ejecutarlo en tu ordenador: `python vigilar.py`, o `WEBS=otro.json python vigilar.py` para usar otra lista.

### Añadir una comprobación de contenido

Una comprobación es una función que recibe la dirección de la web y devuelve la lista de problemas (vacía si todo va bien). `contenido.py` trae las piezas para pedir páginas como un navegador y validar fotos:

```python
def tienda(base):
    """La portada enseña productos y su primera foto se descarga."""
    status, _, html = pedir(base)
    fotos = re.findall(r'<img[^>]+src="(/productos/[^"]+)"', html.decode())
    if not fotos:
        return ['la portada no muestra productos']
    return foto(base, fotos[0], 'foto de producto')


COMPROBACIONES = {'jothanph': jothanph, 'tienda': tienda}
```

En el repositorio hay una completa para la web de un fotógrafo: recorre cada sesión publicada, comprueba que su lista de fotos se puede leer y descarga la primera y la última foto de la sesión más reciente y de la más antigua, además del portfolio.

## Pruebas

18 pruebas sin red, con Globalping y las webs simuladas. Cubren cuándo se avisa (margen, recordatorio y recuperación), la segunda opinión entre sondas, el bloqueo de una sola operadora, la validación de imágenes y el reintento del contenido. Se ejecutan en cada cambio con GitHub Actions.

```bash
python -m unittest discover -s pruebas -v
```

## Estructura

```
vigilante-webs/
├── vigilar.py              # mide desde las operadoras, lleva el estado y decide si avisar
├── contenido.py            # comprobaciones de contenido: lo que debe ver un cliente
├── webs.json               # qué webs vigilar, su margen y su comprobación de contenido
├── pruebas/
│   └── test_vigilante.py   # pruebas sin red
├── reloj/
│   ├── worker.js           # Cron Trigger de Cloudflare que lanza la tarea a su hora
│   └── wrangler.toml       # configuración y pasos de despliegue
└── .github/
    ├── workflows/
    │   ├── vigilar.yml     # la tarea de vigilancia (con cron de respaldo)
    │   └── pruebas.yml     # pruebas en cada cambio
    └── readme/             # imágenes de este README y sus fuentes HTML
```

## Autor

**Cristian Corroto**, estudiante de último curso de Desarrollo de Aplicaciones Multiplataforma.

Mantengo la web de un fotógrafo y, después de aquel fallo, quise una lista de comprobación que no dependiera de que alguien avisara. Decidí medir desde las operadoras que usan sus clientes, revisar lo que ven y no solo si la página responde, y que todo funcionara sin coste ni servidores que mantener. Cuando comprobé que el cron de GitHub se saltaba ejecuciones, lo medí y añadí un reloj externo.

[cristiancorroto.com](https://cristiancorroto.com) · [LinkedIn](https://www.linkedin.com/in/cristian-corroto) · [GitHub](https://github.com/cristian-corroto)

<br>

<sub>© 2026 Cristian Corroto · Código bajo [licencia MIT](LICENSE). Movistar, Vodafone, Orange, Digi, GitHub, Cloudflare y Globalping son marcas de sus respectivos propietarios; este proyecto no está vinculado a ninguno de ellos.</sub>
