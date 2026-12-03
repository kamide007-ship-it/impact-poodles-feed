"""feed を組み立てる処理のテスト。"""
import json
from datetime import datetime, timezone
from pathlib import Path

from feed_builder import build

ROOT = Path(__file__).resolve().parent.parent
RULES = json.loads((ROOT / "rules.json").read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)


def _post(code, caption, day):
    """テスト用の投稿を1つ作る。"""
    return {"permalink": f"https://www.instagram.com/reel/{code}/", "caption": caption,
            "timestamp": f"2026-11-{day:02d}T03:00:00+0000"}


def test_build_keeps_previous_when_too_few():
    """件数が少ない分類は、前回の内容を残す。"""
    previous = {"categories": {"puppy": [{"url": "old"}], "show": [{"url": "old"}], "girls": [{"url": "old"}]}}
    posts = [_post(f"S{i}", "ドッグショーでした #トイプードル", 20 - i) for i in range(8)]
    feed = build.build_feed(posts, RULES, previous, NOW)
    assert len(feed["categories"]["show"]) == 6
    assert feed["categories"]["show"][0]["url"].endswith("/S0/")
    assert feed["categories"]["puppy"] == [{"url": "old"}]
    assert sorted(feed["kept_previous"]) == ["girls", "puppy"]


def test_bad_links_are_skipped():
    """Instagram の投稿 URL でないものは捨てる。"""
    posts = [{"permalink": "https://evil.example/x", "caption": "ショー #トイプードル", "timestamp": "2026-11-01T00:00:00+0000"}]
    feed = build.build_feed(posts, RULES, {}, NOW)
    assert feed["categories"]["show"] == []


def test_seed_feed_is_valid():
    """同梱の feed.json が、ウィジェットの読める形になっている。"""
    feed = json.loads((ROOT / "feed.json").read_text(encoding="utf-8"))
    for name in ("puppy", "show", "girls"):
        items = feed["categories"][name]
        assert len(items) == 6
        assert all(build.PERMALINK.match(i["url"]) and i["title"] for i in items)
