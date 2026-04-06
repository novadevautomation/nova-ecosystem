"""
GitHub Scanner Agent — Main entry point.
Searches GitHub for top repos by topic, ranks them, passes to analyzer.
Run: python -m github_scanner.scanner_agent
"""
import sys
import time
from pathlib import Path
from datetime import datetime, timezone

from github import Github, GithubException
from config.settings import GITHUB_TOKEN, SCANNER_MIN_STARS, SCANNER_TOP_N
from shared.logger import get_logger
from github_scanner.repo_analyzer import analyze_repo
from github_scanner.skill_extractor import extract_skills
from github_scanner.memory_writer import write_memory

sys.path.insert(0, str(Path(__file__).parent.parent))

log = get_logger("scanner_agent")

# Topics to scan — covers automation, agents, monetization, trading, AI evolution
SCAN_QUERIES = [
    "topic:ai-agents stars:>5000",
    "topic:llm-agents stars:>5000",
    "topic:autonomous-agents stars:>3000",
    "topic:automation stars:>10000 language:python",
    "topic:llm stars:>20000",
    "topic:trading-bot stars:>1000 language:python",
    "topic:saas stars:>5000 language:python",
    "topic:monetization stars:>500",
    "topic:workflow-automation stars:>5000",
    "topic:rag stars:>5000",
]

# Manual seed list — already known best repos
SEED_REPOS = [
    "Significant-Gravitas/AutoGPT",
    "n8n-io/n8n",
    "langgenius/dify",
    "unclecode/crawl4ai",
    "TauricResearch/TradingAgents",
    "garylab/MakeMoneyWithAI",
    "kyrolabs/awesome-agents",
    "ashishpatel26/500-AI-Agents-Projects",
    "mendableai/firecrawl",
    "langchain-ai/langchain",
    "microsoft/autogen",
    "joaomdmoura/crewAI",
    "openai/openai-agents-python",
]


def fetch_top_repos(g: Github, query: str, top_n: int) -> list[dict]:
    """Search GitHub and return top_n repos as dicts."""
    try:
        results = g.search_repositories(query=query, sort="stars", order="desc")
        repos = []
        for repo in results[:top_n]:
            try:
                # Score: stars (weighted) + recent activity bonus
                days_since_push = (
                    datetime.now(timezone.utc) - repo.pushed_at.replace(tzinfo=timezone.utc)
                ).days if repo.pushed_at else 9999
                activity_bonus = max(0, 100 - days_since_push)  # 0-100 bonus for recent commits

                repos.append({
                    "full_name": repo.full_name,
                    "name": repo.name,
                    "description": repo.description or "",
                    "stars": repo.stargazers_count,
                    "forks": repo.forks_count,
                    "language": repo.language or "",
                    "topics": repo.get_topics(),
                    "url": repo.html_url,
                    "clone_url": repo.clone_url,
                    "license": repo.license.name if repo.license else "Unknown",
                    "days_since_push": days_since_push,
                    "score": repo.stargazers_count + activity_bonus * 100,
                    "query": query,
                })
            except Exception as e:
                log.warning(f"Skipping repo {repo.full_name}: {e}")
        return repos
    except GithubException as e:
        log.error(f"GitHub API error for query '{query}': {e}")
        return []


def deduplicate(repos: list[dict]) -> list[dict]:
    seen = set()
    out = []
    for r in repos:
        if r["full_name"] not in seen:
            seen.add(r["full_name"])
            out.append(r)
    return out


def fetch_seed_repos(g: Github) -> list[dict]:
    """Fetch metadata for the manually seeded repos."""
    results = []
    for full_name in SEED_REPOS:
        try:
            repo = g.get_repo(full_name)
            days_since_push = (
                datetime.now(timezone.utc) - repo.pushed_at.replace(tzinfo=timezone.utc)
            ).days if repo.pushed_at else 9999
            results.append({
                "full_name": repo.full_name,
                "name": repo.name,
                "description": repo.description or "",
                "stars": repo.stargazers_count,
                "forks": repo.forks_count,
                "language": repo.language or "",
                "topics": repo.get_topics(),
                "url": repo.html_url,
                "clone_url": repo.clone_url,
                "license": repo.license.name if repo.license else "Unknown",
                "days_since_push": days_since_push,
                "score": repo.stargazers_count,
                "query": "seed",
            })
            log.info(f"Seed repo fetched: {full_name} ({repo.stargazers_count:,} stars)")
            time.sleep(0.5)  # gentle rate limiting
        except Exception as e:
            log.warning(f"Could not fetch seed repo {full_name}: {e}")
    return results


def tier(stars: int) -> str:
    if stars >= 100_000:
        return "tier1"
    elif stars >= 50_000:
        return "tier2"
    else:
        return "tier3"


def run_scan(top_n: int = SCANNER_TOP_N) -> list[dict]:
    """
    Full scan pipeline:
    1. Fetch seed repos
    2. Search all topic queries
    3. Deduplicate + sort by score
    4. Analyze each repo's README via Claude
    5. Extract skills
    6. Write to GITHUB_SKILLS_MEMORY.md
    Returns list of analyzed repo dicts.
    """
    log.info("=== GitHub Scanner Agent starting ===")
    g = Github(GITHUB_TOKEN)
    rate = g.get_rate_limit()
    log.info(f"GitHub API rate limit: {rate.search.remaining}/{rate.search.limit} remaining")

    # Step 1: Seed repos
    all_repos = fetch_seed_repos(g)

    # Step 2: Topic searches
    for query in SCAN_QUERIES:
        log.info(f"Searching: {query}")
        found = fetch_top_repos(g, query, top_n=10)
        all_repos.extend(found)
        time.sleep(2)  # respect GitHub search rate limit (10 searches/minute)

    # Step 3: Deduplicate + sort
    all_repos = deduplicate(all_repos)
    all_repos.sort(key=lambda r: r["score"], reverse=True)
    top_repos = [r for r in all_repos if r["stars"] >= SCANNER_MIN_STARS][:top_n * 2]
    log.info(f"Total unique repos to analyze: {len(top_repos)}")

    # Step 4: Analyze each repo via Claude
    analyzed = []
    for i, repo in enumerate(top_repos):
        log.info(f"[{i+1}/{len(top_repos)}] Analyzing: {repo['full_name']} ({repo['stars']:,} ★)")
        analysis = analyze_repo(g, repo)
        if analysis:
            repo["analysis"] = analysis
            repo["tier"] = tier(repo["stars"])
            analyzed.append(repo)
        time.sleep(1)  # avoid hammering GitHub raw content

    # Step 5: Extract cross-repo skill patterns
    log.info("Extracting skill patterns across repos...")
    skill_patterns = extract_skills(analyzed)

    # Step 6: Write memory
    log.info("Writing GITHUB_SKILLS_MEMORY.md...")
    write_memory(analyzed, skill_patterns)

    log.info(f"=== Scan complete: {len(analyzed)} repos analyzed, skills extracted ===")
    return analyzed


if __name__ == "__main__":
    run_scan()
