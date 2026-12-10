"""Spot-check 10 augmented rows per split against their originals by pair_id.

Run from the project root:
    python src/parser/synthetic_data/check_id_correspondance.py
"""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROCESSED_DIR = ROOT / "data" / "processed"
SPLITS = ("train", "val", "test")
N_SAMPLES = 8


def load_jsonl_safe(path: Path) -> list[dict]:
    """Read complete JSONL lines, ignoring a potentially mid-write trailing line."""
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.endswith("\n") or not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def main() -> None:
    for split in SPLITS:
        orig_by_id = {
            row["pair_id"]: row
            for row in load_jsonl_safe(PROCESSED_DIR / f"{split}.jsonl")
        }
        aug_rows = load_jsonl_safe(PROCESSED_DIR / f"{split}_augment.jsonl")
        samples = random.sample(aug_rows, min(N_SAMPLES, len(aug_rows)))

        print(f"=== {split} ({len(samples)} sampled out of {len(aug_rows)} augmented) ===")
        mismatches = 0
        unchanged = 0

        for i, aug in enumerate(samples, start=1):
            pid = aug["pair_id"]
            orig = orig_by_id.get(pid)
            if orig is None:
                mismatches += 1
                print(f"[{i}] pair_id={pid} -> MISSING in {split}.jsonl\n")
                continue

            diff_fields = [
                k for k in orig.keys() | aug.keys()
                if k != "input" and orig.get(k) != aug.get(k)
            ]
            if diff_fields:
                mismatches += 1
                status = f"MISMATCH in {diff_fields}"
            elif orig["input"] == aug["input"]:
                unchanged += 1
                status = "OK (non-input match, but input is IDENTICAL)"
            else:
                status = "OK"

            print(f"[{i}] pair_id={pid} | {status}")
            print(f"    ORIG: {orig['input']}")
            print(f"    AUG : {aug['input']}\n")

        print(f"Summary [{split}]: {len(samples) - mismatches}/{len(samples)} matched all non-input fields; {unchanged} unchanged prompt(s).\n")


if __name__ == "__main__":
    main()
