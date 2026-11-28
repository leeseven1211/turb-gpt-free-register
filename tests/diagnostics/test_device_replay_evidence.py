from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import struct
import subprocess
import sys

import pytest


MODULE_PATH = Path(__file__).parents[2] / "tools/diagnostics/device_replay_evidence.py"


def evidence_module():
    assert MODULE_PATH.is_file(), "ClientHello evidence tool has not been implemented"
    name = "device_replay_evidence_under_test"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, MODULE_PATH)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def vector(data: bytes, width: int = 2) -> bytes:
    return len(data).to_bytes(width, "big") + data


def extension(kind: int, payload: bytes) -> bytes:
    return struct.pack("!H", kind) + vector(payload)


def hello(*, dynamic: int = 1, cipher: int = 0x1301, alpn: bytes = b"h2",
          reverse_extensions: bool = False, unknown: bytes = b"kept", extra_extensions=()) -> bytes:
    grease = 0x0A0A if dynamic == 1 else 0x2A2A
    items = [
        extension(grease, bytes([dynamic])),
        extension(0, vector(b"\0" + vector(b"auth.openai.com"))),
        extension(10, vector(struct.pack("!HH", grease, 29))),
        extension(13, vector(struct.pack("!HH", 0x0403, 0x0804))),
        extension(16, vector(vector(alpn, 1) + vector(b"http/1.1", 1))),
        extension(43, vector(struct.pack("!HH", grease, 0x0304), 1)),
        extension(51, vector(struct.pack("!H", 29) + vector(bytes([dynamic]) * 32))),
        extension(1234, unknown),
        *extra_extensions,
    ]
    if reverse_extensions:
        items.reverse()
    body = (
        b"\x03\x03" + bytes([dynamic]) * 32 + vector(bytes([dynamic]) * 32, 1)
        + vector(struct.pack("!HHH", grease, cipher, 0x1302))
        + vector(b"\0", 1) + vector(b"".join(items))
    )
    return b"\x01" + len(body).to_bytes(3, "big") + body


def records(handshake: bytes, split: int | None = None) -> bytes:
    pieces = [handshake] if split is None else [handshake[:split], handshake[split:]]
    return b"".join(b"\x16\x03\x01" + vector(piece) for piece in pieces)


def connect_client(proxy_url: str):
    from urllib.parse import urlsplit

    target = urlsplit(proxy_url)
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(2)
    client.connect((target.hostname, target.port))
    return client


def test_parser_reads_real_tls_record_layout_across_records():
    module = evidence_module()
    parsed = module.parse_client_hello(records(hello(), split=19))
    assert parsed["cipher_suites"] == [0x0A0A, 0x1301, 0x1302]
    assert parsed["alpn"] == ["h2", "http/1.1"]
    assert parsed["supported_groups"] == [0x0A0A, 29]
    assert parsed["signature_algorithms"] == [0x0403, 0x0804]
    assert parsed["supported_versions"] == [0x0A0A, 0x0304]
    assert parsed["server_names"] == [{"type": 0, "value": "auth.openai.com"}]
    assert parsed["key_shares"][0]["group"] == 29
    assert parsed["record_count"] == 2


@pytest.mark.parametrize("cut", [0, 1, 4, 5, 9, 70, -1])
def test_parser_rejects_truncation_without_synthesizing_fields(cut):
    module = evidence_module()
    with pytest.raises(module.IncompleteClientHello):
        module.parse_client_hello(records(hello())[:cut])


def test_parser_rejects_non_clienthello_and_malformed_extensions():
    module = evidence_module()
    wrong_type = b"\x02" + hello()[1:]
    with pytest.raises(module.InvalidClientHello):
        module.parse_client_hello(records(wrong_type))
    malformed = hello()[:-1]
    malformed = malformed[:1] + (len(malformed) - 4).to_bytes(3, "big") + malformed[4:]
    with pytest.raises(module.InvalidClientHello):
        module.parse_client_hello(records(malformed))


