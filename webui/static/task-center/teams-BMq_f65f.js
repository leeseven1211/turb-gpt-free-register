import { t as e } from "./client-B5R_MNgP.js";
// src/api/teams/json.ts
var t = /* @__PURE__ */ new Set([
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
]), n = /* @__PURE__ */ new Set([
	"team_ids",
	"account_ids",
	"invitation_ids",
	"member_ids",
	"task_ids",
	"run_ids"
]);
function r(e) {
	let r = [], i = 0, a = () => {
		throw SyntaxError("Team 接口响应 JSON 格式无效");
	}, o = () => {
		for (; /[\t\n\r ]/.test(e[i] || "\0");) i++;
	};
	function s() {
		let t = i;
		if (e[i++] !== "\"") return a();
		for (; i < e.length;) {
			let n = e[i++];
			if (n === "\\") i++;
			else if (n === "\"") return JSON.parse(e.slice(t, i));
		}
		return a();
	}
	function c(l = "", u = 0) {
		if (u > 256) throw SyntaxError("Team 接口响应嵌套过深");
		o();
		let d = e[i];
		if (d === "{") {
			if (i++, o(), e[i] === "}") {
				i++;
				return;
			}
			for (;;) {
				o();
				let t = s();
				o(), e[i++] !== ":" && a(), c(t, u + 1), o();
				let n = e[i++];
				if (n === "}") return;
				n !== "," && a();
			}
		}
		if (d === "[") {
			if (i++, o(), e[i] === "]") {
				i++;
				return;
			}
			let t = n.has(l) ? "team_id" : "";
			for (;;) {
				c(t, u + 1), o();
				let n = e[i++];
				if (n === "]") return;
				n !== "," && a();
			}
		}
		if (d === "\"") {
			s();
			return;
		}
		for (let t of [
			"true",
			"false",
			"null"
		]) if (e.startsWith(t, i)) {
			i += t.length;
			return;
		}
		let f = e.slice(i).match(/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/);
		if (!f) return a();
		let p = f[0], m = i;
		i += p.length, t.has(l) && /^[1-9]\d*$/.test(p) && r.push({
			start: m,
			end: i,
			text: JSON.stringify(p)
		});
	}
	c(), o(), i !== e.length && a();
	let l = "", u = 0;
	for (let t of r) l += e.slice(u, t.start) + t.text, u = t.end;
	return JSON.parse(l + e.slice(u));
}
// src/api/teams/request.ts
var i = class extends e {
	field;
	retryable;
	details;
	requestId;
	constructor(e, t, n = {}) {
		super(e, t, n.code || ""), this.name = "TeamApiError", this.field = n.field ?? null, this.retryable = !!n.retryable, this.details = Object.freeze({ ...n.details || {} }), this.requestId = n.requestId || "";
	}
};
function a() {
	let e = `${window.location.pathname}${window.location.search}${window.location.hash}`;
	throw window.location.assign(`/login?next=${encodeURIComponent(e)}`), new i("登录已失效，正在跳转登录页", 401, { code: "unauthorized" });
}
function o(e) {
	let t = new URLSearchParams();
	for (let [n, r] of Object.entries(e)) r != null && r !== "" && t.set(n, String(r));
	let n = t.toString();
	return n ? `?${n}` : "";
}
function s() {
	let e = globalThis.crypto?.randomUUID?.();
	return e && e.length >= 16 ? e : `team-${Date.now()}-${Math.random().toString(36).slice(2, 12)}-${Math.random().toString(36).slice(2, 10)}`;
}
var c = /* @__PURE__ */ new Set([
	400,
	403,
	404,
	409,
	410,
	422,
	429
]);
async function l(e, t = {}) {
	let n = new Headers(t.headers);
	n.set("Accept", "application/json");
	let o = await fetch(e, {
		credentials: "same-origin",
		...t,
		headers: n
	});
	(o.status === 401 || o.redirected && new URL(o.url, window.location.origin).pathname === "/login") && a();
	let s = await o.text(), c = null;
	if (s) try {
		c = r(s);
	} catch {
		throw new i(o.ok ? "服务器返回了无法识别的 Team 数据" : `请求失败（HTTP ${o.status}）`, o.status);
	}
	let l = c && typeof c == "object" ? c : null;
	if (!o.ok || !l || l.ok !== !0 || !("data" in l)) {
		let e = l && typeof l.error == "object" && l.error ? l.error : null, t = e?.message || (typeof l?.error == "string" ? l.error : "") || l?.message || `请求失败（HTTP ${o.status}）`, n = e?.code || l?.code || "";
		throw new i(t, o.status, {
			code: n,
			field: e?.field ?? null,
			retryable: e?.retryable ?? o.status >= 500,
			details: e?.details ?? null,
			requestId: String(l?.request_id || "")
		});
	}
	return l.data;
}
async function u(e, t, n, r, a) {
	let o = `turb_team_intent:${e}:${JSON.stringify({
		method: t,
		path: n,
		body: r ?? null
	})}`, u = r && "idempotency_key" in r && typeof r.idempotency_key == "string" ? r.idempotency_key.trim() : "";
	try {
		u ||= sessionStorage.getItem(o) || "";
	} catch {}
	if (!u || u.length < 16) {
		u = s();
		try {
			sessionStorage.setItem(o, u);
		} catch {}
	}
	let d = () => {
		try {
			sessionStorage.removeItem(o);
		} catch {}
	};
	try {
		let e = { "Idempotency-Key": u };
		r !== void 0 && (e["Content-Type"] = "application/json");
		let i = await l(n, {
			method: t,
			headers: e,
			...r === void 0 ? {} : { body: JSON.stringify(r) },
			signal: a
		});
		return d(), i;
	} catch (e) {
		throw e instanceof i && c.has(e.status) && d(), e;
	}
}
// src/api/teams/ids.ts
var d = /^[1-9]\d*$/, f = "9223372036854775807";
function p(e, t = "标识") {
	let n = typeof e == "number" && Number.isSafeInteger(e) && e > 0 ? String(e) : typeof e == "string" ? e.trim() : "";
	if (!d.test(n) || n.length > 19 || n.length === 19 && n > f) throw Error(`${t}格式无效`);
	return n;
}
function m(e) {
	return e == null || e === "" || e === 0 || e === "0" ? null : p(e);
}
// src/api/teams/queries.ts
function h() {
	return {
		list: (e, t) => l(`/api/teams${o(e)}`, { signal: t }),
		detail: (e, t) => l(`/api/teams/${p(e, "Team ID")}`, { signal: t }),
		getBindingProbe: (e, t) => l(`/api/teams/binding-probes/${p(e, "核验单 ID")}`, { signal: t }),
		listMembers: (e, t, n) => l(`/api/teams/${p(e, "Team ID")}/members${o(t)}`, { signal: n }),
		listInvitations: (e, t, n) => l(`/api/teams/${p(e, "Team ID")}/invitations${o(t)}`, { signal: n }),
		getInvitation: async (e, t, n) => (await l(`/api/teams/${p(e, "Team ID")}/invitations/${p(t, "邀请记录 ID")}`, { signal: n })).invitation,
		listCandidates: (e, t, n) => l(`/api/teams/${p(e, "Team ID")}/candidates${o(t)}`, { signal: n }),
		resolveCandidates: (e, t, n) => l(`/api/teams/${p(e, "Team ID")}/candidates/resolve`, {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({ values: [...t] }),
			signal: n
		}),
		previewJoin: (e, t, n) => l(`/api/teams/${p(e, "Team ID")}/join-preview`, {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify(t),
			signal: n
		}),
		getJoinRequest: (e, t, n = {}, r) => l(`/api/teams/${p(e, "Team ID")}/join-requests/${p(t, "入组请求 ID")}${o(n)}`, { signal: r })
	};
}
// src/api/teams/commands.ts
function g(e) {
	if (e?.aborted) throw new DOMException("名单准备已取消", "AbortError");
}
function _(e) {
	return g(e), new Promise((t, n) => {
		let r = setTimeout(() => {
			e?.removeEventListener("abort", i), t();
		}, 750), i = () => {
			clearTimeout(r), e?.removeEventListener("abort", i), n(new DOMException("名单准备已取消", "AbortError"));
		};
		e?.addEventListener("abort", i, { once: !0 });
	});
}
function v(e) {
	if (!Number.isSafeInteger(e.selection_revision) || Number(e.selection_revision) < 1 || !Number.isSafeInteger(e.target_count) || Number(e.target_count) < 0) throw new i("名单响应缺少有效的修订号或目标数量，请重新准备名单", 502, { code: "selection_response_invalid" });
	return {
		selection_id: p(e.id, "快照选择 ID"),
		selection_revision: e.selection_revision,
		matched_count: e.target_count
	};
}
function y() {
	return {
		createBindingProbe: (e, t) => u("binding_probe", "POST", "/api/teams/binding-probes", {
			manager_account_id: p(e.manager_account_id, "管理母号 ID"),
			...e.target_workspace_id ? { target_workspace_id: e.target_workspace_id } : {}
		}, t),
		createTeam: (e, t) => u(`bind:${e.workspace_id}`, "POST", "/api/teams", {
			...e,
			manager_account_id: p(e.manager_account_id, "管理母号 ID"),
			probe_id: p(e.probe_id, "核验单 ID")
		}, t),
		updateTeam: (e, t, n) => {
			let r = p(e, "Team ID");
			return u(`patch:${r}:${t.expected_revision}`, "PATCH", `/api/teams/${r}`, t, n);
		},
		deleteTeam: (e, t, n) => {
			let r = p(e, "Team ID");
			return u(`delete:${r}:${t.expected_revision}`, "DELETE", `/api/teams/${r}`, t, n);
		},
		syncTeam: (e, t) => {
			let n = p(e, "Team ID");
			return u(`sync:${n}`, "POST", `/api/teams/${n}/sync`, {}, t);
		},
		syncTeamsBulk: (e, t) => u("sync_bulk", "POST", "/api/teams/sync-bulk", { team_ids: [...new Set(e.map((e) => p(e, "Team ID")))] }, t),
		reverifyTeam: (e, t) => {
			let n = p(e, "Team ID");
			return u(`reverify:${n}`, "POST", `/api/teams/${n}/reverify`, {}, t);
		},
		changeMemberRoles: (e, t, n) => {
			let r = p(e, "Team ID");
			return u(`member_roles:${r}`, "POST", `/api/teams/${r}/members/roles`, {
				...t,
				member_ids: [...new Set(t.member_ids.map((e) => p(e, "成员 ID")))]
			}, n);
		},
		leaveMembers: (e, t, n) => {
			let r = p(e, "Team ID");
			return u(`member_leave:${r}`, "POST", `/api/teams/${r}/members/leave`, {
				...t,
				member_ids: [...new Set(t.member_ids.map((e) => p(e, "成员 ID")))]
			}, n);
		},
		removeMembers: (e, t, n) => {
			let r = p(e, "Team ID");
			return u(`member_remove:${r}`, "POST", `/api/teams/${r}/members/remove`, {
				...t,
				member_ids: [...new Set(t.member_ids.map((e) => p(e, "成员 ID")))]
			}, n);
		},
		submitJoin: (e, t, n) => {
			let r = p(e, "Team ID");
			return u(`join:${r}`, "POST", `/api/teams/${r}/join`, t, n);
		},
		inviteExternal: (e, t, n) => {
			let r = p(e, "Team ID");
			return u(`external_invite:${r}`, "POST", `/api/teams/${r}/invitations/external`, t, n);
		},
		continueInvitation: (e, t, n) => {
			let r = p(e, "Team ID"), i = p(t, "邀请记录 ID");
			return u(`inv_continue:${r}:${i}`, "POST", `/api/teams/${r}/invitations/${i}/continue`, {}, n);
		},
		retryInvitation: (e, t, n) => {
			let r = p(e, "Team ID"), i = p(t, "邀请记录 ID");
			return u(`inv_retry:${r}:${i}`, "POST", `/api/teams/${r}/invitations/${i}/retry`, {}, n);
		},
		continueInvitationsBulk: (e, t, n) => {
			let r = p(e, "Team ID"), i = [...new Set(t.map((e) => p(e, "邀请记录 ID")))];
			return u(`inv_continue_bulk:${r}`, "POST", `/api/teams/${r}/invitations/continue-bulk`, { invitation_ids: i }, n);
		},
		retryInvitationsBulk: (e, t, n) => {
			let r = p(e, "Team ID"), i = [...new Set(t.map((e) => p(e, "邀请记录 ID")))];
			return u(`inv_retry_bulk:${r}`, "POST", `/api/teams/${r}/invitations/retry-bulk`, { invitation_ids: i }, n);
		},
		freezeAccountSelection: async (e, t, n) => {
			let r = p(e, "Team ID"), a = await u(`freeze_team_join_selection:${r}`, "POST", "/api/bulk/selections", {
				operation: {
					key: "team_join",
					version: 1
				},
				source: {
					kind: "query",
					query: t
				},
				parameters: { team_id: r }
			}, n), o = p(a.id, "快照选择 ID");
			for (; a.state === "preparing";) await _(n), a = await l(`/api/bulk/selections/${o}`, { signal: n });
			if (g(n), a.state === "failed") throw new i("名单准备失败，请调整筛选条件后重试", 422, {
				code: a.error_code || "selection_preparation_failed",
				details: { selection_id: o }
			});
			if (a.state !== "ready") throw new i("名单返回了无法识别的准备状态，请重新准备名单", 502, { code: "selection_response_invalid" });
			return v(a);
		}
	};
}
// src/api/teams.ts
function b() {
	let e = h(), t = y();
	return {
		list: e.list,
		detail: e.detail,
		createBindingProbe: t.createBindingProbe,
		getBindingProbe: e.getBindingProbe,
		createTeam: t.createTeam,
		updateTeam: t.updateTeam,
		deleteTeam: t.deleteTeam,
		syncTeam: t.syncTeam,
		syncTeamsBulk: t.syncTeamsBulk,
		reverifyTeam: t.reverifyTeam,
		listMembers: e.listMembers,
		changeMemberRoles: t.changeMemberRoles,
		leaveMembers: t.leaveMembers,
		removeMembers: t.removeMembers,
		listInvitations: e.listInvitations,
		getInvitation: e.getInvitation,
		listCandidates: e.listCandidates,
		resolveCandidates: e.resolveCandidates,
		previewJoin: e.previewJoin,
		submitJoin: t.submitJoin,
		inviteExternal: t.inviteExternal,
		getJoinRequest: e.getJoinRequest,
		continueInvitation: t.continueInvitation,
		retryInvitation: t.retryInvitation,
		continueInvitationsBulk: t.continueInvitationsBulk,
		retryInvitationsBulk: t.retryInvitationsBulk,
		freezeAccountSelection: t.freezeAccountSelection
	};
}
var x = b();
export { i as a, p as i, x as n, r as o, m as r, b as t };
