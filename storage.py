# storage.py
import json
import re
from datetime import datetime
from json import JSONDecodeError
from pathlib import Path
from typing import List, Optional

from models import Snippet


IMAGE_EXTS = [".png", ".jpg", ".jpeg", ".bmp", ".gif"]


class SnippetStorage:
    """
    Manages a snippet library in a chosen folder.

    Layout:
      <library_root>/
        dash_move.json
        dash_move.txt
        dash_move.png

        open_door.json
        open_door.txt
        open_door.jpg

    The app:
      - scans *.json
      - derives .txt & image paths from the same base name (id)
    """

    def __init__(self, library_root: Path):
        self.library_root = library_root
        self.library_root.mkdir(parents=True, exist_ok=True)

    # ---------- helpers ----------

    def _json_files(self) -> List[Path]:
        return sorted(self.library_root.glob("*.json"))

    def _safe_id_from_name(self, name: str) -> str:
        """Create a filesystem-safe id from a snippet name."""
        if not name:
            name = "snippet"
        s = name.lower().strip()
        # Replace non-alphanumeric with underscore
        s = re.sub(r"[^a-z0-9]+", "_", s)
        s = s.strip("_")
        if not s:
            s = "snippet"
        # Ensure uniqueness by appending numbers if needed
        candidate = s
        i = 1
        while (self.library_root / f"{candidate}.json").exists():
            candidate = f"{s}_{i}"
            i += 1
        return candidate

    def _screenshot_path(self, snippet_id: str) -> Optional[Path]:
        """Return existing screenshot path if any, else None."""
        for ext in IMAGE_EXTS:
            p = self.library_root / f"{snippet_id}{ext}"
            if p.exists():
                return p
        return None

    # ---------- public API ----------

    def load_all(self) -> List[Snippet]:
        """Load all snippet metadata from *.json files."""
        snippets: List[Snippet] = []
        for json_path in self._json_files():
            try:
                raw = json.loads(json_path.read_text(encoding="utf-8"))
            except (JSONDecodeError, OSError):
                # Skip bad/invalid files
                continue
            stem = json_path.stem
            snip = Snippet.from_dict(raw, stem)

            # If JSON didn't know about screenshot, auto-detect
            if not snip.has_screenshot:
                snip.has_screenshot = self._screenshot_path(snip.id) is not None

            snippets.append(snip)
        return snippets

    def save_snippet_from_clipboard(
        self,
        clipboard_text: str,
        name: str,
        category: str,
        tags: List[str],
    ) -> Snippet:
        """Create new snippet files: <id>.txt + <id>.json."""
        snippet_id = self._safe_id_from_name(name or "snippet")
        now = datetime.utcnow().isoformat()

        # Write .txt file with raw Blueprint text
        txt_path = self.library_root / f"{snippet_id}.txt"
        txt_path.write_text(clipboard_text, encoding="utf-8")

        snip = Snippet(
            id=snippet_id,
            name=name or snippet_id,
            category=category or "General",
            tags=tags,
            notes="",
            engine_version=None,
            created_at=now,
            has_screenshot=False,
        )

        self._write_snippet_json(snip)
        return snip

    def _write_snippet_json(self, snippet: Snippet) -> None:
        json_path = self.library_root / f"{snippet.id}.json"
        json_path.write_text(json.dumps(snippet.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

    def update_snippet_metadata(self, snippet: Snippet) -> None:
        """Re-write that snippet's JSON metadata (no text touch)."""
        self._write_snippet_json(snippet)

    def delete_snippet(self, snippet: Snippet) -> None:
        """Delete .json, .txt, and screenshot (if exists)."""
        json_path = self.library_root / f"{snippet.id}.json"
        txt_path = self.library_root / f"{snippet.id}.txt"

        if json_path.exists():
            json_path.unlink()
        if txt_path.exists():
            txt_path.unlink()

        shot = self._screenshot_path(snippet.id)
        if shot and shot.exists():
            shot.unlink()

    def read_snippet_text(self, snippet: Snippet) -> str:
        """Read the raw Blueprint text from <id>.txt."""
        txt_path = self.library_root / f"{snippet.id}.txt"
        if not txt_path.exists():
            return ""
        try:
            return txt_path.read_text(encoding="utf-8")
        except OSError:
            return ""

    def attach_screenshot(self, snippet: Snippet, source_image_path: Path) -> Snippet:
        """
        Copy the selected image to <id>.<ext> in the library.
        Updates has_screenshot and writes JSON.
        """
        ext = source_image_path.suffix.lower()
        if ext not in IMAGE_EXTS:
            # Default to .png if unknown
            ext = ".png"

        dest_path = self.library_root / f"{snippet.id}{ext}"
        dest_path.write_bytes(source_image_path.read_bytes())

        snippet.has_screenshot = True
        self._write_snippet_json(snippet)
        return snippet

    def screenshot_path_for(self, snippet: Snippet) -> Optional[Path]:
        """Get screenshot path for a snippet if one exists."""
        if not snippet.has_screenshot:
            return None
        return self._screenshot_path(snippet.id)