def test_comparison_excludes_declared_entropy_and_extension_permutation():
    module = evidence_module()
    source = module.parse_client_hello(records(hello()))
    replay = module.parse_client_hello(records(hello(dynamic=2, reverse_extensions=True)))
    comparison = module.compare_client_hellos(source, replay)
    assert comparison["structure_matches"] is True
    assert comparison["differences"] == []
    assert comparison["full_tls_equivalence_verified"] is False
    assert comparison["scope"] == "client_hello_structure_only"
    assert {rule["field"] for rule in comparison["normalization_rules"]} >= {
        "random", "session_id", "grease", "key_share", "extension_order"
    }


@pytest.mark.parametrize(
    "options,expected_path",
    [
        ({"cipher": 0x1303}, "cipher_suites"),
        ({"alpn": b"h3"}, "extensions"),
        ({"unknown": b"changed"}, "extensions"),
    ],
)
def test_comparison_keeps_meaningful_and_unknown_extension_differences(options, expected_path):
    module = evidence_module()
    comparison = module.compare_client_hellos(
        module.parse_client_hello(records(hello())),
        module.parse_client_hello(records(hello(**options))),
    )
    assert comparison["structure_matches"] is False
    assert any(expected_path in item["path"] for item in comparison["differences"])


def test_alpn_opaque_bytes_do_not_compare_equal_to_their_escaped_display():
    module = evidence_module()
    comparison = module.compare_client_hellos(
        module.parse_client_hello(records(hello(alpn=b"\xff"))),
        module.parse_client_hello(records(hello(alpn=b"\\xff"))),
    )
    assert comparison["structure_matches"] is False


def test_extension_order_can_be_compared_without_permutation_normalization():
    module = evidence_module()
    comparison = module.compare_client_hellos(
        module.parse_client_hello(records(hello())),
        module.parse_client_hello(records(hello(reverse_extensions=True))),
        allow_extension_permutation=False,
    )
    assert comparison["structure_matches"] is False


def test_loopback_connect_collects_raw_hello_and_never_connects_upstream(tmp_path, monkeypatch):
    module = evidence_module()
    original_connect = socket.socket.connect

    def forbidden(*args, **kwargs):
        raise AssertionError("collector attempted upstream connection or DNS")

    def loopback_connect_only(stream, address):
        assert address[0] == "127.0.0.1", "collector attempted a non-loopback connect"
        return original_connect(stream, address)

    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket.socket, "connect", loopback_connect_only)
    raw = records(hello(), split=13)
    with module.LoopbackClientHelloCapture(tmp_path) as capture:
        with connect_client(capture.proxy_url) as client:
            client.sendall(
                b"CONNECT auth.openai.com:443 HTTP/1.1\r\n"
                b"Proxy-Authorization: secret-must-not-be-written\r\n\r\n"
            )
            assert client.recv(1024).startswith(b"HTTP/1.1 200")
            for offset in range(0, len(raw), 7):
                client.sendall(raw[offset:offset + 7])
            sample = capture.wait_for_sample(timeout=2)
    assert sample["observation_status"] == "observed"
    assert sample["upstream_connected"] is False
    assert sample["scope"] == "client_hello_structure_only"
    raw_path = Path(sample["raw"]["path"])
    assert raw_path.read_bytes() == raw
    assert raw_path.stat().st_mode & 0o077 == 0
    assert sample["raw"]["sha256"] == hashlib.sha256(raw).hexdigest()
    assert "secret-must-not-be-written" not in json.dumps(sample)
    assert sorted(p.suffix for p in tmp_path.iterdir()) == [".bin", ".json"]


@pytest.mark.parametrize(
    "request_bytes,status",
    [
        (b"GET http://example.test/ HTTP/1.1\r\n\r\n", b"405"),
        (b"CONNECT other.example:443 HTTP/1.1\r\n\r\n", b"403"),
    ],
)
def test_collector_rejects_non_connect_and_non_allowlisted_authority(tmp_path, request_bytes, status):
    module = evidence_module()
    with module.LoopbackClientHelloCapture(tmp_path) as capture:
        with connect_client(capture.proxy_url) as client:
            client.sendall(request_bytes)
            assert status in client.recv(1024)
        sample = capture.wait_for_sample(timeout=2)
    assert sample["observation_status"] == "failed"
    assert sample["upstream_connected"] is False
    assert list(tmp_path.iterdir()) == []


