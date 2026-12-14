"""把各章的 *.src.html 包成可以放上 GitHub Pages 的完整網頁，輸出到 docs/（GitHub Pages 設定成從 main 分支的 /docs 發布）。

src 檔沒有 <!doctype>/<head>（它同時拿來發布成 claude.ai artifact，外殼由平台補），
這支腳本補上 doctype、charset、viewport，並把 __ENDPOINT__ 換成那一章的 Apps Script 網址。

每一章各記在自己的 Google Sheet，所以每章有自己的後端網址，存在 endpoints.json（網址本來就會出現在
docs/ 的公開網頁裡，放進 repo 沒有差別；存起來是為了重建時不會漏掉某一章的網址）。
還沒有網址的章節不會輸出，避免把只存本機的版本放上線。

用法：
    python build_site.py                                            # 用 endpoints.json 裡的網址重建
    python build_site.py --endpoint ch02_syntax=https://script.google.com/macros/s/XXXX/exec
                                                                    # 設定（或更新）某一章的網址，存進 endpoints.json 再重建
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "docs"
EP_FILE = ROOT / "endpoints.json"
PAGES = [  # (quiz id＝endpoints.json 的 key, src, 輸出路徑, 首頁上顯示的名稱)
    ("ch01_morphology", "ch01_morphology/morphology_lab.src.html", "ch01_morphology/index.html", "Morphology"),
    # 構詞樹 10-10 從 ch03 改名 ch01-2（第三單元是別的內容）；quiz id 不改，Sheet 紀錄和學生瀏覽器裡的進度都綁著它
    ("ch03_morph_tree", "ch01-2_morph_tree/morph_tree.src.html", "ch01-2_morph_tree/index.html", "Morphology: word trees"),
    ("ch02_syntax", "ch02_syntax/tree_lab.src.html", "ch02_syntax/index.html", "Syntax: build the tree"),
    # 10-12 老師要求：學生寫詞組結構律和 lexicon（NLTK 格式），選哪棵樹對再論證
    # 12-14 老師要求：舊的拖移版句法樹（10-08 版本 718312d）重新上線給學生練習，跟選樹版並存。
    # quiz id 另取，記在句法那份 Sheet（後端 QUIZZES 要加 ch02_syntax_build），題號不會跟選樹版的 S1-01… 撞在一起
    ("ch02_syntax_build", "ch02-3_syntax_build/tree_build.src.html", "ch02-3_syntax_build/index.html", "Syntax: drag-and-drop tree practice"),
    ("ch02_cfg", "ch02-2_cfg/cfg_lab.src.html", "ch02-2_cfg/index.html", "Syntax: write a phrase structure grammar"),
    # 11-04 老師給的語音學 APP（claude.ai artifact）搬進來，接上跟其他頁一樣的成績 Sheet；題目和內容是老師版本，沒改
    ("ch03_phonetics", "ch03_phonetics/phonetics_lab.src.html", "ch03_phonetics/index.html", "Phonetics Lab"),
    # 12-14 老師的兩份音韻學 artifact 搬進來，共用一個 quiz id、一份 Sheet。Lab 有計分題（answers）；
    # Motion 九個互動站不計分，只記操作過程（trace）。兩頁的研究紀錄欄位見 DEPLOY.md 第 10、11 節
    ("ch04_phonology", "ch04_phonology/phonology_lab.src.html", "ch04_phonology/index.html", "Phonology Lab"),
    ("ch04_phonology", "ch04-2_phonology_motion/phonology_motion.src.html", "ch04-2_phonology_motion/index.html", "Phonology in Motion"),
]
MOVED = {"ch03_morph_tree": "ch01-2_morph_tree"}  # 舊網址 → 新網址，舊連結已經發給學生，留轉址頁

URL_RE = r"^https://script\.google\.com/macros/s/[^/]+/exec$"

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
"""


def wrap(src: str) -> str:
    # src 開頭是 <title>…<style>…</style>，其餘是 body 內容
    m = re.search(r"</style>\s*", src)
    head, body = src[: m.end()], src[m.end():]
    return HEAD + head + "</head>\n<body>\n" + body + "\n</body>\n</html>\n"


