# summary.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass
class SnippetSummary:
    """Simple analysis result for a Blueprint snippet."""
    node_count: int
    node_classes: Dict[str, int]


def analyze_blueprint_text(raw_text: str) -> SnippetSummary:
    """
    Parse the raw Blueprint clipboard text and return:
      - total node count
      - count per node class (K2Node_* etc.)
    """
    lines = raw_text.splitlines()

    marker = "Begin Object Class=/Script/"
    node_lines = [ln for ln in lines if marker in ln]
    node_count = len(node_lines)

    node_classes: Dict[str, int] = {}

    for ln in node_lines:
        idx = ln.find(marker)
        if idx == -1:
            continue
        start = idx + len(marker)
        end = ln.find(" ", start)
        if end == -1:
            end = len(ln)
        cls = ln[start:end].strip()
        if not cls:
            continue
        node_classes[cls] = node_classes.get(cls, 0) + 1

    return SnippetSummary(node_count=node_count, node_classes=node_classes)


def format_summary_text(summary: SnippetSummary) -> str:
    """
    Turn a SnippetSummary into a multi-line human-readable string
    for the UI's summary box.
    """
    lines_out = [f"Node count: {summary.node_count}"]

    if summary.node_classes:
        lines_out.append("")
        lines_out.append("Node classes:")
        for cls, count in sorted(summary.node_classes.items(),
                                 key=lambda kv: kv[0]):
            lines_out.append(f"  {cls}: {count}")

    return "\n".join(lines_out)
