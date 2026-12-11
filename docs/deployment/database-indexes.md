# 数据库索引维护

对已有大表在线预建索引时，先确认目标实例、备份和 schema。两项作业使用不同的表达式和入口。

## 邮箱库存资格索引

从目标 checkout 执行。默认只读检查当前数据库、schema 和索引定义。[维护命令](../../tools/maintenance/prepare_email_inventory_indexes.py) · [索引清单与校验](../../core/storage/email/inventory_indexes.py)

```bash
.venv/bin/python tools/maintenance/prepare_email_inventory_indexes.py --source-root "$PWD"
```

执行预建时给同一命令加 `--apply`。工具要求记录存储 v1 已就绪，取得迁移锁后，在自动提交连接上并发建缺失索引、更新统计，通过校验后写入 v2 标记。遇到 `schema_migration_busy` 先确认已有迁移结束，失败后可重查，已完成且有效的对象会被复用。

## Codex 账号邮箱索引

存储初始化使用 `idx_registered_accounts_normalized_email`，核对 Btree、非唯一、有效状态和账号表的规范邮箱表达式。[初始化与定义校验](../../core/storage/record_schema/indexes.py) · [索引契约用例](../../tests/storage/test_codex_account_email_index.py)

使用目标实例现有的 psql 连接。将 `app_schema` 设为已核实的 schema，先查是否有同名对象：

```sql
SELECT c.relkind, i.indisvalid, i.indisready, i.indislive, pg_get_indexdef(i.indexrelid)
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
LEFT JOIN pg_index i ON i.indexrelid = c.oid
WHERE n.nspname = :'app_schema' AND c.relname = 'idx_registered_accounts_normalized_email';
```

只在对象缺失且已进入维护窗口时，在事务外逐条执行。完成后复查定义和状态。

```sql
CREATE INDEX CONCURRENTLY idx_registered_accounts_normalized_email
ON :"app_schema".registered_accounts (LOWER(BTRIM(COALESCE(email, ''))));
ANALYZE :"app_schema".registered_accounts;
```

两项作业遇到同名异构对象或无效索引时都要先查明来源。确认没有构建仍在运行，且对象由本次失败作业生成后，才在事务外单独清理并重试。回退应用代码通常可以保留附加索引。
