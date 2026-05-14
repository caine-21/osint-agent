from planner import create_plan
from tools import tool_registry
from reasoner import analyze
from memory import AgentMemory

DEBUG = True
FORCE_LOW_CONFIDENCE = False
MAX_ITER = 2


def log(tag: str, msg: str):
    if DEBUG:
        print(f"[{tag}] {msg}")


def evaluate(observations: list, reasoning: dict) -> dict:
    search_text = observations[0] if observations else ""
    entities = observations[1] if len(observations) > 1 else {}
    history = observations[2] if len(observations) > 2 else {}

    entity_list = entities.get("entities", []) if isinstance(entities, dict) else []
    incidents = history.get("historical_incidents", 0) if isinstance(history, dict) else 0

    confidence = 0.85
    missing_info = []

    if not entity_list:
        confidence -= 0.3
        missing_info.append("entity unidentified — no baseline comparison possible")

    if incidents == 0:
        confidence -= 0.2
        missing_info.append("no historical baseline — pattern recognition unreliable")

    if "transponder" not in search_text:
        confidence -= 0.1
        missing_info.append("transponder behavior unconfirmed — key signal absent")

    if reasoning.get("contradictions"):
        confidence -= 0.15
        missing_info.append(f"contradictions detected: {reasoning['contradictions'][0]}")

    if FORCE_LOW_CONFIDENCE:
        confidence = 0.5
        missing_info.append("debug: forced low confidence")

    evidence_count = len(reasoning.get("evidence_used", []))
    evidence_strength = "strong" if evidence_count >= 3 else "medium" if evidence_count >= 1 else "weak"

    deductions = []
    if not entities.get("entities", []) if isinstance(entities, dict) else True:
        deductions.append("−0.30: entity unidentified")
    if (history.get("historical_incidents", 0) if isinstance(history, dict) else 0) == 0:
        deductions.append("−0.20: no historical baseline")
    if "transponder" not in str(search_text):
        deductions.append("−0.10: transponder signal absent")
    if reasoning.get("contradictions"):
        deductions.append("−0.15: contradictions in evidence")
    confidence_why = f"base=0.85; {', '.join(deductions)}" if deductions else "base=0.85; no deductions"

    uncertainty_source = "; ".join(missing_info) if missing_info else "none"

    return {
        "conclusion": reasoning["conclusion"],
        "confidence": round(confidence, 2),
        "confidence_why": confidence_why,
        "evidence_strength": evidence_strength,
        "uncertainty_source": uncertainty_source,
        "contradiction": bool(reasoning.get("contradictions")),
        "status": "confident" if confidence >= 0.7 else "uncertain",
        "missing_info": missing_info,
        "action": "report ready" if confidence >= 0.7 else "need more data",
    }


def decide_reflection_strategy(result: dict, iteration: int) -> dict:
    """Strategy-based reflection — not just rerun, but adjust approach."""
    missing = " ".join(result.get("missing_info", []))
    strength = result.get("evidence_strength", "weak")

    if "trajectory" in missing or "flight path" in missing:
        return {
            "tool": "behavior_lookup",
            "input_key": "entity",
            "query_modifier": "detailed flight trajectory route",
            "reason": "trajectory data missing → switch to behavior lookup for route patterns",
        }
    elif strength == "weak":
        return {
            "tool": "web_search",
            "input_key": "query",
            "query_modifier": "historical incidents 2022 2023 2024",
            "reason": "weak evidence → expand temporal range to build stronger baseline",
        }
    elif "contradiction" in missing or result.get("contradiction"):
        return {
            "tool": "web_search",
            "input_key": "query",
            "query_modifier": "independent verification alternative source",
            "reason": "contradictions detected → seek alternative source to resolve conflict",
        }
    else:
        return {
            "tool": "web_search",
            "input_key": "query",
            "query_modifier": "additional context details",
            "reason": "insufficient data → broaden search scope",
        }


