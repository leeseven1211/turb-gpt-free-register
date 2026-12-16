import { $ as e, A as t, C as n, F as r, H as i, K as a, L as o, M as s, Q as c, S as l, U as u, Z as d, _ as f, a as p, at as m, c as h, d as g, et as _, f as v, ft as y, g as b, h as x, ht as S, j as C, k as w, l as T, m as E, mt as D, n as O, nt as k, o as A, q as j, s as M, st as N, ut as P, v as F, x as I, y as L } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { a as R, i as z, o as B, r as V, t as H } from "./teams-DhKWSSdx.js";
import { n as U, t as ee } from "./errorLabels-ByRHv-Dk.js";
import { t as W } from "./useNativeDialog-CEe8I01x.js";
import { n as G } from "./pagination-Zv8HJD-5.js";
import { t as te } from "./useVisibilityGate-DALiip42.js";
import { r as K, t as ne } from "./ListFilterSummary-3Ygd-SvC.js";
import { t as re } from "./ListPagination-tUD_RcyW.js";
import { t as ie } from "./ListToolbar-DcggJyU2.js";
import { t as q } from "./MobileListTools-Cp-udG4g.js";
import { n as J } from "./usePageScroll-LtKp46lw.js";
import { n as Y, t as X } from "./ColumnResizer-CQJ5BWt2.js";
import { t as ae } from "./ListResult-jCAlyfG_.js";
import { n as oe } from "./tasks-Okq28lnZ.js";
import { i as se } from "./taskIds-BlchWwUp.js";
import { a as ce, i as le, n as ue, r as de } from "./ChoiceSurface-qEdZMeq6.js";
// src/features/teams/teamBindingState.ts
var fe = [
	{
		key: "queued",
		label: "排队等待"
	},
	{
		key: "manager_auth",
		label: "母号认证"
	},
	{
		key: "workspace_discovery",
		label: "发现工作区"
	},
	{
		key: "permission_check",
		label: "核验管理权限"
	}
];
function pe(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function me(e) {
	return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
}
function he(e) {
	let t = k(""), n = k(!1), r = k(""), i = k([]), a = k(null), o = k({}), s = k(!1), c = k(""), l = k(null), u = k(!1), d = k(""), f = k(""), p = k(Date.now()), m = k(""), h = k(""), g = k(""), _ = k(!1), v = k(null), y = k(!1), b = { value: 0 }, x = E(() => e.open && e.visible), S = E(() => e.mode === "change_manager"), C = E(() => i.value.find((e) => e.id === a.value) ?? null), w = E(() => u.value || l.value?.status === "queued" || l.value?.status === "running"), T = E(() => {
		if (y.value) return !0;
		if (!l.value || !l.value.expires_at) return !1;
		let e = Date.parse(l.value.expires_at);
		return Number.isFinite(e) && e <= p.value;
	}), D = E(() => l.value?.workspaces.find((e) => e.workspace_id === f.value) ?? null), O = E(() => {
		let e = l.value;
		if (!e) return -1;
		if (e.status === "success" || e.stage === "complete") return fe.length;
		let t = fe.findIndex((t) => t.key === e.stage);
		return t >= 0 ? t : e.status === "queued" ? 0 : 1;
	}), A = E(() => {
		if (_.value || w.value || T.value || !l.value || l.value.status !== "success" || l.value.manager_account.id !== a.value) return !1;
		let t = D.value;
		return !(!t || !M(t) || S.value && !e.team);
	});
	function j(t) {
		return S.value && e.team?.manager_account.id === t.id;
	}
	function M(t) {
		return t.workspace_type === "team" && t.can_manage === !0 && (!S.value || t.workspace_id === e.team?.workspace_id);
	}
	function N(t) {
		return t.workspace_type === "team" ? t.can_manage === !0 ? S.value && t.workspace_id !== e.team?.workspace_id ? "更换母号仅核验当前工作区" : "当前工作区不可选" : "母号管理权限尚未确认" : "尚未确认是 Team 工作区";
	}
	function P(e) {
		let t = O.value;
		return l.value?.status === "success" || e < t ? { "is-done": !0 } : e === t && w.value ? { "is-current": !0 } : {};
	}
	return {
		searchQuery: t,
		accountsLoading: n,
		accountsError: r,
		accounts: i,
		selectedAccountId: a,
		localManagerTeamsByAccountId: o,
		managerAssociationsLoading: s,
		managerAssociationsError: c,
		probe: l,
		probeLoading: u,
		probeError: d,
		selectedWorkspaceId: f,
		nowMs: p,
		displayNameInput: m,
		plannedLimitInput: h,
		formError: g,
		submitting: _,
		conflictExistingTeamId: v,
		forceProbeExpired: y,
		isActiveDialog: x,
		isChangeManager: S,
		selectedAccount: C,
		isProbeRunning: w,
		isProbeExpired: T,
		selectedWorkspace: D,
		probeStageIndex: O,
		canSubmit: A,
		isCurrentManager: j,
		isWorkspaceSelectable: M,
		workspaceDisabledReason: N,
		stepClass: P,
		dialogSession: b
	};
}
// src/api/teamBindingAccounts.ts
function ge(e) {
	if (!Array.isArray(e)) return [];
	let t = [];
	for (let n of e) {
		if (!n || typeof n != "object") continue;
		let e = n, r = V(e.team_id);
		r && e.membership_state === "joined" && t.push({
			team_id: r,
			workspace_id: String(e.workspace_id || ""),
			name: typeof e.name == "string" ? e.name : null,
			display_name: e.display_name ? String(e.display_name) : null,
			role: String(e.role || "unknown"),
			membership_state: "joined",
			last_verified_at: typeof e.last_verified_at == "string" ? e.last_verified_at : null
		});
	}
	return t;
}
async function _e(e, t) {
	let n = new URLSearchParams({
		page: "1",
		page_size: "20",
		include_facets: "0",
		archived: "all"
	}), r = e.trim();
	r && n.set("q", r);
	let i = await fetch(`/api/accounts?${n.toString()}`, {
		credentials: "same-origin",
		headers: { Accept: "application/json" },
		signal: t
	});
	if (i.status === 401 || i.redirected && new URL(i.url, window.location.origin).pathname === "/login") {
		let e = `${window.location.pathname}${window.location.search}${window.location.hash}`;
		window.location.assign(`/login?next=${encodeURIComponent(e)}`);
	} else return {
		response: i,
		rawText: await i.text()
	};
}
function ve({ response: e, rawText: t }) {
	let n = t ? B(t) : null;
	if (!e.ok || !n || n.ok === !1 || !Array.isArray(n.items)) {
		let t = n && typeof n.error == "string" && n.error || n && typeof n.message == "string" && n.message || `加载本地账号失败（HTTP ${e.status}）`;
		throw Error(t);
	}
	let r = [];
	for (let e of n.items) {
		if (!e || typeof e != "object") continue;
		let t = e, n = V(t.id);
		n && r.push({
			id: n,
			email: String(t.email || `账号 #${n}`),
			archived: !!t.archived,
			account_status: String(t.account_status || "未知状态"),
			team_memberships: ge(t.team_memberships)
		});
	}
	return r;
}
// src/features/teams/useTeamBindingAccounts.ts
function ye(e) {
	let { isActiveDialog: t, searchQuery: n, accountsLoading: r, accountsError: i, accounts: a, selectedAccountId: o, isCurrentManager: s } = e, c = null, l = null;
	function u() {
		l !== null && (window.clearTimeout(l), l = null);
	}
	function d() {
		u(), c &&= (c.abort(), null);
	}
	async function f() {
		if (!t.value) return;
		d();
		let e = new AbortController();
		c = e, r.value = !0, i.value = "";
		try {
			let r = await _e(n.value, e.signal);
			if (!r || e.signal.aborted || c !== e || !t.value) return;
			let i = ve(r);
			a.value = i, !o.value && i.length === 1 && !s(i[0]) && (o.value = i[0].id);
		} catch (t) {
			if (pe(t) || e.signal.aborted || c !== e) return;
			i.value = t instanceof Error ? t.message : "加载账号列表失败";
		} finally {
			c === e && (c = null, r.value = !1);
		}
	}
	function p() {
		l !== null && window.clearTimeout(l), l = window.setTimeout(() => {
			l = null, f();
		}, 260);
	}
	function m() {
		n.value = "", f();
	}
	return {
		fetchAccounts: f,
		scheduleSearch: p,
		clearSearch: m,
		abortSearch: d,
		clearSearchTimer: u,
		hasSearchController: () => c !== null
	};
}
// src/api/teams/workspaceQueries.ts
function be({ page_size: e, facets: t, ...n }) {
	if (!t) return {
		...n,
		pageSize: e,
		facets: t
	};
	let { last_sync_status: r, ...i } = t, a = Object.hasOwn(t, "last_sync_status") ? {
		...i,
		lastSyncStatus: r
	} : i;
	return {
		...n,
		pageSize: e,
		facets: a
	};
}
async function xe(e, t, n, r) {
	let { q: i, role: a, lastSyncStatus: o } = t.filters;
	return be(await e.list({
		page_size: t.pageSize,
		include_facets: n ? "1" : "0",
		...i ? { q: i } : {},
		...a ? { role: a } : {},
		...o ? { last_sync_status: o } : {},
		page: t.page
	}, r));
}
async function Se(e, t, n) {
	return be(await e.list({
		page: t.page,
		page_size: t.pageSize,
		include_facets: "0"
	}, n));
}
// src/features/teams/useTeamManagerAssociations.ts
function Ce(e, t) {
	let { isActiveDialog: n, dialogSession: r, localManagerTeamsByAccountId: i, managerAssociationsLoading: a, managerAssociationsError: o } = t, s = null, c = !1;
	function l() {
		s?.abort(), s = null, a.value = !1;
	}
	async function u() {
		if (!n.value || c || s) return;
		let t = new AbortController(), l = r.value;
		s = t, a.value = !0, o.value = "";
		let u = () => l === r.value && s === t && n.value && !t.signal.aborted;
		try {
			let n = /* @__PURE__ */ new Map(), r = 1;
			for (;;) {
				let i = await Se(e.api, {
					page: r,
					pageSize: 100
				}, t.signal);
				if (!u()) return;
				for (let e of i.items) n.set(e.id, e);
				if (r * i.pageSize >= i.total) break;
				++r;
			}
			let a = {};
			for (let e of n.values()) (a[e.manager_account.id] ??= []).push(e);
			i.value = a, c = !0;
		} catch (e) {
			if (!u()) return;
			o.value = e instanceof Error ? e.message : "读取本地关联失败";
		} finally {
			u() && (s = null, a.value = !1);
		}
	}
	function d() {
		i.value = {}, c = !1, o.value = "";
	}
	return {
		abortManagerAssociations: l,
		fetchManagerAssociations: u,
		resetManagerAssociations: d
	};
}
// src/features/teams/contracts.ts
function we(e) {
	return e.membership_state === "joined" && !!e.remote_user_id;
}
function Te(e, t) {
	return e.membership_state === "left" ? "成员已退出，可在任务中心查看结果或重试" : e.membership_state === "joined" ? e.account ? t && e.account.id === t ? "请先更换管理母号，再退出当前管理母号" : e.remote_user_id ? "" : "缺少远端用户标识，请先同步核验" : "外部账号未关联本地账号，无法执行退出" : "成员关系待确认，请先同步核验";
}
function Ee(e, t, n, r) {
	return e.membership_state === "left" ? "成员已移出，可在任务中心查看结果" : e.membership_state === "joined" ? t && e.account?.id === t || r && e.email?.trim().toLowerCase() === r.trim().toLowerCase() ? "请先更换管理母号，再移出当前管理母号" : e.remote_user_id ? n === "admin" && e.role !== "member" ? "管理母号为管理员，只能移出普通成员" : n && !["owner", "admin"].includes(n) ? "管理母号权限待核验，请先重新核验权限" : "" : "缺少远端用户标识，请先同步核验" : "成员关系待确认，请先同步核验";
}
// src/features/teams/statusReasonLabels.ts
var De = Object.freeze({
	probe_expired: "核验结果已过期",
	probe_not_found: "核验记录不存在",
	team_workspace_unavailable: "工作区暂不可用",
	team_workspace_mismatch: "工作区身份不符",
	team_workspace_deactivated: "工作区已停用",
	manager_permission_unconfirmed: "管理权限待核验",
	team_permission_denied: "母号无管理权限",
	team_already_bound: "工作区已绑定",
	team_auth_required: "账号登录待完成",
	revision_conflict: "工作区状态已变",
	team_limit_required: "需先设本地上限",
	team_invite_rate_limited: "发送邀请被限流",
	team_invite_rejected: "邀请被远端拒绝",
	team_invitation_revoked: "邀请已被撤回",
	team_invitation_expired: "邀请已过期",
	missing_auth_materials: "缺少认证材料",
	account_identity_changed: "账号身份已变化",
	account_unavailable: "账号不可用",
	account_not_found: "账号不存在",
	already_in_another_team: "已归属其他Team",
	already_member: "已是本组成员",
	team_member_unconfirmed: "成员关系待确认",
	team_save_failed: "本地保存失败",
	team_execution_lost: "执行租约已失效",
	team_store_unavailable: "团队存储不可用",
	waiting_account: "等待账号空闲",
	waiting_child: "等待执行步骤",
	waiting_sync: "等待完整同步",
	waiting_capacity: "等待可用名额",
	waiting_remote: "等待远端回执",
	waiting_external_acceptance: "等待对方接受邀请",
	external_invite_only: "仅发送邀请，由对方接受",
	account_managed: "邮箱已关联本系统账号",
	same_team_active: "本组已有活跃执行",
	team_active_tasks: "工作区仍有活跃任务，稍后删除",
	no_eligible_targets: "没有可处理目标",
	selection_expired: "固定名单已过期",
	selection_consumed: "固定名单已使用"
});
function Z(e, t) {
	let n = String(e || t?.code || "").trim();
	return De[n] || (n ? ee({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function Oe(e) {
	return {
		available: "工作区可用",
		deactivated: "工作区已停用",
		unavailable: "工作区不可用",
		unknown: "可用性待核验"
	}[e || "unknown"] || "可用性待核验";
}
function ke(e) {
	return e === "available" ? "success" : e === "deactivated" ? "danger" : e === "unavailable" ? "warning" : "neutral";
}
function Ae(e) {
	let t = e.availability;
	return t?.message?.trim() || (t?.reason_code ? Z(t.reason_code) : "");
}
function je(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? Z(t.code) : "") || Ae(e) || "同步任务未返回失败原因，请查看最近同步任务";
}
// src/features/teams/invitationPresentation.ts
var Me = Object.freeze({
	joined: "已加入",
	left: "已退出",
	unconfirmed: "待确认"
});
function Ne(e) {
	return Me[e || "unconfirmed"] || "待确认";
}
function Pe(e) {
	return e === "joined" ? "success" : e === "left" ? "danger" : "warning";
}
var Fe = Object.freeze({
	not_sent: "未发邀请",
	pending: "待接受邀请",
	accepted: "邀请已接受",
	revoked: "邀请已撤回",
	expired: "邀请已过期",
	unconfirmed: "邀请待确认"
});
function Ie(e) {
	return Fe[e || "unconfirmed"] || "邀请待确认";
}
var Le = Object.freeze({
	none: "未执行",
	queued: "排队中",
	running: "执行中",
	waiting: "等待中",
	cancelling: "正在取消",
	settling: "正在结算",
	stopping: "正在停止",
	success: "已完成",
	partial_success: "部分成功",
	failed: "执行失败",
	stopped: "已停止",
	cancelled: "已取消",
	interrupted: "执行中断",
	deactivated: "账号已停用",
	unsupported: "暂不支持"
}), Re = /* @__PURE__ */ new Set([
	"queued",
	"running",
	"waiting",
	"cancelling",
	"settling",
	"stopping"
]);
function ze(e) {
	return Le[e || "none"] || "状态待核对";
}
function Be(e) {
	return e === "success" ? "success" : Re.has(e || "") ? "active" : e === "failed" || e === "deactivated" ? "danger" : e === "partial_success" || e === "interrupted" || e === "unsupported" ? "warning" : "neutral";
}
var Ve = Object.freeze({
	queued: "排队等待",
	manager_verify: "核验母号权限",
	state_check: "核对业务事实",
	invite: "发送邀请",
	member_auth: "认证成员账号",
	accept: "接受邀请",
	member_verify: "核验成员关系",
	persist: "保存认证上下文",
	complete: "执行结束"
});
function He(e) {
	return e ? Ve[e] || e : "尚无活跃阶段";
}
function Ue(e) {
	return {
		primary: Ie(e.invitation_state),
		secondary: `成员：${Ne(e.membership_state)}`,
		tone: e.membership_state === "joined" ? "success" : e.invitation_state === "pending" ? "active" : e.invitation_state === "revoked" || e.invitation_state === "expired" ? "danger" : "neutral"
	};
}
function We(e) {
	return e.invite_only === !0 || e.account === null;
}
function Ge(e) {
	let t = e.latest_execution;
	return {
		primary: (We(e) ? {
			queued: "排队发送邀请",
			running: "正在发送邀请",
			waiting: "等待发送邀请"
		}[t.status] : void 0) || ze(t.status),
		secondary: [He(t.stage), t.waiting_reason_code ? Z(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: Be(t.status)
	};
}
function Ke(e) {
	let t = e.latest_execution, n = t.error_info;
	return n ? {
		label: Z(n.code, n),
		secondary: n.code,
		detail: n.message,
		tone: "danger"
	} : t.waiting_reason_code ? {
		label: Z(t.waiting_reason_code),
		secondary: "等待处理",
		detail: "",
		tone: "warning"
	} : e.membership_state === "joined" ? {
		label: "已确认入组",
		secondary: "",
		detail: "",
		tone: "success"
	} : Re.has(t.status) ? {
		label: We(e) ? "正在发送邀请" : "正在处理加入",
		secondary: "",
		detail: "",
		tone: "active"
	} : We(e) && e.invitation_state === "pending" ? {
		label: "等待对方接受",
		secondary: "由对方自行接受邀请",
		detail: "",
		tone: "warning"
	} : {
		label: e.invitation_state === "pending" ? "待接受邀请" : "—",
		secondary: e.invitation_state === "pending" ? "可继续加入" : "",
		detail: "",
		tone: e.invitation_state === "pending" ? "warning" : "neutral"
	};
}
Object.freeze({
	new: {
		label: "可提交加入",
		tone: "success"
	},
	resume_invite: {
		label: "续接已有邀请",
		tone: "active"
	},
	already_member: {
		label: "已是本组成员",
		tone: "neutral"
	},
	same_team_active: {
		label: "复用活跃执行",
		tone: "active"
	},
	another_team: {
		label: "已属其他Team",
		tone: "warning"
	},
	missing_auth: {
		label: "缺认证材料",
		tone: "danger"
	},
	unavailable: {
		label: "账号不可用",
		tone: "danger"
	}
});
// src/features/teams/statusLabels.ts
function qe(e) {
	return e.display_name || e.name || e.workspace_id;
}
function Je(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var Ye = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function Q(e) {
	return Ye[e] || "待核验";
}
function Xe(e) {
	return e === "owner" ? "active" : e === "admin" ? "success" : e === "unknown" ? "warning" : "neutral";
}
var Ze = Object.freeze({
	never: "未同步",
	queued: "排队同步",
	running: "同步中",
	success: "已同步",
	partial_success: "部分同步",
	failed: "同步失败",
	interrupted: "同步中断"
});
function Qe(e) {
	return Ze[e || "never"] || "待同步";
}
function $e(e) {
	return e === "success" ? "success" : e === "queued" || e === "running" ? "active" : e === "failed" ? "danger" : e === "partial_success" || e === "interrupted" ? "warning" : "neutral";
}
Object.freeze([
	{
		key: "queued",
		label: "排队等待"
	},
	{
		key: "manager_auth",
		label: "母号认证"
	},
	{
		key: "workspace_discovery",
		label: "发现工作区"
	},
	{
		key: "permission_check",
		label: "核验管理权限"
	}
]);
var et = Object.freeze({
	purchased_seats: "已购席位",
	planned_member_limit: "本地计划上限",
	unavailable: "席位待确认"
});
function tt(e) {
	return et[e || "unavailable"] || "席位待确认";
}
function $(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function nt(e) {
	let t = Je(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function rt(e) {
	let t = 0;
	for (let n of String(e || "team")) t = (t << 5) - t + n.charCodeAt(0) | 0;
	return [
		226,
		202,
		168,
		258,
		190,
		240,
		152,
		28
	][Math.abs(t) % 8];
}
function it(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function at(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/useTeamBindingProbe.ts
function ot(e, t) {
	let { isActiveDialog: n, isChangeManager: r, selectedAccountId: i, probe: a, probeLoading: o, probeError: s, selectedWorkspaceId: c, nowMs: l, isProbeRunning: u, isProbeExpired: d, isWorkspaceSelectable: f, submitting: p, formError: m, conflictExistingTeamId: h, forceProbeExpired: g } = t, _ = null, v = null, y = null;
	function b() {
		y !== null && (window.clearInterval(y), y = null);
	}
	function x() {
		v !== null && (window.clearTimeout(v), v = null), b();
	}
	function S() {
		v !== null && (window.clearTimeout(v), v = null), _ &&= (_.abort(), null), o.value = !1;
	}
	function C(e) {
		u.value || p.value || (i.value !== e && (S(), b(), a.value = null, s.value = "", c.value = "", g.value = !1), i.value = e, m.value = "", h.value = null);
	}
	function w(e) {
		let t = e.workspaces || [];
		if (r.value) {
			let e = t.find((e) => f(e));
			c.value = e?.workspace_id ?? "";
			return;
		}
		if (e.suggested_workspace_id && t.some((t) => t.workspace_id === e.suggested_workspace_id && f(t))) {
			c.value = e.suggested_workspace_id;
			return;
		}
		let n = t.filter(f);
		c.value = n.length === 1 ? n[0].workspace_id : "";
	}
	function T() {
		y === null && (y = window.setInterval(() => {
			l.value = Date.now();
		}, 5e3));
	}
	async function E(t, r) {
		if (n.value && !r.signal.aborted) try {
			let i = await e.api.getBindingProbe(t, r.signal);
			if (r.signal.aborted || !n.value) return;
			if (a.value = i, l.value = Date.now(), i.status === "queued" || i.status === "running") {
				v = window.setTimeout(() => {
					v = null, E(t, r);
				}, 1500);
				return;
			}
			o.value = !1, i.status === "success" ? (w(i), T()) : (i.status === "failed" || i.status === "interrupted" || i.status === "cancelled") && (s.value = i.error_info?.message || Z(i.error_info?.code) || "工作区核验失败");
		} catch (e) {
			if (pe(e) || r.signal.aborted) return;
			o.value = !1, s.value = e instanceof R || e instanceof Error ? e.message : "轮询探测状态失败";
		}
	}
	async function D(t) {
		let l = t ?? i.value;
		if (!l || p.value) return;
		i.value = l, S();
		let u = new AbortController();
		_ = u, o.value = !0, s.value = "", m.value = "", h.value = null, g.value = !1, c.value = "", a.value = null;
		try {
			let t = await e.api.createBindingProbe({
				manager_account_id: z(l, "管理母号 ID"),
				...r.value && e.team ? { target_workspace_id: e.team.workspace_id } : {}
			}, u.signal);
			if (u.signal.aborted || !n.value) return;
			await E(t.probe_id, u);
		} catch (e) {
			if (pe(e) || u.signal.aborted) return;
			o.value = !1, s.value = e instanceof R || e instanceof Error ? e.message : "发起绑定探测失败";
		}
	}
	function O(e) {
		!f(e) || p.value || d.value || (c.value = e.workspace_id, m.value = "", h.value = null);
	}
	function k() {
		if (a.value?.status === "queued" || a.value?.status === "running") {
			let e = new AbortController();
			_ = e, o.value = !0, E(a.value.id, e);
		} else a.value?.status === "success" && (l.value = Date.now(), T());
	}
	return {
		abortProbePolling: S,
		clearProbeTimers: x,
		selectAccount: C,
		startProbe: D,
		selectWorkspace: O,
		resumeProbe: k
	};
}
// src/features/teams/useTeamBindingSubmit.ts
function st(e, t, n) {
	let { isActiveDialog: r, isChangeManager: i, canSubmit: a, probe: o, selectedWorkspace: s, dialogSession: c, formError: l, conflictExistingTeamId: u, displayNameInput: d, plannedLimitInput: f, submitting: p, forceProbeExpired: m } = t;
	function h() {
		let e = f.value.trim();
		if (!e) return {
			ok: !0,
			value: null
		};
		if (!/^[1-9]\d*$/.test(e)) return {
			ok: !1,
			message: "本地计划人数上限必须为大于 0 的整数，或留空不设上限"
		};
		let t = Number(e);
		return !Number.isSafeInteger(t) || t <= 0 ? {
			ok: !1,
			message: "本地计划人数上限数值超出有效范围"
		} : {
			ok: !0,
			value: t
		};
	}
	async function g() {
		if (!r.value || !a.value || !o.value || !s.value) return;
		let t = c.value, f = () => t === c.value && e.open, g = o.value, _ = s.value, v = e.team;
		if (l.value = "", u.value = null, !i.value) {
			let t = d.value.trim();
			if (t.length > 120) {
				l.value = "本地显示别名不能超过 120 个字符";
				return;
			}
			let r = h();
			if (!r.ok) {
				l.value = r.message;
				return;
			}
			p.value = !0;
			try {
				let i = await e.api.createTeam({
					manager_account_id: g.manager_account.id,
					workspace_id: _.workspace_id,
					probe_id: g.id,
					probe_revision: g.revision,
					display_name: t || null,
					planned_member_limit: r.value
				});
				if (!f()) return;
				n("notify", "工作区绑定成功，正在后台同步成员快照"), n("bound", i.team), n("close");
			} catch (e) {
				if (!f()) return;
				if (e instanceof R) {
					if (e.code === "team_probe_expired" || e.code === "probe_expired") {
						m.value = !0, l.value = "核验结果已过期，请重新探测后再提交";
						return;
					}
					if (e.code === "team_already_bound") {
						let t = V(e.details.existing_team_id);
						u.value = t, l.value = e.message || "该工作区已在本地绑定，可直接打开已有 Team";
						return;
					}
					l.value = e.message || Z(e.code);
				} else l.value = e instanceof Error ? e.message : "绑定工作区失败";
			} finally {
				f() && (p.value = !1);
			}
		} else if (v) {
			p.value = !0;
			try {
				let t = await e.api.updateTeam(v.id, {
					expected_revision: v.revision,
					manager_account_id: g.manager_account.id,
					probe_id: g.id,
					probe_revision: g.revision
				});
				if (!f()) return;
				n("notify", "管理母号已更换"), n("managerUpdated", t.team), n("close");
			} catch (e) {
				if (!f()) return;
				if (e instanceof R) {
					if (e.code === "team_probe_expired" || e.code === "probe_expired") {
						m.value = !0, l.value = "核验结果已过期，请重新探测后再提交";
						return;
					}
					l.value = e.message || Z(e.code);
				} else l.value = e instanceof Error ? e.message : "更换管理母号失败";
			} finally {
				f() && (p.value = !1);
			}
		}
	}
	return { submit: g };
}
// src/features/teams/useTeamBinding.ts
function ct(e, t) {
	let n = he(e), { searchQuery: r, accountsLoading: i, accountsError: a, accounts: o, selectedAccountId: s, probe: c, probeError: l, selectedWorkspaceId: d, displayNameInput: f, plannedLimitInput: p, formError: m, conflictExistingTeamId: h, forceProbeExpired: g, nowMs: _, submitting: v, dialogSession: y, isActiveDialog: b } = n, x = ye(n), { abortSearch: S, fetchAccounts: w, clearSearchTimer: T, hasSearchController: E } = x, { abortManagerAssociations: D, fetchManagerAssociations: O, resetManagerAssociations: k } = Ce(e, n), A = ot(e, n), { abortProbePolling: j, clearProbeTimers: M, resumeProbe: N } = A, { submit: P } = st(e, n, t);
	function F() {
		M(), T();
	}
	function I() {
		S(), j(), D(), F(), r.value = "", i.value = !1, a.value = "", o.value = [], k(), s.value = null, c.value = null, l.value = "", d.value = "", f.value = "", p.value = "", m.value = "", h.value = null, g.value = !1, _.value = Date.now();
	}
	function L() {
		v.value || (S(), j(), D(), t("close"));
	}
	return u([
		() => e.open,
		() => e.mode,
		() => e.team?.id,
		() => e.team?.workspace_id
	], () => {
		++y.value, v.value = !1, I(), b.value && (w(), O());
	}, {
		immediate: !0,
		flush: "sync"
	}), u(b, (e) => {
		e ? (E() || w(), O(), N()) : (S(), j(), D(), F());
	}, { flush: "sync" }), C(() => {
		++y.value, S(), j(), D(), F();
	}), {
		...n,
		...x,
		...A,
		fetchManagerAssociations: O,
		submit: P,
		requestClose: L
	};
}
// src/features/teams/TeamBindingAccountsPanel.vue?vue&type=script&setup=true&lang.ts
var lt = { class: "tm-field" }, ut = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, dt = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, ft = ["disabled"], pt = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, mt = { class: "tm-banner__copy" }, ht = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, gt = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, _t = { class: "tm-banner__copy" }, vt = ["aria-busy"], yt = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, bt = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, xt = ["onClick"], St = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Ct = [
	"checked",
	"aria-label",
	"onChange"
], wt = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, Tt = { class: "tm-cell-primary" }, Et = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Dt = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Ot = { class: "tm-badge tm-badge--neutral" }, kt = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, At = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, jt = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Mt = ["disabled", "onClick"], Nt = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, Pt = { class: "tm-field__hint" }, Ft = ["disabled"], It = /* @__PURE__ */ n({
	__name: "TeamBindingAccountsPanel",
	props: {
		searchQuery: {},
		submitting: { type: Boolean },
		accountsError: {},
		managerAssociationsLoading: { type: Boolean },
		managerAssociationsError: {},
		accountsLoading: { type: Boolean },
		accounts: {},
		selectedAccountId: {},
		localManagerTeamsByAccountId: {},
		isProbeRunning: { type: Boolean },
		selectedAccount: {},
		isCurrentManager: { type: Function },
		teamRoleLabel: { type: Function }
	},
	emits: [
		"update:searchQuery",
		"scheduleSearch",
		"fetchAccounts",
		"clearSearch",
		"fetchManagerAssociations",
		"selectAccount",
		"startProbe"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, a = E({
			get: () => n.searchQuery,
			set: (e) => i("update:searchQuery", e)
		});
		return (t, n) => (r(), F("section", lt, [
			x("div", ut, [n[8] ||= x("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), x("div", dt, [
				n[7] ||= x("svg", {
					class: "tm-search-box__icon",
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [x("circle", {
					cx: "11",
					cy: "11",
					r: "7"
				}), x("path", { d: "m20 20-3.5-3.5" })], -1),
				j(x("input", {
					"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
					type: "search",
					placeholder: "搜索账号邮箱或 #ID…",
					"aria-label": "搜索管理母号",
					disabled: e.submitting,
					onInput: n[1] ||= (e) => i("scheduleSearch"),
					onKeydown: n[2] ||= h(T((e) => i("fetchAccounts"), ["prevent"]), ["enter"])
				}, null, 40, ft), [[A, a.value]]),
				a.value ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-search-box__clear",
					"aria-label": "清空搜索",
					onClick: n[3] ||= (e) => i("clearSearch")
				}, " × ")) : f("", !0)
			])]),
			e.accountsError ? (r(), F("div", pt, [x("div", mt, S(e.accountsError), 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[4] ||= (e) => i("fetchAccounts")
			}, "重试")])) : f("", !0),
			e.managerAssociationsLoading ? (r(), F("div", ht, " 正在读取本地管理母号关联… ")) : f("", !0),
			e.managerAssociationsError ? (r(), F("div", gt, [x("div", _t, " 读取本地管理母号关联失败：" + S(e.managerAssociationsError) + "，暂未取得完整关联。 ", 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[5] ||= (e) => i("fetchManagerAssociations")
			}, " 重试关联读取 ")])) : f("", !0),
			x("div", {
				class: "tm-candidate-list",
				style: { "max-height": "210px" },
				"aria-busy": e.accountsLoading
			}, [e.accountsLoading && !e.accounts.length ? (r(), F("div", yt, " 正在搜索本地账号… ")) : e.accounts.length ? f("", !0) : (r(), F("div", bt, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (r(!0), F(g, null, o(e.accounts, (t) => (r(), F("div", {
				key: t.id,
				class: y(["tm-candidate-row", { "is-selected": e.selectedAccountId === t.id }]),
				style: { cursor: "pointer" },
				onClick: (e) => i("selectAccount", t.id)
			}, [x("div", St, [x("input", {
				type: "radio",
				name: "tm_bind_manager_account",
				checked: e.selectedAccountId === t.id,
				"aria-label": `选择母号 ${t.email}`,
				onChange: (e) => i("selectAccount", t.id)
			}, null, 40, Ct), x("div", wt, [
				x("div", Tt, [
					x("span", null, S(t.email), 1),
					x("span", Et, "#" + S(t.id), 1),
					t.archived ? (r(), F("span", Dt, "已归档")) : f("", !0),
					x("span", Ot, S(t.account_status), 1),
					e.isCurrentManager(t) ? (r(), F("span", kt, "当前母号")) : f("", !0)
				]),
				e.localManagerTeamsByAccountId[t.id]?.length ? (r(), F("div", At, [n[9] ||= x("span", null, "本地管理母号：", -1), (r(!0), F(g, null, o(e.localManagerTeamsByAccountId[t.id], (e) => (r(), F("span", {
					key: e.id,
					class: "acc-team-pill"
				}, S(e.display_name || e.name || e.workspace_id), 1))), 128))])) : f("", !0),
				t.team_memberships.length ? (r(), F("div", jt, [n[10] ||= x("span", null, "已关联 Team：", -1), (r(!0), F(g, null, o(t.team_memberships, (t) => (r(), F("span", {
					key: `${t.team_id}:${t.workspace_id}`,
					class: "acc-team-pill"
				}, S(t.display_name || t.name || `Team #${t.team_id}`) + " · " + S(e.teamRoleLabel(t.role)), 1))), 128))])) : f("", !0)
			])]), x("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: T((e) => i("startProbe", t.id), ["stop"])
			}, S(e.isProbeRunning && e.selectedAccountId === t.id ? "探测中…" : "探测并核验工作区"), 9, Mt)], 10, xt))), 128))], 8, vt),
			e.selectedAccount ? (r(), F("div", Nt, [x("span", Pt, [
				n[11] ||= I(" 已选账号：", -1),
				x("strong", null, S(e.selectedAccount.email), 1),
				I("（#" + S(e.selectedAccount.id) + "） ", 1)
			]), x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: n[6] ||= (e) => i("startProbe")
			}, S(e.isProbeRunning ? "正在探测工作区…" : "探测并核验工作区"), 9, Ft)])) : f("", !0)
		]));
	}
}), Lt = {
	key: 0,
	class: "tm-field"
}, Rt = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, zt = { class: "tm-probe-step__dot" }, Bt = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Vt = { class: "tm-banner__copy" }, Ht = ["disabled"], Ut = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Wt = ["disabled"], Gt = /* @__PURE__ */ n({
	__name: "TeamBindingProbePanel",
	props: {
		probe: {},
		probeLoading: { type: Boolean },
		probeError: {},
		probeStageSteps: {},
		stepClass: { type: Function },
		selectedAccountId: {},
		isProbeRunning: { type: Boolean },
		submitting: { type: Boolean },
		isProbeExpired: { type: Boolean }
	},
	emits: ["startProbe"],
	setup(e, { emit: t }) {
		let n = t;
		return (t, i) => (r(), F(g, null, [e.probe || e.probeLoading || e.probeError ? (r(), F("section", Lt, [
			i[2] ||= x("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
			x("div", Rt, [(r(!0), F(g, null, o(e.probeStageSteps, (t, n) => (r(), F("div", {
				key: t.key,
				class: y(["tm-probe-step", e.stepClass(n)])
			}, [x("span", zt, S(e.stepClass(n)["is-done"] ? "✓" : n + 1), 1), x("span", null, S(t.label), 1)], 2))), 128))]),
			e.probeError ? (r(), F("div", Bt, [x("div", Vt, [x("span", null, S(e.probeError), 1)]), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
				onClick: i[0] ||= (e) => n("startProbe")
			}, " 重新探测 ", 8, Ht)])) : f("", !0)
		])) : f("", !0), e.probe && e.probe.status === "success" && e.isProbeExpired ? (r(), F("div", Ut, [i[3] ||= x("div", { class: "tm-banner__copy" }, [x("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), x("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
			onClick: i[1] ||= (e) => n("startProbe")
		}, " 重新探测 ", 8, Wt)])) : f("", !0)], 64));
	}
}), Kt = {
	key: 0,
	class: "tm-field"
}, qt = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, Jt = { class: "tm-field__hint" }, Yt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Xt = {
	key: 1,
	class: "tm-workspace-list"
}, Zt = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], Qt = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, $t = [
	"checked",
	"disabled",
	"onChange"
], en = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, tn = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, nn = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, rn = { class: "tm-plan-tag" }, an = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, on = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, sn = /* @__PURE__ */ n({
	__name: "TeamBindingWorkspacePicker",
	props: {
		probe: {},
		selectedWorkspaceId: {},
		isProbeExpired: { type: Boolean },
		submitting: { type: Boolean },
		isWorkspaceSelectable: { type: Function },
		formatWorkspaceSeats: { type: Function },
		workspaceDisabledReason: { type: Function },
		teamRoleLabel: { type: Function },
		teamRoleTone: { type: Function }
	},
	emits: ["selectWorkspace"],
	setup(e, { emit: t }) {
		let n = t;
		return (t, i) => e.probe && e.probe.status === "success" ? (r(), F("section", Kt, [x("div", qt, [i[0] ||= x("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), x("span", Jt, " 核验账号：" + S(e.probe.manager_account.email || `#${e.probe.manager_account.id}`), 1)]), e.probe.workspaces.length ? (r(), F("div", Xt, [(r(!0), F(g, null, o(e.probe.workspaces, (t) => (r(), F("div", {
			key: t.workspace_id,
			class: y(["tm-workspace-option", {
				"is-selected": e.selectedWorkspaceId === t.workspace_id,
				"is-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired
			}]),
			role: "radio",
			"aria-checked": e.selectedWorkspaceId === t.workspace_id,
			"aria-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired,
			onClick: (e) => n("selectWorkspace", t)
		}, [x("div", Qt, [x("input", {
			type: "radio",
			name: "tm_probe_workspace",
			checked: e.selectedWorkspaceId === t.workspace_id,
			disabled: !e.isWorkspaceSelectable(t) || e.isProbeExpired || e.submitting,
			style: { "margin-top": "3px" },
			onChange: (e) => n("selectWorkspace", t)
		}, null, 40, $t), x("div", en, [
			x("div", tn, [
				x("span", null, S(t.name || t.workspace_id), 1),
				x("span", nn, S(t.workspace_id), 1),
				x("span", rn, S(t.workspace_type === "team" ? "Team" : t.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
				x("span", { class: y(["tm-badge", `tm-badge--${e.teamRoleTone(t.role)}`]) }, S(e.teamRoleLabel(t.role)), 3),
				x("span", { class: y(["tm-badge", t.can_manage === !0 ? "tm-badge--success" : t.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, S(t.can_manage === !0 ? "可管理" : t.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
			]),
			x("div", an, [x("span", null, S(e.formatWorkspaceSeats(t.purchased_seats)), 1)]),
			e.isWorkspaceSelectable(t) ? f("", !0) : (r(), F("div", on, " 不可选原因：" + S(e.workspaceDisabledReason(t)), 1))
		])])], 10, Zt))), 128))])) : (r(), F("div", Yt, [...i[1] ||= [x("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : f("", !0);
	}
}), cn = {
	key: 0,
	class: "tm-field"
}, ln = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, un = { class: "tm-form-grid" }, dn = { class: "tm-field" }, fn = ["placeholder", "disabled"], pn = { class: "tm-field" }, mn = ["disabled"], hn = /* @__PURE__ */ n({
	__name: "TeamBindingOptions",
	props: {
		isChangeManager: { type: Boolean },
		probe: {},
		selectedWorkspace: {},
		displayNameInput: {},
		plannedLimitInput: {},
		submitting: { type: Boolean }
	},
	emits: ["update:displayNameInput", "update:plannedLimitInput"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = E({
			get: () => n.displayNameInput,
			set: (e) => i("update:displayNameInput", e)
		}), o = E({
			get: () => n.plannedLimitInput,
			set: (e) => i("update:plannedLimitInput", e)
		});
		return (t, n) => !e.isChangeManager && e.probe && e.probe.status === "success" && e.selectedWorkspace ? (r(), F("section", cn, [
			n[7] ||= x("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
			e.selectedWorkspace.purchased_seats === null ? (r(), F("div", ln, [...n[2] ||= [x("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : f("", !0),
			x("div", un, [x("label", dn, [
				n[3] ||= x("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
				j(x("input", {
					"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.selectedWorkspace.name || "留空则使用远端工作区名称",
					disabled: e.submitting
				}, null, 8, fn), [[A, a.value]]),
				n[4] ||= x("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
			]), x("label", pn, [
				n[5] ||= x("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				j(x("input", {
					"onUpdate:modelValue": n[1] ||= (e) => o.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "正整数（含母号），留空不设上限",
					disabled: e.submitting
				}, null, 8, mn), [[A, o.value]]),
				n[6] ||= x("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
			])])
		])) : f("", !0);
	}
}), gn = ["aria-busy"], _n = { class: "tm-dialog__head" }, vn = { class: "tm-dialog__kicker" }, yn = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, bn = { class: "tm-dialog__desc" }, xn = { class: "tm-mono" }, Sn = ["disabled"], Cn = { class: "tm-dialog__body" }, wn = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Tn = { class: "tm-banner__copy" }, En = { class: "tm-dialog__foot" }, Dn = { class: "tm-field__hint" }, On = { class: "tm-dialog__foot-right" }, kn = ["disabled"], An = ["disabled"], jn = /* @__PURE__ */ n({
	__name: "TeamBindModal",
	props: {
		open: { type: Boolean },
		api: {},
		mode: {},
		team: {},
		visible: { type: Boolean }
	},
	emits: [
		"close",
		"bound",
		"managerUpdated",
		"openExistingTeam",
		"notify"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, a = k();
		W(a, () => n.open && n.visible, () => n.visible);
		let { searchQuery: o, accountsLoading: s, accountsError: u, accounts: d, selectedAccountId: p, localManagerTeamsByAccountId: m, managerAssociationsLoading: h, managerAssociationsError: _, probe: v, probeLoading: y, probeError: b, selectedWorkspaceId: C, displayNameInput: w, plannedLimitInput: E, formError: D, submitting: O, conflictExistingTeamId: A, isChangeManager: j, selectedAccount: M, isProbeRunning: N, isProbeExpired: L, selectedWorkspace: R, canSubmit: z, isCurrentManager: B, isWorkspaceSelectable: V, workspaceDisabledReason: H, stepClass: U, fetchAccounts: ee, scheduleSearch: G, clearSearch: te, fetchManagerAssociations: K, selectAccount: ne, startProbe: re, selectWorkspace: ie, submit: q, requestClose: J } = ct(n, i);
		function Y(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && J();
		}
		return (t, n) => (r(), F("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": P(O) || P(N),
			onCancel: n[8] ||= T((...e) => P(J) && P(J)(...e), ["prevent"]),
			onClick: Y
		}, [
			x("div", _n, [x("div", null, [
				x("p", vn, S(P(j) ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				x("h3", yn, S(P(j) ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				x("p", bn, [P(j) && e.team ? (r(), F(g, { key: 0 }, [
					n[9] ||= I(" 目标工作区：", -1),
					x("strong", null, S(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[10] ||= I(" （", -1),
					x("span", xn, S(e.team.workspace_id), 1),
					n[11] ||= I("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (r(), F(g, { key: 1 }, [I(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), x("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: P(O),
				onClick: n[0] ||= (...e) => P(J) && P(J)(...e)
			}, " × ", 8, Sn)]),
			x("div", Cn, [
				l(It, {
					"search-query": P(o),
					"onUpdate:searchQuery": n[1] ||= (e) => c(o) ? o.value = e : null,
					submitting: P(O),
					"accounts-error": P(u),
					"manager-associations-loading": P(h),
					"manager-associations-error": P(_),
					"accounts-loading": P(s),
					accounts: P(d),
					"selected-account-id": P(p),
					"local-manager-teams-by-account-id": P(m),
					"is-probe-running": P(N),
					"selected-account": P(M),
					"is-current-manager": P(B),
					"team-role-label": P(Q),
					onScheduleSearch: P(G),
					onFetchAccounts: P(ee),
					onClearSearch: P(te),
					onFetchManagerAssociations: P(K),
					onSelectAccount: P(ne),
					onStartProbe: P(re)
				}, null, 8, [
					"search-query",
					"submitting",
					"accounts-error",
					"manager-associations-loading",
					"manager-associations-error",
					"accounts-loading",
					"accounts",
					"selected-account-id",
					"local-manager-teams-by-account-id",
					"is-probe-running",
					"selected-account",
					"is-current-manager",
					"team-role-label",
					"onScheduleSearch",
					"onFetchAccounts",
					"onClearSearch",
					"onFetchManagerAssociations",
					"onSelectAccount",
					"onStartProbe"
				]),
				l(Gt, {
					probe: P(v),
					"probe-loading": P(y),
					"probe-error": P(b),
					"probe-stage-steps": P(fe),
					"step-class": P(U),
					"selected-account-id": P(p),
					"is-probe-running": P(N),
					submitting: P(O),
					"is-probe-expired": P(L),
					onStartProbe: n[2] ||= (e) => P(re)()
				}, null, 8, [
					"probe",
					"probe-loading",
					"probe-error",
					"probe-stage-steps",
					"step-class",
					"selected-account-id",
					"is-probe-running",
					"submitting",
					"is-probe-expired"
				]),
				l(sn, {
					probe: P(v),
					"selected-workspace-id": P(C),
					"is-probe-expired": P(L),
					submitting: P(O),
					"is-workspace-selectable": P(V),
					"format-workspace-seats": P(me),
					"workspace-disabled-reason": P(H),
					"team-role-label": P(Q),
					"team-role-tone": P(Xe),
					onSelectWorkspace: P(ie)
				}, null, 8, [
					"probe",
					"selected-workspace-id",
					"is-probe-expired",
					"submitting",
					"is-workspace-selectable",
					"format-workspace-seats",
					"workspace-disabled-reason",
					"team-role-label",
					"team-role-tone",
					"onSelectWorkspace"
				]),
				l(hn, {
					"display-name-input": P(w),
					"onUpdate:displayNameInput": n[3] ||= (e) => c(w) ? w.value = e : null,
					"planned-limit-input": P(E),
					"onUpdate:plannedLimitInput": n[4] ||= (e) => c(E) ? E.value = e : null,
					"is-change-manager": P(j),
					probe: P(v),
					"selected-workspace": P(R),
					submitting: P(O)
				}, null, 8, [
					"display-name-input",
					"planned-limit-input",
					"is-change-manager",
					"probe",
					"selected-workspace",
					"submitting"
				]),
				P(D) ? (r(), F("div", wn, [x("div", Tn, S(P(D)), 1), P(A) ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: n[5] ||= (e) => i("openExistingTeam", P(A))
				}, " 打开已绑定 Team ")) : f("", !0)])) : f("", !0)
			]),
			x("div", En, [x("span", Dn, [P(j) ? (r(), F(g, { key: 0 }, [I(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (r(), F(g, { key: 1 }, [I(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), x("div", On, [x("button", {
				type: "button",
				class: "tm-btn",
				disabled: P(O),
				onClick: n[6] ||= (...e) => P(J) && P(J)(...e)
			}, "取消", 8, kn), x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !P(z),
				onClick: n[7] ||= (...e) => P(q) && P(q)(...e)
			}, S(P(O) ? "提交中…" : P(j) ? "确认更换母号" : "确认绑定工作区"), 9, An)])])
		], 40, gn));
	}
});
// src/api/teams/candidateRead.ts
function Mn(e, t, n, r) {
	let { q: i, scopeUnassignedOnly: a, includeArchived: o, hasAccessToken: s, hasPassword: c, totpEnabled: l } = n.filters;
	return e.listCandidates(t, {
		page_size: n.pageSize,
		...i ? { q: i } : {},
		scope: a ? "unassigned" : "all",
		archived: o ? "all" : "0",
		...s ? { has_access_token: "true" } : {},
		...c ? { has_password: "true" } : {},
		...l ? { totp_enabled: "true" } : {},
		page: n.page
	}, r);
}
// src/features/teams/teamCandidatePickerState.ts
function Nn(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function Pn(e) {
	return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? Z(e.reason_code) : Fn(e.category).label;
}
function Fn(e) {
	return {
		new: {
			label: "可加入",
			tone: "success"
		},
		resume_invite: {
			label: "可续邀请",
			tone: "active"
		},
		already_member: {
			label: "已是成员",
			tone: "neutral"
		},
		same_team_active: {
			label: "执行中可复用",
			tone: "active"
		},
		another_team: {
			label: "已属其他Team",
			tone: "warning"
		},
		missing_auth: {
			label: "缺认证材料",
			tone: "danger"
		},
		unavailable: {
			label: "账号不可用",
			tone: "danger"
		}
	}[e] ?? {
		label: "状态待核对",
		tone: "neutral"
	};
}
// src/shared/usePagedListQuery.ts
function In(n, r, i) {
	let a, o;
	function s() {
		a = void 0, o = void 0;
	}
	function c(e = !1) {
		return e && a ? !1 : (o?.(), s(), !0);
	}
	function l(e) {
		if (e && (o = e), a) return;
		i();
		let n = Symbol();
		a = n, t(() => {
			a === n && r();
		});
	}
	async function u(e, t, r) {
		let { page: i, pageSize: a } = n, o = await e(i);
		if (!t()) return;
		let s = G(o.total, a);
		if (i <= s) return {
			response: o,
			outOfRange: !1
		};
		n.page = s;
		let c;
		try {
			c = await e(s);
		} catch (e) {
			throw t() && (r.silent ? n.page = i : r.clearRows()), e;
		}
		if (!t()) return;
		let l = G(c.total, a), u = s > l;
		return u && (n.page = l), {
			response: c,
			outOfRange: u
		};
	}
	function f(e) {
		e !== n.page && (n.page = e, l());
	}
	function p(e) {
		e !== n.pageSize && (n.pageSize = e, n.page = 1, l());
	}
	return d() && e(s), {
		setPage: f,
		setSize: p,
		scheduleRead: l,
		startRead: c,
		readPage: u,
		cancel: s
	};
}
// src/features/teams/useTeamPagination.ts
var Ln = "列表结果已变化，请刷新后重试。", Rn = In;
// src/features/teams/useTeamSearch.ts
function zn(e, t, n = 250) {
	let r = k(e()), i, a = !1;
	function o() {
		clearTimeout(i), i = void 0;
	}
	function s(n) {
		if (a || n?.isComposing || n?.keyCode === 229) return;
		n?.preventDefault(), o();
		let i = r.value.trim();
		i !== e() && t(i);
	}
	function c(t) {
		t.target instanceof HTMLInputElement && (r.value = t.target.value, o(), !a && !t.isComposing && r.value.trim() !== e() && (i = setTimeout(() => s(), n)));
	}
	function l() {
		a = !0, o();
	}
	function u(e) {
		a = !1, c(e);
	}
	function d() {
		i !== void 0 && s();
	}
	function f(e = "") {
		o(), a = !1, r.value = e;
	}
	return C(o), {
		searchDraft: r,
		setSearchDraft: c,
		resetSearchDraft: f,
		submitSearch: s,
		flushPendingSearch: d,
		compositionStart: l,
		compositionEnd: u
	};
}
// src/features/teams/useTeamCandidatesQuery.ts
var Bn = 20;
function Vn() {
	return {
		q: "",
		scopeUnassignedOnly: !0,
		includeArchived: !1,
		hasAccessToken: !1,
		hasPassword: !1,
		totpEnabled: !1
	};
}
function Hn(e, t) {
	let n = _({
		page: 1,
		pageSize: Bn,
		filters: Vn()
	}), { page: r } = N(n), { scopeUnassignedOnly: i, includeArchived: a, hasAccessToken: o, hasPassword: s, totpEnabled: c } = N(n.filters), l = k(0), u = k(!1), d = k(""), f = k([]), p = E(() => G(l.value, n.pageSize)), m = null, h = Rn(n, S, v), g = zn(() => n.filters.q, w, 260);
	function v() {
		m?.abort(), m = null;
	}
	function y() {
		h.cancel(), v(), u.value = !1;
	}
	function b() {
		y(), g.resetSearchDraft(), n.page = 1, Object.assign(n.filters, Vn()), l.value = 0, f.value = [], d.value = "";
	}
	function x() {
		h.scheduleRead(g.flushPendingSearch);
	}
	async function S() {
		h.startRead();
		let r = e.team?.id;
		if (!t.value || !r) return;
		v();
		let i = new AbortController();
		m = i, u.value = !0, d.value = "";
		let a = {
			pageSize: n.pageSize,
			filters: { ...n.filters }
		}, o = () => m === i && t.value && e.team?.id === r;
		try {
			let t = await h.readPage((t) => Mn(e.api, r, {
				...a,
				page: t
			}, i.signal), o, { clearRows: () => {
				f.value = [];
			} });
			if (!t || !o()) return;
			f.value = t.outOfRange ? [] : t.response.items, l.value = t.response.total, t.outOfRange && (d.value = Ln);
		} catch (e) {
			if (!o() || Nn(e)) return;
			d.value = e instanceof Error ? e.message : "加载候选账号失败";
		} finally {
			m === i && (m = null, u.value = !1);
		}
	}
	function C() {
		n.page = 1, h.scheduleRead();
	}
	function w(e) {
		n.filters.q = e, C();
	}
	function T() {
		g.resetSearchDraft(), n.filters.q && w("");
	}
	function D(e) {
		e < 1 || e > p.value || u.value || h.setPage(e);
	}
	return {
		page: r,
		scopeUnassignedOnly: i,
		filterHasToken: o,
		filterHasPassword: s,
		filterTotpEnabled: c,
		filterIncludeArchived: a,
		total: l,
		loading: u,
		loadError: d,
		items: f,
		totalPages: p,
		fetchCandidates: S,
		applyFilters: C,
		clearSearch: T,
		goPage: D,
		abortCandidates: y,
		resetCandidates: b,
		resumeCandidates: x,
		searchDraft: g.searchDraft,
		setSearchDraft: g.setSearchDraft,
		submitSearch: g.submitSearch,
		compositionStart: g.compositionStart,
		compositionEnd: g.compositionEnd
	};
}
// src/features/teams/useTeamCandidateSelection.ts
function Un(e) {
	let t = k([]), n = _({}), r = E(() => new Set(t.value)), i = E(() => e.value.filter((e) => !e.disabled)), a = E(() => i.value.length > 0 && i.value.every((e) => r.value.has(e.account.id)));
	function o() {
		t.value = [];
		for (let e of Object.keys(n)) delete n[e];
	}
	function s(e, i) {
		r.value.has(e) || (t.value = [...t.value, e]), i && !Object.hasOwn(n, e) && (n[e] = i);
	}
	function c(e) {
		r.value.has(e) && (t.value = t.value.filter((t) => t !== e)), delete n[e];
	}
	function l(e, t, n) {
		n && (r.value.has(e) ? c(e) : s(e, t));
	}
	function u() {
		if (a.value) {
			let e = new Set(i.value.map((e) => e.account.id));
			t.value = t.value.filter((t) => !e.has(t));
			for (let t of e) delete n[t];
		} else for (let e of i.value) s(e.account.id, e.account.email);
	}
	return {
		selectedIds: t,
		expectedEmails: n,
		selectedSet: r,
		selectableOnPage: i,
		allPageSelectableChecked: a,
		clearSelection: o,
		addSelection: s,
		removeSelection: c,
		toggleCandidate: l,
		toggleSelectAllPage: u
	};
}
// src/features/teams/useTeamCandidateResolve.ts
function Wn(e, t, n, r) {
	let i = k(!1), a = k(""), o = k(!1), s = k(""), c = k(null), l = null;
	async function u() {
		let i = e.team?.id;
		if (!t.value || !i || o.value) return;
		let u = a.value.split(/[\r\n,;，；\t ]+/).map((e) => e.trim()).filter(Boolean);
		if (!u.length) {
			s.value = "请先粘贴邮箱地址或本地账号 ID";
			return;
		}
		l && l.abort();
		let d = new AbortController();
		l = d, o.value = !0, s.value = "";
		let f = () => l === d && t.value && e.team?.id === i;
		try {
			let t = await e.api.resolveCandidates(i, u, d.signal);
			if (!f()) return;
			let a = 0, o = [], s = [], l = [];
			for (let e of t.items) if (e.match_status === "not_found") s.push(e.input);
			else if (e.match_status === "ambiguous") l.push({
				input: e.input,
				candidates: e.candidates
			});
			else for (let t of e.candidates) t.disabled ? o.push({
				email: t.account.email || `#${t.account.id}`,
				account_id: t.account.id,
				reason: Pn(t)
			}) : (n(t.account.id, t.account.email), a++);
			c.value = o.length || s.length || l.length ? {
				matchedIneligible: o,
				notFound: s,
				ambiguous: l
			} : null, a > 0 ? r(`已解析并勾选 ${a} 个可选账号`) : c.value || r("没有可勾选的账号");
		} catch (e) {
			if (!f() || Nn(e)) return;
			s.value = e instanceof R || e instanceof Error ? e.message : "解析输入账号失败";
		} finally {
			l === d && (l = null, o.value = !1);
		}
	}
	function d() {
		l?.abort(), l = null, o.value = !1;
	}
	function f() {
		d(), i.value = !1, a.value = "", s.value = "", c.value = null;
	}
	return {
		showPastePanel: i,
		pasteText: a,
		resolving: o,
		resolveError: s,
		resolveSummary: c,
		resolvePastedValues: u,
		abortResolve: d,
		resetResolve: f
	};
}
// src/features/teams/useTeamVisibility.ts
var Gn = te, Kn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, qn = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, Jn = ["value"], Yn = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, Xn = /* @__PURE__ */ n({
	__name: "TeamCandidateFilters",
	props: {
		searchDraft: {},
		scopeUnassignedOnly: { type: Boolean },
		filterHasToken: { type: Boolean },
		filterHasPassword: { type: Boolean },
		filterTotpEnabled: { type: Boolean },
		filterIncludeArchived: { type: Boolean },
		showPastePanel: { type: Boolean }
	},
	emits: [
		"update:scopeUnassignedOnly",
		"update:filterHasToken",
		"update:filterHasPassword",
		"update:filterTotpEnabled",
		"update:filterIncludeArchived",
		"update:showPastePanel",
		"search-input",
		"submit-search",
		"composition-start",
		"composition-end",
		"apply-filters",
		"clear"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, a = E({
			get: () => n.scopeUnassignedOnly,
			set: (e) => i("update:scopeUnassignedOnly", e)
		}), o = E({
			get: () => n.filterHasToken,
			set: (e) => i("update:filterHasToken", e)
		}), s = E({
			get: () => n.filterHasPassword,
			set: (e) => i("update:filterHasPassword", e)
		}), c = E({
			get: () => n.filterTotpEnabled,
			set: (e) => i("update:filterTotpEnabled", e)
		}), l = E({
			get: () => n.filterIncludeArchived,
			set: (e) => i("update:filterIncludeArchived", e)
		}), u = E({
			get: () => n.showPastePanel,
			set: (e) => i("update:showPastePanel", e)
		});
		return (t, n) => (r(), F(g, null, [x("div", Kn, [x("div", qn, [
			n[11] ||= x("svg", {
				class: "tm-search-box__icon",
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [x("circle", {
				cx: "11",
				cy: "11",
				r: "7"
			}), x("path", { d: "m20 20-3.5-3.5" })], -1),
			x("input", {
				value: e.searchDraft,
				type: "search",
				placeholder: "搜索候选账号邮箱或 #ID…",
				"aria-label": "搜索候选账号",
				onInput: n[0] ||= (e) => i("search-input", e),
				onKeydown: n[1] ||= h((e) => i("submit-search", e), ["enter"]),
				onCompositionstart: n[2] ||= (e) => i("composition-start"),
				onCompositionend: n[3] ||= (e) => i("composition-end", e)
			}, null, 40, Jn),
			e.searchDraft ? (r(), F("button", {
				key: 0,
				type: "button",
				class: "tm-search-box__clear",
				"aria-label": "清空搜索",
				onClick: n[4] ||= (e) => i("clear")
			}, " × ")) : f("", !0)
		]), x("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			onClick: n[5] ||= (e) => u.value = !u.value
		}, S(u.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]), x("div", Yn, [
			x("button", {
				type: "button",
				class: y(["tm-pill-toggle", { "is-active": a.value }]),
				onClick: n[6] ||= (e) => {
					a.value = !a.value, i("apply-filters");
				}
			}, " 仅未归属任何 Team ", 2),
			x("button", {
				type: "button",
				class: y(["tm-pill-toggle", { "is-active": o.value }]),
				onClick: n[7] ||= (e) => {
					o.value = !o.value, i("apply-filters");
				}
			}, " 有 Token ", 2),
			x("button", {
				type: "button",
				class: y(["tm-pill-toggle", { "is-active": s.value }]),
				onClick: n[8] ||= (e) => {
					s.value = !s.value, i("apply-filters");
				}
			}, " 有密码 ", 2),
			x("button", {
				type: "button",
				class: y(["tm-pill-toggle", { "is-active": c.value }]),
				onClick: n[9] ||= (e) => {
					c.value = !c.value, i("apply-filters");
				}
			}, " 已启用 2FA ", 2),
			x("button", {
				type: "button",
				class: y(["tm-pill-toggle", { "is-active": l.value }]),
				onClick: n[10] ||= (e) => {
					l.value = !l.value, i("apply-filters");
				}
			}, " 包含归档账号 ", 2)
		])], 64));
	}
}), Zn = { style: {
	padding: "12px 14px",
	border: "1px solid var(--ui-color-border)",
	"border-radius": "9px",
	background: "var(--ui-color-surface-subtle)",
	display: "grid",
	gap: "10px"
} }, Qn = { class: "tm-field" }, $n = ["disabled"], er = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, tr = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, nr = {
	key: 1,
	class: "tm-field__hint"
}, rr = ["disabled"], ir = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, ar = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, or = { key: 0 }, sr = { key: 1 }, cr = { key: 2 }, lr = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, ur = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, dr = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, fr = { class: "tm-mono" }, pr = [
	"checked",
	"disabled",
	"onChange"
], mr = { class: "tm-mono" }, hr = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, gr = {
	key: 1,
	class: "tm-field__hint"
}, _r = /* @__PURE__ */ n({
	__name: "TeamCandidatePastePanel",
	props: {
		pasteText: {},
		resolving: { type: Boolean },
		resolveError: {},
		resolveSummary: {},
		selectedSet: {}
	},
	emits: [
		"update:pasteText",
		"resolve",
		"toggleCandidate"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, a = E({
			get: () => n.pasteText,
			set: (e) => i("update:pasteText", e)
		});
		return (t, n) => (r(), F("section", Zn, [
			x("div", Qn, [n[2] ||= x("div", { style: {
				display: "flex",
				"align-items": "center",
				"justify-content": "space-between",
				gap: "8px"
			} }, [x("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), x("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), j(x("textarea", {
				"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
				rows: "3",
				placeholder: "例如：\nuser-a@example.com\n1024, 1025",
				disabled: e.resolving
			}, null, 8, $n), [[A, a.value]])]),
			x("div", er, [e.resolveError ? (r(), F("span", tr, S(e.resolveError), 1)) : (r(), F("span", nr, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), x("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.resolving,
				onClick: n[1] ||= (e) => i("resolve")
			}, S(e.resolving ? "解析中…" : "解析并勾选"), 9, rr)]),
			e.resolveSummary ? (r(), F("div", ir, [
				x("div", ar, [
					e.resolveSummary.matchedIneligible.length ? (r(), F("span", or, [
						n[3] ||= I(" 不可选跳过：", -1),
						x("strong", null, S(e.resolveSummary.matchedIneligible.length), 1),
						n[4] ||= I(" 个 ", -1)
					])) : f("", !0),
					e.resolveSummary.notFound.length ? (r(), F("span", sr, [
						n[5] ||= I(" 未找到：", -1),
						x("strong", null, S(e.resolveSummary.notFound.length), 1),
						n[6] ||= I(" 项 ", -1)
					])) : f("", !0),
					e.resolveSummary.ambiguous.length ? (r(), F("span", cr, [
						n[7] ||= I(" 同名冲突：", -1),
						x("strong", null, S(e.resolveSummary.ambiguous.length), 1),
						n[8] ||= I(" 项 ", -1)
					])) : f("", !0)
				]),
				e.resolveSummary.matchedIneligible.length ? (r(), F("div", lr, [n[9] ||= x("strong", null, "不可选明细：", -1), (r(!0), F(g, null, o(e.resolveSummary.matchedIneligible, (e) => (r(), F("div", { key: `skip:${e.account_id}` }, S(e.email) + " (#" + S(e.account_id) + ") — " + S(e.reason), 1))), 128))])) : f("", !0),
				e.resolveSummary.notFound.length ? (r(), F("div", ur, " 未找到项：" + S(e.resolveSummary.notFound.join("、")), 1)) : f("", !0),
				e.resolveSummary.ambiguous.length ? (r(), F("div", dr, [n[11] ||= x("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (r(!0), F(g, null, o(e.resolveSummary.ambiguous, (t) => (r(), F("div", {
					key: t.input,
					style: {
						padding: "8px 10px",
						border: "1px solid var(--ui-color-border)",
						"border-radius": "7px",
						background: "var(--ui-color-surface)",
						display: "grid",
						gap: "5px"
					}
				}, [x("div", null, [n[10] ||= I(" 输入项：", -1), x("span", fr, S(t.input), 1)]), (r(!0), F(g, null, o(t.candidates, (t) => (r(), F("label", {
					key: t.account.id,
					style: {
						display: "flex",
						"align-items": "center",
						gap: "8px"
					}
				}, [
					x("input", {
						type: "checkbox",
						checked: e.selectedSet.has(t.account.id),
						disabled: t.disabled,
						onChange: (e) => i("toggleCandidate", t.account.id, t.account.email, !t.disabled)
					}, null, 40, pr),
					x("span", null, S(t.account.email), 1),
					x("span", mr, "#" + S(t.account.id), 1),
					t.account.archived ? (r(), F("span", hr, "已归档")) : f("", !0),
					x("span", { class: y(["tm-badge", `tm-badge--${P(Fn)(t.category).tone}`]) }, S(P(Fn)(t.category).label), 3),
					t.disabled && t.reason_code ? (r(), F("span", gr, S(P(Pn)(t)), 1)) : f("", !0)
				]))), 128))]))), 128))])) : f("", !0)
			])) : f("", !0)
		]));
	}
}), vr = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, yr = { class: "tm-banner__copy" }, br = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, xr = ["disabled"], Sr = { class: "tm-field__hint tm-tabular" }, Cr = ["aria-busy"], wr = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Tr = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Er = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Dr = [
	"checked",
	"disabled",
	"onChange"
], Or = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, kr = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Ar = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, jr = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Mr = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, Nr = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Pr = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, Fr = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, Ir = {
	key: 0,
	class: "tm-cell-sub"
}, Lr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, Rr = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, zr = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Br = ["disabled"], Vr = { class: "tm-field__hint tm-tabular" }, Hr = ["disabled"], Ur = /* @__PURE__ */ n({
	__name: "TeamCandidateList",
	props: {
		items: {},
		loading: { type: Boolean },
		loadError: {},
		page: {},
		total: {},
		totalPages: {},
		selectedSet: {},
		selectableOnPage: {},
		allPageSelectableChecked: { type: Boolean }
	},
	emits: [
		"retry",
		"toggleCandidate",
		"toggleSelectAllPage",
		"goPage"
	],
	setup(e, { emit: t }) {
		let n = t;
		return (t, i) => (r(), F(g, null, [
			e.loadError ? (r(), F("div", vr, [x("div", yr, S(e.loadError), 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[0] ||= (e) => n("retry")
			}, "重试")])) : f("", !0),
			x("div", br, [x("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !e.selectableOnPage.length,
				onClick: i[1] ||= (e) => n("toggleSelectAllPage")
			}, S(e.allPageSelectableChecked ? "取消勾选本页可选" : `全选本页可选 (${e.selectableOnPage.length})`), 9, xr), x("span", Sr, " 共 " + S(e.total) + " 条候选 · 第 " + S(e.page) + " / " + S(e.totalPages) + " 页 ", 1)]),
			x("div", {
				class: "tm-candidate-list",
				"aria-busy": e.loading
			}, [e.loading && !e.items.length ? (r(), F("div", wr, " 正在加载候选账号… ")) : e.items.length ? f("", !0) : (r(), F("div", Tr, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (r(!0), F(g, null, o(e.items, (t) => (r(), F("label", {
				key: t.account.id,
				class: y(["tm-candidate-row", { "is-disabled": t.disabled }])
			}, [x("div", Er, [x("input", {
				type: "checkbox",
				checked: e.selectedSet.has(t.account.id),
				disabled: t.disabled,
				onChange: (e) => n("toggleCandidate", t.account.id, t.account.email, !t.disabled)
			}, null, 40, Dr), x("div", Or, [x("div", kr, [
				x("span", null, S(t.account.email), 1),
				x("span", Ar, "#" + S(t.account.id), 1),
				t.account.archived ? (r(), F("span", jr, "已归档")) : f("", !0),
				t.has_access_token ? (r(), F("span", Mr, "Token")) : f("", !0),
				t.has_password ? (r(), F("span", Nr, "密码")) : f("", !0),
				t.totp_enabled ? (r(), F("span", Pr, "2FA")) : f("", !0),
				t.email_status === "invalid" ? (r(), F("span", Fr, "邮箱失效")) : f("", !0)
			]), t.disabled || t.other_teams.length ? (r(), F("div", Ir, S(P(Pn)(t)), 1)) : f("", !0)])]), x("div", Lr, [t.category === "another_team" && t.other_teams.length ? (r(), F("span", Rr, S(t.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : f("", !0), x("span", { class: y(["tm-badge", `tm-badge--${P(Fn)(t.category).tone}`]) }, S(P(Fn)(t.category).label), 3)])], 2))), 128))], 8, Cr),
			e.totalPages > 1 ? (r(), F("div", zr, [
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page <= 1 || e.loading,
					onClick: i[2] ||= (t) => n("goPage", e.page - 1)
				}, " 上一页 ", 8, Br),
				x("span", Vr, S(e.page) + " / " + S(e.totalPages), 1),
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page >= e.totalPages || e.loading,
					onClick: i[3] ||= (t) => n("goPage", e.page + 1)
				}, " 下一页 ", 8, Hr)
			])) : f("", !0)
		], 64));
	}
}), Wr = ["aria-busy"], Gr = { class: "tm-dialog__head" }, Kr = { class: "tm-dialog__desc" }, qr = { class: "tm-mono" }, Jr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, Yr = ["disabled"], Xr = { class: "tm-dialog__body" }, Zr = { class: "tm-dialog__foot" }, Qr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, $r = { class: "tm-tabular" }, ei = ["disabled"], ti = { class: "tm-dialog__foot-right" }, ni = ["disabled"], ri = /* @__PURE__ */ n({
	__name: "TeamCandidatePickerModal",
	props: {
		open: { type: Boolean },
		api: {},
		team: {},
		visible: { type: Boolean }
	},
	emits: [
		"close",
		"confirmCandidates",
		"openAdvancedInAccounts",
		"notify"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, a = k(), o = Gn(() => n.open && n.visible);
		W(a, () => o.value, () => n.visible);
		let s = Hn(n, o), { searchDraft: d, scopeUnassignedOnly: p, filterHasToken: m, filterHasPassword: h, filterTotpEnabled: _, filterIncludeArchived: v, page: y, total: w, loading: E, loadError: D, items: O, totalPages: A, fetchCandidates: j, applyFilters: M, clearSearch: N, goPage: L, setSearchDraft: R, submitSearch: z, compositionStart: B, compositionEnd: V } = s, H = Un(O), { selectedIds: U, expectedEmails: ee, selectedSet: G, selectableOnPage: te, allPageSelectableChecked: K, clearSelection: ne, toggleCandidate: re, toggleSelectAllPage: ie } = H, q = Wn(n, o, H.addSelection, (e) => i("notify", e)), { showPastePanel: J, pasteText: Y, resolving: X, resolveError: ae, resolveSummary: oe, resolvePastedValues: se } = q;
		function ce() {
			s.abortCandidates(), q.abortResolve();
		}
		function le() {
			s.resetCandidates(), q.resetResolve(), ne();
		}
		function ue() {
			n.team && i("openAdvancedInAccounts", {
				team_id: n.team.id,
				effective_name: n.team.display_name || n.team.name || n.team.workspace_id
			});
		}
		function de() {
			U.value.length && i("confirmCandidates", {
				accountIds: [...U.value],
				expectedEmails: { ...ee }
			});
		}
		function fe() {
			ce(), i("close");
		}
		function pe(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && fe();
		}
		return u(o, (e) => {
			e ? s.resumeCandidates() : ce();
		}, { flush: "sync" }), u([() => n.open, () => n.team?.id], () => {
			le(), o.value && s.resumeCandidates();
		}, { immediate: !0 }), C(() => {
			ce();
		}), (t, n) => (r(), F("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": P(E) || P(X),
			onCancel: T(fe, ["prevent"]),
			onClick: pe
		}, [
			x("div", Gr, [x("div", null, [
				n[11] ||= x("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				n[12] ||= x("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, "选择待加入账号", -1),
				x("p", Kr, [e.team ? (r(), F(g, { key: 0 }, [
					n[8] ||= I(" 目标 Team：", -1),
					x("strong", null, S(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[9] ||= I(" （", -1),
					x("span", qr, S(e.team.workspace_id), 1),
					n[10] ||= I("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : f("", !0)])
			]), x("div", Jr, [x("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: ue
			}, " 去账号页高级筛选选人 → ", 8, Yr), x("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: fe
			}, " × ")])]),
			x("div", Xr, [
				l(Xn, {
					"search-draft": P(d),
					"scope-unassigned-only": P(p),
					"onUpdate:scopeUnassignedOnly": n[0] ||= (e) => c(p) ? p.value = e : null,
					"filter-has-token": P(m),
					"onUpdate:filterHasToken": n[1] ||= (e) => c(m) ? m.value = e : null,
					"filter-has-password": P(h),
					"onUpdate:filterHasPassword": n[2] ||= (e) => c(h) ? h.value = e : null,
					"filter-totp-enabled": P(_),
					"onUpdate:filterTotpEnabled": n[3] ||= (e) => c(_) ? _.value = e : null,
					"filter-include-archived": P(v),
					"onUpdate:filterIncludeArchived": n[4] ||= (e) => c(v) ? v.value = e : null,
					"show-paste-panel": P(J),
					"onUpdate:showPastePanel": n[5] ||= (e) => c(J) ? J.value = e : null,
					onSearchInput: P(R),
					onSubmitSearch: P(z),
					onCompositionStart: P(B),
					onCompositionEnd: P(V),
					onApplyFilters: P(M),
					onClear: P(N)
				}, null, 8, [
					"search-draft",
					"scope-unassigned-only",
					"filter-has-token",
					"filter-has-password",
					"filter-totp-enabled",
					"filter-include-archived",
					"show-paste-panel",
					"onSearchInput",
					"onSubmitSearch",
					"onCompositionStart",
					"onCompositionEnd",
					"onApplyFilters",
					"onClear"
				]),
				P(J) ? (r(), b(_r, {
					key: 0,
					"paste-text": P(Y),
					"onUpdate:pasteText": n[6] ||= (e) => c(Y) ? Y.value = e : null,
					resolving: P(X),
					"resolve-error": P(ae),
					"resolve-summary": P(oe),
					"selected-set": P(G),
					onResolve: P(se),
					onToggleCandidate: P(re)
				}, null, 8, [
					"paste-text",
					"resolving",
					"resolve-error",
					"resolve-summary",
					"selected-set",
					"onResolve",
					"onToggleCandidate"
				])) : f("", !0),
				l(Ur, {
					items: P(O),
					loading: P(E),
					"load-error": P(D),
					page: P(y),
					total: P(w),
					"total-pages": P(A),
					"selected-set": P(G),
					"selectable-on-page": P(te),
					"all-page-selectable-checked": P(K),
					onRetry: P(j),
					onToggleCandidate: P(re),
					onToggleSelectAllPage: P(ie),
					onGoPage: P(L)
				}, null, 8, [
					"items",
					"loading",
					"load-error",
					"page",
					"total",
					"total-pages",
					"selected-set",
					"selectable-on-page",
					"all-page-selectable-checked",
					"onRetry",
					"onToggleCandidate",
					"onToggleSelectAllPage",
					"onGoPage"
				])
			]),
			x("div", Zr, [x("div", Qr, [x("strong", $r, "已选 " + S(P(U).length) + " 个候选账号", 1), x("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !P(U).length,
				onClick: n[7] ||= (...e) => P(ne) && P(ne)(...e)
			}, " 清空已选 ", 8, ei)]), x("div", ti, [x("button", {
				type: "button",
				class: "tm-btn",
				onClick: fe
			}, "取消"), x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !P(U).length,
				onClick: de
			}, " 下一步：本地预览与席位核对 ", 8, ni)])])
		], 40, Wr));
	}
});
// src/api/teams/invitationRead.ts
function ii(e, t, n, r, i) {
	let { page: a, pageSize: o, filters: s } = n, c = {
		page_size: o,
		include_facets: r.includeFacets === !1 ? "0" : "1",
		...s.q ? { q: s.q } : {},
		...s.invitationState ? { invitation_state: s.invitationState } : {},
		...s.membershipState ? { membership_state: s.membershipState } : {},
		...s.executionStatus ? { execution_status: s.executionStatus } : {},
		...s.stage ? { stage: s.stage } : {},
		...s.joinRequestId ? { join_request_id: s.joinRequestId } : {},
		page: a
	};
	return e.listInvitations(t, c, i);
}
function ai(e, t, n, r) {
	return e.getJoinRequest(t, n, {
		page: 1,
		page_size: 1
	}, r);
}
function oi(e) {
	if (!e || Object.keys(e).length === 0) return;
	let { invitation_state: t, membership_state: n, execution_status: r, stage: i, ...a } = e;
	return {
		...a,
		...t ? { invitationState: t } : {},
		...n ? { membershipState: n } : {},
		...r ? { executionStatus: r } : {},
		...i ? { stage: i } : {}
	};
}
// src/shared/useVisibilityPolling.ts
function si(t) {
	let n = k(!1), r = te(t.visible), i = k(0), a = t.shouldPoll ?? (() => !0), o, s = !1, c = !1, l = 0, d;
	function f() {
		let e = typeof t.intervalMs == "function" ? t.intervalMs() : t.intervalMs ?? 3e3;
		return Math.max(500, e);
	}
	function p() {
		o !== void 0 && (clearTimeout(o), o = void 0), n.value = !1;
	}
	function m() {
		return !c && r.value && a();
	}
	function h(e) {
		p(), m() && e === l && (n.value = !0, o = setTimeout(() => {
			o = void 0, !m() || e !== l ? n.value = !1 : g(e);
		}, f()));
	}
	async function g(e, r = t.onPoll) {
		if (m() && e === l) {
			if (s) d = {
				epoch: e,
				poll: r
			};
			else {
				s = !0, n.value = !0;
				try {
					await r();
				} finally {
					s = !1;
					let e = d;
					d = void 0, e?.epoch === l && m() ? g(e.epoch, e.poll) : m() ? o === void 0 && h(l) : n.value = !1;
				}
			}
		}
	}
	async function _(e) {
		p(), l += 1, await g(l, e);
	}
	function v() {
		d = void 0, l += 1, p();
	}
	function y(e) {
		m() ? e ? t.onResume === !1 ? h(l) : _(t.onResume) : o === void 0 && !s && h(l) : v();
	}
	return u(r, (e) => {
		e || (v(), i.value += 1);
	}, { flush: "sync" }), u([
		r,
		i,
		() => a()
	], ([e, t], [n, r]) => {
		y(e && (n === !1 || r !== void 0 && r !== t));
	}, { immediate: !0 }), e(() => {
		c = !0, v();
	}), {
		isPolling: n,
		triggerNow: _,
		stop: v
	};
}
// src/features/teams/useTeamPolling.ts
function ci(e) {
	return si(e);
}
// src/features/teams/teamInvitationFilters.ts
var li = [
	{
		value: "not_sent",
		label: "未发邀请"
	},
	{
		value: "pending",
		label: "待接受邀请"
	},
	{
		value: "accepted",
		label: "邀请已接受"
	},
	{
		value: "revoked",
		label: "邀请已撤回"
	},
	{
		value: "expired",
		label: "邀请已过期"
	},
	{
		value: "unconfirmed",
		label: "邀请待确认"
	}
], ui = [
	{
		value: "joined",
		label: "已加入"
	},
	{
		value: "left",
		label: "已退出"
	},
	{
		value: "unconfirmed",
		label: "待确认"
	}
], di = Object.entries(Le).map(([e, t]) => ({
	value: e,
	label: t
})), fi = Object.entries(Ve).map(([e, t]) => ({
	value: e,
	label: t
}));
function pi(e) {
	let t = [];
	return e.joinRequestId && t.push({
		key: "joinRequestId",
		label: `入组批次：#${e.joinRequestId}`,
		removeLabel: "清除批次过滤"
	}), e.q && t.push({
		key: "q",
		label: `关键词：${e.q}`,
		removeLabel: "清除关键词筛选"
	}), e.invitationState && t.push({
		key: "invitationState",
		label: `邀请状态：${Ie(e.invitationState)}`,
		removeLabel: "清除邀请状态筛选"
	}), e.membershipState && t.push({
		key: "membershipState",
		label: `成员状态：${Ne(e.membershipState)}`,
		removeLabel: "清除成员状态筛选"
	}), e.executionStatus && t.push({
		key: "executionStatus",
		label: `执行状态：${ze(e.executionStatus)}`,
		removeLabel: "清除执行状态筛选"
	}), e.stage && t.push({
		key: "stage",
		label: `阶段：${He(e.stage)}`,
		removeLabel: "清除阶段筛选"
	}), t;
}
// src/features/teams/useTeamInvitationFilters.ts
function mi(e, t, n) {
	let r = E(() => pi(e.filters)), i = E(() => r.value.length > 0);
	function a(t) {
		e.filters.q = t, e.page = 1, n();
	}
	let { searchDraft: o, setSearchDraft: s, resetSearchDraft: c, submitSearch: l, flushPendingSearch: u, compositionStart: d, compositionEnd: f } = zn(() => e.filters.q, a);
	function p() {
		c(), e.filters.q && a("");
	}
	function m(r) {
		r === "q" ? p() : (r === "joinRequestId" ? (e.filters.joinRequestId = "", t.clearJoinRequest()) : r === "invitationState" ? e.filters.invitationState = "" : r === "membershipState" ? e.filters.membershipState = "" : r === "executionStatus" ? e.filters.executionStatus = "" : r === "stage" && (e.filters.stage = ""), e.page = 1, n());
	}
	function h() {
		c(), e.filters.q = "", e.filters.invitationState = "", e.filters.membershipState = "", e.filters.executionStatus = "", e.filters.stage = "", e.filters.joinRequestId && (e.filters.joinRequestId = "", t.clearJoinRequest()), e.page = 1, n();
	}
	function g(t, r) {
		e.filters[t] = r, e.page = 1, n();
	}
	function _(t, r) {
		e.filters[t] = r, e.page = 1, n();
	}
	function v() {
		e.filters.invitationState = "", e.filters.membershipState = "", e.page = 1, t.closeFilters(), n();
	}
	function y() {
		e.filters.executionStatus = "", e.filters.stage = "", e.page = 1, t.closeFilters(), n();
	}
	return {
		activeFilterChips: r,
		isFiltered: i,
		searchDraft: o,
		setSearchDraft: s,
		resetSearchDraft: c,
		submitSearch: l,
		flushPendingSearch: u,
		compositionStart: d,
		compositionEnd: f,
		removeFilter: m,
		clearAllFilters: h,
		clearSearch: p,
		applyBusinessFilter: g,
		applyExecutionFilter: _,
		clearBusinessFilters: v,
		clearExecutionFilters: y
	};
}
// src/features/teams/useTeamInvitationSelection.ts
function hi(e) {
	let t = k(/* @__PURE__ */ new Set()), n = k(/* @__PURE__ */ new Set()), r = E(() => e.value.length > 0 && e.value.every((e) => t.value.has(e.id))), i = E(() => !r.value && e.value.some((e) => t.value.has(e.id))), a = E(() => t.value.size ? n.value.size === 0 : e.value.some((e) => !We(e))), o = E(() => {
		let r = t.value.size, i = n.value.size;
		return r && i ? i === r ? "批量重试发送" : "批量重试处理" : !r && e.value.length && e.value.every(We) ? "批量重试发送" : "批量重跑";
	});
	function s(r) {
		let i = new Set(t.value), a = new Set(n.value);
		for (let t of e.value) r ? (i.add(t.id), We(t) && a.add(t.id)) : (i.delete(t.id), a.delete(t.id));
		t.value = i, n.value = a;
	}
	function c(e, r) {
		let i = new Set(t.value), a = new Set(n.value);
		r ? (i.add(e.id), We(e) && a.add(e.id)) : (i.delete(e.id), a.delete(e.id)), t.value = i, n.value = a;
	}
	function l() {
		t.value = /* @__PURE__ */ new Set(), n.value = /* @__PURE__ */ new Set();
	}
	return {
		selectedIds: t,
		selectedInviteOnlyIds: n,
		pageSelected: r,
		pageIndeterminate: i,
		showBulkContinue: a,
		bulkRetryLabel: o,
		toggleSelectAllPage: s,
		toggleSelectRow: c,
		clearSelection: l
	};
}
// src/features/teams/useTeamInvitationsList.ts
function gi(e, t) {
	let n = Gn(() => e.visible), r = _({
		page: 1,
		pageSize: 20,
		filters: {
			q: "",
			invitationState: "",
			membershipState: "",
			executionStatus: "",
			stage: "",
			joinRequestId: e.joinRequestId || ""
		}
	}), i = k(!1), a = k(!1), o = k(""), s = k([]), c = k(0), l = k({}), d = k(e.joinRequestId || ""), f = k(!!e.joinRequestId), p = k(/* @__PURE__ */ new Set()), m = hi(s), { clearSelection: h } = m, g = null, v = 0;
	function y() {
		v += 1, g?.abort(), g = null;
	}
	let b = Rn(r, U, y), x = 0;
	function S() {
		let t = e.teamId, n = x;
		return {
			teamId: t,
			current: () => n === x && t === e.teamId
		};
	}
	let { activeFilterChips: w, isFiltered: T, searchDraft: E, setSearchDraft: D, resetSearchDraft: O, submitSearch: A, flushPendingSearch: j, compositionStart: M, compositionEnd: N, removeFilter: P, clearAllFilters: F, clearSearch: I, applyBusinessFilter: L, applyExecutionFilter: R, clearBusinessFilters: z, clearExecutionFilters: B } = mi(r, t, b.scheduleRead), { setPage: V, setSize: H } = b;
	async function U(t = {}) {
		if (!b.startRead(t.silent) || !n.value || !e.teamId) return;
		g?.abort();
		let a = new AbortController();
		g = a;
		let u = ++v, p = e.teamId;
		t.silent || (i.value = !0), o.value = "";
		let m = {
			pageSize: r.pageSize,
			filters: { ...r.filters }
		}, h = { includeFacets: t.includeFacets }, _ = () => !a.signal.aborted && u === v && e.teamId === p;
		try {
			let n = await b.readPage((t) => ii(e.api, p, {
				...m,
				page: t
			}, h, a.signal), _, {
				silent: t.silent,
				clearRows: () => {
					s.value = [];
				}
			});
			if (!n || !_()) return;
			let r = n.response;
			s.value = n.outOfRange ? [] : r.items, n.outOfRange && (o.value = Ln), c.value = r.total;
			let i = d.value;
			if (i && !n.outOfRange) {
				let t = await ai(e.api, p, i, a.signal);
				if (!_()) return;
				d.value === i && (f.value = ["preparing", ...Re].includes(t.request.status));
			}
			let u = oi(r.facets);
			u && (l.value = u);
		} catch (e) {
			if (!_()) return;
			let n = e instanceof Error ? e.message : "加载邀请与入组记录失败";
			t.silent || (o.value = n);
		} finally {
			g === a && (g = null), u === v && (i.value = !1);
		}
	}
	return ci({
		visible: () => e.visible,
		shouldPoll: () => f.value || s.value.some((e) => Re.has(e.latest_execution.status)),
		onPoll: async () => {
			let r = e.teamId, i = v, a = U({
				silent: !0,
				includeFacets: !1
			}), o = v;
			await a, o !== i && n.value && e.teamId === r && o === v && t.refreshTeam();
		},
		onResume: !1,
		intervalMs: 3e3
	}), u([() => e.teamId, () => e.joinRequestId], ([e, t], [n]) => {
		let i = t || "", o = e !== n;
		(o || i !== r.filters.joinRequestId) && (o && (x += 1, p.value = /* @__PURE__ */ new Set(), a.value = !1, O(r.filters.q), h(), s.value = [], c.value = 0, l.value = {}), r.filters.joinRequestId = i, d.value = i, f.value = !!i, r.page = 1, n === void 0 ? U() : b.scheduleRead());
	}, { immediate: !0 }), u(n, (e) => {
		e ? b.scheduleRead(j) : (b.cancel(), y(), i.value = !1);
	}, { flush: "sync" }), C(() => {
		x += 1, y();
	}), {
		setSearchDraft: D,
		submitSearch: A,
		compositionStart: M,
		compositionEnd: N,
		query: r,
		searchDraft: E,
		loading: i,
		bulkBusy: a,
		error: o,
		items: s,
		total: c,
		facets: l,
		trackedRequestId: d,
		requestActive: f,
		actingIds: p,
		...m,
		activeFilterChips: w,
		isFiltered: T,
		operationScope: S,
		fetchInvitations: U,
		removeFilter: P,
		clearAllFilters: F,
		clearSearch: I,
		applyBusinessFilter: L,
		applyExecutionFilter: R,
		handlePageChange: V,
		handleSizeChange: H,
		clearBusinessFilters: z,
		clearExecutionFilters: B
	};
}
// src/features/teams/useTeamInvitationActions.ts
function _i(e, t, n) {
	let { actingIds: r, bulkBusy: i, trackedRequestId: a, requestActive: o, selectedIds: s, selectedInviteOnlyIds: c, bulkRetryLabel: l, operationScope: u, clearSelection: d, fetchInvitations: f } = t;
	async function p(t) {
		if (We(t)) return;
		let i = u(), s = new Set(r.value);
		s.add(t.id), r.value = s;
		try {
			let r = await e.api.continueInvitation(i.teamId, t.id);
			if (!i.current()) return;
			a.value = r.id, o.value = !0, e.callbacks.notify(r.reused ? `已复用当前进行中的入组执行（${t.email_snapshot}）` : `已受理继续加入（${t.email_snapshot}）`), await f({
				silent: !0,
				includeFacets: !1
			}), i.current() && n();
		} catch (t) {
			if (!i.current()) return;
			e.callbacks.notify(t instanceof Error ? t.message : "继续加入提交失败");
		} finally {
			if (i.current()) {
				let e = new Set(r.value);
				e.delete(t.id), r.value = e;
			}
		}
	}
	async function m(t) {
		let i = u(), s = new Set(r.value);
		s.add(t.id), r.value = s;
		try {
			let r = await e.api.retryInvitation(i.teamId, t.id);
			if (!i.current()) return;
			a.value = r.id, o.value = !0, e.callbacks.notify(r.reused ? `已复用当前活跃执行（${t.email_snapshot}）` : We(t) ? `已受理重新发送邀请（${t.email_snapshot}），由对方自行接受` : `已创建重跑任务（${t.email_snapshot}）`), await f({
				silent: !0,
				includeFacets: !1
			}), i.current() && n();
		} catch (n) {
			if (!i.current()) return;
			e.callbacks.notify(n instanceof Error ? n.message : We(t) ? "重试发送提交失败" : "重跑提交失败");
		} finally {
			if (i.current()) {
				let e = new Set(r.value);
				e.delete(t.id), r.value = e;
			}
		}
	}
	async function h() {
		let t = [...s.value];
		if (!t.length || i.value || c.value.size) return;
		let r = u();
		i.value = !0;
		try {
			let i = await e.api.continueInvitationsBulk(r.teamId, t);
			if (!r.current()) return;
			a.value = i.id, o.value = !0, e.callbacks.notify(`批量继续加入已持久受理 ${i.counts.unique_count} 项，等待后台逐项处理`), d(), await f({
				silent: !0,
				includeFacets: !1
			}), r.current() && n();
		} catch (t) {
			if (!r.current()) return;
			e.callbacks.notify(t instanceof Error ? t.message : "批量继续加入失败");
		} finally {
			r.current() && (i.value = !1);
		}
	}
	async function g() {
		let t = [...s.value];
		if (!t.length || i.value) return;
		let r = l.value, p = c.value.size === t.length, m = u();
		i.value = !0;
		try {
			let i = await e.api.retryInvitationsBulk(m.teamId, t);
			if (!m.current()) return;
			a.value = i.id, o.value = !0, e.callbacks.notify(`${r}已持久受理 ${i.counts.unique_count} 项，${p ? "由对方自行接受邀请" : "等待后台逐项处理"}`), d(), await f({
				silent: !0,
				includeFacets: !1
			}), m.current() && n();
		} catch (t) {
			if (!m.current()) return;
			e.callbacks.notify(t instanceof Error ? t.message : `${r}失败`);
		} finally {
			m.current() && (i.value = !1);
		}
	}
	return {
		handleContinueRow: p,
		handleRetryRow: m,
		handleBulkContinue: h,
		handleBulkRetry: g
	};
}
// src/features/teams/useTeamTableTools.ts
function vi(e, t, n) {
	return {
		mobileFilters: i("mobileFilters"),
		selection: E(() => ({
			label: t,
			checked: e.pageSelected,
			indeterminate: e.pageIndeterminate,
			disabled: n()
		}))
	};
}
// src/features/teams/TeamInvitationsFilters.vue?vue&type=script&setup=true&lang.ts
var yi = { scope: "col" }, bi = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, xi = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], Si = { scope: "col" }, Ci = { style: {
	display: "grid",
	gap: "10px"
} }, wi = { class: "tm-field" }, Ti = ["value"], Ei = ["value"], Di = { class: "tm-field" }, Oi = ["value"], ki = ["value"], Ai = { class: "list-filter-actions" }, ji = { scope: "col" }, Mi = { style: {
	display: "grid",
	gap: "10px"
} }, Ni = { class: "tm-field" }, Pi = ["value"], Fi = ["value"], Ii = { class: "tm-field" }, Li = ["value"], Ri = ["value"], zi = { class: "list-filter-actions" }, Bi = { scope: "col" }, Vi = { scope: "col" }, Hi = /* @__PURE__ */ n({
	__name: "TeamInvitationsFilters",
	props: {
		filters: {},
		facets: {},
		visible: { type: Boolean },
		openFilter: {},
		selection: {},
		mobileFilters: {}
	},
	emits: [
		"select-page",
		"filter",
		"business",
		"execution",
		"clear-business",
		"clear-execution",
		"resize",
		"nudge"
	],
	setup(e, { emit: t }) {
		let n = e, i = t;
		function s(e, t) {
			let r = n.facets[e];
			if (!r) return null;
			let i = r.find((e) => e.value === t);
			return i ? i.count : null;
		}
		return (t, n) => (r(), F("thead", null, [x("tr", null, [
			x("th", yi, [x("span", bi, [e.mobileFilters ? f("", !0) : (r(), F("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, xi)), n[21] ||= x("span", null, "目标账号", -1)]), l(X, {
				label: "目标账号",
				onStart: n[1] ||= (e) => i("resize", 0, e),
				onNudge: n[2] ||= (e) => i("nudge", 0, e)
			})]),
			x("th", Si, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "业务事实",
				active: !!(e.filters.invitationState || e.filters.membershipState),
				summary: [e.filters.invitationState ? P(Ie)(e.filters.invitationState) : "", e.filters.membershipState ? P(Ne)(e.filters.membershipState) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "business",
				"onUpdate:open": n[7] ||= (e) => i("filter", e ? "business" : null)
			}, {
				default: a(() => [x("div", Ci, [
					x("label", wi, [n[23] ||= x("span", { class: "tm-field__label" }, "邀请状态", -1), x("select", {
						value: e.filters.invitationState,
						"aria-label": "筛选邀请状态",
						onChange: n[3] ||= (e) => i("business", "invitationState", e.target.value)
					}, [n[22] ||= x("option", { value: "" }, "全部邀请状态", -1), (r(!0), F(g, null, o(P(li), (e) => (r(), F("option", {
						key: e.value,
						value: e.value
					}, S(e.label) + S(s("invitationState", e.value) === null ? "" : ` (${s("invitationState", e.value)})`), 9, Ei))), 128))], 40, Ti)]),
					x("label", Di, [n[25] ||= x("span", { class: "tm-field__label" }, "成员状态", -1), x("select", {
						value: e.filters.membershipState,
						"aria-label": "筛选成员状态",
						onChange: n[4] ||= (e) => i("business", "membershipState", e.target.value)
					}, [n[24] ||= x("option", { value: "" }, "全部成员状态", -1), (r(!0), F(g, null, o(P(ui), (e) => (r(), F("option", {
						key: e.value,
						value: e.value
					}, S(e.label) + S(s("membershipState", e.value) === null ? "" : ` (${s("membershipState", e.value)})`), 9, ki))), 128))], 40, Oi)]),
					x("div", Ai, [x("button", {
						type: "button",
						onClick: n[5] ||= (e) => i("clear-business")
					}, "清除"), x("button", {
						type: "button",
						class: "list-filter-primary",
						onClick: n[6] ||= (e) => i("filter", null)
					}, "完成")])
				])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(X, {
				label: "业务事实",
				onStart: n[8] ||= (e) => i("resize", 1, e),
				onNudge: n[9] ||= (e) => i("nudge", 1, e)
			})]),
			x("th", ji, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "执行与阶段",
				active: !!(e.filters.executionStatus || e.filters.stage),
				summary: [e.filters.executionStatus ? P(ze)(e.filters.executionStatus) : "", e.filters.stage ? P(He)(e.filters.stage) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "execution",
				"onUpdate:open": n[14] ||= (e) => i("filter", e ? "execution" : null)
			}, {
				default: a(() => [x("div", Mi, [
					x("label", Ni, [n[27] ||= x("span", { class: "tm-field__label" }, "执行状态", -1), x("select", {
						value: e.filters.executionStatus,
						"aria-label": "筛选执行状态",
						onChange: n[10] ||= (e) => i("execution", "executionStatus", e.target.value)
					}, [n[26] ||= x("option", { value: "" }, "全部执行状态", -1), (r(!0), F(g, null, o(P(di), (e) => (r(), F("option", {
						key: e.value,
						value: e.value
					}, S(e.label) + S(s("executionStatus", e.value) === null ? "" : ` (${s("executionStatus", e.value)})`), 9, Fi))), 128))], 40, Pi)]),
					x("label", Ii, [n[29] ||= x("span", { class: "tm-field__label" }, "当前阶段", -1), x("select", {
						value: e.filters.stage,
						"aria-label": "筛选当前阶段",
						onChange: n[11] ||= (e) => i("execution", "stage", e.target.value)
					}, [n[28] ||= x("option", { value: "" }, "全部阶段", -1), (r(!0), F(g, null, o(P(fi), (e) => (r(), F("option", {
						key: e.value,
						value: e.value
					}, S(e.label) + S(s("stage", e.value) === null ? "" : ` (${s("stage", e.value)})`), 9, Ri))), 128))], 40, Li)]),
					x("div", zi, [x("button", {
						type: "button",
						onClick: n[12] ||= (e) => i("clear-execution")
					}, "清除"), x("button", {
						type: "button",
						class: "list-filter-primary",
						onClick: n[13] ||= (e) => i("filter", null)
					}, "完成")])
				])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(X, {
				label: "执行与阶段",
				onStart: n[15] ||= (e) => i("resize", 2, e),
				onNudge: n[16] ||= (e) => i("nudge", 2, e)
			})]),
			x("th", Bi, [n[30] ||= I(" 结果摘要 ", -1), l(X, {
				label: "结果摘要",
				onStart: n[17] ||= (e) => i("resize", 3, e),
				onNudge: n[18] ||= (e) => i("nudge", 3, e)
			})]),
			x("th", Vi, [n[31] ||= I(" 时间 ", -1), l(X, {
				label: "时间",
				onStart: n[19] ||= (e) => i("resize", 4, e),
				onNudge: n[20] ||= (e) => i("nudge", 4, e)
			})]),
			n[32] ||= x("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Ui = { "data-label": "目标账号" }, Wi = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Gi = ["aria-label", "checked"], Ki = { class: "tm-cell-stack" }, qi = { class: "tm-cell-primary" }, Ji = ["title"], Yi = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Xi = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Zi = { "data-label": "业务事实" }, Qi = { class: "tm-cell-stack" }, $i = { class: "tm-cell-primary" }, ea = { class: "tm-cell-sub" }, ta = { "data-label": "执行与阶段" }, na = { class: "tm-cell-stack" }, ra = { class: "tm-cell-primary" }, ia = {
	key: 0,
	class: "tm-badge__dot"
}, aa = ["title"], oa = { "data-label": "结果摘要" }, sa = { key: 0 }, ca = { class: "tm-mono" }, la = { "data-label": "时间" }, ua = { class: "tm-cell-stack" }, da = { class: "tm-cell-sub" }, fa = { class: "tm-cell-sub" }, pa = { "data-label": "操作" }, ma = { class: "tm-row-actions" }, ha = ["disabled"], ga = ["disabled"], _a = {
	key: 3,
	class: "tm-cell-sub"
}, va = /* @__PURE__ */ n({
	__name: "TeamInvitationRow",
	props: {
		row: {},
		selected: { type: Boolean },
		acting: { type: Boolean },
		formatDateTime: { type: Function }
	},
	emits: [
		"select",
		"continue",
		"retry",
		"task",
		"account"
	],
	setup(e, { emit: t }) {
		let n = t;
		function i(e) {
			return `tm-badge--${e}`;
		}
		return (t, o) => (r(), F("tr", { class: y({ "is-selected": e.selected }) }, [
			x("td", Ui, [x("div", Wi, [x("input", {
				type: "checkbox",
				style: { "margin-top": "3px" },
				"aria-label": `选择邀请记录 ${e.row.email_snapshot}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.row, t.target.checked)
			}, null, 40, Gi), x("div", Ki, [x("div", qi, [x("span", { title: e.row.email_snapshot || void 0 }, S(e.row.email_snapshot || e.row.account?.email || "未返回"), 9, Ji)]), x("div", Yi, [e.row.account?.id ? (r(), F("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn tm-tabular",
				onClick: o[1] ||= (t) => n("account", e.row.account.id)
			}, " #" + S(e.row.account?.id), 1)) : (r(), F(g, { key: 1 }, [o[5] ||= x("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), o[6] ||= x("span", null, "非本系统管理", -1)], 64)), e.row.account?.archived ? (r(), F("span", Xi, "已归档")) : f("", !0)])])])]),
			x("td", Zi, [x("div", Qi, [x("div", $i, [x("span", { class: y(["tm-badge", i(P(Ue)(e.row).tone)]) }, S(P(Ue)(e.row).primary), 3)]), x("div", ea, S(P(Ue)(e.row).secondary), 1)])]),
			x("td", ta, [x("div", na, [x("div", ra, [x("span", { class: y(["tm-badge", i(P(Ge)(e.row).tone)]) }, [P(Re).has(e.row.latest_execution.status) ? (r(), F("span", ia)) : f("", !0), I(" " + S(P(Ge)(e.row).primary), 1)], 2)]), x("div", {
				class: "tm-cell-sub",
				title: P(Ge)(e.row).secondary
			}, S(P(Ge)(e.row).secondary), 9, aa)])]),
			x("td", oa, [l(ae, {
				label: P(Ke)(e.row).label,
				secondary: P(Ke)(e.row).secondary,
				tone: P(Ke)(e.row).tone,
				title: P(Ke)(e.row).detail || P(Ke)(e.row).label
			}, L({ _: 2 }, [P(Ke)(e.row).detail ? {
				name: "details",
				fn: a(() => [e.row.latest_execution.error_info?.code ? (r(), F("p", sa, [o[7] ||= I(" 原因码：", -1), x("span", ca, S(e.row.latest_execution.error_info?.code), 1)])) : f("", !0), x("p", null, S(P(Ke)(e.row).detail), 1)]),
				key: "0"
			} : void 0]), 1032, [
				"label",
				"secondary",
				"tone",
				"title"
			])]),
			x("td", la, [x("div", ua, [x("div", da, " 核验于：" + S(e.row.last_verified_at ? e.formatDateTime(e.row.last_verified_at) : "—"), 1), x("div", fa, "更新于：" + S(e.formatDateTime(e.row.updated_at)), 1)])]),
			x("td", pa, [x("div", ma, [
				e.row.actions.continue.enabled && !P(We)(e.row) ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					disabled: e.acting,
					onClick: o[2] ||= (t) => n("continue", e.row)
				}, " 继续加入 ", 8, ha)) : f("", !0),
				e.row.actions.retry.enabled ? (r(), F("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.acting,
					onClick: o[3] ||= (t) => n("retry", e.row)
				}, S(P(We)(e.row) ? "重试发送" : "重跑"), 9, ga)) : f("", !0),
				e.row.actions.view_task.enabled && e.row.latest_execution.task_id ? (r(), F("button", {
					key: 2,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--ghost",
					onClick: o[4] ||= (t) => n("task", e.row.latest_execution.task_id, e.row.latest_execution.run_id)
				}, " 查看任务 ")) : f("", !0),
				(!e.row.actions.continue.enabled || P(We)(e.row)) && !e.row.actions.retry.enabled && !(e.row.actions.view_task.enabled && e.row.latest_execution.task_id) ? (r(), F("span", _a, " — ")) : f("", !0)
			])])
		], 2));
	}
}), ya = ["aria-busy"], ba = /* @__PURE__ */ n({
	__name: "TeamInvitationsTable",
	props: {
		items: {},
		filters: {},
		facets: {},
		selectedIds: {},
		actingIds: {},
		loading: { type: Boolean },
		error: {},
		isFiltered: { type: Boolean },
		visible: { type: Boolean },
		openFilter: {},
		pageSelected: { type: Boolean },
		pageIndeterminate: { type: Boolean },
		formatDateTime: { type: Function }
	},
	emits: [
		"select-page",
		"filter",
		"business",
		"execution",
		"clear-business",
		"clear-execution",
		"clear-filters",
		"refresh",
		"select",
		"continue",
		"retry",
		"task",
		"account"
	],
	setup(e, { emit: t }) {
		let n = e, { mobileFilters: i, selection: s } = vi(n, "全选当前页邀请记录", () => !n.items.length), c = t, { widths: u, total: d, resize: p, resizeWithKeyboard: m } = Y({
			defaults: [
				215,
				132,
				154,
				178,
				152,
				198
			],
			storageKey: "turb_team_invitations_column_widths_v2",
			min: 90,
			max: 640
		});
		return (t, n) => (r(), F(g, null, [l(q, w({ breakpoint: 680 }, P(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
			default: a(() => [x("div", {
				ref_key: "mobileFilters",
				ref: i,
				style: { display: "contents" }
			}, null, 512)]),
			_: 1
		}, 16), x("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "邀请与入组表格，可横向滚动",
			"aria-busy": e.loading
		}, [x("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: D({ "--ui-table-width": `${P(d)}px` })
		}, [
			n[14] ||= x("caption", { class: "ui-sr-only" }, " 工作区邀请记录与入组状态（严格六列） ", -1),
			x("colgroup", null, [(r(!0), F(g, null, o(P(u), (e, t) => (r(), F("col", {
				key: t,
				style: D({ width: `${e}px` })
			}, null, 4))), 128))]),
			l(Hi, {
				filters: e.filters,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				selection: P(s),
				"mobile-filters": P(i),
				onSelectPage: n[1] ||= (e) => c("select-page", e),
				onFilter: n[2] ||= (e) => c("filter", e),
				onBusiness: n[3] ||= (e, t) => c("business", e, t),
				onExecution: n[4] ||= (e, t) => c("execution", e, t),
				onClearBusiness: n[5] ||= (e) => c("clear-business"),
				onClearExecution: n[6] ||= (e) => c("clear-execution"),
				onResize: P(p),
				onNudge: P(m)
			}, null, 8, [
				"filters",
				"facets",
				"visible",
				"open-filter",
				"selection",
				"mobile-filters",
				"onResize",
				"onNudge"
			]),
			x("tbody", null, [(r(!0), F(g, null, o(e.items, (t) => (r(), b(va, {
				key: t.id,
				row: t,
				selected: e.selectedIds.has(t.id),
				acting: e.actingIds.has(t.id),
				"format-date-time": e.formatDateTime,
				onSelect: n[7] ||= (e, t) => c("select", e, t),
				onContinue: n[8] ||= (e) => c("continue", e),
				onRetry: n[9] ||= (e) => c("retry", e),
				onTask: n[10] ||= (e, t) => c("task", e, t),
				onAccount: n[11] ||= (e) => c("account", e)
			}, null, 8, [
				"row",
				"selected",
				"acting",
				"format-date-time"
			]))), 128)), e.items.length ? f("", !0) : (r(), b(J, {
				key: 0,
				colspan: 6,
				loading: e.loading,
				error: e.error,
				"loading-title": "正在加载邀请与入组记录",
				"loading-text": "同步当前工作区的远端邀请与入组进度",
				"error-title": "加载邀请记录失败",
				title: e.isFiltered ? "没有匹配的邀请记录" : "暂无邀请与入组记录",
				text: e.isFiltered ? "可调整搜索或筛选条件后重试。" : "可通过「加入账号」或「邀请外部账号」发起邀请，也可同步工作区读取已有邀请。",
				"retry-label": "重试",
				onRetry: n[13] ||= (e) => c("refresh")
			}, {
				default: a(() => [!e.loading && !e.error && e.isFiltered ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[12] ||= (e) => c("clear-filters")
				}, " 清除筛选条件 ")) : f("", !0)]),
				_: 1
			}, 8, [
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 4)], 8, ya)], 64));
	}
}), xa = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, Sa = { class: "ui-list-count" }, Ca = { key: 0 }, wa = { class: "tm-search-box" }, Ta = ["value"], Ea = ["disabled"], Da = ["disabled"], Oa = ["disabled"], ka = {
	key: 0,
	class: "ui-list-bulkbar"
}, Aa = { class: "ui-list-bulkbar__count" }, ja = /* @__PURE__ */ n({
	__name: "TeamInvitationsTab",
	props: {
		api: {},
		teamId: {},
		visible: { type: Boolean },
		callbacks: {},
		joinRequestId: {}
	},
	emits: ["refresh-team", "clear-join-request"],
	setup(e, { expose: t, emit: n }) {
		let i = e, o = n, s = k(null), c = () => o("refresh-team"), u = gi(i, {
			clearJoinRequest: () => o("clear-join-request"),
			refreshTeam: c,
			closeFilters: () => {
				s.value = null;
			}
		}), { query: d, searchDraft: p, loading: m, bulkBusy: g, error: _, items: v, total: y, facets: b, selectedIds: C, actingIds: w, pageSelected: T, pageIndeterminate: E, showBulkContinue: D, bulkRetryLabel: O, activeFilterChips: A, isFiltered: j, toggleSelectAllPage: M, toggleSelectRow: N, clearSelection: L, fetchInvitations: R, removeFilter: z, clearAllFilters: B, clearSearch: V, applyBusinessFilter: H, applyExecutionFilter: U, handlePageChange: ee, handleSizeChange: W, submitSearch: G, setSearchDraft: te, compositionStart: K, compositionEnd: q, clearBusinessFilters: J, clearExecutionFilters: Y } = u, { handleContinueRow: X, handleRetryRow: ae, handleBulkContinue: oe, handleBulkRetry: se } = _i(i, u, c);
		return t({ refresh: () => R() }), (t, n) => (r(), F("section", xa, [
			l(ie, { filtered: P(j) }, {
				actions: a(() => [
					P(D) ? (r(), F("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !P(C).size || P(g),
						onClick: n[5] ||= (e) => void P(oe)()
					}, S(P(g) ? "处理中…" : "批量继续加入"), 9, Ea)) : f("", !0),
					x("button", {
						type: "button",
						class: "tm-btn",
						disabled: !P(C).size || P(g),
						onClick: n[6] ||= (e) => void P(se)()
					}, S(P(O)), 9, Da),
					x("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P(m),
						onClick: n[7] ||= (e) => void P(R)()
					}, S(P(m) ? "刷新中…" : "刷新"), 9, Oa)
				]),
				default: a(() => [
					x("span", Sa, [I(" 共 " + S(P(y).toLocaleString()) + " 条邀请记录 ", 1), P(C).size ? (r(), F("small", Ca, "已选 " + S(P(C).size) + " 项", 1)) : f("", !0)]),
					x("div", wa, [
						n[15] ||= x("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [x("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), x("path", { d: "m10.5 10.5 3 3" })], -1),
						x("input", {
							value: P(p),
							type: "search",
							"aria-label": "搜索邀请记录",
							placeholder: "搜索邮箱 / 本地账号 ID",
							onInput: n[0] ||= (...e) => P(te) && P(te)(...e),
							onKeydown: n[1] ||= h((...e) => P(G) && P(G)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => P(K) && P(K)(...e),
							onCompositionend: n[3] ||= (...e) => P(q) && P(q)(...e)
						}, null, 40, Ta),
						P(p) ? (r(), F("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => P(V) && P(V)(...e)
						}, " × ")) : f("", !0)
					]),
					l(ne, {
						items: P(A),
						onRemove: P(z)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			P(C).size ? (r(), F("div", ka, [x("span", Aa, "已跨页选中 " + S(P(C).size) + " 条邀请记录", 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => P(L) && P(L)(...e)
			}, "清空选择")])) : f("", !0),
			l(ba, {
				items: P(v),
				filters: P(d).filters,
				facets: P(b),
				"selected-ids": P(C),
				"acting-ids": P(w),
				loading: P(m),
				error: P(_),
				"is-filtered": P(j),
				visible: e.visible,
				"open-filter": s.value,
				"page-selected": P(T),
				"page-indeterminate": P(E),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: P(M),
				onSelect: P(N),
				onFilter: n[9] ||= (e) => s.value = e,
				onBusiness: P(H),
				onExecution: P(U),
				onClearBusiness: P(J),
				onClearExecution: P(Y),
				onClearFilters: P(B),
				onRefresh: n[10] ||= (e) => void P(R)(),
				onContinue: n[11] ||= (e) => void P(X)(e),
				onRetry: n[12] ||= (e) => void P(ae)(e),
				onTask: n[13] ||= (t, n) => e.callbacks.openTask(t, n),
				onAccount: n[14] ||= (t) => e.callbacks.openAccountDetail(t)
			}, null, 8, [
				"items",
				"filters",
				"facets",
				"selected-ids",
				"acting-ids",
				"loading",
				"error",
				"is-filtered",
				"visible",
				"open-filter",
				"page-selected",
				"page-indeterminate",
				"format-date-time",
				"onSelectPage",
				"onSelect",
				"onBusiness",
				"onExecution",
				"onClearBusiness",
				"onClearExecution",
				"onClearFilters"
			]),
			l(re, {
				page: P(d).page,
				size: P(d).pageSize,
				total: P(y),
				busy: P(m),
				label: "邀请记录分页",
				"onUpdate:page": P(ee),
				"onUpdate:size": P(W)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]));
	}
}), Ma = ["aria-busy"], Na = { class: "tm-dialog__head" }, Pa = {
	id: "teamMemberRolesDialogTitle",
	class: "tm-dialog__title"
}, Fa = {
	key: 0,
	class: "tm-dialog__desc"
}, Ia = {
	key: 1,
	class: "tm-dialog__desc"
}, La = ["aria-label"], Ra = ["id"], za = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Ba = { class: "tm-cell-stack" }, Va = { class: "tm-cell-sub" }, Ha = {
	key: 0,
	class: "tm-cell-sub"
}, Ua = {
	key: 1,
	class: "tm-field"
}, Wa = ["disabled", "aria-describedby"], Ga = ["value", "disabled"], Ka = {
	key: 2,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, qa = {
	key: 3,
	class: "tm-field__hint"
}, Ja = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ya = { class: "tm-banner__copy" }, Xa = { class: "tm-dialog__foot" }, Za = {
	key: 0,
	class: "tm-field__hint"
}, Qa = {
	key: 1,
	class: "tm-field__hint"
}, $a = { class: "tm-dialog__foot-right" }, eo = ["form", "disabled"], to = /* @__PURE__ */ n({
	__name: "TeamMemberRolesModal",
	props: {
		api: {},
		teamId: {},
		managerAccountId: {},
		members: {},
		open: { type: Boolean },
		visible: { type: Boolean },
		action: {}
	},
	emits: ["close", "accepted"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = k(), s = E(() => n.open && n.visible), c = E(() => n.action === "leave"), l = E(() => c.value ? "teamMemberLeaveForm" : "teamMemberRolesForm");
		W(a, () => s.value, () => n.visible);
		let d = k("member"), m = k(!1), h = k(""), _ = [
			"owner",
			"admin",
			"member"
		], v = E(() => !!n.managerAccountId && n.members.some((e) => e.account?.id === n.managerAccountId)), b = E(() => n.members.length > 0 && n.members.every(we)), w = E(() => v.value && d.value !== "owner"), D = E(() => n.members.map((e) => ({
			member: e,
			reason: Te(e, n.managerAccountId)
		}))), O = E(() => D.value.filter((e) => !e.reason).length), A = E(() => m.value || !n.members.length || (c.value ? O.value !== n.members.length : !b.value || w.value)), M = 0, N = null;
		function I() {
			M += 1, N?.abort(), N = null, m.value = !1, h.value = "";
		}
		u([
			() => n.open,
			() => n.teamId,
			() => n.visible,
			() => n.members,
			() => n.action
		], () => {
			I();
			let e = n.members[0]?.role;
			d.value = v.value ? "owner" : _.includes(e) ? e : "member";
		}, {
			flush: "sync",
			immediate: !0
		}), C(I);
		function L() {
			I(), i("close");
		}
		async function R() {
			if (!s.value || A.value) return;
			let e = n.teamId, t = n.members.map((e) => e.id), r = d.value, a = M, o = new AbortController();
			N = o;
			let l = () => a === M && s.value && n.teamId === e && !o.signal.aborted;
			m.value = !0, h.value = "";
			try {
				let a = c.value ? await n.api.leaveMembers(e, { member_ids: t }, o.signal) : await n.api.changeMemberRoles(e, {
					member_ids: t,
					role: r
				}, o.signal);
				if (!l()) return;
				i("accepted", a), i("close");
			} catch (e) {
				if (!l()) return;
				h.value = e instanceof Error ? e.message : c.value ? "退出请求提交失败，请重试" : "角色调整请求提交失败，请重试";
			} finally {
				l() && (m.value = !1), N === o && (N = null);
			}
		}
		function z(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && L();
		}
		return (t, n) => (r(), F("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog",
			"aria-labelledby": "teamMemberRolesDialogTitle",
			"aria-busy": m.value,
			onCancel: T(L, ["prevent"]),
			onClick: z
		}, [
			x("div", Na, [x("div", null, [x("h3", Pa, S(c.value ? "退出工作区" : "调整成员角色"), 1), c.value ? (r(), F("p", Fa, " 已选 " + S(e.members.length) + " 名成员，可退出 " + S(O.value) + " 名，无法退出 " + S(e.members.length - O.value) + " 名。 ", 1)) : (r(), F("p", Ia, "将调整所选 " + S(e.members.length) + " 名成员的工作区角色。", 1))]), x("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": c.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: L
			}, " × ", 8, La)]),
			x("form", {
				id: l.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: T(R, ["prevent"])
			}, [
				c.value ? (r(), F("div", za, [...n[1] ||= [x("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : f("", !0),
				x("div", Ba, [(r(!0), F(g, null, o(D.value, (e) => (r(), F("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [x("span", Va, S(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + S(P(Q)(e.member.role)), 1), c.value && e.reason ? (r(), F("span", Ha, S(e.reason), 1)) : f("", !0)]))), 128))]),
				c.value ? f("", !0) : (r(), F("label", Ua, [n[2] ||= x("span", { class: "tm-field__label" }, "目标角色", -1), j(x("select", {
					"onUpdate:modelValue": n[0] ||= (e) => d.value = e,
					name: "member-role-target",
					disabled: m.value,
					"aria-describedby": v.value ? "teamMemberRolesManagerHint" : void 0
				}, [(r(), F(g, null, o(_, (e) => x("option", {
					key: e,
					value: e,
					disabled: v.value && e !== "owner"
				}, S(P(Q)(e)), 9, Ga)), 64))], 8, Wa), [[p, d.value]])])),
				!c.value && v.value ? (r(), F("p", Ka, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : f("", !0),
				c.value && O.value !== e.members.length ? (r(), F("p", qa, " 请返回列表调整所选成员后再提交。 ")) : f("", !0),
				n[3] ||= x("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				h.value ? (r(), F("div", Ja, [x("div", Ya, S(h.value), 1)])) : f("", !0)
			], 40, Ra),
			x("div", Xa, [c.value ? (r(), F("span", Za, "所选 " + S(e.members.length) + " 名成员", 1)) : (r(), F("span", Qa, S(e.members.length) + " 名成员 → " + S(P(Q)(d.value)), 1)), x("div", $a, [x("button", {
				type: "button",
				class: "tm-btn",
				onClick: L
			}, "取消"), x("button", {
				type: "submit",
				form: l.value,
				class: y(["tm-btn tm-btn--primary", { "tm-btn--danger": c.value }]),
				disabled: A.value
			}, S(m.value ? "提交中…" : c.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${P(Q)(d.value)}`), 11, eo)])])
		], 40, Ma));
	}
}), no = ["aria-busy"], ro = { class: "tm-dialog__head" }, io = { class: "tm-dialog__desc" }, ao = { class: "tm-cell-stack" }, oo = { class: "tm-cell-sub" }, so = {
	key: 0,
	class: "tm-cell-sub"
}, co = {
	key: 0,
	class: "tm-field__hint"
}, lo = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, uo = { class: "tm-banner__copy" }, fo = { class: "tm-dialog__foot" }, po = { class: "tm-field__hint" }, mo = { class: "tm-dialog__foot-right" }, ho = ["disabled"], go = /* @__PURE__ */ n({
	__name: "TeamMemberRemoveModal",
	props: {
		api: {},
		teamId: {},
		managerAccountId: {},
		managerEmail: {},
		managerRole: {},
		members: {},
		open: { type: Boolean },
		visible: { type: Boolean }
	},
	emits: ["close", "accepted"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = k(), s = E(() => n.open && n.visible);
		W(a, () => s.value, () => n.visible);
		let c = k(!1), l = k(""), d = E(() => n.members.map((e) => ({
			member: e,
			reason: Ee(e, n.managerAccountId, n.managerRole, n.managerEmail)
		}))), p = E(() => d.value.filter((e) => !e.reason).length), m = E(() => c.value || !n.members.length || p.value !== n.members.length), h = 0, _ = null;
		function v() {
			h += 1, _?.abort(), _ = null, c.value = !1, l.value = "";
		}
		u([
			() => n.open,
			() => n.visible,
			() => n.teamId,
			() => n.members,
			() => n.managerAccountId,
			() => n.managerRole,
			() => n.managerEmail
		], v, { flush: "sync" }), C(v);
		function y() {
			v(), i("close");
		}
		async function b() {
			if (!s.value || m.value) return;
			let e = n.teamId, t = n.members.map((e) => e.id), r = h, a = new AbortController();
			_ = a;
			let o = () => r === h && s.value && n.teamId === e && !a.signal.aborted;
			c.value = !0, l.value = "";
			try {
				let r = await n.api.removeMembers(e, { member_ids: t }, a.signal);
				if (!o()) return;
				i("accepted", r), i("close");
			} catch (e) {
				o() && (l.value = e instanceof Error ? e.message : "移出请求提交失败，请重试");
			} finally {
				o() && (c.value = !1), _ === a && (_ = null);
			}
		}
		function w(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && y();
		}
		return (t, n) => (r(), F("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog",
			"aria-labelledby": "teamMemberRemoveDialogTitle",
			"aria-busy": c.value,
			onCancel: T(y, ["prevent"]),
			onClick: w
		}, [
			x("div", ro, [x("div", null, [n[0] ||= x("h3", {
				id: "teamMemberRemoveDialogTitle",
				class: "tm-dialog__title"
			}, "移出成员", -1), x("p", io, " 已选 " + S(e.members.length) + " 名成员，可移出 " + S(p.value) + " 名，无法移出 " + S(e.members.length - p.value) + " 名。 ", 1)]), x("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭移出成员弹窗",
				onClick: y
			}, " × ")]),
			x("form", {
				id: "teamMemberRemoveForm",
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: T(b, ["prevent"])
			}, [
				n[1] ||= x("div", { class: "tm-banner tm-banner--warning" }, [x("div", { class: "tm-banner__copy" }, " 确认后，管理母号会将所选成员移出此工作区，成员将失去该工作区的访问权限。 ")], -1),
				n[2] ||= x("p", { class: "tm-field__hint" }, " 由管理母号执行，无需成员登录凭据；已停用的账号和未关联本地账号的成员也可移出。 ", -1),
				x("div", ao, [(r(!0), F(g, null, o(d.value, (e) => (r(), F("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [x("span", oo, S(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + S(P(Q)(e.member.role)), 1), e.reason ? (r(), F("span", so, S(e.reason), 1)) : f("", !0)]))), 128))]),
				p.value === e.members.length ? f("", !0) : (r(), F("p", co, "请返回列表调整所选成员后再提交。")),
				n[3] ||= x("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重跑，完成后自动刷新成员列表。", -1),
				l.value ? (r(), F("div", lo, [x("div", uo, S(l.value), 1)])) : f("", !0)
			], 32),
			x("div", fo, [x("span", po, "所选 " + S(e.members.length) + " 名成员", 1), x("div", mo, [x("button", {
				type: "button",
				class: "tm-btn",
				onClick: y
			}, "取消"), x("button", {
				type: "submit",
				form: "teamMemberRemoveForm",
				class: "tm-btn tm-btn--danger",
				disabled: m.value
			}, S(c.value ? "提交中…" : `确认移出 ${e.members.length} 名成员`), 9, ho)])])
		], 40, no));
	}
}), _o = [
	{
		value: "owner",
		label: "所有者"
	},
	{
		value: "admin",
		label: "管理员"
	},
	{
		value: "member",
		label: "成员"
	},
	{
		value: "unknown",
		label: "待核验"
	}
], vo = [
	{
		value: "joined",
		label: "已加入"
	},
	{
		value: "left",
		label: "已退出"
	},
	{
		value: "unconfirmed",
		label: "待确认"
	}
], yo = [
	{
		value: "all",
		label: "全部成员"
	},
	{
		value: "linked",
		label: "已关联本地账号"
	},
	{
		value: "unlinked",
		label: "未关联本地账号"
	}
];
function bo(e) {
	let t = [];
	if (e.q && t.push({
		key: "q",
		label: `关键词：${e.q}`,
		removeLabel: "清除关键词筛选"
	}), e.linked !== "all") {
		let n = yo.find((t) => t.value === e.linked)?.label ?? e.linked;
		t.push({
			key: "linked",
			label: `本地账号：${n}`,
			removeLabel: "清除本地账号筛选"
		});
	}
	if (e.role && t.push({
		key: "role",
		label: `角色：${Q(e.role)}`,
		removeLabel: "清除角色筛选"
	}), e.membershipState !== "joined") {
		let n = vo.find((t) => t.value === e.membershipState)?.label ?? Ne(e.membershipState);
		t.push({
			key: "membershipState",
			label: `成员状态：${n}`,
			removeLabel: "恢复默认仅查看已加入"
		});
	}
	return t;
}
// src/features/teams/TeamMembersFilters.vue?vue&type=script&setup=true&lang.ts
var xo = {
	scope: "col",
	class: "ui-col-check"
}, So = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], Co = { scope: "col" }, wo = { scope: "col" }, To = { class: "list-filter-options" }, Eo = [
	"value",
	"checked",
	"onChange"
], Do = { key: 0 }, Oo = { class: "list-filter-actions" }, ko = { scope: "col" }, Ao = { class: "list-filter-options" }, jo = { class: "list-filter-option" }, Mo = ["checked"], No = [
	"value",
	"checked",
	"onChange"
], Po = { key: 0 }, Fo = { class: "list-filter-actions" }, Io = { scope: "col" }, Lo = { class: "list-filter-options" }, Ro = [
	"value",
	"checked",
	"onChange"
], zo = { key: 0 }, Bo = { class: "list-filter-actions" }, Vo = { scope: "col" }, Ho = { scope: "col" }, Uo = /* @__PURE__ */ n({
	__name: "TeamMembersFilters",
	props: {
		filters: {},
		facets: {},
		visible: { type: Boolean },
		openFilter: {},
		selection: {},
		mobileFilters: {}
	},
	emits: [
		"select-page",
		"linked",
		"role",
		"membership",
		"filter",
		"resize",
		"nudge"
	],
	setup(e, { emit: t }) {
		let n = e, i = t;
		function s(e, t) {
			let r = n.facets[e];
			if (!r) return null;
			let i = r.find((e) => e.value === t);
			return i ? i.count : null;
		}
		return (t, n) => (r(), F("thead", null, [x("tr", null, [
			x("th", xo, [e.mobileFilters ? f("", !0) : (r(), F("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, So))]),
			x("th", Co, [n[23] ||= I(" 成员 ", -1), l(X, {
				label: "成员",
				onStart: n[1] ||= (e) => i("resize", 1, e),
				onNudge: n[2] ||= (e) => i("nudge", 1, e)
			})]),
			x("th", wo, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "本地账号",
				active: e.filters.linked !== "all",
				summary: P(yo).find((t) => t.value === e.filters.linked)?.label,
				open: e.visible && e.openFilter === "linked",
				"onUpdate:open": n[5] ||= (e) => i("filter", e ? "linked" : null)
			}, {
				default: a(() => [x("fieldset", To, [n[24] ||= x("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (r(!0), F(g, null, o(P(yo), (t) => (r(), F("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					x("input", {
						type: "radio",
						name: "member-linked",
						value: t.value,
						checked: e.filters.linked === t.value,
						onChange: (e) => i("linked", t.value)
					}, null, 40, Eo),
					x("span", null, S(t.label), 1),
					s("linked", t.value) === null ? f("", !0) : (r(), F("small", Do, S(s("linked", t.value)), 1))
				]))), 128))]), x("div", Oo, [x("button", {
					type: "button",
					onClick: n[3] ||= (e) => i("linked", "all")
				}, "重置"), x("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[4] ||= (e) => i("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(X, {
				label: "本地账号",
				onStart: n[6] ||= (e) => i("resize", 2, e),
				onNudge: n[7] ||= (e) => i("nudge", 2, e)
			})]),
			x("th", ko, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "角色",
				active: !!e.filters.role,
				summary: e.filters.role ? P(Q)(e.filters.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[11] ||= (e) => i("filter", e ? "role" : null)
			}, {
				default: a(() => [x("fieldset", Ao, [
					n[26] ||= x("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
					x("label", jo, [x("input", {
						type: "radio",
						name: "member-role",
						value: "",
						checked: !e.filters.role,
						onChange: n[8] ||= (e) => i("role", "")
					}, null, 40, Mo), n[25] ||= x("span", null, "全部角色", -1)]),
					(r(!0), F(g, null, o(P(_o), (t) => (r(), F("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						x("input", {
							type: "radio",
							name: "member-role",
							value: t.value,
							checked: e.filters.role === t.value,
							onChange: (e) => i("role", t.value)
						}, null, 40, No),
						x("span", null, S(t.label), 1),
						s("role", t.value) === null ? f("", !0) : (r(), F("small", Po, S(s("role", t.value)), 1))
					]))), 128))
				]), x("div", Fo, [x("button", {
					type: "button",
					onClick: n[9] ||= (e) => i("role", "")
				}, "清除"), x("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[10] ||= (e) => i("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(X, {
				label: "角色",
				onStart: n[12] ||= (e) => i("resize", 3, e),
				onNudge: n[13] ||= (e) => i("nudge", 3, e)
			})]),
			x("th", Io, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "成员状态",
				active: e.filters.membershipState !== "joined",
				summary: P(vo).find((t) => t.value === e.filters.membershipState)?.label,
				open: e.visible && e.openFilter === "membershipState",
				"onUpdate:open": n[16] ||= (e) => i("filter", e ? "membershipState" : null)
			}, {
				default: a(() => [x("fieldset", Lo, [n[27] ||= x("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (r(!0), F(g, null, o(P(vo), (t) => (r(), F("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					x("input", {
						type: "radio",
						name: "member-state",
						value: t.value,
						checked: e.filters.membershipState === t.value,
						onChange: (e) => i("membership", t.value)
					}, null, 40, Ro),
					x("span", null, S(t.label), 1),
					s("membershipState", t.value) === null ? f("", !0) : (r(), F("small", zo, S(s("membershipState", t.value)), 1))
				]))), 128))]), x("div", Bo, [x("button", {
					type: "button",
					onClick: n[14] ||= (e) => i("membership", "joined")
				}, "恢复已加入"), x("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[15] ||= (e) => i("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(X, {
				label: "成员状态",
				onStart: n[17] ||= (e) => i("resize", 4, e),
				onNudge: n[18] ||= (e) => i("nudge", 4, e)
			})]),
			x("th", Vo, [n[28] ||= I(" 加入时间 ", -1), l(X, {
				label: "加入时间",
				onStart: n[19] ||= (e) => i("resize", 5, e),
				onNudge: n[20] ||= (e) => i("nudge", 5, e)
			})]),
			x("th", Ho, [n[29] ||= I(" 最近任务 ", -1), l(X, {
				label: "最近任务",
				onStart: n[21] ||= (e) => i("resize", 6, e),
				onNudge: n[22] ||= (e) => i("nudge", 6, e)
			})]),
			n[30] ||= x("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Wo = ["aria-busy"], Go = { class: "ui-col-check" }, Ko = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], qo = { "data-label": "成员" }, Jo = { class: "tm-cell-stack" }, Yo = { class: "tm-cell-primary" }, Xo = ["title"], Zo = { class: "tm-cell-sub" }, Qo = { "data-label": "本地账号" }, $o = {
	key: 0,
	class: "tm-cell-stack"
}, es = { class: "tm-cell-primary" }, ts = ["onClick"], ns = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, rs = {
	key: 0,
	class: "tm-cell-sub"
}, is = {
	key: 1,
	class: "tm-cell-stack"
}, as = { "data-label": "角色" }, os = { "data-label": "成员状态" }, ss = { class: "tm-cell-stack" }, cs = { class: "tm-cell-primary" }, ls = { class: "tm-cell-sub" }, us = { "data-label": "加入时间" }, ds = { class: "ui-time" }, fs = { "data-label": "最近任务" }, ps = ["onClick"], ms = {
	key: 1,
	class: "tm-cell-sub"
}, hs = { "data-label": "操作" }, gs = { class: "tm-row-actions" }, _s = [
	"disabled",
	"title",
	"onClick"
], vs = [
	"disabled",
	"title",
	"onClick"
], ys = [
	"disabled",
	"title",
	"onClick"
], bs = ["onClick"], xs = ["onClick"], Ss = {
	key: 2,
	class: "tm-cell-sub"
}, Cs = /* @__PURE__ */ n({
	__name: "TeamMembersTable",
	props: {
		items: {},
		team: {},
		filters: {},
		facets: {},
		selectedIds: {},
		visible: { type: Boolean },
		openFilter: {},
		loading: { type: Boolean },
		error: {},
		selectableCount: {},
		pageSelected: { type: Boolean },
		pageIndeterminate: { type: Boolean },
		isFiltered: { type: Boolean },
		formatDateTime: { type: Function }
	},
	emits: [
		"select-page",
		"select",
		"linked",
		"role",
		"membership",
		"filter",
		"account",
		"task",
		"roles",
		"leave",
		"remove",
		"refresh",
		"clear-filters"
	],
	setup(e, { emit: t }) {
		let n = e, { mobileFilters: i, selection: s } = vi(n, "全选当前页可调整角色的成员", () => n.loading || !n.selectableCount), c = t, { widths: u, total: d, resize: p, resizeWithKeyboard: m } = Y({
			defaults: [
				36,
				210,
				140,
				88,
				96,
				156,
				126,
				194
			],
			storageKey: "turb_team_members_column_widths_v3",
			min: 36,
			max: 640
		});
		function h(e) {
			return `tm-badge--${e}`;
		}
		return (t, n) => (r(), F(g, null, [l(q, w({ breakpoint: 680 }, P(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
			default: a(() => [x("div", {
				ref_key: "mobileFilters",
				ref: i,
				style: { display: "contents" }
			}, null, 512)]),
			_: 1
		}, 16), x("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "成员表格，可横向滚动",
			"aria-busy": e.loading
		}, [x("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: D({ "--ui-table-width": `${P(d)}px` })
		}, [
			n[9] ||= x("caption", { class: "ui-sr-only" }, " 工作区已同步成员列表 ", -1),
			x("colgroup", null, [(r(!0), F(g, null, o(P(u), (e, t) => (r(), F("col", {
				key: t,
				style: D({ width: `${e}px` })
			}, null, 4))), 128))]),
			l(Uo, {
				filters: e.filters,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				selection: P(s),
				"mobile-filters": P(i),
				onSelectPage: n[1] ||= (e) => c("select-page", e),
				onLinked: n[2] ||= (e) => c("linked", e),
				onRole: n[3] ||= (e) => c("role", e),
				onMembership: n[4] ||= (e) => c("membership", e),
				onFilter: n[5] ||= (e) => c("filter", e),
				onResize: P(p),
				onNudge: P(m)
			}, null, 8, [
				"filters",
				"facets",
				"visible",
				"open-filter",
				"selection",
				"mobile-filters",
				"onResize",
				"onNudge"
			]),
			x("tbody", null, [(r(!0), F(g, null, o(e.items, (t) => (r(), F("tr", { key: t.id }, [
				x("td", Go, [x("input", {
					type: "checkbox",
					"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
					checked: e.selectedIds.has(t.id),
					disabled: e.loading || !P(we)(t),
					title: P(we)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
					onChange: (e) => c("select", t, e.target.checked)
				}, null, 40, Ko)]),
				x("td", qo, [x("div", Jo, [x("div", Yo, [x("span", { title: t.email || void 0 }, S(t.email || "未返回"), 9, Xo)]), x("div", Zo, S(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
				x("td", Qo, [t.account ? (r(), F("div", $o, [x("div", es, [x("button", {
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => c("account", t.account.id)
				}, " #" + S(t.account.id), 9, ts), t.account.archived ? (r(), F("span", ns, "已归档")) : f("", !0)]), t.account.email && t.account.email !== t.email ? (r(), F("div", rs, S(t.account.email), 1)) : f("", !0)])) : (r(), F("div", is, [...n[8] ||= [x("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), x("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
				x("td", as, [x("span", { class: y(["tm-badge", h(P(Xe)(t.role))]) }, S(P(Q)(t.role)), 3)]),
				x("td", os, [x("div", ss, [x("div", cs, [x("span", { class: y(["tm-badge", h(P(Pe)(t.membership_state))]) }, S(P(Ne)(t.membership_state)), 3)]), x("div", ls, S(t.last_verified_at ? `核验 ${e.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
				x("td", us, [x("span", ds, S(t.joined_at ? e.formatDateTime(t.joined_at) : "未返回"), 1)]),
				x("td", fs, [t.latest_task?.task_id ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => c("task", t.latest_task.task_id, t.latest_task?.run_id)
				}, " 任务 #" + S(t.latest_task?.task_id), 9, ps)) : (r(), F("span", ms, "—"))]),
				x("td", hs, [x("div", gs, [
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: e.loading || !P(we)(t),
						title: P(we)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
						onClick: (e) => c("roles", [t])
					}, " 调整角色 ", 8, _s),
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!P(Te)(t, e.team?.manager_account.id),
						title: P(Te)(t, e.team?.manager_account.id) || "使用此成员账号退出工作区",
						onClick: (e) => c("leave", [t])
					}, " 退出工作区 ", 8, vs),
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!P(Ee)(t, e.team?.manager_account.id, e.team?.role, e.team?.manager_account.email),
						title: P(Ee)(t, e.team?.manager_account.id, e.team?.role, e.team?.manager_account.email) || "由管理母号移出此成员，已停用账号也可移出",
						onClick: (e) => c("remove", [t])
					}, " 移出成员 ", 8, ys),
					t.account ? (r(), F("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => c("account", t.account.id)
					}, " 查看本地账号 ", 8, bs)) : f("", !0),
					t.latest_task?.task_id ? (r(), F("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => c("task", t.latest_task.task_id, t.latest_task?.run_id)
					}, " 查看任务 ", 8, xs)) : f("", !0),
					P(Te)(t, e.team?.manager_account.id) ? (r(), F("span", Ss, S(P(Te)(t, e.team?.manager_account.id)), 1)) : f("", !0)
				])])
			]))), 128)), e.items.length ? f("", !0) : (r(), b(J, {
				key: 0,
				colspan: 8,
				loading: e.loading,
				error: e.error,
				"loading-title": "正在加载工作区成员",
				"loading-text": "读取已同步的工作区成员与本地账号关联关系",
				"error-title": "加载工作区成员失败",
				title: e.isFiltered ? "没有匹配的成员记录" : "暂无已同步成员",
				text: e.isFiltered ? "可调整搜索词或筛选条件后重新查询。" : "点击上方「同步」从工作区拉取最新成员名单。",
				"retry-label": "重试",
				onRetry: n[7] ||= (e) => c("refresh")
			}, {
				default: a(() => [!e.loading && !e.error && e.isFiltered ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[6] ||= (e) => c("clear-filters")
				}, " 清除筛选条件 ")) : f("", !0)]),
				_: 1
			}, 8, [
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 4)], 8, Wo)], 64));
	}
});
// src/api/teams/memberRead.ts
function ws(e, t, n, r = {}) {
	let { q: i, role: a, membershipState: o, linked: s } = n.filters, c = {
		page_size: n.pageSize,
		include_facets: r.includeFacets === !1 ? "0" : "1",
		...i ? { q: i } : {},
		...a ? { role: a } : {},
		membership_state: o || "joined",
		linked: s,
		page: n.page
	};
	return e.listMembers(t, c, r.signal);
}
function Ts(e) {
	let { membership_state: t, ...n } = e;
	return t === void 0 ? n : {
		...n,
		membershipState: t
	};
}
// src/features/teams/useTeamMemberSelection.ts
function Es(e) {
	let t = k(/* @__PURE__ */ new Set()), n = E(() => e.value.filter((e) => t.value.has(e.id))), r = E(() => e.value.filter(we)), i = E(() => r.value.length > 0 && r.value.every((e) => t.value.has(e.id))), a = E(() => !i.value && n.value.length > 0);
	function o() {
		t.value = /* @__PURE__ */ new Set();
	}
	function s(e) {
		t.value = new Set(e ? r.value.map((e) => e.id) : []);
	}
	function c(e, n) {
		if (!we(e)) return;
		let r = new Set(t.value);
		n ? r.add(e.id) : r.delete(e.id), t.value = r;
	}
	function l() {
		t.value = new Set(e.value.filter((e) => we(e) && t.value.has(e.id)).map((e) => e.id));
	}
	return {
		selectedIds: t,
		selectedMembers: n,
		selectableMembers: r,
		pageSelected: i,
		pageIndeterminate: a,
		clearSelection: o,
		toggleSelectAllPage: s,
		toggleSelectRow: c,
		retainSelectableMembers: l
	};
}
// src/features/teams/useTeamMembersList.ts
function Ds(e, t) {
	let n = Gn(() => e.visible), r = _({
		page: 1,
		pageSize: 20,
		filters: {
			q: "",
			role: "",
			membershipState: "joined",
			linked: "all"
		}
	}), i = k(!1), a = k(""), o = k([]), s = k(0), c = k({}), { selectedIds: l, selectedMembers: d, selectableMembers: f, pageSelected: p, pageIndeterminate: m, clearSelection: h, toggleSelectAllPage: g, toggleSelectRow: v, retainSelectableMembers: y } = Es(o), b = null, x = 0;
	function S() {
		x += 1, b?.abort(), b = null;
	}
	let w = Rn(r, W, S), T = E(() => bo(r.filters)), D = E(() => T.value.length > 0);
	function O(e) {
		e === "q" ? H() : (e === "linked" ? r.filters.linked = "all" : e === "role" ? r.filters.role = "" : e === "membershipState" && (r.filters.membershipState = "joined"), r.page = 1, w.scheduleRead());
	}
	function A() {
		L(), r.filters.q = "", r.filters.role = "", r.filters.membershipState = "joined", r.filters.linked = "all", r.page = 1, w.scheduleRead();
	}
	function j(e) {
		r.filters.linked = e, r.page = 1, t.closeFilters(), w.scheduleRead();
	}
	function M(e) {
		r.filters.role = e, r.page = 1, t.closeFilters(), w.scheduleRead();
	}
	function N(e) {
		r.filters.membershipState = e, r.page = 1, t.closeFilters(), w.scheduleRead();
	}
	function P(e) {
		r.filters.q = e, r.page = 1, t.closeRoleModal(), w.scheduleRead();
	}
	let { searchDraft: F, setSearchDraft: I, resetSearchDraft: L, submitSearch: R, flushPendingSearch: z, compositionStart: B, compositionEnd: V } = zn(() => r.filters.q, P);
	function H() {
		L(), r.filters.q && P("");
	}
	let { setPage: U, setSize: ee } = w;
	async function W(t = {}) {
		if (t.silent && i.value || !w.startRead(t.silent) || !n.value) return !1;
		let l = e.teamId;
		if (!l) return !1;
		b?.abort();
		let u = new AbortController();
		b = u;
		let d = ++x;
		t.silent || (h(), i.value = !0), a.value = "";
		let f = {
			pageSize: r.pageSize,
			filters: { ...r.filters }
		}, p = {
			includeFacets: t.includeFacets,
			signal: u.signal
		}, m = () => !u.signal.aborted && d === x && e.teamId === l;
		try {
			let n = await w.readPage((t) => ws(e.api, l, {
				...f,
				page: t
			}, p), m, {
				silent: t.silent,
				clearRows: () => {
					o.value = [];
				}
			});
			if (!n || !m()) return !1;
			let r = n.response;
			return o.value = n.outOfRange ? [] : r.items, n.outOfRange && (a.value = Ln), y(), s.value = r.total, r.facets && Object.keys(r.facets).length > 0 && (c.value = Ts(r.facets)), !n.outOfRange;
		} catch (e) {
			if (!m()) return !1;
			let n = e instanceof Error ? e.message : "加载工作区成员失败";
			return t.silent || (a.value = n), !1;
		} finally {
			b === u && (b = null), d === x && (i.value = !1);
		}
	}
	return u(() => e.teamId, (e, n) => {
		L(r.filters.q), r.page = 1, t.closeRoleModal(), t.resetRoleTargets(), h(), o.value = [], s.value = 0, c.value = {}, n === void 0 ? W() : w.scheduleRead();
	}, { immediate: !0 }), u(n, (e) => {
		e ? w.scheduleRead(z) : (w.cancel(), S(), i.value = !1, t.closeRoleModal());
	}, { flush: "sync" }), C(() => {
		S();
	}), {
		setSearchDraft: I,
		submitSearch: R,
		compositionStart: B,
		compositionEnd: V,
		query: r,
		searchDraft: F,
		loading: i,
		error: a,
		items: o,
		total: s,
		facets: c,
		selectedIds: l,
		selectedMembers: d,
		selectableMembers: f,
		pageSelected: p,
		pageIndeterminate: m,
		activeFilterChips: T,
		isFiltered: D,
		clearSelection: h,
		toggleSelectAllPage: g,
		toggleSelectRow: v,
		removeFilter: O,
		clearAllFilters: A,
		applyLinked: j,
		applyRole: M,
		applyMembershipState: N,
		clearSearch: H,
		handlePageChange: U,
		handleSizeChange: ee,
		fetchMembers: W
	};
}
// src/features/teams/TeamMembersTab.vue?vue&type=script&setup=true&lang.ts
var Os = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, ks = { class: "ui-list-count" }, As = { class: "tm-search-box" }, js = ["value"], Ms = ["disabled"], Ns = ["disabled"], Ps = ["disabled"], Fs = ["disabled"], Is = {
	key: 0,
	class: "ui-list-bulkbar"
}, Ls = { class: "ui-list-bulkbar__count" }, Rs = /* @__PURE__ */ n({
	__name: "TeamMembersTab",
	props: {
		api: {},
		teamId: {},
		team: {},
		visible: { type: Boolean },
		callbacks: {}
	},
	emits: [
		"role-change-accepted",
		"member-leave-accepted",
		"member-remove-accepted"
	],
	setup(e, { expose: t, emit: n }) {
		let i = e, o = n, s = k(null), c = k([]), u = k(!1), d = k([]), p = k(!1), m = k("roles"), { query: g, searchDraft: _, loading: v, error: y, items: b, total: C, facets: w, selectedIds: T, selectedMembers: E, selectableMembers: D, pageSelected: O, pageIndeterminate: A, activeFilterChips: j, isFiltered: M, clearSelection: N, toggleSelectAllPage: I, toggleSelectRow: L, removeFilter: R, clearAllFilters: z, applyLinked: B, applyRole: V, applyMembershipState: H, clearSearch: U, handlePageChange: ee, handleSizeChange: W, fetchMembers: G, submitSearch: te, setSearchDraft: K, compositionStart: q, compositionEnd: J } = Ds(i, {
			closeFilters: () => {
				s.value = null;
			},
			closeRoleModal: () => {
				u.value = !1, p.value = !1;
			},
			resetRoleTargets: () => {
				c.value = [];
			}
		});
		function Y(e) {
			m.value = "roles", c.value = e.filter(we), u.value = c.value.length > 0;
		}
		function X(e) {
			m.value = "leave", c.value = [...e], u.value = c.value.length > 0;
		}
		function ae(e) {
			d.value = [...e], p.value = d.value.length > 0;
		}
		function oe(e) {
			N(), i.callbacks.notify(`已受理 ${d.value.length} 名成员的移出请求，可在任务中心查看逐项结果`), o("member-remove-accepted", e);
		}
		function se(e) {
			N(), m.value === "leave" ? (i.callbacks.notify(`已受理 ${c.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), o("member-leave-accepted", e)) : (i.callbacks.notify(`已受理 ${c.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), o("role-change-accepted", e));
		}
		return t({ refresh: (e) => G(e) }), (t, n) => (r(), F("section", Os, [
			l(ie, { filtered: P(M) }, {
				actions: a(() => [
					x("button", {
						type: "button",
						class: "tm-btn",
						disabled: P(v) || !P(E).length,
						onClick: n[5] ||= (e) => Y(P(E))
					}, " 批量调整角色 ", 8, Ms),
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: P(v) || !P(E).length,
						onClick: n[6] ||= (e) => X(P(E))
					}, " 批量退出工作区 ", 8, Ns),
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: P(v) || !P(E).length,
						onClick: n[7] ||= (e) => ae(P(E))
					}, " 批量移出成员 ", 8, Ps),
					x("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P(v),
						onClick: n[8] ||= (e) => void P(G)()
					}, S(P(v) ? "刷新中…" : "刷新"), 9, Fs)
				]),
				default: a(() => [
					x("span", ks, "共 " + S(P(C).toLocaleString()) + " 名成员", 1),
					x("div", As, [
						n[16] ||= x("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [x("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), x("path", { d: "m10.5 10.5 3 3" })], -1),
						x("input", {
							value: P(_),
							type: "search",
							"aria-label": "搜索工作区成员",
							placeholder: "搜索邮箱 / 显示名 / 本地 ID",
							onInput: n[0] ||= (...e) => P(K) && P(K)(...e),
							onKeydown: n[1] ||= h((...e) => P(te) && P(te)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => P(q) && P(q)(...e),
							onCompositionend: n[3] ||= (...e) => P(J) && P(J)(...e)
						}, null, 40, js),
						P(_) ? (r(), F("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => P(U) && P(U)(...e)
						}, " × ")) : f("", !0)
					]),
					l(ne, {
						items: P(j),
						onRemove: P(R)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			P(E).length ? (r(), F("div", Is, [x("span", Ls, "当前页已选 " + S(P(E).length) + " 名成员，翻页或筛选后清空", 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[9] ||= (...e) => P(N) && P(N)(...e)
			}, "清空选择")])) : f("", !0),
			l(Cs, {
				items: P(b),
				team: e.team,
				filters: P(g).filters,
				facets: P(w),
				"selected-ids": P(T),
				visible: e.visible,
				"open-filter": s.value,
				loading: P(v),
				error: P(y),
				"is-filtered": P(M),
				"selectable-count": P(D).length,
				"page-selected": P(O),
				"page-indeterminate": P(A),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: P(I),
				onSelect: P(L),
				onLinked: P(B),
				onRole: P(V),
				onMembership: P(H),
				onFilter: n[10] ||= (e) => s.value = e,
				onRoles: Y,
				onLeave: X,
				onRemove: ae,
				onAccount: n[11] ||= (t) => e.callbacks.openAccountDetail(t),
				onTask: n[12] ||= (t, n) => e.callbacks.openTask(t, n),
				onRefresh: n[13] ||= (e) => void P(G)(),
				onClearFilters: P(z)
			}, null, 8, [
				"items",
				"team",
				"filters",
				"facets",
				"selected-ids",
				"visible",
				"open-filter",
				"loading",
				"error",
				"is-filtered",
				"selectable-count",
				"page-selected",
				"page-indeterminate",
				"format-date-time",
				"onSelectPage",
				"onSelect",
				"onLinked",
				"onRole",
				"onMembership",
				"onClearFilters"
			]),
			l(re, {
				page: P(g).page,
				size: P(g).pageSize,
				total: P(C),
				busy: P(v),
				label: "成员列表分页",
				"onUpdate:page": P(ee),
				"onUpdate:size": P(W)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			]),
			l(to, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				members: c.value,
				open: u.value,
				visible: e.visible,
				action: m.value,
				onClose: n[14] ||= (e) => u.value = !1,
				onAccepted: se
			}, null, 8, [
				"api",
				"team-id",
				"manager-account-id",
				"members",
				"open",
				"visible",
				"action"
			]),
			l(go, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				"manager-role": e.team?.role,
				"manager-email": e.team?.manager_account.email,
				members: d.value,
				open: p.value,
				visible: e.visible,
				onClose: n[15] ||= (e) => p.value = !1,
				onAccepted: oe
			}, null, 8, [
				"api",
				"team-id",
				"manager-account-id",
				"manager-role",
				"manager-email",
				"members",
				"open",
				"visible"
			])
		]));
	}
}), zs = { class: "tm-facts-grid" }, Bs = { class: "tm-fact-tile" }, Vs = { class: "tm-fact-tile" }, Hs = { class: "tm-fact-tile" }, Us = { class: "tm-fact-tile__value" }, Ws = { class: "tm-fact-tile" }, Gs = { class: "tm-fact-tile__value" }, Ks = {
	key: 0,
	class: "tm-badge__dot"
}, qs = { class: "tm-fact-tile__sub" }, Js = { class: "tm-seat-meter" }, Ys = { class: "tm-seat-meter__head" }, Xs = { class: "tm-seat-meter__foot" }, Zs = { class: "tm-seat-meter__foot" }, Qs = /* @__PURE__ */ n({
	__name: "TeamDetailFacts",
	props: {
		team: {},
		callbacks: {},
		seatDisplay: {}
	},
	setup(e) {
		function t(e) {
			return `tm-badge--${e}`;
		}
		return (n, i) => (r(), F("div", zs, [
			x("div", Bs, [
				i[0] ||= x("div", { class: "tm-fact-tile__label" }, [x("span", null, "已确认成员")], -1),
				x("div", { class: y(["tm-fact-tile__value", { "is-null": e.team.confirmed_member_count === null }]) }, S(P($)(e.team.confirmed_member_count, "待同步")), 3),
				i[1] ||= x("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
			]),
			x("div", Vs, [
				i[2] ||= x("div", { class: "tm-fact-tile__label" }, [x("span", null, "待接受邀请")], -1),
				x("div", { class: y(["tm-fact-tile__value", { "is-null": e.team.pending_invite_count === null }]) }, S(P($)(e.team.pending_invite_count, "待同步")), 3),
				i[3] ||= x("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
			]),
			x("div", Hs, [
				i[4] ||= x("div", { class: "tm-fact-tile__label" }, [x("span", null, "本系统处理中")], -1),
				x("div", Us, S(P($)(e.team.processing_count, "—")), 1),
				i[5] ||= x("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
			]),
			x("div", Ws, [
				i[6] ||= x("div", { class: "tm-fact-tile__label" }, [x("span", null, "同步状态")], -1),
				x("div", Gs, [x("span", { class: y(["tm-badge", t(P($e)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), F("span", Ks)) : f("", !0), I(" " + S(P(Qe)(e.team.last_sync_status)), 1)], 2)]),
				x("div", qs, S(e.team.last_synced_at ? e.callbacks.formatDateTime(e.team.last_synced_at) : "待同步"), 1)
			]),
			x("div", Js, [
				x("div", Ys, [i[7] ||= x("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), e.seatDisplay ? (r(), F("span", {
					key: 0,
					class: y(["tm-badge", t(e.seatDisplay.tone)])
				}, " 加入前核算容量 ", 2)) : f("", !0)]),
				x("div", Xs, [x("span", null, " 已占待预检 / 有效上限 " + S(P($)(P(Je)(e.team), "未设置")), 1), i[8] ||= x("span", null, " 可用余量待预检 ", -1)]),
				x("div", Zs, [x("span", null, "已购 " + S(P($)(e.team.purchased_seats, "未返回", " 席")), 1), x("span", null, "本地上限 " + S(P($)(e.team.planned_member_limit, "未设置", " 人")), 1)])
			])
		]));
	}
}), $s = {
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, ec = { class: "tm-hero-top" }, tc = { class: "tm-hero-title-group" }, nc = { class: "tm-hero-heading" }, rc = { class: "tm-hero-name-row" }, ic = {
	key: 0,
	class: "tm-cell-sub"
}, ac = { class: "tm-hero-meta-row" }, oc = {
	key: 0,
	class: "tm-availability-reason"
}, sc = { class: "tm-hero-meta-row" }, cc = { class: "tm-mono" }, lc = { key: 1 }, uc = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, dc = { class: "tm-hero-actions" }, fc = ["disabled", "title"], pc = ["disabled", "title"], mc = ["disabled"], hc = { class: "tm-inline-menu" }, gc = { class: "tm-inline-menu__panel" }, _c = ["disabled"], vc = /* @__PURE__ */ n({
	__name: "TeamDetailHeader",
	props: {
		team: {},
		actions: {},
		callbacks: {},
		permissionVerifiedAt: {},
		joinButtonDisabled: { type: Boolean },
		joinButtonTitle: {},
		externalInviteAction: {},
		externalInviteTitle: {},
		syncDisabled: { type: Boolean },
		syncing: { type: Boolean },
		reverifying: { type: Boolean },
		seatDisplay: {}
	},
	emits: [
		"open-edit",
		"open-change-manager",
		"open-tasks",
		"open-join",
		"open-external-invite",
		"sync",
		"reverify"
	],
	setup(e, { emit: t }) {
		let n = t;
		function i(e) {
			return `tm-badge--${e}`;
		}
		return (t, a) => (r(), F("section", $s, [x("div", ec, [x("div", tc, [x("div", {
			class: "tm-workspace-avatar tm-workspace-avatar--lg",
			style: D({ "--tm-hue": String(P(rt)(e.team.workspace_id)) }),
			"aria-hidden": "true"
		}, S(P(it)(P(qe)(e.team))), 5), x("div", nc, [
			x("div", rc, [
				x("h2", null, S(P(qe)(e.team)), 1),
				x("span", { class: y(["tm-badge", i(P(ke)(e.team.availability?.status))]) }, S(P(Oe)(e.team.availability?.status)), 3),
				e.team.display_name && e.team.name && e.team.display_name !== e.team.name ? (r(), F("span", ic, " 原名：" + S(e.team.name), 1)) : f("", !0),
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--ghost tm-btn--sm",
					title: "编辑工作区备注别名与本地人数上限",
					onClick: a[0] ||= (e) => n("open-edit")
				}, " 编辑别名与上限 ")
			]),
			x("div", ac, [P(Ae)(e.team) ? (r(), F("span", oc, S(P(Ae)(e.team)), 1)) : f("", !0), x("span", null, " 可用性核验：" + S(e.team.availability?.checked_at ? e.callbacks.formatDateTime(e.team.availability.checked_at) : "待核验"), 1)]),
			x("div", sc, [
				x("span", cc, S(e.team.workspace_id), 1),
				a[10] ||= x("span", null, "·", -1),
				x("span", null, [a[9] ||= I(" 管理母号： ", -1), e.team.manager_account.id ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn",
					onClick: a[1] ||= (t) => e.callbacks.openAccountDetail(e.team.manager_account.id)
				}, S(e.team.manager_account.email || `#${e.team.manager_account.id}`), 1)) : (r(), F("span", lc, S(e.team.manager_account.email || "—"), 1))]),
				x("span", { class: y(["tm-badge", i(P(Xe)(e.team.role))]) }, S(P(Q)(e.team.role)), 3),
				e.team.manager_account.archived ? (r(), F("span", uc, "已归档")) : f("", !0),
				a[11] ||= x("span", null, "·", -1),
				x("span", null, " 权限核验：" + S(e.permissionVerifiedAt ? e.callbacks.formatDateTime(e.permissionVerifiedAt) : "待核验"), 1)
			])
		])]), x("div", dc, [
			x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: e.joinButtonDisabled,
				title: e.joinButtonTitle,
				onClick: a[2] ||= (t) => n("open-join", e.team)
			}, " 加入账号 ", 8, fc),
			x("button", {
				type: "button",
				class: "tm-btn",
				disabled: !e.externalInviteAction?.enabled,
				title: e.externalInviteTitle,
				onClick: a[3] ||= (t) => n("open-external-invite", e.team)
			}, " 邀请外部账号 ", 8, pc),
			x("button", {
				type: "button",
				class: "tm-btn",
				disabled: e.syncDisabled,
				title: "同步工作区成员、邀请与席位",
				onClick: a[4] ||= (e) => n("sync")
			}, S(e.syncing || e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? "同步中…" : "同步"), 9, mc),
			x("details", hc, [a[12] ||= x("summary", { "aria-label": "工作区更多操作" }, "···", -1), x("div", gc, [
				x("button", {
					type: "button",
					onClick: a[5] ||= (e) => n("open-tasks")
				}, "查看相关任务"),
				x("button", {
					type: "button",
					onClick: a[6] ||= (e) => n("open-edit")
				}, "设置别名与人数上限"),
				x("button", {
					type: "button",
					onClick: a[7] ||= (e) => n("open-change-manager")
				}, "更换管理母号"),
				x("button", {
					type: "button",
					disabled: e.reverifying || (e.actions ? !e.actions.reverify.enabled : !1),
					onClick: a[8] ||= (e) => n("reverify")
				}, S(e.reverifying ? "权限核验提交中…" : "重新核验权限"), 9, _c)
			])])
		])]), l(Qs, {
			team: e.team,
			callbacks: e.callbacks,
			"seat-display": e.seatDisplay
		}, null, 8, [
			"team",
			"callbacks",
			"seat-display"
		])]));
	}
}), yc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, bc = { class: "tm-banner__copy" }, xc = { class: "tm-row-actions" }, Sc = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Cc = { class: "tm-banner__copy" }, wc = { key: 0 }, Tc = { key: 1 }, Ec = { class: "tm-row-actions" }, Dc = ["aria-label"], Oc = ["disabled"], kc = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ac = { class: "tm-banner__copy" }, jc = { class: "tm-row-actions" }, Mc = ["disabled"], Nc = {
	key: 0,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, Pc = { class: "tm-banner__copy" }, Fc = ["onClick"], Ic = {
	key: 0,
	class: "tm-cell-sub"
}, Lc = /* @__PURE__ */ n({
	__name: "TeamDetailNotices",
	props: {
		placement: {},
		team: {},
		error: {},
		actions: {},
		callbacks: {},
		syncDisabled: { type: Boolean },
		reverifying: { type: Boolean },
		showPermissionBanner: { type: Boolean },
		permissionBannerMessage: {},
		trackedTasks: {}
	},
	emits: [
		"retry",
		"sync",
		"reverify",
		"open-change-manager"
	],
	setup(e, { emit: t }) {
		let n = t;
		function i(e) {
			return `tm-badge--${e}`;
		}
		return (t, a) => e.placement === "summary" ? (r(), F(g, { key: 0 }, [
			e.error && !e.team ? (r(), F("div", yc, [x("div", bc, [a[5] ||= x("strong", null, "加载工作区详情失败：", -1), x("span", null, S(e.error), 1)]), x("div", xc, [x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: a[0] ||= (e) => n("retry")
			}, "重试")])])) : f("", !0),
			e.team && e.team.last_sync_status === "failed" ? (r(), F("div", Sc, [x("div", Cc, [
				a[6] ||= x("strong", null, "最近一次同步失败：", -1),
				x("span", null, S(P(je)(e.team)), 1),
				e.team.last_synced_at ? (r(), F("span", wc, " 以下展示历史成员快照（" + S(e.callbacks.formatDateTime(e.team.last_synced_at)) + "）。 ", 1)) : (r(), F("span", Tc, "暂无成功同步的成员快照。"))
			]), x("div", Ec, [e.team.latest_sync_task?.task_id ? (r(), F("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
				onClick: a[1] ||= (t) => e.callbacks.openTask(e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
			}, " 查看同步任务 #" + S(e.team.latest_sync_task.task_id), 9, Dc)) : f("", !0), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.syncDisabled,
				onClick: a[2] ||= (e) => n("sync")
			}, " 立即重新同步 ", 8, Oc)])])) : f("", !0),
			e.team && e.showPermissionBanner ? (r(), F("div", kc, [x("div", Ac, [a[7] ||= x("strong", null, "管理权限异常：", -1), x("span", null, S(e.permissionBannerMessage), 1)]), x("div", jc, [x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.reverifying || (e.actions ? !e.actions.reverify.enabled : !1),
				onClick: a[3] ||= (e) => n("reverify")
			}, S(e.reverifying ? "核验提交中…" : "重新核验权限"), 9, Mc), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: a[4] ||= (e) => n("open-change-manager")
			}, " 更换管理母号 ")])])) : f("", !0)
		], 64)) : (r(), F(g, { key: 1 }, [e.trackedTasks.length ? (r(), F("div", Nc, [x("div", Pc, [(r(!0), F(g, null, o(e.trackedTasks, (t) => (r(), F("div", {
			key: `${t.receipt.task_id}:${t.receipt.run_id}`,
			class: "tm-row-actions"
		}, [
			x("span", null, S(t.label), 1),
			x("span", { class: y(["tm-badge", i(P(Be)(t.status))]) }, S(P(ze)(t.status)), 3),
			x("button", {
				type: "button",
				class: "tm-link-btn",
				onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
			}, " 查看任务 #" + S(t.receipt.task_id) + " 及逐项结果 ", 9, Fc),
			t.progressError ? (r(), F("span", Ic, "任务进度暂不可读取，" + S(t.progressError), 1)) : f("", !0)
		]))), 128))])])) : f("", !0)], 64));
	}
});
// src/features/teams/useTeamDetailQuery.ts
function Rc(e, t, n) {
	let r = m(null), i = k(!1), a = k(""), o = null, s = 0, c = E(() => r.value?.team ?? null), l = E(() => r.value?.actions ?? null), u = E(() => r.value?.permission_verified_at ?? null), d = E(() => {
		if (!c.value || !l.value) return !1;
		let e = l.value.join.reason_code;
		return e === "team_permission_denied" || e === "team_auth_required";
	}), f = E(() => l.value?.join.reason_code ? Z(l.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), p = E(() => {
		let e = l.value?.join;
		return !e || !e.enabled && e.reason_code !== "team_limit_required";
	}), h = E(() => {
		let e = l.value?.join;
		return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : Z(e.reason_code) : "正在读取工作区操作状态";
	}), g = E(() => l.value?.invite_external), _ = E(() => {
		let e = g.value;
		return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : Z(e.reason_code) : "正在读取外部邀请操作状态";
	}), v = E(() => c.value ? nt(c.value) : null);
	async function y(c = {}) {
		if (!t() || !e.teamId) return !1;
		o?.abort();
		let l = new AbortController();
		o = l;
		let u = ++s;
		c.silent || (i.value = !0), a.value = "";
		try {
			let t = await e.api.detail(e.teamId, l.signal);
			return u === s && (r.value = t, n(t.team), !0);
		} catch (e) {
			if (l.signal.aborted || u !== s) return !1;
			let t = e instanceof Error ? e.message : "加载工作区详情失败";
			return c.silent && r.value || (a.value = t), !1;
		} finally {
			o === l && (o = null), u === s && (i.value = !1);
		}
	}
	function b() {
		r.value = null;
	}
	function x() {
		a.value = "";
	}
	function S() {
		o?.abort(), o = null, s += 1, i.value = !1;
	}
	function C(e) {
		r.value && r.value.team.id === e.id && (r.value = {
			...r.value,
			team: e
		}), y({ silent: !0 });
	}
	return {
		loading: i,
		error: a,
		team: c,
		actions: l,
		permissionVerifiedAt: u,
		showPermissionBanner: d,
		permissionBannerMessage: f,
		joinButtonDisabled: p,
		joinButtonTitle: h,
		externalInviteAction: g,
		externalInviteTitle: _,
		seatDisplay: v,
		fetchDetail: y,
		clearSnapshot: b,
		clearError: x,
		abortDetail: S,
		updateTeamSnapshot: C
	};
}
// src/features/teams/useTeamDetailTasks.ts
function zc(e, t) {
	let { team: n, actions: r, loading: i, fetchDetail: a } = t.query, { closeMenus: o } = t, s = k(!1), c = k(!1), l = k([]), u = /* @__PURE__ */ new Set([
		"success",
		"partial_success",
		"failed",
		"stopped",
		"cancelled",
		"interrupted",
		"deactivated",
		"unsupported"
	]), d = E(() => l.value.some((e) => !u.has(e.status))), f = k(!1), p = null, m = 0, h = E(() => s.value || !n.value || n.value.last_sync_status === "queued" || n.value.last_sync_status === "running" ? !0 : r.value ? !r.value.sync.enabled : !1);
	async function g() {
		if (n.value && !h.value) {
			s.value = !0;
			try {
				let t = await e.api.syncTeam(n.value.id);
				y(t, "同步工作区"), e.callbacks.notify(t.reused ? "当前已有进行中的同步任务，正在追踪进度" : "已启动工作区同步任务"), await a({ silent: !0 });
			} catch (t) {
				e.callbacks.notify(t instanceof Error ? t.message : "同步任务提交失败");
			} finally {
				s.value = !1;
			}
		}
	}
	async function _() {
		if (n.value && !c.value) {
			o(), c.value = !0;
			try {
				let t = await e.api.reverifyTeam(n.value.id);
				y(t, "核验管理权限"), e.callbacks.notify("已提交管理权限重新核验任务"), t.task_id && await a({ silent: !0 });
			} catch (t) {
				e.callbacks.notify(t instanceof Error ? t.message : "重新核验权限提交失败");
			} finally {
				c.value = !1;
			}
		}
	}
	function v() {
		n.value && (o(), e.callbacks.openTasksForTeam(n.value.id, qe(n.value)));
	}
	function y(t, n) {
		t.team_id === e.teamId && (l.value.some((e) => e.receipt.task_id === t.task_id && e.receipt.run_id === t.run_id) || (l.value = [...l.value, {
			receipt: t,
			label: n,
			status: t.status,
			progressError: ""
		}], f.value = !0));
	}
	function b(e) {
		y(e, "调整成员角色"), a({ silent: !0 });
	}
	function x(e) {
		y(e, "退出工作区"), a({ silent: !0 });
	}
	function S(e) {
		y(e, "移出成员"), a({ silent: !0 });
	}
	async function C() {
		let t = l.value.filter((e) => !u.has(e.status));
		if (!t.length) return;
		p?.abort();
		let n = new AbortController();
		p = n;
		let r = e.teamId;
		await Promise.allSettled(t.map(async (t) => {
			try {
				let i = await oe.detail(t.receipt.task_id, n.signal);
				if (n.signal.aborted || r !== e.teamId) return;
				let a = i.task.runs?.find((e) => se(e.id, t.receipt.run_id)), o = se(i.task.last_run_id, t.receipt.run_id), s = a?.status || (o ? i.task.status : null);
				s && (t.status = s), t.progressError = "";
			} catch (i) {
				if (n.signal.aborted || r !== e.teamId) return;
				t.progressError = i instanceof Error ? i.message : "读取任务进度失败";
			}
		})), p === n && (p = null);
	}
	ci({
		visible: t.visible,
		shouldPoll: () => at(n.value) || d.value || f.value,
		onResume: C,
		onPoll: async () => {
			let n = e.teamId, r = m, o = () => t.visible() && e.teamId === n && m === r;
			if (f.value = !0, await C(), !o() || i.value) return;
			let s = await a({ silent: !0 });
			if (!o()) return;
			let c = e.section !== "members" || !!await t.refreshMembers({ silent: !0 });
			o() && (f.value = !s || !c);
		},
		intervalMs: 3e3
	});
	function w() {
		T(), l.value = [], f.value = !1;
	}
	function T() {
		m += 1, p?.abort(), p = null;
	}
	return {
		syncing: s,
		reverifying: c,
		trackedTasks: l,
		syncDisabled: h,
		handleSync: g,
		handleReverify: _,
		handleOpenTasks: v,
		handleRoleChangeAccepted: b,
		handleMemberLeaveAccepted: x,
		handleMemberRemoveAccepted: S,
		resetTasks: w,
		abortTasks: T
	};
}
// src/features/teams/TeamDetailView.vue?vue&type=script&setup=true&lang.ts
var Bc = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, Vc = ["disabled"], Hc = {
	key: 1,
	class: "tm-hero-card",
	"aria-busy": "true"
}, Uc = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, Wc = { class: "tm-tabs" }, Gc = ["aria-selected"], Kc = { class: "tm-tab-count" }, qc = ["aria-selected"], Jc = { class: "tm-tab-count" }, Yc = /* @__PURE__ */ n({
	__name: "TeamDetailView",
	props: {
		api: {},
		teamId: {},
		section: {},
		visible: { type: Boolean },
		callbacks: {},
		joinRequestId: {}
	},
	emits: [
		"back",
		"update:section",
		"open-edit",
		"open-change-manager",
		"open-join",
		"open-external-invite",
		"team-loaded",
		"clear-join-request"
	],
	setup(e, { expose: t, emit: n }) {
		let i = e, a = n, o = k(null), c = k(null), d = k(null), p = Gn(() => i.visible), m = k(0), h = Rc(i, () => p.value, (e) => a("team-loaded", e)), { loading: _, error: v, team: w, actions: T, permissionVerifiedAt: E, showPermissionBanner: D, permissionBannerMessage: O, joinButtonDisabled: A, joinButtonTitle: j, externalInviteAction: M, externalInviteTitle: N, seatDisplay: L, fetchDetail: R } = h, z = zc(i, {
			query: h,
			closeMenus: re,
			visible: () => p.value,
			refreshMembers: (e) => c.value?.refresh(e)
		}), { syncing: B, reverifying: V, trackedTasks: H, syncDisabled: U, handleSync: ee, handleReverify: W, handleOpenTasks: G, handleRoleChangeAccepted: te, handleMemberLeaveAccepted: K, handleMemberRemoveAccepted: ne } = z;
		function re() {
			let e = o.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function ie(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || re();
		}
		function q() {
			w.value && (re(), a("open-edit", w.value));
		}
		function J() {
			w.value && (re(), a("open-change-manager", w.value));
		}
		function Y() {
			R({ silent: !1 }), i.section === "members" ? c.value?.refresh() : d.value?.refresh();
		}
		return u([
			() => i.teamId,
			p,
			m
		], ([e, t], [n]) => {
			e !== n && (h.clearSnapshot(), z.resetTasks(), h.clearError()), t && R();
		}, { immediate: !0 }), s(() => {
			document.addEventListener("click", ie);
		}), u(p, (e) => {
			e || (h.abortDetail(), z.abortTasks(), m.value += 1);
		}, { flush: "sync" }), C(() => {
			h.abortDetail(), z.abortTasks(), document.removeEventListener("click", ie);
		}), t({
			refresh: (e) => R(e),
			refreshAll: Y,
			updateTeamSnapshot: h.updateTeamSnapshot
		}), (t, n) => (r(), F("div", {
			ref_key: "rootRef",
			ref: o,
			class: "tm-root"
		}, [
			x("nav", Bc, [x("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: n[0] ||= (e) => a("back")
			}, "← 返回工作区列表"), x("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: P(_),
				onClick: Y
			}, S(P(_) ? "刷新中…" : "刷新详情"), 9, Vc)]),
			l(Lc, {
				placement: "summary",
				team: P(w),
				error: P(v),
				actions: P(T),
				callbacks: e.callbacks,
				"sync-disabled": P(U),
				reverifying: P(V),
				"show-permission-banner": P(D),
				"permission-banner-message": P(O),
				"tracked-tasks": P(H),
				onRetry: n[1] ||= (e) => void P(R)(),
				onSync: n[2] ||= (e) => void P(ee)(),
				onReverify: n[3] ||= (e) => void P(W)(),
				onOpenChangeManager: J
			}, null, 8, [
				"team",
				"error",
				"actions",
				"callbacks",
				"sync-disabled",
				"reverifying",
				"show-permission-banner",
				"permission-banner-message",
				"tracked-tasks"
			]),
			P(w) ? (r(), b(vc, {
				key: 0,
				team: P(w),
				actions: P(T),
				callbacks: e.callbacks,
				"permission-verified-at": P(E),
				"join-button-disabled": P(A),
				"join-button-title": P(j),
				"external-invite-action": P(M),
				"external-invite-title": P(N),
				"sync-disabled": P(U),
				syncing: P(B),
				reverifying: P(V),
				"seat-display": P(L),
				onOpenEdit: q,
				onOpenChangeManager: J,
				onOpenTasks: P(G),
				onOpenJoin: n[4] ||= (e) => a("open-join", e),
				onOpenExternalInvite: n[5] ||= (e) => a("open-external-invite", e),
				onSync: n[6] ||= (e) => void P(ee)(),
				onReverify: n[7] ||= (e) => void P(W)()
			}, null, 8, [
				"team",
				"actions",
				"callbacks",
				"permission-verified-at",
				"join-button-disabled",
				"join-button-title",
				"external-invite-action",
				"external-invite-title",
				"sync-disabled",
				"syncing",
				"reverifying",
				"seat-display",
				"onOpenTasks"
			])) : P(_) ? (r(), F("section", Hc, [...n[12] ||= [x("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [x("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), x("strong", null, "正在加载工作区详情…")], -1)]])) : f("", !0),
			x("div", Uc, [x("div", Wc, [x("button", {
				type: "button",
				role: "tab",
				class: y(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: n[8] ||= (e) => a("update:section", "members")
			}, [n[13] ||= x("span", null, "成员", -1), x("span", Kc, S(P(w) ? P($)(P(w).confirmed_member_count, "待同步") : "—"), 1)], 10, Gc), x("button", {
				type: "button",
				role: "tab",
				class: y(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: n[9] ||= (e) => a("update:section", "invitations")
			}, [n[14] ||= x("span", null, "邀请", -1), x("span", Jc, [P(w) ? (r(), F(g, { key: 0 }, [I(S((P(w).processing_count ?? 0) > 0 ? `${P($)(P(w).pending_invite_count, "待同步")} · 处理中 ${P(w).processing_count}` : P($)(P(w).pending_invite_count, "待同步")), 1)], 64)) : (r(), F(g, { key: 1 }, [I("—")], 64))])], 10, qc)])]),
			l(Lc, {
				placement: "tasks",
				team: P(w),
				error: P(v),
				actions: P(T),
				callbacks: e.callbacks,
				"sync-disabled": P(U),
				reverifying: P(V),
				"show-permission-banner": P(D),
				"permission-banner-message": P(O),
				"tracked-tasks": P(H)
			}, null, 8, [
				"team",
				"error",
				"actions",
				"callbacks",
				"sync-disabled",
				"reverifying",
				"show-permission-banner",
				"permission-banner-message",
				"tracked-tasks"
			]),
			e.section === "members" ? (r(), b(Rs, {
				key: 2,
				ref_key: "membersTabRef",
				ref: c,
				api: e.api,
				"team-id": e.teamId,
				team: P(w),
				visible: P(p) && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: P(te),
				onMemberLeaveAccepted: P(K),
				onMemberRemoveAccepted: P(ne)
			}, null, 8, [
				"api",
				"team-id",
				"team",
				"visible",
				"callbacks",
				"onRoleChangeAccepted",
				"onMemberLeaveAccepted",
				"onMemberRemoveAccepted"
			])) : (r(), b(ja, {
				key: 3,
				ref_key: "invitationsTabRef",
				ref: d,
				api: e.api,
				"team-id": e.teamId,
				visible: P(p) && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: n[10] ||= (e) => void P(R)({ silent: !0 }),
				onClearJoinRequest: n[11] ||= (e) => a("clear-join-request")
			}, null, 8, [
				"api",
				"team-id",
				"visible",
				"callbacks",
				"join-request-id"
			]))
		], 512));
	}
}), Xc = ["aria-busy"], Zc = { class: "tm-dialog__head" }, Qc = { class: "tm-dialog__desc" }, $c = { class: "tm-mono" }, el = ["disabled"], tl = { class: "tm-banner tm-banner--info" }, nl = { class: "tm-banner__copy" }, rl = { class: "tm-field" }, il = ["placeholder", "disabled"], al = { class: "tm-field__hint" }, ol = { class: "tm-field" }, sl = ["disabled"], cl = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, ll = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ul = { class: "tm-banner__copy" }, dl = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, fl = { class: "tm-field__hint" }, pl = { class: "tm-dialog__foot-right" }, ml = ["disabled"], hl = ["disabled"], gl = /* @__PURE__ */ n({
	__name: "TeamEditModal",
	props: {
		open: { type: Boolean },
		api: {},
		team: {},
		visible: { type: Boolean }
	},
	emits: [
		"close",
		"updated",
		"conflict",
		"notify"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, a = E(() => n.open && n.visible), o = k();
		W(o, () => a.value, () => n.visible);
		let s = k(""), c = k(""), l = k(!1), d = k(""), p = k(!1), m = 0;
		u([() => n.open, () => n.team?.id], () => {
			++m, l.value = !1, d.value = "", p.value = !1;
		}, { flush: "sync" }), C(() => {
			++m;
		});
		let h = E(() => {
			let e = n.team?.purchased_seats;
			return e == null || !Number.isFinite(e) ? "未返回" : `已购 ${e} 席`;
		});
		function _() {
			s.value = n.team?.display_name ?? "", c.value = n.team?.planned_member_limit !== null && n.team?.planned_member_limit !== void 0 ? String(n.team.planned_member_limit) : "", d.value = "", p.value = !1;
		}
		u([
			() => n.open,
			() => n.team?.id,
			() => n.team?.revision
		], ([e]) => {
			e && _();
		}, { immediate: !0 });
		function v() {
			let e = c.value.trim();
			if (!e) return {
				ok: !0,
				value: null
			};
			if (!/^[1-9]\d*$/.test(e)) return {
				ok: !1,
				message: "本地计划人数上限必须为正整数（不能为 0），或留空清除上限"
			};
			let t = Number(e);
			return !Number.isSafeInteger(t) || t <= 0 ? {
				ok: !1,
				message: "本地计划人数上限超出有效整数范围"
			} : {
				ok: !0,
				value: t
			};
		}
		async function y() {
			let e = n.team;
			if (!n.open || !e || l.value) return;
			d.value = "", p.value = !1;
			let t = s.value.trim();
			if (t.length > 120) {
				d.value = "工作区别名不能超过 120 个字符";
				return;
			}
			let r = v();
			if (!r.ok) {
				d.value = r.message;
				return;
			}
			let a = m, o = () => a === m && n.open && n.team?.id === e.id;
			l.value = !0;
			try {
				let a = await n.api.updateTeam(e.id, {
					expected_revision: e.revision,
					display_name: t || null,
					planned_member_limit: r.value
				});
				if (!o()) return;
				i("notify", "工作区设置已保存"), i("updated", a.team), i("close");
			} catch (e) {
				if (!o()) return;
				if (e instanceof R) {
					if (e.code === "team_revision_conflict" || e.code === "revision_conflict" || e.status === 409) {
						p.value = !0, d.value = "工作区状态已变更（版本冲突），请关闭后刷新最新信息再重新编辑", i("conflict");
						return;
					}
					d.value = e.message || Z(e.code);
				} else d.value = e instanceof Error ? e.message : "保存工作区设置失败";
			} finally {
				o() && (l.value = !1);
			}
		}
		function b() {
			l.value || i("close");
		}
		function w(e) {
			let t = o.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && b();
		}
		return (t, n) => (r(), F("dialog", {
			ref_key: "dialogRef",
			ref: o,
			class: "tm-dialog",
			"aria-labelledby": "teamEditDialogTitle",
			"aria-busy": l.value,
			onCancel: T(b, ["prevent"]),
			onClick: w
		}, [x("div", Zc, [x("div", null, [
			n[3] ||= x("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			n[4] ||= x("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			x("p", Qc, [e.team ? (r(), F(g, { key: 0 }, [
				n[2] ||= I(" 工作区：", -1),
				x("strong", $c, S(e.team.workspace_id), 1),
				I(" · 远端名称「" + S(e.team.name || "未返回") + "」 ", 1)
			], 64)) : f("", !0)])
		]), x("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: l.value,
			onClick: b
		}, " × ", 8, el)]), x("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: T(y, ["prevent"])
		}, [
			x("div", tl, [x("div", nl, [
				x("span", null, [n[5] ||= I(" 当前远端已购席位：", -1), x("strong", null, S(h.value), 1)]),
				n[6] ||= x("span", null, "·", -1),
				n[7] ||= x("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			x("label", rl, [
				n[8] ||= x("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				j(x("input", {
					"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: l.value
				}, null, 8, il), [[A, s.value]]),
				x("span", al, " 留空将清除自定义别名，恢复展示远端工作区名称「" + S(e.team?.name || "未返回") + "」。 ", 1)
			]),
			x("label", ol, [
				n[9] ||= x("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				j(x("input", {
					"onUpdate:modelValue": n[1] ||= (e) => c.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: l.value
				}, null, 8, sl), [[A, c.value]]),
				n[10] ||= x("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (r(), F("div", cl, [...n[11] ||= [x("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : f("", !0),
			d.value ? (r(), F("div", ll, [x("div", ul, S(d.value), 1)])) : f("", !0),
			x("div", dl, [x("span", fl, [e.team ? (r(), F(g, { key: 0 }, [I("当前修订版本 v" + S(e.team.revision), 1)], 64)) : f("", !0)]), x("div", pl, [x("button", {
				type: "button",
				class: "tm-btn",
				disabled: l.value,
				onClick: b
			}, S(p.value ? "关闭并刷新" : "取消"), 9, ml), x("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: l.value || !e.team
			}, S(l.value ? "保存中…" : "保存修改"), 9, hl)])])
		], 32)], 40, Xc));
	}
}), _l = ["aria-busy"], vl = { class: "tm-dialog__head" }, yl = { class: "tm-dialog__desc" }, bl = { class: "tm-field" }, xl = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Sl = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Cl = { class: "tm-banner__copy" }, wl = { class: "tm-dialog__foot" }, Tl = { class: "tm-dialog__foot-right" }, El = ["disabled"], Dl = /* @__PURE__ */ n({
	__name: "TeamExternalInviteModal",
	props: {
		open: { type: Boolean },
		api: {},
		team: {},
		visible: { type: Boolean }
	},
	emits: [
		"close",
		"submitted",
		"notify"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, a = k(), o = E(() => n.open && n.visible);
		W(a, () => o.value, () => n.visible);
		let s = k(""), c = k(!1), l = k(""), d = k(!1), p = 0, m = null;
		function h() {
			++p, m?.abort(), m = null, c.value = !1, l.value = "", d.value = !1;
		}
		u([
			() => n.open,
			() => n.team?.id,
			() => n.visible
		], ([e, t], n) => {
			h(), e && (n?.[0] !== e || n?.[1] !== t) && (s.value = "");
		}, { flush: "sync" }), C(h);
		async function _() {
			let e = n.team;
			if (!o.value || !e || c.value) return;
			let t = s.value.trim();
			if (l.value = "", d.value = !1, t.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(t)) {
				l.value = "请输入有效的邮箱地址", d.value = !0;
				return;
			}
			let r = p, a = new AbortController();
			m = a;
			let u = () => r === p && o.value && n.team?.id === e.id && !a.signal.aborted;
			c.value = !0;
			try {
				let r = await n.api.inviteExternal(e.id, { email: t }, a.signal);
				if (!u()) return;
				let { occupied_count: o, effective_limit: s, additional_required: c } = r.capacity, l = "外部邀请请求已受理，可在邀请列表查看发送进度";
				o === null || s === null || c === null ? l = "外部邀请请求已受理，等待同步核对工作区人数与可用名额" : c > 0 && o + c > s && (l = `外部邀请请求已受理，当前占用 ${o} 人，上限 ${s} 人，名额不足，等待可用名额`), i("notify", l), i("submitted", r, e.id), i("close");
			} catch (e) {
				if (!u()) return;
				l.value = e instanceof Error ? e.message : "外部邀请请求提交失败，请重试", d.value = e instanceof R && e.field === "email";
			} finally {
				u() && (c.value = !1), m === a && (m = null);
			}
		}
		function v() {
			h(), i("close");
		}
		function y(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && v();
		}
		return (t, n) => (r(), F("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog",
			"aria-labelledby": "teamExternalInviteDialogTitle",
			"aria-busy": c.value,
			onCancel: T(v, ["prevent"]),
			onClick: y
		}, [
			x("div", vl, [x("div", null, [
				n[1] ||= x("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				n[2] ||= x("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				x("p", yl, [e.team ? (r(), F(g, { key: 0 }, [I("邀请加入「" + S(P(qe)(e.team)) + "」", 1)], 64)) : f("", !0)])
			]), x("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭外部邀请弹窗",
				onClick: v
			}, " × ")]),
			x("form", {
				id: "teamExternalInviteForm",
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: T(_, ["prevent"])
			}, [
				n[5] ||= x("div", { class: "tm-banner tm-banner--info" }, [x("div", { class: "tm-banner__copy" }, "此邮箱将标记为外部账号，非本系统管理。邀请由对方自行接受。")], -1),
				x("label", bl, [
					n[3] ||= x("span", { class: "tm-field__label" }, "朋友的邮箱", -1),
					j(x("input", {
						"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
						type: "email",
						name: "external-invite-email",
						autocomplete: "email",
						maxlength: "254",
						placeholder: "friend@example.com",
						disabled: c.value,
						"aria-invalid": d.value ? "true" : void 0,
						"aria-describedby": l.value ? "teamExternalInviteError" : "teamExternalInviteHint"
					}, null, 8, xl), [[A, s.value]]),
					n[4] ||= x("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				l.value ? (r(), F("div", Sl, [x("div", Cl, S(l.value), 1)])) : f("", !0)
			], 32),
			x("div", wl, [n[6] ||= x("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), x("div", Tl, [x("button", {
				type: "button",
				class: "tm-btn",
				onClick: v
			}, "取消"), x("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: c.value || !e.team
			}, S(c.value ? "提交中…" : "发送邀请"), 9, El)])])
		], 40, _l));
	}
}), Ol = 20;
function kl(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function Al(e) {
	return e === "pending" ? {
		label: "待处理",
		tone: "neutral"
	} : e === "accepted" ? {
		label: "已受理",
		tone: "success"
	} : e === "reused" ? {
		label: "复用进行中",
		tone: "active"
	} : e === "failed" ? {
		label: "受理失败",
		tone: "danger"
	} : {
		label: "已跳过",
		tone: "warning"
	};
}
function jl(e) {
	return e === "preparing" ? "正在准备" : ze(e);
}
function Ml(e) {
	let t = k("preview"), n = k([]), r = k(!1), i = k(""), a = k(""), o = k(null), s = k(null), c = k(!1), l = k(""), u = k(""), d = k(!1), f = k(""), p = k(!1), m = k(""), h = k(""), g = k(null), _ = k(null), v = k(!1), y = k(""), b = { value: 0 }, x = E(() => e.open && e.visible), S = E(() => !e.initialTeam), C = E(() => o.value?.id || a.value || e.target?.targetTeamId || ""), w = E(() => s.value?.counts.eligible_count ?? 0), T = E(() => p.value || d.value || c.value || !o.value || !s.value ? !1 : s.value.capacity.can_submit && w.value > 0), D = E(() => {
		let e = s.value?.capacity;
		return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
	}), O = E(() => {
		let e = s.value?.capacity;
		if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
		let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
		return Math.min(Math.max(0, 100 - D.value), Math.max(0, t));
	}), A = E(() => {
		let e = s.value?.capacity;
		return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
	}), j = E(() => {
		let e = s.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
		return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
	}), M = E(() => {
		let e = s.value?.capacity;
		return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
	}), N = E(() => _.value?.page ?? 1), P = E(() => _.value?.pageSize ?? Ol);
	return {
		stage: t,
		availableTeams: n,
		teamsLoading: r,
		teamsError: i,
		selectedTeamId: a,
		selectedTeam: o,
		preview: s,
		previewLoading: c,
		previewError: l,
		inlineLimitInput: u,
		savingLimit: d,
		limitError: f,
		submitting: p,
		submitError: m,
		submitNotice: h,
		receipt: g,
		receiptItems: _,
		receiptLoading: v,
		receiptError: y,
		isActiveDialog: x,
		needsTeamPicker: S,
		effectiveTeamId: C,
		eligibleJoinCount: w,
		canConfirmJoin: T,
		meterOccupiedPercent: D,
		meterAddedPercent: O,
		remainingAfterSubmit: A,
		needsCapacityWait: j,
		meterToneClass: M,
		receiptPage: N,
		receiptPageSize: P,
		receiptTotalPages: E(() => Math.max(1, Math.ceil((_.value?.total ?? g.value?.counts.unique_count ?? 0) / P.value))),
		dialogEpoch: b
	};
}
// src/features/teams/useTeamJoinPreview.ts
function Nl(e, t) {
	let { isActiveDialog: n, availableTeams: r, teamsLoading: i, teamsError: a, selectedTeamId: o, selectedTeam: s, preview: c, previewLoading: l, previewError: u, savingLimit: d, submitting: f, submitError: p, submitNotice: m } = t, h = null, g = null;
	function _() {
		h && (h.abort(), h = null, i.value = !1);
	}
	function v() {
		g && (g.abort(), g = null, l.value = !1);
	}
	function y() {
		if (!e.target) return null;
		if (e.target.mode === "explicit") {
			let t = [...e.target.accountIds || []];
			if (!t.length) return null;
			let n = e.target.expectedEmails;
			return {
				account_ids: t,
				...n && Object.keys(n).length ? { expected_emails: n } : {}
			};
		}
		return !e.target.selectionId || !e.target.selectionRevision ? null : {
			selection_id: e.target.selectionId,
			selection_revision: e.target.selectionRevision
		};
	}
	async function b(t) {
		let r = y();
		if (!n.value || !t || !r) return;
		g && g.abort();
		let i = new AbortController();
		g = i, l.value = !0, u.value = "";
		try {
			let a = await e.api.previewJoin(t, r, i.signal);
			if (i.signal.aborted || !n.value) return;
			c.value = a;
		} catch (e) {
			if (kl(e) || i.signal.aborted) return;
			c.value = null, u.value = e instanceof R || e instanceof Error ? e.message : "生成加入预览失败";
		} finally {
			g === i && (g = null, l.value = !1);
		}
	}
	async function x(t) {
		if (!t) return;
		o.value = t;
		let c = r.value.find((e) => e.id === t);
		if (c) {
			s.value = c, await b(t);
			return;
		}
		h && h.abort();
		let l = new AbortController();
		h = l, i.value = !0, a.value = "";
		try {
			let r = await e.api.detail(t, l.signal);
			if (l.signal.aborted || !n.value) return;
			s.value = r.team, await b(r.team.id);
		} catch (e) {
			if (kl(e) || l.signal.aborted) return;
			a.value = e instanceof R || e instanceof Error ? e.message : "获取目标 Team 信息失败";
		} finally {
			h === l && (h = null, i.value = !1);
		}
	}
	async function S() {
		if (!n.value) return;
		h && h.abort();
		let t = new AbortController();
		h = t, i.value = !0, a.value = "";
		try {
			let i = await Se(e.api, {
				page: 1,
				pageSize: 50
			}, t.signal);
			if (t.signal.aborted || !n.value) return;
			r.value = i.items, i.items.length === 1 && (o.value = i.items[0].id, s.value = i.items[0], await b(i.items[0].id));
		} catch (e) {
			if (kl(e) || t.signal.aborted) return;
			a.value = e instanceof R || e instanceof Error ? e.message : "加载可选 Team 列表失败";
		} finally {
			h === t && (h = null, i.value = !1);
		}
	}
	function C(e) {
		if (d.value || f.value) return;
		let t = e.target.value;
		c.value = null, u.value = "", p.value = "", m.value = "", t ? x(t) : (o.value = "", s.value = null);
	}
	return {
		buildTargetPayload: y,
		runPreview: b,
		selectAndLoadTeam: x,
		loadTeamOptions: S,
		onTeamDropdownChange: C,
		abortTeam: _,
		abortPreview: v
	};
}
// src/api/teams/joinReceiptRead.ts
async function Pl(e, t, n, r, i) {
	let { page_size: a, ...o } = await e.getJoinRequest(t, n, {
		page: r.page,
		page_size: r.pageSize
	}, i);
	return {
		...o,
		pageSize: a
	};
}
// src/features/teams/useTeamJoinReceipt.ts
function Fl(e, t) {
	let { isActiveDialog: n, stage: r, receipt: i, receiptItems: a, receiptLoading: o, receiptError: s, receiptPage: c, receiptPageSize: l, receiptTotalPages: u } = t, d = null;
	function f() {
		d && (d.abort(), d = null, o.value = !1);
	}
	async function p(t) {
		if (!n.value || !i.value || o.value || t < 1 || a.value && t > u.value) return;
		let r = i.value.team_id, c = i.value.id;
		d && d.abort();
		let f = new AbortController();
		d = f, o.value = !0, s.value = "";
		try {
			let o = await Pl(e.api, r, c, {
				page: t,
				pageSize: l.value
			}, f.signal);
			if (f.signal.aborted || !n.value || i.value?.id !== c) return;
			i.value = o.request, a.value = o;
		} catch (e) {
			if (kl(e) || f.signal.aborted) return;
			s.value = e instanceof Error ? e.message : "加载回执明细失败";
		} finally {
			d === f && (d = null, o.value = !1);
		}
	}
	return ci({
		visible: () => n.value && r.value === "receipt",
		shouldPoll: () => !!(i.value && [
			"preparing",
			"queued",
			"running",
			"waiting"
		].includes(i.value.status)),
		onPoll: () => p(c.value)
	}), {
		loadReceiptPage: p,
		abortReceipt: f
	};
}
// src/features/teams/useTeamJoinLimit.ts
function Il(e, t, n, r) {
	let { isActiveDialog: i, selectedTeam: a, selectedTeamId: o, availableTeams: s, savingLimit: c, inlineLimitInput: l, limitError: u, dialogEpoch: d } = t, f = null;
	function p() {
		f && (f.abort(), f = null, c.value = !1);
	}
	async function m() {
		if (!i.value || !a.value || c.value) return;
		u.value = "";
		let t = l.value.trim();
		if (!/^[1-9]\d*$/.test(t)) {
			u.value = "请输入大于 0 的正整数作为本地计划人数上限";
			return;
		}
		let p = Number(t);
		if (!Number.isSafeInteger(p) || p <= 0) {
			u.value = "本地计划人数上限数值超出有效范围";
			return;
		}
		let m = a.value.id, h = a.value.revision, g = d.value, _ = new AbortController();
		f = _;
		let v = () => !_.signal.aborted && g === d.value && i.value && a.value?.id === m && o.value === m;
		c.value = !0;
		try {
			let t = await e.api.updateTeam(m, {
				expected_revision: h,
				planned_member_limit: p
			}, _.signal);
			if (!v()) return;
			if (t.team.id !== m) throw Error("保存响应的工作区与当前目标不一致，请刷新后重试");
			a.value = t.team;
			let i = s.value.findIndex((e) => e.id === t.team.id);
			i >= 0 && s.value.splice(i, 1, t.team), n("teamUpdated", t.team), n("notify", "本地计划人数上限已更新，正在重新核算席位"), await r(m);
		} catch (e) {
			if (kl(e) || !v()) return;
			u.value = e instanceof R || e instanceof Error ? e.message : "设置本地计划人数上限失败";
		} finally {
			f === _ && (f = null, c.value = !1);
		}
	}
	return {
		saveInlinePlannedLimit: m,
		abortLimit: p
	};
}
// src/features/teams/useTeamJoinSubmit.ts
function Ll(e, t, n, r) {
	let { canConfirmJoin: i, selectedTeam: a, preview: o, dialogEpoch: s, submitting: c, submitError: l, submitNotice: u, receipt: d, stage: f } = t, { buildTargetPayload: p, runPreview: m, selectAndLoadTeam: h, loadReceiptPage: g } = r;
	async function _() {
		if (!i.value || !a.value || !o.value) return;
		let t = p();
		if (!t) return;
		let r = a.value.id, _ = s.value;
		c.value = !0, l.value = "", u.value = "";
		try {
			let i = await e.api.submitJoin(r, t);
			if (n("submitted", i, r), _ !== s.value) return;
			d.value = i, f.value = "receipt", n("notify", "批量加入请求已持久受理，逐项结果见回执。实际入组结果可在邀请列表或任务中心追踪。"), await g(1);
		} catch (e) {
			if (_ !== s.value) return;
			if (e instanceof R) {
				if (e.status === 409 && (e.code === "team_revision_conflict" || e.code === "revision_conflict")) {
					u.value = "工作区状态已变更，已自动重新核算最新席位与名单，请二次确认后提交。", await h(r);
					return;
				}
				if (e.status === 409 && e.code === "team_limit_required") {
					u.value = "需要先配置本地计划人数上限，已重新加载席位核算。", await m(r);
					return;
				}
				l.value = e.message || Z(e.code);
			} else l.value = e instanceof Error ? e.message : "发起加入请求失败";
		} finally {
			_ === s.value && (c.value = !1);
		}
	}
	return { confirmJoin: _ };
}
// src/features/teams/useTeamJoin.ts
function Rl(e, t) {
	let n = Ml(e), { stage: r, availableTeams: i, teamsLoading: a, teamsError: o, selectedTeamId: s, selectedTeam: c, preview: l, previewLoading: d, previewError: f, inlineLimitInput: p, savingLimit: m, limitError: h, submitting: g, submitError: _, submitNotice: v, receipt: y, receiptItems: b, receiptLoading: x, receiptError: S, isActiveDialog: w, dialogEpoch: T } = n, E = Nl(e, n), { runPreview: D, selectAndLoadTeam: O, loadTeamOptions: k, abortTeam: A, abortPreview: j } = E, { loadReceiptPage: M, abortReceipt: N } = Fl(e, n), { saveInlinePlannedLimit: P, abortLimit: F } = Il(e, n, t, D), { confirmJoin: I } = Ll(e, n, t, {
		...E,
		loadReceiptPage: M
	});
	function L() {
		A(), j(), N(), F();
	}
	function R() {
		T.value++, L(), r.value = "preview", i.value = [], a.value = !1, o.value = "", s.value = "", c.value = null, l.value = null, d.value = !1, f.value = "", p.value = "", m.value = !1, h.value = "", g.value = !1, _.value = "", v.value = "", y.value = null, b.value = null, x.value = !1, S.value = "";
	}
	async function z() {
		R(), w.value && e.target && (e.initialTeam ? (c.value = e.initialTeam, s.value = e.initialTeam.id, await D(e.initialTeam.id)) : e.target.targetTeamId ? await O(e.target.targetTeamId) : await k());
	}
	function B() {
		g.value || m.value || (L(), t("close"));
	}
	return u(() => [
		e.open,
		e.initialTeam?.id,
		e.target
	], () => {
		e.open ? (R(), e.visible && z()) : (T.value++, L(), g.value = !1);
	}, { immediate: !0 }), u(() => e.visible, (t) => {
		t ? e.open && (r.value === "receipt" && y.value || (c.value ? l.value || D(c.value.id) : z())) : L();
	}), C(() => {
		T.value++, L();
	}), {
		...n,
		...E,
		saveInlinePlannedLimit: P,
		confirmJoin: I,
		loadReceiptPage: M,
		requestClose: B
	};
}
// src/features/teams/TeamJoinTeamPicker.vue?vue&type=script&setup=true&lang.ts
var zl = {
	key: 0,
	class: "tm-field"
}, Bl = ["value", "disabled"], Vl = { value: "" }, Hl = ["value"], Ul = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Wl = { class: "tm-banner__copy" }, Gl = /* @__PURE__ */ n({
	__name: "TeamJoinTeamPicker",
	props: {
		needsTeamPicker: { type: Boolean },
		selectedTeamId: {},
		teamsLoading: { type: Boolean },
		submitting: { type: Boolean },
		savingLimit: { type: Boolean },
		availableTeams: {},
		teamsError: {},
		formatNullableCount: { type: Function }
	},
	emits: ["teamDropdownChange", "retry"],
	setup(e, { emit: t }) {
		let n = t;
		return (t, i) => e.needsTeamPicker ? (r(), F("div", zl, [
			i[2] ||= x("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
			x("select", {
				value: e.selectedTeamId,
				disabled: e.teamsLoading || e.submitting || e.savingLimit,
				"aria-label": "选择目标 Team",
				onChange: i[0] ||= (e) => n("teamDropdownChange", e)
			}, [x("option", Vl, S(e.teamsLoading ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (r(!0), F(g, null, o(e.availableTeams, (t) => (r(), F("option", {
				key: t.id,
				value: t.id
			}, S(t.display_name || t.name || t.workspace_id) + "（" + S(t.workspace_id) + " · 成员 " + S(e.formatNullableCount(t.confirmed_member_count, "待同步")) + "） ", 9, Hl))), 128))], 40, Bl),
			e.teamsError ? (r(), F("div", Ul, [x("div", Wl, S(e.teamsError), 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[1] ||= (e) => n("retry")
			}, "重试")])) : f("", !0)
		])) : f("", !0);
	}
}), Kl = { class: "tm-field" }, ql = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Jl = { class: "tm-field__label" }, Yl = { class: "tm-field__hint" }, Xl = { class: "tm-preview-grid" }, Zl = { class: "tm-preview-stat is-highlight" }, Ql = { class: "tm-preview-stat" }, $l = { class: "tm-preview-stat" }, eu = { class: "tm-preview-stat" }, tu = { class: "tm-preview-stat" }, nu = { class: "tm-preview-stat" }, ru = { class: "tm-preview-stat" }, iu = /* @__PURE__ */ n({
	__name: "TeamJoinPreviewSummary",
	props: {
		preview: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		return (t, n) => (r(), F("section", Kl, [x("div", ql, [x("span", Jl, " 本次选定名单拆解（去重共 " + S(e.preview.counts.unique_count) + " 个） ", 1), x("span", Yl, " 最近同步：" + S(e.preview.team_last_synced_at ? e.formatDateTime(e.preview.team_last_synced_at) : "尚未同步"), 1)]), x("div", Xl, [
			x("div", Zl, [n[0] ||= x("span", null, "新加入目标", -1), x("strong", null, S(e.preview.counts.new_count), 1)]),
			x("div", Ql, [n[1] ||= x("span", null, "已有邀请直接续接", -1), x("strong", null, S(e.preview.counts.resume_invite_count), 1)]),
			x("div", $l, [n[2] ||= x("span", null, "已是成员跳过", -1), x("strong", null, S(e.preview.counts.already_member_count), 1)]),
			x("div", eu, [n[3] ||= x("span", null, "同 Team 执行可复用", -1), x("strong", null, S(e.preview.counts.same_team_active_count), 1)]),
			x("div", tu, [n[4] ||= x("span", null, "已属其他Team跳过", -1), x("strong", null, S(e.preview.counts.another_team_count), 1)]),
			x("div", nu, [n[5] ||= x("span", null, "缺认证材料跳过", -1), x("strong", null, S(e.preview.counts.missing_auth_count), 1)]),
			x("div", ru, [n[6] ||= x("span", null, "账号不可用或身份变化", -1), x("strong", null, S(e.preview.counts.unavailable_count), 1)])
		])]));
	}
}), au = { class: "tm-seat-meter__head" }, ou = { class: "tm-badge tm-badge--neutral" }, su = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, cu = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, lu = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, uu = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, du = ["disabled"], fu = ["disabled"], pu = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, mu = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, hu = { class: "tm-banner__copy" }, gu = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, _u = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, vu = /* @__PURE__ */ n({
	__name: "TeamJoinCapacityPanel",
	props: {
		preview: {},
		meterToneClass: {},
		meterOccupiedPercent: {},
		meterAddedPercent: {},
		remainingAfterSubmit: {},
		needsCapacityWait: { type: Boolean },
		inlineLimitInput: {},
		savingLimit: { type: Boolean },
		limitError: {},
		formatNullableCount: { type: Function },
		teamCapacityBasisLabel: { type: Function },
		teamReasonLabel: { type: Function }
	},
	emits: ["update:inlineLimitInput", "saveInlinePlannedLimit"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = E({
			get: () => n.inlineLimitInput,
			set: (e) => i("update:inlineLimitInput", e)
		});
		return (t, n) => (r(), F(g, null, [
			x("section", { class: y(["tm-seat-meter", e.meterToneClass]) }, [
				x("div", au, [n[2] ||= x("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), x("span", ou, " 依据：" + S(e.teamCapacityBasisLabel(e.preview.capacity.basis)), 1)]),
				x("div", su, [x("div", {
					class: "tm-seat-meter__fill",
					style: D({ width: `${e.meterOccupiedPercent}%` })
				}, null, 4), x("div", {
					class: "tm-seat-meter__fill--added",
					style: D({ width: `${e.meterAddedPercent}%` })
				}, null, 4)]),
				x("div", cu, [x("span", null, [
					n[3] ||= I(" 已购席位：", -1),
					x("strong", null, S(e.formatNullableCount(e.preview.capacity.purchased_seats, "未返回", " 席")), 1),
					n[4] ||= I(" · 本地计划上限：", -1),
					x("strong", null, S(e.preview.capacity.planned_member_limit !== null && e.preview.capacity.planned_member_limit !== void 0 ? `${e.preview.capacity.planned_member_limit} 人` : "未设置"), 1)
				]), x("span", null, [
					n[5] ||= I(" 当前占用：", -1),
					x("strong", null, S(e.formatNullableCount(e.preview.capacity.occupied_count, "待同步", " 席")), 1),
					n[6] ||= I(" · 本次新增占席：", -1),
					x("strong", null, S(e.formatNullableCount(e.preview.capacity.additional_required, "待同步", " 席")), 1),
					n[7] ||= I(" · 提交后剩余：", -1),
					x("strong", null, S(e.formatNullableCount(e.remainingAfterSubmit, "待同步", " 席")), 1)
				])])
			], 2),
			e.preview.capacity.blocking_reason_code === "team_limit_required" ? (r(), F("div", lu, [
				n[8] ||= x("div", { class: "tm-banner__copy" }, [x("strong", null, "需先设置本地计划人数上限："), x("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
				x("div", uu, [j(x("input", {
					"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数人数上限（含母号）",
					"aria-label": "本地计划人数上限",
					style: {
						flex: "1 1 200px",
						"min-height": "32px",
						padding: "4px 10px",
						border: "1px solid var(--ui-color-border-strong)",
						"border-radius": "6px",
						background: "var(--ui-color-surface)"
					},
					disabled: e.savingLimit
				}, null, 8, du), [[A, a.value]]), x("button", {
					type: "button",
					class: "tm-btn tm-btn--primary tm-btn--sm",
					disabled: e.savingLimit,
					onClick: n[1] ||= (e) => i("saveInlinePlannedLimit")
				}, S(e.savingLimit ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, fu)]),
				e.limitError ? (r(), F("span", pu, S(e.limitError), 1)) : f("", !0)
			])) : !e.preview.capacity.can_submit && e.preview.capacity.blocking_reason_code ? (r(), F("div", mu, [x("div", hu, S(e.teamReasonLabel(e.preview.capacity.blocking_reason_code)), 1)])) : f("", !0),
			e.needsCapacityWait ? (r(), F("div", gu, [...n[9] ||= [x("div", { class: "tm-banner__copy" }, "请求受理后将等待可用席位，不会超额增购。", -1)]])) : f("", !0),
			e.preview.requires_sync ? (r(), F("div", _u, [...n[10] ||= [x("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : f("", !0)
		], 64));
	}
}), yu = { class: "tm-preview-grid" }, bu = { class: "tm-preview-stat" }, xu = { class: "tm-preview-stat is-highlight" }, Su = { class: "tm-preview-stat" }, Cu = { class: "tm-preview-stat" }, wu = { class: "tm-preview-stat" }, Tu = ["disabled"], Eu = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Du = { class: "tm-banner__copy" }, Ou = ["aria-busy"], ku = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Au = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, ju = { class: "tm-cell-primary" }, Mu = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Nu = { class: "tm-cell-sub" }, Pu = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, Fu = ["onClick"], Iu = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Lu = ["disabled"], Ru = { class: "tm-field__hint tm-tabular" }, zu = ["disabled"], Bu = /* @__PURE__ */ n({
	__name: "TeamJoinReceiptPanel",
	props: {
		receipt: {},
		receiptItems: {},
		receiptLoading: { type: Boolean },
		receiptError: {},
		receiptPage: {},
		receiptTotalPages: {},
		receiptOutcomeBadge: { type: Function },
		teamReasonLabel: { type: Function }
	},
	emits: ["loadReceiptPage", "openTask"],
	setup(e, { emit: t }) {
		let n = t;
		return (t, i) => (r(), F(g, null, [
			x("div", yu, [
				x("div", bu, [i[3] ||= x("span", null, "待处理", -1), x("strong", null, S(e.receipt.counts.pending_count), 1)]),
				x("div", xu, [i[4] ||= x("span", null, "已受理（含复用）", -1), x("strong", null, S(e.receipt.counts.accepted_count), 1)]),
				x("div", Su, [i[5] ||= x("span", null, "复用进行中", -1), x("strong", null, S(e.receipt.counts.reused_count), 1)]),
				x("div", Cu, [i[6] ||= x("span", null, "跳过", -1), x("strong", null, S(e.receipt.counts.skipped_count), 1)]),
				x("div", wu, [i[7] ||= x("span", null, "受理失败", -1), x("strong", null, S(e.receipt.counts.failed_count), 1)])
			]),
			x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.receiptLoading,
				onClick: i[0] ||= (t) => n("loadReceiptPage", e.receiptPage)
			}, S(e.receiptLoading ? "正在刷新回执…" : "刷新回执"), 9, Tu),
			e.receiptError ? (r(), F("div", Eu, [x("div", Du, S(e.receiptError), 1)])) : f("", !0),
			x("div", {
				class: "tm-candidate-list",
				style: { "max-height": "280px" },
				"aria-busy": e.receiptLoading
			}, [e.receiptItems?.items.length ? f("", !0) : (r(), F("div", ku, " 当前页暂无明细条目。 ")), (r(!0), F(g, null, o(e.receiptItems?.items ?? [], (t) => (r(), F("div", {
				key: t.ordinal,
				class: "tm-candidate-row"
			}, [x("div", Au, [x("div", ju, [i[8] ||= x("span", null, "目标账号", -1), x("span", Mu, S(t.account_id ? `#${t.account_id}` : `目标 ${t.ordinal + 1}`), 1)]), x("div", Nu, S(t.message || (t.reason_code ? e.teamReasonLabel(t.reason_code) : "等待后台处理")), 1)]), x("div", Pu, [x("span", { class: y(["tm-badge", `tm-badge--${e.receiptOutcomeBadge(t.acceptance_status).tone}`]) }, S(e.receiptOutcomeBadge(t.acceptance_status).label), 3), t.task_id ? (r(), F("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				onClick: (e) => n("openTask", t.task_id, t.run_id)
			}, " 查看任务 ", 8, Fu)) : f("", !0)])]))), 128))], 8, Ou),
			e.receiptTotalPages > 1 ? (r(), F("div", Iu, [
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage <= 1 || e.receiptLoading,
					onClick: i[1] ||= (t) => n("loadReceiptPage", e.receiptPage - 1)
				}, " 上一页 ", 8, Lu),
				x("span", Ru, " 第 " + S(e.receiptPage) + " / " + S(e.receiptTotalPages) + " 页（共 " + S(e.receiptItems?.total ?? e.receipt.counts.unique_count) + " 条） ", 1),
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage >= e.receiptTotalPages || e.receiptLoading,
					onClick: i[2] ||= (t) => n("loadReceiptPage", e.receiptPage + 1)
				}, " 下一页 ", 8, zu)
			])) : f("", !0)
		], 64));
	}
}), Vu = ["aria-busy"], Hu = { class: "tm-dialog__head" }, Uu = { class: "tm-dialog__kicker" }, Wu = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, Gu = { class: "tm-mono" }, Ku = { class: "tm-dialog__desc" }, qu = { class: "tm-mono" }, Ju = ["disabled"], Yu = {
	key: 0,
	class: "tm-dialog__body"
}, Xu = {
	key: 0,
	class: "tm-banner tm-banner--info",
	role: "status"
}, Zu = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Qu = { class: "tm-banner__copy" }, $u = {
	key: 3,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, ed = { class: "tm-banner__copy" }, td = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, nd = { class: "tm-banner__copy" }, rd = {
	key: 1,
	class: "tm-dialog__body"
}, id = { class: "tm-dialog__foot" }, ad = { class: "tm-dialog__foot-right" }, od = ["disabled"], sd = ["disabled"], cd = { class: "tm-field__hint" }, ld = { class: "tm-dialog__foot-right" }, ud = /* @__PURE__ */ n({
	__name: "TeamJoinModal",
	props: {
		open: { type: Boolean },
		api: {},
		initialTeam: {},
		target: {},
		visible: { type: Boolean },
		formatDateTime: { type: Function }
	},
	emits: [
		"close",
		"submitted",
		"openTask",
		"openTeamDetail",
		"teamUpdated",
		"notify"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, a = k();
		W(a, () => n.open && n.visible, () => n.visible);
		let { stage: o, availableTeams: s, teamsLoading: c, teamsError: u, selectedTeamId: d, selectedTeam: p, preview: m, previewLoading: h, previewError: _, inlineLimitInput: v, savingLimit: b, limitError: C, submitting: w, submitError: E, submitNotice: D, receipt: O, receiptItems: A, receiptLoading: j, receiptError: M, needsTeamPicker: N, effectiveTeamId: L, canConfirmJoin: R, meterOccupiedPercent: z, meterAddedPercent: B, remainingAfterSubmit: V, needsCapacityWait: H, meterToneClass: U, receiptPage: ee, receiptTotalPages: G, onTeamDropdownChange: te, selectAndLoadTeam: K, loadTeamOptions: ne, runPreview: re, saveInlinePlannedLimit: ie, confirmJoin: q, loadReceiptPage: J, requestClose: Y } = Rl(n, i);
		function X(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Y();
		}
		return (t, n) => (r(), F("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": P(w) || P(b) || P(h) || P(j),
			onCancel: n[9] ||= T((...e) => P(Y) && P(Y)(...e), ["prevent"]),
			onClick: X
		}, [
			x("div", Hu, [x("div", null, [
				x("p", Uu, S(P(o) === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				x("h3", Wu, [I(S(P(o) === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), P(o) === "receipt" && P(O) ? (r(), F(g, { key: 0 }, [x("span", Gu, "#" + S(P(O).id), 1), x("span", {
					class: y(["tm-badge", `tm-badge--${P(Be)(P(O).status)}`]),
					role: "status"
				}, S(P(jl)(P(O).status)), 3)], 64)) : f("", !0)]),
				x("p", Ku, [P(p) ? (r(), F(g, { key: 0 }, [
					n[10] ||= I(" 目标工作区：", -1),
					x("strong", null, S(P(p).display_name || P(p).name || P(p).workspace_id), 1),
					n[11] ||= I(" （", -1),
					x("span", qu, S(P(p).workspace_id), 1),
					n[12] ||= I("） ", -1)
				], 64)) : (r(), F(g, { key: 1 }, [I(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), x("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: P(w) || P(b),
				onClick: n[0] ||= (...e) => P(Y) && P(Y)(...e)
			}, " × ", 8, Ju)]),
			P(o) === "preview" ? (r(), F("div", Yu, [
				l(Gl, {
					"needs-team-picker": P(N),
					"selected-team-id": P(d),
					"teams-loading": P(c),
					submitting: P(w),
					"saving-limit": P(b),
					"available-teams": P(s),
					"teams-error": P(u),
					"format-nullable-count": P($),
					onTeamDropdownChange: P(te),
					onRetry: n[1] ||= (t) => e.target?.targetTeamId ? P(K)(e.target.targetTeamId) : P(ne)()
				}, null, 8, [
					"needs-team-picker",
					"selected-team-id",
					"teams-loading",
					"submitting",
					"saving-limit",
					"available-teams",
					"teams-error",
					"format-nullable-count",
					"onTeamDropdownChange"
				]),
				P(h) ? (r(), F("div", Xu, [...n[13] ||= [x("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : f("", !0),
				P(_) ? (r(), F("div", Zu, [x("div", Qu, S(P(_)), 1), P(L) ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[2] ||= (e) => P(re)(P(L))
				}, " 重新核算 ")) : f("", !0)])) : f("", !0),
				P(m) ? (r(), F(g, { key: 2 }, [l(iu, {
					preview: P(m),
					"format-date-time": e.formatDateTime
				}, null, 8, ["preview", "format-date-time"]), l(vu, {
					preview: P(m),
					"meter-tone-class": P(U),
					"meter-occupied-percent": P(z),
					"meter-added-percent": P(B),
					"remaining-after-submit": P(V),
					"needs-capacity-wait": P(H),
					"inline-limit-input": P(v),
					"saving-limit": P(b),
					"limit-error": P(C),
					"format-nullable-count": P($),
					"team-capacity-basis-label": P(tt),
					"team-reason-label": P(Z),
					"onUpdate:inlineLimitInput": n[3] ||= (e) => v.value = e,
					onSaveInlinePlannedLimit: P(ie)
				}, null, 8, [
					"preview",
					"meter-tone-class",
					"meter-occupied-percent",
					"meter-added-percent",
					"remaining-after-submit",
					"needs-capacity-wait",
					"inline-limit-input",
					"saving-limit",
					"limit-error",
					"format-nullable-count",
					"team-capacity-basis-label",
					"team-reason-label",
					"onSaveInlinePlannedLimit"
				])], 64)) : f("", !0),
				P(D) ? (r(), F("div", $u, [x("div", ed, S(P(D)), 1)])) : f("", !0),
				P(E) ? (r(), F("div", td, [x("div", nd, S(P(E)), 1)])) : f("", !0)
			])) : P(O) ? (r(), F("div", rd, [l(Bu, {
				receipt: P(O),
				"receipt-items": P(A),
				"receipt-loading": P(j),
				"receipt-error": P(M),
				"receipt-page": P(ee),
				"receipt-total-pages": P(G),
				"receipt-outcome-badge": P(Al),
				"team-reason-label": P(Z),
				onLoadReceiptPage: P(J),
				onOpenTask: n[4] ||= (e, t) => i("openTask", e, t)
			}, null, 8, [
				"receipt",
				"receipt-items",
				"receipt-loading",
				"receipt-error",
				"receipt-page",
				"receipt-total-pages",
				"receipt-outcome-badge",
				"team-reason-label",
				"onLoadReceiptPage"
			])])) : f("", !0),
			x("div", id, [P(o) === "preview" ? (r(), F(g, { key: 0 }, [n[14] ||= x("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), x("div", ad, [x("button", {
				type: "button",
				class: "tm-btn",
				disabled: P(w) || P(b),
				onClick: n[5] ||= (...e) => P(Y) && P(Y)(...e)
			}, " 取消 ", 8, od), x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !P(R),
				onClick: n[6] ||= (...e) => P(q) && P(q)(...e)
			}, S(P(w) ? "正在受理…" : "确认发起加入"), 9, sd)])], 64)) : (r(), F(g, { key: 1 }, [x("span", cd, " 共请求 " + S(P(O)?.counts.requested_count ?? 0) + " 个目标账号 ", 1), x("div", ld, [P(L) ? (r(), F("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: n[7] ||= (e) => i("openTeamDetail", P(L))
			}, " 进入 Team 邀请列表追踪 ")) : f("", !0), x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: n[8] ||= (...e) => P(Y) && P(Y)(...e)
			}, "完成并关闭")])], 64))])
		], 40, Vu));
	}
});
// src/features/teams/useTeamsList.ts
function dd(e, t) {
	let n = Gn(() => e.visible), r = _({
		page: 1,
		pageSize: 20,
		filters: {
			q: "",
			role: "",
			lastSyncStatus: ""
		}
	}), i = k(!1), a = k(""), o = k([]), c = k(0), l = k({}), d = k(/* @__PURE__ */ new Set()), f = null, p = 0;
	function m() {
		p += 1, f?.abort(), f = null;
	}
	let h = Rn(r, H, m), g = E(() => o.value.length > 0 && o.value.every((e) => d.value.has(e.id))), v = E(() => !g.value && o.value.some((e) => d.value.has(e.id)));
	function y(e) {
		let t = new Set(d.value);
		for (let n of o.value) e ? t.add(n.id) : t.delete(n.id);
		d.value = t;
	}
	function b(e, t) {
		let n = new Set(d.value);
		t ? n.add(e) : n.delete(e), d.value = n;
	}
	function x() {
		d.value = /* @__PURE__ */ new Set();
	}
	let S = E(() => {
		let e = [];
		return r.filters.q && e.push({
			key: "q",
			label: `关键词：${r.filters.q}`,
			removeLabel: "清除关键词筛选"
		}), r.filters.role && e.push({
			key: "role",
			label: `母号角色：${Q(r.filters.role)}`,
			removeLabel: "清除母号角色筛选"
		}), r.filters.lastSyncStatus && e.push({
			key: "lastSyncStatus",
			label: `同步状态：${Qe(r.filters.lastSyncStatus)}`,
			removeLabel: "清除同步状态筛选"
		}), e;
	}), w = E(() => S.value.length > 0);
	function T(e) {
		e === "q" ? L() : (e === "role" ? r.filters.role = "" : e === "lastSyncStatus" && (r.filters.lastSyncStatus = ""), r.page = 1, h.scheduleRead());
	}
	function D() {
		M(), r.filters.q = "", r.filters.role = "", r.filters.lastSyncStatus = "", r.page = 1, h.scheduleRead();
	}
	function O(e) {
		r.filters.q = e, r.page = 1, h.scheduleRead();
	}
	let { searchDraft: A, setSearchDraft: j, resetSearchDraft: M, submitSearch: N, flushPendingSearch: P, compositionStart: F, compositionEnd: I } = zn(() => r.filters.q, O);
	function L() {
		M(), r.filters.q && O("");
	}
	function R(e) {
		r.filters.role = e, r.page = 1, t.closeFilters(), h.scheduleRead();
	}
	function z(e) {
		r.filters.lastSyncStatus = e, r.page = 1, t.closeFilters(), h.scheduleRead();
	}
	function B(e) {
		e !== r.page && (t.closeMenu(), h.setPage(e));
	}
	function V(e) {
		e !== r.pageSize && (t.closeMenu(), h.setSize(e));
	}
	async function H(s = {}) {
		if (!h.startRead(s.silent) || !n.value) return;
		f?.abort();
		let u = new AbortController();
		f = u;
		let d = ++p;
		s.silent || (i.value = !0), a.value = "";
		let m = {
			pageSize: r.pageSize,
			filters: { ...r.filters }
		}, g = s.includeFacets ?? !0, _ = () => !u.signal.aborted && d === p;
		try {
			let n = await h.readPage((t) => xe(e.api, {
				...m,
				page: t
			}, g, u.signal), _, {
				silent: s.silent,
				clearRows: () => {
					o.value = [], t.onResult(o.value);
				}
			});
			if (!n || !_()) return;
			let r = n.response;
			o.value = n.outOfRange ? [] : r.items, n.outOfRange && (a.value = Ln), c.value = r.total, t.onResult(o.value), r.facets && Object.keys(r.facets).length > 0 && (l.value = r.facets);
		} catch (e) {
			if (!_()) return;
			let t = e instanceof Error ? e.message : "加载 Team 工作区列表失败";
			s.silent || (a.value = t);
		} finally {
			f === u && (f = null), d === p && (i.value = !1);
		}
	}
	function U(e) {
		d.value = new Set([...d.value].filter((t) => t !== e)), o.value = o.value.filter((t) => t.id !== e), c.value = Math.max(0, c.value - 1);
	}
	return ci({
		visible: () => e.visible,
		shouldPoll: () => o.value.some(at),
		onPoll: () => H({
			silent: !0,
			includeFacets: !1
		}),
		onResume: !1,
		intervalMs: 3e3
	}), s(() => {
		H();
	}), u(n, (e) => {
		e ? h.scheduleRead(P) : (h.cancel(), m(), i.value = !1, t.onHidden());
	}, { flush: "sync" }), C(() => {
		m();
	}), {
		setSearchDraft: j,
		submitSearch: N,
		compositionStart: F,
		compositionEnd: I,
		query: r,
		searchDraft: A,
		loading: i,
		error: a,
		items: o,
		total: c,
		facets: l,
		selectedIds: d,
		pageSelected: g,
		pageIndeterminate: v,
		activeFilterChips: S,
		isFiltered: w,
		toggleSelectAllPage: y,
		toggleSelectRow: b,
		clearSelection: x,
		removeFilter: T,
		clearAllFilters: D,
		clearSearch: L,
		applyRoleFilter: R,
		applySyncStatusFilter: z,
		handlePageChange: B,
		handleSizeChange: V,
		fetchList: H,
		removeDeleted: U
	};
}
// src/features/teams/useTeamsListActions.ts
function fd(e, t) {
	let n = k(!1), r = k(/* @__PURE__ */ new Set());
	async function i(n) {
		if (r.value.has(n.id)) return;
		let i = new Set(r.value);
		i.add(n.id), r.value = i;
		try {
			let r = await e.api.syncTeam(n.id);
			e.callbacks.notify(r.reused ? `工作区「${qe(n)}」已有进行中的同步任务` : `已启动工作区「${qe(n)}」同步`), await t.fetchList({
				silent: !0,
				includeFacets: !1
			});
		} catch (t) {
			e.callbacks.notify(t instanceof Error ? t.message : "同步工作区提交失败");
		} finally {
			let e = new Set(r.value);
			e.delete(n.id), r.value = e;
		}
	}
	async function a() {
		let r = [...t.selectedIds.value];
		if (r.length && !n.value) {
			n.value = !0;
			try {
				let n = await e.api.syncTeamsBulk(r);
				e.callbacks.notify(`批量同步已受理：排队 ${n.accepted_count - n.reused_count}，复用 ${n.reused_count}，跳过 ${n.skipped_count}`), t.clearSelection(), await t.fetchList({
					silent: !0,
					includeFacets: !1
				});
			} catch (t) {
				e.callbacks.notify(t instanceof Error ? t.message : "批量同步提交失败");
			} finally {
				n.value = !1;
			}
		}
	}
	return {
		bulkSyncing: n,
		syncingIds: r,
		handleSyncOne: i,
		handleBulkSync: a
	};
}
// src/features/teams/TeamsListFilters.vue?vue&type=script&setup=true&lang.ts
var pd = {
	scope: "col",
	class: "ui-col-check"
}, md = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], hd = { scope: "col" }, gd = { scope: "col" }, _d = { class: "list-filter-options" }, vd = { class: "list-filter-option" }, yd = ["checked"], bd = [
	"value",
	"checked",
	"onChange"
], xd = { key: 0 }, Sd = { class: "list-filter-actions" }, Cd = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, wd = {
	scope: "col",
	title: "远端待接受的邀请数"
}, Td = { scope: "col" }, Ed = { scope: "col" }, Dd = { scope: "col" }, Od = { class: "list-filter-options" }, kd = { class: "list-filter-option" }, Ad = ["checked"], jd = [
	"value",
	"checked",
	"onChange"
], Md = { key: 0 }, Nd = { class: "list-filter-actions" }, Pd = /* @__PURE__ */ n({
	__name: "TeamsListFilters",
	props: {
		filters: {},
		facets: {},
		visible: { type: Boolean },
		openFilter: {},
		selection: {},
		mobileFilters: {}
	},
	emits: [
		"select-page",
		"role",
		"sync-status",
		"filter",
		"resize",
		"nudge"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, s = [
			{
				value: "owner",
				label: "所有者"
			},
			{
				value: "admin",
				label: "管理员"
			},
			{
				value: "member",
				label: "成员"
			},
			{
				value: "unknown",
				label: "待核验"
			}
		], c = [
			{
				value: "never",
				label: "未同步"
			},
			{
				value: "queued",
				label: "排队同步"
			},
			{
				value: "running",
				label: "同步中"
			},
			{
				value: "success",
				label: "已同步"
			},
			{
				value: "failed",
				label: "同步失败"
			},
			{
				value: "partial_success",
				label: "部分同步"
			},
			{
				value: "interrupted",
				label: "同步中断"
			}
		];
		function u(e, t) {
			let r = n.facets[e];
			if (!r) return null;
			let i = r.find((e) => e.value === t);
			return i ? i.count : null;
		}
		return (t, n) => (r(), F("thead", null, [x("tr", null, [
			x("th", pd, [e.mobileFilters ? f("", !0) : (r(), F("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, md))]),
			x("th", hd, [n[23] ||= I(" 工作区 ", -1), l(X, {
				label: "工作区",
				onStart: n[1] ||= (e) => i("resize", 1, e),
				onNudge: n[2] ||= (e) => i("nudge", 1, e)
			})]),
			x("th", gd, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "管理母号",
				active: !!e.filters.role,
				summary: e.filters.role ? P(Q)(e.filters.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[6] ||= (e) => i("filter", e ? "role" : null)
			}, {
				default: a(() => [x("fieldset", _d, [
					n[25] ||= x("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
					x("label", vd, [x("input", {
						type: "radio",
						name: "team-role",
						value: "",
						checked: !e.filters.role,
						onChange: n[3] ||= (e) => i("role", "")
					}, null, 40, yd), n[24] ||= x("span", null, "全部角色", -1)]),
					(r(), F(g, null, o(s, (t) => x("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						x("input", {
							type: "radio",
							name: "team-role",
							value: t.value,
							checked: e.filters.role === t.value,
							onChange: (e) => i("role", t.value)
						}, null, 40, bd),
						x("span", null, S(t.label), 1),
						u("role", t.value) === null ? f("", !0) : (r(), F("small", xd, S(u("role", t.value)), 1))
					])), 64))
				]), x("div", Sd, [x("button", {
					type: "button",
					onClick: n[4] ||= (e) => i("role", "")
				}, "清除"), x("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[5] ||= (e) => i("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(X, {
				label: "管理母号",
				onStart: n[7] ||= (e) => i("resize", 2, e),
				onNudge: n[8] ||= (e) => i("nudge", 2, e)
			})]),
			x("th", Cd, [n[26] ||= I(" 已确认 ", -1), l(X, {
				label: "已确认成员",
				onStart: n[9] ||= (e) => i("resize", 3, e),
				onNudge: n[10] ||= (e) => i("nudge", 3, e)
			})]),
			x("th", wd, [n[27] ||= I(" 待接受 ", -1), l(X, {
				label: "待接受邀请",
				onStart: n[11] ||= (e) => i("resize", 4, e),
				onNudge: n[12] ||= (e) => i("nudge", 4, e)
			})]),
			x("th", Td, [n[28] ||= I(" 处理中 ", -1), l(X, {
				label: "处理中",
				onStart: n[13] ||= (e) => i("resize", 5, e),
				onNudge: n[14] ||= (e) => i("nudge", 5, e)
			})]),
			x("th", Ed, [n[29] ||= I(" 席位 / 上限 ", -1), l(X, {
				label: "席位 / 上限",
				onStart: n[15] ||= (e) => i("resize", 6, e),
				onNudge: n[16] ||= (e) => i("nudge", 6, e)
			})]),
			x("th", Dd, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "最近同步",
				active: !!e.filters.lastSyncStatus,
				summary: e.filters.lastSyncStatus ? P(Qe)(e.filters.lastSyncStatus) : "",
				open: e.visible && e.openFilter === "lastSyncStatus",
				"onUpdate:open": n[20] ||= (e) => i("filter", e ? "lastSyncStatus" : null)
			}, {
				default: a(() => [x("fieldset", Od, [
					n[31] ||= x("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
					x("label", kd, [x("input", {
						type: "radio",
						name: "team-sync",
						value: "",
						checked: !e.filters.lastSyncStatus,
						onChange: n[17] ||= (e) => i("sync-status", "")
					}, null, 40, Ad), n[30] ||= x("span", null, "全部同步状态", -1)]),
					(r(), F(g, null, o(c, (t) => x("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						x("input", {
							type: "radio",
							name: "team-sync",
							value: t.value,
							checked: e.filters.lastSyncStatus === t.value,
							onChange: (e) => i("sync-status", t.value)
						}, null, 40, jd),
						x("span", null, S(t.label), 1),
						u("lastSyncStatus", t.value) === null ? f("", !0) : (r(), F("small", Md, S(u("lastSyncStatus", t.value)), 1))
					])), 64))
				]), x("div", Nd, [x("button", {
					type: "button",
					onClick: n[18] ||= (e) => i("sync-status", "")
				}, "清除"), x("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[19] ||= (e) => i("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(X, {
				label: "最近同步",
				onStart: n[21] ||= (e) => i("resize", 7, e),
				onNudge: n[22] ||= (e) => i("nudge", 7, e)
			})]),
			n[32] ||= x("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Fd = { class: "ui-col-check" }, Id = ["aria-label", "checked"], Ld = { "data-label": "工作区" }, Rd = { class: "tm-workspace-identity" }, zd = { class: "tm-workspace-copy" }, Bd = { class: "tm-workspace-title-row" }, Vd = ["title"], Hd = { class: "tm-workspace-sub" }, Ud = ["title"], Wd = { class: "tm-workspace-sub" }, Gd = ["aria-label"], Kd = { "data-label": "管理母号" }, qd = { class: "tm-cell-stack" }, Jd = { class: "tm-cell-primary" }, Yd = ["title"], Xd = { key: 1 }, Zd = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, Qd = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, $d = { "data-label": "已确认成员" }, ef = { class: "tm-metric-cell" }, tf = { "data-label": "待接受邀请" }, nf = { class: "tm-metric-cell" }, rf = { "data-label": "处理中" }, af = { class: "tm-metric-cell" }, of = { "data-label": "席位 / 上限" }, sf = { class: "tm-cell-stack" }, cf = { class: "tm-cell-primary" }, lf = { class: "tm-cell-sub" }, uf = { "data-label": "最近同步" }, df = { class: "tm-cell-stack" }, ff = { class: "tm-cell-primary" }, pf = {
	key: 0,
	class: "tm-badge__dot"
}, mf = { class: "tm-cell-sub tm-tabular" }, hf = { "data-label": "操作" }, gf = { class: "tm-row-actions" }, _f = ["disabled"], vf = ["data-team-more"], yf = /* @__PURE__ */ n({
	__name: "TeamListRow",
	props: {
		team: {},
		selected: { type: Boolean },
		syncing: { type: Boolean },
		visible: { type: Boolean },
		openActionId: {},
		deleteOpen: { type: Boolean },
		formatDateTime: { type: Function }
	},
	emits: [
		"open-detail",
		"open-join",
		"select",
		"sync",
		"menu",
		"tasks",
		"edit",
		"change-manager",
		"delete",
		"task",
		"account"
	],
	setup(e, { emit: t }) {
		let n = t;
		function i(e) {
			return `tm-badge--${e}`;
		}
		return (t, o) => (r(), F("tr", { class: y({ "is-selected": e.selected }) }, [
			x("td", Fd, [x("input", {
				type: "checkbox",
				"aria-label": `选择工作区 ${P(qe)(e.team)}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.team.id, t.target.checked)
			}, null, 40, Id)]),
			x("td", Ld, [x("div", Rd, [x("div", {
				class: "tm-workspace-avatar",
				style: D({ "--tm-hue": String(P(rt)(e.team.workspace_id)) }),
				"aria-hidden": "true"
			}, S(P(it)(P(qe)(e.team))), 5), x("div", zd, [
				x("div", Bd, [x("button", {
					type: "button",
					class: "tm-workspace-name-btn",
					title: P(qe)(e.team),
					onClick: o[1] ||= (t) => n("open-detail", e.team.id, "members")
				}, S(P(qe)(e.team)), 9, Vd)]),
				x("div", Hd, [x("span", {
					class: "tm-mono",
					title: e.team.workspace_id
				}, S(e.team.workspace_id), 9, Ud)]),
				x("div", Wd, [x("span", { class: y(["tm-badge", i(P(ke)(e.team.availability?.status))]) }, S(P(Oe)(e.team.availability?.status)), 3)]),
				e.team.last_sync_status === "failed" || P(Ae)(e.team) ? (r(), F("div", {
					key: 0,
					class: y(["tm-cell-sub tm-availability-reason", { "is-danger": e.team.last_sync_status === "failed" }])
				}, S(e.team.last_sync_status === "failed" ? P(je)(e.team) : P(Ae)(e.team)), 3)) : f("", !0),
				e.team.latest_sync_task?.task_id ? (r(), F("button", {
					key: 1,
					type: "button",
					class: "tm-link-btn tm-tabular",
					"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
					onClick: o[2] ||= (t) => n("task", e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
				}, " 同步任务 #" + S(e.team.latest_sync_task.task_id), 9, Gd)) : f("", !0)
			])])]),
			x("td", Kd, [x("div", qd, [x("div", Jd, [e.team.manager_account.id ? (r(), F("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn",
				title: e.team.manager_account.email || void 0,
				onClick: o[3] ||= (t) => n("account", e.team.manager_account.id)
			}, S(e.team.manager_account.email || `#${e.team.manager_account.id}`), 9, Yd)) : (r(), F("span", Xd, S(e.team.manager_account.email || "—"), 1))]), x("div", Zd, [x("span", { class: y(["tm-badge", i(P(Xe)(e.team.role))]) }, S(P(Q)(e.team.role)), 3), e.team.manager_account.archived ? (r(), F("span", Qd, "已归档")) : f("", !0)])])]),
			x("td", $d, [x("div", ef, [x("span", { class: y(["tm-metric-val", { "is-null": e.team.confirmed_member_count === null }]) }, S(P($)(e.team.confirmed_member_count, "待同步")), 3)])]),
			x("td", tf, [x("div", nf, [x("span", { class: y(["tm-metric-val", { "is-null": e.team.pending_invite_count === null }]) }, S(P($)(e.team.pending_invite_count, "待同步")), 3)])]),
			x("td", rf, [x("div", af, [x("span", { class: y(["tm-metric-val", { "is-processing": (e.team.processing_count ?? 0) > 0 }]) }, S(P($)(e.team.processing_count, "—")), 3)])]),
			x("td", of, [x("div", sf, [x("div", cf, [x("span", null, S(P(nt)(e.team).primary), 1)]), x("div", lf, [x("span", { class: y(["tm-badge", i(P(nt)(e.team).tone)]) }, S(P(nt)(e.team).secondary), 3)])])]),
			x("td", uf, [x("div", df, [x("div", ff, [x("span", { class: y(["tm-badge", i(P($e)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), F("span", pf)) : f("", !0), I(" " + S(P(Qe)(e.team.last_sync_status)), 1)], 2)]), x("div", mf, S(e.team.last_synced_at ? e.formatDateTime(e.team.last_synced_at) : "暂无成功快照"), 1)])]),
			x("td", hf, [x("div", gf, [
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: o[4] ||= (t) => n("open-detail", e.team.id, "members")
				}, " 查看 "),
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					title: "选择账号批量邀请并自动加入",
					onClick: o[5] ||= (t) => n("open-join", e.team)
				}, " 拉人 "),
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.syncing || e.team.last_sync_status === "queued" || e.team.last_sync_status === "running",
					onClick: o[6] ||= (t) => n("sync", e.team)
				}, S(e.syncing ? "同步中" : "同步"), 9, _f),
				l(P(ce), {
					open: e.visible && e.openActionId === e.team.id,
					modal: !1,
					"onUpdate:open": o[12] ||= (t) => n("menu", t ? e.team.id : null)
				}, {
					default: a(() => [l(P(ue), { "as-child": "" }, {
						default: a(() => [x("button", {
							type: "button",
							class: "tm-inline-menu-trigger",
							"data-team-more": e.team.id,
							"aria-label": "更多操作"
						}, " ··· ", 8, vf)]),
						_: 1
					}), l(P(de), null, {
						default: a(() => [l(P(le), {
							class: "tm-inline-menu__panel tm-list-menu__panel",
							"data-team-menu": e.team.id,
							side: "bottom",
							align: "end",
							"side-offset": 5,
							"collision-padding": 8,
							onCloseAutoFocus: o[11] ||= (t) => {
								e.deleteOpen && t.preventDefault();
							}
						}, {
							default: a(() => [
								x("button", {
									type: "button",
									onClick: o[7] ||= (t) => n("tasks", e.team)
								}, "查看相关任务"),
								x("button", {
									type: "button",
									onClick: o[8] ||= (t) => n("edit", e.team)
								}, "设置别名与上限"),
								x("button", {
									type: "button",
									onClick: o[9] ||= (t) => n("change-manager", e.team)
								}, "更换管理母号"),
								x("button", {
									type: "button",
									class: "tm-menu-danger",
									onClick: o[10] ||= (t) => n("delete", e.team)
								}, "删除工作区")
							]),
							_: 1
						}, 8, ["data-team-menu"])]),
						_: 1
					})]),
					_: 1
				}, 8, ["open"])
			])])
		], 2));
	}
}), bf = ["aria-busy"], xf = /* @__PURE__ */ n({
	__name: "TeamsListTable",
	props: {
		items: {},
		filters: {},
		facets: {},
		selectedIds: {},
		syncingIds: {},
		loading: { type: Boolean },
		error: {},
		isFiltered: { type: Boolean },
		visible: { type: Boolean },
		openFilter: {},
		openActionId: {},
		deleteOpen: { type: Boolean },
		pageSelected: { type: Boolean },
		pageIndeterminate: { type: Boolean },
		formatDateTime: { type: Function }
	},
	emits: [
		"open-detail",
		"open-join",
		"select",
		"sync",
		"menu",
		"tasks",
		"edit",
		"change-manager",
		"delete",
		"task",
		"account",
		"select-page",
		"role",
		"sync-status",
		"filter",
		"close-menu",
		"refresh",
		"clear-filters",
		"open-bind"
	],
	setup(e, { emit: t }) {
		let n = e, { mobileFilters: i, selection: s } = vi(n, "全选当前页工作区", () => !n.items.length), c = t, { widths: u, total: d, resize: p, resizeWithKeyboard: m } = Y({
			defaults: [
				36,
				194,
				174,
				72,
				72,
				62,
				144,
				152,
				200
			],
			storageKey: "turb_teams_list_column_widths_v2",
			min: 36,
			max: 640
		});
		return (t, n) => (r(), F(g, null, [l(q, w({ breakpoint: 680 }, P(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
			default: a(() => [x("div", {
				ref_key: "mobileFilters",
				ref: i,
				style: { display: "contents" }
			}, null, 512)]),
			_: 1
		}, 16), x("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "Team 工作区表格，可横向滚动",
			"aria-busy": e.loading,
			onScroll: n[19] ||= (e) => c("close-menu")
		}, [x("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: D({ "--ui-table-width": `${P(d)}px` })
		}, [
			n[20] ||= x("caption", { class: "ui-sr-only" }, " 已绑定的 ChatGPT Team 工作区列表 ", -1),
			x("colgroup", null, [(r(!0), F(g, null, o(P(u), (e, t) => (r(), F("col", {
				key: t,
				style: D({ width: `${e}px` })
			}, null, 4))), 128))]),
			l(Pd, {
				filters: e.filters,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				selection: P(s),
				"mobile-filters": P(i),
				onSelectPage: n[1] ||= (e) => c("select-page", e),
				onRole: n[2] ||= (e) => c("role", e),
				onSyncStatus: n[3] ||= (e) => c("sync-status", e),
				onFilter: n[4] ||= (e) => c("filter", e),
				onResize: P(p),
				onNudge: P(m)
			}, null, 8, [
				"filters",
				"facets",
				"visible",
				"open-filter",
				"selection",
				"mobile-filters",
				"onResize",
				"onNudge"
			]),
			x("tbody", null, [(r(!0), F(g, null, o(e.items, (t) => (r(), b(yf, {
				key: t.id,
				team: t,
				selected: e.selectedIds.has(t.id),
				syncing: e.syncingIds.has(t.id),
				visible: e.visible,
				"open-action-id": e.openActionId,
				"delete-open": e.deleteOpen,
				"format-date-time": e.formatDateTime,
				onOpenDetail: n[5] ||= (e, t) => c("open-detail", e, t),
				onOpenJoin: n[6] ||= (e) => c("open-join", e),
				onSelect: n[7] ||= (e, t) => c("select", e, t),
				onSync: n[8] ||= (e) => c("sync", e),
				onMenu: n[9] ||= (e) => c("menu", e),
				onTasks: n[10] ||= (e) => c("tasks", e),
				onEdit: n[11] ||= (e) => c("edit", e),
				onChangeManager: n[12] ||= (e) => c("change-manager", e),
				onDelete: n[13] ||= (e) => c("delete", e),
				onTask: n[14] ||= (e, t) => c("task", e, t),
				onAccount: n[15] ||= (e) => c("account", e)
			}, null, 8, [
				"team",
				"selected",
				"syncing",
				"visible",
				"open-action-id",
				"delete-open",
				"format-date-time"
			]))), 128)), e.items.length ? f("", !0) : (r(), b(J, {
				key: 0,
				colspan: 9,
				loading: e.loading,
				error: e.error,
				"loading-title": "正在加载 Team 工作区",
				"loading-text": "获取已绑定的工作区、成员快照与同步状态",
				"error-title": "加载工作区列表失败",
				title: e.isFiltered ? "没有匹配的工作区" : "还没有绑定的 Team 工作区",
				text: e.isFiltered ? "可调整搜索关键词或清除筛选条件后再试。" : "选择一个已有 ChatGPT Team 管理权的主账号完成探测与绑定，即可统一管理成员、席位并自动批量拉人。",
				"retry-label": "重试",
				onRetry: n[18] ||= (e) => c("refresh")
			}, {
				default: a(() => [!e.loading && !e.error && !e.isFiltered ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--primary",
					onClick: n[16] ||= (e) => c("open-bind")
				}, " 绑定已有 Team ")) : !e.loading && !e.error && e.isFiltered ? (r(), F("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[17] ||= (e) => c("clear-filters")
				}, " 清除筛选条件 ")) : f("", !0)]),
				_: 1
			}, 8, [
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 4)], 40, bf)], 64));
	}
}), Sf = ["aria-busy"], Cf = { class: "tm-dialog__head" }, wf = ["disabled"], Tf = {
	key: 0,
	class: "tm-cell-stack"
}, Ef = { class: "tm-field__hint tm-mono" }, Df = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Of = { class: "tm-banner__copy" }, kf = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Af = { class: "tm-dialog__foot-right" }, jf = ["disabled"], Mf = ["disabled"], Nf = /* @__PURE__ */ n({
	__name: "TeamDeleteModal",
	props: {
		api: {},
		team: {},
		open: { type: Boolean },
		visible: { type: Boolean }
	},
	emits: [
		"close",
		"deleted",
		"conflict"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, a = k(), o = E(() => n.open && n.visible);
		W(a, () => o.value, () => n.visible);
		let s = k(!1), c = k(""), l = k(!1), d = 0, p = null;
		function m() {
			d += 1, p?.abort(), p = null, s.value = !1, c.value = "", l.value = !1;
		}
		u([
			() => n.open,
			() => n.team?.id,
			() => n.visible
		], m, { flush: "sync" }), C(m);
		function h() {
			s.value || (m(), i("close"));
		}
		async function g() {
			let e = n.team;
			if (!o.value || !e || s.value || l.value) return;
			let t = d, r = new AbortController();
			p = r, s.value = !0, c.value = "";
			let a = () => d === t && o.value && n.team?.id === e.id && !r.signal.aborted;
			try {
				if (await n.api.deleteTeam(e.id, { expected_revision: e.revision }, r.signal), !a()) return;
				i("deleted", e.id), i("close");
			} catch (e) {
				if (!a()) return;
				c.value = e instanceof Error ? e.message : "删除工作区失败，请重试", e && typeof e == "object" && "code" in e && e.code === "revision_conflict" && (l.value = !0, i("conflict"));
			} finally {
				a() && (s.value = !1), p === r && (p = null);
			}
		}
		function _(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(!n.width && !n.height || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && h();
		}
		return (t, n) => (r(), F("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog",
			"aria-labelledby": "teamDeleteTitle",
			"aria-describedby": "teamDeleteScope",
			"aria-busy": s.value,
			onCancel: T(h, ["prevent"]),
			onClick: _
		}, [x("div", Cf, [n[0] ||= x("div", null, [x("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), x("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), x("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: s.value,
			onClick: h
		}, " × ", 8, wf)]), x("form", {
			class: "tm-dialog__body",
			onSubmit: T(g, ["prevent"])
		}, [
			e.team ? (r(), F("div", Tf, [x("strong", null, S(P(qe)(e.team)), 1), x("span", Ef, S(e.team.workspace_id), 1)])) : f("", !0),
			n[2] ||= x("div", { class: "tm-banner tm-banner--warning" }, [x("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, " 将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。 ")], -1),
			c.value ? (r(), F("div", Df, [x("div", Of, S(c.value), 1)])) : f("", !0),
			x("div", kf, [n[1] ||= x("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), x("div", Af, [x("button", {
				type: "button",
				class: "tm-btn",
				disabled: s.value,
				onClick: h
			}, S(l.value ? "关闭并刷新" : "取消"), 9, jf), x("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: s.value || !e.team || l.value
			}, S(s.value ? "删除中…" : "确认删除"), 9, Mf)])])
		], 32)], 40, Sf));
	}
}), Pf = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, Ff = { class: "ui-list-count" }, If = { key: 0 }, Lf = { class: "tm-search-box" }, Rf = ["value"], zf = ["disabled"], Bf = ["disabled"], Vf = {
	key: 0,
	class: "ui-list-bulkbar"
}, Hf = { class: "ui-list-bulkbar__count" }, Uf = /* @__PURE__ */ n({
	__name: "TeamsListView",
	props: {
		api: {},
		visible: { type: Boolean },
		callbacks: {}
	},
	emits: [
		"open-detail",
		"open-bind",
		"open-edit",
		"open-change-manager",
		"open-join"
	],
	setup(e, { expose: n, emit: i }) {
		let o = e, c = i, u = k(null), d = k(null), p = k(null), m = k(null), g = null;
		function _() {
			d.value = null;
		}
		function v(e) {
			e.target instanceof Element && e.target.closest(".tm-list-menu__panel") || _();
		}
		s(() => {
			window.addEventListener("scroll", v, !0), window.addEventListener("resize", _);
		});
		let y = dd(o, {
			closeMenu: _,
			closeFilters: () => {
				u.value = null;
			},
			onResult: (e) => {
				d.value && !e.some((e) => e.id === d.value) && _();
			},
			onHidden: () => {
				_(), p.value = null;
			}
		}), { query: b, searchDraft: w, loading: T, error: E, items: D, total: O, facets: A, selectedIds: j, pageSelected: M, pageIndeterminate: N, activeFilterChips: L, isFiltered: R, toggleSelectAllPage: z, toggleSelectRow: B, clearSelection: V, removeFilter: H, clearAllFilters: U, clearSearch: ee, applyRoleFilter: W, applySyncStatusFilter: G, handlePageChange: te, handleSizeChange: K, fetchList: q, submitSearch: J, setSearchDraft: Y, compositionStart: X, compositionEnd: ae } = y, { bulkSyncing: oe, syncingIds: se, handleSyncOne: ce, handleBulkSync: le } = fd(o, y);
		function ue(e) {
			_(), o.callbacks.openTasksForTeam(e.id, qe(e));
		}
		function de(e) {
			_(), c("open-edit", e);
		}
		function fe(e) {
			_(), c("open-change-manager", e);
		}
		function pe(e) {
			g = m.value?.querySelector(`[data-team-more="${e.id}"]`) ?? null, _(), p.value = { ...e };
		}
		function me() {
			p.value = null, t(() => {
				o.visible && (g?.isConnected ? g : m.value?.querySelector(".ui-table-scroll"))?.focus(), g = null;
			});
		}
		async function he(e) {
			let t = p.value ? qe(p.value) : e;
			y.removeDeleted(e), o.callbacks.notify(`已删除工作区「${t}」的本地管理记录`), await q();
		}
		return C(() => {
			window.removeEventListener("scroll", v, !0), window.removeEventListener("resize", _);
		}), n({ refresh: (e) => q({
			silent: e?.silent,
			includeFacets: !e?.silent
		}) }), (t, n) => (r(), F("div", {
			ref_key: "listRootRef",
			ref: m,
			class: "tm-root"
		}, [x("section", Pf, [
			l(ie, { filtered: P(R) }, {
				actions: a(() => [
					x("button", {
						type: "button",
						class: "tm-btn",
						disabled: !P(j).size || P(oe),
						onClick: n[5] ||= (e) => void P(le)()
					}, S(P(oe) ? "同步提交中…" : "同步选中"), 9, zf),
					x("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P(T),
						onClick: n[6] ||= (e) => void P(q)()
					}, S(P(T) ? "刷新中…" : "刷新"), 9, Bf),
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: n[7] ||= (e) => c("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: a(() => [
					x("span", Ff, [I(" 共 " + S(P(O).toLocaleString()) + " 个工作区 ", 1), P(j).size ? (r(), F("small", If, "已选 " + S(P(j).size) + " 项", 1)) : f("", !0)]),
					x("div", Lf, [
						n[20] ||= x("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [x("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), x("path", { d: "m10.5 10.5 3 3" })], -1),
						x("input", {
							value: P(w),
							type: "search",
							"aria-label": "搜索工作区",
							placeholder: "搜索名称 / workspace_id / 母号邮箱",
							onInput: n[0] ||= (...e) => P(Y) && P(Y)(...e),
							onKeydown: n[1] ||= h((...e) => P(J) && P(J)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => P(X) && P(X)(...e),
							onCompositionend: n[3] ||= (...e) => P(ae) && P(ae)(...e)
						}, null, 40, Rf),
						P(w) ? (r(), F("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => P(ee) && P(ee)(...e)
						}, " × ")) : f("", !0)
					]),
					l(ne, {
						items: P(L),
						onRemove: P(H)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			P(j).size ? (r(), F("div", Vf, [x("span", Hf, "已跨页选中 " + S(P(j).size) + " 个工作区", 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => P(V) && P(V)(...e)
			}, " 清空选择 ")])) : f("", !0),
			l(xf, {
				items: P(D),
				filters: P(b).filters,
				facets: P(A),
				"selected-ids": P(j),
				"syncing-ids": P(se),
				loading: P(T),
				error: P(E),
				"is-filtered": P(R),
				visible: e.visible,
				"open-filter": u.value,
				"open-action-id": d.value,
				"delete-open": !!p.value,
				"page-selected": P(M),
				"page-indeterminate": P(N),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: P(z),
				onSelect: P(B),
				onRole: P(W),
				onSyncStatus: P(G),
				onFilter: n[9] ||= (e) => u.value = e,
				onCloseMenu: _,
				onRefresh: n[10] ||= (e) => void P(q)(),
				onClearFilters: P(U),
				onOpenBind: n[11] ||= (e) => c("open-bind"),
				onOpenDetail: n[12] ||= (e, t) => c("open-detail", e, t),
				onOpenJoin: n[13] ||= (e) => c("open-join", e),
				onSync: n[14] ||= (e) => void P(ce)(e),
				onMenu: n[15] ||= (e) => d.value = e,
				onTasks: ue,
				onEdit: de,
				onChangeManager: fe,
				onDelete: pe,
				onTask: n[16] ||= (t, n) => e.callbacks.openTask(t, n),
				onAccount: n[17] ||= (t) => e.callbacks.openAccountDetail(t)
			}, null, 8, [
				"items",
				"filters",
				"facets",
				"selected-ids",
				"syncing-ids",
				"loading",
				"error",
				"is-filtered",
				"visible",
				"open-filter",
				"open-action-id",
				"delete-open",
				"page-selected",
				"page-indeterminate",
				"format-date-time",
				"onSelectPage",
				"onSelect",
				"onRole",
				"onSyncStatus",
				"onClearFilters"
			]),
			l(re, {
				page: P(b).page,
				size: P(b).pageSize,
				total: P(O),
				busy: P(T),
				label: "Team 工作区列表分页",
				"onUpdate:page": P(te),
				"onUpdate:size": P(K)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]), l(Nf, {
			api: e.api,
			team: p.value,
			open: !!p.value,
			visible: e.visible,
			onClose: me,
			onDeleted: n[18] ||= (e) => void he(e),
			onConflict: n[19] ||= (e) => void P(q)({ silent: !0 })
		}, null, 8, [
			"api",
			"team",
			"open",
			"visible"
		])], 512));
	}
});
// src/features/teams/useTeamsNavigation.ts
function Wf(e) {
	return e?.view === "detail" && e.team_id ? {
		tab: "teams",
		view: "detail",
		team_id: z(e.team_id, "Team ID"),
		section: e.section === "invitations" ? "invitations" : "members"
	} : {
		tab: "teams",
		view: "list"
	};
}
function Gf(e) {
	let { listRef: n } = e, r = Wf(e.initialNavigation), i = k(r.view), a = k(r.team_id ?? null), o = k(r.section ?? "members"), s = k({}), c = E(() => a.value && s.value[a.value] || ""), l = k(0), u = m(null);
	function d(e = a.value) {
		if (!e) return;
		let t = { ...s.value };
		delete t[e], s.value = t;
	}
	function f() {
		return i.value === "detail" && a.value ? {
			tab: "teams",
			view: "detail",
			team_id: a.value,
			section: o.value
		} : {
			tab: "teams",
			view: "list"
		};
	}
	function p(r, c = "push", d = {}) {
		let p = Wf(r), m = i.value === "list";
		e.closeExternalInviteForNavigation(p), p.view === "detail" && p.team_id ? (m && typeof window < "u" && (l.value = window.scrollY || 0), i.value = "detail", a.value = p.team_id, o.value = p.section ?? "members", typeof window < "u" && m && t(() => window.scrollTo({ top: 0 }))) : (i.value = "list", a.value = null, o.value = "members", s.value = {}, u.value = null, t(() => {
			typeof window < "u" && window.scrollTo({ top: l.value }), m && n.value?.refresh({ silent: !0 });
		})), d.emit !== !1 && e.callbacks().onNavigation(f(), c);
	}
	function h(e, t = "members") {
		d(e), p({
			view: "detail",
			team_id: e,
			section: t
		}, "push");
	}
	function g() {
		p({ view: "list" }, "push");
	}
	function _(t) {
		o.value !== t && (o.value = t, e.callbacks().onNavigation(f(), "replace"));
	}
	return {
		view: i,
		activeTeamId: a,
		activeSection: o,
		joinRequestFilters: s,
		joinRequestFilterId: c,
		activeDetailTeam: u,
		clearJoinRequestFilter: d,
		navigationState: f,
		navigate: p,
		handleOpenDetail: h,
		handleBackToList: g,
		handleUpdateSection: _
	};
}
// src/features/teams/useTeamModalSessions.ts
function Kf(e) {
	let { listRef: n, detailRef: r } = e, { view: i, activeTeamId: a, activeDetailTeam: o, joinRequestFilters: s, navigate: c } = e.navigation, l = k(!1), u = k("bind"), d = m(null), f = k(!1), p = m(null), h = k(!1), g = m(null), _ = k(!1), v = m(null), y = m(null), b = k(!1), x = m(null);
	function S(e) {
		(e.view !== "detail" || e.team_id !== x.value?.id) && (b.value = !1);
	}
	function C() {
		u.value = "bind", d.value = null, l.value = !0;
	}
	function w(e) {
		u.value = "change_manager", d.value = e, l.value = !0;
	}
	function T(e) {
		p.value = e, f.value = !0;
	}
	function E(e) {
		g.value = e, h.value = !0;
	}
	function D(e) {
		x.value = e, b.value = !0;
	}
	function O(e) {
		v.value = e.targetTeamId && o.value?.id === e.targetTeamId ? o.value : null, y.value = e, _.value = !0;
	}
	function A(e) {
		let t = g.value;
		h.value = !1, t && (v.value = t, y.value = {
			mode: "explicit",
			accountIds: e.accountIds,
			expectedEmails: e.expectedEmails,
			targetTeamId: t.id
		}, _.value = !0);
	}
	function j(e) {
		l.value = !1, n.value?.refresh({ silent: !0 }), c({
			view: "detail",
			team_id: e.id,
			section: "members"
		}, "push");
	}
	function M(e) {
		l.value = !1, P(e);
	}
	function N(e) {
		l.value = !1, c({
			view: "detail",
			team_id: e,
			section: "members"
		}, "push");
	}
	function P(e) {
		f.value = !1, p.value?.id === e.id && (p.value = e), o.value?.id === e.id && (o.value = e), v.value?.id === e.id && (v.value = e), g.value?.id === e.id && (g.value = e), x.value?.id === e.id && (x.value = e), i.value === "detail" && a.value === e.id && r.value?.updateTeamSnapshot(e), n.value?.refresh({ silent: !0 });
	}
	function F() {
		i.value === "detail" && a.value && r.value?.refresh({ silent: !0 }), n.value?.refresh({ silent: !0 });
	}
	function I(e, t) {
		s.value = {
			...s.value,
			[t]: e.id
		}, i.value === "detail" && a.value === t && r.value?.refreshAll(), n.value?.refresh({ silent: !0 });
	}
	function L(e, o) {
		i.value === "detail" && a.value === o && (b.value = !1, s.value = {
			...s.value,
			[o]: e.id
		}, c({
			view: "detail",
			team_id: o,
			section: "invitations"
		}, "replace"), t(() => r.value?.refreshAll()), n.value?.refresh({ silent: !0 }));
	}
	function R(e = {}) {
		l.value = !1, f.value = !1, e.preserveCandidate || (h.value = !1), _.value = !1, b.value = !1;
	}
	return {
		bindModalOpen: l,
		bindModalMode: u,
		bindTargetTeam: d,
		editModalOpen: f,
		editingTeam: p,
		candidateModalOpen: h,
		candidateTeam: g,
		joinModalOpen: _,
		joinInitialTeam: v,
		joinTarget: y,
		externalInviteModalOpen: b,
		externalInviteTeam: x,
		closeExternalInviteForNavigation: S,
		openBindModal: C,
		handleOpenChangeManager: w,
		handleOpenEdit: T,
		handleOpenJoinFromTeam: E,
		handleOpenExternalInvite: D,
		openJoinFromAccounts: O,
		handleConfirmCandidates: A,
		handleTeamBound: j,
		handleManagerUpdated: M,
		handleOpenExistingTeam: N,
		handleTeamUpdated: P,
		handleEditConflict: F,
		handleJoinSubmitted: I,
		handleExternalInviteSubmitted: L,
		closeDialogs: R
	};
}
// src/features/teams/TeamsPageShell.vue?vue&type=script&setup=true&lang.ts
var qf = { class: "tm-page-shell" }, Jf = /* @__PURE__ */ n({
	__name: "TeamsPageShell",
	props: {
		api: {},
		callbacks: {},
		initialNavigation: {},
		initialVisible: {
			type: Boolean,
			default: !0
		}
	},
	setup(e, { expose: t }) {
		let n = e, i = k(n.initialVisible);
		u(i, (e) => {
			e && U().catch(() => {});
		}, { immediate: !0 });
		let a = k(null), o = k(null), s = Gf({
			initialNavigation: n.initialNavigation,
			callbacks: () => n.callbacks,
			listRef: a,
			closeExternalInviteForNavigation: (e) => C.closeExternalInviteForNavigation(e)
		}), { view: c, activeTeamId: d, activeSection: p, joinRequestFilterId: m, activeDetailTeam: h, clearJoinRequestFilter: g, navigationState: _, navigate: v, handleOpenDetail: y, handleBackToList: x, handleUpdateSection: S } = s, C = Kf({
			navigation: s,
			listRef: a,
			detailRef: o
		}), { bindModalOpen: w, bindModalMode: T, bindTargetTeam: E, editModalOpen: D, editingTeam: O, candidateModalOpen: A, candidateTeam: N, joinModalOpen: I, joinInitialTeam: L, joinTarget: R, externalInviteModalOpen: z, externalInviteTeam: B, openBindModal: V, handleOpenChangeManager: H, handleOpenEdit: ee, handleOpenJoinFromTeam: W, handleOpenExternalInvite: G, openJoinFromAccounts: te, handleConfirmCandidates: K, handleTeamBound: ne, handleManagerUpdated: re, handleOpenExistingTeam: ie, handleTeamUpdated: q, handleEditConflict: J, handleJoinSubmitted: Y, handleExternalInviteSubmitted: X, closeDialogs: ae } = C;
		function oe(e) {
			i.value = e;
		}
		async function se() {
			c.value === "detail" && d.value ? o.value?.refreshAll() : await a.value?.refresh();
		}
		return t({
			setVisible: oe,
			navigate: v,
			navigationState: _,
			openJoinFromAccounts: te,
			openBindModal: V,
			closeDialogs: ae,
			refresh: se
		}), (t, n) => (r(), F("div", qf, [
			j(l(Uf, {
				ref_key: "listRef",
				ref: a,
				api: e.api,
				visible: i.value && P(c) === "list",
				callbacks: e.callbacks,
				onOpenDetail: P(y),
				onOpenBind: P(V),
				onOpenEdit: P(ee),
				onOpenChangeManager: P(H),
				onOpenJoin: P(W)
			}, null, 8, [
				"api",
				"visible",
				"callbacks",
				"onOpenDetail",
				"onOpenBind",
				"onOpenEdit",
				"onOpenChangeManager",
				"onOpenJoin"
			]), [[M, P(c) === "list"]]),
			P(c) === "detail" && P(d) ? (r(), b(Yc, {
				key: 0,
				ref_key: "detailRef",
				ref: o,
				api: e.api,
				"team-id": P(d),
				section: P(p),
				visible: i.value && P(c) === "detail",
				callbacks: e.callbacks,
				"join-request-id": P(m),
				onBack: P(x),
				"onUpdate:section": P(S),
				onOpenEdit: P(ee),
				onOpenChangeManager: P(H),
				onOpenJoin: P(W),
				onOpenExternalInvite: P(G),
				onTeamLoaded: n[0] ||= (e) => h.value = e,
				onClearJoinRequest: n[1] ||= (e) => P(g)()
			}, null, 8, [
				"api",
				"team-id",
				"section",
				"visible",
				"callbacks",
				"join-request-id",
				"onBack",
				"onUpdate:section",
				"onOpenEdit",
				"onOpenChangeManager",
				"onOpenJoin",
				"onOpenExternalInvite"
			])) : f("", !0),
			l(jn, {
				open: P(w),
				api: e.api,
				mode: P(T),
				team: P(E),
				visible: i.value,
				onClose: n[2] ||= (e) => w.value = !1,
				onBound: P(ne),
				onManagerUpdated: P(re),
				onOpenExistingTeam: P(ie),
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"mode",
				"team",
				"visible",
				"onBound",
				"onManagerUpdated",
				"onOpenExistingTeam",
				"onNotify"
			]),
			l(gl, {
				open: P(D),
				api: e.api,
				team: P(O),
				visible: i.value,
				onClose: n[3] ||= (e) => D.value = !1,
				onUpdated: P(q),
				onConflict: P(J),
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onUpdated",
				"onConflict",
				"onNotify"
			]),
			l(ri, {
				open: P(A),
				api: e.api,
				team: P(N),
				visible: i.value,
				onClose: n[4] ||= (e) => A.value = !1,
				onConfirmCandidates: P(K),
				onOpenAdvancedInAccounts: n[5] ||= (t) => {
					A.value = !1, e.callbacks.openAccountsCandidateMode(t);
				},
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onConfirmCandidates",
				"onNotify"
			]),
			l(ud, {
				open: P(I),
				api: e.api,
				"initial-team": P(L),
				target: P(R),
				visible: i.value,
				"format-date-time": e.callbacks.formatDateTime,
				onClose: n[6] ||= (e) => I.value = !1,
				onSubmitted: P(Y),
				onOpenTask: n[7] ||= (t, n) => e.callbacks.openTask(t, n),
				onOpenTeamDetail: n[8] ||= (e) => {
					I.value = !1, P(v)({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: P(q),
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"initial-team",
				"target",
				"visible",
				"format-date-time",
				"onSubmitted",
				"onTeamUpdated",
				"onNotify"
			]),
			l(Dl, {
				open: P(z),
				api: e.api,
				team: P(B),
				visible: i.value,
				onClose: n[9] ||= (e) => z.value = !1,
				onSubmitted: P(X),
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onSubmitted",
				"onNotify"
			])
		]));
	}
});
// src/teams.ts
function Yf(e, t) {
	let n = t.api ?? H(), r = O(Jf, {
		api: n,
		callbacks: t.callbacks,
		initialNavigation: t.navigation,
		initialVisible: t.visible ?? !0
	}), i = r.mount(e);
	return {
		setVisible: (e) => i.setVisible(e),
		navigate: (e, t = "push", n) => i.navigate(e, t, n),
		navigationState: () => i.navigationState(),
		openJoinFromAccounts: (e) => i.openJoinFromAccounts(e),
		openBindModal: () => i.openBindModal(),
		closeDialogs: (e) => i.closeDialogs(e),
		refresh: () => i.refresh(),
		destroy: () => r.unmount()
	};
}
export { Yf as mountTeams };
