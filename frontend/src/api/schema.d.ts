// 由 contracts/task-center.openapi.json 生成，请运行 npm run generate:api。
export interface paths {
    "/api/operations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** 分页查询任务；默认返回筛选计数与最近批次 */
        get: operations["listOperations"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/{task_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** 查询任务及运行历史 */
        get: operations["getOperation"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/{task_id}/runs/{run_id}/progress": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** 查询选定运行的完整进度 */
        get: operations["getOperationProgress"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/{task_id}/runs/{run_id}/events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * 分页读取运行事件
         * @description 沿用既有行为：任务不存在返回 404；Run 不属于任务或不存在时返回空页，不暴露其他任务的事件。
         */
        get: operations["getOperationEvents"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/{task_id}/runs/{run_id}/logs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** 分页读取本次运行日志，支持全文和阶段搜索 */
        get: operations["getOperationLogs"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/{task_id}/retry": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** 重跑任务，复用现有动作边界 */
        post: operations["retryOperation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/{task_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** 取消任务，复用现有动作边界 */
        post: operations["cancelOperation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/{task_id}/terminate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** 终止任务，复用现有动作边界 */
        post: operations["terminateOperation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/{task_id}/delete": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** 隐藏任务，复用现有动作边界 */
        post: operations["deleteOperation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/bulk": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * 批量执行现有任务操作
         * @description 按任务 ID 返回受理和跳过结果。批量托管任务重跑按原批次创建一个目标集合轮次。terminate 返回持久命令，执行结果通过批量命令回执接口分页查询。 Team retry 请求必须提供 16–128 字符幂等键；同键绑定动作和完整固定任务集合，先重放完成回执，处理中可使用原键恢复未完成项目。
         */
        post: operations["bulkOperations"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/diagnostics/preview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** 只读预览诊断规范化清单 */
        post: operations["previewDiagnostics"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/diagnostics/undo-preview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** 只读预览诊断修订撤销清单 */
        post: operations["previewDiagnosticUndo"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/diagnostics/apply": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** 将诊断清单提交给现有批量命令 */
        post: operations["applyDiagnosticManifest"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/diagnostics/manifests/{manifest_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** 读取诊断清单及原批量命令进度 */
        get: operations["getDiagnosticManifest"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/{task_id}/runs/{run_id}/diagnostic-items": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * 分页读取固定历史 Run 的逐项结果
         * @description 只读取指定 Task/Run 保存的逐项结果，每页最多100项；不加载进度事件、其他Run或子Task的新Run。公开ID为十进制字符串。
         */
        get: operations["listDiagnosticItems"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/operations/{task_id}/runs/{run_id}/logs/download": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** 流式下载本次运行已保存的完整日志 */
        get: operations["downloadOperationLogs"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        ErrorInfo: {
            code?: string | null;
            display_code?: string | null;
            summary?: string | null;
            cause_code?: string | null;
            cause_display_code?: string | null;
            cause_summary?: string | null;
            category?: string | null;
            stage?: string | null;
            detail?: string | null;
            suggestion?: string | null;
        } & {
            [key: string]: unknown;
        };
        NextAction: {
            action: string;
            label?: string;
            source_job_id?: number | null;
            enabled?: boolean;
            reason?: string | null;
        } & {
            [key: string]: unknown;
        };
        AdmissionReason: {
            code?: string;
            message?: string | null;
            label?: string | null;
            limit?: number | null;
            used?: number | null;
        } & {
            [key: string]: unknown;
        };
        DebugArtifacts: {
            available?: boolean;
            page_state_available?: boolean;
            screenshot_available?: boolean;
            har_url?: string;
            page_state_url?: string;
            screenshot_url?: string;
        } & {
            [key: string]: unknown;
        };
        OperationRun: {
            source_system?: string | null;
            source_id?: string | null;
            status?: string | null;
            internal_status?: string | null;
            error_message?: string | null;
            error_code?: string | null;
            error_category?: string | null;
            failure_stage?: string | null;
            failure_stage_label?: string | null;
            created_at?: string | null;
            updated_at?: string | null;
            started_at?: string | null;
            completed_at?: string | null;
            current_stage?: string | null;
            progress_stage?: string | null;
            admission_wait_reason?: string | null;
            id: number;
            result_summary?: {
                [key: string]: unknown;
            } | null;
            data?: {
                [key: string]: unknown;
            } | null;
            error_info?: components["schemas"]["ErrorInfo"] | null;
            duration_ms?: number | null;
            admission_wait_reasons?: components["schemas"]["AdmissionReason"][];
            task_id?: number;
            run_uuid?: string;
            run_no?: number;
            trigger?: string | null;
            config_snapshot?: {
                [key: string]: unknown;
            };
            debug_artifacts?: components["schemas"]["DebugArtifacts"];
            execution_id?: string | null;
            log_file?: string | null;
            bulk_context?: {
                [key: string]: unknown;
            };
            debug_pause?: {
                [key: string]: unknown;
            } | null;
            diagnostic?: components["schemas"]["TaskDiagnostic"] | null;
            diagnostic_revision?: number;
            /** @enum {string} */
            diagnostic_state?: "ready" | "legacy" | "stale";
            /**
             * @description Team 选中运行的实际等待原因，仅 queued/waiting 时提供。waiting_summary 表示固定子运行已结束，等待主任务处理结果。
             * @enum {string|null}
             */
            waiting_reason?: "waiting_child" | "waiting_summary" | "waiting_account" | "waiting_sync" | "waiting_capacity" | "waiting_remote" | "runtime_execution_paused" | "execution_scope_entry_failed" | null;
        } & {
            [key: string]: unknown;
        };
        OperationEvent: {
            id: number;
            task_id?: number;
            run_id?: number | null;
            run_no?: number | null;
            event_uuid?: string | null;
            event_type?: string;
            level?: string;
            stage?: string | null;
            main_step_id?: string | null;
            step_id?: string | null;
            stage_label?: string | null;
            message?: string | null;
            created_at?: string | null;
            detail?: {
                [key: string]: unknown;
            };
            fields?: {
                [key: string]: unknown;
            };
            source_system?: string | null;
        } & {
            [key: string]: unknown;
        };
        OperationLog: {
            ts?: string | null;
            task_id?: number | null;
            run_id?: number | null;
            event_id?: number | string | null;
            event_uuid?: string | null;
            event_type?: string | null;
            level?: string | null;
            stage?: string | null;
            stage_label?: string | null;
            main_step_id?: string | null;
            message?: string | null;
            fields?: {
                [key: string]: unknown;
            };
            capture_id?: string;
            part?: number;
            parts?: number;
            truncations?: {
                [key: string]: unknown;
            }[];
            /** @description 长日志前段的脱敏尾部，用于跨段关键词检索 */
            capture_previous_tail?: string;
        } & {
            [key: string]: unknown;
        };
        OperationTask: {
            source_system?: string | null;
            source_id?: string | null;
            status?: string | null;
            internal_status?: string | null;
            error_message?: string | null;
            error_code?: string | null;
            error_category?: string | null;
            failure_stage?: string | null;
            failure_stage_label?: string | null;
            created_at?: string | null;
            updated_at?: string | null;
            started_at?: string | null;
            completed_at?: string | null;
            current_stage?: string | null;
            progress_stage?: string | null;
            admission_wait_reason?: string | null;
            id: number;
            result_summary?: {
                [key: string]: unknown;
            } | null;
            data?: {
                [key: string]: unknown;
            } | null;
            error_info?: components["schemas"]["ErrorInfo"] | null;
            duration_ms?: number | null;
            admission_wait_reasons?: components["schemas"]["AdmissionReason"][];
            task_uuid?: string;
            task_type: string;
            target_type?: string | null;
            target_id?: number | null;
            email?: string | null;
            account_id?: number | null;
            target_status?: string | null;
            internal_target_status?: string | null;
            batch_id?: number | null;
            batch_uuid?: string | null;
            batch_title?: string | null;
            batch_type?: string | null;
            parent_task_id?: number | null;
            attempt_id?: number | null;
            retryable?: boolean;
            retry_reason?: string | null;
            next_actions?: components["schemas"]["NextAction"][];
            current_run_id?: number | null;
            last_run_id?: number | null;
            last_run_no?: number | null;
            run_count?: number;
            runs?: components["schemas"]["OperationRun"][];
            events?: components["schemas"]["OperationEvent"][];
            resources?: {
                [key: string]: unknown;
            }[];
            attempt?: {
                [key: string]: unknown;
            } | null;
            parent?: components["schemas"]["OperationTask"] | null;
            flow?: {
                [key: string]: unknown;
            }[];
            bulk_context?: {
                [key: string]: unknown;
            };
            latest_legacy_job_id?: number | null;
            debug_pause?: {
                [key: string]: unknown;
            } | null;
            email_snapshot?: string | null;
            trigger?: string | null;
            current_stage_label?: string | null;
            bulk_batch_id?: string | null;
            bulk_round_id?: string | null;
            /** @description 仅 Team 任务返回；精确本地 Team ID 十进制字符串 */
            team_id?: string;
            diagnostic?: components["schemas"]["TaskDiagnostic"] | null;
            diagnostic_revision?: number;
            /** @enum {string} */
            diagnostic_state?: "ready" | "legacy" | "stale";
            /**
             * @description Team 选中运行的实际等待原因，仅 queued/waiting 时提供。waiting_summary 表示固定子运行已结束，等待主任务处理结果。
             * @enum {string|null}
             */
            waiting_reason?: "waiting_child" | "waiting_summary" | "waiting_account" | "waiting_sync" | "waiting_capacity" | "waiting_remote" | "runtime_execution_paused" | "execution_scope_entry_failed" | null;
        } & {
            [key: string]: unknown;
        };
        FacetOption: {
            value: string;
            count: number;
            label?: string;
        } & {
            [key: string]: unknown;
        };
        OperationBatch: {
            id: number;
            batch_uuid?: string;
            title?: string | null;
            batch_type?: string | null;
            status?: string | null;
            created_at?: string | null;
        } & {
            [key: string]: unknown;
        };
        OperationList: {
            ok: boolean;
            items: components["schemas"]["OperationTask"][];
            total: number;
            page: number;
            page_size: number;
            revision: string;
            facets?: {
                [key: string]: components["schemas"]["FacetOption"][];
            };
            batches?: components["schemas"]["OperationBatch"][];
        } & {
            [key: string]: unknown;
        };
        OperationDetail: {
            ok: boolean;
            task: components["schemas"]["OperationTask"];
        } & {
            [key: string]: unknown;
        };
        ProgressStep: {
            id: string;
            step_id?: string;
            label: string;
            name?: string;
            state: string;
            display_status?: string;
            status?: string;
            reason?: string | null;
            message?: string | null;
            started_at?: string | null;
            completed_at?: string | null;
            duration_ms?: number | null;
            /** @description 本 Run/所选线路内按已记录开始时间与首条阶段证据得到的观察排序，不能据此推断严格先后或并行。 */
            observed_order?: number | null;
            raw_stages?: string[];
            attempts?: {
                [key: string]: unknown;
            }[];
            children?: components["schemas"]["ProgressStep"][];
            evidence?: string | {
                [key: string]: unknown;
            } | null;
            group?: string;
            depends_on?: string[];
            execution?: components["schemas"]["ProgressExecution"];
            step_instances?: {
                [key: string]: unknown;
            }[];
            /**
             * @description 过程记录完整性，独立于业务完成状态
             * @enum {string}
             */
            record_status?: "complete" | "gaps" | "unknown";
            record_gaps?: {
                step_id: string;
                reason: string;
            }[];
        } & {
            [key: string]: unknown;
        };
        ProgressFailure: {
            step_id?: string | null;
            label?: string | null;
            stage?: string | null;
            message?: string | null;
            event_id?: number | string | null;
            error_info?: components["schemas"]["ErrorInfo"] | null;
            inferred?: boolean;
            reconcile_required?: boolean;
            country_failures?: {
                [key: string]: unknown;
            }[];
            evidence?: string | {
                [key: string]: unknown;
            } | null;
            reason_code?: string | null;
        } & {
            [key: string]: unknown;
        };
        ProgressOutcome: {
            status?: string;
            internal_status?: string;
            message?: string | null;
            label?: string | null;
            child_tasks?: ({
                /** @description 缺失的子任务引用保留为空，页面展示记录不可用，不能改指其他任务。 */
                task_id: number | string | null;
                run_id?: number | string | null;
                task_type?: string | null;
                status?: string | null;
                error_message?: string | null;
                /** @description 所选父 Run 关联的子 Run 是否仍可读取；不可用记录只展示引用，不跳转到其他 Run。 */
                available?: boolean;
                current_stage?: string | null;
                current_stage_label?: string | null;
                duration_ms?: number | null;
                started_at?: string | null;
                completed_at?: string | null;
                error_info?: components["schemas"]["ErrorInfo"] | null;
            } & {
                [key: string]: unknown;
            })[];
        } & {
            [key: string]: unknown;
        };
        OperationProgress: {
            task_id: number;
            run_id: number;
            revision: string;
            flow_version?: number;
            source?: string;
            main_steps: components["schemas"]["ProgressStep"][];
            current?: {
                [key: string]: unknown;
            } | null;
            outcome: components["schemas"]["ProgressOutcome"];
            failure?: components["schemas"]["ProgressFailure"] | null;
            history_unknown?: {
                [key: string]: unknown;
            }[];
            route_attempts?: {
                [key: string]: unknown;
            }[];
            structure?: components["schemas"]["ProgressStructure"];
            diagnostic?: components["schemas"]["TaskDiagnostic"] | null;
            diagnostic_revision?: number;
            /** @enum {string} */
            diagnostic_state?: "ready" | "legacy" | "stale";
        } & {
            [key: string]: unknown;
        };
        ProgressResponse: {
            ok: boolean;
            progress: components["schemas"]["OperationProgress"];
        } & {
            [key: string]: unknown;
        };
        EventsResponse: {
            ok: boolean;
            items: components["schemas"]["OperationEvent"][];
            next_after_id: number;
            has_more: boolean;
        } & {
            [key: string]: unknown;
        };
        LogsResponse: {
            ok: boolean;
            items: components["schemas"]["OperationLog"][];
            next_cursor: number;
            has_more: boolean;
            available: boolean;
            size?: number;
            run_terminal: boolean;
            start_cursor?: number;
            end_cursor?: number;
            has_before?: boolean;
            has_after?: boolean;
            unavailable_reason?: string | null;
            /** @enum {string} */
            search_scope?: "full_run" | "byte_window";
        } & {
            [key: string]: unknown;
        };
        ApiError: {
            /** @constant */
            ok: false;
            error: string;
            error_code?: string;
        } & {
            [key: string]: unknown;
        };
        ActionResult: {
            task_id: number;
            run_id?: number | null;
            state?: string | null;
            status?: string | null;
            message?: string | null;
            error?: string | null;
            error_code?: string | null;
            result?: {
                [key: string]: unknown;
            };
        } & {
            [key: string]: unknown;
        };
        BulkTerminationSubmission: {
            ok: boolean;
            accepted: boolean;
            command_id: string;
            task_id: string;
            run_id: string;
            /** @enum {string} */
            operation: "operation_terminate";
            status?: string;
            reused: boolean;
        };
        BulkActionResponse: {
            ok: boolean;
            /** @enum {string} */
            action: "retry" | "cancel" | "terminate" | "delete";
            accepted: components["schemas"]["ActionResult"][];
            accepted_count: number;
            skipped: components["schemas"]["ActionResult"][];
            skipped_count: number;
            deleted?: number[];
            deleted_count?: number;
        };
        ActionResponse: {
            ok?: boolean;
            accepted?: boolean | components["schemas"]["ActionResult"][];
            accepted_count?: number;
            skipped?: components["schemas"]["ActionResult"][];
            skipped_count?: number;
            deleted?: boolean | number[];
            deleted_count?: number;
            task_id?: number;
            run_id?: number;
            action?: string;
            state?: string | null;
            message?: string | null;
            error?: string | null;
            error_code?: string | null;
            busy?: boolean;
            reused?: boolean;
            status?: string | null;
        } & {
            [key: string]: unknown;
        };
        ProgressCondition: {
            label: string;
            /** @enum {string} */
            state: "met" | "not_met" | "unknown";
            evidence: string;
        } & {
            [key: string]: unknown;
        };
        ProgressWaitTarget: {
            task_id?: number | string | null;
            run_id?: number | string | null;
            task_type?: string | null;
            status?: string | null;
            evidence: string;
        } & {
            [key: string]: unknown;
        };
        ProgressRetry: {
            /** @enum {string} */
            state: "observed" | "recovered" | "unknown";
            attempt_count: number | null;
            event_ids: string[];
        } & {
            [key: string]: unknown;
        };
        /** @description 只读展示语义。runtime_contract 仅表示已有展示定义，不代表实际执行证据；依赖、条件、子任务等待和重试分别表达。 */
        ProgressExecution: {
            /** @enum {string} */
            kind: "stage" | "conditional" | "child_task" | "result" | "unknown";
            condition: components["schemas"]["ProgressCondition"] | null;
            /** @enum {string} */
            dependency_state: "waiting" | "blocked" | "satisfied" | "unknown";
            waits_for: components["schemas"]["ProgressWaitTarget"][];
            parallel_group: string | null;
            retry: components["schemas"]["ProgressRetry"];
            /** @enum {string} */
            source: "runtime_contract" | "event" | "unknown";
        } & {
            [key: string]: unknown;
        };
        /** @description 观察顺序不是严格执行顺序；未提供明确并行组时不得从排列或时间重叠推断并行。 */
        ProgressStructure: {
            version: number;
            /** @enum {string} */
            order_basis: "observed_events";
            /** @enum {string} */
            parallelism: "explicit" | "unknown";
            note: string;
        } & {
            [key: string]: unknown;
        };
        DiagnosticScope: {
            task_type: string;
            task_id: string | null;
            run_id: string | null;
            run_uuid: string | null;
            execution_id: string | null;
            attempt_id: string | null;
        };
        DiagnosticBasis: {
            source_token: string | null;
            terminal_status: string | null;
            execution_id: string | null;
            completed_at: string | null;
            evidence_tokens: string[];
        };
        DiagnosticEvidenceRef: {
            event_id?: string | null;
            event_uuid?: string | null;
            task_id?: string | null;
            run_id?: string | null;
            run_uuid?: string | null;
            execution_id?: string | null;
            attempt_id?: string | null;
            request_id?: string | null;
            summary?: string;
            /** @enum {string} */
            kind: "event" | "run_result" | "request";
        };
        DiagnosticLocation: {
            step_id: string | null;
            stage: string | null;
            operation: string | null;
            request_id: string | null;
            route_attempt_no: number | null;
            evidence_ref: components["schemas"]["DiagnosticEvidenceRef"] | null;
        };
        DiagnosticEvidence: {
            exception_type?: string;
            http_status?: number;
            upstream_code?: string;
            transport_kind?: string;
            country?: string;
            source: string;
            refs: components["schemas"]["DiagnosticEvidenceRef"][];
        };
        DiagnosticIssue: {
            /** @enum {string} */
            kind: "error" | "blocked" | "control" | "diagnostic_gap";
            /** @enum {string} */
            category: "configuration" | "resource" | "transport" | "authentication" | "account_state" | "remote_service" | "workflow" | "local_runtime" | "diagnostics" | "control";
            reason_code: string;
            /** @enum {string} */
            resolution: "identified" | "coarse" | "missing" | "conflict";
            component: string;
            location: components["schemas"]["DiagnosticLocation"] | null;
            evidence: components["schemas"]["DiagnosticEvidence"];
        };
        DiagnosticActionFact: {
            operation: string;
            request_id: string | null;
            /** @enum {string} */
            submission: "not_submitted" | "submitted" | "unobserved";
            /** @enum {string} */
            response: "received" | "not_received" | "unobserved" | "not_applicable";
            /** @enum {string} */
            business_result: "confirmed_success" | "confirmed_failure" | "unconfirmed" | "not_applicable";
            /** @enum {string} */
            local_result: "saved" | "save_failed" | "not_attempted" | "unobserved" | "not_applicable";
            evidence_ref: components["schemas"]["DiagnosticEvidenceRef"] | null;
        };
        DiagnosticCauseRef: {
            /** @enum {string} */
            relation: "historical" | "child" | "recovered" | "cleanup";
            task_id: string | null;
            run_id: string | null;
            execution_id: string | null;
            reason_code: string;
            /** @enum {string} */
            resolution: "identified" | "coarse" | "missing" | "conflict";
            evidence_ref: components["schemas"]["DiagnosticEvidenceRef"] | null;
            diagnostic_revision?: number;
        };
        DiagnosticAggregateCounts: {
            total?: number;
            succeeded?: number;
            failed?: number;
            blocked?: number;
            skipped?: number;
            cancelled?: number;
            pending?: number;
            unconfirmed?: number;
            partial?: number;
        };
        DiagnosticReasonGroup: {
            reason_code: string;
            count: number;
            samples: components["schemas"]["DiagnosticEvidenceRef"][];
        };
        DiagnosticAggregate: {
            observed_outcome?: string | null;
            counts?: components["schemas"]["DiagnosticAggregateCounts"] | null;
            reason_groups: components["schemas"]["DiagnosticReasonGroup"][];
            detail_ref?: components["schemas"]["DiagnosticDetailRef"] | components["schemas"]["DiagnosticEvidenceRef"] | null;
            omitted_group_count?: number;
            omitted_failed_count?: number;
        };
        TaskDiagnostic: {
            /** @enum {integer} */
            schema_version: 1;
            /** @enum {integer} */
            catalog_version: 1;
            /** @enum {string} */
            origin: "structured" | "legacy_adapter" | "correction";
            scope: components["schemas"]["DiagnosticScope"];
            basis: components["schemas"]["DiagnosticBasis"];
            primary: components["schemas"]["DiagnosticIssue"] | null;
            last_success: components["schemas"]["DiagnosticLocation"] | null;
            last_observed_stage: string | null;
            actions: components["schemas"]["DiagnosticActionFact"][];
            related_causes: components["schemas"]["DiagnosticCauseRef"][];
            issues: components["schemas"]["DiagnosticIssue"][];
            aggregate: components["schemas"]["DiagnosticAggregate"] | null;
        };
        DiagnosticDetailRef: {
            /** @constant */
            kind: "task_results";
            task_id: string;
            run_id: string;
        } | {
            /** @constant */
            kind: "bulk_items";
            task_id: string;
            run_id: string;
            command_id: string;
        } | {
            /** @constant */
            kind: "child_runs";
            task_id: string;
            run_id: string;
        } | {
            /** @constant */
            kind: "child_runs";
            task_id: string;
            run_id: string;
            team_id: string;
            join_request_id: string;
        };
        /** @description 服务端只读预览清单；执行时逐项核对身份、来源、证据和修订，不能绕过 CAS。 */
        DiagnosticManifest: {
            [key: string]: unknown;
        };
        DiagnosticItemPage: {
            ok?: boolean;
            items: {
                [key: string]: unknown;
            }[];
            total: number;
            offset: number;
            next_offset: number | null;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    listOperations: {
        parameters: {
            query?: {
                /** @description 页码，从 1 开始 */
                page?: number;
                /** @description 每页数量 */
                page_size?: number;
                /** @description 任务类型，可用逗号组合 */
                type?: string;
                /** @description 公开执行状态，仅支持单个状态值，不支持逗号组合 */
                status?: string;
                /** @description 任务来源 */
                source?: string;
                /** @description 全文搜索 */
                q?: string;
                /** @description 任务编号筛选 */
                task_id?: string;
                /** @description 目标邮箱或标识 */
                target?: string;
                /** @description 公开目标状态 */
                target_status?: string;
                /** @description 批次标题或标识 */
                batch?: string;
                /** @description 运行次数，可用 4+ */
                run_count?: string;
                /** @description 执行阶段 */
                stage?: string;
                /** @description 创建日期起点 */
                created_from?: string;
                /** @description 创建日期终点 */
                created_to?: string;
                /** @description 结果文本 */
                result?: string;
                /** @description 指定批次 ID */
                batch_id?: number;
                /** @description 精确本地 Team ID，与其他条件按 AND 组合；列表、总数和 facets 使用相同关联范围 */
                team_id?: string;
                /** @description 0/false/no 表示省略筛选计数；轮询使用 0 */
                include_facets?: string;
                /** @description 0/false/no 表示省略最近批次；轮询使用 0 */
                include_batches?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OperationList"];
                };
            };
            /** @description 任务或执行实例不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description team_id 不是单个 64 位正整数十进制 ID */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
        };
    };
    getOperation: {
        parameters: {
            query?: {
                /** @description 0/false/no/off 省略全历史事件；新前端显式传 0 */
                include_events?: string;
            };
            header?: never;
            path: {
                /** @description 任务 ID */
                task_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OperationDetail"];
                };
            };
            /** @description 任务或执行实例不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
        };
    };
    getOperationProgress: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                /** @description 任务 ID */
                task_id: number;
                /** @description 执行实例 ID */
                run_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ProgressResponse"];
                };
            };
            /** @description 任务或执行实例不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
        };
    };
    getOperationEvents: {
        parameters: {
            query?: {
                /** @description 省略读取最新一页；0 从头读取；其余值读取更大的事件 ID */
                after_id?: number;
                /** @description 单页上限 */
                limit?: number;
            };
            header?: never;
            path: {
                /** @description 任务 ID */
                task_id: number;
                /** @description 执行实例 ID */
                run_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventsResponse"];
                };
            };
            /** @description 任务或执行实例不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
        };
    };
    getOperationLogs: {
        parameters: {
            query?: {
                /** @description 日志字节游标；省略读尾部，0 从头读取 */
                cursor?: number;
                /** @description 单页行数上限 */
                limit?: number;
                /** @description 向前读取此字节之前的完整记录，与 cursor 互斥 */
                before?: number;
                /** @description 业务步骤 ID 或原始阶段 */
                stage?: string;
                /** @description 对本 Run 已保存全文进行普通文本搜索 */
                q?: string;
            };
            header?: never;
            path: {
                /** @description 任务 ID */
                task_id: number;
                /** @description 执行实例 ID */
                run_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LogsResponse"];
                };
            };
            /** @description 任务或执行实例不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
        };
    };
    retryOperation: {
        parameters: {
            query?: never;
            header?: {
                /** @description 支持幂等的原生 handler 接收该键；Team 必填，16–128 字符，与请求体 idempotency_key 同时提供时必须一致 */
                "Idempotency-Key"?: string;
            };
            path: {
                /** @description 任务 ID */
                task_id: number;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": {
                    /** @enum {string} */
                    driver?: "roxy" | "protocol";
                    /** @description Team 重跑的请求幂等键，也可通过 Idempotency-Key 提供 */
                    idempotency_key?: string;
                } & {
                    [key: string]: unknown;
                };
            };
        };
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ActionResponse"];
                };
            };
            /** @description 已受理 */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ActionResponse"];
                };
            };
            /** @description 参数无效 */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 任务或执行实例不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 当前任务状态不支持操作 */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 请求幂等键不符合要求或头体不一致 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 执行入口暂不可用 */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
        };
    };
    cancelOperation: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                /** @description 任务 ID */
                task_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ActionResponse"];
                };
            };
            /** @description 已受理 */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ActionResponse"];
                };
            };
            /** @description 参数无效 */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 任务或执行实例不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 当前任务状态不支持操作 */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 执行入口暂不可用 */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
        };
    };
    terminateOperation: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                /** @description 任务 ID */
                task_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ActionResponse"];
                };
            };
            /** @description 已受理 */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ActionResponse"];
                };
            };
            /** @description 参数无效 */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 任务或执行实例不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 当前任务状态不支持操作 */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 执行入口暂不可用 */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
        };
    };
    deleteOperation: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                /** @description 任务 ID */
                task_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ActionResponse"];
                };
            };
            /** @description 已受理 */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ActionResponse"];
                };
            };
            /** @description 参数无效 */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 任务或执行实例不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 当前任务状态不支持操作 */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 执行入口暂不可用 */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
        };
    };
    bulkOperations: {
        parameters: {
            query?: never;
            header?: {
                /** @description 批量操作的可选幂等键；retry 最多 128 字符，terminate 最多 200 字符，同键绑定同一目标集合。 */
                "Idempotency-Key"?: string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": {
                    /** @enum {string} */
                    action: "retry" | "cancel" | "terminate" | "delete";
                    task_ids: number[];
                } & {
                    [key: string]: unknown;
                };
            };
        };
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BulkActionResponse"];
                };
            };
            /** @description 批量终止命令已持久受理，尚未确认各目标执行结果 */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BulkTerminationSubmission"];
                };
            };
            /** @description 参数无效 */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 任务或执行实例不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description Team 批量请求键已绑定其他动作或任务集合 */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description Team 批量重跑缺少或提供非法幂等键 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 同一 Team 批量请求仍在处理，可使用原键重试 */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
        };
    };
    previewDiagnostics: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": {
                    run_ids?: string[];
                    after_run_id?: string;
                    limit?: number;
                    batch_key?: string;
                };
            };
        };
        responses: {
            /** @description 只读预览诊断规范化清单 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        ok?: boolean;
                    } & {
                        [key: string]: unknown;
                    };
                };
            };
            /** @description 清单或参数无效 */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    previewDiagnosticUndo: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": {
                    audit_ids?: string[];
                    batch_key?: string;
                };
            };
        };
        responses: {
            /** @description 只读预览诊断修订撤销清单 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        ok?: boolean;
                    } & {
                        [key: string]: unknown;
                    };
                };
            };
            /** @description 清单或参数无效 */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    applyDiagnosticManifest: {
        parameters: {
            query?: never;
            header?: {
                "Idempotency-Key"?: string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": {
                    manifest?: components["schemas"]["DiagnosticManifest"];
                    idempotency_key?: string;
                };
            };
        };
        responses: {
            /** @description 将诊断清单提交给现有批量命令 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        ok?: boolean;
                    } & {
                        [key: string]: unknown;
                    };
                };
            };
            /** @description 清单或参数无效 */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    getDiagnosticManifest: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                manifest_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 清单进度 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        ok?: boolean;
                        manifest_id?: string;
                        batch_key?: string;
                        target_count?: number;
                        applied_count?: number;
                    } & {
                        [key: string]: unknown;
                    };
                };
            };
            /** @description 清单不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    listDiagnosticItems: {
        parameters: {
            query: {
                kind: "task_results" | "child_runs";
                offset?: number;
                limit?: number;
            };
            header?: never;
            path: {
                task_id: string;
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 固定运行的一页明细 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DiagnosticItemPage"];
                };
            };
            /** @description 类型或分页参数无效 */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Task/Run不存在或不匹配 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    downloadOperationLogs: {
        parameters: {
            query?: {
                /** @description 业务步骤 ID 或原始阶段 */
                stage?: string;
                /** @description 对本 Run 已保存全文进行普通文本搜索 */
                q?: string;
                format?: "text" | "jsonl";
            };
            header?: never;
            path: {
                /** @description 任务 ID */
                task_id: number;
                /** @description 执行实例 ID */
                run_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 脱敏日志文件 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/plain": string;
                    "application/x-ndjson": string;
                };
            };
            /** @description 任务或执行实例不存在 */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiError"];
                };
            };
            /** @description 参数无效 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
}
