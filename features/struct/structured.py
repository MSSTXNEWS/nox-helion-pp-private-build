"""Структурные ответы: json-repair (починка) + instructor/outlines (схема через OpenAI-совместимый :8200)."""
import json
def repair_json(text):
    import json_repair
    return json_repair.loads(text)
def extract(model_cls, prompt, alias="analyze", base_url="http://127.0.0.1:8200/v1", max_retries=2):
    """Pydantic-схема -> валидный объект. Режим JSON (не tool-calling), т.к. llama.cpp-бэкенды."""
    import instructor, openai
    cl = instructor.from_openai(openai.OpenAI(base_url=base_url, api_key="none"), mode=instructor.Mode.JSON)
    return cl.chat.completions.create(model=alias, response_model=model_cls, max_retries=max_retries, messages=[{"role": "user", "content": prompt}])
def grammar_for(model_cls):
    """JSON-schema строкой для llama.cpp response_format/grammar (outlines генерирует regex/CFG из схемы)."""
    return json.dumps(model_cls.model_json_schema(), ensure_ascii=False)
