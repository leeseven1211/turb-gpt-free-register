// 由 contracts/dashboard.openapi.json 生成，请运行 npm run generate:api。
export interface paths {
    "/api/dashboard": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getDashboard"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/dashboard/registration-daily": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getDashboardRegistrationDaily"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/capabilities": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getCapabilities"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/summary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getSummary"];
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
        FeatureStatus: {
            enabled?: boolean;
            reason?: string;
            label?: string;
            available?: number;
        };
        ProxyRouteStatus: {
            ok?: boolean;
            reason?: string;
            mode?: string;
            pool_source?: string | null;
        } & {
            [key: string]: unknown;
        };
        CapabilitiesResponse: {
            ok?: boolean;
            features?: {
                [key: string]: components["schemas"]["FeatureStatus"];
            };
            deployment?: {
                [key: string]: components["schemas"]["FeatureStatus"];
            };
            email_sources?: {
                [key: string]: components["schemas"]["FeatureStatus"];
            };
            proxy?: {
                account_actions?: {
                    [key: string]: components["schemas"]["ProxyRouteStatus"];
                };
                registration?: components["schemas"]["ProxyRouteStatus"];
            };
        } & {
            [key: string]: unknown;
        };
        DashboardEmailSource: {
            source?: string;
            label?: string;
            kind?: string;
            status?: string;
            total?: number;
            available?: number;
            used?: number;
            failed?: number;
            disabled?: number;
            dependency?: boolean;
            dependency_reason?: string;
            history_available?: boolean;
            default_visible?: boolean;
        } & {
            [key: string]: unknown;
        };
        DashboardEmailSupply: {
            status?: string;
            reason?: string;
            total?: number;
            available?: number;
            used?: number;
            failed?: number;
            disabled?: number;
            statistics_updated_at?: string | null;
            sources?: components["schemas"]["DashboardEmailSource"][];
        } & {
            [key: string]: unknown;
        };
        DashboardProxyLease: {
            endpoint?: string;
            region?: string;
            purpose?: string;
            lease_id?: string;
        } & {
            [key: string]: unknown;
        };
        DashboardAccountsSummary: {
            total?: number;
            active?: number;
            archived?: number;
            codex_ready?: number;
            plans?: {
                [key: string]: number;
            };
        };
        DashboardJobsSummary: {
            total?: number;
            counts?: {
                [key: string]: number;
            };
            today?: string;
            today_counts?: {
                [key: string]: number;
            };
        };
        DashboardCodexSummary: {
            total?: number;
            pending?: number;
            exported?: number;
        } & {
            [key: string]: unknown;
        };
        DashboardResponse: {
            ok?: boolean;
            accounts?: components["schemas"]["DashboardAccountsSummary"];
            jobs?: components["schemas"]["DashboardJobsSummary"];
            email?: {
                supply?: components["schemas"]["DashboardEmailSupply"];
                sources?: components["schemas"]["DashboardEmailSource"][];
                local_total?: number;
                local_available?: number;
                enabled_count?: number;
            };
            proxy?: {
                platform?: string;
                active_leases?: number;
                leases?: components["schemas"]["DashboardProxyLease"][];
            };
            codex?: components["schemas"]["DashboardCodexSummary"];
        };
        DailyPromotionOffer: {
            key: string;
            plan: string;
            label: string;
            count: number;
            stale_count: number;
        };
        DailyPromotionPresence: {
            eligible: number;
            none: number;
            unknown: number;
        };
        DailyRegistrationRow: {
            date: string;
            total?: number | null;
            counts?: {
                [key: string]: number;
            } | null;
            accounts_total?: number | null;
            promotion_presence?: components["schemas"]["DailyPromotionPresence"] | null;
            promoted_accounts_total?: number | null;
            offers?: components["schemas"]["DailyPromotionOffer"][] | null;
            plans?: {
                [key: string]: number;
            } | null;
            unpromoted_count?: number | null;
            query?: {
                [key: string]: unknown;
            };
        } & {
            [key: string]: unknown;
        };
        DailyRegistrationData: {
            ok?: boolean;
            message?: string;
            error_code?: string;
            timezone?: string;
            cohort_basis?: string;
            cohort_basis_label?: string;
            date_from?: string | null;
            date_to?: string | null;
            /** @enum {integer|null} */
            recent_data_days?: 3 | 7 | 30 | null;
            data_day_count?: number;
            updated_at?: string | null;
            rows?: components["schemas"]["DailyRegistrationRow"][];
            summary?: {
                [key: string]: unknown;
            } | null;
        } & {
            [key: string]: unknown;
        };
        SummaryResponse: {
            email_supply?: components["schemas"]["DashboardEmailSupply"];
            accounts?: number;
            outlook_total?: number;
            outlook_available?: number;
            outlook_used?: number;
            outlook_failed?: number;
            domain_total?: number;
            domain_available?: number;
            domain_used?: number;
            domain_failed?: number;
        } & {
            [key: string]: unknown;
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
    getDashboard: {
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
                    "application/json": components["schemas"]["DashboardResponse"];
                };
            };
        };
    };
    getDashboardRegistrationDaily: {
        parameters: {
            query?: {
                date_from?: string;
                date_to?: string;
                recent_data_days?: 3 | 7 | 30;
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
                    "application/json": components["schemas"]["DailyRegistrationData"];
                };
            };
            /** @description 查询参数无效 */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description 统计服务暂不可用 */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    getCapabilities: {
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
                    "application/json": components["schemas"]["CapabilitiesResponse"];
                };
            };
            /** @description 能力检查失败 */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    getSummary: {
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
                    "application/json": components["schemas"]["SummaryResponse"];
                };
            };
        };
    };
}
