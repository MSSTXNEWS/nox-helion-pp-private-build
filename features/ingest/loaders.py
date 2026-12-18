"""Загрузчики документов (готовое): trafilatura (web/HTML), markitdown (офис/PDF/etc), docling (сложные PDF/таблицы/OCR-структура)."""
import os
def load(src, mode="auto"):
    """src: URL или путь. -> {'text','format','engine'}. Бросает исключение при ошибке; ничего не имитирует."""
    if src.startswith(("http://", "https://")):
        import trafilatura
        d = trafilatura.fetch_url(src)
        if not d: raise RuntimeError("fetch failed: " + src)
        t = trafilatura.extract(d, output_format="markdown", include_tables=True, include_links=True)
        if not t: raise RuntimeError("no extractable text")
        return {"text": t, "format": "markdown", "engine": "trafilatura"}
    ext = os.path.splitext(src)[1].lower()
    if mode == "docling" or (mode == "auto" and ext == ".pdf" and os.environ.get("NOX_DOCLING", "0") == "1"):
        from docling.document_converter import DocumentConverter
        return {"text": DocumentConverter().convert(src).document.export_to_markdown(), "format": "markdown", "engine": "docling"}
    if ext in (".html", ".htm"):
        import trafilatura
        t = trafilatura.extract(open(src, encoding="utf-8", errors="replace").read(), output_format="markdown", include_tables=True)
        if t: return {"text": t, "format": "markdown", "engine": "trafilatura"}
    from markitdown import MarkItDown
    return {"text": MarkItDown().convert(src).text_content, "format": "markdown", "engine": "markitdown"}
