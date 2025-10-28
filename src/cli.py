from __future__ import annotations

import argparse
import json
import os
import sys

from dotenv import load_dotenv

from .csv_utils import iter_support_tickets
from .logger_utils import setup_logging
from .pipeline import PipelineConfig, run_pipeline
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Analyze support tickets from CSV using Gemini 2.5 Flash and output structured JSON."
        )
    )
    parser.add_argument("csv_path", help="Path to CSV file containing support tickets")
    parser.add_argument(
        "--output",
        default="logs/outputs.jsonl",
        help="Path to append JSONL log (default: logs/outputs.jsonl)",
    )
    parser.add_argument("--temperature", type=float, default=0.05)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--max-retries", type=int, default=2)

    args = parser.parse_args(argv)

    setup_logging()

    # Load .env for API keys; do not expose in code
    load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

    if not os.getenv("GOOGLE_API_KEY"):
        print("GOOGLE_API_KEY not found. Please define it in the .env file.", file=sys.stderr)
        return 2

    if not os.path.exists(args.csv_path):
        print("CSV path not found: " + args.csv_path, file=sys.stderr)
        return 2

    rows = iter_support_tickets(args.csv_path)
    config = PipelineConfig(
        temperature=args.temperature,
        timeout=args.timeout,
        max_retries=args.max_retries,
        output_path=args.output,
    )
    summary = run_pipeline(rows, config)
    # Final summary
    print(json.dumps({"summary": summary}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


