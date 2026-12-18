"""PII-фильтр: presidio (паттерны/NER spaCy) + GLiNER (zero-shot NER, models/spec/gliner). Редактирует, не удаляет молча: возвращает список находок."""
import os, re
GLINER_DIR = os.environ.get("NOX_GLINER", "/workspace/nox/models/spec/gliner")
LABELS = ["person", "phone number", "email", "address", "passport number", "bank card number", "date of birth"]
_an = _gl = None
def _presidio():
    global _an
    if _an is None:
        import spacy
        from presidio_analyzer import AnalyzerEngine
        from presidio_analyzer.nlp_engine import NlpEngineProvider
        have = set(spacy.util.get_installed_models()); models = []
        for lang, name in (("en", "en_core_web_sm"), ("ru", "ru_core_news_sm")):
            if name in have: models.append({"lang_code": lang, "model_name": name})
        if not models: raise RuntimeError("нет spaCy-моделей (en_core_web_sm/ru_core_news_sm)")
        nlp = NlpEngineProvider(nlp_configuration={"nlp_engine_name": "spacy", "models": models}).create_engine()
        _an = AnalyzerEngine(nlp_engine=nlp, supported_languages=[m["lang_code"] for m in models])
    return _an
def _gliner():
    global _gl
    if _gl is None:
        from gliner import GLiNER
        _gl = GLiNER.from_pretrained(GLINER_DIR, local_files_only=True)
    return _gl
def scan(text, lang="ru", use_gliner=True):
    f = []
    an = _presidio()
    lg = lang if lang in an.supported_languages else "en"
    for r in an.analyze(text=text, language=lg): f.append((r.start, r.end, r.entity_type, float(r.score), "presidio"))
    for rx, tag in ((r"\+?\d[\d\s\-()]{9,}\d", "PHONE"), (r"[\w.+-]+@[\w-]+\.[\w.-]+", "EMAIL")): 
        for m in re.finditer(rx, text): f.append((m.start(), m.end(), tag, 0.9, "regex"))
    if use_gliner:
        for e in _gliner().predict_entities(text, LABELS, threshold=0.5): f.append((e["start"], e["end"], e["label"].upper(), float(e["score"]), "gliner"))
    return sorted(set(f))
def redact(text, **kw):
    f = scan(text, **kw); out = text
    for s, e, t, _, _ in sorted(f, key=lambda x: -x[0]): out = out[:s] + "[" + t + "]" + out[e:]
    return out, f
