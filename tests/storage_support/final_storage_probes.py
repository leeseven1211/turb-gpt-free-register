"""固定离线仓储探针；私有入口和合成连接不离开测试数据层。"""
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.operations import concurrency
from core.storage.operations import bulk_work, submission
from core.storage.operations import permits
from core.storage.registration import standalone


def cli_recovery_facts(*, replaces_owner=False):
    cursor = Mock()
    run = {'id': 2, 'execution_id': 'old', 'data': {'execution_key': 'synthetic-key'}}
    current = SimpleNamespace(execution_key='synthetic-key', execution_id='new') if replaces_owner else None
    with patch.object(standalone.orm, 'rows', return_value=[run]) as read, \
            patch.object(concurrency, 'current_execution', return_value=current), \
            patch.object(concurrency, 'has_active_execution', side_effect=AssertionError('裸连接不得进入业务层')), \
            patch.object(permits, 'active_execution_keys', return_value={'synthetic-key'}) as keys, \
            patch.object(standalone, '_local_pid_exited') as probe, \
            patch.object(standalone.orm, 'change') as change:
        standalone._recover_exited_cli_run(cursor, {'id': 1})
    return {
        'permit_reads': keys.call_count,
        'original_connection': keys.call_args == ((), {'conn': cursor.connection}) if keys.called else False,
        'locked': read.call_args.kwargs['lock'],
        'pid_probes': probe.call_count,
        'changes': change.call_count,
    }


class SubmissionProbe:
    """只提供固定受理动作与连接身份比较，不向普通用例返回连接。"""
    def __init__(self):
        self.__connection = Mock()
        self.__work = None

    @property
    def existing_work(self):
        if self.__work is None:
            self.__work = submission.SubmissionWork(self.__connection)
        return self.__work

    def submit(self, entry):
        if entry == 'bulk':
            return bulk_work.MutationSubmission(self.__connection).submit_operation(task_type='synthetic')
        value = self.existing_work if entry == 'existing' else self.__connection
        return submission.submit_operation(conn=value, task_type='synthetic')

    def active_read_used_original_connection(self, active):
        return active.call_args == ((1, 'synthetic'), {'conn': self.__connection})

    def invalidate_existing(self):
        self.existing_work._invalidate()
