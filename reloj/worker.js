// Reloj externo: lanza el workflow «Vigilar webs» a su hora exacta.
// El cron de GitHub Actions no garantiza la hora y en horas de carga se salta
// ejecuciones; los Cron Triggers de Cloudflare Workers sí la cumplen.
export default {
  async scheduled(evento, env) {
    const url = `https://api.github.com/repos/${env.REPO}/actions/workflows/${env.WORKFLOW}/dispatches`;
    const r = await fetch(url, {
      method: 'POST',
      headers: {
        authorization: `Bearer ${env.GITHUB_TOKEN.trim()}`,   // sin saltos de línea sobrantes
        accept: 'application/vnd.github+json',
        'x-github-api-version': '2022-11-28',
        'user-agent': 'vigilante-webs-reloj',
      },
      body: JSON.stringify({ ref: env.RAMA }),
    });
    // 204 = lanzado. Si no, el error queda en los registros del Worker.
    if (r.status !== 204) throw new Error(`GitHub respondió ${r.status}: ${await r.text()}`);
  },
};
