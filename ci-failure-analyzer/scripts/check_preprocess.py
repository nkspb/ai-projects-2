"""Check that preprocessing keeps the line that matters in every log."""
import json
from pathlib import Path

from analyzer.preprocess import estimate_tokens, preprocess

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

kept = 0
labels = [json.loads(line) for line in (DATA / "labels.jsonl").read_text().splitlines()]

print(f"{'file':<12} {'lines':>11} {'tokens':>13} key line kept?")
for label in labels:
    raw = (DATA / "logs" / label["file"]).read_text()
    short = preprocess(raw)
    ok = label["key_line"] in short
    kept += ok # count of labels found in short preprocessed log
    print(
        f"{label['file']:<12} "
        f"{len(raw.splitlines()):>4} -> {len(short.splitlines()):>3} "
        f"{estimate_tokens(raw):>5} -> {estimate_tokens(short):>4} "
        f"{'yes' if ok else 'NO'}"
    )

# Here print shows how many log files contained label in their critical lines (short)
print(f"\nKey line kept in {kept}/{len(labels)} logs")