def test_incomplete_capture_is_explicit_and_shutdown_is_bounded(tmp_path):
    module = evidence_module()
    with module.LoopbackClientHelloCapture(tmp_path, timeout=0.1) as capture:
        with connect_client(capture.proxy_url) as client:
            client.sendall(b"CONNECT auth.openai.com:443 HTTP/1.1\r\n\r\n")
            assert b"200" in client.recv(1024)
            client.sendall(records(hello())[:9])
            sample = capture.wait_for_sample(timeout=2)
    assert sample["observation_status"] == "failed"
    assert sample["error_code"] == "incomplete_client_hello"
    assert sample["raw"]["size"] == 9


def test_capture_accepts_pipelined_connect_and_hello(tmp_path):
    module = evidence_module()
    raw = records(hello())
    with module.LoopbackClientHelloCapture(tmp_path) as capture:
        with connect_client(capture.proxy_url) as client:
            client.sendall(b"CONNECT auth.openai.com:443 HTTP/1.1\r\n\r\n" + raw)
            assert b"200" in client.recv(1024)
            sample = capture.wait_for_sample(timeout=2)
    assert sample["observation_status"] == "observed"
    assert sample["raw"]["sha256"] == hashlib.sha256(raw).hexdigest()


def test_opaque_extension_difference_identifies_the_extension_type():
    module = evidence_module()
    comparison = module.compare_client_hellos(
        module.parse_client_hello(records(hello())),
        module.parse_client_hello(records(hello(unknown=b"changed"))),
    )
    assert comparison["differences"][0]["extension_type"] == 1234


def test_failed_sample_cannot_be_compared_as_matching():
    module = evidence_module()
    with pytest.raises(module.InvalidClientHello, match="unobserved or failed"):
        module.compare_client_hellos(
            {"observation_status": "failed", "parsed": module.parse_client_hello(records(hello()))},
            {"observation_status": "observed", "parsed": module.parse_client_hello(records(hello()))},
        )


def test_idle_capture_context_closes_listener_without_waiting_for_client(tmp_path):
    import time

    module = evidence_module()
    started = time.monotonic()
    with module.LoopbackClientHelloCapture(tmp_path, timeout=10):
        pass
    assert time.monotonic() - started < 1.5


def test_artifact_write_error_is_reported_without_hanging_or_leaking_details(tmp_path, monkeypatch):
    module = evidence_module()

    def fail_write(*args):
        raise OSError("private-sensitive-error-text")

    monkeypatch.setattr(module, "_write_private", fail_write)
    with module.LoopbackClientHelloCapture(tmp_path) as capture:
        with connect_client(capture.proxy_url) as client:
            client.sendall(b"CONNECT auth.openai.com:443 HTTP/1.1\r\n\r\n" + records(hello()))
            assert b"200" in client.recv(1024)
            sample = capture.wait_for_sample(timeout=2)
    assert sample["observation_status"] == "partial"
    assert sample["error_code"] == "artifact_write_failed"
    assert "raw" not in sample
    assert "private-sensitive-error-text" not in json.dumps(sample)


def test_direct_cli_validates_profile_before_capture_when_cwd_is_elsewhere(tmp_path):
    pytest.importorskip("wreq")
    result = subprocess.run(
        [sys.executable, "-B", str(MODULE_PATH), "capture-python", "--output-dir", str(tmp_path / "unused"),
         "--emulation", "Unsupported"],
        cwd=tmp_path, capture_output=True, text=True, timeout=10,
    )
    assert result.returncode != 0
    assert "explicitly supported native wreq emulation" in result.stderr
    assert "ModuleNotFoundError" not in result.stderr
    assert not (tmp_path / "unused").exists()


def test_truncated_record_containing_a_known_non_hello_is_invalid():
    module = evidence_module()
    huge_record = b"\x16\x03\x01\x40\x00\x02\x00\x00\x00"
    with pytest.raises(module.InvalidClientHello) as caught:
        module.parse_client_hello(huge_record)
    assert not isinstance(caught.value, module.IncompleteClientHello)


def dynamic_evidence(*, ech=True, trust=True):
    return {
        "ech": {
            "evidenceKnownGrease": ech,
            "mechanism": "boringssl_setup_ech_grease_v1",
            "source_sha256": "1" * 64,
            "configuration": {"enable_ech_grease": True, "ech_config_list_present": False},
        },
        "trust_anchors": {
            "evidenceKnownPermutation": trust,
            "mechanism": "wreq_util_chrome152_153_shuffle_v1",
            "source_sha256": "2" * 64,
            "profile": "Chrome152",
        },
    }


