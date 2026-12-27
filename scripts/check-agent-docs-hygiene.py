#!/usr/bin/env python3
"""Recurrence prevention guard: blocks throwaway plans, raw meetings, and duplicated CLAUDE.md."""
from __future__ import annotations
import re, sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = set([])
BAD_RE = re.compile(r"^docs/(?:superpowers|plans|execution-notes|drafts|proposals|reports)/|(?:^|[/._-])(?:meetings?|minutes|mtg|議事録|transcript|conversation-history)(?:[._/-]|$)", re.I)

def check_security_doc(root: Path) -> list[str]:
    doc = root / "SECURITY.md"
    if not doc.is_file():
        return ["SECURITY.md がありません"]
    text = doc.read_text(encoding="utf-8")
    prose = re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "", text, flags=re.M | re.S)
    errors = []
    if len(re.findall(r"^## \S", prose, re.M)) < 3:
        errors.append("SECURITY.md にレベル2の見出しが3つ以上必要です")
    if re.search(r"/Users\b", text):
        errors.append("SECURITY.md に個人のホームディレクトリが含まれています")
    prose = re.sub(r"(`+)[^`\n]+\1", "", prose)
    links = r"(?:\]\(|^ {0,3}\[[^\]\n]+\]:)[ \t]*(?:<([^>\n]+)>|([^)\s]+))"
    for angle, plain in re.findall(links, prose, re.M):
        url = urlsplit(angle or plain)
        if url.scheme or url.netloc or not url.path:
            continue
        path = Path(unquote(url.path))
        target = root / path
        if path.is_absolute() or not target.resolve().is_relative_to(root) or not target.exists():
            errors.append(f"SECURITY.md のローカルリンクが無効です: {url.path}")
    return errors


def main() -> int:
    errs = check_security_doc(ROOT)
    agents, claude = ROOT / "AGENTS.md", ROOT / "CLAUDE.md"
    if agents.is_file() and claude.is_file() and claude.stat().st_size > 450:
        errs.append(f"CLAUDE.md exceeds 450B pointer budget ({claude.stat().st_size}B)")
    docs = ROOT / "docs"
    if docs.is_dir():
        for md in sorted(docs.rglob("*.md")):
            rel = md.relative_to(ROOT).as_posix()
            if rel in ALLOWED:
                continue
            if BAD_RE.search(rel):
                errs.append(f"disallowed throwaway/meeting markdown: {rel}")
    if agents.exists() and agents.stat().st_size > 2400:
        errs.append(f"AGENTS.md exceeds 2400B ({agents.stat().st_size}B)")
    if errs:
        for e in errs:
            print(f"FAIL: {e}", file=sys.stderr)
        return 1
    print(f"{ROOT.name}: agent docs hygiene OK")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
