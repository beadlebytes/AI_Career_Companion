#!/usr/bin/env python3
"""bin/web_fetch.py — Fetch a URL and return clean text content.

Reads JSON from stdin: { "url": "https://...", "max_chars": 8000 }

Returns JSON:
  { "success": true, "message": "...", "data": { "url": "...", "text": "...", "title": "..." }, "warnings": [] }

Gracefully stubs in offline/no-network environments: returns a warning and
empty text rather than crashing so the research agent can degrade cleanly.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path


def _strip_html(html: str) -> str:
    """Very light HTML → text: strip tags, collapse whitespace."""
    text = re.sub(r"<style[^>]*>.*?</style>", " ", html, flags=re.DOTALL | re.I)
    text = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.DOTALL | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _extract_title(html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.DOTALL | re.I)
    return re.sub(r"\s+", " ", m.group(1).strip()) if m else ""


def main() -> None:
    raw = sys.stdin.read().strip()
    try:
        req = json.loads(raw) if raw else {}
    except json.JSONDecodeError as e:
        _out(False, f"stdin parse error: {e}", {})
        return

    url = (req.get("url") or "").strip()
    max_chars = int(req.get("max_chars") or 8000)

    if not url:
        _out(False, "url is required", {})
        return
    if not url.startswith(("http://", "https://")):
        _out(False, f"unsupported scheme: {url}", {})
        return

    try:
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (compatible; AI-Career-Companion/3.0; "
                    "+https://github.com/user/ai-career-companion)"
                ),
            },
        )
        with urllib.request.urlopen(request, timeout=10) as resp:
            content_type = resp.headers.get("Content-Type", "")
            raw_bytes = resp.read(max_chars * 4)  # over-read, trim after strip
    except urllib.error.HTTPError as e:
        _out(False, f"HTTP {e.code}: {e.reason}", {"url": url}, warnings=[str(e)])
        return
    except urllib.error.URLError as e:
        # Network offline or DNS failure — degrade gracefully
        _out(True, "network unavailable — returning empty stub",
             {"url": url, "text": "", "title": ""},
             warnings=[f"web_fetch offline stub: {e.reason}"])
        return
    except OSError as e:
        _out(True, "fetch failed — returning empty stub",
             {"url": url, "text": "", "title": ""},
             warnings=[f"web_fetch error: {e}"])
        return

    try:
        html = raw_bytes.decode("utf-8", errors="replace")
    except Exception:
        html = raw_bytes.decode("latin-1", errors="replace")

    title = _extract_title(html)
    if "html" in content_type.lower() or html.lstrip().startswith("<"):
        text = _strip_html(html)
    else:
        text = html  # plain text response

    text = text[:max_chars]
    _out(True, f"fetched {len(text)} chars from {url}",
         {"url": url, "text": text, "title": title})


def _out(success: bool, message: str, data: dict, warnings: list | None = None) -> None:
    print(json.dumps({
        "success": success,
        "message": message,
        "data": data,
        "warnings": warnings or [],
    }))


if __name__ == "__main__":
    main()
