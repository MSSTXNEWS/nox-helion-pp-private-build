#!/usr/bin/env python3
"""NOX v12.5 source-grounded ID passport delta export.

Read-only projection of an existing canonical identity registry and passive
observation journal. Does NOT send to Google Drive, edit S03, deploy programs,
execute model content, upload credentials, or publish verified status.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

SCHEMA="nox.passport.delta.v12.5"
ALLOWED={"MOD","SVC","SRC","PROC","CFN","ADP","EDGE","ORG","NXC","CTX",
         "AWA","TIM","GOL","DRM","LIV","KNW","REL","RDC","IMP","PAS"}
REDACT=re.compile(r"(secret|token|password|cred|auth|private|\.env|\.ssh|keyfile|id_rsa)",re.I)
MAX_SHOW=100
MAX_BYTES=600_000

def _safe(text):
    text=str(text or "").replace("\r"," ").replace("\n"," ").replace("|","/")
    text=text[:180]
    return "[REDACTED_TECHNICAL_REFERENCE]" if REDACT.search(text) else text

def _json(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,
                      separators=(",",":"),allow_nan=False)

def _atomic(path,data):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".nox-pass-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp,0o600)
        os.replace(tmp,path)
        try:
            dfd=os.open(path.parent,os.O_RDONLY)
            try:os.fsync(dfd)
            finally:os.close(dfd)
        except OSError:
            pass
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def render(registry,state,observation):
    """Pure render, excluding user tasks and private queue identifiers."""
    if registry.get("schema")!="nox.supercode.registry.v12.4":
        raise ValueError("BAD_TRUSTED_REGISTRY")
    if state.get("schema")!="nox.identity.observer.v12.4":
        raise ValueError("BAD_IDENTITY_SNAPSHOT")
    if not isinstance(observation,dict) or observation.get("schema")!="nox.identity.observer.v12.4":
        raise ValueError("BAD_OBSERVATION")
    objects=state.get("objects")
    if not isinstance(objects,dict):
        raise ValueError("BAD_SNAPSHOT_OBJECTS")
    added=[]
    counts={}
    for key,item in sorted(objects.items()):
        if not isinstance(item,dict) or key!=item.get("id"):
            raise ValueError("INVALID_OBJECT_KEY")
        ns=item.get("ns")
        counts[ns]=counts.get(ns,0)+1
        if ns not in ALLOWED or item.get("source_layer")!="overlay":
            continue
        name=_safe(item.get("name"))
        if not name or name=="[REDACTED_TECHNICAL_REFERENCE]":
            continue
        added.append({
          "id":key,"namespace":ns,"name":name,
          "state":str(item.get("state","UNKNOWN")),
          "source_kind":_safe(item.get("evidence_kind")),
          "source_revision_sha256":hashlib.sha256(
              str(item.get("last_revision","")).encode()).hexdigest(),
          "proposed_only":True
        })
    candidates=added[:MAX_SHOW]
    body={
      "schema":SCHEMA,
      "version":"2026-12-07",
      "master_passport_url":registry.get("data_sources",{}).get("master"),
      "canonical_registry_count":len(registry["entries"]),
      "known_counts":dict(registry.get("counts") or {}),
      "observed_counts":counts,
      "identity_event_sequence":state.get("seq",0),
      "identity_event_chain_hash":state.get("chain"),
      "last_scan_utc":state.get("last_scan"),
      "error_scopes":[str(e.get("scope","UNKNOWN")) for e in observation.get("errors",[]) if isinstance(e,dict)][:32],
      "new_overlay_count":len(added),
      "new_candidate_records_sample":candidates,
      "publication_status":"LOCAL_REVIEW_CANDIDATE_NOT_UPLOADED",
      "run_test_status":"NOT_RUN_IN_THIS_MODULE",
      "identity_owner":"EXISTING_SOURCE_CANON_NOT_A_NEW_QUEUE",
      "automatic_real_deployment":False,
      "combank_acceptance_attested":False,
      "s03_modified":False
    }
    text=[
      "# NOX v12.5 — изменение единого паспорта",
      "",
      "Статус: LOCAL_REVIEW_CANDIDATE_NOT_UPLOADED. Наблюдение не доказывает запуск, интеллект, выполнение задачи или состояние S03.",
      "",
      "Канонический паспорт: "+_safe(body["master_passport_url"]),
      "Базовый реестр: "+str(body["canonical_registry_count"])+" ID; ID события: "+str(body["identity_event_sequence"]),
      "Хеш проверяемой цепочки событий: "+str(body["identity_event_chain_hash"]),
      "Последнее наблюдение UTC: "+str(body["last_scan_utc"]),
      "",
      "## Дельты по категориям",
    ]
    for ns,num in sorted(counts.items()):
        text.append("- "+_safe(ns)+": наблюдаемых записей "+str(num))
    text.extend(["","## Новые кандидаты (без секретов, без TaskID из приватных очередей)"])
    for item in candidates:
        text.append("- "+item["id"]+": "+_safe(item["name"])+"; "+_safe(item["state"])+"; источник "+_safe(item["source_kind"]))
    text.extend(["",
       "## Перед включением в Google Drive",
       "PAS-0009: подтвердить исходный файл, его ревизию и допуск внешней записи.",
       "PAS-0010: независимый критик сверяет дубликаты ID, источники, историю и статус.",
       "PAS-0011: после авторизованного append выполнить повторное чтение с тем же SHA/ID.",
       "Если нет Drive credentials, STOP, native owner или подтверждённого совпадения ревизии — HOLD.",
       "NOX SuperCode: внутренние связи сохраняют code64, typed IR, источник, версию и STOP epoch.",
       ""
    ])
    encoded=_json(body).encode("utf-8")
    markdown="\n".join(text).encode("utf-8")
    if len(encoded)>MAX_BYTES or len(markdown)>MAX_BYTES:
        raise ValueError("PASSPORT_EXPORT_BUDGET")
    return encoded+b"\n",markdown

def export(root,registry,state,observation):
    out=Path(root)/"control_reports"
    payload,markdown=render(registry,state,observation)
    _atomic(out/"NOX_MASTER_PASSPORT_DELTA_V12.json",payload)
    _atomic(out/"NOX_MASTER_PASSPORT_DELTA_V12.md",markdown)
    return {
     "schema":SCHEMA,"state":"LOCAL_REPORT_WRITTEN",
     "report_json":"control_reports/NOX_MASTER_PASSPORT_DELTA_V12.json",
     "report_md":"control_reports/NOX_MASTER_PASSPORT_DELTA_V12.md",
     "json_sha256":hashlib.sha256(payload).hexdigest(),
     "md_sha256":hashlib.sha256(markdown).hexdigest(),
     "drive_uploaded":False,
     "native_k1_acceptance":False
    }
