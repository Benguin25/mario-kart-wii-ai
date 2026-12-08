#! python3.12
"""
Desktop control panel for training the Mario Kart Wii AI (BTR.py).

Double-click this file to open it (no terminal needed), or run:  py -3.12 control_panel.pyw
Uses only the Python standard library (tkinter + ctypes). Windows only.
"""
import os
import sys
import subprocess

# ---------------------------------------------------------------------------------------------------------------
# Make sure the panel runs on Python 3.12. Double-clicking normally honours the "#! python3.12" line above, but if
# another Python opened this file, start it again with "pyw -3.12" (or "py -3.12") and quit this copy.
REQUIRED_PYTHON = (3, 12)
if sys.version_info[:2] != REQUIRED_PYTHON and os.environ.get("MKW_PANEL_RELAUNCHED") != "1":
    _env = dict(os.environ, MKW_PANEL_RELAUNCHED="1")
    for _launcher in ("pyw", "py"):
        try:
            subprocess.Popen([_launcher, "-3.12", os.path.abspath(__file__)], env=_env,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            sys.exit(0)
        except OSError:
            pass

import ctypes
import math
import queue
import re
import threading
import time
import tkinter as tk
from ctypes import wintypes as W
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk

if sys.version_info[:2] != REQUIRED_PYTHON:
    tk.Tk().withdraw()
    messagebox.showerror("Wrong Python version",
                         f"The training panel needs Python 3.12, but this is Python "
                         f"{sys.version_info.major}.{sys.version_info.minor} and starting 3.12 failed.\n\n"
                         f"Try running:  py -3.12 control_panel.pyw")
    sys.exit(1)

# ---------------------------------------------------------------------------------------------------------------
# Settings

REPO_DIR = Path(__file__).resolve().parent
BTR_SCRIPT = REPO_DIR / "BTR.py"
PYTHON_CMD = ["py", "-3.12"]

# Must match STOP_REQUEST_FILE in BTR.py. Creating this file asks BTR.py to save a checkpoint and shut down.
STOP_REQUEST_FILE = REPO_DIR / "stop_request.flag"
RESUME_CHECKPOINT_NAME = "resume_checkpoint.pt"

# The run-folder name BTR.py uses with its default arguments (the panel never passes any others).
AGENT_NAME = "BTR_MarioKart2000M"

GAME_ASPECT = 16 / 9               # Dolphin renders Mario Kart Wii in widescreen
MAX_OUTPUT_LINES = 5000            # older lines are dropped from the output box
FORCE_STOP_AFTER_SECONDS = 120     # Stop turns into "Force stop" if stopping takes longer than this
AUTO_TILE_POLL_MS = 2000

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# Lines printed by BTR.py that the status area reads
AVG_RE = re.compile(r"avg score (\S+) total_timesteps (\d+) fps (\S+) games (\d+)")
SAVED_RE = re.compile(r"Saved resume checkpoint at (\d+) steps")
RESUMED_RE = re.compile(r"Resumed from checkpoint at (\d+) steps")
DIR_RE = re.compile(r"^(?:Created directory|Resuming in directory): (.+)$")
RUN_DIR_RE = re.compile(re.escape(AGENT_NAME) + r"(?:_(\d+))?")


def latest_run_dir():
    """Same rule as BTR.py --resume: the AGENT_NAME[_N] folder with the highest N."""
    latest, latest_counter = None, -1
    for entry in REPO_DIR.iterdir():
        match = RUN_DIR_RE.fullmatch(entry.name)
        if match and entry.is_dir():
            counter = int(match.group(1)) if match.group(1) else 0
            if counter > latest_counter:
                latest, latest_counter = entry, counter
    return latest


def remove_stop_request_file():
    try:
        STOP_REQUEST_FILE.unlink()
    except FileNotFoundError:
        pass


# ---------------------------------------------------------------------------------------------------------------
# Win32 helpers (ctypes): finding, arranging and closing this project's Dolphin windows/processes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")

WNDENUMPROC = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
user32.EnumWindows.argtypes = [WNDENUMPROC, W.LPARAM]
user32.EnumWindows.restype = W.BOOL
user32.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.POINTER(W.DWORD)]
user32.GetWindowThreadProcessId.restype = W.DWORD
user32.GetWindowTextLengthW.argtypes = [W.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int
user32.GetWindowTextW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.IsWindowVisible.argtypes = [W.HWND]
user32.IsWindowVisible.restype = W.BOOL
user32.IsIconic.argtypes = [W.HWND]
user32.IsIconic.restype = W.BOOL
user32.IsZoomed.argtypes = [W.HWND]
user32.IsZoomed.restype = W.BOOL
user32.GetWindow.argtypes = [W.HWND, W.UINT]
user32.GetWindow.restype = W.HWND
user32.ShowWindow.argtypes = [W.HWND, ctypes.c_int]
user32.ShowWindow.restype = W.BOOL
user32.SetWindowPos.argtypes = [W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT]
user32.SetWindowPos.restype = W.BOOL
user32.GetWindowRect.argtypes = [W.HWND, ctypes.POINTER(W.RECT)]
user32.GetWindowRect.restype = W.BOOL
user32.SystemParametersInfoW.argtypes = [W.UINT, W.UINT, ctypes.c_void_p, W.UINT]
user32.SystemParametersInfoW.restype = W.BOOL
dwmapi.DwmGetWindowAttribute.argtypes = [W.HWND, W.DWORD, ctypes.c_void_p, W.DWORD]
dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long
kernel32.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
kernel32.OpenProcess.restype = W.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, ctypes.POINTER(W.DWORD)]
kernel32.QueryFullProcessImageNameW.restype = W.BOOL
kernel32.CloseHandle.argtypes = [W.HANDLE]
kernel32.CloseHandle.restype = W.BOOL
kernel32.TerminateProcess.argtypes = [W.HANDLE, W.UINT]
kernel32.TerminateProcess.restype = W.BOOL
kernel32.K32EnumProcesses.argtypes = [ctypes.POINTER(W.DWORD), W.DWORD, ctypes.POINTER(W.DWORD)]
kernel32.K32EnumProcesses.restype = W.BOOL

