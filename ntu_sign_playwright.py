#!/usr/bin/env python3
"""
台大帳號簽到退 — Playwright 全自動版（含 SSO 登入）
====================================================

功能：
  - 自動開瀏覽器 → SSO 登入 → 簽到/簽退
  - 支援 headless 模式（適合 cron job / 無桌面 Ubuntu）
  - 自動保存登入狀態，下次執行免重新登入（直到 session 過期）

使用方式：
  python ntu_sign_playwright.py signin              # 簽到
  python ntu_sign_playwright.py signout             # 簽退（含非處理公務確認）
  python ntu_sign_playwright.py signout --no-otc    # 簽退（正常時間，不需非處理公務）
  python ntu_sign_playwright.py status              # 查詢狀態

帳密設定（三選一，優先順序由高到低）：
  1. .env 檔案（推薦）— 在腳本同目錄建立 .env：
     NTU_USERNAME=你的計中帳號
     NTU_PASSWORD=你的密碼
  2. 環境變數 export
  3. 執行時互動輸入

首次使用：
  pip install playwright python-dotenv
  playwright install chromium

注意：必須從台大校內有線網路執行！
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

# 載入 .env 檔案（如果存在）
try:
    from dotenv import load_dotenv
    # 從腳本所在目錄載入 .env
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    # python-dotenv 沒裝也沒關係，會 fallback 到環境變數或互動輸入
    pass


# ====== 設定區 ======

# 帳密來源優先順序：.env → 環境變數 → 互動輸入
NTU_USERNAME = os.environ.get("NTU_USERNAME", "")
NTU_PASSWORD = os.environ.get("NTU_PASSWORD", "")

# 頁面 URL
SSI_URL = "https://my.ntu.edu.tw/attend/ssi.aspx"
API_URL = "https://my.ntu.edu.tw/attend/ajax/signInR2.ashx"

# 登入狀態儲存路徑（避免每次重新登入）
STATE_DIR = Path(__file__).parent / ".ntu_auth_state"

# ==================


def ensure_credentials():
    """確保有帳密可用"""
    global NTU_USERNAME, NTU_PASSWORD
    if not NTU_USERNAME:
        NTU_USERNAME = input("請輸入計中帳號: ")
    if not NTU_PASSWORD:
        import getpass
        NTU_PASSWORD = getpass.getpass("請輸入密碼: ")


def handle_sso_login(page, timeout=30000):
    """
    處理 NTU SSO 登入流程。
    台大 SSO 可能有多種登入頁面格式，這裡做通用偵測。
    """
    print("[SSO] 偵測登入頁面...")
    page.wait_for_load_state("domcontentloaded", timeout=timeout)
    current_url = page.url.lower()

    # 如果已經在簽到退頁面，不需要登入
    if "attend/ssi.aspx" in current_url and "login" not in current_url:
        print("[SSO] 已登入，無需重新認證")
        return True

    print(f"[SSO] 目前在登入頁: {page.url}")

    # 策略：嘗試多種可能的 selector 來找到帳號/密碼欄位
    username_selectors = [
        'input[name="UserName"]',
        'input[id="UserName"]',
        'input[name="username"]',
        'input[id="username"]',
        'input[name="user"]',
        'input[name="uid"]',
        'input[name="id"]',
        'input[type="text"][name*="user" i]',
        'input[type="text"][name*="name" i]',
        'input[type="text"][name*="account" i]',
        'input[type="text"]:first-of-type',
        'input[type="email"]',
    ]

    password_selectors = [
        'input[name="Password"]',
        'input[id="Password"]',
        'input[name="password"]',
        'input[id="password"]',
        'input[name="passwd"]',
        'input[name="pwd"]',
        'input[type="password"]',
    ]

    submit_selectors = [
        'input[type="submit"]',
        'button[type="submit"]',
        'button:has-text("登入")',
        'button:has-text("Login")',
        'input[value="登入"]',
        'input[value="Login"]',
        '#loginbtn',
        '.btn-primary[type="submit"]',
    ]

    # 找帳號欄位
    username_field = None
    for sel in username_selectors:
        try:
            el = page.query_selector(sel)
            if el and el.is_visible():
                username_field = sel
                break
        except Exception:
            continue

    # 找密碼欄位
    password_field = None
    for sel in password_selectors:
        try:
            el = page.query_selector(sel)
            if el and el.is_visible():
                password_field = sel
                break
        except Exception:
            continue

    if not username_field or not password_field:
        print("[SSO] 錯誤：無法找到帳號或密碼欄位")
        print(f"  找到帳號欄位: {username_field}")
        print(f"  找到密碼欄位: {password_field}")
        # 截圖供 debug
        page.screenshot(path=str(STATE_DIR / "login_page_debug.png"))
        print(f"  已截圖至 {STATE_DIR / 'login_page_debug.png'}")
        return False

    # 填入帳密
    print(f"[SSO] 填入帳號 ({username_field})...")
    page.fill(username_field, NTU_USERNAME)
    print(f"[SSO] 填入密碼 ({password_field})...")
    page.fill(password_field, NTU_PASSWORD)

    # 點登入按鈕
    submit_btn = None
    for sel in submit_selectors:
        try:
            el = page.query_selector(sel)
            if el and el.is_visible():
                submit_btn = sel
                break
        except Exception:
            continue

    if submit_btn:
        print(f"[SSO] 點擊登入按鈕 ({submit_btn})...")
        page.click(submit_btn)
    else:
        print("[SSO] 找不到登入按鈕，嘗試 Enter 鍵...")
        page.press(password_field, "Enter")

    # 等待跳轉回簽到退頁面
    try:
        page.wait_for_url("**/attend/ssi.aspx*", timeout=15000)
        print("[SSO] 登入成功！")
        return True
    except PlaywrightTimeout:
        # 可能有多重跳轉或二次確認
        current = page.url
        print(f"[SSO] 跳轉後的頁面: {current}")
        if "attend/ssi.aspx" in current.lower():
            print("[SSO] 登入成功！")
            return True
        else:
            print("[SSO] 登入可能失敗，請檢查帳密是否正確")
            page.screenshot(path=str(STATE_DIR / "login_failed_debug.png"))
            print(f"  已截圖至 {STATE_DIR / 'login_failed_debug.png'}")
            return False


def api_call_via_page(page, data: dict, description: str):
    """
    透過瀏覽器頁面的 JavaScript context 直接打 AJAX API。
    這樣不需要手動管理 cookie，瀏覽器自動帶。
    """
    # 用 page.evaluate 執行 jQuery AJAX（頁面已載入 jQuery）
    # 確保 jQuery 已載入
    try:
        page.wait_for_function("() => typeof $ !== 'undefined'", timeout=5000)
    except PlaywrightTimeout:
        print(f"  [Warning] jQuery 未載入，嘗試重新導航...")
        page.goto(SSI_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_load_state("networkidle", timeout=10000)
        page.wait_for_function("() => typeof $ !== 'undefined'", timeout=5000)

    js_code = """
    async (data) => {
        return new Promise((resolve, reject) => {
            $.ajax({
                type: "POST",
                url: "ajax/signInR2.ashx",
                data: data,
                dataType: "json",
                cache: false,
                success: function(r) { resolve(JSON.stringify(r)); },
                error: function(xhr, status, err) {
                    resolve(JSON.stringify({
                        error: true,
                        status: xhr.status,
                        statusText: status,
                        message: err
                    }));
                }
            });
        });
    }
    """
    print(f"\n[API] {description}")
    print(f"  Data: {data}")
    try:
        result = page.evaluate(js_code, data)
        parsed = json.loads(result) if result else None
        print(f"  Response: {json.dumps(parsed, ensure_ascii=False, indent=2) if parsed else result}")
        return parsed
    except Exception as e:
        print(f"  Error: {e}")
        return None


def do_sign_in(page):
    """簽到 — 直接點擊頁面上的簽到按鈕"""
    print("\n" + "=" * 50)
    print("執行簽到")
    print("=" * 50)

    debug_dir = STATE_DIR
    debug_dir.mkdir(exist_ok=True)

    # 截圖：簽到前
    page.screenshot(path=str(debug_dir / "before_signin.png"), full_page=True)
    print(f"[Debug] 簽到前截圖: {debug_dir / 'before_signin.png'}")
    print(f"[Debug] 目前 URL: {page.url}")

    # 點擊簽到按鈕
    btn = page.query_selector("#btSign")
    if not btn:
        print("[Error] 找不到簽到按鈕 #btSign")
        return None

    print("[Action] 點擊簽到按鈕 #btSign...")
    btn.click()

    # 等待頁面回應（簽到時間欄位出現值）
    try:
        page.wait_for_function(
            '() => document.querySelector("#signs") && document.querySelector("#signs").innerText.trim() !== ""',
            timeout=10000,
        )
        sign_time = page.evaluate('() => document.querySelector("#signs").innerText')
        print(f"[Success] 簽到時間: {sign_time}")
    except PlaywrightTimeout:
        print("[Warning] 等待簽到時間更新超時，檢查頁面狀態...")

    # 截圖：簽到後
    time.sleep(1)
    page.screenshot(path=str(debug_dir / "after_signin.png"), full_page=True)
    print(f"[Debug] 簽到後截圖: {debug_dir / 'after_signin.png'}")

    # 讀取簽到/簽退時間
    status = page.evaluate("""() => ({
        signIn: (document.querySelector("#signs") || {}).innerText || "",
        signOut: (document.querySelector("#signe") || {}).innerText || "",
    })""")
    print(f"[Status] 簽到: {status['signIn']}, 簽退: {status['signOut']}")

    return status


def do_sign_out(page, need_otc=True):
    """簽退"""
    print("\n" + "=" * 50)
    print("執行簽退" + ("（含非處理公務確認）" if need_otc else ""))
    print("=" * 50)

    if need_otc:
        api_call_via_page(page, {"type": "OTC", "Agr": "1"}, "非處理公務確認 (type=OTC, Agr=1)")
        time.sleep(0.5)

    result = api_call_via_page(
        page,
        {"type": "6", "t": "2", "otA": "1" if need_otc else "0"},
        f"簽退 (type=6, t=2, otA={'1' if need_otc else '0'})"
    )
    return result


def do_status(page):
    """查詢狀態"""
    print("\n" + "=" * 50)
    print("查詢簽到退狀態")
    print("=" * 50)
    api_call_via_page(page, {"type": "3"}, "查詢簽到時間 (type=3)")
    api_call_via_page(page, {"type": "4", "day": "7"}, "查詢最近 7 天紀錄 (type=4, day=7)")


def main():
    parser = argparse.ArgumentParser(
        description="台大帳號簽到退 — Playwright 全自動版",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例：
  %(prog)s signin                  # 簽到
  %(prog)s signout                 # 簽退（含非處理公務）
  %(prog)s signout --no-otc        # 簽退（正常時間）
  %(prog)s status                  # 查詢狀態
  %(prog)s signin --headed         # 用有頭瀏覽器（debug 用）
        """
    )
    parser.add_argument("action", choices=["signin", "signout", "status"])
    parser.add_argument("--no-otc", action="store_true", help="簽退時不確認非處理公務")
    parser.add_argument("--headed", action="store_true", help="顯示瀏覽器視窗（debug 用）")
    parser.add_argument("--no-save-state", action="store_true", help="不保存登入狀態")
    args = parser.parse_args()

    ensure_credentials()

    # 建立狀態儲存目錄
    STATE_DIR.mkdir(exist_ok=True)
    state_file = STATE_DIR / "state.json"
    use_state = not args.no_save_state

    headless = not args.headed

    with sync_playwright() as p:
        # 啟動瀏覽器
        browser = p.chromium.launch(
            headless=headless,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
            ]
        )

        # 載入或建立 context（含登入狀態）
        if use_state and state_file.exists():
            print("[Browser] 載入已保存的登入狀態...")
            context = browser.new_context(storage_state=str(state_file))
        else:
            context = browser.new_context()

        page = context.new_page()

        # 導航到簽到退頁面
        print(f"[Browser] 導航至 {SSI_URL}...")
        try:
            page.goto(SSI_URL, wait_until="domcontentloaded", timeout=30000)
        except PlaywrightTimeout:
            print("[Browser] 頁面載入超時，嘗試繼續...")

        # 處理 SSO 登入（如需要）
        if "attend/ssi.aspx" not in page.url.lower() or "login" in page.url.lower():
            if not handle_sso_login(page):
                print("\n登入失敗，請檢查帳號密碼。")
                browser.close()
                sys.exit(1)

        # 確認已在簽到退頁面
        page.wait_for_load_state("networkidle", timeout=10000)

        # 檢查頁面是否有你的名字（確認已登入）
        try:
            page.wait_for_selector("#btSign, #btSign2", timeout=5000)
            print("[Browser] 已確認在簽到退頁面")
        except PlaywrightTimeout:
            # 可能 session 過期，重新登入
            print("[Browser] Session 可能已過期，嘗試重新登入...")
            page.goto(SSI_URL + "?type=login", wait_until="domcontentloaded", timeout=30000)
            if not handle_sso_login(page):
                print("\n登入失敗。")
                browser.close()
                sys.exit(1)
            # SSO 登入後可能停在中繼頁面，重新導航到簽到退頁面
            if "type=login" in page.url or "sess=" in page.url:
                print("[Browser] 重新導航至簽到退頁面...")
                page.goto(SSI_URL, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_load_state("networkidle", timeout=10000)

        # 保存登入狀態
        if use_state:
            context.storage_state(path=str(state_file))
            print(f"[Browser] 登入狀態已保存至 {state_file}")

        # 執行動作
        if args.action == "signin":
            do_sign_in(page)
        elif args.action == "signout":
            do_sign_out(page, need_otc=not args.no_otc)
        elif args.action == "status":
            do_status(page)

        # 再次保存狀態（操作後 cookie 可能有更新）
        if use_state:
            context.storage_state(path=str(state_file))

        time.sleep(1)
        browser.close()

    print("\n完成！")


if __name__ == "__main__":
    main()
