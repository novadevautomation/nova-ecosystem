"""
Claude Writer — generates chapter content using the Claude API.
Results are cached to disk so the PDF can be rebuilt without re-calling the API.
"""
import json
import hashlib
from pathlib import Path
from part1_pdf_guide.content.chapters import PERSONA, CHAPTERS
from shared.claude_client import chat
from shared.logger import get_logger

log = get_logger("claude_writer")

_CACHE_DIR = Path(__file__).parent / "output" / "_cache"
_CACHE_DIR.mkdir(parents=True, exist_ok=True)

WRITER_SYSTEM = f"""
{PERSONA}

Format rules:
- Write in flowing paragraphs (no bullet points unless explicitly requested in the prompt)
- When the prompt asks for lists, use numbered or bulleted lists with bold lead-in terms
- Do NOT include the section heading in your response — it will be added by the formatter
- Keep sentences under 25 words
- Use "you" to address the reader directly
- Include at least one specific dollar figure or metric per section
"""


def _cache_key(prompt: str) -> str:
    return hashlib.md5(prompt.encode()).hexdigest()


def _load_cache(key: str) -> str | None:
    path = _CACHE_DIR / f"{key}.txt"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return None


def _save_cache(key: str, content: str) -> None:
    path = _CACHE_DIR / f"{key}.txt"
    path.write_text(content, encoding="utf-8")


def generate_section(prompt: str, use_cache: bool = True) -> str:
    """
    Generate content for one section. Returns the text string.
    Uses disk cache to avoid redundant API calls.
    """
    key = _cache_key(prompt)
    if use_cache:
        cached = _load_cache(key)
        if cached:
            log.debug("Cache hit for section")
            return cached

    log.info(f"Generating section ({len(prompt)} char prompt)...")
    try:
        content = chat(
            prompt=prompt,
            system=WRITER_SYSTEM,
            max_tokens=800,
            temperature=0.72,
        )
        _save_cache(key, content)
        return content
    except Exception as e:
        log.error(f"Content generation failed: {e}")
        return f"[Content generation failed: {e}]"


def generate_all_chapters(use_cache: bool = True) -> list[dict]:
    """
    Iterate through all chapters and generate content for each section.
    Returns a list of chapter dicts with 'generated_content' added to each section.
    """
    results = []
    total_sections = sum(len(c["sections"]) for c in CHAPTERS)
    done = 0

    for chapter in CHAPTERS:
        chapter_data = dict(chapter)
        chapter_data["sections"] = []
        for section in chapter["sections"]:
            done += 1
            log.info(
                f"Chapter {chapter['number']}/{len(CHAPTERS)} | "
                f"Section: {section['heading']} ({done}/{total_sections})"
            )
            content = generate_section(section["prompt"], use_cache=use_cache)
            chapter_data["sections"].append({
                "heading": section["heading"],
                "content": content,
            })
        results.append(chapter_data)
        log.info(f"Chapter {chapter['number']} complete: {chapter['title']}")

    return results


def generate_chapter(chapter_num: int, use_cache: bool = True) -> dict:
    """Generate a single chapter by number (1-indexed)."""
    chapter = CHAPTERS[chapter_num - 1]
    sections = []
    for section in chapter["sections"]:
        content = generate_section(section["prompt"], use_cache=use_cache)
        sections.append({"heading": section["heading"], "content": content})
    return {**chapter, "sections": sections}
