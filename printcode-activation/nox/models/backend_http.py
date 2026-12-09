"""HttpBackend: вызов модели через OpenAI-совместимый эндпоинт (llama-swap / llama.cpp server / vLLM) на K1. Готовность: TL2 (K1: живой инференс -> TL4).

Реализует ModelBackend.generate(model, prompt). Логическое имя роли -> имя модели на сервере через model_map (из config.backend.model_map).
Только stdlib (urllib). URL проверяется net_allow (локальные хосты или список владельца state/net_allow.json). Секретов в коде нет:
ключ (если нужен) читается из ФАЙЛА по пути config.backend.api_key_file. Любой вызов требует снятия reference-only (refonly).
Ответ без текста/ошибка HTTP/таймаут = Hold (никаких выдуманных ответов).
"""
from __future__ import annotations
import json, threading, urllib.error, urllib.request
from pathlib import Path
from typing import Optional
from ..common import Hold
from ..safety import net_allow, refonly

MAX_PROMPT = 60000
MAX_RESPONSE_BYTES = 4 << 20


class HttpBackend:
    def __init__(self, base_url: str, model_map: dict, timeout: float = 300.0, max_tokens: int = 4096,
                 temperature: float = 0.2, api_key_file: Optional[str] = None, opener=None):
        self.base_url = base_url.rstrip("/")
        net_allow.check_url(self.base_url)
        self.model_map, self.timeout, self.max_tokens, self.temperature = dict(model_map), timeout, max_tokens, temperature
        self.api_key_file = api_key_file
        self._open = opener or urllib.request.urlopen
        self._tl = threading.local()

    def _headers(self) -> dict:
        h = {"Content-Type": "application/json"}
        if self.api_key_file:
            try:
                key = Path(self.api_key_file).read_text().strip()
            except OSError:
                raise Hold("BACKEND_KEY_FILE_UNREADABLE")
            if key: h["Authorization"] = "Bearer " + key
        return h

    def last_tokens(self) -> int:
        return getattr(self._tl, "tokens", 0)

    def generate(self, model: str, prompt: str, **kw) -> str:
        refonly.require_exec_permission("backend.generate")
        served = self.model_map.get(model)
        if not served or served.startswith("<<"):
            raise Hold("BACKEND_MODEL_NOT_MAPPED:" + model)
        if len(prompt) > MAX_PROMPT:
            raise Hold("PROMPT_TOO_LONG")
        body = json.dumps({"model": served, "messages": [{"role": "user", "content": prompt}],
                           "max_tokens": int(kw.get("max_tokens", self.max_tokens)),
                           "temperature": float(kw.get("temperature", self.temperature)), "stream": False}).encode()
        req = urllib.request.Request(self.base_url + "/chat/completions", data=body, headers=self._headers(), method="POST")
        try:
            with self._open(req, timeout=self.timeout) as r:
                raw = r.read(MAX_RESPONSE_BYTES + 1)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise Hold("BACKEND_UNREACHABLE:" + type(e).__name__)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise Hold("BACKEND_RESPONSE_TOO_LARGE")
        try:
            d = json.loads(raw)
            text = d["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError):
            raise Hold("BACKEND_BAD_RESPONSE")
        if not isinstance(text, str) or not text.strip():
            raise Hold("BACKEND_EMPTY_RESPONSE")
        u = d.get("usage") or {}
        self._tl.tokens = int(u.get("total_tokens") or 0)
        return text
