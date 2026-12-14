"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations

from typing import Callable



def _message_otp(payload: dict) -> str | None:
    import core.email.email_butler.client as legacy
    direct = str(payload.get("verification_code") or "").strip()
    if legacy._OTP_RE.fullmatch(direct):
        return direct
    messages = payload.get("messages") if isinstance(payload.get("messages"), list) else []
    for message in messages:
        if not isinstance(message, dict):
            continue
        direct = str(message.get("code") or "").strip()
        if legacy._OTP_RE.fullmatch(direct):
            return direct
        item = {
            "from": message.get("from") or "",
            "subject": message.get("subject") or "",
            "text": message.get("body_text") or message.get("snippet") or "",
            "html": message.get("body_html") or "",
        }
        extracted = legacy.extract_otp(item)
        if extracted:
            return extracted
    return None



def _is_transient_inbound_error(exc: Exception) -> bool:
    import core.email.email_butler.client as legacy
    message = str(exc or "")
    return any(marker in message for marker in legacy._TRANSIENT_INBOUND_ERROR_MARKERS)



def _require_recipient_capability(api_base: str, api_key: str) -> None:
    """能力只缓存一分钟，并按固定地址和密钥身份隔离，缓存不持有密钥值。"""
    import core.email.email_butler.client as legacy
    identity = (api_base, legacy.hashlib.sha256(api_key.encode()).hexdigest())
    now = legacy.time.monotonic()
    if legacy._RECIPIENT_CAPABILITY_CACHE.get(identity, 0) > now:
        return
    try:
        payload = legacy._request("GET", "/me", api_base=api_base, api_key=api_key)
    except legacy.EmailButlerClientError as exc:
        if legacy.re.search(r"HTTP (404|405)\b", str(exc)):
            raise legacy.EmailButlerClientError("recipient_contract_unsupported: Email Butler 缺少能力声明接口", error_code="recipient_contract_unsupported") from exc
        raise
    capabilities = payload.get("capabilities")
    if not isinstance(capabilities, list) or legacy._RECIPIENT_CAPABILITY not in capabilities:
        raise legacy.EmailButlerClientError("recipient_contract_unsupported: Email Butler 未声明严格收件证据能力", error_code="recipient_contract_unsupported")
    legacy._RECIPIENT_CAPABILITY_CACHE[identity] = now + 60



def _validate_recipient_match(payload: dict, target: str, strict_family: bool, mailbox: str) -> None:
    """正负查询回执都必须声明原完整地址、族隔离和最终收件箱。"""
    import core.email.email_butler.client as legacy
    if payload.get("recipient_mode") != legacy._RECIPIENT_MODE or not isinstance(payload.get("recipient_match"), dict):
        raise legacy.EmailButlerClientError("recipient_contract_unsupported: Email Butler 缺少严格收件回执", error_code="recipient_contract_unsupported")
    match = payload["recipient_match"]
    if legacy._cache_key(match.get("email")) != target or match.get("strict_family") is not strict_family:
        raise legacy.EmailButlerClientError("recipient_mismatch: 严格收件回执的完整地址或族隔离标志不一致", error_code="recipient_mismatch")
    if legacy._cache_key(match.get("mailbox_email")) != mailbox:
        raise legacy.EmailButlerClientError("mailbox_mismatch: 严格收件回执的最终收件箱不一致", error_code="mailbox_mismatch")



