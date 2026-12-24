#!/usr/bin/env python3
"""姫咲こはく優先表示＋開場/開演表示のオーバーレイ。index.html更新後に毎回実行すること（冪等）。

データは overlay.json。新しい告知が出たら overlay.json を更新する。
バナーは「公式発表」と最新の確認日だけを先に出し、古い確認メモは折りたたむ。
各イベントの特典・チケット・食い違い注記は <details> に入れ、開場・開演と出欠は見える位置に残す。
"""
import html
import json
import os
import re

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(D)
cfg = json.load(open(os.path.join(D, "overlay.json"), encoding="utf-8"))
p = os.path.join(R, "index.html")
s = open(p, encoding="utf-8").read()

# ---------------------------------------------------------------------------
# 1) 確認メモは新しい順に最大 MAX_CHECK_NOTES 件だけ残す（それ以外の古いメモ・過去の細かい記録は捨てる）
# 2) ネガティブな情報（休養・活動休止・卒業/脱退・トラブル・払い戻し・体調不良など）は自動では公開しない。
#    - NEG_DROP_RE にあたる文／項目は ページと .ics から外す
#    - 体調不良 などの「理由」だけは削り、お休み（出欠）の事実は残す
#    外したものは HELD として標準出力に出し、tools の外（hiraeth-calendar-refresh/held_negative.txt）に追記する。
#    報告に必ず載せ、表示してよいかユーザーに確認すること（確認が取れるまで overlay.json / .ics / index.html に書かない）。
# ---------------------------------------------------------------------------
MAX_CHECK_NOTES = 3
NEG_DROP_RE = re.compile(
    r"休養|活動休止|活動休養|無期限|脱退|解雇|契約解除|トラブル|療養|返金|払い戻し|払戻|"
    r"卒業(?!生|メンバー)|"
    r"(?:咲來|ニア|らむ|莉愛|える|ゆい|こはく)(?:について)?のお知らせ|"
    # こはく本人の健康メモ（喉・声の不調など）。2026-12-14 ユーザー指示で非表示
    r"喉[^。｜\n]{0,12}(?:不調|回復|痛|治|調子|心配)|(?:不調|調子)[^。｜\n]{0,6}喉|声[^。｜\n]{0,6}(?:不調|出ない|出にく)"
)
NEG_REASON_SUBS = [
    (re.compile(r"（体調不良）"), ""),
    (re.compile(r"（体調回復）"), ""),
    (re.compile(r"（体調不良・"), "（"),
    (re.compile(r"体調不良(?:のため|の為|で)"), ""),
    (re.compile(r"体調不良[・、]?"), ""),
]
# ユーザーが表示を承認した「理由」付きの記載は削らない（完全一致の文言のみ）。
# 2026-12-19: 風見えるの体調不良によるお休み（公式12/19）は忠広さんが「理由載せていいよー」と承認。
APPROVED_REASON_TEXTS = [
    "風見えるは体調不良のためお休み（公式12/19",
    # 2026-12-20: 新愛ニアの体調不良によるお休み（公式12/19）は忠広さんが「理由（「体調不良のため」）も載せる」と承認。
    "新愛ニアは体調不良のためお休み（公式12/19",
    "新愛ニアも体調不良のためお休み（公式12/19",
    # 2026-12-21: 新愛ニア・風見えるの12/20お散歩＆撮影会お休みの体調理由（本人12/20）は忠広さんが「2人とも体調理由も載せる」と承認。
    # 体調理由の語（体調が良くならなくて・体調悪化 等）は NEG_REASON_SUBS の対象外だが、表記ゆれで「体調不良」になった場合も承認済みとして残す。
    "新愛ニアはお休み（体調不良のため・本人12/20",
    "新愛ニアはお休み（体調不良のため）・風見えるはお休み",
    "新愛ニアが体調不良のため、風見えるが体調不良のためお休み",
    "風見えるはお休み（体調不良のため・本人12/20",
    # 2026-12-21: 公式12/21「新愛ニア」「風見える」は体調不良の為、12/21 D Fes のLIVE・特典会お休み。上記承認により理由も表示。
    "新愛ニア・風見えるは体調不良の為",
]
# 2026-12-24: 1/9(土)「新愛ニア 卒業ライブ」は忠広さんが「1/9のライブ反映されてないので反映をお願い」と反映を依頼したため、
# イベント名としての「卒業ライブ」表記は残す（それ以外の卒業関連の記載は従来どおり非表示）。
APPROVED_KEEP_RE = re.compile(r"新愛ニア ?卒業ライブ")
HELD = []


