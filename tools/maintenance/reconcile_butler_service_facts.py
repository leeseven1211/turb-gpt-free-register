#!/usr/bin/env python3
"""只读提取 Turb 证据，通过 Butler API 幂等补充永久服务事实。"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from dotenv import dotenv_values
import requests


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from core.storage.maintenance.butler_source import ReconcileError


def require_source_owner(args, cfg):
    """Fence apply against the source instance without loading this checkout's DB config."""
    root = Path(args.source_root).resolve()
    raw_directory = str(cfg.get('TURB_RUNTIME_DIR') or '').strip()
    if str(cfg.get('TURB_RUNTIME_MODE') or 'combined').strip().lower() in {'web', 'worker'} and not raw_directory:
        raise ReconcileError('runtime_directory_required')
    directory = Path(raw_directory) if raw_directory else root / 'logs' / 'run'
    if not directory.is_absolute():
        raise ReconcileError('runtime_directory_absolute_required')
    project = str(Path(__file__).resolve().parents[2])
    if project not in sys.path:
        sys.path.insert(0, project)
    from core.runtime.bootstrap import RuntimeBootstrap
    from core.runtime.standalone import require_standalone_owner
    bootstrap = RuntimeBootstrap(mode='combined',
        instance_id=str(cfg.get('TURB_INSTANCE_ID') or 'default').strip(),
        runtime_dir=directory.resolve(), release='', legacy_paths=not raw_directory)
    from core.storage.maintenance.butler_source import owner_connection
    def connect():
        return owner_connection(cfg)
    require_standalone_owner(bootstrap=bootstrap, schema=cfg.get('TURB_DB_SCHEMA') or 'public',
                             connect_dedicated=connect)
    return require_standalone_owner




def address(value):
    value = str(value or '').strip().lower()
    if not re.fullmatch(r'[^\s<>@,;]+@[^\s<>@,;]+', value):
        raise ReconcileError('service_address_invalid')
    return value


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def observed_at(value, source_timezone):
    try:
        dt = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ZoneInfo(source_timezone))
        return dt.astimezone(timezone.utc).isoformat(timespec='seconds')
    except (TypeError, ValueError, KeyError):
        raise ReconcileError('service_evidence_time_invalid') from None


def build_items(rows, *, source_instance, source_timezone):
    """每个原始证据使用稳定标识；绝不以标签或领取状态推断成功。"""
    if not re.fullmatch(r'[A-Za-z0-9_.:-]{1,80}', source_instance):
        raise ReconcileError('source_instance_invalid')
    candidates = defaultdict(list)
    issues = []
    for row in rows:
        try:
            target = address(row['email'])
            timestamp = observed_at(row['observed_at'], source_timezone)
        except ReconcileError as exc:
            issues.append({'record': row['source_record'], 'error_code': str(exc)})
            continue
        kind = row['fact_type']
        if kind not in {'imported', 'registered'}:
            raise ReconcileError('service_fact_type_invalid')
        candidates[(target, kind)].append((timestamp, str(row['source_record'])))
    items = []
    for (target, kind), facts in sorted(candidates.items()):
        # 原始创建时间不随重跑变化；选最早事实，证据 ID 包含原记录和完整地址。
        timestamp, record = min(facts)
        evidence_id = 'turb:' + digest(f'{source_instance}:{record}:{target}:{kind}')
        items.append({'address': target, 'service': 'openai', 'fact_type': kind,
            'evidence_id': evidence_id, 'source_instance': source_instance,
            'source_record': record, 'observed_at': timestamp})
    return items, issues


def transport_base(original, override=None):
    """仅允许以显式本机回环维护端口代替原传输地址。"""
    base = str(override or original).rstrip('/')
    parsed = urlsplit(base)
    if parsed.scheme not in {'http', 'https'} or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ReconcileError('service_endpoint_invalid')
    if override and (parsed.hostname not in {'127.0.0.1', 'localhost', '::1'} or parsed.path != '/v1'):
        raise ReconcileError('maintenance_transport_must_be_loopback')
    return base


def request_json(session, method, url, *, payload=None):
    try:
        response = session.request(method, url, json=payload, timeout=(10, 45))
        result = response.json()
    except requests.RequestException:
        raise ReconcileError('service_fact_transport_unconfirmed') from None
    except ValueError:
        raise ReconcileError('service_fact_response_invalid') from None
    if response.status_code >= 400:
        code = str(result.get('error_code') or f'http_{response.status_code}') if isinstance(result, dict) else f'http_{response.status_code}'
        raise ReconcileError(code if re.fullmatch(r'[a-z0-9_]+', code) else 'service_fact_rejected')
    if not isinstance(result, dict) or result.get('code') != 200:
        raise ReconcileError('service_fact_response_invalid')
    return result


