"""严格重放离线用例共用的完整来源档案。"""

def _source_vm_environment():
    return {
        "observation_status": "observed",
        "navigator": {
            "userAgent": "Mozilla/5.0 Chrome/152.0.0.0", "platform": "Win32", "vendor": "Google Inc.",
            "language": "en-US", "languages": ["en-US", "en"], "hardwareConcurrency": 12,
            "deviceMemory": {"state": "value", "value": 8}, "maxTouchPoints": 0,
        },
        "screen": {"width": 1536, "height": 864, "availWidth": 1536, "availHeight": 864,
                   "colorDepth": 24, "pixelDepth": 24},
        "window": {"innerWidth": 1536, "innerHeight": 864, "outerWidth": 1536,
                   "outerHeight": 944, "devicePixelRatio": 1.25},
        "webgl": {"vendor": "Google Inc. (Intel)", "renderer": "Intel D3D11"},
        "timezone": {"name": "America/New_York", "offset_minutes": 240},
    }


def _source_vm_build():
    return {"script_sha256": "a" * 64, "sdk_sha256": "b" * 64}


def _snapshot():
    return {
        "capture_kind": "registration",
        "operation": "registration",
        "email": "replay@example.test",
        "registration_driver": "protocol_oss_2",
        "profile_driver": "protocol_oss_2",
        "profile_source": "upstream_registration",
        "kernel_build": {
            "schema_version": 1,
            "implementation": "protocol_oss_2",
            "sources": {"upstream.py": "a" * 64},
            "dependencies": {"wreq": "0.13.0"},
            "manifest_sha256": "b" * 64,
        },
        "generator_version": "sha256:" + "a" * 64,
        "device_id": "registration-device",
        "emulation": "Profile.Chrome152",
        "raw_payload": {
            "impersonate": "chrome152",
            "user_agent": "Mozilla/5.0 Chrome/152.0.0.0",
            "lang": "en-US",
            "lang_full": "en-US,en;q=0.9",
            "screen": "1536x864",
            "browser_type": "chrome",
            "platform": "Win32",
            "vendor": "Google Inc.",
            "hardware_concurrency": 12,
            "device_memory": 8,
            "device_pixel_ratio": 1.25,
            "max_touch_points": 0,
            "timezone": "America/New_York",
            "sec_ch_ua": '"Chromium";v="152"',
            "sec_ch_ua_mobile": "?0",
            "sec_ch_ua_platform": '"Windows"',
            "sec_ch_ua_arch": "",
            "ua_arch": '"x86"',
        },
        "http_observation": {"status": "partial", "requests": []},
        "vm_observation": {"status": "observed", "observations": [{
            "action": "requirements", "environment": _source_vm_environment(), "build": _source_vm_build(),
        }]},
    }
