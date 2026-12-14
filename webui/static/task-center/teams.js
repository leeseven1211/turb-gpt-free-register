import { $ as e, A as t, C as n, F as r, H as i, K as a, L as o, M as s, Q as c, S as l, U as u, _ as d, a as f, at as p, c as m, d as h, et as g, f as _, ft as v, g as y, h as b, ht as x, j as S, k as C, l as w, m as T, mt as E, n as D, nt as O, o as k, q as A, s as j, st as M, ut as N, v as P, x as F, y as I } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { a as L, i as R, o as z, r as B, t as V } from "./teams-CMgkRdWA.js";
import { t as H } from "./useNativeDialog-dX46RJjf.js";
import { t as U } from "./errorLabels-BBfo7YJe.js";
import { n as W } from "./pagination-Zv8HJD-5.js";
import { r as G, t as ee } from "./ListFilterSummary-8Ot7gR5M.js";
import { t as te } from "./ListPagination-BPrxmoJH.js";
import { t as ne } from "./ListToolbar-DcggJyU2.js";
import { t as K } from "./MobileListTools-BoCZQrpr.js";
import { n as q } from "./usePageScroll-LtKp46lw.js";
import { n as J, t as Y } from "./ColumnResizer-CQJ5BWt2.js";
import { t as X } from "./ListResult-CKrP-yPD.js";
import { n as Z } from "./tasks-CZxXcv3L.js";
import { i as re } from "./taskIds-BlchWwUp.js";
import { a as ie, i as ae, n as oe, r as se } from "./ChoiceSurface-B-5fEs9P.js";
// src/features/teams/teamBindingState.ts
var ce = [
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
function le(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function ue(e) {
	return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
}
function de(e) {
	let t = O(""), n = O(!1), r = O(""), i = O([]), a = O(null), o = O({}), s = O(!1), c = O(""), l = O(null), u = O(!1), d = O(""), f = O(""), p = O(Date.now()), m = O(""), h = O(""), g = O(""), _ = O(!1), v = O(null), y = O(!1), b = { value: 0 }, x = T(() => e.open && e.visible), S = T(() => e.mode === "change_manager"), C = T(() => i.value.find((e) => e.id === a.value) ?? null), w = T(() => u.value || l.value?.status === "queued" || l.value?.status === "running"), E = T(() => {
		if (y.value) return !0;
		if (!l.value || !l.value.expires_at) return !1;
		let e = Date.parse(l.value.expires_at);
		return Number.isFinite(e) && e <= p.value;
	}), D = T(() => l.value?.workspaces.find((e) => e.workspace_id === f.value) ?? null), k = T(() => {
		let e = l.value;
		if (!e) return -1;
		if (e.status === "success" || e.stage === "complete") return ce.length;
		let t = ce.findIndex((t) => t.key === e.stage);
		return t >= 0 ? t : e.status === "queued" ? 0 : 1;
	}), A = T(() => {
		if (_.value || w.value || E.value || !l.value || l.value.status !== "success" || l.value.manager_account.id !== a.value) return !1;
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
		let t = k.value;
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
		isProbeExpired: E,
		selectedWorkspace: D,
		probeStageIndex: k,
		canSubmit: A,
		isCurrentManager: j,
		isWorkspaceSelectable: M,
		workspaceDisabledReason: N,
		stepClass: P,
		dialogSession: b
	};
}
// src/api/teamBindingAccounts.ts
function fe(e) {
	if (!Array.isArray(e)) return [];
	let t = [];
	for (let n of e) {
		if (!n || typeof n != "object") continue;
		let e = n, r = B(e.team_id);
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
async function pe(e, t) {
	let n = new URLSearchParams({
		paged: "1",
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
function me({ response: e, rawText: t }) {
	let n = t ? z(t) : null;
	if (!e.ok || !n || n.ok === !1 || !Array.isArray(n.items)) {
		let t = n && typeof n.error == "string" && n.error || n && typeof n.message == "string" && n.message || `加载本地账号失败（HTTP ${e.status}）`;
		throw Error(t);
	}
	let r = [];
	for (let e of n.items) {
		if (!e || typeof e != "object") continue;
		let t = e, n = B(t.id);
		n && r.push({
			id: n,
			email: String(t.email || `账号 #${n}`),
			archived: !!t.archived,
			account_status: String(t.account_status || "未知状态"),
			team_memberships: fe(t.team_memberships)
		});
	}
	return r;
}
// src/features/teams/useTeamBindingAccounts.ts
function he(e) {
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
			let r = await pe(n.value, e.signal);
			if (!r || e.signal.aborted || c !== e || !t.value) return;
			let i = me(r);
			a.value = i, !o.value && i.length === 1 && !s(i[0]) && (o.value = i[0].id);
		} catch (t) {
			if (le(t) || e.signal.aborted || c !== e) return;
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
function ge({ page_size: e, facets: t, ...n }) {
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
async function _e(e, t, n, r) {
	let { q: i, role: a, lastSyncStatus: o } = t.filters;
	return ge(await e.list({
		page_size: t.pageSize,
		include_facets: n ? "1" : "0",
		...i ? { q: i } : {},
		...a ? { role: a } : {},
		...o ? { last_sync_status: o } : {},
		page: t.page
	}, r));
}
async function ve(e, t, n) {
	return ge(await e.list({
		page: t.page,
		page_size: t.pageSize,
		include_facets: "0"
	}, n));
}
// src/features/teams/useTeamManagerAssociations.ts
function ye(e, t) {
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
				let i = await ve(e.api, {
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
function be(e) {
	return e.membership_state === "joined" && !!e.remote_user_id;
}
function xe(e, t) {
	return e.membership_state === "left" ? "成员已退出，可在任务中心查看结果或重试" : e.membership_state === "joined" ? e.account ? t && e.account.id === t ? "请先更换管理母号，再退出当前管理母号" : e.remote_user_id ? "" : "缺少远端用户标识，请先同步核验" : "外部账号未关联本地账号，无法执行退出" : "成员关系待确认，请先同步核验";
}
// src/features/teams/statusLabels.ts
var Se = Object.freeze({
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
function Q(e, t) {
	let n = String(e || t?.code || "").trim();
	return Se[n] || (n ? U({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function Ce(e) {
	return e.display_name || e.name || e.workspace_id;
}
function we(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var Te = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function Ee(e) {
	return Te[e] || "待核验";
}
function De(e) {
	return e === "owner" ? "active" : e === "admin" ? "success" : e === "unknown" ? "warning" : "neutral";
}
var Oe = Object.freeze({
	never: "未同步",
	queued: "排队同步",
	running: "同步中",
	success: "已同步",
	partial_success: "部分同步",
	failed: "同步失败",
	interrupted: "同步中断"
});
function ke(e) {
	return Oe[e || "never"] || "待同步";
}
function Ae(e) {
	return e === "success" ? "success" : e === "queued" || e === "running" ? "active" : e === "failed" ? "danger" : e === "partial_success" || e === "interrupted" ? "warning" : "neutral";
}
function je(e) {
	return {
		available: "工作区可用",
		deactivated: "工作区已停用",
		unavailable: "工作区不可用",
		unknown: "可用性待核验"
	}[e || "unknown"] || "可用性待核验";
}
function Me(e) {
	return e === "available" ? "success" : e === "deactivated" ? "danger" : e === "unavailable" ? "warning" : "neutral";
}
function Ne(e) {
	let t = e.availability;
	return t?.message?.trim() || (t?.reason_code ? Q(t.reason_code) : "");
}
function Pe(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? Q(t.code) : "") || Ne(e) || "同步任务未返回失败原因，请查看最近同步任务";
}
var Fe = Object.freeze({
	joined: "已加入",
	left: "已退出",
	unconfirmed: "待确认"
});
function Ie(e) {
	return Fe[e || "unconfirmed"] || "待确认";
}
function Le(e) {
	return e === "joined" ? "success" : e === "left" ? "danger" : "warning";
}
var Re = Object.freeze({
	not_sent: "未发邀请",
	pending: "待接受邀请",
	accepted: "邀请已接受",
	revoked: "邀请已撤回",
	expired: "邀请已过期",
	unconfirmed: "邀请待确认"
});
function ze(e) {
	return Re[e || "unconfirmed"] || "邀请待确认";
}
var Be = Object.freeze({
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
}), Ve = /* @__PURE__ */ new Set([
	"queued",
	"running",
	"waiting",
	"cancelling",
	"settling",
	"stopping"
]);
function He(e) {
	return Be[e || "none"] || "状态待核对";
}
function Ue(e) {
	return e === "success" ? "success" : Ve.has(e || "") ? "active" : e === "failed" || e === "deactivated" ? "danger" : e === "partial_success" || e === "interrupted" || e === "unsupported" ? "warning" : "neutral";
}
var We = Object.freeze({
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
function Ge(e) {
	return e ? We[e] || e : "尚无活跃阶段";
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
var Ke = Object.freeze({
	purchased_seats: "已购席位",
	planned_member_limit: "本地计划上限",
	unavailable: "席位待确认"
});
function qe(e) {
	return Ke[e || "unavailable"] || "席位待确认";
}
function $(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function Je(e) {
	let t = we(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function Ye(e) {
	return {
		primary: ze(e.invitation_state),
		secondary: `成员：${Ie(e.membership_state)}`,
		tone: e.membership_state === "joined" ? "success" : e.invitation_state === "pending" ? "active" : e.invitation_state === "revoked" || e.invitation_state === "expired" ? "danger" : "neutral"
	};
}
function Xe(e) {
	return e.invite_only === !0 || e.account === null;
}
function Ze(e) {
	let t = e.latest_execution;
	return {
		primary: (Xe(e) ? {
			queued: "排队发送邀请",
			running: "正在发送邀请",
			waiting: "等待发送邀请"
		}[t.status] : void 0) || He(t.status),
		secondary: [Ge(t.stage), t.waiting_reason_code ? Q(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: Ue(t.status)
	};
}
function Qe(e) {
	let t = e.latest_execution, n = t.error_info;
	return n ? {
		label: Q(n.code, n),
		secondary: n.code,
		detail: n.message,
		tone: "danger"
	} : t.waiting_reason_code ? {
		label: Q(t.waiting_reason_code),
		secondary: "等待处理",
		detail: "",
		tone: "warning"
	} : e.membership_state === "joined" ? {
		label: "已确认入组",
		secondary: "",
		detail: "",
		tone: "success"
	} : Ve.has(t.status) ? {
		label: Xe(e) ? "正在发送邀请" : "正在处理加入",
		secondary: "",
		detail: "",
		tone: "active"
	} : Xe(e) && e.invitation_state === "pending" ? {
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
function $e(e) {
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
function et(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function tt(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/useTeamBindingProbe.ts
function nt(e, t) {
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
			o.value = !1, i.status === "success" ? (w(i), T()) : (i.status === "failed" || i.status === "interrupted" || i.status === "cancelled") && (s.value = i.error_info?.message || Q(i.error_info?.code) || "工作区核验失败");
		} catch (e) {
			if (le(e) || r.signal.aborted) return;
			o.value = !1, s.value = e instanceof L || e instanceof Error ? e.message : "轮询探测状态失败";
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
				manager_account_id: R(l, "管理母号 ID"),
				...r.value && e.team ? { target_workspace_id: e.team.workspace_id } : {}
			}, u.signal);
			if (u.signal.aborted || !n.value) return;
			await E(t.probe_id, u);
		} catch (e) {
			if (le(e) || u.signal.aborted) return;
			o.value = !1, s.value = e instanceof L || e instanceof Error ? e.message : "发起绑定探测失败";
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
function rt(e, t, n) {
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
				if (e instanceof L) {
					if (e.code === "team_probe_expired" || e.code === "probe_expired") {
						m.value = !0, l.value = "核验结果已过期，请重新探测后再提交";
						return;
					}
					if (e.code === "team_already_bound") {
						let t = B(e.details.existing_team_id);
						u.value = t, l.value = e.message || "该工作区已在本地绑定，可直接打开已有 Team";
						return;
					}
					l.value = e.message || Q(e.code);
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
				if (e instanceof L) {
					if (e.code === "team_probe_expired" || e.code === "probe_expired") {
						m.value = !0, l.value = "核验结果已过期，请重新探测后再提交";
						return;
					}
					l.value = e.message || Q(e.code);
				} else l.value = e instanceof Error ? e.message : "更换管理母号失败";
			} finally {
				f() && (p.value = !1);
			}
		}
	}
	return { submit: g };
}
// src/features/teams/useTeamBinding.ts
function it(e, t) {
	let n = de(e), { searchQuery: r, accountsLoading: i, accountsError: a, accounts: o, selectedAccountId: s, probe: c, probeError: l, selectedWorkspaceId: d, displayNameInput: f, plannedLimitInput: p, formError: m, conflictExistingTeamId: h, forceProbeExpired: g, nowMs: _, submitting: v, dialogSession: y, isActiveDialog: b } = n, x = he(n), { abortSearch: C, fetchAccounts: w, clearSearchTimer: T, hasSearchController: E } = x, { abortManagerAssociations: D, fetchManagerAssociations: O, resetManagerAssociations: k } = ye(e, n), A = nt(e, n), { abortProbePolling: j, clearProbeTimers: M, resumeProbe: N } = A, { submit: P } = rt(e, n, t);
	function F() {
		M(), T();
	}
	function I() {
		C(), j(), D(), F(), r.value = "", i.value = !1, a.value = "", o.value = [], k(), s.value = null, c.value = null, l.value = "", d.value = "", f.value = "", p.value = "", m.value = "", h.value = null, g.value = !1, _.value = Date.now();
	}
	function L() {
		v.value || (C(), j(), D(), t("close"));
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
		e ? (E() || w(), O(), N()) : (C(), j(), D(), F());
	}, { flush: "sync" }), S(() => {
		++y.value, C(), j(), D(), F();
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
var at = { class: "tm-field" }, ot = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, st = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, ct = ["disabled"], lt = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ut = { class: "tm-banner__copy" }, dt = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, ft = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, pt = { class: "tm-banner__copy" }, mt = ["aria-busy"], ht = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, gt = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, _t = ["onClick"], vt = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, yt = [
	"checked",
	"aria-label",
	"onChange"
], bt = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, xt = { class: "tm-cell-primary" }, St = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Ct = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, wt = { class: "tm-badge tm-badge--neutral" }, Tt = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, Et = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Dt = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Ot = ["disabled", "onClick"], kt = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, At = { class: "tm-field__hint" }, jt = ["disabled"], Mt = /* @__PURE__ */ n({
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
		let n = e, i = t, a = T({
			get: () => n.searchQuery,
			set: (e) => i("update:searchQuery", e)
		});
		return (t, n) => (r(), P("section", at, [
			b("div", ot, [n[8] ||= b("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), b("div", st, [
				n[7] ||= b("svg", {
					class: "tm-search-box__icon",
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [b("circle", {
					cx: "11",
					cy: "11",
					r: "7"
				}), b("path", { d: "m20 20-3.5-3.5" })], -1),
				A(b("input", {
					"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
					type: "search",
					placeholder: "搜索账号邮箱或 #ID…",
					"aria-label": "搜索管理母号",
					disabled: e.submitting,
					onInput: n[1] ||= (e) => i("scheduleSearch"),
					onKeydown: n[2] ||= m(w((e) => i("fetchAccounts"), ["prevent"]), ["enter"])
				}, null, 40, ct), [[k, a.value]]),
				a.value ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-search-box__clear",
					"aria-label": "清空搜索",
					onClick: n[3] ||= (e) => i("clearSearch")
				}, " × ")) : d("", !0)
			])]),
			e.accountsError ? (r(), P("div", lt, [b("div", ut, x(e.accountsError), 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[4] ||= (e) => i("fetchAccounts")
			}, "重试")])) : d("", !0),
			e.managerAssociationsLoading ? (r(), P("div", dt, " 正在读取本地管理母号关联… ")) : d("", !0),
			e.managerAssociationsError ? (r(), P("div", ft, [b("div", pt, "读取本地管理母号关联失败：" + x(e.managerAssociationsError) + "，暂未取得完整关联。", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[5] ||= (e) => i("fetchManagerAssociations")
			}, "重试关联读取")])) : d("", !0),
			b("div", {
				class: "tm-candidate-list",
				style: { "max-height": "210px" },
				"aria-busy": e.accountsLoading
			}, [e.accountsLoading && !e.accounts.length ? (r(), P("div", ht, " 正在搜索本地账号… ")) : e.accounts.length ? d("", !0) : (r(), P("div", gt, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (r(!0), P(h, null, o(e.accounts, (t) => (r(), P("div", {
				key: t.id,
				class: v(["tm-candidate-row", { "is-selected": e.selectedAccountId === t.id }]),
				style: { cursor: "pointer" },
				onClick: (e) => i("selectAccount", t.id)
			}, [b("div", vt, [b("input", {
				type: "radio",
				name: "tm_bind_manager_account",
				checked: e.selectedAccountId === t.id,
				"aria-label": `选择母号 ${t.email}`,
				onChange: (e) => i("selectAccount", t.id)
			}, null, 40, yt), b("div", bt, [
				b("div", xt, [
					b("span", null, x(t.email), 1),
					b("span", St, "#" + x(t.id), 1),
					t.archived ? (r(), P("span", Ct, "已归档")) : d("", !0),
					b("span", wt, x(t.account_status), 1),
					e.isCurrentManager(t) ? (r(), P("span", Tt, "当前母号")) : d("", !0)
				]),
				e.localManagerTeamsByAccountId[t.id]?.length ? (r(), P("div", Et, [n[9] ||= b("span", null, "本地管理母号：", -1), (r(!0), P(h, null, o(e.localManagerTeamsByAccountId[t.id], (e) => (r(), P("span", {
					key: e.id,
					class: "acc-team-pill"
				}, x(e.display_name || e.name || e.workspace_id), 1))), 128))])) : d("", !0),
				t.team_memberships.length ? (r(), P("div", Dt, [n[10] ||= b("span", null, "已关联 Team：", -1), (r(!0), P(h, null, o(t.team_memberships, (t) => (r(), P("span", {
					key: `${t.team_id}:${t.workspace_id}`,
					class: "acc-team-pill"
				}, x(t.display_name || t.name || `Team #${t.team_id}`) + " · " + x(e.teamRoleLabel(t.role)), 1))), 128))])) : d("", !0)
			])]), b("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: w((e) => i("startProbe", t.id), ["stop"])
			}, x(e.isProbeRunning && e.selectedAccountId === t.id ? "探测中…" : "探测并核验工作区"), 9, Ot)], 10, _t))), 128))], 8, mt),
			e.selectedAccount ? (r(), P("div", kt, [b("span", At, [
				n[11] ||= F(" 已选账号：", -1),
				b("strong", null, x(e.selectedAccount.email), 1),
				F("（#" + x(e.selectedAccount.id) + "） ", 1)
			]), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: n[6] ||= (e) => i("startProbe")
			}, x(e.isProbeRunning ? "正在探测工作区…" : "探测并核验工作区"), 9, jt)])) : d("", !0)
		]));
	}
}), Nt = {
	key: 0,
	class: "tm-field"
}, Pt = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, Ft = { class: "tm-probe-step__dot" }, It = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Lt = { class: "tm-banner__copy" }, Rt = ["disabled"], zt = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Bt = ["disabled"], Vt = /* @__PURE__ */ n({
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
		return (t, i) => (r(), P(h, null, [e.probe || e.probeLoading || e.probeError ? (r(), P("section", Nt, [
			i[2] ||= b("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
			b("div", Pt, [(r(!0), P(h, null, o(e.probeStageSteps, (t, n) => (r(), P("div", {
				key: t.key,
				class: v(["tm-probe-step", e.stepClass(n)])
			}, [b("span", Ft, x(e.stepClass(n)["is-done"] ? "✓" : n + 1), 1), b("span", null, x(t.label), 1)], 2))), 128))]),
			e.probeError ? (r(), P("div", It, [b("div", Lt, [b("span", null, x(e.probeError), 1)]), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
				onClick: i[0] ||= (e) => n("startProbe")
			}, " 重新探测 ", 8, Rt)])) : d("", !0)
		])) : d("", !0), e.probe && e.probe.status === "success" && e.isProbeExpired ? (r(), P("div", zt, [i[3] ||= b("div", { class: "tm-banner__copy" }, [b("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), b("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
			onClick: i[1] ||= (e) => n("startProbe")
		}, " 重新探测 ", 8, Bt)])) : d("", !0)], 64));
	}
}), Ht = {
	key: 0,
	class: "tm-field"
}, Ut = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, Wt = { class: "tm-field__hint" }, Gt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Kt = {
	key: 1,
	class: "tm-workspace-list"
}, qt = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], Jt = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, Yt = [
	"checked",
	"disabled",
	"onChange"
], Xt = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Zt = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Qt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, $t = { class: "tm-plan-tag" }, en = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, tn = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, nn = /* @__PURE__ */ n({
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
		return (t, i) => e.probe && e.probe.status === "success" ? (r(), P("section", Ht, [b("div", Ut, [i[0] ||= b("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), b("span", Wt, " 核验账号：" + x(e.probe.manager_account.email || `#${e.probe.manager_account.id}`), 1)]), e.probe.workspaces.length ? (r(), P("div", Kt, [(r(!0), P(h, null, o(e.probe.workspaces, (t) => (r(), P("div", {
			key: t.workspace_id,
			class: v(["tm-workspace-option", {
				"is-selected": e.selectedWorkspaceId === t.workspace_id,
				"is-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired
			}]),
			role: "radio",
			"aria-checked": e.selectedWorkspaceId === t.workspace_id,
			"aria-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired,
			onClick: (e) => n("selectWorkspace", t)
		}, [b("div", Jt, [b("input", {
			type: "radio",
			name: "tm_probe_workspace",
			checked: e.selectedWorkspaceId === t.workspace_id,
			disabled: !e.isWorkspaceSelectable(t) || e.isProbeExpired || e.submitting,
			style: { "margin-top": "3px" },
			onChange: (e) => n("selectWorkspace", t)
		}, null, 40, Yt), b("div", Xt, [
			b("div", Zt, [
				b("span", null, x(t.name || t.workspace_id), 1),
				b("span", Qt, x(t.workspace_id), 1),
				b("span", $t, x(t.workspace_type === "team" ? "Team" : t.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
				b("span", { class: v(["tm-badge", `tm-badge--${e.teamRoleTone(t.role)}`]) }, x(e.teamRoleLabel(t.role)), 3),
				b("span", { class: v(["tm-badge", t.can_manage === !0 ? "tm-badge--success" : t.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, x(t.can_manage === !0 ? "可管理" : t.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
			]),
			b("div", en, [b("span", null, x(e.formatWorkspaceSeats(t.purchased_seats)), 1)]),
			e.isWorkspaceSelectable(t) ? d("", !0) : (r(), P("div", tn, " 不可选原因：" + x(e.workspaceDisabledReason(t)), 1))
		])])], 10, qt))), 128))])) : (r(), P("div", Gt, [...i[1] ||= [b("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : d("", !0);
	}
}), rn = {
	key: 0,
	class: "tm-field"
}, an = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, on = { class: "tm-form-grid" }, sn = { class: "tm-field" }, cn = ["placeholder", "disabled"], ln = { class: "tm-field" }, un = ["disabled"], dn = /* @__PURE__ */ n({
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
		let n = e, i = t, a = T({
			get: () => n.displayNameInput,
			set: (e) => i("update:displayNameInput", e)
		}), o = T({
			get: () => n.plannedLimitInput,
			set: (e) => i("update:plannedLimitInput", e)
		});
		return (t, n) => !e.isChangeManager && e.probe && e.probe.status === "success" && e.selectedWorkspace ? (r(), P("section", rn, [
			n[7] ||= b("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
			e.selectedWorkspace.purchased_seats === null ? (r(), P("div", an, [...n[2] ||= [b("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : d("", !0),
			b("div", on, [b("label", sn, [
				n[3] ||= b("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.selectedWorkspace.name || "留空则使用远端工作区名称",
					disabled: e.submitting
				}, null, 8, cn), [[k, a.value]]),
				n[4] ||= b("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
			]), b("label", ln, [
				n[5] ||= b("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[1] ||= (e) => o.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "正整数（含母号），留空不设上限",
					disabled: e.submitting
				}, null, 8, un), [[k, o.value]]),
				n[6] ||= b("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
			])])
		])) : d("", !0);
	}
}), fn = ["aria-busy"], pn = { class: "tm-dialog__head" }, mn = { class: "tm-dialog__kicker" }, hn = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, gn = { class: "tm-dialog__desc" }, _n = { class: "tm-mono" }, vn = ["disabled"], yn = { class: "tm-dialog__body" }, bn = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, xn = { class: "tm-banner__copy" }, Sn = { class: "tm-dialog__foot" }, Cn = { class: "tm-field__hint" }, wn = { class: "tm-dialog__foot-right" }, Tn = ["disabled"], En = ["disabled"], Dn = /* @__PURE__ */ n({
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
		let n = e, i = t, a = O();
		H(a, () => n.open && n.visible, () => n.visible);
		let { searchQuery: o, accountsLoading: s, accountsError: u, accounts: f, selectedAccountId: p, localManagerTeamsByAccountId: m, managerAssociationsLoading: g, managerAssociationsError: _, probe: v, probeLoading: y, probeError: S, selectedWorkspaceId: C, displayNameInput: T, plannedLimitInput: E, formError: D, submitting: k, conflictExistingTeamId: A, isChangeManager: j, selectedAccount: M, isProbeRunning: I, isProbeExpired: L, selectedWorkspace: R, canSubmit: z, isCurrentManager: B, isWorkspaceSelectable: V, workspaceDisabledReason: U, stepClass: W, fetchAccounts: G, scheduleSearch: ee, clearSearch: te, fetchManagerAssociations: ne, selectAccount: K, startProbe: q, selectWorkspace: J, submit: Y, requestClose: X } = it(n, i);
		function Z(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && X();
		}
		return (t, n) => (r(), P("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": N(k) || N(I),
			onCancel: n[8] ||= w((...e) => N(X) && N(X)(...e), ["prevent"]),
			onClick: Z
		}, [
			b("div", pn, [b("div", null, [
				b("p", mn, x(N(j) ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				b("h3", hn, x(N(j) ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				b("p", gn, [N(j) && e.team ? (r(), P(h, { key: 0 }, [
					n[9] ||= F(" 目标工作区：", -1),
					b("strong", null, x(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[10] ||= F(" （", -1),
					b("span", _n, x(e.team.workspace_id), 1),
					n[11] ||= F("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (r(), P(h, { key: 1 }, [F(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: N(k),
				onClick: n[0] ||= (...e) => N(X) && N(X)(...e)
			}, " × ", 8, vn)]),
			b("div", yn, [
				l(Mt, {
					"search-query": N(o),
					"onUpdate:searchQuery": n[1] ||= (e) => c(o) ? o.value = e : null,
					submitting: N(k),
					"accounts-error": N(u),
					"manager-associations-loading": N(g),
					"manager-associations-error": N(_),
					"accounts-loading": N(s),
					accounts: N(f),
					"selected-account-id": N(p),
					"local-manager-teams-by-account-id": N(m),
					"is-probe-running": N(I),
					"selected-account": N(M),
					"is-current-manager": N(B),
					"team-role-label": N(Ee),
					onScheduleSearch: N(ee),
					onFetchAccounts: N(G),
					onClearSearch: N(te),
					onFetchManagerAssociations: N(ne),
					onSelectAccount: N(K),
					onStartProbe: N(q)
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
				l(Vt, {
					probe: N(v),
					"probe-loading": N(y),
					"probe-error": N(S),
					"probe-stage-steps": N(ce),
					"step-class": N(W),
					"selected-account-id": N(p),
					"is-probe-running": N(I),
					submitting: N(k),
					"is-probe-expired": N(L),
					onStartProbe: n[2] ||= (e) => N(q)()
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
				l(nn, {
					probe: N(v),
					"selected-workspace-id": N(C),
					"is-probe-expired": N(L),
					submitting: N(k),
					"is-workspace-selectable": N(V),
					"format-workspace-seats": N(ue),
					"workspace-disabled-reason": N(U),
					"team-role-label": N(Ee),
					"team-role-tone": N(De),
					onSelectWorkspace: N(J)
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
				l(dn, {
					"display-name-input": N(T),
					"onUpdate:displayNameInput": n[3] ||= (e) => c(T) ? T.value = e : null,
					"planned-limit-input": N(E),
					"onUpdate:plannedLimitInput": n[4] ||= (e) => c(E) ? E.value = e : null,
					"is-change-manager": N(j),
					probe: N(v),
					"selected-workspace": N(R),
					submitting: N(k)
				}, null, 8, [
					"display-name-input",
					"planned-limit-input",
					"is-change-manager",
					"probe",
					"selected-workspace",
					"submitting"
				]),
				N(D) ? (r(), P("div", bn, [b("div", xn, x(N(D)), 1), N(A) ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: n[5] ||= (e) => i("openExistingTeam", N(A))
				}, " 打开已绑定 Team ")) : d("", !0)])) : d("", !0)
			]),
			b("div", Sn, [b("span", Cn, [N(j) ? (r(), P(h, { key: 0 }, [F(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (r(), P(h, { key: 1 }, [F(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), b("div", wn, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: N(k),
				onClick: n[6] ||= (...e) => N(X) && N(X)(...e)
			}, " 取消 ", 8, Tn), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !N(z),
				onClick: n[7] ||= (...e) => N(Y) && N(Y)(...e)
			}, x(N(k) ? "提交中…" : N(j) ? "确认更换母号" : "确认绑定工作区"), 9, En)])])
		], 40, fn));
	}
});
// src/api/teams/candidateRead.ts
function On(e, t, n, r) {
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
function kn(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function An(e) {
	return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? Q(e.reason_code) : jn(e.category).label;
}
function jn(e) {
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
// src/features/teams/useTeamPagination.ts
var Mn = "列表结果已变化，请刷新后重试。";
function Nn(e, n, r) {
	let i, a;
	function o() {
		i = void 0, a = void 0;
	}
	function s(e = !1) {
		return e && i ? !1 : (a?.(), o(), !0);
	}
	function c(e) {
		if (e && (a = e), i) return;
		r();
		let o = Symbol();
		i = o, t(() => {
			i === o && n();
		});
	}
	async function l(t, n, r) {
		let { page: i, pageSize: a } = e, o = await t(i);
		if (!n()) return;
		let s = W(o.total, a);
		if (i <= s) return {
			response: o,
			outOfRange: !1
		};
		e.page = s;
		let c;
		try {
			c = await t(s);
		} catch (t) {
			throw n() && (r.silent ? e.page = i : r.clearRows()), t;
		}
		if (!n()) return;
		let l = W(c.total, a), u = s > l;
		return u && (e.page = l), {
			response: c,
			outOfRange: u
		};
	}
	function u(t) {
		t !== e.page && (e.page = t, c());
	}
	function d(t) {
		t !== e.pageSize && (e.pageSize = t, e.page = 1, c());
	}
	return S(o), {
		setPage: u,
		setSize: d,
		scheduleRead: c,
		startRead: s,
		readPage: l,
		cancel: o
	};
}
// src/features/teams/useTeamSearch.ts
function Pn(e, t, n = 250) {
	let r = O(e()), i, a = !1;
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
	return S(o), {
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
var Fn = 20;
function In() {
	return {
		q: "",
		scopeUnassignedOnly: !0,
		includeArchived: !1,
		hasAccessToken: !1,
		hasPassword: !1,
		totpEnabled: !1
	};
}
function Ln(e, t) {
	let n = g({
		page: 1,
		pageSize: Fn,
		filters: In()
	}), { page: r } = M(n), { scopeUnassignedOnly: i, includeArchived: a, hasAccessToken: o, hasPassword: s, totpEnabled: c } = M(n.filters), l = O(0), u = O(!1), d = O(""), f = O([]), p = T(() => W(l.value, n.pageSize)), m = null, h = Nn(n, S, v), _ = Pn(() => n.filters.q, w, 260);
	function v() {
		m?.abort(), m = null;
	}
	function y() {
		h.cancel(), v(), u.value = !1;
	}
	function b() {
		y(), _.resetSearchDraft(), n.page = 1, Object.assign(n.filters, In()), l.value = 0, f.value = [], d.value = "";
	}
	function x() {
		h.scheduleRead(_.flushPendingSearch);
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
			let t = await h.readPage((t) => On(e.api, r, {
				...a,
				page: t
			}, i.signal), o, { clearRows: () => {
				f.value = [];
			} });
			if (!t || !o()) return;
			f.value = t.outOfRange ? [] : t.response.items, l.value = t.response.total, t.outOfRange && (d.value = Mn);
		} catch (e) {
			if (!o() || kn(e)) return;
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
	function E() {
		_.resetSearchDraft(), n.filters.q && w("");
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
		clearSearch: E,
		goPage: D,
		abortCandidates: y,
		resetCandidates: b,
		resumeCandidates: x,
		searchDraft: _.searchDraft,
		setSearchDraft: _.setSearchDraft,
		submitSearch: _.submitSearch,
		compositionStart: _.compositionStart,
		compositionEnd: _.compositionEnd
	};
}
// src/features/teams/useTeamCandidateSelection.ts
function Rn(e) {
	let t = O([]), n = g({}), r = T(() => new Set(t.value)), i = T(() => e.value.filter((e) => !e.disabled)), a = T(() => i.value.length > 0 && i.value.every((e) => r.value.has(e.account.id)));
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
function zn(e, t, n, r) {
	let i = O(!1), a = O(""), o = O(!1), s = O(""), c = O(null), l = null;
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
				reason: An(t)
			}) : (n(t.account.id, t.account.email), a++);
			c.value = o.length || s.length || l.length ? {
				matchedIneligible: o,
				notFound: s,
				ambiguous: l
			} : null, a > 0 ? r(`已解析并勾选 ${a} 个可选账号`) : c.value || r("没有可勾选的账号");
		} catch (e) {
			if (!f() || kn(e)) return;
			s.value = e instanceof L || e instanceof Error ? e.message : "解析输入账号失败";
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
function Bn(t) {
	let n = typeof document > "u" ? null : document, r = O(!n?.hidden), i = () => {
		r.value = !n?.hidden;
	};
	return n?.addEventListener("visibilitychange", i), e(() => n?.removeEventListener("visibilitychange", i)), T(() => t() && r.value);
}
// src/features/teams/TeamCandidateFilters.vue?vue&type=script&setup=true&lang.ts
var Vn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, Hn = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, Un = ["value"], Wn = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, Gn = /* @__PURE__ */ n({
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
		let n = e, i = t, a = T({
			get: () => n.scopeUnassignedOnly,
			set: (e) => i("update:scopeUnassignedOnly", e)
		}), o = T({
			get: () => n.filterHasToken,
			set: (e) => i("update:filterHasToken", e)
		}), s = T({
			get: () => n.filterHasPassword,
			set: (e) => i("update:filterHasPassword", e)
		}), c = T({
			get: () => n.filterTotpEnabled,
			set: (e) => i("update:filterTotpEnabled", e)
		}), l = T({
			get: () => n.filterIncludeArchived,
			set: (e) => i("update:filterIncludeArchived", e)
		}), u = T({
			get: () => n.showPastePanel,
			set: (e) => i("update:showPastePanel", e)
		});
		return (t, n) => (r(), P(h, null, [b("div", Vn, [b("div", Hn, [
			n[11] ||= b("svg", {
				class: "tm-search-box__icon",
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [b("circle", {
				cx: "11",
				cy: "11",
				r: "7"
			}), b("path", { d: "m20 20-3.5-3.5" })], -1),
			b("input", {
				value: e.searchDraft,
				type: "search",
				placeholder: "搜索候选账号邮箱或 #ID…",
				"aria-label": "搜索候选账号",
				onInput: n[0] ||= (e) => i("search-input", e),
				onKeydown: n[1] ||= m((e) => i("submit-search", e), ["enter"]),
				onCompositionstart: n[2] ||= (e) => i("composition-start"),
				onCompositionend: n[3] ||= (e) => i("composition-end", e)
			}, null, 40, Un),
			e.searchDraft ? (r(), P("button", {
				key: 0,
				type: "button",
				class: "tm-search-box__clear",
				"aria-label": "清空搜索",
				onClick: n[4] ||= (e) => i("clear")
			}, " × ")) : d("", !0)
		]), b("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			onClick: n[5] ||= (e) => u.value = !u.value
		}, x(u.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]), b("div", Wn, [
			b("button", {
				type: "button",
				class: v(["tm-pill-toggle", { "is-active": a.value }]),
				onClick: n[6] ||= (e) => {
					a.value = !a.value, i("apply-filters");
				}
			}, " 仅未归属任何 Team ", 2),
			b("button", {
				type: "button",
				class: v(["tm-pill-toggle", { "is-active": o.value }]),
				onClick: n[7] ||= (e) => {
					o.value = !o.value, i("apply-filters");
				}
			}, " 有 Token ", 2),
			b("button", {
				type: "button",
				class: v(["tm-pill-toggle", { "is-active": s.value }]),
				onClick: n[8] ||= (e) => {
					s.value = !s.value, i("apply-filters");
				}
			}, " 有密码 ", 2),
			b("button", {
				type: "button",
				class: v(["tm-pill-toggle", { "is-active": c.value }]),
				onClick: n[9] ||= (e) => {
					c.value = !c.value, i("apply-filters");
				}
			}, " 已启用 2FA ", 2),
			b("button", {
				type: "button",
				class: v(["tm-pill-toggle", { "is-active": l.value }]),
				onClick: n[10] ||= (e) => {
					l.value = !l.value, i("apply-filters");
				}
			}, " 包含归档账号 ", 2)
		])], 64));
	}
}), Kn = { style: {
	padding: "12px 14px",
	border: "1px solid var(--ui-color-border)",
	"border-radius": "9px",
	background: "var(--ui-color-surface-subtle)",
	display: "grid",
	gap: "10px"
} }, qn = { class: "tm-field" }, Jn = ["disabled"], Yn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, Xn = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, Zn = {
	key: 1,
	class: "tm-field__hint"
}, Qn = ["disabled"], $n = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, er = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, tr = { key: 0 }, nr = { key: 1 }, rr = { key: 2 }, ir = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, ar = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, or = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, sr = { class: "tm-mono" }, cr = [
	"checked",
	"disabled",
	"onChange"
], lr = { class: "tm-mono" }, ur = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, dr = {
	key: 1,
	class: "tm-field__hint"
}, fr = /* @__PURE__ */ n({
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
		let n = e, i = t, a = T({
			get: () => n.pasteText,
			set: (e) => i("update:pasteText", e)
		});
		return (t, n) => (r(), P("section", Kn, [
			b("div", qn, [n[2] ||= b("div", { style: {
				display: "flex",
				"align-items": "center",
				"justify-content": "space-between",
				gap: "8px"
			} }, [b("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), b("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), A(b("textarea", {
				"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
				rows: "3",
				placeholder: "例如：\nuser-a@example.com\n1024, 1025",
				disabled: e.resolving
			}, null, 8, Jn), [[k, a.value]])]),
			b("div", Yn, [e.resolveError ? (r(), P("span", Xn, x(e.resolveError), 1)) : (r(), P("span", Zn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), b("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.resolving,
				onClick: n[1] ||= (e) => i("resolve")
			}, x(e.resolving ? "解析中…" : "解析并勾选"), 9, Qn)]),
			e.resolveSummary ? (r(), P("div", $n, [
				b("div", er, [
					e.resolveSummary.matchedIneligible.length ? (r(), P("span", tr, [
						n[3] ||= F(" 不可选跳过：", -1),
						b("strong", null, x(e.resolveSummary.matchedIneligible.length), 1),
						n[4] ||= F(" 个 ", -1)
					])) : d("", !0),
					e.resolveSummary.notFound.length ? (r(), P("span", nr, [
						n[5] ||= F(" 未找到：", -1),
						b("strong", null, x(e.resolveSummary.notFound.length), 1),
						n[6] ||= F(" 项 ", -1)
					])) : d("", !0),
					e.resolveSummary.ambiguous.length ? (r(), P("span", rr, [
						n[7] ||= F(" 同名冲突：", -1),
						b("strong", null, x(e.resolveSummary.ambiguous.length), 1),
						n[8] ||= F(" 项 ", -1)
					])) : d("", !0)
				]),
				e.resolveSummary.matchedIneligible.length ? (r(), P("div", ir, [n[9] ||= b("strong", null, "不可选明细：", -1), (r(!0), P(h, null, o(e.resolveSummary.matchedIneligible, (e) => (r(), P("div", { key: `skip:${e.account_id}` }, x(e.email) + " (#" + x(e.account_id) + ") — " + x(e.reason), 1))), 128))])) : d("", !0),
				e.resolveSummary.notFound.length ? (r(), P("div", ar, " 未找到项：" + x(e.resolveSummary.notFound.join("、")), 1)) : d("", !0),
				e.resolveSummary.ambiguous.length ? (r(), P("div", or, [n[11] ||= b("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (r(!0), P(h, null, o(e.resolveSummary.ambiguous, (t) => (r(), P("div", {
					key: t.input,
					style: {
						padding: "8px 10px",
						border: "1px solid var(--ui-color-border)",
						"border-radius": "7px",
						background: "var(--ui-color-surface)",
						display: "grid",
						gap: "5px"
					}
				}, [b("div", null, [n[10] ||= F("输入项：", -1), b("span", sr, x(t.input), 1)]), (r(!0), P(h, null, o(t.candidates, (t) => (r(), P("label", {
					key: t.account.id,
					style: {
						display: "flex",
						"align-items": "center",
						gap: "8px"
					}
				}, [
					b("input", {
						type: "checkbox",
						checked: e.selectedSet.has(t.account.id),
						disabled: t.disabled,
						onChange: (e) => i("toggleCandidate", t.account.id, t.account.email, !t.disabled)
					}, null, 40, cr),
					b("span", null, x(t.account.email), 1),
					b("span", lr, "#" + x(t.account.id), 1),
					t.account.archived ? (r(), P("span", ur, "已归档")) : d("", !0),
					b("span", { class: v(["tm-badge", `tm-badge--${N(jn)(t.category).tone}`]) }, x(N(jn)(t.category).label), 3),
					t.disabled && t.reason_code ? (r(), P("span", dr, x(N(An)(t)), 1)) : d("", !0)
				]))), 128))]))), 128))])) : d("", !0)
			])) : d("", !0)
		]));
	}
}), pr = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, mr = { class: "tm-banner__copy" }, hr = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, gr = ["disabled"], _r = { class: "tm-field__hint tm-tabular" }, vr = ["aria-busy"], yr = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, br = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, xr = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Sr = [
	"checked",
	"disabled",
	"onChange"
], Cr = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, wr = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Tr = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Er = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Dr = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, Or = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, kr = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, Ar = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, jr = {
	key: 0,
	class: "tm-cell-sub"
}, Mr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, Nr = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, Pr = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Fr = ["disabled"], Ir = { class: "tm-field__hint tm-tabular" }, Lr = ["disabled"], Rr = /* @__PURE__ */ n({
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
		return (t, i) => (r(), P(h, null, [
			e.loadError ? (r(), P("div", pr, [b("div", mr, x(e.loadError), 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[0] ||= (e) => n("retry")
			}, "重试")])) : d("", !0),
			b("div", hr, [b("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !e.selectableOnPage.length,
				onClick: i[1] ||= (e) => n("toggleSelectAllPage")
			}, x(e.allPageSelectableChecked ? "取消勾选本页可选" : `全选本页可选 (${e.selectableOnPage.length})`), 9, gr), b("span", _r, " 共 " + x(e.total) + " 条候选 · 第 " + x(e.page) + " / " + x(e.totalPages) + " 页 ", 1)]),
			b("div", {
				class: "tm-candidate-list",
				"aria-busy": e.loading
			}, [e.loading && !e.items.length ? (r(), P("div", yr, " 正在加载候选账号… ")) : e.items.length ? d("", !0) : (r(), P("div", br, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (r(!0), P(h, null, o(e.items, (t) => (r(), P("label", {
				key: t.account.id,
				class: v(["tm-candidate-row", { "is-disabled": t.disabled }])
			}, [b("div", xr, [b("input", {
				type: "checkbox",
				checked: e.selectedSet.has(t.account.id),
				disabled: t.disabled,
				onChange: (e) => n("toggleCandidate", t.account.id, t.account.email, !t.disabled)
			}, null, 40, Sr), b("div", Cr, [b("div", wr, [
				b("span", null, x(t.account.email), 1),
				b("span", Tr, "#" + x(t.account.id), 1),
				t.account.archived ? (r(), P("span", Er, "已归档")) : d("", !0),
				t.has_access_token ? (r(), P("span", Dr, "Token")) : d("", !0),
				t.has_password ? (r(), P("span", Or, "密码")) : d("", !0),
				t.totp_enabled ? (r(), P("span", kr, "2FA")) : d("", !0),
				t.email_status === "invalid" ? (r(), P("span", Ar, "邮箱失效")) : d("", !0)
			]), t.disabled || t.other_teams.length ? (r(), P("div", jr, x(N(An)(t)), 1)) : d("", !0)])]), b("div", Mr, [t.category === "another_team" && t.other_teams.length ? (r(), P("span", Nr, x(t.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : d("", !0), b("span", { class: v(["tm-badge", `tm-badge--${N(jn)(t.category).tone}`]) }, x(N(jn)(t.category).label), 3)])], 2))), 128))], 8, vr),
			e.totalPages > 1 ? (r(), P("div", Pr, [
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page <= 1 || e.loading,
					onClick: i[2] ||= (t) => n("goPage", e.page - 1)
				}, " 上一页 ", 8, Fr),
				b("span", Ir, x(e.page) + " / " + x(e.totalPages), 1),
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page >= e.totalPages || e.loading,
					onClick: i[3] ||= (t) => n("goPage", e.page + 1)
				}, " 下一页 ", 8, Lr)
			])) : d("", !0)
		], 64));
	}
}), zr = ["aria-busy"], Br = { class: "tm-dialog__head" }, Vr = { class: "tm-dialog__desc" }, Hr = { class: "tm-mono" }, Ur = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, Wr = ["disabled"], Gr = { class: "tm-dialog__body" }, Kr = { class: "tm-dialog__foot" }, qr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, Jr = { class: "tm-tabular" }, Yr = ["disabled"], Xr = { class: "tm-dialog__foot-right" }, Zr = ["disabled"], Qr = /* @__PURE__ */ n({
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
		let n = e, i = t, a = O(), o = Bn(() => n.open && n.visible);
		H(a, () => o.value, () => n.visible);
		let s = Ln(n, o), { searchDraft: f, scopeUnassignedOnly: p, filterHasToken: m, filterHasPassword: g, filterTotpEnabled: _, filterIncludeArchived: v, page: C, total: T, loading: E, loadError: D, items: k, totalPages: A, fetchCandidates: j, applyFilters: M, clearSearch: I, goPage: L, setSearchDraft: R, submitSearch: z, compositionStart: B, compositionEnd: V } = s, U = Rn(k), { selectedIds: W, expectedEmails: G, selectedSet: ee, selectableOnPage: te, allPageSelectableChecked: ne, clearSelection: K, toggleCandidate: q, toggleSelectAllPage: J } = U, Y = zn(n, o, U.addSelection, (e) => i("notify", e)), { showPastePanel: X, pasteText: Z, resolving: re, resolveError: ie, resolveSummary: ae, resolvePastedValues: oe } = Y;
		function se() {
			s.abortCandidates(), Y.abortResolve();
		}
		function ce() {
			s.resetCandidates(), Y.resetResolve(), K();
		}
		function le() {
			n.team && i("openAdvancedInAccounts", {
				team_id: n.team.id,
				effective_name: n.team.display_name || n.team.name || n.team.workspace_id
			});
		}
		function ue() {
			W.value.length && i("confirmCandidates", {
				accountIds: [...W.value],
				expectedEmails: { ...G }
			});
		}
		function de() {
			se(), i("close");
		}
		function fe(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && de();
		}
		return u(o, (e) => {
			e ? s.resumeCandidates() : se();
		}, { flush: "sync" }), u([() => n.open, () => n.team?.id], () => {
			ce(), o.value && s.resumeCandidates();
		}, { immediate: !0 }), S(() => {
			se();
		}), (t, n) => (r(), P("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": N(E) || N(re),
			onCancel: w(de, ["prevent"]),
			onClick: fe
		}, [
			b("div", Br, [b("div", null, [
				n[11] ||= b("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				n[12] ||= b("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				b("p", Vr, [e.team ? (r(), P(h, { key: 0 }, [
					n[8] ||= F(" 目标 Team：", -1),
					b("strong", null, x(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[9] ||= F(" （", -1),
					b("span", Hr, x(e.team.workspace_id), 1),
					n[10] ||= F("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : d("", !0)])
			]), b("div", Ur, [b("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: le
			}, " 去账号页高级筛选选人 → ", 8, Wr), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: de
			}, " × ")])]),
			b("div", Gr, [
				l(Gn, {
					"search-draft": N(f),
					"scope-unassigned-only": N(p),
					"onUpdate:scopeUnassignedOnly": n[0] ||= (e) => c(p) ? p.value = e : null,
					"filter-has-token": N(m),
					"onUpdate:filterHasToken": n[1] ||= (e) => c(m) ? m.value = e : null,
					"filter-has-password": N(g),
					"onUpdate:filterHasPassword": n[2] ||= (e) => c(g) ? g.value = e : null,
					"filter-totp-enabled": N(_),
					"onUpdate:filterTotpEnabled": n[3] ||= (e) => c(_) ? _.value = e : null,
					"filter-include-archived": N(v),
					"onUpdate:filterIncludeArchived": n[4] ||= (e) => c(v) ? v.value = e : null,
					"show-paste-panel": N(X),
					"onUpdate:showPastePanel": n[5] ||= (e) => c(X) ? X.value = e : null,
					onSearchInput: N(R),
					onSubmitSearch: N(z),
					onCompositionStart: N(B),
					onCompositionEnd: N(V),
					onApplyFilters: N(M),
					onClear: N(I)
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
				N(X) ? (r(), y(fr, {
					key: 0,
					"paste-text": N(Z),
					"onUpdate:pasteText": n[6] ||= (e) => c(Z) ? Z.value = e : null,
					resolving: N(re),
					"resolve-error": N(ie),
					"resolve-summary": N(ae),
					"selected-set": N(ee),
					onResolve: N(oe),
					onToggleCandidate: N(q)
				}, null, 8, [
					"paste-text",
					"resolving",
					"resolve-error",
					"resolve-summary",
					"selected-set",
					"onResolve",
					"onToggleCandidate"
				])) : d("", !0),
				l(Rr, {
					items: N(k),
					loading: N(E),
					"load-error": N(D),
					page: N(C),
					total: N(T),
					"total-pages": N(A),
					"selected-set": N(ee),
					"selectable-on-page": N(te),
					"all-page-selectable-checked": N(ne),
					onRetry: N(j),
					onToggleCandidate: N(q),
					onToggleSelectAllPage: N(J),
					onGoPage: N(L)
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
			b("div", Kr, [b("div", qr, [b("strong", Jr, "已选 " + x(N(W).length) + " 个候选账号", 1), b("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !N(W).length,
				onClick: n[7] ||= (...e) => N(K) && N(K)(...e)
			}, " 清空已选 ", 8, Yr)]), b("div", Xr, [b("button", {
				type: "button",
				class: "tm-btn",
				onClick: de
			}, "取消"), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !N(W).length,
				onClick: ue
			}, " 下一步：本地预览与席位核对 ", 8, Zr)])])
		], 40, zr));
	}
});
// src/api/teams/invitationRead.ts
function $r(e, t, n, r, i) {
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
function ei(e, t, n, r) {
	return e.getJoinRequest(t, n, {
		page: 1,
		page_size: 1
	}, r);
}
function ti(e) {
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
// src/features/teams/useTeamPolling.ts
function ni(t) {
	let n = Math.max(500, t.intervalMs ?? 3e3), r = O(!1), i = Bn(t.visible), a = O(0), o, s = !1, c = !1, l = 0, d;
	function f() {
		o !== void 0 && (clearTimeout(o), o = void 0), r.value = !1;
	}
	function p() {
		return !c && i.value && t.shouldPoll();
	}
	function m(e) {
		f(), p() && e === l && (r.value = !0, o = setTimeout(() => {
			o = void 0, !p() || e !== l ? r.value = !1 : h(e);
		}, n));
	}
	async function h(e, n = t.onPoll) {
		if (p() && e === l) {
			if (s) d = {
				epoch: e,
				poll: n
			};
			else {
				s = !0, r.value = !0;
				try {
					await n();
				} finally {
					s = !1;
					let e = d;
					d = void 0, e?.epoch === l && p() ? h(e.epoch, e.poll) : p() ? o === void 0 && m(l) : r.value = !1;
				}
			}
		}
	}
	async function g(e) {
		f(), l += 1, await h(l, e);
	}
	function _() {
		d = void 0, l += 1, f();
	}
	function v(e) {
		p() ? e ? t.onResume === !1 ? m(l) : g(t.onResume) : o === void 0 && !s && m(l) : _();
	}
	return u(i, (e) => {
		e || (_(), a.value += 1);
	}, { flush: "sync" }), u([
		i,
		a,
		() => t.shouldPoll()
	], ([e, t], [n, r]) => {
		v(e && (n === !1 || r !== void 0 && r !== t));
	}, { immediate: !0 }), e(() => {
		c = !0, _();
	}), {
		isPolling: r,
		triggerNow: g,
		stop: _
	};
}
// src/features/teams/teamInvitationFilters.ts
var ri = [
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
], ii = [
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
], ai = Object.entries(Be).map(([e, t]) => ({
	value: e,
	label: t
})), oi = Object.entries(We).map(([e, t]) => ({
	value: e,
	label: t
}));
function si(e) {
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
		label: `邀请状态：${ze(e.invitationState)}`,
		removeLabel: "清除邀请状态筛选"
	}), e.membershipState && t.push({
		key: "membershipState",
		label: `成员状态：${Ie(e.membershipState)}`,
		removeLabel: "清除成员状态筛选"
	}), e.executionStatus && t.push({
		key: "executionStatus",
		label: `执行状态：${He(e.executionStatus)}`,
		removeLabel: "清除执行状态筛选"
	}), e.stage && t.push({
		key: "stage",
		label: `阶段：${Ge(e.stage)}`,
		removeLabel: "清除阶段筛选"
	}), t;
}
// src/features/teams/useTeamInvitationSelection.ts
function ci(e) {
	let t = O(/* @__PURE__ */ new Set()), n = O(/* @__PURE__ */ new Set()), r = T(() => e.value.length > 0 && e.value.every((e) => t.value.has(e.id))), i = T(() => !r.value && e.value.some((e) => t.value.has(e.id))), a = T(() => t.value.size ? n.value.size === 0 : e.value.some((e) => !Xe(e))), o = T(() => {
		let r = t.value.size, i = n.value.size;
		return r && i ? i === r ? "批量重试发送" : "批量重试处理" : !r && e.value.length && e.value.every(Xe) ? "批量重试发送" : "批量重跑";
	});
	function s(r) {
		let i = new Set(t.value), a = new Set(n.value);
		for (let t of e.value) r ? (i.add(t.id), Xe(t) && a.add(t.id)) : (i.delete(t.id), a.delete(t.id));
		t.value = i, n.value = a;
	}
	function c(e, r) {
		let i = new Set(t.value), a = new Set(n.value);
		r ? (i.add(e.id), Xe(e) && a.add(e.id)) : (i.delete(e.id), a.delete(e.id)), t.value = i, n.value = a;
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
function li(e, t) {
	let n = Bn(() => e.visible), r = g({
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
	}), i = O(!1), a = O(!1), o = O(""), s = O([]), c = O(0), l = O({}), d = O(e.joinRequestId || ""), f = O(!!e.joinRequestId), p = O(/* @__PURE__ */ new Set()), m = ci(s), { clearSelection: h } = m, _ = T(() => si(r.filters)), v = null, y = 0;
	function b() {
		y += 1, v?.abort(), v = null;
	}
	let x = Nn(r, U, b), C = 0;
	function w() {
		let t = e.teamId, n = C;
		return {
			teamId: t,
			current: () => n === C && t === e.teamId
		};
	}
	let E = T(() => _.value.length > 0);
	function D(e) {
		e === "q" ? R() : (e === "joinRequestId" ? (r.filters.joinRequestId = "", t.clearJoinRequest()) : e === "invitationState" ? r.filters.invitationState = "" : e === "membershipState" ? r.filters.membershipState = "" : e === "executionStatus" ? r.filters.executionStatus = "" : e === "stage" && (r.filters.stage = ""), r.page = 1, x.scheduleRead());
	}
	function k() {
		N(), r.filters.q = "", r.filters.invitationState = "", r.filters.membershipState = "", r.filters.executionStatus = "", r.filters.stage = "", r.filters.joinRequestId && (r.filters.joinRequestId = "", t.clearJoinRequest()), r.page = 1, x.scheduleRead();
	}
	function A(e) {
		r.filters.q = e, r.page = 1, x.scheduleRead();
	}
	let { searchDraft: j, setSearchDraft: M, resetSearchDraft: N, submitSearch: P, flushPendingSearch: F, compositionStart: I, compositionEnd: L } = Pn(() => r.filters.q, A);
	function R() {
		N(), r.filters.q && A("");
	}
	function z(e, t) {
		r.filters[e] = t, r.page = 1, x.scheduleRead();
	}
	function B(e, t) {
		r.filters[e] = t, r.page = 1, x.scheduleRead();
	}
	let { setPage: V, setSize: H } = x;
	async function U(t = {}) {
		if (!x.startRead(t.silent) || !n.value || !e.teamId) return;
		v?.abort();
		let a = new AbortController();
		v = a;
		let u = ++y, p = e.teamId;
		t.silent || (i.value = !0), o.value = "";
		let m = {
			pageSize: r.pageSize,
			filters: { ...r.filters }
		}, h = { includeFacets: t.includeFacets }, g = () => !a.signal.aborted && u === y && e.teamId === p;
		try {
			let n = await x.readPage((t) => $r(e.api, p, {
				...m,
				page: t
			}, h, a.signal), g, {
				silent: t.silent,
				clearRows: () => {
					s.value = [];
				}
			});
			if (!n || !g()) return;
			let r = n.response;
			s.value = n.outOfRange ? [] : r.items, n.outOfRange && (o.value = Mn), c.value = r.total;
			let i = d.value;
			if (i && !n.outOfRange) {
				let t = await ei(e.api, p, i, a.signal);
				if (!g()) return;
				d.value === i && (f.value = ["preparing", ...Ve].includes(t.request.status));
			}
			let u = ti(r.facets);
			u && (l.value = u);
		} catch (e) {
			if (!g()) return;
			let n = e instanceof Error ? e.message : "加载邀请与入组记录失败";
			t.silent || (o.value = n);
		} finally {
			v === a && (v = null), u === y && (i.value = !1);
		}
	}
	function W() {
		r.filters.invitationState = "", r.filters.membershipState = "", r.page = 1, t.closeFilters(), x.scheduleRead();
	}
	function G() {
		r.filters.executionStatus = "", r.filters.stage = "", r.page = 1, t.closeFilters(), x.scheduleRead();
	}
	return ni({
		visible: () => e.visible,
		shouldPoll: () => f.value || s.value.some((e) => Ve.has(e.latest_execution.status)),
		onPoll: async () => {
			let r = e.teamId, i = y, a = U({
				silent: !0,
				includeFacets: !1
			}), o = y;
			await a, o !== i && n.value && e.teamId === r && o === y && t.refreshTeam();
		},
		onResume: !1,
		intervalMs: 3e3
	}), u([() => e.teamId, () => e.joinRequestId], ([e, t], [n]) => {
		let i = t || "", o = e !== n;
		(o || i !== r.filters.joinRequestId) && (o && (C += 1, p.value = /* @__PURE__ */ new Set(), a.value = !1, N(r.filters.q), h(), s.value = [], c.value = 0, l.value = {}), r.filters.joinRequestId = i, d.value = i, f.value = !!i, r.page = 1, n === void 0 ? U() : x.scheduleRead());
	}, { immediate: !0 }), u(n, (e) => {
		e ? x.scheduleRead(F) : (x.cancel(), b(), i.value = !1);
	}, { flush: "sync" }), S(() => {
		C += 1, b();
	}), {
		setSearchDraft: M,
		submitSearch: P,
		compositionStart: I,
		compositionEnd: L,
		query: r,
		searchDraft: j,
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
		activeFilterChips: _,
		isFiltered: E,
		operationScope: w,
		fetchInvitations: U,
		removeFilter: D,
		clearAllFilters: k,
		clearSearch: R,
		applyBusinessFilter: z,
		applyExecutionFilter: B,
		handlePageChange: V,
		handleSizeChange: H,
		clearBusinessFilters: W,
		clearExecutionFilters: G
	};
}
// src/features/teams/useTeamInvitationActions.ts
function ui(e, t, n) {
	let { actingIds: r, bulkBusy: i, trackedRequestId: a, requestActive: o, selectedIds: s, selectedInviteOnlyIds: c, bulkRetryLabel: l, operationScope: u, clearSelection: d, fetchInvitations: f } = t;
	async function p(t) {
		if (Xe(t)) return;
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
			a.value = r.id, o.value = !0, e.callbacks.notify(r.reused ? `已复用当前活跃执行（${t.email_snapshot}）` : Xe(t) ? `已受理重新发送邀请（${t.email_snapshot}），由对方自行接受` : `已创建重跑任务（${t.email_snapshot}）`), await f({
				silent: !0,
				includeFacets: !1
			}), i.current() && n();
		} catch (n) {
			if (!i.current()) return;
			e.callbacks.notify(n instanceof Error ? n.message : Xe(t) ? "重试发送提交失败" : "重跑提交失败");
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
function di(e, t, n) {
	return {
		mobileFilters: i("mobileFilters"),
		selection: T(() => ({
			label: t,
			checked: e.pageSelected,
			indeterminate: e.pageIndeterminate,
			disabled: n()
		}))
	};
}
// src/features/teams/TeamInvitationsFilters.vue?vue&type=script&setup=true&lang.ts
var fi = { scope: "col" }, pi = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, mi = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], hi = { scope: "col" }, gi = { style: {
	display: "grid",
	gap: "10px"
} }, _i = { class: "tm-field" }, vi = ["value"], yi = ["value"], bi = { class: "tm-field" }, xi = ["value"], Si = ["value"], Ci = { class: "list-filter-actions" }, wi = { scope: "col" }, Ti = { style: {
	display: "grid",
	gap: "10px"
} }, Ei = { class: "tm-field" }, Di = ["value"], Oi = ["value"], ki = { class: "tm-field" }, Ai = ["value"], ji = ["value"], Mi = { class: "list-filter-actions" }, Ni = { scope: "col" }, Pi = { scope: "col" }, Fi = /* @__PURE__ */ n({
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
		return (t, n) => (r(), P("thead", null, [b("tr", null, [
			b("th", fi, [b("span", pi, [e.mobileFilters ? d("", !0) : (r(), P("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, mi)), n[21] ||= b("span", null, "目标账号", -1)]), l(Y, {
				label: "目标账号",
				onStart: n[1] ||= (e) => i("resize", 0, e),
				onNudge: n[2] ||= (e) => i("nudge", 0, e)
			})]),
			b("th", hi, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "业务事实",
				active: !!(e.filters.invitationState || e.filters.membershipState),
				summary: [e.filters.invitationState ? N(ze)(e.filters.invitationState) : "", e.filters.membershipState ? N(Ie)(e.filters.membershipState) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "business",
				"onUpdate:open": n[7] ||= (e) => i("filter", e ? "business" : null)
			}, {
				default: a(() => [b("div", gi, [
					b("label", _i, [n[23] ||= b("span", { class: "tm-field__label" }, "邀请状态", -1), b("select", {
						value: e.filters.invitationState,
						"aria-label": "筛选邀请状态",
						onChange: n[3] ||= (e) => i("business", "invitationState", e.target.value)
					}, [n[22] ||= b("option", { value: "" }, "全部邀请状态", -1), (r(!0), P(h, null, o(N(ri), (e) => (r(), P("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("invitationState", e.value) === null ? "" : ` (${s("invitationState", e.value)})`), 9, yi))), 128))], 40, vi)]),
					b("label", bi, [n[25] ||= b("span", { class: "tm-field__label" }, "成员状态", -1), b("select", {
						value: e.filters.membershipState,
						"aria-label": "筛选成员状态",
						onChange: n[4] ||= (e) => i("business", "membershipState", e.target.value)
					}, [n[24] ||= b("option", { value: "" }, "全部成员状态", -1), (r(!0), P(h, null, o(N(ii), (e) => (r(), P("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("membershipState", e.value) === null ? "" : ` (${s("membershipState", e.value)})`), 9, Si))), 128))], 40, xi)]),
					b("div", Ci, [b("button", {
						type: "button",
						onClick: n[5] ||= (e) => i("clear-business")
					}, " 清除 "), b("button", {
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
			])], 8, ["to", "disabled"])), l(Y, {
				label: "业务事实",
				onStart: n[8] ||= (e) => i("resize", 1, e),
				onNudge: n[9] ||= (e) => i("nudge", 1, e)
			})]),
			b("th", wi, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "执行与阶段",
				active: !!(e.filters.executionStatus || e.filters.stage),
				summary: [e.filters.executionStatus ? N(He)(e.filters.executionStatus) : "", e.filters.stage ? N(Ge)(e.filters.stage) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "execution",
				"onUpdate:open": n[14] ||= (e) => i("filter", e ? "execution" : null)
			}, {
				default: a(() => [b("div", Ti, [
					b("label", Ei, [n[27] ||= b("span", { class: "tm-field__label" }, "执行状态", -1), b("select", {
						value: e.filters.executionStatus,
						"aria-label": "筛选执行状态",
						onChange: n[10] ||= (e) => i("execution", "executionStatus", e.target.value)
					}, [n[26] ||= b("option", { value: "" }, "全部执行状态", -1), (r(!0), P(h, null, o(N(ai), (e) => (r(), P("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("executionStatus", e.value) === null ? "" : ` (${s("executionStatus", e.value)})`), 9, Oi))), 128))], 40, Di)]),
					b("label", ki, [n[29] ||= b("span", { class: "tm-field__label" }, "当前阶段", -1), b("select", {
						value: e.filters.stage,
						"aria-label": "筛选当前阶段",
						onChange: n[11] ||= (e) => i("execution", "stage", e.target.value)
					}, [n[28] ||= b("option", { value: "" }, "全部阶段", -1), (r(!0), P(h, null, o(N(oi), (e) => (r(), P("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("stage", e.value) === null ? "" : ` (${s("stage", e.value)})`), 9, ji))), 128))], 40, Ai)]),
					b("div", Mi, [b("button", {
						type: "button",
						onClick: n[12] ||= (e) => i("clear-execution")
					}, " 清除 "), b("button", {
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
			])], 8, ["to", "disabled"])), l(Y, {
				label: "执行与阶段",
				onStart: n[15] ||= (e) => i("resize", 2, e),
				onNudge: n[16] ||= (e) => i("nudge", 2, e)
			})]),
			b("th", Ni, [n[30] ||= F(" 结果摘要 ", -1), l(Y, {
				label: "结果摘要",
				onStart: n[17] ||= (e) => i("resize", 3, e),
				onNudge: n[18] ||= (e) => i("nudge", 3, e)
			})]),
			b("th", Pi, [n[31] ||= F(" 时间 ", -1), l(Y, {
				label: "时间",
				onStart: n[19] ||= (e) => i("resize", 4, e),
				onNudge: n[20] ||= (e) => i("nudge", 4, e)
			})]),
			n[32] ||= b("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Ii = { "data-label": "目标账号" }, Li = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Ri = ["aria-label", "checked"], zi = { class: "tm-cell-stack" }, Bi = { class: "tm-cell-primary" }, Vi = ["title"], Hi = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Ui = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Wi = { "data-label": "业务事实" }, Gi = { class: "tm-cell-stack" }, Ki = { class: "tm-cell-primary" }, qi = { class: "tm-cell-sub" }, Ji = { "data-label": "执行与阶段" }, Yi = { class: "tm-cell-stack" }, Xi = { class: "tm-cell-primary" }, Zi = {
	key: 0,
	class: "tm-badge__dot"
}, Qi = ["title"], $i = { "data-label": "结果摘要" }, ea = { key: 0 }, ta = { class: "tm-mono" }, na = { "data-label": "时间" }, ra = { class: "tm-cell-stack" }, ia = { class: "tm-cell-sub" }, aa = { class: "tm-cell-sub" }, oa = { "data-label": "操作" }, sa = { class: "tm-row-actions" }, ca = ["disabled"], la = ["disabled"], ua = {
	key: 3,
	class: "tm-cell-sub"
}, da = /* @__PURE__ */ n({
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
		return (t, o) => (r(), P("tr", { class: v({ "is-selected": e.selected }) }, [
			b("td", Ii, [b("div", Li, [b("input", {
				type: "checkbox",
				style: { "margin-top": "3px" },
				"aria-label": `选择邀请记录 ${e.row.email_snapshot}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.row, t.target.checked)
			}, null, 40, Ri), b("div", zi, [b("div", Bi, [b("span", { title: e.row.email_snapshot || void 0 }, x(e.row.email_snapshot || e.row.account?.email || "未返回"), 9, Vi)]), b("div", Hi, [e.row.account?.id ? (r(), P("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn tm-tabular",
				onClick: o[1] ||= (t) => n("account", e.row.account.id)
			}, " #" + x(e.row.account?.id), 1)) : (r(), P(h, { key: 1 }, [o[5] ||= b("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), o[6] ||= b("span", null, "非本系统管理", -1)], 64)), e.row.account?.archived ? (r(), P("span", Ui, "已归档")) : d("", !0)])])])]),
			b("td", Wi, [b("div", Gi, [b("div", Ki, [b("span", { class: v(["tm-badge", i(N(Ye)(e.row).tone)]) }, x(N(Ye)(e.row).primary), 3)]), b("div", qi, x(N(Ye)(e.row).secondary), 1)])]),
			b("td", Ji, [b("div", Yi, [b("div", Xi, [b("span", { class: v(["tm-badge", i(N(Ze)(e.row).tone)]) }, [N(Ve).has(e.row.latest_execution.status) ? (r(), P("span", Zi)) : d("", !0), F(" " + x(N(Ze)(e.row).primary), 1)], 2)]), b("div", {
				class: "tm-cell-sub",
				title: N(Ze)(e.row).secondary
			}, x(N(Ze)(e.row).secondary), 9, Qi)])]),
			b("td", $i, [l(X, {
				label: N(Qe)(e.row).label,
				secondary: N(Qe)(e.row).secondary,
				tone: N(Qe)(e.row).tone,
				title: N(Qe)(e.row).detail || N(Qe)(e.row).label
			}, I({ _: 2 }, [N(Qe)(e.row).detail ? {
				name: "details",
				fn: a(() => [e.row.latest_execution.error_info?.code ? (r(), P("p", ea, [o[7] ||= F(" 原因码：", -1), b("span", ta, x(e.row.latest_execution.error_info?.code), 1)])) : d("", !0), b("p", null, x(N(Qe)(e.row).detail), 1)]),
				key: "0"
			} : void 0]), 1032, [
				"label",
				"secondary",
				"tone",
				"title"
			])]),
			b("td", na, [b("div", ra, [b("div", ia, " 核验于：" + x(e.row.last_verified_at ? e.formatDateTime(e.row.last_verified_at) : "—"), 1), b("div", aa, " 更新于：" + x(e.formatDateTime(e.row.updated_at)), 1)])]),
			b("td", oa, [b("div", sa, [
				e.row.actions.continue.enabled && !N(Xe)(e.row) ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					disabled: e.acting,
					onClick: o[2] ||= (t) => n("continue", e.row)
				}, " 继续加入 ", 8, ca)) : d("", !0),
				e.row.actions.retry.enabled ? (r(), P("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.acting,
					onClick: o[3] ||= (t) => n("retry", e.row)
				}, x(N(Xe)(e.row) ? "重试发送" : "重跑"), 9, la)) : d("", !0),
				e.row.actions.view_task.enabled && e.row.latest_execution.task_id ? (r(), P("button", {
					key: 2,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--ghost",
					onClick: o[4] ||= (t) => n("task", e.row.latest_execution.task_id, e.row.latest_execution.run_id)
				}, " 查看任务 ")) : d("", !0),
				(!e.row.actions.continue.enabled || N(Xe)(e.row)) && !e.row.actions.retry.enabled && !(e.row.actions.view_task.enabled && e.row.latest_execution.task_id) ? (r(), P("span", ua, " — ")) : d("", !0)
			])])
		], 2));
	}
}), fa = ["aria-busy"], pa = /* @__PURE__ */ n({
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
		let n = e, { mobileFilters: i, selection: s } = di(n, "全选当前页邀请记录", () => !n.items.length), c = t, { widths: u, total: f, resize: p, resizeWithKeyboard: m } = J({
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
		return (t, n) => (r(), P(h, null, [l(K, C({ breakpoint: 680 }, N(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
			default: a(() => [b("div", {
				ref_key: "mobileFilters",
				ref: i,
				style: { display: "contents" }
			}, null, 512)]),
			_: 1
		}, 16), b("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "邀请与入组表格，可横向滚动",
			"aria-busy": e.loading
		}, [b("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: E({ "--ui-table-width": `${N(f)}px` })
		}, [
			n[14] ||= b("caption", { class: "ui-sr-only" }, "工作区邀请记录与入组状态（严格六列）", -1),
			b("colgroup", null, [(r(!0), P(h, null, o(N(u), (e, t) => (r(), P("col", {
				key: t,
				style: E({ width: `${e}px` })
			}, null, 4))), 128))]),
			l(Fi, {
				filters: e.filters,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				selection: N(s),
				"mobile-filters": N(i),
				onSelectPage: n[1] ||= (e) => c("select-page", e),
				onFilter: n[2] ||= (e) => c("filter", e),
				onBusiness: n[3] ||= (e, t) => c("business", e, t),
				onExecution: n[4] ||= (e, t) => c("execution", e, t),
				onClearBusiness: n[5] ||= (e) => c("clear-business"),
				onClearExecution: n[6] ||= (e) => c("clear-execution"),
				onResize: N(p),
				onNudge: N(m)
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
			b("tbody", null, [(r(!0), P(h, null, o(e.items, (t) => (r(), y(da, {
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
			]))), 128)), e.items.length ? d("", !0) : (r(), y(q, {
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
				default: a(() => [!e.loading && !e.error && e.isFiltered ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[12] ||= (e) => c("clear-filters")
				}, " 清除筛选条件 ")) : d("", !0)]),
				_: 1
			}, 8, [
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 4)], 8, fa)], 64));
	}
}), ma = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, ha = { class: "ui-list-count" }, ga = { key: 0 }, _a = { class: "tm-search-box" }, va = ["value"], ya = ["disabled"], ba = ["disabled"], xa = ["disabled"], Sa = {
	key: 0,
	class: "ui-list-bulkbar"
}, Ca = { class: "ui-list-bulkbar__count" }, wa = /* @__PURE__ */ n({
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
		let i = e, o = n, s = O(null), c = () => o("refresh-team"), u = li(i, {
			clearJoinRequest: () => o("clear-join-request"),
			refreshTeam: c,
			closeFilters: () => {
				s.value = null;
			}
		}), { query: f, searchDraft: p, loading: h, bulkBusy: g, error: _, items: v, total: y, facets: S, selectedIds: C, actingIds: w, pageSelected: T, pageIndeterminate: E, showBulkContinue: D, bulkRetryLabel: k, activeFilterChips: A, isFiltered: j, toggleSelectAllPage: M, toggleSelectRow: I, clearSelection: L, fetchInvitations: R, removeFilter: z, clearAllFilters: B, clearSearch: V, applyBusinessFilter: H, applyExecutionFilter: U, handlePageChange: W, handleSizeChange: G, submitSearch: K, setSearchDraft: q, compositionStart: J, compositionEnd: Y, clearBusinessFilters: X, clearExecutionFilters: Z } = u, { handleContinueRow: re, handleRetryRow: ie, handleBulkContinue: ae, handleBulkRetry: oe } = ui(i, u, c);
		return t({ refresh: () => R() }), (t, n) => (r(), P("section", ma, [
			l(ne, { filtered: N(j) }, {
				actions: a(() => [
					N(D) ? (r(), P("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !N(C).size || N(g),
						onClick: n[5] ||= (e) => void N(ae)()
					}, x(N(g) ? "处理中…" : "批量继续加入"), 9, ya)) : d("", !0),
					b("button", {
						type: "button",
						class: "tm-btn",
						disabled: !N(C).size || N(g),
						onClick: n[6] ||= (e) => void N(oe)()
					}, x(N(k)), 9, ba),
					b("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: N(h),
						onClick: n[7] ||= (e) => void N(R)()
					}, x(N(h) ? "刷新中…" : "刷新"), 9, xa)
				]),
				default: a(() => [
					b("span", ha, [F(" 共 " + x(N(y).toLocaleString()) + " 条邀请记录 ", 1), N(C).size ? (r(), P("small", ga, "已选 " + x(N(C).size) + " 项", 1)) : d("", !0)]),
					b("div", _a, [
						n[15] ||= b("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [b("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), b("path", { d: "m10.5 10.5 3 3" })], -1),
						b("input", {
							value: N(p),
							type: "search",
							"aria-label": "搜索邀请记录",
							placeholder: "搜索邮箱 / 本地账号 ID",
							onInput: n[0] ||= (...e) => N(q) && N(q)(...e),
							onKeydown: n[1] ||= m((...e) => N(K) && N(K)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => N(J) && N(J)(...e),
							onCompositionend: n[3] ||= (...e) => N(Y) && N(Y)(...e)
						}, null, 40, va),
						N(p) ? (r(), P("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => N(V) && N(V)(...e)
						}, " × ")) : d("", !0)
					]),
					l(ee, {
						items: N(A),
						onRemove: N(z)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			N(C).size ? (r(), P("div", Sa, [b("span", Ca, "已跨页选中 " + x(N(C).size) + " 条邀请记录", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => N(L) && N(L)(...e)
			}, " 清空选择 ")])) : d("", !0),
			l(pa, {
				items: N(v),
				filters: N(f).filters,
				facets: N(S),
				"selected-ids": N(C),
				"acting-ids": N(w),
				loading: N(h),
				error: N(_),
				"is-filtered": N(j),
				visible: e.visible,
				"open-filter": s.value,
				"page-selected": N(T),
				"page-indeterminate": N(E),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: N(M),
				onSelect: N(I),
				onFilter: n[9] ||= (e) => s.value = e,
				onBusiness: N(H),
				onExecution: N(U),
				onClearBusiness: N(X),
				onClearExecution: N(Z),
				onClearFilters: N(B),
				onRefresh: n[10] ||= (e) => void N(R)(),
				onContinue: n[11] ||= (e) => void N(re)(e),
				onRetry: n[12] ||= (e) => void N(ie)(e),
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
			l(te, {
				page: N(f).page,
				size: N(f).pageSize,
				total: N(y),
				busy: N(h),
				label: "邀请记录分页",
				"onUpdate:page": N(W),
				"onUpdate:size": N(G)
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
}), Ta = ["aria-busy"], Ea = { class: "tm-dialog__head" }, Da = {
	id: "teamMemberRolesDialogTitle",
	class: "tm-dialog__title"
}, Oa = {
	key: 0,
	class: "tm-dialog__desc"
}, ka = {
	key: 1,
	class: "tm-dialog__desc"
}, Aa = ["aria-label"], ja = ["id"], Ma = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Na = { class: "tm-cell-stack" }, Pa = { class: "tm-cell-sub" }, Fa = {
	key: 0,
	class: "tm-cell-sub"
}, Ia = {
	key: 1,
	class: "tm-field"
}, La = ["disabled", "aria-describedby"], Ra = ["value", "disabled"], za = {
	key: 2,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, Ba = {
	key: 3,
	class: "tm-field__hint"
}, Va = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ha = { class: "tm-banner__copy" }, Ua = { class: "tm-dialog__foot" }, Wa = {
	key: 0,
	class: "tm-field__hint"
}, Ga = {
	key: 1,
	class: "tm-field__hint"
}, Ka = { class: "tm-dialog__foot-right" }, qa = ["form", "disabled"], Ja = /* @__PURE__ */ n({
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
		let n = e, i = t, a = O(), s = T(() => n.open && n.visible), c = T(() => n.action === "leave"), l = T(() => c.value ? "teamMemberLeaveForm" : "teamMemberRolesForm");
		H(a, () => s.value, () => n.visible);
		let p = O("member"), m = O(!1), g = O(""), _ = [
			"owner",
			"admin",
			"member"
		], y = T(() => !!n.managerAccountId && n.members.some((e) => e.account?.id === n.managerAccountId)), C = T(() => n.members.length > 0 && n.members.every(be)), E = T(() => y.value && p.value !== "owner"), D = T(() => n.members.map((e) => ({
			member: e,
			reason: xe(e, n.managerAccountId)
		}))), k = T(() => D.value.filter((e) => !e.reason).length), j = T(() => m.value || !n.members.length || (c.value ? k.value !== n.members.length : !C.value || E.value)), M = 0, F = null;
		function I() {
			M += 1, F?.abort(), F = null, m.value = !1, g.value = "";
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
			p.value = y.value ? "owner" : _.includes(e) ? e : "member";
		}, {
			flush: "sync",
			immediate: !0
		}), S(I);
		function L() {
			I(), i("close");
		}
		async function R() {
			if (!s.value || j.value) return;
			let e = n.teamId, t = n.members.map((e) => e.id), r = p.value, a = M, o = new AbortController();
			F = o;
			let l = () => a === M && s.value && n.teamId === e && !o.signal.aborted;
			m.value = !0, g.value = "";
			try {
				let a = c.value ? await n.api.leaveMembers(e, { member_ids: t }, o.signal) : await n.api.changeMemberRoles(e, {
					member_ids: t,
					role: r
				}, o.signal);
				if (!l()) return;
				i("accepted", a), i("close");
			} catch (e) {
				if (!l()) return;
				g.value = e instanceof Error ? e.message : c.value ? "退出请求提交失败，请重试" : "角色调整请求提交失败，请重试";
			} finally {
				l() && (m.value = !1), F === o && (F = null);
			}
		}
		function z(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && L();
		}
		return (t, n) => (r(), P("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog",
			"aria-labelledby": "teamMemberRolesDialogTitle",
			"aria-busy": m.value,
			onCancel: w(L, ["prevent"]),
			onClick: z
		}, [
			b("div", Ea, [b("div", null, [b("h3", Da, x(c.value ? "退出工作区" : "调整成员角色"), 1), c.value ? (r(), P("p", Oa, "已选 " + x(e.members.length) + " 名成员，可退出 " + x(k.value) + " 名，无法退出 " + x(e.members.length - k.value) + " 名。", 1)) : (r(), P("p", ka, "将调整所选 " + x(e.members.length) + " 名成员的工作区角色。", 1))]), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": c.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: L
			}, "×", 8, Aa)]),
			b("form", {
				id: l.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: w(R, ["prevent"])
			}, [
				c.value ? (r(), P("div", Ma, [...n[1] ||= [b("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : d("", !0),
				b("div", Na, [(r(!0), P(h, null, o(D.value, (e) => (r(), P("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [b("span", Pa, x(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + x(N(Ee)(e.member.role)), 1), c.value && e.reason ? (r(), P("span", Fa, x(e.reason), 1)) : d("", !0)]))), 128))]),
				c.value ? d("", !0) : (r(), P("label", Ia, [n[2] ||= b("span", { class: "tm-field__label" }, "目标角色", -1), A(b("select", {
					"onUpdate:modelValue": n[0] ||= (e) => p.value = e,
					name: "member-role-target",
					disabled: m.value,
					"aria-describedby": y.value ? "teamMemberRolesManagerHint" : void 0
				}, [(r(), P(h, null, o(_, (e) => b("option", {
					key: e,
					value: e,
					disabled: y.value && e !== "owner"
				}, x(N(Ee)(e)), 9, Ra)), 64))], 8, La), [[f, p.value]])])),
				!c.value && y.value ? (r(), P("p", za, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : d("", !0),
				c.value && k.value !== e.members.length ? (r(), P("p", Ba, "请返回列表调整所选成员后再提交。")) : d("", !0),
				n[3] ||= b("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				g.value ? (r(), P("div", Va, [b("div", Ha, x(g.value), 1)])) : d("", !0)
			], 40, ja),
			b("div", Ua, [c.value ? (r(), P("span", Wa, "所选 " + x(e.members.length) + " 名成员", 1)) : (r(), P("span", Ga, x(e.members.length) + " 名成员 → " + x(N(Ee)(p.value)), 1)), b("div", Ka, [b("button", {
				type: "button",
				class: "tm-btn",
				onClick: L
			}, "取消"), b("button", {
				type: "submit",
				form: l.value,
				class: v(["tm-btn tm-btn--primary", { "tm-btn--danger": c.value }]),
				disabled: j.value
			}, x(m.value ? "提交中…" : c.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${N(Ee)(p.value)}`), 11, qa)])])
		], 40, Ta));
	}
}), Ya = [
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
], Xa = [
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
], Za = [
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
], Qa = {
	scope: "col",
	class: "ui-col-check"
}, $a = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], eo = { scope: "col" }, to = { scope: "col" }, no = { class: "list-filter-options" }, ro = [
	"value",
	"checked",
	"onChange"
], io = { key: 0 }, ao = { class: "list-filter-actions" }, oo = { scope: "col" }, so = { class: "list-filter-options" }, co = { class: "list-filter-option" }, lo = ["checked"], uo = [
	"value",
	"checked",
	"onChange"
], fo = { key: 0 }, po = { class: "list-filter-actions" }, mo = { scope: "col" }, ho = { class: "list-filter-options" }, go = [
	"value",
	"checked",
	"onChange"
], _o = { key: 0 }, vo = { class: "list-filter-actions" }, yo = { scope: "col" }, bo = { scope: "col" }, xo = /* @__PURE__ */ n({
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
		return (t, n) => (r(), P("thead", null, [b("tr", null, [
			b("th", Qa, [e.mobileFilters ? d("", !0) : (r(), P("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, $a))]),
			b("th", eo, [n[23] ||= F(" 成员 ", -1), l(Y, {
				label: "成员",
				onStart: n[1] ||= (e) => i("resize", 1, e),
				onNudge: n[2] ||= (e) => i("nudge", 1, e)
			})]),
			b("th", to, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "本地账号",
				active: e.filters.linked !== "all",
				summary: N(Za).find((t) => t.value === e.filters.linked)?.label,
				open: e.visible && e.openFilter === "linked",
				"onUpdate:open": n[5] ||= (e) => i("filter", e ? "linked" : null)
			}, {
				default: a(() => [b("fieldset", no, [n[24] ||= b("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (r(!0), P(h, null, o(N(Za), (t) => (r(), P("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					b("input", {
						type: "radio",
						name: "member-linked",
						value: t.value,
						checked: e.filters.linked === t.value,
						onChange: (e) => i("linked", t.value)
					}, null, 40, ro),
					b("span", null, x(t.label), 1),
					s("linked", t.value) === null ? d("", !0) : (r(), P("small", io, x(s("linked", t.value)), 1))
				]))), 128))]), b("div", ao, [b("button", {
					type: "button",
					onClick: n[3] ||= (e) => i("linked", "all")
				}, "重置"), b("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[4] ||= (e) => i("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(Y, {
				label: "本地账号",
				onStart: n[6] ||= (e) => i("resize", 2, e),
				onNudge: n[7] ||= (e) => i("nudge", 2, e)
			})]),
			b("th", oo, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "角色",
				active: !!e.filters.role,
				summary: e.filters.role ? N(Ee)(e.filters.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[11] ||= (e) => i("filter", e ? "role" : null)
			}, {
				default: a(() => [b("fieldset", so, [
					n[26] ||= b("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
					b("label", co, [b("input", {
						type: "radio",
						name: "member-role",
						value: "",
						checked: !e.filters.role,
						onChange: n[8] ||= (e) => i("role", "")
					}, null, 40, lo), n[25] ||= b("span", null, "全部角色", -1)]),
					(r(!0), P(h, null, o(N(Ya), (t) => (r(), P("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						b("input", {
							type: "radio",
							name: "member-role",
							value: t.value,
							checked: e.filters.role === t.value,
							onChange: (e) => i("role", t.value)
						}, null, 40, uo),
						b("span", null, x(t.label), 1),
						s("role", t.value) === null ? d("", !0) : (r(), P("small", fo, x(s("role", t.value)), 1))
					]))), 128))
				]), b("div", po, [b("button", {
					type: "button",
					onClick: n[9] ||= (e) => i("role", "")
				}, "清除"), b("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[10] ||= (e) => i("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(Y, {
				label: "角色",
				onStart: n[12] ||= (e) => i("resize", 3, e),
				onNudge: n[13] ||= (e) => i("nudge", 3, e)
			})]),
			b("th", mo, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "成员状态",
				active: e.filters.membershipState !== "joined",
				summary: N(Xa).find((t) => t.value === e.filters.membershipState)?.label,
				open: e.visible && e.openFilter === "membershipState",
				"onUpdate:open": n[16] ||= (e) => i("filter", e ? "membershipState" : null)
			}, {
				default: a(() => [b("fieldset", ho, [n[27] ||= b("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (r(!0), P(h, null, o(N(Xa), (t) => (r(), P("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					b("input", {
						type: "radio",
						name: "member-state",
						value: t.value,
						checked: e.filters.membershipState === t.value,
						onChange: (e) => i("membership", t.value)
					}, null, 40, go),
					b("span", null, x(t.label), 1),
					s("membershipState", t.value) === null ? d("", !0) : (r(), P("small", _o, x(s("membershipState", t.value)), 1))
				]))), 128))]), b("div", vo, [b("button", {
					type: "button",
					onClick: n[14] ||= (e) => i("membership", "joined")
				}, "恢复已加入"), b("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[15] ||= (e) => i("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(Y, {
				label: "成员状态",
				onStart: n[17] ||= (e) => i("resize", 4, e),
				onNudge: n[18] ||= (e) => i("nudge", 4, e)
			})]),
			b("th", yo, [n[28] ||= F(" 加入时间 ", -1), l(Y, {
				label: "加入时间",
				onStart: n[19] ||= (e) => i("resize", 5, e),
				onNudge: n[20] ||= (e) => i("nudge", 5, e)
			})]),
			b("th", bo, [n[29] ||= F(" 最近任务 ", -1), l(Y, {
				label: "最近任务",
				onStart: n[21] ||= (e) => i("resize", 6, e),
				onNudge: n[22] ||= (e) => i("nudge", 6, e)
			})]),
			n[30] ||= b("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), So = ["aria-busy"], Co = { class: "ui-col-check" }, wo = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], To = { "data-label": "成员" }, Eo = { class: "tm-cell-stack" }, Do = { class: "tm-cell-primary" }, Oo = ["title"], ko = { class: "tm-cell-sub" }, Ao = { "data-label": "本地账号" }, jo = {
	key: 0,
	class: "tm-cell-stack"
}, Mo = { class: "tm-cell-primary" }, No = ["onClick"], Po = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Fo = {
	key: 0,
	class: "tm-cell-sub"
}, Io = {
	key: 1,
	class: "tm-cell-stack"
}, Lo = { "data-label": "角色" }, Ro = { "data-label": "成员状态" }, zo = { class: "tm-cell-stack" }, Bo = { class: "tm-cell-primary" }, Vo = { class: "tm-cell-sub" }, Ho = { "data-label": "加入时间" }, Uo = { class: "ui-time" }, Wo = { "data-label": "最近任务" }, Go = ["onClick"], Ko = {
	key: 1,
	class: "tm-cell-sub"
}, qo = { "data-label": "操作" }, Jo = { class: "tm-row-actions" }, Yo = [
	"disabled",
	"title",
	"onClick"
], Xo = [
	"disabled",
	"title",
	"onClick"
], Zo = ["onClick"], Qo = ["onClick"], $o = {
	key: 2,
	class: "tm-cell-sub"
}, es = /* @__PURE__ */ n({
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
		"refresh",
		"clear-filters"
	],
	setup(e, { emit: t }) {
		let n = e, { mobileFilters: i, selection: s } = di(n, "全选当前页可调整角色的成员", () => n.loading || !n.selectableCount), c = t, { widths: u, total: f, resize: p, resizeWithKeyboard: m } = J({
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
		function g(e) {
			return `tm-badge--${e}`;
		}
		return (t, n) => (r(), P(h, null, [l(K, C({ breakpoint: 680 }, N(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
			default: a(() => [b("div", {
				ref_key: "mobileFilters",
				ref: i,
				style: { display: "contents" }
			}, null, 512)]),
			_: 1
		}, 16), b("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "成员表格，可横向滚动",
			"aria-busy": e.loading
		}, [b("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: E({ "--ui-table-width": `${N(f)}px` })
		}, [
			n[9] ||= b("caption", { class: "ui-sr-only" }, "工作区已同步成员列表", -1),
			b("colgroup", null, [(r(!0), P(h, null, o(N(u), (e, t) => (r(), P("col", {
				key: t,
				style: E({ width: `${e}px` })
			}, null, 4))), 128))]),
			l(xo, {
				filters: e.filters,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				selection: N(s),
				"mobile-filters": N(i),
				onSelectPage: n[1] ||= (e) => c("select-page", e),
				onLinked: n[2] ||= (e) => c("linked", e),
				onRole: n[3] ||= (e) => c("role", e),
				onMembership: n[4] ||= (e) => c("membership", e),
				onFilter: n[5] ||= (e) => c("filter", e),
				onResize: N(p),
				onNudge: N(m)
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
			b("tbody", null, [(r(!0), P(h, null, o(e.items, (t) => (r(), P("tr", { key: t.id }, [
				b("td", Co, [b("input", {
					type: "checkbox",
					"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
					checked: e.selectedIds.has(t.id),
					disabled: e.loading || !N(be)(t),
					title: N(be)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
					onChange: (e) => c("select", t, e.target.checked)
				}, null, 40, wo)]),
				b("td", To, [b("div", Eo, [b("div", Do, [b("span", { title: t.email || void 0 }, x(t.email || "未返回"), 9, Oo)]), b("div", ko, x(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
				b("td", Ao, [t.account ? (r(), P("div", jo, [b("div", Mo, [b("button", {
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => c("account", t.account.id)
				}, " #" + x(t.account.id), 9, No), t.account.archived ? (r(), P("span", Po, "已归档")) : d("", !0)]), t.account.email && t.account.email !== t.email ? (r(), P("div", Fo, x(t.account.email), 1)) : d("", !0)])) : (r(), P("div", Io, [...n[8] ||= [b("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), b("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
				b("td", Lo, [b("span", { class: v(["tm-badge", g(N(De)(t.role))]) }, x(N(Ee)(t.role)), 3)]),
				b("td", Ro, [b("div", zo, [b("div", Bo, [b("span", { class: v(["tm-badge", g(N(Le)(t.membership_state))]) }, x(N(Ie)(t.membership_state)), 3)]), b("div", Vo, x(t.last_verified_at ? `核验 ${e.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
				b("td", Ho, [b("span", Uo, x(t.joined_at ? e.formatDateTime(t.joined_at) : "未返回"), 1)]),
				b("td", Wo, [t.latest_task?.task_id ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => c("task", t.latest_task.task_id, t.latest_task?.run_id)
				}, " 任务 #" + x(t.latest_task?.task_id), 9, Go)) : (r(), P("span", Ko, "—"))]),
				b("td", qo, [b("div", Jo, [
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: e.loading || !N(be)(t),
						title: N(be)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
						onClick: (e) => c("roles", [t])
					}, " 调整角色 ", 8, Yo),
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!N(xe)(t, e.team?.manager_account.id),
						title: N(xe)(t, e.team?.manager_account.id) || "使用此成员账号退出工作区",
						onClick: (e) => c("leave", [t])
					}, " 退出工作区 ", 8, Xo),
					t.account ? (r(), P("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => c("account", t.account.id)
					}, " 查看本地账号 ", 8, Zo)) : d("", !0),
					t.latest_task?.task_id ? (r(), P("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => c("task", t.latest_task.task_id, t.latest_task?.run_id)
					}, " 查看任务 ", 8, Qo)) : d("", !0),
					N(xe)(t, e.team?.manager_account.id) ? (r(), P("span", $o, x(N(xe)(t, e.team?.manager_account.id)), 1)) : d("", !0)
				])])
			]))), 128)), e.items.length ? d("", !0) : (r(), y(q, {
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
				default: a(() => [!e.loading && !e.error && e.isFiltered ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[6] ||= (e) => c("clear-filters")
				}, " 清除筛选条件 ")) : d("", !0)]),
				_: 1
			}, 8, [
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 4)], 8, So)], 64));
	}
});
// src/api/teams/memberRead.ts
function ts(e, t, n, r = {}) {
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
function ns(e) {
	let { membership_state: t, ...n } = e;
	return t === void 0 ? n : {
		...n,
		membershipState: t
	};
}
// src/features/teams/useTeamMembersList.ts
function rs(e, t) {
	let n = Bn(() => e.visible), r = g({
		page: 1,
		pageSize: 20,
		filters: {
			q: "",
			role: "",
			membershipState: "joined",
			linked: "all"
		}
	}), i = O(!1), a = O(""), o = O([]), s = O(0), c = O({}), l = O(/* @__PURE__ */ new Set()), d = T(() => o.value.filter((e) => l.value.has(e.id))), f = T(() => o.value.filter(be)), p = T(() => f.value.length > 0 && f.value.every((e) => l.value.has(e.id))), m = T(() => !p.value && d.value.length > 0);
	function h() {
		l.value = /* @__PURE__ */ new Set();
	}
	function _(e) {
		l.value = new Set(e ? f.value.map((e) => e.id) : []);
	}
	function v(e, t) {
		if (!be(e)) return;
		let n = new Set(l.value);
		t ? n.add(e.id) : n.delete(e.id), l.value = n;
	}
	let y = null, b = 0;
	function x() {
		b += 1, y?.abort(), y = null;
	}
	let C = Nn(r, W, x), w = T(() => {
		let e = [];
		if (r.filters.q && e.push({
			key: "q",
			label: `关键词：${r.filters.q}`,
			removeLabel: "清除关键词筛选"
		}), r.filters.linked !== "all") {
			let t = Za.find((e) => e.value === r.filters.linked)?.label ?? r.filters.linked;
			e.push({
				key: "linked",
				label: `本地账号：${t}`,
				removeLabel: "清除本地账号筛选"
			});
		}
		if (r.filters.role && e.push({
			key: "role",
			label: `角色：${Ee(r.filters.role)}`,
			removeLabel: "清除角色筛选"
		}), r.filters.membershipState !== "joined") {
			let t = Xa.find((e) => e.value === r.filters.membershipState)?.label ?? Ie(r.filters.membershipState);
			e.push({
				key: "membershipState",
				label: `成员状态：${t}`,
				removeLabel: "恢复默认仅查看已加入"
			});
		}
		return e;
	}), E = T(() => w.value.length > 0);
	function D(e) {
		e === "q" ? V() : (e === "linked" ? r.filters.linked = "all" : e === "role" ? r.filters.role = "" : e === "membershipState" && (r.filters.membershipState = "joined"), r.page = 1, C.scheduleRead());
	}
	function k() {
		I(), r.filters.q = "", r.filters.role = "", r.filters.membershipState = "joined", r.filters.linked = "all", r.page = 1, C.scheduleRead();
	}
	function A(e) {
		r.filters.linked = e, r.page = 1, t.closeFilters(), C.scheduleRead();
	}
	function j(e) {
		r.filters.role = e, r.page = 1, t.closeFilters(), C.scheduleRead();
	}
	function M(e) {
		r.filters.membershipState = e, r.page = 1, t.closeFilters(), C.scheduleRead();
	}
	function N(e) {
		r.filters.q = e, r.page = 1, t.closeRoleModal(), C.scheduleRead();
	}
	let { searchDraft: P, setSearchDraft: F, resetSearchDraft: I, submitSearch: L, flushPendingSearch: R, compositionStart: z, compositionEnd: B } = Pn(() => r.filters.q, N);
	function V() {
		I(), r.filters.q && N("");
	}
	let { setPage: H, setSize: U } = C;
	async function W(t = {}) {
		if (t.silent && i.value || !C.startRead(t.silent) || !n.value) return !1;
		let u = e.teamId;
		if (!u) return !1;
		y?.abort();
		let d = new AbortController();
		y = d;
		let f = ++b;
		t.silent || (h(), i.value = !0), a.value = "";
		let p = {
			pageSize: r.pageSize,
			filters: { ...r.filters }
		}, m = {
			includeFacets: t.includeFacets,
			signal: d.signal
		}, g = () => !d.signal.aborted && f === b && e.teamId === u;
		try {
			let n = await C.readPage((t) => ts(e.api, u, {
				...p,
				page: t
			}, m), g, {
				silent: t.silent,
				clearRows: () => {
					o.value = [];
				}
			});
			if (!n || !g()) return !1;
			let r = n.response;
			return o.value = n.outOfRange ? [] : r.items, n.outOfRange && (a.value = Mn), l.value = new Set(o.value.filter((e) => be(e) && l.value.has(e.id)).map((e) => e.id)), s.value = r.total, r.facets && Object.keys(r.facets).length > 0 && (c.value = ns(r.facets)), !n.outOfRange;
		} catch (e) {
			if (!g()) return !1;
			let n = e instanceof Error ? e.message : "加载工作区成员失败";
			return t.silent || (a.value = n), !1;
		} finally {
			y === d && (y = null), f === b && (i.value = !1);
		}
	}
	return u(() => e.teamId, (e, n) => {
		I(r.filters.q), r.page = 1, t.closeRoleModal(), t.resetRoleTargets(), h(), o.value = [], s.value = 0, c.value = {}, n === void 0 ? W() : C.scheduleRead();
	}, { immediate: !0 }), u(n, (e) => {
		e ? C.scheduleRead(R) : (C.cancel(), x(), i.value = !1, t.closeRoleModal());
	}, { flush: "sync" }), S(() => {
		x();
	}), {
		setSearchDraft: F,
		submitSearch: L,
		compositionStart: z,
		compositionEnd: B,
		query: r,
		searchDraft: P,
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
		activeFilterChips: w,
		isFiltered: E,
		clearSelection: h,
		toggleSelectAllPage: _,
		toggleSelectRow: v,
		removeFilter: D,
		clearAllFilters: k,
		applyLinked: A,
		applyRole: j,
		applyMembershipState: M,
		clearSearch: V,
		handlePageChange: H,
		handleSizeChange: U,
		fetchMembers: W
	};
}
// src/features/teams/TeamMembersTab.vue?vue&type=script&setup=true&lang.ts
var is = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, as = { class: "ui-list-count" }, os = { class: "tm-search-box" }, ss = ["value"], cs = ["disabled"], ls = ["disabled"], us = ["disabled"], ds = {
	key: 0,
	class: "ui-list-bulkbar"
}, fs = { class: "ui-list-bulkbar__count" }, ps = /* @__PURE__ */ n({
	__name: "TeamMembersTab",
	props: {
		api: {},
		teamId: {},
		team: {},
		visible: { type: Boolean },
		callbacks: {}
	},
	emits: ["role-change-accepted", "member-leave-accepted"],
	setup(e, { expose: t, emit: n }) {
		let i = e, o = n, s = O(null), c = O([]), u = O(!1), f = O("roles"), { query: p, searchDraft: h, loading: g, error: _, items: v, total: y, facets: S, selectedIds: C, selectedMembers: w, selectableMembers: T, pageSelected: E, pageIndeterminate: D, activeFilterChips: k, isFiltered: A, clearSelection: j, toggleSelectAllPage: M, toggleSelectRow: F, removeFilter: I, clearAllFilters: L, applyLinked: R, applyRole: z, applyMembershipState: B, clearSearch: V, handlePageChange: H, handleSizeChange: U, fetchMembers: W, submitSearch: G, setSearchDraft: K, compositionStart: q, compositionEnd: J } = rs(i, {
			closeFilters: () => {
				s.value = null;
			},
			closeRoleModal: () => {
				u.value = !1;
			},
			resetRoleTargets: () => {
				c.value = [];
			}
		});
		function Y(e) {
			f.value = "roles", c.value = e.filter(be), u.value = c.value.length > 0;
		}
		function X(e) {
			f.value = "leave", c.value = [...e], u.value = c.value.length > 0;
		}
		function Z(e) {
			j(), f.value === "leave" ? (i.callbacks.notify(`已受理 ${c.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), o("member-leave-accepted", e)) : (i.callbacks.notify(`已受理 ${c.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), o("role-change-accepted", e));
		}
		return t({ refresh: (e) => W(e) }), (t, n) => (r(), P("section", is, [
			l(ne, { filtered: N(A) }, {
				actions: a(() => [
					b("button", {
						type: "button",
						class: "tm-btn",
						disabled: N(g) || !N(w).length,
						onClick: n[5] ||= (e) => Y(N(w))
					}, " 批量调整角色 ", 8, cs),
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: N(g) || !N(w).length,
						onClick: n[6] ||= (e) => X(N(w))
					}, " 批量退出工作区 ", 8, ls),
					b("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: N(g),
						onClick: n[7] ||= (e) => void N(W)()
					}, x(N(g) ? "刷新中…" : "刷新"), 9, us)
				]),
				default: a(() => [
					b("span", as, "共 " + x(N(y).toLocaleString()) + " 名成员", 1),
					b("div", os, [
						n[14] ||= b("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [b("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), b("path", { d: "m10.5 10.5 3 3" })], -1),
						b("input", {
							value: N(h),
							type: "search",
							"aria-label": "搜索工作区成员",
							placeholder: "搜索邮箱 / 显示名 / 本地 ID",
							onInput: n[0] ||= (...e) => N(K) && N(K)(...e),
							onKeydown: n[1] ||= m((...e) => N(G) && N(G)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => N(q) && N(q)(...e),
							onCompositionend: n[3] ||= (...e) => N(J) && N(J)(...e)
						}, null, 40, ss),
						N(h) ? (r(), P("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => N(V) && N(V)(...e)
						}, " × ")) : d("", !0)
					]),
					l(ee, {
						items: N(k),
						onRemove: N(I)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			N(w).length ? (r(), P("div", ds, [b("span", fs, "当前页已选 " + x(N(w).length) + " 名成员，翻页或筛选后清空", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => N(j) && N(j)(...e)
			}, "清空选择")])) : d("", !0),
			l(es, {
				items: N(v),
				team: e.team,
				filters: N(p).filters,
				facets: N(S),
				"selected-ids": N(C),
				visible: e.visible,
				"open-filter": s.value,
				loading: N(g),
				error: N(_),
				"is-filtered": N(A),
				"selectable-count": N(T).length,
				"page-selected": N(E),
				"page-indeterminate": N(D),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: N(M),
				onSelect: N(F),
				onLinked: N(R),
				onRole: N(z),
				onMembership: N(B),
				onFilter: n[9] ||= (e) => s.value = e,
				onRoles: Y,
				onLeave: X,
				onAccount: n[10] ||= (t) => e.callbacks.openAccountDetail(t),
				onTask: n[11] ||= (t, n) => e.callbacks.openTask(t, n),
				onRefresh: n[12] ||= (e) => void N(W)(),
				onClearFilters: N(L)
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
			l(te, {
				page: N(p).page,
				size: N(p).pageSize,
				total: N(y),
				busy: N(g),
				label: "成员列表分页",
				"onUpdate:page": N(H),
				"onUpdate:size": N(U)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			]),
			l(Ja, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				members: c.value,
				open: u.value,
				visible: e.visible,
				action: f.value,
				onClose: n[13] ||= (e) => u.value = !1,
				onAccepted: Z
			}, null, 8, [
				"api",
				"team-id",
				"manager-account-id",
				"members",
				"open",
				"visible",
				"action"
			])
		]));
	}
}), ms = { class: "tm-facts-grid" }, hs = { class: "tm-fact-tile" }, gs = { class: "tm-fact-tile" }, _s = { class: "tm-fact-tile" }, vs = { class: "tm-fact-tile__value" }, ys = { class: "tm-fact-tile" }, bs = { class: "tm-fact-tile__value" }, xs = {
	key: 0,
	class: "tm-badge__dot"
}, Ss = { class: "tm-fact-tile__sub" }, Cs = { class: "tm-seat-meter" }, ws = { class: "tm-seat-meter__head" }, Ts = { class: "tm-seat-meter__foot" }, Es = { class: "tm-seat-meter__foot" }, Ds = /* @__PURE__ */ n({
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
		return (n, i) => (r(), P("div", ms, [
			b("div", hs, [
				i[0] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "已确认成员")], -1),
				b("div", { class: v(["tm-fact-tile__value", { "is-null": e.team.confirmed_member_count === null }]) }, x(N($)(e.team.confirmed_member_count, "待同步")), 3),
				i[1] ||= b("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
			]),
			b("div", gs, [
				i[2] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "待接受邀请")], -1),
				b("div", { class: v(["tm-fact-tile__value", { "is-null": e.team.pending_invite_count === null }]) }, x(N($)(e.team.pending_invite_count, "待同步")), 3),
				i[3] ||= b("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
			]),
			b("div", _s, [
				i[4] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "本系统处理中")], -1),
				b("div", vs, x(N($)(e.team.processing_count, "—")), 1),
				i[5] ||= b("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
			]),
			b("div", ys, [
				i[6] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "同步状态")], -1),
				b("div", bs, [b("span", { class: v(["tm-badge", t(N(Ae)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), P("span", xs)) : d("", !0), F(" " + x(N(ke)(e.team.last_sync_status)), 1)], 2)]),
				b("div", Ss, x(e.team.last_synced_at ? e.callbacks.formatDateTime(e.team.last_synced_at) : "待同步"), 1)
			]),
			b("div", Cs, [
				b("div", ws, [i[7] ||= b("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), e.seatDisplay ? (r(), P("span", {
					key: 0,
					class: v(["tm-badge", t(e.seatDisplay.tone)])
				}, " 加入前核算容量 ", 2)) : d("", !0)]),
				b("div", Ts, [b("span", null, " 已占待预检 / 有效上限 " + x(N($)(N(we)(e.team), "未设置")), 1), i[8] ||= b("span", null, " 可用余量待预检 ", -1)]),
				b("div", Es, [b("span", null, "已购 " + x(N($)(e.team.purchased_seats, "未返回", " 席")), 1), b("span", null, "本地上限 " + x(N($)(e.team.planned_member_limit, "未设置", " 人")), 1)])
			])
		]));
	}
}), Os = {
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, ks = { class: "tm-hero-top" }, As = { class: "tm-hero-title-group" }, js = { class: "tm-hero-heading" }, Ms = { class: "tm-hero-name-row" }, Ns = {
	key: 0,
	class: "tm-cell-sub"
}, Ps = { class: "tm-hero-meta-row" }, Fs = {
	key: 0,
	class: "tm-availability-reason"
}, Is = { class: "tm-hero-meta-row" }, Ls = { class: "tm-mono" }, Rs = { key: 1 }, zs = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Bs = { class: "tm-hero-actions" }, Vs = ["disabled", "title"], Hs = ["disabled", "title"], Us = ["disabled"], Ws = { class: "tm-inline-menu" }, Gs = { class: "tm-inline-menu__panel" }, Ks = ["disabled"], qs = /* @__PURE__ */ n({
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
		return (t, a) => (r(), P("section", Os, [b("div", ks, [b("div", As, [b("div", {
			class: "tm-workspace-avatar tm-workspace-avatar--lg",
			style: E({ "--tm-hue": String(N($e)(e.team.workspace_id)) }),
			"aria-hidden": "true"
		}, x(N(et)(N(Ce)(e.team))), 5), b("div", js, [
			b("div", Ms, [
				b("h2", null, x(N(Ce)(e.team)), 1),
				b("span", { class: v(["tm-badge", i(N(Me)(e.team.availability?.status))]) }, x(N(je)(e.team.availability?.status)), 3),
				e.team.display_name && e.team.name && e.team.display_name !== e.team.name ? (r(), P("span", Ns, " 原名：" + x(e.team.name), 1)) : d("", !0),
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--ghost tm-btn--sm",
					title: "编辑工作区备注别名与本地人数上限",
					onClick: a[0] ||= (e) => n("open-edit")
				}, " 编辑别名与上限 ")
			]),
			b("div", Ps, [N(Ne)(e.team) ? (r(), P("span", Fs, x(N(Ne)(e.team)), 1)) : d("", !0), b("span", null, " 可用性核验：" + x(e.team.availability?.checked_at ? e.callbacks.formatDateTime(e.team.availability.checked_at) : "待核验"), 1)]),
			b("div", Is, [
				b("span", Ls, x(e.team.workspace_id), 1),
				a[10] ||= b("span", null, "·", -1),
				b("span", null, [a[9] ||= F(" 管理母号： ", -1), e.team.manager_account.id ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn",
					onClick: a[1] ||= (t) => e.callbacks.openAccountDetail(e.team.manager_account.id)
				}, x(e.team.manager_account.email || `#${e.team.manager_account.id}`), 1)) : (r(), P("span", Rs, x(e.team.manager_account.email || "—"), 1))]),
				b("span", { class: v(["tm-badge", i(N(De)(e.team.role))]) }, x(N(Ee)(e.team.role)), 3),
				e.team.manager_account.archived ? (r(), P("span", zs, "已归档")) : d("", !0),
				a[11] ||= b("span", null, "·", -1),
				b("span", null, " 权限核验：" + x(e.permissionVerifiedAt ? e.callbacks.formatDateTime(e.permissionVerifiedAt) : "待核验"), 1)
			])
		])]), b("div", Bs, [
			b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: e.joinButtonDisabled,
				title: e.joinButtonTitle,
				onClick: a[2] ||= (t) => n("open-join", e.team)
			}, " 加入账号 ", 8, Vs),
			b("button", {
				type: "button",
				class: "tm-btn",
				disabled: !e.externalInviteAction?.enabled,
				title: e.externalInviteTitle,
				onClick: a[3] ||= (t) => n("open-external-invite", e.team)
			}, " 邀请外部账号 ", 8, Hs),
			b("button", {
				type: "button",
				class: "tm-btn",
				disabled: e.syncDisabled,
				title: "同步工作区成员、邀请与席位",
				onClick: a[4] ||= (e) => n("sync")
			}, x(e.syncing || e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? "同步中…" : "同步"), 9, Us),
			b("details", Ws, [a[12] ||= b("summary", { "aria-label": "工作区更多操作" }, "···", -1), b("div", Gs, [
				b("button", {
					type: "button",
					onClick: a[5] ||= (e) => n("open-tasks")
				}, "查看相关任务"),
				b("button", {
					type: "button",
					onClick: a[6] ||= (e) => n("open-edit")
				}, "设置别名与人数上限"),
				b("button", {
					type: "button",
					onClick: a[7] ||= (e) => n("open-change-manager")
				}, "更换管理母号"),
				b("button", {
					type: "button",
					disabled: e.reverifying || (e.actions ? !e.actions.reverify.enabled : !1),
					onClick: a[8] ||= (e) => n("reverify")
				}, x(e.reverifying ? "权限核验提交中…" : "重新核验权限"), 9, Ks)
			])])
		])]), l(Ds, {
			team: e.team,
			callbacks: e.callbacks,
			"seat-display": e.seatDisplay
		}, null, 8, [
			"team",
			"callbacks",
			"seat-display"
		])]));
	}
}), Js = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ys = { class: "tm-banner__copy" }, Xs = { class: "tm-row-actions" }, Zs = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Qs = { class: "tm-banner__copy" }, $s = { key: 0 }, ec = { key: 1 }, tc = { class: "tm-row-actions" }, nc = ["aria-label"], rc = ["disabled"], ic = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ac = { class: "tm-banner__copy" }, oc = { class: "tm-row-actions" }, sc = ["disabled"], cc = {
	key: 0,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, lc = { class: "tm-banner__copy" }, uc = ["onClick"], dc = {
	key: 0,
	class: "tm-cell-sub"
}, fc = /* @__PURE__ */ n({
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
		return (t, a) => e.placement === "summary" ? (r(), P(h, { key: 0 }, [
			e.error && !e.team ? (r(), P("div", Js, [b("div", Ys, [a[5] ||= b("strong", null, "加载工作区详情失败：", -1), b("span", null, x(e.error), 1)]), b("div", Xs, [b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: a[0] ||= (e) => n("retry")
			}, "重试")])])) : d("", !0),
			e.team && e.team.last_sync_status === "failed" ? (r(), P("div", Zs, [b("div", Qs, [
				a[6] ||= b("strong", null, "最近一次同步失败：", -1),
				b("span", null, x(N(Pe)(e.team)), 1),
				e.team.last_synced_at ? (r(), P("span", $s, " 以下展示历史成员快照（" + x(e.callbacks.formatDateTime(e.team.last_synced_at)) + "）。 ", 1)) : (r(), P("span", ec, "暂无成功同步的成员快照。"))
			]), b("div", tc, [e.team.latest_sync_task?.task_id ? (r(), P("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
				onClick: a[1] ||= (t) => e.callbacks.openTask(e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
			}, " 查看同步任务 #" + x(e.team.latest_sync_task.task_id), 9, nc)) : d("", !0), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.syncDisabled,
				onClick: a[2] ||= (e) => n("sync")
			}, " 立即重新同步 ", 8, rc)])])) : d("", !0),
			e.team && e.showPermissionBanner ? (r(), P("div", ic, [b("div", ac, [a[7] ||= b("strong", null, "管理权限异常：", -1), b("span", null, x(e.permissionBannerMessage), 1)]), b("div", oc, [b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.reverifying || (e.actions ? !e.actions.reverify.enabled : !1),
				onClick: a[3] ||= (e) => n("reverify")
			}, x(e.reverifying ? "核验提交中…" : "重新核验权限"), 9, sc), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: a[4] ||= (e) => n("open-change-manager")
			}, " 更换管理母号 ")])])) : d("", !0)
		], 64)) : (r(), P(h, { key: 1 }, [e.trackedTasks.length ? (r(), P("div", cc, [b("div", lc, [(r(!0), P(h, null, o(e.trackedTasks, (t) => (r(), P("div", {
			key: `${t.receipt.task_id}:${t.receipt.run_id}`,
			class: "tm-row-actions"
		}, [
			b("span", null, x(t.label), 1),
			b("span", { class: v(["tm-badge", i(N(Ue)(t.status))]) }, x(N(He)(t.status)), 3),
			b("button", {
				type: "button",
				class: "tm-link-btn",
				onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
			}, " 查看任务 #" + x(t.receipt.task_id) + " 及逐项结果 ", 9, uc),
			t.progressError ? (r(), P("span", dc, "任务进度暂不可读取，" + x(t.progressError), 1)) : d("", !0)
		]))), 128))])])) : d("", !0)], 64));
	}
});
// src/features/teams/useTeamDetailQuery.ts
function pc(e, t, n) {
	let r = p(null), i = O(!1), a = O(""), o = null, s = 0, c = T(() => r.value?.team ?? null), l = T(() => r.value?.actions ?? null), u = T(() => r.value?.permission_verified_at ?? null), d = T(() => {
		if (!c.value || !l.value) return !1;
		let e = l.value.join.reason_code;
		return e === "team_permission_denied" || e === "team_auth_required";
	}), f = T(() => l.value?.join.reason_code ? Q(l.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), m = T(() => {
		let e = l.value?.join;
		return !e || !e.enabled && e.reason_code !== "team_limit_required";
	}), h = T(() => {
		let e = l.value?.join;
		return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : Q(e.reason_code) : "正在读取工作区操作状态";
	}), g = T(() => l.value?.invite_external), _ = T(() => {
		let e = g.value;
		return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : Q(e.reason_code) : "正在读取外部邀请操作状态";
	}), v = T(() => c.value ? Je(c.value) : null);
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
		joinButtonDisabled: m,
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
function mc(e, t) {
	let { team: n, actions: r, loading: i, fetchDetail: a } = t.query, { closeMenus: o } = t, s = O(!1), c = O(!1), l = O([]), u = /* @__PURE__ */ new Set([
		"success",
		"partial_success",
		"failed",
		"stopped",
		"cancelled",
		"interrupted",
		"deactivated",
		"unsupported"
	]), d = T(() => l.value.some((e) => !u.has(e.status))), f = O(!1), p = null, m = 0, h = T(() => s.value || !n.value || n.value.last_sync_status === "queued" || n.value.last_sync_status === "running" ? !0 : r.value ? !r.value.sync.enabled : !1);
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
		n.value && (o(), e.callbacks.openTasksForTeam(n.value.id, Ce(n.value)));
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
	async function S() {
		let t = l.value.filter((e) => !u.has(e.status));
		if (!t.length) return;
		p?.abort();
		let n = new AbortController();
		p = n;
		let r = e.teamId;
		await Promise.allSettled(t.map(async (t) => {
			try {
				let i = await Z.detail(t.receipt.task_id, n.signal);
				if (n.signal.aborted || r !== e.teamId) return;
				let a = i.task.runs?.find((e) => re(e.id, t.receipt.run_id)), o = re(i.task.last_run_id, t.receipt.run_id), s = a?.status || (o ? i.task.status : null);
				s && (t.status = s), t.progressError = "";
			} catch (i) {
				if (n.signal.aborted || r !== e.teamId) return;
				t.progressError = i instanceof Error ? i.message : "读取任务进度失败";
			}
		})), p === n && (p = null);
	}
	ni({
		visible: t.visible,
		shouldPoll: () => tt(n.value) || d.value || f.value,
		onResume: S,
		onPoll: async () => {
			let n = e.teamId, r = m, o = () => t.visible() && e.teamId === n && m === r;
			if (f.value = !0, await S(), !o() || i.value) return;
			let s = await a({ silent: !0 });
			if (!o()) return;
			let c = e.section !== "members" || !!await t.refreshMembers({ silent: !0 });
			o() && (f.value = !s || !c);
		},
		intervalMs: 3e3
	});
	function C() {
		w(), l.value = [], f.value = !1;
	}
	function w() {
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
		resetTasks: C,
		abortTasks: w
	};
}
// src/features/teams/TeamDetailView.vue?vue&type=script&setup=true&lang.ts
var hc = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, gc = ["disabled"], _c = {
	key: 1,
	class: "tm-hero-card",
	"aria-busy": "true"
}, vc = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, yc = { class: "tm-tabs" }, bc = ["aria-selected"], xc = { class: "tm-tab-count" }, Sc = ["aria-selected"], Cc = { class: "tm-tab-count" }, wc = /* @__PURE__ */ n({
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
		let i = e, a = n, o = O(null), c = O(null), f = O(null), p = Bn(() => i.visible), m = O(0), g = pc(i, () => p.value, (e) => a("team-loaded", e)), { loading: _, error: C, team: w, actions: T, permissionVerifiedAt: E, showPermissionBanner: D, permissionBannerMessage: k, joinButtonDisabled: A, joinButtonTitle: j, externalInviteAction: M, externalInviteTitle: I, seatDisplay: L, fetchDetail: R } = g, z = mc(i, {
			query: g,
			closeMenus: K,
			visible: () => p.value,
			refreshMembers: (e) => c.value?.refresh(e)
		}), { syncing: B, reverifying: V, trackedTasks: H, syncDisabled: U, handleSync: W, handleReverify: G, handleOpenTasks: ee, handleRoleChangeAccepted: te, handleMemberLeaveAccepted: ne } = z;
		function K() {
			let e = o.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function q(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || K();
		}
		function J() {
			w.value && (K(), a("open-edit", w.value));
		}
		function Y() {
			w.value && (K(), a("open-change-manager", w.value));
		}
		function X() {
			R({ silent: !1 }), i.section === "members" ? c.value?.refresh() : f.value?.refresh();
		}
		return u([
			() => i.teamId,
			p,
			m
		], ([e, t], [n]) => {
			e !== n && (g.clearSnapshot(), z.resetTasks(), g.clearError()), t && R();
		}, { immediate: !0 }), s(() => {
			document.addEventListener("click", q);
		}), u(p, (e) => {
			e || (g.abortDetail(), z.abortTasks(), m.value += 1);
		}, { flush: "sync" }), S(() => {
			g.abortDetail(), z.abortTasks(), document.removeEventListener("click", q);
		}), t({
			refresh: (e) => R(e),
			refreshAll: X,
			updateTeamSnapshot: g.updateTeamSnapshot
		}), (t, n) => (r(), P("div", {
			ref_key: "rootRef",
			ref: o,
			class: "tm-root"
		}, [
			b("nav", hc, [b("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: n[0] ||= (e) => a("back")
			}, " ← 返回工作区列表 "), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: N(_),
				onClick: X
			}, x(N(_) ? "刷新中…" : "刷新详情"), 9, gc)]),
			l(fc, {
				placement: "summary",
				team: N(w),
				error: N(C),
				actions: N(T),
				callbacks: e.callbacks,
				"sync-disabled": N(U),
				reverifying: N(V),
				"show-permission-banner": N(D),
				"permission-banner-message": N(k),
				"tracked-tasks": N(H),
				onRetry: n[1] ||= (e) => void N(R)(),
				onSync: n[2] ||= (e) => void N(W)(),
				onReverify: n[3] ||= (e) => void N(G)(),
				onOpenChangeManager: Y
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
			N(w) ? (r(), y(qs, {
				key: 0,
				team: N(w),
				actions: N(T),
				callbacks: e.callbacks,
				"permission-verified-at": N(E),
				"join-button-disabled": N(A),
				"join-button-title": N(j),
				"external-invite-action": N(M),
				"external-invite-title": N(I),
				"sync-disabled": N(U),
				syncing: N(B),
				reverifying: N(V),
				"seat-display": N(L),
				onOpenEdit: J,
				onOpenChangeManager: Y,
				onOpenTasks: N(ee),
				onOpenJoin: n[4] ||= (e) => a("open-join", e),
				onOpenExternalInvite: n[5] ||= (e) => a("open-external-invite", e),
				onSync: n[6] ||= (e) => void N(W)(),
				onReverify: n[7] ||= (e) => void N(G)()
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
			])) : N(_) ? (r(), P("section", _c, [...n[12] ||= [b("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [b("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), b("strong", null, "正在加载工作区详情…")], -1)]])) : d("", !0),
			b("div", vc, [b("div", yc, [b("button", {
				type: "button",
				role: "tab",
				class: v(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: n[8] ||= (e) => a("update:section", "members")
			}, [n[13] ||= b("span", null, "成员", -1), b("span", xc, x(N(w) ? N($)(N(w).confirmed_member_count, "待同步") : "—"), 1)], 10, bc), b("button", {
				type: "button",
				role: "tab",
				class: v(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: n[9] ||= (e) => a("update:section", "invitations")
			}, [n[14] ||= b("span", null, "邀请", -1), b("span", Cc, [N(w) ? (r(), P(h, { key: 0 }, [F(x((N(w).processing_count ?? 0) > 0 ? `${N($)(N(w).pending_invite_count, "待同步")} · 处理中 ${N(w).processing_count}` : N($)(N(w).pending_invite_count, "待同步")), 1)], 64)) : (r(), P(h, { key: 1 }, [F("—")], 64))])], 10, Sc)])]),
			l(fc, {
				placement: "tasks",
				team: N(w),
				error: N(C),
				actions: N(T),
				callbacks: e.callbacks,
				"sync-disabled": N(U),
				reverifying: N(V),
				"show-permission-banner": N(D),
				"permission-banner-message": N(k),
				"tracked-tasks": N(H)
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
			e.section === "members" ? (r(), y(ps, {
				key: 2,
				ref_key: "membersTabRef",
				ref: c,
				api: e.api,
				"team-id": e.teamId,
				team: N(w),
				visible: N(p) && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: N(te),
				onMemberLeaveAccepted: N(ne)
			}, null, 8, [
				"api",
				"team-id",
				"team",
				"visible",
				"callbacks",
				"onRoleChangeAccepted",
				"onMemberLeaveAccepted"
			])) : (r(), y(wa, {
				key: 3,
				ref_key: "invitationsTabRef",
				ref: f,
				api: e.api,
				"team-id": e.teamId,
				visible: N(p) && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: n[10] ||= (e) => void N(R)({ silent: !0 }),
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
}), Tc = ["aria-busy"], Ec = { class: "tm-dialog__head" }, Dc = { class: "tm-dialog__desc" }, Oc = { class: "tm-mono" }, kc = ["disabled"], Ac = { class: "tm-banner tm-banner--info" }, jc = { class: "tm-banner__copy" }, Mc = { class: "tm-field" }, Nc = ["placeholder", "disabled"], Pc = { class: "tm-field__hint" }, Fc = { class: "tm-field" }, Ic = ["disabled"], Lc = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Rc = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, zc = { class: "tm-banner__copy" }, Bc = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Vc = { class: "tm-field__hint" }, Hc = { class: "tm-dialog__foot-right" }, Uc = ["disabled"], Wc = ["disabled"], Gc = /* @__PURE__ */ n({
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
		let n = e, i = t, a = T(() => n.open && n.visible), o = O();
		H(o, () => a.value, () => n.visible);
		let s = O(""), c = O(""), l = O(!1), f = O(""), p = O(!1), m = 0;
		u([() => n.open, () => n.team?.id], () => {
			++m, l.value = !1, f.value = "", p.value = !1;
		}, { flush: "sync" }), S(() => {
			++m;
		});
		let g = T(() => {
			let e = n.team?.purchased_seats;
			return e == null || !Number.isFinite(e) ? "未返回" : `已购 ${e} 席`;
		});
		function _() {
			s.value = n.team?.display_name ?? "", c.value = n.team?.planned_member_limit !== null && n.team?.planned_member_limit !== void 0 ? String(n.team.planned_member_limit) : "", f.value = "", p.value = !1;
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
			f.value = "", p.value = !1;
			let t = s.value.trim();
			if (t.length > 120) {
				f.value = "工作区别名不能超过 120 个字符";
				return;
			}
			let r = v();
			if (!r.ok) {
				f.value = r.message;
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
				if (e instanceof L) {
					if (e.code === "team_revision_conflict" || e.code === "revision_conflict" || e.status === 409) {
						p.value = !0, f.value = "工作区状态已变更（版本冲突），请关闭后刷新最新信息再重新编辑", i("conflict");
						return;
					}
					f.value = e.message || Q(e.code);
				} else f.value = e instanceof Error ? e.message : "保存工作区设置失败";
			} finally {
				o() && (l.value = !1);
			}
		}
		function C() {
			l.value || i("close");
		}
		function E(e) {
			let t = o.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && C();
		}
		return (t, n) => (r(), P("dialog", {
			ref_key: "dialogRef",
			ref: o,
			class: "tm-dialog",
			"aria-labelledby": "teamEditDialogTitle",
			"aria-busy": l.value,
			onCancel: w(C, ["prevent"]),
			onClick: E
		}, [b("div", Ec, [b("div", null, [
			n[3] ||= b("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			n[4] ||= b("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			b("p", Dc, [e.team ? (r(), P(h, { key: 0 }, [
				n[2] ||= F(" 工作区：", -1),
				b("strong", Oc, x(e.team.workspace_id), 1),
				F(" · 远端名称「" + x(e.team.name || "未返回") + "」 ", 1)
			], 64)) : d("", !0)])
		]), b("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: l.value,
			onClick: C
		}, " × ", 8, kc)]), b("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: w(y, ["prevent"])
		}, [
			b("div", Ac, [b("div", jc, [
				b("span", null, [n[5] ||= F(" 当前远端已购席位：", -1), b("strong", null, x(g.value), 1)]),
				n[6] ||= b("span", null, "·", -1),
				n[7] ||= b("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			b("label", Mc, [
				n[8] ||= b("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: l.value
				}, null, 8, Nc), [[k, s.value]]),
				b("span", Pc, " 留空将清除自定义别名，恢复展示远端工作区名称「" + x(e.team?.name || "未返回") + "」。 ", 1)
			]),
			b("label", Fc, [
				n[9] ||= b("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[1] ||= (e) => c.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: l.value
				}, null, 8, Ic), [[k, c.value]]),
				n[10] ||= b("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (r(), P("div", Lc, [...n[11] ||= [b("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : d("", !0),
			f.value ? (r(), P("div", Rc, [b("div", zc, x(f.value), 1)])) : d("", !0),
			b("div", Bc, [b("span", Vc, [e.team ? (r(), P(h, { key: 0 }, [F("当前修订版本 v" + x(e.team.revision), 1)], 64)) : d("", !0)]), b("div", Hc, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: l.value,
				onClick: C
			}, x(p.value ? "关闭并刷新" : "取消"), 9, Uc), b("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: l.value || !e.team
			}, x(l.value ? "保存中…" : "保存修改"), 9, Wc)])])
		], 32)], 40, Tc));
	}
}), Kc = ["aria-busy"], qc = { class: "tm-dialog__head" }, Jc = { class: "tm-dialog__desc" }, Yc = { class: "tm-field" }, Xc = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Zc = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Qc = { class: "tm-banner__copy" }, $c = { class: "tm-dialog__foot" }, el = { class: "tm-dialog__foot-right" }, tl = ["disabled"], nl = /* @__PURE__ */ n({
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
		let n = e, i = t, a = O(), o = T(() => n.open && n.visible);
		H(a, () => o.value, () => n.visible);
		let s = O(""), c = O(!1), l = O(""), f = O(!1), p = 0, m = null;
		function g() {
			++p, m?.abort(), m = null, c.value = !1, l.value = "", f.value = !1;
		}
		u([
			() => n.open,
			() => n.team?.id,
			() => n.visible
		], ([e, t], n) => {
			g(), e && (n?.[0] !== e || n?.[1] !== t) && (s.value = "");
		}, { flush: "sync" }), S(g);
		async function _() {
			let e = n.team;
			if (!o.value || !e || c.value) return;
			let t = s.value.trim();
			if (l.value = "", f.value = !1, t.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(t)) {
				l.value = "请输入有效的邮箱地址", f.value = !0;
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
				l.value = e instanceof Error ? e.message : "外部邀请请求提交失败，请重试", f.value = e instanceof L && e.field === "email";
			} finally {
				u() && (c.value = !1), m === a && (m = null);
			}
		}
		function v() {
			g(), i("close");
		}
		function y(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && v();
		}
		return (t, n) => (r(), P("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog",
			"aria-labelledby": "teamExternalInviteDialogTitle",
			"aria-busy": c.value,
			onCancel: w(v, ["prevent"]),
			onClick: y
		}, [
			b("div", qc, [b("div", null, [
				n[1] ||= b("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				n[2] ||= b("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				b("p", Jc, [e.team ? (r(), P(h, { key: 0 }, [F("邀请加入「" + x(N(Ce)(e.team)) + "」", 1)], 64)) : d("", !0)])
			]), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭外部邀请弹窗",
				onClick: v
			}, "×")]),
			b("form", {
				id: "teamExternalInviteForm",
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: w(_, ["prevent"])
			}, [
				n[5] ||= b("div", { class: "tm-banner tm-banner--info" }, [b("div", { class: "tm-banner__copy" }, " 此邮箱将标记为外部账号，非本系统管理。邀请由对方自行接受。 ")], -1),
				b("label", Yc, [
					n[3] ||= b("span", { class: "tm-field__label" }, "朋友的邮箱", -1),
					A(b("input", {
						"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
						type: "email",
						name: "external-invite-email",
						autocomplete: "email",
						maxlength: "254",
						placeholder: "friend@example.com",
						disabled: c.value,
						"aria-invalid": f.value ? "true" : void 0,
						"aria-describedby": l.value ? "teamExternalInviteError" : "teamExternalInviteHint"
					}, null, 8, Xc), [[k, s.value]]),
					n[4] ||= b("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				l.value ? (r(), P("div", Zc, [b("div", Qc, x(l.value), 1)])) : d("", !0)
			], 32),
			b("div", $c, [n[6] ||= b("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), b("div", el, [b("button", {
				type: "button",
				class: "tm-btn",
				onClick: v
			}, "取消"), b("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: c.value || !e.team
			}, x(c.value ? "提交中…" : "发送邀请"), 9, tl)])])
		], 40, Kc));
	}
}), rl = 20;
function il(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function al(e) {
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
function ol(e) {
	return e === "preparing" ? "正在准备" : He(e);
}
function sl(e) {
	let t = O("preview"), n = O([]), r = O(!1), i = O(""), a = O(""), o = O(null), s = O(null), c = O(!1), l = O(""), u = O(""), d = O(!1), f = O(""), p = O(!1), m = O(""), h = O(""), g = O(null), _ = O(null), v = O(!1), y = O(""), b = { value: 0 }, x = T(() => e.open && e.visible), S = T(() => !e.initialTeam), C = T(() => o.value?.id || a.value || e.target?.targetTeamId || ""), w = T(() => s.value?.counts.eligible_count ?? 0), E = T(() => p.value || d.value || c.value || !o.value || !s.value ? !1 : s.value.capacity.can_submit && w.value > 0), D = T(() => {
		let e = s.value?.capacity;
		return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
	}), k = T(() => {
		let e = s.value?.capacity;
		if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
		let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
		return Math.min(Math.max(0, 100 - D.value), Math.max(0, t));
	}), A = T(() => {
		let e = s.value?.capacity;
		return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
	}), j = T(() => {
		let e = s.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
		return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
	}), M = T(() => {
		let e = s.value?.capacity;
		return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
	}), N = T(() => _.value?.page ?? 1), P = T(() => _.value?.pageSize ?? rl);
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
		canConfirmJoin: E,
		meterOccupiedPercent: D,
		meterAddedPercent: k,
		remainingAfterSubmit: A,
		needsCapacityWait: j,
		meterToneClass: M,
		receiptPage: N,
		receiptPageSize: P,
		receiptTotalPages: T(() => Math.max(1, Math.ceil((_.value?.total ?? g.value?.counts.unique_count ?? 0) / P.value))),
		dialogEpoch: b
	};
}
// src/features/teams/useTeamJoinPreview.ts
function cl(e, t) {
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
			if (il(e) || i.signal.aborted) return;
			c.value = null, u.value = e instanceof L || e instanceof Error ? e.message : "生成加入预览失败";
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
			if (il(e) || l.signal.aborted) return;
			a.value = e instanceof L || e instanceof Error ? e.message : "获取目标 Team 信息失败";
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
			let i = await ve(e.api, {
				page: 1,
				pageSize: 50
			}, t.signal);
			if (t.signal.aborted || !n.value) return;
			r.value = i.items, i.items.length === 1 && (o.value = i.items[0].id, s.value = i.items[0], await b(i.items[0].id));
		} catch (e) {
			if (il(e) || t.signal.aborted) return;
			a.value = e instanceof L || e instanceof Error ? e.message : "加载可选 Team 列表失败";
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
async function ll(e, t, n, r, i) {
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
function ul(e, t) {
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
			let o = await ll(e.api, r, c, {
				page: t,
				pageSize: l.value
			}, f.signal);
			if (f.signal.aborted || !n.value || i.value?.id !== c) return;
			i.value = o.request, a.value = o;
		} catch (e) {
			if (il(e) || f.signal.aborted) return;
			s.value = e instanceof Error ? e.message : "加载回执明细失败";
		} finally {
			d === f && (d = null, o.value = !1);
		}
	}
	return ni({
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
function dl(e, t, n, r) {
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
			if (il(e) || !v()) return;
			u.value = e instanceof L || e instanceof Error ? e.message : "设置本地计划人数上限失败";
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
function fl(e, t, n, r) {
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
			if (e instanceof L) {
				if (e.status === 409 && (e.code === "team_revision_conflict" || e.code === "revision_conflict")) {
					u.value = "工作区状态已变更，已自动重新核算最新席位与名单，请二次确认后提交。", await h(r);
					return;
				}
				if (e.status === 409 && e.code === "team_limit_required") {
					u.value = "需要先配置本地计划人数上限，已重新加载席位核算。", await m(r);
					return;
				}
				l.value = e.message || Q(e.code);
			} else l.value = e instanceof Error ? e.message : "发起加入请求失败";
		} finally {
			_ === s.value && (c.value = !1);
		}
	}
	return { confirmJoin: _ };
}
// src/features/teams/useTeamJoin.ts
function pl(e, t) {
	let n = sl(e), { stage: r, availableTeams: i, teamsLoading: a, teamsError: o, selectedTeamId: s, selectedTeam: c, preview: l, previewLoading: d, previewError: f, inlineLimitInput: p, savingLimit: m, limitError: h, submitting: g, submitError: _, submitNotice: v, receipt: y, receiptItems: b, receiptLoading: x, receiptError: C, isActiveDialog: w, dialogEpoch: T } = n, E = cl(e, n), { runPreview: D, selectAndLoadTeam: O, loadTeamOptions: k, abortTeam: A, abortPreview: j } = E, { loadReceiptPage: M, abortReceipt: N } = ul(e, n), { saveInlinePlannedLimit: P, abortLimit: F } = dl(e, n, t, D), { confirmJoin: I } = fl(e, n, t, {
		...E,
		loadReceiptPage: M
	});
	function L() {
		A(), j(), N(), F();
	}
	function R() {
		T.value++, L(), r.value = "preview", i.value = [], a.value = !1, o.value = "", s.value = "", c.value = null, l.value = null, d.value = !1, f.value = "", p.value = "", m.value = !1, h.value = "", g.value = !1, _.value = "", v.value = "", y.value = null, b.value = null, x.value = !1, C.value = "";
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
	}), S(() => {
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
var ml = {
	key: 0,
	class: "tm-field"
}, hl = ["value", "disabled"], gl = { value: "" }, _l = ["value"], vl = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, yl = { class: "tm-banner__copy" }, bl = /* @__PURE__ */ n({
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
		return (t, i) => e.needsTeamPicker ? (r(), P("div", ml, [
			i[2] ||= b("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
			b("select", {
				value: e.selectedTeamId,
				disabled: e.teamsLoading || e.submitting || e.savingLimit,
				"aria-label": "选择目标 Team",
				onChange: i[0] ||= (e) => n("teamDropdownChange", e)
			}, [b("option", gl, x(e.teamsLoading ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (r(!0), P(h, null, o(e.availableTeams, (t) => (r(), P("option", {
				key: t.id,
				value: t.id
			}, x(t.display_name || t.name || t.workspace_id) + "（" + x(t.workspace_id) + " · 成员 " + x(e.formatNullableCount(t.confirmed_member_count, "待同步")) + "） ", 9, _l))), 128))], 40, hl),
			e.teamsError ? (r(), P("div", vl, [b("div", yl, x(e.teamsError), 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[1] ||= (e) => n("retry")
			}, " 重试 ")])) : d("", !0)
		])) : d("", !0);
	}
}), xl = { class: "tm-field" }, Sl = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Cl = { class: "tm-field__label" }, wl = { class: "tm-field__hint" }, Tl = { class: "tm-preview-grid" }, El = { class: "tm-preview-stat is-highlight" }, Dl = { class: "tm-preview-stat" }, Ol = { class: "tm-preview-stat" }, kl = { class: "tm-preview-stat" }, Al = { class: "tm-preview-stat" }, jl = { class: "tm-preview-stat" }, Ml = { class: "tm-preview-stat" }, Nl = /* @__PURE__ */ n({
	__name: "TeamJoinPreviewSummary",
	props: {
		preview: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		return (t, n) => (r(), P("section", xl, [b("div", Sl, [b("span", Cl, " 本次选定名单拆解（去重共 " + x(e.preview.counts.unique_count) + " 个） ", 1), b("span", wl, " 最近同步：" + x(e.preview.team_last_synced_at ? e.formatDateTime(e.preview.team_last_synced_at) : "尚未同步"), 1)]), b("div", Tl, [
			b("div", El, [n[0] ||= b("span", null, "新加入目标", -1), b("strong", null, x(e.preview.counts.new_count), 1)]),
			b("div", Dl, [n[1] ||= b("span", null, "已有邀请直接续接", -1), b("strong", null, x(e.preview.counts.resume_invite_count), 1)]),
			b("div", Ol, [n[2] ||= b("span", null, "已是成员跳过", -1), b("strong", null, x(e.preview.counts.already_member_count), 1)]),
			b("div", kl, [n[3] ||= b("span", null, "同 Team 执行可复用", -1), b("strong", null, x(e.preview.counts.same_team_active_count), 1)]),
			b("div", Al, [n[4] ||= b("span", null, "已属其他Team跳过", -1), b("strong", null, x(e.preview.counts.another_team_count), 1)]),
			b("div", jl, [n[5] ||= b("span", null, "缺认证材料跳过", -1), b("strong", null, x(e.preview.counts.missing_auth_count), 1)]),
			b("div", Ml, [n[6] ||= b("span", null, "账号不可用或身份变化", -1), b("strong", null, x(e.preview.counts.unavailable_count), 1)])
		])]));
	}
}), Pl = { class: "tm-seat-meter__head" }, Fl = { class: "tm-badge tm-badge--neutral" }, Il = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, Ll = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, Rl = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, zl = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Bl = ["disabled"], Vl = ["disabled"], Hl = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, Ul = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Wl = { class: "tm-banner__copy" }, Gl = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, Kl = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, ql = /* @__PURE__ */ n({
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
		let n = e, i = t, a = T({
			get: () => n.inlineLimitInput,
			set: (e) => i("update:inlineLimitInput", e)
		});
		return (t, n) => (r(), P(h, null, [
			b("section", { class: v(["tm-seat-meter", e.meterToneClass]) }, [
				b("div", Pl, [n[2] ||= b("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), b("span", Fl, " 依据：" + x(e.teamCapacityBasisLabel(e.preview.capacity.basis)), 1)]),
				b("div", Il, [b("div", {
					class: "tm-seat-meter__fill",
					style: E({ width: `${e.meterOccupiedPercent}%` })
				}, null, 4), b("div", {
					class: "tm-seat-meter__fill--added",
					style: E({ width: `${e.meterAddedPercent}%` })
				}, null, 4)]),
				b("div", Ll, [b("span", null, [
					n[3] ||= F(" 已购席位：", -1),
					b("strong", null, x(e.formatNullableCount(e.preview.capacity.purchased_seats, "未返回", " 席")), 1),
					n[4] ||= F(" · 本地计划上限：", -1),
					b("strong", null, x(e.preview.capacity.planned_member_limit !== null && e.preview.capacity.planned_member_limit !== void 0 ? `${e.preview.capacity.planned_member_limit} 人` : "未设置"), 1)
				]), b("span", null, [
					n[5] ||= F(" 当前占用：", -1),
					b("strong", null, x(e.formatNullableCount(e.preview.capacity.occupied_count, "待同步", " 席")), 1),
					n[6] ||= F(" · 本次新增占席：", -1),
					b("strong", null, x(e.formatNullableCount(e.preview.capacity.additional_required, "待同步", " 席")), 1),
					n[7] ||= F(" · 提交后剩余：", -1),
					b("strong", null, x(e.formatNullableCount(e.remainingAfterSubmit, "待同步", " 席")), 1)
				])])
			], 2),
			e.preview.capacity.blocking_reason_code === "team_limit_required" ? (r(), P("div", Rl, [
				n[8] ||= b("div", { class: "tm-banner__copy" }, [b("strong", null, "需先设置本地计划人数上限："), b("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
				b("div", zl, [A(b("input", {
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
				}, null, 8, Bl), [[k, a.value]]), b("button", {
					type: "button",
					class: "tm-btn tm-btn--primary tm-btn--sm",
					disabled: e.savingLimit,
					onClick: n[1] ||= (e) => i("saveInlinePlannedLimit")
				}, x(e.savingLimit ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, Vl)]),
				e.limitError ? (r(), P("span", Hl, x(e.limitError), 1)) : d("", !0)
			])) : !e.preview.capacity.can_submit && e.preview.capacity.blocking_reason_code ? (r(), P("div", Ul, [b("div", Wl, x(e.teamReasonLabel(e.preview.capacity.blocking_reason_code)), 1)])) : d("", !0),
			e.needsCapacityWait ? (r(), P("div", Gl, [...n[9] ||= [b("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : d("", !0),
			e.preview.requires_sync ? (r(), P("div", Kl, [...n[10] ||= [b("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : d("", !0)
		], 64));
	}
}), Jl = { class: "tm-preview-grid" }, Yl = { class: "tm-preview-stat" }, Xl = { class: "tm-preview-stat is-highlight" }, Zl = { class: "tm-preview-stat" }, Ql = { class: "tm-preview-stat" }, $l = { class: "tm-preview-stat" }, eu = ["disabled"], tu = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, nu = { class: "tm-banner__copy" }, ru = ["aria-busy"], iu = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, au = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, ou = { class: "tm-cell-primary" }, su = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, cu = { class: "tm-cell-sub" }, lu = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, uu = ["onClick"], du = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, fu = ["disabled"], pu = { class: "tm-field__hint tm-tabular" }, mu = ["disabled"], hu = /* @__PURE__ */ n({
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
		return (t, i) => (r(), P(h, null, [
			b("div", Jl, [
				b("div", Yl, [i[3] ||= b("span", null, "待处理", -1), b("strong", null, x(e.receipt.counts.pending_count), 1)]),
				b("div", Xl, [i[4] ||= b("span", null, "已受理（含复用）", -1), b("strong", null, x(e.receipt.counts.accepted_count), 1)]),
				b("div", Zl, [i[5] ||= b("span", null, "复用进行中", -1), b("strong", null, x(e.receipt.counts.reused_count), 1)]),
				b("div", Ql, [i[6] ||= b("span", null, "跳过", -1), b("strong", null, x(e.receipt.counts.skipped_count), 1)]),
				b("div", $l, [i[7] ||= b("span", null, "受理失败", -1), b("strong", null, x(e.receipt.counts.failed_count), 1)])
			]),
			b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.receiptLoading,
				onClick: i[0] ||= (t) => n("loadReceiptPage", e.receiptPage)
			}, x(e.receiptLoading ? "正在刷新回执…" : "刷新回执"), 9, eu),
			e.receiptError ? (r(), P("div", tu, [b("div", nu, x(e.receiptError), 1)])) : d("", !0),
			b("div", {
				class: "tm-candidate-list",
				style: { "max-height": "280px" },
				"aria-busy": e.receiptLoading
			}, [e.receiptItems?.items.length ? d("", !0) : (r(), P("div", iu, " 当前页暂无明细条目。 ")), (r(!0), P(h, null, o(e.receiptItems?.items ?? [], (t) => (r(), P("div", {
				key: t.ordinal,
				class: "tm-candidate-row"
			}, [b("div", au, [b("div", ou, [i[8] ||= b("span", null, "目标账号", -1), b("span", su, x(t.account_id ? `#${t.account_id}` : `目标 ${t.ordinal + 1}`), 1)]), b("div", cu, x(t.message || (t.reason_code ? e.teamReasonLabel(t.reason_code) : "等待后台处理")), 1)]), b("div", lu, [b("span", { class: v(["tm-badge", `tm-badge--${e.receiptOutcomeBadge(t.acceptance_status).tone}`]) }, x(e.receiptOutcomeBadge(t.acceptance_status).label), 3), t.task_id ? (r(), P("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				onClick: (e) => n("openTask", t.task_id, t.run_id)
			}, " 查看任务 ", 8, uu)) : d("", !0)])]))), 128))], 8, ru),
			e.receiptTotalPages > 1 ? (r(), P("div", du, [
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage <= 1 || e.receiptLoading,
					onClick: i[1] ||= (t) => n("loadReceiptPage", e.receiptPage - 1)
				}, " 上一页 ", 8, fu),
				b("span", pu, " 第 " + x(e.receiptPage) + " / " + x(e.receiptTotalPages) + " 页（共 " + x(e.receiptItems?.total ?? e.receipt.counts.unique_count) + " 条） ", 1),
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage >= e.receiptTotalPages || e.receiptLoading,
					onClick: i[2] ||= (t) => n("loadReceiptPage", e.receiptPage + 1)
				}, " 下一页 ", 8, mu)
			])) : d("", !0)
		], 64));
	}
}), gu = ["aria-busy"], _u = { class: "tm-dialog__head" }, vu = { class: "tm-dialog__kicker" }, yu = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, bu = { class: "tm-mono" }, xu = { class: "tm-dialog__desc" }, Su = { class: "tm-mono" }, Cu = ["disabled"], wu = {
	key: 0,
	class: "tm-dialog__body"
}, Tu = {
	key: 0,
	class: "tm-banner tm-banner--info",
	role: "status"
}, Eu = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Du = { class: "tm-banner__copy" }, Ou = {
	key: 3,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, ku = { class: "tm-banner__copy" }, Au = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ju = { class: "tm-banner__copy" }, Mu = {
	key: 1,
	class: "tm-dialog__body"
}, Nu = { class: "tm-dialog__foot" }, Pu = { class: "tm-dialog__foot-right" }, Fu = ["disabled"], Iu = ["disabled"], Lu = { class: "tm-field__hint" }, Ru = { class: "tm-dialog__foot-right" }, zu = /* @__PURE__ */ n({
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
		let n = e, i = t, a = O();
		H(a, () => n.open && n.visible, () => n.visible);
		let { stage: o, availableTeams: s, teamsLoading: c, teamsError: u, selectedTeamId: f, selectedTeam: p, preview: m, previewLoading: g, previewError: _, inlineLimitInput: y, savingLimit: S, limitError: C, submitting: T, submitError: E, submitNotice: D, receipt: k, receiptItems: A, receiptLoading: j, receiptError: M, needsTeamPicker: I, effectiveTeamId: L, canConfirmJoin: R, meterOccupiedPercent: z, meterAddedPercent: B, remainingAfterSubmit: V, needsCapacityWait: U, meterToneClass: W, receiptPage: G, receiptTotalPages: ee, onTeamDropdownChange: te, selectAndLoadTeam: ne, loadTeamOptions: K, runPreview: q, saveInlinePlannedLimit: J, confirmJoin: Y, loadReceiptPage: X, requestClose: Z } = pl(n, i);
		function re(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Z();
		}
		return (t, n) => (r(), P("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": N(T) || N(S) || N(g) || N(j),
			onCancel: n[9] ||= w((...e) => N(Z) && N(Z)(...e), ["prevent"]),
			onClick: re
		}, [
			b("div", _u, [b("div", null, [
				b("p", vu, x(N(o) === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				b("h3", yu, [F(x(N(o) === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), N(o) === "receipt" && N(k) ? (r(), P(h, { key: 0 }, [b("span", bu, "#" + x(N(k).id), 1), b("span", {
					class: v(["tm-badge", `tm-badge--${N(Ue)(N(k).status)}`]),
					role: "status"
				}, x(N(ol)(N(k).status)), 3)], 64)) : d("", !0)]),
				b("p", xu, [N(p) ? (r(), P(h, { key: 0 }, [
					n[10] ||= F(" 目标工作区：", -1),
					b("strong", null, x(N(p).display_name || N(p).name || N(p).workspace_id), 1),
					n[11] ||= F(" （", -1),
					b("span", Su, x(N(p).workspace_id), 1),
					n[12] ||= F("） ", -1)
				], 64)) : (r(), P(h, { key: 1 }, [F(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: N(T) || N(S),
				onClick: n[0] ||= (...e) => N(Z) && N(Z)(...e)
			}, " × ", 8, Cu)]),
			N(o) === "preview" ? (r(), P("div", wu, [
				l(bl, {
					"needs-team-picker": N(I),
					"selected-team-id": N(f),
					"teams-loading": N(c),
					submitting: N(T),
					"saving-limit": N(S),
					"available-teams": N(s),
					"teams-error": N(u),
					"format-nullable-count": N($),
					onTeamDropdownChange: N(te),
					onRetry: n[1] ||= (t) => e.target?.targetTeamId ? N(ne)(e.target.targetTeamId) : N(K)()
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
				N(g) ? (r(), P("div", Tu, [...n[13] ||= [b("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : d("", !0),
				N(_) ? (r(), P("div", Eu, [b("div", Du, x(N(_)), 1), N(L) ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[2] ||= (e) => N(q)(N(L))
				}, " 重新核算 ")) : d("", !0)])) : d("", !0),
				N(m) ? (r(), P(h, { key: 2 }, [l(Nl, {
					preview: N(m),
					"format-date-time": e.formatDateTime
				}, null, 8, ["preview", "format-date-time"]), l(ql, {
					preview: N(m),
					"meter-tone-class": N(W),
					"meter-occupied-percent": N(z),
					"meter-added-percent": N(B),
					"remaining-after-submit": N(V),
					"needs-capacity-wait": N(U),
					"inline-limit-input": N(y),
					"saving-limit": N(S),
					"limit-error": N(C),
					"format-nullable-count": N($),
					"team-capacity-basis-label": N(qe),
					"team-reason-label": N(Q),
					"onUpdate:inlineLimitInput": n[3] ||= (e) => y.value = e,
					onSaveInlinePlannedLimit: N(J)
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
				])], 64)) : d("", !0),
				N(D) ? (r(), P("div", Ou, [b("div", ku, x(N(D)), 1)])) : d("", !0),
				N(E) ? (r(), P("div", Au, [b("div", ju, x(N(E)), 1)])) : d("", !0)
			])) : N(k) ? (r(), P("div", Mu, [l(hu, {
				receipt: N(k),
				"receipt-items": N(A),
				"receipt-loading": N(j),
				"receipt-error": N(M),
				"receipt-page": N(G),
				"receipt-total-pages": N(ee),
				"receipt-outcome-badge": N(al),
				"team-reason-label": N(Q),
				onLoadReceiptPage: N(X),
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
			])])) : d("", !0),
			b("div", Nu, [N(o) === "preview" ? (r(), P(h, { key: 0 }, [n[14] ||= b("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), b("div", Pu, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: N(T) || N(S),
				onClick: n[5] ||= (...e) => N(Z) && N(Z)(...e)
			}, " 取消 ", 8, Fu), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !N(R),
				onClick: n[6] ||= (...e) => N(Y) && N(Y)(...e)
			}, x(N(T) ? "正在受理…" : "确认发起加入"), 9, Iu)])], 64)) : (r(), P(h, { key: 1 }, [b("span", Lu, " 共请求 " + x(N(k)?.counts.requested_count ?? 0) + " 个目标账号 ", 1), b("div", Ru, [N(L) ? (r(), P("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: n[7] ||= (e) => i("openTeamDetail", N(L))
			}, " 进入 Team 邀请列表追踪 ")) : d("", !0), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: n[8] ||= (...e) => N(Z) && N(Z)(...e)
			}, " 完成并关闭 ")])], 64))])
		], 40, gu));
	}
});
// src/features/teams/useTeamsList.ts
function Bu(e, t) {
	let n = Bn(() => e.visible), r = g({
		page: 1,
		pageSize: 20,
		filters: {
			q: "",
			role: "",
			lastSyncStatus: ""
		}
	}), i = O(!1), a = O(""), o = O([]), c = O(0), l = O({}), d = O(/* @__PURE__ */ new Set()), f = null, p = 0;
	function m() {
		p += 1, f?.abort(), f = null;
	}
	let h = Nn(r, H, m), _ = T(() => o.value.length > 0 && o.value.every((e) => d.value.has(e.id))), v = T(() => !_.value && o.value.some((e) => d.value.has(e.id)));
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
	let C = T(() => {
		let e = [];
		return r.filters.q && e.push({
			key: "q",
			label: `关键词：${r.filters.q}`,
			removeLabel: "清除关键词筛选"
		}), r.filters.role && e.push({
			key: "role",
			label: `母号角色：${Ee(r.filters.role)}`,
			removeLabel: "清除母号角色筛选"
		}), r.filters.lastSyncStatus && e.push({
			key: "lastSyncStatus",
			label: `同步状态：${ke(r.filters.lastSyncStatus)}`,
			removeLabel: "清除同步状态筛选"
		}), e;
	}), w = T(() => C.value.length > 0);
	function E(e) {
		e === "q" ? L() : (e === "role" ? r.filters.role = "" : e === "lastSyncStatus" && (r.filters.lastSyncStatus = ""), r.page = 1, h.scheduleRead());
	}
	function D() {
		M(), r.filters.q = "", r.filters.role = "", r.filters.lastSyncStatus = "", r.page = 1, h.scheduleRead();
	}
	function k(e) {
		r.filters.q = e, r.page = 1, h.scheduleRead();
	}
	let { searchDraft: A, setSearchDraft: j, resetSearchDraft: M, submitSearch: N, flushPendingSearch: P, compositionStart: F, compositionEnd: I } = Pn(() => r.filters.q, k);
	function L() {
		M(), r.filters.q && k("");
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
			let n = await h.readPage((t) => _e(e.api, {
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
			o.value = n.outOfRange ? [] : r.items, n.outOfRange && (a.value = Mn), c.value = r.total, t.onResult(o.value), r.facets && Object.keys(r.facets).length > 0 && (l.value = r.facets);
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
	return ni({
		visible: () => e.visible,
		shouldPoll: () => o.value.some(tt),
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
	}, { flush: "sync" }), S(() => {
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
		pageSelected: _,
		pageIndeterminate: v,
		activeFilterChips: C,
		isFiltered: w,
		toggleSelectAllPage: y,
		toggleSelectRow: b,
		clearSelection: x,
		removeFilter: E,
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
function Vu(e, t) {
	let n = O(!1), r = O(/* @__PURE__ */ new Set());
	async function i(n) {
		if (r.value.has(n.id)) return;
		let i = new Set(r.value);
		i.add(n.id), r.value = i;
		try {
			let r = await e.api.syncTeam(n.id);
			e.callbacks.notify(r.reused ? `工作区「${Ce(n)}」已有进行中的同步任务` : `已启动工作区「${Ce(n)}」同步`), await t.fetchList({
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
var Hu = {
	scope: "col",
	class: "ui-col-check"
}, Uu = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], Wu = { scope: "col" }, Gu = { scope: "col" }, Ku = { class: "list-filter-options" }, qu = { class: "list-filter-option" }, Ju = ["checked"], Yu = [
	"value",
	"checked",
	"onChange"
], Xu = { key: 0 }, Zu = { class: "list-filter-actions" }, Qu = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, $u = {
	scope: "col",
	title: "远端待接受的邀请数"
}, ed = { scope: "col" }, td = { scope: "col" }, nd = { scope: "col" }, rd = { class: "list-filter-options" }, id = { class: "list-filter-option" }, ad = ["checked"], od = [
	"value",
	"checked",
	"onChange"
], sd = { key: 0 }, cd = { class: "list-filter-actions" }, ld = /* @__PURE__ */ n({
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
		return (t, n) => (r(), P("thead", null, [b("tr", null, [
			b("th", Hu, [e.mobileFilters ? d("", !0) : (r(), P("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, Uu))]),
			b("th", Wu, [n[23] ||= F(" 工作区 ", -1), l(Y, {
				label: "工作区",
				onStart: n[1] ||= (e) => i("resize", 1, e),
				onNudge: n[2] ||= (e) => i("nudge", 1, e)
			})]),
			b("th", Gu, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "管理母号",
				active: !!e.filters.role,
				summary: e.filters.role ? N(Ee)(e.filters.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[6] ||= (e) => i("filter", e ? "role" : null)
			}, {
				default: a(() => [b("fieldset", Ku, [
					n[25] ||= b("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
					b("label", qu, [b("input", {
						type: "radio",
						name: "team-role",
						value: "",
						checked: !e.filters.role,
						onChange: n[3] ||= (e) => i("role", "")
					}, null, 40, Ju), n[24] ||= b("span", null, "全部角色", -1)]),
					(r(), P(h, null, o(s, (t) => b("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						b("input", {
							type: "radio",
							name: "team-role",
							value: t.value,
							checked: e.filters.role === t.value,
							onChange: (e) => i("role", t.value)
						}, null, 40, Yu),
						b("span", null, x(t.label), 1),
						u("role", t.value) === null ? d("", !0) : (r(), P("small", Xu, x(u("role", t.value)), 1))
					])), 64))
				]), b("div", Zu, [b("button", {
					type: "button",
					onClick: n[4] ||= (e) => i("role", "")
				}, "清除"), b("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[5] ||= (e) => i("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(Y, {
				label: "管理母号",
				onStart: n[7] ||= (e) => i("resize", 2, e),
				onNudge: n[8] ||= (e) => i("nudge", 2, e)
			})]),
			b("th", Qu, [n[26] ||= F(" 已确认 ", -1), l(Y, {
				label: "已确认成员",
				onStart: n[9] ||= (e) => i("resize", 3, e),
				onNudge: n[10] ||= (e) => i("nudge", 3, e)
			})]),
			b("th", $u, [n[27] ||= F(" 待接受 ", -1), l(Y, {
				label: "待接受邀请",
				onStart: n[11] ||= (e) => i("resize", 4, e),
				onNudge: n[12] ||= (e) => i("nudge", 4, e)
			})]),
			b("th", ed, [n[28] ||= F(" 处理中 ", -1), l(Y, {
				label: "处理中",
				onStart: n[13] ||= (e) => i("resize", 5, e),
				onNudge: n[14] ||= (e) => i("nudge", 5, e)
			})]),
			b("th", td, [n[29] ||= F(" 席位 / 上限 ", -1), l(Y, {
				label: "席位 / 上限",
				onStart: n[15] ||= (e) => i("resize", 6, e),
				onNudge: n[16] ||= (e) => i("nudge", 6, e)
			})]),
			b("th", nd, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "最近同步",
				active: !!e.filters.lastSyncStatus,
				summary: e.filters.lastSyncStatus ? N(ke)(e.filters.lastSyncStatus) : "",
				open: e.visible && e.openFilter === "lastSyncStatus",
				"onUpdate:open": n[20] ||= (e) => i("filter", e ? "lastSyncStatus" : null)
			}, {
				default: a(() => [b("fieldset", rd, [
					n[31] ||= b("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
					b("label", id, [b("input", {
						type: "radio",
						name: "team-sync",
						value: "",
						checked: !e.filters.lastSyncStatus,
						onChange: n[17] ||= (e) => i("sync-status", "")
					}, null, 40, ad), n[30] ||= b("span", null, "全部同步状态", -1)]),
					(r(), P(h, null, o(c, (t) => b("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						b("input", {
							type: "radio",
							name: "team-sync",
							value: t.value,
							checked: e.filters.lastSyncStatus === t.value,
							onChange: (e) => i("sync-status", t.value)
						}, null, 40, od),
						b("span", null, x(t.label), 1),
						u("lastSyncStatus", t.value) === null ? d("", !0) : (r(), P("small", sd, x(u("lastSyncStatus", t.value)), 1))
					])), 64))
				]), b("div", cd, [b("button", {
					type: "button",
					onClick: n[18] ||= (e) => i("sync-status", "")
				}, "清除"), b("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[19] ||= (e) => i("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])], 8, ["to", "disabled"])), l(Y, {
				label: "最近同步",
				onStart: n[21] ||= (e) => i("resize", 7, e),
				onNudge: n[22] ||= (e) => i("nudge", 7, e)
			})]),
			n[32] ||= b("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), ud = { class: "ui-col-check" }, dd = ["aria-label", "checked"], fd = { "data-label": "工作区" }, pd = { class: "tm-workspace-identity" }, md = { class: "tm-workspace-copy" }, hd = { class: "tm-workspace-title-row" }, gd = ["title"], _d = { class: "tm-workspace-sub" }, vd = ["title"], yd = { class: "tm-workspace-sub" }, bd = ["aria-label"], xd = { "data-label": "管理母号" }, Sd = { class: "tm-cell-stack" }, Cd = { class: "tm-cell-primary" }, wd = ["title"], Td = { key: 1 }, Ed = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, Dd = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Od = { "data-label": "已确认成员" }, kd = { class: "tm-metric-cell" }, Ad = { "data-label": "待接受邀请" }, jd = { class: "tm-metric-cell" }, Md = { "data-label": "处理中" }, Nd = { class: "tm-metric-cell" }, Pd = { "data-label": "席位 / 上限" }, Fd = { class: "tm-cell-stack" }, Id = { class: "tm-cell-primary" }, Ld = { class: "tm-cell-sub" }, Rd = { "data-label": "最近同步" }, zd = { class: "tm-cell-stack" }, Bd = { class: "tm-cell-primary" }, Vd = {
	key: 0,
	class: "tm-badge__dot"
}, Hd = { class: "tm-cell-sub tm-tabular" }, Ud = { "data-label": "操作" }, Wd = { class: "tm-row-actions" }, Gd = ["disabled"], Kd = ["data-team-more"], qd = /* @__PURE__ */ n({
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
		return (t, o) => (r(), P("tr", { class: v({ "is-selected": e.selected }) }, [
			b("td", ud, [b("input", {
				type: "checkbox",
				"aria-label": `选择工作区 ${N(Ce)(e.team)}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.team.id, t.target.checked)
			}, null, 40, dd)]),
			b("td", fd, [b("div", pd, [b("div", {
				class: "tm-workspace-avatar",
				style: E({ "--tm-hue": String(N($e)(e.team.workspace_id)) }),
				"aria-hidden": "true"
			}, x(N(et)(N(Ce)(e.team))), 5), b("div", md, [
				b("div", hd, [b("button", {
					type: "button",
					class: "tm-workspace-name-btn",
					title: N(Ce)(e.team),
					onClick: o[1] ||= (t) => n("open-detail", e.team.id, "members")
				}, x(N(Ce)(e.team)), 9, gd)]),
				b("div", _d, [b("span", {
					class: "tm-mono",
					title: e.team.workspace_id
				}, x(e.team.workspace_id), 9, vd)]),
				b("div", yd, [b("span", { class: v(["tm-badge", i(N(Me)(e.team.availability?.status))]) }, x(N(je)(e.team.availability?.status)), 3)]),
				e.team.last_sync_status === "failed" || N(Ne)(e.team) ? (r(), P("div", {
					key: 0,
					class: v(["tm-cell-sub tm-availability-reason", { "is-danger": e.team.last_sync_status === "failed" }])
				}, x(e.team.last_sync_status === "failed" ? N(Pe)(e.team) : N(Ne)(e.team)), 3)) : d("", !0),
				e.team.latest_sync_task?.task_id ? (r(), P("button", {
					key: 1,
					type: "button",
					class: "tm-link-btn tm-tabular",
					"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
					onClick: o[2] ||= (t) => n("task", e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
				}, " 同步任务 #" + x(e.team.latest_sync_task.task_id), 9, bd)) : d("", !0)
			])])]),
			b("td", xd, [b("div", Sd, [b("div", Cd, [e.team.manager_account.id ? (r(), P("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn",
				title: e.team.manager_account.email || void 0,
				onClick: o[3] ||= (t) => n("account", e.team.manager_account.id)
			}, x(e.team.manager_account.email || `#${e.team.manager_account.id}`), 9, wd)) : (r(), P("span", Td, x(e.team.manager_account.email || "—"), 1))]), b("div", Ed, [b("span", { class: v(["tm-badge", i(N(De)(e.team.role))]) }, x(N(Ee)(e.team.role)), 3), e.team.manager_account.archived ? (r(), P("span", Dd, "已归档")) : d("", !0)])])]),
			b("td", Od, [b("div", kd, [b("span", { class: v(["tm-metric-val", { "is-null": e.team.confirmed_member_count === null }]) }, x(N($)(e.team.confirmed_member_count, "待同步")), 3)])]),
			b("td", Ad, [b("div", jd, [b("span", { class: v(["tm-metric-val", { "is-null": e.team.pending_invite_count === null }]) }, x(N($)(e.team.pending_invite_count, "待同步")), 3)])]),
			b("td", Md, [b("div", Nd, [b("span", { class: v(["tm-metric-val", { "is-processing": (e.team.processing_count ?? 0) > 0 }]) }, x(N($)(e.team.processing_count, "—")), 3)])]),
			b("td", Pd, [b("div", Fd, [b("div", Id, [b("span", null, x(N(Je)(e.team).primary), 1)]), b("div", Ld, [b("span", { class: v(["tm-badge", i(N(Je)(e.team).tone)]) }, x(N(Je)(e.team).secondary), 3)])])]),
			b("td", Rd, [b("div", zd, [b("div", Bd, [b("span", { class: v(["tm-badge", i(N(Ae)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), P("span", Vd)) : d("", !0), F(" " + x(N(ke)(e.team.last_sync_status)), 1)], 2)]), b("div", Hd, x(e.team.last_synced_at ? e.formatDateTime(e.team.last_synced_at) : "暂无成功快照"), 1)])]),
			b("td", Ud, [b("div", Wd, [
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: o[4] ||= (t) => n("open-detail", e.team.id, "members")
				}, " 查看 "),
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					title: "选择账号批量邀请并自动加入",
					onClick: o[5] ||= (t) => n("open-join", e.team)
				}, " 拉人 "),
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.syncing || e.team.last_sync_status === "queued" || e.team.last_sync_status === "running",
					onClick: o[6] ||= (t) => n("sync", e.team)
				}, x(e.syncing ? "同步中" : "同步"), 9, Gd),
				l(N(ie), {
					open: e.visible && e.openActionId === e.team.id,
					modal: !1,
					"onUpdate:open": o[12] ||= (t) => n("menu", t ? e.team.id : null)
				}, {
					default: a(() => [l(N(oe), { "as-child": "" }, {
						default: a(() => [b("button", {
							type: "button",
							class: "tm-inline-menu-trigger",
							"data-team-more": e.team.id,
							"aria-label": "更多操作"
						}, "···", 8, Kd)]),
						_: 1
					}), l(N(se), null, {
						default: a(() => [l(N(ae), {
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
								b("button", {
									type: "button",
									onClick: o[7] ||= (t) => n("tasks", e.team)
								}, " 查看相关任务 "),
								b("button", {
									type: "button",
									onClick: o[8] ||= (t) => n("edit", e.team)
								}, " 设置别名与上限 "),
								b("button", {
									type: "button",
									onClick: o[9] ||= (t) => n("change-manager", e.team)
								}, " 更换管理母号 "),
								b("button", {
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
}), Jd = ["aria-busy"], Yd = /* @__PURE__ */ n({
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
		let n = e, { mobileFilters: i, selection: s } = di(n, "全选当前页工作区", () => !n.items.length), c = t, { widths: u, total: f, resize: p, resizeWithKeyboard: m } = J({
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
		return (t, n) => (r(), P(h, null, [l(K, C({ breakpoint: 680 }, N(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
			default: a(() => [b("div", {
				ref_key: "mobileFilters",
				ref: i,
				style: { display: "contents" }
			}, null, 512)]),
			_: 1
		}, 16), b("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "Team 工作区表格，可横向滚动",
			"aria-busy": e.loading,
			onScroll: n[19] ||= (e) => c("close-menu")
		}, [b("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: E({ "--ui-table-width": `${N(f)}px` })
		}, [
			n[20] ||= b("caption", { class: "ui-sr-only" }, "已绑定的 ChatGPT Team 工作区列表", -1),
			b("colgroup", null, [(r(!0), P(h, null, o(N(u), (e, t) => (r(), P("col", {
				key: t,
				style: E({ width: `${e}px` })
			}, null, 4))), 128))]),
			l(ld, {
				filters: e.filters,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				selection: N(s),
				"mobile-filters": N(i),
				onSelectPage: n[1] ||= (e) => c("select-page", e),
				onRole: n[2] ||= (e) => c("role", e),
				onSyncStatus: n[3] ||= (e) => c("sync-status", e),
				onFilter: n[4] ||= (e) => c("filter", e),
				onResize: N(p),
				onNudge: N(m)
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
			b("tbody", null, [(r(!0), P(h, null, o(e.items, (t) => (r(), y(qd, {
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
			]))), 128)), e.items.length ? d("", !0) : (r(), y(q, {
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
				default: a(() => [!e.loading && !e.error && !e.isFiltered ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--primary",
					onClick: n[16] ||= (e) => c("open-bind")
				}, " 绑定已有 Team ")) : !e.loading && !e.error && e.isFiltered ? (r(), P("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[17] ||= (e) => c("clear-filters")
				}, " 清除筛选条件 ")) : d("", !0)]),
				_: 1
			}, 8, [
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 4)], 40, Jd)], 64));
	}
}), Xd = ["aria-busy"], Zd = { class: "tm-dialog__head" }, Qd = ["disabled"], $d = {
	key: 0,
	class: "tm-cell-stack"
}, ef = { class: "tm-field__hint tm-mono" }, tf = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, nf = { class: "tm-banner__copy" }, rf = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, af = { class: "tm-dialog__foot-right" }, of = ["disabled"], sf = ["disabled"], cf = /* @__PURE__ */ n({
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
		let n = e, i = t, a = O(), o = T(() => n.open && n.visible);
		H(a, () => o.value, () => n.visible);
		let s = O(!1), c = O(""), l = O(!1), f = 0, p = null;
		function m() {
			f += 1, p?.abort(), p = null, s.value = !1, c.value = "", l.value = !1;
		}
		u([
			() => n.open,
			() => n.team?.id,
			() => n.visible
		], m, { flush: "sync" }), S(m);
		function h() {
			s.value || (m(), i("close"));
		}
		async function g() {
			let e = n.team;
			if (!o.value || !e || s.value || l.value) return;
			let t = f, r = new AbortController();
			p = r, s.value = !0, c.value = "";
			let a = () => f === t && o.value && n.team?.id === e.id && !r.signal.aborted;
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
		return (t, n) => (r(), P("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog",
			"aria-labelledby": "teamDeleteTitle",
			"aria-describedby": "teamDeleteScope",
			"aria-busy": s.value,
			onCancel: w(h, ["prevent"]),
			onClick: _
		}, [b("div", Zd, [n[0] ||= b("div", null, [b("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), b("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), b("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: s.value,
			onClick: h
		}, "×", 8, Qd)]), b("form", {
			class: "tm-dialog__body",
			onSubmit: w(g, ["prevent"])
		}, [
			e.team ? (r(), P("div", $d, [b("strong", null, x(N(Ce)(e.team)), 1), b("span", ef, x(e.team.workspace_id), 1)])) : d("", !0),
			n[2] ||= b("div", { class: "tm-banner tm-banner--warning" }, [b("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, "将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。")], -1),
			c.value ? (r(), P("div", tf, [b("div", nf, x(c.value), 1)])) : d("", !0),
			b("div", rf, [n[1] ||= b("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), b("div", af, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: s.value,
				onClick: h
			}, x(l.value ? "关闭并刷新" : "取消"), 9, of), b("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: s.value || !e.team || l.value
			}, x(s.value ? "删除中…" : "确认删除"), 9, sf)])])
		], 32)], 40, Xd));
	}
}), lf = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, uf = { class: "ui-list-count" }, df = { key: 0 }, ff = { class: "tm-search-box" }, pf = ["value"], mf = ["disabled"], hf = ["disabled"], gf = {
	key: 0,
	class: "ui-list-bulkbar"
}, _f = { class: "ui-list-bulkbar__count" }, vf = /* @__PURE__ */ n({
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
		let o = e, c = i, u = O(null), f = O(null), p = O(null), h = O(null), g = null;
		function _() {
			f.value = null;
		}
		function v(e) {
			e.target instanceof Element && e.target.closest(".tm-list-menu__panel") || _();
		}
		s(() => {
			window.addEventListener("scroll", v, !0), window.addEventListener("resize", _);
		});
		let y = Bu(o, {
			closeMenu: _,
			closeFilters: () => {
				u.value = null;
			},
			onResult: (e) => {
				f.value && !e.some((e) => e.id === f.value) && _();
			},
			onHidden: () => {
				_(), p.value = null;
			}
		}), { query: C, searchDraft: w, loading: T, error: E, items: D, total: k, facets: A, selectedIds: j, pageSelected: M, pageIndeterminate: I, activeFilterChips: L, isFiltered: R, toggleSelectAllPage: z, toggleSelectRow: B, clearSelection: V, removeFilter: H, clearAllFilters: U, clearSearch: W, applyRoleFilter: G, applySyncStatusFilter: K, handlePageChange: q, handleSizeChange: J, fetchList: Y, submitSearch: X, setSearchDraft: Z, compositionStart: re, compositionEnd: ie } = y, { bulkSyncing: ae, syncingIds: oe, handleSyncOne: se, handleBulkSync: ce } = Vu(o, y);
		function le(e) {
			_(), o.callbacks.openTasksForTeam(e.id, Ce(e));
		}
		function ue(e) {
			_(), c("open-edit", e);
		}
		function de(e) {
			_(), c("open-change-manager", e);
		}
		function fe(e) {
			g = h.value?.querySelector(`[data-team-more="${e.id}"]`) ?? null, _(), p.value = { ...e };
		}
		function pe() {
			p.value = null, t(() => {
				o.visible && (g?.isConnected ? g : h.value?.querySelector(".ui-table-scroll"))?.focus(), g = null;
			});
		}
		async function me(e) {
			let t = p.value ? Ce(p.value) : e;
			y.removeDeleted(e), o.callbacks.notify(`已删除工作区「${t}」的本地管理记录`), await Y();
		}
		return S(() => {
			window.removeEventListener("scroll", v, !0), window.removeEventListener("resize", _);
		}), n({ refresh: (e) => Y({
			silent: e?.silent,
			includeFacets: !e?.silent
		}) }), (t, n) => (r(), P("div", {
			ref_key: "listRootRef",
			ref: h,
			class: "tm-root"
		}, [b("section", lf, [
			l(ne, { filtered: N(R) }, {
				actions: a(() => [
					b("button", {
						type: "button",
						class: "tm-btn",
						disabled: !N(j).size || N(ae),
						onClick: n[5] ||= (e) => void N(ce)()
					}, x(N(ae) ? "同步提交中…" : "同步选中"), 9, mf),
					b("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: N(T),
						onClick: n[6] ||= (e) => void N(Y)()
					}, x(N(T) ? "刷新中…" : "刷新"), 9, hf),
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: n[7] ||= (e) => c("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: a(() => [
					b("span", uf, [F(" 共 " + x(N(k).toLocaleString()) + " 个工作区 ", 1), N(j).size ? (r(), P("small", df, "已选 " + x(N(j).size) + " 项", 1)) : d("", !0)]),
					b("div", ff, [
						n[20] ||= b("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [b("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), b("path", { d: "m10.5 10.5 3 3" })], -1),
						b("input", {
							value: N(w),
							type: "search",
							"aria-label": "搜索工作区",
							placeholder: "搜索名称 / workspace_id / 母号邮箱",
							onInput: n[0] ||= (...e) => N(Z) && N(Z)(...e),
							onKeydown: n[1] ||= m((...e) => N(X) && N(X)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => N(re) && N(re)(...e),
							onCompositionend: n[3] ||= (...e) => N(ie) && N(ie)(...e)
						}, null, 40, pf),
						N(w) ? (r(), P("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => N(W) && N(W)(...e)
						}, " × ")) : d("", !0)
					]),
					l(ee, {
						items: N(L),
						onRemove: N(H)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			N(j).size ? (r(), P("div", gf, [b("span", _f, "已跨页选中 " + x(N(j).size) + " 个工作区", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => N(V) && N(V)(...e)
			}, " 清空选择 ")])) : d("", !0),
			l(Yd, {
				items: N(D),
				filters: N(C).filters,
				facets: N(A),
				"selected-ids": N(j),
				"syncing-ids": N(oe),
				loading: N(T),
				error: N(E),
				"is-filtered": N(R),
				visible: e.visible,
				"open-filter": u.value,
				"open-action-id": f.value,
				"delete-open": !!p.value,
				"page-selected": N(M),
				"page-indeterminate": N(I),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: N(z),
				onSelect: N(B),
				onRole: N(G),
				onSyncStatus: N(K),
				onFilter: n[9] ||= (e) => u.value = e,
				onCloseMenu: _,
				onRefresh: n[10] ||= (e) => void N(Y)(),
				onClearFilters: N(U),
				onOpenBind: n[11] ||= (e) => c("open-bind"),
				onOpenDetail: n[12] ||= (e, t) => c("open-detail", e, t),
				onOpenJoin: n[13] ||= (e) => c("open-join", e),
				onSync: n[14] ||= (e) => void N(se)(e),
				onMenu: n[15] ||= (e) => f.value = e,
				onTasks: le,
				onEdit: ue,
				onChangeManager: de,
				onDelete: fe,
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
			l(te, {
				page: N(C).page,
				size: N(C).pageSize,
				total: N(k),
				busy: N(T),
				label: "Team 工作区列表分页",
				"onUpdate:page": N(q),
				"onUpdate:size": N(J)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]), l(cf, {
			api: e.api,
			team: p.value,
			open: !!p.value,
			visible: e.visible,
			onClose: pe,
			onDeleted: n[18] ||= (e) => void me(e),
			onConflict: n[19] ||= (e) => void N(Y)({ silent: !0 })
		}, null, 8, [
			"api",
			"team",
			"open",
			"visible"
		])], 512));
	}
});
// src/features/teams/useTeamsNavigation.ts
function yf(e) {
	return e?.view === "detail" && e.team_id ? {
		tab: "teams",
		view: "detail",
		team_id: R(e.team_id, "Team ID"),
		section: e.section === "invitations" ? "invitations" : "members"
	} : {
		tab: "teams",
		view: "list"
	};
}
function bf(e) {
	let { listRef: n } = e, r = yf(e.initialNavigation), i = O(r.view), a = O(r.team_id ?? null), o = O(r.section ?? "members"), s = O({}), c = T(() => a.value && s.value[a.value] || ""), l = O(0), u = p(null);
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
	function m(r, c = "push", d = {}) {
		let p = yf(r), m = i.value === "list";
		e.closeExternalInviteForNavigation(p), p.view === "detail" && p.team_id ? (m && typeof window < "u" && (l.value = window.scrollY || 0), i.value = "detail", a.value = p.team_id, o.value = p.section ?? "members", typeof window < "u" && m && t(() => window.scrollTo({ top: 0 }))) : (i.value = "list", a.value = null, o.value = "members", s.value = {}, u.value = null, t(() => {
			typeof window < "u" && window.scrollTo({ top: l.value }), m && n.value?.refresh({ silent: !0 });
		})), d.emit !== !1 && e.callbacks().onNavigation(f(), c);
	}
	function h(e, t = "members") {
		d(e), m({
			view: "detail",
			team_id: e,
			section: t
		}, "push");
	}
	function g() {
		m({ view: "list" }, "push");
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
		navigate: m,
		handleOpenDetail: h,
		handleBackToList: g,
		handleUpdateSection: _
	};
}
// src/features/teams/useTeamModalSessions.ts
function xf(e) {
	let { listRef: n, detailRef: r } = e, { view: i, activeTeamId: a, activeDetailTeam: o, joinRequestFilters: s, navigate: c } = e.navigation, l = O(!1), u = O("bind"), d = p(null), f = O(!1), m = p(null), h = O(!1), g = p(null), _ = O(!1), v = p(null), y = p(null), b = O(!1), x = p(null);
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
		m.value = e, f.value = !0;
	}
	function E(e) {
		g.value = e, h.value = !0;
	}
	function D(e) {
		x.value = e, b.value = !0;
	}
	function k(e) {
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
		f.value = !1, m.value?.id === e.id && (m.value = e), o.value?.id === e.id && (o.value = e), v.value?.id === e.id && (v.value = e), g.value?.id === e.id && (g.value = e), x.value?.id === e.id && (x.value = e), i.value === "detail" && a.value === e.id && r.value?.updateTeamSnapshot(e), n.value?.refresh({ silent: !0 });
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
		editingTeam: m,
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
		openJoinFromAccounts: k,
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
var Sf = { class: "tm-page-shell" }, Cf = /* @__PURE__ */ n({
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
		let n = e, i = O(n.initialVisible), a = O(null), o = O(null), s = bf({
			initialNavigation: n.initialNavigation,
			callbacks: () => n.callbacks,
			listRef: a,
			closeExternalInviteForNavigation: (e) => S.closeExternalInviteForNavigation(e)
		}), { view: c, activeTeamId: u, activeSection: f, joinRequestFilterId: p, activeDetailTeam: m, clearJoinRequestFilter: h, navigationState: g, navigate: _, handleOpenDetail: v, handleBackToList: b, handleUpdateSection: x } = s, S = xf({
			navigation: s,
			listRef: a,
			detailRef: o
		}), { bindModalOpen: C, bindModalMode: w, bindTargetTeam: T, editModalOpen: E, editingTeam: D, candidateModalOpen: k, candidateTeam: M, joinModalOpen: F, joinInitialTeam: I, joinTarget: L, externalInviteModalOpen: R, externalInviteTeam: z, openBindModal: B, handleOpenChangeManager: V, handleOpenEdit: H, handleOpenJoinFromTeam: U, handleOpenExternalInvite: W, openJoinFromAccounts: G, handleConfirmCandidates: ee, handleTeamBound: te, handleManagerUpdated: ne, handleOpenExistingTeam: K, handleTeamUpdated: q, handleEditConflict: J, handleJoinSubmitted: Y, handleExternalInviteSubmitted: X, closeDialogs: Z } = S;
		function re(e) {
			i.value = e;
		}
		async function ie() {
			c.value === "detail" && u.value ? o.value?.refreshAll() : await a.value?.refresh();
		}
		return t({
			setVisible: re,
			navigate: _,
			navigationState: g,
			openJoinFromAccounts: G,
			openBindModal: B,
			closeDialogs: Z,
			refresh: ie
		}), (t, n) => (r(), P("div", Sf, [
			A(l(vf, {
				ref_key: "listRef",
				ref: a,
				api: e.api,
				visible: i.value && N(c) === "list",
				callbacks: e.callbacks,
				onOpenDetail: N(v),
				onOpenBind: N(B),
				onOpenEdit: N(H),
				onOpenChangeManager: N(V),
				onOpenJoin: N(U)
			}, null, 8, [
				"api",
				"visible",
				"callbacks",
				"onOpenDetail",
				"onOpenBind",
				"onOpenEdit",
				"onOpenChangeManager",
				"onOpenJoin"
			]), [[j, N(c) === "list"]]),
			N(c) === "detail" && N(u) ? (r(), y(wc, {
				key: 0,
				ref_key: "detailRef",
				ref: o,
				api: e.api,
				"team-id": N(u),
				section: N(f),
				visible: i.value && N(c) === "detail",
				callbacks: e.callbacks,
				"join-request-id": N(p),
				onBack: N(b),
				"onUpdate:section": N(x),
				onOpenEdit: N(H),
				onOpenChangeManager: N(V),
				onOpenJoin: N(U),
				onOpenExternalInvite: N(W),
				onTeamLoaded: n[0] ||= (e) => m.value = e,
				onClearJoinRequest: n[1] ||= (e) => N(h)()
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
			])) : d("", !0),
			l(Dn, {
				open: N(C),
				api: e.api,
				mode: N(w),
				team: N(T),
				visible: i.value,
				onClose: n[2] ||= (e) => C.value = !1,
				onBound: N(te),
				onManagerUpdated: N(ne),
				onOpenExistingTeam: N(K),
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
			l(Gc, {
				open: N(E),
				api: e.api,
				team: N(D),
				visible: i.value,
				onClose: n[3] ||= (e) => E.value = !1,
				onUpdated: N(q),
				onConflict: N(J),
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
			l(Qr, {
				open: N(k),
				api: e.api,
				team: N(M),
				visible: i.value,
				onClose: n[4] ||= (e) => k.value = !1,
				onConfirmCandidates: N(ee),
				onOpenAdvancedInAccounts: n[5] ||= (t) => {
					k.value = !1, e.callbacks.openAccountsCandidateMode(t);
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
			l(zu, {
				open: N(F),
				api: e.api,
				"initial-team": N(I),
				target: N(L),
				visible: i.value,
				"format-date-time": e.callbacks.formatDateTime,
				onClose: n[6] ||= (e) => F.value = !1,
				onSubmitted: N(Y),
				onOpenTask: n[7] ||= (t, n) => e.callbacks.openTask(t, n),
				onOpenTeamDetail: n[8] ||= (e) => {
					F.value = !1, N(_)({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: N(q),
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
			l(nl, {
				open: N(R),
				api: e.api,
				team: N(z),
				visible: i.value,
				onClose: n[9] ||= (e) => R.value = !1,
				onSubmitted: N(X),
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
function wf(e, t) {
	let n = t.api ?? V(), r = D(Cf, {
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
export { wf as mountTeams };