def validate_results(items, response):
    expected = {row['evidence_id']: row for row in items}
    results = response.get('results')
    if not isinstance(results, list) or len(results) != len(items):
        raise ReconcileError('service_fact_response_mismatch')
    seen = set()
    output = []
    for result in results:
        if not isinstance(result, dict) or result.get('evidence_id') not in expected or result['evidence_id'] in seen:
            raise ReconcileError('service_fact_response_mismatch')
        wanted = expected[result['evidence_id']]
        seen.add(result['evidence_id'])
        if result.get('address') != wanted['address'] or result.get('service') != 'openai':
            raise ReconcileError('service_fact_response_mismatch')
        ok = result.get('code') == 200
        if ok and (result.get('permanent') is not True or wanted['fact_type'] == 'imported' and result.get('ever_imported') is not True):
            raise ReconcileError('service_fact_unconfirmed')
        if ok and wanted['fact_type'] == 'registered' and not result.get('registration_observed_at'):
            raise ReconcileError('service_registration_fact_unconfirmed')
        output.append({'address_hash': digest(wanted['address']), 'evidence_id': wanted['evidence_id'],
            'fact_type': wanted['fact_type'], 'code': result.get('code'),
            'error_code': str(result.get('error_code') or '') if not ok else ''})
    return output


def write_receipt(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.pending')
    with temporary.open('w', encoding='utf-8') as stream:
        os.chmod(temporary, 0o600)
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    temporary.replace(path)


def run(args):
    cfg = dotenv_values(args.source_root / '.env', interpolate=False)
    require_owner = require_source_owner(args, cfg) if args.apply else None
    if not cfg.get('DATABASE_URL'):
        raise ReconcileError('source_database_missing')
    schema = cfg.get('TURB_DB_SCHEMA') or 'public'
    from core.storage.maintenance.butler_source import fact_snapshot
    rows, connection = fact_snapshot(cfg, schema, include_connection=args.apply)
    items, issues = build_items(rows, source_instance=args.source_instance, source_timezone=args.source_timezone)
    summary = {'source_instance': args.source_instance, 'mode': 'apply' if args.apply else 'dry_run',
        'captured_at': datetime.now(timezone.utc).isoformat(), 'addresses': len({r['address'] for r in items}),
        'facts': len(items), 'fact_types': dict(Counter(r['fact_type'] for r in items)), 'issue_count': len(issues), 'issues': issues,
        'manifest_sha256': digest(json.dumps(items, sort_keys=True, ensure_ascii=False)), 'results': []}
    write_receipt(args.receipt, summary)
    if not args.apply:
        return summary
    if issues:
        raise ReconcileError('service_evidence_preflight_failed')
    if (args.expected_facts is None or args.expected_facts != len(items)
            or args.expected_manifest != summary['manifest_sha256']):
        raise ReconcileError('service_fact_count_changed')
    base, key = connection
    base = transport_base(base, args.transport_base)
    require_owner()
    session = requests.Session()
    session.headers.update({'Authorization': 'Bearer ' + key, 'User-Agent': 'Turb-Service-Facts-Reconcile/1.0', 'Accept': 'application/json'})
    who = request_json(session, 'GET', base + '/me')
    capabilities = set(who.get('capabilities') or [])
    required = {'service_facts.permanent.v1', 'service_facts.reconcile.v1'}
    if not required.issubset(capabilities) or str((who.get('policy') or {}).get('service') or '').lower() != 'openai':
        raise ReconcileError('service_fact_capability_required')
    for start in range(0, len(items), args.batch_size):
        batch = items[start:start + args.batch_size]
        require_owner()
        result = request_json(session, 'POST', base + '/service-facts/batch', payload={'items': batch})
        summary['results'].extend(validate_results(batch, result))
        write_receipt(args.receipt, summary)
    if any(row['code'] != 200 for row in summary['results']):
        raise ReconcileError('service_fact_partial_failure')
    summary['completed'] = True
    write_receipt(args.receipt, summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--source-instance', required=True)
    parser.add_argument('--source-timezone', required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--expected-facts', type=int)
    parser.add_argument('--expected-manifest', help='此前 dry-run 的 manifest_sha256，apply 必须一致')
    parser.add_argument('--transport-base', help='仅供维护窗口使用的本机回环 /v1 地址')
    parser.add_argument('--batch-size', type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 200:
        parser.error('每批数量必须为 1 至 200')
    try:
        result = run(args)
    except ReconcileError as exc:
        print(json.dumps({'ok': False, 'error_code': str(exc)}, ensure_ascii=False))
        return 1
    except Exception as exc:
        print(json.dumps({'ok': False, 'error_code': 'reconcile_' + type(exc).__name__.lower()}, ensure_ascii=False))
        return 1
    print(json.dumps({key: value for key, value in result.items() if key not in {'results', 'issues'}}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
