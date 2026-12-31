(function () {
    const api = TimerSysApi;
    const LOGIN_PAGE = "/login/page";

    // 后端接口就绪后，把 PLACEHOLDER 换成真实请求结果即可，渲染逻辑无需改动
    const PLACEHOLDER = {
        self: {
            state: "unknown",
            text: "待接入",
            hostname: "-",
            platform: "-",
            uptime: "-",
            started: "-",
        },
        master: {
            state: "unknown",
            text: "待接入",
            address: "-",
            uptime: "-",
            version: "-",
            heartbeat: "-",
        },
        executors: [],
    };

    const STATE_TEXT = {
        online: "在线",
        offline: "离线",
        unknown: "待接入",
    };

    function setStatus(badgeId, state) {
        const el = document.getElementById(badgeId);
        if (!el) return;
        el.className = "status status-" + state;
        el.innerHTML = '<i class="status-dot"></i>' + (STATE_TEXT[state] || STATE_TEXT.unknown);
    }

    function setText(elementId, text) {
        const el = document.getElementById(elementId);
        if (el) el.textContent = text === null || text === undefined || text === "" ? "-" : text;
    }

    function renderSelf(data) {
        setStatus("self-state", data.state);
        setText("self-hostname", data.hostname);
        setText("self-platform", data.platform);
        setText("self-uptime", data.uptime);
        setText("self-started", data.started);
    }

    function renderMaster(data) {
        setStatus("master-state", data.state);
        setText("master-address", data.address);
        setText("master-uptime", data.uptime);
        setText("master-version", data.version);
        setText("master-heartbeat", data.heartbeat);
    }

    function renderExecutors(list) {
        const table = document.getElementById("executor-table");
        const empty = document.getElementById("executor-empty");
        const body = document.getElementById("executor-body");
        setText("executor-count", list.length + " 台");

        if (!list.length) {
            table.hidden = true;
            empty.hidden = false;
            body.innerHTML = "";
            return;
        }

        table.hidden = false;
        empty.hidden = true;
        body.innerHTML = list.map(function (item) {
            const state = item.state || "unknown";
            return "<tr>" +
                "<td>" + (item.name || "-") + "</td>" +
                "<td>" + (item.address || "-") + "</td>" +
                '<td><span class="status status-' + state + '"><i class="status-dot"></i>' +
                    (STATE_TEXT[state] || STATE_TEXT.unknown) + "</span></td>" +
                "<td>" + (item.task || "空闲") + "</td>" +
                "<td>" + (item.heartbeat || "-") + "</td>" +
                "</tr>";
        }).join("");
    }

    function renderNav(user) {
        setText("nav-avatar", user.username.slice(0, 1).toUpperCase());
        setText("nav-username", user.username);
        const roleEl = document.getElementById("nav-role");
        if (roleEl) {
            roleEl.textContent = user.role === "admin" ? "管理员" : "普通用户";
            roleEl.className = "badge " + user.role;
        }
    }

    function goLogin() {
        api.clearToken();
        window.location.href = LOGIN_PAGE;
    }

    document.getElementById("logout-btn").addEventListener("click", function () {
        goLogin();
    });

    (async function bootstrap() {
        if (!api.getToken()) {
            goLogin();
            return;
        }
        try {
            const user = await api.request("/login/me", { headers: api.authHeaders() });
            renderNav(user);
        } catch (err) {
            goLogin();
            return;
        }

        renderSelf(PLACEHOLDER.self);
        renderMaster(PLACEHOLDER.master);
        renderExecutors(PLACEHOLDER.executors);
    })();
})();