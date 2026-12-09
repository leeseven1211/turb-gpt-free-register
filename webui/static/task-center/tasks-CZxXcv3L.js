import { r as e, t } from "./client-B5R_MNgP.js";
import { a as n, r } from "./taskIds-BlchWwUp.js";
import { a as i, n as a } from "./bulkMutations-3wwPI3-H.js";
// src/api/tasks.ts
var o = (t, n = {}) => e(t, n, r);
function s() {
	return {
		task_id: "",
		type: "",
		target: "",
		status: "",
		target_status: "",
		batch: "",
		run_count: "",
		stage: "",
		created_from: "",
		created_to: "",
		result: "",
		team_id: ""
	};
}
function c(e) {
	return new URLSearchParams(Object.entries(e).filter(([, e]) => e !== void 0 && e !== "").map(([e, t]) => [e, String(t)])).toString();
}
async function l(e, n, r) {
	let i = `turb_operation_intent:${e}:${JSON.stringify({
		path: n,
		body: r || null
	})}`, a = null, s = !1, c = `turb_operation_intent:${e}`;
	try {
		a = sessionStorage.getItem(i);
		let e = JSON.parse(sessionStorage.getItem(c) || "null");
		e?.key && e.signature === JSON.stringify({
			url: n,
			body: r || null
		}) && (a ||= String(e.key), s = !0);
	} catch {}
	a ||= globalThis.crypto?.randomUUID?.() || `operation-${Date.now()}-${Math.random().toString(36).slice(2)}`;
	try {
		sessionStorage.setItem(i, a);
	} catch {}
	let l = () => {
		try {
			sessionStorage.removeItem(i), s && sessionStorage.removeItem(c);
		} catch {}
	};
	try {
		let e = await o(n, {
			method: "POST",
			headers: {
				"Idempotency-Key": a,
				...r ? { "Content-Type": "application/json" } : {}
			},
			...r ? { body: u(n, r) } : {}
		});
		return l(), e;
	} catch (e) {
		throw e instanceof t && [
			400,
			403,
			404,
			409,
			410,
			422,
			429
		].includes(e.status) && l(), e;
	}
}
function u(e, t) {
	if (e !== "/api/operations/bulk") return JSON.stringify(t);
	let { task_ids: r, ...i } = t;
	if (!Array.isArray(r)) return JSON.stringify(t);
	let a = JSON.stringify(i).slice(0, -1);
	return `${a}${a.length > 1 ? "," : ""}"task_ids":[${r.map((e) => String(n(e))).join(",")}]}`;
}
async function d(e, t = {}) {
	let r = await i((t, n) => n?.method === "POST" ? a(t, {
		...n,
		body: u(t, {
			action: "terminate",
			task_ids: e
		})
	}) : a(t, n), "/api/operations/bulk", {
		action: "terminate",
		task_ids: e
	}, t);
	if (!Array.isArray(r.items)) return r;
	let o = r.items.filter((e) => e.status === "updated").map((e) => ({
		task_id: n(e.key),
		state: String(e.data?.state || "stopped"),
		message: String(e.data?.message || "")
	})), s = r.items.filter((e) => e.status !== "updated").map((e) => ({
		task_id: n(e.key),
		error: e.reason || "操作未接受"
	}));
	return {
		...r,
		ok: !0,
		accepted: o,
		accepted_count: o.length,
		skipped: s,
		skipped_count: s.length
	};
}
var f = {
	diagnosticItems: async (e, t = 0, r = 25, i) => {
		if (e.kind === "bulk_items") {
			let a = await o(`/api/bulk-mutations/${n(e.command_id)}?${c({
				offset: t,
				limit: r
			})}`, { signal: i });
			return {
				items: a.items || [],
				total: a.item_count || 0,
				offset: t,
				next_offset: a.next_offset ?? null
			};
		}
		if (e.kind === "child_runs" && "team_id" in e) {
			let a = await o(`/api/teams/${n(e.team_id)}/join-requests/${n(e.join_request_id)}?${c({
				page: Math.floor(t / r) + 1,
				page_size: r,
				include_facets: 0
			})}`, { signal: i });
			return {
				items: a.items || [],
				total: a.total,
				offset: t,
				next_offset: t + r < a.total ? t + r : null
			};
		}
		return o(`/api/operations/${n(e.task_id)}/runs/${n(e.run_id)}/diagnostic-items?${c({
			kind: e.kind,
			offset: t,
			limit: r
		})}`, { signal: i });
	},
	list: (e, t) => o(`/api/operations?${c(e)}`, { signal: t }),
	detail: (e, t) => o(`/api/operations/${n(e)}?include_events=0`, { signal: t }),
	progress: (e, t, r) => o(`/api/operations/${n(e)}/runs/${n(t)}/progress`, { signal: r }),
	events: (e, t, r = {}, i) => o(`/api/operations/${n(e)}/runs/${n(t)}/events?${c({
		limit: 500,
		...r
	})}`, { signal: i }),
	logs: (e, t, r = {}, i) => o(`/api/operations/${n(e)}/runs/${n(t)}/logs?${c({
		limit: 500,
		...r
	})}`, { signal: i }),
	logDownloadUrl: (e, t, r = "text", i = {}) => `/api/operations/${n(e)}/runs/${n(t)}/logs/download?${c({
		format: r,
		...i
	})}`,
	action: (e, t) => t === "retry" ? l(`retry:${n(e)}`, `/api/operations/${n(e)}/retry`) : o(`/api/operations/${n(e)}/${t}`, { method: "POST" }),
	bulk: (e, t, n) => e === "terminate" ? d(t, n) : e === "retry" ? l("bulk:retry", "/api/operations/bulk", {
		action: e,
		task_ids: t
	}) : o("/api/operations/bulk", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: u("/api/operations/bulk", {
			action: e,
			task_ids: t
		})
	})
};
export { f as n, s as t };