def _plain(x):
    return re.sub(r"<[^>]+>", "", x)


def neg_reason_strip(x, where):
    y = x
    saved = []
    for i, a in enumerate(APPROVED_REASON_TEXTS):
        if a in y:
            tok = "\x00APPROVED%d\x00" % i
            y = y.replace(a, tok)
            saved.append((tok, a))
    for rx, rep_ in NEG_REASON_SUBS:
        y = rx.sub(rep_, y)
    for tok, a in saved:
        y = y.replace(tok, a)
    if y != x:
        HELD.append(f"理由のみ削除 [{where}] {_plain(x)[:120]}")
    return y


def neg_clean_segments(x, where, sep):
    """sep で区切った項目のうち NEG_DROP_RE にあたるものを外す。"""
    if not x:
        return x
    out = []
    for seg in x.split(sep):
        if NEG_DROP_RE.search(_plain(seg)) and not APPROVED_KEEP_RE.search(_plain(seg)):
            HELD.append(f"非表示 [{where}] {_plain(seg).strip()[:160]}")
            continue
        out.append(seg)
    return neg_reason_strip(sep.join(out), where)


def neg_clean_banner(x, where):
    # リンク見出しに該当語を含む <a> は外す
    def drop_a(m):
        if NEG_DROP_RE.search(m.group(2)) and not APPROVED_KEEP_RE.search(m.group(2)):
            HELD.append(f"非表示 [{where}] リンク: {m.group(2)[:60]}")
            return ""
        return m.group(0)

    y = re.sub(r'(<a href="[^"]*">)([^<]*)(</a>)(／?)', drop_a, x)
    parts = re.split(r"(?<=。)", y)
    keep = []
    for sent in parts:
        if NEG_DROP_RE.search(_plain(sent)) and not APPROVED_KEEP_RE.search(_plain(sent)):
            HELD.append(f"非表示 [{where}] {_plain(sent).strip()[:160]}")
            continue
        keep.append(sent)
    y = "".join(keep)
    y = re.sub(r"／\s*）", "）", y)
    return neg_reason_strip(y, where)


_banner = cfg["banner"]
_kept, _n = [], 0
for _i, _x in enumerate(_banner):
    if "【確認日" in _x:
        _n += 1
        if _n <= MAX_CHECK_NOTES:
            _kept.append(_x)
    elif _i < 4 and (("【公式発表" in _x) or ("正式に発表" in _x) or ("正式発表" in _x)):
        _kept.append(_x)
_kept = [neg_clean_banner(x, "banner") for x in _kept]
_ev_before = json.dumps(cfg["events"], ensure_ascii=False)
for _k, _v in cfg["events"].items():
    _id = _k.rsplit("/", 1)[-1]
    if _v.get("dt"):
        _v["dt"] = neg_clean_segments(_v["dt"], "event " + _id + " dt", "｜")
    if _v.get("new"):
        _v["new"] = neg_clean_segments(_v["new"], "event " + _id + " new", "｜")
    if _v.get("hime"):
        _v["hime"] = neg_clean_segments(_v["hime"], "event " + _id + " hime", "｜")
if _kept != _banner or json.dumps(cfg["events"], ensure_ascii=False) != _ev_before:
    cfg["banner"] = _kept
    with open(os.path.join(D, "overlay.json"), "w", encoding="utf-8") as _f:
        _f.write(json.dumps(cfg, ensure_ascii=False, indent=2))
    print(f"overlay.json を整理しました（確認メモ最大{MAX_CHECK_NOTES}件・ネガティブ情報の除外）")


