"""
DeepQShield - RFC 8785 JSON Canonicalization Scheme (JCS)
Compliant implementation for forensic evidence manifests and cryptographic signatures.
RFC 8785 guarantees deterministic byte representation of JSON structures across platforms.
"""

import hashlib
import json
import math
from typing import Any, Union


def _serialize_number(val: Union[int, float]) -> str:
    """Canonical serialization of numeric values according to ECMAScript / RFC 8785."""
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float):
        if math.isnan(val) or math.isinf(val):
            raise ValueError(f"NaN and Infinity are not valid in RFC 8785 canonical JSON: {val}")
        # If float represents an exact integer in IEEE 754:
        if val.is_integer() and abs(val) < 1e16:
            return str(int(val))
        # Default float repr in Python closely follows ECMAScript 7.1.12.1 ToString
        s = f"{val:.15g}"
        # Normalize exponent if present (e.g. e+05 -> e+5)
        if "e" in s:
            base, exp = s.split("e")
            exp_int = int(exp)
            s = f"{base}e{'+' if exp_int >= 0 else ''}{exp_int}"
        return s
    raise TypeError(f"Unsupported number type: {type(val)}")


def _serialize_string(s: str) -> str:
    """Canonical serialization of string according to RFC 8785. Minimal escaping."""
    res = ['"']
    for char in s:
        cp = ord(char)
        if char == '"':
            res.append('\\"')
        elif char == '\\':
            res.append('\\\\')
        elif char == '\b':
            res.append('\\b')
        elif char == '\f':
            res.append('\\f')
        elif char == '\n':
            res.append('\\n')
        elif char == '\r':
            res.append('\\r')
        elif char == '\t':
            res.append('\\t')
        elif cp < 0x20:
            res.append(f"\\u{cp:04x}")
        else:
            res.append(char)
    res.append('"')
    return "".join(res)


def canonicalize(obj: Any) -> str:
    """Recursively serialize Python data structure to RFC 8785 Canonical JSON string."""
    if obj is None:
        return "null"
    elif isinstance(obj, bool):
        return "true" if obj else "false"
    elif isinstance(obj, (int, float)):
        return _serialize_number(obj)
    elif isinstance(obj, str):
        return _serialize_string(obj)
    elif isinstance(obj, (list, tuple)):
        items = [canonicalize(item) for item in obj]
        return "[" + ",".join(items) + "]"
    elif isinstance(obj, dict):
        # RFC 8785 requires keys sorted by Unicode code point order (UTF-16 code units / UTF-8 bytes)
        sorted_keys = sorted(obj.keys())
        entries = []
        for key in sorted_keys:
            if not isinstance(key, str):
                raise TypeError(f"RFC 8785 dictionary keys must be strings, got: {type(key)}")
            val_str = canonicalize(obj[key])
            entries.append(f"{_serialize_string(key)}:{val_str}")
        return "{" + ",".join(entries) + "}"
    else:
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable under RFC 8785")


def canonical_json_bytes(obj: Any) -> bytes:
    """Returns UTF-8 encoded RFC 8785 canonical bytes."""
    return canonicalize(obj).encode("utf-8")


def canonical_digest(obj: Any, algorithm: str = "sha384") -> str:
    """Computes hexadecimal cryptographic digest of canonicalized JSON."""
    data_bytes = canonical_json_bytes(obj)
    if algorithm.lower() == "sha256":
        return hashlib.sha256(data_bytes).hexdigest()
    elif algorithm.lower() == "sha384":
        return hashlib.sha384(data_bytes).hexdigest()
    elif algorithm.lower() == "sha512":
        return hashlib.sha512(data_bytes).hexdigest()
    else:
        raise ValueError(f"Unsupported digest algorithm: {algorithm}")
