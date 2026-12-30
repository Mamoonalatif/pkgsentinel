"""Scores for one release, alone or against its own history."""
import numpy as np

from .capability import SINKS, SOURCES
from .package import Graph

PHASES, STRENGTHS = ("install", "runtime"), ("flow", "near")
EDGE_SPACE = [(s, k, p, t) for s in SOURCES for k in SINKS for p in PHASES for t in STRENGTHS]
FEATURES = ["/".join(e) for e in EDGE_SPACE] + ["blobs", "new_hook"]
SOURCE_WEIGHT = {"secret_file": 3.0, "env": 1.5, "host_info": 1.5, "decoded": 2.0, "network": 1.0}
SINK_WEIGHT = {"network": 1.5, "eval": 2.0, "exec": 1.5, "write": 0.5}


def edge_weight(edge: tuple) -> float:
    source, sink, phase, strength = edge
    return SOURCE_WEIGHT[source] * SINK_WEIGHT[sink] * (2.0 if phase == "install" else 1.0) * (
        1.0 if strength == "flow" else 0.35)


def new_edges(graph: Graph, history: list[Graph]) -> dict:
    """Edges this release has that no earlier release had."""
    seen = {e for g in history for e in g.edges}
    return {e: f for e, f in graph.edges.items() if e not in seen}


def vector(graph: Graph, history: list[Graph] | None = None) -> np.ndarray:
    """history=None gives the single-version view."""
    edges = graph.edges if history is None else new_edges(graph, history)
    if history is None:
        blobs, hooks = graph.blobs, bool(graph.hooks)
    else:
        blobs = max(0, graph.blobs - max((g.blobs for g in history), default=0))
        hooks = bool(set(graph.hooks) - {h for g in history for h in g.hooks})
    return np.array([float(e in edges) for e in EDGE_SPACE] + [min(blobs, 5) / 5, float(hooks)])


def rule_score(graph: Graph, history: list[Graph] | None = None) -> float:
    """Sum of the weights of the three heaviest edges (so large packages are not punished for size)."""
    edges = graph.edges if history is None else new_edges(graph, history)
    v = vector(graph, history)
    return sum(sorted((edge_weight(e) for e in edges), reverse=True)[:3]) + 3 * v[-2] + 2 * v[-1]
