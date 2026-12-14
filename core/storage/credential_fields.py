"""ChatGPT 凭据代次与当前核验字段的窄列契约。"""

LIFECYCLE_COLUMNS = {
    "token_revision": "BIGINT NOT NULL DEFAULT 0",
    "token_metadata_revision": "BIGINT",
    "token_last_observation_id": "BIGINT",
    "token_verification_revision": "BIGINT",
    "token_verification_state": "TEXT",
    "token_verification_observation_id": "BIGINT",
    "token_verification_checked_at": "TEXT",
    "token_verification_http_status": "INTEGER",
    "token_verification_cause_code": "TEXT",
    "token_verification_source": "TEXT",
}
