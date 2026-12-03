"""Instagram を呼ぶ部分のテスト（通信はせず、返事を差し替える）。"""
import pytest

from feed_builder import instagram as ig


def _fake(responses):
    """URL に含まれる文字で返事を選ぶ、にせの _get_json を作る。"""
    calls = []

    def fake_get(url):
        calls.append(url.split("access_token=")[0])
        for key, value in responses:
            if key in url:
                if isinstance(value, Exception):
                    raise value
                return value
        raise ig.InstagramError("no route")

    return fake_get, calls


def test_unified_token_uses_facebook_host(monkeypatch):
    """統合ログインの鍵は、アカウントを探してから graph.facebook.com で読む。"""
    fake, calls = _fake([
        ("assigned_instagram_accounts", {"data": [{"id": "111", "username": "other"}, {"id": "222", "username": "mine"}]}),
        ("222/media", {"data": [{"id": "a"}, {"id": "b"}], "paging": {}}),
    ])
    monkeypatch.setattr(ig, "_get_json", fake)
    posts = ig.fetch_media("TOKEN", username="mine")
    assert [p["id"] for p in posts] == ["a", "b"]
    assert all("graph.facebook.com" in c for c in calls)
    assert all("TOKEN" not in c for c in calls)


def test_account_id_env_skips_lookup(monkeypatch):
    """ID を渡した時は、探す通信をしない。"""
    fake, calls = _fake([("999/media", {"data": [{"id": "x"}]})])
    monkeypatch.setattr(ig, "_get_json", fake)
    assert ig.fetch_media("T", account_id="999") == [{"id": "x"}]
    assert len(calls) == 1


def test_falls_back_to_pages_then_legacy(monkeypatch):
    """1つ目がだめなら Facebook ページ経由、それもだめなら古い窓口を試す。"""
    fake, _ = _fake([
        ("assigned_instagram_accounts", ig.InstagramError("HTTP 400")),
        ("me/accounts", {"data": [{"instagram_business_account": {"id": "55", "username": "mine"}}]}),
        ("55/media", {"data": [{"id": "p"}]}),
    ])
    monkeypatch.setattr(ig, "_get_json", fake)
    assert ig.fetch_media("T") == [{"id": "p"}]

    fake2, calls2 = _fake([("graph.instagram.com", {"data": [{"id": "old"}]})])
    monkeypatch.setattr(ig, "_get_json", fake2)
    assert ig.fetch_media("T") == [{"id": "old"}]
    assert "graph.instagram.com" in calls2[-1]


def test_all_fail_raises(monkeypatch):
    """全部だめな時は、試した内容を付けてエラーにする。"""
    fake, _ = _fake([])
    monkeypatch.setattr(ig, "_get_json", fake)
    with pytest.raises(ig.InstagramError) as err:
        ig.fetch_media("T")
    assert "unified" in str(err.value) and "legacy" in str(err.value)
