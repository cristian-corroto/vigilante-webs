# Vigilante de webs

Cada 15 minutos comprueba que las webs de `webs.json` abren desde las principales operadoras españolas (Movistar, Vodafone, Orange y Digi), usando sondas de [Globalping](https://globalping.io) en conexiones domésticas. Detecta caídas y también bloqueos que solo afectan a una operadora.

Si una web no abre durante más de su `margen_min`, la tarea falla y GitHub envía un correo. Mientras siga fallando, recuerda cada 6 horas.

- Añadir una web: una línea en `webs.json`.
- Probar a mano: pestaña *Actions* → *Vigilar webs* → *Run workflow*.
- Opcional: secreto `GLOBALPING_TOKEN` (cuenta gratuita) para tener más comprobaciones por hora.
