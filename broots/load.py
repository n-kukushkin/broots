"""Optional local observations. No thresholds, scheduling or process control."""
import ctypes as c
import os
from pathlib import Path
import shutil
import sys
import time


def _read(function, *args):
    try:
        return function(*args)
    except (OSError, ValueError, KeyError, IndexError, AttributeError, StopIteration, c.ArgumentError):
        return None


def _linux_cpu():
    fields = Path("/proc/stat").read_text().splitlines()[0].split()
    ticks = list(map(int, fields[1:9]))  # guest time is already in user time
    return sum(ticks), ticks[3] + ticks[4]


def _linux_memory():
    rows = Path("/proc/meminfo").read_text().splitlines()
    values = {line.split(":")[0]: int(line.split()[1]) * 1024 for line in rows if line.endswith(" kB")}
    swap = values["SwapTotal"] - values["SwapFree"] if "SwapTotal" in values and "SwapFree" in values else None
    return values.get("MemFree"), values.get("MemTotal"), swap, values.get("MemAvailable")


def _linux_heat():
    readings = [_read(lambda: int(path.read_text()) / 1000)
                for path in Path("/sys/class/thermal").glob("thermal_zone*/temp")]
    return max((x for x in readings if x is not None), default=None)


def _linux_row(pid):
    # The name in parentheses can itself contain spaces and parentheses.
    fields = Path(f"/proc/{pid}/stat").read_bytes().rsplit(b")", 1)[1].split()
    if fields[0] == b"Z":
        return None
    seconds = (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")
    return int(fields[1]), int(fields[21]) * os.sysconf("SC_PAGE_SIZE"), seconds


def _mac_stats(kind):
    lib = c.CDLL(None)
    values = (c.c_uint * 64)()
    count = c.c_uint(len(values))
    if lib.host_statistics(lib.mach_host_self(), kind, values, c.byref(count)):
        raise OSError("host_statistics")
    return values[:count.value]


def _mac_cpu():
    ticks = _mac_stats(3)  # HOST_CPU_LOAD_INFO
    return sum(ticks), ticks[2]


def _sysctl(name, result):
    size = c.c_size_t(c.sizeof(result))
    if c.CDLL(None).sysctlbyname(name, c.byref(result), c.byref(size), None, 0):
        raise OSError("sysctlbyname")
    return result


def _mac_memory():
    pages = _read(_mac_stats, 2)  # HOST_VM_INFO
    total = _read(_sysctl, b"hw.memsize", c.c_uint64())
    swap = _read(_sysctl, b"vm.swapusage", (c.c_uint64 * 4)())
    free = pages[0] * os.sysconf("SC_PAGE_SIZE") if pages else None
    return free, total.value if total else None, swap[2] if swap else None, None


def _mac_rows():
    lib = c.CDLL("/usr/lib/libproc.dylib")
    ids = (c.c_int * (lib.proc_listallpids(None, 0) + 128))()
    count = lib.proc_listallpids(ids, c.sizeof(ids))
    scale = (c.c_uint * 2)()
    if count <= 0 or c.CDLL(None).mach_timebase_info(scale) or not scale[1]:
        raise OSError("process list or clock unavailable")
    rows = {}
    for pid in ids[:count]:
        # PROC_PIDTBSDINFO begins with flags, status, exit status, pid, parent.
        info = (c.c_uint32 * 64)()
        if lib.proc_pidinfo(pid, 3, 0, info, c.sizeof(info)) < 20:
            continue
        if info[1] == 5:  # SZOMB: exited, still waiting for its parent
            continue
        # PROC_PIDTASKINFO starts with virtual size, RSS, user and system ticks.
        task = (c.c_uint64 * 32)()
        if lib.proc_pidinfo(pid, 4, 0, task, c.sizeof(task)) >= 32:
            rows[pid] = info[4], task[1], (task[2] + task[3]) * scale[0] / scale[1] / 1e9
        else:
            rows[pid] = info[4], None, None
    return rows


def _win_cpu():
    idle, kernel, user = c.c_uint64(), c.c_uint64(), c.c_uint64()
    if not c.windll.kernel32.GetSystemTimes(c.byref(idle), c.byref(kernel), c.byref(user)):
        raise OSError("GetSystemTimes")
    return kernel.value + user.value, idle.value


def _win_swap():
    # ENUM_PAGE_FILE_INFORMATION: two DWORDs followed by three SIZE_Ts.
    pages = []
    callback = c.WINFUNCTYPE(c.c_int, c.c_void_p, c.c_void_p, c.c_wchar_p)

    @callback
    def collect(context, info, name):
        pages.append(c.c_size_t.from_address(info + 8 + c.sizeof(c.c_size_t)).value)
        return 1

    if c.windll.psapi.EnumPageFilesW(collect, None):
        import mmap
        return sum(pages) * mmap.PAGESIZE
    return None


def _win_memory():
    # MEMORYSTATUSEX: length, memory load, total physical, available physical.
    status = (c.c_uint64 * 8)()
    status[0] = c.sizeof(status)
    if not c.windll.kernel32.GlobalMemoryStatusEx(status):
        return None, None, _read(_win_swap), None
    return None, status[1], _read(_win_swap), status[2]


def _win_rows():
    class Entry(c.Structure):
        _fields_ = [("size", c.c_uint32), ("usage", c.c_uint32), ("pid", c.c_uint32),
                    ("heap", c.c_size_t), ("module", c.c_uint32), ("threads", c.c_uint32),
                    ("parent", c.c_uint32), ("priority", c.c_long), ("flags", c.c_uint32), ("name", c.c_wchar * 260)]

    api = c.windll.kernel32
    api.CreateToolhelp32Snapshot.restype = c.c_void_p
    snapshot = c.c_void_p(api.CreateToolhelp32Snapshot(2, 0))
    if snapshot.value == c.c_void_p(-1).value:
        raise OSError("process snapshot")
    rows = {}
    try:
        entry = Entry(c.sizeof(Entry))
        more = api.Process32FirstW(snapshot, c.byref(entry))
        while more:
            rows[entry.pid] = entry.parent, None, None
            more = api.Process32NextW(snapshot, c.byref(entry))
    finally:
        api.CloseHandle(snapshot)
    return rows


def _win_usage(pid):
    api = c.windll.kernel32
    api.OpenProcess.restype = c.c_void_p
    handle = c.c_void_p(api.OpenProcess(0x1000, False, pid))  # query limited information
    if not handle.value:
        return None, None, None
    try:
        times = [c.c_uint64() for _ in range(4)]
        counters = (c.c_size_t * (8 + 8 // c.sizeof(c.c_size_t)))()
        size = c.sizeof(counters)
        counters[0] = size
        ok = c.windll.psapi.GetProcessMemoryInfo(handle, counters, size)
        rss = counters[8 // c.sizeof(c.c_size_t) + 1] if ok else None
        ok = api.GetProcessTimes(handle, *(c.byref(t) for t in times))
        if not ok:
            return rss, None, None
        return rss, (times[2].value + times[3].value) / 1e7, times[0].value
    finally:
        api.CloseHandle(handle)


def _busy(cpu):
    total, idle = cpu()
    time.sleep(0.1)
    end, rest = cpu()
    if end > total and 0 <= rest - idle <= end - total:
        return 100 * (end - total - rest + idle) / (end - total)
    return None


def now(folder="."):
    """System bytes and busy CPU percent over 100 ms. Unavailable readings are None.

    Linux: /proc/meminfo, /proc/stat and hottest reported sysfs thermal zone.
    Mac: Mach VM and CPU statistics, hw.memsize, vm.swapusage.
    Windows: GlobalMemoryStatusEx (available physical), EnumPageFilesW,
    GetSystemTimes. free_bytes counts unused pages only (Linux MemFree,
    Mac free pages, unknown on Windows). available_bytes is MemAvailable
    on Linux or available physical memory on Windows. On Mac it is unknown:
    the free page count alone cannot tell us what apps could reclaim.
    Disk: shutil.disk_usage at folder. No inferred temperature or pressure.
    """
    disk = _read(shutil.disk_usage, folder)
    result = dict(free_bytes=None, available_bytes=None, total_bytes=None, swap_used_bytes=None,
                  cpu_percent=None, disk_free_bytes=disk.free if disk else None, temperature_c=None)
    if sys.platform.startswith("linux"):
        cpu, memory = _linux_cpu, _linux_memory
        result["temperature_c"] = _read(_linux_heat)
    elif sys.platform == "darwin":
        cpu, memory = _mac_cpu, _mac_memory
    elif sys.platform == "win32":
        cpu, memory = _win_cpu, _win_memory
    else:
        return result
    values = _read(memory)
    if values:
        result["free_bytes"], result["total_bytes"], result["swap_used_bytes"], result["available_bytes"] = values
    result["cpu_percent"] = _read(_busy, cpu)
    return result


def _rows():
    if sys.platform.startswith("linux"):
        return {int(p.name): row for p in Path("/proc").iterdir() if p.name.isdigit()
                and (row := _read(_linux_row, int(p.name)))}
    if sys.platform == "darwin":
        return _mac_rows()
    if sys.platform == "win32":
        return _win_rows()
    return {}


def of(pid):
    """Resident bytes and lifetime CPU seconds for pid and its visible live descendants.

    Sources: Linux /proc/PID/stat, macOS libproc, Windows Toolhelp with
    GetProcessMemoryInfo and GetProcessTimes. None means missing or invisible.
    Processes hidden from the snapshot may be missing from the sum.
    On Windows skip branches older than their supposed parent (reused PID).
    If a visible link cannot be checked, totals are unknown.
    Shared pages can count more than once. No historical or detached children.
    """
    rows = _read(_rows)
    if not rows or pid <= 0 or pid not in rows:
        return None
    children = {}
    for child, (parent, _, _) in rows.items():
        children.setdefault(parent, []).append(child)
    pending, usage, started = [pid], {}, {}
    while pending:
        current = pending.pop()
        if current in usage:
            continue
        if sys.platform == "win32":
            rss, seconds, born = _read(_win_usage, current) or (None, None, None)
            if current != pid:
                parent = started[rows[current][0]]
                if born is None or parent is None:
                    return dict(processes=None, resident_bytes=None, cpu_seconds=None)
                if born < parent:
                    continue
            started[current] = born
            usage[current] = rss, seconds
        else:
            usage[current] = rows[current][1:]
        pending.extend(children.get(current, []))
    rss, cpu = zip(*usage.values())
    return dict(processes=len(usage), resident_bytes=None if None in rss else sum(rss),
                cpu_seconds=None if None in cpu else sum(cpu))
