#This script activates trailing but makes it negative, only when the client is active. Also has borderless because I needed that on the server I play.

import ctypes
import ctypes.wintypes as wt
import subprocess
import time

PROCESS_NAMES = {"sro_client.exe", "silkroad.exe"}
BORDERLESS = False  # set True to also strip the window border and maximize

# --- mouse trails ---
SPI_SETMOUSETRAILS = 0x005D
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02
TRAIL_FLAGS = SPIF_UPDATEINIFILE | SPIF_SENDCHANGE
TRAILS_ON = -1  # I'd probably leave this at -1, but if you wanted trailing for instance, then make this a positive number.
TRAILS_OFF = 0

# --- window styles ---
GWL_STYLE = -16
WS_CAPTION = 0x00C00000
WS_THICKFRAME = 0x00040000
WS_MINIMIZEBOX = 0x00020000
WS_MAXIMIZEBOX = 0x00010000
WS_SYSMENU = 0x00080000
BORDER_STYLES = (WS_CAPTION | WS_THICKFRAME | WS_MINIMIZEBOX
                 | WS_MAXIMIZEBOX | WS_SYSMENU)

SWP_FRAMECHANGED = 0x0020
SWP_SHOWWINDOW = 0x0040
MONITOR_DEFAULTTONEAREST = 2

user32 = ctypes.windll.user32


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD),
                ("rcMonitor", wt.RECT),
                ("rcWork", wt.RECT),
                ("dwFlags", wt.DWORD)]


def set_trails(value: int) -> None:
    # ctypes converts -1 to the equivalent unsigned value for the UINT param;
    # Windows interprets it as a signed trail count internally.
    user32.SystemParametersInfoW(SPI_SETMOUSETRAILS,
                                 ctypes.c_uint(value).value,
                                 None, TRAIL_FLAGS)
    # Mirror to the registry so the value survives if something re-reads it.
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Mouse",
                        0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, "MouseTrails", 0, winreg.REG_SZ, str(value))


def get_game_pids() -> set[int]:
    out = subprocess.run(["tasklist", "/fo", "csv", "/nh"],
                         capture_output=True, text=True).stdout
    pids = set()
    for line in out.splitlines():
        parts = [p.strip('"') for p in line.split('","')]
        if len(parts) >= 2 and parts[0].lower() in PROCESS_NAMES:
            try:
                pids.add(int(parts[1]))
            except ValueError:
                pass
    return pids


def find_main_window(pids: set[int]) -> int | None:
    """Return hwnd of the first visible top-level window owned by the game."""
    result = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def enum_proc(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids:
            result.append(hwnd)
            return False  # stop enumerating
        return True

    user32.EnumWindows(enum_proc, 0)
    return result[0] if result else None


def make_borderless(hwnd: int) -> None:
    # strip border/titlebar styles
    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    user32.SetWindowLongW(hwnd, GWL_STYLE, style & ~BORDER_STYLES)

    # stretch over the monitor the window is currently on
    monitor = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    user32.GetMonitorInfoW(monitor, ctypes.byref(info))
    r = info.rcMonitor
    user32.SetWindowPos(hwnd, 0, r.left, r.top,
                        r.right - r.left, r.bottom - r.top,
                        SWP_FRAMECHANGED | SWP_SHOWWINDOW)


def main() -> None:
    trails_active = False
    borderless_done = False
    print("Watching for Silkroad client... (Ctrl+C to quit)")
    try:
        while True:
            pids = get_game_pids()
            if pids:
                if not trails_active:
                    set_trails(TRAILS_ON)
                    trails_active = True
                    print("Game detected -> software cursor ON")
                if BORDERLESS and not borderless_done:
                    hwnd = find_main_window(pids)
                    if hwnd:
                        make_borderless(hwnd)
                        borderless_done = True
                        print("Window found -> borderless fullscreen applied")
            else:
                if trails_active:
                    set_trails(TRAILS_OFF)
                    trails_active = False
                    print("Game closed -> trails OFF")
                borderless_done = False  # re-apply on next launch
            time.sleep(3)
    except KeyboardInterrupt:
        pass
    finally:
        if trails_active:
            set_trails(TRAILS_OFF)
            print("Trails restored to OFF")


if __name__ == "__main__":
    main()
