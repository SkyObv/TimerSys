(function () {
    const api = TimerSysApi;
    const LOGIN_PAGE = "/login/page";
    const MACHINE_KEY_API = "/machine/key";
    const MASTER_API = "/machine/master";
    const EXECUTORS_API = "/machine/executors";
    const POLL_INTERVAL = 10000;                                               // 轮询间隔（毫秒），主服务信息与执行器列表共用
    const RUNTIME_STALE_SECONDS = 30;                                          // 采样距今超过 3 个采样间隔即视为定时采集已停止

    let pollTimer = null;                                                      // 轮询定时器句柄
    let pollBusy = false;                                                      // 上一次请求未返回时跳过本轮，避免请求堆叠
    let machineKey = "";                                                       // 机器密钥，登录后取一次，此后轮询只带它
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

    function renderKpi(master, executors) {
        const masterOnline = master !== null && master.state === "online";
        const onlineExecutors = executors.filter(
            item => item.state === "online" || item.state === "busy"
        ).length;
        const busyExecutors = executors.filter(item => item.state === "busy").length;

        setText("kpi-online", (masterOnline ? 1 : 0) + onlineExecutors + " / " + (executors.length + 1));
        setText("kpi-online-sub",
            "主服务 " + (masterOnline ? 1 : 0) + " · 执行器 " + onlineExecutors + " 个实例在线");

        const running = executors.reduce((sum, item) => sum + (item.running_tasks || 0), 0);
        const capacity = executors.reduce((sum, item) => sum + (item.max_concurrency || 0), 0);
        setText("kpi-load", running + " / " + capacity);
        setText("kpi-load-sub",
            "执行器 " + executors.length + " 个实例 · 繁忙 " + busyExecutors + " 个");

        setText("kpi-uptime", master ? formatDuration(master.system_uptime_seconds) : "-");
        setText("kpi-uptime-sub", master ? "开机于 " + api.formatTime(master.boot_at) : "-");
    }

    function renderMaster(data) {
        setStatus("master-state", data.state);
        setText("master-address", data.address);
        setText("master-uptime", formatDuration(data.service_uptime_seconds));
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

    function runtimeAgeSeconds(value) {
        if (!value) return null;
        const at = new Date(value);
        if (isNaN(at.getTime())) return null;
        return (Date.now() - at.getTime()) / 1000;
    }

    function renderRuntime(data) {
        const age = runtimeAgeSeconds(data && data.collected_at);
        const collected = age === null ? null : new Date(data.collected_at);
        const stale = age === null || age > RUNTIME_STALE_SECONDS;             // 无采样时间或采样过旧，都按已停止处理
        const cpu = stale ? null : data.cpu_usage;
        setText("runtime-cpu", cpu === null || cpu === undefined ? "-" : cpu.toFixed(1) + "%");
        setBar("runtime-cpu-bar", cpu);

        const memoryPercent = stale || data.memory_total <= 0 ? 0 : data.memory_used / data.memory_total * 100;
        setText("runtime-memory", stale ? "-" : formatSize(data.memory_used) + " / " + formatSize(data.memory_total));
        setBar("runtime-memory-bar", memoryPercent);

        const diskPercent = stale || data.disk_total <= 0 ? 0 : data.disk_used / data.disk_total * 100;
        setText("runtime-disk", stale ? "-" : formatSize(data.disk_used) + " / " + formatSize(data.disk_total));
        setBar("runtime-disk-bar", diskPercent);

        setText("runtime-uptime", stale ? "-" : formatDuration(data.system_uptime_seconds));
        if (!stale) {
            setText("runtime-hint", "采集于 " + clockText(collected) + " · 保留 "
                + formatSpan(data.history_seconds) + " 共 " + (data.samples || 0) + " 条");
        } else if (collected !== null) {
            setText("runtime-hint", "定时采集已停止，最后采集于 " + clockText(collected));
        } else {
            setText("runtime-hint", "定时采集未运行，请启动定时器进程");
        }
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

    const MACHINE_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"'
        + ' stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
        + '<rect x="3" y="5" width="18" height="12" rx="2"></rect>'
        + '<path d="M8 21h8M12 17v4"></path></svg>';
    const MACHINE_CODE_LENGTH = 8;                                             // 机器码展示长度，完整值放在 title 属性里

    function machineGroupKey(item) {
        if (item.machine_code) return item.machine_code;                       // 同机多实例共用机器码，是归组的唯一依据
        return String(item.address || "-").replace(/:\d+$/, "");               // 旧节点未存机器码，退回按 IP 归组
    }

    function groupByMachine(list) {
        const groups = [];
        const index = new Map();
        list.forEach(function (item) {
            const key = machineGroupKey(item);
            let group = index.get(key);
            if (!group) {
                group = { key: key, items: [] };
                index.set(key, group);
                groups.push(group);
            }
            group.items.push(item);
        });
        return groups;
    }

    function machineTitle(group) {
        const code = group.items[0].machine_code;
        if (!code) return group.key;                                           // 无机器码时直接显示 IP
        return "机器 " + code.slice(0, MACHINE_CODE_LENGTH).toUpperCase();
    }

    function machineMeta(group) {
        const first = group.items[0];
        const parts = [];
        if (first.os_name) parts.push(first.os_name);
        if (first.cpu_cores) parts.push(first.cpu_cores + " 核");
        if (first.memory_total) parts.push(formatSize(first.memory_total) + " 内存");
        if (first.disk_total) parts.push(formatSize(first.disk_total) + " 磁盘");
        return parts.join(" · ");
    }

    function renderMachineMetric(label, valueText, percent, modifier) {
        return '<div class="machine-metric">'
            + '<div class="machine-metric-head">'
            + '<span class="machine-metric-label">' + escapeHtml(label) + "</span>"
            + '<span class="machine-metric-value">' + escapeHtml(valueText) + "</span>"
            + "</div>"
            + '<div class="metric-bar' + (modifier || "") + '"><span style="width:'
            + Math.max(0, Math.min(100, Number(percent) || 0)) + '%"></span></div>'
            + "</div>";
    }

    function renderMachineMetrics(group) {
        const live = group.items.find(function (item) {
            return item.heartbeat !== null && item.heartbeat !== undefined;
        });
        const cpu = live ? live.cpu_usage : null;
        const cpuPercent = cpu === null || cpu === undefined ? 0 : Number(cpu);
        const memoryTotal = live ? (live.memory_total || 0) : 0;
        const memoryUsed = live ? (live.memory_used || 0) : 0;
        const memoryPercent = memoryTotal > 0 ? memoryUsed / memoryTotal * 100 : 0;
        const diskTotal = live ? (live.disk_total || 0) : 0;
        const diskUsed = live ? (live.disk_used || 0) : 0;
        const diskPercent = diskTotal > 0 ? diskUsed / diskTotal * 100 : 0;

        return '<div class="machine-metrics">'
            + renderMachineMetric("CPU 使用率",
                cpu === null || cpu === undefined ? "-" : cpuPercent.toFixed(1) + "%",
                cpuPercent, cpuPercent >= 85 ? " is-busy" : "")
            + renderMachineMetric("内存占用",
                memoryTotal > 0 ? formatSize(memoryUsed) + " / " + formatSize(memoryTotal) : "-",
                memoryPercent, memoryPercent >= 85 ? " is-busy" : "")
            + renderMachineMetric("磁盘占用",
                diskTotal > 0 ? formatSize(diskUsed) + " / " + formatSize(diskTotal) : "-",
                diskPercent, diskPercent >= 85 ? " is-busy" : "")
            + "</div>";
    }

    function renderInstance(item) {
        const state = item.state || "unknown";
        const hasBeat = item.heartbeat !== null && item.heartbeat !== undefined;
        return '<div class="instance-row">'
            + '<div class="instance-main">'
            + '<span class="instance-name">' + escapeHtml(item.name) + "</span>"
            + '<span class="instance-address">' + escapeHtml(item.address) + "</span>"
            + "</div>"
            + '<div class="instance-side">'
            + '<span class="status status-' + state + '"><i class="status-dot"></i>'
            + (STATE_TEXT[state] || STATE_TEXT.unknown) + "</span>"
            + renderLoad(item)
            + '<span class="instance-time">'
            + (hasBeat ? "心跳 " + escapeHtml(api.formatTime(item.heartbeat)) : "无心跳")
            + "</span>"
            + "</div>"
            + "</div>";
    }

    function renderMachine(group) {
        const code = group.items[0].machine_code;
        const onlineCount = group.items.filter(function (item) {
            return item.state === "online" || item.state === "busy";
        }).length;
        const meta = machineMeta(group);
        return '<article class="machine-card">'
            + '<div class="machine-head">'
            + '<span class="machine-icon">' + MACHINE_ICON + "</span>"
            + '<div class="machine-title">'
            + "<strong" + (code ? ' title="' + escapeHtml(code) + '"' : "") + ">"
            + escapeHtml(machineTitle(group)) + "</strong>"
            + (meta ? '<span class="machine-meta">' + escapeHtml(meta) + "</span>" : "")
            + "</div>"
            + '<span class="machine-count">' + group.items.length + " 个实例 · "
            + onlineCount + " 在线</span>"
            + "</div>"
            + renderMachineMetrics(group)
            + '<div class="instance-list">' + group.items.map(renderInstance).join("") + "</div>"
            + "</article>";
    }

    function renderExecutors(list) {
        const groups = byId("executor-groups");
        const empty = byId("executor-empty");
        const machines = groupByMachine(list);
        setText("executor-count", machines.length
            ? machines.length + " 台机器 · " + list.length + " 个实例"
            : "0 台");

        if (!machines.length) {
            groups.hidden = true;
            empty.hidden = false;
            groups.innerHTML = "";
            return;
        }

        groups.hidden = false;
        empty.hidden = true;
        groups.innerHTML = machines.map(renderMachine).join("");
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

    function setHint(text) {
        const hint = byId("refresh-hint");
        if (hint) hint.textContent = text;
    }

    function keyHeaders() {
        const headers = {};
        headers[machineKeyHeader] = machineKey;
        return headers;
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

    function clearKpi() {
        setText("kpi-online", "-");
        setText("kpi-online-sub", "数据获取失败");
        setText("kpi-load", "-");
        setText("kpi-load-sub", "数据获取失败");
        setText("kpi-uptime", "-");
        setText("kpi-uptime-sub", "数据获取失败");
    }

    async function loadMaster() {
        try {
            const data = await api.request(MASTER_API, { headers: keyHeaders() });
            renderMaster(data);
            renderRuntime(data);                                               // 本机性能与主服务同源，一个接口一并返回
            return data;
        } catch (err) {
            if (err.status === 401) {
                machineKey = "";                                               // 密钥失效（如更换了 SECRET_KEY），重新取一次
                return null;
            }
            setStatus("master-state", "unknown");
            setText("master-address", "-");
            setText("master-uptime", "-");
            setText("master-version", "-");
            setText("master-started", "-");
            renderRuntime(null);
            setText("runtime-hint", "数据获取失败，稍后重试");
            return null;
        }
    }

    async function loadExecutors() {
        try {
            const data = await api.request(EXECUTORS_API, { headers: keyHeaders() });
            const executors = data.executors || [];
            renderExecutors(executors);
            return executors;
        } catch (err) {
            if (err.status === 401) {
                machineKey = "";
                return null;
            }
            renderExecutors([]);
            return null;
        }
    }

    async function refreshCards() {
        if (!machineKey && !(await loadMachineKey())) {                        // 密钥未就绪时先取一次，取不到就不发请求
            clearKpi();
            setText("runtime-hint", "机器密钥获取失败，请刷新页面重试");
            return false;
        }
        const results = await Promise.all([loadMaster(), loadExecutors()]);
        if (machineKey === "") {                                               // 某个请求 401，密钥已失效，重新取一次
            if (await loadMachineKey()) {
                const retry = await Promise.all([loadMaster(), loadExecutors()]);
                if (retry[1] === null) clearKpi();
                else renderKpi(retry[0], retry[1]);
                return true;
            }
            goLogin();
            return false;
        }
        const master = results[0];
        const executors = results[1];
        if (executors === null) clearKpi();
        else renderKpi(master, executors);                                     // 两边都回来后再算 KPI，避免用到上一轮的旧值
        return true;
    }

    async function poll() {
        if (pollBusy) return;                                                  // 上一次请求未返回，跳过本轮
        pollBusy = true;
        try {
            await refreshCards();
            setHint("最后更新 " + clockText());
        } finally {
            pollBusy = false;
        }
    }

    async function refreshAll() {
        const button = byId("refresh-btn");
        if (pollBusy) return;
        pollBusy = true;
        if (button) {
            button.disabled = true;
            button.classList.add("is-loading");
        }
        setHint("正在刷新…");
        try {
            await refreshCards();
            setHint("最后更新 " + clockText());
        } finally {
            pollBusy = false;
            if (button) {
                button.disabled = false;
                button.classList.remove("is-loading");
            }
        }
    }

    function startPolling() {
        stopPolling();
        pollTimer = setInterval(poll, POLL_INTERVAL);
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
        refreshAll();
    });

    document.addEventListener("visibilitychange", function () {
        if (document.hidden) {
            stopPolling();                                                     // 页面不可见时暂停轮询，避免无谓请求
            return;
        }
        poll();                                                                // 回到页面先立即刷新一次，再恢复定时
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
        if (!(await loadMachineKey())) {                                       // 登录后只取一次密钥，此后轮询全凭密钥，不再带令牌
            setText("runtime-hint", "机器密钥获取失败，请刷新页面重试");
            return;
        }
        await refreshCards();
        setHint("最后更新 " + clockText());
        startPolling();
    })();
})();