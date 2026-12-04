"""Conservative admission for one NOX scheduler process; never guesses free VRAM."""
from dataclasses import dataclass
import math
from secrets import token_hex
from threading import RLock
import time

def count(n, *, positive=False):
    return type(n) is int and n >= int(positive)

@dataclass(frozen=True)
class Device:
    name: str
    total_mib: int
    free_mib: int
    observed_at: float

@dataclass(frozen=True)
class Lease:
    token: str
    device: str
    mib: int
    deadline: float

class Budget:
    """Supply monotonic observation times from this process and one authoritative instance.

    Expiry fences late results but does not reclaim memory. The worker owner must
    confirm termination/release before calling confirm_stopped.
    """
    def __init__(self, *, margin_mib=1024, max_sample_age=5, max_inflight=10, clock=time.monotonic):
        if not count(margin_mib) or not count(max_inflight, positive=True):
            raise ValueError("invalid limits")
        if not isinstance(max_sample_age,(int,float)) or not math.isfinite(max_sample_age) or max_sample_age<=0:
            raise ValueError("invalid sample lifetime")
        self.margin, self.age, self.limit, self.clock = margin_mib, max_sample_age, max_inflight, clock
        self.lock, self.leases, self.devices = RLock(), {}, {}

    def update(self, devices):
        """Replace device observations atomically; omitted devices become unavailable."""
        now = self.clock()
        samples = {}
        for d in devices:
            if not isinstance(d,Device) or not d.name or d.name in samples:
                raise ValueError("invalid device identity")
            if not count(d.total_mib, positive=True) or not count(d.free_mib) or d.free_mib>d.total_mib:
                raise ValueError("invalid device memory")
            if not math.isfinite(d.observed_at) or not 0 <= d.observed_at <= now:
                raise ValueError("invalid observation time")
            samples[d.name] = d
        with self.lock:
            for name,d in samples.items():
                previous=self.devices.get(name)
                if previous and d.observed_at < previous.observed_at:
                    raise ValueError("stale observation")
            self.devices=samples

    def reserve(self, mib, *, deadline, eligible=None, cap_mib=None):
        """Reserve on one GPU only. Return None if unknown, stale, full, or expired."""
        if not count(mib, positive=True) or (cap_mib is not None and not count(cap_mib)):
            raise ValueError("invalid reservation size or cap")
        if not math.isfinite(deadline):
            raise ValueError("invalid deadline")
        allowed=None if eligible is None else frozenset(eligible)
        with self.lock:
            now=self.clock()
            if now>=deadline or len(self.leases)>=self.limit:
                return None
            choices=[]
            for name,d in self.devices.items():
                if (allowed is not None and name not in allowed) or now-d.observed_at>self.age:
                    continue
                total=min(d.total_mib,cap_mib) if cap_mib is not None else d.total_mib
                free=total-(d.total_mib-d.free_mib)-self.margin
                free-=sum(x.mib for x in self.leases.values() if x.device==name)
                if free>=mib:
                    choices.append((free,name))
            if not choices:
                return None
            _,name=min(choices)
            lease=Lease(token_hex(16),name,mib,deadline)
            self.leases[lease.token]=lease
            return lease

    def accepts(self, token):
        with self.lock:
            lease=self.leases.get(token)
            return lease is not None and self.clock()<lease.deadline

    def confirm_stopped(self, token):
        with self.lock:
            lease=self.leases.pop(token,None)
            if lease is None:
                return False
            # Re-observe after execution; the previous sample may predate allocation.
            self.devices.pop(lease.device,None)
            return True
