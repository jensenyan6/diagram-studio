"""Resolve a local Chromium CLI without opening the user's browser session."""
from contextlib import contextmanager
from contextvars import ContextVar
import json
import os
import secrets
from pathlib import Path
import re
import shutil
import subprocess
import sys


_current = ContextVar("diagram_browser", default=None)
_RELAY = "_DIAGRAM_CHILD_PIPE"


@contextmanager
def browser_job():
    """Lazy, nestable lifetime for one CLI task or a sequential batch."""
    existing = _current.get()
    if existing is not None or os.environ.get("DIAGRAM_STUDIO_REUSE") == "0":
        yield existing
        return
    from browser_session import BrowserSession
    session = BrowserSession(None)
    token = _current.set(session)
    try:
        yield session
    finally:
        _current.reset(token)
        session.close()


def run_renderer(command, *, env, **kwargs):
    """Relay compatibility renderer requests over its private stdio pipes."""
    session = _current.get()
    if not session or session.disabled or not env.get("CHROME"):
        return subprocess.run(command, env=env, **kwargs)
    prefix = secrets.token_hex(16)
    output = []
    with subprocess.Popen(command, env=dict(env, **{_RELAY: prefix}),
                          stdin=subprocess.PIPE, **kwargs) as child:
        try:
            for line in child.stdout:
                if not line.startswith(prefix):
                    output.append(line)
                    continue
                args, timeout = json.loads(line[len(prefix):])
                if args[0] != session.browser or not args[-1].startswith("file:"):
                    raise ValueError("渲染子进程必须使用本次选定的浏览器和本地页面")
                result = run_browser(args, timeout=timeout, text=True, capture_output=True,
                                     encoding="utf-8", errors="replace")
                child.stdin.write(json.dumps([result.returncode, result.stdout, result.stderr]) + "\n")
                child.stdin.flush()
        except BaseException:
            child.kill()
            raise
    return subprocess.CompletedProcess(command, child.returncode, "".join(output))


def run_browser(args, **kwargs):
    if args[-1].startswith("file:") and "--headless=new" in args:
        timeout = kwargs.get("timeout", 90)
        if prefix := os.environ.get(_RELAY):
            print(prefix + json.dumps([args, timeout]), flush=True)
            return subprocess.CompletedProcess(args, *json.loads(sys.stdin.readline()))
        session = _current.get()
        if session and not session.disabled and args[0] == session.browser:
            result = session.render(args, timeout)
            if result is not None:
                return result
    return subprocess.run(args, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), **kwargs)


SHELLS = ("chrome-headless-shell", "headless_shell", "chromium-headless-shell")


def is_shell(path):
    return Path(path).stem.lower() in SHELLS


def cached_shells(platform, home, env):
    """Only inspect known cache layouts, never recurse through a project."""
    if platform == "darwin":
        cache, os_id, ext = home / "Library/Caches", "mac", ""
    elif platform == "win32":
        cache, os_id, ext = Path(env.get("LOCALAPPDATA") or home / "AppData/Local"), "win", ".exe"
    else:
        cache, os_id, ext = Path(env.get("XDG_CACHE_HOME") or home / ".cache"), "linux", ""
    puppeteer = Path(env.get("PUPPETEER_CACHE_DIR") or home / ".cache/puppeteer")
    playwright = env.get("PLAYWRIGHT_BROWSERS_PATH") or cache / "ms-playwright"
    roots = [
        (puppeteer / "chrome-headless-shell", os_id + "*-*"),
        (Path(playwright), "chromium_headless_shell-*"),
    ]
    for root, pattern in roots:
        if not root.is_absolute() or not root.is_dir():
            continue
        builds = sorted(root.glob(pattern), reverse=True,
                        key=lambda p: tuple(map(int, re.findall(r"\d+", p.name.split("-", 1)[-1]))))
        for build in builds:
            yield from build.glob(f"chrome-headless-shell-{os_id}*/chrome-headless-shell{ext}")
            yield from build.glob(f"chrome-{os_id}*/headless_shell{ext}")


def desktops(platform, home, env):
    if platform == "darwin":
        for root in (Path("/Applications"), home / "Applications"):
            for app in ("Google Chrome", "Chromium", "Microsoft Edge"):
                yield root / (app + ".app") / "Contents/MacOS" / app
    if platform == "win32":
        for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            if env.get(key):
                for app in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe",
                            "Chromium/Application/chrome.exe"):
                    yield Path(env[key]) / app
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "msedge", "microsoft-edge", "microsoft-edge-stable", "chrome"):
        yield shutil.which(name)


def executable(path):
    return path and Path(path).is_file() and os.access(path, os.X_OK)


def usable_shell(path):
    if not executable(path):
        return False
    try:
        return run_browser([str(path), "--version"], capture_output=True, timeout=4).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def find_chrome():
    session = _current.get()
    if session is None:
        return _discover()
    if session.browser is None:
        session.browser = _discover()
    return session.browser


def _discover():
    override = os.environ.get("CHROME")
    if override:
        path = shutil.which(os.path.expanduser(override))
        return str(Path(path).absolute()) if path else None
    for name in SHELLS:
        path = shutil.which(name)
        if usable_shell(path):
            return path
    context = sys.platform, Path.home(), os.environ
    for path in cached_shells(*context):
        if usable_shell(path):
            return str(path)
    if os.environ.get("DIAGRAM_STUDIO_SHELL_ONLY") == "1":
        return None
    return next((str(p) for p in desktops(*context) if executable(p)), None)


def find_browser():
    path = find_chrome()
    if path:
        return path
    if os.environ.get("CHROME"):
        raise ValueError("CHROME 指定的文件不存在或不可执行，请检查路径或取消设置")
    if os.environ.get("DIAGRAM_STUDIO_SHELL_ONLY") == "1":
        raise ValueError("未找到可用的 Headless Shell，已禁用桌面浏览器回退，请用 CHROME 指定专用无头浏览器")
    raise ValueError("缺少 Headless Shell、Chrome、Chromium 或 Edge，设置 CHROME 后重试")
