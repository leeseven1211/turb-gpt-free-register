"""CLI 批处理编排；保留历史入口的动态调用、准入与资源释放顺序。"""
from __future__ import annotations


class CliBatchRunner:
    def __init__(self, entrypoint):
        self.entrypoint = entrypoint

    def run_one_batch_item(self,
        index: int,
        total: int,
        batch_id: str | None = None,
        batch_workers: int = 1,
        email_source: str | None = None,
        acquisition_id_prefix: str | None = None,
        *,
        execution_context=None,
        registration_options: dict | None = None,
    ) -> dict:
        """领取任何代理和邮箱之前先取得本部署共享许可。"""
        from core.registration import admission, service

        try:
            snapshot = registration_options if registration_options is not None else service.registration_config_snapshot()
            service.require_registration_deployment(snapshot)
            driver = str(snapshot["registration_driver"])
            with admission.cli_execution(
                batch_id=batch_id or f"single:{self.entrypoint.time.time_ns()}", index=index + 1,
                batch_workers=batch_workers, driver=driver, context=execution_context,
            ):
                return self.entrypoint._run_one_batch_item(
                    index, total, batch_id, batch_workers, email_source, acquisition_id_prefix,
                    registration_options=snapshot,
                )
        except Exception as exc:
            if execution_context is not None and not execution_context.released:
                from core.operations.concurrency import release_execution

                release_execution(execution_context, reason="registration_admission_failed")
            self.entrypoint.logger.error("[批量] 第 %s 个注册准入失败：%s: %s", index + 1, type(exc).__name__, exc)
            return {"success": False, "error": str(exc),
                    "error_code": getattr(exc, "error_code", None) or getattr(exc, "code", None) or "registration_admission_failed"}


    def _run_one_batch_item(self,
        index: int,
        total: int,
        batch_id: str | None = None,
        batch_workers: int = 1,
        email_source: str | None = None,
        acquisition_id_prefix: str | None = None,
        *,
        registration_options: dict | None = None,
    ) -> dict:
        """执行批量注册中的一个任务，返回结构化结果。"""
        self.entrypoint.logger.info(f"[批量] 开始第 {index + 1}/{total} 个注册")
        proxy_lease = None
        proxy_fault = False
        from core.sms import provider as sms_provider

        if batch_id:
            sms_provider.set_sms_batch_context(batch_id)
        try:
            from core.registration.service import require_registration_deployment
            require_registration_deployment(registration_options)
            from core.proxy.provider import acquire_registration_proxy

            proxy_lease = acquire_registration_proxy(
                job_id=f"cli-{index + 1}",
                batch_id=batch_id if total > 1 else None,
                batch_size=total,
                batch_workers=batch_workers,
            )
            prefix = str(acquisition_id_prefix or f"cli:{batch_id or 'single'}").strip().rstrip(":")
            stable_acquisition_id = f"{prefix}:{index + 1}"
            email, name, birthday = self.entrypoint.prepare_registration_inputs(
                email_source=email_source,
                owner_kind="cli",
                owner_id=stable_acquisition_id,
                acquisition_id=stable_acquisition_id,
            )
            from core.registration.route_recovery import managed_registration_proxy
            with managed_registration_proxy(proxy_lease) as route_owner:
                try:
                    return self.entrypoint.run_registration(
                        email=email, name=name, birthday=birthday, proxy=proxy_lease.proxy_url,
                        email_source=email_source, registration_options=registration_options,
                    )
                finally:
                    proxy_lease = route_owner.lease
                    proxy_fault = route_owner.fault
        except Exception as exc:
            self.entrypoint.logger.error(f"[批量] 第 {index + 1} 个注册准备阶段失败: {type(exc).__name__}: {exc}")
            self.entrypoint.logger.debug("准备阶段错误详情:", exc_info=True)
            return {"success": False, "error": str(exc),
                    **({"error_code": exc.error_code} if getattr(exc, "error_code", None) else {}),
                    **({"request_unknown": True, "status": "request_unknown"} if getattr(exc, "request_unknown", False) else {})}
        finally:
            if proxy_lease is not None:
                from core.proxy.provider import release_proxy

                if proxy_fault:
                    release_proxy(proxy_lease, reason="transport_failure", fault=True)
                else:
                    release_proxy(proxy_lease, reason="cli_task_finished")
            if batch_id and total > 1:
                from core.proxy.provider import finalize_registration_proxy_batch

                finalize_registration_proxy_batch(batch_id)
            sms_provider.clear_sms_batch_context()


    def run_serial_batch(self,count: int, delay: float, continue_on_fail: bool,
                         email_source: str | None = None,
                         acquisition_id_prefix: str | None = None) -> list[dict]:
        """按原有串行方式执行批量注册。"""
        results = []
        batch_id = f"cli:{self.entrypoint.time.time_ns()}"
        from core.registration.service import registration_config_snapshot

        snapshot = registration_config_snapshot()
        try:
            for index in range(count):
                result = self.entrypoint.run_one_batch_item(
                    index, count, batch_id, 1, email_source, acquisition_id_prefix,
                    registration_options=snapshot,
                )
                results.append(result)
                if not self.entrypoint._is_success(result) and not continue_on_fail:
                    self.entrypoint.logger.error("[批量] 当前账号失败，已停止。需要继续跑可加 --continue-on-fail")
                    break

                if delay > 0 and index < count - 1:
                    self.entrypoint.logger.info(f"[批量] 等待 {delay} 秒后继续")
                    self.entrypoint.time.sleep(delay)
        finally:
            if count > 1:
                from core.proxy.provider import discard_registration_proxy_batch

                discard_registration_proxy_batch(batch_id)
        return results


    def run_parallel_batch(self,
        count: int,
        workers: int,
        delay: float,
        continue_on_fail: bool,
        email_source: str | None = None,
        acquisition_id_prefix: str | None = None,
    ) -> list[dict]:
        """使用线程池并发执行批量注册。"""
        self.entrypoint.logger.info(f"[批量] 启用多线程注册：目标 {count}，并发 {workers}")
        if delay > 0:
            self.entrypoint.logger.info(f"[批量] 并发模式下 --delay={delay} 表示提交任务之间的错峰间隔")

        results: list[dict] = []
        batch_id = f"cli:{self.entrypoint.time.time_ns()}"
        future_to_index = {}
        next_index = 0
        stop_submitting = False
        from core.operations import concurrency
        from core.registration import admission
        from core.registration.service import registration_config_snapshot, require_registration_deployment

        snapshot = registration_config_snapshot()
        require_registration_deployment(snapshot)

        def submit_next(executor: self.entrypoint.ThreadPoolExecutor) -> bool:
            nonlocal next_index
            if stop_submitting or next_index >= count:
                return False
            admitted = admission.try_admit_cli(
                batch_id=batch_id, index=next_index + 1, batch_workers=workers,
                driver=str(snapshot["registration_driver"]),
            )
            if admitted.context is None:
                if "concurrency_policy_migration_required" in admitted.blocked_by:
                    raise RuntimeError("concurrency_policy_migration_required：请先保存部署并发策略")
                return False
            try:
                future = executor.submit(
                    self.entrypoint.run_one_batch_item, next_index, count, batch_id, workers,
                    email_source, acquisition_id_prefix,
                    execution_context=admitted.context, registration_options=snapshot,
                )
            except Exception:
                concurrency.release_execution(admitted.context, reason="executor_submit_failed")
                self.entrypoint.logger.exception("[批量] executor_submit_failed：保留当前注册候选，下一轮继续")
                return False
            future_to_index[future] = next_index
            next_index += 1
            if delay > 0 and next_index < count:
                self.entrypoint.time.sleep(delay)
            return True

        try:
            with self.entrypoint.ThreadPoolExecutor(max_workers=workers, thread_name_prefix="reg-cli") as executor:
                while future_to_index or (not stop_submitting and next_index < count):
                    while len(future_to_index) < workers and submit_next(executor):
                        pass
                    if not future_to_index:
                        self.entrypoint.threading.Event().wait(0.25)
                        continue
                    done, _ = self.entrypoint.wait(future_to_index, timeout=0.25, return_when=self.entrypoint.FIRST_COMPLETED)
                    for future in done:
                        index = future_to_index.pop(future)
                        try:
                            result = future.result()
                        except Exception as exc:
                            self.entrypoint.logger.error(f"[批量] 第 {index + 1}/{count} 个注册线程异常: {type(exc).__name__}: {exc}")
                            self.entrypoint.logger.debug("线程错误详情:", exc_info=True)
                            result = {"success": False, "error": str(exc)}
                        results.append(result)

                        if not self.entrypoint._is_success(result) and not continue_on_fail:
                            stop_submitting = True
                            self.entrypoint.logger.error("[批量] 当前账号失败，已停止提交新任务。已开始的任务会继续跑完。")

        finally:
            if count > 1:
                from core.proxy.provider import discard_registration_proxy_batch

                discard_registration_proxy_batch(batch_id)

        return results
