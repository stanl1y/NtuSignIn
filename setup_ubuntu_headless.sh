#!/bin/bash
# ============================================
# 台大簽到退自動化 — Ubuntu Headless 環境安裝腳本
# ============================================
#
# 適用：Ubuntu 20.04 / 22.04 / 24.04（含無桌面 server 版）
# 前提：已安裝 Python 3.8+
#
# 使用方式：
#   chmod +x setup_ubuntu_headless.sh
#   ./setup_ubuntu_headless.sh

set -e

echo "===== [1/4] 安裝系統依賴 ====="
sudo apt-get update
sudo apt-get install -y \
    python3 python3-pip python3-venv \
    libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 \
    libcups2 libdrm2 libdbus-1-3 libxkbcommon0 \
    libxcomposite1 libxdamage1 libxrandr2 libgbm1 \
    libpango-1.0-0 libcairo2 libasound2 libxshmfence1 \
    fonts-noto-cjk  # 中文字型，截圖時需要

echo ""
echo "===== [2/4] 建立 Python 虛擬環境 ====="
python3 -m venv ~/ntu-sign-env
source ~/ntu-sign-env/bin/activate

echo ""
echo "===== [3/4] 安裝 Python 套件 ====="
pip install --upgrade pip
pip install playwright python-dotenv requests

echo ""
echo "===== [4/4] 安裝 Chromium 瀏覽器 ====="
playwright install chromium
# 安裝 Playwright 所需的系統依賴
playwright install-deps chromium

echo ""
echo "===== 安裝完成！ ====="
echo ""
echo "使用方式："
echo "  1. 建立 .env 檔案："
echo '     cp .env.example .env'
echo '     nano .env   # 填入你的計中帳號和密碼'
echo ""
echo "  2. 執行："
echo "     source ~/ntu-sign-env/bin/activate"
echo "     python ntu_sign_playwright.py signin    # 簽到"
echo "     python ntu_sign_playwright.py signout   # 簽退"
echo ""
echo "設定 cron job 自動簽到簽退："
echo "  crontab -e"
echo "  # 每天 08:00 自動簽到（.env 需放在 ~/ntu-sign/ 目錄）"
echo '  0 8 * * 1-5 cd ~/ntu-sign && ~/ntu-sign-env/bin/python ntu_sign_playwright.py signin >> ~/ntu-sign.log 2>&1'
echo "  # 每天 17:00 自動簽退"
echo '  0 17 * * 1-5 cd ~/ntu-sign && ~/ntu-sign-env/bin/python ntu_sign_playwright.py signout >> ~/ntu-sign.log 2>&1'
