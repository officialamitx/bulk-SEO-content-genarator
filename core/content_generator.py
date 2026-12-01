"""
content_generator.py — web version
Template-based content generation. Never rewrites or paraphrases user text.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class GeneratedSection:
    heading: str
    paragraph: str


@dataclass
class GenerationResult:
    sections: list[GeneratedSection] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    title: str = ""
    paragraph: str = ""

    @property
    def total_keywords(self) -> int:
        return len(self.keywords)

    @property
    def total_sections(self) -> int:
        return len(self.sections)


def parse_keywords(raw_text: str) -> list[str]:
    if not raw_text:
        return []
    return [kw for line in raw_text.splitlines() if (kw := line.strip())]


def generate_content(title: str, paragraph: str, keywords_text: str) -> GenerationResult:
    """Heading = Title 1 + ONE SPACE + Keyword. Paragraph stored verbatim."""
    title = title or ""
    paragraph = paragraph or ""
    keywords = parse_keywords(keywords_text)
    sections = [GeneratedSection(heading=f"{title} {kw}", paragraph=paragraph) for kw in keywords]
    return GenerationResult(sections=sections, keywords=keywords, title=title, paragraph=paragraph)
