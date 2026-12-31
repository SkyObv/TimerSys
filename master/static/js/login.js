(function () {
    const api = TimerSysApi;
    const LOGIN_PAGE = "/login/page";
    const HOME_PAGE = "/server/page";
    const messageBox = document.getElementById("message");

    function setMessage(text, type) {
        if (!text) {
            messageBox.className = "message";
            messageBox.textContent = "";
            return;
        }
        messageBox.className = "message show " + type;
        messageBox.textContent = text;
    }

    document.getElementById("login-form").addEventListener("submit", async function (event) {
        event.preventDefault();
        const btn = document.getElementById("login-submit");
        const username = document.getElementById("login-username").value.trim();
        const password = document.getElementById("login-password").value;
        setMessage("", "");
        btn.disabled = true;
        btn.textContent = btn.dataset.pending;
        try {
            const data = await api.request("/login/login", {
                method: "POST",
                body: JSON.stringify({ username: username, password: password }),
            });
            api.setToken(data.access_token);
            setMessage("登录成功，正在进入系统...", "ok");
            window.location.href = HOME_PAGE;
        } catch (err) {
            const hint = err.status === 403 ? "（账号已被停用，请联系管理员）" : "";
            setMessage(err.message + hint, "err");
            btn.disabled = false;
            btn.textContent = btn.dataset.text;
        }
    });

    (async function init() {
        if (!api.getToken()) return;
        try {
            await api.request("/login/me", { headers: api.authHeaders() });
            window.location.href = HOME_PAGE;
        } catch (err) {
            api.clearToken();
        }
    })();
})();