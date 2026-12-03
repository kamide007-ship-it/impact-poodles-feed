"""振り分けの決まりのテスト（実際の投稿の言い回しを使う）。"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from feed_builder import classify as cl

RULES = json.loads((Path(__file__).resolve().parent.parent / "rules.json").read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)
RECENT = NOW - timedelta(days=20)
OLD = NOW - timedelta(days=300)
TAGS = " #獣医師 #トイプードル"


@pytest.mark.parametrize("caption,expected", [
    ("ヘイローのこっこたち 10/18生まれ。計測してから。" + TAGS, ["puppy"]),
    ("セブンの子供たち。7/18生まれ IMPACT JP HAYAYAKKO (ホワイト女の子)" + TAGS, ["puppy", "girls"]),
    ("World Dog Show 2026 in Bologna IMPACT JP BLACK PHANTOM" + TAGS, ["show"]),
    ("ブチコ。パピークラスでこれでショーは引退。" + TAGS, ["show"]),
    ("Moeであり、Mochi と。ジュニアクラスに出ている女の子。" + TAGS, ["show", "girls"]),
    ("ファントムの娘、名前、モチコロにしました。" + TAGS, ["girls"]),
])
def test_dog_posts(caption, expected):
    """犬の投稿が、ねらった分類に入る。"""
    assert cl.classify(caption, RECENT, NOW, RULES) == expected


@pytest.mark.parametrize("caption", [
    "追分ファームにて出資検討へ。今年はモーリスの女の子にと！ #競走馬",
    "9歳の長女。突然のハンドリングです。ショーに向けて。" + TAGS,
    "3女よ、貴女はパパ似やぞ。そんなことは知る由もない娘。 #獣医師",
    "朝からおじさんの体ですいません。毎日ファスティング。 #獣医師",
    "交配後、4週目エコー検査です。雌雄判別する方法として。" + TAGS,
])
def test_not_picked(caption):
    """馬・家族・関係のない投稿は、どこにも入らない。"""
    assert cl.classify(caption, RECENT, NOW, RULES) == []


def test_tags_win_and_nosite():
    """専用タグは最優先。#nosite はどこにも出さない。"""
    assert cl.classify("今日の様子 #impactgirl", RECENT, NOW, RULES) == ["girls"]
    assert cl.classify("子犬が生まれました #トイプードル #nosite", RECENT, NOW, RULES) == []


def test_old_puppy_post_is_dropped():
    """子犬は半年より古い投稿を出さない（タグ付きは出す）。"""
    caption = "子犬が生まれました。" + TAGS
    assert cl.classify(caption, OLD, NOW, RULES) == []
    assert cl.classify(caption + " #impactpuppy", OLD, NOW, RULES) == ["puppy"]


def test_make_title_and_time():
    """題名は最初の一文。時刻は Instagram の形を読める。"""
    assert cl.make_title("セブン✖️トレさんの女の子。 性格は明るく。 #トイプードル") == "セブン✖️トレさんの女の子"
    assert cl.make_title("") == "Instagram"
    assert len(cl.make_title("あ" * 60)) == 22
    assert cl.parse_time("2026-12-01T03:04:05+0000").year == 2026


@pytest.mark.parametrize("caption,expected", [
    ("子犬が生まれました。元気です。", ["puppy"]),
    ("うちの犬舎の女の子です。", ["girls"]),
    ("IMPACT JP ALPINISTA シルバー、女の子。", ["girls"]),
])
def test_words_hit_without_poodle_tag(caption, expected):
    """「子犬」「女の子」は、プードルのタグが無くても犬の言葉があれば当たる。"""
    assert cl.classify(caption, RECENT, NOW, RULES) == expected


@pytest.mark.parametrize("caption", [
    "能力も高い女の子です。左前肢の蹄に痛み。オープンクラス。",
    "今日は女の子の話。",
])
def test_girl_word_alone_is_not_enough(caption):
    """馬の投稿や、犬の言葉が無い「女の子」は入れない。"""
    assert cl.classify(caption, RECENT, NOW, RULES) == []


# ---- 実際の投稿（2026-12 に取得した300件）で見つかった取り違えを防ぐ ----

LONG = "。" + "この動きについて、解剖学とバイオメカニクスから考えていきます。" * 4


@pytest.mark.parametrize("caption", [
    # 矯正の解説。「子犬」は長い文の途中に1回だけ
    "BAMP法 BAMP法（骨固定型上顎前方牽引法）とは、成長期の反対咬合を骨格から改善する治療法とされています" + LONG + "反対咬合の子犬に行った臨床報告。" + TAGS,
    # 成長予測ツールの紹介。「子犬」「ショー系」は途中に出るだけ
    "トイプードル成長予測ツールです。皆様のご協力でより良くなるかと思い出しました" + LONG + "子犬がどのくらいの成犬になるか。ショー系など仕上がりの遅い血統。" + TAGS,
    # 人の子供の話
    "たまに幸運は訪れる笑 それも、犬たちのお陰です" + LONG + "子供たちにも、動物たちのお陰で、と常に話しています。 #獣医師",
    # 宣伝用のハッシュタグだけ
    "Norman 扱い方も聞いておりました。めちゃくちゃ馴れてきて、可愛すぎる。 #獣医師 #トイプードル #ドッグショー",
    # ショーの合間の旅
    "ショーの合間に陣馬の滝へ。長い移動の間、アニメを見ていました。" + TAGS,
    # メス犬の行動の解説
    "天気も晴れ渡り、ランとインドアを行き来している母犬たち。メス犬であっても、ヒートを呈したメス犬に反応。" + TAGS,
])
def test_real_posts_not_picked(caption):
    """解説・ツール紹介・人の話・宣伝タグだけの投稿は、どこにも入らない。"""
    assert cl.classify(caption, RECENT, NOW, RULES) == []


@pytest.mark.parametrize("caption,expected", [
    ("IMPACT JP FLY ME TO THE MOON 今回は間違えない笑 父セブン。母月見揚げ" + LONG + "彼は、 10/18生まれ 体重650g 男の子。" + TAGS, ["puppy"]),
    ("セブン✖️トレさんの男の子。 ドウデュース 7/29生まれ。寂しいですが、ショーで会えたら嬉しい限りです。生後1ヶ月からはカミデミルク。" + TAGS, ["puppy"]),
    ("アルちゃん グレー(シルバーの女の子,) 初めてのリードでした。 セブン✖️トレさんの子で予定帝王切開にて出産。体は8週齢で800g。" + TAGS, ["puppy", "girls"]),
    ("セブン 動画はせっかくなので、ベストドッグの時。 オープン1stにて前回のJr CHに続き、JKC CHを獲得いたしました。" + TAGS, ["show"]),
    ("セブン 静電気凄くて、保湿スプレー助かりました。 生後19ヵ月となりBCSが安定しています" + LONG + "彼の子供たちも育ってきています。ショー楽しいぜ。" + TAGS, []),
    ("セブン×トレさんの男の子。 8/29生まれ。父セブン、うちに来てくれて、現在ショーイング中" + LONG + "女の子もいます。" + TAGS, ["puppy"]),
])
def test_real_posts_picked(caption, expected):
    """強い言葉はどこにあっても当たる。弱い言葉は書き出しにある時だけ当たる。"""
    assert cl.classify(caption, RECENT, NOW, RULES) == expected


def test_head_of_skips_urls():
    """書き出しは URL を除いて数える。"""
    assert cl.head_of("こちら https://example.com/a  子犬です", 20) == "こちら 子犬です"