def ech_payload(*, dynamic=1, payload_length=144, aead=1, kdf=1, enc_length=32):
    return (
        b"\0" + struct.pack("!HHB", kdf, aead, dynamic)
        + vector(bytes([dynamic]) * enc_length) + vector(bytes([dynamic]) * payload_length)
    )


def extension_sample(*, dynamic=1, payload_length=144, aead=1, kdf=1, enc_length=32,
                     anchor_ids=(b"first", b"second"), known=None):
    parsed = evidence_module().parse_client_hello(records(hello(
        extra_extensions=[
            extension(65037, ech_payload(dynamic=dynamic, payload_length=payload_length,
                                         aead=aead, kdf=kdf, enc_length=enc_length)),
            extension(51764, vector(b"".join(vector(value, 1) for value in anchor_ids))),
        ],
    )))
    return {"parsed": parsed, "observation_status": "observed", "dynamic_evidence": known or {}}


def test_dynamic_ech_is_parsed_but_stays_different_without_explicit_evidence():
    module = evidence_module()
    source = extension_sample()
    replay = extension_sample(dynamic=2, payload_length=240)
    ech = source["parsed"]["ech"]
    assert ech["kdf_id"] == 1
    assert ech["aead_id"] == 1
    assert ech["enc_length"] == 32
    assert ech["payload_length"] == 144
    assert module.compare_client_hellos(source, replay)["structure_matches"] is False


def test_known_ech_grease_and_documented_anchor_permutation_match_conditionally():
    module = evidence_module()
    source = extension_sample(known=dynamic_evidence())
    replay = extension_sample(dynamic=2, payload_length=240,
                              anchor_ids=(b"second", b"first"), known=dynamic_evidence())
    report = module.compare_client_hellos(source, replay)
    assert report["structure_matches"] is True
    assert report["full_tls_equivalence_verified"] is False
    assert report["dynamic_normalization_evidence"]["source"]["ech"]["evidenceKnownGrease"] is True
    assert {rule["field"] for rule in report["normalization_rules"]} >= {
        "ech_grease", "trust_anchor_order"
    }


@pytest.mark.parametrize(
    "changes",
    [
        {"aead": 3},
        {"kdf": 2},
        {"enc_length": 33},
        {"payload_length": 145},
        {"anchor_ids": (b"first", b"changed")},
        {"anchor_ids": (b"first", b"second", b"second")},
    ],
)
def test_conditional_normalization_never_masks_stable_or_out_of_policy_changes(changes):
    module = evidence_module()
    assert module.compare_client_hellos(
        extension_sample(known=dynamic_evidence()),
        extension_sample(dynamic=2, known=dynamic_evidence(), **changes),
    )["structure_matches"] is False


def test_dynamic_flag_alone_or_evidence_on_one_side_cannot_enable_normalization():
    module = evidence_module()
    source = extension_sample(known=dynamic_evidence())
    replay = extension_sample(dynamic=2, known={"ech": {"evidenceKnownGrease": True}})
    assert module.compare_client_hellos(source, replay)["structure_matches"] is False


def test_real_ech_configuration_cannot_use_grease_normalization():
    module = evidence_module()
    known = dynamic_evidence()
    known["ech"]["configuration"]["ech_config_list_present"] = True
    assert module.compare_client_hellos(
        extension_sample(known=known), extension_sample(dynamic=2, known=known),
    )["structure_matches"] is False


def test_chrome154_cannot_claim_the_152_153_trust_anchor_shuffle_policy():
    module = evidence_module()
    known = dynamic_evidence()
    known["trust_anchors"]["profile"] = "Chrome154"
    assert module.compare_client_hellos(
        extension_sample(known=known),
        extension_sample(anchor_ids=(b"second", b"first"), known=known),
    )["structure_matches"] is False


def test_trust_anchor_order_stays_significant_without_documented_shuffle_evidence():
    module = evidence_module()
    source = extension_sample(known=dynamic_evidence(trust=False))
    replay = extension_sample(anchor_ids=(b"second", b"first"), known=dynamic_evidence(trust=False))
    assert module.compare_client_hellos(source, replay)["structure_matches"] is False
