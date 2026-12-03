"""Instagram の公式 API を呼ぶ部分（タイムアウト・リトライ付き）。

鍵（アクセストークン）は環境変数からだけ受け取り、ログには絶対に出さない。

Meta の新しいアプリは「統合ログイン（Unified login）」で鍵を出す。
この鍵は期限が無く、graph.facebook.com で使う。
古い方式（Instagram ログイン・graph.instagram.com）の鍵でも動くように、
最後の手段として古い窓口も試す。
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

FB_HOST = "https://graph.facebook.com"
IG_HOST = "https://graph.instagram.com"
API_VERSION = "v26.0"
TIMEOUT_SEC = 30
RETRIES = 3
MEDIA_FIELDS = "id,caption,permalink,media_type,timestamp"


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
            if err.code in (400, 401, 403, 404):
                break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            last_error = f"{type(err).__name__}: {err}"
        time.sleep(2 * attempt)
    raise InstagramError(last_error)


def _url(host: str, path: str, token: str, **params: Any) -> str:
    """API の URL を組み立てる。"""
    query = urllib.parse.urlencode({**params, "access_token": token})
    return f"{host}/{API_VERSION}/{path}?{query}"


def find_account_id(token: str, username: str = "") -> str:
    """鍵に結び付いた Instagram アカウントの ID を探す（統合ログイン用）。"""
    tried: list[str] = []
    lookups = (
        ("me/assigned_instagram_accounts", {"fields": "id,username"}, None),
        ("me/accounts", {"fields": "instagram_business_account{id,username}"}, "instagram_business_account"),
    )
    for path, params, inner in lookups:
        try:
            rows = _get_json(_url(FB_HOST, path, token, **params)).get("data", [])
        except InstagramError as err:
            tried.append(f"{path}: {err}")
            continue
        accounts = [row.get(inner) if inner else row for row in rows]
        accounts = [a for a in accounts if a and a.get("id")]
        if username:
            named = [a for a in accounts if a.get("username") == username]
            accounts = named or accounts
        if accounts:
            return str(accounts[0]["id"])
        tried.append(f"{path}: アカウントが0件")
    raise InstagramError("Instagram アカウントが見つかりません / " + " / ".join(tried))


def _fetch_pages(first_url: str, max_posts: int) -> list[dict[str, Any]]:
    """「次のページ」をたどりながら投稿を集める。"""
    posts: list[dict[str, Any]] = []
    url = first_url
    while url and len(posts) < max_posts:
        data = _get_json(url)
        posts.extend(data.get("data", []))
        url = data.get("paging", {}).get("next", "")
    return posts[:max_posts]


def fetch_media(token: str, account_id: str = "", username: str = "", max_posts: int = 300) -> list[dict[str, Any]]:
    """自分の投稿を新しい順に取る（説明文・URL・時刻）。

    1. 統合ログインの鍵として graph.facebook.com を使う。
    2. だめなら、古い方式の鍵として graph.instagram.com を試す。
    """
    errors: list[str] = []
    try:
        ig_id = account_id or find_account_id(token, username)
        return _fetch_pages(_url(FB_HOST, f"{ig_id}/media", token, fields=MEDIA_FIELDS, limit=100), max_posts)
    except InstagramError as err:
        errors.append(f"unified: {err}")
    try:
        return _fetch_pages(_url(IG_HOST, "me/media", token, fields=MEDIA_FIELDS, limit=100), max_posts)
    except InstagramError as err:
        errors.append(f"legacy: {err}")
    raise InstagramError(" | ".join(errors))
