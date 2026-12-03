"""feed.json を作り直すメインの処理。

使い方:  IG_ACCESS_TOKEN=... python -m feed_builder.build
失敗した時は feed.json を書き換えずに、エラーで終わる（前回の表示が残る）。
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import classify as cl
from . import instagram as ig

ROOT = Path(__file__).resolve().parent.parent
FEED_PATH = ROOT / "feed.json"
RULES_PATH = ROOT / "rules.json"
JST = timezone(timedelta(hours=9))
PERMALINK = re.compile(r"^https://www\.instagram\.com/(p|reel)/[A-Za-z0-9_-]+/$")


def load_json(path: Path) -> dict[str, Any]:
    """JSON ファイルを読む。"""
    return json.loads(path.read_text(encoding="utf-8"))


def build_feed(posts: list[dict[str, Any]], rules: dict[str, Any], previous: dict[str, Any], now: datetime) -> dict[str, Any]:
    """投稿の一覧から、新しい feed（辞書）を作る。

    見つかった件数が少なすぎる分類は、前回の内容をそのまま残す。
    """
    picked: dict[str, list[dict[str, str]]] = {name: [] for name in rules["categories"]}
    for post in posts:
        link = post.get("permalink", "")
        if not PERMALINK.match(link):
            continue
        posted_at = cl.parse_time(post["timestamp"])
        caption = post.get("caption", "") or ""
        for name in cl.classify(caption, posted_at, now, rules):
            if len(picked[name]) < rules["max_items"]:
                picked[name].append({
                    "url": link,
                    "title": cl.make_title(caption),
                    "sub": posted_at.astimezone(JST).strftime("%Y.%m.%d"),
                })
    categories: dict[str, list[dict[str, str]]] = {}
    kept: list[str] = []
    for name, items in picked.items():
        if len(items) >= rules["min_items_to_replace"]:
            categories[name] = items
        else:
            categories[name] = previous.get("categories", {}).get(name, [])
            kept.append(name)
    return {
        "updated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "instagram",
        "kept_previous": kept,
        "categories": categories,
    }


def main() -> int:
    """環境変数の鍵で Instagram を読み、feed.json を書き直す。"""
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        print("ERROR: IG_ACCESS_TOKEN が設定されていません。", file=sys.stderr)
        return 2
    rules = load_json(RULES_PATH)
    previous = load_json(FEED_PATH) if FEED_PATH.exists() else {}
    account_id = os.environ.get("IG_USER_ID", "").strip()
    username = os.environ.get("IG_USERNAME", "").strip()
    try:
        posts = ig.fetch_media(token, account_id=account_id, username=username)
    except ig.InstagramError as err:
        print(f"ERROR: Instagram の読み込みに失敗しました: {err}", file=sys.stderr)
        return 1
    feed = build_feed(posts, rules, previous, datetime.now(timezone.utc))
    FEED_PATH.write_text(json.dumps(feed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    counts = {k: len(v) for k, v in feed["categories"].items()}
    print(f"OK: 投稿 {len(posts)} 件を読みました。件数 {counts} / 前回のまま {feed['kept_previous']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
