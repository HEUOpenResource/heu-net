"""Offline regression tests. No Docker, login or browser required."""
import contextlib
import io
import os
import runpy
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

app = runpy.run_path(str(Path(__file__).with_name("heuvpn")))


class LauncherTest(unittest.TestCase):
    def test_reject_wrong_vendor_package_before_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            wrong = Path(tmp) / "launcher.deb"
            wrong.write_bytes(b"not TopSAP")
            with patch.dict(app["prepare"].__globals__, environment_checks=lambda: []), \
                    patch("subprocess.run") as run, self.assertRaisesRegex(RuntimeError, "SHA-256"):
                app["prepare"](wrong)
            run.assert_not_called()

    def test_staging_matches_dockerfile(self):
        dockerfile = Path(__file__).with_name("Dockerfile").read_text()
        self.assertIn(app["PACKAGE_HASH"], dockerfile)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "cli.deb"
            src.write_bytes(b"abc")
            with patch.dict(app["stage_package"].__globals__,
                            PACKAGE_HASH="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"):
                target = Path(tmp) / "copy.deb"
                app["stage_package"](src, target)
                self.assertEqual(target.read_bytes(), b"abc")

    def test_doctor_does_not_build_or_launch(self):
        with patch.dict(app["doctor"].__globals__, environment_checks=lambda: [(False, "test")]), \
                patch("subprocess.check_output", return_value="firefox.desktop"), \
                patch("subprocess.run") as run, contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(app["doctor"]())
            run.assert_not_called()

    def test_only_reduce_tunnel_mtu(self):
        for current in (1500, 1280, 1200):
            with self.subTest(current=current), patch.object(
                subprocess, "check_output", return_value=str(current)
            ) as read, patch.object(subprocess, "run") as write:
                with contextlib.redirect_stdout(io.StringIO()):
                    app["configure_tunnel"]("test")
                cmd = app["DOCKER"] + ["exec", "test"]
                read.assert_called_once_with(cmd + ["cat", "/sys/class/net/tun0/mtu"], text=True)
                if current > 1280:
                    write.assert_called_once_with(
                        cmd + ["ip", "link", "set", "dev", "tun0", "mtu", "1280"], check=True
                    )
                else:
                    write.assert_not_called()

    def test_order(self):
        for check, proxy_only in ((True, False), (False, False), (False, True)):
            events = []
            stubs = dict(
                prepare=lambda _: None,
                session=lambda: contextlib.nullcontext("test"),
                tunnel_ready=lambda _: True,
                configure_tunnel=lambda _: events.append("mtu"),
                open_proxy=lambda _: events.append("proxy"),
                find_browser=lambda _: "/fake/chrome",
                check_proxy=lambda *_: events.append("probe"),
                browse=lambda *_: events.append("browser"),
            )
            with patch.dict(app["run"].__globals__, stubs), patch("sys.stdin.isatty", return_value=True), \
                    patch.dict(os.environ, DISPLAY=":1"), patch("builtins.input"), \
                    patch("subprocess.run", return_value=SimpleNamespace(returncode=0)), \
                    contextlib.redirect_stdout(io.StringIO()):
                app["run"](SimpleNamespace(check=check, proxy_only=proxy_only, deb=None, browser="auto"))
            expected = ["proxy", "probe"] if check else ["mtu", "proxy"]
            if not check and not proxy_only:
                expected.append("browser")
            self.assertEqual(events, expected)

    def test_desktop_preference_and_override(self):
        for desktop, binary in (("microsoft-edge.desktop", "microsoft-edge"),
                                ("firefox_firefox.desktop", "firefox"),
                                ("chromium.desktop", "chromium"),
                                ("unknown.desktop", "google-chrome")):
            with patch("subprocess.check_output", return_value=desktop), \
                    patch("shutil.which", side_effect=lambda name: "/usr/bin/" + name):
                self.assertEqual(app["find_browser"](), "/usr/bin/" + binary)
                self.assertEqual(app["find_browser"]("firefox"), "/usr/bin/firefox")
        with patch("shutil.which", return_value=None):
            self.assertIsNone(app["find_browser"]("firefox"))

    def test_local_home_and_proxy(self):
        for family in app["BROWSERS"].values():
            with tempfile.TemporaryDirectory() as folder:
                profile = Path(folder)
                cmd = app["browser_command"](family[0], "http://127.0.0.1:45678", profile)
                home = profile / "start.html"
                self.assertEqual(cmd[-1], home.as_uri())
                self.assertIn("网上办事中心", home.read_text(encoding="utf-8"))
                if family[0] == "firefox":
                    self.assertIn("-no-remote", cmd)
                    prefs = (profile / "user.js").read_text()
                    for key in ("http", "ssl"):
                        self.assertIn(f'network.proxy.{key}_port", 45678', prefs)
                    self.assertIn('network.proxy.failover_direct", false', prefs)
                else:
                    self.assertIn("--proxy-server=http://127.0.0.1:45678", cmd)

    def test_profile_cleanup_on_browser_error(self):
        with patch("subprocess.run", side_effect=OSError("test")) as launch:
            with self.assertRaises(OSError):
                app["browse"]("chrome", "http://127.0.0.1:12345")
        args = launch.call_args.args[0]
        self.assertIn("--proxy-server=http://127.0.0.1:12345", args)
        profile = Path(next(x.split("=", 1)[1] for x in args if x.startswith("--user-data-dir=")))
        for key in ("XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
            self.assertEqual(Path(launch.call_args.kwargs["env"][key]).parent, profile)
        self.assertFalse(profile.exists())


if __name__ == "__main__":
    unittest.main()
