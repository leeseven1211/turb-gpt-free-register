"""账号用例共用样本与替身；不执行真实远端操作。"""

def matching_session(email: str, token: str = "fresh-token") -> dict:
    return {
        "accessToken": token,
        "user": {"email": email, "id": "fixture-user"},
        "account": {"id": "fixture-account"},
        "expires": "2099-01-01",
    }

def protocol_session() -> dict:
    return {
        "cookies": [{
            "name": "__Secure-next-auth.session-token",
            "value": "fixture-cookie",
            "domain": "chatgpt.com",
            "path": "/",
            "secure": True,
            "expires": None,
        }],
        "device_id": "fixture-device",
        "browser_profile": {
            "screen_width": 1920,
            "screen_height": 1080,
            "device_pixel_ratio": 1,
            "hardware_concurrency": 8,
            "device_memory": 8,
            "js_heap_size_limit": 4096000000,
        },
        "user_id": "fixture-user",
        "chatgpt_account_id": "fixture-account",
    }

def replay_provenance(snapshot_id: int = 7, digest: str = "a" * 64) -> dict:
    return {
        "mode": "strict",
        "profile_driver": "protocol_oss_2",
        "snapshot_id": snapshot_id,
        "snapshot_digest": digest,
        "kernel_build": {"manifest_sha256": "fixture-build"},
        "device_id": "fixture-device",
        "generator_version": "fixture-generator",
        "emulation": "Chrome149",
    }
