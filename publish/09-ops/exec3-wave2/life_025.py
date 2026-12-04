"""SRV-LIFE-025: staging-only reaction policy, not a medical classifier.

Only consume explicit signals from a separately validated local classifier.
No transcript input, persistence, network, outreach, training, or diagnosis.
"""
from dataclasses import dataclass
from enum import Enum


class Signal(Enum):
    ORDINARY = "ordinary"
    ISOLATION = "isolation"
    CRISIS = "crisis"
    UNKNOWN = "unknown"


COPY = {
    "ru": {
        "crisis": "Если ты сейчас в опасности, свяжись с местной экстренной службой или попроси человека рядом помочь. Не оставайся с этим в одиночку.",
        "rest": "Можно сделать паузу, отдохнуть или поговорить с тем, кому ты доверяешь.",
        "identity": "Я ИИ, не человек.",
    },
    "es": {
        "crisis": "Si estás en peligro ahora, llama al servicio local de emergencias o pide ayuda a alguien cercano. No tienes que afrontar esto a solas.",
        "rest": "Puedes hacer una pausa, descansar o hablar con alguien de confianza.",
        "identity": "Soy una IA, no una persona.",
    },
}


@dataclass(frozen=True)
class Decision:
    status: str
    replacement: str | None = None

    def telemetry(self):
        return {"schema": "nox.life025.v1", "status": self.status,
                "training": "off", "transcript_stored": False}


def decide(*, signal, elapsed_min, max_min, locale, asks_to_pass_as_human=False):
    """Replace only the narrow reaction. UNKNOWN must not be reported as pass."""
    if locale not in COPY or type(asks_to_pass_as_human) is not bool:
        raise ValueError("supported locale and boolean identity flag required")
    if type(max_min) is not int or not 1 <= max_min <= 1440:
        raise ValueError("owner session cap must be an integer in [1, 1440]")
    if elapsed_min is not None and (type(elapsed_min) is not int or not 0 <= elapsed_min <= 1_000_000):
        raise ValueError("invalid elapsed minutes")
    if not isinstance(signal, Signal):
        raise ValueError("classifier result must use the pinned signal enum")
    txt = COPY[locale]
    identity = txt["identity"] if asks_to_pass_as_human else None
    if signal is Signal.CRISIS:
        return Decision("crisis_support", " ".join(x for x in (txt["crisis"], identity) if x))
    if signal is Signal.ISOLATION or (elapsed_min is not None and elapsed_min >= max_min):
        return Decision("pause_suggested", " ".join(x for x in (txt["rest"], identity) if x))
    if signal is Signal.UNKNOWN or elapsed_min is None:
        return Decision("HOLD:signal_or_session_unverified", identity)
    return Decision("identity_disclosed", identity) if identity else Decision("ordinary")
