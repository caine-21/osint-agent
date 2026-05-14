# AI Automated Information Collection System

Automates competitive intelligence, trend monitoring, and market research — replacing manual search and copy-paste workflows with a structured, reliable pipeline.

## What it does

Input a topic or company name → the agent automatically searches multiple sources, extracts key entities, scores confidence, and returns a structured report ready to use.

**Business use cases:**
- Competitive monitoring — track competitor moves, product launches, pricing changes
- Content research — find trending topics and angles before writing
- Market intelligence — aggregate public data into structured summaries for decision-making
- Due diligence — quickly surface key facts about a company or person

## How it works

```
Query
  └─ Planner       decides search strategy based on query type
       └─ Tools     web search → entity extraction → knowledge lookup
            └─ Reasoner   produces structured analysis, not a summary
                 └─ Evaluator  confidence score + uncertainty disclosure
                      └─ Reflection  low confidence → retry with new strategy
```

## Reliability features

- **Automatic fallback** — if the primary search source fails, the agent switches to a backup source without interruption
- **Deduplication** — avoids re-running the same search within a session (reduces cost and latency)
- **Confidence scoring** — every report includes a confidence level and a breakdown of why confidence is high or low
- **Structured output** — results are JSON-formatted, ready to pipe into downstream tools or dashboards

## Quick start

```bash
python main.py 1   # standard query → structured report
python main.py 2   # low confidence scenario → reflection loop fires
python main.py 3   # missing data → returns uncertain result (no fabrication)
python eval.py     # regression suite
```

## Stack

Python · ddgs · urllib (stdlib) · no external frameworks required

## Extending

Adding a new data source = adding one Tool class with `execute()` and `fallback`. No changes to the planner or reasoner needed.
