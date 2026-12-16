import type { components } from '../config-schema';

/** 配置 HTTP 传输与客户端契约，编辑状态由领域草稿管理。 */

export type ConfigValue = components['schemas']['ConfigValue'];

export type ConfigUpdates = Record<string, ConfigValue>;

export type ConfigFieldErrors = Record<string, string>;

export type ConfigRevision = components['schemas']['ConfigRevision'];

export type ConfigOption = components['schemas']['ConfigOption'];

export interface ConfigField extends Omit<components['schemas']['ConfigField'], 'type'> {
  type: 'str' | 'int' | 'float' | 'bool' | 'list_str_multiline' | (string & {});
}

export interface WorkerApplication extends Omit<components['schemas']['WorkerApplication'], 'state'> {
  state: 'unknown' | 'pending' | 'applied' | 'error' | (string & {});
}

export interface ConfigSaveResponse extends Omit<
  components['schemas']['ConfigSaveResponse'],
  'worker_application'
> {
  worker_application?: WorkerApplication;
}

export interface ConfigApi {
  getSchema(options?: { signal?: AbortSignal; force?: boolean }): Promise<ConfigField[]>;
  save(updates: ConfigUpdates): Promise<ConfigSaveResponse>;
  invalidate(): void;
}
