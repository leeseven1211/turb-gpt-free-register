"""ChatGPT 凭据代次及过期时间解析的数据库约束。"""
from __future__ import annotations

from core.storage import postgres as pg

from core.storage.credential_fields import LIFECYCLE_COLUMNS


def ensure_schema(cur) -> None:
    """只安装本地约束，不从历史查活结果推断当前凭据有效性。"""
    table = pg.qualified("registered_accounts")
    for column, definition in LIFECYCLE_COLUMNS.items():
        cur.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {pg.quote_identifier(column)} {definition}")
    cur.execute(f"CREATE SEQUENCE IF NOT EXISTS {pg.qualified('account_token_observation_seq')}")
    cur.execute(f"""
        CREATE OR REPLACE FUNCTION {pg.qualified('maintain_account_token_revision')}()
        RETURNS TRIGGER LANGUAGE plpgsql AS $fn$
        DECLARE changed BOOLEAN; identity_changed BOOLEAN := FALSE; token TEXT; old_token TEXT; cached TEXT;
        BEGIN
            token := COALESCE(BTRIM(NEW.data->>'access_token'), '');
            IF TG_OP = 'INSERT' THEN
                NEW.token_revision := CASE WHEN token = '' THEN 0 ELSE 1 END;
                changed := TRUE;
            ELSE
                old_token := COALESCE(BTRIM(OLD.data->>'access_token'), '');
                identity_changed := LOWER(BTRIM(NEW.email)) IS DISTINCT FROM LOWER(BTRIM(OLD.email))
                    OR (NULLIF(OLD.data->>'user_id', '') IS NOT NULL
                        AND NEW.data->>'user_id' IS DISTINCT FROM OLD.data->>'user_id')
                    OR (NULLIF(OLD.data->>'chatgpt_account_id', '') IS NOT NULL
                        AND NEW.data->>'chatgpt_account_id' IS DISTINCT FROM OLD.data->>'chatgpt_account_id');
                changed := token IS DISTINCT FROM old_token OR identity_changed;
                IF identity_changed THEN NEW.chatgpt_session := NULL; END IF;
                NEW.token_revision := OLD.token_revision + CASE WHEN changed THEN 1 ELSE 0 END;
            END IF;
            IF changed THEN
                NEW.token_metadata_revision := NULL;
                NEW.token_expires_at := NULL;
                NEW.data := NEW.data - 'token_expired';
                NEW.token_last_observation_id := NULL;
                NEW.token_verification_revision := NULL;
                NEW.token_verification_state := NULL;
                NEW.token_verification_observation_id := NULL;
                NEW.token_verification_checked_at := NULL;
                NEW.token_verification_http_status := NULL;
                NEW.token_verification_cause_code := NULL;
                NEW.token_verification_source := NULL;
            ELSIF current_setting('turb.credential_write', TRUE) IS DISTINCT FROM 'on' THEN
                IF ROW(NEW.token_metadata_revision, NEW.token_expires_at, NEW.data->'token_expired',
                       NEW.token_last_observation_id, NEW.token_verification_revision, NEW.token_verification_state,
                       NEW.token_verification_observation_id, NEW.token_verification_checked_at,
                       NEW.token_verification_http_status, NEW.token_verification_cause_code, NEW.token_verification_source)
                   IS DISTINCT FROM
                   ROW(OLD.token_metadata_revision, OLD.token_expires_at, OLD.data->'token_expired',
                       OLD.token_last_observation_id, OLD.token_verification_revision, OLD.token_verification_state,
                       OLD.token_verification_observation_id, OLD.token_verification_checked_at,
                       OLD.token_verification_http_status, OLD.token_verification_cause_code, OLD.token_verification_source)
                THEN
                    RAISE EXCEPTION 'credential_write_requires_repository' USING ERRCODE = '23514';
                END IF;
            END IF;
            IF NEW.chatgpt_session IS NOT NULL THEN
                IF jsonb_typeof(NEW.chatgpt_session) = 'string' THEN
                    BEGIN cached := (NEW.chatgpt_session #>> '{{}}')::jsonb->>'accessToken';
                    EXCEPTION WHEN invalid_text_representation THEN cached := NULL; END;
                ELSE cached := NEW.chatgpt_session->>'accessToken';
                END IF;
                IF COALESCE(BTRIM(cached), '') IS DISTINCT FROM token OR token = '' THEN
                    NEW.chatgpt_session := NULL;
                END IF;
            END IF;
            RETURN NEW;
        END $fn$
    """)
    cur.execute(f"""
        CREATE OR REPLACE TRIGGER maintain_account_token_revision
        BEFORE INSERT OR UPDATE ON {table}
        FOR EACH ROW EXECUTE FUNCTION {pg.qualified('maintain_account_token_revision')}()
    """)
