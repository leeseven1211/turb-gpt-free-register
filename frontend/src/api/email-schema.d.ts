// 由 contracts/email.openapi.json 生成，请运行 npm run generate:api。
export interface paths {
    "/api/outlook": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listEmailInventory"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/outlook/secret": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getEmailSecret"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/outlook/secret-bulk": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["getEmailSecretsBulk"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/outlook/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["updateEmailStatus"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/outlook/status-bulk": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["updateEmailStatusBulk"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/outlook/delete": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["deleteEmail"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/outlook/delete-bulk": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["deleteEmailBulk"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/outlook/import-preview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["previewLocalEmailImport"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/outlook/import": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["importLocalEmails"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/email-butler/import-options": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getButlerImportOptions"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/email-butler/import-preview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["previewButlerImport"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/email-butler/imports": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["createButlerImportBatch"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/email-butler/imports/{batch_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getButlerImportBatch"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/email-butler/imports/{batch_id}/retry": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["retryButlerImportBatch"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/email-butler/imports/{batch_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["cancelButlerImportBatch"];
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
        /** @enum {string} */
        LocalImportSource: "outlook" | "generic_api" | "email_butler";
        EmailIdentity: {
            source: string;
            email: string;
        };
        EmailRow: {
            source: string;
            email: string;
            id?: number | string;
            status?: string;
            usage_state?: string;
            usage_detail?: string;
            registered_account_id?: number | string | null;
            resource_meta?: {
                password?: boolean;
                client_id?: boolean;
                refresh_token?: boolean;
                code_url?: boolean;
            };
            remote_active?: boolean | null;
            remote_label?: string | null;
            last_activity_at?: string;
            used_at?: string;
            updated_at?: string;
            created_at?: string;
            synced_at?: string;
            service_sync_error?: string;
            note?: string;
            disabled_reason?: string;
            error_code?: string;
            reason_code?: string;
            disabled_reason_code?: string;
        };
        Facet: {
            value: string;
            count?: number;
        };
        InventoryFacets: {
            source?: components["schemas"]["Facet"][];
            status?: components["schemas"]["Facet"][];
        };
        InventoryResponse: {
            items?: components["schemas"]["EmailRow"][];
            total?: number;
            facets?: components["schemas"]["InventoryFacets"];
            page?: number;
            page_size?: number;
        };
        EmailSecretResponse: {
            ok?: boolean;
            source?: string;
            email?: string;
            field?: string;
            value?: string;
        };
        EmailSecretBulkResponse: {
            values?: {
                value?: string;
            }[];
            skipped?: components["schemas"]["MutationItem"][];
        };
        LocalImportPayload: {
            source: components["schemas"]["LocalImportSource"];
            text: string;
            expires_at?: string;
        };
        InvalidImportRow: {
            line: number;
            reason: string;
        };
        LocalPreview: {
            source?: string;
            total_lines?: number;
            valid?: number;
            invalid?: number;
            invalid_rows?: components["schemas"]["InvalidImportRow"][];
            duplicate_in_input?: number;
            existing?: number;
            new?: number;
            extra_fields?: number;
        };
        LocalImportResult: {
            inserted?: number;
            accepted_count?: number;
            pending_sync_count?: number;
            skipped?: number;
            parsed?: number;
            invalid?: number;
            invalid_rows?: components["schemas"]["InvalidImportRow"][];
            extra_fields?: number;
        };
        EmailSyncSummary: {
            message?: string;
            lease_retained?: boolean;
        };
        MutationItem: {
            source: string;
            email: string;
            reason?: string;
            reason_code?: string;
            sync?: components["schemas"]["EmailSyncSummary"];
        };
        MutationResult: {
            deleted?: boolean | components["schemas"]["MutationItem"][];
            deleted_count?: number;
            updated?: boolean | components["schemas"]["MutationItem"][];
            updated_count?: number;
            skipped?: components["schemas"]["MutationItem"][];
            reason?: string;
            reason_code?: string;
            sync?: components["schemas"]["EmailSyncSummary"];
            lease_retained_count?: number;
        };
        BulkMutationAccepted: {
            ok: boolean;
            accepted: boolean;
            command_id: string | number;
            task_id?: string | number | null;
            run_id?: string | number | null;
            operation?: string;
            status?: string;
        } & {
            [key: string]: unknown;
        };
        ButlerImportOptionsResponse: {
            providers?: {
                value: string;
                label: string;
            }[];
        };
        ButlerFilters: {
            provider: string;
            count: number;
        };
        ButlerPreview: {
            preview_token: string;
            available?: number;
            selected: number;
            resource_total?: number;
            availability_buckets?: {
                [key: string]: number;
            };
            filters?: components["schemas"]["ButlerFilters"];
        };
        ButlerRequest: {
            request_id: string;
            preview_token: string;
            filters?: components["schemas"]["ButlerFilters"];
        };
        ButlerBatch: {
            batch_id: string;
            request_id?: string;
            status: string;
            total?: number;
            requested?: number;
            imported?: number;
            skipped?: number;
            failed?: number;
            unknown?: number;
            pending?: number;
            submitting?: number;
            can_retry?: boolean;
            can_cancel?: boolean;
            internal_unknown_count?: number;
            internal_status?: string;
            error_code?: string;
            error_counts?: {
                [key: string]: number;
            };
            blocked_by?: string[];
            updated_at?: string;
        };
        BatchResponse: {
            ok?: boolean;
            batch: components["schemas"]["ButlerBatch"];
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
    listEmailInventory: {
        parameters: {
            query?: {
                paged?: string;
                page?: number;
                page_size?: number;
                source?: string;
                q?: string;
                status?: string;
                used_date?: string;
                usage?: string;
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
                    "application/json": components["schemas"]["InventoryResponse"];
                };
            };
        };
    };
    getEmailSecret: {
        parameters: {
            query: {
                source?: string;
                email: string;
                field?: string;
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
                    "application/json": components["schemas"]["EmailSecretResponse"];
                };
            };
        };
    };
    getEmailSecretsBulk: {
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
                    "application/json": components["schemas"]["EmailSecretBulkResponse"];
                };
            };
        };
    };
    updateEmailStatus: {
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
                    "application/json": components["schemas"]["MutationResult"];
                };
            };
        };
    };
    updateEmailStatusBulk: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 已受理持久命令 */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BulkMutationAccepted"];
                };
            };
        };
    };
    deleteEmail: {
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
                    "application/json": components["schemas"]["MutationResult"];
                };
            };
        };
    };
    deleteEmailBulk: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 已受理持久命令 */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BulkMutationAccepted"];
                };
            };
        };
    };
    previewLocalEmailImport: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LocalImportPayload"];
            };
        };
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LocalPreview"];
                };
            };
        };
    };
    importLocalEmails: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LocalImportPayload"];
            };
        };
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LocalImportResult"];
                };
            };
        };
    };
    getButlerImportOptions: {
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
                    "application/json": components["schemas"]["ButlerImportOptionsResponse"];
                };
            };
        };
    };
    previewButlerImport: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ButlerFilters"];
            };
        };
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ButlerPreview"];
                };
            };
        };
    };
    createButlerImportBatch: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ButlerRequest"];
            };
        };
        responses: {
            /** @description 已受理 */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BatchResponse"];
                };
            };
        };
    };
    getButlerImportBatch: {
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
                    "application/json": components["schemas"]["BatchResponse"];
                };
            };
        };
    };
    retryButlerImportBatch: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                batch_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ButlerRequest"];
            };
        };
        responses: {
            /** @description 已受理 */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BatchResponse"];
                };
            };
        };
    };
    cancelButlerImportBatch: {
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
                    "application/json": components["schemas"]["BatchResponse"];
                };
            };
        };
    };
}
