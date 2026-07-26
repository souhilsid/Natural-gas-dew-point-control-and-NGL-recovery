from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


DEFAULT_KEYWORDS = [
    "natural gas",
    "electricity mix",
    "electricity consumption",
    "water supply",
    "tap water",
    "wastewater treatment",
    "transport freight",
    "steel",
]


def write_provider_candidates(output_path: Path, keywords: list[str] | None = None) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        {
            "object_name": "<run with openLCA IPC provider search to populate>",
            "uuid": "",
            "object_type": "PROCESS",
            "location": "",
            "category": "",
            "search_keyword": keyword,
            "suggested_relevance_score": 0.0,
        }
        for keyword in (keywords or DEFAULT_KEYWORDS)
    ]
    pd.DataFrame(rows).to_csv(output_path, index=False)
    return output_path


def discover_provider_candidates_via_ipc(
    output_path: Path,
    host: str = "localhost",
    port: int = 8000,
    keywords: list[str] | None = None,
) -> Path:
    """Search installed openLCA process descriptors using the verified olca_ipc API."""
    try:
        import olca_ipc
        import olca_schema as o
    except ImportError:
        return write_provider_candidates(output_path, keywords)

    client = olca_ipc.Client(port if host in {"localhost", "127.0.0.1"} else f"http://{host}:{port}")
    descriptors = client.get_descriptors(o.Process)
    rows: list[dict[str, Any]] = []
    for keyword in (keywords or DEFAULT_KEYWORDS):
        keyword_parts = keyword.lower().split()
        for ref in descriptors:
            name = (ref.name or "").lower()
            category = (ref.category or "").lower()
            haystack = f"{name} {category}"
            score = sum(1 for part in keyword_parts if part in haystack) / max(len(keyword_parts), 1)
            if score <= 0:
                continue
            rows.append(
                {
                    "object_name": ref.name or "",
                    "uuid": ref.id or "",
                    "object_type": str(ref.ref_type or "PROCESS"),
                    "location": ref.location or "",
                    "category": ref.category or "",
                    "search_keyword": keyword,
                    "suggested_relevance_score": round(score, 3),
                }
            )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).sort_values(
        ["search_keyword", "suggested_relevance_score", "object_name"],
        ascending=[True, False, True],
    ).to_csv(output_path, index=False)
    return output_path
