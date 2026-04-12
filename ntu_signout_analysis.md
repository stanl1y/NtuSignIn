# 台大帳號簽到退系統 — Command Line 可行性分析

## 結論：✅ 可以用 command line 打簽退

簽到退系統的核心是 **jQuery AJAX POST** 呼叫（不是 ASP.NET PostBack），所有操作打同一個端點，用 `curl` 或 Python `requests` 完全可行。

---

## API 端點

```
POST https://my.ntu.edu.tw/mattend/ajax/signInR2.ashx
```

## API 參數對照表（已驗證）

| type 值 | 功能 | 額外參數 |
|---------|------|---------|
| `OTC`   | **非處理公務確認** | `Agr=1`（確認）/ `Agr=0`（重置） |
| `6`     | **簽退 (Sign Out)** | `t=2`, `otA=1`（非處理公務已確認） |
| `1`     | **簽到 (Sign In)** | — |
| `3`     | 查詢簽到時間 | — |
| `4`     | 查詢簽到退紀錄 | `day=7`（最近 7 天） |
| `5`     | 查詢異常紀錄 | — |
| `2`     | 取得登入/狀態資訊 | — |

---

## 實測抓到的完整簽退流程（6 個請求）

點「非處理公務」→「簽退」後，瀏覽器實際發出的請求序列：

```
① POST type=OTC&Agr=1       ← 確認超時為非處理公務
② POST type=4&day=7         ← 重新載入紀錄（UI 更新）
③ POST type=6&t=2&otA=1     ← ★ 實際簽退 ★
④ POST type=OTC&Agr=0       ← 重置 OTC 狀態
⑤ POST type=3               ← 重新取得簽到時間（UI 更新）
⑥ POST type=4&day=7         ← 重新載入紀錄（UI 更新）
```

其中 **只有 ① 和 ③ 是必要的**，其餘是前端 UI 刷新用的。

---

## 最精簡的 curl 指令

### 簽退（超時、非處理公務情境）

```bash
# Step 1: 確認超時為非處理公務
curl -X POST 'https://my.ntu.edu.tw/mattend/ajax/signInR2.ashx' \
  -H 'Cookie: YOUR_SESSION_COOKIES' \
  -d 'type=OTC&Agr=1'

# Step 2: 簽退
curl -X POST 'https://my.ntu.edu.tw/mattend/ajax/signInR2.ashx' \
  -H 'Cookie: YOUR_SESSION_COOKIES' \
  -d 'type=6&t=2&otA=1'
```

### 簽到

```bash
curl -X POST 'https://my.ntu.edu.tw/mattend/ajax/signInR2.ashx' \
  -H 'Cookie: YOUR_SESSION_COOKIES' \
  -d 'type=1'
```

### 參數說明
- `type=6` → 簽退動作
- `t=2` → sign out（`t=1` 為 sign in）
- `otA=1` → 超時部分已確認為非處理公務（`otA=0` 表示未確認）

---

## 認證：如何取得 Cookie

Cookie 是 **httpOnly** 的（所以 `document.cookie` 讀不到），你需要從 DevTools 取得：

### 方法一：DevTools 手動複製
1. F12 → Network tab → 點任何一個 `signInR2.ashx` 請求
2. 在 Request Headers 裡找 `Cookie:` 那行
3. 完整複製（通常包含 `ASP.NET_SessionId` 和 SSO token）

### 方法二：DevTools → Application → Cookies
1. F12 → Application tab → Cookies → `https://my.ntu.edu.tw`
2. 記下所有 cookie 的 name=value

---

## 網路限制

⚠️ 頁面規則須知明確寫著：
- 必須在**台大校園網域內的實體網路 IP**
- **不允許**用無線網路（Wi-Fi、手機）簽到退
- 簽到退不實，經查證依規定論處

所以 curl 請求也必須從**台大校內有線網路**的機器發出。

---

## 完整自動化 Python 腳本

```python
#!/usr/bin/env python3
"""
台大帳號簽到退 — 自動簽退腳本
使用前請從瀏覽器 DevTools 取得 cookie 字串
必須從台大校內有線網路執行
"""

import requests
import sys

BASE_URL = "https://my.ntu.edu.tw/mattend/ajax/signInR2.ashx"

# === 在這裡貼上你的 cookie ===
COOKIES = "YOUR_COOKIE_STRING_HERE"
# 從 DevTools → Network → 任一請求 → Request Headers → Cookie 複製

def make_request(data, description):
    """發送 POST 請求到簽到退 API"""
    resp = requests.post(
        BASE_URL,
        data=data,
        headers={"Cookie": COOKIES}
    )
    print(f"[{description}] Status: {resp.status_code}, Response: {resp.text}")
    return resp

def sign_in():
    """簽到"""
    make_request({"type": "1"}, "簽到")

def sign_out(need_otc=True):
    """簽退（含非處理公務確認）"""
    if need_otc:
        make_request({"type": "OTC", "Agr": "1"}, "非處理公務確認")
    make_request({"type": "6", "t": "2", "otA": "1"}, "簽退")

def check_status():
    """查詢目前簽到退狀態"""
    make_request({"type": "3"}, "查詢簽到時間")
    make_request({"type": "4", "day": "7"}, "查詢最近 7 天紀錄")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python ntu_sign.py [signin|signout|status]")
        sys.exit(1)

    action = sys.argv[1].lower()
    if action == "signin":
        sign_in()
    elif action == "signout":
        sign_out()
    elif action == "status":
        check_status()
    else:
        print(f"未知動作: {action}")
```

---

## 進階：用 Playwright 自動登入 + 簽退

如果你想完全自動化（包含 SSO 登入），可以用 Playwright 操作真實瀏覽器：

```python
#!/usr/bin/env python3
"""用 Playwright 完全自動化簽退（含 SSO 登入）"""

from playwright.sync_api import sync_playwright
import time

NTU_ID = "YOUR_NTU_ID"
NTU_PW = "YOUR_NTU_PASSWORD"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)  # headless=True 可無頭執行
    page = browser.new_page()

    # 1. 前往簽到退頁面（會 redirect 到 SSO 登入）
    page.goto("https://my.ntu.edu.tw/mattend/ssi.aspx")
    page.wait_for_load_state("networkidle")

    # 2. 如果被 redirect 到 SSO 登入頁
    if "login" in page.url.lower() or "sso" in page.url.lower():
        page.fill('input[name="UserName"], input[id="UserName"]', NTU_ID)
        page.fill('input[name="Password"], input[id="Password"]', NTU_PW)
        page.click('input[type="submit"], button[type="submit"]')
        page.wait_for_load_state("networkidle")

    # 3. 點「非處理公務」
    page.click("#btOtAgr")
    time.sleep(1)

    # 4. 點「簽退」
    page.click("#btSign2")
    time.sleep(2)

    print("簽退完成！")
    browser.close()
```

> 注意：Playwright 方案需要根據實際 SSO 登入頁面的 input name 調整 selector。
