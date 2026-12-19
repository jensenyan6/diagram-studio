"""One private Chromium pipe per sequential rendering job. No listening port."""
import base64
import json
import os
from contextlib import suppress
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
import time


# Each renderer signals completion by publishing its existing check result.
_READY = """(async () => {
  const ready = () => document.getElementById('render-error') ||
    document.getElementById('lint')?.textContent ||
    document.getElementById('check')?.textContent ||
    document.documentElement.dataset.ready === '1' ||
    document.getElementById('__report')?.textContent?.startsWith('[');
  if (!ready()) await new Promise(resolve => {
    const observer = new MutationObserver(() => {
      if (ready()) { observer.disconnect(); resolve(); }
    });
    observer.observe(document, {subtree:true, childList:true, attributes:true, characterData:true});
  });
  await document.fonts.ready;
  return document.documentElement.outerHTML;
})()"""


def _launch(browser, profile):
    flags = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
             "--remote-debugging-pipe", "--no-first-run", "--no-default-browser-check",
             f"--user-data-dir={profile}", "about:blank"]
    if os.name == "nt":
        import msvcrt
        read, send = os.pipe()
        receive, write = os.pipe()
        try:
            handles = [msvcrt.get_osfhandle(fd) for fd in (read, write)]
            for handle in handles:
                os.set_handle_inheritable(handle, True)
            info = subprocess.STARTUPINFO()
            info.lpAttributeList = {"handle_list": handles}
            flags.insert(1, "--remote-debugging-io-pipes=" + ",".join(map(str, handles)))
            proc = subprocess.Popen(flags, startupinfo=info, creationflags=subprocess.CREATE_NO_WINDOW,
                                    stderr=subprocess.DEVNULL)
            return proc, os.fdopen(send, "wb"), os.fdopen(receive, "rb")
        except BaseException:
            os.close(send)
            os.close(receive)
            raise
        finally:
            os.close(read)
            os.close(write)
    # Set up Chrome's fd 3/4 in a clean child, not in a threaded parent's preexec_fn.
    setup = ("import os,sys;os.dup2(0,3);os.dup2(1,4);"
             "os.dup2(2,1);os.execv(sys.argv[1],sys.argv[1:])")
    proc = subprocess.Popen([sys.executable, "-B", "-c", setup, *flags],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return proc, proc.stdin, proc.stdout


def _reader(stream, replies):
    pending = bytearray()
    try:
        while chunk := stream.read1(65536):
            parts = chunk.split(b"\0")
            pending.extend(parts[0])
            for part in parts[1:]:
                message = json.loads(pending)
                if "id" in message or message.get("method") == "Page.loadEventFired":
                    replies.put(message)
                pending = bytearray(part)
    except (OSError, ValueError):
        pass  # The waiting caller treats a broken or malformed stream as a disconnect.
    finally:
        replies.put(None)


class BrowserSession:
    def __init__(self, browser):
        self.browser = browser
        self.process = None
        self.starts = 0
        self.disabled = False
        self.serial = 0

    def start(self):
        self.profile = tempfile.TemporaryDirectory(prefix="diagram-browser-")
        try:
            self.process, self.send, self.receive = _launch(self.browser, self.profile.name)
        except BaseException:
            self.profile.cleanup()
            raise
        self.starts += 1
        self.replies = queue.Queue()
        self.reader = threading.Thread(target=_reader, args=(self.receive, self.replies), daemon=True)
        self.reader.start()
        self.deadline = time.monotonic() + 5
        self.call("Browser.getVersion")

    def close(self):
        if self.process is None:
            return
        proc, self.process = self.process, None
        try:
            with suppress(OSError):
                self.send.close()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        finally:
            self.reader.join(timeout=2)
            self.receive.close()
            self.profile.cleanup()

    def next_message(self):
        try:
            reply = self.replies.get(timeout=max(0, self.deadline-time.monotonic()))
        except queue.Empty:
            raise TimeoutError("浏览器管道响应超时") from None
        if reply is None:
            raise OSError("浏览器管道已关闭")
        if reply.get("method") == "Page.loadEventFired":
            self.loaded = reply.get("sessionId")
        return reply

    def call(self, method, params=None, session=None):
        self.serial += 1
        command = dict(id=self.serial, method=method, params=params or {})
        if session:
            command["sessionId"] = session
        self.send.write(json.dumps(command).encode() + b"\0")
        self.send.flush()
        while True:
            reply = self.next_message()
            if reply.get("id") == self.serial:
                if "error" in reply:
                    raise OSError(f"{method}: {reply['error']}")
                return reply["result"]

    def render(self, args, timeout):
        for attempt in range(2):
            try:
                if self.process is None:
                    self.start()
                self.deadline = time.monotonic() + timeout
                return self.page(args)
            except OSError as exc:
                self.close()
                if attempt or self.serial <= 1:
                    self.disabled = True
                    print(f"浏览器复用不可用，回退到独立进程（{exc}）", file=sys.stderr)
                    return None

    def page(self, args):
        flags = dict(arg[2:].split("=", 1) for arg in args[1:-1] if "=" in arg)
        width, height = map(int, flags.get("window-size", "800,600").split(","))
        scale = float(flags.get("force-device-scale-factor", "1"))
        context = self.call("Target.createBrowserContext")["browserContextId"]
        target = self.call("Target.createTarget", {"url":"about:blank", "browserContextId":context})["targetId"]
        session = self.call("Target.attachToTarget", {"targetId":target, "flatten":True})["sessionId"]
        metrics = dict(width=width, height=height, deviceScaleFactor=scale, mobile=False)
        self.call("Emulation.setDeviceMetricsOverride", metrics, session)
        self.call("Page.enable", session=session)
        self.loaded = None
        nav = self.call("Page.navigate", {"url":args[-1]}, session)
        if "errorText" in nav:
            raise OSError(nav["errorText"])
        while self.loaded != session:
            self.next_message()
        result = self.call("Runtime.evaluate", dict(expression=_READY, awaitPromise=True,
                           returnByValue=True), session)
        if "exceptionDetails" in result:
            raise OSError("浏览器未取得页面渲染结果")
        html = result["result"].get("value")
        if not isinstance(html, str):
            raise OSError("页面没有返回渲染报告")
        if "screenshot" in flags:
            png = self.call("Page.captureScreenshot", {"format":"png"}, session)
            Path(flags["screenshot"]).write_bytes(base64.b64decode(png["data"]))
        self.call("Target.disposeBrowserContext", {"browserContextId":context})
        return subprocess.CompletedProcess(args, 0, html if "--dump-dom" in args else "", "")
