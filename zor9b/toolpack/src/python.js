// Python в браузере (Pyodide). Запускать только внутри песочницы без chrome.* и без сети (см. README).
export async function createPython(options = {}) {
  const { loadPyodide } = await import('pyodide');
  const py = await loadPyodide({ jsglobals: Object.create(null), ...options });
  return async (code) => {
    let out = '';
    const write = { batched: (s) => { if (out.length < 8000) out += `${s}\n`; } };
    py.setStdout(write);
    py.setStderr(write);
    const globals = py.globals.get('dict')();
    try {
      await py.loadPackagesFromImports(code);
      const last = await py.runPythonAsync(code, { globals });
      if (last !== undefined) out += String(last);
      last?.destroy?.();
    } finally { globals.destroy(); }
    return out.trim() || '(нет вывода)';
  };
}

export const pythonTools = (run) => ({
  python: { help: 'run Python code and see printed output; use for math and checking code', params: { code: 'string' }, run: ({ code }, o) => run(code, o) },
});
