"""產生每個學號的存取代碼（12-14 加），跟 apps_script/Code.gs 的 accessCode_ 算法一樣。

密鑰不要寫進 repo（repo 是公開的，有密鑰就能算出每個人的代碼）。執行時用環境變數或互動輸入：

    python tools/make_codes.py 名單.txt                    # 會問密鑰（輸入時不顯示）
    ACCESS_SECRET=... python tools/make_codes.py 名單.txt  # 或從環境變數讀
    python tools/make_codes.py 名單.txt --new-secret        # 產生一串新密鑰並印出來，貼到五份 Sheet 的指令碼屬性 ACCESS_SECRET

名單.txt 每行一個學號（可以有逗號後面接姓名，例如 B13012345,王小明）。
輸出 codes.csv 存到 _output/private/（.gitignore 已排除），欄位：學號,姓名,代碼。
"""
import argparse
import getpass
import hashlib
import hmac
import os
import re
import secrets
import sys
from pathlib import Path

ABC = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"   # 跟 Code.gs 的 CODE_ABC 一樣
OUT = Path(__file__).resolve().parent.parent / "_output" / "private" / "codes.csv"


def code(secret: str, sid: str) -> str:
    d = hmac.new(secret.encode("utf-8"), sid.encode("utf-8"), hashlib.sha256).digest()
    return "".join(ABC[d[i] % len(ABC)] for i in range(6))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roster")
    ap.add_argument("--new-secret", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    if a.new_secret:
        secret = secrets.token_hex(24)
        print("新密鑰（貼到五份 Sheet 的 Apps Script → 專案設定 → 指令碼屬性 ACCESS_SECRET，不要存進 repo）：")
        print(secret)
    else:
        secret = os.environ.get("ACCESS_SECRET") or getpass.getpass("ACCESS_SECRET: ")
    if not secret:
        sys.exit("沒有密鑰")
    rows = []
    for line in Path(a.roster).read_text(encoding="utf-8-sig").splitlines():
        parts = [x.strip() for x in line.split(",")]
        sid = parts[0].upper()
        if not re.fullmatch(r"[A-Z][0-9]{8}", sid):
            continue
        rows.append((sid, parts[1] if len(parts) > 1 else "", code(secret, sid)))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("學號,姓名,代碼\n" + "".join(f"{s},{n},{c}\n" for s, n, c in rows), encoding="utf-8-sig")
    print(f"寫了 {len(rows)} 個學號的代碼到 {out}")


if __name__ == "__main__":
    main()
