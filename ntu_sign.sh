#!/bin/bash
# ============================================
# 台大帳號簽到退 — Shell 版本（純 curl）
# ============================================
#
# 使用方式：
#   ./ntu_sign.sh signout          # 簽退（含非處理公務）
#   ./ntu_sign.sh signin           # 簽到
#   ./ntu_sign.sh status           # 查詢狀態
#
# 注意：必須從台大校內有線網路執行！

# ===== 在這裡貼上你的 Cookie =====
COOKIE="ASP.NET_SessionId=xqqv2a55c5od3145o40edo55; intukeeplogin=Ask; intuseq=P1745; intutoken=63DEC78E4C774E6C0D8552A9721282EC"
# ==================================

URL="https://my.ntu.edu.tw/attend/ajax/signInR2.ashx"

api_call() {
    local data="$1"
    local desc="$2"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $desc"
    echo "  Data: $data"
    local resp
    resp=$(curl -s -X POST "$URL" \
        -H "Cookie: $COOKIE" \
        -H "Content-Type: application/x-www-form-urlencoded" \
        -H "Referer: https://my.ntu.edu.tw/attend/ssi.aspx" \
        -H "X-Requested-With: XMLHttpRequest" \
        -d "$data")
    echo "  Response: $resp"
    echo "---"
}

case "$1" in
    signin)
        echo "========== 簽到 =========="
        api_call "type=1" "簽到"
        ;;
    signout)
        echo "========== 簽退 =========="
        api_call "type=OTC&Agr=1" "非處理公務確認"
        api_call "type=6&t=2&otA=1" "簽退"
        ;;
    status)
        echo "========== 查詢狀態 =========="
        api_call "type=3" "查詢簽到時間"
        api_call "type=4&day=7" "查詢最近 7 天紀錄"
        ;;
    *)
        echo "用法: $0 {signin|signout|status}"
        echo "  signin   - 簽到"
        echo "  signout  - 簽退（含非處理公務確認）"
        echo "  status   - 查詢目前簽到退狀態"
        exit 1
        ;;
esac
