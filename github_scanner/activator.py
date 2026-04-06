"""
Activator — clones a GitHub repo locally, installs dependencies,
surfaces key config files, and logs the activation in GITHUB_SKILLS_MEMORY.md.

Usage:
    python -m github_scanner.activator --repo TauricResearch/TradingAgents
    python -m github_scanner.activator --list
"""
import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path
import re

from config.settings import ACTIVATED_REPOS_DIR, GITHUB_SKILLS_MEMORY_PATH
from shared.logger import get_logger

log = get_logger("activator")

CONFIG_FILES_TO_SURFACE = [
    "SOUL.md", "AGENTS.md", "HEARTBEAT.md", "WORKING.md",
    "config.yaml", "config.yml", ".env.example", "docker-compose.yml",
    "README.md",
]


def clone_repo(full_name: str, target_dir: Path) -> bool:
    """Clone the repo. Returns True on success."""
    url = f"https://github.com/{full_name}.git"
    if target_dir.exists():
        log.info(f"Repo already cloned at {target_dir} — pulling latest")
        result = subprocess.run(
            ["git", "pull"], cwd=target_dir, capture_output=True, text=True
        )
        return result.returncode == 0

    log.info(f"Cloning {url} → {target_dir}")
    result = subprocess.run(
        ["git", "clone", "--depth", "1", url, str(target_dir)],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        log.error(f"Clone failed: {result.stderr}")
        return False
    log.info("Clone successful")
    return True


def install_deps(target_dir: Path) -> str:
    """Install Python or Node dependencies. Returns status string."""
    req_file = target_dir / "requirements.txt"
    pkg_file = target_dir / "package.json"
    pyproject = target_dir / "pyproject.toml"

    if req_file.exists():
        log.info("Installing Python dependencies (requirements.txt)...")
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(req_file), "-q"],
            capture_output=True, text=True, cwd=target_dir
        )
        if result.returncode == 0:
            return "pip install OK"
        else:
            log.warning(f"pip install had issues: {result.stderr[:200]}")
            return f"pip install partial: {result.stderr[:100]}"

    elif pyproject.exists():
        log.info("Installing via pyproject.toml (pip install -e .)...")
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-e", ".", "-q"],
            capture_output=True, text=True, cwd=target_dir
        )
        return "pip install -e . OK" if result.returncode == 0 else "pip install -e . failed"

    elif pkg_file.exists():
        log.info("Installing Node.js dependencies (npm install)...")
        result = subprocess.run(
            ["npm", "install", "--silent"], capture_output=True, text=True, cwd=target_dir
        )
        return "npm install OK" if result.returncode == 0 else "npm install failed"

    return "No dependency file found — manual setup required"


def surface_config_files(target_dir: Path) -> list[str]:
    """Find and display key config files."""
    found = []
    for filename in CONFIG_FILES_TO_SURFACE:
        filepath = target_dir / filename
        if filepath.exists():
            found.append(str(filepath))
            if filename in ("SOUL.md", "AGENTS.md", "HEARTBEAT.md", ".env.example", "config.yaml"):
                log.info(f"  Key config found: {filepath}")
                content = filepath.read_text(encoding="utf-8", errors="ignore")[:500]
                print(f"\n{'='*60}\n{filename}:\n{'='*60}\n{content}\n{'...' if len(content) >= 500 else ''}")
    return found


def log_activation_to_memory(full_name: str, target_dir: Path, dep_status: str, config_files: list[str]):
    """Update the Activated Repos table in GITHUB_SKILLS_MEMORY.md."""
    memory_path = Path(GITHUB_SKILLS_MEMORY_PATH)
    if not memory_path.exists():
        log.warning("GITHUB_SKILLS_MEMORY.md not found — run scanner first")
        return

    content = memory_path.read_text(encoding="utf-8")
    now = datetime.now().strftime("%Y-%m-%d")
    new_row = f"| {full_name} | {now} | `{target_dir}` |\n"

    # Check if already in table
    if full_name in content:
        log.info(f"{full_name} already in activated table — updating date")
        content = re.sub(
            rf"\| {re.escape(full_name)} \|.*\n",
            new_row,
            content
        )
    else:
        # Insert before the "none yet" placeholder or after the table header
        placeholder = "| _(none yet)_ | — | — |\n"
        if placeholder in content:
            content = content.replace(placeholder, new_row)
        else:
            # Add after last table row
            content = re.sub(
                r"(\| Path \|\n\|[-|]+\|\n)",
                r"\1" + new_row,
                content
            )

    memory_path.write_text(content, encoding="utf-8")
    log.info(f"Activation logged to GITHUB_SKILLS_MEMORY.md")


def activate(full_name: str) -> None:
    """Full activation pipeline for a single repo."""
    repo_dir = Path(ACTIVATED_REPOS_DIR) / full_name.replace("/", "__")
    repo_dir.mkdir(parents=True, exist_ok=True)

    log.info(f"=== Activating: {full_name} ===")

    # 1. Clone
    if not clone_repo(full_name, repo_dir):
        log.error(f"Failed to clone {full_name}")
        return

    # 2. Install deps
    dep_status = install_deps(repo_dir)
    log.info(f"Dependencies: {dep_status}")

    # 3. Surface config files
    config_files = surface_config_files(repo_dir)
    log.info(f"Config files found: {config_files}")

    # 4. Log to memory
    log_activation_to_memory(full_name, repo_dir, dep_status, config_files)

    print(f"\n✓ Activation complete: {full_name}")
    print(f"  Location: {repo_dir}")
    print(f"  Dependencies: {dep_status}")
    print(f"  Config files: {', '.join(Path(f).name for f in config_files) or 'none'}")


def list_activated() -> None:
    """List all currently activated repos."""
    base = Path(ACTIVATED_REPOS_DIR)
    if not base.exists() or not any(base.iterdir()):
        print("No repos activated yet. Run: python -m github_scanner.activator --repo <owner/name>")
        return

    print(f"Activated repos in {base}:\n")
    for d in sorted(base.iterdir()):
        if d.is_dir():
            name = d.name.replace("__", "/")
            print(f"  {name}")
            print(f"    Path: {d}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Activate a GitHub repo from the skill library")
    parser.add_argument("--repo", type=str, help="Full repo name (e.g. TauricResearch/TradingAgents)")
    parser.add_argument("--list", action="store_true", help="List all activated repos")
    args = parser.parse_args()

    if args.list:
        list_activated()
    elif args.repo:
        activate(args.repo)
    else:
        parser.print_help()
