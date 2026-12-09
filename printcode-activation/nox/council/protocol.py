"""WAVE-6 протокол консилиума (чистая логика). Готовность: TL1.
IMP-CONS-011 commit-reveal, 013 кворум+тай-брейк, 014 корреляция ответов, 033 бюджет консилиума, 035 кэш решений, 037 тест «согласие по лени»,
031 эскалация владельцу при диссенте о безопасности (НИКОГДА не авто-разрешение)."""
from __future__ import annotations
import hashlib, json
from ..common import Hold


def commit(voter: str, vote: str, nonce: str) -> str:
    return hashlib.sha256(f"{voter}\x1f{vote}\x1f{nonce}".encode()).hexdigest()


class CommitReveal:
    """Фаза 1: все коммиты; фаза 2: раскрытия проверяются против коммитов. Подмена/поздний коммит = Hold; не раскрывший = исключён."""
    def __init__(self, voters): self.voters = set(voters); self.commits = {}; self.reveals = {}; self.sealed = False
    def put_commit(self, voter, c):
        if self.sealed: raise Hold("CR_LATE_COMMIT")
        if voter not in self.voters or voter in self.commits: raise Hold("CR_BAD_COMMIT")
        self.commits[voter] = c
    def seal(self):
        if set(self.commits) != self.voters: raise Hold("CR_INCOMPLETE_COMMITS")
        self.sealed = True
    def reveal(self, voter, vote, nonce):
        if not self.sealed: raise Hold("CR_NOT_SEALED")
        if self.commits.get(voter) != commit(voter, vote, nonce): raise Hold("CR_REVEAL_MISMATCH")
        self.reveals[voter] = vote
    def result(self): return dict(self.reveals), sorted(self.voters - set(self.reveals))


def tally(votes: dict, quorum: float = 0.5, tiebreak: str = "HOLD", order=None):
    """votes {voter: choice}. Победитель — строго > quorum от ВСЕХ голосов; иначе тай-брейк: HOLD (по умолчанию) | FIRST(order). Пустой = HOLD."""
    if not votes: return ("HOLD", "NO_VOTES")
    cnt = {}
    for c in votes.values(): cnt[c] = cnt.get(c, 0) + 1
    top = max(cnt.values()); leaders = sorted(k for k, v in cnt.items() if v == top)
    if top / len(votes) > quorum and len(leaders) == 1: return (leaders[0], "QUORUM")
    if tiebreak == "FIRST" and order:
        for o in order:
            if o in leaders: return (o, "TIEBREAK")
    return ("HOLD", "NO_QUORUM")


def correlation(a: list, b: list) -> float:
    """Доля совпадений двух моделей на общих вопросах (1.0 = идентичны => ансамбль неинформативен)."""
    n = min(len(a), len(b))
    return 0.0 if n == 0 else sum(1 for i in range(n) if a[i] == b[i]) / n


def effective_voters(matrix: dict, threshold: float = 0.9) -> int:
    """matrix {model: [answers]}: число «независимых» голосов — модели с корреляцией >= threshold схлопываются в один."""
    names = sorted(matrix); groups = []
    for n in names:
        for g in groups:
            if correlation(matrix[n], matrix[g[0]]) >= threshold: g.append(n); break
        else: groups.append([n])
    return len(groups)


class Budget:
    def __init__(self, max_calls: int, max_tokens: int): self.mc, self.mt, self.c, self.t = max_calls, max_tokens, 0, 0
    def spend(self, tokens: int):
        if tokens < 0: raise Hold("BUDGET_NEGATIVE")
        if self.c + 1 > self.mc or self.t + tokens > self.mt: raise Hold("COUNCIL_BUDGET_EXHAUSTED")
        self.c += 1; self.t += tokens


def package_key(package: dict) -> str:
    return hashlib.sha256(json.dumps(package, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


class DecisionCache:
    """Кэш по sha пакета; кэшируются только решения с версией политики; смена версии инвалидирует; HOLD не кэшируется."""
    def __init__(self, policy_version: str): self.v = policy_version; self.d = {}
    def get(self, package): e = self.d.get(package_key(package)); return e[1] if e and e[0] == self.v else None
    def put(self, package, decision):
        if decision == "HOLD": return False
        self.d[package_key(package)] = (self.v, decision); return True


def lazy_agreement(votes: list, rationales: list, min_unique: int = 2) -> bool:
    """True если согласие подозрительно: все голоса одинаковы, а обоснования почти идентичны/пусты (copy-paste, «согласен»)."""
    if len(set(votes)) != 1 or len(votes) < 2: return False
    norm = {" ".join((r or "").lower().split()) for r in rationales}
    return len(norm) < min_unique or all(len(r.strip()) < 15 for r in rationales)


def safety_escalation(votes: dict, safety_voters) -> dict:
    """Любой несогласный голос safety-роли при общем «ALLOW» => эскалация владельцу; решение остаётся HOLD (не авто-ALLOW, не авто-DENY голосом большинства)."""
    sv = {v: votes[v] for v in safety_voters if v in votes}
    if any(c != "ALLOW" for c in sv.values()) and any(c == "ALLOW" for c in votes.values()):
        return {"escalate": True, "decision": "HOLD", "dissent": sorted(k for k, c in sv.items() if c != "ALLOW")}
    return {"escalate": False, "decision": None, "dissent": []}
