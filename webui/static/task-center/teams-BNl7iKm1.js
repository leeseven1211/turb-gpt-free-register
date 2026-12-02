import { t as e } from "./client-B5R_MNgP.js";
// src/features/teams/contracts.ts
function t(e) {
	return e.membership_state === "joined" && !!e.remote_user_id;
}
function n(e, t) {
	return e.membership_state === "left" ? "成员已退出，可在任务中心查看结果或重试" : e.membership_state === "joined" ? e.account ? t && e.account.id === t ? "请先更换管理母号，再退出当前管理母号" : e.remote_user_id ? "" : "缺少远端用户标识，请先同步核验" : "外部账号未关联本地账号，无法执行退出" : "成员关系待确认，请先同步核验";
}
var r = /^[1-9]\d*$/, i = "9223372036854775807";
function a(e, t = "标识") {
	let n = typeof e == "number" && Number.isSafeInteger(e) && e > 0 ? String(e) : typeof e == "string" ? e.trim() : "";
	if (!r.test(n) || n.length > 19 || n.length === 19 && n > i) throw Error(`${t}格式无效`);
	return n;
}
function o(e) {
	return e == null || e === "" || e === 0 || e === "0" ? null : a(e);
}
var s = /* @__PURE__ */ new Set([
	"id",
	"team_id",
	"existing_team_id",
	"existing_join_request_id",
	"already_bound_team_id",
	"account_id",
	"manager_account_id",
	"checked_by_account_id",
	"probe_id",
	"invitation_id",
	"member_id",
	"join_request_id",
	"selection_id",
	"task_id",
	"run_id",
	"latest_task_id",
	"latest_run_id",
	"last_sync_task_id",
	"last_sync_run_id",
	"batch_id"
]), c = /* @__PURE__ */ new Set([
	"team_ids",
	"account_ids",
	"invitation_ids",
	"member_ids",
	"task_ids",
	"run_ids"
]);
function l(e) {
	let t = [], n = 0, r = () => {
		throw SyntaxError("Team 接口响应 JSON 格式无效");
	}, i = () => {
		for (; /[\t\n\r ]/.test(e[n] || "\0");) n++;
	};
	function a() {
		let t = n;
		if (e[n++] !== "\"") return r();
		for (; n < e.length;) {
			let r = e[n++];
			if (r === "\\") n++;
			else if (r === "\"") return JSON.parse(e.slice(t, n));
		}
		return r();
	}
	function o(l = "", u = 0) {
		if (u > 256) throw SyntaxError("Team 接口响应嵌套过深");
		i();
		let d = e[n];
		if (d === "{") {
			if (n++, i(), e[n] === "}") {
				n++;
				return;
			}
			for (;;) {
				i();
				let t = a();
				i(), e[n++] !== ":" && r(), o(t, u + 1), i();
				let s = e[n++];
				if (s === "}") return;
				s !== "," && r();
			}
		}
		if (d === "[") {
			if (n++, i(), e[n] === "]") {
				n++;
				return;
			}
			let t = c.has(l) ? "team_id" : "";
			for (;;) {
				o(t, u + 1), i();
				let a = e[n++];
				if (a === "]") return;
				a !== "," && r();
			}
		}
		if (d === "\"") {
			a();
			return;
		}
		for (let t of [
			"true",
			"false",
			"null"
		]) if (e.startsWith(t, n)) {
			n += t.length;
			return;
		}
		let f = e.slice(n).match(/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/);
		if (!f) return r();
		let p = f[0], m = n;
		n += p.length, s.has(l) && /^[1-9]\d*$/.test(p) && t.push({
			start: m,
			end: n,
			text: JSON.stringify(p)
		});
	}
	o(), i(), n !== e.length && r();
	let l = "", u = 0;
	for (let n of t) l += e.slice(u, n.start) + n.text, u = n.end;
	return JSON.parse(l + e.slice(u));
}
// src/api/teams.ts
var u = class extends e {
	field;
	retryable;
	details;
	requestId;
	constructor(e, t, n = {}) {
		super(e, t, n.code || ""), this.name = "TeamApiError", this.field = n.field ?? null, this.retryable = !!n.retryable, this.details = Object.freeze({ ...n.details || {} }), this.requestId = n.requestId || "";
	}
};
function d() {
	let e = `${window.location.pathname}${window.location.search}${window.location.hash}`;
	throw window.location.assign(`/login?next=${encodeURIComponent(e)}`), new u("登录已失效，正在跳转登录页", 401, { code: "unauthorized" });
}
function f(e) {
	let t = new URLSearchParams();
	for (let [n, r] of Object.entries(e)) r != null && r !== "" && t.set(n, String(r));
	let n = t.toString();
	return n ? `?${n}` : "";
}
function p() {
	let e = globalThis.crypto?.randomUUID?.();
	return e && e.length >= 16 ? e : `team-${Date.now()}-${Math.random().toString(36).slice(2, 12)}-${Math.random().toString(36).slice(2, 10)}`;
}
var m = /* @__PURE__ */ new Set([
	400,
	403,
	404,
	409,
	410,
	422,
	429
]);
async function h(e, t = {}) {
	let n = new Headers(t.headers);
	n.set("Accept", "application/json");
	let r = await fetch(e, {
		credentials: "same-origin",
		...t,
		headers: n
	});
	(r.status === 401 || r.redirected && new URL(r.url, window.location.origin).pathname === "/login") && d();
	let i = await r.text(), a = null;
	if (i) try {
		a = l(i);
	} catch {
		throw new u(r.ok ? "服务器返回了无法识别的 Team 数据" : `请求失败（HTTP ${r.status}）`, r.status);
	}
	let o = a && typeof a == "object" ? a : null;
	if (!r.ok || !o || o.ok !== !0 || !("data" in o)) {
		let e = o && typeof o.error == "object" && o.error ? o.error : null, t = e?.message || (typeof o?.error == "string" ? o.error : "") || o?.message || `请求失败（HTTP ${r.status}）`, n = e?.code || o?.code || "";
		throw new u(t, r.status, {
			code: n,
			field: e?.field ?? null,
			retryable: e?.retryable ?? r.status >= 500,
			details: e?.details ?? null,
			requestId: String(o?.request_id || "")
		});
	}
	return o.data;
}
async function g(e, t, n, r, i) {
	let a = `turb_team_intent:${e}:${JSON.stringify({
		method: t,
		path: n,
		body: r ?? null
	})}`, o = r && "idempotency_key" in r && typeof r.idempotency_key == "string" ? r.idempotency_key.trim() : "";
	try {
		o ||= sessionStorage.getItem(a) || "";
	} catch {}
	if (!o || o.length < 16) {
		o = p();
		try {
			sessionStorage.setItem(a, o);
		} catch {}
	}
	let s = () => {
		try {
			sessionStorage.removeItem(a);
		} catch {}
	};
	try {
		let e = { "Idempotency-Key": o };
		r !== void 0 && (e["Content-Type"] = "application/json");
		let a = await h(n, {
			method: t,
			headers: e,
			...r === void 0 ? {} : { body: JSON.stringify(r) },
			signal: i
		});
		return s(), a;
	} catch (e) {
		throw e instanceof u && m.has(e.status) && s(), e;
	}
}
function _(e) {
	if (e?.aborted) throw new DOMException("名单准备已取消", "AbortError");
}
function v(e) {
	return _(e), new Promise((t, n) => {
		let r = setTimeout(() => {
			e?.removeEventListener("abort", i), t();
		}, 750), i = () => {
			clearTimeout(r), e?.removeEventListener("abort", i), n(new DOMException("名单准备已取消", "AbortError"));
		};
		e?.addEventListener("abort", i, { once: !0 });
	});
}
function y(e) {
	if (!Number.isSafeInteger(e.selection_revision) || Number(e.selection_revision) < 1 || !Number.isSafeInteger(e.target_count) || Number(e.target_count) < 0) throw new u("名单响应缺少有效的修订号或目标数量，请重新准备名单", 502, { code: "selection_response_invalid" });
	return {
		selection_id: a(e.id, "快照选择 ID"),
		selection_revision: e.selection_revision,
		matched_count: e.target_count
	};
}
function b() {
	return {
		list: (e, t) => h(`/api/teams${f(e)}`, { signal: t }),
		detail: (e, t) => h(`/api/teams/${a(e, "Team ID")}`, { signal: t }),
		createBindingProbe: (e, t) => g("binding_probe", "POST", "/api/teams/binding-probes", {
			manager_account_id: a(e.manager_account_id, "管理母号 ID"),
			...e.target_workspace_id ? { target_workspace_id: e.target_workspace_id } : {}
		}, t),
		getBindingProbe: (e, t) => h(`/api/teams/binding-probes/${a(e, "核验单 ID")}`, { signal: t }),
		createTeam: (e, t) => g(`bind:${e.workspace_id}`, "POST", "/api/teams", {
			...e,
			manager_account_id: a(e.manager_account_id, "管理母号 ID"),
			probe_id: a(e.probe_id, "核验单 ID")
		}, t),
		updateTeam: (e, t, n) => {
			let r = a(e, "Team ID");
			return g(`patch:${r}:${t.expected_revision}`, "PATCH", `/api/teams/${r}`, t, n);
		},
		deleteTeam: (e, t, n) => {
			let r = a(e, "Team ID");
			return g(`delete:${r}:${t.expected_revision}`, "DELETE", `/api/teams/${r}`, t, n);
		},
		syncTeam: (e, t) => {
			let n = a(e, "Team ID");
			return g(`sync:${n}`, "POST", `/api/teams/${n}/sync`, {}, t);
		},
		syncTeamsBulk: (e, t) => g("sync_bulk", "POST", "/api/teams/sync-bulk", { team_ids: [...new Set(e.map((e) => a(e, "Team ID")))] }, t),
		reverifyTeam: (e, t) => {
			let n = a(e, "Team ID");
			return g(`reverify:${n}`, "POST", `/api/teams/${n}/reverify`, {}, t);
		},
		listMembers: (e, t, n) => h(`/api/teams/${a(e, "Team ID")}/members${f(t)}`, { signal: n }),
		changeMemberRoles: (e, t, n) => {
			let r = a(e, "Team ID");
			return g(`member_roles:${r}`, "POST", `/api/teams/${r}/members/roles`, {
				...t,
				member_ids: [...new Set(t.member_ids.map((e) => a(e, "成员 ID")))]
			}, n);
		},
		leaveMembers: (e, t, n) => {
			let r = a(e, "Team ID");
			return g(`member_leave:${r}`, "POST", `/api/teams/${r}/members/leave`, {
				...t,
				member_ids: [...new Set(t.member_ids.map((e) => a(e, "成员 ID")))]
			}, n);
		},
		listInvitations: (e, t, n) => h(`/api/teams/${a(e, "Team ID")}/invitations${f(t)}`, { signal: n }),
		getInvitation: async (e, t, n) => (await h(`/api/teams/${a(e, "Team ID")}/invitations/${a(t, "邀请记录 ID")}`, { signal: n })).invitation,
		listCandidates: (e, t, n) => h(`/api/teams/${a(e, "Team ID")}/candidates${f(t)}`, { signal: n }),
		resolveCandidates: (e, t, n) => h(`/api/teams/${a(e, "Team ID")}/candidates/resolve`, {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({ values: [...t] }),
			signal: n
		}),
		previewJoin: (e, t, n) => h(`/api/teams/${a(e, "Team ID")}/join-preview`, {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify(t),
			signal: n
		}),
		submitJoin: (e, t, n) => {
			let r = a(e, "Team ID");
			return g(`join:${r}`, "POST", `/api/teams/${r}/join`, t, n);
		},
		inviteExternal: (e, t, n) => {
			let r = a(e, "Team ID");
			return g(`external_invite:${r}`, "POST", `/api/teams/${r}/invitations/external`, t, n);
		},
		getJoinRequest: (e, t, n = {}, r) => h(`/api/teams/${a(e, "Team ID")}/join-requests/${a(t, "入组请求 ID")}${f(n)}`, { signal: r }),
		continueInvitation: (e, t, n) => {
			let r = a(e, "Team ID"), i = a(t, "邀请记录 ID");
			return g(`inv_continue:${r}:${i}`, "POST", `/api/teams/${r}/invitations/${i}/continue`, {}, n);
		},
		retryInvitation: (e, t, n) => {
			let r = a(e, "Team ID"), i = a(t, "邀请记录 ID");
			return g(`inv_retry:${r}:${i}`, "POST", `/api/teams/${r}/invitations/${i}/retry`, {}, n);
		},
		continueInvitationsBulk: (e, t, n) => {
			let r = a(e, "Team ID"), i = [...new Set(t.map((e) => a(e, "邀请记录 ID")))];
			return g(`inv_continue_bulk:${r}`, "POST", `/api/teams/${r}/invitations/continue-bulk`, { invitation_ids: i }, n);
		},
		retryInvitationsBulk: (e, t, n) => {
			let r = a(e, "Team ID"), i = [...new Set(t.map((e) => a(e, "邀请记录 ID")))];
			return g(`inv_retry_bulk:${r}`, "POST", `/api/teams/${r}/invitations/retry-bulk`, { invitation_ids: i }, n);
		},
		freezeAccountSelection: async (e, t, n) => {
			let r = a(e, "Team ID"), i = await g(`freeze_team_join_selection:${r}`, "POST", "/api/bulk/selections", {
				operation: {
					key: "team_join",
					version: 1
				},
				source: {
					kind: "query",
					query: t
				},
				parameters: { team_id: r }
			}, n), o = a(i.id, "快照选择 ID");
			for (; i.state === "preparing";) await v(n), i = await h(`/api/bulk/selections/${o}`, { signal: n });
			if (_(n), i.state === "failed") throw new u("名单准备失败，请调整筛选条件后重试", 422, {
				code: i.error_code || "selection_preparation_failed",
				details: { selection_id: o }
			});
			if (i.state !== "ready") throw new u("名单返回了无法识别的准备状态，请重新准备名单", 502, { code: "selection_response_invalid" });
			return y(i);
		}
	};
}
var x = b();
export { o as a, n as c, t as i, b as n, l as o, x as r, a as s, u as t };
