"""nox_codec v1: compact typed bus for NOX models/services/thoughts.
Frame: b'NX' | ver(1) | flags(1: bit0=zstd) | len(4,BE) | payload(msgpack[, zstd]).
Record: {v,op,seq,ts,src,dst,perm,body,dg}; dg = blake2b-8 over header+canonical body.
Honest scope: this is code-level exchange. Text LLMs still consume text; use to_text()/from_text() ONLY at the text boundary.
"""
from .codec import *  # noqa
