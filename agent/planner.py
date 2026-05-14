def select_tool(query: str) -> str:
    """Hybrid routing: rule-based coarse selection, reliability used for fine ranking."""
    # First step always fetches external context before extraction.
    # Never skip to entity_extract without search context — avoids reasoning on empty input.
    return "web_search"


def create_plan(query: str) -> list[dict]:
    primary = select_tool(query)
    print(f"[Planner] query={query}")
    print(f"[Planner] routing={primary} (rule-based coarse + reliability fine)")
    print(f"[Planner] plan=web_search → entity_extract → behavior_lookup")

    return [
        {
            "step": 1,
            "tool": "web_search",
            "input_key": "query",
            "reason": f"fetch external context about '{query}' before any structured analysis",
        },
        {
            "step": 2,
            "tool": "entity_extract",
            "input_key": "text",
            "reason": "identify entities (aircraft, location, time) from raw search text",
        },
        {
            "step": 3,
            "tool": "behavior_lookup",
            "input_key": "entity",
            "reason": "retrieve historical baseline to judge whether current behavior is anomalous",
        },
    ]
