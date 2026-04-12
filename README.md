# 台大帳號簽到退 — 自動化工具

## 有三個版本可選

| 版本 | 檔案 | 適用場景 |
|------|------|---------|
| **Shell (curl)** | `ntu_sign.sh` | 最簡單，但需要手動更新 cookie |
| **Python (requests)** | `ntu_sign.py` | 輕量，需手動更新 cookie |
| **Playwright** | `ntu_sign_playwright.py` | **推薦！** 自動登入 SSO，免手動管 cookie |

## 新機器完整安裝

```bash
git clone git@github.com:stanl1y/NtuSignIn.git
cd NtuSignIn
conda create -n ntu_signin python=3.12 -y
conda activate ntu_signin
pip install -r requirements.txt
playwright install chromium
playwright install-deps chromium   # Ubuntu system libs
cp .env.example .env && nano .env  # fill in credentials
crontab crontab.txt                # restore cron schedule
```

## 快速開始（Playwright 版）

```bash
# 1. 簽到
python ntu_sign_playwright.py signin

# 2. 簽退（含非處理公務確認）
python ntu_sign_playwright.py signout

# 3. 查詢狀態
python ntu_sign_playwright.py status
```

帳密來源優先順序：`.env` 檔案 → 環境變數 `export` → 執行時互動輸入。

## Headless Ubuntu Server 安裝

```bash
cd ~/project/ntu_signin
chmod +x setup_ubuntu_headless.sh
./setup_ubuntu_headless.sh
```

這個安裝腳本會：
- 安裝 Chromium 和系統依賴（含中文字型）
- 安裝 Playwright

## Cron Job 設定（自動排程）

```bash
crontab -e

# 週一到週五 08:00 自動簽到（帳密從 ~/project/ntu_signin/.env 讀取）
0 8 * * 1-5 cd ~/project/ntu_signin && ~/miniconda3/envs/ntu_signin/bin/python ntu_sign_playwright.py signin >> ~/ntu-sign.log 2>&1

# 週一到週五 17:00 自動簽退
0 17 * * 1-5 cd ~/project/ntu_signin && ~/miniconda3/envs/ntu_signin/bin/python ntu_sign_playwright.py signout >> ~/ntu-sign.log 2>&1
```

有了 `.env`，cron job 不需要在指令中暴露帳密。

## 注意事項

- 必須從**台大校內有線網路**執行
- 不可用 Wi-Fi 或行動網路
- 首次執行會走 SSO 登入流程，之後會自動保存登入狀態
- Session 過期時會自動重新登入
- 如果 SSO 登入頁面改版，可能需要調整 `handle_sso_login()` 中的 selector

## API 端點參考

所有操作都打同一個端點：`POST https://my.ntu.edu.tw/mattend/ajax/signInR2.ashx`

| type 值 | 功能 | 額外參數 |
|---------|------|---------|
| `1` | 簽到 | — |
| `6` | 簽退 | `t=2`, `otA=1`(非處理公務) / `otA=0` |
| `OTC` | 非處理公務確認 | `Agr=1`(確認) / `Agr=0`(重置) |
| `3` | 查詢簽到時間 | — |
| `4` | 查詢紀錄 | `day=7` |