def _fold(line):
    out, cur, n = [], "", 0
    for ch in line:
        b = len(ch.encode("utf-8"))
        lim = 75 if not out else 74
        if n + b > lim:
            out.append(cur)
            cur, n = "", 0
        cur += ch
        n += b
    out.append(cur)
    return "\n ".join(out)


def clean_ics():
    ip = os.path.join(R, "hiraeth_tokyo.ics")
    if not os.path.exists(ip):
        return
    txt = open(ip, encoding="utf-8").read()
    chunks = re.split(r"(?m)^(?=BEGIN:VEVENT)", txt)
    changed = False
    res = []
    for ch in chunks:
        mm = re.search(r"DESCRIPTION:.*\n(?: .*\n)*", ch)
        if mm:
            unf = re.sub(r"\n ", "", mm.group(0).rstrip("\n"))
            body = unf[len("DESCRIPTION:") :]
            uid = re.search(r"UID:(.*)", ch)
            where = "ics " + (uid.group(1) if uid else "?")
            lines = body.split("\\n")
            kept = []
            for ln in lines:
                if NEG_DROP_RE.search(ln) and not APPROVED_KEEP_RE.search(ln):
                    HELD.append(f"非表示 [{where}] {ln.strip()[:160]}")
                    continue
                kept.append(ln)
            nb = neg_reason_strip("\\n".join(kept), where)
            if nb != body:
                ch = ch.replace(mm.group(0), _fold("DESCRIPTION:" + nb) + "\n")
                changed = True
        res.append(ch)
    if changed:
        open(ip, "w", encoding="utf-8").write("".join(res))


clean_ics()
if HELD:
    print("HELD（ネガティブ情報の自動非表示。報告に載せてユーザーに表示可否を確認する）:")
    for _h in HELD:
        print("  HELD", _h)
    try:
        from datetime import datetime

        with open(os.path.join(os.path.dirname(R), "hiraeth-calendar-refresh", "held_negative.txt"), "a", encoding="utf-8") as _f:
            _f.write(f"## {datetime.now().isoformat(timespec='seconds')}\n" + "\n".join(HELD) + "\n")
    except Exception as _e:  # noqa
        print("held_negative.txt に書けませんでした:", _e)

s = re.sub(r"<!--HO-->.*?<!--/HO-->", "", s, flags=re.S)

e = html.escape

css = """<!--HO--><style>
.hime{max-width:1080px;margin:10px auto 0;padding:10px 14px;border-radius:14px;background:linear-gradient(90deg,#ffe3f0,#e6f4ff);border:2px solid #ff9cc8;font-size:13px;text-align:left}
.hime b.hh{color:#e0457b;font-size:15px}
.hime ul{margin:4px 0 0;padding-left:18px}
.hime a{color:#2f7cc4}
.hime .hime-hist{margin-top:8px;font-size:12px;color:#6c5f7a}
.hime .hime-hist>summary{cursor:pointer;color:#c2185b;font-weight:bold}
.hime .hime-hist ul{margin-top:6px}
.ev .dt{display:block;font-size:10px;color:#5b4a6b}
.ev .hm{display:block;font-size:10px;color:#c2185b;background:#fff0f7;border-radius:4px;padding:0 3px;margin-top:2px}
.ev .nm{display:block;font-size:10.5px;font-weight:bold;color:#fff;background:#e0457b;border-radius:4px;padding:1px 4px;margin-top:2px}
.ev .ev-more{display:block;margin-top:3px;font-size:11px;color:#6c5f7a}
.ev .ev-more>summary{cursor:pointer;color:#2f7cc4;font-weight:normal}
.ev .ev-more .more-body{margin-top:3px;line-height:1.45;overflow-wrap:anywhere}
.ev.star{border:2px solid #ff4f9a;border-left-width:5px;background:#fff6fb}
@media (max-width:760px){.le .ev .dt,.le .ev .hm,.le .ev .nm{font-size:12px}.le .ev .ev-more{font-size:12px}}
</style><!--/HO-->"""
s = s.replace("</head>", css + "</head>", 1)