def _validate_recipient_receipt(payload: dict, target: str, strict_family: bool, mailbox: str) -> None:
    """候选邮件还必须有可唯一匹配完整原地址的投递证据。"""
    import core.email.email_butler.client as legacy
    legacy._validate_recipient_match(payload, target, strict_family, mailbox)
    evidence = payload.get("recipient_evidence")
    address_fields = ("original_recipients", "displayed_recipients", "forwarding_destinations", "received_for",
                      "hme_recipients", "conflicting_original_families")
    if (not isinstance(evidence, dict) or not any(evidence.get(field) for field in address_fields)
            or any(not isinstance(evidence.get(field, []), list)
                   or any(not isinstance(value, str) for value in evidence.get(field, [])) for field in address_fields)):
        raise legacy.EmailButlerClientError("recipient_evidence_missing: 严格收件回执缺少有效投递证据", error_code="recipient_evidence_missing")
    from core.email.recipients import candidate_match

    if not candidate_match(target, {"recipient_evidence": evidence}, forwarded=True, strict_family=strict_family):
        originals = {legacy._cache_key(value) for value in evidence.get("original_recipients", [])}
        family = target.partition("@")[0].split("+", 1)[0] + "@" + target.partition("@")[2]

        def same_family(address: str) -> bool:
            return address.partition("@")[0].split("+", 1)[0] + "@" + address.partition("@")[2] == family

        displayed = {legacy._cache_key(value) for value in evidence.get("displayed_recipients", []) if same_family(legacy._cache_key(value))}
        # 严格母地址只有显示母地址时，无法排除被改写的子地址，统一归为歧义。
        ambiguous_parent = (strict_family and "+" not in target.partition("@")[0]
                            and not any(same_family(value) for value in originals) and displayed == {target})
        error_code = "recipient_ambiguous" if target in originals or ambiguous_parent else "recipient_mismatch"
        raise legacy.EmailButlerClientError(f"{error_code}: 原始收件证据无法唯一匹配完整地址", error_code=error_code)



def fetch_inbound_otp(email: str, after_ts: float | None = None, max_wait: int | None = None,
                      poll_interval: int | None = None, settle_seconds: int | None = None,
                      local_probe: Callable[[], str | None] | None = None, *,
                      require_recipient_evidence: bool = False, strict_family: bool = False,
                      mailbox_email: str | None = None, api_base: str | None = None,
                      api_key: str | None = None, acquisition_id: str = '',
                      lease_id: str = '', client_id: str = '', credential_ref: str = '') -> str:
    """通过原 v2 租约取码，保留完整地址、服务及挑战时间边界。"""
    import core.email.email_butler.client as legacy
    target = legacy._cache_key(email)
    cached = legacy.get_account_context(target)
    if (cached is not None and (api_base is None or cached.api_base == api_base)
            and (api_key is None or cached.api_key == api_key)):
        account = cached
    else:
        account = legacy.EmailButlerAccount(email=target, mailbox_id='', api_base=api_base, api_key=api_key,
            provider='icloud_hme', mailbox_email=legacy._cache_key(mailbox_email), acquisition_id=acquisition_id)
    if acquisition_id:
        account.acquisition_id = acquisition_id
    if lease_id:
        account.lease_id = lease_id
    if client_id:
        account.client_id = client_id
    if credential_ref:
        account.credential_ref = credential_ref
    return legacy._fetch_v2_otp(account, after_ts=after_ts, max_wait=max_wait, poll_interval=poll_interval)



def fetch_latest_otp(email: str, after_ts: float | None = None, max_wait: int | None = None,
                     poll_interval: int | None = None, settle_seconds: int | None = None) -> str:
    """所有 Butler Provider 均使用固定租约取码，不暴露物理收件箱。"""
    import core.email.email_butler.client as legacy
    account = legacy.get_account_context(email) or legacy.restore_account_context(email)
    return legacy._fetch_v2_otp(account, after_ts=after_ts, max_wait=max_wait, poll_interval=poll_interval)



def _v2_error(exc):
    import core.email.email_butler.client as legacy
    error = legacy.EmailButlerClientError(str(exc), status_code=exc.status_code, error_code=exc.error_code)
    error.retryable = exc.retryable
    error.request_unknown = exc.request_unknown
    error.request_id = exc.request_id
    return error



