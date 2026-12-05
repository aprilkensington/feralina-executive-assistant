// FERALINA Executive Assistant: AI sorting for members.
// Env vars (Vercel > Settings > Environment Variables):
//   OPENAI_API_KEY  your OpenAI key
//   MEMBER_CODES    comma-separated member codes, e.g. ROSE-4821,HARE-1193
//   OPENAI_MODEL    optional, defaults to gpt-4o-mini
export default async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).json({ error: 'POST only' });
  const codes = (process.env.MEMBER_CODES || '').split(',').map(c => c.trim()).filter(Boolean);
  const code = String(req.headers['x-member-code'] || '').trim();
  if (!code || !codes.includes(code)) return res.status(401).json({ error: 'not a member' });

  const body = typeof req.body === 'string' ? JSON.parse(req.body || '{}') : (req.body || {});
  if (body.task === 'check') return res.status(200).json({ ok: true });
  if (!['sort', 'inbox'].includes(body.task)) return res.status(400).json({ error: 'unknown task' });
  const prompt = String(body.prompt || '');
  if (!prompt || prompt.length > 20000) return res.status(400).json({ error: 'bad prompt' });

  try {
    const r = await fetch('https://api.openai.com/v1/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${process.env.OPENAI_API_KEY}` },
      body: JSON.stringify({
        model: process.env.OPENAI_MODEL || 'gpt-4o-mini',
        response_format: { type: 'json_object' },
        temperature: 0.4,
        messages: [{ role: 'user', content: prompt }]
      })
    });
    if (!r.ok) return res.status(502).json({ error: 'ai unavailable' });
    const j = await r.json();
    return res.status(200).json(JSON.parse(j.choices[0].message.content));
  } catch (e) {
    return res.status(500).json({ error: 'ai failed' });
  }
}
