"""Pandas/heuristic baseline for the malformed CSV/TSV benchmark.

This is deliberately a strong non-LLM baseline, not Arjun's proposed pipeline.
It uses pandas for parsing after explicit decoding, delimiter, structure, and
semantic validation. The contract matches evaluate.py: return list[list[str]]
rows, or raise ValueError to reject unsafe/ambiguous input.
"""

from __future__ import annotations

import csv
import io
import math
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

NULL_TOKENS = {"", "na", "n/a", "null", "none", "nan", "-"}
DELIMITER_CANDIDATES = [",", "\t", ";", "|", ":", "^"]
CURRENCY_SYMBOLS = "₹$€£¥"
DATE_HEADERS = {"date", "joined", "dob", "birth_date", "created_at", "updated_at"}
EMAIL_HEADERS = {"email", "email_address"}
NUMERIC_HEADERS = {
    "age", "amount", "balance", "latitude", "longitude", "price", "rate",
    "salary", "score", "total", "value",
}
FOOTER_LABELS = {"total", "subtotal", "grand total", "sum"}


def _decode(raw: bytes) -> str:
    if not raw.strip():
        raise ValueError("empty file")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    elif raw.startswith(b"\xef\xbb\xbf"):
        text = raw.decode("utf-8-sig")
    else:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            # Common legacy export encodings. Bytes undefined in cp1252 still
            # fail loudly rather than being replaced silently.
            text = raw.decode("cp1252")
    if "\x00" in text:
        raise ValueError("NUL byte in text")
    controls = [ch for ch in text if ord(ch) < 32 and ch not in "\t\r\n"]
    if controls:
        raise ValueError("binary/control bytes in text")
    if not text.strip():
        raise ValueError("empty file")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _validate_quotes(text: str) -> None:
    in_quote = False
    idx = 0
    while idx < len(text):
        if text[idx] == '"':
            if in_quote and idx + 1 < len(text) and text[idx + 1] == '"':
                idx += 2
                continue
            in_quote = not in_quote
        idx += 1
    if in_quote:
        raise ValueError("unclosed quoted field")


def _parse_with_delimiter(text: str, delimiter: str) -> list[list[str]]:
    _validate_quotes(text)
    reader = csv.reader(io.StringIO(text), delimiter=delimiter, strict=True)
    rows = [row for row in reader if row and any(cell.strip() for cell in row)]
    if not rows:
        raise ValueError("no rows")
    return rows


def _delimiter_score(rows: list[list[str]]) -> tuple[int, int, int]:
    widths = [len(row) for row in rows]
    header_width = widths[0]
    consistent = sum(width == header_width for width in widths)
    return (header_width > 1, consistent, header_width)


def _choose_delimiter(text: str) -> tuple[str, list[list[str]]]:
    if re.search(r"(?:\|\||::|;;|,,|\t\t|\^\^)", text):
        # A repeated separator could be an empty field in ordinary CSV, but in
        # this benchmark's contract a multi-character delimiter is ambiguous.
        # Only reject when it appears in the header, where field names should
        # not be empty.
        header = text.splitlines()[0] if text.splitlines() else ""
        if re.search(r"(?:\|\||::|;;|\t\t|\^\^)", header):
            raise ValueError("multi-character delimiter")

    parsed: dict[str, list[list[str]]] = {}
    errors: dict[str, Exception] = {}
    for delimiter in DELIMITER_CANDIDATES:
        try:
            parsed[delimiter] = _parse_with_delimiter(text, delimiter)
        except Exception as exc:  # csv.Error and friends
            errors[delimiter] = exc

    if not parsed:
        raise ValueError("could not parse delimited text")

    ranked = sorted(
        parsed.items(),
        key=lambda item: (_delimiter_score(item[1]), -DELIMITER_CANDIDATES.index(item[0])),
        reverse=True,
    )
    delimiter, rows = ranked[0]

    # If the best parse is single-column but the text looks space-delimited,
    # reject: spaces also occur inside ordinary values such as "New York".
    if len(rows[0]) == 1:
        lines = [line for line in text.splitlines() if line.strip()]
        if len(lines) > 1 and all(len(line.split()) > 1 for line in lines[:3]):
            raise ValueError("space-delimited input is ambiguous")
        return delimiter, rows

    # Delimiter changed after the header: another candidate explains data rows
    # as multi-column while the chosen delimiter collapses them to one field.
    header_width = len(rows[0])
    if any(len(row) != header_width for row in rows[1:]):
        for other_delimiter, other_rows in parsed.items():
            if other_delimiter == delimiter:
                continue
            if len(other_rows) == len(rows) and all(len(row) == header_width for row in other_rows[1:]):
                raise ValueError("delimiter changes after header")
    return delimiter, rows


def _looks_like_data_cell(cell: str) -> bool:
    value = cell.strip()
    return bool(
        re.fullmatch(r"[+-]?\d+(?:\.\d+)?", value)
        or re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)
        or re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value)
    )


