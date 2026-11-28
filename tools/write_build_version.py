#!/usr/bin/env python3
"""version.json と index.html の <meta name="build"> を、いまの日本時間で書き換える。commit / push の前に実行する。"""
import json
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tokyo_build():
    build = datetime.now(ZoneInfo("Asia/Tokyo")).strftime("%Y-%m-%dT%H:%M:%S%z")
    if len(build) >= 5 and build[-5] in "+-" and build[-3] != ":":
        build = build[:-2] + ":" + build[-2:]
    return build


def write(build=None):
    if build is None:
        build = tokyo_build()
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
    open(html_path, "w", encoding="utf-8").write(s)
    print(build)
    return build


if __name__ == "__main__":
    write()
