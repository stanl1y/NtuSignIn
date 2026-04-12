#!/usr/bin/env python3
"""
台大帳號簽到退 — 自動簽到/簽退腳本
===================================

使用方式：
  python ntu_sign.py signin          # 簽到
  python ntu_sign.py signout         # 簽退（含非處理公務確認）
  python ntu_sign.py signout --no-otc  # 簽退（不需非處理公務，正常時間內）
  python ntu_sign.py status          # 查詢目前簽到退狀態

Cookie 取得方式：
  1. 在瀏覽器登入 https://my.ntu.edu.tw/attend/ssi.aspx
  2. F12 → Network → 點任一請求 → Request Headers → 複製 Cookie 值
  3. 貼到下面的 COOKIES 變數，或用 --cookie 參數帶入

注意：必須從台大校內有線網路執行！
"""

import requests
import sys
import json
import argparse
from datetime import datetime


BASE_URL = "https://my.ntu.edu.tw/attend/ajax/signInR2.ashx"

# ===== 在這裡貼上你的 Cookie =====
COOKIES = "ASP.NET_SessionId=YOUR_SESSION_ID; intukeeplogin=Ask; intuseq=YOUR_SEQ; intutoken=YOUR_TOKEN"
# ==================================


def api_call(cookie_str, data, description):
    """發送 POST 請求到簽到退 API"""
    resp = requests.post(
        BASE_URL,
        data=data,
        headers={
            "Cookie": cookie_str,
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": "https://my.ntu.edu.tw/attend/ssi.aspx",
            "X-Requested-With": "XMLHttpRequest",
        },
    )

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {description}")
    print(f"  Status: {resp.status_code}")

    try:
        result = resp.json()
        print(f"  Response: {json.dumps(result, ensure_ascii=False, indent=2)}")
        return result
    except Exception:
        print(f"  Response: {resp.text[:200]}")
        return resp.text


def sign_in(cookie_str):
    """簽到"""
    print("=" * 40)
    print("執行簽到...")
    print("=" * 40)
    return api_call(cookie_str, {"type": "1"}, "簽到 (type=1)")


def sign_out(cookie_str, need_otc=True):
    """簽退（含非處理公務確認）"""
    print("=" * 40)
    print("執行簽退...")
    print("=" * 40)

    if need_otc:
        # Step 1: 確認超時為非處理公務
        api_call(cookie_str, {"type": "OTC", "Agr": "1"}, "非處理公務確認 (type=OTC, Agr=1)")

    # Step 2: 簽退
    result = api_call(
        cookie_str,
        {"type": "6", "t": "2", "otA": "1" if need_otc else "0"},
        "簽退 (type=6, t=2, otA={})".format("1" if need_otc else "0"),
    )

    return result


def check_status(cookie_str):
    """查詢目前簽到退狀態"""
    print("=" * 40)
    print("查詢簽到退狀態...")
    print("=" * 40)

    api_call(cookie_str, {"type": "3"}, "查詢簽到時間 (type=3)")
    api_call(cookie_str, {"type": "4", "day": "7"}, "查詢最近 7 天紀錄 (type=4, day=7)")


def main():
    parser = argparse.ArgumentParser(description="台大帳號簽到退自動化工具")
    parser.add_argument("action", choices=["signin", "signout", "status"], help="動作：signin / signout / status")
    parser.add_argument("--cookie", type=str, default=None, help="覆蓋預設的 Cookie 字串")
    parser.add_argument("--no-otc", action="store_true", help="簽退時不執行非處理公務確認（正常時間簽退用）")
    args = parser.parse_args()

    cookie_str = args.cookie if args.cookie else COOKIES

    if "YOUR_SESSION_ID" in cookie_str:
        print("錯誤：請先設定 Cookie！")
        print("方法 1：編輯腳本中的 COOKIES 變數")
        print('方法 2：用 --cookie "你的cookie" 參數')
        sys.exit(1)

    if args.action == "signin":
        sign_in(cookie_str)
    elif args.action == "signout":
        sign_out(cookie_str, need_otc=not args.no_otc)
    elif args.action == "status":
        check_status(cookie_str)


if __name__ == "__main__":
    main()
