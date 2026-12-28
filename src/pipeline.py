"""Proposed validation-assisted CSV/TSV cleaning pipeline v1.

Architecture: deterministic core is the safety authority. An optional LLM
candidate may propose rows, but disagreement causes safe rejection rather
than silent acceptance. This is a research prototype built after confirming
no existing pipeline code was available; it is not claimed as prior product code.
"""
from __future__ import annotations
import hashlib, json
from pathlib import Path
from baselines import pandas_heuristic_clean

def clean(path, candidate_rows=None):
    rows = pandas_heuristic_clean(Path(path))  # raises ValueError on unsafe input
    if candidate_rows is not None and candidate_rows != rows:
        raise ValueError("candidate disagrees with deterministic validator")
    return rows

def manifest(path, rows=None, error=None):
    raw=Path(path).read_bytes()
    return {"input_sha256":hashlib.sha256(raw).hexdigest(),"input_bytes":len(raw),
            "status":"rejected" if error else "accepted","error":error,
            "rows":len(rows) if rows else 0,"columns":len(rows[0]) if rows else 0}
