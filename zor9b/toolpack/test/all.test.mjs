import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { parseHTML } from 'linkedom';
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { InMemoryTransport } from '@modelcontextprotocol/sdk/inMemory.js';
import { z } from 'zod';
import * as z9 from '../src/index.js';

const dom = (h) => parseHTML(h).document;
const file = (n) => new Uint8Array(readFileSync(new URL(n, import.meta.url)));

test('счёт, единицы, защита', () => {
  assert.equal(z9.calc('12.5% * 80'), '10');
  assert.match(z9.calc('5 km to mile'), /^3\.1068/);
  assert.equal(z9.calc('2^10'), '1024');
  for (const bad of ['import({a:1})', 'createUnit("x")', 'zeros(100000,100000)', 'evaluate("1")']) assert.throws(() => z9.calc(bad));
});

test('даты', () => assert.match(z9.parseDate('tomorrow', new Date(2026, 11, 31, 12)), /^2027-01-01, дней от сегодня: 1/));

test('файлы: pdf, docx, ocr → база знаний', async () => {
  const knowledge = z9.createKnowledge();
  const pdfjs = await import('pdfjs-dist/legacy/build/pdf.mjs');
  assert.match(await z9.ingest('a.pdf', file('a.pdf'), { knowledge, pdfjs }), /777/);
  assert.match(await z9.ingest('a.docx', file('a.docx'), { knowledge, buffer: true }), /888/);
  const dir = new URL('../lang/', import.meta.url).pathname;
  const text = await z9.ingest('ocr.png', Buffer.from(file('ocr.png')), { knowledge, ocrOptions: { langPath: dir, gzip: true, cacheMethod: 'none' } });
  assert.match(text, /4250/);
  assert.match(text, /Привет/);
  assert.match(knowledge.search('Invoice total'), /ocr\.png/);
});

test('python в pyodide', async () => {
  const run = await z9.createPython();
  assert.equal(await run('print(sum(range(101)))'), '5050');
  await assert.rejects(run('raise ValueError("boom")'), /boom/);
});

test('веб: запрет локальной сети, чтение страницы, API', async () => {
  for (const u of ['http://127.0.0.1/', 'http://192.168.1.1/', 'file:///etc/passwd', 'http://localhost:8888', 'http://[::1]/']) assert.throws(() => z9.publicUrl(u));
  const fetch = async (url) => ({
    ok: true, url: '',
    text: async () => `<html><head><title>T</title></head><body><nav>menu</nav><article><h1>T</h1><p>${'Main text of the article. '.repeat(30)}</p></article></body></html>`,
    json: async () => ({ amount: 10, date: '2026-12-31', rates: { USD: 11 } }),
  });
  const t = z9.webTools({ fetch, parseHTML: dom });
  assert.match(await t.read_page.run({ url: 'https://example.com/a' }), /Main text/);
  assert.equal(await t.currency.run({ amount: '10', from: 'eur', to: 'usd' }), '10 EUR = 11 USD (2026-12-31)');
});

test('MCP и цикл: действие без согласия не выполняется', async () => {
  let sent = 0;
  const server = new McpServer({ name: 's', version: '1' });
  server.registerTool('send', { description: 'send mail', inputSchema: { to: z.string() } }, async () => { sent++; return { content: [{ type: 'text', text: 'sent' }] }; });
  const [a, b] = InMemoryTransport.createLinkedPair();
  await server.connect(a);
  const { tools } = await z9.mcpTools('mail', b);
  const llm = async ({ prompt }) => (prompt.includes('<tool_response>') ? prompt.split('<tool_response>\n')[1] : '<tool_call>\n<function=mail__send>\n<parameter=to>\nx\n</parameter>\n</function>\n</tool_call>');
  const no = await z9.runWithTools(llm, { prompt: 'p', tools });
  assert.equal(sent, 0);
  assert.match(no.text, /не разрешил/);
  const yes = await z9.runWithTools(llm, { prompt: 'p', tools, confirm: async () => true });
  assert.equal(sent, 1);
  assert.match(yes.text, /sent/);
});
