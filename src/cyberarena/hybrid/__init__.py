"""AI assistance around the deterministic engine. See docs/HYBRID.md.

Light modules (ticket_reader, review, explain, policy_text, llmcall, redact) need no extra dependencies beyond an optional OpenAI key.
The LangGraph orchestration (run_case, resume, graph_mermaid, status, system_H) is imported on first use, so `pip install cyberarena`
without the `hybrid` extra still works for everything else.
"""
_GRAPH_API = ("investigate_run", "get_graph", "graph_mermaid", "resume", "run_case", "status", "system_H")


def __getattr__(name):
    if name in _GRAPH_API:
        from . import service
        return getattr(service, name)
    raise AttributeError(name)