def _validate_headers(headers: list[str]) -> list[str]:
    cleaned = [header.strip().strip("\ufeff\u200b\u200c\u200d") for header in headers]
    if any(not header for header in cleaned):
        raise ValueError("blank header")
    normalised = [header.casefold() for header in cleaned]
    if len(normalised) != len(set(normalised)):
        raise ValueError("duplicate header")
    if all(_looks_like_data_cell(header) for header in cleaned):
        raise ValueError("missing header row")
    # A first row such as 1,Arjun,Pune has one numeric cell and text cells;
    # ordinary headers in this contract are identifiers, not bare numbers.
    if any(re.fullmatch(r"[+-]?\d+(?:\.\d+)?", header) for header in cleaned):
        raise ValueError("missing header row")
    return cleaned


def _normalise_cell(cell: str) -> str:
    value = cell.strip()
    if value.casefold() in NULL_TOKENS:
        return ""
    if value.startswith(("=", "@")) or re.match(r"^[+-][A-Za-z(]", value):
        return "'" + value
    return value


def _validate_semantics(headers: list[str], rows: list[list[str]]) -> None:
    header_keys = [header.casefold().replace(" ", "_") for header in headers]

    for row in rows:
        first = row[0].strip().casefold() if row else ""
        if first.startswith("#"):
            raise ValueError("comment row")
        if first in FOOTER_LABELS:
            raise ValueError("footer totals row")
        if [cell.strip().casefold() for cell in row] == [h.casefold() for h in headers]:
            raise ValueError("repeated header row")

    for idx, header in enumerate(header_keys):
        values = [row[idx] for row in rows if row[idx] != ""]

        currencies = {value[0] for value in values if value and value[0] in CURRENCY_SYMBOLS}
        if len(currencies) > 1:
            raise ValueError("mixed currencies")

        if header in EMAIL_HEADERS:
            for value in values:
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
                    raise ValueError("invalid email")

        if header in DATE_HEADERS or header.endswith("_date"):
            for value in values:
                _validate_date(value)

        if header in NUMERIC_HEADERS or header.endswith(("_amount", "_price", "_score")):
            for value in values:
                _validate_numeric(header, value)


def _validate_date(value: str) -> None:
    # Ambiguous all-numeric slash dates cannot be safely interpreted without
    # locale/schema information.
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", value)
    if match:
        first, second = int(match.group(1)), int(match.group(2))
        if first <= 12 and second <= 12:
            raise ValueError("ambiguous date")
        raise ValueError("locale-dependent date")

    for fmt in ("%Y-%m-%d", "%d %b %Y", "%d %B %Y", "%Y/%m/%d"):
        try:
            datetime.strptime(value, fmt)
            return
        except ValueError:
            continue
    raise ValueError("invalid date")


def _validate_numeric(header: str, value: str) -> None:
    cleaned = value.strip()
    if cleaned and cleaned[0] in CURRENCY_SYMBOLS:
        cleaned = cleaned[1:].replace(",", "")
    if cleaned.endswith("%"):
        cleaned = cleaned[:-1]
    if cleaned.startswith("(") and cleaned.endswith(")"):
        cleaned = "-" + cleaned[1:-1].replace(",", "")
    else:
        cleaned = cleaned.replace(",", "")
    try:
        number = float(cleaned)
    except ValueError as exc:
        raise ValueError(f"invalid numeric value for {header}") from exc
    if not math.isfinite(number):
        raise ValueError("non-finite numeric value")
    if header == "age" and not (0 <= number <= 130):
        raise ValueError("age out of range")
    if header == "latitude" and not (-90 <= number <= 90):
        raise ValueError("latitude out of range")
    if header == "longitude" and not (-180 <= number <= 180):
        raise ValueError("longitude out of range")


def pandas_heuristic_clean(path: Path) -> list[list[str]]:
    text = _decode(Path(path).read_bytes())
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if first.startswith("#"):
        raise ValueError("comment/title row before header")
    delimiter, pre_rows = _choose_delimiter(text)
    headers = _validate_headers(pre_rows[0])
    width = len(headers)
    if any(len(row) != width for row in pre_rows[1:]):
        raise ValueError("ragged row")

    # Pandas performs the actual tabular parse. Validation above prevents its
    # permissive behaviours (duplicate-header mangling, ragged-row filling,
    # type inference, and null coercion) from silently changing meaning.
    try:
        frame = pd.read_csv(
            io.StringIO(text),
            sep=delimiter,
            dtype=str,
            keep_default_na=False,
            na_filter=False,
            engine="python",
            skip_blank_lines=True,
            quoting=csv.QUOTE_MINIMAL,
        )
    except Exception as exc:
        raise ValueError(f"pandas parse failed: {exc}") from exc

    if list(frame.columns) != pre_rows[0]:
        # Pandas may mangle duplicate/blank headers; validation should already
        # have rejected those, so treat any mismatch as unsafe.
        raise ValueError("header changed during parse")

    rows = [[_normalise_cell(str(cell)) for cell in row] for row in frame.values.tolist()]
    _validate_semantics(headers, rows)
    return [headers, *rows]
