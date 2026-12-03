# impact-poodles-feed

IMPACT POODLES（https://www.impactpoodles.com）の3ページに出す、Instagram の抜粋リストです。

月に1回、Instagram の投稿を読みます。子犬・ショー・女の子に振り分けて `feed.json` を作り直します。サイトのウィジェットは、このファイルを読んで表示します。

## しくみ

1. GitHub Actions が、毎月1日（日本時間の未明）に動きます。
2. `feed_builder/build.py` が Instagram の公式 API から投稿を取ります。
3. `rules.json` の決まりで振り分け、新しい順に6件ずつ選びます。
4. `feed.json` を保存します。サイトは次の表示から新しい内容になります。

## 振り分けの決まり

| タグ | 入るページ |
|---|---|
| `#impactpuppy` | Puppy |
| `#impactshow` | Dog Show |
| `#impactgirl` | Bitch Dogs |
| `#nosite` | どこにも出さない |

タグが無い投稿は、説明文の言葉で判定します。言葉は `rules.json` で変えられます。

- 「子犬」「女の子」「ショー」などの言葉で当たります。
- 犬の言葉（犬・プードル・パピー・IMPACT JP など）が1つも無い投稿は対象外です。
- 馬の投稿と、ご家族の投稿は対象外です。
- 子犬は、直近6か月の投稿だけを出します。
- 見つかった数が3件より少ない分類は、前回の内容を残します。

## 鍵（Secrets）

| 名前 | 中身 | 必須 |
|---|---|---|
| `IG_ACCESS_TOKEN` | Meta のアプリ「Impact Poodles Feed」で出した鍵（アクセストークン） | はい |

Meta の新しいアプリは「統合ログイン（Unified login）」で鍵を出します。この鍵はシステムユーザーの鍵で、期限がありません。そのため、期限を延ばす処理は置いていません。

鍵に付けている権限は `instagram_basic`（投稿を読むだけ）の1つです。鍵はログに出しません。

Instagram アカウントの ID（`17841448957770773`）は、設定ファイルに入れてあります。別のアカウントに替える時は、リポジトリの Variables に `IG_USER_ID` を入れると、その ID を使います。

## 手で動かす

GitHub の「Actions」→「Update feed (monthly)」→「Run workflow」で、今すぐ更新できます。

## テスト

```
python -m pytest -q
```

## サイト側のウィジェット

`jimdo-widgets/` に、Jimdo へ入れてある3つのウィジェットの控えがあります。`feed.json` が読めない時は、ウィジェットに内蔵した6件を表示します。
