const TimerSysApi = (() => {
    const TOKEN_KEY = "timersys_token";

    function detailToText(detail) {
        if (!detail) return "请求失败";
        if (typeof detail === "string") return detail;
        if (Array.isArray(detail)) {
            return detail.map(item => {
                const field = item.loc ? item.loc[item.loc.length - 1] : "";
                return field ? `${field}: ${item.msg}` : item.msg;
            }).join("；");
        }
        return "请求失败";
    }

    async function request(path, options = {}) {
        const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
        const res = await fetch(path, { ...options, headers });
        let data = {};
        try { data = await res.json(); } catch (e) { /* 空响应体 */ }
        if (!res.ok) {
            const err = new Error(detailToText(data.detail));
            err.status = res.status;
            throw err;
        }
        return data;
    }

    function getToken() {
        return localStorage.getItem(TOKEN_KEY);
    }

    function setToken(token) {
        localStorage.setItem(TOKEN_KEY, token);
    }

    function clearToken() {
        localStorage.removeItem(TOKEN_KEY);
    }

    function authHeaders() {
        const token = getToken();
        return token ? { Authorization: "Bearer " + token } : {};
    }

    function formatTime(value) {
        if (!value) return "-";
        const d = new Date(value);
        if (isNaN(d.getTime())) return value;
        const pad = n => String(n).padStart(2, "0");
        return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} `
            + `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    }

    return { request, getToken, setToken, clearToken, authHeaders, formatTime };
})();