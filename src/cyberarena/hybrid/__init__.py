"""Hybrid triage: the deterministic engine plus a bounded LLM second opinion, orchestrated with LangGraph. See docs/HYBRID.md."""
from .service import get_graph, graph_mermaid, resume, run_case, status, system_H  # noqa: F401