GW_OWNER = 4
SW_SHOWNOACTIVATE = 4
SW_SHOWMINNOACTIVE = 7
SWP_NOACTIVATE = 0x0010
SWP_NOOWNERZORDER = 0x0200
HWND_TOP = 0
SPI_GETWORKAREA = 0x0030
DWMWA_EXTENDED_FRAME_BOUNDS = 9
PROCESS_TERMINATE = 0x0001
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

# e.g. c:\users\me\dev\mario-kart-wii-ai\dolphin2\dolphin.exe -> instance 2
_DOLPHIN_EXE_RE = re.compile(re.escape(os.path.normcase(str(REPO_DIR))) + r"\\dolphin(\d+)\\")


def make_dpi_aware():
    """Use real pixel coordinates, so window positions match the monitor even with display scaling."""
    try:
        user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):  # PER_MONITOR_AWARE_V2
            return
    except AttributeError:
        pass
    try:
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        pass


def process_image_path(pid):
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        buf = ctypes.create_unicode_buffer(32768)
        size = W.DWORD(len(buf))
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return buf.value
        return None
    finally:
        kernel32.CloseHandle(handle)


def dolphin_instance_index(exe_path):
    """The N of this project's dolphinN folder the exe runs from, or None if it isn't one of ours."""
    if not exe_path:
        return None
    match = _DOLPHIN_EXE_RE.match(os.path.normcase(exe_path))
    return int(match.group(1)) if match else None


def all_pids():
    count = 4096
    while True:
        arr = (W.DWORD * count)()
        needed = W.DWORD()
        if not kernel32.K32EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(needed)):
            return []
        n = needed.value // ctypes.sizeof(W.DWORD)
        if n < count:
            return list(arr[:n])
        count *= 2


def project_dolphin_pids():
    """PIDs of Dolphin processes running from this project's dolphin0, dolphin1, ... folders."""
    return [pid for pid in all_pids() if pid and dolphin_instance_index(process_image_path(pid)) is not None]


def kill_project_dolphins():
    """Like kill_dolphins.py, but only this project's Dolphins. Returns how many were closed."""
    killed = 0
    for pid in project_dolphin_pids():
        handle = kernel32.OpenProcess(PROCESS_TERMINATE, False, pid)
        if handle:
            try:
                if kernel32.TerminateProcess(handle, 1):
                    killed += 1
            finally:
                kernel32.CloseHandle(handle)
    return killed


