#!/usr/bin/env python3
"""version.json と index.html の <meta name="build">（と最終更新の文言）を、いまの日本時間で書き換える。commit / push の前に実行する。"""
import json
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEEK = "月火水木金土日"


def tokyo_now():
    return datetime.now(ZoneInfo("Asia/Tokyo"))


def tokyo_build(dt=None):
    dt = dt or tokyo_now()
    build = dt.strftime("%Y-%m-%dT%H:%M:%S%z")
    if len(build) >= 5 and build[-5] in "+-" and build[-3] != ":":
        build = build[:-2] + ":" + build[-2:]
    return build


def format_updated(dt=None):
    dt = dt or tokyo_now()
    return f"{dt.month}/{dt.day}({WEEK[dt.weekday()]}) {dt.hour}:{dt.minute:02d}"


def write(build=None):
    dt = tokyo_now()
    if build is None:
        build = tokyo_build(dt)
    ver_path = os.path.join(R, "version.json")
    with open(ver_path, "w", encoding="utf-8") as f:
        json.dump({"build": build}, f, ensure_ascii=False)
        f.write("\n")
    html_path = os.path.join(R, "index.html")
    s = open(html_path, encoding="utf-8").read()
    meta = f'<meta name="build" content="{build}">'
    if re.search(r'<meta\s+name="build"\s+content="[^"]*">', s):
        s = re.sub(r'<meta\s+name="build"\s+content="[^"]*">', meta, s, count=1)
    else:
        needle = '<meta name="viewport" content="width=device-width,initial-scale=1">'
        if needle not in s:
            raise SystemExit("index.html に viewport メタが見つかりません")
        s = s.replace(needle, needle + meta, 1)
    label = f"最終更新 {format_updated(dt)}"
    # Keep a static fallback in the element; JS restyles the time on load.
    s, n = re.subn(
        r'(<p id="last-updated" class="last-updated">)(.*?)(</p>)',
        r"\1" + label + r"\3",
        s,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit("index.html の最終更新要素を更新できませんでした")
    open(html_path, "w", encoding="utf-8").write(s)
    print(build)
    print(label)
    return build


if __name__ == "__main__":
    write()
