# visualizer.py
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict, Optional
import re


@dataclass
class VisualNode:
    id: str          # internal identifier (Blueprint Name="...")
    label: str       # display label
    node_class: str  # e.g. "BlueprintGraph.K2Node_CallFunction"


@dataclass
class VisualEdge:
    src: str         # source node id
    dst: str         # target node id
    label: Optional[str] = None  # optional label (e.g. pin name)


@dataclass
class VisualGraph:
    nodes: List[VisualNode]
    edges: List[VisualEdge]


_BEGIN_OBJECT_RE = re.compile(
    r"Begin Object(?P<body>.+?)End Object",
    re.DOTALL
)

_CLASS_NAME_RE = re.compile(
    r"Class=/Script/(?P<classname>[^\s]+)"
)

_NAME_RE = re.compile(
    r'Name="(?P<name>[^"]+)"'
)

# Example pin line:
# LinkedTo(0)=EdGraphPin'K2Node_CallFunction_12.EdGraphPin_1234'
_LINKED_TO_RE = re.compile(
    r"LinkedTo\([^)]*\)=EdGraphPin'(?P<target>[^\.']+)\."
)


def _parse_nodes(raw_text: str) -> Dict[str, VisualNode]:
    """
    Parse node blocks from Blueprint text and return a dict of id->VisualNode.
    """
    nodes: Dict[str, VisualNode] = {}

    for match in _BEGIN_OBJECT_RE.finditer(raw_text):
        body = match.group("body")

        cls_match = _CLASS_NAME_RE.search(body)
        name_match = _NAME_RE.search(body)

        if not cls_match or not name_match:
            continue

        node_class = cls_match.group("classname").strip()
        node_id = name_match.group("name").strip()

        # Make a nicer label for display
        # e.g. "K2Node_CallFunction_12" -> "CallFunction_12"
        label = node_id
        if "K2Node_" in label:
            label = label.split("K2Node_", 1)[-1]

        nodes[node_id] = VisualNode(
            id=node_id,
            label=label,
            node_class=node_class,
        )

    return nodes


def _parse_edges(raw_text: str, nodes: Dict[str, VisualNode]) -> List[VisualEdge]:
    """
    Parse edges based on LinkedTo(...) references inside node blocks.
    """
    edges: List[VisualEdge] = []

    for match in _BEGIN_OBJECT_RE.finditer(raw_text):
        body = match.group("body")

        name_match = _NAME_RE.search(body)
        if not name_match:
            continue
        src_id = name_match.group("name").strip()
        if src_id not in nodes:
            continue

        # Find all LinkedTo entries in this node's block
        for link_match in _LINKED_TO_RE.finditer(body):
            target_id = link_match.group("target").strip()
            if target_id in nodes:
                edges.append(VisualEdge(src=src_id, dst=target_id))

    return edges


def parse_blueprint_graph(raw_text: str) -> VisualGraph:
    """
    Parse the raw Blueprint clipboard text into a VisualGraph.
    Best-effort: may miss some connections but gives a useful structure.
    """
    nodes = _parse_nodes(raw_text)
    edges = _parse_edges(raw_text, nodes)
    return VisualGraph(nodes=list(nodes.values()), edges=edges)


def format_flow_text(graph: VisualGraph) -> str:
    """
    Produce a simple text-based flow description from the graph.
    """
    if not graph.nodes:
        return "No nodes detected in snippet."

    # Build adjacency
    outgoing: Dict[str, List[str]] = {n.id: [] for n in graph.nodes}
    for edge in graph.edges:
        outgoing.setdefault(edge.src, []).append(edge.dst)

    # Map id -> label
    labels = {n.id: n.label for n in graph.nodes}

    lines: List[str] = []
    lines.append(f"Nodes: {len(graph.nodes)}")
    lines.append(f"Edges: {len(graph.edges)}")
    lines.append("")
    lines.append("Flow (source -> targets):")
    lines.append("--------------------------")

    # Show nodes with outgoing edges first
    for node in graph.nodes:
        outs = outgoing.get(node.id, [])
        if outs:
            targets = ", ".join(labels.get(t, t) for t in outs)
            lines.append(f"{labels[node.id]} -> {targets}")

    # Show isolated nodes
    isolated = [
        n for n in graph.nodes if not outgoing.get(n.id)
    ]
    if isolated:
        lines.append("")
        lines.append("Isolated / terminal nodes:")
        for n in isolated:
            lines.append(f"  {n.label}")

    return "\n".join(lines)
