(function () {
    const api = TimerSysApi;
    const LOGIN_PAGE = "/login/page";
    const OVERVIEW_API = "/machine/overview";
    const RUNTIME_API = "/machine/runtime";
    const MACHINE_KEY_API = "/machine/key";
    const POLL_INTERVAL = 10000;                                               // 本机性能轮询间隔（毫秒），与后端采样间隔 10 秒对齐

    let pollTimer = null;                                                      // 轮询定时器句柄
    let pollBusy = false;                                                      // 上一次请求未返回时跳过本轮，避免请求堆叠
    let machineKey = "";                                                       // 机器密钥，页面打开时取一次，轮询不再查库
    let machineKeyHeader = "X-Machine-Key";                                    // 密钥请求头名称，由服务端下发

    const STATE_TEXT = {
         online: "在线",
        busy: "繁忙",
        offline: "离线",
        unknown: "未知",
    };

    function byId(elementId) {
        return document.getElementById(elementId);
    }

    function setText(elementId, text) {
        const el = byId(elementId);
        if (!el) return;
        el.textContent = text === null || text === undefined || text === "" ? "-" : text;
    }

    function escapeHtml(value) {
        return String(value === null || value === undefined ? "-" : value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
    }

    function setStatus(badgeId, state) {
        const el = byId(badgeId);
        if (!el) return;
        el.className = "status status-" + state;
        el.innerHTML = '<i class="status-dot"></i>' + (STATE_TEXT[state] || STATE_TEXT.unknown);
    }

    function formatDuration(seconds) {
        if (seconds === null || seconds === undefined) return "-";
        let rest = Math.max(Math.floor(seconds), 0);
        const day = Math.floor(rest / 86400);
        rest %= 86400;
        const hour = Math.floor(rest / 3600);
        rest %= 3600;
        const minute = Math.floor(rest / 60);
        const second = rest % 60;
        if (day) return day + " 天 " + hour + " 小时";
        if (hour) return hour + " 小时 " + minute + " 分";
        if (minute) return minute + " 分 " + second + " 秒";
        return second + " 秒";
    }

    function clockText(date) {
        const d = date instanceof Date && !isNaN(date.getTime()) ? date : new Date();
        const pad = n => String(n).padStart(2, "0");
        return pad(d.getHours()) + ":" + pad(d.getMinutes()) + ":" + pad(d.getSeconds());
    }

    function renderKpi(data) {
        const executors = data.executors || [];
        const masterOnline = data.master.state === "online";
        const onlineExecutors = executors.filter(
            item => item.state === "online" || item.state === "busy"
        ).length;
        const busyExecutors = executors.filter(item => item.state === "busy").length;

        setText("kpi-online", (masterOnline ? 1 : 0) + onlineExecutors + " / " + (executors.length + 1));
        setText("kpi-online-sub",
            "主服务 " + (masterOnline ? 1 : 0) + " · 执行器 " + onlineExecutors + " 台在线");

        const running = executors.reduce((sum, item) => sum + (item.running_tasks || 0), 0);
        const capacity = executors.reduce((sum, item) => sum + (item.max_concurrency || 0), 0);
        setText("kpi-load", running + " / " + capacity);
        setText("kpi-load-sub",
            "执行器 " + executors.length + " 台 · 繁忙 " + busyExecutors + " 台");

        setText("kpi-uptime", formatDuration(data.current_server.uptime_seconds));
        setText("kpi-uptime-sub", "开机于 " + api.formatTime(data.current_server.boot_at));
    }

    function renderMaster(data) {
        setStatus("master-state", data.state);
        setText("master-address", data.address);
        setText("master-uptime", formatDuration(data.uptime_seconds));
        setText("master-version", data.version);
        setText("master-started", api.formatTime(data.started_at));
    }

    function formatSize(mb) {
        if (mb === null || mb === undefined) return "-";
        if (mb >= 1024) return (mb / 1024).toFixed(1) + " GB";
        return Math.round(mb) + " MB";
    }

    function setBar(barId, percent) {
        const bar = byId(barId);
        if (!bar) return;
        const value = Math.max(0, Math.min(100, Number(percent) || 0));
        const fill = bar.firstElementChild;
        if (fill) fill.style.width = value + "%";
        let modifier = "";
        if (value >= 85) modifier = " is-busy";
        else if (value <= 0) modifier = " is-idle";
        bar.className = "metric-bar" + modifier;
    }

    function renderRuntime(data) {
        const collected = data.collected_at ? new Date(data.collected_at) : null;
        const stale = collected === null || isNaN(collected.getTime());       // 无采集时间说明定时器进程未运行或历史已过期
        const cpu = stale ? null : data.cpu_usage;
        setText("runtime-cpu", cpu === null || cpu === undefined ? "-" : cpu.toFixed(1) + "%");
        setBar("runtime-cpu-bar", cpu);

        const memoryPercent = stale || data.memory_total <= 0 ? 0 : data.memory_used / data.memory_total * 100;
        setText("runtime-memory", stale ? "-" : formatSize(data.memory_used) + " / " + formatSize(data.memory_total));
        setBar("runtime-memory-bar", memoryPercent);

        const diskPercent = stale || data.disk_total <= 0 ? 0 : data.disk_used / data.disk_total * 100;
        setText("runtime-disk", stale ? "-" : formatSize(data.disk_used) + " / " + formatSize(data.disk_total));
        setBar("runtime-disk-bar", diskPercent);

        setText("runtime-uptime", stale ? "-" : formatDuration(data.uptime_seconds));
        setText("runtime-hint", stale
            ? "定时采集未运行，请启动定时器进程"
            : "采集于 " + clockText(collected) + " · 保留 " + formatSpan(data.history_seconds) + " 共 " + (data.samples || 0) + " 条");
    }

    function formatSpan(seconds) {
        const total = Number(seconds) || 0;
        if (total >= 3600) return Math.round(total / 3600) + " 小时";
        if (total >= 60) return Math.round(total / 60) + " 分钟";
        return total + " 秒";
    }

    function renderLoad(item) {
        const running = item.running_tasks || 0;
        const capacity = item.max_concurrency || 0;
        const percent = capacity > 0 ? Math.min(100, Math.round(running / capacity * 100)) : 0;
        let modifier = "";
        if (item.state === "busy") modifier = " is-busy";
        else if (running === 0) modifier = " is-idle";
        return '<div class="load-cell">'
            + '<div class="load-bar' + modifier + '"><span style="width:' + percent + '%"></span></div>'
            + '<span class="load-text">' + running + " / " + capacity + "</span>"
            + "</div>";
    }

    function renderExecutors(list) {
        const table = byId("executor-table");
        const empty = byId("executor-empty");
        const body = byId("executor-body");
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
            return "<tr>"
                + '<td class="cell-name">' + escapeHtml(item.name) + "</td>"
                + '<td class="cell-address">' + escapeHtml(item.address) + "</td>"
                + '<td><span class="status status-' + state + '"><i class="status-dot"></i>'
                + (STATE_TEXT[state] || STATE_TEXT.unknown) + "</span></td>"
                + "<td>" + renderLoad(item) + "</td>"
                + '<td class="cell-time">' + escapeHtml(api.formatTime(item.heartbeat)) + "</td>"
                + "</tr>";
        }).join("");
    }

    function renderNav(user) {
        setText("nav-avatar", user.username.slice(0, 1).toUpperCase());
        setText("nav-username", user.username);
        const roleEl = byId("nav-role");
        if (roleEl) {
            roleEl.textContent = user.role === "admin" ? "管理员" : "普通用户";
            roleEl.className = "badge " + user.role;
        }
    }

    function goLogin() {
        stopPolling();
        api.clearToken();
        window.location.href = LOGIN_PAGE;
    }

    async function loadOverview() {
        const button = byId("refresh-btn");
        const hint = byId("refresh-hint");
        if (button) {
            button.disabled = true;
            button.classList.add("is-loading");
        }
        if (hint) hint.textContent = "正在刷新…";

        try {
            const overview = await api.request(OVERVIEW_API, { headers: api.authHeaders() });
            renderKpi(overview);
            renderMaster(overview.master);
            renderExecutors(overview.executors || []);
            if (hint) hint.textContent = "最后更新 " + clockText();
        } catch (err) {
            if (err.status === 401) {
                goLogin();
                return;
            }
            setStatus("master-state", "unknown");
            renderExecutors([]);
            setText("kpi-online", "-");
            setText("kpi-online-sub", "数据获取失败");
            setText("kpi-load", "-");
            setText("kpi-load-sub", "数据获取失败");
            setText("kpi-uptime", "-");
            setText("kpi-uptime-sub", "数据获取失败");
            if (hint) hint.textContent = err.message || "刷新失败";
        } finally {
            if (button) {
                button.disabled = false;
                button.classList.remove("is-loading");
            }
        }
    }

    async function loadMachineKey() {
        try {
            const data = await api.request(MACHINE_KEY_API, { headers: api.authHeaders() });
            machineKey = data.key || "";
            if (data.header) machineKeyHeader = data.header;
            return machineKey !== "";
        } catch (err) {
            if (err.status === 401) {
                goLogin();
            }
            return false;
        }
    }

    async function loadRuntime() {
        if (pollBusy) return true;                                             // 上一次请求未返回，跳过本轮
        pollBusy = true;
        try {
            const headers = {};
            headers[machineKeyHeader] = machineKey;
            const data = await api.request(RUNTIME_API, { headers });
            renderRuntime(data);
            return true;
        } catch (err) {
            if (err.status === 401) {
                machineKey = "";                                               // 密钥失效（如更换了 SECRET_KEY），重新取一次
                if (await loadMachineKey()) {
                    setText("runtime-hint", "密钥已刷新，稍后恢复采集");
                    return true;
                }
                setText("runtime-hint", "机器密钥无效，请重新登录");
                return false;
            }
            setText("runtime-hint", "采集失败，稍后重试");
            return true;
        } finally {
            pollBusy = false;
        }
    }

    function startPolling() {
        stopPolling();
        pollTimer = setInterval(loadRuntime, POLL_INTERVAL);
    }

    function stopPolling() {
        if (pollTimer) {
            clearInterval(pollTimer);
            pollTimer = null;
        }
    }

    byId("logout-btn").addEventListener("click", function () {
        goLogin();
    });

    byId("refresh-btn").addEventListener("click", function () {
        loadOverview();
        loadRuntime();                                                         // 手动刷新时顺带刷新一次本机性能
    });

    document.addEventListener("visibilitychange", function () {
        if (document.hidden) {
            stopPolling();                                                     // 页面不可见时暂停轮询，避免无谓请求
            return;
        }
        loadRuntime();                                                         // 回到页面先立即刷新一次，再恢复定时
        startPolling();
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
        await loadOverview();
        if (!(await loadMachineKey())) {
            setText("runtime-hint", "机器密钥获取失败，请刷新页面重试");
            return;
        }
        if (await loadRuntime()) {
            startPolling();                                                    // 密钥与本机性能都正常才启动轮询
        }
    })();
})();