# Prompt-Guard — ждёт токен владельца (в чат токен не писать)
1. На K1 (терминал владельца): `install -m 600 /dev/null /workspace/nox/secrets/hf_token && read -rs T && printf %s "$T" > /workspace/nox/secrets/hf_token; unset T`
2. Принять лицензию модели на Hugging Face (аккаунт владельца) — иначе докачка вернёт 403.
3. Докачка: `cd /workspace/nox && HF_TOKEN=$(cat secrets/hf_token) feature_venv/bin/huggingface-cli download meta-llama/Llama-Prompt-Guard-2-86M --local-dir models/spec/prompt-guard` (проверить имя репозитория по Каталогу).
