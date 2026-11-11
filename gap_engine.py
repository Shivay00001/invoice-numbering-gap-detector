#!/usr/bin/env python3
"""Invoice Numbering Gap Detector — item #54.

Pure sequence analysis of the user's own invoice numbers. No
statutory rule is invented: a "gap" is simply an integer missing
between the smallest and largest number in the pasted list.
Parsing: each line/token is one invoice number. An optional prefix
(e.g. "INV-") is stripped before parsing; otherwise the trailing
run of digits is the sequence number and any leading text is kept
as that entry's prefix. Entries with no digits are reported as
unparseable, never silently dropped.
"""
import re

MAX_ENTRIES = 5000


def _num(value, field, minimum=None):
    try:
        n = float(value)
    except (TypeError, ValueError):
        raise ValueError("%s must be a number" % field)
    if n != n or n in (float("inf"), float("-inf")):
        raise ValueError("%s must be a finite number" % field)
    if minimum is not None and n < minimum:
        raise ValueError("%s must be >= %s" % (field, minimum))
    return n


def _split_text(raw):
    if isinstance(raw, list):
        parts = []
        for item in raw:
            parts.extend(str(item).splitlines())
        return parts
    if isinstance(raw, str):
        return re.split(r"[\n,;]+", raw)
    raise ValueError("invoice_numbers must be text or a list of invoice numbers")


def parse_inputs(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    raw = payload.get("invoice_numbers", payload.get("numbers", payload.get("text", "")))
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        raise ValueError("invoice_numbers is required — paste at least one invoice number")
    prefix = str(payload.get("prefix", "") or "").strip()
    tokens = [t.strip() for t in _split_text(raw) if t.strip()]
    if not tokens:
        raise ValueError("invoice_numbers is required — paste at least one invoice number")
    if len(tokens) > MAX_ENTRIES:
        raise ValueError("too many entries (max %d)" % MAX_ENTRIES)
    return {"tokens": tokens, "prefix": prefix}


def _parse_token(token, prefix):
    """Return (number:int, entry_prefix:str) or None if no digits."""
    s = token
    entry_prefix = ""
    if prefix and s.startswith(prefix):
        s = s[len(prefix):]
        entry_prefix = prefix
    else:
        m = re.match(r"^(.*?)(\d+)$", s)
        if not m:
            return None
        entry_prefix, digits = m.group(1), m.group(2)
        return int(digits), entry_prefix
    m = re.match(r"^(\d+)$", s.strip())
    if not m:
        # digits embedded after the prefix, e.g. INV-2026-001
        m2 = re.search(r"(\d+)\s*$", s)
        if not m2:
            return None
        return int(m2.group(1)), prefix
    return int(m.group(1)), entry_prefix


def build(inp):
    entries, unparseable = [], []
    for pos, token in enumerate(inp["tokens"]):
        parsed = _parse_token(token, inp["prefix"])
        if parsed is None:
            unparseable.append({"position": pos + 1, "value": token})
            continue
        number, entry_prefix = parsed
        entries.append({"position": pos + 1, "original": token,
                        "number": number, "prefix": entry_prefix})
    if not entries:
        raise ValueError("no parseable invoice numbers found — every line needs at least one digit")
    numbers = [e["number"] for e in entries]
    lo, hi = min(numbers), max(numbers)
    seen, duplicates = {}, []
    for e in entries:
        if e["number"] in seen:
            duplicates.append({"number": e["number"],
                               "first_position": seen[e["number"]]["position"],
                               "first_value": seen[e["number"]]["original"],
                               "position": e["position"],
                               "value": e["original"]})
        else:
            seen[e["number"]] = e
    present = set(numbers)
    missing = [n for n in range(lo, hi + 1) if n not in present]
    sorted_numbers = sorted(numbers)
    out_of_order = []
    for i in range(1, len(entries)):
        if entries[i]["number"] < entries[i - 1]["number"]:
            out_of_order.append({"position": entries[i]["position"],
                                 "value": entries[i]["original"],
                                 "number": entries[i]["number"],
                                 "previous_number": entries[i - 1]["number"],
                                 "previous_value": entries[i - 1]["original"]})
    prefixes = sorted({e["prefix"] for e in entries if e["prefix"]})
    return {
        "title": "Invoice numbering — %d entered, %d missing, %d duplicate(s)"
                 % (len(entries), len(missing), len(duplicates)),
        "inputs": {"count": len(inp["tokens"]), "prefix": inp["prefix"]},
        "total_entered": len(entries),
        "unparseable": unparseable,
        "range": {"lowest": lo, "highest": hi, "span": hi - lo + 1},
        "missing": missing,
        "missing_count": len(missing),
        "duplicates": duplicates,
        "duplicate_count": len(duplicates),
        "out_of_order": out_of_order,
        "out_of_order_count": len(out_of_order),
        "prefixes_seen": prefixes,
        "sorted_numbers": sorted_numbers,
        "summary": [
            "%d invoice number(s) parsed (%d line(s) unparseable)."
            % (len(entries), len(unparseable)),
            "Sequence runs %d to %d (%d numbers expected)."
            % (lo, hi, hi - lo + 1),
            "%d missing number(s): %s" % (len(missing),
                ", ".join(str(n) for n in missing[:50]) + (" …" if len(missing) > 50 else "") if missing else "none"),
            "%d duplicate(s), %d out-of-order entr(ies)." % (len(duplicates), len(out_of_order)),
        ],
        "footnotes": [
            "A gap only means the number is absent from the pasted list — it may be a cancelled, void or not-yet-issued invoice, not necessarily an error.",
            "Check missing numbers against your books before treating them as lost invoices.",
        ],
    }


def _inr(n):
    return "{:,}".format(n)


def export_text(result, fmt):
    lines = []
    if fmt == "md":
        lines.append("# " + result["title"])
        lines.append("")
        lines.append("**Range:** %d to %d" % (result["range"]["lowest"], result["range"]["highest"]))
        lines.append("**Missing (%d):** %s" % (result["missing_count"],
                     ", ".join(str(n) for n in result["missing"]) or "none"))
        lines.append("**Duplicates (%d):** %s" % (result["duplicate_count"],
                     ", ".join("%s (positions %d and %d)" % (d["value"], d["first_position"], d["position"]) for d in result["duplicates"]) or "none"))
        lines.append("**Out of order (%d):** %s" % (result["out_of_order_count"],
                     ", ".join("%s at position %d" % (o["value"], o["position"]) for o in result["out_of_order"]) or "none"))
        lines.append("")
        lines.append("## Notes")
        for f in result["footnotes"]:
            lines.append("- " + f)
    else:
        lines.append(result["title"])
        lines.append("Range: %d to %d" % (result["range"]["lowest"], result["range"]["highest"]))
        lines.append("Missing (%d): %s" % (result["missing_count"],
                     ", ".join(str(n) for n in result["missing"]) or "none"))
        lines.append("Duplicates (%d): %s" % (result["duplicate_count"],
                     ", ".join("%s (positions %d and %d)" % (d["value"], d["first_position"], d["position"]) for d in result["duplicates"]) or "none"))
        lines.append("Out of order (%d): %s" % (result["out_of_order_count"],
                     ", ".join("%s at position %d" % (o["value"], o["position"]) for o in result["out_of_order"]) or "none"))
        lines.append("")
        for f in result["footnotes"]:
            lines.append("- " + f)
    return "\n".join(lines) + "\n"
