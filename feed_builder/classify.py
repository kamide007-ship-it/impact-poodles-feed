"""投稿の説明文（キャプション）を、子犬・ショー・女の子に振り分ける。

決まり:
1. 除外タグ（#nosite）があれば、どこにも出さない。
2. 専用タグ（#impactpuppy など）があれば、その分類に必ず入れる。
3. タグが無い時は、言葉（正規表現）で判定する。
   犬の投稿であること、馬や家族の投稿でないことを先に確かめる。
4. 言葉には強さが2つある。
   ・強い言葉（strong_patterns）は、説明文のどこにあっても当たり。
   ・弱い言葉（head_patterns）は、書き出し（head_chars 文字）にある時だけ当たり。
   長い解説の途中に「子犬」「女の子」が1回出るだけの投稿を外すため。
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

SENTENCE_END = re.compile(r"[。！!？?\n]")
HASHTAG = re.compile(r"#\S+")
URL_IN_TEXT = re.compile(r"https?://\S+")


def _contains_any(text: str, words: list[str]) -> bool:
    """words のどれか1つでも text に含まれれば True（大文字小文字は区別しない）。"""
    low = text.lower()
    return any(w.lower() in low for w in words)


def _matches_any(text: str, patterns: list[str]) -> bool:
    """patterns（正規表現）のどれか1つでも text に当たれば True。"""
    return any(re.search(p, text, flags=re.IGNORECASE) for p in patterns)


def head_of(caption: str, size: int) -> str:
    """説明文の書き出し（URL を除き、空白をまとめた先頭 size 文字）を返す。"""
    text = URL_IN_TEXT.sub("", caption or "")
    return re.sub(r"\s+", " ", text).strip()[:size]


def parse_time(timestamp: str) -> datetime:
    """Instagram の時刻（例 2026-12-01T03:04:05+0000）を datetime にする。"""
    fixed = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", timestamp.strip())
    parsed = datetime.fromisoformat(fixed)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def make_title(caption: str, limit: int = 22) -> str:
    """説明文の最初の一文から、カードの題名を作る。"""
    text = URL_IN_TEXT.sub("", caption or "")
    text = HASHTAG.sub("", text).strip()
    first = SENTENCE_END.split(text, maxsplit=1)[0].strip() if text else ""
    if not first:
        return "Instagram"
    return first if len(first) <= limit else first[: limit - 1] + "…"


def classify(caption: str, posted_at: datetime, now: datetime, rules: dict[str, Any]) -> list[str]:
    """1つの投稿が入る分類名のリストを返す（入らなければ空）。"""
    text = caption or ""
    if _contains_any(text, rules["exclude_tags"]):
        return []
    result: list[str] = []
    is_dog = _contains_any(text, rules["dog_words"])
    is_horse = _contains_any(text, rules["horse_words"])
    is_family = _contains_any(text, rules["family_words"])
    age_days = (now - posted_at).days
    # 言葉の判定は、ハッシュタグを除いた本文で行う（タグは宣伝用に付くことがあるため）
    body = HASHTAG.sub("", text)
    head = head_of(body, int(rules.get("head_chars", 90)))
    for name, rule in rules["categories"].items():
        if _contains_any(text, rule["tags"]):
            result.append(name)
            continue
        if not is_dog or is_horse or is_family:
            continue
        if _matches_any(body, rule.get("block_patterns", [])):
            continue
        if _matches_any(head, rule.get("head_block_patterns", [])):
            continue
        strong = _matches_any(body, rule.get("strong_patterns", []))
        weak = _matches_any(head, rule.get("head_patterns", []))
        if not (strong or weak):
            continue
        if name == "puppy" and age_days > rules["puppy_max_age_days"]:
            continue
        result.append(name)
    return result
