// v3.8.0 bot ne banaya - GitHub par nahi (.gitignore). sabhisaab.com/api/* -> services worker
const W = 'https://sabhisaab-leads.mkpandey1989.workers.dev', PK = 'aBXjfKlLFCgCUh51xdWHow_MtwpeHxbJ';
export async function onRequest(ctx) {
  const r = ctx.request, u = new URL(r.url);
  const h = new Headers({'content-type': r.headers.get('content-type') || 'application/json', 'origin': 'https://sabhisaab.com',
    'x-sh-pk': PK, 'x-sh-ip': r.headers.get('cf-connecting-ip') || ''});
  const init = {method: r.method, headers: h};
  if (!['GET', 'HEAD'].includes(r.method)) init.body = await r.text();
  try {
    const res = await fetch(W + u.pathname + u.search, init);
    return new Response(res.body, {status: res.status, headers: {'content-type': 'application/json', 'cache-control': 'no-store'}});
  } catch (e) {
    return new Response(JSON.stringify({error: 'server se jawab nahi - dobara koshish'}), {status: 502, headers: {'content-type': 'application/json'}});
  }
}