ATT_RE = re.compile(r"休演|お休み|出演なし")
DOORS_RE = re.compile(r"開場\s*\d{1,2}:\d{2}\s*／\s*開演\s*\d{1,2}:\d{2}")
SHORT_PAREN_RE = re.compile(r"^（([^）]{1,8})）")
GENERIC_HIME_RE = re.compile(
    r"公式告知(の本文)?に(名前|個人名)なし|公式告知なし|出演者情報に個人名なし|出演についての言及なし"
)
OFFICIAL_HIME_RE = re.compile(r"公式発表|正式発表|お披露目|加入")
ATT_HIME_RE = re.compile(r"休演|お休み")
ROLE_HIME_RE = re.compile(r"担当|出演")
DISC_RE = re.compile(r"以前の告知|表記が変わ|食い違|本文には|画像では|画像は|※")
URL_RE = re.compile(r"https?://[A-Za-z0-9./?#&=_%~:+-]+")


def strip_urls(t: str) -> str:
    t = URL_RE.sub("", t)
    t = re.sub(r"\s+・", "・", t)
    t = re.sub(r"\s{2,}", " ", t)
    t = re.sub(r"[（(]\s*[)）]", "", t)
    t = re.sub(r"\s+([）)])", r"\1", t)
    return t.strip(" ・／|")


def hime_visible_part(part: str) -> bool:
    if GENERIC_HIME_RE.search(part):
        return False
    if OFFICIAL_HIME_RE.search(part):
        return True
    if ATT_HIME_RE.search(part):
        return True
    if ROLE_HIME_RE.search(part) and len(part) <= 80:
        return True
    return False


def split_dt(dt: str):
    """開場/開演と出欠を見える位置へ。特典・チケット・注記は折りたたみへ。"""
    vis, hid = [], []
    doors_short = ""
    m = DOORS_RE.search(dt)
    if m:
        doors_short = re.sub(r"\s+", "", m.group(0))
    for raw in dt.split("｜"):
        p_ = raw.strip()
        if not p_:
            continue
        if doors_short and DOORS_RE.search(p_):
            suffix = p_[DOORS_RE.search(p_).end() :].strip()
            shown = doors_short
            if suffix:
                sp = SHORT_PAREN_RE.match(suffix)
                if sp and not DISC_RE.search(suffix):
                    shown = f"{doors_short}（{sp.group(1)}）"
                    extra = suffix[sp.end() :].strip()
                    if extra:
                        hid.append(suffix)
                else:
                    hid.append(suffix if not DISC_RE.search(p_) else p_)
            vis.append(shown)
            continue
        if ATT_RE.search(p_):
            vis.append(strip_urls(p_))
            continue
        if "ソロ出番" in p_:
            vis.append(p_)
            continue
        if re.match(r"(HIRAETH\.Tokyo出番|出番\d)", p_) or p_.startswith("HIRAETH.Tokyo出番"):
            hid.append(p_)
            continue
        hid.append(p_)
    vis_u, seen = [], set()
    for x in vis:
        if x not in seen:
            vis_u.append(x)
            seen.add(x)
    return vis_u, hid


def split_hime(h: str):
    """意味のあるこはく情報だけ先に出し、長い補足は折りたたみへ。"""
    h = h.strip()
    if not h:
        return [], []
    parts = [p_.strip() for p_ in h.split("｜") if p_.strip()]
    important, other = [], []
    for p_ in parts:
        if hime_visible_part(p_):
            important.append(strip_urls(p_))
        else:
            other.append(p_)
    return important, other


def details_html(chunks):
    if not chunks:
        return ""
    body = "｜".join(e(x) for x in chunks)
    return (
        '<!--HO--><details class="ev-more"><summary>特典・チケットなど</summary>'
        f'<div class="more-body">{body}</div></details><!--/HO-->'
    )


b = cfg["banner"]
visible, folded = [], []
seen_check = False
for i, x in enumerate(b):
    is_official = ("【公式発表" in x) or ("正式に発表" in x) or ("正式発表" in x)
    is_check = "【確認日" in x
    if is_official and i < 4:
        visible.append(x)
    elif is_check and not seen_check:
        visible.append(x)
        seen_check = True
    elif (not is_check) and (not is_official) and i == 0:
        visible.append(x)
    else:
        folded.append(x)
