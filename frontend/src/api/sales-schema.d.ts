// 由 contracts/sales.openapi.json 生成，请运行 npm run generate:api。
export interface paths {
    "/api/sales/items": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listSalesItems"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/items/add": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["addSalesItems"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/items/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["changeSalesItemStatus"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/items/release": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["releaseSalesItems"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/items/{item_id}/events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listSalesItemEvents"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/sources": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listSalesSources"];
        put?: never;
        post: operations["saveSalesSource"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/shops": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listSalesShops"];
        put?: never;
        post: operations["saveSalesShop"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/shops/{shop_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete: operations["deleteSalesShop"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/shops/{shop_id}/products": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listSalesShopProducts"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/shops/{shop_id}/check": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["checkSalesShop"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/shops/{shop_id}/sync": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["syncSalesShop"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/list": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["listSalesItemsToShop"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/jobs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listSalesJobs"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sales/browser-token": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["createSalesBrowserToken"];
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
        SalesStatus: "for_sale" | "listed" | "sold";
        /** @enum {string} */
        SalesSyncStatus: "idle" | "pending" | "running" | "success" | "failed" | "paused" | "unknown";
        SalesItem: {
            id: number;
            source_id: string;
            account_id: number;
            email: string;
            plan: string;
            status: components["schemas"]["SalesStatus"];
            shop_id: number | null;
            product_id: number | null;
            shop_name: string;
            product_name: string;
            external_inventory_id: string;
            order_ref: string;
            order_amount: number | null;
            currency: string;
            channel: string;
            price: number | null;
            product_price?: number | null;
            sold_at: string | null;
            paid_at: string | null;
            note: string;
            listed_at: string | null;
            archived: boolean;
            archive_pending: boolean;
            sync_status: components["schemas"]["SalesSyncStatus"];
            error_code: string;
            error_message: string;
            created_at: string;
            updated_at: string;
        };
        SalesCounts: {
            all: number;
            for_sale: number;
            listed: number;
            sold: number;
        };
        SalesListResponse: {
            /** @constant */
            ok: true;
            items: components["schemas"]["SalesItem"][];
            total: number;
            page: number;
            page_size: number;
            counts: components["schemas"]["SalesCounts"];
        };
        SalesSource: {
            id: string;
            name: string;
            /** @enum {string} */
            kind: "local" | "remote";
            base_url: string;
            auth_env: string;
            enabled: boolean;
            created_at?: string | null;
            updated_at?: string | null;
            auth_configured?: boolean;
        };
        SalesShop: {
            id: number;
            name: string;
            platform: string;
            base_url: string;
            token_env: string;
            external_shop_id: string;
            enabled: boolean;
            owner_id: string;
            sync_interval: number;
            last_synced_at: string | null;
            error_code: string;
            error_message: string;
            created_at?: string | null;
            updated_at?: string | null;
            archived_at?: string | null;
            token_configured?: boolean;
        };
        SalesProduct: {
            id: number;
            shop_id: number;
            external_product_id: string;
            goods_key: string;
            name: string;
            status: string;
            price: number | null;
        };
        SalesEvent: {
            id: number;
            item_id: number;
            event: string;
            changes: {
                [key: string]: unknown;
            };
            created_at: string;
        };
        SalesReceipt: {
            id: number;
            status: string;
            error_code?: string;
            message?: string;
        };
        SalesBatchResponse: {
            /** @constant */
            ok: true;
            items: components["schemas"]["SalesReceipt"][];
            total: number;
            success_count: number;
            failed_count: number;
        };
        SalesReleaseResponse: components["schemas"]["SalesBatchResponse"] & {
            released_count: number;
        };
        SalesAcceptedResponse: {
            /** @constant */
            ok: true;
            /** @constant */
            accepted: true;
            task_id: string;
            run_id: string;
            status: string;
        };
        SalesJob: {
            id: number | string;
            task_id?: string;
            run_id?: string;
            status: string;
            action: string;
            shop_id?: number | null;
            product_id?: number | null;
            result_summary?: unknown;
            error_code?: string;
            error_message?: string;
        };
        SalesAddRequest: {
            source_id: string;
            account_ids: number[];
        };
        SalesStatusChangeRequest: {
            item_ids: number[];
            status: components["schemas"]["SalesStatus"];
            channel?: string;
            price?: number | null;
            currency?: string;
            sold_at?: string;
            note?: string;
        };
        SalesReleaseRequest: {
            item_ids: number[];
        };
        SalesListSubmitRequest: {
            shop_id: number;
            product_id: number;
            item_ids: number[];
            request_key: string;
        };
        SalesSourcesResponse: {
            /** @constant */
            ok: true;
            sources: components["schemas"]["SalesSource"][];
        };
        SalesSourceSaveResponse: {
            /** @constant */
            ok: true;
            source: components["schemas"]["SalesSource"];
        };
        SalesShopsResponse: {
            /** @constant */
            ok: true;
            shops: components["schemas"]["SalesShop"][];
            executor_id?: string;
        };
        SalesShopSaveResponse: {
            /** @constant */
            ok: true;
            shop: components["schemas"]["SalesShop"];
        };
        SalesShopDeleteResponse: {
            /** @constant */
            ok: true;
            shop_id: number;
            deleted: boolean;
            archived: boolean;
        };
        SalesProductsResponse: {
            /** @constant */
            ok: true;
            products: components["schemas"]["SalesProduct"][];
        };
        SalesCheckShopResponse: {
            /** @constant */
            ok: true;
            shop: components["schemas"]["SalesShop"];
            capabilities: {
                [key: string]: unknown;
            };
            product_count: number;
            external_shop_id: string;
        };
        SalesJobsResponse: {
            /** @constant */
            ok: true;
            jobs: components["schemas"]["SalesJob"][];
        };
        SalesEventsResponse: {
            /** @constant */
            ok: true;
            events: components["schemas"]["SalesEvent"][];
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
    listSalesItems: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
                status?: "" | "all" | "for_sale" | "listed" | "sold";
                shop_id?: number;
                source_id?: string;
                q?: string;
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
                    "application/json": components["schemas"]["SalesListResponse"];
                };
            };
        };
    };
    addSalesItems: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SalesAddRequest"];
            };
        };
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SalesBatchResponse"];
                };
            };
        };
    };
    changeSalesItemStatus: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SalesStatusChangeRequest"];
            };
        };
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SalesBatchResponse"];
                };
            };
        };
    };
    releaseSalesItems: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SalesReleaseRequest"];
            };
        };
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SalesReleaseResponse"];
                };
            };
        };
    };
    listSalesItemEvents: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                item_id: number;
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
                    "application/json": components["schemas"]["SalesEventsResponse"];
                };
            };
        };
    };
    listSalesSources: {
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
                    "application/json": components["schemas"]["SalesSourcesResponse"];
                };
            };
        };
    };
    saveSalesSource: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SalesSource"];
            };
        };
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SalesSourceSaveResponse"];
                };
            };
        };
    };
    listSalesShops: {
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
                    "application/json": components["schemas"]["SalesShopsResponse"];
                };
            };
        };
    };
    saveSalesShop: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SalesShop"];
            };
        };
        responses: {
            /** @description 成功 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SalesShopSaveResponse"];
                };
            };
        };
    };
    deleteSalesShop: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                shop_id: number;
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
                    "application/json": components["schemas"]["SalesShopDeleteResponse"];
                };
            };
        };
    };
    listSalesShopProducts: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                shop_id: number;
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
                    "application/json": components["schemas"]["SalesProductsResponse"];
                };
            };
        };
    };
    checkSalesShop: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                shop_id: number;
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
                    "application/json": components["schemas"]["SalesCheckShopResponse"];
                };
            };
        };
    };
    syncSalesShop: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                shop_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description 已受理 */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SalesAcceptedResponse"];
                };
            };
        };
    };
    listSalesItemsToShop: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SalesListSubmitRequest"];
            };
        };
        responses: {
            /** @description 已受理 */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SalesAcceptedResponse"];
                };
            };
        };
    };
    listSalesJobs: {
        parameters: {
            query?: {
                limit?: number;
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
                    "application/json": components["schemas"]["SalesJobsResponse"];
                };
            };
        };
    };
    createSalesBrowserToken: {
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
                    "application/json": {
                        ok?: boolean;
                    } & {
                        [key: string]: unknown;
                    };
                };
            };
        };
    };
}
