"""随部署载荷发送的现役 libpq 连接目标固定性检查；不连接数据库。"""
import json, os
from psycopg.conninfo import conninfo_to_dict
params = conninfo_to_dict(os.environ['DATABASE_URL'])
keys = {'host':'PGHOST', 'hostaddr':'PGHOSTADDR', 'port':'PGPORT', 'dbname':'PGDATABASE', 'user':'PGUSER'}
fixed = all(params.get(key) or variable in os.environ for key,variable in keys.items())
# service 中的参数优先于 PG 默认值。只有目标全部显式写在 DSN，或 service
# 本身及其文件选择也已固定，才能排除旧 bootstrap 偷带另一组连接目标。
if not all(params.get(key) for key in keys):
    service = params.get('service') or os.environ.get('PGSERVICE')
    fixed = fixed and (bool(params.get('service')) or 'PGSERVICE' in os.environ)
    if service:
        fixed = fixed and all(key in os.environ for key in ('PGSERVICEFILE', 'PGSYSCONFDIR'))
# 多端点的选择策略也影响实际接入的服务端，不能借用文件中的未知旧默认值。
if any(',' in (params.get(key) or os.environ.get(variable,'')).strip() for key,variable in keys.items()):
    fixed = fixed and all(params.get(key) or variable in os.environ for key,variable in (
        ('target_session_attrs','PGTARGETSESSIONATTRS'), ('load_balance_hosts','PGLOADBALANCEHOSTS')))
print(json.dumps(bool(fixed)))
