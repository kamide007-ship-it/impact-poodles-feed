"""Instagram の公式 API を呼ぶ部分（タイムアウト・リトライ付き）。

鍵（アクセストークン）は環境変数からだけ受け取り、ログには絶対に出さない。
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_HOST = "https://graph.instagram.com"
API_VERSION = "v26.0"
TIMEOUT_SEC = 30
RETRIES = 3


class InstagramError(RuntimeError):
    """Instagram API の呼び出しに失敗した時のエラー。"""


def _get_json(url: str) -> dict[str, Any]:
    """URL を GET して JSON を返す。失敗したら数回やり直す。"""
    last_error = "unknown"
    for attempt in range(1, RETRIES + 1):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_SEC) as res:
                return json.loads(res.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            body = err.read().decode("utf-8", "replace")[:300]
            last_error = f"HTTP {err.code}: {body}"
            if err.code in (400, 401, 403):
                break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            last_error = f"{type(err).__name__}: {err}"
        time.sleep(2 * attempt)
    raise InstagramError(last_error)


def fetch_media(token: str, max_posts: int = 300) -> list[dict[str, Any]]:
    """自分の投稿を新しい順に取る（説明文・URL・時刻）。"""
    query = urllib.parse.urlencode({
        "fields": "id,caption,permalink,media_type,timestamp",
        "limit": 100,
        "access_token": token,
    })
    url = f"{API_HOST}/{API_VERSION}/me/media?{query}"
    posts: list[dict[str, Any]] = []
    while url and len(posts) < max_posts:
        data = _get_json(url)
        posts.extend(data.get("data", []))
        url = data.get("paging", {}).get("next", "")
    return posts[:max_posts]


def refresh_token(token: str) -> dict[str, Any]:
    """長期トークンの期限を、今日から60日に延ばす。"""
    query = urllib.parse.urlencode({"grant_type": "ig_refresh_token", "access_token": token})
    return _get_json(f"{API_HOST}/refresh_access_token?{query}")
