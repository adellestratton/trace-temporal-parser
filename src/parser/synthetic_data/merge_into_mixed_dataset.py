"""Merge original and augmented splits into {train,val,test}_mixed.jsonl.

Renames data/processed/{train,val,test}.jsonl -> {train,val,test}_original.jsonl
(if not already renamed), verifies identical pair_id sets between original and
augmented splits, and writes data/processed/{train,val,test}_mixed.jsonl with
a random partition controlled by ORIGINAL_RATIO (default: 1/3 original, 2/3 augmented).

Run from the project root:
    python src/parser/synthetic_data/merge_into_mixed_dataset.py
"""

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROCESSED_DIR = ROOT / "data" / "processed"
SPLITS = ("train", "val", "test")
ORIGINAL_RATIO = 1 / 3
SEED = 12


def load_jsonl_by_id(path: Path) -> tuple[list[int], dict[int, dict]]:
    """Load JSONL rows preserving order and verify pair_id uniqueness."""
    order: list[int] = []
    by_id: dict[int, dict] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            pid = row["pair_id"]
            if pid in by_id:
                sys.exit(f"Duplicate pair_id {pid} in {path}")
            order.append(pid)
            by_id[pid] = row
    return order, by_id


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def resolve_original_path(split: str) -> tuple[Path, bool]:
    """Return (path_to_read, needs_rename) for a split's original file."""
    plain = PROCESSED_DIR / f"{split}.jsonl"
    renamed = PROCESSED_DIR / f"{split}_original.jsonl"
    if plain.exists() and renamed.exists():
        sys.exit(
            f"Both {plain.name} and {renamed.name} exist; resolve the conflict before running."
        )
    if plain.exists():
        return plain, True
    if renamed.exists():
        return renamed, False
    sys.exit(f"Neither {plain.name} nor {renamed.name} found in {PROCESSED_DIR}")


def main() -> None:
    if not 0.0 <= ORIGINAL_RATIO <= 1.0:
        sys.exit(f"ORIGINAL_RATIO must be in [0, 1], got {ORIGINAL_RATIO}")

    # Phase 1: load and validate ALL splits before renaming or writing anything.
    loaded: dict[str, tuple[Path, bool, list[int], dict[int, dict], dict[int, dict]]] = {}
    for split in SPLITS:
        orig_path, needs_rename = resolve_original_path(split)
        aug_path = PROCESSED_DIR / f"{split}_augment.jsonl"
        if not aug_path.exists():
            sys.exit(f"Missing augmented file: {aug_path}")

        orig_order, orig_by_id = load_jsonl_by_id(orig_path)
        _, aug_by_id = load_jsonl_by_id(aug_path)

        orig_ids = set(orig_by_id)
        aug_ids = set(aug_by_id)
        if orig_ids != aug_ids:
            missing_in_aug = orig_ids - aug_ids
            extra_in_aug = aug_ids - orig_ids
            sys.exit(
                f"[{split}] pair_id mismatch between {orig_path.name} and {aug_path.name}: "
                f"{len(missing_in_aug)} missing in augment, {len(extra_in_aug)} extra in augment."
            )

        loaded[split] = (orig_path, needs_rename, orig_order, orig_by_id, aug_by_id)
        print(f"[{split}] ID check passed ({len(orig_order)} matching pair_ids).")

    # Phase 2: rename originals (if needed) and write mixed splits.
    rng = random.Random(SEED)
    for split in SPLITS:
        orig_path, needs_rename, orig_order, orig_by_id, aug_by_id = loaded[split]
        renamed_path = PROCESSED_DIR / f"{split}_original.jsonl"
        if needs_rename:
            orig_path.rename(renamed_path)
            print(f"[{split}] Renamed {orig_path.name} -> {renamed_path.name}")

        n_orig = round(len(orig_order) * ORIGINAL_RATIO)
        orig_keep_ids = set(rng.sample(orig_order, n_orig))
        mixed_rows = [
            orig_by_id[pid] if pid in orig_keep_ids else aug_by_id[pid]
            for pid in orig_order
        ]

        mixed_path = PROCESSED_DIR / f"{split}_mixed.jsonl"
        write_jsonl(mixed_path, mixed_rows)
        n_aug = len(mixed_rows) - n_orig
        print(
            f"[{split}] Wrote {len(mixed_rows)} rows -> {mixed_path.name} "
            f"({n_orig} original [{n_orig / len(mixed_rows):.2%}], "
            f"{n_aug} augmented [{n_aug / len(mixed_rows):.2%}])"
        )


if __name__ == "__main__":
    main()
