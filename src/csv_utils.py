from __future__ import annotations

from typing import Dict, Iterable, Tuple

import csv


def iter_support_tickets(csv_path: str) -> Iterable[Tuple[str, Dict[str, str]]]:
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        headers = [h.strip() for h in reader.fieldnames or []]
        # Heuristic: choose text column by common names
        text_column_candidates = ["sikayet", "şikayet", "aciklama", "açıklama", "mesaj","text", "message", "ticket_text", "content", "body", "description"]
        id_candidates = ["id", "ticket_id", "case_id", "row_id"]

        text_col = next((c for c in text_column_candidates if c in headers), None)
        if text_col is None and headers:
            # fallback: first non-id-looking column
            text_col = next((h for h in headers if h not in id_candidates), headers[0])

        id_col = next((c for c in id_candidates if c in headers), None)

        for idx, row in enumerate(reader):
            source_id = (row.get(id_col) if id_col else None) or str(idx)
            ticket_text = (row.get(text_col) or "").strip()
            yield source_id, {"ticket_text": ticket_text}


