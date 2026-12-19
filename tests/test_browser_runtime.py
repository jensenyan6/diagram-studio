import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import browser_runtime as runtime


class BrowserSelection(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        env = patch.dict(os.environ, {"CHROME": "", "DIAGRAM_STUDIO_SHELL_ONLY": ""})
        env.start()
        self.addCleanup(env.stop)

    def make(self, name):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(mode=0o755)
        return path

    def test_cache_layouts(self):
        for platform, name in [
            ("darwin", ".cache/puppeteer/chrome-headless-shell/mac_arm-155/chrome-headless-shell-mac-arm64/chrome-headless-shell"),
            ("darwin", "Library/Caches/ms-playwright/chromium_headless_shell-1100/chrome-mac/headless_shell"),
            ("win32", "AppData/Local/ms-playwright/chromium_headless_shell-1111/chrome-win/headless_shell.exe"),
            ("win32", ".cache/puppeteer/chrome-headless-shell/win64-155/chrome-headless-shell-win64/chrome-headless-shell.exe"),
            ("linux", ".cache/ms-playwright/chromium_headless_shell-1200/chrome-headless-shell-linux64/chrome-headless-shell"),
        ]:
            with self.subTest(name=name):
                path = self.make(name)
                self.assertIn(path, runtime.cached_shells(platform, self.home, {}))
                self.assertTrue(runtime.is_shell(path))

    def test_custom_cache_numeric_order_and_disabled_playwright(self):
        env = {"PLAYWRIGHT_BROWSERS_PATH": str(self.home)}
        files = [self.make(f"chromium_headless_shell-{i}/chrome-linux/headless_shell") for i in (100, 99)]
        self.assertEqual(list(runtime.cached_shells("linux", self.home, env)), files)
        env["PLAYWRIGHT_BROWSERS_PATH"] = "0"
        self.assertFalse(list(runtime.cached_shells("linux", self.home, env)))

    def test_host_override_and_invalid_path(self):
        path = self.make("Host Tool/browser.exe")
        os.environ["CHROME"] = str(path)
        with patch.object(runtime, "run_browser") as run:
            self.assertEqual(runtime.find_browser(), str(path))
            run.assert_not_called()
        os.environ["CHROME"] = str(path) + "-missing"
        with self.assertRaisesRegex(ValueError, "CHROME"):
            runtime.find_browser()

    def test_failed_probe_then_shell_then_desktop(self):
        shell = self.make("headless_shell")
        edge = self.make("Microsoft/Edge/Application/msedge.exe")
        self.assertIn(edge, runtime.desktops("win32", self.home, {"LOCALAPPDATA": str(self.home)}))
        with patch.object(runtime.shutil, "which", return_value=None), \
                patch.object(runtime, "cached_shells", return_value=[shell]), \
                patch.object(runtime, "desktops", return_value=[edge]) as desktop, \
                patch.object(runtime, "run_browser") as run:
            run.return_value.returncode = 0
            self.assertEqual(runtime.find_browser(), str(shell))
            desktop.assert_not_called()
            run.side_effect = subprocess.TimeoutExpired("shell", 4)
            os.environ["DIAGRAM_STUDIO_SHELL_ONLY"] = "1"
            with self.assertRaisesRegex(ValueError, "禁用"):
                runtime.find_browser()
            desktop.assert_not_called()
            os.environ["DIAGRAM_STUDIO_SHELL_ONLY"] = ""
            self.assertEqual(runtime.find_browser(), str(edge))

    def test_path_precedes_cache_and_windows_console_hidden(self):
        shell = self.make("chrome-headless-shell.exe")
        with patch.object(runtime.shutil, "which", return_value=str(shell)), \
                patch.object(runtime, "cached_shells") as cache, \
                patch.object(subprocess, "CREATE_NO_WINDOW", 0x08000000, create=True), \
                patch.object(subprocess, "run") as run:
            run.return_value.returncode = 0
            self.assertEqual(runtime.find_browser(), str(shell))
            cache.assert_not_called()
            self.assertEqual(run.call_args.kwargs["creationflags"], 0x08000000)
