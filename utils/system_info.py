"""系统信息采集：操作系统、CPU、内存、磁盘与机器指纹"""
import ctypes
import hashlib
import os
import platform
import shutil
import socket
import sys
import time
import uuid

import settings

_CPU_SAMPLE_MAX_WINDOW = max(10.0, settings.RUNTIME_SAMPLE_INTERVAL_SECONDS * 3)   # CPU 采样窗口上限秒数，取采样间隔的 3 倍，超过则重新起算
_CPU_SAMPLE_MIN_WINDOW = max(1.0, settings.RUNTIME_SAMPLE_INTERVAL_SECONDS / 2)   # CPU 采样窗口下限秒数，取采样间隔的一半，低于它则复用上次读数
_CPU_SAMPLE: tuple[float, tuple[int, int, int]] | None = None                  # 上一次采样：(时刻, (空闲, 总计, 忙碌))
_CPU_USAGE_LAST: float | None = None                                           # 上一次算出的使用率，窗口过短时直接复用


def get_hostname() -> str:
    """本机主机名"""
    return platform.node()


def get_local_ip() -> str:
    """获取本机对外可访问的 IP，探测失败时回退 127.0.0.1"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))                                          # UDP 不发包，仅用于让系统选路
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def resolve_service_ip(host: str) -> str:
    """服务对外 IP：监听地址为通配地址时探测本机实际 IP"""
    if host in ("", "0.0.0.0", "::"):
        return get_local_ip()
    return host


def get_uptime_seconds() -> int:
    """系统已运行秒数，读取失败返回 0"""
    if sys.platform.startswith("win"):
        try:
            return int(ctypes.windll.kernel32.GetTickCount64() / 1000)
        except (AttributeError, OSError):
            return 0
    try:
        with open("/proc/uptime", encoding="utf-8") as file:
            return int(float(file.read().split()[0]))
    except (OSError, ValueError, IndexError):
        return 0


def get_machine_code() -> str:
    """机器指纹：仅取网卡 MAC，同一台机器上的多个服务实例指纹相同，改名不受影响"""
    raw = str(uuid.getnode())
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def get_os_name() -> str:
    """操作系统名称"""
    if sys.platform.startswith("win"):
        release = platform.release()
        if release == "10":
            try:
                build = int(platform.version().split(".")[-1])
            except ValueError:
                build = 0
            if build >= 22000:                                                 # Windows 11 内核版本仍报 10
                release = "11"
        return f"Windows {release}"
    if sys.platform == "darwin":
        return f"macOS {platform.mac_ver()[0] or platform.release()}"
    return f"{platform.system()} {platform.release()}"


def get_cpu_cores() -> int:
    """CPU 逻辑核心数"""
    return os.cpu_count() or 0


def get_memory_total_mb() -> int:
    """总内存（MB）"""
    total, _ = get_memory_status_mb()
    return total


def get_memory_status_mb() -> tuple[int, int]:
    """内存总量与已用量（MB），已用量 = 总量 - 可用量"""
    if sys.platform.startswith("win"):
        return _windows_memory_status_mb()
    return _procfs_memory_status_mb()


def get_disk_total_mb() -> int:
    """总磁盘容量（MB），取系统盘所在分区"""
    total, _ = get_disk_status_mb()
    return total


def get_disk_status_mb() -> tuple[int, int]:
    """磁盘总量与已用量（MB），取系统盘所在分区"""
    try:
        usage = shutil.disk_usage(os.path.abspath(os.sep))
    except OSError:
        return 0, 0
    return usage.total // (1024 * 1024), usage.used // (1024 * 1024)


def get_cpu_usage_percent() -> float | None:
    """CPU 使用率百分比，首次调用或采样窗口过长时返回 None

    使用率只能由两次累计时间的差值推算，因此进程内保留上一次采样点：
    差值窗口即定时器的采样间隔；若距上次采样超过上限，说明定时器停摆过，
    此时平均值会严重失真，重新起算即可。
    若距上次采样短于下限，说明同一进程内的其他任务刚采过，
    此时窗口太短会让读数剧烈抖动，直接复用上次结果且不重置采样点。
    """
    global _CPU_SAMPLE, _CPU_USAGE_LAST
    now = time.monotonic()
    times = _read_cpu_times()
    if times[1] <= 0:                                                          # 累计时间读取失败
        return _CPU_USAGE_LAST
    if _CPU_SAMPLE is None:
        _CPU_SAMPLE = (now, times)
        return None
    last_at, last_times = _CPU_SAMPLE
    window = now - last_at
    if window < _CPU_SAMPLE_MIN_WINDOW:                                        # 窗口过短，复用上次读数并保留原采样点
        return _CPU_USAGE_LAST
    if window > _CPU_SAMPLE_MAX_WINDOW:                                        # 窗口过长，重新起算采样点
        _CPU_SAMPLE = (now, times)
        return None
    total_delta = times[1] - last_times[1]
    busy_delta = times[2] - last_times[2]
    _CPU_SAMPLE = (now, times)
    if total_delta <= 0:                                                       # 无时间增量，无法计算
        return None
    _CPU_USAGE_LAST = round(min(100.0, max(0.0, busy_delta / total_delta * 100)), 1)
    return _CPU_USAGE_LAST


def collect_runtime_info() -> dict:
    """汇总本机实时性能指标，内存与磁盘每次现场采集，CPU 使用率由进程内两次采样差值推算"""
    memory_total, memory_used = get_memory_status_mb()
    disk_total, disk_used = get_disk_status_mb()
    return {
        "cpu_usage": get_cpu_usage_percent(),
        "cpu_cores": get_cpu_cores(),
        "memory_total": memory_total,
        "memory_used": memory_used,
        "disk_total": disk_total,
        "disk_used": disk_used,
        "uptime_seconds": get_uptime_seconds(),
    }


def collect_system_info() -> dict:
    """汇总本机静态信息，用于服务节点注册"""
    return {
        "machine_code": get_machine_code(),
        "os_name": get_os_name(),
        "cpu_cores": get_cpu_cores(),
        "memory_total": get_memory_total_mb(),
        "disk_total": get_disk_total_mb(),
    }


def _windows_memory_status_mb() -> tuple[int, int]:
    """Windows 下通过 GlobalMemoryStatusEx 读取物理内存总量与已用量"""
    class MemoryStatusEx(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MemoryStatusEx()
    status.dwLength = ctypes.sizeof(MemoryStatusEx)
    try:
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    except (AttributeError, OSError):
        return 0, 0
    total = int(status.ullTotalPhys // (1024 * 1024))
    used = int((status.ullTotalPhys - status.ullAvailPhys) // (1024 * 1024))
    return total, max(0, used)


def _procfs_memory_status_mb() -> tuple[int, int]:
    """Linux 下读取 /proc/meminfo 的 MemTotal 与 MemAvailable"""
    total = available = 0
    try:
        with open("/proc/meminfo", encoding="utf-8") as file:
            for line in file:
                if line.startswith("MemTotal:"):
                    total = int(line.split()[1]) // 1024                       # kB 转 MB
                elif line.startswith("MemAvailable:"):
                    available = int(line.split()[1]) // 1024
    except (OSError, ValueError):
        return 0, 0
    return total, max(0, total - available)


class _FileTime(ctypes.Structure):
    """Windows FILETIME 结构，以 100 纳秒为单位记录累计时间"""
    _fields_ = [
        ("dwLowDateTime", ctypes.c_ulong),
        ("dwHighDateTime", ctypes.c_ulong),
    ]


def _windows_cpu_times() -> tuple[int, int, int]:
    """Windows 下读取 CPU 累计时间三元组：空闲、总计、忙碌"""
    def to_int(value: _FileTime) -> int:
        return (value.dwHighDateTime << 32) | value.dwLowDateTime

    idle, kernel, user = _FileTime(), _FileTime(), _FileTime()
    try:
        ctypes.windll.kernel32.GetSystemTimes(
            ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user),
        )
    except (AttributeError, OSError):
        return 0, 0, 0
    idle_time = to_int(idle)
    total_time = to_int(kernel) + to_int(user)                                 # 内核时间已包含空闲时间
    return idle_time, total_time, max(0, total_time - idle_time)


def _procfs_cpu_times() -> tuple[int, int, int]:
    """Linux 下读取 /proc/stat 首行累计时间三元组：空闲、总计、忙碌"""
    try:
        with open("/proc/stat", encoding="utf-8") as file:
            fields = [int(value) for value in file.readline().split()[1:]]
    except (OSError, ValueError):
        return 0, 0, 0
    if len(fields) < 4:
        return 0, 0, 0
    idle = fields[3] + (fields[4] if len(fields) > 4 else 0)                   # idle + iowait
    total = sum(fields)
    return idle, total, max(0, total - idle)


def _read_cpu_times() -> tuple[int, int, int]:
    """读取 CPU 累计时间三元组：空闲、总计、忙碌"""
    if sys.platform.startswith("win"):
        return _windows_cpu_times()
    return _procfs_cpu_times()