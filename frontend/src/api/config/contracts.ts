/** 配置 HTTP 传输与客户端契约，编辑状态由领域草稿管理。 */

export type ConfigValue = string | number | boolean | null | string[];

export type ConfigUpdates = Record<string, ConfigValue>;

export type ConfigFieldErrors = Record<string, string>;

export type ConfigRevision = string | number | null;

export interface ConfigOption {
  value: string;
  label: string;
  disabled?: boolean;
  reason?: string;
}

export interface ConfigField {
  key: string;
  type: 'str' | 'int' | 'float' | 'bool' | 'list_str_multiline' | (string & {});
  group: string;
  label: string;
  value: ConfigValue;
  help?: string;
  secret?: boolean;
  configured?: boolean;
  default?: ConfigValue;
  options?: ConfigOption[];
  csv_options?: string[];
  country_codes?: string[];
  country_names?: Record<string, string>;
  range?: { min?: number; max?: number };
  min?: number;
  max?: number;
  readonly?: boolean;
  editable?: boolean;
  hidden?: boolean;
  disable_enable?: boolean;
  reason?: string;
  restart?: boolean;
  requires_restart?: boolean;
  hot_edit?: boolean;
  aliases?: Record<string, unknown>;
  source?: string;
  source_key?: string | null;
  published_effective_value?: ConfigValue;
  published_effective_source?: string;
  published_source_key?: string | null;
  published_revision?: ConfigRevision;
  configured_value?: ConfigValue;
  configured_source?: string;
  configured_source_key?: string | null;
  pending_reload?: boolean;
  pending?: boolean;
  invalid_env?: boolean;
  config_revision?: ConfigRevision;
  file?: string | null;
  module?: string | null;
  storage?: string;
  allow_prefix?: string;
}

export interface WorkerApplication {
  state: 'unknown' | 'pending' | 'applied' | 'error' | (string & {});
  applied_db_revision?: ConfigRevision;
  error_code?: string | null;
}

export interface ConfigSaveResponse {
  ok?: boolean;
  updated?: string[];
  ignored?: string[];
  env_updated?: string[];
  database_updated?: string[];
  reloaded?: boolean;
  reload_modules?: string[];
  restart_required?: string[];
  config_revision?: ConfigRevision;
  persisted_db_revision?: ConfigRevision;
  local_snapshot_revision?: ConfigRevision;
  web_reloaded?: boolean;
  worker_application?: WorkerApplication;
}

export interface ConfigApi {
  getSchema(options?: { signal?: AbortSignal; force?: boolean }): Promise<ConfigField[]>;
  save(updates: ConfigUpdates): Promise<ConfigSaveResponse>;
  invalidate(): void;
}
