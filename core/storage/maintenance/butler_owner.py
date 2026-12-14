"""Butler 维护源实例的专用所有权围栏；不向命令层返回连接。"""
from pathlib import Path
from core.storage.maintenance.butler_source import ReconcileError, owner_connection


def bind_source_owner(source_root, cfg):
    root = Path(source_root).resolve()
    raw_directory = str(cfg.get('TURB_RUNTIME_DIR') or '').strip()
    if str(cfg.get('TURB_RUNTIME_MODE') or 'combined').strip().lower() in {'web', 'worker'} and not raw_directory:
        raise ReconcileError('runtime_directory_required')
    directory = Path(raw_directory) if raw_directory else root / 'logs' / 'run'
    if not directory.is_absolute():
        raise ReconcileError('runtime_directory_absolute_required')
    from core.runtime.bootstrap import RuntimeBootstrap
    from core.runtime.standalone import require_standalone_owner
    bootstrap = RuntimeBootstrap(mode='combined',
        instance_id=str(cfg.get('TURB_INSTANCE_ID') or 'default').strip(),
        runtime_dir=directory.resolve(), release='', legacy_paths=not raw_directory)
    def connect():
        return owner_connection(cfg)
    require_standalone_owner(bootstrap=bootstrap, schema=cfg.get('TURB_DB_SCHEMA') or 'public',
                             connect_dedicated=connect)
    return require_standalone_owner
