#!/usr/bin/env python3
"""NX23-BLK-002/003/009: offline proof audit, not a cursor or replay tool."""
import argparse
import hashlib
import hmac
import json
from pathlib import Path
import re

LIMIT = 64 * 1024 * 1024
FIELDS = {'generation_sha256', 'start', 'end', 'raw_sha256', 'rid',
          'task_id', 'revision', 'effect_sha256', 'disposition', 'mac'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def hex256(val):
    return type(val) is str and re.fullmatch(r'[a-f0-9]{64}', val) is not None


def identifier(val):
    return type(val) is str and bool(val) and len(val) <= 256 and val == val.strip() and val.isprintable()


def strict_json(raw):
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ValueError('duplicate key')
            out[k] = v
        return out
    def no_constant(_):
        raise ValueError('nonfinite')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=no_constant)


def audit(raw, proofs, key, generation):
    outcome = {'scope': 'OFFLINE_OBSERVATION', 'verified_rows': 0,
               'committed_cursor': None, 'replay_authorized': False,
               'journal_sha256': digest(raw) if type(raw) is bytes and len(raw) <= LIMIT else None}
    def finish(state):
        return {**outcome, 'state': state}
    if (type(raw) is not bytes or len(raw) > LIMIT or type(proofs) is not list
            or len(proofs) > 100000 or type(key) is not bytes or not 32 <= len(key) <= 128
            or not hex256(generation)):
        return finish('HOLD_BAD_INPUT')
    complete = raw.count(b'\n')
    if complete == 0 or complete != len(proofs) or not raw.endswith(b'\n'):
        return finish('HOLD_INCOMPLETE_COVERAGE')
    start = 0
    seen = set()
    for proof in proofs:
        end = raw.index(b'\n', start) + 1
        line = raw[start:end]
        if len(line) > 1024 * 1024:
            return finish('HOLD_OVERSIZE_ROW')
        try:
            row = strict_json(line)
        except (ValueError, RecursionError):
            return finish('HOLD_UNPARSEABLE_ROW')
        if (type(row) is not dict or not all(identifier(row.get(k)) for k in ('rid', 'id', 'revision'))
                or row['rid'] in seen):
            return finish('HOLD_UNKNOWN_OR_DUPLICATE_IDENTITY')
        seen.add(row['rid'])
        if (type(proof) is not dict or set(proof) != FIELDS
                or type(proof['start']) is not int or type(proof['end']) is not int
                or (proof['generation_sha256'],proof['start'],proof['end'],proof['raw_sha256'])
                    != (generation,start,end,digest(line))
                or (proof['rid'],proof['task_id'],proof['revision']) != (row['rid'],row['id'],row['revision'])
                or proof['disposition'] != 'EXECUTED'
                or not hex256(proof['effect_sha256']) or not hex256(proof['mac'])):
            return finish('HOLD_NO_EXACT_COMMITTED_EFFECT')
        signed = {k:v for k,v in proof.items() if k != 'mac'}
        wire = json.dumps(signed,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
        mac = hmac.new(key,b'NOX-NX23-LEDGER-V1\0'+wire,hashlib.sha256).hexdigest()
        if not hmac.compare_digest(mac,proof['mac']):
            return finish('HOLD_REVIEWER_AUTH')
        outcome['verified_rows'] += 1
        start = end
    return finish('EXACT_SIGNED_EVIDENCE_OFFLINE')


def read_bounded(path, limit):
    with Path(path).open('rb') as f:
        raw = f.read(limit+1)
    if len(raw) > limit:
        raise ValueError('size')
    return raw


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('journal')
    p.add_argument('proofs')
    p.add_argument('trusted_reviewer_key')
    p.add_argument('generation_sha256')
    a = p.parse_args()
    try:
        result = audit(read_bounded(a.journal,LIMIT),strict_json(read_bounded(a.proofs,LIMIT)),
                       read_bounded(a.trusted_reviewer_key,128),a.generation_sha256)
    except (OSError,ValueError,RecursionError):
        result = {'state':'HOLD_UNREADABLE_INPUT','committed_cursor':None,'replay_authorized':False}
    print(json.dumps(result,sort_keys=True))
    raise SystemExit(0 if result['state']=='EXACT_SIGNED_EVIDENCE_OFFLINE' else 75)
