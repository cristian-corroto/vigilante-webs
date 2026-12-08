# Vigilante de webs

Cada 15 minutos comprueba que las webs de `webs.json` abren desde las principales operadoras españolas (Movistar, Vodafone, Orange y Digi), usando sondas de [Globalping](https://globalping.io) en conexiones domésticas. Detecta caídas y también bloqueos que solo afectan a una operadora.

Que la portada abra no basta: una web puede responder y no enseñar lo importante. Con `"contenido"` en `webs.json`, además se revisa lo que ve un cliente (`contenido.py`). En una web de fotografía, por ejemplo: que cada sesión cargue su lista de fotos, que las fotos se descarguen y sean imágenes de verdad, y que el portfolio muestre fotos. Si falla, se repite a los 30 s antes de avisar.

Si una web no abre o su contenido falla durante más de su `margen_min`, la tarea falla y GitHub envía un correo. Mientras siga fallando, recuerda cada 6 horas.

- Añadir una web: una línea en `webs.json`; para revisar su contenido, una función en `contenido.py` y su nombre en `"contenido"`.
- Probar a mano: pestaña *Actions* → *Vigilar webs* → *Run workflow*.
- Opcional: secreto `GLOBALPING_TOKEN` (cuenta gratuita) para tener más comprobaciones por hora.