def run_tool_loop(query: str, plan: list, prior_obs: list = None, memory: AgentMemory = None) -> list:
    observations = []
    tool_input = query
    prior_obs = prior_obs or []

    for step in plan:
        tool_name = step["tool"]
        reason = step["reason"]

        log("Decision", f"Step {step['step']}: {reason} → calling {tool_name}")

        tool_obj = tool_registry[tool_name]
        input_key = step["input_key"]

        all_obs = prior_obs + observations
        if tool_name == "entity_extract":
            raw = all_obs[0] if all_obs else query
            if isinstance(raw, list):
                tool_input = " ".join(r.get("snippet", "") for r in raw)
            else:
                tool_input = str(raw)
        elif tool_name == "behavior_lookup":
            prev = all_obs[1] if len(all_obs) > 1 else {}
            entities = prev.get("entities", []) if isinstance(prev, dict) else []
            tool_input = entities[0] if entities else query
        else:
            tool_input = query

        # Memory: skip duplicate web searches (cost optimization)
        if tool_name == "web_search" and memory and memory.already_searched(tool_input):
            log("Memory", f"skip duplicate search: '{tool_input}'")
            continue
        if tool_name == "web_search" and memory:
            memory.add_search(tool_input)

        result = tool_obj.execute({input_key: tool_input})
        obs = result["data"] if result["success"] else {}
        observations.append(obs)
        log("Observation", f"Step {step['step']} result: {str(obs)[:100]}...")

    return observations


def run_agent(query: str) -> dict:
    log("Agent", f"Starting OSINT analysis for: '{query}'")

    plan = create_plan(query)
    log("Plan", f"Generated {len(plan)} steps: {[s['tool'] for s in plan]}")

    memory = AgentMemory()
    observations = run_tool_loop(query, plan, memory=memory)

    raw_search = observations[0] if observations else ""
    search_text = " ".join(r.get("snippet", "") for r in raw_search) if isinstance(raw_search, list) else str(raw_search)
    entities = observations[1] if len(observations) > 1 else {}
    history = observations[2] if len(observations) > 2 else {}

    log("Reasoning", "Analyzing evidence — comparing observations against historical baseline")
    reasoning = analyze(search_text, entities, history)
    log("Reasoning:Observation", f"Raw signals: entities={entities.get('entities', []) if isinstance(entities, dict) else []}, transponder_in_text={'transponder' in str(search_text).lower()}, incidents={history.get('historical_incidents', 0) if isinstance(history, dict) else 0}")
    log("Reasoning:Interpretation", f"Pattern match: {reasoning['interpretation']} | Evidence: {reasoning['evidence_used']}")
    log("Reasoning:Conclusion", reasoning["conclusion"])
    if reasoning["anomaly_signals"]:
        log("Reasoning:Anomaly", f"{reasoning['anomaly_signals']}")

    result = evaluate(observations, reasoning)

    iteration = 0
    while result["status"] == "uncertain" and iteration < MAX_ITER:
        iteration += 1
        strategy = decide_reflection_strategy(result, iteration)

        log(
            "Reflection",
            f"Iteration {iteration}/{MAX_ITER} — strategy: {strategy['reason']}",
        )

        supplement_plan = [
            {
                "step": f"R{iteration}",
                "tool": strategy["tool"],
                "input_key": strategy["input_key"],
                "reason": strategy["reason"],
            }
        ]
        extra_query = f"{query} {strategy['query_modifier']}"
        extra_obs = run_tool_loop(extra_query, supplement_plan, prior_obs=observations, memory=memory)
        observations.extend(extra_obs)

        raw_search = observations[0] if observations else ""
        search_text = " ".join(r.get("snippet", "") for r in raw_search) if isinstance(raw_search, list) else str(raw_search)
        reasoning = analyze(search_text, entities, history)
        result = evaluate(observations, reasoning)

        log("Reflection", f"After iteration {iteration}: confidence={result['confidence']}, status={result['status']}")

    if result["status"] == "uncertain":
        log("Agent", f"Reached MAX_ITER={MAX_ITER} — returning uncertain result (system does not fabricate)")

    return result
