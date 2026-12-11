import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, Q as l, S as u, Z as d, _ as f, a as p, c as m, d as h, dt as g, g as _, h as v, it as y, j as b, l as x, lt as S, m as C, mt as w, n as T, o as E, pt as D, s as O, tt as k, v as A, x as j, y as M } from "./_plugin-vue_export-helper-PNBfOiF6.js";
import { a as N, i as P, o as F, r as I, t as L } from "./teams-CMgkRdWA.js";
import { t as R } from "./useNativeDialog-B9Yd_dZw.js";
import { t as z } from "./errorLabels-BBfo7YJe.js";
import { r as B, t as V } from "./ListFilterSummary-BtR7cY40.js";
import { t as H } from "./ListPagination-DOgERT3m.js";
import { t as U } from "./ListToolbar-ls-JFm5z.js";
import { n as W } from "./pagination-Zv8HJD-5.js";
import { t as ee } from "./TableState-CvomNGls.js";
import { n as te, t as G } from "./ColumnResizer-DEmdA7xP.js";
import { t as ne } from "./ListResult-BaaoJ6Xw.js";
import { n as K } from "./tasks-CZxXcv3L.js";
import { i as q } from "./taskIds-BlchWwUp.js";
import { i as J, n as Y, r as X, t as Z } from "./PopoverTrigger-BpiHNojf.js";
// src/features/teams/teamBindingState.ts
var re = [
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
function ie(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function ae(e) {
	return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
}
function oe(e) {
	let t = k(""), n = k(!1), r = k(""), i = k([]), a = k(null), o = k({}), s = k(!1), c = k(""), l = k(null), u = k(!1), d = k(""), f = k(""), p = k(Date.now()), m = k(""), h = k(""), g = k(""), _ = k(!1), v = k(null), y = k(!1), b = { value: 0 }, x = C(() => e.open && e.visible), S = C(() => e.mode === "change_manager"), w = C(() => i.value.find((e) => e.id === a.value) ?? null), T = C(() => u.value || l.value?.status === "queued" || l.value?.status === "running"), E = C(() => {
		if (y.value) return !0;
		if (!l.value || !l.value.expires_at) return !1;
		let e = Date.parse(l.value.expires_at);
		return Number.isFinite(e) && e <= p.value;
	}), D = C(() => l.value?.workspaces.find((e) => e.workspace_id === f.value) ?? null), O = C(() => {
		let e = l.value;
		if (!e) return -1;
		if (e.status === "success" || e.stage === "complete") return re.length;
		let t = re.findIndex((t) => t.key === e.stage);
		return t >= 0 ? t : e.status === "queued" ? 0 : 1;
	}), A = C(() => {
		if (_.value || T.value || E.value || !l.value || l.value.status !== "success" || l.value.manager_account.id !== a.value) return !1;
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
		return l.value?.status === "success" || e < t ? { "is-done": !0 } : e === t && T.value ? { "is-current": !0 } : {};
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
		selectedAccount: w,
		isProbeRunning: T,
		isProbeExpired: E,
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
function se(e) {
	if (!Array.isArray(e)) return [];
	let t = [];
	for (let n of e) {
		if (!n || typeof n != "object") continue;
		let e = n, r = I(e.team_id);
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
async function ce(e, t) {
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
function le({ response: e, rawText: t }) {
	let n = t ? F(t) : null;
	if (!e.ok || !n || n.ok === !1 || !Array.isArray(n.items)) {
		let t = n && typeof n.error == "string" && n.error || n && typeof n.message == "string" && n.message || `加载本地账号失败（HTTP ${e.status}）`;
		throw Error(t);
	}
	let r = [];
	for (let e of n.items) {
		if (!e || typeof e != "object") continue;
		let t = e, n = I(t.id);
		n && r.push({
			id: n,
			email: String(t.email || `账号 #${n}`),
			archived: !!t.archived,
			account_status: String(t.account_status || "未知状态"),
			team_memberships: se(t.team_memberships)
		});
	}
	return r;
}
// src/features/teams/useTeamBindingAccounts.ts
function ue(e) {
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
			let r = await ce(n.value, e.signal);
			if (!r || e.signal.aborted || c !== e || !t.value) return;
			let i = le(r);
			a.value = i, !o.value && i.length === 1 && !s(i[0]) && (o.value = i[0].id);
		} catch (t) {
			if (ie(t) || e.signal.aborted || c !== e) return;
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
// src/features/teams/useTeamManagerAssociations.ts
function de(e, t) {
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
				let i = await e.api.list({
					page: r,
					page_size: 100,
					include_facets: "0"
				}, t.signal);
				if (!u()) return;
				for (let e of i.items) n.set(e.id, e);
				if (r * i.page_size >= i.total) break;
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
function fe(e) {
	return e.membership_state === "joined" && !!e.remote_user_id;
}
function pe(e, t) {
	return e.membership_state === "left" ? "成员已退出，可在任务中心查看结果或重试" : e.membership_state === "joined" ? e.account ? t && e.account.id === t ? "请先更换管理母号，再退出当前管理母号" : e.remote_user_id ? "" : "缺少远端用户标识，请先同步核验" : "外部账号未关联本地账号，无法执行退出" : "成员关系待确认，请先同步核验";
}
// src/features/teams/statusLabels.ts
var me = Object.freeze({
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
	return me[n] || (n ? z({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function he(e) {
	return e.display_name || e.name || e.workspace_id;
}
function ge(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var _e = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function ve(e) {
	return _e[e] || "待核验";
}
function ye(e) {
	return e === "owner" ? "active" : e === "admin" ? "success" : e === "unknown" ? "warning" : "neutral";
}
var be = Object.freeze({
	never: "未同步",
	queued: "排队同步",
	running: "同步中",
	success: "已同步",
	partial_success: "部分同步",
	failed: "同步失败",
	interrupted: "同步中断"
});
function xe(e) {
	return be[e || "never"] || "待同步";
}
function Se(e) {
	return e === "success" ? "success" : e === "queued" || e === "running" ? "active" : e === "failed" ? "danger" : e === "partial_success" || e === "interrupted" ? "warning" : "neutral";
}
function Ce(e) {
	return {
		available: "工作区可用",
		deactivated: "工作区已停用",
		unavailable: "工作区不可用",
		unknown: "可用性待核验"
	}[e || "unknown"] || "可用性待核验";
}
function we(e) {
	return e === "available" ? "success" : e === "deactivated" ? "danger" : e === "unavailable" ? "warning" : "neutral";
}
function Te(e) {
	let t = e.availability;
	return t?.message?.trim() || (t?.reason_code ? Q(t.reason_code) : "");
}
function Ee(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? Q(t.code) : "") || Te(e) || "同步任务未返回失败原因，请查看最近同步任务";
}
var De = Object.freeze({
	joined: "已加入",
	left: "已退出",
	unconfirmed: "待确认"
});
function Oe(e) {
	return De[e || "unconfirmed"] || "待确认";
}
function ke(e) {
	return e === "joined" ? "success" : e === "left" ? "danger" : "warning";
}
var Ae = Object.freeze({
	not_sent: "未发邀请",
	pending: "待接受邀请",
	accepted: "邀请已接受",
	revoked: "邀请已撤回",
	expired: "邀请已过期",
	unconfirmed: "邀请待确认"
});
function je(e) {
	return Ae[e || "unconfirmed"] || "邀请待确认";
}
var Me = Object.freeze({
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
}), Ne = /* @__PURE__ */ new Set([
	"queued",
	"running",
	"waiting",
	"cancelling",
	"settling",
	"stopping"
]);
function Pe(e) {
	return Me[e || "none"] || "状态待核对";
}
function Fe(e) {
	return e === "success" ? "success" : Ne.has(e || "") ? "active" : e === "failed" || e === "deactivated" ? "danger" : e === "partial_success" || e === "interrupted" || e === "unsupported" ? "warning" : "neutral";
}
var Ie = Object.freeze({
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
function Le(e) {
	return e ? Ie[e] || e : "尚无活跃阶段";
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
var Re = Object.freeze({
	purchased_seats: "已购席位",
	planned_member_limit: "本地计划上限",
	unavailable: "席位待确认"
});
function ze(e) {
	return Re[e || "unavailable"] || "席位待确认";
}
function $(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function Be(e) {
	let t = ge(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function Ve(e) {
	return {
		primary: je(e.invitation_state),
		secondary: `成员：${Oe(e.membership_state)}`,
		tone: e.membership_state === "joined" ? "success" : e.invitation_state === "pending" ? "active" : e.invitation_state === "revoked" || e.invitation_state === "expired" ? "danger" : "neutral"
	};
}
function He(e) {
	return e.invite_only === !0 || e.account === null;
}
function Ue(e) {
	let t = e.latest_execution;
	return {
		primary: (He(e) ? {
			queued: "排队发送邀请",
			running: "正在发送邀请",
			waiting: "等待发送邀请"
		}[t.status] : void 0) || Pe(t.status),
		secondary: [Le(t.stage), t.waiting_reason_code ? Q(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: Fe(t.status)
	};
}
function We(e) {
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
	} : Ne.has(t.status) ? {
		label: He(e) ? "正在发送邀请" : "正在处理加入",
		secondary: "",
		detail: "",
		tone: "active"
	} : He(e) && e.invitation_state === "pending" ? {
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
function Ge(e) {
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
function Ke(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function qe(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/useTeamBindingProbe.ts
function Je(e, t) {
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
			if (ie(e) || r.signal.aborted) return;
			o.value = !1, s.value = e instanceof N || e instanceof Error ? e.message : "轮询探测状态失败";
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
				manager_account_id: P(l, "管理母号 ID"),
				...r.value && e.team ? { target_workspace_id: e.team.workspace_id } : {}
			}, u.signal);
			if (u.signal.aborted || !n.value) return;
			await E(t.probe_id, u);
		} catch (e) {
			if (ie(e) || u.signal.aborted) return;
			o.value = !1, s.value = e instanceof N || e instanceof Error ? e.message : "发起绑定探测失败";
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
function Ye(e, t, n) {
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
				if (e instanceof N) {
					if (e.code === "team_probe_expired" || e.code === "probe_expired") {
						m.value = !0, l.value = "核验结果已过期，请重新探测后再提交";
						return;
					}
					if (e.code === "team_already_bound") {
						let t = I(e.details.existing_team_id);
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
				if (e instanceof N) {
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
function Xe(e, t) {
	let n = oe(e), { searchQuery: r, accountsLoading: i, accountsError: o, accounts: s, selectedAccountId: c, probe: l, probeError: u, selectedWorkspaceId: d, displayNameInput: f, plannedLimitInput: p, formError: m, conflictExistingTeamId: h, forceProbeExpired: g, nowMs: _, submitting: v, dialogSession: y, isActiveDialog: x } = n, S = ue(n), { abortSearch: C, fetchAccounts: w, clearSearchTimer: T, hasSearchController: E } = S, { abortManagerAssociations: D, fetchManagerAssociations: O, resetManagerAssociations: k } = de(e, n), A = Je(e, n), { abortProbePolling: j, clearProbeTimers: M, resumeProbe: N } = A, { submit: P } = Ye(e, n, t);
	function F() {
		M(), T();
	}
	function I() {
		C(), j(), D(), F(), r.value = "", i.value = !1, o.value = "", s.value = [], k(), c.value = null, l.value = null, u.value = "", d.value = "", f.value = "", p.value = "", m.value = "", h.value = null, g.value = !1, _.value = Date.now();
	}
	function L() {
		v.value || (C(), j(), D(), t("close"));
	}
	return a([
		() => e.open,
		() => e.mode,
		() => e.team?.id,
		() => e.team?.workspace_id
	], () => {
		++y.value, v.value = !1, I(), x.value && (w(), O());
	}, {
		immediate: !0,
		flush: "sync"
	}), a(x, (e) => {
		e ? (E() || w(), O(), N()) : (C(), j(), D(), F());
	}, { flush: "sync" }), b(() => {
		++y.value, C(), j(), D(), F();
	}), {
		...n,
		...S,
		...A,
		fetchManagerAssociations: O,
		submit: P,
		requestClose: L
	};
}
// src/features/teams/TeamBindingAccountsPanel.vue?vue&type=script&setup=true&lang.ts
var Ze = { class: "tm-field" }, Qe = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, $e = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, et = ["disabled"], tt = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, nt = { class: "tm-banner__copy" }, rt = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, it = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, at = { class: "tm-banner__copy" }, ot = ["aria-busy"], st = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, ct = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, lt = ["onClick"], ut = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, dt = [
	"checked",
	"aria-label",
	"onChange"
], ft = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, pt = { class: "tm-cell-primary" }, mt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, ht = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, gt = { class: "tm-badge tm-badge--neutral" }, _t = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, vt = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, yt = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, bt = ["disabled", "onClick"], xt = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, St = { class: "tm-field__hint" }, Ct = ["disabled"], wt = /* @__PURE__ */ n({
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
		let n = e, i = t, a = C({
			get: () => n.searchQuery,
			set: (e) => i("update:searchQuery", e)
		});
		return (t, n) => (r(), A("section", Ze, [
			v("div", Qe, [n[8] ||= v("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), v("div", $e, [
				n[7] ||= v("svg", {
					class: "tm-search-box__icon",
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [v("circle", {
					cx: "11",
					cy: "11",
					r: "7"
				}), v("path", { d: "m20 20-3.5-3.5" })], -1),
				o(v("input", {
					"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
					type: "search",
					placeholder: "搜索账号邮箱或 #ID…",
					"aria-label": "搜索管理母号",
					disabled: e.submitting,
					onInput: n[1] ||= (e) => i("scheduleSearch"),
					onKeydown: n[2] ||= m(x((e) => i("fetchAccounts"), ["prevent"]), ["enter"])
				}, null, 40, et), [[E, a.value]]),
				a.value ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-search-box__clear",
					"aria-label": "清空搜索",
					onClick: n[3] ||= (e) => i("clearSearch")
				}, " × ")) : f("", !0)
			])]),
			e.accountsError ? (r(), A("div", tt, [v("div", nt, w(e.accountsError), 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[4] ||= (e) => i("fetchAccounts")
			}, "重试")])) : f("", !0),
			e.managerAssociationsLoading ? (r(), A("div", rt, " 正在读取本地管理母号关联… ")) : f("", !0),
			e.managerAssociationsError ? (r(), A("div", it, [v("div", at, "读取本地管理母号关联失败：" + w(e.managerAssociationsError) + "，暂未取得完整关联。", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[5] ||= (e) => i("fetchManagerAssociations")
			}, "重试关联读取")])) : f("", !0),
			v("div", {
				class: "tm-candidate-list",
				style: { "max-height": "210px" },
				"aria-busy": e.accountsLoading
			}, [e.accountsLoading && !e.accounts.length ? (r(), A("div", st, " 正在搜索本地账号… ")) : e.accounts.length ? f("", !0) : (r(), A("div", ct, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (r(!0), A(h, null, s(e.accounts, (t) => (r(), A("div", {
				key: t.id,
				class: g(["tm-candidate-row", { "is-selected": e.selectedAccountId === t.id }]),
				style: { cursor: "pointer" },
				onClick: (e) => i("selectAccount", t.id)
			}, [v("div", ut, [v("input", {
				type: "radio",
				name: "tm_bind_manager_account",
				checked: e.selectedAccountId === t.id,
				"aria-label": `选择母号 ${t.email}`,
				onChange: (e) => i("selectAccount", t.id)
			}, null, 40, dt), v("div", ft, [
				v("div", pt, [
					v("span", null, w(t.email), 1),
					v("span", mt, "#" + w(t.id), 1),
					t.archived ? (r(), A("span", ht, "已归档")) : f("", !0),
					v("span", gt, w(t.account_status), 1),
					e.isCurrentManager(t) ? (r(), A("span", _t, "当前母号")) : f("", !0)
				]),
				e.localManagerTeamsByAccountId[t.id]?.length ? (r(), A("div", vt, [n[9] ||= v("span", null, "本地管理母号：", -1), (r(!0), A(h, null, s(e.localManagerTeamsByAccountId[t.id], (e) => (r(), A("span", {
					key: e.id,
					class: "acc-team-pill"
				}, w(e.display_name || e.name || e.workspace_id), 1))), 128))])) : f("", !0),
				t.team_memberships.length ? (r(), A("div", yt, [n[10] ||= v("span", null, "已关联 Team：", -1), (r(!0), A(h, null, s(t.team_memberships, (t) => (r(), A("span", {
					key: `${t.team_id}:${t.workspace_id}`,
					class: "acc-team-pill"
				}, w(t.display_name || t.name || `Team #${t.team_id}`) + " · " + w(e.teamRoleLabel(t.role)), 1))), 128))])) : f("", !0)
			])]), v("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: x((e) => i("startProbe", t.id), ["stop"])
			}, w(e.isProbeRunning && e.selectedAccountId === t.id ? "探测中…" : "探测并核验工作区"), 9, bt)], 10, lt))), 128))], 8, ot),
			e.selectedAccount ? (r(), A("div", xt, [v("span", St, [
				n[11] ||= j(" 已选账号：", -1),
				v("strong", null, w(e.selectedAccount.email), 1),
				j("（#" + w(e.selectedAccount.id) + "） ", 1)
			]), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: n[6] ||= (e) => i("startProbe")
			}, w(e.isProbeRunning ? "正在探测工作区…" : "探测并核验工作区"), 9, Ct)])) : f("", !0)
		]));
	}
}), Tt = {
	key: 0,
	class: "tm-field"
}, Et = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, Dt = { class: "tm-probe-step__dot" }, Ot = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, kt = { class: "tm-banner__copy" }, At = ["disabled"], jt = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Mt = ["disabled"], Nt = /* @__PURE__ */ n({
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
		return (t, i) => (r(), A(h, null, [e.probe || e.probeLoading || e.probeError ? (r(), A("section", Tt, [
			i[2] ||= v("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
			v("div", Et, [(r(!0), A(h, null, s(e.probeStageSteps, (t, n) => (r(), A("div", {
				key: t.key,
				class: g(["tm-probe-step", e.stepClass(n)])
			}, [v("span", Dt, w(e.stepClass(n)["is-done"] ? "✓" : n + 1), 1), v("span", null, w(t.label), 1)], 2))), 128))]),
			e.probeError ? (r(), A("div", Ot, [v("div", kt, [v("span", null, w(e.probeError), 1)]), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
				onClick: i[0] ||= (e) => n("startProbe")
			}, " 重新探测 ", 8, At)])) : f("", !0)
		])) : f("", !0), e.probe && e.probe.status === "success" && e.isProbeExpired ? (r(), A("div", jt, [i[3] ||= v("div", { class: "tm-banner__copy" }, [v("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), v("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
			onClick: i[1] ||= (e) => n("startProbe")
		}, " 重新探测 ", 8, Mt)])) : f("", !0)], 64));
	}
}), Pt = {
	key: 0,
	class: "tm-field"
}, Ft = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, It = { class: "tm-field__hint" }, Lt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Rt = {
	key: 1,
	class: "tm-workspace-list"
}, zt = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], Bt = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, Vt = [
	"checked",
	"disabled",
	"onChange"
], Ht = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Ut = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Wt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Gt = { class: "tm-plan-tag" }, Kt = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, qt = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, Jt = /* @__PURE__ */ n({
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
		return (t, i) => e.probe && e.probe.status === "success" ? (r(), A("section", Pt, [v("div", Ft, [i[0] ||= v("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), v("span", It, " 核验账号：" + w(e.probe.manager_account.email || `#${e.probe.manager_account.id}`), 1)]), e.probe.workspaces.length ? (r(), A("div", Rt, [(r(!0), A(h, null, s(e.probe.workspaces, (t) => (r(), A("div", {
			key: t.workspace_id,
			class: g(["tm-workspace-option", {
				"is-selected": e.selectedWorkspaceId === t.workspace_id,
				"is-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired
			}]),
			role: "radio",
			"aria-checked": e.selectedWorkspaceId === t.workspace_id,
			"aria-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired,
			onClick: (e) => n("selectWorkspace", t)
		}, [v("div", Bt, [v("input", {
			type: "radio",
			name: "tm_probe_workspace",
			checked: e.selectedWorkspaceId === t.workspace_id,
			disabled: !e.isWorkspaceSelectable(t) || e.isProbeExpired || e.submitting,
			style: { "margin-top": "3px" },
			onChange: (e) => n("selectWorkspace", t)
		}, null, 40, Vt), v("div", Ht, [
			v("div", Ut, [
				v("span", null, w(t.name || t.workspace_id), 1),
				v("span", Wt, w(t.workspace_id), 1),
				v("span", Gt, w(t.workspace_type === "team" ? "Team" : t.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
				v("span", { class: g(["tm-badge", `tm-badge--${e.teamRoleTone(t.role)}`]) }, w(e.teamRoleLabel(t.role)), 3),
				v("span", { class: g(["tm-badge", t.can_manage === !0 ? "tm-badge--success" : t.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, w(t.can_manage === !0 ? "可管理" : t.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
			]),
			v("div", Kt, [v("span", null, w(e.formatWorkspaceSeats(t.purchased_seats)), 1)]),
			e.isWorkspaceSelectable(t) ? f("", !0) : (r(), A("div", qt, " 不可选原因：" + w(e.workspaceDisabledReason(t)), 1))
		])])], 10, zt))), 128))])) : (r(), A("div", Lt, [...i[1] ||= [v("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : f("", !0);
	}
}), Yt = {
	key: 0,
	class: "tm-field"
}, Xt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Zt = { class: "tm-form-grid" }, Qt = { class: "tm-field" }, $t = ["placeholder", "disabled"], en = { class: "tm-field" }, tn = ["disabled"], nn = /* @__PURE__ */ n({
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
		let n = e, i = t, a = C({
			get: () => n.displayNameInput,
			set: (e) => i("update:displayNameInput", e)
		}), s = C({
			get: () => n.plannedLimitInput,
			set: (e) => i("update:plannedLimitInput", e)
		});
		return (t, n) => !e.isChangeManager && e.probe && e.probe.status === "success" && e.selectedWorkspace ? (r(), A("section", Yt, [
			n[7] ||= v("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
			e.selectedWorkspace.purchased_seats === null ? (r(), A("div", Xt, [...n[2] ||= [v("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : f("", !0),
			v("div", Zt, [v("label", Qt, [
				n[3] ||= v("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.selectedWorkspace.name || "留空则使用远端工作区名称",
					disabled: e.submitting
				}, null, 8, $t), [[E, a.value]]),
				n[4] ||= v("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
			]), v("label", en, [
				n[5] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[1] ||= (e) => s.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "正整数（含母号），留空不设上限",
					disabled: e.submitting
				}, null, 8, tn), [[E, s.value]]),
				n[6] ||= v("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
			])])
		])) : f("", !0);
	}
}), rn = ["aria-busy"], an = { class: "tm-dialog__head" }, on = { class: "tm-dialog__kicker" }, sn = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, cn = { class: "tm-dialog__desc" }, ln = { class: "tm-mono" }, un = ["disabled"], dn = { class: "tm-dialog__body" }, fn = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, pn = { class: "tm-banner__copy" }, mn = { class: "tm-dialog__foot" }, hn = { class: "tm-field__hint" }, gn = { class: "tm-dialog__foot-right" }, _n = ["disabled"], vn = ["disabled"], yn = /* @__PURE__ */ n({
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
		R(a, () => n.open && n.visible, () => n.visible);
		let { searchQuery: o, accountsLoading: s, accountsError: c, accounts: l, selectedAccountId: p, localManagerTeamsByAccountId: m, managerAssociationsLoading: g, managerAssociationsError: _, probe: y, probeLoading: b, probeError: C, selectedWorkspaceId: T, displayNameInput: E, plannedLimitInput: D, formError: O, submitting: M, conflictExistingTeamId: N, isChangeManager: P, selectedAccount: F, isProbeRunning: I, isProbeExpired: L, selectedWorkspace: z, canSubmit: B, isCurrentManager: V, isWorkspaceSelectable: H, workspaceDisabledReason: U, stepClass: W, fetchAccounts: ee, scheduleSearch: te, clearSearch: G, fetchManagerAssociations: ne, selectAccount: K, startProbe: q, selectWorkspace: J, submit: Y, requestClose: X } = Xe(n, i);
		function Z(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && X();
		}
		return (t, n) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": S(M) || S(I),
			onCancel: n[8] ||= x((...e) => S(X) && S(X)(...e), ["prevent"]),
			onClick: Z
		}, [
			v("div", an, [v("div", null, [
				v("p", on, w(S(P) ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				v("h3", sn, w(S(P) ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				v("p", cn, [S(P) && e.team ? (r(), A(h, { key: 0 }, [
					n[9] ||= j(" 目标工作区：", -1),
					v("strong", null, w(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[10] ||= j(" （", -1),
					v("span", ln, w(e.team.workspace_id), 1),
					n[11] ||= j("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (r(), A(h, { key: 1 }, [j(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: S(M),
				onClick: n[0] ||= (...e) => S(X) && S(X)(...e)
			}, " × ", 8, un)]),
			v("div", dn, [
				u(wt, {
					"search-query": S(o),
					"onUpdate:searchQuery": n[1] ||= (e) => d(o) ? o.value = e : null,
					submitting: S(M),
					"accounts-error": S(c),
					"manager-associations-loading": S(g),
					"manager-associations-error": S(_),
					"accounts-loading": S(s),
					accounts: S(l),
					"selected-account-id": S(p),
					"local-manager-teams-by-account-id": S(m),
					"is-probe-running": S(I),
					"selected-account": S(F),
					"is-current-manager": S(V),
					"team-role-label": S(ve),
					onScheduleSearch: S(te),
					onFetchAccounts: S(ee),
					onClearSearch: S(G),
					onFetchManagerAssociations: S(ne),
					onSelectAccount: S(K),
					onStartProbe: S(q)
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
				u(Nt, {
					probe: S(y),
					"probe-loading": S(b),
					"probe-error": S(C),
					"probe-stage-steps": S(re),
					"step-class": S(W),
					"selected-account-id": S(p),
					"is-probe-running": S(I),
					submitting: S(M),
					"is-probe-expired": S(L),
					onStartProbe: n[2] ||= (e) => S(q)()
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
				u(Jt, {
					probe: S(y),
					"selected-workspace-id": S(T),
					"is-probe-expired": S(L),
					submitting: S(M),
					"is-workspace-selectable": S(H),
					"format-workspace-seats": S(ae),
					"workspace-disabled-reason": S(U),
					"team-role-label": S(ve),
					"team-role-tone": S(ye),
					onSelectWorkspace: S(J)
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
				u(nn, {
					"display-name-input": S(E),
					"onUpdate:displayNameInput": n[3] ||= (e) => d(E) ? E.value = e : null,
					"planned-limit-input": S(D),
					"onUpdate:plannedLimitInput": n[4] ||= (e) => d(D) ? D.value = e : null,
					"is-change-manager": S(P),
					probe: S(y),
					"selected-workspace": S(z),
					submitting: S(M)
				}, null, 8, [
					"display-name-input",
					"planned-limit-input",
					"is-change-manager",
					"probe",
					"selected-workspace",
					"submitting"
				]),
				S(O) ? (r(), A("div", fn, [v("div", pn, w(S(O)), 1), S(N) ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: n[5] ||= (e) => i("openExistingTeam", S(N))
				}, " 打开已绑定 Team ")) : f("", !0)])) : f("", !0)
			]),
			v("div", mn, [v("span", hn, [S(P) ? (r(), A(h, { key: 0 }, [j(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (r(), A(h, { key: 1 }, [j(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), v("div", gn, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: S(M),
				onClick: n[6] ||= (...e) => S(X) && S(X)(...e)
			}, " 取消 ", 8, _n), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !S(B),
				onClick: n[7] ||= (...e) => S(Y) && S(Y)(...e)
			}, w(S(M) ? "提交中…" : S(P) ? "确认更换母号" : "确认绑定工作区"), 9, vn)])])
		], 40, rn));
	}
});
// src/features/teams/teamCandidatePickerState.ts
function bn(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function xn(e) {
	return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? Q(e.reason_code) : Sn(e.category).label;
}
function Sn(e) {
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
// src/features/teams/useTeamCandidatesQuery.ts
function Cn(e) {
	let t = k(""), n = k(!0), r = k(!1), i = k(!1), a = k(!1), o = k(!1), s = k(1), c = k(0), l = k(!1), u = k(""), d = k([]), f = null, p = null, m = C(() => e.open && e.visible), h = C(() => Math.max(1, Math.ceil(c.value / 20)));
	function g() {
		return {
			page: s.value,
			page_size: 20,
			...t.value.trim() ? { q: t.value.trim() } : {},
			scope: n.value ? "unassigned" : "all",
			archived: o.value ? "all" : "0",
			...r.value ? { has_access_token: "true" } : {},
			...i.value ? { has_password: "true" } : {},
			...a.value ? { totp_enabled: "true" } : {}
		};
	}
	async function _() {
		if (!m.value || !e.team) return;
		f && f.abort();
		let t = new AbortController();
		f = t, l.value = !0, u.value = "";
		try {
			let n = await e.api.listCandidates(e.team.id, g(), t.signal);
			if (t.signal.aborted || !m.value) return;
			d.value = n.items, c.value = n.total;
		} catch (e) {
			if (bn(e) || t.signal.aborted) return;
			u.value = e instanceof N || e instanceof Error ? e.message : "加载候选账号失败";
		} finally {
			f === t && (f = null, l.value = !1);
		}
	}
	function v() {
		s.value = 1, _();
	}
	function y() {
		p !== null && window.clearTimeout(p), p = window.setTimeout(() => {
			p = null, v();
		}, 260);
	}
	function b() {
		t.value = "", v();
	}
	function x(e) {
		e < 1 || e > h.value || l.value || (s.value = e, _());
	}
	function S() {
		p !== null && (window.clearTimeout(p), p = null), f &&= (f.abort(), null);
	}
	return {
		searchQuery: t,
		scopeUnassignedOnly: n,
		filterHasToken: r,
		filterHasPassword: i,
		filterTotpEnabled: a,
		filterIncludeArchived: o,
		page: s,
		pageSize: 20,
		total: c,
		loading: l,
		loadError: u,
		items: d,
		isActiveDialog: m,
		totalPages: h,
		buildCandidatesQuery: g,
		fetchCandidates: _,
		triggerFilterReload: v,
		scheduleSearch: y,
		clearSearch: b,
		goPage: x,
		abortCandidates: S
	};
}
// src/features/teams/useTeamCandidateSelection.ts
function wn(t) {
	let n = k([]), r = e({}), i = C(() => new Set(n.value)), a = C(() => t.value.filter((e) => !e.disabled)), o = C(() => a.value.length > 0 && a.value.every((e) => i.value.has(e.account.id)));
	function s() {
		n.value = [];
		for (let e of Object.keys(r)) delete r[e];
	}
	function c(e, t) {
		i.value.has(e) || (n.value = [...n.value, e]), t && !Object.hasOwn(r, e) && (r[e] = t);
	}
	function l(e) {
		i.value.has(e) && (n.value = n.value.filter((t) => t !== e)), delete r[e];
	}
	function u(e, t, n) {
		n && (i.value.has(e) ? l(e) : c(e, t));
	}
	function d() {
		if (o.value) {
			let e = new Set(a.value.map((e) => e.account.id));
			n.value = n.value.filter((t) => !e.has(t));
			for (let t of e) delete r[t];
		} else for (let e of a.value) c(e.account.id, e.account.email);
	}
	return {
		selectedIds: n,
		expectedEmails: r,
		selectedSet: i,
		selectableOnPage: a,
		allPageSelectableChecked: o,
		clearSelection: s,
		addSelection: c,
		removeSelection: l,
		toggleCandidate: u,
		toggleSelectAllPage: d
	};
}
// src/features/teams/useTeamCandidateResolve.ts
function Tn(e, t, n, r) {
	let i = k(!1), a = k(""), o = k(!1), s = k(""), c = k(null), l = null;
	async function u() {
		if (!e.team || o.value) return;
		let i = a.value.split(/[\r\n,;，；\t ]+/).map((e) => e.trim()).filter(Boolean);
		if (!i.length) {
			s.value = "请先粘贴邮箱地址或本地账号 ID";
			return;
		}
		l && l.abort();
		let u = new AbortController();
		l = u, o.value = !0, s.value = "";
		try {
			let a = await e.api.resolveCandidates(e.team.id, i, u.signal);
			if (u.signal.aborted || !t.value) return;
			let o = 0, s = [], l = [], d = [];
			for (let e of a.items) if (e.match_status === "not_found") l.push(e.input);
			else if (e.match_status === "ambiguous") d.push({
				input: e.input,
				candidates: e.candidates
			});
			else for (let t of e.candidates) t.disabled ? s.push({
				email: t.account.email || `#${t.account.id}`,
				account_id: t.account.id,
				reason: xn(t)
			}) : (n(t.account.id, t.account.email), o++);
			c.value = s.length || l.length || d.length ? {
				matchedIneligible: s,
				notFound: l,
				ambiguous: d
			} : null, o > 0 ? r(`已解析并勾选 ${o} 个可选账号`) : c.value || r("没有可勾选的账号");
		} catch (e) {
			if (bn(e) || u.signal.aborted) return;
			s.value = e instanceof N || e instanceof Error ? e.message : "解析输入账号失败";
		} finally {
			l === u && (l = null, o.value = !1);
		}
	}
	function d() {
		l &&= (l.abort(), null);
	}
	return {
		showPastePanel: i,
		pasteText: a,
		resolving: o,
		resolveError: s,
		resolveSummary: c,
		resolvePastedValues: u,
		abortResolve: d
	};
}
// src/features/teams/TeamCandidateFilters.vue?vue&type=script&setup=true&lang.ts
var En = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, Dn = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, On = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, kn = /* @__PURE__ */ n({
	__name: "TeamCandidateFilters",
	props: {
		searchQuery: {},
		scopeUnassignedOnly: { type: Boolean },
		filterHasToken: { type: Boolean },
		filterHasPassword: { type: Boolean },
		filterTotpEnabled: { type: Boolean },
		filterIncludeArchived: { type: Boolean },
		showPastePanel: { type: Boolean }
	},
	emits: [
		"update:searchQuery",
		"update:scopeUnassignedOnly",
		"update:filterHasToken",
		"update:filterHasPassword",
		"update:filterTotpEnabled",
		"update:filterIncludeArchived",
		"update:showPastePanel",
		"search",
		"reload",
		"clear"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, a = C({
			get: () => n.searchQuery,
			set: (e) => i("update:searchQuery", e)
		}), s = C({
			get: () => n.scopeUnassignedOnly,
			set: (e) => i("update:scopeUnassignedOnly", e)
		}), c = C({
			get: () => n.filterHasToken,
			set: (e) => i("update:filterHasToken", e)
		}), l = C({
			get: () => n.filterHasPassword,
			set: (e) => i("update:filterHasPassword", e)
		}), u = C({
			get: () => n.filterTotpEnabled,
			set: (e) => i("update:filterTotpEnabled", e)
		}), d = C({
			get: () => n.filterIncludeArchived,
			set: (e) => i("update:filterIncludeArchived", e)
		}), p = C({
			get: () => n.showPastePanel,
			set: (e) => i("update:showPastePanel", e)
		});
		return (e, t) => (r(), A(h, null, [v("div", En, [v("div", Dn, [
			t[10] ||= v("svg", {
				class: "tm-search-box__icon",
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [v("circle", {
				cx: "11",
				cy: "11",
				r: "7"
			}), v("path", { d: "m20 20-3.5-3.5" })], -1),
			o(v("input", {
				"onUpdate:modelValue": t[0] ||= (e) => a.value = e,
				type: "search",
				placeholder: "搜索候选账号邮箱或 #ID…",
				"aria-label": "搜索候选账号",
				onInput: t[1] ||= (e) => i("search"),
				onKeydown: t[2] ||= m(x((e) => i("reload"), ["prevent"]), ["enter"])
			}, null, 544), [[E, a.value]]),
			a.value ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-search-box__clear",
				"aria-label": "清空搜索",
				onClick: t[3] ||= (e) => i("clear")
			}, " × ")) : f("", !0)
		]), v("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			onClick: t[4] ||= (e) => p.value = !p.value
		}, w(p.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]), v("div", On, [
			v("button", {
				type: "button",
				class: g(["tm-pill-toggle", { "is-active": s.value }]),
				onClick: t[5] ||= (e) => {
					s.value = !s.value, i("reload");
				}
			}, " 仅未归属任何 Team ", 2),
			v("button", {
				type: "button",
				class: g(["tm-pill-toggle", { "is-active": c.value }]),
				onClick: t[6] ||= (e) => {
					c.value = !c.value, i("reload");
				}
			}, " 有 Token ", 2),
			v("button", {
				type: "button",
				class: g(["tm-pill-toggle", { "is-active": l.value }]),
				onClick: t[7] ||= (e) => {
					l.value = !l.value, i("reload");
				}
			}, " 有密码 ", 2),
			v("button", {
				type: "button",
				class: g(["tm-pill-toggle", { "is-active": u.value }]),
				onClick: t[8] ||= (e) => {
					u.value = !u.value, i("reload");
				}
			}, " 已启用 2FA ", 2),
			v("button", {
				type: "button",
				class: g(["tm-pill-toggle", { "is-active": d.value }]),
				onClick: t[9] ||= (e) => {
					d.value = !d.value, i("reload");
				}
			}, " 包含归档账号 ", 2)
		])], 64));
	}
}), An = { style: {
	padding: "12px 14px",
	border: "1px solid var(--ui-color-border)",
	"border-radius": "9px",
	background: "var(--ui-color-surface-subtle)",
	display: "grid",
	gap: "10px"
} }, jn = { class: "tm-field" }, Mn = ["disabled"], Nn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, Pn = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, Fn = {
	key: 1,
	class: "tm-field__hint"
}, In = ["disabled"], Ln = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, Rn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, zn = { key: 0 }, Bn = { key: 1 }, Vn = { key: 2 }, Hn = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, Un = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, Wn = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, Gn = { class: "tm-mono" }, Kn = [
	"checked",
	"disabled",
	"onChange"
], qn = { class: "tm-mono" }, Jn = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Yn = {
	key: 1,
	class: "tm-field__hint"
}, Xn = /* @__PURE__ */ n({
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
		let n = e, i = t, a = C({
			get: () => n.pasteText,
			set: (e) => i("update:pasteText", e)
		});
		return (t, n) => (r(), A("section", An, [
			v("div", jn, [n[2] ||= v("div", { style: {
				display: "flex",
				"align-items": "center",
				"justify-content": "space-between",
				gap: "8px"
			} }, [v("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), v("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), o(v("textarea", {
				"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
				rows: "3",
				placeholder: "例如：\nuser-a@example.com\n1024, 1025",
				disabled: e.resolving
			}, null, 8, Mn), [[E, a.value]])]),
			v("div", Nn, [e.resolveError ? (r(), A("span", Pn, w(e.resolveError), 1)) : (r(), A("span", Fn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), v("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.resolving,
				onClick: n[1] ||= (e) => i("resolve")
			}, w(e.resolving ? "解析中…" : "解析并勾选"), 9, In)]),
			e.resolveSummary ? (r(), A("div", Ln, [
				v("div", Rn, [
					e.resolveSummary.matchedIneligible.length ? (r(), A("span", zn, [
						n[3] ||= j(" 不可选跳过：", -1),
						v("strong", null, w(e.resolveSummary.matchedIneligible.length), 1),
						n[4] ||= j(" 个 ", -1)
					])) : f("", !0),
					e.resolveSummary.notFound.length ? (r(), A("span", Bn, [
						n[5] ||= j(" 未找到：", -1),
						v("strong", null, w(e.resolveSummary.notFound.length), 1),
						n[6] ||= j(" 项 ", -1)
					])) : f("", !0),
					e.resolveSummary.ambiguous.length ? (r(), A("span", Vn, [
						n[7] ||= j(" 同名冲突：", -1),
						v("strong", null, w(e.resolveSummary.ambiguous.length), 1),
						n[8] ||= j(" 项 ", -1)
					])) : f("", !0)
				]),
				e.resolveSummary.matchedIneligible.length ? (r(), A("div", Hn, [n[9] ||= v("strong", null, "不可选明细：", -1), (r(!0), A(h, null, s(e.resolveSummary.matchedIneligible, (e) => (r(), A("div", { key: `skip:${e.account_id}` }, w(e.email) + " (#" + w(e.account_id) + ") — " + w(e.reason), 1))), 128))])) : f("", !0),
				e.resolveSummary.notFound.length ? (r(), A("div", Un, " 未找到项：" + w(e.resolveSummary.notFound.join("、")), 1)) : f("", !0),
				e.resolveSummary.ambiguous.length ? (r(), A("div", Wn, [n[11] ||= v("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (r(!0), A(h, null, s(e.resolveSummary.ambiguous, (t) => (r(), A("div", {
					key: t.input,
					style: {
						padding: "8px 10px",
						border: "1px solid var(--ui-color-border)",
						"border-radius": "7px",
						background: "var(--ui-color-surface)",
						display: "grid",
						gap: "5px"
					}
				}, [v("div", null, [n[10] ||= j("输入项：", -1), v("span", Gn, w(t.input), 1)]), (r(!0), A(h, null, s(t.candidates, (t) => (r(), A("label", {
					key: t.account.id,
					style: {
						display: "flex",
						"align-items": "center",
						gap: "8px"
					}
				}, [
					v("input", {
						type: "checkbox",
						checked: e.selectedSet.has(t.account.id),
						disabled: t.disabled,
						onChange: (e) => i("toggleCandidate", t.account.id, t.account.email, !t.disabled)
					}, null, 40, Kn),
					v("span", null, w(t.account.email), 1),
					v("span", qn, "#" + w(t.account.id), 1),
					t.account.archived ? (r(), A("span", Jn, "已归档")) : f("", !0),
					v("span", { class: g(["tm-badge", `tm-badge--${S(Sn)(t.category).tone}`]) }, w(S(Sn)(t.category).label), 3),
					t.disabled && t.reason_code ? (r(), A("span", Yn, w(S(xn)(t)), 1)) : f("", !0)
				]))), 128))]))), 128))])) : f("", !0)
			])) : f("", !0)
		]));
	}
}), Zn = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Qn = { class: "tm-banner__copy" }, $n = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, er = ["disabled"], tr = { class: "tm-field__hint tm-tabular" }, nr = ["aria-busy"], rr = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, ir = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, ar = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, or = [
	"checked",
	"disabled",
	"onChange"
], sr = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, cr = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, lr = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, ur = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, dr = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, fr = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, pr = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, mr = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, hr = {
	key: 0,
	class: "tm-cell-sub"
}, gr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, _r = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, vr = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, yr = ["disabled"], br = { class: "tm-field__hint tm-tabular" }, xr = ["disabled"], Sr = /* @__PURE__ */ n({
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
		return (t, i) => (r(), A(h, null, [
			e.loadError ? (r(), A("div", Zn, [v("div", Qn, w(e.loadError), 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[0] ||= (e) => n("retry")
			}, "重试")])) : f("", !0),
			v("div", $n, [v("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !e.selectableOnPage.length,
				onClick: i[1] ||= (e) => n("toggleSelectAllPage")
			}, w(e.allPageSelectableChecked ? "取消勾选本页可选" : `全选本页可选 (${e.selectableOnPage.length})`), 9, er), v("span", tr, " 共 " + w(e.total) + " 条候选 · 第 " + w(e.page) + " / " + w(e.totalPages) + " 页 ", 1)]),
			v("div", {
				class: "tm-candidate-list",
				"aria-busy": e.loading
			}, [e.loading && !e.items.length ? (r(), A("div", rr, " 正在加载候选账号… ")) : e.items.length ? f("", !0) : (r(), A("div", ir, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (r(!0), A(h, null, s(e.items, (t) => (r(), A("label", {
				key: t.account.id,
				class: g(["tm-candidate-row", { "is-disabled": t.disabled }])
			}, [v("div", ar, [v("input", {
				type: "checkbox",
				checked: e.selectedSet.has(t.account.id),
				disabled: t.disabled,
				onChange: (e) => n("toggleCandidate", t.account.id, t.account.email, !t.disabled)
			}, null, 40, or), v("div", sr, [v("div", cr, [
				v("span", null, w(t.account.email), 1),
				v("span", lr, "#" + w(t.account.id), 1),
				t.account.archived ? (r(), A("span", ur, "已归档")) : f("", !0),
				t.has_access_token ? (r(), A("span", dr, "Token")) : f("", !0),
				t.has_password ? (r(), A("span", fr, "密码")) : f("", !0),
				t.totp_enabled ? (r(), A("span", pr, "2FA")) : f("", !0),
				t.email_status === "invalid" ? (r(), A("span", mr, "邮箱失效")) : f("", !0)
			]), t.disabled || t.other_teams.length ? (r(), A("div", hr, w(S(xn)(t)), 1)) : f("", !0)])]), v("div", gr, [t.category === "another_team" && t.other_teams.length ? (r(), A("span", _r, w(t.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : f("", !0), v("span", { class: g(["tm-badge", `tm-badge--${S(Sn)(t.category).tone}`]) }, w(S(Sn)(t.category).label), 3)])], 2))), 128))], 8, nr),
			e.totalPages > 1 ? (r(), A("div", vr, [
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page <= 1 || e.loading,
					onClick: i[2] ||= (t) => n("goPage", e.page - 1)
				}, " 上一页 ", 8, yr),
				v("span", br, w(e.page) + " / " + w(e.totalPages), 1),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page >= e.totalPages || e.loading,
					onClick: i[3] ||= (t) => n("goPage", e.page + 1)
				}, " 下一页 ", 8, xr)
			])) : f("", !0)
		], 64));
	}
}), Cr = ["aria-busy"], wr = { class: "tm-dialog__head" }, Tr = { class: "tm-dialog__desc" }, Er = { class: "tm-mono" }, Dr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, Or = ["disabled"], kr = { class: "tm-dialog__body" }, Ar = { class: "tm-dialog__foot" }, jr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, Mr = { class: "tm-tabular" }, Nr = ["disabled"], Pr = { class: "tm-dialog__foot-right" }, Fr = ["disabled"], Ir = /* @__PURE__ */ n({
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
		let n = e, i = t, o = k();
		R(o, () => n.open && n.visible, () => n.visible);
		let s = Cn(n), { searchQuery: c, scopeUnassignedOnly: l, filterHasToken: p, filterHasPassword: m, filterTotpEnabled: g, filterIncludeArchived: y, page: C, total: T, loading: E, loadError: D, items: O, isActiveDialog: M, totalPages: N, fetchCandidates: P, triggerFilterReload: F, scheduleSearch: I, clearSearch: L, goPage: z } = s, B = wn(O), { selectedIds: V, expectedEmails: H, selectedSet: U, selectableOnPage: W, allPageSelectableChecked: ee, clearSelection: te, toggleCandidate: G, toggleSelectAllPage: ne } = B, K = Tn(n, M, B.addSelection, (e) => i("notify", e)), { showPastePanel: q, pasteText: J, resolving: Y, resolveError: X, resolveSummary: Z, resolvePastedValues: re } = K;
		function ie() {
			s.abortCandidates(), K.abortResolve(), E.value = !1, Y.value = !1;
		}
		function ae() {
			ie(), c.value = "", l.value = !0, p.value = !1, m.value = !1, g.value = !1, y.value = !1, C.value = 1, T.value = 0, O.value = [], D.value = "", te(), q.value = !1, J.value = "", X.value = "", Z.value = null;
		}
		function oe() {
			n.team && i("openAdvancedInAccounts", {
				team_id: n.team.id,
				effective_name: n.team.display_name || n.team.name || n.team.workspace_id
			});
		}
		function se() {
			V.value.length && i("confirmCandidates", {
				accountIds: [...V.value],
				expectedEmails: { ...H }
			});
		}
		function ce() {
			ie(), i("close");
		}
		function le(e) {
			let t = o.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && ce();
		}
		return a(() => [M.value, n.team?.id], ([e]) => {
			e ? (ae(), P()) : ie();
		}, { immediate: !0 }), b(() => {
			ie();
		}), (t, n) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: o,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": S(E) || S(Y),
			onCancel: x(ce, ["prevent"]),
			onClick: le
		}, [
			v("div", wr, [v("div", null, [
				n[12] ||= v("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				n[13] ||= v("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				v("p", Tr, [e.team ? (r(), A(h, { key: 0 }, [
					n[9] ||= j(" 目标 Team：", -1),
					v("strong", null, w(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[10] ||= j(" （", -1),
					v("span", Er, w(e.team.workspace_id), 1),
					n[11] ||= j("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : f("", !0)])
			]), v("div", Dr, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: oe
			}, " 去账号页高级筛选选人 → ", 8, Or), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: ce
			}, " × ")])]),
			v("div", kr, [
				u(kn, {
					"search-query": S(c),
					"onUpdate:searchQuery": n[0] ||= (e) => d(c) ? c.value = e : null,
					"scope-unassigned-only": S(l),
					"onUpdate:scopeUnassignedOnly": n[1] ||= (e) => d(l) ? l.value = e : null,
					"filter-has-token": S(p),
					"onUpdate:filterHasToken": n[2] ||= (e) => d(p) ? p.value = e : null,
					"filter-has-password": S(m),
					"onUpdate:filterHasPassword": n[3] ||= (e) => d(m) ? m.value = e : null,
					"filter-totp-enabled": S(g),
					"onUpdate:filterTotpEnabled": n[4] ||= (e) => d(g) ? g.value = e : null,
					"filter-include-archived": S(y),
					"onUpdate:filterIncludeArchived": n[5] ||= (e) => d(y) ? y.value = e : null,
					"show-paste-panel": S(q),
					"onUpdate:showPastePanel": n[6] ||= (e) => d(q) ? q.value = e : null,
					onSearch: S(I),
					onReload: S(F),
					onClear: S(L)
				}, null, 8, [
					"search-query",
					"scope-unassigned-only",
					"filter-has-token",
					"filter-has-password",
					"filter-totp-enabled",
					"filter-include-archived",
					"show-paste-panel",
					"onSearch",
					"onReload",
					"onClear"
				]),
				S(q) ? (r(), _(Xn, {
					key: 0,
					"paste-text": S(J),
					"onUpdate:pasteText": n[7] ||= (e) => d(J) ? J.value = e : null,
					resolving: S(Y),
					"resolve-error": S(X),
					"resolve-summary": S(Z),
					"selected-set": S(U),
					onResolve: S(re),
					onToggleCandidate: S(G)
				}, null, 8, [
					"paste-text",
					"resolving",
					"resolve-error",
					"resolve-summary",
					"selected-set",
					"onResolve",
					"onToggleCandidate"
				])) : f("", !0),
				u(Sr, {
					items: S(O),
					loading: S(E),
					"load-error": S(D),
					page: S(C),
					total: S(T),
					"total-pages": S(N),
					"selected-set": S(U),
					"selectable-on-page": S(W),
					"all-page-selectable-checked": S(ee),
					onRetry: S(P),
					onToggleCandidate: S(G),
					onToggleSelectAllPage: S(ne),
					onGoPage: S(z)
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
			v("div", Ar, [v("div", jr, [v("strong", Mr, "已选 " + w(S(V).length) + " 个候选账号", 1), v("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !S(V).length,
				onClick: n[8] ||= (...e) => S(te) && S(te)(...e)
			}, " 清空已选 ", 8, Nr)]), v("div", Pr, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: ce
			}, "取消"), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !S(V).length,
				onClick: se
			}, " 下一步：本地预览与席位核对 ", 8, Fr)])])
		], 40, Cr));
	}
});
// src/features/teams/useTeamVisibility.ts
function Lr(e) {
	let t = typeof document > "u" ? null : document, n = k(!t?.hidden), r = () => {
		n.value = !t?.hidden;
	};
	return t?.addEventListener("visibilitychange", r), l(() => t?.removeEventListener("visibilitychange", r)), C(() => e() && n.value);
}
// src/features/teams/useTeamPolling.ts
function Rr(e) {
	let t = Math.max(500, e.intervalMs ?? 3e3), n = k(!1), r = Lr(e.visible), i = k(0), o, s = !1, c = !1, u = 0, d;
	function f() {
		o !== void 0 && (clearTimeout(o), o = void 0), n.value = !1;
	}
	function p() {
		return !c && r.value && e.shouldPoll();
	}
	function m(e) {
		f(), p() && e === u && (n.value = !0, o = setTimeout(() => {
			o = void 0, !p() || e !== u ? n.value = !1 : h(e);
		}, t));
	}
	async function h(t, r = e.onPoll) {
		if (p() && t === u) {
			if (s) d = {
				epoch: t,
				poll: r
			};
			else {
				s = !0, n.value = !0;
				try {
					await r();
				} finally {
					s = !1;
					let e = d;
					d = void 0, e?.epoch === u && p() ? h(e.epoch, e.poll) : p() ? o === void 0 && m(u) : n.value = !1;
				}
			}
		}
	}
	async function g(e) {
		f(), u += 1, await h(u, e);
	}
	function _() {
		d = void 0, u += 1, f();
	}
	function v(t) {
		p() ? t ? e.onResume === !1 ? m(u) : g(e.onResume) : o === void 0 && !s && m(u) : _();
	}
	return a(r, (e) => {
		e || (_(), i.value += 1);
	}, { flush: "sync" }), a([
		r,
		i,
		() => e.shouldPoll()
	], ([e, t], [n, r]) => {
		v(e && (n === !1 || r !== void 0 && r !== t));
	}, { immediate: !0 }), l(() => {
		c = !0, _();
	}), {
		isPolling: n,
		triggerNow: g,
		stop: _
	};
}
// src/features/teams/teamInvitationFilters.ts
var zr = [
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
], Br = [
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
], Vr = Object.entries(Me).map(([e, t]) => ({
	value: e,
	label: t
})), Hr = Object.entries(Ie).map(([e, t]) => ({
	value: e,
	label: t
}));
function Ur(e) {
	let t = [];
	return e.join_request_id && t.push({
		key: "join_request_id",
		label: `入组批次：#${e.join_request_id}`,
		removeLabel: "清除批次过滤"
	}), e.q && t.push({
		key: "q",
		label: `关键词：${e.q}`,
		removeLabel: "清除关键词筛选"
	}), e.invitation_state && t.push({
		key: "invitation_state",
		label: `邀请状态：${je(e.invitation_state)}`,
		removeLabel: "清除邀请状态筛选"
	}), e.membership_state && t.push({
		key: "membership_state",
		label: `成员状态：${Oe(e.membership_state)}`,
		removeLabel: "清除成员状态筛选"
	}), e.execution_status && t.push({
		key: "execution_status",
		label: `执行状态：${Pe(e.execution_status)}`,
		removeLabel: "清除执行状态筛选"
	}), e.stage && t.push({
		key: "stage",
		label: `阶段：${Le(e.stage)}`,
		removeLabel: "清除阶段筛选"
	}), t;
}
// src/features/teams/useTeamInvitationSelection.ts
function Wr(e) {
	let t = k(/* @__PURE__ */ new Set()), n = k(/* @__PURE__ */ new Set()), r = C(() => e.value.length > 0 && e.value.every((e) => t.value.has(e.id))), i = C(() => !r.value && e.value.some((e) => t.value.has(e.id))), a = C(() => t.value.size ? n.value.size === 0 : e.value.some((e) => !He(e))), o = C(() => {
		let r = t.value.size, i = n.value.size;
		return r && i ? i === r ? "批量重试发送" : "批量重试处理" : !r && e.value.length && e.value.every(He) ? "批量重试发送" : "批量重跑";
	});
	function s(r) {
		let i = new Set(t.value), a = new Set(n.value);
		for (let t of e.value) r ? (i.add(t.id), He(t) && a.add(t.id)) : (i.delete(t.id), a.delete(t.id));
		t.value = i, n.value = a;
	}
	function c(e, r) {
		let i = new Set(t.value), a = new Set(n.value);
		r ? (i.add(e.id), He(e) && a.add(e.id)) : (i.delete(e.id), a.delete(e.id)), t.value = i, n.value = a;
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
// src/features/teams/useTeamPagination.ts
var Gr = "列表结果已变化，请刷新后重试。";
function Kr(e, n, r) {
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
		let { page: i, page_size: a } = e, o = await t(i);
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
		t !== e.page_size && (e.page_size = t, e.page = 1, c());
	}
	return b(o), {
		setPage: u,
		setSize: d,
		scheduleRead: c,
		startRead: s,
		readPage: l,
		cancel: o
	};
}
// src/features/teams/useTeamSearch.ts
function qr(e, t) {
	let n = k(e()), r, i = !1;
	function a() {
		clearTimeout(r), r = void 0;
	}
	function o(r) {
		if (i || r?.isComposing || r?.keyCode === 229) return;
		r?.preventDefault(), a();
		let o = n.value.trim();
		o !== e() && t(o);
	}
	function s(t) {
		t.target instanceof HTMLInputElement && (n.value = t.target.value, a(), !i && !t.isComposing && n.value.trim() !== e() && (r = setTimeout(() => o(), 250)));
	}
	function c() {
		i = !0, a();
	}
	function l(e) {
		i = !1, s(e);
	}
	function u() {
		r !== void 0 && o();
	}
	function d(e = "") {
		a(), i = !1, n.value = e;
	}
	return b(a), {
		searchDraft: n,
		setSearchDraft: s,
		resetSearchDraft: d,
		submitSearch: o,
		flushPendingSearch: u,
		compositionStart: c,
		compositionEnd: l
	};
}
// src/features/teams/useTeamInvitationsList.ts
function Jr(t, n) {
	let r = Lr(() => t.visible), i = e({
		page: 1,
		page_size: 20,
		q: "",
		invitation_state: "",
		membership_state: "",
		execution_status: "",
		stage: "",
		join_request_id: t.joinRequestId || ""
	}), o = k(!1), s = k(!1), c = k(""), l = k([]), u = k(0), d = k({}), f = k(t.joinRequestId || ""), p = k(!!t.joinRequestId), m = k(/* @__PURE__ */ new Set()), h = Wr(l), { clearSelection: g } = h, _ = C(() => Ur(i)), v = null, y = 0;
	function x() {
		y += 1, v?.abort(), v = null;
	}
	let S = Kr(i, U, x), w = 0;
	function T() {
		let e = t.teamId, n = w;
		return {
			teamId: e,
			current: () => n === w && e === t.teamId
		};
	}
	let E = C(() => _.value.length > 0);
	function D(e) {
		e === "q" ? R() : (e === "join_request_id" ? (i.join_request_id = "", n.clearJoinRequest()) : e === "invitation_state" ? i.invitation_state = "" : e === "membership_state" ? i.membership_state = "" : e === "execution_status" ? i.execution_status = "" : e === "stage" && (i.stage = ""), i.page = 1, S.scheduleRead());
	}
	function O() {
		N(), i.q = "", i.invitation_state = "", i.membership_state = "", i.execution_status = "", i.stage = "", i.join_request_id && (i.join_request_id = "", n.clearJoinRequest()), i.page = 1, S.scheduleRead();
	}
	function A(e) {
		i.q = e, i.page = 1, S.scheduleRead();
	}
	let { searchDraft: j, setSearchDraft: M, resetSearchDraft: N, submitSearch: P, flushPendingSearch: F, compositionStart: I, compositionEnd: L } = qr(() => i.q, A);
	function R() {
		N(), i.q && A("");
	}
	function z(e, t) {
		i[e] = t, i.page = 1, S.scheduleRead();
	}
	function B(e, t) {
		i[e] = t, i.page = 1, S.scheduleRead();
	}
	let { setPage: V, setSize: H } = S;
	async function U(e = {}) {
		if (!S.startRead(e.silent) || !r.value || !t.teamId) return;
		v?.abort();
		let n = new AbortController();
		v = n;
		let a = ++y, s = t.teamId;
		e.silent || (o.value = !0), c.value = "";
		let m = {
			page_size: i.page_size,
			include_facets: String(e.includeFacets ?? 1),
			...i.q ? { q: i.q } : {},
			...i.invitation_state ? { invitation_state: i.invitation_state } : {},
			...i.membership_state ? { membership_state: i.membership_state } : {},
			...i.execution_status ? { execution_status: i.execution_status } : {},
			...i.stage ? { stage: i.stage } : {},
			...i.join_request_id ? { join_request_id: i.join_request_id } : {}
		}, h = () => !n.signal.aborted && a === y && t.teamId === s;
		try {
			let r = await S.readPage((e) => t.api.listInvitations(s, {
				...m,
				page: e
			}, n.signal), h, {
				silent: e.silent,
				clearRows: () => {
					l.value = [];
				}
			});
			if (!r || !h()) return;
			let i = r.response;
			l.value = r.outOfRange ? [] : i.items, r.outOfRange && (c.value = Gr), u.value = i.total;
			let a = f.value;
			if (a && !r.outOfRange) {
				let e = await t.api.getJoinRequest(s, a, {
					page: 1,
					page_size: 1
				}, n.signal);
				if (!h()) return;
				f.value === a && (p.value = ["preparing", ...Ne].includes(e.request.status));
			}
			i.facets && Object.keys(i.facets).length > 0 && (d.value = i.facets);
		} catch (t) {
			if (!h()) return;
			let n = t instanceof Error ? t.message : "加载邀请与入组记录失败";
			e.silent || (c.value = n);
		} finally {
			v === n && (v = null), a === y && (o.value = !1);
		}
	}
	function W() {
		i.invitation_state = "", i.membership_state = "", i.page = 1, n.closeFilters(), S.scheduleRead();
	}
	function ee() {
		i.execution_status = "", i.stage = "", i.page = 1, n.closeFilters(), S.scheduleRead();
	}
	return Rr({
		visible: () => t.visible,
		shouldPoll: () => p.value || l.value.some((e) => Ne.has(e.latest_execution.status)),
		onPoll: async () => {
			let e = t.teamId, i = y, a = U({
				silent: !0,
				includeFacets: 0
			}), o = y;
			await a, o !== i && r.value && t.teamId === e && o === y && n.refreshTeam();
		},
		onResume: !1,
		intervalMs: 3e3
	}), a([() => t.teamId, () => t.joinRequestId], ([e, t], [n]) => {
		let r = t || "", a = e !== n;
		(a || r !== i.join_request_id) && (a && (w += 1, m.value = /* @__PURE__ */ new Set(), s.value = !1, N(i.q), g(), l.value = [], u.value = 0, d.value = {}), i.join_request_id = r, f.value = r, p.value = !!r, i.page = 1, n === void 0 ? U() : S.scheduleRead());
	}, { immediate: !0 }), a(r, (e) => {
		e ? S.scheduleRead(F) : (S.cancel(), x(), o.value = !1);
	}, { flush: "sync" }), b(() => {
		w += 1, x();
	}), {
		setSearchDraft: M,
		submitSearch: P,
		compositionStart: I,
		compositionEnd: L,
		query: i,
		searchDraft: j,
		loading: o,
		bulkBusy: s,
		error: c,
		items: l,
		total: u,
		facets: d,
		trackedRequestId: f,
		requestActive: p,
		actingIds: m,
		...h,
		activeFilterChips: _,
		isFiltered: E,
		operationScope: T,
		fetchInvitations: U,
		removeFilter: D,
		clearAllFilters: O,
		clearSearch: R,
		applyBusinessFilter: z,
		applyExecutionFilter: B,
		handlePageChange: V,
		handleSizeChange: H,
		clearBusinessFilters: W,
		clearExecutionFilters: ee
	};
}
// src/features/teams/useTeamInvitationActions.ts
function Yr(e, t, n) {
	let { actingIds: r, bulkBusy: i, trackedRequestId: a, requestActive: o, selectedIds: s, selectedInviteOnlyIds: c, bulkRetryLabel: l, operationScope: u, clearSelection: d, fetchInvitations: f } = t;
	async function p(t) {
		if (He(t)) return;
		let i = u(), s = new Set(r.value);
		s.add(t.id), r.value = s;
		try {
			let r = await e.api.continueInvitation(i.teamId, t.id);
			if (!i.current()) return;
			a.value = r.id, o.value = !0, e.callbacks.notify(r.reused ? `已复用当前进行中的入组执行（${t.email_snapshot}）` : `已受理继续加入（${t.email_snapshot}）`), await f({
				silent: !0,
				includeFacets: 0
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
			a.value = r.id, o.value = !0, e.callbacks.notify(r.reused ? `已复用当前活跃执行（${t.email_snapshot}）` : He(t) ? `已受理重新发送邀请（${t.email_snapshot}），由对方自行接受` : `已创建重跑任务（${t.email_snapshot}）`), await f({
				silent: !0,
				includeFacets: 0
			}), i.current() && n();
		} catch (n) {
			if (!i.current()) return;
			e.callbacks.notify(n instanceof Error ? n.message : He(t) ? "重试发送提交失败" : "重跑提交失败");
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
				includeFacets: 0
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
				includeFacets: 0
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
// src/features/teams/TeamInvitationsFilters.vue?vue&type=script&setup=true&lang.ts
var Xr = { scope: "col" }, Zr = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, Qr = [
	"checked",
	"indeterminate",
	"disabled"
], $r = { scope: "col" }, ei = { style: {
	display: "grid",
	gap: "10px"
} }, ti = { class: "tm-field" }, ni = ["value"], ri = ["value"], ii = { class: "tm-field" }, ai = ["value"], oi = ["value"], si = { class: "list-filter-actions" }, ci = { scope: "col" }, li = { style: {
	display: "grid",
	gap: "10px"
} }, ui = { class: "tm-field" }, di = ["value"], fi = ["value"], pi = { class: "tm-field" }, mi = ["value"], hi = ["value"], gi = { class: "list-filter-actions" }, _i = { scope: "col" }, vi = { scope: "col" }, yi = /* @__PURE__ */ n({
	__name: "TeamInvitationsFilters",
	props: {
		query: {},
		facets: {},
		visible: { type: Boolean },
		openFilter: {},
		pageSelected: { type: Boolean },
		pageIndeterminate: { type: Boolean },
		empty: { type: Boolean }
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
		let n = e, a = t;
		function o(e, t) {
			let r = n.facets[e];
			if (!r) return null;
			let i = r.find((e) => e.value === t);
			return i ? i.count : null;
		}
		return (t, n) => (r(), A("thead", null, [v("tr", null, [
			v("th", Xr, [v("span", Zr, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页邀请记录",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.empty,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, Qr), n[21] ||= v("span", null, "目标账号", -1)]), u(G, {
				label: "目标账号",
				onStart: n[1] ||= (e) => a("resize", 0, e),
				onNudge: n[2] ||= (e) => a("nudge", 0, e)
			})]),
			v("th", $r, [u(B, {
				label: "业务事实",
				active: !!(e.query.invitation_state || e.query.membership_state),
				summary: [e.query.invitation_state ? S(je)(e.query.invitation_state) : "", e.query.membership_state ? S(Oe)(e.query.membership_state) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "business",
				"onUpdate:open": n[7] ||= (e) => a("filter", e ? "business" : null)
			}, {
				default: i(() => [v("div", ei, [
					v("label", ti, [n[23] ||= v("span", { class: "tm-field__label" }, "邀请状态", -1), v("select", {
						value: e.query.invitation_state,
						"aria-label": "筛选邀请状态",
						onChange: n[3] ||= (e) => a("business", "invitation_state", e.target.value)
					}, [n[22] ||= v("option", { value: "" }, "全部邀请状态", -1), (r(!0), A(h, null, s(S(zr), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("invitation_state", e.value) === null ? "" : ` (${o("invitation_state", e.value)})`), 9, ri))), 128))], 40, ni)]),
					v("label", ii, [n[25] ||= v("span", { class: "tm-field__label" }, "成员状态", -1), v("select", {
						value: e.query.membership_state,
						"aria-label": "筛选成员状态",
						onChange: n[4] ||= (e) => a("business", "membership_state", e.target.value)
					}, [n[24] ||= v("option", { value: "" }, "全部成员状态", -1), (r(!0), A(h, null, s(S(Br), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("membership_state", e.value) === null ? "" : ` (${o("membership_state", e.value)})`), 9, oi))), 128))], 40, ai)]),
					v("div", si, [v("button", {
						type: "button",
						onClick: n[5] ||= (e) => a("clear-business")
					}, " 清除 "), v("button", {
						type: "button",
						class: "list-filter-primary",
						onClick: n[6] ||= (e) => a("filter", null)
					}, "完成")])
				])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			]), u(G, {
				label: "业务事实",
				onStart: n[8] ||= (e) => a("resize", 1, e),
				onNudge: n[9] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", ci, [u(B, {
				label: "执行与阶段",
				active: !!(e.query.execution_status || e.query.stage),
				summary: [e.query.execution_status ? S(Pe)(e.query.execution_status) : "", e.query.stage ? S(Le)(e.query.stage) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "execution",
				"onUpdate:open": n[14] ||= (e) => a("filter", e ? "execution" : null)
			}, {
				default: i(() => [v("div", li, [
					v("label", ui, [n[27] ||= v("span", { class: "tm-field__label" }, "执行状态", -1), v("select", {
						value: e.query.execution_status,
						"aria-label": "筛选执行状态",
						onChange: n[10] ||= (e) => a("execution", "execution_status", e.target.value)
					}, [n[26] ||= v("option", { value: "" }, "全部执行状态", -1), (r(!0), A(h, null, s(S(Vr), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("execution_status", e.value) === null ? "" : ` (${o("execution_status", e.value)})`), 9, fi))), 128))], 40, di)]),
					v("label", pi, [n[29] ||= v("span", { class: "tm-field__label" }, "当前阶段", -1), v("select", {
						value: e.query.stage,
						"aria-label": "筛选当前阶段",
						onChange: n[11] ||= (e) => a("execution", "stage", e.target.value)
					}, [n[28] ||= v("option", { value: "" }, "全部阶段", -1), (r(!0), A(h, null, s(S(Hr), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("stage", e.value) === null ? "" : ` (${o("stage", e.value)})`), 9, hi))), 128))], 40, mi)]),
					v("div", gi, [v("button", {
						type: "button",
						onClick: n[12] ||= (e) => a("clear-execution")
					}, " 清除 "), v("button", {
						type: "button",
						class: "list-filter-primary",
						onClick: n[13] ||= (e) => a("filter", null)
					}, "完成")])
				])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			]), u(G, {
				label: "执行与阶段",
				onStart: n[15] ||= (e) => a("resize", 2, e),
				onNudge: n[16] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", _i, [n[30] ||= j(" 结果摘要 ", -1), u(G, {
				label: "结果摘要",
				onStart: n[17] ||= (e) => a("resize", 3, e),
				onNudge: n[18] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", vi, [n[31] ||= j(" 时间 ", -1), u(G, {
				label: "时间",
				onStart: n[19] ||= (e) => a("resize", 4, e),
				onNudge: n[20] ||= (e) => a("nudge", 4, e)
			})]),
			n[32] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), bi = { "data-label": "目标账号" }, xi = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Si = ["aria-label", "checked"], Ci = { class: "tm-cell-stack" }, wi = { class: "tm-cell-primary" }, Ti = ["title"], Ei = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Di = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Oi = { "data-label": "业务事实" }, ki = { class: "tm-cell-stack" }, Ai = { class: "tm-cell-primary" }, ji = { class: "tm-cell-sub" }, Mi = { "data-label": "执行与阶段" }, Ni = { class: "tm-cell-stack" }, Pi = { class: "tm-cell-primary" }, Fi = {
	key: 0,
	class: "tm-badge__dot"
}, Ii = ["title"], Li = { "data-label": "结果摘要" }, Ri = { key: 0 }, zi = { class: "tm-mono" }, Bi = { "data-label": "时间" }, Vi = { class: "tm-cell-stack" }, Hi = { class: "tm-cell-sub" }, Ui = { class: "tm-cell-sub" }, Wi = { "data-label": "操作" }, Gi = { class: "tm-row-actions" }, Ki = ["disabled"], qi = ["disabled"], Ji = {
	key: 3,
	class: "tm-cell-sub"
}, Yi = /* @__PURE__ */ n({
	__name: "TeamInvitationRow",
	props: {
		row: {},
		selected: { type: Boolean },
		acting: { type: Boolean },
		formatDateTime: {}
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
		function a(e) {
			return `tm-badge--${e}`;
		}
		return (t, o) => (r(), A("tr", { class: g({ "is-selected": e.selected }) }, [
			v("td", bi, [v("div", xi, [v("input", {
				type: "checkbox",
				style: { "margin-top": "3px" },
				"aria-label": `选择邀请记录 ${e.row.email_snapshot}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.row, t.target.checked)
			}, null, 40, Si), v("div", Ci, [v("div", wi, [v("span", { title: e.row.email_snapshot || void 0 }, w(e.row.email_snapshot || e.row.account?.email || "未返回"), 9, Ti)]), v("div", Ei, [e.row.account?.id ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn tm-tabular",
				onClick: o[1] ||= (t) => n("account", e.row.account.id)
			}, " #" + w(e.row.account?.id), 1)) : (r(), A(h, { key: 1 }, [o[5] ||= v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), o[6] ||= v("span", null, "非本系统管理", -1)], 64)), e.row.account?.archived ? (r(), A("span", Di, "已归档")) : f("", !0)])])])]),
			v("td", Oi, [v("div", ki, [v("div", Ai, [v("span", { class: g(["tm-badge", a(S(Ve)(e.row).tone)]) }, w(S(Ve)(e.row).primary), 3)]), v("div", ji, w(S(Ve)(e.row).secondary), 1)])]),
			v("td", Mi, [v("div", Ni, [v("div", Pi, [v("span", { class: g(["tm-badge", a(S(Ue)(e.row).tone)]) }, [S(Ne).has(e.row.latest_execution.status) ? (r(), A("span", Fi)) : f("", !0), j(" " + w(S(Ue)(e.row).primary), 1)], 2)]), v("div", {
				class: "tm-cell-sub",
				title: S(Ue)(e.row).secondary
			}, w(S(Ue)(e.row).secondary), 9, Ii)])]),
			v("td", Li, [u(ne, {
				label: S(We)(e.row).label,
				secondary: S(We)(e.row).secondary,
				tone: S(We)(e.row).tone,
				title: S(We)(e.row).detail || S(We)(e.row).label
			}, M({ _: 2 }, [S(We)(e.row).detail ? {
				name: "details",
				fn: i(() => [e.row.latest_execution.error_info?.code ? (r(), A("p", Ri, [o[7] ||= j(" 原因码：", -1), v("span", zi, w(e.row.latest_execution.error_info?.code), 1)])) : f("", !0), v("p", null, w(S(We)(e.row).detail), 1)]),
				key: "0"
			} : void 0]), 1032, [
				"label",
				"secondary",
				"tone",
				"title"
			])]),
			v("td", Bi, [v("div", Vi, [v("div", Hi, " 核验于：" + w(e.row.last_verified_at ? e.formatDateTime(e.row.last_verified_at) : "—"), 1), v("div", Ui, " 更新于：" + w(e.formatDateTime(e.row.updated_at)), 1)])]),
			v("td", Wi, [v("div", Gi, [
				e.row.actions.continue.enabled && !S(He)(e.row) ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					disabled: e.acting,
					onClick: o[2] ||= (t) => n("continue", e.row)
				}, " 继续加入 ", 8, Ki)) : f("", !0),
				e.row.actions.retry.enabled ? (r(), A("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.acting,
					onClick: o[3] ||= (t) => n("retry", e.row)
				}, w(S(He)(e.row) ? "重试发送" : "重跑"), 9, qi)) : f("", !0),
				e.row.actions.view_task.enabled && e.row.latest_execution.task_id ? (r(), A("button", {
					key: 2,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--ghost",
					onClick: o[4] ||= (t) => n("task", e.row.latest_execution.task_id, e.row.latest_execution.run_id)
				}, " 查看任务 ")) : f("", !0),
				(!e.row.actions.continue.enabled || S(He)(e.row)) && !e.row.actions.retry.enabled && !(e.row.actions.view_task.enabled && e.row.latest_execution.task_id) ? (r(), A("span", Ji, " — ")) : f("", !0)
			])])
		], 2));
	}
}), Xi = ["aria-busy"], Zi = /* @__PURE__ */ n({
	__name: "TeamInvitationsTable",
	props: {
		items: {},
		query: {},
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
		formatDateTime: {}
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = te({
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
		return (t, d) => (r(), A("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "邀请与入组表格，可横向滚动",
			"aria-busy": e.loading
		}, [v("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: D({ "--ui-table-width": `${S(o)}px` })
		}, [
			d[13] ||= v("caption", { class: "ui-sr-only" }, "工作区邀请记录与入组状态（严格六列）", -1),
			v("colgroup", null, [(r(!0), A(h, null, s(S(a), (e, t) => (r(), A("col", {
				key: t,
				style: D({ width: `${e}px` })
			}, null, 4))), 128))]),
			u(yi, {
				query: e.query,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				"page-selected": e.pageSelected,
				"page-indeterminate": e.pageIndeterminate,
				empty: !e.items.length,
				onSelectPage: d[0] ||= (e) => n("select-page", e),
				onFilter: d[1] ||= (e) => n("filter", e),
				onBusiness: d[2] ||= (e, t) => n("business", e, t),
				onExecution: d[3] ||= (e, t) => n("execution", e, t),
				onClearBusiness: d[4] ||= (e) => n("clear-business"),
				onClearExecution: d[5] ||= (e) => n("clear-execution"),
				onResize: S(c),
				onNudge: S(l)
			}, null, 8, [
				"query",
				"facets",
				"visible",
				"open-filter",
				"page-selected",
				"page-indeterminate",
				"empty",
				"onResize",
				"onNudge"
			]),
			v("tbody", null, [(r(!0), A(h, null, s(e.items, (t) => (r(), _(Yi, {
				key: t.id,
				row: t,
				selected: e.selectedIds.has(t.id),
				acting: e.actingIds.has(t.id),
				"format-date-time": e.formatDateTime,
				onSelect: d[6] ||= (e, t) => n("select", e, t),
				onContinue: d[7] ||= (e) => n("continue", e),
				onRetry: d[8] ||= (e) => n("retry", e),
				onTask: d[9] ||= (e, t) => n("task", e, t),
				onAccount: d[10] ||= (e) => n("account", e)
			}, null, 8, [
				"row",
				"selected",
				"acting",
				"format-date-time"
			]))), 128)), e.items.length ? f("", !0) : (r(), _(ee, {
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
				onRetry: d[12] ||= (e) => n("refresh")
			}, {
				default: i(() => [!e.loading && !e.error && e.isFiltered ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: d[11] ||= (e) => n("clear-filters")
				}, " 清除筛选条件 ")) : f("", !0)]),
				_: 1
			}, 8, [
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 4)], 8, Xi));
	}
}), Qi = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, $i = { class: "ui-list-count" }, ea = { key: 0 }, ta = { class: "tm-search-box" }, na = ["value"], ra = ["disabled"], ia = ["disabled"], aa = ["disabled"], oa = {
	key: 0,
	class: "ui-list-bulkbar"
}, sa = { class: "ui-list-bulkbar__count" }, ca = /* @__PURE__ */ n({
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
		let a = e, o = n, s = k(null), c = () => o("refresh-team"), l = Jr(a, {
			clearJoinRequest: () => o("clear-join-request"),
			refreshTeam: c,
			closeFilters: () => {
				s.value = null;
			}
		}), { query: d, searchDraft: p, loading: h, bulkBusy: g, error: _, items: y, total: b, facets: x, selectedIds: C, actingIds: T, pageSelected: E, pageIndeterminate: D, showBulkContinue: O, bulkRetryLabel: M, activeFilterChips: N, isFiltered: P, toggleSelectAllPage: F, toggleSelectRow: I, clearSelection: L, fetchInvitations: R, removeFilter: z, clearAllFilters: B, clearSearch: W, applyBusinessFilter: ee, applyExecutionFilter: te, handlePageChange: G, handleSizeChange: ne, submitSearch: K, setSearchDraft: q, compositionStart: J, compositionEnd: Y, clearBusinessFilters: X, clearExecutionFilters: Z } = l, { handleContinueRow: re, handleRetryRow: ie, handleBulkContinue: ae, handleBulkRetry: oe } = Yr(a, l, c);
		return t({ refresh: () => R() }), (t, n) => (r(), A("section", Qi, [
			u(U, { filtered: S(P) }, {
				actions: i(() => [
					S(O) ? (r(), A("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !S(C).size || S(g),
						onClick: n[5] ||= (e) => void S(ae)()
					}, w(S(g) ? "处理中…" : "批量继续加入"), 9, ra)) : f("", !0),
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !S(C).size || S(g),
						onClick: n[6] ||= (e) => void S(oe)()
					}, w(S(M)), 9, ia),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(h),
						onClick: n[7] ||= (e) => void S(R)()
					}, w(S(h) ? "刷新中…" : "刷新"), 9, aa)
				]),
				default: i(() => [
					v("span", $i, [j(" 共 " + w(S(b).toLocaleString()) + " 条邀请记录 ", 1), S(C).size ? (r(), A("small", ea, "已选 " + w(S(C).size) + " 项", 1)) : f("", !0)]),
					v("div", ta, [
						n[15] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						v("input", {
							value: S(p),
							type: "search",
							"aria-label": "搜索邀请记录",
							placeholder: "搜索邮箱 / 本地账号 ID",
							onInput: n[0] ||= (...e) => S(q) && S(q)(...e),
							onKeydown: n[1] ||= m((...e) => S(K) && S(K)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => S(J) && S(J)(...e),
							onCompositionend: n[3] ||= (...e) => S(Y) && S(Y)(...e)
						}, null, 40, na),
						S(p) ? (r(), A("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => S(W) && S(W)(...e)
						}, " × ")) : f("", !0)
					]),
					u(V, {
						items: S(N),
						onRemove: S(z)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(C).size ? (r(), A("div", oa, [v("span", sa, "已跨页选中 " + w(S(C).size) + " 条邀请记录", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => S(L) && S(L)(...e)
			}, " 清空选择 ")])) : f("", !0),
			u(Zi, {
				items: S(y),
				query: S(d),
				facets: S(x),
				"selected-ids": S(C),
				"acting-ids": S(T),
				loading: S(h),
				error: S(_),
				"is-filtered": S(P),
				visible: e.visible,
				"open-filter": s.value,
				"page-selected": S(E),
				"page-indeterminate": S(D),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: S(F),
				onSelect: S(I),
				onFilter: n[9] ||= (e) => s.value = e,
				onBusiness: S(ee),
				onExecution: S(te),
				onClearBusiness: S(X),
				onClearExecution: S(Z),
				onClearFilters: S(B),
				onRefresh: n[10] ||= (e) => void S(R)(),
				onContinue: n[11] ||= (e) => void S(re)(e),
				onRetry: n[12] ||= (e) => void S(ie)(e),
				onTask: n[13] ||= (t, n) => e.callbacks.openTask(t, n),
				onAccount: n[14] ||= (t) => e.callbacks.openAccountDetail(t)
			}, null, 8, [
				"items",
				"query",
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
			u(H, {
				page: S(d).page,
				size: S(d).page_size,
				total: S(b),
				busy: S(h),
				label: "邀请记录分页",
				"onUpdate:page": S(G),
				"onUpdate:size": S(ne)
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
}), la = ["aria-busy"], ua = { class: "tm-dialog__head" }, da = {
	id: "teamMemberRolesDialogTitle",
	class: "tm-dialog__title"
}, fa = {
	key: 0,
	class: "tm-dialog__desc"
}, pa = {
	key: 1,
	class: "tm-dialog__desc"
}, ma = ["aria-label"], ha = ["id"], ga = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, _a = { class: "tm-cell-stack" }, va = { class: "tm-cell-sub" }, ya = {
	key: 0,
	class: "tm-cell-sub"
}, ba = {
	key: 1,
	class: "tm-field"
}, xa = ["disabled", "aria-describedby"], Sa = ["value", "disabled"], Ca = {
	key: 2,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, wa = {
	key: 3,
	class: "tm-field__hint"
}, Ta = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ea = { class: "tm-banner__copy" }, Da = { class: "tm-dialog__foot" }, Oa = {
	key: 0,
	class: "tm-field__hint"
}, ka = {
	key: 1,
	class: "tm-field__hint"
}, Aa = { class: "tm-dialog__foot-right" }, ja = ["form", "disabled"], Ma = /* @__PURE__ */ n({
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
		let n = e, i = t, c = k(), l = C(() => n.open && n.visible), u = C(() => n.action === "leave"), d = C(() => u.value ? "teamMemberLeaveForm" : "teamMemberRolesForm");
		R(c, () => l.value, () => n.visible);
		let m = k("member"), _ = k(!1), y = k(""), T = [
			"owner",
			"admin",
			"member"
		], E = C(() => !!n.managerAccountId && n.members.some((e) => e.account?.id === n.managerAccountId)), D = C(() => n.members.length > 0 && n.members.every(fe)), O = C(() => E.value && m.value !== "owner"), j = C(() => n.members.map((e) => ({
			member: e,
			reason: pe(e, n.managerAccountId)
		}))), M = C(() => j.value.filter((e) => !e.reason).length), N = C(() => _.value || !n.members.length || (u.value ? M.value !== n.members.length : !D.value || O.value)), P = 0, F = null;
		function I() {
			P += 1, F?.abort(), F = null, _.value = !1, y.value = "";
		}
		a([
			() => n.open,
			() => n.teamId,
			() => n.visible,
			() => n.members,
			() => n.action
		], () => {
			I();
			let e = n.members[0]?.role;
			m.value = E.value ? "owner" : T.includes(e) ? e : "member";
		}, {
			flush: "sync",
			immediate: !0
		}), b(I);
		function L() {
			I(), i("close");
		}
		async function z() {
			if (!l.value || N.value) return;
			let e = n.teamId, t = n.members.map((e) => e.id), r = m.value, a = P, o = new AbortController();
			F = o;
			let s = () => a === P && l.value && n.teamId === e && !o.signal.aborted;
			_.value = !0, y.value = "";
			try {
				let a = u.value ? await n.api.leaveMembers(e, { member_ids: t }, o.signal) : await n.api.changeMemberRoles(e, {
					member_ids: t,
					role: r
				}, o.signal);
				if (!s()) return;
				i("accepted", a), i("close");
			} catch (e) {
				if (!s()) return;
				y.value = e instanceof Error ? e.message : u.value ? "退出请求提交失败，请重试" : "角色调整请求提交失败，请重试";
			} finally {
				s() && (_.value = !1), F === o && (F = null);
			}
		}
		function B(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && L();
		}
		return (t, n) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamMemberRolesDialogTitle",
			"aria-busy": _.value,
			onCancel: x(L, ["prevent"]),
			onClick: B
		}, [
			v("div", ua, [v("div", null, [v("h3", da, w(u.value ? "退出工作区" : "调整成员角色"), 1), u.value ? (r(), A("p", fa, "已选 " + w(e.members.length) + " 名成员，可退出 " + w(M.value) + " 名，无法退出 " + w(e.members.length - M.value) + " 名。", 1)) : (r(), A("p", pa, "将调整所选 " + w(e.members.length) + " 名成员的工作区角色。", 1))]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": u.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: L
			}, "×", 8, ma)]),
			v("form", {
				id: d.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: x(z, ["prevent"])
			}, [
				u.value ? (r(), A("div", ga, [...n[1] ||= [v("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : f("", !0),
				v("div", _a, [(r(!0), A(h, null, s(j.value, (e) => (r(), A("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [v("span", va, w(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + w(S(ve)(e.member.role)), 1), u.value && e.reason ? (r(), A("span", ya, w(e.reason), 1)) : f("", !0)]))), 128))]),
				u.value ? f("", !0) : (r(), A("label", ba, [n[2] ||= v("span", { class: "tm-field__label" }, "目标角色", -1), o(v("select", {
					"onUpdate:modelValue": n[0] ||= (e) => m.value = e,
					name: "member-role-target",
					disabled: _.value,
					"aria-describedby": E.value ? "teamMemberRolesManagerHint" : void 0
				}, [(r(), A(h, null, s(T, (e) => v("option", {
					key: e,
					value: e,
					disabled: E.value && e !== "owner"
				}, w(S(ve)(e)), 9, Sa)), 64))], 8, xa), [[p, m.value]])])),
				!u.value && E.value ? (r(), A("p", Ca, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : f("", !0),
				u.value && M.value !== e.members.length ? (r(), A("p", wa, "请返回列表调整所选成员后再提交。")) : f("", !0),
				n[3] ||= v("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				y.value ? (r(), A("div", Ta, [v("div", Ea, w(y.value), 1)])) : f("", !0)
			], 40, ha),
			v("div", Da, [u.value ? (r(), A("span", Oa, "所选 " + w(e.members.length) + " 名成员", 1)) : (r(), A("span", ka, w(e.members.length) + " 名成员 → " + w(S(ve)(m.value)), 1)), v("div", Aa, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: L
			}, "取消"), v("button", {
				type: "submit",
				form: d.value,
				class: g(["tm-btn tm-btn--primary", { "tm-btn--danger": u.value }]),
				disabled: N.value
			}, w(_.value ? "提交中…" : u.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${S(ve)(m.value)}`), 11, ja)])])
		], 40, la));
	}
}), Na = [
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
], Pa = [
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
], Fa = [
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
], Ia = {
	scope: "col",
	class: "ui-col-check"
}, La = [
	"checked",
	"indeterminate",
	"disabled"
], Ra = { scope: "col" }, za = { scope: "col" }, Ba = { class: "list-filter-options" }, Va = [
	"value",
	"checked",
	"onChange"
], Ha = { key: 0 }, Ua = { class: "list-filter-actions" }, Wa = { scope: "col" }, Ga = { class: "list-filter-options" }, Ka = { class: "list-filter-option" }, qa = ["checked"], Ja = [
	"value",
	"checked",
	"onChange"
], Ya = { key: 0 }, Xa = { class: "list-filter-actions" }, Za = { scope: "col" }, Qa = { class: "list-filter-options" }, $a = [
	"value",
	"checked",
	"onChange"
], eo = { key: 0 }, to = { class: "list-filter-actions" }, no = { scope: "col" }, ro = { scope: "col" }, io = /* @__PURE__ */ n({
	__name: "TeamMembersFilters",
	props: {
		query: {},
		facets: {},
		visible: { type: Boolean },
		openFilter: {},
		loading: { type: Boolean },
		selectableCount: {},
		pageSelected: { type: Boolean },
		pageIndeterminate: { type: Boolean }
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
		let n = e, a = t;
		function o(e, t) {
			let r = n.facets[e];
			if (!r) return null;
			let i = r.find((e) => e.value === t);
			return i ? i.count : null;
		}
		return (t, n) => (r(), A("thead", null, [v("tr", null, [
			v("th", Ia, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页可调整角色的成员",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.loading || !e.selectableCount,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, La)]),
			v("th", Ra, [n[23] ||= j(" 成员 ", -1), u(G, {
				label: "成员",
				onStart: n[1] ||= (e) => a("resize", 1, e),
				onNudge: n[2] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", za, [u(B, {
				label: "本地账号",
				active: e.query.linked !== "all",
				summary: S(Fa).find((t) => t.value === e.query.linked)?.label,
				open: e.visible && e.openFilter === "linked",
				"onUpdate:open": n[5] ||= (e) => a("filter", e ? "linked" : null)
			}, {
				default: i(() => [v("fieldset", Ba, [n[24] ||= v("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (r(!0), A(h, null, s(S(Fa), (t) => (r(), A("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					v("input", {
						type: "radio",
						name: "member-linked",
						value: t.value,
						checked: e.query.linked === t.value,
						onChange: (e) => a("linked", t.value)
					}, null, 40, Va),
					v("span", null, w(t.label), 1),
					o("linked", t.value) === null ? f("", !0) : (r(), A("small", Ha, w(o("linked", t.value)), 1))
				]))), 128))]), v("div", Ua, [v("button", {
					type: "button",
					onClick: n[3] ||= (e) => a("linked", "all")
				}, "重置"), v("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[4] ||= (e) => a("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			]), u(G, {
				label: "本地账号",
				onStart: n[6] ||= (e) => a("resize", 2, e),
				onNudge: n[7] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", Wa, [u(B, {
				label: "角色",
				active: !!e.query.role,
				summary: e.query.role ? S(ve)(e.query.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[11] ||= (e) => a("filter", e ? "role" : null)
			}, {
				default: i(() => [v("fieldset", Ga, [
					n[26] ||= v("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
					v("label", Ka, [v("input", {
						type: "radio",
						name: "member-role",
						value: "",
						checked: !e.query.role,
						onChange: n[8] ||= (e) => a("role", "")
					}, null, 40, qa), n[25] ||= v("span", null, "全部角色", -1)]),
					(r(!0), A(h, null, s(S(Na), (t) => (r(), A("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						v("input", {
							type: "radio",
							name: "member-role",
							value: t.value,
							checked: e.query.role === t.value,
							onChange: (e) => a("role", t.value)
						}, null, 40, Ja),
						v("span", null, w(t.label), 1),
						o("role", t.value) === null ? f("", !0) : (r(), A("small", Ya, w(o("role", t.value)), 1))
					]))), 128))
				]), v("div", Xa, [v("button", {
					type: "button",
					onClick: n[9] ||= (e) => a("role", "")
				}, "清除"), v("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[10] ||= (e) => a("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			]), u(G, {
				label: "角色",
				onStart: n[12] ||= (e) => a("resize", 3, e),
				onNudge: n[13] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", Za, [u(B, {
				label: "成员状态",
				active: e.query.membership_state !== "joined",
				summary: S(Pa).find((t) => t.value === e.query.membership_state)?.label,
				open: e.visible && e.openFilter === "membership_state",
				"onUpdate:open": n[16] ||= (e) => a("filter", e ? "membership_state" : null)
			}, {
				default: i(() => [v("fieldset", Qa, [n[27] ||= v("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (r(!0), A(h, null, s(S(Pa), (t) => (r(), A("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					v("input", {
						type: "radio",
						name: "member-state",
						value: t.value,
						checked: e.query.membership_state === t.value,
						onChange: (e) => a("membership", t.value)
					}, null, 40, $a),
					v("span", null, w(t.label), 1),
					o("membership_state", t.value) === null ? f("", !0) : (r(), A("small", eo, w(o("membership_state", t.value)), 1))
				]))), 128))]), v("div", to, [v("button", {
					type: "button",
					onClick: n[14] ||= (e) => a("membership", "joined")
				}, "恢复已加入"), v("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[15] ||= (e) => a("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			]), u(G, {
				label: "成员状态",
				onStart: n[17] ||= (e) => a("resize", 4, e),
				onNudge: n[18] ||= (e) => a("nudge", 4, e)
			})]),
			v("th", no, [n[28] ||= j(" 加入时间 ", -1), u(G, {
				label: "加入时间",
				onStart: n[19] ||= (e) => a("resize", 5, e),
				onNudge: n[20] ||= (e) => a("nudge", 5, e)
			})]),
			v("th", ro, [n[29] ||= j(" 最近任务 ", -1), u(G, {
				label: "最近任务",
				onStart: n[21] ||= (e) => a("resize", 6, e),
				onNudge: n[22] ||= (e) => a("nudge", 6, e)
			})]),
			n[30] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), ao = ["aria-busy"], oo = { class: "ui-col-check" }, so = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], co = { "data-label": "成员" }, lo = { class: "tm-cell-stack" }, uo = { class: "tm-cell-primary" }, fo = ["title"], po = { class: "tm-cell-sub" }, mo = { "data-label": "本地账号" }, ho = {
	key: 0,
	class: "tm-cell-stack"
}, go = { class: "tm-cell-primary" }, _o = ["onClick"], vo = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, yo = {
	key: 0,
	class: "tm-cell-sub"
}, bo = {
	key: 1,
	class: "tm-cell-stack"
}, xo = { "data-label": "角色" }, So = { "data-label": "成员状态" }, Co = { class: "tm-cell-stack" }, wo = { class: "tm-cell-primary" }, To = { class: "tm-cell-sub" }, Eo = { "data-label": "加入时间" }, Do = { class: "ui-time" }, Oo = { "data-label": "最近任务" }, ko = ["onClick"], Ao = {
	key: 1,
	class: "tm-cell-sub"
}, jo = { "data-label": "操作" }, Mo = { class: "tm-row-actions" }, No = [
	"disabled",
	"title",
	"onClick"
], Po = [
	"disabled",
	"title",
	"onClick"
], Fo = ["onClick"], Io = ["onClick"], Lo = {
	key: 2,
	class: "tm-cell-sub"
}, Ro = /* @__PURE__ */ n({
	__name: "TeamMembersTable",
	props: {
		items: {},
		team: {},
		query: {},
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
		formatDateTime: {}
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = te({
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
		function d(e) {
			return `tm-badge--${e}`;
		}
		return (t, p) => (r(), A("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "成员表格，可横向滚动",
			"aria-busy": e.loading
		}, [v("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: D({ "--ui-table-width": `${S(o)}px` })
		}, [
			p[8] ||= v("caption", { class: "ui-sr-only" }, "工作区已同步成员列表", -1),
			v("colgroup", null, [(r(!0), A(h, null, s(S(a), (e, t) => (r(), A("col", {
				key: t,
				style: D({ width: `${e}px` })
			}, null, 4))), 128))]),
			u(io, {
				query: e.query,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				loading: e.loading,
				"selectable-count": e.selectableCount,
				"page-selected": e.pageSelected,
				"page-indeterminate": e.pageIndeterminate,
				onSelectPage: p[0] ||= (e) => n("select-page", e),
				onLinked: p[1] ||= (e) => n("linked", e),
				onRole: p[2] ||= (e) => n("role", e),
				onMembership: p[3] ||= (e) => n("membership", e),
				onFilter: p[4] ||= (e) => n("filter", e),
				onResize: S(c),
				onNudge: S(l)
			}, null, 8, [
				"query",
				"facets",
				"visible",
				"open-filter",
				"loading",
				"selectable-count",
				"page-selected",
				"page-indeterminate",
				"onResize",
				"onNudge"
			]),
			v("tbody", null, [(r(!0), A(h, null, s(e.items, (t) => (r(), A("tr", { key: t.id }, [
				v("td", oo, [v("input", {
					type: "checkbox",
					"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
					checked: e.selectedIds.has(t.id),
					disabled: e.loading || !S(fe)(t),
					title: S(fe)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
					onChange: (e) => n("select", t, e.target.checked)
				}, null, 40, so)]),
				v("td", co, [v("div", lo, [v("div", uo, [v("span", { title: t.email || void 0 }, w(t.email || "未返回"), 9, fo)]), v("div", po, w(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
				v("td", mo, [t.account ? (r(), A("div", ho, [v("div", go, [v("button", {
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => n("account", t.account.id)
				}, " #" + w(t.account.id), 9, _o), t.account.archived ? (r(), A("span", vo, "已归档")) : f("", !0)]), t.account.email && t.account.email !== t.email ? (r(), A("div", yo, w(t.account.email), 1)) : f("", !0)])) : (r(), A("div", bo, [...p[7] ||= [v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), v("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
				v("td", xo, [v("span", { class: g(["tm-badge", d(S(ye)(t.role))]) }, w(S(ve)(t.role)), 3)]),
				v("td", So, [v("div", Co, [v("div", wo, [v("span", { class: g(["tm-badge", d(S(ke)(t.membership_state))]) }, w(S(Oe)(t.membership_state)), 3)]), v("div", To, w(t.last_verified_at ? `核验 ${e.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
				v("td", Eo, [v("span", Do, w(t.joined_at ? e.formatDateTime(t.joined_at) : "未返回"), 1)]),
				v("td", Oo, [t.latest_task?.task_id ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => n("task", t.latest_task.task_id, t.latest_task?.run_id)
				}, " 任务 #" + w(t.latest_task?.task_id), 9, ko)) : (r(), A("span", Ao, "—"))]),
				v("td", jo, [v("div", Mo, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: e.loading || !S(fe)(t),
						title: S(fe)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
						onClick: (e) => n("roles", [t])
					}, " 调整角色 ", 8, No),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!S(pe)(t, e.team?.manager_account.id),
						title: S(pe)(t, e.team?.manager_account.id) || "使用此成员账号退出工作区",
						onClick: (e) => n("leave", [t])
					}, " 退出工作区 ", 8, Po),
					t.account ? (r(), A("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => n("account", t.account.id)
					}, " 查看本地账号 ", 8, Fo)) : f("", !0),
					t.latest_task?.task_id ? (r(), A("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => n("task", t.latest_task.task_id, t.latest_task?.run_id)
					}, " 查看任务 ", 8, Io)) : f("", !0),
					S(pe)(t, e.team?.manager_account.id) ? (r(), A("span", Lo, w(S(pe)(t, e.team?.manager_account.id)), 1)) : f("", !0)
				])])
			]))), 128)), e.items.length ? f("", !0) : (r(), _(ee, {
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
				onRetry: p[6] ||= (e) => n("refresh")
			}, {
				default: i(() => [!e.loading && !e.error && e.isFiltered ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: p[5] ||= (e) => n("clear-filters")
				}, " 清除筛选条件 ")) : f("", !0)]),
				_: 1
			}, 8, [
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 4)], 8, ao));
	}
});
// src/features/teams/useTeamMembersList.ts
function zo(t, n) {
	let r = Lr(() => t.visible), i = e({
		page: 1,
		page_size: 20,
		q: "",
		role: "",
		membership_state: "joined",
		linked: "all"
	}), o = k(!1), s = k(""), c = k([]), l = k(0), u = k({}), d = k(/* @__PURE__ */ new Set()), f = C(() => c.value.filter((e) => d.value.has(e.id))), p = C(() => c.value.filter(fe)), m = C(() => p.value.length > 0 && p.value.every((e) => d.value.has(e.id))), h = C(() => !m.value && f.value.length > 0);
	function g() {
		d.value = /* @__PURE__ */ new Set();
	}
	function _(e) {
		d.value = new Set(e ? p.value.map((e) => e.id) : []);
	}
	function v(e, t) {
		if (!fe(e)) return;
		let n = new Set(d.value);
		t ? n.add(e.id) : n.delete(e.id), d.value = n;
	}
	let y = null, x = 0;
	function S() {
		x += 1, y?.abort(), y = null;
	}
	let w = Kr(i, W, S), T = C(() => {
		let e = [];
		if (i.q && e.push({
			key: "q",
			label: `关键词：${i.q}`,
			removeLabel: "清除关键词筛选"
		}), i.linked !== "all") {
			let t = Fa.find((e) => e.value === i.linked)?.label ?? i.linked;
			e.push({
				key: "linked",
				label: `本地账号：${t}`,
				removeLabel: "清除本地账号筛选"
			});
		}
		if (i.role && e.push({
			key: "role",
			label: `角色：${ve(i.role)}`,
			removeLabel: "清除角色筛选"
		}), i.membership_state !== "joined") {
			let t = Pa.find((e) => e.value === i.membership_state)?.label ?? Oe(i.membership_state);
			e.push({
				key: "membership_state",
				label: `成员状态：${t}`,
				removeLabel: "恢复默认仅查看已加入"
			});
		}
		return e;
	}), E = C(() => T.value.length > 0);
	function D(e) {
		e === "q" ? V() : (e === "linked" ? i.linked = "all" : e === "role" ? i.role = "" : e === "membership_state" && (i.membership_state = "joined"), i.page = 1, w.scheduleRead());
	}
	function O() {
		I(), i.q = "", i.role = "", i.membership_state = "joined", i.linked = "all", i.page = 1, w.scheduleRead();
	}
	function A(e) {
		i.linked = e, i.page = 1, n.closeFilters(), w.scheduleRead();
	}
	function j(e) {
		i.role = e, i.page = 1, n.closeFilters(), w.scheduleRead();
	}
	function M(e) {
		i.membership_state = e, i.page = 1, n.closeFilters(), w.scheduleRead();
	}
	function N(e) {
		i.q = e, i.page = 1, n.closeRoleModal(), w.scheduleRead();
	}
	let { searchDraft: P, setSearchDraft: F, resetSearchDraft: I, submitSearch: L, flushPendingSearch: R, compositionStart: z, compositionEnd: B } = qr(() => i.q, N);
	function V() {
		I(), i.q && N("");
	}
	let { setPage: H, setSize: U } = w;
	async function W(e = {}) {
		if (e.silent && o.value || !w.startRead(e.silent) || !r.value) return !1;
		let n = t.teamId;
		if (!n) return !1;
		y?.abort();
		let a = new AbortController();
		y = a;
		let f = ++x;
		e.silent || (g(), o.value = !0), s.value = "";
		let p = {
			page_size: i.page_size,
			include_facets: String(e.includeFacets ?? 1),
			...i.q ? { q: i.q } : {},
			...i.role ? { role: i.role } : {},
			membership_state: i.membership_state || "joined",
			linked: i.linked
		}, m = () => !a.signal.aborted && f === x && t.teamId === n;
		try {
			let r = await w.readPage((e) => t.api.listMembers(n, {
				...p,
				page: e
			}, a.signal), m, {
				silent: e.silent,
				clearRows: () => {
					c.value = [];
				}
			});
			if (!r || !m()) return !1;
			let i = r.response;
			return c.value = r.outOfRange ? [] : i.items, r.outOfRange && (s.value = Gr), d.value = new Set(c.value.filter((e) => fe(e) && d.value.has(e.id)).map((e) => e.id)), l.value = i.total, i.facets && Object.keys(i.facets).length > 0 && (u.value = i.facets), !r.outOfRange;
		} catch (t) {
			if (!m()) return !1;
			let n = t instanceof Error ? t.message : "加载工作区成员失败";
			return e.silent || (s.value = n), !1;
		} finally {
			y === a && (y = null), f === x && (o.value = !1);
		}
	}
	return a(() => t.teamId, (e, t) => {
		I(i.q), i.page = 1, n.closeRoleModal(), n.resetRoleTargets(), g(), c.value = [], l.value = 0, u.value = {}, t === void 0 ? W() : w.scheduleRead();
	}, { immediate: !0 }), a(r, (e) => {
		e ? w.scheduleRead(R) : (w.cancel(), S(), o.value = !1, n.closeRoleModal());
	}, { flush: "sync" }), b(() => {
		S();
	}), {
		setSearchDraft: F,
		submitSearch: L,
		compositionStart: z,
		compositionEnd: B,
		query: i,
		searchDraft: P,
		loading: o,
		error: s,
		items: c,
		total: l,
		facets: u,
		selectedIds: d,
		selectedMembers: f,
		selectableMembers: p,
		pageSelected: m,
		pageIndeterminate: h,
		activeFilterChips: T,
		isFiltered: E,
		clearSelection: g,
		toggleSelectAllPage: _,
		toggleSelectRow: v,
		removeFilter: D,
		clearAllFilters: O,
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
var Bo = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, Vo = { class: "ui-list-count" }, Ho = { class: "tm-search-box" }, Uo = ["value"], Wo = ["disabled"], Go = ["disabled"], Ko = ["disabled"], qo = {
	key: 0,
	class: "ui-list-bulkbar"
}, Jo = { class: "ui-list-bulkbar__count" }, Yo = /* @__PURE__ */ n({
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
		let a = e, o = n, s = k(null), c = k([]), l = k(!1), d = k("roles"), { query: p, searchDraft: h, loading: g, error: _, items: y, total: b, facets: x, selectedIds: C, selectedMembers: T, selectableMembers: E, pageSelected: D, pageIndeterminate: O, activeFilterChips: j, isFiltered: M, clearSelection: N, toggleSelectAllPage: P, toggleSelectRow: F, removeFilter: I, clearAllFilters: L, applyLinked: R, applyRole: z, applyMembershipState: B, clearSearch: W, handlePageChange: ee, handleSizeChange: te, fetchMembers: G, submitSearch: ne, setSearchDraft: K, compositionStart: q, compositionEnd: J } = zo(a, {
			closeFilters: () => {
				s.value = null;
			},
			closeRoleModal: () => {
				l.value = !1;
			},
			resetRoleTargets: () => {
				c.value = [];
			}
		});
		function Y(e) {
			d.value = "roles", c.value = e.filter(fe), l.value = c.value.length > 0;
		}
		function X(e) {
			d.value = "leave", c.value = [...e], l.value = c.value.length > 0;
		}
		function Z(e) {
			N(), d.value === "leave" ? (a.callbacks.notify(`已受理 ${c.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), o("member-leave-accepted", e)) : (a.callbacks.notify(`已受理 ${c.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), o("role-change-accepted", e));
		}
		return t({ refresh: (e) => G(e) }), (t, n) => (r(), A("section", Bo, [
			u(U, { filtered: S(M) }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: S(g) || !S(T).length,
						onClick: n[5] ||= (e) => Y(S(T))
					}, " 批量调整角色 ", 8, Wo),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: S(g) || !S(T).length,
						onClick: n[6] ||= (e) => X(S(T))
					}, " 批量退出工作区 ", 8, Go),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(g),
						onClick: n[7] ||= (e) => void S(G)()
					}, w(S(g) ? "刷新中…" : "刷新"), 9, Ko)
				]),
				default: i(() => [
					v("span", Vo, "共 " + w(S(b).toLocaleString()) + " 名成员", 1),
					v("div", Ho, [
						n[14] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						v("input", {
							value: S(h),
							type: "search",
							"aria-label": "搜索工作区成员",
							placeholder: "搜索邮箱 / 显示名 / 本地 ID",
							onInput: n[0] ||= (...e) => S(K) && S(K)(...e),
							onKeydown: n[1] ||= m((...e) => S(ne) && S(ne)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => S(q) && S(q)(...e),
							onCompositionend: n[3] ||= (...e) => S(J) && S(J)(...e)
						}, null, 40, Uo),
						S(h) ? (r(), A("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => S(W) && S(W)(...e)
						}, " × ")) : f("", !0)
					]),
					u(V, {
						items: S(j),
						onRemove: S(I)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(T).length ? (r(), A("div", qo, [v("span", Jo, "当前页已选 " + w(S(T).length) + " 名成员，翻页或筛选后清空", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => S(N) && S(N)(...e)
			}, "清空选择")])) : f("", !0),
			u(Ro, {
				items: S(y),
				team: e.team,
				query: S(p),
				facets: S(x),
				"selected-ids": S(C),
				visible: e.visible,
				"open-filter": s.value,
				loading: S(g),
				error: S(_),
				"is-filtered": S(M),
				"selectable-count": S(E).length,
				"page-selected": S(D),
				"page-indeterminate": S(O),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: S(P),
				onSelect: S(F),
				onLinked: S(R),
				onRole: S(z),
				onMembership: S(B),
				onFilter: n[9] ||= (e) => s.value = e,
				onRoles: Y,
				onLeave: X,
				onAccount: n[10] ||= (t) => e.callbacks.openAccountDetail(t),
				onTask: n[11] ||= (t, n) => e.callbacks.openTask(t, n),
				onRefresh: n[12] ||= (e) => void S(G)(),
				onClearFilters: S(L)
			}, null, 8, [
				"items",
				"team",
				"query",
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
			u(H, {
				page: S(p).page,
				size: S(p).page_size,
				total: S(b),
				busy: S(g),
				label: "成员列表分页",
				"onUpdate:page": S(ee),
				"onUpdate:size": S(te)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			]),
			u(Ma, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				members: c.value,
				open: l.value,
				visible: e.visible,
				action: d.value,
				onClose: n[13] ||= (e) => l.value = !1,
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
}), Xo = { class: "tm-facts-grid" }, Zo = { class: "tm-fact-tile" }, Qo = { class: "tm-fact-tile" }, $o = { class: "tm-fact-tile" }, es = { class: "tm-fact-tile__value" }, ts = { class: "tm-fact-tile" }, ns = { class: "tm-fact-tile__value" }, rs = {
	key: 0,
	class: "tm-badge__dot"
}, is = { class: "tm-fact-tile__sub" }, as = { class: "tm-seat-meter" }, os = { class: "tm-seat-meter__head" }, ss = { class: "tm-seat-meter__foot" }, cs = { class: "tm-seat-meter__foot" }, ls = /* @__PURE__ */ n({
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
		return (n, i) => (r(), A("div", Xo, [
			v("div", Zo, [
				i[0] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "已确认成员")], -1),
				v("div", { class: g(["tm-fact-tile__value", { "is-null": e.team.confirmed_member_count === null }]) }, w(S($)(e.team.confirmed_member_count, "待同步")), 3),
				i[1] ||= v("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
			]),
			v("div", Qo, [
				i[2] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "待接受邀请")], -1),
				v("div", { class: g(["tm-fact-tile__value", { "is-null": e.team.pending_invite_count === null }]) }, w(S($)(e.team.pending_invite_count, "待同步")), 3),
				i[3] ||= v("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
			]),
			v("div", $o, [
				i[4] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "本系统处理中")], -1),
				v("div", es, w(S($)(e.team.processing_count, "—")), 1),
				i[5] ||= v("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
			]),
			v("div", ts, [
				i[6] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "同步状态")], -1),
				v("div", ns, [v("span", { class: g(["tm-badge", t(S(Se)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), A("span", rs)) : f("", !0), j(" " + w(S(xe)(e.team.last_sync_status)), 1)], 2)]),
				v("div", is, w(e.team.last_synced_at ? e.callbacks.formatDateTime(e.team.last_synced_at) : "待同步"), 1)
			]),
			v("div", as, [
				v("div", os, [i[7] ||= v("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), e.seatDisplay ? (r(), A("span", {
					key: 0,
					class: g(["tm-badge", t(e.seatDisplay.tone)])
				}, " 加入前核算容量 ", 2)) : f("", !0)]),
				v("div", ss, [v("span", null, " 已占待预检 / 有效上限 " + w(S($)(S(ge)(e.team), "未设置")), 1), i[8] ||= v("span", null, " 可用余量待预检 ", -1)]),
				v("div", cs, [v("span", null, "已购 " + w(S($)(e.team.purchased_seats, "未返回", " 席")), 1), v("span", null, "本地上限 " + w(S($)(e.team.planned_member_limit, "未设置", " 人")), 1)])
			])
		]));
	}
}), us = {
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, ds = { class: "tm-hero-top" }, fs = { class: "tm-hero-title-group" }, ps = { class: "tm-hero-heading" }, ms = { class: "tm-hero-name-row" }, hs = {
	key: 0,
	class: "tm-cell-sub"
}, gs = { class: "tm-hero-meta-row" }, _s = {
	key: 0,
	class: "tm-availability-reason"
}, vs = { class: "tm-hero-meta-row" }, ys = { class: "tm-mono" }, bs = { key: 1 }, xs = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Ss = { class: "tm-hero-actions" }, Cs = ["disabled", "title"], ws = ["disabled", "title"], Ts = ["disabled"], Es = { class: "tm-inline-menu" }, Ds = { class: "tm-inline-menu__panel" }, Os = ["disabled"], ks = /* @__PURE__ */ n({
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
		return (t, a) => (r(), A("section", us, [v("div", ds, [v("div", fs, [v("div", {
			class: "tm-workspace-avatar tm-workspace-avatar--lg",
			style: D({ "--tm-hue": String(S(Ge)(e.team.workspace_id)) }),
			"aria-hidden": "true"
		}, w(S(Ke)(S(he)(e.team))), 5), v("div", ps, [
			v("div", ms, [
				v("h2", null, w(S(he)(e.team)), 1),
				v("span", { class: g(["tm-badge", i(S(we)(e.team.availability?.status))]) }, w(S(Ce)(e.team.availability?.status)), 3),
				e.team.display_name && e.team.name && e.team.display_name !== e.team.name ? (r(), A("span", hs, " 原名：" + w(e.team.name), 1)) : f("", !0),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--ghost tm-btn--sm",
					title: "编辑工作区备注别名与本地人数上限",
					onClick: a[0] ||= (e) => n("open-edit")
				}, " 编辑别名与上限 ")
			]),
			v("div", gs, [S(Te)(e.team) ? (r(), A("span", _s, w(S(Te)(e.team)), 1)) : f("", !0), v("span", null, " 可用性核验：" + w(e.team.availability?.checked_at ? e.callbacks.formatDateTime(e.team.availability.checked_at) : "待核验"), 1)]),
			v("div", vs, [
				v("span", ys, w(e.team.workspace_id), 1),
				a[10] ||= v("span", null, "·", -1),
				v("span", null, [a[9] ||= j(" 管理母号： ", -1), e.team.manager_account.id ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn",
					onClick: a[1] ||= (t) => e.callbacks.openAccountDetail(e.team.manager_account.id)
				}, w(e.team.manager_account.email || `#${e.team.manager_account.id}`), 1)) : (r(), A("span", bs, w(e.team.manager_account.email || "—"), 1))]),
				v("span", { class: g(["tm-badge", i(S(ye)(e.team.role))]) }, w(S(ve)(e.team.role)), 3),
				e.team.manager_account.archived ? (r(), A("span", xs, "已归档")) : f("", !0),
				a[11] ||= v("span", null, "·", -1),
				v("span", null, " 权限核验：" + w(e.permissionVerifiedAt ? e.callbacks.formatDateTime(e.permissionVerifiedAt) : "待核验"), 1)
			])
		])]), v("div", Ss, [
			v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: e.joinButtonDisabled,
				title: e.joinButtonTitle,
				onClick: a[2] ||= (t) => n("open-join", e.team)
			}, " 加入账号 ", 8, Cs),
			v("button", {
				type: "button",
				class: "tm-btn",
				disabled: !e.externalInviteAction?.enabled,
				title: e.externalInviteTitle,
				onClick: a[3] ||= (t) => n("open-external-invite", e.team)
			}, " 邀请外部账号 ", 8, ws),
			v("button", {
				type: "button",
				class: "tm-btn",
				disabled: e.syncDisabled,
				title: "同步工作区成员、邀请与席位",
				onClick: a[4] ||= (e) => n("sync")
			}, w(e.syncing || e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? "同步中…" : "同步"), 9, Ts),
			v("details", Es, [a[12] ||= v("summary", { "aria-label": "工作区更多操作" }, "···", -1), v("div", Ds, [
				v("button", {
					type: "button",
					onClick: a[5] ||= (e) => n("open-tasks")
				}, "查看相关任务"),
				v("button", {
					type: "button",
					onClick: a[6] ||= (e) => n("open-edit")
				}, "设置别名与人数上限"),
				v("button", {
					type: "button",
					onClick: a[7] ||= (e) => n("open-change-manager")
				}, "更换管理母号"),
				v("button", {
					type: "button",
					disabled: e.reverifying || (e.actions ? !e.actions.reverify.enabled : !1),
					onClick: a[8] ||= (e) => n("reverify")
				}, w(e.reverifying ? "权限核验提交中…" : "重新核验权限"), 9, Os)
			])])
		])]), u(ls, {
			team: e.team,
			callbacks: e.callbacks,
			"seat-display": e.seatDisplay
		}, null, 8, [
			"team",
			"callbacks",
			"seat-display"
		])]));
	}
}), As = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, js = { class: "tm-banner__copy" }, Ms = { class: "tm-row-actions" }, Ns = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Ps = { class: "tm-banner__copy" }, Fs = { key: 0 }, Is = { key: 1 }, Ls = { class: "tm-row-actions" }, Rs = ["aria-label"], zs = ["disabled"], Bs = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Vs = { class: "tm-banner__copy" }, Hs = { class: "tm-row-actions" }, Us = ["disabled"], Ws = {
	key: 0,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, Gs = { class: "tm-banner__copy" }, Ks = ["onClick"], qs = {
	key: 0,
	class: "tm-cell-sub"
}, Js = /* @__PURE__ */ n({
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
		return (t, a) => e.placement === "summary" ? (r(), A(h, { key: 0 }, [
			e.error && !e.team ? (r(), A("div", As, [v("div", js, [a[5] ||= v("strong", null, "加载工作区详情失败：", -1), v("span", null, w(e.error), 1)]), v("div", Ms, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: a[0] ||= (e) => n("retry")
			}, "重试")])])) : f("", !0),
			e.team && e.team.last_sync_status === "failed" ? (r(), A("div", Ns, [v("div", Ps, [
				a[6] ||= v("strong", null, "最近一次同步失败：", -1),
				v("span", null, w(S(Ee)(e.team)), 1),
				e.team.last_synced_at ? (r(), A("span", Fs, " 以下展示历史成员快照（" + w(e.callbacks.formatDateTime(e.team.last_synced_at)) + "）。 ", 1)) : (r(), A("span", Is, "暂无成功同步的成员快照。"))
			]), v("div", Ls, [e.team.latest_sync_task?.task_id ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
				onClick: a[1] ||= (t) => e.callbacks.openTask(e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
			}, " 查看同步任务 #" + w(e.team.latest_sync_task.task_id), 9, Rs)) : f("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.syncDisabled,
				onClick: a[2] ||= (e) => n("sync")
			}, " 立即重新同步 ", 8, zs)])])) : f("", !0),
			e.team && e.showPermissionBanner ? (r(), A("div", Bs, [v("div", Vs, [a[7] ||= v("strong", null, "管理权限异常：", -1), v("span", null, w(e.permissionBannerMessage), 1)]), v("div", Hs, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.reverifying || (e.actions ? !e.actions.reverify.enabled : !1),
				onClick: a[3] ||= (e) => n("reverify")
			}, w(e.reverifying ? "核验提交中…" : "重新核验权限"), 9, Us), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: a[4] ||= (e) => n("open-change-manager")
			}, " 更换管理母号 ")])])) : f("", !0)
		], 64)) : (r(), A(h, { key: 1 }, [e.trackedTasks.length ? (r(), A("div", Ws, [v("div", Gs, [(r(!0), A(h, null, s(e.trackedTasks, (t) => (r(), A("div", {
			key: `${t.receipt.task_id}:${t.receipt.run_id}`,
			class: "tm-row-actions"
		}, [
			v("span", null, w(t.label), 1),
			v("span", { class: g(["tm-badge", i(S(Fe)(t.status))]) }, w(S(Pe)(t.status)), 3),
			v("button", {
				type: "button",
				class: "tm-link-btn",
				onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
			}, " 查看任务 #" + w(t.receipt.task_id) + " 及逐项结果 ", 9, Ks),
			t.progressError ? (r(), A("span", qs, "任务进度暂不可读取，" + w(t.progressError), 1)) : f("", !0)
		]))), 128))])])) : f("", !0)], 64));
	}
});
// src/features/teams/useTeamDetailQuery.ts
function Ys(e, t, n) {
	let r = y(null), i = k(!1), a = k(""), o = null, s = 0, c = C(() => r.value?.team ?? null), l = C(() => r.value?.actions ?? null), u = C(() => r.value?.permission_verified_at ?? null), d = C(() => {
		if (!c.value || !l.value) return !1;
		let e = l.value.join.reason_code;
		return e === "team_permission_denied" || e === "team_auth_required";
	}), f = C(() => l.value?.join.reason_code ? Q(l.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), p = C(() => {
		let e = l.value?.join;
		return !e || !e.enabled && e.reason_code !== "team_limit_required";
	}), m = C(() => {
		let e = l.value?.join;
		return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : Q(e.reason_code) : "正在读取工作区操作状态";
	}), h = C(() => l.value?.invite_external), g = C(() => {
		let e = h.value;
		return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : Q(e.reason_code) : "正在读取外部邀请操作状态";
	}), _ = C(() => c.value ? Be(c.value) : null);
	async function v(c = {}) {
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
	function w(e) {
		r.value && r.value.team.id === e.id && (r.value = {
			...r.value,
			team: e
		}), v({ silent: !0 });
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
		joinButtonTitle: m,
		externalInviteAction: h,
		externalInviteTitle: g,
		seatDisplay: _,
		fetchDetail: v,
		clearSnapshot: b,
		clearError: x,
		abortDetail: S,
		updateTeamSnapshot: w
	};
}
// src/features/teams/useTeamDetailTasks.ts
function Xs(e, t) {
	let { team: n, actions: r, loading: i, fetchDetail: a } = t.query, { closeMenus: o } = t, s = k(!1), c = k(!1), l = k([]), u = /* @__PURE__ */ new Set([
		"success",
		"partial_success",
		"failed",
		"stopped",
		"cancelled",
		"interrupted",
		"deactivated",
		"unsupported"
	]), d = C(() => l.value.some((e) => !u.has(e.status))), f = k(!1), p = null, m = 0, h = C(() => s.value || !n.value || n.value.last_sync_status === "queued" || n.value.last_sync_status === "running" ? !0 : r.value ? !r.value.sync.enabled : !1);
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
		n.value && (o(), e.callbacks.openTasksForTeam(n.value.id, he(n.value)));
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
				let i = await K.detail(t.receipt.task_id, n.signal);
				if (n.signal.aborted || r !== e.teamId) return;
				let a = i.task.runs?.find((e) => q(e.id, t.receipt.run_id)), o = q(i.task.last_run_id, t.receipt.run_id), s = a?.status || (o ? i.task.status : null);
				s && (t.status = s), t.progressError = "";
			} catch (i) {
				if (n.signal.aborted || r !== e.teamId) return;
				t.progressError = i instanceof Error ? i.message : "读取任务进度失败";
			}
		})), p === n && (p = null);
	}
	Rr({
		visible: t.visible,
		shouldPoll: () => qe(n.value) || d.value || f.value,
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
		resetTasks: w,
		abortTasks: T
	};
}
// src/features/teams/TeamDetailView.vue?vue&type=script&setup=true&lang.ts
var Zs = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, Qs = ["disabled"], $s = {
	key: 1,
	class: "tm-hero-card",
	"aria-busy": "true"
}, ec = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, tc = { class: "tm-tabs" }, nc = ["aria-selected"], rc = { class: "tm-tab-count" }, ic = ["aria-selected"], ac = { class: "tm-tab-count" }, oc = /* @__PURE__ */ n({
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
		let i = e, o = n, s = k(null), l = k(null), d = k(null), p = Lr(() => i.visible), m = k(0), y = Ys(i, () => p.value, (e) => o("team-loaded", e)), { loading: x, error: C, team: T, actions: E, permissionVerifiedAt: D, showPermissionBanner: O, permissionBannerMessage: M, joinButtonDisabled: N, joinButtonTitle: P, externalInviteAction: F, externalInviteTitle: I, seatDisplay: L, fetchDetail: R } = y, z = Xs(i, {
			query: y,
			closeMenus: K,
			visible: () => p.value,
			refreshMembers: (e) => l.value?.refresh(e)
		}), { syncing: B, reverifying: V, trackedTasks: H, syncDisabled: U, handleSync: W, handleReverify: ee, handleOpenTasks: te, handleRoleChangeAccepted: G, handleMemberLeaveAccepted: ne } = z;
		function K() {
			let e = s.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function q(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || K();
		}
		function J() {
			T.value && (K(), o("open-edit", T.value));
		}
		function Y() {
			T.value && (K(), o("open-change-manager", T.value));
		}
		function X() {
			R({ silent: !1 }), i.section === "members" ? l.value?.refresh() : d.value?.refresh();
		}
		return a([
			() => i.teamId,
			p,
			m
		], ([e, t], [n]) => {
			e !== n && (y.clearSnapshot(), z.resetTasks(), y.clearError()), t && R();
		}, { immediate: !0 }), c(() => {
			document.addEventListener("click", q);
		}), a(p, (e) => {
			e || (y.abortDetail(), z.abortTasks(), m.value += 1);
		}, { flush: "sync" }), b(() => {
			y.abortDetail(), z.abortTasks(), document.removeEventListener("click", q);
		}), t({
			refresh: (e) => R(e),
			refreshAll: X,
			updateTeamSnapshot: y.updateTeamSnapshot
		}), (t, n) => (r(), A("div", {
			ref_key: "rootRef",
			ref: s,
			class: "tm-root"
		}, [
			v("nav", Zs, [v("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: n[0] ||= (e) => o("back")
			}, " ← 返回工作区列表 "), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: S(x),
				onClick: X
			}, w(S(x) ? "刷新中…" : "刷新详情"), 9, Qs)]),
			u(Js, {
				placement: "summary",
				team: S(T),
				error: S(C),
				actions: S(E),
				callbacks: e.callbacks,
				"sync-disabled": S(U),
				reverifying: S(V),
				"show-permission-banner": S(O),
				"permission-banner-message": S(M),
				"tracked-tasks": S(H),
				onRetry: n[1] ||= (e) => void S(R)(),
				onSync: n[2] ||= (e) => void S(W)(),
				onReverify: n[3] ||= (e) => void S(ee)(),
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
			S(T) ? (r(), _(ks, {
				key: 0,
				team: S(T),
				actions: S(E),
				callbacks: e.callbacks,
				"permission-verified-at": S(D),
				"join-button-disabled": S(N),
				"join-button-title": S(P),
				"external-invite-action": S(F),
				"external-invite-title": S(I),
				"sync-disabled": S(U),
				syncing: S(B),
				reverifying: S(V),
				"seat-display": S(L),
				onOpenEdit: J,
				onOpenChangeManager: Y,
				onOpenTasks: S(te),
				onOpenJoin: n[4] ||= (e) => o("open-join", e),
				onOpenExternalInvite: n[5] ||= (e) => o("open-external-invite", e),
				onSync: n[6] ||= (e) => void S(W)(),
				onReverify: n[7] ||= (e) => void S(ee)()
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
			])) : S(x) ? (r(), A("section", $s, [...n[12] ||= [v("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [v("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), v("strong", null, "正在加载工作区详情…")], -1)]])) : f("", !0),
			v("div", ec, [v("div", tc, [v("button", {
				type: "button",
				role: "tab",
				class: g(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: n[8] ||= (e) => o("update:section", "members")
			}, [n[13] ||= v("span", null, "成员", -1), v("span", rc, w(S(T) ? S($)(S(T).confirmed_member_count, "待同步") : "—"), 1)], 10, nc), v("button", {
				type: "button",
				role: "tab",
				class: g(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: n[9] ||= (e) => o("update:section", "invitations")
			}, [n[14] ||= v("span", null, "邀请", -1), v("span", ac, [S(T) ? (r(), A(h, { key: 0 }, [j(w((S(T).processing_count ?? 0) > 0 ? `${S($)(S(T).pending_invite_count, "待同步")} · 处理中 ${S(T).processing_count}` : S($)(S(T).pending_invite_count, "待同步")), 1)], 64)) : (r(), A(h, { key: 1 }, [j("—")], 64))])], 10, ic)])]),
			u(Js, {
				placement: "tasks",
				team: S(T),
				error: S(C),
				actions: S(E),
				callbacks: e.callbacks,
				"sync-disabled": S(U),
				reverifying: S(V),
				"show-permission-banner": S(O),
				"permission-banner-message": S(M),
				"tracked-tasks": S(H)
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
			e.section === "members" ? (r(), _(Yo, {
				key: 2,
				ref_key: "membersTabRef",
				ref: l,
				api: e.api,
				"team-id": e.teamId,
				team: S(T),
				visible: S(p) && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: S(G),
				onMemberLeaveAccepted: S(ne)
			}, null, 8, [
				"api",
				"team-id",
				"team",
				"visible",
				"callbacks",
				"onRoleChangeAccepted",
				"onMemberLeaveAccepted"
			])) : (r(), _(ca, {
				key: 3,
				ref_key: "invitationsTabRef",
				ref: d,
				api: e.api,
				"team-id": e.teamId,
				visible: S(p) && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: n[10] ||= (e) => void S(R)({ silent: !0 }),
				onClearJoinRequest: n[11] ||= (e) => o("clear-join-request")
			}, null, 8, [
				"api",
				"team-id",
				"visible",
				"callbacks",
				"join-request-id"
			]))
		], 512));
	}
}), sc = ["aria-busy"], cc = { class: "tm-dialog__head" }, lc = { class: "tm-dialog__desc" }, uc = { class: "tm-mono" }, dc = ["disabled"], fc = { class: "tm-banner tm-banner--info" }, pc = { class: "tm-banner__copy" }, mc = { class: "tm-field" }, hc = ["placeholder", "disabled"], gc = { class: "tm-field__hint" }, _c = { class: "tm-field" }, vc = ["disabled"], yc = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, bc = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, xc = { class: "tm-banner__copy" }, Sc = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Cc = { class: "tm-field__hint" }, wc = { class: "tm-dialog__foot-right" }, Tc = ["disabled"], Ec = ["disabled"], Dc = /* @__PURE__ */ n({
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
		let n = e, i = t, s = C(() => n.open && n.visible), c = k();
		R(c, () => s.value, () => n.visible);
		let l = k(""), u = k(""), d = k(!1), p = k(""), m = k(!1), g = 0;
		a([() => n.open, () => n.team?.id], () => {
			++g, d.value = !1, p.value = "", m.value = !1;
		}, { flush: "sync" }), b(() => {
			++g;
		});
		let _ = C(() => {
			let e = n.team?.purchased_seats;
			return e == null || !Number.isFinite(e) ? "未返回" : `已购 ${e} 席`;
		});
		function y() {
			l.value = n.team?.display_name ?? "", u.value = n.team?.planned_member_limit !== null && n.team?.planned_member_limit !== void 0 ? String(n.team.planned_member_limit) : "", p.value = "", m.value = !1;
		}
		a([
			() => n.open,
			() => n.team?.id,
			() => n.team?.revision
		], ([e]) => {
			e && y();
		}, { immediate: !0 });
		function S() {
			let e = u.value.trim();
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
		async function T() {
			let e = n.team;
			if (!n.open || !e || d.value) return;
			p.value = "", m.value = !1;
			let t = l.value.trim();
			if (t.length > 120) {
				p.value = "工作区别名不能超过 120 个字符";
				return;
			}
			let r = S();
			if (!r.ok) {
				p.value = r.message;
				return;
			}
			let a = g, o = () => a === g && n.open && n.team?.id === e.id;
			d.value = !0;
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
				if (e instanceof N) {
					if (e.code === "team_revision_conflict" || e.code === "revision_conflict" || e.status === 409) {
						m.value = !0, p.value = "工作区状态已变更（版本冲突），请关闭后刷新最新信息再重新编辑", i("conflict");
						return;
					}
					p.value = e.message || Q(e.code);
				} else p.value = e instanceof Error ? e.message : "保存工作区设置失败";
			} finally {
				o() && (d.value = !1);
			}
		}
		function D() {
			d.value || i("close");
		}
		function O(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && D();
		}
		return (t, n) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamEditDialogTitle",
			"aria-busy": d.value,
			onCancel: x(D, ["prevent"]),
			onClick: O
		}, [v("div", cc, [v("div", null, [
			n[3] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			n[4] ||= v("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			v("p", lc, [e.team ? (r(), A(h, { key: 0 }, [
				n[2] ||= j(" 工作区：", -1),
				v("strong", uc, w(e.team.workspace_id), 1),
				j(" · 远端名称「" + w(e.team.name || "未返回") + "」 ", 1)
			], 64)) : f("", !0)])
		]), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: d.value,
			onClick: D
		}, " × ", 8, dc)]), v("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: x(T, ["prevent"])
		}, [
			v("div", fc, [v("div", pc, [
				v("span", null, [n[5] ||= j(" 当前远端已购席位：", -1), v("strong", null, w(_.value), 1)]),
				n[6] ||= v("span", null, "·", -1),
				n[7] ||= v("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			v("label", mc, [
				n[8] ||= v("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[0] ||= (e) => l.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: d.value
				}, null, 8, hc), [[E, l.value]]),
				v("span", gc, " 留空将清除自定义别名，恢复展示远端工作区名称「" + w(e.team?.name || "未返回") + "」。 ", 1)
			]),
			v("label", _c, [
				n[9] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[1] ||= (e) => u.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: d.value
				}, null, 8, vc), [[E, u.value]]),
				n[10] ||= v("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (r(), A("div", yc, [...n[11] ||= [v("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : f("", !0),
			p.value ? (r(), A("div", bc, [v("div", xc, w(p.value), 1)])) : f("", !0),
			v("div", Sc, [v("span", Cc, [e.team ? (r(), A(h, { key: 0 }, [j("当前修订版本 v" + w(e.team.revision), 1)], 64)) : f("", !0)]), v("div", wc, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: d.value,
				onClick: D
			}, w(m.value ? "关闭并刷新" : "取消"), 9, Tc), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: d.value || !e.team
			}, w(d.value ? "保存中…" : "保存修改"), 9, Ec)])])
		], 32)], 40, sc));
	}
}), Oc = ["aria-busy"], kc = { class: "tm-dialog__head" }, Ac = { class: "tm-dialog__desc" }, jc = { class: "tm-field" }, Mc = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Nc = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Pc = { class: "tm-banner__copy" }, Fc = { class: "tm-dialog__foot" }, Ic = { class: "tm-dialog__foot-right" }, Lc = ["disabled"], Rc = /* @__PURE__ */ n({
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
		let n = e, i = t, s = k(), c = C(() => n.open && n.visible);
		R(s, () => c.value, () => n.visible);
		let l = k(""), u = k(!1), d = k(""), p = k(!1), m = 0, g = null;
		function _() {
			++m, g?.abort(), g = null, u.value = !1, d.value = "", p.value = !1;
		}
		a([
			() => n.open,
			() => n.team?.id,
			() => n.visible
		], ([e, t], n) => {
			_(), e && (n?.[0] !== e || n?.[1] !== t) && (l.value = "");
		}, { flush: "sync" }), b(_);
		async function y() {
			let e = n.team;
			if (!c.value || !e || u.value) return;
			let t = l.value.trim();
			if (d.value = "", p.value = !1, t.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(t)) {
				d.value = "请输入有效的邮箱地址", p.value = !0;
				return;
			}
			let r = m, a = new AbortController();
			g = a;
			let o = () => r === m && c.value && n.team?.id === e.id && !a.signal.aborted;
			u.value = !0;
			try {
				let r = await n.api.inviteExternal(e.id, { email: t }, a.signal);
				if (!o()) return;
				let { occupied_count: s, effective_limit: c, additional_required: l } = r.capacity, u = "外部邀请请求已受理，可在邀请列表查看发送进度";
				s === null || c === null || l === null ? u = "外部邀请请求已受理，等待同步核对工作区人数与可用名额" : l > 0 && s + l > c && (u = `外部邀请请求已受理，当前占用 ${s} 人，上限 ${c} 人，名额不足，等待可用名额`), i("notify", u), i("submitted", r, e.id), i("close");
			} catch (e) {
				if (!o()) return;
				d.value = e instanceof Error ? e.message : "外部邀请请求提交失败，请重试", p.value = e instanceof N && e.field === "email";
			} finally {
				o() && (u.value = !1), g === a && (g = null);
			}
		}
		function T() {
			_(), i("close");
		}
		function D(e) {
			let t = s.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && T();
		}
		return (t, n) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: s,
			class: "tm-dialog",
			"aria-labelledby": "teamExternalInviteDialogTitle",
			"aria-busy": u.value,
			onCancel: x(T, ["prevent"]),
			onClick: D
		}, [
			v("div", kc, [v("div", null, [
				n[1] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				n[2] ||= v("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				v("p", Ac, [e.team ? (r(), A(h, { key: 0 }, [j("邀请加入「" + w(S(he)(e.team)) + "」", 1)], 64)) : f("", !0)])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭外部邀请弹窗",
				onClick: T
			}, "×")]),
			v("form", {
				id: "teamExternalInviteForm",
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: x(y, ["prevent"])
			}, [
				n[5] ||= v("div", { class: "tm-banner tm-banner--info" }, [v("div", { class: "tm-banner__copy" }, " 此邮箱将标记为外部账号，非本系统管理。邀请由对方自行接受。 ")], -1),
				v("label", jc, [
					n[3] ||= v("span", { class: "tm-field__label" }, "朋友的邮箱", -1),
					o(v("input", {
						"onUpdate:modelValue": n[0] ||= (e) => l.value = e,
						type: "email",
						name: "external-invite-email",
						autocomplete: "email",
						maxlength: "254",
						placeholder: "friend@example.com",
						disabled: u.value,
						"aria-invalid": p.value ? "true" : void 0,
						"aria-describedby": d.value ? "teamExternalInviteError" : "teamExternalInviteHint"
					}, null, 8, Mc), [[E, l.value]]),
					n[4] ||= v("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				d.value ? (r(), A("div", Nc, [v("div", Pc, w(d.value), 1)])) : f("", !0)
			], 32),
			v("div", Fc, [n[6] ||= v("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), v("div", Ic, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: T
			}, "取消"), v("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: u.value || !e.team
			}, w(u.value ? "提交中…" : "发送邀请"), 9, Lc)])])
		], 40, Oc));
	}
});
// src/features/teams/teamJoinState.ts
function zc(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function Bc(e) {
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
function Vc(e) {
	return e === "preparing" ? "正在准备" : Pe(e);
}
function Hc(e) {
	let t = k("preview"), n = k([]), r = k(!1), i = k(""), a = k(""), o = k(null), s = k(null), c = k(!1), l = k(""), u = k(""), d = k(!1), f = k(""), p = k(!1), m = k(""), h = k(""), g = k(null), _ = k(null), v = k(!1), y = k(""), b = { value: 0 }, x = C(() => e.open && e.visible), S = C(() => !e.initialTeam), w = C(() => o.value?.id || a.value || e.target?.targetTeamId || ""), T = C(() => s.value?.counts.eligible_count ?? 0), E = C(() => p.value || d.value || c.value || !o.value || !s.value ? !1 : s.value.capacity.can_submit && T.value > 0), D = C(() => {
		let e = s.value?.capacity;
		return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
	});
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
		effectiveTeamId: w,
		eligibleJoinCount: T,
		canConfirmJoin: E,
		meterOccupiedPercent: D,
		meterAddedPercent: C(() => {
			let e = s.value?.capacity;
			if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
			let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
			return Math.min(Math.max(0, 100 - D.value), Math.max(0, t));
		}),
		remainingAfterSubmit: C(() => {
			let e = s.value?.capacity;
			return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
		}),
		needsCapacityWait: C(() => {
			let e = s.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
			return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
		}),
		meterToneClass: C(() => {
			let e = s.value?.capacity;
			return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
		}),
		receiptPage: C(() => _.value?.page ?? 1),
		receiptTotalPages: C(() => Math.max(1, Math.ceil((_.value?.total ?? g.value?.counts.unique_count ?? 0) / (_.value?.page_size ?? 20)))),
		dialogEpoch: b
	};
}
// src/features/teams/useTeamJoinPreview.ts
function Uc(e, t) {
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
			if (zc(e) || i.signal.aborted) return;
			c.value = null, u.value = e instanceof N || e instanceof Error ? e.message : "生成加入预览失败";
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
			if (zc(e) || l.signal.aborted) return;
			a.value = e instanceof N || e instanceof Error ? e.message : "获取目标 Team 信息失败";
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
			let i = await e.api.list({
				page: 1,
				page_size: 50,
				include_facets: "0"
			}, t.signal);
			if (t.signal.aborted || !n.value) return;
			r.value = i.items, i.items.length === 1 && (o.value = i.items[0].id, s.value = i.items[0], await b(i.items[0].id));
		} catch (e) {
			if (zc(e) || t.signal.aborted) return;
			a.value = e instanceof N || e instanceof Error ? e.message : "加载可选 Team 列表失败";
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
// src/features/teams/useTeamJoinReceipt.ts
function Wc(e, t) {
	let { isActiveDialog: n, stage: r, receipt: i, receiptItems: a, receiptLoading: o, receiptError: s, receiptPage: c, receiptTotalPages: l } = t, u = null;
	function d() {
		u && (u.abort(), u = null, o.value = !1);
	}
	async function f(t) {
		if (!n.value || !i.value || o.value || t < 1 || a.value && t > l.value) return;
		let r = i.value.team_id, c = i.value.id;
		u && u.abort();
		let d = new AbortController();
		u = d, o.value = !0, s.value = "";
		try {
			let o = await e.api.getJoinRequest(r, c, {
				page: t,
				page_size: a.value?.page_size ?? 20
			}, d.signal);
			if (d.signal.aborted || !n.value || i.value?.id !== c) return;
			i.value = o.request, a.value = o;
		} catch (e) {
			if (zc(e) || d.signal.aborted) return;
			s.value = e instanceof Error ? e.message : "加载回执明细失败";
		} finally {
			u === d && (u = null, o.value = !1);
		}
	}
	return Rr({
		visible: () => n.value && r.value === "receipt",
		shouldPoll: () => !!(i.value && [
			"preparing",
			"queued",
			"running",
			"waiting"
		].includes(i.value.status)),
		onPoll: () => f(c.value)
	}), {
		loadReceiptPage: f,
		abortReceipt: d
	};
}
// src/features/teams/useTeamJoinLimit.ts
function Gc(e, t, n, r) {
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
			if (zc(e) || !v()) return;
			u.value = e instanceof N || e instanceof Error ? e.message : "设置本地计划人数上限失败";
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
function Kc(e, t, n, r) {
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
			if (e instanceof N) {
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
function qc(e, t) {
	let n = Hc(e), { stage: r, availableTeams: i, teamsLoading: o, teamsError: s, selectedTeamId: c, selectedTeam: l, preview: u, previewLoading: d, previewError: f, inlineLimitInput: p, savingLimit: m, limitError: h, submitting: g, submitError: _, submitNotice: v, receipt: y, receiptItems: x, receiptLoading: S, receiptError: C, isActiveDialog: w, dialogEpoch: T } = n, E = Uc(e, n), { runPreview: D, selectAndLoadTeam: O, loadTeamOptions: k, abortTeam: A, abortPreview: j } = E, { loadReceiptPage: M, abortReceipt: N } = Wc(e, n), { saveInlinePlannedLimit: P, abortLimit: F } = Gc(e, n, t, D), { confirmJoin: I } = Kc(e, n, t, {
		...E,
		loadReceiptPage: M
	});
	function L() {
		A(), j(), N(), F();
	}
	function R() {
		T.value++, L(), r.value = "preview", i.value = [], o.value = !1, s.value = "", c.value = "", l.value = null, u.value = null, d.value = !1, f.value = "", p.value = "", m.value = !1, h.value = "", g.value = !1, _.value = "", v.value = "", y.value = null, x.value = null, S.value = !1, C.value = "";
	}
	async function z() {
		R(), w.value && e.target && (e.initialTeam ? (l.value = e.initialTeam, c.value = e.initialTeam.id, await D(e.initialTeam.id)) : e.target.targetTeamId ? await O(e.target.targetTeamId) : await k());
	}
	function B() {
		g.value || m.value || (L(), t("close"));
	}
	return a(() => [
		e.open,
		e.initialTeam?.id,
		e.target
	], () => {
		e.open ? (R(), e.visible && z()) : (T.value++, L(), g.value = !1);
	}, { immediate: !0 }), a(() => e.visible, (t) => {
		t ? e.open && (r.value === "receipt" && y.value || (l.value ? u.value || D(l.value.id) : z())) : L();
	}), b(() => {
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
var Jc = {
	key: 0,
	class: "tm-field"
}, Yc = ["value", "disabled"], Xc = { value: "" }, Zc = ["value"], Qc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, $c = { class: "tm-banner__copy" }, el = /* @__PURE__ */ n({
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
		return (t, i) => e.needsTeamPicker ? (r(), A("div", Jc, [
			i[2] ||= v("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
			v("select", {
				value: e.selectedTeamId,
				disabled: e.teamsLoading || e.submitting || e.savingLimit,
				"aria-label": "选择目标 Team",
				onChange: i[0] ||= (e) => n("teamDropdownChange", e)
			}, [v("option", Xc, w(e.teamsLoading ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (r(!0), A(h, null, s(e.availableTeams, (t) => (r(), A("option", {
				key: t.id,
				value: t.id
			}, w(t.display_name || t.name || t.workspace_id) + "（" + w(t.workspace_id) + " · 成员 " + w(e.formatNullableCount(t.confirmed_member_count, "待同步")) + "） ", 9, Zc))), 128))], 40, Yc),
			e.teamsError ? (r(), A("div", Qc, [v("div", $c, w(e.teamsError), 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[1] ||= (e) => n("retry")
			}, " 重试 ")])) : f("", !0)
		])) : f("", !0);
	}
}), tl = { class: "tm-field" }, nl = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, rl = { class: "tm-field__label" }, il = { class: "tm-field__hint" }, al = { class: "tm-preview-grid" }, ol = { class: "tm-preview-stat is-highlight" }, sl = { class: "tm-preview-stat" }, cl = { class: "tm-preview-stat" }, ll = { class: "tm-preview-stat" }, ul = { class: "tm-preview-stat" }, dl = { class: "tm-preview-stat" }, fl = { class: "tm-preview-stat" }, pl = /* @__PURE__ */ n({
	__name: "TeamJoinPreviewSummary",
	props: {
		preview: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		return (t, n) => (r(), A("section", tl, [v("div", nl, [v("span", rl, " 本次选定名单拆解（去重共 " + w(e.preview.counts.unique_count) + " 个） ", 1), v("span", il, " 最近同步：" + w(e.preview.team_last_synced_at ? e.formatDateTime(e.preview.team_last_synced_at) : "尚未同步"), 1)]), v("div", al, [
			v("div", ol, [n[0] ||= v("span", null, "新加入目标", -1), v("strong", null, w(e.preview.counts.new_count), 1)]),
			v("div", sl, [n[1] ||= v("span", null, "已有邀请直接续接", -1), v("strong", null, w(e.preview.counts.resume_invite_count), 1)]),
			v("div", cl, [n[2] ||= v("span", null, "已是成员跳过", -1), v("strong", null, w(e.preview.counts.already_member_count), 1)]),
			v("div", ll, [n[3] ||= v("span", null, "同 Team 执行可复用", -1), v("strong", null, w(e.preview.counts.same_team_active_count), 1)]),
			v("div", ul, [n[4] ||= v("span", null, "已属其他Team跳过", -1), v("strong", null, w(e.preview.counts.another_team_count), 1)]),
			v("div", dl, [n[5] ||= v("span", null, "缺认证材料跳过", -1), v("strong", null, w(e.preview.counts.missing_auth_count), 1)]),
			v("div", fl, [n[6] ||= v("span", null, "账号不可用或身份变化", -1), v("strong", null, w(e.preview.counts.unavailable_count), 1)])
		])]));
	}
}), ml = { class: "tm-seat-meter__head" }, hl = { class: "tm-badge tm-badge--neutral" }, gl = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, _l = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, vl = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, yl = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, bl = ["disabled"], xl = ["disabled"], Sl = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, Cl = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, wl = { class: "tm-banner__copy" }, Tl = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, El = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, Dl = /* @__PURE__ */ n({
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
		let n = e, i = t, a = C({
			get: () => n.inlineLimitInput,
			set: (e) => i("update:inlineLimitInput", e)
		});
		return (t, n) => (r(), A(h, null, [
			v("section", { class: g(["tm-seat-meter", e.meterToneClass]) }, [
				v("div", ml, [n[2] ||= v("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), v("span", hl, " 依据：" + w(e.teamCapacityBasisLabel(e.preview.capacity.basis)), 1)]),
				v("div", gl, [v("div", {
					class: "tm-seat-meter__fill",
					style: D({ width: `${e.meterOccupiedPercent}%` })
				}, null, 4), v("div", {
					class: "tm-seat-meter__fill--added",
					style: D({ width: `${e.meterAddedPercent}%` })
				}, null, 4)]),
				v("div", _l, [v("span", null, [
					n[3] ||= j(" 已购席位：", -1),
					v("strong", null, w(e.formatNullableCount(e.preview.capacity.purchased_seats, "未返回", " 席")), 1),
					n[4] ||= j(" · 本地计划上限：", -1),
					v("strong", null, w(e.preview.capacity.planned_member_limit !== null && e.preview.capacity.planned_member_limit !== void 0 ? `${e.preview.capacity.planned_member_limit} 人` : "未设置"), 1)
				]), v("span", null, [
					n[5] ||= j(" 当前占用：", -1),
					v("strong", null, w(e.formatNullableCount(e.preview.capacity.occupied_count, "待同步", " 席")), 1),
					n[6] ||= j(" · 本次新增占席：", -1),
					v("strong", null, w(e.formatNullableCount(e.preview.capacity.additional_required, "待同步", " 席")), 1),
					n[7] ||= j(" · 提交后剩余：", -1),
					v("strong", null, w(e.formatNullableCount(e.remainingAfterSubmit, "待同步", " 席")), 1)
				])])
			], 2),
			e.preview.capacity.blocking_reason_code === "team_limit_required" ? (r(), A("div", vl, [
				n[8] ||= v("div", { class: "tm-banner__copy" }, [v("strong", null, "需先设置本地计划人数上限："), v("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
				v("div", yl, [o(v("input", {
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
				}, null, 8, bl), [[E, a.value]]), v("button", {
					type: "button",
					class: "tm-btn tm-btn--primary tm-btn--sm",
					disabled: e.savingLimit,
					onClick: n[1] ||= (e) => i("saveInlinePlannedLimit")
				}, w(e.savingLimit ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, xl)]),
				e.limitError ? (r(), A("span", Sl, w(e.limitError), 1)) : f("", !0)
			])) : !e.preview.capacity.can_submit && e.preview.capacity.blocking_reason_code ? (r(), A("div", Cl, [v("div", wl, w(e.teamReasonLabel(e.preview.capacity.blocking_reason_code)), 1)])) : f("", !0),
			e.needsCapacityWait ? (r(), A("div", Tl, [...n[9] ||= [v("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : f("", !0),
			e.preview.requires_sync ? (r(), A("div", El, [...n[10] ||= [v("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : f("", !0)
		], 64));
	}
}), Ol = { class: "tm-preview-grid" }, kl = { class: "tm-preview-stat" }, Al = { class: "tm-preview-stat is-highlight" }, jl = { class: "tm-preview-stat" }, Ml = { class: "tm-preview-stat" }, Nl = { class: "tm-preview-stat" }, Pl = ["disabled"], Fl = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Il = { class: "tm-banner__copy" }, Ll = ["aria-busy"], Rl = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, zl = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Bl = { class: "tm-cell-primary" }, Vl = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Hl = { class: "tm-cell-sub" }, Ul = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, Wl = ["onClick"], Gl = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Kl = ["disabled"], ql = { class: "tm-field__hint tm-tabular" }, Jl = ["disabled"], Yl = /* @__PURE__ */ n({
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
		return (t, i) => (r(), A(h, null, [
			v("div", Ol, [
				v("div", kl, [i[3] ||= v("span", null, "待处理", -1), v("strong", null, w(e.receipt.counts.pending_count), 1)]),
				v("div", Al, [i[4] ||= v("span", null, "已受理（含复用）", -1), v("strong", null, w(e.receipt.counts.accepted_count), 1)]),
				v("div", jl, [i[5] ||= v("span", null, "复用进行中", -1), v("strong", null, w(e.receipt.counts.reused_count), 1)]),
				v("div", Ml, [i[6] ||= v("span", null, "跳过", -1), v("strong", null, w(e.receipt.counts.skipped_count), 1)]),
				v("div", Nl, [i[7] ||= v("span", null, "受理失败", -1), v("strong", null, w(e.receipt.counts.failed_count), 1)])
			]),
			v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.receiptLoading,
				onClick: i[0] ||= (t) => n("loadReceiptPage", e.receiptPage)
			}, w(e.receiptLoading ? "正在刷新回执…" : "刷新回执"), 9, Pl),
			e.receiptError ? (r(), A("div", Fl, [v("div", Il, w(e.receiptError), 1)])) : f("", !0),
			v("div", {
				class: "tm-candidate-list",
				style: { "max-height": "280px" },
				"aria-busy": e.receiptLoading
			}, [e.receiptItems?.items.length ? f("", !0) : (r(), A("div", Rl, " 当前页暂无明细条目。 ")), (r(!0), A(h, null, s(e.receiptItems?.items ?? [], (t) => (r(), A("div", {
				key: t.ordinal,
				class: "tm-candidate-row"
			}, [v("div", zl, [v("div", Bl, [i[8] ||= v("span", null, "目标账号", -1), v("span", Vl, w(t.account_id ? `#${t.account_id}` : `目标 ${t.ordinal + 1}`), 1)]), v("div", Hl, w(t.message || (t.reason_code ? e.teamReasonLabel(t.reason_code) : "等待后台处理")), 1)]), v("div", Ul, [v("span", { class: g(["tm-badge", `tm-badge--${e.receiptOutcomeBadge(t.acceptance_status).tone}`]) }, w(e.receiptOutcomeBadge(t.acceptance_status).label), 3), t.task_id ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				onClick: (e) => n("openTask", t.task_id, t.run_id)
			}, " 查看任务 ", 8, Wl)) : f("", !0)])]))), 128))], 8, Ll),
			e.receiptTotalPages > 1 ? (r(), A("div", Gl, [
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage <= 1 || e.receiptLoading,
					onClick: i[1] ||= (t) => n("loadReceiptPage", e.receiptPage - 1)
				}, " 上一页 ", 8, Kl),
				v("span", ql, " 第 " + w(e.receiptPage) + " / " + w(e.receiptTotalPages) + " 页（共 " + w(e.receiptItems?.total ?? e.receipt.counts.unique_count) + " 条） ", 1),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage >= e.receiptTotalPages || e.receiptLoading,
					onClick: i[2] ||= (t) => n("loadReceiptPage", e.receiptPage + 1)
				}, " 下一页 ", 8, Jl)
			])) : f("", !0)
		], 64));
	}
}), Xl = ["aria-busy"], Zl = { class: "tm-dialog__head" }, Ql = { class: "tm-dialog__kicker" }, $l = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, eu = { class: "tm-mono" }, tu = { class: "tm-dialog__desc" }, nu = { class: "tm-mono" }, ru = ["disabled"], iu = {
	key: 0,
	class: "tm-dialog__body"
}, au = {
	key: 0,
	class: "tm-banner tm-banner--info",
	role: "status"
}, ou = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, su = { class: "tm-banner__copy" }, cu = {
	key: 3,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, lu = { class: "tm-banner__copy" }, uu = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, du = { class: "tm-banner__copy" }, fu = {
	key: 1,
	class: "tm-dialog__body"
}, pu = { class: "tm-dialog__foot" }, mu = { class: "tm-dialog__foot-right" }, hu = ["disabled"], gu = ["disabled"], _u = { class: "tm-field__hint" }, vu = { class: "tm-dialog__foot-right" }, yu = /* @__PURE__ */ n({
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
		R(a, () => n.open && n.visible, () => n.visible);
		let { stage: o, availableTeams: s, teamsLoading: c, teamsError: l, selectedTeamId: d, selectedTeam: p, preview: m, previewLoading: _, previewError: y, inlineLimitInput: b, savingLimit: C, limitError: T, submitting: E, submitError: D, submitNotice: O, receipt: M, receiptItems: N, receiptLoading: P, receiptError: F, needsTeamPicker: I, effectiveTeamId: L, canConfirmJoin: z, meterOccupiedPercent: B, meterAddedPercent: V, remainingAfterSubmit: H, needsCapacityWait: U, meterToneClass: W, receiptPage: ee, receiptTotalPages: te, onTeamDropdownChange: G, selectAndLoadTeam: ne, loadTeamOptions: K, runPreview: q, saveInlinePlannedLimit: J, confirmJoin: Y, loadReceiptPage: X, requestClose: Z } = qc(n, i);
		function re(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Z();
		}
		return (t, n) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": S(E) || S(C) || S(_) || S(P),
			onCancel: n[9] ||= x((...e) => S(Z) && S(Z)(...e), ["prevent"]),
			onClick: re
		}, [
			v("div", Zl, [v("div", null, [
				v("p", Ql, w(S(o) === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				v("h3", $l, [j(w(S(o) === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), S(o) === "receipt" && S(M) ? (r(), A(h, { key: 0 }, [v("span", eu, "#" + w(S(M).id), 1), v("span", {
					class: g(["tm-badge", `tm-badge--${S(Fe)(S(M).status)}`]),
					role: "status"
				}, w(S(Vc)(S(M).status)), 3)], 64)) : f("", !0)]),
				v("p", tu, [S(p) ? (r(), A(h, { key: 0 }, [
					n[10] ||= j(" 目标工作区：", -1),
					v("strong", null, w(S(p).display_name || S(p).name || S(p).workspace_id), 1),
					n[11] ||= j(" （", -1),
					v("span", nu, w(S(p).workspace_id), 1),
					n[12] ||= j("） ", -1)
				], 64)) : (r(), A(h, { key: 1 }, [j(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: S(E) || S(C),
				onClick: n[0] ||= (...e) => S(Z) && S(Z)(...e)
			}, " × ", 8, ru)]),
			S(o) === "preview" ? (r(), A("div", iu, [
				u(el, {
					"needs-team-picker": S(I),
					"selected-team-id": S(d),
					"teams-loading": S(c),
					submitting: S(E),
					"saving-limit": S(C),
					"available-teams": S(s),
					"teams-error": S(l),
					"format-nullable-count": S($),
					onTeamDropdownChange: S(G),
					onRetry: n[1] ||= (t) => e.target?.targetTeamId ? S(ne)(e.target.targetTeamId) : S(K)()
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
				S(_) ? (r(), A("div", au, [...n[13] ||= [v("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : f("", !0),
				S(y) ? (r(), A("div", ou, [v("div", su, w(S(y)), 1), S(L) ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[2] ||= (e) => S(q)(S(L))
				}, " 重新核算 ")) : f("", !0)])) : f("", !0),
				S(m) ? (r(), A(h, { key: 2 }, [u(pl, {
					preview: S(m),
					"format-date-time": e.formatDateTime
				}, null, 8, ["preview", "format-date-time"]), u(Dl, {
					preview: S(m),
					"meter-tone-class": S(W),
					"meter-occupied-percent": S(B),
					"meter-added-percent": S(V),
					"remaining-after-submit": S(H),
					"needs-capacity-wait": S(U),
					"inline-limit-input": S(b),
					"saving-limit": S(C),
					"limit-error": S(T),
					"format-nullable-count": S($),
					"team-capacity-basis-label": S(ze),
					"team-reason-label": S(Q),
					"onUpdate:inlineLimitInput": n[3] ||= (e) => b.value = e,
					onSaveInlinePlannedLimit: S(J)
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
				S(O) ? (r(), A("div", cu, [v("div", lu, w(S(O)), 1)])) : f("", !0),
				S(D) ? (r(), A("div", uu, [v("div", du, w(S(D)), 1)])) : f("", !0)
			])) : S(M) ? (r(), A("div", fu, [u(Yl, {
				receipt: S(M),
				"receipt-items": S(N),
				"receipt-loading": S(P),
				"receipt-error": S(F),
				"receipt-page": S(ee),
				"receipt-total-pages": S(te),
				"receipt-outcome-badge": S(Bc),
				"team-reason-label": S(Q),
				onLoadReceiptPage: S(X),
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
			v("div", pu, [S(o) === "preview" ? (r(), A(h, { key: 0 }, [n[14] ||= v("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), v("div", mu, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: S(E) || S(C),
				onClick: n[5] ||= (...e) => S(Z) && S(Z)(...e)
			}, " 取消 ", 8, hu), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !S(z),
				onClick: n[6] ||= (...e) => S(Y) && S(Y)(...e)
			}, w(S(E) ? "正在受理…" : "确认发起加入"), 9, gu)])], 64)) : (r(), A(h, { key: 1 }, [v("span", _u, " 共请求 " + w(S(M)?.counts.requested_count ?? 0) + " 个目标账号 ", 1), v("div", vu, [S(L) ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: n[7] ||= (e) => i("openTeamDetail", S(L))
			}, " 进入 Team 邀请列表追踪 ")) : f("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: n[8] ||= (...e) => S(Z) && S(Z)(...e)
			}, " 完成并关闭 ")])], 64))])
		], 40, Xl));
	}
});
// src/features/teams/useTeamsList.ts
function bu(t, n) {
	let r = Lr(() => t.visible), i = e({
		page: 1,
		page_size: 20,
		q: "",
		role: "",
		last_sync_status: ""
	}), o = k(!1), s = k(""), l = k([]), u = k(0), d = k({}), f = k(/* @__PURE__ */ new Set()), p = null, m = 0;
	function h() {
		m += 1, p?.abort(), p = null;
	}
	let g = Kr(i, H, h), _ = C(() => l.value.length > 0 && l.value.every((e) => f.value.has(e.id))), v = C(() => !_.value && l.value.some((e) => f.value.has(e.id)));
	function y(e) {
		let t = new Set(f.value);
		for (let n of l.value) e ? t.add(n.id) : t.delete(n.id);
		f.value = t;
	}
	function x(e, t) {
		let n = new Set(f.value);
		t ? n.add(e) : n.delete(e), f.value = n;
	}
	function S() {
		f.value = /* @__PURE__ */ new Set();
	}
	let w = C(() => {
		let e = [];
		return i.q && e.push({
			key: "q",
			label: `关键词：${i.q}`,
			removeLabel: "清除关键词筛选"
		}), i.role && e.push({
			key: "role",
			label: `母号角色：${ve(i.role)}`,
			removeLabel: "清除母号角色筛选"
		}), i.last_sync_status && e.push({
			key: "last_sync_status",
			label: `同步状态：${xe(i.last_sync_status)}`,
			removeLabel: "清除同步状态筛选"
		}), e;
	}), T = C(() => w.value.length > 0);
	function E(e) {
		e === "q" ? L() : (e === "role" ? i.role = "" : e === "last_sync_status" && (i.last_sync_status = ""), i.page = 1, g.scheduleRead());
	}
	function D() {
		M(), i.q = "", i.role = "", i.last_sync_status = "", i.page = 1, g.scheduleRead();
	}
	function O(e) {
		i.q = e, i.page = 1, g.scheduleRead();
	}
	let { searchDraft: A, setSearchDraft: j, resetSearchDraft: M, submitSearch: N, flushPendingSearch: P, compositionStart: F, compositionEnd: I } = qr(() => i.q, O);
	function L() {
		M(), i.q && O("");
	}
	function R(e) {
		i.role = e, i.page = 1, n.closeFilters(), g.scheduleRead();
	}
	function z(e) {
		i.last_sync_status = e, i.page = 1, n.closeFilters(), g.scheduleRead();
	}
	function B(e) {
		e !== i.page && (n.closeMenu(), g.setPage(e));
	}
	function V(e) {
		e !== i.page_size && (n.closeMenu(), g.setSize(e));
	}
	async function H(e = {}) {
		if (!g.startRead(e.silent) || !r.value) return;
		p?.abort();
		let a = new AbortController();
		p = a;
		let c = ++m;
		e.silent || (o.value = !0), s.value = "";
		let f = {
			page_size: i.page_size,
			include_facets: String(e.includeFacets ?? 1),
			...i.q ? { q: i.q } : {},
			...i.role ? { role: i.role } : {},
			...i.last_sync_status ? { last_sync_status: i.last_sync_status } : {}
		}, h = () => !a.signal.aborted && c === m;
		try {
			let r = await g.readPage((e) => t.api.list({
				...f,
				page: e
			}, a.signal), h, {
				silent: e.silent,
				clearRows: () => {
					l.value = [], n.onResult(l.value);
				}
			});
			if (!r || !h()) return;
			let i = r.response;
			l.value = r.outOfRange ? [] : i.items, r.outOfRange && (s.value = Gr), u.value = i.total, n.onResult(l.value), i.facets && Object.keys(i.facets).length > 0 && (d.value = i.facets);
		} catch (t) {
			if (!h()) return;
			let n = t instanceof Error ? t.message : "加载 Team 工作区列表失败";
			e.silent || (s.value = n);
		} finally {
			p === a && (p = null), c === m && (o.value = !1);
		}
	}
	function U(e) {
		f.value = new Set([...f.value].filter((t) => t !== e)), l.value = l.value.filter((t) => t.id !== e), u.value = Math.max(0, u.value - 1);
	}
	return Rr({
		visible: () => t.visible,
		shouldPoll: () => l.value.some(qe),
		onPoll: () => H({
			silent: !0,
			includeFacets: 0
		}),
		onResume: !1,
		intervalMs: 3e3
	}), c(() => {
		H();
	}), a(r, (e) => {
		e ? g.scheduleRead(P) : (g.cancel(), h(), o.value = !1, n.onHidden());
	}, { flush: "sync" }), b(() => {
		h();
	}), {
		setSearchDraft: j,
		submitSearch: N,
		compositionStart: F,
		compositionEnd: I,
		query: i,
		searchDraft: A,
		loading: o,
		error: s,
		items: l,
		total: u,
		facets: d,
		selectedIds: f,
		pageSelected: _,
		pageIndeterminate: v,
		activeFilterChips: w,
		isFiltered: T,
		toggleSelectAllPage: y,
		toggleSelectRow: x,
		clearSelection: S,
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
function xu(e, t) {
	let n = k(!1), r = k(/* @__PURE__ */ new Set());
	async function i(n) {
		if (r.value.has(n.id)) return;
		let i = new Set(r.value);
		i.add(n.id), r.value = i;
		try {
			let r = await e.api.syncTeam(n.id);
			e.callbacks.notify(r.reused ? `工作区「${he(n)}」已有进行中的同步任务` : `已启动工作区「${he(n)}」同步`), await t.fetchList({
				silent: !0,
				includeFacets: 0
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
					includeFacets: 0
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
var Su = {
	scope: "col",
	class: "ui-col-check"
}, Cu = [
	"checked",
	"indeterminate",
	"disabled"
], wu = { scope: "col" }, Tu = { scope: "col" }, Eu = { class: "list-filter-options" }, Du = { class: "list-filter-option" }, Ou = ["checked"], ku = [
	"value",
	"checked",
	"onChange"
], Au = { key: 0 }, ju = { class: "list-filter-actions" }, Mu = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, Nu = {
	scope: "col",
	title: "远端待接受的邀请数"
}, Pu = { scope: "col" }, Fu = { scope: "col" }, Iu = { scope: "col" }, Lu = { class: "list-filter-options" }, Ru = { class: "list-filter-option" }, zu = ["checked"], Bu = [
	"value",
	"checked",
	"onChange"
], Vu = { key: 0 }, Hu = { class: "list-filter-actions" }, Uu = /* @__PURE__ */ n({
	__name: "TeamsListFilters",
	props: {
		query: {},
		facets: {},
		visible: { type: Boolean },
		openFilter: {},
		pageSelected: { type: Boolean },
		pageIndeterminate: { type: Boolean },
		empty: { type: Boolean }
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
		let n = e, a = t, o = [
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
		function l(e, t) {
			let r = n.facets[e];
			if (!r) return null;
			let i = r.find((e) => e.value === t);
			return i ? i.count : null;
		}
		return (t, n) => (r(), A("thead", null, [v("tr", null, [
			v("th", Su, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页工作区",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.empty,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, Cu)]),
			v("th", wu, [n[23] ||= j(" 工作区 ", -1), u(G, {
				label: "工作区",
				onStart: n[1] ||= (e) => a("resize", 1, e),
				onNudge: n[2] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", Tu, [u(B, {
				label: "管理母号",
				active: !!e.query.role,
				summary: e.query.role ? S(ve)(e.query.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[6] ||= (e) => a("filter", e ? "role" : null)
			}, {
				default: i(() => [v("fieldset", Eu, [
					n[25] ||= v("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
					v("label", Du, [v("input", {
						type: "radio",
						name: "team-role",
						value: "",
						checked: !e.query.role,
						onChange: n[3] ||= (e) => a("role", "")
					}, null, 40, Ou), n[24] ||= v("span", null, "全部角色", -1)]),
					(r(), A(h, null, s(o, (t) => v("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						v("input", {
							type: "radio",
							name: "team-role",
							value: t.value,
							checked: e.query.role === t.value,
							onChange: (e) => a("role", t.value)
						}, null, 40, ku),
						v("span", null, w(t.label), 1),
						l("role", t.value) === null ? f("", !0) : (r(), A("small", Au, w(l("role", t.value)), 1))
					])), 64))
				]), v("div", ju, [v("button", {
					type: "button",
					onClick: n[4] ||= (e) => a("role", "")
				}, "清除"), v("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[5] ||= (e) => a("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			]), u(G, {
				label: "管理母号",
				onStart: n[7] ||= (e) => a("resize", 2, e),
				onNudge: n[8] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", Mu, [n[26] ||= j(" 已确认 ", -1), u(G, {
				label: "已确认成员",
				onStart: n[9] ||= (e) => a("resize", 3, e),
				onNudge: n[10] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", Nu, [n[27] ||= j(" 待接受 ", -1), u(G, {
				label: "待接受邀请",
				onStart: n[11] ||= (e) => a("resize", 4, e),
				onNudge: n[12] ||= (e) => a("nudge", 4, e)
			})]),
			v("th", Pu, [n[28] ||= j(" 处理中 ", -1), u(G, {
				label: "处理中",
				onStart: n[13] ||= (e) => a("resize", 5, e),
				onNudge: n[14] ||= (e) => a("nudge", 5, e)
			})]),
			v("th", Fu, [n[29] ||= j(" 席位 / 上限 ", -1), u(G, {
				label: "席位 / 上限",
				onStart: n[15] ||= (e) => a("resize", 6, e),
				onNudge: n[16] ||= (e) => a("nudge", 6, e)
			})]),
			v("th", Iu, [u(B, {
				label: "最近同步",
				active: !!e.query.last_sync_status,
				summary: e.query.last_sync_status ? S(xe)(e.query.last_sync_status) : "",
				open: e.visible && e.openFilter === "last_sync_status",
				"onUpdate:open": n[20] ||= (e) => a("filter", e ? "last_sync_status" : null)
			}, {
				default: i(() => [v("fieldset", Lu, [
					n[31] ||= v("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
					v("label", Ru, [v("input", {
						type: "radio",
						name: "team-sync",
						value: "",
						checked: !e.query.last_sync_status,
						onChange: n[17] ||= (e) => a("sync-status", "")
					}, null, 40, zu), n[30] ||= v("span", null, "全部同步状态", -1)]),
					(r(), A(h, null, s(c, (t) => v("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						v("input", {
							type: "radio",
							name: "team-sync",
							value: t.value,
							checked: e.query.last_sync_status === t.value,
							onChange: (e) => a("sync-status", t.value)
						}, null, 40, Bu),
						v("span", null, w(t.label), 1),
						l("last_sync_status", t.value) === null ? f("", !0) : (r(), A("small", Vu, w(l("last_sync_status", t.value)), 1))
					])), 64))
				]), v("div", Hu, [v("button", {
					type: "button",
					onClick: n[18] ||= (e) => a("sync-status", "")
				}, "清除"), v("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[19] ||= (e) => a("filter", null)
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			]), u(G, {
				label: "最近同步",
				onStart: n[21] ||= (e) => a("resize", 7, e),
				onNudge: n[22] ||= (e) => a("nudge", 7, e)
			})]),
			n[32] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Wu = { class: "ui-col-check" }, Gu = ["aria-label", "checked"], Ku = { "data-label": "工作区" }, qu = { class: "tm-workspace-identity" }, Ju = { class: "tm-workspace-copy" }, Yu = { class: "tm-workspace-title-row" }, Xu = ["title"], Zu = { class: "tm-workspace-sub" }, Qu = ["title"], $u = { class: "tm-workspace-sub" }, ed = ["aria-label"], td = { "data-label": "管理母号" }, nd = { class: "tm-cell-stack" }, rd = { class: "tm-cell-primary" }, id = ["title"], ad = { key: 1 }, od = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, sd = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, cd = { "data-label": "已确认成员" }, ld = { class: "tm-metric-cell" }, ud = { "data-label": "待接受邀请" }, dd = { class: "tm-metric-cell" }, fd = { "data-label": "处理中" }, pd = { class: "tm-metric-cell" }, md = { "data-label": "席位 / 上限" }, hd = { class: "tm-cell-stack" }, gd = { class: "tm-cell-primary" }, _d = { class: "tm-cell-sub" }, vd = { "data-label": "最近同步" }, yd = { class: "tm-cell-stack" }, bd = { class: "tm-cell-primary" }, xd = {
	key: 0,
	class: "tm-badge__dot"
}, Sd = { class: "tm-cell-sub tm-tabular" }, Cd = { "data-label": "操作" }, wd = { class: "tm-row-actions" }, Td = ["disabled"], Ed = ["data-team-more"], Dd = /* @__PURE__ */ n({
	__name: "TeamListRow",
	props: {
		team: {},
		selected: { type: Boolean },
		syncing: { type: Boolean },
		visible: { type: Boolean },
		openActionId: {},
		deleteOpen: { type: Boolean },
		formatDateTime: {}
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
		function a(e) {
			return `tm-badge--${e}`;
		}
		return (t, o) => (r(), A("tr", { class: g({ "is-selected": e.selected }) }, [
			v("td", Wu, [v("input", {
				type: "checkbox",
				"aria-label": `选择工作区 ${S(he)(e.team)}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.team.id, t.target.checked)
			}, null, 40, Gu)]),
			v("td", Ku, [v("div", qu, [v("div", {
				class: "tm-workspace-avatar",
				style: D({ "--tm-hue": String(S(Ge)(e.team.workspace_id)) }),
				"aria-hidden": "true"
			}, w(S(Ke)(S(he)(e.team))), 5), v("div", Ju, [
				v("div", Yu, [v("button", {
					type: "button",
					class: "tm-workspace-name-btn",
					title: S(he)(e.team),
					onClick: o[1] ||= (t) => n("open-detail", e.team.id, "members")
				}, w(S(he)(e.team)), 9, Xu)]),
				v("div", Zu, [v("span", {
					class: "tm-mono",
					title: e.team.workspace_id
				}, w(e.team.workspace_id), 9, Qu)]),
				v("div", $u, [v("span", { class: g(["tm-badge", a(S(we)(e.team.availability?.status))]) }, w(S(Ce)(e.team.availability?.status)), 3)]),
				e.team.last_sync_status === "failed" || S(Te)(e.team) ? (r(), A("div", {
					key: 0,
					class: g(["tm-cell-sub tm-availability-reason", { "is-danger": e.team.last_sync_status === "failed" }])
				}, w(e.team.last_sync_status === "failed" ? S(Ee)(e.team) : S(Te)(e.team)), 3)) : f("", !0),
				e.team.latest_sync_task?.task_id ? (r(), A("button", {
					key: 1,
					type: "button",
					class: "tm-link-btn tm-tabular",
					"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
					onClick: o[2] ||= (t) => n("task", e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
				}, " 同步任务 #" + w(e.team.latest_sync_task.task_id), 9, ed)) : f("", !0)
			])])]),
			v("td", td, [v("div", nd, [v("div", rd, [e.team.manager_account.id ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn",
				title: e.team.manager_account.email || void 0,
				onClick: o[3] ||= (t) => n("account", e.team.manager_account.id)
			}, w(e.team.manager_account.email || `#${e.team.manager_account.id}`), 9, id)) : (r(), A("span", ad, w(e.team.manager_account.email || "—"), 1))]), v("div", od, [v("span", { class: g(["tm-badge", a(S(ye)(e.team.role))]) }, w(S(ve)(e.team.role)), 3), e.team.manager_account.archived ? (r(), A("span", sd, "已归档")) : f("", !0)])])]),
			v("td", cd, [v("div", ld, [v("span", { class: g(["tm-metric-val", { "is-null": e.team.confirmed_member_count === null }]) }, w(S($)(e.team.confirmed_member_count, "待同步")), 3)])]),
			v("td", ud, [v("div", dd, [v("span", { class: g(["tm-metric-val", { "is-null": e.team.pending_invite_count === null }]) }, w(S($)(e.team.pending_invite_count, "待同步")), 3)])]),
			v("td", fd, [v("div", pd, [v("span", { class: g(["tm-metric-val", { "is-processing": (e.team.processing_count ?? 0) > 0 }]) }, w(S($)(e.team.processing_count, "—")), 3)])]),
			v("td", md, [v("div", hd, [v("div", gd, [v("span", null, w(S(Be)(e.team).primary), 1)]), v("div", _d, [v("span", { class: g(["tm-badge", a(S(Be)(e.team).tone)]) }, w(S(Be)(e.team).secondary), 3)])])]),
			v("td", vd, [v("div", yd, [v("div", bd, [v("span", { class: g(["tm-badge", a(S(Se)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), A("span", xd)) : f("", !0), j(" " + w(S(xe)(e.team.last_sync_status)), 1)], 2)]), v("div", Sd, w(e.team.last_synced_at ? e.formatDateTime(e.team.last_synced_at) : "暂无成功快照"), 1)])]),
			v("td", Cd, [v("div", wd, [
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: o[4] ||= (t) => n("open-detail", e.team.id, "members")
				}, " 查看 "),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					title: "选择账号批量邀请并自动加入",
					onClick: o[5] ||= (t) => n("open-join", e.team)
				}, " 拉人 "),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.syncing || e.team.last_sync_status === "queued" || e.team.last_sync_status === "running",
					onClick: o[6] ||= (t) => n("sync", e.team)
				}, w(e.syncing ? "同步中" : "同步"), 9, Td),
				u(S(J), {
					open: e.visible && e.openActionId === e.team.id,
					modal: !1,
					"onUpdate:open": o[12] ||= (t) => n("menu", t ? e.team.id : null)
				}, {
					default: i(() => [u(S(Z), { "as-child": "" }, {
						default: i(() => [v("button", {
							type: "button",
							class: "tm-inline-menu-trigger",
							"data-team-more": e.team.id,
							"aria-label": "更多操作"
						}, "···", 8, Ed)]),
						_: 1
					}), u(S(Y), null, {
						default: i(() => [u(S(X), {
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
							default: i(() => [
								v("button", {
									type: "button",
									onClick: o[7] ||= (t) => n("tasks", e.team)
								}, " 查看相关任务 "),
								v("button", {
									type: "button",
									onClick: o[8] ||= (t) => n("edit", e.team)
								}, " 设置别名与上限 "),
								v("button", {
									type: "button",
									onClick: o[9] ||= (t) => n("change-manager", e.team)
								}, " 更换管理母号 "),
								v("button", {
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
}), Od = ["aria-busy"], kd = /* @__PURE__ */ n({
	__name: "TeamsListTable",
	props: {
		items: {},
		query: {},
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
		formatDateTime: {}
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = te({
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
		return (t, d) => (r(), A("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "Team 工作区表格，可横向滚动",
			"aria-busy": e.loading,
			onScroll: d[18] ||= (e) => n("close-menu")
		}, [v("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: D({ "--ui-table-width": `${S(o)}px` })
		}, [
			d[19] ||= v("caption", { class: "ui-sr-only" }, "已绑定的 ChatGPT Team 工作区列表", -1),
			v("colgroup", null, [(r(!0), A(h, null, s(S(a), (e, t) => (r(), A("col", {
				key: t,
				style: D({ width: `${e}px` })
			}, null, 4))), 128))]),
			u(Uu, {
				query: e.query,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				"page-selected": e.pageSelected,
				"page-indeterminate": e.pageIndeterminate,
				empty: !e.items.length,
				onSelectPage: d[0] ||= (e) => n("select-page", e),
				onRole: d[1] ||= (e) => n("role", e),
				onSyncStatus: d[2] ||= (e) => n("sync-status", e),
				onFilter: d[3] ||= (e) => n("filter", e),
				onResize: S(c),
				onNudge: S(l)
			}, null, 8, [
				"query",
				"facets",
				"visible",
				"open-filter",
				"page-selected",
				"page-indeterminate",
				"empty",
				"onResize",
				"onNudge"
			]),
			v("tbody", null, [(r(!0), A(h, null, s(e.items, (t) => (r(), _(Dd, {
				key: t.id,
				team: t,
				selected: e.selectedIds.has(t.id),
				syncing: e.syncingIds.has(t.id),
				visible: e.visible,
				"open-action-id": e.openActionId,
				"delete-open": e.deleteOpen,
				"format-date-time": e.formatDateTime,
				onOpenDetail: d[4] ||= (e, t) => n("open-detail", e, t),
				onOpenJoin: d[5] ||= (e) => n("open-join", e),
				onSelect: d[6] ||= (e, t) => n("select", e, t),
				onSync: d[7] ||= (e) => n("sync", e),
				onMenu: d[8] ||= (e) => n("menu", e),
				onTasks: d[9] ||= (e) => n("tasks", e),
				onEdit: d[10] ||= (e) => n("edit", e),
				onChangeManager: d[11] ||= (e) => n("change-manager", e),
				onDelete: d[12] ||= (e) => n("delete", e),
				onTask: d[13] ||= (e, t) => n("task", e, t),
				onAccount: d[14] ||= (e) => n("account", e)
			}, null, 8, [
				"team",
				"selected",
				"syncing",
				"visible",
				"open-action-id",
				"delete-open",
				"format-date-time"
			]))), 128)), e.items.length ? f("", !0) : (r(), _(ee, {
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
				onRetry: d[17] ||= (e) => n("refresh")
			}, {
				default: i(() => [!e.loading && !e.error && !e.isFiltered ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--primary",
					onClick: d[15] ||= (e) => n("open-bind")
				}, " 绑定已有 Team ")) : !e.loading && !e.error && e.isFiltered ? (r(), A("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: d[16] ||= (e) => n("clear-filters")
				}, " 清除筛选条件 ")) : f("", !0)]),
				_: 1
			}, 8, [
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 4)], 40, Od));
	}
}), Ad = ["aria-busy"], jd = { class: "tm-dialog__head" }, Md = ["disabled"], Nd = {
	key: 0,
	class: "tm-cell-stack"
}, Pd = { class: "tm-field__hint tm-mono" }, Fd = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Id = { class: "tm-banner__copy" }, Ld = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Rd = { class: "tm-dialog__foot-right" }, zd = ["disabled"], Bd = ["disabled"], Vd = /* @__PURE__ */ n({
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
		let n = e, i = t, o = k(), s = C(() => n.open && n.visible);
		R(o, () => s.value, () => n.visible);
		let c = k(!1), l = k(""), u = k(!1), d = 0, p = null;
		function m() {
			d += 1, p?.abort(), p = null, c.value = !1, l.value = "", u.value = !1;
		}
		a([
			() => n.open,
			() => n.team?.id,
			() => n.visible
		], m, { flush: "sync" }), b(m);
		function h() {
			c.value || (m(), i("close"));
		}
		async function g() {
			let e = n.team;
			if (!s.value || !e || c.value || u.value) return;
			let t = d, r = new AbortController();
			p = r, c.value = !0, l.value = "";
			let a = () => d === t && s.value && n.team?.id === e.id && !r.signal.aborted;
			try {
				if (await n.api.deleteTeam(e.id, { expected_revision: e.revision }, r.signal), !a()) return;
				i("deleted", e.id), i("close");
			} catch (e) {
				if (!a()) return;
				l.value = e instanceof Error ? e.message : "删除工作区失败，请重试", e && typeof e == "object" && "code" in e && e.code === "revision_conflict" && (u.value = !0, i("conflict"));
			} finally {
				a() && (c.value = !1), p === r && (p = null);
			}
		}
		function _(e) {
			let t = o.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(!n.width && !n.height || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && h();
		}
		return (t, n) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: o,
			class: "tm-dialog",
			"aria-labelledby": "teamDeleteTitle",
			"aria-describedby": "teamDeleteScope",
			"aria-busy": c.value,
			onCancel: x(h, ["prevent"]),
			onClick: _
		}, [v("div", jd, [n[0] ||= v("div", null, [v("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), v("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: c.value,
			onClick: h
		}, "×", 8, Md)]), v("form", {
			class: "tm-dialog__body",
			onSubmit: x(g, ["prevent"])
		}, [
			e.team ? (r(), A("div", Nd, [v("strong", null, w(S(he)(e.team)), 1), v("span", Pd, w(e.team.workspace_id), 1)])) : f("", !0),
			n[2] ||= v("div", { class: "tm-banner tm-banner--warning" }, [v("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, "将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。")], -1),
			l.value ? (r(), A("div", Fd, [v("div", Id, w(l.value), 1)])) : f("", !0),
			v("div", Ld, [n[1] ||= v("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), v("div", Rd, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: c.value,
				onClick: h
			}, w(u.value ? "关闭并刷新" : "取消"), 9, zd), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: c.value || !e.team || u.value
			}, w(c.value ? "删除中…" : "确认删除"), 9, Bd)])])
		], 32)], 40, Ad));
	}
}), Hd = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, Ud = { class: "ui-list-count" }, Wd = { key: 0 }, Gd = { class: "tm-search-box" }, Kd = ["value"], qd = ["disabled"], Jd = ["disabled"], Yd = {
	key: 0,
	class: "ui-list-bulkbar"
}, Xd = { class: "ui-list-bulkbar__count" }, Zd = /* @__PURE__ */ n({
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
	setup(e, { expose: n, emit: a }) {
		let o = e, s = a, l = k(null), d = k(null), p = k(null), h = k(null), g = null;
		function _() {
			d.value = null;
		}
		function y(e) {
			e.target instanceof Element && e.target.closest(".tm-list-menu__panel") || _();
		}
		c(() => {
			window.addEventListener("scroll", y, !0), window.addEventListener("resize", _);
		});
		let x = bu(o, {
			closeMenu: _,
			closeFilters: () => {
				l.value = null;
			},
			onResult: (e) => {
				d.value && !e.some((e) => e.id === d.value) && _();
			},
			onHidden: () => {
				_(), p.value = null;
			}
		}), { query: C, searchDraft: T, loading: E, error: D, items: O, total: M, facets: N, selectedIds: P, pageSelected: F, pageIndeterminate: I, activeFilterChips: L, isFiltered: R, toggleSelectAllPage: z, toggleSelectRow: B, clearSelection: W, removeFilter: ee, clearAllFilters: te, clearSearch: G, applyRoleFilter: ne, applySyncStatusFilter: K, handlePageChange: q, handleSizeChange: J, fetchList: Y, submitSearch: X, setSearchDraft: Z, compositionStart: re, compositionEnd: ie } = x, { bulkSyncing: ae, syncingIds: oe, handleSyncOne: se, handleBulkSync: ce } = xu(o, x);
		function le(e) {
			_(), o.callbacks.openTasksForTeam(e.id, he(e));
		}
		function ue(e) {
			_(), s("open-edit", e);
		}
		function de(e) {
			_(), s("open-change-manager", e);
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
			let t = p.value ? he(p.value) : e;
			x.removeDeleted(e), o.callbacks.notify(`已删除工作区「${t}」的本地管理记录`), await Y();
		}
		return b(() => {
			window.removeEventListener("scroll", y, !0), window.removeEventListener("resize", _);
		}), n({ refresh: (e) => Y({
			silent: e?.silent,
			includeFacets: +!e?.silent
		}) }), (t, n) => (r(), A("div", {
			ref_key: "listRootRef",
			ref: h,
			class: "tm-root"
		}, [v("section", Hd, [
			u(U, { filtered: S(R) }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !S(P).size || S(ae),
						onClick: n[5] ||= (e) => void S(ce)()
					}, w(S(ae) ? "同步提交中…" : "同步选中"), 9, qd),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(E),
						onClick: n[6] ||= (e) => void S(Y)()
					}, w(S(E) ? "刷新中…" : "刷新"), 9, Jd),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: n[7] ||= (e) => s("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: i(() => [
					v("span", Ud, [j(" 共 " + w(S(M).toLocaleString()) + " 个工作区 ", 1), S(P).size ? (r(), A("small", Wd, "已选 " + w(S(P).size) + " 项", 1)) : f("", !0)]),
					v("div", Gd, [
						n[20] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						v("input", {
							value: S(T),
							type: "search",
							"aria-label": "搜索工作区",
							placeholder: "搜索名称 / workspace_id / 母号邮箱",
							onInput: n[0] ||= (...e) => S(Z) && S(Z)(...e),
							onKeydown: n[1] ||= m((...e) => S(X) && S(X)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => S(re) && S(re)(...e),
							onCompositionend: n[3] ||= (...e) => S(ie) && S(ie)(...e)
						}, null, 40, Kd),
						S(T) ? (r(), A("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => S(G) && S(G)(...e)
						}, " × ")) : f("", !0)
					]),
					u(V, {
						items: S(L),
						onRemove: S(ee)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(P).size ? (r(), A("div", Yd, [v("span", Xd, "已跨页选中 " + w(S(P).size) + " 个工作区", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => S(W) && S(W)(...e)
			}, " 清空选择 ")])) : f("", !0),
			u(kd, {
				items: S(O),
				query: S(C),
				facets: S(N),
				"selected-ids": S(P),
				"syncing-ids": S(oe),
				loading: S(E),
				error: S(D),
				"is-filtered": S(R),
				visible: e.visible,
				"open-filter": l.value,
				"open-action-id": d.value,
				"delete-open": !!p.value,
				"page-selected": S(F),
				"page-indeterminate": S(I),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: S(z),
				onSelect: S(B),
				onRole: S(ne),
				onSyncStatus: S(K),
				onFilter: n[9] ||= (e) => l.value = e,
				onCloseMenu: _,
				onRefresh: n[10] ||= (e) => void S(Y)(),
				onClearFilters: S(te),
				onOpenBind: n[11] ||= (e) => s("open-bind"),
				onOpenDetail: n[12] ||= (e, t) => s("open-detail", e, t),
				onOpenJoin: n[13] ||= (e) => s("open-join", e),
				onSync: n[14] ||= (e) => void S(se)(e),
				onMenu: n[15] ||= (e) => d.value = e,
				onTasks: le,
				onEdit: ue,
				onChangeManager: de,
				onDelete: fe,
				onTask: n[16] ||= (t, n) => e.callbacks.openTask(t, n),
				onAccount: n[17] ||= (t) => e.callbacks.openAccountDetail(t)
			}, null, 8, [
				"items",
				"query",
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
			u(H, {
				page: S(C).page,
				size: S(C).page_size,
				total: S(M),
				busy: S(E),
				label: "Team 工作区列表分页",
				"onUpdate:page": S(q),
				"onUpdate:size": S(J)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]), u(Vd, {
			api: e.api,
			team: p.value,
			open: !!p.value,
			visible: e.visible,
			onClose: pe,
			onDeleted: n[18] ||= (e) => void me(e),
			onConflict: n[19] ||= (e) => void S(Y)({ silent: !0 })
		}, null, 8, [
			"api",
			"team",
			"open",
			"visible"
		])], 512));
	}
});
// src/features/teams/useTeamsNavigation.ts
function Qd(e) {
	return e?.view === "detail" && e.team_id ? {
		tab: "teams",
		view: "detail",
		team_id: P(e.team_id, "Team ID"),
		section: e.section === "invitations" ? "invitations" : "members"
	} : {
		tab: "teams",
		view: "list"
	};
}
function $d(e) {
	let { listRef: n } = e, r = Qd(e.initialNavigation), i = k(r.view), a = k(r.team_id ?? null), o = k(r.section ?? "members"), s = k({}), c = C(() => a.value && s.value[a.value] || ""), l = k(0), u = y(null);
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
		let p = Qd(r), m = i.value === "list";
		e.closeExternalInviteForNavigation(p), p.view === "detail" && p.team_id ? (m && typeof window < "u" && (l.value = window.scrollY || 0), i.value = "detail", a.value = p.team_id, o.value = p.section ?? "members", typeof window < "u" && m && t(() => window.scrollTo({ top: 0 }))) : (i.value = "list", a.value = null, o.value = "members", s.value = {}, u.value = null, t(() => {
			typeof window < "u" && window.scrollTo({ top: l.value }), m && n.value?.refresh({ silent: !0 });
		})), d.emit !== !1 && e.callbacks().onNavigation(f(), c);
	}
	function m(e, t = "members") {
		d(e), p({
			view: "detail",
			team_id: e,
			section: t
		}, "push");
	}
	function h() {
		p({ view: "list" }, "push");
	}
	function g(t) {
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
		handleOpenDetail: m,
		handleBackToList: h,
		handleUpdateSection: g
	};
}
// src/features/teams/useTeamModalSessions.ts
function ef(e) {
	let { listRef: n, detailRef: r } = e, { view: i, activeTeamId: a, activeDetailTeam: o, joinRequestFilters: s, navigate: c } = e.navigation, l = k(!1), u = k("bind"), d = y(null), f = k(!1), p = y(null), m = k(!1), h = y(null), g = k(!1), _ = y(null), v = y(null), b = k(!1), x = y(null);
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
		h.value = e, m.value = !0;
	}
	function D(e) {
		x.value = e, b.value = !0;
	}
	function O(e) {
		_.value = e.targetTeamId && o.value?.id === e.targetTeamId ? o.value : null, v.value = e, g.value = !0;
	}
	function A(e) {
		let t = h.value;
		m.value = !1, t && (_.value = t, v.value = {
			mode: "explicit",
			accountIds: e.accountIds,
			expectedEmails: e.expectedEmails,
			targetTeamId: t.id
		}, g.value = !0);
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
		f.value = !1, p.value?.id === e.id && (p.value = e), o.value?.id === e.id && (o.value = e), _.value?.id === e.id && (_.value = e), h.value?.id === e.id && (h.value = e), x.value?.id === e.id && (x.value = e), i.value === "detail" && a.value === e.id && r.value?.updateTeamSnapshot(e), n.value?.refresh({ silent: !0 });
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
	function R() {
		l.value = !1, f.value = !1, m.value = !1, g.value = !1, b.value = !1;
	}
	return {
		bindModalOpen: l,
		bindModalMode: u,
		bindTargetTeam: d,
		editModalOpen: f,
		editingTeam: p,
		candidateModalOpen: m,
		candidateTeam: h,
		joinModalOpen: g,
		joinInitialTeam: _,
		joinTarget: v,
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
var tf = { class: "tm-page-shell" }, nf = /* @__PURE__ */ n({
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
		let n = e, i = k(n.initialVisible), a = k(null), s = k(null), c = $d({
			initialNavigation: n.initialNavigation,
			callbacks: () => n.callbacks,
			listRef: a,
			closeExternalInviteForNavigation: (e) => w.closeExternalInviteForNavigation(e)
		}), { view: l, activeTeamId: d, activeSection: p, joinRequestFilterId: m, activeDetailTeam: h, clearJoinRequestFilter: g, navigationState: v, navigate: y, handleOpenDetail: b, handleBackToList: x, handleUpdateSection: C } = c, w = ef({
			navigation: c,
			listRef: a,
			detailRef: s
		}), { bindModalOpen: T, bindModalMode: E, bindTargetTeam: D, editModalOpen: j, editingTeam: M, candidateModalOpen: N, candidateTeam: P, joinModalOpen: F, joinInitialTeam: I, joinTarget: L, externalInviteModalOpen: R, externalInviteTeam: z, openBindModal: B, handleOpenChangeManager: V, handleOpenEdit: H, handleOpenJoinFromTeam: U, handleOpenExternalInvite: W, openJoinFromAccounts: ee, handleConfirmCandidates: te, handleTeamBound: G, handleManagerUpdated: ne, handleOpenExistingTeam: K, handleTeamUpdated: q, handleEditConflict: J, handleJoinSubmitted: Y, handleExternalInviteSubmitted: X, closeDialogs: Z } = w;
		function re(e) {
			i.value = e;
		}
		async function ie() {
			l.value === "detail" && d.value ? s.value?.refreshAll() : await a.value?.refresh();
		}
		return t({
			setVisible: re,
			navigate: y,
			navigationState: v,
			openJoinFromAccounts: ee,
			openBindModal: B,
			closeDialogs: Z,
			refresh: ie
		}), (t, n) => (r(), A("div", tf, [
			o(u(Zd, {
				ref_key: "listRef",
				ref: a,
				api: e.api,
				visible: i.value && S(l) === "list",
				callbacks: e.callbacks,
				onOpenDetail: S(b),
				onOpenBind: S(B),
				onOpenEdit: S(H),
				onOpenChangeManager: S(V),
				onOpenJoin: S(U)
			}, null, 8, [
				"api",
				"visible",
				"callbacks",
				"onOpenDetail",
				"onOpenBind",
				"onOpenEdit",
				"onOpenChangeManager",
				"onOpenJoin"
			]), [[O, S(l) === "list"]]),
			S(l) === "detail" && S(d) ? (r(), _(oc, {
				key: 0,
				ref_key: "detailRef",
				ref: s,
				api: e.api,
				"team-id": S(d),
				section: S(p),
				visible: i.value && S(l) === "detail",
				callbacks: e.callbacks,
				"join-request-id": S(m),
				onBack: S(x),
				"onUpdate:section": S(C),
				onOpenEdit: S(H),
				onOpenChangeManager: S(V),
				onOpenJoin: S(U),
				onOpenExternalInvite: S(W),
				onTeamLoaded: n[0] ||= (e) => h.value = e,
				onClearJoinRequest: n[1] ||= (e) => S(g)()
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
			u(yn, {
				open: S(T),
				api: e.api,
				mode: S(E),
				team: S(D),
				visible: i.value,
				onClose: n[2] ||= (e) => T.value = !1,
				onBound: S(G),
				onManagerUpdated: S(ne),
				onOpenExistingTeam: S(K),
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
			u(Dc, {
				open: S(j),
				api: e.api,
				team: S(M),
				visible: i.value,
				onClose: n[3] ||= (e) => j.value = !1,
				onUpdated: S(q),
				onConflict: S(J),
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
			u(Ir, {
				open: S(N),
				api: e.api,
				team: S(P),
				visible: i.value,
				onClose: n[4] ||= (e) => N.value = !1,
				onConfirmCandidates: S(te),
				onOpenAdvancedInAccounts: n[5] ||= (t) => {
					N.value = !1, e.callbacks.openAccountsCandidateMode(t);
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
			u(yu, {
				open: S(F),
				api: e.api,
				"initial-team": S(I),
				target: S(L),
				visible: i.value,
				"format-date-time": e.callbacks.formatDateTime,
				onClose: n[6] ||= (e) => F.value = !1,
				onSubmitted: S(Y),
				onOpenTask: n[7] ||= (t, n) => e.callbacks.openTask(t, n),
				onOpenTeamDetail: n[8] ||= (e) => {
					F.value = !1, S(y)({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: S(q),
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
			u(Rc, {
				open: S(R),
				api: e.api,
				team: S(z),
				visible: i.value,
				onClose: n[9] ||= (e) => R.value = !1,
				onSubmitted: S(X),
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
function rf(e, t) {
	let n = t.api ?? L(), r = T(nf, {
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
		closeDialogs: () => i.closeDialogs(),
		refresh: () => i.refresh(),
		destroy: () => r.unmount()
	};
}
export { rf as mountTeams };
