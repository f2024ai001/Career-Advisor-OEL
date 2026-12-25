"""Persistent records: one JSON object per line, plus CSV export."""
import csv
import json
from datetime import datetime
from pathlib import Path

RECORDS = Path(__file__).with_name("records.jsonl")
COLUMNS = ["timestamp", "name", "level", "skills", "subjects", "interests",
           "domain", "share", "courses"]


def save(profile, result, path=RECORDS):
    record = {"timestamp": datetime.now().isoformat(timespec="seconds"),
              **profile,
              "domain": result["domain"],
              "share": result["share"],
              "courses": result["courses"]}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def load(path=RECORDS):
    """Read all records. A damaged line is skipped, not fatal."""
    if not Path(path).exists():
        return []
    records = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return records


def _safe(value):
    """Stop Excel from running typed text as a formula."""
    text = "; ".join(value) if isinstance(value, list) else str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def export_csv(target, path=RECORDS):
    rows = load(path)
    with open(target, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        for r in rows:
            writer.writerow([_safe(r.get(c, "")) for c in COLUMNS])
    return len(rows)
