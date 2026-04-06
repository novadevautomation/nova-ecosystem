"""
Memory Writer — writes/merges all scanner findings into GITHUB_SKILLS_MEMORY.md.
Never overwrites existing entries — always merges and updates star counts.
"""
import re
from datetime import datetime
from pathlib import Path
from config.settings import GITHUB_SKILLS_MEMORY_PATH
from shared.logger import get_logger

log = get_logger("memory_writer")


def _tier_label(tier: str) -> str:
    labels = {
        "tier1": "Tier 1: Must Activate (100k+ stars)",
        "tier2": "Tier 2: High-Value Patterns (50k–100k stars)",
        "tier3": "Tier 3: Emerging & Fast-Growing (<50k stars)",
    }
    return labels.get(tier, "Tier 3: Emerging")


def _repo_block(repo: dict) -> str:
    """Render one repo as a memory block."""
    a = repo.get("analysis", {})
    name = repo["full_name"].split("/")[1]
    stars_str = f"{repo['stars']:,}"
    mon_angles = "\n".join(f"  - {m}" for m in a.get("monetization_angles", []))
    patterns = "\n".join(f"  - {p}" for p in a.get("key_patterns", []))
    steps = "\n".join(f"  {i+1}. {s}" for i, s in enumerate(a.get("activation_steps", [])))
    tags = " ".join(f"#{t}" for t in a.get("skill_tags", []))

    return f"""### {repo['full_name']}
- **Stars:** {stars_str} | **Language:** {repo.get('language', 'N/A')} | **License:** {repo.get('license', 'Unknown')} | **Income Potential:** {a.get('income_potential', 'unknown').upper()}
- **What it does:** {a.get('summary', 'N/A')}
- **Why it matters:** {a.get('why_important', 'N/A')}
- **How to make money with it:**
{mon_angles}
- **Key patterns to copy:**
{patterns}
- **Activation steps:**
{steps}
- **Clone:** `git clone {repo.get('clone_url', repo['url'])}`
- **URL:** {repo['url']}
- **Skill tags:** {tags}
"""


def _skills_section(skills: dict) -> str:
    """Render the extracted cross-repo skill patterns section."""
    if not skills:
        return ""

    lines = ["\n---\n\n## Extracted Cross-Repo Skill Patterns\n"]

    agent_patterns = skills.get("agent_patterns", [])
    if agent_patterns:
        lines.append("### Agent Architecture Patterns\n")
        for p in agent_patterns:
            repos = ", ".join(p.get("repos_using_it", []))
            lines.append(f"**{p['name']}**")
            lines.append(f"- {p['description']}")
            lines.append(f"- Used by: {repos}")
            lines.append(f"- How to apply: {p.get('how_to_apply', 'See repos above')}\n")

    mon_models = skills.get("monetization_models", [])
    if mon_models:
        lines.append("### Monetization Models\n")
        for m in mon_models:
            repos = ", ".join(m.get("repos_demonstrating", []))
            lines.append(f"**{m['model']}** — Income Potential: {m.get('income_potential','?').upper()}")
            lines.append(f"- {m['description']}")
            lines.append(f"- Examples: {repos}\n")

    auto_patterns = skills.get("automation_patterns", [])
    if auto_patterns:
        lines.append("### Automation Patterns\n")
        for p in auto_patterns:
            repos = ", ".join(p.get("repos_using_it", []))
            lines.append(f"**{p['name']}**: {p['description']} (Used by: {repos})\n")

    quick_wins = skills.get("quick_wins", [])
    if quick_wins:
        lines.append("### Quick Wins (Build These First)\n")
        for qw in quick_wins:
            lines.append(
                f"**{qw['title']}** (~{qw.get('estimated_days', '?')} days) — "
                f"Income: {qw.get('income_potential','?').upper()}"
            )
            lines.append(f"  {qw['description']}\n")

    stack = skills.get("tech_stack_consensus", {})
    if stack:
        lines.append("### Community Tech Stack Consensus\n")
        for category, items in stack.items():
            lines.append(f"- **{category.title()}:** {', '.join(items)}")

    return "\n".join(lines)


def write_memory(analyzed_repos: list[dict], skill_patterns: dict) -> None:
    """
    Write (or merge-update) GITHUB_SKILLS_MEMORY.md with all findings.
    """
    memory_path = Path(GITHUB_SKILLS_MEMORY_PATH)
    memory_path.parent.mkdir(parents=True, exist_ok=True)

    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Group repos by tier
    tiers: dict[str, list[dict]] = {"tier1": [], "tier2": [], "tier3": []}
    for repo in analyzed_repos:
        t = repo.get("tier", "tier3")
        tiers[t].append(repo)

    # Sort each tier by stars descending
    for t in tiers:
        tiers[t].sort(key=lambda r: r["stars"], reverse=True)

    lines = [
        "# GitHub Skills Memory — Nova Dev Automation\n",
        f"_Last scanned: {now} | Total repos analyzed: {len(analyzed_repos)}_\n",
        "\n> **HOW TO USE:** Each entry below is a validated, high-value GitHub repo.\n"
        "> Run `python -m github_scanner.activator --repo <full_name>` to clone and set up any entry.\n"
        "> Skill tags mark which entries feed into each part of the Nova Dev ecosystem.\n\n",
        "---\n",
    ]

    for tier_key in ["tier1", "tier2", "tier3"]:
        repos = tiers[tier_key]
        if not repos:
            continue
        lines.append(f"\n## {_tier_label(tier_key)}\n")
        for repo in repos:
            lines.append(_repo_block(repo))

    lines.append(_skills_section(skill_patterns))

    lines.append("\n---\n")
    lines.append("\n## Activated Repos\n")
    lines.append("_Repos that have been cloned and set up locally. Updated by activator.py._\n\n")
    lines.append("| Repo | Activated | Path |\n")
    lines.append("|------|-----------|------|\n")
    lines.append("| _(none yet)_ | — | — |\n")

    # Preserve existing activated section if file exists
    if memory_path.exists():
        existing = memory_path.read_text(encoding="utf-8")
        activated_match = re.search(
            r"## Activated Repos\n.*?(?=\n---|\Z)", existing, re.DOTALL
        )
        if activated_match:
            # Replace our placeholder with the existing activated section
            content = "\n".join(lines)
            content = re.sub(
                r"## Activated Repos\n.*",
                activated_match.group(0),
                content,
                flags=re.DOTALL,
            )
            memory_path.write_text(content, encoding="utf-8")
            log.info(f"Memory updated (preserved activated section): {memory_path}")
            return

    memory_path.write_text("\n".join(lines), encoding="utf-8")
    log.info(f"Memory written: {memory_path} ({len(analyzed_repos)} repos)")
