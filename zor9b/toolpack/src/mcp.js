// Любой сервер MCP → инструменты ядра. Это вход для готовых интеграций (почта, диск, календарь и т. д.).
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js';

export async function mcpTools(name, target) {
  const client = new Client({ name: 'zor', version: '1.0.0' });
  await client.connect(typeof target === 'string' ? new StreamableHTTPClientTransport(new URL(target)) : target);
  const { tools } = await client.listTools();
  const safe = (s) => String(s).replace(/[^\w-]/g, '_');
  return {
    client,
    tools: Object.fromEntries(tools.map((t) => [`${safe(name)}__${safe(t.name)}`, {
      help: String(t.description ?? '').replace(/\s+/g, ' ').replace(/<[^>]*>/g, '').slice(0, 200),
      params: t.inputSchema?.properties ?? {},
      // всё, что сервер не пометил «только чтение», требует согласия пользователя
      effect: t.annotations?.readOnlyHint !== true,
      async run(args) {
        const typed = Object.fromEntries(Object.entries(args).map(([k, v]) => {
          if (t.inputSchema?.properties?.[k]?.type === 'string') return [k, v];
          try { return [k, JSON.parse(v)]; } catch { return [k, v]; }
        }));
        const r = await client.callTool({ name: t.name, arguments: typed });
        const text = r.content.map((c) => c.text ?? `[${c.type}]`).join('\n');
        if (r.isError) throw new Error(text);
        return text;
      },
    }])),
  };
}
