"""批量选择、管理批次、执行关系与投影的基础 DDL。"""
from __future__ import annotations


_DDL = r"""
CREATE TABLE IF NOT EXISTS operation_selections (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  selection_kind TEXT NOT NULL CHECK (selection_kind IN ('account_query','explicit_ids','batch_targets','retry_members')),
  request_key TEXT NOT NULL UNIQUE,
  request_hash TEXT NOT NULL,
  query_version INTEGER NOT NULL CHECK (query_version > 0),
  query_spec JSONB NOT NULL CHECK (jsonb_typeof(query_spec)='object'),
  action_key TEXT NOT NULL,
  action_version INTEGER NOT NULL CHECK (action_version > 0),
  selection_revision BIGINT NOT NULL DEFAULT 0,
  parameters JSONB NOT NULL DEFAULT '{}', parameters_hash TEXT NOT NULL,
  config_revision TEXT NOT NULL, config_snapshot JSONB NOT NULL DEFAULT '{}',
  status TEXT NOT NULL CHECK (status IN ('preparing','ready','failed','expired','consumed')),
  total_count BIGINT CHECK (total_count >= 0),
  selected_at TIMESTAMPTZ,
  expires_at TIMESTAMPTZ NOT NULL,
  consumed_by_batch_id BIGINT REFERENCES operation_batches(id) ON DELETE RESTRICT,
  consumed_by_round_id BIGINT,
  basis_batch_id BIGINT REFERENCES operation_batches(id) ON DELETE RESTRICT,
  observed_summary_revision BIGINT, basis_summary_revision BIGINT,
  counts_changed_since_request BOOLEAN NOT NULL DEFAULT FALSE,
  owner_id TEXT, lease_until TIMESTAMPTZ, fence BIGINT NOT NULL DEFAULT 0,
  attempts INTEGER NOT NULL DEFAULT 0, next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  error_code TEXT, error_detail JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (status NOT IN ('ready','consumed') OR (selected_at IS NOT NULL AND total_count IS NOT NULL)),
  CHECK (NOT (consumed_by_batch_id IS NOT NULL AND consumed_by_round_id IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS operation_selection_targets (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  selection_id BIGINT NOT NULL REFERENCES operation_selections(id) ON DELETE RESTRICT,
  target_kind TEXT NOT NULL CHECK (target_kind IN ('account','credential')),
  target_id BIGINT NOT NULL, ordinal BIGINT NOT NULL CHECK (ordinal > 0),
  canonical_target_id BIGINT REFERENCES operation_selection_targets(id) ON DELETE RESTRICT,
  source_target_round_id BIGINT, source_run_id_snapshot BIGINT,
  display_snapshot JSONB NOT NULL DEFAULT '{}',
  match_evidence JSONB NOT NULL DEFAULT '{}', baseline JSONB NOT NULL DEFAULT '{}',
  latest_requested_round_id BIGINT,
  current_contribution JSONB NOT NULL DEFAULT '{"pending_submit":1}',
  current_projection_revision BIGINT NOT NULL DEFAULT 0,
  UNIQUE(selection_id,target_kind,target_id), UNIQUE(selection_id,ordinal)
);

CREATE TABLE IF NOT EXISTS operation_batch_controls (
  batch_id BIGINT PRIMARY KEY REFERENCES operation_batches(id) ON DELETE RESTRICT,
  manager_version INTEGER NOT NULL CHECK (manager_version=1),
  selection_id BIGINT NOT NULL UNIQUE REFERENCES operation_selections(id) ON DELETE RESTRICT,
  initial_round_id BIGINT,
  action_key TEXT NOT NULL, action_version INTEGER NOT NULL,
  result_version INTEGER NOT NULL, parameters JSONB NOT NULL, config_snapshot JSONB NOT NULL,
  config_revision TEXT NOT NULL,
  request_key TEXT NOT NULL UNIQUE, request_hash TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('active','cancel_requested','stop_requested','ended')),
  is_paused BOOLEAN NOT NULL DEFAULT FALSE,
  control_revision BIGINT NOT NULL DEFAULT 1,
  summary_revision BIGINT NOT NULL DEFAULT 0,
  next_round_no BIGINT NOT NULL DEFAULT 2,
  desired_workers INTEGER NOT NULL CHECK (desired_workers > 0),
  counts JSONB NOT NULL, metrics JSONB NOT NULL DEFAULT '{}',
  projected_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  last_expand_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  archived_at TIMESTAMPTZ, purge_started_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS operation_batch_rounds (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  batch_id BIGINT NOT NULL REFERENCES operation_batch_controls(batch_id) ON DELETE RESTRICT,
  round_no BIGINT NOT NULL CHECK (round_no > 0),
  request_kind TEXT NOT NULL CHECK (request_kind IN ('initial','manual_retry')),
  request_key TEXT NOT NULL, request_hash TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('preparing','active','settling','completed','failed')),
  member_selection_id BIGINT REFERENCES operation_selections(id) ON DELETE RESTRICT,
  target_count BIGINT CHECK (target_count >= 0),
  materialized_count BIGINT NOT NULL DEFAULT 0 CHECK (materialized_count >= 0),
  materialization_cursor BIGINT NOT NULL DEFAULT 0,
  unmaterialized_bucket TEXT NOT NULL DEFAULT 'pending_submit'
    CHECK (unmaterialized_bucket IN ('pending_submit','cancelled')),
  control_revision BIGINT NOT NULL DEFAULT 1,
  control_action TEXT NOT NULL DEFAULT 'none' CHECK (control_action IN ('none','cancel_not_started','request_stop')),
  control_command_id BIGINT,
  counts JSONB NOT NULL DEFAULT '{}', metrics JSONB NOT NULL DEFAULT '{}',
  summary_revision BIGINT NOT NULL DEFAULT 0,
  owner_id TEXT, lease_until TIMESTAMPTZ, fence BIGINT NOT NULL DEFAULT 0,
  next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completion_reason TEXT, preparation_error_code TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), frozen_at TIMESTAMPTZ, completed_at TIMESTAMPTZ,
  UNIQUE(batch_id,round_no), UNIQUE(batch_id,request_key),
  CHECK (target_count IS NULL OR materialized_count <= target_count)
);

CREATE TABLE IF NOT EXISTS operation_batch_target_rounds (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  batch_id BIGINT NOT NULL REFERENCES operation_batch_controls(batch_id) ON DELETE RESTRICT,
  round_id BIGINT NOT NULL REFERENCES operation_batch_rounds(id) ON DELETE RESTRICT,
  member_target_id BIGINT NOT NULL REFERENCES operation_selection_targets(id) ON DELETE RESTRICT,
  canonical_target_id BIGINT NOT NULL REFERENCES operation_selection_targets(id) ON DELETE RESTRICT,
  ordinal BIGINT NOT NULL,
  admission_state TEXT NOT NULL CHECK (admission_state IN
    ('pending_submit','waiting_account','submitted','not_executed','cancelled')),
  chain_state TEXT NOT NULL DEFAULT 'not_started'
    CHECK (chain_state IN ('not_started','started','waiting','closed')),
  chain_started_at TIMESTAMPTZ, chain_closed_at TIMESTAMPTZ,
  source_revision BIGINT NOT NULL DEFAULT 0,
  applied_revision BIGINT NOT NULL DEFAULT 0,
  owner_id TEXT, lease_until TIMESTAMPTZ, fence BIGINT NOT NULL DEFAULT 0,
  next_prepare_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  prepare_attempts INTEGER NOT NULL DEFAULT 0,
  blocker_task_id_snapshot BIGINT, blocker_run_id_snapshot BIGINT,
  retry_from_target_round_id BIGINT REFERENCES operation_batch_target_rounds(id) ON DELETE RESTRICT,
  outcome TEXT NOT NULL DEFAULT 'pending_submit',
  result_version INTEGER NOT NULL, result JSONB NOT NULL DEFAULT '{}',
  applied_contribution JSONB NOT NULL DEFAULT '{"pending_submit":1}',
  reason_code TEXT, projected_at TIMESTAMPTZ,
  next_execution_generation BIGINT NOT NULL DEFAULT 1,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(round_id,canonical_target_id), UNIQUE(round_id,ordinal), UNIQUE(member_target_id,round_id),
  CHECK (applied_revision <= source_revision)
);

CREATE TABLE IF NOT EXISTS operation_batch_run_links (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  target_round_id BIGINT NOT NULL REFERENCES operation_batch_target_rounds(id) ON DELETE RESTRICT,
  task_id BIGINT REFERENCES operation_tasks(id) ON DELETE SET NULL,
  run_id BIGINT REFERENCES operation_runs(id) ON DELETE SET NULL,
  task_id_snapshot BIGINT NOT NULL, run_id_snapshot BIGINT NOT NULL,
  step_key TEXT NOT NULL, execution_generation BIGINT NOT NULL,
  relation TEXT NOT NULL CHECK (relation IN ('owned_root','owned_child','owned_continuation','external_blocker')),
  archive_state TEXT NOT NULL DEFAULT 'live' CHECK (archive_state IN ('live','pending','archived')),
  result_archive_ref TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(target_round_id,run_id_snapshot,relation)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_bulk_owned_run ON operation_batch_run_links(run_id_snapshot)
  WHERE relation IN ('owned_root','owned_child','owned_continuation');

CREATE UNIQUE INDEX IF NOT EXISTS uq_bulk_owned_generation ON operation_batch_run_links(target_round_id,step_key,execution_generation)
  WHERE relation IN ('owned_root','owned_child','owned_continuation');

CREATE TABLE IF NOT EXISTS operation_projection_outbox (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  event_key TEXT NOT NULL UNIQUE,
  consumer_kind TEXT NOT NULL CHECK (consumer_kind IN ('bulk_target','task_read_model')),
  target_round_id BIGINT REFERENCES operation_batch_target_rounds(id) ON DELETE RESTRICT,
  task_id BIGINT REFERENCES operation_tasks(id) ON DELETE SET NULL,
  task_id_snapshot BIGINT,
  source_kind TEXT NOT NULL, source_id BIGINT NOT NULL, source_revision BIGINT NOT NULL,
  event_kind TEXT NOT NULL,
  available_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  attempts INTEGER NOT NULL DEFAULT 0, error_code TEXT,
  processed_at TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK ((consumer_kind='bulk_target' AND target_round_id IS NOT NULL)
    OR (consumer_kind='task_read_model' AND task_id_snapshot IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS operation_batch_control_commands (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  batch_id BIGINT NOT NULL REFERENCES operation_batch_controls(batch_id) ON DELETE RESTRICT,
  request_key TEXT NOT NULL, request_hash TEXT NOT NULL,
  action TEXT NOT NULL CHECK (action IN ('cancel_not_started','request_stop','pause','resume')),
  scope_kind TEXT NOT NULL CHECK (scope_kind IN ('batch','round')),
  scope_round_id BIGINT REFERENCES operation_batch_rounds(id) ON DELETE RESTRICT,
  through_round_no BIGINT NOT NULL,
  expected_control_revision BIGINT NOT NULL, result_control_revision BIGINT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('accepted','settling','completed','failed')),
  next_round_id BIGINT, settlement_cursor BIGINT NOT NULL DEFAULT 0,
  owner_id TEXT, lease_until TIMESTAMPTZ, fence BIGINT NOT NULL DEFAULT 0,
  error_code TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), completed_at TIMESTAMPTZ,
  UNIQUE(batch_id,request_key),
  CHECK ((scope_kind='round')=(scope_round_id IS NOT NULL))
);

CREATE INDEX IF NOT EXISTS idx_selection_prepare ON operation_selections(next_attempt_at,id) WHERE status='preparing';

CREATE INDEX IF NOT EXISTS idx_selection_expire ON operation_selections(expires_at,id) WHERE status IN ('ready','failed');

CREATE INDEX IF NOT EXISTS idx_selection_canonical ON operation_selection_targets(canonical_target_id,selection_id);

CREATE INDEX IF NOT EXISTS idx_round_prepare ON operation_batch_rounds(next_attempt_at,id) WHERE state IN ('preparing','active');

CREATE INDEX IF NOT EXISTS idx_target_prepare ON operation_batch_target_rounds(next_prepare_at,id)
  WHERE admission_state IN ('pending_submit','waiting_account') AND chain_state='not_started';

CREATE INDEX IF NOT EXISTS idx_target_page ON operation_batch_target_rounds(round_id,outcome,ordinal,id);

CREATE INDEX IF NOT EXISTS idx_target_current ON operation_batch_target_rounds(canonical_target_id,round_id DESC);

CREATE INDEX IF NOT EXISTS idx_target_unsettled ON operation_batch_target_rounds(round_id,id)
  WHERE chain_state<>'closed' OR source_revision<>applied_revision;

CREATE INDEX IF NOT EXISTS idx_run_link_run ON operation_batch_run_links(run_id) WHERE run_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_run_link_task ON operation_batch_run_links(task_id);

CREATE INDEX IF NOT EXISTS idx_projection_task ON operation_projection_outbox(task_id);

CREATE INDEX IF NOT EXISTS idx_projection_pending ON operation_projection_outbox(consumer_kind,available_at,id)
  WHERE processed_at IS NULL;

CREATE INDEX IF NOT EXISTS idx_control_settle ON operation_batch_control_commands(state,id)
  WHERE state IN ('accepted','settling');
"""