def _fetch_v2_otp(account, *, after_ts=None, max_wait=None, poll_interval=None):
    import core.email.email_butler.client as legacy
    from core.email.email_butler import v2, lease_bindings
    from core.auth.email_guard import observe_candidate, current_session
    connection = {'api_base': legacy._api_base(account.api_base), 'api_key': legacy._api_key(account.api_key)}
    try:
        binding = lease_bindings.resolve(account.email, **connection,
            credential_ref=account.credential_ref, acquisition_id=account.acquisition_id,
            lease_id=account.lease_id, client_id=account.client_id)
    except v2.ButlerV2Error as exc:
        raise legacy._v2_error(exc) from exc
    account.lease_id, account.client_id = binding['lease_id'], binding['client_id']
    account.api_base = binding['api_base']
    legacy._CONTEXT_CACHE[legacy._cache_key(account.email)] = account
    wait_seconds = max(1, int(max_wait if max_wait is not None else legacy._email_cfg.OTP_MAX_WAIT))
    interval = max(0, int(poll_interval if poll_interval is not None else 1))
    anchor = float(after_ts) if after_ts is not None else legacy.time.time() - 30
    since = legacy.datetime.fromtimestamp(anchor, legacy.timezone.utc).isoformat().replace('+00:00', 'Z')
    session = current_session()
    cursor = dict((session.row if session else {}).get('cursor') or {})
    after_code_id = cursor.get('butler_v2_after_code_id')
    if cursor.get('butler_v2_lease_id') != binding['lease_id']:
        after_code_id = None
    deadline = legacy.time.monotonic() + wait_seconds
    last_code, last_error = 'inbound_code_timeout', '尚未收到当前时间窗口内的验证码'
    while legacy.time.monotonic() < deadline:
        legacy.cooperative_checkpoint()
        remaining = max(0, deadline - legacy.time.monotonic())
        chunk = min(20, int(legacy.cooperative_poll_limit(20)), int(remaining))
        try:
            result = v2.code(binding['lease_id'], **connection, since=since, after_code_id=after_code_id,
                wait_seconds=max(0, chunk), timeout=min(remaining + 1, max(legacy._request_timeout(), chunk + 5)))
            legacy.cooperative_checkpoint()
            if result['service'] != 'openai' or result['lease_id'] != binding['lease_id']:
                raise v2.ButlerV2Error('lease_identity_mismatch', '验证码回执不属于原服务租约')
            if result['status'] == 'matched':
                if not legacy._OTP_RE.fullmatch(result['verification_code']):
                    raise v2.ButlerV2Error('otp_format_invalid', 'OpenAI 验证码须为六位数字')
                received = legacy.datetime.fromisoformat(result['received_at'].replace('Z', '+00:00'))
                if received.timestamp() < anchor:
                    raise v2.ButlerV2Error('otp_before_challenge', '验证码邮件早于本次挑战')
                event = result['code_id']
                identity = legacy.hashlib.sha256(f"{binding['api_base']}:{binding['lease_id']}".encode()).hexdigest()[:24]
                # 记录 v2 的租约授权与邮件事件回执，不伪造旧 MIME 收件证据。
                observe_candidate(f'butler-v2:{identity}:{event}',
                    evidence={'contract': 'butler.v2.lease', 'recipient': legacy._cache_key(account.email),
                              'lease_id': binding['lease_id'], 'service': 'openai',
                              'code_id': event, 'received_at': result['received_at']},
                    cursor={'inbox_key': identity, 'message_id': event, 'message_mapping': 'stable_id',
                            'butler_v2_lease_id': binding['lease_id'], 'butler_v2_after_code_id': event})
                return result['verification_code']
            last_code = 'inbound_code_ambiguous' if result['status'] == 'ambiguous' else 'inbound_code_timeout'
            last_error = ('同一挑战窗口存在多个投递候选，未任取验证码' if result['status'] == 'ambiguous'
                          else '尚未收到当前时间窗口内的验证码')
        except v2.ButlerV2Error as exc:
            if not exc.retryable:
                raise legacy._v2_error(exc) from exc
            last_code, last_error = exc.error_code, str(exc)
        remaining = deadline - legacy.time.monotonic()
        if remaining > 0:
            legacy.bounded_sleep(min(max(interval, .1), remaining))
    raise legacy.EmailButlerClientError(f'{last_code}: 等待 Email Butler 验证码超时；{last_error}', error_code=last_code)
