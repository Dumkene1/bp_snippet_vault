# models.py
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional


@dataclass
class Snippet:
    """
    Represents a single snippet's metadata (no raw Blueprint text here).
    On disk:
      <id>.json  -> this metadata
      <id>.txt   -> raw Blueprint text
      <id>.png   -> optional screenshot (or .jpg/.jpeg/.bmp/.gif)
    """
    id: str                 # file stem, e.g. "dash_move"
    name: str               # human-friendly name
    category: str           # e.g. "Movement", "AI"
    tags: List[str]         # ["movement", "dash"]
    notes: str              # free-form notes
    engine_version: Optional[str]
    created_at: str         # ISO timestamp
    has_screenshot: bool

    @staticmethod
    def from_dict(data: dict, file_stem: str) -> "Snippet":
        """Create from JSON dict + filename stem (without extension)."""
        return Snippet(
            id=data.get("id", file_stem),
            name=data.get("name", file_stem),
            category=data.get("category", "General"),
            tags=data.get("tags") or [],
            notes=data.get("notes", ""),
            engine_version=data.get("engine_version"),
            created_at=data.get("created_at", datetime.utcnow().isoformat()),
            has_screenshot=bool(data.get("has_screenshot", False)),
        )

    def to_dict(self) -> dict:
        """Convert to a dict suitable for JSON."""
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "tags": self.tags,
            "notes": self.notes,
            "engine_version": self.engine_version,
            "created_at": self.created_at,
            "has_screenshot": self.has_screenshot,
        }
