// 由 contracts/registration.openapi.json 生成，请运行 npm run generate:api。
export interface paths {
    "/api/email-sources": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getRegistrationMetadata"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listRegistrationJobs"];
        put?: never;
        post: operations["createRegistrationJobs"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/{job_id}/progress": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getRegistrationJobProgress"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/{job_id}/log": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getRegistrationJobLog"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/{job_id}/debug": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getRegistrationJobDebug"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/{job_id}/diagnostics": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getRegistrationJobDiagnostics"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/{job_id}/debug/compare": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["compareRegistrationJobDebug"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/{job_id}/debug/release": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["releaseRegistrationJobDebug"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/{job_id}/stop": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["stopRegistrationJob"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/{job_id}/retry": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["retryRegistrationJob"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/{job_id}/delete": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["deleteRegistrationJob"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/cancel-pending": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["cancelPendingRegistrationJobs"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/retry-bulk": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["retryBulkRegistrationJobs"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/delete-bulk": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["deleteBulkRegistrationJobs"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/batches/{batch_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["cancelRegistrationBatch"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/jobs/batches/{batch_id}/stop": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["stopRegistrationBatch"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/manual-otp/waiting": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listManualOtpWaiting"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/manual-otp": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["submitManualOtp"];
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
        RegistrationId: string | number;
        RegistrationSource: {
            value: string;
            label?: string;
            enabled?: boolean;
            reason?: string;
            debug_supported?: boolean;
        } & {
            [key: string]: unknown;
        };
        RegistrationMeta: {
            ok?: boolean;
            sources: components["schemas"]["RegistrationSource"][];
            registration_drivers: components["schemas"]["RegistrationSource"][];
            default_registration_driver?: string;
            manual_mode?: boolean;
            capabilities?: {
                features?: {
                    [key: string]: {
                        enabled?: boolean;
                        reason?: string;
                    };
                };
                email_sources?: {
                    [key: string]: {
                        enabled?: boolean;
                        reason?: string;
                    };
                };
            };
        };
        RegistrationEmailSupply: {
            status?: string;
            total?: number;
            available?: number;
            used?: number;
            failed?: number;
            reason?: string;
            statistics_updated_at?: string | null;
        } & {
            [key: string]: unknown;
        };
        RegistrationSummary: {
            accounts?: number;
            email_supply?: components["schemas"]["RegistrationEmailSupply"];
        } & {
            [key: string]: unknown;
        };
        RegistrationJob: {
            id: components["schemas"]["RegistrationId"];
            batch_id?: components["schemas"]["RegistrationId"] | null;
            parent_job_id?: components["schemas"]["RegistrationId"] | null;
            root_job_id?: components["schemas"]["RegistrationId"] | null;
            operation_task_id?: components["schemas"]["RegistrationId"] | null;
            operation_run_id?: components["schemas"]["RegistrationId"] | null;
            status?: string;
            display_status?: string;
            debug_enabled?: boolean;
            debug_state?: string;
            retryable?: boolean;
            retry_action?: string;
            retry_label?: string;
            email?: string;
            email_source?: string;
            registration_driver?: string;
            started_at?: string | null;
            completed_at?: string | null;
            retry_count?: number;
            error_message?: string | null;
            progress?: {
                [key: string]: unknown;
            } | null;
            progress_snapshot?: {
                [key: string]: unknown;
            } | null;
            progress_v2?: {
                [key: string]: unknown;
            } | null;
            progress_steps?: {
                [key: string]: unknown;
            } | null;
            diagnostic?: {
                [key: string]: unknown;
            } | null;
            /** @enum {string} */
            diagnostic_state?: "ready" | "legacy" | "stale";
            diagnostic_revision?: number;
            attempts?: {
                [key: string]: unknown;
            }[];
        } & {
            [key: string]: unknown;
        };
        RegistrationBatchSummary: {
            batch_id: components["schemas"]["RegistrationId"];
            total?: number;
            status_counts?: {
                [key: string]: number;
            };
            created_at?: string;
            projection_status?: string | null;
            projection_delayed?: boolean;
        } & {
            [key: string]: unknown;
        };
        RegistrationBatch: components["schemas"]["RegistrationBatchSummary"] & {
            items: components["schemas"]["RegistrationJob"][];
            workers?: number;
        };
        JobsResponse: {
            ok?: boolean;
            total?: number;
            status_counts?: {
                [key: string]: number;
            };
            progress_batch: components["schemas"]["RegistrationBatch"] | null;
            progress_batches?: components["schemas"]["RegistrationBatchSummary"][];
        };
        JobProgressResponse: {
            ok: boolean;
            job?: components["schemas"]["RegistrationJob"];
        };
        CreateRegistrationRequest: {
            count: number;
            workers: number;
            email_source: string;
            debug_enabled: boolean;
            registration_driver?: string;
            proxy_wait_timeout?: number;
        };
        RegistrationCreateResponse: {
            ok?: boolean;
            submitted?: number;
            jobs?: components["schemas"]["RegistrationJob"][];
            batch_id?: components["schemas"]["RegistrationId"];
            workers?: number;
            warning?: string;
            message?: string;
            proxy_wait_timeout?: number;
            email_source?: string;
            registration_driver?: string;
            debug_enabled?: boolean;
        } & {
            [key: string]: unknown;
        };
        RegistrationActionResponse: {
            ok?: boolean;
            message?: string;
            warning?: string;
            error?: string;
            batch_id?: components["schemas"]["RegistrationId"] | null;
            job?: components["schemas"]["RegistrationJob"];
            jobs?: components["schemas"]["RegistrationJob"][];
            cancelled?: number;
            started_count?: number;
            reused_count?: number;
            deleted_count?: number;
            deleted?: boolean | components["schemas"]["RegistrationId"][];
            skipped?: ({
                id?: components["schemas"]["RegistrationId"];
                reason?: string;
            } & {
                [key: string]: unknown;
            })[];
        } & {
            [key: string]: unknown;
        };
        RegistrationLogResponse: {
            ok?: boolean;
            job?: components["schemas"]["RegistrationJob"];
            log?: string;
        } & {
            [key: string]: unknown;
        };
        RegistrationDebugResponse: {
            ok?: boolean;
            enabled?: boolean;
            job_id?: components["schemas"]["RegistrationId"];
            state?: string;
            hold_until?: string;
            pause_reason?: string;
            summary?: {
                [key: string]: unknown;
            };
            events?: {
                [key: string]: unknown;
            }[];
        } & {
            [key: string]: unknown;
        };
        RegistrationDiagnosticsResponse: {
            ok?: boolean;
            enabled?: boolean;
            captured?: boolean;
            job_id?: components["schemas"]["RegistrationId"];
            state?: string;
            category?: string;
            category_label?: string;
            failure_reason?: string;
            screenshot_url?: string;
            network_error_observed?: boolean;
            summary?: {
                [key: string]: unknown;
            };
            context?: {
                [key: string]: unknown;
            };
            email_evidence?: {
                [key: string]: unknown;
            };
            stage_timings?: {
                [key: string]: unknown;
            }[];
            error_info?: {
                [key: string]: unknown;
            };
            error?: {
                [key: string]: unknown;
            };
            page_state?: {
                [key: string]: unknown;
            };
            events?: {
                [key: string]: unknown;
            }[];
            timeline?: {
                [key: string]: unknown;
            }[];
            event_contract?: {
                [key: string]: unknown;
            };
        } & {
            [key: string]: unknown;
        };
        RegistrationCompareResponse: {
            ok?: boolean;
            baseline_job_id?: components["schemas"]["RegistrationId"];
            difference_count?: number;
            differences?: {
                [key: string]: unknown;
            }[];
        } & {
            [key: string]: unknown;
        };
        ManualOtpWaitingResponse: {
            ok: boolean;
            waiting: {
                [key: string]: unknown;
            }[];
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
    getRegistrationMetadata: {
        parameters: {
            query?: never;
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
                    "application/json": components["schemas"]["RegistrationMeta"];
                };
            };
        };
    };
    listRegistrationJobs: {
        parameters: {
            query?: {
                view?: "batch";
                progress_batch_id?: string;
                refresh_generation?: number;
                progress_detail?: string;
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
                    "application/json": components["schemas"]["JobsResponse"];
                };
            };
        };
    };
    createRegistrationJobs: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreateRegistrationRequest"];
            };
        };
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RegistrationCreateResponse"];
                };
            };
        };
    };
    getRegistrationJobProgress: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                job_id: string;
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
                    "application/json": components["schemas"]["JobProgressResponse"];
                };
            };
        };
    };
    getRegistrationJobLog: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                job_id: string;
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
                    "application/json": components["schemas"]["RegistrationLogResponse"];
                };
            };
        };
    };
    getRegistrationJobDebug: {
        parameters: {
            query?: {
                limit?: number;
                errors_only?: string;
            };
            header?: never;
            path: {
                job_id: string;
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
                    "application/json": components["schemas"]["RegistrationDebugResponse"];
                };
            };
        };
    };
    getRegistrationJobDiagnostics: {
        parameters: {
            query?: {
                limit?: number;
            };
            header?: never;
            path: {
                job_id: string;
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
                    "application/json": components["schemas"]["RegistrationDiagnosticsResponse"];
                };
            };
        };
    };
    compareRegistrationJobDebug: {
        parameters: {
            query?: {
                baseline_job_id?: string;
            };
            header?: never;
            path: {
                job_id: string;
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
                    "application/json": components["schemas"]["RegistrationCompareResponse"];
                };
            };
        };
    };
    releaseRegistrationJobDebug: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                job_id: string;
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
                    "application/json": components["schemas"]["RegistrationActionResponse"];
                };
            };
        };
    };
    stopRegistrationJob: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                job_id: string;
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
                    "application/json": components["schemas"]["RegistrationActionResponse"];
                };
            };
        };
    };
    retryRegistrationJob: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                job_id: string;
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
                    "application/json": components["schemas"]["RegistrationActionResponse"];
                };
            };
        };
    };
    deleteRegistrationJob: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                job_id: string;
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
                    "application/json": components["schemas"]["RegistrationActionResponse"];
                };
            };
        };
    };
    cancelPendingRegistrationJobs: {
        parameters: {
            query?: never;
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
                    "application/json": components["schemas"]["RegistrationActionResponse"];
                };
            };
        };
    };
    retryBulkRegistrationJobs: {
        parameters: {
            query?: never;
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
                    "application/json": components["schemas"]["RegistrationActionResponse"];
                };
            };
        };
    };
    deleteBulkRegistrationJobs: {
        parameters: {
            query?: never;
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
                    "application/json": components["schemas"]["RegistrationActionResponse"];
                };
            };
        };
    };
    cancelRegistrationBatch: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                batch_id: string;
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
                    "application/json": components["schemas"]["RegistrationActionResponse"];
                };
            };
        };
    };
    stopRegistrationBatch: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                batch_id: string;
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
                    "application/json": components["schemas"]["RegistrationActionResponse"];
                };
            };
        };
    };
    listManualOtpWaiting: {
        parameters: {
            query?: never;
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
                    "application/json": components["schemas"]["ManualOtpWaitingResponse"];
                };
            };
        };
    };
    submitManualOtp: {
        parameters: {
            query?: never;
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
                    "application/json": components["schemas"]["RegistrationActionResponse"];
                };
            };
        };
    };
}
