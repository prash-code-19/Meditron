"""Run Meditron in its own desktop window instead of a web browser."""
import os
import socket
import subprocess
import sys
import time
import urllib.request

import webview

APP_DIR = os.path.dirname(os.path.abspath(__file__))


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for(url: str, server: subprocess.Popen, timeout: float = 120) -> None:
    # Ignore any system proxy: the server is on this computer.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    end = time.time() + timeout
    while time.time() < end:
        if server.poll() is not None:
            sys.exit("Meditron stopped while starting. See the error above.")
        try:
            opener.open(url, timeout=2)
            return
        except OSError:
            time.sleep(0.5)
    server.terminate()
    sys.exit("Meditron did not start in time.")


def main() -> None:
    port = free_port()
    server = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py",
         "--server.address", "127.0.0.1", "--server.port", str(port),
         "--server.headless", "true", "--browser.gatherUsageStats", "false"],
        cwd=APP_DIR,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        wait_for(url + "/_stcore/health", server)
        webview.settings["ALLOW_DOWNLOADS"] = True  # needed for the Excel report
        webview.create_window("Meditron", url, width=1400, height=900)
        webview.start()
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
