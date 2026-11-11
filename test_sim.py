#!/usr/bin/env python3
"""Sim tests for invoice-numbering-gap-detector (no server, no LLM)."""
import sys

import gap_engine

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def main():
    # (a) INV-101..105 with 103 missing, 104 duplicated, 105 before 104 in list
    r = gap_engine.build(gap_engine.parse_inputs({
        "invoice_numbers": "INV-101\nINV-102\nINV-104\nINV-104\nINV-105",
        "prefix": "INV-"}))
    check("a: missing [103]", r["missing"] == [103], str(r["missing"]))
    check("a: dup 104 once", r["duplicate_count"] == 1, str(r["duplicates"]))
    check("a: range 101-105", r["range"] == {"lowest": 101, "highest": 105, "span": 5}, str(r["range"]))
    check("a: total 5", r["total_entered"] == 5)
    # (b) clean sequence, no prefix -> no gaps/dups/order issues
    r = gap_engine.build(gap_engine.parse_inputs(
        {"invoice_numbers": "1,2,3,4,5"}))
    check("b: clean", r["missing"] == [] and r["duplicate_count"] == 0
          and r["out_of_order_count"] == 0, str(r))
    # (c) out-of-order detection
    r = gap_engine.build(gap_engine.parse_inputs(
        {"invoice_numbers": "10\n12\n11"}))
    check("c: out of order 1", r["out_of_order_count"] == 1, str(r["out_of_order"]))
    check("c: no missing", r["missing"] == [11] or r["missing"] == [], str(r["missing"]))
    # actually 10,11,12 present -> no missing
    check("c: missing empty", r["missing"] == [], str(r["missing"]))
    # (d) single invoice -> no missing
    r = gap_engine.build(gap_engine.parse_inputs({"invoice_numbers": "INV-7"}))
    check("d: single ok", r["missing"] == [] and r["range"]["lowest"] == 7)
    # (e) unparseable line reported, not dropped silently
    r = gap_engine.build(gap_engine.parse_inputs(
        {"invoice_numbers": "INV-1\nABC\nINV-3"}))
    check("e: unparseable 1", len(r["unparseable"]) == 1, str(r["unparseable"]))
    check("e: missing [2]", r["missing"] == [2], str(r["missing"]))
    # (f) list input form works
    r = gap_engine.build(gap_engine.parse_inputs(
        {"invoice_numbers": ["INV-20", "INV-22"]}))
    check("f: list input missing 21", r["missing"] == [21], str(r["missing"]))
    # validation
    for bad, why in [
            ({"invoice_numbers": ""}, "empty"),
            ({"invoice_numbers": "ABC\nDEF"}, "no digits at all"),
            ("not a dict", "non-dict"),
            ({"invoice_numbers": "INV-1\nINV-2", "prefix": 123}, "prefix coerced?"),
    ]:
        try:
            inp = gap_engine.parse_inputs(bad)
            gap_engine.build(inp)
            # prefix=123 coerces to "123" via str() — not an error; only
            # the first three must raise
            check("reject: " + why, why.startswith("prefix"), "no ValueError")
        except ValueError:
            check("reject: " + why, not why.startswith("prefix"))
    # export renders
    r = gap_engine.build(gap_engine.parse_inputs(
        {"invoice_numbers": "INV-101\nINV-103", "prefix": "INV-"}))
    md = gap_engine.export_text(r, "md")
    check("export md has missing", "102" in md, md[:200])
    txt = gap_engine.export_text(r, "txt")
    check("export txt has missing", "102" in txt)

    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
