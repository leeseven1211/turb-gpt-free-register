"""Private, loopback-only ClientHello evidence; never a complete TLS equivalence proof.

The CONNECT listener acknowledges an allowlisted authority, captures ClientHello,
and closes. It never resolves or connects to the authority. The client therefore
reports an expected TLS EOF, before any application request or credentials.

Example::

    with LoopbackClientHelloCapture(private_directory) as capture:
        # Give capture.proxy_url to the real kernel's harmless GET probe.
        sample = capture.wait_for_sample(timeout=5)

Raw TLS bytes stay in mode-0600 files. JSON includes their references and hashes.
Parser fixtures and comparisons alone are not evidence of a real kernel capture.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import queue
import socket
import sys
import threading
import time
import uuid


if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


SCOPE = "client_hello_structure_only"
MAX_CAPTURE_BYTES = 262144
MAX_CONNECT_BYTES = 16384
NORMALIZATION_RULES = [
    {"field": "random", "rule": "Exclude random bytes; retain length."},
    {"field": "session_id", "rule": "Exclude session ID bytes; retain length."},
    {"field": "grease", "rule": "Replace RFC8701 codepoints with GREASE; ignore GREASE extension payloads."},
    {"field": "key_share", "rule": "Exclude public key bytes; retain ordered groups and key lengths."},
    {"field": "extension_order", "rule": "Optionally sort extension types; retain PSK-last validity."},
]
LIMITATIONS = [
    "ClientHello structure only: no server handshake, certificate, Finished, HTTP headers, or HTTP/2 proof.",
    "A matching structure does not establish full TLS or cross-kernel equivalence.",
    "Unknown extension contents are compared by length and SHA256, without guessed normalization.",
]
CONDITIONAL_NORMALIZATION_RULES = [
    {
        "field": "ech_grease",
        "rule": "Only explicit sourced evidenceKnownGrease permits BoringSSL setup_ech_grease normalization: "
                "outer type 0, KDF 1, AEAD 1 or 3, enc length 32, payload length 144/176/208/240; "
                "exclude config_id, enc bytes, payload bytes and permitted payload-length variation; retain KDF/AEAD.",
        "standards_url": "https://www.rfc-editor.org/rfc/rfc9849.html#section-6.2.1",
    },
    {
        "field": "trust_anchor_order",
        "rule": "Only explicit sourced evidenceKnownPermutation for locked Chrome152/153 shuffle permits "
                "sorting complete trust anchor IDs; preserve all ID bytes, duplicate counts, and list length.",
        "source_url": "https://github.com/0x676e67/wreq-util/blob/"
                      "5715529002738f46eea86a7271f918f9374d3582/src/emulate/profile/chrome/tls.rs#L124",
    },
]


class InvalidClientHello(ValueError):
    """Malformed or unsupported TLS data; no fields should be synthesized."""


class IncompleteClientHello(InvalidClientHello):
    """More TLS bytes are needed."""


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _grease(value: int) -> bool:
    return value & 0x0F0F == 0x0A0A and value >> 8 == value & 0xFF


class _Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.position = 0

    @property
    def remaining(self) -> int:
        return len(self.data) - self.position

    def take(self, size: int) -> bytes:
        if size < 0 or size > self.remaining:
            raise InvalidClientHello("invalid TLS vector length")
        result = self.data[self.position:self.position + size]
        self.position += size
        return result

    def integer(self, width: int) -> int:
        return int.from_bytes(self.take(width), "big")

    def vector(self, width: int = 2) -> bytes:
        return self.take(self.integer(width))

    def end(self) -> None:
        if self.remaining:
            raise InvalidClientHello("unexpected TLS vector trailing bytes")


def _integers(data: bytes, width: int = 2) -> list[int]:
    reader = _Reader(data)
    if len(data) % width:
        raise InvalidClientHello("unaligned TLS integer list")
    return [reader.integer(width) for _ in range(len(data) // width)]


def extract_client_hello(data: bytes) -> tuple[bytes, dict]:
    """Reassemble the first handshake across complete TLS records."""
    if len(data) > MAX_CAPTURE_BYTES:
        raise InvalidClientHello("TLS capture exceeds size limit")
    offset, records, versions = 0, 0, []
    handshake = bytearray()
    expected = None
    while True:
        if len(data) - offset < 5:
            raise IncompleteClientHello("incomplete TLS record header")
        content_type = data[offset]
        version = int.from_bytes(data[offset + 1:offset + 3], "big")
        length = int.from_bytes(data[offset + 3:offset + 5], "big")
        if content_type != 22 or version >> 8 != 3 or not 0 < length <= 18432:
            raise InvalidClientHello("expected a plaintext TLS handshake record")
        if not handshake and len(data) > offset + 5 and data[offset + 5] != 1:
            raise InvalidClientHello("first handshake is not ClientHello")
        if len(data) - offset - 5 < length:
            raise IncompleteClientHello("incomplete TLS record payload")
        handshake.extend(data[offset + 5:offset + 5 + length])
        offset += 5 + length
        records += 1
        versions.append(version)
        if handshake and handshake[0] != 1:
            raise InvalidClientHello("first handshake is not ClientHello")
        if len(handshake) >= 4:
            expected = 4 + int.from_bytes(handshake[1:4], "big")
            if expected > MAX_CAPTURE_BYTES or expected < 4 + 34:
                raise InvalidClientHello("invalid ClientHello length")
        if expected is not None and len(handshake) >= expected:
            return bytes(handshake[:expected]), {
                "record_count": records, "record_versions": versions,
                "consumed_record_bytes": offset,
            }


def _parse_extension(kind: int, payload: bytes) -> dict:
    reader = _Reader(payload)
    result = {}
    if kind == 0:
        names = _Reader(reader.vector())
        result["server_names"] = []
        while names.remaining:
            name_type, value = names.integer(1), names.vector()
            result["server_names"].append({"type": name_type, "value": value.decode("ascii")})
    elif kind in (10, 13, 50):
        name = {10: "supported_groups", 13: "signature_algorithms", 50: "signature_algorithms_cert"}[kind]
        result[name] = _integers(reader.vector())
    elif kind == 11:
        result["ec_point_formats"] = _integers(reader.vector(1), 1)
    elif kind == 16:
        protocols = _Reader(reader.vector())
        result["alpn"] = []
        result["alpn_hex"] = []
        while protocols.remaining:
            protocol = protocols.vector(1)
            if not protocol:
                raise InvalidClientHello("empty ALPN protocol")
            result["alpn"].append(protocol.decode("ascii", errors="backslashreplace"))
            result["alpn_hex"].append(protocol.hex())
    elif kind == 43:
        result["supported_versions"] = _integers(reader.vector(1))
    elif kind == 45:
        result["psk_key_exchange_modes"] = _integers(reader.vector(1), 1)
    elif kind == 51:
        shares = _Reader(reader.vector())
        result["key_shares"] = []
        while shares.remaining:
            group, key = shares.integer(2), shares.vector()
            result["key_shares"].append({
                "group": group, "key_length": len(key), "key_sha256": _sha256(key),
            })
    elif kind == 51764:
        anchors = _Reader(reader.vector())
        result["trust_anchor_ids"] = []
        while anchors.remaining:
            anchor = anchors.vector(1)
            if not anchor:
                raise InvalidClientHello("empty trust anchor ID")
            result["trust_anchor_ids"].append(anchor.hex())
    elif kind == 65037:
        hello_type = reader.integer(1)
        if hello_type == 0:
            kdf, aead, config_id = reader.integer(2), reader.integer(2), reader.integer(1)
            enc, ciphertext = reader.vector(), reader.vector()
            result["ech"] = {
                "client_hello_type": hello_type, "kdf_id": kdf, "aead_id": aead,
                "config_id": config_id, "enc_length": len(enc), "enc_sha256": _sha256(enc),
                "payload_length": len(ciphertext), "payload_sha256": _sha256(ciphertext),
            }
        elif hello_type == 1:
            result["ech"] = {"client_hello_type": hello_type}
        else:
            # Future variants stay opaque and are compared by raw length/hash.
            return {}
    else:
        return result
    reader.end()
    return result


def parse_client_hello(data: bytes) -> dict:
    """Parse captured TLS records. Entropy bytes remain only in the private raw file."""
    handshake, record_metadata = extract_client_hello(data)
    reader = _Reader(handshake[4:])
    legacy_version = reader.integer(2)
    random = reader.take(32)
    session_id = reader.vector(1)
    if len(session_id) > 32:
        raise InvalidClientHello("invalid legacy session ID length")
    cipher_suites = _integers(reader.vector())
    compression_methods = _integers(reader.vector(1), 1)
    if not cipher_suites or not compression_methods:
        raise InvalidClientHello("empty cipher or compression list")
    extensions = _Reader(reader.vector()) if reader.remaining else _Reader(b"")
    reader.end()
    result = {
        "legacy_version": legacy_version,
        "random_length": len(random), "random_sha256": _sha256(random),
        "session_id_length": len(session_id), "session_id_sha256": _sha256(session_id),
        "cipher_suites": cipher_suites, "compression_methods": compression_methods,
        "extensions": [], **record_metadata,
    }
    seen = set()
    while extensions.remaining:
        kind, payload = extensions.integer(2), extensions.vector()
        if kind in seen:
            raise InvalidClientHello("duplicate TLS extension")
        seen.add(kind)
        try:
            fields = _parse_extension(kind, payload)
        except UnicodeDecodeError as exc:
            raise InvalidClientHello("non-ASCII server name") from exc
        result["extensions"].append({
            "type": kind, "length": len(payload), "sha256": _sha256(payload), "fields": fields,
        })
        result.update(fields)
    result["pre_shared_key_last"] = 41 not in seen or result["extensions"][-1]["type"] == 41
    result["limitations"] = list(LIMITATIONS)
    if 41 in seen or 65037 in seen:
        result["limitations"].append("PSK/ECH contents are opaque; inner or resumption behavior is unverified.")
    return result


def _sourced_dynamic_evidence(evidence: dict, name: str, flag: str, mechanism: str) -> dict | None:
    item = evidence.get(name, {}) if isinstance(evidence, dict) else {}
    digest = item.get("source_sha256", "")
    if (item.get(flag) is True and item.get("mechanism") == mechanism
            and isinstance(digest, str) and len(digest) == 64
            and all(character in "0123456789abcdef" for character in digest)):
        return item
    return None


def normalize_client_hello(parsed: dict, *, allow_extension_permutation: bool = True,
                           dynamic_evidence: dict | None = None) -> dict:
    """Normalize only declared entropy, retaining all other observed differences."""
    def code(value):
        return "GREASE" if _grease(value) else value

    evidence = dynamic_evidence or {}
    known_ech = _sourced_dynamic_evidence(evidence, "ech", "evidenceKnownGrease", "boringssl_setup_ech_grease_v1")
    known_trust = _sourced_dynamic_evidence(
        evidence, "trust_anchors", "evidenceKnownPermutation", "wreq_util_chrome152_153_shuffle_v1",
    )
    extensions = []
    for item in parsed["extensions"]:
        kind, fields = item["type"], item["fields"]
        if _grease(kind):
            extensions.append({"type": "GREASE"})
            continue
        normalized_fields = {}
        for name, value in fields.items():
            if name in {"supported_groups", "signature_algorithms", "signature_algorithms_cert", "supported_versions"}:
                normalized_fields[name] = [code(entry) for entry in value]
            elif name == "key_shares":
                normalized_fields[name] = [
                    {"group": "GREASE"} if _grease(entry["group"]) else {
                        "group": entry["group"], "key_length": entry["key_length"],
                    } for entry in value
                ]
            elif name == "ech":
                configuration = (known_ech or {}).get("configuration", {})
                shape = (
                    value.get("client_hello_type") == 0 and value.get("kdf_id") == 1
                    and value.get("aead_id") in (1, 3) and value.get("enc_length") == 32
                    and value.get("payload_length") in (144, 176, 208, 240)
                )
                if (known_ech and configuration.get("enable_ech_grease") is True
                        and configuration.get("ech_config_list_present") is False and shape):
                    normalized_fields[name] = {
                        "client_hello_type": 0, "kdf_id": value["kdf_id"], "aead_id": value["aead_id"],
                        "enc_length": 32, "payload_length_policy": [144, 176, 208, 240],
                        "normalization": "explicit_known_boringssl_ech_grease",
                    }
                else:
                    normalized_fields[name] = value
            elif name == "trust_anchor_ids":
                if known_trust and known_trust.get("profile") in ("Chrome152", "Chrome153"):
                    normalized_fields[name] = sorted(value)
                else:
                    normalized_fields[name] = value
            else:
                normalized_fields[name] = value
        extensions.append({
            "type": kind,
            **({"fields": normalized_fields} if fields else {
                "length": item["length"], "sha256": item["sha256"],
            }),
        })
    if allow_extension_permutation:
        extensions.sort(key=lambda entry: (str(entry["type"]), json.dumps(entry, sort_keys=True)))
    return {
        "legacy_version": parsed["legacy_version"],
        "random_length": parsed["random_length"],
        "session_id_length": parsed["session_id_length"],
        "cipher_suites": [code(value) for value in parsed["cipher_suites"]],
        "compression_methods": parsed["compression_methods"],
        "extensions": extensions,
        "pre_shared_key_last": parsed["pre_shared_key_last"],
    }


def compare_client_hellos(source: dict, replay: dict, *, allow_extension_permutation: bool = True) -> dict:
    """Accept parsed objects or observed sample envelopes; never claim complete TLS equality."""
    left, right = source.get("parsed", source), replay.get("parsed", replay)
    for sample in (source, replay):
        if "observation_status" in sample and sample["observation_status"] != "observed":
            raise InvalidClientHello("cannot compare an unobserved or failed capture")
    left = normalize_client_hello(
        left, allow_extension_permutation=allow_extension_permutation,
        dynamic_evidence=source.get("dynamic_evidence"),
    )
    right = normalize_client_hello(
        right, allow_extension_permutation=allow_extension_permutation,
        dynamic_evidence=replay.get("dynamic_evidence"),
    )
    differences = []

    def visit(a, b, path, extension_type=None):
        start = len(differences)
        if type(a) is not type(b):
            differences.append({"path": path, "source": a, "replay": b})
        elif isinstance(a, dict):
            if "type" in a and a.get("type") == b.get("type"):
                extension_type = a["type"]
            for key in sorted(a.keys() | b.keys()):
                if key not in a or key not in b:
                    differences.append({"path": f"{path}.{key}", "source": a.get(key), "replay": b.get(key)})
                else:
                    visit(a[key], b[key], f"{path}.{key}", extension_type)
        elif isinstance(a, list) and len(a) == len(b):
            for index, (old, new) in enumerate(zip(a, b)):
                visit(old, new, f"{path}[{index}]", extension_type)
        elif a != b:
            differences.append({"path": path, "source": a, "replay": b})
        if extension_type is not None:
            for difference in differences[start:]:
                difference.setdefault("extension_type", extension_type)

    visit(left, right, "$")
    return {
        "scope": SCOPE, "structure_matches": not differences, "differences": differences,
        "full_tls_equivalence_verified": False,
        "extension_permutation_ignored": allow_extension_permutation,
        "normalization_rules": NORMALIZATION_RULES + CONDITIONAL_NORMALIZATION_RULES,
        "dynamic_normalization_evidence": {
            "source": deepcopy(source.get("dynamic_evidence", {})),
            "replay": deepcopy(replay.get("dynamic_evidence", {})),
        },
        "limitations": list(dict.fromkeys(LIMITATIONS + source.get("parsed", source).get("limitations", [])
                                       + replay.get("parsed", replay).get("limitations", []))),
    }


def _write_private(path: Path, payload: bytes) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as output:
        output.write(payload)


class LoopbackClientHelloCapture:
    """A CONNECT sink: no forwarding, DNS resolution, or outbound connect capability."""
    def __init__(self, output_dir, *, allowed_authorities=("auth.openai.com:443",), timeout=5.0):
        self.output_dir = Path(output_dir)
        self.allowed_authorities = frozenset(allowed_authorities)
        if not self.allowed_authorities or any(
            not value or any(character.isspace() for character in value) or "@" in value
            for value in self.allowed_authorities
        ):
            raise ValueError("invalid CONNECT authority allowlist")
        if not 0 < timeout <= 60:
            raise ValueError("timeout must be in (0, 60]")
        self.timeout = timeout
        self.proxy_url = ""
        self._listener = None
        self._client = None
        self._thread = None
        self._stop = threading.Event()
        self._samples = queue.Queue()

    def __enter__(self):
        self.output_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._listener.bind(("127.0.0.1", 0))
        self._listener.listen(8)
        self._listener.settimeout(0.1)
        self.proxy_url = f"http://127.0.0.1:{self._listener.getsockname()[1]}"
        self._thread = threading.Thread(target=self._serve, name="clienthello-loopback-sink", daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *args):
        self._stop.set()
        for stream in (self._client, self._listener):
            if stream is not None:
                try:
                    stream.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                stream.close()
        if self._thread is not None:
            self._thread.join(timeout=1)

    def wait_for_sample(self, *, timeout=None) -> dict:
        try:
            return self._samples.get(timeout=self.timeout if timeout is None else timeout)
        except queue.Empty as exc:
            raise TimeoutError("no loopback ClientHello observation received") from exc

    def _serve(self):
        while not self._stop.is_set():
            try:
                client, _ = self._listener.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            self._client = client
            try:
                with client:
                    sample = self._receive(client)
                self._samples.put(sample)
            finally:
                self._client = None

    def _receive(self, client):
        deadline = time.monotonic() + self.timeout
        raw, authority = bytearray(), None
        sample = {
            "schema_version": 1, "evidence_kind": "loopback_client_hello",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "scope": SCOPE, "upstream_connected": False, "observation_status": "failed",
            "full_tls_equivalence_verified": False, "limitations": LIMITATIONS,
        }
        try:
            client.settimeout(self.timeout)
            prelude = bytearray()
            while b"\r\n\r\n" not in prelude:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise IncompleteClientHello("incomplete_connect")
                client.settimeout(remaining)
                chunk = client.recv(4096)
                if not chunk:
                    raise InvalidClientHello("incomplete_connect")
                prelude.extend(chunk)
                if len(prelude) > MAX_CONNECT_BYTES:
                    raise InvalidClientHello("connect_header_too_large")
            header, initial_tls = bytes(prelude).split(b"\r\n\r\n", 1)
            first_line = header.split(b"\r\n", 1)[0].decode("ascii").split()
            if len(first_line) != 3 or first_line[0] != "CONNECT" or first_line[2] not in ("HTTP/1.0", "HTTP/1.1"):
                client.sendall(b"HTTP/1.1 405 Method Not Allowed\r\nConnection: close\r\n\r\n")
                raise InvalidClientHello("http_connect_required")
            authority = first_line[1]
            if authority not in self.allowed_authorities:
                client.sendall(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n")
                raise InvalidClientHello("connect_authority_not_allowed")
            sample["connect_authority"] = authority
            client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            raw.extend(initial_tls)
            while True:
                try:
                    parsed = parse_client_hello(bytes(raw))
                    raw = raw[:parsed["consumed_record_bytes"]]
                    sample.update(observation_status="observed", parsed=parsed)
                    break
                except IncompleteClientHello:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise IncompleteClientHello("incomplete_client_hello")
                    client.settimeout(remaining)
                    chunk = client.recv(min(16384, MAX_CAPTURE_BYTES + 1 - len(raw)))
                    if not chunk:
                        raise IncompleteClientHello("incomplete_client_hello")
                    raw.extend(chunk)
        except (socket.timeout, IncompleteClientHello):
            sample["error_code"] = "incomplete_client_hello" if authority else "incomplete_connect"
        except InvalidClientHello as exc:
            message = str(exc)
            sample["error_code"] = message if message in {
                "incomplete_connect", "connect_header_too_large", "http_connect_required",
                "connect_authority_not_allowed",
            } else "invalid_client_hello"
        except (OSError, UnicodeError):
            sample["error_code"] = "capture_connection_error"
        if raw:
            stem = "clienthello-" + uuid.uuid4().hex
            raw_path = self.output_dir / f"{stem}.bin"
            try:
                _write_private(raw_path, bytes(raw))
                sample["raw"] = {
                    "path": str(raw_path.resolve()), "sha256": _sha256(raw), "size": len(raw),
                }
                report_path = self.output_dir / f"{stem}.json"
                sample["report_path"] = str(report_path.resolve())
                _write_private(
                    report_path,
                    (json.dumps(sample, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode(),
                )
            except OSError:
                sample.update(observation_status="partial", error_code="artifact_write_failed")
                sample.pop("report_path", None)
        return sample


def capture_wreq_client_hello(output_dir, *, emulation="Chrome152", user_agent="", label="python_wreq") -> dict:
    """Use the actual Python adapter; the harmless GET dies at the loopback sink."""
    import wreq
    from core.kernels.protocol.protocol_oss_2.upstream.http_client_wreq import WreqSession

    if not hasattr(wreq.Emulation, emulation):
        raise ValueError("use an explicitly supported native wreq emulation name")
    with LoopbackClientHelloCapture(output_dir) as capture:
        with WreqSession(proxy=capture.proxy_url, impersonate=emulation,
                         user_agent=user_agent, retries=0, timeout=2) as session:
            error_type = None
            try:
                session.get("https://auth.openai.com/", allow_redirects=False)
            except Exception as exc:
                error_type = type(exc).__name__
        sample = capture.wait_for_sample()
    if sample["observation_status"] != "observed":
        raise InvalidClientHello("real wreq probe did not produce a complete ClientHello")
    sample["client"] = {
        "label": label, "kernel": "python_wreq", "package_version": importlib.metadata.version("wreq"),
        "requested_emulation": emulation, "selected_emulation": str(session._emulation),
        "request_outcome": "handshake_intentionally_interrupted",
        "expected_client_error_type": error_type,
    }
    transport_report = Path(sample["raw"]["path"]).with_suffix(".client.json")
    sample["transport_report_path"] = str(transport_report)
    _write_private(
        transport_report,
        (json.dumps(sample, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode(),
    )
    return sample


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("capture-python", help="capture one real Python wreq ClientHello on loopback")
    capture.add_argument("--output-dir", required=True)
    capture.add_argument("--emulation", default="Chrome152")
    capture.add_argument("--label", default="python_wreq")
    compare = commands.add_parser("compare", help="compare two private TLS record files")
    compare.add_argument("source")
    compare.add_argument("replay")
    compare.add_argument("--preserve-extension-order", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "capture-python":
        report = capture_wreq_client_hello(args.output_dir, emulation=args.emulation, label=args.label)
    else:
        report = compare_client_hellos(
            parse_client_hello(Path(args.source).read_bytes()),
            parse_client_hello(Path(args.replay).read_bytes()),
            allow_extension_permutation=not args.preserve_extension_order,
        )
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