def check_backend(key, url):
    """問後端 action=config，確認這份 Sheet 的指令碼屬性 QUIZZES 有這一章。連不上只警告，不擋。"""
    import urllib.parse
    import urllib.request
    q = urllib.parse.urlencode({"callback": "cb", "data": json.dumps({"action": "config"})})
    try:
        with urllib.request.urlopen(f"{url}?{q}", timeout=20) as r:
            body = r.read().decode("utf-8", "replace")
        info = json.loads(body[body.index("(") + 1: body.rindex(")")])
    except Exception as e:  # noqa: BLE001
        print(f"警告：連不到 {key} 的後端，沒辦法確認設定（{e}）")
        return
    qs = info.get("quizzes")
    if qs is None:
        print(f"警告：{key} 的後端是舊版 Code.gs，請貼上 repo 裡的新版再部署新版本")
    elif key not in qs:
        raise SystemExit(f"{key} 的後端只收 {qs}。到那份 Sheet 的 Apps Script → 專案設定 → 指令碼屬性，把 QUIZZES 設成 {key}")
    else:
        print(f"{key} 的後端確認收這一章")
        if key == "ch02_syntax_build" and not info.get("trace"):
            print("警告：句法那份後端還是舊版 Code.gs，作答過程紀錄（trace 分頁）會先留在學生電腦，"
                  "跑 python clasp_deploy/deploy_clasp.py ch02_syntax 更新後才會送上來")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", action="append", default=[],
                    help="章節=Apps Script 網址，例如 ch02_syntax=https://script.google.com/macros/s/XXXX/exec；可以給好幾次")
    a = ap.parse_args()
    eps = json.loads(EP_FILE.read_text(encoding="utf-8")) if EP_FILE.exists() else {}
    keys = [p[0] for p in PAGES]
    for item in a.endpoint:
        if "=" not in item:
            raise SystemExit(f"請寫成 章節=網址，章節是 {', '.join(keys)} 其中之一：{item}")
        k, url = item.split("=", 1)
        k, url = k.strip(), url.strip()
        if k not in keys:
            raise SystemExit(f"沒有這個章節：{k}（可用的有 {', '.join(keys)}）")
        if not re.match(URL_RE, url):
            raise SystemExit(f"網址格式不對，應該長得像 https://script.google.com/macros/s/XXXX/exec ：{url}")
        eps[k] = url
    for item in a.endpoint:
        k, url = [x.strip() for x in item.split("=", 1)]
        check_backend(k, url)
    if a.endpoint:
        EP_FILE.write_text(json.dumps(eps, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"已更新 {EP_FILE.name}")

    SITE.mkdir(exist_ok=True)
    (SITE / ".nojekyll").write_text("", encoding="utf-8")   # 關掉 GitHub Pages 的 Jekyll
    links = []
    for key, src, out, label in PAGES:
        ep = eps.get(key, "")
        if not ep:
            print(f"略過 {key}：還沒有後端網址（建好 Sheet 後用 --endpoint {key}=網址）")
            if (SITE / out).exists():
                print(f"  注意：docs/{out} 是之前產生的舊檔，還在線上；要撤下就手動刪掉")
            continue
        html = (ROOT / src).read_text(encoding="utf-8")
        if "__ENDPOINT__" not in html:
            raise SystemExit(f"{src} 裡找不到 __ENDPOINT__")
        html = html.replace("__ENDPOINT__", ep)
        dst = SITE / out
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(wrap(html), encoding="utf-8")
        links.append(f'<li><a href="{out.rsplit("/", 1)[0]}/">{label}</a></li>')
        print(f"wrote {dst.relative_to(ROOT)}  →  {key} 的 Sheet")

    for old, new in MOVED.items():
        d = SITE / old
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(
            HEAD + f'<title>Moved</title>\n<meta http-equiv="refresh" content="0; url=../{new}/">\n'
            f'<script>location.replace("../{new}/"+location.search+location.hash)</script>\n'
            f'</head>\n<body><p>This page has moved to <a href="../{new}/">{new}</a>.</p></body>\n</html>\n',
            encoding="utf-8")
        print(f"wrote docs/{old}/index.html  →  轉到 {new}/")

    index = HEAD + """<title>Introduction to Linguistics: Practice</title>
<style>
body{margin:0;padding:0 16px;font-family:system-ui,sans-serif;background:#F2F4F7;color:#1B2230;line-height:1.7}
main{max-width:640px;margin:0 auto;padding-block:48px}
h1{font-size:28px;margin:0 0 16px}
a{color:#2F5BD3}
@media (prefers-color-scheme: dark){body{background:#12151C;color:#E6E9EF}a{color:#8FA8F7}}
</style>
</head>
<body><main><h1>Introduction to Linguistics: Practice</h1><ul>
""" + "\n".join(links) + "\n</ul></main></body></html>\n"
    (SITE / "index.html").write_text(index, encoding="utf-8")
    print("wrote docs/index.html")


if __name__ == "__main__":
    main()