def window_title(hwnd):
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def find_dolphin_windows():
    """
    Visible top-level windows of this project's Dolphins, as dicts with hwnd, pid, index, title, kind.
    kind "game": the game screen, titled like "Dolphin 2412 | JIT64 DC | Vulkan | HLE".
    kind "main": the Dolphin main window (with the log inside it), titled just "Dolphin 2412".
    Other windows (error pop-ups and dialogs) are ignored, so they stay visible.
    """
    windows = []
    pid_index = {}

    @WNDENUMPROC
    def callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd) or user32.GetWindow(hwnd, GW_OWNER):
            return True
        pid = W.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value not in pid_index:
            pid_index[pid.value] = dolphin_instance_index(process_image_path(pid.value))
        index = pid_index[pid.value]
        if index is None:
            return True
        title = window_title(hwnd)
        if " | " in title:
            kind = "game"
        elif title.startswith("Dolphin"):
            kind = "main"
        else:
            return True
        windows.append(dict(hwnd=hwnd, pid=pid.value, index=index, title=title, kind=kind))
        return True

    user32.EnumWindows(callback, 0)
    return windows


def main_monitor_work_area():
    """(left, top, right, bottom) of the main monitor, minus the taskbar."""
    rect = W.RECT()
    user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
    return rect.left, rect.top, rect.right, rect.bottom


def best_grid(n, width, height, aspect=GAME_ASPECT):
    """Columns and rows that show n game screens of the given aspect ratio as large as possible."""
    best = None
    for cols in range(1, n + 1):
        rows = math.ceil(n / cols)
        cell_w, cell_h = width / cols, height / rows
        shown_area = min(cell_w, cell_h * aspect) * min(cell_h, cell_w / aspect)
        if best is None or shown_area > best[0] + 1e-6:
            best = (shown_area, cols, rows)
    return best[1], best[2]


def invisible_borders(hwnd):
    """Windows 10/11 windows have invisible resize borders; returns their (left, top, right, bottom) sizes."""
    outer = W.RECT()
    visible = W.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(outer))
    if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(visible),
                                    ctypes.sizeof(visible)) != 0:
        return 0, 0, 0, 0
    return (visible.left - outer.left, visible.top - outer.top,
            outer.right - visible.right, outer.bottom - visible.bottom)


def place_window(hwnd, x, y, w, h):
    """Moves a window so its visible part covers exactly (x, y, w, h), without stealing focus."""
    if user32.IsIconic(hwnd) or user32.IsZoomed(hwnd):
        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)  # un-minimize / un-maximize first
    left, top, right, bottom = invisible_borders(hwnd)
    user32.SetWindowPos(hwnd, HWND_TOP, x - left, y - top, w + left + right, h + top + bottom,
                        SWP_NOACTIVATE | SWP_NOOWNERZORDER)


def tile_dolphin_windows():
    """
    Arranges the game windows in a grid filling the main monitor (dolphin0 top-left) and minimizes the
    Dolphin main windows. Returns (tuple of game window handles, cols, rows, number minimized).
    """
    windows = find_dolphin_windows()
    games = sorted((w for w in windows if w["kind"] == "game"), key=lambda w: (w["index"], w["hwnd"]))
    if not games:
        return (), 0, 0, 0

    left, top, right, bottom = main_monitor_work_area()
    width, height = right - left, bottom - top
    cols, rows = best_grid(len(games), width, height)
    for i, win in enumerate(games):
        row, col = divmod(i, cols)
        x0, x1 = left + col * width // cols, left + (col + 1) * width // cols
        y0, y1 = top + row * height // rows, top + (row + 1) * height // rows
        place_window(win["hwnd"], x0, y0, x1 - x0, y1 - y0)

    # Only minimize a main window if that Dolphin has a separate game window, so a game is never hidden.
    game_pids = {w["pid"] for w in games}
    minimized = 0
    for win in windows:
        if win["kind"] == "main" and win["pid"] in game_pids and not user32.IsIconic(win["hwnd"]):
            user32.ShowWindow(win["hwnd"], SW_SHOWMINNOACTIVE)
            minimized += 1

    return tuple(sorted(w["hwnd"] for w in games)), cols, rows, minimized


