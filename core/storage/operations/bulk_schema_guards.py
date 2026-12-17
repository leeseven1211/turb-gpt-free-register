"""数据库中的批量执行引用、归属和固定名单保护。"""
from __future__ import annotations


def _install_guards(cur, *, store) -> None:
    """保留批次的执行引用不能被旧任务清理路径物理删除。"""
    fn = store._table("bulk_protect_owned_delete")
    links = store._table("operation_batch_run_links")
    targets = store._table("operation_batch_target_rounds")
    controls = store._table("operation_batch_controls")
    cur.execute(f"""CREATE OR REPLACE FUNCTION {fn}() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE
      protected boolean;
    BEGIN
      -- 列由触发表决定。分开编译查询，通用计划仍能按实时外键等值查找。
      IF TG_TABLE_NAME='operation_runs' THEN
        SELECT EXISTS(SELECT 1 FROM {links} l JOIN {targets} t ON t.id=l.target_round_id
                      JOIN {controls} c ON c.batch_id=t.batch_id
                      WHERE l.run_id=OLD.id AND l.relation <> 'external_blocker'
                        AND c.purge_started_at IS NULL) INTO protected;
      ELSE
        SELECT EXISTS(SELECT 1 FROM {links} l JOIN {targets} t ON t.id=l.target_round_id
                      JOIN {controls} c ON c.batch_id=t.batch_id
                      WHERE l.task_id=OLD.id AND l.relation <> 'external_blocker'
                        AND c.purge_started_at IS NULL) INTO protected;
      END IF;
      IF protected THEN
        RAISE EXCEPTION '批次仍保留执行资料，禁止物理删除' USING ERRCODE='23503';
      END IF;
      RETURN OLD;
    END $$""")
    for table in ("operation_tasks", "operation_runs"):
        name = "bulk_preserve_owned"
        cur.execute("SELECT 1 FROM pg_trigger WHERE tgrelid=%s::regclass AND tgname=%s", (store._table(table), name))
        if not cur.fetchone():
            cur.execute(
                f"CREATE TRIGGER {name} BEFORE DELETE ON {store._table(table)} FOR EACH ROW EXECUTE FUNCTION {fn}()"
            )


def _install_relationships(cur, *, store) -> None:
    """数据库直接写入也不能把目标、轮次或执行绑定到另一批。"""
    fn = store._table("bulk_validate_relationship")
    rounds = store._table("operation_batch_rounds")
    members = store._table("operation_selection_targets")
    controls = store._table("operation_batch_controls")
    runs = store._table("operation_runs")
    cur.execute(f"""CREATE OR REPLACE FUNCTION {fn}() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF TG_TABLE_NAME='operation_batch_target_rounds' THEN
        IF NOT EXISTS(SELECT 1 FROM {rounds} r JOIN {controls} c ON c.batch_id=r.batch_id
                      JOIN {members} m ON m.id=NEW.member_target_id
                      JOIN {members} root ON root.id=NEW.canonical_target_id
                      WHERE r.id=NEW.round_id AND r.batch_id=NEW.batch_id AND m.selection_id=r.member_selection_id
                        AND COALESCE(m.canonical_target_id,m.id)=root.id AND root.selection_id=c.selection_id) THEN
          RAISE EXCEPTION '批量目标、轮次和根名单归属不一致' USING ERRCODE='23514';
        END IF;
      ELSE
        -- 两条 SET NULL 外键的触发顺序不固定。仅在原任务与执行都已删除时
        -- 同步解除遗留的实时引用，不改历史快照，普通更新仍须通过归属校验。
        IF TG_OP='UPDATE' AND NEW.task_id IS NULL AND OLD.task_id IS NOT NULL
           AND NEW.run_id=OLD.run_id AND OLD.run_id=NEW.run_id_snapshot
           AND OLD.task_id=NEW.task_id_snapshot AND OLD.run_id_snapshot=NEW.run_id_snapshot
           AND OLD.task_id_snapshot=NEW.task_id_snapshot
           AND NOT EXISTS(SELECT 1 FROM {store._table("operation_tasks")} WHERE id=OLD.task_id)
           AND NOT EXISTS(SELECT 1 FROM {runs} WHERE id=OLD.run_id) THEN
          NEW.run_id := NULL;
        END IF;
        IF NEW.run_id IS NOT NULL AND NOT EXISTS(SELECT 1 FROM {runs} r WHERE r.id=NEW.run_id
                 AND r.task_id=NEW.task_id AND r.id=NEW.run_id_snapshot AND r.task_id=NEW.task_id_snapshot) THEN
          RAISE EXCEPTION '批量执行与逻辑任务归属不一致' USING ERRCODE='23514';
        END IF;
      END IF;
      RETURN NEW;
    END $$""")
    for name in ("operation_batch_target_rounds", "operation_batch_run_links"):
        cur.execute(
            "SELECT 1 FROM pg_trigger WHERE tgrelid=%s::regclass AND tgname=%s",
            (store._table(name), "bulk_validate_relationship"),
        )
        if not cur.fetchone():
            cur.execute(
                f"CREATE TRIGGER bulk_validate_relationship BEFORE INSERT OR UPDATE ON {store._table(name)} FOR EACH ROW EXECUTE FUNCTION {fn}()"
            )


def _install_frozen_target_guard(cur, *, store) -> None:
    """一次语句集合校验固定证据，避免预检批量更新逐行读取选择状态。"""
    fn = store._table("bulk_protect_frozen_target_statement")
    cur.execute(f"""CREATE OR REPLACE FUNCTION {fn}() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF EXISTS(
        SELECT 1 FROM bulk_old_targets old_target
        LEFT JOIN bulk_new_targets new_target ON new_target.id=old_target.id
        JOIN {store._table("operation_selections")} selection ON selection.id=old_target.selection_id
        WHERE selection.status IN ('ready','consumed')
          AND (new_target.id IS NULL OR ROW(new_target.selection_id,new_target.target_kind,new_target.target_id,new_target.ordinal,new_target.canonical_target_id,
                  new_target.source_target_round_id,new_target.source_run_id_snapshot,new_target.display_snapshot,new_target.match_evidence,new_target.baseline)
              IS DISTINCT FROM
              ROW(old_target.selection_id,old_target.target_kind,old_target.target_id,old_target.ordinal,old_target.canonical_target_id,
                  old_target.source_target_round_id,old_target.source_run_id_snapshot,old_target.display_snapshot,old_target.match_evidence,old_target.baseline))
      ) THEN
        RAISE EXCEPTION '固定名单身份和证据不得改写' USING ERRCODE='23514';
      END IF;
      RETURN NULL;
    END $$""")
    relation = store._table("operation_selection_targets")
    # 同名旧BEFORE ROW触发器必须替换；仅IF NOT EXISTS会让部署仍运行旧N次查询。
    cur.execute("SELECT tgtype,tgoldtable,tgnewtable FROM pg_trigger WHERE tgrelid=%s::regclass AND tgname=%s",
                (relation,"bulk_frozen_target"))
    previous = cur.fetchone()
    if previous and (previous["tgtype"] != 16 or previous["tgoldtable"] != "bulk_old_targets" or previous["tgnewtable"] != "bulk_new_targets"):
        cur.execute(f"DROP TRIGGER bulk_frozen_target ON {relation}")
        previous = None
    if not previous:
        cur.execute(f"""CREATE TRIGGER bulk_frozen_target AFTER UPDATE ON {relation}
            REFERENCING OLD TABLE AS bulk_old_targets NEW TABLE AS bulk_new_targets
            FOR EACH STATEMENT EXECUTE FUNCTION {fn}()""")
