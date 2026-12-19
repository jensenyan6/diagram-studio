"""The CLI job owns the browser, including calls from legacy renderers."""
from contextlib import redirect_stderr, redirect_stdout
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import browser_runtime as runtime
from browser_session import BrowserSession
import route


class BrowserJobTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        env = patch.dict(os.environ, DIAGRAM_STUDIO_REUSE="1")
        env.start()
        self.addCleanup(env.stop)

    def browser(self):
        try:
            return runtime.find_browser()
        except ValueError as exc:
            self.skipTest(str(exc))

    def test_nested_job_and_opt_out_are_lazy(self):
        with runtime.browser_job() as job:
            with runtime.browser_job() as nested:
                self.assertIs(job, nested)
            self.assertEqual(job.starts, 0)
        with patch.dict(os.environ, DIAGRAM_STUDIO_REUSE="0"):
            with runtime.browser_job() as disabled:
                self.assertIsNone(disabled)

    def test_fallback_stops_repeated_failed_launches(self):
        args = ["browser", "--headless=new", "--dump-dom", "file:///unused"]
        with runtime.browser_job() as job, patch("browser_session._launch", side_effect=OSError) as start, \
                patch("browser_runtime.subprocess.run") as fallback, redirect_stderr(io.StringIO()):
            job.browser = args[0]
            for _ in range(2):
                self.assertIs(runtime.run_browser(args), fallback.return_value)
            self.assertTrue(job.disabled)
            start.assert_called_once()
            self.assertEqual(fallback.call_count, 2)

    def test_duplicate_stems_rejected_before_start(self):
        with patch.object(BrowserSession, "start") as start, redirect_stderr(io.StringIO()):
            self.assertEqual(route.main(["batch", "a.json", "a.mmd", "-o", str(self.root)]), 1)
            start.assert_not_called()

    def test_reuse_isolation_crash_and_cleanup(self):
        self.browser()
        html = self.root / "sample.html"
        html.write_text('<script id="lint"></script><script>'
                        'document.getElementById("lint").textContent=localStorage.last || "fresh";'
                        'localStorage.last="leak";</script>', encoding="utf-8")
        with runtime.browser_job() as job:
            args = [runtime.find_browser(), "--headless=new", "--dump-dom", html.as_uri()]
            for _ in range(2):
                result = runtime.run_browser(args, timeout=10, text=True, capture_output=True)
                self.assertIn('id="lint">fresh<', result.stdout)
            if job.disabled:
                self.skipTest("当前浏览器不支持调试管道")
            self.assertEqual(job.starts, 1)
            old = job.process
            old.kill()
            old.wait(timeout=5)
            self.assertEqual(runtime.run_browser(args, timeout=10).returncode, 0)
            self.assertEqual(job.starts, 2)
            active = job.process
            profile = Path(job.profile.name)
        self.assertIsNotNone(active.poll())
        self.assertFalse(profile.exists())

    def test_one_process_across_renderers_and_verification(self):
        self.browser()
        sources = ROOT / "assets/templates/sources"
        items = [str(sources / n) for n in ("flow-layout.json", "sequence.mmd", "swimlane.json")]
        with runtime.browser_job() as job, redirect_stdout(io.StringIO()):
            self.assertEqual(route.main(["batch", *items, "-o", str(self.root), "--keep-receipts"]), 0)
            for item in items:
                png = self.root / (Path(item).stem + ".png")
                self.assertEqual(route.main(["render", item, "-o", str(png), "--verify"]), 0)
            if job.disabled:
                self.skipTest("当前浏览器不支持调试管道")
            self.assertEqual(job.starts, 1)
            proc = job.process
        self.assertIsNotNone(proc.poll())
