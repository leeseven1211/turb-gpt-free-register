"""终态集合首写的独立游标回执，按实际命名参数观察ORM更新。"""
import json
import re
from tests.storage_support.offline_orm_statements import bind_cursor


class Cursor:
    def __init__(self):
        self.calls = []
        self.rowcount = 0
        bind_cursor(self)

    def execute(self, query, params=None):
        self.calls.append((query, params))
        if str(query).lstrip().startswith('UPDATE'):
            self.rowcount = len(self.diagnostic_updates())

    def diagnostic_updates(self):
        values = self.calls[-1][1]
        return next(json.loads(value) for value in values
                    if isinstance(value, str) and value.startswith('[{'))

    def fetchone(self):
        return None

    def fetchall(self):
        return [
            {'id': run_id, 'task_id': 4 + run_id, 'run_uuid': f'run-{run_id}', 'execution_id': f'owner-{run_id}',
             'task_type': 'registration_resume', 'attempt_id': 3, 'status': 'stopped', 'completed_at': None,
             'token': f'basis-{run_id}', 'error_code': 'user.interrupted', 'error_message': '原始停止文案',
             'summary': {}, 'progress_stage': 'email'}
            for run_id in self.calls[-1][1][0]
        ]


def diagnostic_update_rows(call):
    return next(json.loads(value) for value in call[1]
                if isinstance(value, str) and value.startswith('[{'))


def guards_first_diagnostic(call):
    text = str(call[0]).replace('"', '').lower()
    where = text.index('where')
    match = re.search(r'diagnostic_revision\s*=\s*%s', text[where:])
    if match is None or 'diagnostic is null' not in text[where:]:
        return False
    index = text[:where + match.start()].count('%s')
    return call[1][index] == 0