def game_window_signature():
    return tuple(sorted(w["hwnd"] for w in find_dolphin_windows() if w["kind"] == "game"))


# ---------------------------------------------------------------------------------------------------------------
# Formatting

def format_duration(seconds):
    seconds = int(max(0, seconds))
    return f"{seconds // 3600}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def format_time_ago(timestamp):
    when = datetime.fromtimestamp(timestamp)
    clock = when.strftime("%H:%M:%S") if when.date() == datetime.now().date() else when.strftime("%d %b %H:%M")
    minutes = int((time.time() - timestamp) // 60)
    if minutes < 1:
        ago = "just now"
    elif minutes < 120:
        ago = f"{minutes} min ago"
    else:
        ago = f"{minutes // 60} h {minutes % 60} min ago"
    return f"{clock} ({ago})"


def line_tag(line):
    if line.startswith("[panel]"):
        return "panel"
    if "Traceback" in line or "Error" in line or "Exception" in line:
        return "error"
    if "Saved resume checkpoint" in line or "Training stopped" in line or "Resumed from checkpoint" in line:
        return "good"
    return ""


# ---------------------------------------------------------------------------------------------------------------
# The panel

class ControlPanel:
    def __init__(self, root):
        self.root = root
        root.title("Mario Kart Wii AI - Training Control Panel")
        root.geometry("960x640")
        root.minsize(720, 460)

        self.proc = None
        self.running = False
        self.output_queue = queue.Queue()
        self.started_at = None
        self.ended_at = None
        self.stop_requested_at = None
        self.force_stopped = False
        self.close_when_done = False
        self.saw_stopped_message = False
        self.final_status = "Stopped"

        self.steps = None
        self.episodes = None
        self.avg_score = None
        self.fps = None
        self.last_checkpoint_time = None
        self.last_checkpoint_steps = None
        self.run_dir = None
        self.resumable_dir = None

        self._last_seen_signature = ()
        self._last_tiled_signature = ()

        self._build_ui()
        self._refresh_resumable()
        self._update_status()
        self._update_buttons()

        root.protocol("WM_DELETE_WINDOW", self.on_close)
        root.after(100, self._poll_output)
        root.after(1000, self._tick)
        root.after(AUTO_TILE_POLL_MS, self._auto_tile_poll)

    # ---- layout

    def _build_ui(self):
        pad = dict(padx=8, pady=4)

        bar = ttk.Frame(self.root)
        bar.pack(fill="x", **pad)
        self.start_btn = ttk.Button(bar, text="Start new run", command=self.start_new_run)
        self.resume_btn = ttk.Button(bar, text="Resume", command=self.resume_run)
        self.stop_btn = ttk.Button(bar, text="Stop", command=self.stop_clicked)
        self.tile_btn = ttk.Button(bar, text="Re-tile windows", command=self.retile_clicked)
        for button in (self.start_btn, self.resume_btn, self.stop_btn, self.tile_btn):
            button.pack(side="left", padx=(0, 6))

        self.topmost_var = tk.BooleanVar(value=False)
        self.auto_tile_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Keep panel on top", variable=self.topmost_var,
                        command=lambda: self.root.attributes("-topmost", self.topmost_var.get())).pack(side="right")
        ttk.Checkbutton(bar, text="Auto-arrange Dolphin windows",
                        variable=self.auto_tile_var).pack(side="right", padx=(0, 12))

        status = ttk.LabelFrame(self.root, text="Status")
        status.pack(fill="x", **pad)
        fields = [("status", "Status"), ("elapsed", "Elapsed (this session)"), ("steps", "Steps"),
                  ("episodes", "Episodes (races)"), ("score", "Avg score (last 50 races)"), ("fps", "Speed"),
                  ("checkpoint", "Last checkpoint"), ("run_dir", "Run folder")]
        self.status_vars = {}
        for i, (key, label) in enumerate(fields):
            row, col = i % 4, (i // 4) * 2
            ttk.Label(status, text=label + ":").grid(row=row, column=col, sticky="w", padx=(10, 4), pady=2)
            var = tk.StringVar(value="-")
            ttk.Label(status, textvariable=var, font=("Segoe UI", 9, "bold") if key == "status" else None
                      ).grid(row=row, column=col + 1, sticky="w", padx=(0, 20), pady=2)
            self.status_vars[key] = var
        status.columnconfigure(1, weight=1)
        status.columnconfigure(3, weight=1)

        self.message_var = tk.StringVar()
        ttk.Label(self.root, textvariable=self.message_var, foreground="#555555").pack(fill="x", padx=10)

        out = ttk.LabelFrame(self.root, text="BTR.py output")
        out.pack(fill="both", expand=True, **pad)
        self.output = scrolledtext.ScrolledText(out, wrap="word", font=("Consolas", 9), state="disabled", height=20)
        self.output.pack(fill="both", expand=True, padx=4, pady=4)
        self.output.tag_configure("panel", foreground="#1f5fbf")
        self.output.tag_configure("error", foreground="#c0392b")
        self.output.tag_configure("good", foreground="#1e8449")

    # ---- buttons

    def start_new_run(self):
        if self.running:
            return
        latest = latest_run_dir()
        if latest is not None and (latest / RESUME_CHECKPOINT_NAME).exists():
            if not messagebox.askyesno(
                    "Start new run",
                    f"This starts a brand new run in a new folder.\n\n"
                    f"After that, Resume will continue the new run, not {latest.name} "
                    f"(its files and 250k-step snapshots are kept).\n\nStart a new run?", icon="warning"):
                return
        self._launch(resume=False)

    def resume_run(self):
        if not self.running:
            self._launch(resume=True)

    def stop_clicked(self):
        if not self.running:
            return
        if self.stop_requested_at is None:
            try:
                STOP_REQUEST_FILE.write_text("stop\n")
            except OSError as e:
                messagebox.showerror("Stop failed", f"Couldn't create {STOP_REQUEST_FILE}:\n{e}")
                return
            self.stop_requested_at = time.time()
            self._append_lines([("[panel] Stop requested: BTR.py will save a checkpoint, then close Dolphin.",
                                 "panel")])
        elif time.time() - self.stop_requested_at >= FORCE_STOP_AFTER_SECONDS:
            if messagebox.askyesno(
                    "Force stop",
                    "Training still hasn't finished stopping.\n\nForce stop now? This ends BTR.py and the "
                    "Dolphin instances immediately without saving a new checkpoint (the last saved one is kept).",
                    icon="warning"):
                self._force_stop()
        self._update_status()
        self._update_buttons()

    def retile_clicked(self):
        self._tile(manual=True)

    # ---- running BTR.py

    def _launch(self, resume):
        leftovers = project_dolphin_pids()
        if leftovers:
            if not messagebox.askokcancel(
                    "Dolphin already running",
                    f"{len(leftovers)} Dolphin instance(s) from this project are already running (left over from "
                    f"an earlier session, or another training run in a terminal).\n\n"
                    f"Close them and start?", icon="warning"):
                return
            kill_project_dolphins()
            time.sleep(1.0)

        remove_stop_request_file()
        cmd = PYTHON_CMD + [str(BTR_SCRIPT)] + (["--resume"] if resume else [])
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
        try:
            self.proc = subprocess.Popen(cmd, cwd=str(REPO_DIR), env=env, stdin=subprocess.DEVNULL,
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         creationflags=CREATE_NO_WINDOW,
                                         text=True, encoding="utf-8", errors="replace", bufsize=1)
        except OSError as e:
            messagebox.showerror("Couldn't start training", f"Running {' '.join(cmd)} failed:\n{e}")
            return

        self.running = True
        self.started_at, self.ended_at = time.time(), None
        self.stop_requested_at = None
        self.force_stopped = False
        self.saw_stopped_message = False
        self.steps = self.episodes = self.avg_score = self.fps = None
        self.last_checkpoint_time = self.last_checkpoint_steps = None
        self.run_dir = None
        self._last_seen_signature = self._last_tiled_signature = ()
        self.message_var.set("")

        self._append_lines([(f"[panel] {datetime.now():%Y-%m-%d %H:%M:%S}  Running: {' '.join(cmd)}", "panel")])
        threading.Thread(target=self._read_output, args=(self.proc,), daemon=True).start()
        self._update_status()
        self._update_buttons()

    def _read_output(self, proc):
        """Background thread: forwards BTR.py's output lines to the UI thread."""
        for line in proc.stdout:
            self.output_queue.put(("line", line.rstrip("\r\n")))
        proc.wait()
        self.output_queue.put(("exit", proc.returncode))

    def _force_stop(self):
        self.force_stopped = True
        self._append_lines([("[panel] Force stopping BTR.py and Dolphin...", "panel")])
        if self.proc is not None and self.proc.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.proc.pid)],
                           capture_output=True, creationflags=CREATE_NO_WINDOW)
        kill_project_dolphins()
        remove_stop_request_file()

    def _handle_exit(self, code):
        self.running = False
        self.ended_at = time.time()
        remove_stop_request_file()  # in case BTR.py ended before it could remove it

        if self.force_stopped:
            self.final_status = "Stopped (forced, no new checkpoint)"
        elif self.saw_stopped_message:
            self.final_status = "Stopped (checkpoint saved)"
        elif code == 0:
            self.final_status = "Finished"
        else:
            self.final_status = f"Exited with error code {code} - see output"
        self.stop_requested_at = None
        self._append_lines([(f"[panel] BTR.py exited (code {code}).", "panel")])

        leftovers = project_dolphin_pids()
        if leftovers:
            if self.close_when_done or messagebox.askyesno(
                    "Dolphin still open",
                    f"BTR.py has exited, but {len(leftovers)} Dolphin instance(s) are still open.\n\nClose them?"):
                kill_project_dolphins()

        if self.close_when_done:
            self.root.destroy()
            return
        self._refresh_resumable()
        self._update_status()
        self._update_buttons()

    def _poll_output(self):
        pending = []
        try:
            for _ in range(2000):
                kind, value = self.output_queue.get_nowait()
                if kind == "line":
                    self._parse_line(value)
                    pending.append((value, line_tag(value)))
                else:
                    self._append_lines(pending)
                    pending = []
                    self._handle_exit(value)
                    if not self.root.winfo_exists():
                        return
        except queue.Empty:
            pass
        except tk.TclError:
            return  # window was closed
        self._append_lines(pending)
        self.root.after(100, self._poll_output)

    def _parse_line(self, line):
        match = AVG_RE.search(line)
        if match:
            self.avg_score, self.fps = match.group(1), match.group(3)
            self.steps, self.episodes = int(match.group(2)), int(match.group(4))
            return
        match = SAVED_RE.search(line)
        if match:
            self.last_checkpoint_time = time.time()
            self.last_checkpoint_steps = self.steps = int(match.group(1))
            return
        match = RESUMED_RE.search(line)
        if match:
            self.last_checkpoint_steps = self.steps = int(match.group(1))
            return
        match = DIR_RE.match(line.strip())
        if match:
            self.run_dir = match.group(1).strip()
            checkpoint = REPO_DIR / self.run_dir / RESUME_CHECKPOINT_NAME
            if checkpoint.exists():
                self.last_checkpoint_time = checkpoint.stat().st_mtime
            return
        if line.startswith("Training stopped."):
            self.saw_stopped_message = True

    def _append_lines(self, items):
        if not items:
            return
        at_bottom = self.output.yview()[1] >= 0.999
        self.output.configure(state="normal")
        for text, tag in items:
            self.output.insert("end", text + "\n", tag)
        excess = int(self.output.index("end-1c").split(".")[0]) - MAX_OUTPUT_LINES
        if excess > 0:
            self.output.delete("1.0", f"{excess + 1}.0")
        self.output.configure(state="disabled")
        if at_bottom:
            self.output.see("end")

    # ---- window arranging

    def _tile(self, manual=False):
        try:
            signature, cols, rows, minimized = tile_dolphin_windows()
        except Exception as e:
            self.message_var.set(f"Arranging windows failed: {e}")
            return
        if not signature:
            if manual:
                self.message_var.set("No Dolphin game windows found.")
            return
        self._last_tiled_signature = signature
        text = f"Arranged {len(signature)} game window(s) in a {cols}x{rows} grid"
        if minimized:
            text += f" and minimized {minimized} Dolphin main window(s)"
        self.message_var.set(text + f"  ({datetime.now():%H:%M:%S})")

    def _auto_tile_poll(self):
        """While training runs, arrange the windows whenever the set of game windows changes and has settled
        (all of them appeared, or an instance was restarted). Moving windows yourself doesn't trigger it."""
        try:
            if self.running and self.auto_tile_var.get():
                signature = game_window_signature()
                if (signature and signature == self._last_seen_signature
                        and signature != self._last_tiled_signature):
                    self._tile()
                self._last_seen_signature = signature
        except Exception as e:
            self.message_var.set(f"Arranging windows failed: {e}")
        self.root.after(AUTO_TILE_POLL_MS, self._auto_tile_poll)

    # ---- status

    def _refresh_resumable(self):
        latest = latest_run_dir()
        checkpoint = latest / RESUME_CHECKPOINT_NAME if latest is not None else None
        self.resumable_dir = latest if checkpoint is not None and checkpoint.exists() else None
        if self.running:
            return
        if self.resumable_dir is not None:
            self.run_dir = self.resumable_dir.name
            self.last_checkpoint_time = checkpoint.stat().st_mtime
            self.message_var.set(f"Resume will continue {self.resumable_dir.name}.")
        elif latest is not None:
            self.message_var.set(f"The newest run folder, {latest.name}, has no checkpoint yet, so there's nothing "
                                 f"to resume (BTR.py --resume always continues the newest folder).")
        else:
            self.message_var.set("No resumable run yet: Resume is available once a run has saved a checkpoint "
                                 "(every 30 minutes, and when you press Stop).")

    def _update_status(self):
        v = self.status_vars
        if self.running and self.stop_requested_at is not None:
            v["status"].set("Stopping - saving checkpoint, then closing Dolphin...")
        elif self.running:
            v["status"].set("Running")
        else:
            v["status"].set(self.final_status)

        if self.started_at is not None:
            v["elapsed"].set(format_duration((self.ended_at or time.time()) - self.started_at))
        else:
            v["elapsed"].set("-")
        v["steps"].set(f"{self.steps:,}" if self.steps is not None else "-")
        v["episodes"].set(f"{self.episodes:,}" if self.episodes is not None else "-")
        v["score"].set(self.avg_score if self.avg_score is not None else "-")
        v["fps"].set(f"{self.fps} steps/s" if self.fps is not None else "-")

        if self.last_checkpoint_time is not None:
            text = format_time_ago(self.last_checkpoint_time)
            if self.last_checkpoint_steps is not None:
                text += f" at step {self.last_checkpoint_steps:,}"
            v["checkpoint"].set(text)
        else:
            v["checkpoint"].set("none yet" if self.running else "-")
        v["run_dir"].set(self.run_dir or "-")

    def _update_buttons(self):
        def enable(button, on):
            button.state(["!disabled"] if on else ["disabled"])

        enable(self.start_btn, not self.running)
        enable(self.resume_btn, not self.running and self.resumable_dir is not None)
        if self.running and self.stop_requested_at is not None:
            can_force = time.time() - self.stop_requested_at >= FORCE_STOP_AFTER_SECONDS
            self.stop_btn.configure(text="Force stop" if can_force else "Stopping...")
            enable(self.stop_btn, can_force)
        else:
            self.stop_btn.configure(text="Stop")
            enable(self.stop_btn, self.running)

    def _tick(self):
        try:
            self._update_status()
            self._update_buttons()
        except tk.TclError:
            return
        self.root.after(1000, self._tick)

    # ---- closing

    def on_close(self):
        if not self.running:
            self.root.destroy()
            return
        if self.stop_requested_at is None:
            # BTR.py's output goes to this panel, so it can't keep running once the panel is gone
            if messagebox.askyesno(
                    "Training is running",
                    "Training is still running.\n\nStop it now (saves a checkpoint and closes Dolphin) and close "
                    "the panel when that has finished?\n\nChoose No to keep the panel open.", icon="warning"):
                self.close_when_done = True
                self.stop_clicked()
        elif messagebox.askyesno(
                "Still stopping",
                "Training is still saving its checkpoint and closing Dolphin. The panel will close by itself "
                "when that's done.\n\nForce quit now instead? The newest progress may not be saved.",
                icon="warning"):
            self.close_when_done = True
            self._force_stop()


def main():
    make_dpi_aware()
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except tk.TclError:
        pass
    ControlPanel(root)
    root.mainloop()


if __name__ == "__main__":
    main()