if not visible and b:
    visible, folded = b[:1], b[1:]

ban = '<!--HO--><div class="hime"><b class="hh">💗 姫咲こはく</b><ul class="now">'
ban += "".join(f"<li>{x}</li>" for x in visible)
ban += "</ul>"
if folded:
    ban += (
        f'<details class="hime-hist"><summary>これまでの確認メモ（{len(folded)}件）</summary><ul>'
        + "".join(f"<li>{x}</li>" for x in folded)
        + "</ul></details>"
    )
ban += "</div><!--/HO-->"
s = s.replace("<nav>", ban + "<nav>", 1)

OFFICIAL_ST = re.compile(r"https://x\.com/hiraeth_tokyo/status/(\d+)")


def latest_link(href, v):
    """タイトルのリンク先 = そのイベントについての最新の公式Xポスト。
    overlay.json の events[キー]["link"] に最新ポストURLを書く（キーは元のhrefのまま変えない）。
    link が無ければキーのまま。dt / new に、いまのリンクより新しい @hiraeth_tokyo のポストURLが
    書かれている場合は NEWER? と警告するので、そのイベントの link を更新するか確認すること。"""
    link = v.get("link") or href
    m0 = OFFICIAL_ST.fullmatch(link)
    cur = int(m0.group(1)) if m0 else 0
    for field in ("dt", "new"):
        for mm in OFFICIAL_ST.finditer(v.get(field) or ""):
            if int(mm.group(1)) > cur:
                print("NEWER?", href.rsplit("/", 1)[-1], "mentions", mm.group(1), "newer than link", link.rsplit("/", 1)[-1])
                break
    return link


for href, v in cfg["events"].items():
    link = latest_link(href, v)
    # 元のhref（キー）のまま、または前回このスクリプトが差し替えた href（data-base がキー）の <a class="ev"> を探す
    pat = re.compile(
        r'(<a class="ev[^"]*)"\s+href="(?:' + re.escape(href) + r'"|[^"]*"\s+data-base="' + re.escape(href) + r'")([^>]*>)(.*?)(</a>)',
        re.S,
    )

    def rep(m, v=v):
        body = m.group(3)
        more = []

        himes, hid_h = split_hime(v.get("hime") or "")
        if himes:
            add = '<!--HO--><span class="hm">💗姫咲: ' + e(" ／ ".join(himes)) + "</span><!--/HO-->"
            if '<span class="t">' in body:
                body = re.sub(r'(<span class="t">)', add + r"\1", body, count=1)
            else:
                body = add + body
        more.extend(hid_h)

        vis_dt, hid_dt = split_dt(v["dt"]) if v.get("dt") else ([], [])
        if vis_dt:
            dt_html = '<!--HO--><span class="dt">' + e("｜".join(vis_dt)) + "</span><!--/HO-->"
            if '<span class="n">' in body:
                body = re.sub(r'(<span class="n">)', dt_html + r"\1", body, count=1)
            else:
                body = dt_html + body
        more.extend(hid_dt)

        if v.get("new"):
            body = re.sub(
                r'(<span class="vn">)',
                '<!--HO--><span class="nm">' + e(v["new"]) + "</span><!--/HO-->" + r"\1",
                body,
                count=1,
            )

        if more:
            if '<span class="ic' in body:
                body = re.sub(r'(<span class="ic)', details_html(more) + r"\1", body, count=1)
            else:
                body += details_html(more)
        head = m.group(1) + (" star" if v.get("star") else "")
        attr = f'" href="{link}"' + (f' data-base="{href}"' if link != href else "")
        return head + attr + m.group(2) + body + m.group(4)

    s, n = pat.subn(rep, s)
    if n == 0:
        print("WARN not found", href)
    elif link != href:
        print("link", href.rsplit("/", 1)[-1], "->", link.rsplit("/", 1)[-1])

s = s.replace(" star star", " star")
open(p, "w", encoding="utf-8").write(s)
print("overlay applied")
