from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Tuple

from pydantic import ValidationError

from .llm_chain import build_extraction_chain
from .models import TicketExtraction


@dataclass
class PipelineConfig:
    temperature: float = 0.05
    timeout: int = 60
    max_retries: int = 2
    retry_backoff_seconds: float = 1.5
    output_path: str = "logs/outputs.jsonl"


def ensure_logs_dir(output_path: str) -> None:
    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)


def run_pipeline(
    rows: Iterable[Tuple[str, dict]], config: PipelineConfig
) -> dict:
    run_id = str(uuid.uuid4())
    ensure_logs_dir(config.output_path)

    chain = build_extraction_chain(
        temperature=config.temperature, timeout=config.timeout
    )

    processed = 0
    skipped = 0
    errors = 0

    with open(config.output_path, "a", encoding="utf-8") as fout:
        for source_id, payload in rows:
            ticket_text = (payload.get("ticket_text") or "").strip()
            if not ticket_text or len(ticket_text) < 3:
                # default fallback per spec
                extraction = TicketExtraction(
                    issue_type="general",
                    urgency="low",
                    channel="unknown",
                    entities={},
                    summary=(ticket_text or "Short or empty input"),
                    status_suggestion="open",
                )
            else:
                attempt = 0
                last_err = None
                while attempt <= config.max_retries:
                    try:
                        result = chain.invoke({"ticket_text": ticket_text})
                        # chain already returns validated model, but be robust
                        if isinstance(result, TicketExtraction):
                            extraction = result
                        else:
                            extraction = TicketExtraction.model_validate(result)
                        break
                    except (ValidationError, Exception) as e:  # noqa: BLE001
                        last_err = e
                        attempt += 1
                        if attempt > config.max_retries:
                            extraction = None
                            break
                        time.sleep(config.retry_backoff_seconds * attempt)

                if extraction is None:
                    errors += 1
                    # Detailed error log
                    try:
                        print(
                            json.dumps(
                                {
                                    "error": str(last_err),
                                    "source_id": source_id,
                                },
                                ensure_ascii=False,
                            )
                        )
                    except Exception:
                        pass
                    processed += 1
                    continue

            log_row = {
                "run_id": run_id,
                "source_id": source_id,
                "output": json.loads(extraction.model_dump_json()),
            }

            # stdout pretty JSON per spec
            print(json.dumps(log_row["output"], ensure_ascii=False, indent=2))

            # append-safe JSONL
            fout.write(json.dumps(log_row, ensure_ascii=False) + "\n")

            processed += 1

    return {"run_id": run_id, "processed": processed, "skipped": skipped, "errors": errors}


