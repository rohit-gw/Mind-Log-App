"""
MindLog — Standalone Windows Desktop Application Launcher
Runs the exact MindLog application (Login, Qwen2.5-0.5B LLM, 7-language Voice,
Speak mic tab, Plotly Mood Charts, Somatic Interventions) inside a dedicated
borderless desktop app window (no browser tabs, no URL bar, no terminal).

Launch via:
    MindLog_Desktop.vbs   (or)   python mindlog/desktop_app.py
"""
from __future__ import annotations

import ctypes
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import tkinter as tk

HERE = os.path.dirname(os.path.abspath(__file__))
APP_SCRIPT = os.path.join(HERE, "app.py")
PROFILE_DIR = os.path.join(HERE, ".desktop_app_profile")
LOG_PATH = os.path.join(HERE, "mindlog_desktop.log")

# Redirect None stdio when launched via pythonw.exe
if sys.stdout is None:
    sys.stdout = open(LOG_PATH, "a", encoding="utf-8", buffering=1)
if sys.stderr is None:
    sys.stderr = sys.stdout


def _find_free_port(preferred: int = 8515) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _find_app_browser() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def _find_python_exe() -> str:
    if os.path.basename(sys.executable).lower() == "pythonw.exe":
        py = os.path.join(os.path.dirname(sys.executable), "python.exe")
        if os.path.isfile(py):
            return py
    return sys.executable


class SplashWindow(tk.Tk):
    """Lightweight dark-navy startup splash shown while MindLog engine boots."""

    def __init__(self) -> None:
        super().__init__()
        self.overrideredirect(True)
        w, h = 380, 170
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
        self.configure(bg="#0D1B2A", highlightthickness=1, highlightbackground="#00C9B1")

        tk.Label(
            self,
            text="🧠  MindLog",
            bg="#0D1B2A",
            fg="#FFFFFF",
            font=("Segoe UI", 20, "bold"),
        ).pack(pady=(30, 4))

        tk.Label(
            self,
            text="your AI friend who actually listens 💙",
            bg="#0D1B2A",
            fg="#00C9B1",
            font=("Segoe UI", 9, "italic"),
        ).pack(pady=(0, 14))

        self.lbl_status = tk.Label(
            self,
            text="Starting local MindLog desktop engine…",
            bg="#0D1B2A",
            fg="#CCD6E0",
            font=("Segoe UI", 9),
        )
        self.lbl_status.pack()

    def set_status(self, msg: str) -> None:
        if self.winfo_exists():
            self.lbl_status.configure(text=msg)


def _wait_for_health(port: int, server_proc: subprocess.Popen, timeout: int = 35) -> bool:
    url = f"http://127.0.0.1:{port}/_stcore/health"
    deadline = time.time() + timeout
    while time.time() < deadline:
        if server_proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if "ok" in resp.read().decode("utf-8", errors="ignore").lower():
                    return True
        except Exception:
            pass
        time.sleep(0.35)
    return False


def main() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    browser_exe = _find_app_browser()
    port = _find_free_port(8515)
    app_url = f"http://127.0.0.1:{port}"
    python_exe = _find_python_exe()

    os.makedirs(PROFILE_DIR, exist_ok=True)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0

    log_file = open(LOG_PATH, "a", encoding="utf-8", buffering=1)
    server_proc = subprocess.Popen(
        [
            python_exe,
            "-m",
            "streamlit",
            "run",
            APP_SCRIPT,
            "--server.port",
            str(port),
            "--server.address",
            "127.0.0.1",
            "--server.headless",
            "true",
            "--browser.gatherUsageStats",
            "false",
        ],
        cwd=HERE,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        creationflags=flags,
    )

    splash = SplashWindow()
    state = {"done": False, "ok": False}

    def _boot_worker():
        state["ok"] = _wait_for_health(port, server_proc, timeout=35)
        state["done"] = True

    def _poll_splash():
        if state["done"]:
            splash.destroy()
        else:
            splash.after(80, _poll_splash)

    threading.Thread(target=_boot_worker, daemon=True).start()
    splash.after(80, _poll_splash)
    splash.mainloop()

    if not state["ok"]:
        try:
            server_proc.terminate()
        except Exception:
            pass
        err_box = tk.Tk()
        err_box.withdraw()
        from tkinter import messagebox
        messagebox.showerror(
            "MindLog Desktop",
            f"Could not start the local MindLog server.\nCheck log at:\n{LOG_PATH}",
        )
        err_box.destroy()
        return

    try:
        if browser_exe:
            # Dedicated user-data-dir ensures a separate standalone window process
            # that blocks until the user closes the MindLog desktop window.
            win_proc = subprocess.Popen(
                [
                    browser_exe,
                    f"--app={app_url}",
                    f"--user-data-dir={PROFILE_DIR}",
                    "--window-size=1260,820",
                    "--no-first-run",
                    "--no-default-browser-check",
                ]
            )
            win_proc.wait()
        else:
            import webbrowser
            webbrowser.open(app_url)
            server_proc.wait()
    finally:
        if server_proc.poll() is None:
            server_proc.terminate()
            try:
                server_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_proc.kill()
        log_file.close()


if __name__ == "__main__":
    main()
