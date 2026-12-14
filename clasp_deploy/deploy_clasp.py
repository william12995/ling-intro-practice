"""用 clasp 把 apps_script/Code.gs 推到某一章的 Sheet，並更新到同一個部署（網址不變）。

每章一個資料夾 clasp_deploy/<quiz id>/：
  .clasp.json      clasp 的專案設定（scriptId、綁定的 Sheet）
  deployment.txt   網頁應用程式的部署 id，endpoints.json 裡的網址就是它
  src/             推送前由這支腳本重新產生（Code.gs、appsscript.json、config.gs），不進 git

    python clasp_deploy/deploy_clasp.py ch02_syntax

新的一章第一次建後端（Sheet 已經在 Drive 裡，用 Sheet 網址 /d/ 後面那段 id）：

    python clasp_deploy/deploy_clasp.py ch04_phonology --create <Sheet id>

會在那份 Sheet 底下建綁定的 Apps Script、推上 Code.gs、建網頁應用程式部署，把部署 id 寫進 deployment.txt，印出網址。

ch01_morphology 不走這裡：它的 clasp 設定是 repo 根目錄的 .clasp.json（rootDir=apps_script），
那份 Sheet 沒有 config.gs，靠 Code.gs 的預設值收 ch01。不要把別章的檔案放進 apps_script/，會被一起推到 ch01。
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "apps_script"


def main():
    args = sys.argv[1:]
    create = None
    if len(args) == 3 and args[1] == "--create":
        create = args[2]
    elif len(args) != 1:
        sys.exit("用法：python clasp_deploy/deploy_clasp.py <quiz id> [--create <Sheet id>]")
    quiz = args[0]
    d = HERE / quiz
    clasp = shutil.which("clasp") or "clasp"
    if create:
        if (d / "deployment.txt").exists():
            sys.exit(f"{d} 已經有 deployment.txt，這章建過了；更新後端不用 --create")
        d.mkdir(exist_ok=True)
        if (d / ".clasp.json").exists():
            print(f"{d / '.clasp.json'} 已經在了（上次建到一半），直接推程式、建部署")
        else:
            # clasp 會往上層資料夾找 .clasp.json，在 repo 裡建會撞到根目錄那份（ch01），所以到 repo 外的暫存資料夾建
            with tempfile.TemporaryDirectory() as tmp:
                subprocess.run([clasp, "create-script", "--title", f"{quiz} backend", "--parentId", create,
                                "--rootDir", "src"], check=True, cwd=tmp)
                made = Path(tmp) / ".clasp.json"
                if not made.exists():
                    sys.exit("clasp 沒有建出 .clasp.json，看上面 clasp 印的訊息")
                conf = json.loads(made.read_text(encoding="utf-8"))
            conf["rootDir"] = "src"
            (d / ".clasp.json").write_text(json.dumps(conf, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"已建 Apps Script（scriptId {conf.get('scriptId')}），設定存進 {d / '.clasp.json'}")
    if not (d / ".clasp.json").exists():
        sys.exit(f"{d} 沒有 .clasp.json，這章還沒用 clasp 建過")
    src = d / "src"
    if src.exists():
        shutil.rmtree(src)
    src.mkdir()
    for f in ("Code.gs", "appsscript.json"):
        shutil.copy(SRC / f, src / f)
    (src / "config.gs").write_text(
        "// 這份專案收哪一章（deploy_clasp.py 產生，不要手改）\n"
        f"var DEFAULT_QUIZZES = '{quiz}';\n", encoding="utf-8")
    run = lambda *a: subprocess.run([clasp, "-P", str(d), *a], check=True)
    run("push", "-f")
    if create:
        out = subprocess.run([clasp, "-P", str(d), "create-deployment", "-d", f"{quiz} web app"],
                             check=True, capture_output=True, text=True).stdout
        print(out)
        m = re.search(r"AKfy[\w-]+", out)
        if not m:
            sys.exit("找不到部署 id：到 Apps Script 編輯器的「部署 → 管理部署」複製，存進 "
                     f"{d / 'deployment.txt'}")
        (d / "deployment.txt").write_text(m.group(0) + "\n", encoding="utf-8")
        print(f"網址：https://script.google.com/macros/s/{m.group(0)}/exec")
        print("第一次要自己用瀏覽器開這個網址按授權，之後跑 build_site.py --endpoint")
        return
    dep = (d / "deployment.txt").read_text(encoding="utf-8").strip()
    run("update-deployment", dep, "-d", f"{quiz} update")
    print(f"已更新部署 {dep}，網址不變")


if __name__ == "__main__":
    main()
