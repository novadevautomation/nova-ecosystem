"""
Repo Analyzer — fetches README from GitHub and asks Claude to extract structured insights.
Returns a dict with monetization angles, key patterns, and activation steps.
"""
import json
import base64
from github import Github, GithubException
from shared.claude_client import chat
from shared.logger import get_logger

log = get_logger("repo_analyzer")

ANALYSIS_SYSTEM = """You are an expert AI business analyst. Given a GitHub repository README,
extract structured business and technical intelligence. Be specific and concrete.
Output ONLY valid JSON — no markdown fences, no extra text."""

ANALYSIS_PROMPT_TEMPLATE = """
Repository: {full_name}
Stars: {stars:,}
Description: {description}
Language: {language}
Topics: {topics}

README (first 3000 chars):
---
{readme}
---

Extract and return this exact JSON structure:
{{
  "summary": "2-sentence description of what this project does",
  "monetization_angles": ["how to make money #1", "how to make money #2", "how to make money #3"],
  "key_patterns": ["reusable code/architecture pattern #1", "pattern #2", "pattern #3"],
  "activation_steps": ["step 1 to run locally", "step 2", "step 3"],
  "skill_tags": ["tag1", "tag2", "tag3"],
  "difficulty": "beginner|intermediate|advanced",
  "income_potential": "low|medium|high|very_high",
  "why_important": "one sentence on why this matters for AI monetization"
}}
"""


def get_readme(g: Github, full_name: str) -> str:
    """Fetch README content from GitHub. Returns empty string on failure."""
    try:
        repo = g.get_repo(full_name)
        readme = repo.get_readme()
        content = base64.b64decode(readme.content).decode("utf-8", errors="ignore")
        return content[:4000]  # cap at 4000 chars to stay within token budget
    except GithubException:
        return ""
    except Exception as e:
        log.warning(f"README fetch error for {full_name}: {e}")
        return ""


def analyze_repo(g: Github, repo: dict) -> dict | None:
    """
    Analyze a single repo. Returns a dict with extracted insights, or None on failure.
    """
    readme = get_readme(g, repo["full_name"])
    if not readme:
        log.warning(f"No README for {repo['full_name']} — skipping analysis")
        # Return minimal analysis based on description
        return {
            "summary": repo["description"] or f"No description available for {repo['name']}",
            "monetization_angles": ["Integrate into automation workflows", "Build a SaaS on top"],
            "key_patterns": ["See repository for implementation details"],
            "activation_steps": [f"git clone {repo['clone_url']}", "Follow repository README"],
            "skill_tags": repo.get("topics", [])[:5],
            "difficulty": "intermediate",
            "income_potential": "medium",
            "why_important": "Popular repository with significant community adoption.",
        }

    prompt = ANALYSIS_PROMPT_TEMPLATE.format(
        full_name=repo["full_name"],
        stars=repo["stars"],
        description=repo["description"],
        language=repo["language"],
        topics=", ".join(repo.get("topics", [])),
        readme=readme,
    )

    try:
        raw = chat(prompt, system=ANALYSIS_SYSTEM, max_tokens=1024, temperature=0.3)
        # Strip any accidental markdown fences
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        analysis = json.loads(raw)
        log.info(f"Analyzed {repo['full_name']}: income_potential={analysis.get('income_potential')}")
        return analysis
    except json.JSONDecodeError as e:
        log.error(f"JSON parse error for {repo['full_name']}: {e}\nRaw: {raw[:200]}")
        return None
    except Exception as e:
        log.error(f"Analysis failed for {repo['full_name']}: {e}")
        return None
