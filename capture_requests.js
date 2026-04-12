// ============================================
// NTU 簽到退系統 — AJAX 請求攔截器
// 使用方式：在簽到退頁面按 F12 → Console → 貼上此程式碼 → Enter
// 然後依序點「非處理公務」和「簽退」按鈕
// 攔截到的請求會以表格形式顯示在 Console 中
// ============================================

(function() {
    const captured = [];
    const origXHR = XMLHttpRequest.prototype.open;
    const origSend = XMLHttpRequest.prototype.send;

    // 攔截 XMLHttpRequest.open
    XMLHttpRequest.prototype.open = function(method, url, ...args) {
        this._capturedMethod = method;
        this._capturedUrl = url;
        return origXHR.call(this, method, url, ...args);
    };

    // 攔截 XMLHttpRequest.send
    XMLHttpRequest.prototype.send = function(body) {
        const self = this;
        const entry = {
            method: this._capturedMethod,
            url: this._capturedUrl,
            requestBody: body,
            timestamp: new Date().toISOString()
        };

        this.addEventListener('load', function() {
            entry.status = self.status;
            entry.responseText = self.responseText;
            try {
                entry.responseJSON = JSON.parse(self.responseText);
            } catch(e) {}
            entry.responseHeaders = self.getAllResponseHeaders();
            captured.push(entry);

            console.log('%c[攔截到請求] ' + entry.method + ' ' + entry.url, 'color: #00ff00; font-weight: bold;');
            console.log('  請求 Body:', entry.requestBody);
            console.log('  回應 Status:', entry.status);
            console.log('  回應 Body:', entry.responseJSON || entry.responseText);
            console.log('---');
        });

        return origSend.call(this, body);
    };

    // 同時攔截 jQuery $.ajax
    if (window.jQuery) {
        const origAjax = jQuery.ajax;
        jQuery.ajax = function(opts) {
            console.log('%c[jQuery.ajax 攔截]', 'color: #ffff00; font-weight: bold;');
            console.log('  URL:', opts.url);
            console.log('  Method:', opts.type || 'GET');
            console.log('  Data:', JSON.stringify(opts.data));
            console.log('  DataType:', opts.dataType);
            return origAjax.apply(this, arguments);
        };
    }

    // 提供匯出功能
    window._getCaptured = function() {
        return JSON.stringify(captured, null, 2);
    };

    // 提供生成 curl 指令的功能
    window._getCurl = function() {
        const cookies = document.cookie;
        return captured
            .filter(e => e.url.includes('signInR2'))
            .map((e, i) => {
                const fullUrl = new URL(e.url, window.location.origin).href;
                return `# 請求 ${i+1}: ${e.requestBody}\ncurl -X ${e.method} '${fullUrl}' \\\n  -H 'Cookie: ${cookies}' \\\n  -H 'Content-Type: application/x-www-form-urlencoded' \\\n  -d '${e.requestBody}'\n`;
            })
            .join('\n');
    };

    console.log('%c=== NTU 簽到退 AJAX 攔截器已啟動 ===', 'color: #00ffff; font-size: 16px; font-weight: bold;');
    console.log('現在請依序點擊「非處理公務」和「簽退」按鈕');
    console.log('完成後輸入 _getCurl() 取得 curl 指令');
    console.log('或輸入 _getCaptured() 取得完整請求資料');
})();
