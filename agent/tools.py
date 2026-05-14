import os
import json
import urllib.request
import urllib.parse

from ddgs import DDGS


class Tool:
    def __init__(self, name, fn, input_schema, output_schema, reliability, fallback=None):
        self.name = name
        self.fn = fn
        self.input_schema = input_schema
        self.output_schema = output_schema
        self.reliability = reliability
        self.fallback = fallback  # Tool instance, not string

    def execute(self, input_data: dict) -> dict:
        print(f"[Tool] executing {self.name}...")
        try:
            result = self.fn(**input_data)
            return {"success": True, "data": result, "tool": self.name}
        except Exception as e:
            print(f"[Tool] {self.name} failed: {e}")
            if self.fallback:
                print(f"[Tool] falling back to {self.fallback.name}")
                return self.fallback.execute(input_data)
            return {"success": False, "error": str(e), "tool": self.name}


# ── real implementations ──────────────────────────────────────────────────────

def _ddg_search(query: str, max_results: int = 3) -> list:
    with DDGS() as ddgs:
        results = list(ddgs.text(query, max_results=max_results))
    return [
        {"title": r.get("title"), "url": r.get("href"), "snippet": r.get("body", "")}
        for r in results
    ]


def _web_search_fail(query: str, max_results: int = 3) -> list:
    """Force-fail stub — used to test fallback execution."""
    raise Exception("force fail — testing fallback path")


def _entity_extract_stub(text: str) -> dict:
    """Stub until Groq key is configured. Returns safe empty structure."""
    words = text.split()
    candidates = [w for w in words if w[0].isupper() and len(w) > 3] if words else []
    return {
        "entities": candidates[:3],
        "locations": [],
        "time": None,
    }


def _wiki_lookup(entity: str) -> dict:
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(entity)}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "osint-agent/1.0"})
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read())
        return {"summary": data.get("extract", "")[:400]}
    except Exception as e:
        print(f"[Tool] wiki_lookup failed for '{entity}': {e}")
        return {"summary": ""}


# ── registry ──────────────────────────────────────────────────────────────────

_ddg_fallback = Tool(
    name="ddg_search",
    fn=_ddg_search,
    input_schema={"query": "str", "max_results": "int"},
    output_schema={"results": "list[{title, url, snippet}]"},
    reliability=0.75,
)

tool_registry = {
    "web_search": Tool(
        name="web_search",
        fn=_ddg_search,              # real search; swap to _web_search_fail to demo fallback
        input_schema={"query": "str", "max_results": "int"},
        output_schema={"results": "list[{title, url, snippet}]"},
        reliability=0.85,
        fallback=_ddg_fallback,
    ),
    "entity_extract": Tool(
        name="entity_extract",
        fn=_entity_extract_stub,     # swap to _groq_entity_extract when key ready
        input_schema={"text": "str"},
        output_schema={"entities": "list[str]", "locations": "list[str]", "time": "str|null"},
        reliability=0.80,
    ),
    "behavior_lookup": Tool(
        name="behavior_lookup",
        fn=_wiki_lookup,
        input_schema={"entity": "str"},
        output_schema={"summary": "str"},
        reliability=0.70,
    ),
}
