"""Desktop window for PoopWatch.

Runs the dashboard server and the camera watchers in this process, and shows
the dashboard in a native window instead of a browser tab. The packaged
PoopWatch.exe starts this. From source: `python -m poopwatch desktop`.

The server listens on every network interface, so phones and other devices on
the same network can open the dashboard at http://<this PC's IP>:8420. There is
no login. The window itself talks to the server on 127.0.0.1.
"""
from __future__ import annotations

import logging
import os
import socket
import sys
import threading
import time

from .config import config

log = logging.getLogger(__name__)

HOST = "127.0.0.1"         # where the window connects
BIND_HOST = "0.0.0.0"      # where the server listens: all network interfaces


def _alert(message: str) -> None:
    """Show an error the user will see, even without a console."""
    log.error(message)
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, message, "PoopWatch", 0x10)


def _port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((BIND_HOST, port))
            return True
        except OSError:
            return False


def _wait_for_port(port: int, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((HOST, port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.2)
    return False


def _window_box() -> tuple[int, int, int, int]:
    """Left, top, width, height: most of the screen's usable area.

    Uses the work area (the screen minus the taskbar), so the window never
    starts under the taskbar. The default 1440x960 is used if Windows
    doesn't report it.
    """
    if sys.platform != "win32":
        return (None, None, 1440, 960)
    import ctypes
    from ctypes import wintypes

    rect = wintypes.RECT()
    SPI_GETWORKAREA = 0x0030
    if not ctypes.windll.user32.SystemParametersInfoW(
            SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
        return (None, None, 1440, 960)
    margin = 20
    left, top = rect.left + margin, rect.top + margin
    width = (rect.right - rect.left) - 2 * margin
    height = (rect.bottom - rect.top) - 2 * margin
    return (left, top, width, height)


def _hide_child_consoles() -> None:
    """Stop every console program this process starts from opening a window.

    Covers launches inside third-party libraries (ultralytics, for example),
    not only the ones in this project. Windows only.
    """
    if sys.platform != "win32":
        return
    import subprocess

    original_init = subprocess.Popen.__init__

    def quiet_init(self, *args, **kwargs):
        kwargs["creationflags"] = kwargs.get("creationflags", 0) | subprocess.CREATE_NO_WINDOW
        original_init(self, *args, **kwargs)

    subprocess.Popen.__init__ = quiet_init


def run(no_watch: bool = False) -> int:
    _hide_child_consoles()
    # A windowed exe has no console, so stdout and stderr can be None.
    # Logging and print calls need somewhere to write.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")

    from .__main__ import _mark_interrupted, _setup_logging

    _setup_logging(verbose=False)
    config.ensure_dirs()

    port = config.server_port
    if not _port_free(port):
        _alert(
            "PoopWatch cannot start because port %d is already in use.\n\n"
            "Another copy of PoopWatch may be running. Close it and try again."
            % port)
        return 1

    import uvicorn

    from .server import app, pool
    from .watchdog import start as start_watchdog

    _mark_interrupted()
    if not no_watch:
        pool.start()
        start_watchdog(pool)

    server = uvicorn.Server(uvicorn.Config(
        app, host=BIND_HOST, port=port, log_level="warning"))
    web = threading.Thread(target=server.run, name="dashboard", daemon=True)
    web.start()

    if not _wait_for_port(port, timeout=20):
        _alert("PoopWatch could not start its dashboard server.\n\n"
               "Details are in " + str(config.evidence_dir / "logs") + ".")
        server.should_exit = True
        return 1

    import webview

    left, top, width, height = _window_box()
    window = webview.create_window(
        "PoopWatch", "http://%s:%d" % (HOST, port),
        x=left, y=top, width=width, height=height, min_size=(1000, 700))
    tray = _start_tray(window)
    try:
        webview.start()  # blocks until the window is closed
    finally:
        log.info("window closed, shutting down")
        if tray is not None:
            try:
                tray.stop()
            except Exception:  # already stopped by the tray's Quit item
                pass
        server.should_exit = True
        web.join(timeout=5)
        if not no_watch:
            pool.stop()
    return 0


def _tray_image():
    from .icon import render

    return render(64)


def _start_tray(window):
    """Minimizing the window hides it to the notification area (bottom right).

    Clicking the tray icon brings the window back. The tray menu has Open and
    Quit. Returns the tray icon, or None if the tray could not start, in which
    case minimizing works as usual.
    """
    try:
        import pystray

        def show(icon=None, item=None):
            window.show()
            window.restore()

        def quit_app(icon, item):
            icon.stop()
            window.destroy()

        menu = pystray.Menu(
            pystray.MenuItem("Open PoopWatch", show, default=True),
            pystray.MenuItem("Quit", quit_app),
        )
        icon = pystray.Icon("PoopWatch", _tray_image(), "PoopWatch", menu)
        icon.run_detached()
    except Exception as e:  # no tray available, or pystray failed to load
        log.warning("tray icon unavailable: %s", e)
        return None

    def hide_to_tray():
        window.hide()

    window.events.minimized += hide_to_tray
    return icon
