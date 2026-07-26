from __future__ import annotations

import os
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass(slots=True)
class DWSIMInstallation:
    root: str
    executable: str | None
    dll_count: int
    automation_candidates: list[str]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def candidate_dwsim_roots() -> list[Path]:
    user = Path.home()
    candidates = [
        Path(r"C:\Program Files\DWSIM"),
        Path(r"C:\Program Files (x86)\DWSIM"),
        user / "AppData" / "Local" / "DWSIM",
        user / "AppData" / "Roaming" / "DWSIM",
    ]
    for env_name in ("DWSIM_HOME", "DWSIM_DIR"):
        value = os.environ.get(env_name)
        if value:
            candidates.insert(0, Path(value))
    return candidates


def find_dwsim_installations(extra_paths: list[str] | None = None) -> list[DWSIMInstallation]:
    roots = candidate_dwsim_roots()
    if extra_paths:
        roots = [Path(path) for path in extra_paths] + roots
    found: list[DWSIMInstallation] = []
    seen: set[str] = set()
    for root in roots:
        if not root.exists():
            continue
        resolved = str(root.resolve()).lower()
        if resolved in seen:
            continue
        seen.add(resolved)
        exes = list(root.rglob("DWSIM*.exe"))
        dlls = list(root.rglob("*.dll"))
        automation = [
            str(path)
            for path in dlls
            if any(token in path.name.lower() for token in ("automation", "dwsim", "interfaces", "sharedclasses"))
        ][:50]
        found.append(
            DWSIMInstallation(
                root=str(root),
                executable=str(exes[0]) if exes else None,
                dll_count=len(dlls),
                automation_candidates=automation,
            )
        )
    return found

