#!/usr/bin/env python3
"""Live school topics for 3D Mike — no seed, no static template bank.

Sources (in order):
  1. Wikipedia random / category science + education pages
  2. DuckDuckGo Instant Answer for extract
  3. Wikipedia REST summary

Writes topic.json + script.txt. Marks seen in data/seen_topics.json.
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

try:
    import requests
except ImportError:
    print("need requests", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parents[1]
SEEN = ROOT / "data" / "seen_topics.json"
UA = {"User-Agent": "MikeTutorBot/3.0 (edu shorts; contact: github.com/officialbonesceo)"}

WIKI_CATS = [
    "Category:Basic_concepts_in_physics",
    "Category:Basic_concepts_in_chemistry",
    "Category:Biology",
    "Category:Earth_sciences",
    "Category:Mathematics_education",
    "Category:Computer_science",
    "Category:Scientific_method",
]

BLOCK = re.compile(
    r"(porn|sex|kill|terror|scam how to|crypto pump|gambling)",
    re.I,
)


def load_seen() -> set[str]:
    if not SEEN.exists():
        return set()
    try:
        data = json.loads(SEEN.read_text())
        if isinstance(data, list):
            return {str(x).strip().lower() for x in data if str(x).strip()}
        if isinstance(data, dict):
            return {str(x).strip().lower() for x in (data.get("titles") or [])}
    except Exception:
        pass
    return set()


def save_seen(title: str, seen: set[str]) -> None:
    k = title.strip().lower()
    seen.add(k)
    SEEN.parent.mkdir(parents=True, exist_ok=True)
    # keep last 800
    titles = sorted(seen)[-800:]
    SEEN.write_text(json.dumps({"titles": titles}, indent=2))


def wiki_category_titles(cat: str, limit: int = 40) -> list[str]:
    try:
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "categorymembers",
                "cmtitle": cat,
                "cmlimit": limit,
                "cmtype": "page",
                "format": "json",
            },
            headers=UA,
            timeout=25,
        )
        r.raise_for_status()
        pages = r.json().get("query", {}).get("categorymembers", [])
        return [p["title"] for p in pages if p.get("title") and not p["title"].startswith("List of")]
    except Exception as e:
        print("wiki cat fail", cat, e, file=sys.stderr)
        return []


def wiki_summary(title: str) -> dict | None:
    for base in (
        "https://simple.wikipedia.org/api/rest_v1/page/summary/",
        "https://en.wikipedia.org/api/rest_v1/page/summary/",
    ):
        try:
            slug = requests.utils.quote(title.replace(" ", "_"))
            r = requests.get(base + slug, headers=UA, timeout=20)
            if r.status_code != 200:
                continue
            data = r.json()
            extract = (data.get("extract") or "").strip()
            got = (data.get("title") or title).strip()
            if len(extract) < 60 or BLOCK.search(got + extract):
                continue
            return {
                "title": got,
                "extract": extract[:700],
                "url": (data.get("content_urls") or {}).get("desktop", {}).get("page") or "",
                "extract_source": "wikipedia",
                "bg": "classroom",
                "topic_source": "live_wikipedia",
            }
        except Exception as e:
            print("wiki summary", title, e, file=sys.stderr)
    return None


def ddg_summary(title: str) -> dict | None:
    try:
        r = requests.get(
            "https://api.duckduckgo.com/",
            params={
                "q": f"{title} explained for students",
                "format": "json",
                "no_html": 1,
                "skip_disambig": 1,
            },
            headers=UA,
            timeout=20,
        )
        r.raise_for_status()
        data = r.json()
        abstract = (data.get("Abstract") or data.get("AbstractText") or "").strip()
        if len(abstract) < 50:
            return None
        if BLOCK.search(title + abstract):
            return None
        return {
            "title": title,
            "extract": abstract[:700],
            "url": data.get("AbstractURL") or "",
            "extract_source": "duckduckgo",
            "bg": "classroom",
            "topic_source": "live_duckduckgo",
        }
    except Exception as e:
        print("ddg fail", title, e, file=sys.stderr)
        return None


def build_script(topic: dict) -> str:
    title = topic["title"]
    extract = topic["extract"]
    first = extract.split(".")[0].strip()
    return (
        f"Ever notice this? {first}. "
        f"{extract} "
        f"For your exam, remember the key idea. "
        f"Say it out loud once. You have got this. Keep revising with me."
    ).strip()


def pick_live_topic() -> dict:
    seen = load_seen()
    random.shuffle(WIKI_CATS)
    candidates: list[str] = []
    for cat in WIKI_CATS[:4]:
        candidates.extend(wiki_category_titles(cat, limit=30))
    random.shuffle(candidates)
    # try up to 12 candidates
    for title in candidates[:12]:
        if title.strip().lower() in seen:
            continue
        if BLOCK.search(title):
            continue
        topic = wiki_summary(title) or ddg_summary(title)
        if not topic:
            continue
        if topic["title"].strip().lower() in seen:
            continue
        save_seen(topic["title"], seen)
        return topic
    # last resort: Wikipedia random (still live, not seed file)
    try:
        r = requests.get(
            "https://en.wikipedia.org/api/rest_v1/page/random/summary",
            headers=UA,
            timeout=20,
        )
        r.raise_for_status()
        data = r.json()
        extract = (data.get("extract") or "").strip()
        title = (data.get("title") or "Science").strip()
        if len(extract) >= 60 and not BLOCK.search(title + extract):
            topic = {
                "title": title,
                "extract": extract[:700],
                "url": (data.get("content_urls") or {}).get("desktop", {}).get("page") or "",
                "extract_source": "wikipedia_random",
                "bg": "classroom",
                "topic_source": "live_wikipedia_random",
            }
            save_seen(title, seen)
            return topic
    except Exception as e:
        print("random wiki fail", e, file=sys.stderr)
    raise SystemExit("LIVE_TOPIC_FAIL: no Wikipedia/DDG topic available")


def main() -> None:
    topic = pick_live_topic()
    script = build_script(topic)
    Path("topic.json").write_text(json.dumps(topic, indent=2))
    Path("script.txt").write_text(script + "\n")
    print("LIVE_TOPIC", topic["title"], topic.get("topic_source"), topic.get("extract_source"))
    print("EXTRACT_LEN", len(topic["extract"]))
    print("SCRIPT_WORDS", len(script.split()))


if __name__ == "__main__":
    main()
