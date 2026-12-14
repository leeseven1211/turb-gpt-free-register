"""旧注册链缺省状态的映射填充，保持调用方单次集合更新和事务。"""

from core.storage.orm import closing_job_access as mapped


def fill_unlinked_attempts(cur, facts: list[dict]) -> None:
    # 与旧 f.legacy_unlinked 谓词等价；即使没有匹配项也保留一次 UPDATE。
    source = mapped.recordset(
        [{key: fact[key] for key in ('root', 'email', 'email_source')}
         for fact in facts if fact['legacy_unlinked']],
        text='email email_source', bigint='root',
    )
    attempt = mapped.Fact
    changes = {
        'root_job_id': mapped.func.coalesce(attempt.root_job_id, source.c.root),
        'email_snapshot': mapped.case((attempt.email_snapshot == '', source.c.email), else_=attempt.email_snapshot),
        'email': mapped.func.coalesce(mapped.func.nullif(attempt.email, ''), source.c.email),
        'email_source': mapped.func.coalesce(attempt.email_source, source.c.email_source),
    }
    for key, states, replacement in (
        ('checkpoint', ('unknown', ''), 'created'),
        ('remote_identity_state', ('unknown', ''), 'not_started'),
        ('remote_account_state', ('unknown', ''), 'not_started'),
        ('local_account_state', ('unknown', 'missing', ''), 'none'),
        ('target_status', ('unknown', ''), 'pending'),
    ):
        field = getattr(attempt, key)
        changes[key] = mapped.case((field.in_(states), replacement), else_=field)
    mapped.registration(
        cur, mapped.update(attempt).values(**changes).where(
            mapped.func.coalesce(attempt.source_root_job_id, attempt.root_job_id) == source.c.root,
        ),
    )
