// 由 contracts/proxy.openapi.json 生成，请运行 npm run generate:api。
export interface paths {
    "/api/proxy-traffic/current": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listCurrentProxyLeases"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/proxy-traffic/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listHistoryProxyLeases"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/proxy-traffic/traffic": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listProxyTraffic"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/proxy-traffic/summary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getProxyTrafficSummary"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/proxy-pool": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getProxyPoolSnapshot"];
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
        TaskId: string | number;
        ProxyRow: {
            id?: components["schemas"]["TaskId"];
        } & {
            [key: string]: unknown;
        };
        ProxyPageResponse: {
            ok: boolean;
            /** @enum {string} */
            view?: "current" | "history" | "traffic";
            items: components["schemas"]["ProxyRow"][];
            count: number;
            total: number;
            limit: number;
            offset: number;
            has_more?: boolean;
            aggregate?: {
                [key: string]: number;
            };
        };
        ProxySummary: {
            ok?: boolean;
            total_bytes: number;
            today_bytes: number;
            today_request_count?: number;
            today_browser_count?: number;
            today_protocol_count?: number;
            today_route_count?: number;
            purposes?: string[];
            lease_states?: string[];
            browser_states?: string[];
        } & {
            [key: string]: unknown;
        };
        ProxyPoolSnapshot: {
            ok?: boolean;
            policy: {
                [key: string]: number;
            };
            counts: {
                [key: string]: number;
            };
            items?: components["schemas"]["ProxyRow"][];
            country_pools?: components["schemas"]["ProxyRow"][];
            waiting_local?: number;
            workers_local?: number;
            capacity_warning?: string | null;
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
    listCurrentProxyLeases: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
                window?: "all" | "1h" | "24h" | "7d";
                purpose?: string;
                state?: string;
                search?: string;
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
                    "application/json": components["schemas"]["ProxyPageResponse"];
                };
            };
        };
    };
    listHistoryProxyLeases: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
                window?: "all" | "1h" | "24h" | "7d";
                purpose?: string;
                state?: string;
                search?: string;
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
                    "application/json": components["schemas"]["ProxyPageResponse"];
                };
            };
        };
    };
    listProxyTraffic: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
                window?: "all" | "1h" | "24h" | "7d";
                purpose?: string;
                state?: string;
                search?: string;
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
                    "application/json": components["schemas"]["ProxyPageResponse"];
                };
            };
        };
    };
    getProxyTrafficSummary: {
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
                    "application/json": components["schemas"]["ProxySummary"];
                };
            };
        };
    };
    getProxyPoolSnapshot: {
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
                    "application/json": components["schemas"]["ProxyPoolSnapshot"];
                };
            };
        };
    };
}
