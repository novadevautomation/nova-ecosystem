"""
Skill Extractor — aggregates Claude analyses across all repos,
clusters by skill type, deduplicates, and scores by adoption frequency.
"""
import json
from collections import Counter
from shared.claude_client import chat
from shared.logger import get_logger

log = get_logger("skill_extractor")

EXTRACT_SYSTEM = """You are an expert at distilling reusable skills and patterns from multiple
AI/automation projects. Output ONLY valid JSON."""

EXTRACT_PROMPT = """
Here are analysis summaries from the top {n} GitHub repos in AI automation and monetization:

{summaries}

Extract the MOST REUSABLE patterns and skills that appear across multiple repos.
Return this exact JSON:
{{
  "agent_patterns": [
    {{"name": "Pattern name", "description": "What it is", "repos_using_it": ["repo1", "repo2"], "how_to_apply": "Concrete implementation note"}}
  ],
  "monetization_models": [
    {{"model": "Model name", "description": "How it works", "income_potential": "low|medium|high|very_high", "repos_demonstrating": ["repo1"]}}
  ],
  "automation_patterns": [
    {{"name": "Pattern name", "description": "What it automates", "repos_using_it": ["repo1"]}}
  ],
  "tech_stack_consensus": {{
    "languages": ["python", "typescript"],
    "frameworks": ["langchain", "anthropic-sdk"],
    "databases": ["sqlite", "postgres"],
    "deployment": ["docker", "fastapi"]
  }},
  "quick_wins": [
    {{"title": "Quick win title", "description": "What to build", "estimated_days": 3, "income_potential": "high"}}
  ]
}}
"""


def extract_skills(analyzed_repos: list[dict]) -> dict:
    """
    Takes a list of analyzed repo dicts (with 'analysis' key) and extracts
    cross-cutting skill patterns using Claude.
    Returns a dict with agent_patterns, monetization_models, etc.
    """
    if not analyzed_repos:
        return {}

    # Build compact summaries for the prompt
    summaries = []
    for r in analyzed_repos:
        a = r.get("analysis", {})
        if not a:
            continue
        summaries.append(
            f"**{r['full_name']}** ({r['stars']:,}★)\n"
            f"  Summary: {a.get('summary', '')}\n"
            f"  Income potential: {a.get('income_potential', 'unknown')}\n"
            f"  Key patterns: {', '.join(a.get('key_patterns', []))}\n"
            f"  Monetization: {', '.join(a.get('monetization_angles', []))}\n"
            f"  Tags: {', '.join(a.get('skill_tags', []))}"
        )

    if not summaries:
        return {}

    prompt = EXTRACT_PROMPT.format(n=len(summaries), summaries="\n\n".join(summaries))

    try:
        raw = chat(prompt, system=EXTRACT_SYSTEM, max_tokens=2048, temperature=0.3)
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        skills = json.loads(raw)
        log.info(
            f"Extracted {len(skills.get('agent_patterns', []))} agent patterns, "
            f"{len(skills.get('monetization_models', []))} monetization models, "
            f"{len(skills.get('quick_wins', []))} quick wins"
        )
        return skills
    except Exception as e:
        log.error(f"Skill extraction failed: {e}")
        return {}


def top_tags(analyzed_repos: list[dict], top_n: int = 20) -> list[tuple[str, int]]:
    """Count skill tag frequency across all analyzed repos."""
    counter: Counter = Counter()
    for r in analyzed_repos:
        a = r.get("analysis", {})
        for tag in a.get("skill_tags", []):
            counter[tag] += 1
        for topic in r.get("topics", []):
            counter[topic] += 1
    return counter.most_common(top_n)
