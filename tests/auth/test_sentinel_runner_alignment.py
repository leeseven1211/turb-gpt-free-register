# -*- coding: utf-8 -*-
import subprocess
import unittest
from unittest.mock import patch

from core.auth.protocol import sentinel_runner


class SentinelRunnerAlignmentTests(unittest.TestCase):
    def test_password_flow_uses_auth_wrapper_sdk_and_real_screen_shape(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout='{"p":"proof","c":"challenge","id":"device-id","flow":"username_password_create"}\n',
            stderr="",
        )
        profile = {
            "screen_width": 1680,
            "screen_height": 1050,
            "screen_avail_width": 1680,
            "screen_avail_height": 1025,
            "viewport_width": 1680,
            "viewport_height": 938,
            "color_depth": 24,
            "hardware_concurrency": 4,
            "webgl_vendor": "Google Inc. (Apple)",
            "webgl_renderer": "ANGLE (Apple, Apple M2, OpenGL 4.1)",
        }
        with patch.object(sentinel_runner.subprocess, "run", return_value=completed) as run:
            sentinel_runner.generate_sentinel_token(
                challenge={"token": "challenge", "_request_p": "request-proof"},
                flow="username_password_create",
                device_id="device-id",
                browser_profile=profile,
            )

        cmd = run.call_args.args[0]
        values = {cmd[i]: cmd[i + 1] for i in range(0, len(cmd) - 1) if cmd[i].startswith("--")}
        self.assertEqual(
            values["--script-src"],
            "https://sentinel.openai.com/backend-api/sentinel/sdk.js",
        )
        self.assertEqual(values["--avail-width"], "1680")
        self.assertEqual(values["--avail-height"], "1025")
        self.assertEqual(values["--outer-width"], "1680")
        self.assertEqual(values["--outer-height"], "1025")
        self.assertEqual(values["--inner-width"], "1680")
        self.assertEqual(values["--inner-height"], "938")
        self.assertEqual(values["--color-depth"], "24")
        self.assertEqual(values["--cores"], "4")
        self.assertEqual(values["--challenge-proof"], "request-proof")
        self.assertEqual(values["--webgl-vendor"], "Google Inc. (Apple)")
        self.assertEqual(values["--webgl-renderer"], "ANGLE (Apple, Apple M2, OpenGL 4.1)")

    def test_otp_flow_uses_versioned_sdk(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout='{"p":"proof","c":"challenge","id":"device-id","flow":"email_otp_validate"}\n',
            stderr="",
        )
        with patch.object(sentinel_runner.subprocess, "run", return_value=completed) as run:
            sentinel_runner.generate_sentinel_token(
                challenge={"token": "challenge"},
                flow="email_otp_validate",
                device_id="device-id",
            )
        cmd = run.call_args.args[0]
        index = cmd.index("--script-src")
        self.assertEqual(
            cmd[index + 1],
            "https://sentinel.openai.com/sentinel/20260810913b/sdk.js",
        )

    def test_none_timezone_falls_back_without_emitting_literal_none(self):
        completed = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout='{"p":"proof","c":"challenge","id":"device-id","flow":"email_otp_validate"}\n',
            stderr="",
        )
        with patch.object(sentinel_runner.subprocess, "run", return_value=completed) as run:
            sentinel_runner.generate_sentinel_token(
                challenge={"token": "challenge"},
                flow="email_otp_validate",
                device_id="device-id",
                browser_profile={"timezone_iana": None, "timezone_name": None},
            )
        cmd = run.call_args.args[0]
        values = {cmd[i]: cmd[i + 1] for i in range(0, len(cmd) - 1) if cmd[i].startswith("--")}
        self.assertNotEqual(values["--time-zone"], "None")
        self.assertNotEqual(values["--timezone-name"], "None")
        self.assertNotEqual(run.call_args.kwargs["env"]["TZ"], "None")

    def test_chrome_default_profile_f5_f6_invariants_and_sentinel_runner_context(self):
        from config import browser as browser_cfg
        import json as _json
        from core.auth.protocol.sentinel import generate_fingerprint_data

        profile = browser_cfg.build_browser_environment({"country": "US"})
        self.assertEqual(profile["window_feature_flags"]["requestIdleCallback"], 1)
        self.assertIn("152.0.7977.83", profile["sec_ch_ua_full_version_list"])
        self.assertNotIn("152.0.0.0", profile["sec_ch_ua_full_version_list"])
        self.assertNotIn(6, [item["hardware_concurrency"] for item in browser_cfg.BROWSER_PROFILE_POOL])
        self.assertEqual(browser_cfg.HARDWARE_CONCURRENCY, 8)
        self.assertEqual(generate_fingerprint_data("did", profile=profile)[24], 1)

        node_script = (
            'const fs = require("fs");'
            'const Module = require("module");'
            'const src = fs.readFileSync("sentinel/sentinel-runner.js", "utf8");'
            'const fnCode = src.split("// ---------------- CLI / 配置解析 ----------------")[0]'
            '.replace("#!/usr/bin/env node", "") + "\\nmodule.exports = { createBrowserContext };";'
            'const m = new Module();'
            'm._compile(fnCode, "sentinel-runner.js");'
            'const prof = JSON.parse(process.env.TEST_PROFILE);'
            'const ctx = m.exports.createBrowserContext({'
            ' scriptSrc: "https://sentinel.openai.com/backend-api/sentinel/sdk.js",'
            ' buildId: prof.build_id || "",'
            ' cookie: "oai-did=did",'
            ' pageUrl: "https://auth.openai.com/",'
            ' userAgent: prof.user_agent, browserFamily: prof.browser_family,'
            ' navigatorPlatform: prof.navigator_platform, navigatorVendor: prof.navigator_vendor,'
            ' userAgentDataPlatform: prof.user_agent_data_platform,'
            ' requestIdleCallback: prof.window_feature_flags.requestIdleCallback === 1,'
            ' language: prof.navigator_language, languages: prof.navigator_languages,'
            ' timeZone: prof.timezone_iana, timezoneName: prof.timezone_name,'
            ' timezoneOffsetMinutes: prof.timezone_offset_minutes,'
            ' hardwareConcurrency: prof.hardware_concurrency, jsHeapSizeLimit: prof.js_heap_size_limit,'
            ' deviceMemory: prof.device_memory, devicePixelRatio: prof.device_pixel_ratio,'
            ' chromeMajor: prof.chrome_major, chromeFullVersion: prof.chrome_full_version,'
            ' secChUa: prof.sec_ch_ua,'
            ' secChUaPlatform: prof.sec_ch_ua_platform.replace(/^"|"$/g, ""),'
            ' secChUaFullVersionList: prof.sec_ch_ua_full_version_list,'
            ' secChUaPlatformVersion: prof.sec_ch_ua_platform_version.replace(/^"|"$/g, ""),'
            ' secChUaArch: prof.sec_ch_ua_arch.replace(/^"|"$/g, ""),'
            ' secChUaBitness: prof.sec_ch_ua_bitness.replace(/^"|"$/g, ""),'
            ' secChUaModel: prof.sec_ch_ua_model.replace(/^"|"$/g, ""),'
            ' screen: { width: prof.screen_width, height: prof.screen_height, availWidth: prof.screen_avail_width, availHeight: prof.screen_avail_height, colorDepth: prof.color_depth, pixelDepth: prof.color_depth },'
            ' outerWidth: prof.outer_width, outerHeight: prof.outer_height, innerWidth: prof.viewport_width, innerHeight: prof.viewport_height'
            ' });'
            'const safariCtx = m.exports.createBrowserContext({'
            ' scriptSrc: "https://sentinel.openai.com/backend-api/sentinel/sdk.js",'
            ' buildId: prof.build_id || "",'
            ' cookie: "oai-did=did",'
            ' pageUrl: "https://auth.openai.com/",'
            ' userAgent: "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15",'
            ' browserFamily: "safari",'
            ' navigatorPlatform: "MacIntel", navigatorVendor: "Apple Computer, Inc.",'
            ' requestIdleCallback: false,'
            ' language: "en-US", languages: ["en-US", "en"],'
            ' timeZone: prof.timezone_iana, timezoneName: prof.timezone_name,'
            ' timezoneOffsetMinutes: prof.timezone_offset_minutes,'
            ' hardwareConcurrency: 8, jsHeapSizeLimit: prof.js_heap_size_limit,'
            ' deviceMemory: 8, devicePixelRatio: 2,'
            ' screen: { width: 1512, height: 982, availWidth: 1512, availHeight: 957, colorDepth: 24, pixelDepth: 24 },'
            ' outerWidth: 1512, outerHeight: 957, innerWidth: 1512, innerHeight: 870'
            ' });'
            'const safariIdle = ("requestIdleCallback" in safariCtx.context);'
            'safariCtx.clearTimers();'
            'ctx.context.window.navigator.userAgentData.getHighEntropyValues(["fullVersionList"]).then(he => {'
            ' ctx.clearTimers();'
            ' console.log(JSON.stringify({ idle: "requestIdleCallback" in ctx.context, safariIdle, cores: ctx.context.window.navigator.hardwareConcurrency, fullVersionList: he.fullVersionList }));'
            ' });'
        )
        proc = subprocess.run(
            ["node", "-e", node_script],
            cwd=str(sentinel_runner._PROJECT_ROOT),
            env={"PATH": sentinel_runner.os.environ.get("PATH", ""), "TEST_PROFILE": _json.dumps(profile)},
            capture_output=True, text=True, check=True,
        )
        decoded = _json.loads(proc.stdout.strip())
        self.assertTrue(decoded["idle"])
        self.assertFalse(decoded["safariIdle"])
        self.assertIn(decoded["cores"], {8, 10, 12})
        self.assertEqual(decoded["fullVersionList"][0]["version"], "152.0.7977.83")


if __name__ == "__main__":
    unittest.main()
