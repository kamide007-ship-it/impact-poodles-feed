"""Instagram の鍵（長期トークン）の期限を延ばす。

鍵の文字が変わった時は、GitHub の Secrets へ保存し直す（GH_PAT がある時だけ）。
鍵そのものは、画面にもログにも出さない。
"""
from __future__ import annotations

import os
import subprocess
import sys

from . import instagram as ig


def save_secret(new_token: str) -> bool:
    """gh コマンドで IG_ACCESS_TOKEN を保存し直す。成功なら True。"""
    if not os.environ.get("GH_TOKEN"):
        return False
    done = subprocess.run(
        ["gh", "secret", "set", "IG_ACCESS_TOKEN"],
        input=new_token, text=True, capture_output=True, timeout=60, check=False,
    )
    return done.returncode == 0


def main() -> int:
    """期限を延ばし、必要なら保存し直す。"""
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        print("ERROR: IG_ACCESS_TOKEN が設定されていません。", file=sys.stderr)
        return 2
    try:
        data = ig.refresh_token(token)
    except ig.InstagramError as err:
        print(f"ERROR: 鍵の更新に失敗しました: {err}", file=sys.stderr)
        return 1
    days = int(data.get("expires_in", 0)) // 86400
    new_token = str(data.get("access_token", ""))
    if new_token and new_token != token:
        if save_secret(new_token):
            print(f"OK: 鍵を更新し、保存し直しました。残り約 {days} 日。")
            return 0
        print("ERROR: 鍵の文字が変わりましたが、保存できません。GH_PAT を設定してください。", file=sys.stderr)
        return 3
    print(f"OK: 鍵の期限を延ばしました。残り約 {days} 日。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
