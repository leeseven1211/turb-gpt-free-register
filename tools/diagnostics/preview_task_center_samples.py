"""任务中心预览的失败和等待子任务合成场景。"""
from __future__ import annotations

from datetime import timedelta


def create_structured_sample(now, child_targets):
    """使用本次预览的参考时间与子任务，构造结构化进度数据。"""
    def sample_time(seconds):
        return (now - timedelta(seconds=120 - seconds)).isoformat()

    def sample_execution(*, kind="stage", dependency="unknown", condition=None, waits_for=None,
                         parallel=None, retry=None):
        return {"kind": kind, "condition": condition, "dependency_state": dependency,
                "waits_for": waits_for or [], "parallel_group": parallel,
                "retry": retry or {"state": "unknown", "attempt_count": None, "event_ids": []}, "source": "event"}

    def sample_phase(name, title, state, order, seconds, *, dependencies=(), stages=None, execution=None, attempts=None):
        observed = order is not None
        return {"id": name, "label": title, "state": state, "display_status": state, "observed_order": order,
                "raw_stages": stages or [name], "depends_on": list(dependencies), "children": [],
                "started_at": sample_time(seconds) if observed else None,
                "completed_at": sample_time(seconds + 2) if observed and state in {"success", "failed"} else None,
                "duration_ms": 2000 if observed and state in {"success", "failed"} else None,
                "attempts": attempts or [], "execution": execution or sample_execution()}

    def sample_event(run_id, number, stage, state, message, seconds, **fields):
        return {"id": number, "event_id": f"preview-{run_id}-{number}", "created_at": sample_time(seconds),
                "level": "ERROR" if state == "failed" else "INFO", "stage": stage,
                "message": message, "detail": {"sample": True, "step_state": state, **fields}}

    def structured_sample(task, run):
        if run["run_no"] != 2 or (task["id"], run["status"]) not in {(121, "failed"), (122, "waiting")}:
            return None
        run_id = run["id"]
        if task["id"] == 121:
            events = [sample_event(run_id, 516, "preflight", "success", "配置预检完成（合成场景）", 0),
                      sample_event(run_id, 517, "network", "success", "网络连接已建立（合成场景）", 4),
                      sample_event(run_id, 518, "email_otp", "running", "开始等待邮箱验证码（合成场景）", 8),
                      sample_event(run_id, 519, "email_otp", "failed", run["error_message"], 70),
                      sample_event(run_id, 520, "result", "failed", "登录阶段失败，未进入 AT 刷新（合成场景）", 72)]
            steps = [sample_phase("preflight", "配置预检", "success", 1, 0),
                     sample_phase("network", "分配网络", "success", 2, 4, dependencies=["preflight"],
                                  execution=sample_execution(dependency="satisfied")),
                     sample_phase("authenticate", "登录验证", "failed", 3, 8, dependencies=["network"], stages=["email_otp"],
                                  execution=sample_execution(dependency="satisfied")),
                     sample_phase("result", "结果收口", "failed", 4, 72, dependencies=["authenticate"],
                                  execution=sample_execution(kind="result", dependency="blocked")),
                     sample_phase("refresh_token", "刷新 AT", "pending", None, 0, dependencies=["authenticate"],
                                  execution=sample_execution(dependency="blocked"))]
            steps[2].update(completed_at=sample_time(70), duration_ms=62000)
            failure = {"step_id": "authenticate", "stage": "email_otp", "label": "登录验证", "event_id": events[3]["event_id"],
                       "message": run["error_message"], "error_info": run["error_info"], "evidence": {"source": "preview_event"}}
            current, children = None, []
        else:
            events = [sample_event(run_id, 1, "preflight", "success", "补全计划已读取（合成场景）", 0),
                      sample_event(run_id, 2, "network", "running", "开始第 1 次连接（合成场景）", 4, attempt=1),
                      sample_event(run_id, 3, "network", "failed", "第 1 次连接超时（合成场景）", 7, attempt=1),
                      sample_event(run_id, 4, "network", "running", "开始第 2 次连接（合成场景）", 9, attempt=2),
                      sample_event(run_id, 5, "network", "success", "第 2 次连接成功（合成场景）", 11, attempt=2),
                      sample_event(run_id, 6, "refresh_dispatch", "running", "等待 AT 刷新子任务 #117（合成场景）", 14, parallel_group="preview-completion-branches", child_task_id=117, child_run_id=1172),
                      sample_event(run_id, 7, "codex_dispatch", "success", "Codex 子任务 #114 已完成（合成场景）", 14, parallel_group="preview-completion-branches", child_task_id=114, child_run_id=1142)]
            retry = {"state": "recovered", "attempt_count": 2, "event_ids": [event["event_id"] for event in events[1:5]]}
            steps = [sample_phase("preflight", "配置预检", "success", 1, 0),
                     sample_phase("network", "分配网络", "success", 2, 4, dependencies=["preflight"],
                                  execution=sample_execution(dependency="satisfied", retry=retry)),
                     sample_phase("refresh_dispatch", "AT 刷新子任务", "running", 3, 14, dependencies=["network"],
                                  execution=sample_execution(kind="child_task", dependency="waiting", waits_for=[child_targets[0]], parallel="preview-completion-branches")),
                     sample_phase("codex_dispatch", "Codex 子任务", "success", 4, 14, dependencies=["network"],
                                  execution=sample_execution(kind="child_task", dependency="satisfied", waits_for=[child_targets[1]], parallel="preview-completion-branches")),
                     sample_phase("account_setup_dispatch", "配置密码与 2FA", "skipped", None, 0, dependencies=["preflight"],
                                  execution=sample_execution(kind="conditional", dependency="satisfied",
                                      condition={"label": "补全计划包含密码或 2FA 配置", "state": "not_met", "evidence": "planned_steps"})),
                     sample_phase("result", "结果收口", "pending", None, 0, dependencies=["refresh_dispatch", "codex_dispatch"],
                                  execution=sample_execution(kind="result", dependency="waiting", waits_for=child_targets))]
            steps[1].update(completed_at=sample_time(11), duration_ms=7000)
            failure, current, children = None, {"step_id": "refresh_dispatch", "label": "等待 AT 刷新子任务"}, child_targets
        for step in steps:
            step["attempts"] = [{"event_id": event["event_id"], "state": event["detail"]["step_state"],
                                  "created_at": event["created_at"], "message": event["message"], "raw_stage": event["stage"],
                                  "evidence": "explicit", **event["detail"]}
                                 for event in events if event["stage"] in step["raw_stages"]]
        return {"progress": {"task_id": task["id"], "run_id": run_id, "source": "runtime", "revision": f"preview-structured-{run_id}",
                             "main_steps": steps, "current": current, "failure": failure,
                             "outcome": {"status": run["status"], "child_tasks": children},
                             "structure": {"version": 1, "order_basis": "observed_events", "parallelism": "explicit" if children else "unknown",
                                           "note": "内存合成证据：仅明确标注的组表示并行；排列顺序不代表严格执行顺序。"}}, "events": events}

    return structured_sample
