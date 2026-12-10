"""Generate paraphrased synthetic data for 2/3 of train, val, and test splits.

Run from the project root:
    python src/parser/synthetic_data/create_synthetic_data.py

Saves selected subsets to:
    src/parser/synthetic_data/{train,val,test}_selected.jsonl

Saves augmented datasets (same schema and IDs as originals) to:
    data/processed/{train,val,test}_augment.jsonl
"""

import json
import os
import random
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

ROOT = Path(__file__).resolve().parents[3]
PROCESSED_DIR = ROOT / "data" / "processed"
SELECTED_DIR = Path(__file__).resolve().parent

SPLITS = ("train", "val", "test")
MODEL = "gemini-3.5-flash-lite"
SEED = 12
SAMPLE_FRACTION = 1
BATCH_SIZE = 50
RETRY_503_SECONDS = 31.95
MIN_REQUEST_INTERVAL = 4.2  # stay safely under 15 RPM
MAX_PARSE_RETRIES = 3

PROMPT_TEMPLATE = (
    "Rephrase each prompt below and return a matching numbered list.\n"
    "1. Preserve ALL essential information: the exact subject name, "
    "date, relation/action meaning, and temporal direction.\n"
    "2. Use noticeably different wording from the original template while "
    "staying faithful to the meaning.\n"
    "3. Do not to reuse the same words for temporal direction in all the future/past related prompts (e.g., subsequent, prior, preceding).\n"
    "4. For some of the prompts only, express the date verbally.\n\n"
    "Prompts:\n"
    "{questions}"
)

LINE_RE = re.compile(r"^\s*(?:\*\*)?(\d+)[.)](?:\*\*)?\s+(.+)$")


def load_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


#Isolate the gemini responses and put them in a list
def parse_numbered_list(text: str, expected: int) -> list[str] | None:
    """Extract numbered items 1..expected; return None if any index is missing."""
    items: dict[int, str] = {}
    current_idx: int | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        match = LINE_RE.match(line)
        if match:
            current_idx = int(match.group(1))
            if current_idx in items:
                return None
            items[current_idx] = match.group(2).strip()
        elif current_idx is not None:
            items[current_idx] += " " + line
    if len(items) != expected or any(i not in items for i in range(1, expected + 1)):
        return None
    return [items[i] for i in range(1, expected + 1)]


def call_with_retry(
    client: genai.Client,
    prompt: str,
    config: types.GenerateContentConfig,
    last_request_time: list[float],
):
    """Send one request, pacing for RPM and retrying on 503 UNAVAILABLE."""
    while True:
        if last_request_time[0] > 0:
            wait = MIN_REQUEST_INTERVAL - (time.monotonic() - last_request_time[0])
            if wait > 0:
                time.sleep(wait)
        last_request_time[0] = time.monotonic()
        try:
            return client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config=config,
            )
        except errors.ServerError as exc:
            if exc.code == 503:
                print(f"  [503 UNAVAILABLE] High demand; waiting {RETRY_503_SECONDS}s before retrying...")
                time.sleep(RETRY_503_SECONDS)
                continue
            raise


def main() -> None:
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        sys.exit(f"GEMINI_API_KEY not found in {ROOT / '.env'}")

    # Step 1: deterministically sample 2/3 of each split and save selected items.
    rng = random.Random(SEED)
    selected_by_split: dict[str, list[dict]] = {}
    for split in SPLITS:
        rows = load_jsonl(PROCESSED_DIR / f"{split}.jsonl")
        selected = rng.sample(rows, round(len(rows) * SAMPLE_FRACTION))
        selected_path = SELECTED_DIR / f"{split}_selected.jsonl"
        write_jsonl(selected_path, selected)
        selected_by_split[split] = selected
        print(f"Selected {len(selected)}/{len(rows)} rows for {split} -> {selected_path.name}")

    # Step 2: paraphrase in batches of BATCH_SIZE and append to *_augment.jsonl.
    config = types.GenerateContentConfig(temperature=0.7)
    last_request_time = [0.0]
    total_tokens = 0
    total_requests = 0

    with genai.Client(api_key=api_key) as client:
        for split in SPLITS:
            selected = selected_by_split[split]
            out_path = PROCESSED_DIR / f"{split}_augment.jsonl"
            done_ids = (
                {row["pair_id"] for row in load_jsonl(out_path)}
                if out_path.exists()
                else set()
            )
            pending = [row for row in selected if row["pair_id"] not in done_ids]
            if not pending:
                print(f"[{split}] Already complete ({len(done_ids)} rows).")
                continue

            num_batches = (len(pending) + BATCH_SIZE - 1) // BATCH_SIZE
            print(f"\n[{split}] {len(pending)} pending rows ({num_batches} batches) -> {out_path.name}")

            with open(out_path, "a", encoding="utf-8") as out_f:
                for b_idx in range(num_batches):
                    batch = pending[b_idx * BATCH_SIZE : (b_idx + 1) * BATCH_SIZE]
                    numbered = "\n".join(
                        f"{i}. {' '.join(row['input'].split())}"
                        for i, row in enumerate(batch, start=1)
                    )
                    prompt = PROMPT_TEMPLATE.format(questions=numbered)

                    rephrased_list = None
                    usage = None
                    for attempt in range(1, MAX_PARSE_RETRIES + 1):
                        response = call_with_retry(client, prompt, config, last_request_time)
                        total_requests += 1
                        usage = response.usage_metadata
                        if usage and usage.total_token_count:
                            total_tokens += usage.total_token_count

                        rephrased_list = parse_numbered_list(response.text or "", len(batch))
                        if rephrased_list is not None:
                            break
                        print(
                            f"  [{split} batch {b_idx + 1}/{num_batches}] "
                            f"Parse mismatch on attempt {attempt}/{MAX_PARSE_RETRIES}; retrying..."
                        )

                    if rephrased_list is None:
                        print(
                            f"  [{split} batch {b_idx + 1}/{num_batches}] "
                            "Skipped after failed parse attempts; re-run script to retry."
                        )
                        continue

                    for row, rephrased in zip(batch, rephrased_list):
                        augmented = {**row, "input": rephrased}
                        out_f.write(json.dumps(augmented, ensure_ascii=False) + "\n")
                    out_f.flush()

                    tok_info = (
                        f"in={usage.prompt_token_count}, out={usage.candidates_token_count}, total={usage.total_token_count}"
                        if usage
                        else "tokens=n/a"
                    )
                    print(f"  [{split}] batch {b_idx + 1}/{num_batches} saved ({len(batch)} rows | {tok_info})")

    print(f"\nDone. Requests made: {total_requests} | Total tokens: {total_tokens}")


if __name__ == "__main__":
    main()
