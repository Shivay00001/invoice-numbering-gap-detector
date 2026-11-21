# Invoice Numbering Gap Detector

Built by [VisionQuantech](https://visionquantech.com) — AI agents, apps & tools for small businesses.

Paste invoice numbers (one per line, optional prefix) -> missing numbers in the sequence, duplicates, and out-of-order entries.

## Run

```bash
python3 app.py            # http://localhost:8000
PORT=9001 python3 app.py  # custom port
```

Stdlib only. No keys, no sign-in, nothing uploaded.

## Tests

```bash
python3 test_sim.py    # engine tests, no server
python3 test_live.py   # live-server HTTP tests
```

## Rules

- A "gap" is an integer missing between the smallest and largest number in the pasted list. No statutory rule is invented.
- Each line is one invoice number; the trailing run of digits is the sequence number (an optional prefix such as `INV-` is stripped first). Lines with no digits are reported as unparseable, never silently dropped.
- A gap only means the number is absent from the list — it may be a cancelled, void or not-yet-issued invoice, not necessarily an error. Check missing numbers against your books.