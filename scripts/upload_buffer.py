#!/usr/bin/env python3
"""Host mp4 -> Buffer video posts on TikTok, Instagram, Facebook + image/text cards on IG/FB.
Prefers quiz_card.jpg for teasers; uses image_caption.txt when present.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

API = "https://api.buffer.com"

DEFAULT_CHANNELS = {
    "tiktok": "6a9b6f3f065799be468f596b",
    "instagram": "6aa31c1dcd8b9c702c467a38",
    "facebook": "6aa31cd2cd8b9c702c468b52",
}


def gql(key: str, query: str) -> dict:
    r = requests.post(
        API,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={"query": query},
        timeout=120,
    )
    try:
        data = r.json()
    except Exception:
        print(r.text[:500], file=sys.stderr)
        return {}
    if data.get("errors"):
        print("errors", json.dumps(data["errors"])[:700], file=sys.stderr)
    return data


def schedule_due_at(offset_minutes: int = 2) -> str:
    due = datetime.now(timezone.utc) + timedelta(minutes=offset_minutes)
    return due.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def host_github_release(path: Path) -> tuple[str | None, str | None]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not token or not repo:
        return None, None
    tag = f"clip-{int(time.time())}"
    r = requests.post(
        f"https://api.github.com/repos/{repo}/releases",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
        json={"tag_name": tag, "name": f"Mike clip {tag}", "body": "Media for Buffer cross-post", "draft": False, "prerelease": True},
        timeout=60,
    )
    if r.status_code not in (200, 201):
        print("release create", r.status_code, r.text[:300], file=sys.stderr)
        return None, None
    rel = r.json()
    release_id = str(rel.get("id") or "")
    upload_url = (rel.get("upload_url") or "").split("{")[0]
    mime = "video/mp4" if path.suffix.lower() == ".mp4" else "image/jpeg"
    with path.open("rb") as f:
        up = requests.post(
            upload_url + f"?name={path.name}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "Content-Type": mime},
            data=f.read(),
            timeout=300,
        )
    if up.status_code not in (200, 201):
        print("asset", up.status_code, up.text[:300], file=sys.stderr)
        return None, release_id
    url = up.json().get("browser_download_url")
    print("gh release KEEP", url, file=sys.stderr)
    return url, release_id


def host_file(path: Path, mime: str) -> str | None:
    """Return a public HTTPS URL for path. Prefer GitHub release (reliable in Actions)."""
    name = path.name
    # 1) GitHub release asset (works with GITHUB_TOKEN on ubuntu runners)
    try:
        url, _ = host_github_release(path)
        if url and url.startswith("http"):
            print("host_ok github_release", url, file=sys.stderr)
            return url
    except Exception as e:
        print("host_github", e, file=sys.stderr)

    # 2) catbox.moe permanent (not litterbox — litterbox often 412)
    try:
        with path.open("rb") as f:
            r = requests.post(
                "https://catbox.moe/user/api.php",
                data={"reqtype": "fileupload"},
                files={"fileToUpload": (name, f, mime)},
                timeout=300,
            )
        url = r.text.strip()
        if r.status_code == 200 and url.startswith("http"):
            print("host_ok catbox", url, file=sys.stderr)
            return url
        print("catbox", r.status_code, url[:200], file=sys.stderr)
    except Exception as e:
        print("catbox", e, file=sys.stderr)

    # 3) transfer.sh
    try:
        with path.open("rb") as f:
            r = requests.put(f"https://transfer.sh/{name}", data=f, timeout=300)
        url = r.text.strip()
        if r.status_code in (200, 201) and url.startswith("http"):
            print("host_ok transfer", url, file=sys.stderr)
            return url
        print("transfer", r.status_code, url[:200], file=sys.stderr)
    except Exception as e:
        print("transfer", e, file=sys.stderr)

    # 4) 0x0.st last
    try:
        with path.open("rb") as f:
            r = requests.post("https://0x0.st", files={"file": (name, f, mime)}, timeout=300)
        url = r.text.strip()
        if r.status_code == 200 and url.startswith("http"):
            print("host_ok 0x0", url, file=sys.stderr)
            return url
        print("0x0", r.status_code, url[:200], file=sys.stderr)
    except Exception as e:
        print("0x0", e, file=sys.stderr)
    return None


def load_title() -> str:
    for p in ("title_short.txt", "hook.txt"):
        if Path(p).exists():
            t = Path(p).read_text(encoding="utf-8").strip().splitlines()[0].strip()
            if t:
                return t[:80]
    if Path("script_job.json").exists():
        try:
            d = json.loads(Path("script_job.json").read_text(encoding="utf-8"))
            t = (d.get("short_title") or d.get("title") or "").strip()
            if t:
                return t[:80]
        except Exception:
            pass
    if Path("topic.json").exists():
        try:
            d = json.loads(Path("topic.json").read_text(encoding="utf-8"))
            t = (d.get("title") or "").strip()
            if t:
                return t[:80]
        except Exception:
            pass
    return "Daily science lesson"


def load_caption(title: str) -> str:
    if Path("tiktok_caption.txt").exists():
        t = Path("tiktok_caption.txt").read_text(encoding="utf-8").strip()
        if t:
            return t[:2200]
    if Path("image_caption.txt").exists():
        t = Path("image_caption.txt").read_text(encoding="utf-8").strip()
        if t:
            return t[:2200]
    return f"{title}\n\n#learnontiktok #science #exam #studytok"


def create_video_post(key: str, channel_id: str, service: str, text: str, video_url: str, due_at: str) -> dict:
    assets = "assets: [{ video: { url: %s, metadata: { thumbnailOffset: 2500 } } }]" % json.dumps(video_url)
    q = f"""mutation {{
      createPost(input: {{
        text: {json.dumps(text)}
        channelId: {json.dumps(channel_id)}
        schedulingType: automatic
        dueAt: {json.dumps(due_at)}
        {assets}
      }}) {{
        ... on Post {{ id }}
        ... on MutationError {{ message }}
      }}
    }}"""
    data = gql(key, q)
    node = (data.get("data") or {}).get("createPost") or {}
    if node.get("id"):
        return {"ok": True, "id": node["id"], "service": service}
    # retry without metadata
    print(f"{service}: retry video without metadata", file=sys.stderr)
    assets2 = "assets: [{ video: { url: %s } }]" % json.dumps(video_url)
    q2 = f"""mutation {{
      createPost(input: {{
        text: {json.dumps(text)}
        channelId: {json.dumps(channel_id)}
        schedulingType: automatic
        dueAt: {json.dumps(due_at)}
        {assets2}
      }}) {{
        ... on Post {{ id }}
        ... on MutationError {{ message }}
      }}
    }}"""
    data2 = gql(key, q2)
    node2 = (data2.get("data") or {}).get("createPost") or {}
    if node2.get("id"):
        return {"ok": True, "id": node2["id"], "service": service}
    print(f"{service}: retry addToQueue video", file=sys.stderr)
    q3 = f"""mutation {{
      addToQueue(input: {{
        text: {json.dumps(text)}
        channelId: {json.dumps(channel_id)}
        {assets2}
      }}) {{
        ... on Post {{ id }}
        ... on MutationError {{ message }}
      }}
    }}"""
    data3 = gql(key, q3)
    node3 = (data3.get("data") or {}).get("addToQueue") or {}
    if node3.get("id"):
        return {"ok": True, "id": node3["id"], "service": service, "queued": True}
    return {"ok": False, "service": service, "error": node or node2 or node3 or data}


def create_image_post(key: str, channel_id: str, service: str, text: str, image_url: str, due_at: str) -> dict:
    assets = "assets: [{ image: { url: %s } }]" % json.dumps(image_url)
    q = f"""mutation {{
      createPost(input: {{
        text: {json.dumps(text)}
        channelId: {json.dumps(channel_id)}
        schedulingType: automatic
        dueAt: {json.dumps(due_at)}
        {assets}
      }}) {{
        ... on Post {{ id }}
        ... on MutationError {{ message }}
      }}
    }}"""
    data = gql(key, q)
    node = (data.get("data") or {}).get("createPost") or {}
    if node.get("id"):
        return {"ok": True, "id": node["id"], "service": service}
    return {"ok": False, "service": service, "error": node or data}


def main() -> None:
    key = os.environ.get("BUFFER_API_KEY", "").strip()
    if not key:
        print("NO_BUFFER_API_KEY")
        Path("buffer_result.json").write_text(json.dumps({"error": "no_buffer_key"}, indent=2))
        return

    channels = dict(DEFAULT_CHANNELS)
    if os.environ.get("BUFFER_CHANNEL_ID"):
        # single override still supported
        channels["primary"] = os.environ["BUFFER_CHANNEL_ID"].strip()

    title = load_title()
    print("TITLE", title, file=sys.stderr)
    caption = load_caption(title)

    video_url = os.environ.get("VIDEO_PUBLIC_URL", "").strip()
    if not video_url and Path("output.mp4").exists():
        video_url = host_file(Path("output.mp4"), "video/mp4") or ""
    if not video_url:
        print("No public video URL")
        Path("buffer_result.json").write_text(json.dumps({"error": "no_public_video_url"}, indent=2), encoding="utf-8")
        return

    print("VIDEO_URL", video_url)
    due = schedule_due_at(3)
    results = []

    # TikTok + Facebook video; Instagram if channel set
    for service in ("tiktok", "facebook", "instagram"):
        cid = channels.get(service)
        if not cid:
            continue
        try:
            res = create_video_post(key, cid, service, caption, video_url, due)
            results.append(res)
            print("POST", service, res, file=sys.stderr)
        except Exception as e:
            results.append({"ok": False, "service": service, "error": str(e)})
            print("POST_FAIL", service, e, file=sys.stderr)

    out = {"video_url": video_url, "title": title, "results": results}
    Path("buffer_result.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))
    if not any(r.get("ok") for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
