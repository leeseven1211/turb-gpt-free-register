import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, Q as l, S as u, Z as d, _ as f, a as p, c as m, d as h, dt as g, g as _, h as v, it as y, j as b, l as x, lt as S, m as C, mt as w, n as T, o as E, ot as D, pt as O, s as k, tt as A, v as j, x as M, y as N } from "./_plugin-vue_export-helper-PNBfOiF6.js";
import { a as P, i as F, o as I, r as L, t as R } from "./teams-CMgkRdWA.js";
import { t as z } from "./useNativeDialog-B9Yd_dZw.js";
import { t as B } from "./errorLabels-BBfo7YJe.js";
import { n as V } from "./pagination-Zv8HJD-5.js";
import { r as H, t as U } from "./ListFilterSummary-BtR7cY40.js";
import { t as W } from "./ListPagination-DOgERT3m.js";
import { t as ee } from "./ListToolbar-ls-JFm5z.js";
import { t as te } from "./TableState-CvomNGls.js";
import { n as G, t as K } from "./ColumnResizer-DEmdA7xP.js";
import { t as q } from "./ListResult-BaaoJ6Xw.js";
import { n as J } from "./tasks-CZxXcv3L.js";
import { i as ne } from "./taskIds-BlchWwUp.js";
import { i as Y, n as X, r as Z, t as re } from "./PopoverTrigger-BpiHNojf.js";
// src/features/teams/teamBindingState.ts
var ie = [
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
function ae(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function oe(e) {
	return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
}
function se(e) {
	let t = A(""), n = A(!1), r = A(""), i = A([]), a = A(null), o = A({}), s = A(!1), c = A(""), l = A(null), u = A(!1), d = A(""), f = A(""), p = A(Date.now()), m = A(""), h = A(""), g = A(""), _ = A(!1), v = A(null), y = A(!1), b = { value: 0 }, x = C(() => e.open && e.visible), S = C(() => e.mode === "change_manager"), w = C(() => i.value.find((e) => e.id === a.value) ?? null), T = C(() => u.value || l.value?.status === "queued" || l.value?.status === "running"), E = C(() => {
		if (y.value) return !0;
		if (!l.value || !l.value.expires_at) return !1;
		let e = Date.parse(l.value.expires_at);
		return Number.isFinite(e) && e <= p.value;
	}), D = C(() => l.value?.workspaces.find((e) => e.workspace_id === f.value) ?? null), O = C(() => {
		let e = l.value;
		if (!e) return -1;
		if (e.status === "success" || e.stage === "complete") return ie.length;
		let t = ie.findIndex((t) => t.key === e.stage);
		return t >= 0 ? t : e.status === "queued" ? 0 : 1;
	}), k = C(() => {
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
		canSubmit: k,
		isCurrentManager: j,
		isWorkspaceSelectable: M,
		workspaceDisabledReason: N,
		stepClass: P,
		dialogSession: b
	};
}
// src/api/teamBindingAccounts.ts
function ce(e) {
	if (!Array.isArray(e)) return [];
	let t = [];
	for (let n of e) {
		if (!n || typeof n != "object") continue;
		let e = n, r = L(e.team_id);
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
async function le(e, t) {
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
function ue({ response: e, rawText: t }) {
	let n = t ? I(t) : null;
	if (!e.ok || !n || n.ok === !1 || !Array.isArray(n.items)) {
		let t = n && typeof n.error == "string" && n.error || n && typeof n.message == "string" && n.message || `加载本地账号失败（HTTP ${e.status}）`;
		throw Error(t);
	}
	let r = [];
	for (let e of n.items) {
		if (!e || typeof e != "object") continue;
		let t = e, n = L(t.id);
		n && r.push({
			id: n,
			email: String(t.email || `账号 #${n}`),
			archived: !!t.archived,
			account_status: String(t.account_status || "未知状态"),
			team_memberships: ce(t.team_memberships)
		});
	}
	return r;
}
// src/features/teams/useTeamBindingAccounts.ts
function de(e) {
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
			let r = await le(n.value, e.signal);
			if (!r || e.signal.aborted || c !== e || !t.value) return;
			let i = ue(r);
			a.value = i, !o.value && i.length === 1 && !s(i[0]) && (o.value = i[0].id);
		} catch (t) {
			if (ae(t) || e.signal.aborted || c !== e) return;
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
function fe({ page_size: e, facets: t, ...n }) {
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
async function pe(e, t, n, r) {
	let { q: i, role: a, lastSyncStatus: o } = t.filters;
	return fe(await e.list({
		page_size: t.pageSize,
		include_facets: n ? "1" : "0",
		...i ? { q: i } : {},
		...a ? { role: a } : {},
		...o ? { last_sync_status: o } : {},
		page: t.page
	}, r));
}
async function me(e, t, n) {
	return fe(await e.list({
		page: t.page,
		page_size: t.pageSize,
		include_facets: "0"
	}, n));
}
// src/features/teams/useTeamManagerAssociations.ts
function he(e, t) {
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
				let i = await me(e.api, {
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
function ge(e) {
	return e.membership_state === "joined" && !!e.remote_user_id;
}
function _e(e, t) {
	return e.membership_state === "left" ? "成员已退出，可在任务中心查看结果或重试" : e.membership_state === "joined" ? e.account ? t && e.account.id === t ? "请先更换管理母号，再退出当前管理母号" : e.remote_user_id ? "" : "缺少远端用户标识，请先同步核验" : "外部账号未关联本地账号，无法执行退出" : "成员关系待确认，请先同步核验";
}
// src/features/teams/statusLabels.ts
var ve = Object.freeze({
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
	return ve[n] || (n ? B({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function ye(e) {
	return e.display_name || e.name || e.workspace_id;
}
function be(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var xe = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function Se(e) {
	return xe[e] || "待核验";
}
function Ce(e) {
	return e === "owner" ? "active" : e === "admin" ? "success" : e === "unknown" ? "warning" : "neutral";
}
var we = Object.freeze({
	never: "未同步",
	queued: "排队同步",
	running: "同步中",
	success: "已同步",
	partial_success: "部分同步",
	failed: "同步失败",
	interrupted: "同步中断"
});
function Te(e) {
	return we[e || "never"] || "待同步";
}
function Ee(e) {
	return e === "success" ? "success" : e === "queued" || e === "running" ? "active" : e === "failed" ? "danger" : e === "partial_success" || e === "interrupted" ? "warning" : "neutral";
}
function De(e) {
	return {
		available: "工作区可用",
		deactivated: "工作区已停用",
		unavailable: "工作区不可用",
		unknown: "可用性待核验"
	}[e || "unknown"] || "可用性待核验";
}
function Oe(e) {
	return e === "available" ? "success" : e === "deactivated" ? "danger" : e === "unavailable" ? "warning" : "neutral";
}
function ke(e) {
	let t = e.availability;
	return t?.message?.trim() || (t?.reason_code ? Q(t.reason_code) : "");
}
function Ae(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? Q(t.code) : "") || ke(e) || "同步任务未返回失败原因，请查看最近同步任务";
}
var je = Object.freeze({
	joined: "已加入",
	left: "已退出",
	unconfirmed: "待确认"
});
function Me(e) {
	return je[e || "unconfirmed"] || "待确认";
}
function Ne(e) {
	return e === "joined" ? "success" : e === "left" ? "danger" : "warning";
}
var Pe = Object.freeze({
	not_sent: "未发邀请",
	pending: "待接受邀请",
	accepted: "邀请已接受",
	revoked: "邀请已撤回",
	expired: "邀请已过期",
	unconfirmed: "邀请待确认"
});
function Fe(e) {
	return Pe[e || "unconfirmed"] || "邀请待确认";
}
var Ie = Object.freeze({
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
}), Le = /* @__PURE__ */ new Set([
	"queued",
	"running",
	"waiting",
	"cancelling",
	"settling",
	"stopping"
]);
function Re(e) {
	return Ie[e || "none"] || "状态待核对";
}
function ze(e) {
	return e === "success" ? "success" : Le.has(e || "") ? "active" : e === "failed" || e === "deactivated" ? "danger" : e === "partial_success" || e === "interrupted" || e === "unsupported" ? "warning" : "neutral";
}
var Be = Object.freeze({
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
function Ve(e) {
	return e ? Be[e] || e : "尚无活跃阶段";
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
var He = Object.freeze({
	purchased_seats: "已购席位",
	planned_member_limit: "本地计划上限",
	unavailable: "席位待确认"
});
function Ue(e) {
	return He[e || "unavailable"] || "席位待确认";
}
function $(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function We(e) {
	let t = be(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function Ge(e) {
	return {
		primary: Fe(e.invitation_state),
		secondary: `成员：${Me(e.membership_state)}`,
		tone: e.membership_state === "joined" ? "success" : e.invitation_state === "pending" ? "active" : e.invitation_state === "revoked" || e.invitation_state === "expired" ? "danger" : "neutral"
	};
}
function Ke(e) {
	return e.invite_only === !0 || e.account === null;
}
function qe(e) {
	let t = e.latest_execution;
	return {
		primary: (Ke(e) ? {
			queued: "排队发送邀请",
			running: "正在发送邀请",
			waiting: "等待发送邀请"
		}[t.status] : void 0) || Re(t.status),
		secondary: [Ve(t.stage), t.waiting_reason_code ? Q(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: ze(t.status)
	};
}
function Je(e) {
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
	} : Le.has(t.status) ? {
		label: Ke(e) ? "正在发送邀请" : "正在处理加入",
		secondary: "",
		detail: "",
		tone: "active"
	} : Ke(e) && e.invitation_state === "pending" ? {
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
function Ye(e) {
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
function Xe(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function Ze(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/useTeamBindingProbe.ts
function Qe(e, t) {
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
			if (ae(e) || r.signal.aborted) return;
			o.value = !1, s.value = e instanceof P || e instanceof Error ? e.message : "轮询探测状态失败";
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
				manager_account_id: F(l, "管理母号 ID"),
				...r.value && e.team ? { target_workspace_id: e.team.workspace_id } : {}
			}, u.signal);
			if (u.signal.aborted || !n.value) return;
			await E(t.probe_id, u);
		} catch (e) {
			if (ae(e) || u.signal.aborted) return;
			o.value = !1, s.value = e instanceof P || e instanceof Error ? e.message : "发起绑定探测失败";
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
function $e(e, t, n) {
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
				if (e instanceof P) {
					if (e.code === "team_probe_expired" || e.code === "probe_expired") {
						m.value = !0, l.value = "核验结果已过期，请重新探测后再提交";
						return;
					}
					if (e.code === "team_already_bound") {
						let t = L(e.details.existing_team_id);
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
				if (e instanceof P) {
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
function et(e, t) {
	let n = se(e), { searchQuery: r, accountsLoading: i, accountsError: o, accounts: s, selectedAccountId: c, probe: l, probeError: u, selectedWorkspaceId: d, displayNameInput: f, plannedLimitInput: p, formError: m, conflictExistingTeamId: h, forceProbeExpired: g, nowMs: _, submitting: v, dialogSession: y, isActiveDialog: x } = n, S = de(n), { abortSearch: C, fetchAccounts: w, clearSearchTimer: T, hasSearchController: E } = S, { abortManagerAssociations: D, fetchManagerAssociations: O, resetManagerAssociations: k } = he(e, n), A = Qe(e, n), { abortProbePolling: j, clearProbeTimers: M, resumeProbe: N } = A, { submit: P } = $e(e, n, t);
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
var tt = { class: "tm-field" }, nt = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, rt = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, it = ["disabled"], at = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ot = { class: "tm-banner__copy" }, st = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, ct = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, lt = { class: "tm-banner__copy" }, ut = ["aria-busy"], dt = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, ft = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, pt = ["onClick"], mt = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, ht = [
	"checked",
	"aria-label",
	"onChange"
], gt = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, _t = { class: "tm-cell-primary" }, vt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, yt = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, bt = { class: "tm-badge tm-badge--neutral" }, xt = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, St = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Ct = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, wt = ["disabled", "onClick"], Tt = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, Et = { class: "tm-field__hint" }, Dt = ["disabled"], Ot = /* @__PURE__ */ n({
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
		return (t, n) => (r(), j("section", tt, [
			v("div", nt, [n[8] ||= v("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), v("div", rt, [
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
				}, null, 40, it), [[E, a.value]]),
				a.value ? (r(), j("button", {
					key: 0,
					type: "button",
					class: "tm-search-box__clear",
					"aria-label": "清空搜索",
					onClick: n[3] ||= (e) => i("clearSearch")
				}, " × ")) : f("", !0)
			])]),
			e.accountsError ? (r(), j("div", at, [v("div", ot, w(e.accountsError), 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[4] ||= (e) => i("fetchAccounts")
			}, "重试")])) : f("", !0),
			e.managerAssociationsLoading ? (r(), j("div", st, " 正在读取本地管理母号关联… ")) : f("", !0),
			e.managerAssociationsError ? (r(), j("div", ct, [v("div", lt, "读取本地管理母号关联失败：" + w(e.managerAssociationsError) + "，暂未取得完整关联。", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[5] ||= (e) => i("fetchManagerAssociations")
			}, "重试关联读取")])) : f("", !0),
			v("div", {
				class: "tm-candidate-list",
				style: { "max-height": "210px" },
				"aria-busy": e.accountsLoading
			}, [e.accountsLoading && !e.accounts.length ? (r(), j("div", dt, " 正在搜索本地账号… ")) : e.accounts.length ? f("", !0) : (r(), j("div", ft, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (r(!0), j(h, null, s(e.accounts, (t) => (r(), j("div", {
				key: t.id,
				class: g(["tm-candidate-row", { "is-selected": e.selectedAccountId === t.id }]),
				style: { cursor: "pointer" },
				onClick: (e) => i("selectAccount", t.id)
			}, [v("div", mt, [v("input", {
				type: "radio",
				name: "tm_bind_manager_account",
				checked: e.selectedAccountId === t.id,
				"aria-label": `选择母号 ${t.email}`,
				onChange: (e) => i("selectAccount", t.id)
			}, null, 40, ht), v("div", gt, [
				v("div", _t, [
					v("span", null, w(t.email), 1),
					v("span", vt, "#" + w(t.id), 1),
					t.archived ? (r(), j("span", yt, "已归档")) : f("", !0),
					v("span", bt, w(t.account_status), 1),
					e.isCurrentManager(t) ? (r(), j("span", xt, "当前母号")) : f("", !0)
				]),
				e.localManagerTeamsByAccountId[t.id]?.length ? (r(), j("div", St, [n[9] ||= v("span", null, "本地管理母号：", -1), (r(!0), j(h, null, s(e.localManagerTeamsByAccountId[t.id], (e) => (r(), j("span", {
					key: e.id,
					class: "acc-team-pill"
				}, w(e.display_name || e.name || e.workspace_id), 1))), 128))])) : f("", !0),
				t.team_memberships.length ? (r(), j("div", Ct, [n[10] ||= v("span", null, "已关联 Team：", -1), (r(!0), j(h, null, s(t.team_memberships, (t) => (r(), j("span", {
					key: `${t.team_id}:${t.workspace_id}`,
					class: "acc-team-pill"
				}, w(t.display_name || t.name || `Team #${t.team_id}`) + " · " + w(e.teamRoleLabel(t.role)), 1))), 128))])) : f("", !0)
			])]), v("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: x((e) => i("startProbe", t.id), ["stop"])
			}, w(e.isProbeRunning && e.selectedAccountId === t.id ? "探测中…" : "探测并核验工作区"), 9, wt)], 10, pt))), 128))], 8, ut),
			e.selectedAccount ? (r(), j("div", Tt, [v("span", Et, [
				n[11] ||= M(" 已选账号：", -1),
				v("strong", null, w(e.selectedAccount.email), 1),
				M("（#" + w(e.selectedAccount.id) + "） ", 1)
			]), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: n[6] ||= (e) => i("startProbe")
			}, w(e.isProbeRunning ? "正在探测工作区…" : "探测并核验工作区"), 9, Dt)])) : f("", !0)
		]));
	}
}), kt = {
	key: 0,
	class: "tm-field"
}, At = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, jt = { class: "tm-probe-step__dot" }, Mt = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Nt = { class: "tm-banner__copy" }, Pt = ["disabled"], Ft = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, It = ["disabled"], Lt = /* @__PURE__ */ n({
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
		return (t, i) => (r(), j(h, null, [e.probe || e.probeLoading || e.probeError ? (r(), j("section", kt, [
			i[2] ||= v("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
			v("div", At, [(r(!0), j(h, null, s(e.probeStageSteps, (t, n) => (r(), j("div", {
				key: t.key,
				class: g(["tm-probe-step", e.stepClass(n)])
			}, [v("span", jt, w(e.stepClass(n)["is-done"] ? "✓" : n + 1), 1), v("span", null, w(t.label), 1)], 2))), 128))]),
			e.probeError ? (r(), j("div", Mt, [v("div", Nt, [v("span", null, w(e.probeError), 1)]), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
				onClick: i[0] ||= (e) => n("startProbe")
			}, " 重新探测 ", 8, Pt)])) : f("", !0)
		])) : f("", !0), e.probe && e.probe.status === "success" && e.isProbeExpired ? (r(), j("div", Ft, [i[3] ||= v("div", { class: "tm-banner__copy" }, [v("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), v("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
			onClick: i[1] ||= (e) => n("startProbe")
		}, " 重新探测 ", 8, It)])) : f("", !0)], 64));
	}
}), Rt = {
	key: 0,
	class: "tm-field"
}, zt = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, Bt = { class: "tm-field__hint" }, Vt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Ht = {
	key: 1,
	class: "tm-workspace-list"
}, Ut = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], Wt = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, Gt = [
	"checked",
	"disabled",
	"onChange"
], Kt = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, qt = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Jt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Yt = { class: "tm-plan-tag" }, Xt = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, Zt = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, Qt = /* @__PURE__ */ n({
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
		return (t, i) => e.probe && e.probe.status === "success" ? (r(), j("section", Rt, [v("div", zt, [i[0] ||= v("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), v("span", Bt, " 核验账号：" + w(e.probe.manager_account.email || `#${e.probe.manager_account.id}`), 1)]), e.probe.workspaces.length ? (r(), j("div", Ht, [(r(!0), j(h, null, s(e.probe.workspaces, (t) => (r(), j("div", {
			key: t.workspace_id,
			class: g(["tm-workspace-option", {
				"is-selected": e.selectedWorkspaceId === t.workspace_id,
				"is-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired
			}]),
			role: "radio",
			"aria-checked": e.selectedWorkspaceId === t.workspace_id,
			"aria-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired,
			onClick: (e) => n("selectWorkspace", t)
		}, [v("div", Wt, [v("input", {
			type: "radio",
			name: "tm_probe_workspace",
			checked: e.selectedWorkspaceId === t.workspace_id,
			disabled: !e.isWorkspaceSelectable(t) || e.isProbeExpired || e.submitting,
			style: { "margin-top": "3px" },
			onChange: (e) => n("selectWorkspace", t)
		}, null, 40, Gt), v("div", Kt, [
			v("div", qt, [
				v("span", null, w(t.name || t.workspace_id), 1),
				v("span", Jt, w(t.workspace_id), 1),
				v("span", Yt, w(t.workspace_type === "team" ? "Team" : t.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
				v("span", { class: g(["tm-badge", `tm-badge--${e.teamRoleTone(t.role)}`]) }, w(e.teamRoleLabel(t.role)), 3),
				v("span", { class: g(["tm-badge", t.can_manage === !0 ? "tm-badge--success" : t.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, w(t.can_manage === !0 ? "可管理" : t.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
			]),
			v("div", Xt, [v("span", null, w(e.formatWorkspaceSeats(t.purchased_seats)), 1)]),
			e.isWorkspaceSelectable(t) ? f("", !0) : (r(), j("div", Zt, " 不可选原因：" + w(e.workspaceDisabledReason(t)), 1))
		])])], 10, Ut))), 128))])) : (r(), j("div", Vt, [...i[1] ||= [v("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : f("", !0);
	}
}), $t = {
	key: 0,
	class: "tm-field"
}, en = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, tn = { class: "tm-form-grid" }, nn = { class: "tm-field" }, rn = ["placeholder", "disabled"], an = { class: "tm-field" }, on = ["disabled"], sn = /* @__PURE__ */ n({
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
		return (t, n) => !e.isChangeManager && e.probe && e.probe.status === "success" && e.selectedWorkspace ? (r(), j("section", $t, [
			n[7] ||= v("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
			e.selectedWorkspace.purchased_seats === null ? (r(), j("div", en, [...n[2] ||= [v("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : f("", !0),
			v("div", tn, [v("label", nn, [
				n[3] ||= v("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.selectedWorkspace.name || "留空则使用远端工作区名称",
					disabled: e.submitting
				}, null, 8, rn), [[E, a.value]]),
				n[4] ||= v("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
			]), v("label", an, [
				n[5] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[1] ||= (e) => s.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "正整数（含母号），留空不设上限",
					disabled: e.submitting
				}, null, 8, on), [[E, s.value]]),
				n[6] ||= v("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
			])])
		])) : f("", !0);
	}
}), cn = ["aria-busy"], ln = { class: "tm-dialog__head" }, un = { class: "tm-dialog__kicker" }, dn = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, fn = { class: "tm-dialog__desc" }, pn = { class: "tm-mono" }, mn = ["disabled"], hn = { class: "tm-dialog__body" }, gn = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, _n = { class: "tm-banner__copy" }, vn = { class: "tm-dialog__foot" }, yn = { class: "tm-field__hint" }, bn = { class: "tm-dialog__foot-right" }, xn = ["disabled"], Sn = ["disabled"], Cn = /* @__PURE__ */ n({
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
		let n = e, i = t, a = A();
		z(a, () => n.open && n.visible, () => n.visible);
		let { searchQuery: o, accountsLoading: s, accountsError: c, accounts: l, selectedAccountId: p, localManagerTeamsByAccountId: m, managerAssociationsLoading: g, managerAssociationsError: _, probe: y, probeLoading: b, probeError: C, selectedWorkspaceId: T, displayNameInput: E, plannedLimitInput: D, formError: O, submitting: k, conflictExistingTeamId: N, isChangeManager: P, selectedAccount: F, isProbeRunning: I, isProbeExpired: L, selectedWorkspace: R, canSubmit: B, isCurrentManager: V, isWorkspaceSelectable: H, workspaceDisabledReason: U, stepClass: W, fetchAccounts: ee, scheduleSearch: te, clearSearch: G, fetchManagerAssociations: K, selectAccount: q, startProbe: J, selectWorkspace: ne, submit: Y, requestClose: X } = et(n, i);
		function Z(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && X();
		}
		return (t, n) => (r(), j("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": S(k) || S(I),
			onCancel: n[8] ||= x((...e) => S(X) && S(X)(...e), ["prevent"]),
			onClick: Z
		}, [
			v("div", ln, [v("div", null, [
				v("p", un, w(S(P) ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				v("h3", dn, w(S(P) ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				v("p", fn, [S(P) && e.team ? (r(), j(h, { key: 0 }, [
					n[9] ||= M(" 目标工作区：", -1),
					v("strong", null, w(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[10] ||= M(" （", -1),
					v("span", pn, w(e.team.workspace_id), 1),
					n[11] ||= M("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (r(), j(h, { key: 1 }, [M(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: S(k),
				onClick: n[0] ||= (...e) => S(X) && S(X)(...e)
			}, " × ", 8, mn)]),
			v("div", hn, [
				u(Ot, {
					"search-query": S(o),
					"onUpdate:searchQuery": n[1] ||= (e) => d(o) ? o.value = e : null,
					submitting: S(k),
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
					"team-role-label": S(Se),
					onScheduleSearch: S(te),
					onFetchAccounts: S(ee),
					onClearSearch: S(G),
					onFetchManagerAssociations: S(K),
					onSelectAccount: S(q),
					onStartProbe: S(J)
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
				u(Lt, {
					probe: S(y),
					"probe-loading": S(b),
					"probe-error": S(C),
					"probe-stage-steps": S(ie),
					"step-class": S(W),
					"selected-account-id": S(p),
					"is-probe-running": S(I),
					submitting: S(k),
					"is-probe-expired": S(L),
					onStartProbe: n[2] ||= (e) => S(J)()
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
				u(Qt, {
					probe: S(y),
					"selected-workspace-id": S(T),
					"is-probe-expired": S(L),
					submitting: S(k),
					"is-workspace-selectable": S(H),
					"format-workspace-seats": S(oe),
					"workspace-disabled-reason": S(U),
					"team-role-label": S(Se),
					"team-role-tone": S(Ce),
					onSelectWorkspace: S(ne)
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
				u(sn, {
					"display-name-input": S(E),
					"onUpdate:displayNameInput": n[3] ||= (e) => d(E) ? E.value = e : null,
					"planned-limit-input": S(D),
					"onUpdate:plannedLimitInput": n[4] ||= (e) => d(D) ? D.value = e : null,
					"is-change-manager": S(P),
					probe: S(y),
					"selected-workspace": S(R),
					submitting: S(k)
				}, null, 8, [
					"display-name-input",
					"planned-limit-input",
					"is-change-manager",
					"probe",
					"selected-workspace",
					"submitting"
				]),
				S(O) ? (r(), j("div", gn, [v("div", _n, w(S(O)), 1), S(N) ? (r(), j("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: n[5] ||= (e) => i("openExistingTeam", S(N))
				}, " 打开已绑定 Team ")) : f("", !0)])) : f("", !0)
			]),
			v("div", vn, [v("span", yn, [S(P) ? (r(), j(h, { key: 0 }, [M(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (r(), j(h, { key: 1 }, [M(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), v("div", bn, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: S(k),
				onClick: n[6] ||= (...e) => S(X) && S(X)(...e)
			}, " 取消 ", 8, xn), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !S(B),
				onClick: n[7] ||= (...e) => S(Y) && S(Y)(...e)
			}, w(S(k) ? "提交中…" : S(P) ? "确认更换母号" : "确认绑定工作区"), 9, Sn)])])
		], 40, cn));
	}
});
// src/api/teams/candidateRead.ts
function wn(e, t, n, r) {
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
function Tn(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function En(e) {
	return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? Q(e.reason_code) : Dn(e.category).label;
}
function Dn(e) {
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
var On = "列表结果已变化，请刷新后重试。";
function kn(e, n, r) {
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
		let s = V(o.total, a);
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
		let l = V(c.total, a), u = s > l;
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
function An(e, t, n = 250) {
	let r = A(e()), i, a = !1;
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
	return b(o), {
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
var jn = 20;
function Mn() {
	return {
		q: "",
		scopeUnassignedOnly: !0,
		includeArchived: !1,
		hasAccessToken: !1,
		hasPassword: !1,
		totpEnabled: !1
	};
}
function Nn(t, n) {
	let r = e({
		page: 1,
		pageSize: jn,
		filters: Mn()
	}), { page: i } = D(r), { scopeUnassignedOnly: a, includeArchived: o, hasAccessToken: s, hasPassword: c, totpEnabled: l } = D(r.filters), u = A(0), d = A(!1), f = A(""), p = A([]), m = C(() => V(u.value, r.pageSize)), h = null, g = kn(r, S, v), _ = An(() => r.filters.q, T, 260);
	function v() {
		h?.abort(), h = null;
	}
	function y() {
		g.cancel(), v(), d.value = !1;
	}
	function b() {
		y(), _.resetSearchDraft(), r.page = 1, Object.assign(r.filters, Mn()), u.value = 0, p.value = [], f.value = "";
	}
	function x() {
		g.scheduleRead(_.flushPendingSearch);
	}
	async function S() {
		g.startRead();
		let e = t.team?.id;
		if (!n.value || !e) return;
		v();
		let i = new AbortController();
		h = i, d.value = !0, f.value = "";
		let a = {
			pageSize: r.pageSize,
			filters: { ...r.filters }
		}, o = () => h === i && n.value && t.team?.id === e;
		try {
			let n = await g.readPage((n) => wn(t.api, e, {
				...a,
				page: n
			}, i.signal), o, { clearRows: () => {
				p.value = [];
			} });
			if (!n || !o()) return;
			p.value = n.outOfRange ? [] : n.response.items, u.value = n.response.total, n.outOfRange && (f.value = On);
		} catch (e) {
			if (!o() || Tn(e)) return;
			f.value = e instanceof Error ? e.message : "加载候选账号失败";
		} finally {
			h === i && (h = null, d.value = !1);
		}
	}
	function w() {
		r.page = 1, g.scheduleRead();
	}
	function T(e) {
		r.filters.q = e, w();
	}
	function E() {
		_.resetSearchDraft(), r.filters.q && T("");
	}
	function O(e) {
		e < 1 || e > m.value || d.value || g.setPage(e);
	}
	return {
		page: i,
		scopeUnassignedOnly: a,
		filterHasToken: s,
		filterHasPassword: c,
		filterTotpEnabled: l,
		filterIncludeArchived: o,
		total: u,
		loading: d,
		loadError: f,
		items: p,
		totalPages: m,
		fetchCandidates: S,
		applyFilters: w,
		clearSearch: E,
		goPage: O,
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
function Pn(t) {
	let n = A([]), r = e({}), i = C(() => new Set(n.value)), a = C(() => t.value.filter((e) => !e.disabled)), o = C(() => a.value.length > 0 && a.value.every((e) => i.value.has(e.account.id)));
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
function Fn(e, t, n, r) {
	let i = A(!1), a = A(""), o = A(!1), s = A(""), c = A(null), l = null;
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
				reason: En(t)
			}) : (n(t.account.id, t.account.email), a++);
			c.value = o.length || s.length || l.length ? {
				matchedIneligible: o,
				notFound: s,
				ambiguous: l
			} : null, a > 0 ? r(`已解析并勾选 ${a} 个可选账号`) : c.value || r("没有可勾选的账号");
		} catch (e) {
			if (!f() || Tn(e)) return;
			s.value = e instanceof P || e instanceof Error ? e.message : "解析输入账号失败";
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
function In(e) {
	let t = typeof document > "u" ? null : document, n = A(!t?.hidden), r = () => {
		n.value = !t?.hidden;
	};
	return t?.addEventListener("visibilitychange", r), l(() => t?.removeEventListener("visibilitychange", r)), C(() => e() && n.value);
}
// src/features/teams/TeamCandidateFilters.vue?vue&type=script&setup=true&lang.ts
var Ln = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, Rn = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, zn = ["value"], Bn = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, Vn = /* @__PURE__ */ n({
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
		let n = e, i = t, a = C({
			get: () => n.scopeUnassignedOnly,
			set: (e) => i("update:scopeUnassignedOnly", e)
		}), o = C({
			get: () => n.filterHasToken,
			set: (e) => i("update:filterHasToken", e)
		}), s = C({
			get: () => n.filterHasPassword,
			set: (e) => i("update:filterHasPassword", e)
		}), c = C({
			get: () => n.filterTotpEnabled,
			set: (e) => i("update:filterTotpEnabled", e)
		}), l = C({
			get: () => n.filterIncludeArchived,
			set: (e) => i("update:filterIncludeArchived", e)
		}), u = C({
			get: () => n.showPastePanel,
			set: (e) => i("update:showPastePanel", e)
		});
		return (t, n) => (r(), j(h, null, [v("div", Ln, [v("div", Rn, [
			n[11] ||= v("svg", {
				class: "tm-search-box__icon",
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [v("circle", {
				cx: "11",
				cy: "11",
				r: "7"
			}), v("path", { d: "m20 20-3.5-3.5" })], -1),
			v("input", {
				value: e.searchDraft,
				type: "search",
				placeholder: "搜索候选账号邮箱或 #ID…",
				"aria-label": "搜索候选账号",
				onInput: n[0] ||= (e) => i("search-input", e),
				onKeydown: n[1] ||= m((e) => i("submit-search", e), ["enter"]),
				onCompositionstart: n[2] ||= (e) => i("composition-start"),
				onCompositionend: n[3] ||= (e) => i("composition-end", e)
			}, null, 40, zn),
			e.searchDraft ? (r(), j("button", {
				key: 0,
				type: "button",
				class: "tm-search-box__clear",
				"aria-label": "清空搜索",
				onClick: n[4] ||= (e) => i("clear")
			}, " × ")) : f("", !0)
		]), v("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			onClick: n[5] ||= (e) => u.value = !u.value
		}, w(u.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]), v("div", Bn, [
			v("button", {
				type: "button",
				class: g(["tm-pill-toggle", { "is-active": a.value }]),
				onClick: n[6] ||= (e) => {
					a.value = !a.value, i("apply-filters");
				}
			}, " 仅未归属任何 Team ", 2),
			v("button", {
				type: "button",
				class: g(["tm-pill-toggle", { "is-active": o.value }]),
				onClick: n[7] ||= (e) => {
					o.value = !o.value, i("apply-filters");
				}
			}, " 有 Token ", 2),
			v("button", {
				type: "button",
				class: g(["tm-pill-toggle", { "is-active": s.value }]),
				onClick: n[8] ||= (e) => {
					s.value = !s.value, i("apply-filters");
				}
			}, " 有密码 ", 2),
			v("button", {
				type: "button",
				class: g(["tm-pill-toggle", { "is-active": c.value }]),
				onClick: n[9] ||= (e) => {
					c.value = !c.value, i("apply-filters");
				}
			}, " 已启用 2FA ", 2),
			v("button", {
				type: "button",
				class: g(["tm-pill-toggle", { "is-active": l.value }]),
				onClick: n[10] ||= (e) => {
					l.value = !l.value, i("apply-filters");
				}
			}, " 包含归档账号 ", 2)
		])], 64));
	}
}), Hn = { style: {
	padding: "12px 14px",
	border: "1px solid var(--ui-color-border)",
	"border-radius": "9px",
	background: "var(--ui-color-surface-subtle)",
	display: "grid",
	gap: "10px"
} }, Un = { class: "tm-field" }, Wn = ["disabled"], Gn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, Kn = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, qn = {
	key: 1,
	class: "tm-field__hint"
}, Jn = ["disabled"], Yn = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, Xn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, Zn = { key: 0 }, Qn = { key: 1 }, $n = { key: 2 }, er = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, tr = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, nr = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, rr = { class: "tm-mono" }, ir = [
	"checked",
	"disabled",
	"onChange"
], ar = { class: "tm-mono" }, or = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, sr = {
	key: 1,
	class: "tm-field__hint"
}, cr = /* @__PURE__ */ n({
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
		return (t, n) => (r(), j("section", Hn, [
			v("div", Un, [n[2] ||= v("div", { style: {
				display: "flex",
				"align-items": "center",
				"justify-content": "space-between",
				gap: "8px"
			} }, [v("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), v("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), o(v("textarea", {
				"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
				rows: "3",
				placeholder: "例如：\nuser-a@example.com\n1024, 1025",
				disabled: e.resolving
			}, null, 8, Wn), [[E, a.value]])]),
			v("div", Gn, [e.resolveError ? (r(), j("span", Kn, w(e.resolveError), 1)) : (r(), j("span", qn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), v("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.resolving,
				onClick: n[1] ||= (e) => i("resolve")
			}, w(e.resolving ? "解析中…" : "解析并勾选"), 9, Jn)]),
			e.resolveSummary ? (r(), j("div", Yn, [
				v("div", Xn, [
					e.resolveSummary.matchedIneligible.length ? (r(), j("span", Zn, [
						n[3] ||= M(" 不可选跳过：", -1),
						v("strong", null, w(e.resolveSummary.matchedIneligible.length), 1),
						n[4] ||= M(" 个 ", -1)
					])) : f("", !0),
					e.resolveSummary.notFound.length ? (r(), j("span", Qn, [
						n[5] ||= M(" 未找到：", -1),
						v("strong", null, w(e.resolveSummary.notFound.length), 1),
						n[6] ||= M(" 项 ", -1)
					])) : f("", !0),
					e.resolveSummary.ambiguous.length ? (r(), j("span", $n, [
						n[7] ||= M(" 同名冲突：", -1),
						v("strong", null, w(e.resolveSummary.ambiguous.length), 1),
						n[8] ||= M(" 项 ", -1)
					])) : f("", !0)
				]),
				e.resolveSummary.matchedIneligible.length ? (r(), j("div", er, [n[9] ||= v("strong", null, "不可选明细：", -1), (r(!0), j(h, null, s(e.resolveSummary.matchedIneligible, (e) => (r(), j("div", { key: `skip:${e.account_id}` }, w(e.email) + " (#" + w(e.account_id) + ") — " + w(e.reason), 1))), 128))])) : f("", !0),
				e.resolveSummary.notFound.length ? (r(), j("div", tr, " 未找到项：" + w(e.resolveSummary.notFound.join("、")), 1)) : f("", !0),
				e.resolveSummary.ambiguous.length ? (r(), j("div", nr, [n[11] ||= v("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (r(!0), j(h, null, s(e.resolveSummary.ambiguous, (t) => (r(), j("div", {
					key: t.input,
					style: {
						padding: "8px 10px",
						border: "1px solid var(--ui-color-border)",
						"border-radius": "7px",
						background: "var(--ui-color-surface)",
						display: "grid",
						gap: "5px"
					}
				}, [v("div", null, [n[10] ||= M("输入项：", -1), v("span", rr, w(t.input), 1)]), (r(!0), j(h, null, s(t.candidates, (t) => (r(), j("label", {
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
					}, null, 40, ir),
					v("span", null, w(t.account.email), 1),
					v("span", ar, "#" + w(t.account.id), 1),
					t.account.archived ? (r(), j("span", or, "已归档")) : f("", !0),
					v("span", { class: g(["tm-badge", `tm-badge--${S(Dn)(t.category).tone}`]) }, w(S(Dn)(t.category).label), 3),
					t.disabled && t.reason_code ? (r(), j("span", sr, w(S(En)(t)), 1)) : f("", !0)
				]))), 128))]))), 128))])) : f("", !0)
			])) : f("", !0)
		]));
	}
}), lr = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ur = { class: "tm-banner__copy" }, dr = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, fr = ["disabled"], pr = { class: "tm-field__hint tm-tabular" }, mr = ["aria-busy"], hr = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, gr = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, _r = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, vr = [
	"checked",
	"disabled",
	"onChange"
], yr = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, br = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, xr = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Sr = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Cr = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, wr = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Tr = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, Er = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, Dr = {
	key: 0,
	class: "tm-cell-sub"
}, Or = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, kr = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, Ar = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, jr = ["disabled"], Mr = { class: "tm-field__hint tm-tabular" }, Nr = ["disabled"], Pr = /* @__PURE__ */ n({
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
		return (t, i) => (r(), j(h, null, [
			e.loadError ? (r(), j("div", lr, [v("div", ur, w(e.loadError), 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[0] ||= (e) => n("retry")
			}, "重试")])) : f("", !0),
			v("div", dr, [v("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !e.selectableOnPage.length,
				onClick: i[1] ||= (e) => n("toggleSelectAllPage")
			}, w(e.allPageSelectableChecked ? "取消勾选本页可选" : `全选本页可选 (${e.selectableOnPage.length})`), 9, fr), v("span", pr, " 共 " + w(e.total) + " 条候选 · 第 " + w(e.page) + " / " + w(e.totalPages) + " 页 ", 1)]),
			v("div", {
				class: "tm-candidate-list",
				"aria-busy": e.loading
			}, [e.loading && !e.items.length ? (r(), j("div", hr, " 正在加载候选账号… ")) : e.items.length ? f("", !0) : (r(), j("div", gr, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (r(!0), j(h, null, s(e.items, (t) => (r(), j("label", {
				key: t.account.id,
				class: g(["tm-candidate-row", { "is-disabled": t.disabled }])
			}, [v("div", _r, [v("input", {
				type: "checkbox",
				checked: e.selectedSet.has(t.account.id),
				disabled: t.disabled,
				onChange: (e) => n("toggleCandidate", t.account.id, t.account.email, !t.disabled)
			}, null, 40, vr), v("div", yr, [v("div", br, [
				v("span", null, w(t.account.email), 1),
				v("span", xr, "#" + w(t.account.id), 1),
				t.account.archived ? (r(), j("span", Sr, "已归档")) : f("", !0),
				t.has_access_token ? (r(), j("span", Cr, "Token")) : f("", !0),
				t.has_password ? (r(), j("span", wr, "密码")) : f("", !0),
				t.totp_enabled ? (r(), j("span", Tr, "2FA")) : f("", !0),
				t.email_status === "invalid" ? (r(), j("span", Er, "邮箱失效")) : f("", !0)
			]), t.disabled || t.other_teams.length ? (r(), j("div", Dr, w(S(En)(t)), 1)) : f("", !0)])]), v("div", Or, [t.category === "another_team" && t.other_teams.length ? (r(), j("span", kr, w(t.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : f("", !0), v("span", { class: g(["tm-badge", `tm-badge--${S(Dn)(t.category).tone}`]) }, w(S(Dn)(t.category).label), 3)])], 2))), 128))], 8, mr),
			e.totalPages > 1 ? (r(), j("div", Ar, [
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page <= 1 || e.loading,
					onClick: i[2] ||= (t) => n("goPage", e.page - 1)
				}, " 上一页 ", 8, jr),
				v("span", Mr, w(e.page) + " / " + w(e.totalPages), 1),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page >= e.totalPages || e.loading,
					onClick: i[3] ||= (t) => n("goPage", e.page + 1)
				}, " 下一页 ", 8, Nr)
			])) : f("", !0)
		], 64));
	}
}), Fr = ["aria-busy"], Ir = { class: "tm-dialog__head" }, Lr = { class: "tm-dialog__desc" }, Rr = { class: "tm-mono" }, zr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, Br = ["disabled"], Vr = { class: "tm-dialog__body" }, Hr = { class: "tm-dialog__foot" }, Ur = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, Wr = { class: "tm-tabular" }, Gr = ["disabled"], Kr = { class: "tm-dialog__foot-right" }, qr = ["disabled"], Jr = /* @__PURE__ */ n({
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
		let n = e, i = t, o = A(), s = In(() => n.open && n.visible);
		z(o, () => s.value, () => n.visible);
		let c = Nn(n, s), { searchDraft: l, scopeUnassignedOnly: p, filterHasToken: m, filterHasPassword: g, filterTotpEnabled: y, filterIncludeArchived: C, page: T, total: E, loading: D, loadError: O, items: k, totalPages: N, fetchCandidates: P, applyFilters: F, clearSearch: I, goPage: L, setSearchDraft: R, submitSearch: B, compositionStart: V, compositionEnd: H } = c, U = Pn(k), { selectedIds: W, expectedEmails: ee, selectedSet: te, selectableOnPage: G, allPageSelectableChecked: K, clearSelection: q, toggleCandidate: J, toggleSelectAllPage: ne } = U, Y = Fn(n, s, U.addSelection, (e) => i("notify", e)), { showPastePanel: X, pasteText: Z, resolving: re, resolveError: ie, resolveSummary: ae, resolvePastedValues: oe } = Y;
		function se() {
			c.abortCandidates(), Y.abortResolve();
		}
		function ce() {
			c.resetCandidates(), Y.resetResolve(), q();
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
				expectedEmails: { ...ee }
			});
		}
		function de() {
			se(), i("close");
		}
		function fe(e) {
			let t = o.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && de();
		}
		return a(s, (e) => {
			e ? c.resumeCandidates() : se();
		}, { flush: "sync" }), a([() => n.open, () => n.team?.id], () => {
			ce(), s.value && c.resumeCandidates();
		}, { immediate: !0 }), b(() => {
			se();
		}), (t, n) => (r(), j("dialog", {
			ref_key: "dialogRef",
			ref: o,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": S(D) || S(re),
			onCancel: x(de, ["prevent"]),
			onClick: fe
		}, [
			v("div", Ir, [v("div", null, [
				n[11] ||= v("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				n[12] ||= v("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				v("p", Lr, [e.team ? (r(), j(h, { key: 0 }, [
					n[8] ||= M(" 目标 Team：", -1),
					v("strong", null, w(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[9] ||= M(" （", -1),
					v("span", Rr, w(e.team.workspace_id), 1),
					n[10] ||= M("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : f("", !0)])
			]), v("div", zr, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: le
			}, " 去账号页高级筛选选人 → ", 8, Br), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: de
			}, " × ")])]),
			v("div", Vr, [
				u(Vn, {
					"search-draft": S(l),
					"scope-unassigned-only": S(p),
					"onUpdate:scopeUnassignedOnly": n[0] ||= (e) => d(p) ? p.value = e : null,
					"filter-has-token": S(m),
					"onUpdate:filterHasToken": n[1] ||= (e) => d(m) ? m.value = e : null,
					"filter-has-password": S(g),
					"onUpdate:filterHasPassword": n[2] ||= (e) => d(g) ? g.value = e : null,
					"filter-totp-enabled": S(y),
					"onUpdate:filterTotpEnabled": n[3] ||= (e) => d(y) ? y.value = e : null,
					"filter-include-archived": S(C),
					"onUpdate:filterIncludeArchived": n[4] ||= (e) => d(C) ? C.value = e : null,
					"show-paste-panel": S(X),
					"onUpdate:showPastePanel": n[5] ||= (e) => d(X) ? X.value = e : null,
					onSearchInput: S(R),
					onSubmitSearch: S(B),
					onCompositionStart: S(V),
					onCompositionEnd: S(H),
					onApplyFilters: S(F),
					onClear: S(I)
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
				S(X) ? (r(), _(cr, {
					key: 0,
					"paste-text": S(Z),
					"onUpdate:pasteText": n[6] ||= (e) => d(Z) ? Z.value = e : null,
					resolving: S(re),
					"resolve-error": S(ie),
					"resolve-summary": S(ae),
					"selected-set": S(te),
					onResolve: S(oe),
					onToggleCandidate: S(J)
				}, null, 8, [
					"paste-text",
					"resolving",
					"resolve-error",
					"resolve-summary",
					"selected-set",
					"onResolve",
					"onToggleCandidate"
				])) : f("", !0),
				u(Pr, {
					items: S(k),
					loading: S(D),
					"load-error": S(O),
					page: S(T),
					total: S(E),
					"total-pages": S(N),
					"selected-set": S(te),
					"selectable-on-page": S(G),
					"all-page-selectable-checked": S(K),
					onRetry: S(P),
					onToggleCandidate: S(J),
					onToggleSelectAllPage: S(ne),
					onGoPage: S(L)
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
			v("div", Hr, [v("div", Ur, [v("strong", Wr, "已选 " + w(S(W).length) + " 个候选账号", 1), v("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !S(W).length,
				onClick: n[7] ||= (...e) => S(q) && S(q)(...e)
			}, " 清空已选 ", 8, Gr)]), v("div", Kr, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: de
			}, "取消"), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !S(W).length,
				onClick: ue
			}, " 下一步：本地预览与席位核对 ", 8, qr)])])
		], 40, Fr));
	}
});
// src/api/teams/invitationRead.ts
function Yr(e, t, n, r, i) {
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
function Xr(e, t, n, r) {
	return e.getJoinRequest(t, n, {
		page: 1,
		page_size: 1
	}, r);
}
function Zr(e) {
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
function Qr(e) {
	let t = Math.max(500, e.intervalMs ?? 3e3), n = A(!1), r = In(e.visible), i = A(0), o, s = !1, c = !1, u = 0, d;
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
var $r = [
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
], ei = [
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
], ti = Object.entries(Ie).map(([e, t]) => ({
	value: e,
	label: t
})), ni = Object.entries(Be).map(([e, t]) => ({
	value: e,
	label: t
}));
function ri(e) {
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
		label: `邀请状态：${Fe(e.invitationState)}`,
		removeLabel: "清除邀请状态筛选"
	}), e.membershipState && t.push({
		key: "membershipState",
		label: `成员状态：${Me(e.membershipState)}`,
		removeLabel: "清除成员状态筛选"
	}), e.executionStatus && t.push({
		key: "executionStatus",
		label: `执行状态：${Re(e.executionStatus)}`,
		removeLabel: "清除执行状态筛选"
	}), e.stage && t.push({
		key: "stage",
		label: `阶段：${Ve(e.stage)}`,
		removeLabel: "清除阶段筛选"
	}), t;
}
// src/features/teams/useTeamInvitationSelection.ts
function ii(e) {
	let t = A(/* @__PURE__ */ new Set()), n = A(/* @__PURE__ */ new Set()), r = C(() => e.value.length > 0 && e.value.every((e) => t.value.has(e.id))), i = C(() => !r.value && e.value.some((e) => t.value.has(e.id))), a = C(() => t.value.size ? n.value.size === 0 : e.value.some((e) => !Ke(e))), o = C(() => {
		let r = t.value.size, i = n.value.size;
		return r && i ? i === r ? "批量重试发送" : "批量重试处理" : !r && e.value.length && e.value.every(Ke) ? "批量重试发送" : "批量重跑";
	});
	function s(r) {
		let i = new Set(t.value), a = new Set(n.value);
		for (let t of e.value) r ? (i.add(t.id), Ke(t) && a.add(t.id)) : (i.delete(t.id), a.delete(t.id));
		t.value = i, n.value = a;
	}
	function c(e, r) {
		let i = new Set(t.value), a = new Set(n.value);
		r ? (i.add(e.id), Ke(e) && a.add(e.id)) : (i.delete(e.id), a.delete(e.id)), t.value = i, n.value = a;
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
function ai(t, n) {
	let r = In(() => t.visible), i = e({
		page: 1,
		pageSize: 20,
		filters: {
			q: "",
			invitationState: "",
			membershipState: "",
			executionStatus: "",
			stage: "",
			joinRequestId: t.joinRequestId || ""
		}
	}), o = A(!1), s = A(!1), c = A(""), l = A([]), u = A(0), d = A({}), f = A(t.joinRequestId || ""), p = A(!!t.joinRequestId), m = A(/* @__PURE__ */ new Set()), h = ii(l), { clearSelection: g } = h, _ = C(() => ri(i.filters)), v = null, y = 0;
	function x() {
		y += 1, v?.abort(), v = null;
	}
	let S = kn(i, U, x), w = 0;
	function T() {
		let e = t.teamId, n = w;
		return {
			teamId: e,
			current: () => n === w && e === t.teamId
		};
	}
	let E = C(() => _.value.length > 0);
	function D(e) {
		e === "q" ? R() : (e === "joinRequestId" ? (i.filters.joinRequestId = "", n.clearJoinRequest()) : e === "invitationState" ? i.filters.invitationState = "" : e === "membershipState" ? i.filters.membershipState = "" : e === "executionStatus" ? i.filters.executionStatus = "" : e === "stage" && (i.filters.stage = ""), i.page = 1, S.scheduleRead());
	}
	function O() {
		N(), i.filters.q = "", i.filters.invitationState = "", i.filters.membershipState = "", i.filters.executionStatus = "", i.filters.stage = "", i.filters.joinRequestId && (i.filters.joinRequestId = "", n.clearJoinRequest()), i.page = 1, S.scheduleRead();
	}
	function k(e) {
		i.filters.q = e, i.page = 1, S.scheduleRead();
	}
	let { searchDraft: j, setSearchDraft: M, resetSearchDraft: N, submitSearch: P, flushPendingSearch: F, compositionStart: I, compositionEnd: L } = An(() => i.filters.q, k);
	function R() {
		N(), i.filters.q && k("");
	}
	function z(e, t) {
		i.filters[e] = t, i.page = 1, S.scheduleRead();
	}
	function B(e, t) {
		i.filters[e] = t, i.page = 1, S.scheduleRead();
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
			pageSize: i.pageSize,
			filters: { ...i.filters }
		}, h = { includeFacets: e.includeFacets }, g = () => !n.signal.aborted && a === y && t.teamId === s;
		try {
			let r = await S.readPage((e) => Yr(t.api, s, {
				...m,
				page: e
			}, h, n.signal), g, {
				silent: e.silent,
				clearRows: () => {
					l.value = [];
				}
			});
			if (!r || !g()) return;
			let i = r.response;
			l.value = r.outOfRange ? [] : i.items, r.outOfRange && (c.value = On), u.value = i.total;
			let a = f.value;
			if (a && !r.outOfRange) {
				let e = await Xr(t.api, s, a, n.signal);
				if (!g()) return;
				f.value === a && (p.value = ["preparing", ...Le].includes(e.request.status));
			}
			let o = Zr(i.facets);
			o && (d.value = o);
		} catch (t) {
			if (!g()) return;
			let n = t instanceof Error ? t.message : "加载邀请与入组记录失败";
			e.silent || (c.value = n);
		} finally {
			v === n && (v = null), a === y && (o.value = !1);
		}
	}
	function W() {
		i.filters.invitationState = "", i.filters.membershipState = "", i.page = 1, n.closeFilters(), S.scheduleRead();
	}
	function ee() {
		i.filters.executionStatus = "", i.filters.stage = "", i.page = 1, n.closeFilters(), S.scheduleRead();
	}
	return Qr({
		visible: () => t.visible,
		shouldPoll: () => p.value || l.value.some((e) => Le.has(e.latest_execution.status)),
		onPoll: async () => {
			let e = t.teamId, i = y, a = U({
				silent: !0,
				includeFacets: !1
			}), o = y;
			await a, o !== i && r.value && t.teamId === e && o === y && n.refreshTeam();
		},
		onResume: !1,
		intervalMs: 3e3
	}), a([() => t.teamId, () => t.joinRequestId], ([e, t], [n]) => {
		let r = t || "", a = e !== n;
		(a || r !== i.filters.joinRequestId) && (a && (w += 1, m.value = /* @__PURE__ */ new Set(), s.value = !1, N(i.filters.q), g(), l.value = [], u.value = 0, d.value = {}), i.filters.joinRequestId = r, f.value = r, p.value = !!r, i.page = 1, n === void 0 ? U() : S.scheduleRead());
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
function oi(e, t, n) {
	let { actingIds: r, bulkBusy: i, trackedRequestId: a, requestActive: o, selectedIds: s, selectedInviteOnlyIds: c, bulkRetryLabel: l, operationScope: u, clearSelection: d, fetchInvitations: f } = t;
	async function p(t) {
		if (Ke(t)) return;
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
			a.value = r.id, o.value = !0, e.callbacks.notify(r.reused ? `已复用当前活跃执行（${t.email_snapshot}）` : Ke(t) ? `已受理重新发送邀请（${t.email_snapshot}），由对方自行接受` : `已创建重跑任务（${t.email_snapshot}）`), await f({
				silent: !0,
				includeFacets: !1
			}), i.current() && n();
		} catch (n) {
			if (!i.current()) return;
			e.callbacks.notify(n instanceof Error ? n.message : Ke(t) ? "重试发送提交失败" : "重跑提交失败");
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
// src/features/teams/TeamInvitationsFilters.vue?vue&type=script&setup=true&lang.ts
var si = { scope: "col" }, ci = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, li = [
	"checked",
	"indeterminate",
	"disabled"
], ui = { scope: "col" }, di = { style: {
	display: "grid",
	gap: "10px"
} }, fi = { class: "tm-field" }, pi = ["value"], mi = ["value"], hi = { class: "tm-field" }, gi = ["value"], _i = ["value"], vi = { class: "list-filter-actions" }, yi = { scope: "col" }, bi = { style: {
	display: "grid",
	gap: "10px"
} }, xi = { class: "tm-field" }, Si = ["value"], Ci = ["value"], wi = { class: "tm-field" }, Ti = ["value"], Ei = ["value"], Di = { class: "list-filter-actions" }, Oi = { scope: "col" }, ki = { scope: "col" }, Ai = /* @__PURE__ */ n({
	__name: "TeamInvitationsFilters",
	props: {
		filters: {},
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
		return (t, n) => (r(), j("thead", null, [v("tr", null, [
			v("th", si, [v("span", ci, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页邀请记录",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.empty,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, li), n[21] ||= v("span", null, "目标账号", -1)]), u(K, {
				label: "目标账号",
				onStart: n[1] ||= (e) => a("resize", 0, e),
				onNudge: n[2] ||= (e) => a("nudge", 0, e)
			})]),
			v("th", ui, [u(H, {
				label: "业务事实",
				active: !!(e.filters.invitationState || e.filters.membershipState),
				summary: [e.filters.invitationState ? S(Fe)(e.filters.invitationState) : "", e.filters.membershipState ? S(Me)(e.filters.membershipState) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "business",
				"onUpdate:open": n[7] ||= (e) => a("filter", e ? "business" : null)
			}, {
				default: i(() => [v("div", di, [
					v("label", fi, [n[23] ||= v("span", { class: "tm-field__label" }, "邀请状态", -1), v("select", {
						value: e.filters.invitationState,
						"aria-label": "筛选邀请状态",
						onChange: n[3] ||= (e) => a("business", "invitationState", e.target.value)
					}, [n[22] ||= v("option", { value: "" }, "全部邀请状态", -1), (r(!0), j(h, null, s(S($r), (e) => (r(), j("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("invitationState", e.value) === null ? "" : ` (${o("invitationState", e.value)})`), 9, mi))), 128))], 40, pi)]),
					v("label", hi, [n[25] ||= v("span", { class: "tm-field__label" }, "成员状态", -1), v("select", {
						value: e.filters.membershipState,
						"aria-label": "筛选成员状态",
						onChange: n[4] ||= (e) => a("business", "membershipState", e.target.value)
					}, [n[24] ||= v("option", { value: "" }, "全部成员状态", -1), (r(!0), j(h, null, s(S(ei), (e) => (r(), j("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("membershipState", e.value) === null ? "" : ` (${o("membershipState", e.value)})`), 9, _i))), 128))], 40, gi)]),
					v("div", vi, [v("button", {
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
			]), u(K, {
				label: "业务事实",
				onStart: n[8] ||= (e) => a("resize", 1, e),
				onNudge: n[9] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", yi, [u(H, {
				label: "执行与阶段",
				active: !!(e.filters.executionStatus || e.filters.stage),
				summary: [e.filters.executionStatus ? S(Re)(e.filters.executionStatus) : "", e.filters.stage ? S(Ve)(e.filters.stage) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "execution",
				"onUpdate:open": n[14] ||= (e) => a("filter", e ? "execution" : null)
			}, {
				default: i(() => [v("div", bi, [
					v("label", xi, [n[27] ||= v("span", { class: "tm-field__label" }, "执行状态", -1), v("select", {
						value: e.filters.executionStatus,
						"aria-label": "筛选执行状态",
						onChange: n[10] ||= (e) => a("execution", "executionStatus", e.target.value)
					}, [n[26] ||= v("option", { value: "" }, "全部执行状态", -1), (r(!0), j(h, null, s(S(ti), (e) => (r(), j("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("executionStatus", e.value) === null ? "" : ` (${o("executionStatus", e.value)})`), 9, Ci))), 128))], 40, Si)]),
					v("label", wi, [n[29] ||= v("span", { class: "tm-field__label" }, "当前阶段", -1), v("select", {
						value: e.filters.stage,
						"aria-label": "筛选当前阶段",
						onChange: n[11] ||= (e) => a("execution", "stage", e.target.value)
					}, [n[28] ||= v("option", { value: "" }, "全部阶段", -1), (r(!0), j(h, null, s(S(ni), (e) => (r(), j("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("stage", e.value) === null ? "" : ` (${o("stage", e.value)})`), 9, Ei))), 128))], 40, Ti)]),
					v("div", Di, [v("button", {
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
			]), u(K, {
				label: "执行与阶段",
				onStart: n[15] ||= (e) => a("resize", 2, e),
				onNudge: n[16] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", Oi, [n[30] ||= M(" 结果摘要 ", -1), u(K, {
				label: "结果摘要",
				onStart: n[17] ||= (e) => a("resize", 3, e),
				onNudge: n[18] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", ki, [n[31] ||= M(" 时间 ", -1), u(K, {
				label: "时间",
				onStart: n[19] ||= (e) => a("resize", 4, e),
				onNudge: n[20] ||= (e) => a("nudge", 4, e)
			})]),
			n[32] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), ji = { "data-label": "目标账号" }, Mi = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Ni = ["aria-label", "checked"], Pi = { class: "tm-cell-stack" }, Fi = { class: "tm-cell-primary" }, Ii = ["title"], Li = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Ri = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, zi = { "data-label": "业务事实" }, Bi = { class: "tm-cell-stack" }, Vi = { class: "tm-cell-primary" }, Hi = { class: "tm-cell-sub" }, Ui = { "data-label": "执行与阶段" }, Wi = { class: "tm-cell-stack" }, Gi = { class: "tm-cell-primary" }, Ki = {
	key: 0,
	class: "tm-badge__dot"
}, qi = ["title"], Ji = { "data-label": "结果摘要" }, Yi = { key: 0 }, Xi = { class: "tm-mono" }, Zi = { "data-label": "时间" }, Qi = { class: "tm-cell-stack" }, $i = { class: "tm-cell-sub" }, ea = { class: "tm-cell-sub" }, ta = { "data-label": "操作" }, na = { class: "tm-row-actions" }, ra = ["disabled"], ia = ["disabled"], aa = {
	key: 3,
	class: "tm-cell-sub"
}, oa = /* @__PURE__ */ n({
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
		return (t, o) => (r(), j("tr", { class: g({ "is-selected": e.selected }) }, [
			v("td", ji, [v("div", Mi, [v("input", {
				type: "checkbox",
				style: { "margin-top": "3px" },
				"aria-label": `选择邀请记录 ${e.row.email_snapshot}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.row, t.target.checked)
			}, null, 40, Ni), v("div", Pi, [v("div", Fi, [v("span", { title: e.row.email_snapshot || void 0 }, w(e.row.email_snapshot || e.row.account?.email || "未返回"), 9, Ii)]), v("div", Li, [e.row.account?.id ? (r(), j("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn tm-tabular",
				onClick: o[1] ||= (t) => n("account", e.row.account.id)
			}, " #" + w(e.row.account?.id), 1)) : (r(), j(h, { key: 1 }, [o[5] ||= v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), o[6] ||= v("span", null, "非本系统管理", -1)], 64)), e.row.account?.archived ? (r(), j("span", Ri, "已归档")) : f("", !0)])])])]),
			v("td", zi, [v("div", Bi, [v("div", Vi, [v("span", { class: g(["tm-badge", a(S(Ge)(e.row).tone)]) }, w(S(Ge)(e.row).primary), 3)]), v("div", Hi, w(S(Ge)(e.row).secondary), 1)])]),
			v("td", Ui, [v("div", Wi, [v("div", Gi, [v("span", { class: g(["tm-badge", a(S(qe)(e.row).tone)]) }, [S(Le).has(e.row.latest_execution.status) ? (r(), j("span", Ki)) : f("", !0), M(" " + w(S(qe)(e.row).primary), 1)], 2)]), v("div", {
				class: "tm-cell-sub",
				title: S(qe)(e.row).secondary
			}, w(S(qe)(e.row).secondary), 9, qi)])]),
			v("td", Ji, [u(q, {
				label: S(Je)(e.row).label,
				secondary: S(Je)(e.row).secondary,
				tone: S(Je)(e.row).tone,
				title: S(Je)(e.row).detail || S(Je)(e.row).label
			}, N({ _: 2 }, [S(Je)(e.row).detail ? {
				name: "details",
				fn: i(() => [e.row.latest_execution.error_info?.code ? (r(), j("p", Yi, [o[7] ||= M(" 原因码：", -1), v("span", Xi, w(e.row.latest_execution.error_info?.code), 1)])) : f("", !0), v("p", null, w(S(Je)(e.row).detail), 1)]),
				key: "0"
			} : void 0]), 1032, [
				"label",
				"secondary",
				"tone",
				"title"
			])]),
			v("td", Zi, [v("div", Qi, [v("div", $i, " 核验于：" + w(e.row.last_verified_at ? e.formatDateTime(e.row.last_verified_at) : "—"), 1), v("div", ea, " 更新于：" + w(e.formatDateTime(e.row.updated_at)), 1)])]),
			v("td", ta, [v("div", na, [
				e.row.actions.continue.enabled && !S(Ke)(e.row) ? (r(), j("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					disabled: e.acting,
					onClick: o[2] ||= (t) => n("continue", e.row)
				}, " 继续加入 ", 8, ra)) : f("", !0),
				e.row.actions.retry.enabled ? (r(), j("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.acting,
					onClick: o[3] ||= (t) => n("retry", e.row)
				}, w(S(Ke)(e.row) ? "重试发送" : "重跑"), 9, ia)) : f("", !0),
				e.row.actions.view_task.enabled && e.row.latest_execution.task_id ? (r(), j("button", {
					key: 2,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--ghost",
					onClick: o[4] ||= (t) => n("task", e.row.latest_execution.task_id, e.row.latest_execution.run_id)
				}, " 查看任务 ")) : f("", !0),
				(!e.row.actions.continue.enabled || S(Ke)(e.row)) && !e.row.actions.retry.enabled && !(e.row.actions.view_task.enabled && e.row.latest_execution.task_id) ? (r(), j("span", aa, " — ")) : f("", !0)
			])])
		], 2));
	}
}), sa = ["aria-busy"], ca = /* @__PURE__ */ n({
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = G({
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
		return (t, d) => (r(), j("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "邀请与入组表格，可横向滚动",
			"aria-busy": e.loading
		}, [v("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: O({ "--ui-table-width": `${S(o)}px` })
		}, [
			d[13] ||= v("caption", { class: "ui-sr-only" }, "工作区邀请记录与入组状态（严格六列）", -1),
			v("colgroup", null, [(r(!0), j(h, null, s(S(a), (e, t) => (r(), j("col", {
				key: t,
				style: O({ width: `${e}px` })
			}, null, 4))), 128))]),
			u(Ai, {
				filters: e.filters,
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
				"filters",
				"facets",
				"visible",
				"open-filter",
				"page-selected",
				"page-indeterminate",
				"empty",
				"onResize",
				"onNudge"
			]),
			v("tbody", null, [(r(!0), j(h, null, s(e.items, (t) => (r(), _(oa, {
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
			]))), 128)), e.items.length ? f("", !0) : (r(), _(te, {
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
				default: i(() => [!e.loading && !e.error && e.isFiltered ? (r(), j("button", {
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
		], 4)], 8, sa));
	}
}), la = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, ua = { class: "ui-list-count" }, da = { key: 0 }, fa = { class: "tm-search-box" }, pa = ["value"], ma = ["disabled"], ha = ["disabled"], ga = ["disabled"], _a = {
	key: 0,
	class: "ui-list-bulkbar"
}, va = { class: "ui-list-bulkbar__count" }, ya = /* @__PURE__ */ n({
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
		let a = e, o = n, s = A(null), c = () => o("refresh-team"), l = ai(a, {
			clearJoinRequest: () => o("clear-join-request"),
			refreshTeam: c,
			closeFilters: () => {
				s.value = null;
			}
		}), { query: d, searchDraft: p, loading: h, bulkBusy: g, error: _, items: y, total: b, facets: x, selectedIds: C, actingIds: T, pageSelected: E, pageIndeterminate: D, showBulkContinue: O, bulkRetryLabel: k, activeFilterChips: N, isFiltered: P, toggleSelectAllPage: F, toggleSelectRow: I, clearSelection: L, fetchInvitations: R, removeFilter: z, clearAllFilters: B, clearSearch: V, applyBusinessFilter: H, applyExecutionFilter: te, handlePageChange: G, handleSizeChange: K, submitSearch: q, setSearchDraft: J, compositionStart: ne, compositionEnd: Y, clearBusinessFilters: X, clearExecutionFilters: Z } = l, { handleContinueRow: re, handleRetryRow: ie, handleBulkContinue: ae, handleBulkRetry: oe } = oi(a, l, c);
		return t({ refresh: () => R() }), (t, n) => (r(), j("section", la, [
			u(ee, { filtered: S(P) }, {
				actions: i(() => [
					S(O) ? (r(), j("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !S(C).size || S(g),
						onClick: n[5] ||= (e) => void S(ae)()
					}, w(S(g) ? "处理中…" : "批量继续加入"), 9, ma)) : f("", !0),
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !S(C).size || S(g),
						onClick: n[6] ||= (e) => void S(oe)()
					}, w(S(k)), 9, ha),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(h),
						onClick: n[7] ||= (e) => void S(R)()
					}, w(S(h) ? "刷新中…" : "刷新"), 9, ga)
				]),
				default: i(() => [
					v("span", ua, [M(" 共 " + w(S(b).toLocaleString()) + " 条邀请记录 ", 1), S(C).size ? (r(), j("small", da, "已选 " + w(S(C).size) + " 项", 1)) : f("", !0)]),
					v("div", fa, [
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
							onInput: n[0] ||= (...e) => S(J) && S(J)(...e),
							onKeydown: n[1] ||= m((...e) => S(q) && S(q)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => S(ne) && S(ne)(...e),
							onCompositionend: n[3] ||= (...e) => S(Y) && S(Y)(...e)
						}, null, 40, pa),
						S(p) ? (r(), j("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => S(V) && S(V)(...e)
						}, " × ")) : f("", !0)
					]),
					u(U, {
						items: S(N),
						onRemove: S(z)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(C).size ? (r(), j("div", _a, [v("span", va, "已跨页选中 " + w(S(C).size) + " 条邀请记录", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => S(L) && S(L)(...e)
			}, " 清空选择 ")])) : f("", !0),
			u(ca, {
				items: S(y),
				filters: S(d).filters,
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
				onBusiness: S(H),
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
			u(W, {
				page: S(d).page,
				size: S(d).pageSize,
				total: S(b),
				busy: S(h),
				label: "邀请记录分页",
				"onUpdate:page": S(G),
				"onUpdate:size": S(K)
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
}), ba = ["aria-busy"], xa = { class: "tm-dialog__head" }, Sa = {
	id: "teamMemberRolesDialogTitle",
	class: "tm-dialog__title"
}, Ca = {
	key: 0,
	class: "tm-dialog__desc"
}, wa = {
	key: 1,
	class: "tm-dialog__desc"
}, Ta = ["aria-label"], Ea = ["id"], Da = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Oa = { class: "tm-cell-stack" }, ka = { class: "tm-cell-sub" }, Aa = {
	key: 0,
	class: "tm-cell-sub"
}, ja = {
	key: 1,
	class: "tm-field"
}, Ma = ["disabled", "aria-describedby"], Na = ["value", "disabled"], Pa = {
	key: 2,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, Fa = {
	key: 3,
	class: "tm-field__hint"
}, Ia = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, La = { class: "tm-banner__copy" }, Ra = { class: "tm-dialog__foot" }, za = {
	key: 0,
	class: "tm-field__hint"
}, Ba = {
	key: 1,
	class: "tm-field__hint"
}, Va = { class: "tm-dialog__foot-right" }, Ha = ["form", "disabled"], Ua = /* @__PURE__ */ n({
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
		let n = e, i = t, c = A(), l = C(() => n.open && n.visible), u = C(() => n.action === "leave"), d = C(() => u.value ? "teamMemberLeaveForm" : "teamMemberRolesForm");
		z(c, () => l.value, () => n.visible);
		let m = A("member"), _ = A(!1), y = A(""), T = [
			"owner",
			"admin",
			"member"
		], E = C(() => !!n.managerAccountId && n.members.some((e) => e.account?.id === n.managerAccountId)), D = C(() => n.members.length > 0 && n.members.every(ge)), O = C(() => E.value && m.value !== "owner"), k = C(() => n.members.map((e) => ({
			member: e,
			reason: _e(e, n.managerAccountId)
		}))), M = C(() => k.value.filter((e) => !e.reason).length), N = C(() => _.value || !n.members.length || (u.value ? M.value !== n.members.length : !D.value || O.value)), P = 0, F = null;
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
		async function R() {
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
		return (t, n) => (r(), j("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamMemberRolesDialogTitle",
			"aria-busy": _.value,
			onCancel: x(L, ["prevent"]),
			onClick: B
		}, [
			v("div", xa, [v("div", null, [v("h3", Sa, w(u.value ? "退出工作区" : "调整成员角色"), 1), u.value ? (r(), j("p", Ca, "已选 " + w(e.members.length) + " 名成员，可退出 " + w(M.value) + " 名，无法退出 " + w(e.members.length - M.value) + " 名。", 1)) : (r(), j("p", wa, "将调整所选 " + w(e.members.length) + " 名成员的工作区角色。", 1))]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": u.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: L
			}, "×", 8, Ta)]),
			v("form", {
				id: d.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: x(R, ["prevent"])
			}, [
				u.value ? (r(), j("div", Da, [...n[1] ||= [v("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : f("", !0),
				v("div", Oa, [(r(!0), j(h, null, s(k.value, (e) => (r(), j("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [v("span", ka, w(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + w(S(Se)(e.member.role)), 1), u.value && e.reason ? (r(), j("span", Aa, w(e.reason), 1)) : f("", !0)]))), 128))]),
				u.value ? f("", !0) : (r(), j("label", ja, [n[2] ||= v("span", { class: "tm-field__label" }, "目标角色", -1), o(v("select", {
					"onUpdate:modelValue": n[0] ||= (e) => m.value = e,
					name: "member-role-target",
					disabled: _.value,
					"aria-describedby": E.value ? "teamMemberRolesManagerHint" : void 0
				}, [(r(), j(h, null, s(T, (e) => v("option", {
					key: e,
					value: e,
					disabled: E.value && e !== "owner"
				}, w(S(Se)(e)), 9, Na)), 64))], 8, Ma), [[p, m.value]])])),
				!u.value && E.value ? (r(), j("p", Pa, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : f("", !0),
				u.value && M.value !== e.members.length ? (r(), j("p", Fa, "请返回列表调整所选成员后再提交。")) : f("", !0),
				n[3] ||= v("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				y.value ? (r(), j("div", Ia, [v("div", La, w(y.value), 1)])) : f("", !0)
			], 40, Ea),
			v("div", Ra, [u.value ? (r(), j("span", za, "所选 " + w(e.members.length) + " 名成员", 1)) : (r(), j("span", Ba, w(e.members.length) + " 名成员 → " + w(S(Se)(m.value)), 1)), v("div", Va, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: L
			}, "取消"), v("button", {
				type: "submit",
				form: d.value,
				class: g(["tm-btn tm-btn--primary", { "tm-btn--danger": u.value }]),
				disabled: N.value
			}, w(_.value ? "提交中…" : u.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${S(Se)(m.value)}`), 11, Ha)])])
		], 40, ba));
	}
}), Wa = [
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
], Ga = [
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
], Ka = [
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
], qa = {
	scope: "col",
	class: "ui-col-check"
}, Ja = [
	"checked",
	"indeterminate",
	"disabled"
], Ya = { scope: "col" }, Xa = { scope: "col" }, Za = { class: "list-filter-options" }, Qa = [
	"value",
	"checked",
	"onChange"
], $a = { key: 0 }, eo = { class: "list-filter-actions" }, to = { scope: "col" }, no = { class: "list-filter-options" }, ro = { class: "list-filter-option" }, io = ["checked"], ao = [
	"value",
	"checked",
	"onChange"
], oo = { key: 0 }, so = { class: "list-filter-actions" }, co = { scope: "col" }, lo = { class: "list-filter-options" }, uo = [
	"value",
	"checked",
	"onChange"
], fo = { key: 0 }, po = { class: "list-filter-actions" }, mo = { scope: "col" }, ho = { scope: "col" }, go = /* @__PURE__ */ n({
	__name: "TeamMembersFilters",
	props: {
		filters: {},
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
		return (t, n) => (r(), j("thead", null, [v("tr", null, [
			v("th", qa, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页可调整角色的成员",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.loading || !e.selectableCount,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, Ja)]),
			v("th", Ya, [n[23] ||= M(" 成员 ", -1), u(K, {
				label: "成员",
				onStart: n[1] ||= (e) => a("resize", 1, e),
				onNudge: n[2] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", Xa, [u(H, {
				label: "本地账号",
				active: e.filters.linked !== "all",
				summary: S(Ka).find((t) => t.value === e.filters.linked)?.label,
				open: e.visible && e.openFilter === "linked",
				"onUpdate:open": n[5] ||= (e) => a("filter", e ? "linked" : null)
			}, {
				default: i(() => [v("fieldset", Za, [n[24] ||= v("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (r(!0), j(h, null, s(S(Ka), (t) => (r(), j("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					v("input", {
						type: "radio",
						name: "member-linked",
						value: t.value,
						checked: e.filters.linked === t.value,
						onChange: (e) => a("linked", t.value)
					}, null, 40, Qa),
					v("span", null, w(t.label), 1),
					o("linked", t.value) === null ? f("", !0) : (r(), j("small", $a, w(o("linked", t.value)), 1))
				]))), 128))]), v("div", eo, [v("button", {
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
			]), u(K, {
				label: "本地账号",
				onStart: n[6] ||= (e) => a("resize", 2, e),
				onNudge: n[7] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", to, [u(H, {
				label: "角色",
				active: !!e.filters.role,
				summary: e.filters.role ? S(Se)(e.filters.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[11] ||= (e) => a("filter", e ? "role" : null)
			}, {
				default: i(() => [v("fieldset", no, [
					n[26] ||= v("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
					v("label", ro, [v("input", {
						type: "radio",
						name: "member-role",
						value: "",
						checked: !e.filters.role,
						onChange: n[8] ||= (e) => a("role", "")
					}, null, 40, io), n[25] ||= v("span", null, "全部角色", -1)]),
					(r(!0), j(h, null, s(S(Wa), (t) => (r(), j("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						v("input", {
							type: "radio",
							name: "member-role",
							value: t.value,
							checked: e.filters.role === t.value,
							onChange: (e) => a("role", t.value)
						}, null, 40, ao),
						v("span", null, w(t.label), 1),
						o("role", t.value) === null ? f("", !0) : (r(), j("small", oo, w(o("role", t.value)), 1))
					]))), 128))
				]), v("div", so, [v("button", {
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
			]), u(K, {
				label: "角色",
				onStart: n[12] ||= (e) => a("resize", 3, e),
				onNudge: n[13] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", co, [u(H, {
				label: "成员状态",
				active: e.filters.membershipState !== "joined",
				summary: S(Ga).find((t) => t.value === e.filters.membershipState)?.label,
				open: e.visible && e.openFilter === "membershipState",
				"onUpdate:open": n[16] ||= (e) => a("filter", e ? "membershipState" : null)
			}, {
				default: i(() => [v("fieldset", lo, [n[27] ||= v("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (r(!0), j(h, null, s(S(Ga), (t) => (r(), j("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					v("input", {
						type: "radio",
						name: "member-state",
						value: t.value,
						checked: e.filters.membershipState === t.value,
						onChange: (e) => a("membership", t.value)
					}, null, 40, uo),
					v("span", null, w(t.label), 1),
					o("membershipState", t.value) === null ? f("", !0) : (r(), j("small", fo, w(o("membershipState", t.value)), 1))
				]))), 128))]), v("div", po, [v("button", {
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
			]), u(K, {
				label: "成员状态",
				onStart: n[17] ||= (e) => a("resize", 4, e),
				onNudge: n[18] ||= (e) => a("nudge", 4, e)
			})]),
			v("th", mo, [n[28] ||= M(" 加入时间 ", -1), u(K, {
				label: "加入时间",
				onStart: n[19] ||= (e) => a("resize", 5, e),
				onNudge: n[20] ||= (e) => a("nudge", 5, e)
			})]),
			v("th", ho, [n[29] ||= M(" 最近任务 ", -1), u(K, {
				label: "最近任务",
				onStart: n[21] ||= (e) => a("resize", 6, e),
				onNudge: n[22] ||= (e) => a("nudge", 6, e)
			})]),
			n[30] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), _o = ["aria-busy"], vo = { class: "ui-col-check" }, yo = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], bo = { "data-label": "成员" }, xo = { class: "tm-cell-stack" }, So = { class: "tm-cell-primary" }, Co = ["title"], wo = { class: "tm-cell-sub" }, To = { "data-label": "本地账号" }, Eo = {
	key: 0,
	class: "tm-cell-stack"
}, Do = { class: "tm-cell-primary" }, Oo = ["onClick"], ko = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Ao = {
	key: 0,
	class: "tm-cell-sub"
}, jo = {
	key: 1,
	class: "tm-cell-stack"
}, Mo = { "data-label": "角色" }, No = { "data-label": "成员状态" }, Po = { class: "tm-cell-stack" }, Fo = { class: "tm-cell-primary" }, Io = { class: "tm-cell-sub" }, Lo = { "data-label": "加入时间" }, Ro = { class: "ui-time" }, zo = { "data-label": "最近任务" }, Bo = ["onClick"], Vo = {
	key: 1,
	class: "tm-cell-sub"
}, Ho = { "data-label": "操作" }, Uo = { class: "tm-row-actions" }, Wo = [
	"disabled",
	"title",
	"onClick"
], Go = [
	"disabled",
	"title",
	"onClick"
], Ko = ["onClick"], qo = ["onClick"], Jo = {
	key: 2,
	class: "tm-cell-sub"
}, Yo = /* @__PURE__ */ n({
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = G({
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
		return (t, p) => (r(), j("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "成员表格，可横向滚动",
			"aria-busy": e.loading
		}, [v("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: O({ "--ui-table-width": `${S(o)}px` })
		}, [
			p[8] ||= v("caption", { class: "ui-sr-only" }, "工作区已同步成员列表", -1),
			v("colgroup", null, [(r(!0), j(h, null, s(S(a), (e, t) => (r(), j("col", {
				key: t,
				style: O({ width: `${e}px` })
			}, null, 4))), 128))]),
			u(go, {
				filters: e.filters,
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
				"filters",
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
			v("tbody", null, [(r(!0), j(h, null, s(e.items, (t) => (r(), j("tr", { key: t.id }, [
				v("td", vo, [v("input", {
					type: "checkbox",
					"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
					checked: e.selectedIds.has(t.id),
					disabled: e.loading || !S(ge)(t),
					title: S(ge)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
					onChange: (e) => n("select", t, e.target.checked)
				}, null, 40, yo)]),
				v("td", bo, [v("div", xo, [v("div", So, [v("span", { title: t.email || void 0 }, w(t.email || "未返回"), 9, Co)]), v("div", wo, w(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
				v("td", To, [t.account ? (r(), j("div", Eo, [v("div", Do, [v("button", {
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => n("account", t.account.id)
				}, " #" + w(t.account.id), 9, Oo), t.account.archived ? (r(), j("span", ko, "已归档")) : f("", !0)]), t.account.email && t.account.email !== t.email ? (r(), j("div", Ao, w(t.account.email), 1)) : f("", !0)])) : (r(), j("div", jo, [...p[7] ||= [v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), v("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
				v("td", Mo, [v("span", { class: g(["tm-badge", d(S(Ce)(t.role))]) }, w(S(Se)(t.role)), 3)]),
				v("td", No, [v("div", Po, [v("div", Fo, [v("span", { class: g(["tm-badge", d(S(Ne)(t.membership_state))]) }, w(S(Me)(t.membership_state)), 3)]), v("div", Io, w(t.last_verified_at ? `核验 ${e.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
				v("td", Lo, [v("span", Ro, w(t.joined_at ? e.formatDateTime(t.joined_at) : "未返回"), 1)]),
				v("td", zo, [t.latest_task?.task_id ? (r(), j("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => n("task", t.latest_task.task_id, t.latest_task?.run_id)
				}, " 任务 #" + w(t.latest_task?.task_id), 9, Bo)) : (r(), j("span", Vo, "—"))]),
				v("td", Ho, [v("div", Uo, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: e.loading || !S(ge)(t),
						title: S(ge)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
						onClick: (e) => n("roles", [t])
					}, " 调整角色 ", 8, Wo),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!S(_e)(t, e.team?.manager_account.id),
						title: S(_e)(t, e.team?.manager_account.id) || "使用此成员账号退出工作区",
						onClick: (e) => n("leave", [t])
					}, " 退出工作区 ", 8, Go),
					t.account ? (r(), j("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => n("account", t.account.id)
					}, " 查看本地账号 ", 8, Ko)) : f("", !0),
					t.latest_task?.task_id ? (r(), j("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => n("task", t.latest_task.task_id, t.latest_task?.run_id)
					}, " 查看任务 ", 8, qo)) : f("", !0),
					S(_e)(t, e.team?.manager_account.id) ? (r(), j("span", Jo, w(S(_e)(t, e.team?.manager_account.id)), 1)) : f("", !0)
				])])
			]))), 128)), e.items.length ? f("", !0) : (r(), _(te, {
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
				default: i(() => [!e.loading && !e.error && e.isFiltered ? (r(), j("button", {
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
		], 4)], 8, _o));
	}
});
// src/api/teams/memberRead.ts
function Xo(e, t, n, r = {}) {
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
function Zo(e) {
	let { membership_state: t, ...n } = e;
	return t === void 0 ? n : {
		...n,
		membershipState: t
	};
}
// src/features/teams/useTeamMembersList.ts
function Qo(t, n) {
	let r = In(() => t.visible), i = e({
		page: 1,
		pageSize: 20,
		filters: {
			q: "",
			role: "",
			membershipState: "joined",
			linked: "all"
		}
	}), o = A(!1), s = A(""), c = A([]), l = A(0), u = A({}), d = A(/* @__PURE__ */ new Set()), f = C(() => c.value.filter((e) => d.value.has(e.id))), p = C(() => c.value.filter(ge)), m = C(() => p.value.length > 0 && p.value.every((e) => d.value.has(e.id))), h = C(() => !m.value && f.value.length > 0);
	function g() {
		d.value = /* @__PURE__ */ new Set();
	}
	function _(e) {
		d.value = new Set(e ? p.value.map((e) => e.id) : []);
	}
	function v(e, t) {
		if (!ge(e)) return;
		let n = new Set(d.value);
		t ? n.add(e.id) : n.delete(e.id), d.value = n;
	}
	let y = null, x = 0;
	function S() {
		x += 1, y?.abort(), y = null;
	}
	let w = kn(i, W, S), T = C(() => {
		let e = [];
		if (i.filters.q && e.push({
			key: "q",
			label: `关键词：${i.filters.q}`,
			removeLabel: "清除关键词筛选"
		}), i.filters.linked !== "all") {
			let t = Ka.find((e) => e.value === i.filters.linked)?.label ?? i.filters.linked;
			e.push({
				key: "linked",
				label: `本地账号：${t}`,
				removeLabel: "清除本地账号筛选"
			});
		}
		if (i.filters.role && e.push({
			key: "role",
			label: `角色：${Se(i.filters.role)}`,
			removeLabel: "清除角色筛选"
		}), i.filters.membershipState !== "joined") {
			let t = Ga.find((e) => e.value === i.filters.membershipState)?.label ?? Me(i.filters.membershipState);
			e.push({
				key: "membershipState",
				label: `成员状态：${t}`,
				removeLabel: "恢复默认仅查看已加入"
			});
		}
		return e;
	}), E = C(() => T.value.length > 0);
	function D(e) {
		e === "q" ? V() : (e === "linked" ? i.filters.linked = "all" : e === "role" ? i.filters.role = "" : e === "membershipState" && (i.filters.membershipState = "joined"), i.page = 1, w.scheduleRead());
	}
	function O() {
		I(), i.filters.q = "", i.filters.role = "", i.filters.membershipState = "joined", i.filters.linked = "all", i.page = 1, w.scheduleRead();
	}
	function k(e) {
		i.filters.linked = e, i.page = 1, n.closeFilters(), w.scheduleRead();
	}
	function j(e) {
		i.filters.role = e, i.page = 1, n.closeFilters(), w.scheduleRead();
	}
	function M(e) {
		i.filters.membershipState = e, i.page = 1, n.closeFilters(), w.scheduleRead();
	}
	function N(e) {
		i.filters.q = e, i.page = 1, n.closeRoleModal(), w.scheduleRead();
	}
	let { searchDraft: P, setSearchDraft: F, resetSearchDraft: I, submitSearch: L, flushPendingSearch: R, compositionStart: z, compositionEnd: B } = An(() => i.filters.q, N);
	function V() {
		I(), i.filters.q && N("");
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
			pageSize: i.pageSize,
			filters: { ...i.filters }
		}, m = {
			includeFacets: e.includeFacets,
			signal: a.signal
		}, h = () => !a.signal.aborted && f === x && t.teamId === n;
		try {
			let r = await w.readPage((e) => Xo(t.api, n, {
				...p,
				page: e
			}, m), h, {
				silent: e.silent,
				clearRows: () => {
					c.value = [];
				}
			});
			if (!r || !h()) return !1;
			let i = r.response;
			return c.value = r.outOfRange ? [] : i.items, r.outOfRange && (s.value = On), d.value = new Set(c.value.filter((e) => ge(e) && d.value.has(e.id)).map((e) => e.id)), l.value = i.total, i.facets && Object.keys(i.facets).length > 0 && (u.value = Zo(i.facets)), !r.outOfRange;
		} catch (t) {
			if (!h()) return !1;
			let n = t instanceof Error ? t.message : "加载工作区成员失败";
			return e.silent || (s.value = n), !1;
		} finally {
			y === a && (y = null), f === x && (o.value = !1);
		}
	}
	return a(() => t.teamId, (e, t) => {
		I(i.filters.q), i.page = 1, n.closeRoleModal(), n.resetRoleTargets(), g(), c.value = [], l.value = 0, u.value = {}, t === void 0 ? W() : w.scheduleRead();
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
		applyLinked: k,
		applyRole: j,
		applyMembershipState: M,
		clearSearch: V,
		handlePageChange: H,
		handleSizeChange: U,
		fetchMembers: W
	};
}
// src/features/teams/TeamMembersTab.vue?vue&type=script&setup=true&lang.ts
var $o = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, es = { class: "ui-list-count" }, ts = { class: "tm-search-box" }, ns = ["value"], rs = ["disabled"], is = ["disabled"], as = ["disabled"], os = {
	key: 0,
	class: "ui-list-bulkbar"
}, ss = { class: "ui-list-bulkbar__count" }, cs = /* @__PURE__ */ n({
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
		let a = e, o = n, s = A(null), c = A([]), l = A(!1), d = A("roles"), { query: p, searchDraft: h, loading: g, error: _, items: y, total: b, facets: x, selectedIds: C, selectedMembers: T, selectableMembers: E, pageSelected: D, pageIndeterminate: O, activeFilterChips: k, isFiltered: M, clearSelection: N, toggleSelectAllPage: P, toggleSelectRow: F, removeFilter: I, clearAllFilters: L, applyLinked: R, applyRole: z, applyMembershipState: B, clearSearch: V, handlePageChange: H, handleSizeChange: te, fetchMembers: G, submitSearch: K, setSearchDraft: q, compositionStart: J, compositionEnd: ne } = Qo(a, {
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
			d.value = "roles", c.value = e.filter(ge), l.value = c.value.length > 0;
		}
		function X(e) {
			d.value = "leave", c.value = [...e], l.value = c.value.length > 0;
		}
		function Z(e) {
			N(), d.value === "leave" ? (a.callbacks.notify(`已受理 ${c.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), o("member-leave-accepted", e)) : (a.callbacks.notify(`已受理 ${c.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), o("role-change-accepted", e));
		}
		return t({ refresh: (e) => G(e) }), (t, n) => (r(), j("section", $o, [
			u(ee, { filtered: S(M) }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: S(g) || !S(T).length,
						onClick: n[5] ||= (e) => Y(S(T))
					}, " 批量调整角色 ", 8, rs),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: S(g) || !S(T).length,
						onClick: n[6] ||= (e) => X(S(T))
					}, " 批量退出工作区 ", 8, is),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(g),
						onClick: n[7] ||= (e) => void S(G)()
					}, w(S(g) ? "刷新中…" : "刷新"), 9, as)
				]),
				default: i(() => [
					v("span", es, "共 " + w(S(b).toLocaleString()) + " 名成员", 1),
					v("div", ts, [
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
							onInput: n[0] ||= (...e) => S(q) && S(q)(...e),
							onKeydown: n[1] ||= m((...e) => S(K) && S(K)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => S(J) && S(J)(...e),
							onCompositionend: n[3] ||= (...e) => S(ne) && S(ne)(...e)
						}, null, 40, ns),
						S(h) ? (r(), j("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => S(V) && S(V)(...e)
						}, " × ")) : f("", !0)
					]),
					u(U, {
						items: S(k),
						onRemove: S(I)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(T).length ? (r(), j("div", os, [v("span", ss, "当前页已选 " + w(S(T).length) + " 名成员，翻页或筛选后清空", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => S(N) && S(N)(...e)
			}, "清空选择")])) : f("", !0),
			u(Yo, {
				items: S(y),
				team: e.team,
				filters: S(p).filters,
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
			u(W, {
				page: S(p).page,
				size: S(p).pageSize,
				total: S(b),
				busy: S(g),
				label: "成员列表分页",
				"onUpdate:page": S(H),
				"onUpdate:size": S(te)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			]),
			u(Ua, {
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
}), ls = { class: "tm-facts-grid" }, us = { class: "tm-fact-tile" }, ds = { class: "tm-fact-tile" }, fs = { class: "tm-fact-tile" }, ps = { class: "tm-fact-tile__value" }, ms = { class: "tm-fact-tile" }, hs = { class: "tm-fact-tile__value" }, gs = {
	key: 0,
	class: "tm-badge__dot"
}, _s = { class: "tm-fact-tile__sub" }, vs = { class: "tm-seat-meter" }, ys = { class: "tm-seat-meter__head" }, bs = { class: "tm-seat-meter__foot" }, xs = { class: "tm-seat-meter__foot" }, Ss = /* @__PURE__ */ n({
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
		return (n, i) => (r(), j("div", ls, [
			v("div", us, [
				i[0] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "已确认成员")], -1),
				v("div", { class: g(["tm-fact-tile__value", { "is-null": e.team.confirmed_member_count === null }]) }, w(S($)(e.team.confirmed_member_count, "待同步")), 3),
				i[1] ||= v("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
			]),
			v("div", ds, [
				i[2] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "待接受邀请")], -1),
				v("div", { class: g(["tm-fact-tile__value", { "is-null": e.team.pending_invite_count === null }]) }, w(S($)(e.team.pending_invite_count, "待同步")), 3),
				i[3] ||= v("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
			]),
			v("div", fs, [
				i[4] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "本系统处理中")], -1),
				v("div", ps, w(S($)(e.team.processing_count, "—")), 1),
				i[5] ||= v("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
			]),
			v("div", ms, [
				i[6] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "同步状态")], -1),
				v("div", hs, [v("span", { class: g(["tm-badge", t(S(Ee)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), j("span", gs)) : f("", !0), M(" " + w(S(Te)(e.team.last_sync_status)), 1)], 2)]),
				v("div", _s, w(e.team.last_synced_at ? e.callbacks.formatDateTime(e.team.last_synced_at) : "待同步"), 1)
			]),
			v("div", vs, [
				v("div", ys, [i[7] ||= v("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), e.seatDisplay ? (r(), j("span", {
					key: 0,
					class: g(["tm-badge", t(e.seatDisplay.tone)])
				}, " 加入前核算容量 ", 2)) : f("", !0)]),
				v("div", bs, [v("span", null, " 已占待预检 / 有效上限 " + w(S($)(S(be)(e.team), "未设置")), 1), i[8] ||= v("span", null, " 可用余量待预检 ", -1)]),
				v("div", xs, [v("span", null, "已购 " + w(S($)(e.team.purchased_seats, "未返回", " 席")), 1), v("span", null, "本地上限 " + w(S($)(e.team.planned_member_limit, "未设置", " 人")), 1)])
			])
		]));
	}
}), Cs = {
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, ws = { class: "tm-hero-top" }, Ts = { class: "tm-hero-title-group" }, Es = { class: "tm-hero-heading" }, Ds = { class: "tm-hero-name-row" }, Os = {
	key: 0,
	class: "tm-cell-sub"
}, ks = { class: "tm-hero-meta-row" }, As = {
	key: 0,
	class: "tm-availability-reason"
}, js = { class: "tm-hero-meta-row" }, Ms = { class: "tm-mono" }, Ns = { key: 1 }, Ps = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Fs = { class: "tm-hero-actions" }, Is = ["disabled", "title"], Ls = ["disabled", "title"], Rs = ["disabled"], zs = { class: "tm-inline-menu" }, Bs = { class: "tm-inline-menu__panel" }, Vs = ["disabled"], Hs = /* @__PURE__ */ n({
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
		return (t, a) => (r(), j("section", Cs, [v("div", ws, [v("div", Ts, [v("div", {
			class: "tm-workspace-avatar tm-workspace-avatar--lg",
			style: O({ "--tm-hue": String(S(Ye)(e.team.workspace_id)) }),
			"aria-hidden": "true"
		}, w(S(Xe)(S(ye)(e.team))), 5), v("div", Es, [
			v("div", Ds, [
				v("h2", null, w(S(ye)(e.team)), 1),
				v("span", { class: g(["tm-badge", i(S(Oe)(e.team.availability?.status))]) }, w(S(De)(e.team.availability?.status)), 3),
				e.team.display_name && e.team.name && e.team.display_name !== e.team.name ? (r(), j("span", Os, " 原名：" + w(e.team.name), 1)) : f("", !0),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--ghost tm-btn--sm",
					title: "编辑工作区备注别名与本地人数上限",
					onClick: a[0] ||= (e) => n("open-edit")
				}, " 编辑别名与上限 ")
			]),
			v("div", ks, [S(ke)(e.team) ? (r(), j("span", As, w(S(ke)(e.team)), 1)) : f("", !0), v("span", null, " 可用性核验：" + w(e.team.availability?.checked_at ? e.callbacks.formatDateTime(e.team.availability.checked_at) : "待核验"), 1)]),
			v("div", js, [
				v("span", Ms, w(e.team.workspace_id), 1),
				a[10] ||= v("span", null, "·", -1),
				v("span", null, [a[9] ||= M(" 管理母号： ", -1), e.team.manager_account.id ? (r(), j("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn",
					onClick: a[1] ||= (t) => e.callbacks.openAccountDetail(e.team.manager_account.id)
				}, w(e.team.manager_account.email || `#${e.team.manager_account.id}`), 1)) : (r(), j("span", Ns, w(e.team.manager_account.email || "—"), 1))]),
				v("span", { class: g(["tm-badge", i(S(Ce)(e.team.role))]) }, w(S(Se)(e.team.role)), 3),
				e.team.manager_account.archived ? (r(), j("span", Ps, "已归档")) : f("", !0),
				a[11] ||= v("span", null, "·", -1),
				v("span", null, " 权限核验：" + w(e.permissionVerifiedAt ? e.callbacks.formatDateTime(e.permissionVerifiedAt) : "待核验"), 1)
			])
		])]), v("div", Fs, [
			v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: e.joinButtonDisabled,
				title: e.joinButtonTitle,
				onClick: a[2] ||= (t) => n("open-join", e.team)
			}, " 加入账号 ", 8, Is),
			v("button", {
				type: "button",
				class: "tm-btn",
				disabled: !e.externalInviteAction?.enabled,
				title: e.externalInviteTitle,
				onClick: a[3] ||= (t) => n("open-external-invite", e.team)
			}, " 邀请外部账号 ", 8, Ls),
			v("button", {
				type: "button",
				class: "tm-btn",
				disabled: e.syncDisabled,
				title: "同步工作区成员、邀请与席位",
				onClick: a[4] ||= (e) => n("sync")
			}, w(e.syncing || e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? "同步中…" : "同步"), 9, Rs),
			v("details", zs, [a[12] ||= v("summary", { "aria-label": "工作区更多操作" }, "···", -1), v("div", Bs, [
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
				}, w(e.reverifying ? "权限核验提交中…" : "重新核验权限"), 9, Vs)
			])])
		])]), u(Ss, {
			team: e.team,
			callbacks: e.callbacks,
			"seat-display": e.seatDisplay
		}, null, 8, [
			"team",
			"callbacks",
			"seat-display"
		])]));
	}
}), Us = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ws = { class: "tm-banner__copy" }, Gs = { class: "tm-row-actions" }, Ks = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, qs = { class: "tm-banner__copy" }, Js = { key: 0 }, Ys = { key: 1 }, Xs = { class: "tm-row-actions" }, Zs = ["aria-label"], Qs = ["disabled"], $s = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ec = { class: "tm-banner__copy" }, tc = { class: "tm-row-actions" }, nc = ["disabled"], rc = {
	key: 0,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, ic = { class: "tm-banner__copy" }, ac = ["onClick"], oc = {
	key: 0,
	class: "tm-cell-sub"
}, sc = /* @__PURE__ */ n({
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
		return (t, a) => e.placement === "summary" ? (r(), j(h, { key: 0 }, [
			e.error && !e.team ? (r(), j("div", Us, [v("div", Ws, [a[5] ||= v("strong", null, "加载工作区详情失败：", -1), v("span", null, w(e.error), 1)]), v("div", Gs, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: a[0] ||= (e) => n("retry")
			}, "重试")])])) : f("", !0),
			e.team && e.team.last_sync_status === "failed" ? (r(), j("div", Ks, [v("div", qs, [
				a[6] ||= v("strong", null, "最近一次同步失败：", -1),
				v("span", null, w(S(Ae)(e.team)), 1),
				e.team.last_synced_at ? (r(), j("span", Js, " 以下展示历史成员快照（" + w(e.callbacks.formatDateTime(e.team.last_synced_at)) + "）。 ", 1)) : (r(), j("span", Ys, "暂无成功同步的成员快照。"))
			]), v("div", Xs, [e.team.latest_sync_task?.task_id ? (r(), j("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
				onClick: a[1] ||= (t) => e.callbacks.openTask(e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
			}, " 查看同步任务 #" + w(e.team.latest_sync_task.task_id), 9, Zs)) : f("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.syncDisabled,
				onClick: a[2] ||= (e) => n("sync")
			}, " 立即重新同步 ", 8, Qs)])])) : f("", !0),
			e.team && e.showPermissionBanner ? (r(), j("div", $s, [v("div", ec, [a[7] ||= v("strong", null, "管理权限异常：", -1), v("span", null, w(e.permissionBannerMessage), 1)]), v("div", tc, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.reverifying || (e.actions ? !e.actions.reverify.enabled : !1),
				onClick: a[3] ||= (e) => n("reverify")
			}, w(e.reverifying ? "核验提交中…" : "重新核验权限"), 9, nc), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: a[4] ||= (e) => n("open-change-manager")
			}, " 更换管理母号 ")])])) : f("", !0)
		], 64)) : (r(), j(h, { key: 1 }, [e.trackedTasks.length ? (r(), j("div", rc, [v("div", ic, [(r(!0), j(h, null, s(e.trackedTasks, (t) => (r(), j("div", {
			key: `${t.receipt.task_id}:${t.receipt.run_id}`,
			class: "tm-row-actions"
		}, [
			v("span", null, w(t.label), 1),
			v("span", { class: g(["tm-badge", i(S(ze)(t.status))]) }, w(S(Re)(t.status)), 3),
			v("button", {
				type: "button",
				class: "tm-link-btn",
				onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
			}, " 查看任务 #" + w(t.receipt.task_id) + " 及逐项结果 ", 9, ac),
			t.progressError ? (r(), j("span", oc, "任务进度暂不可读取，" + w(t.progressError), 1)) : f("", !0)
		]))), 128))])])) : f("", !0)], 64));
	}
});
// src/features/teams/useTeamDetailQuery.ts
function cc(e, t, n) {
	let r = y(null), i = A(!1), a = A(""), o = null, s = 0, c = C(() => r.value?.team ?? null), l = C(() => r.value?.actions ?? null), u = C(() => r.value?.permission_verified_at ?? null), d = C(() => {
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
	}), _ = C(() => c.value ? We(c.value) : null);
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
function lc(e, t) {
	let { team: n, actions: r, loading: i, fetchDetail: a } = t.query, { closeMenus: o } = t, s = A(!1), c = A(!1), l = A([]), u = /* @__PURE__ */ new Set([
		"success",
		"partial_success",
		"failed",
		"stopped",
		"cancelled",
		"interrupted",
		"deactivated",
		"unsupported"
	]), d = C(() => l.value.some((e) => !u.has(e.status))), f = A(!1), p = null, m = 0, h = C(() => s.value || !n.value || n.value.last_sync_status === "queued" || n.value.last_sync_status === "running" ? !0 : r.value ? !r.value.sync.enabled : !1);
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
		n.value && (o(), e.callbacks.openTasksForTeam(n.value.id, ye(n.value)));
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
				let i = await J.detail(t.receipt.task_id, n.signal);
				if (n.signal.aborted || r !== e.teamId) return;
				let a = i.task.runs?.find((e) => ne(e.id, t.receipt.run_id)), o = ne(i.task.last_run_id, t.receipt.run_id), s = a?.status || (o ? i.task.status : null);
				s && (t.status = s), t.progressError = "";
			} catch (i) {
				if (n.signal.aborted || r !== e.teamId) return;
				t.progressError = i instanceof Error ? i.message : "读取任务进度失败";
			}
		})), p === n && (p = null);
	}
	Qr({
		visible: t.visible,
		shouldPoll: () => Ze(n.value) || d.value || f.value,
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
var uc = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, dc = ["disabled"], fc = {
	key: 1,
	class: "tm-hero-card",
	"aria-busy": "true"
}, pc = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, mc = { class: "tm-tabs" }, hc = ["aria-selected"], gc = { class: "tm-tab-count" }, _c = ["aria-selected"], vc = { class: "tm-tab-count" }, yc = /* @__PURE__ */ n({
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
		let i = e, o = n, s = A(null), l = A(null), d = A(null), p = In(() => i.visible), m = A(0), y = cc(i, () => p.value, (e) => o("team-loaded", e)), { loading: x, error: C, team: T, actions: E, permissionVerifiedAt: D, showPermissionBanner: O, permissionBannerMessage: k, joinButtonDisabled: N, joinButtonTitle: P, externalInviteAction: F, externalInviteTitle: I, seatDisplay: L, fetchDetail: R } = y, z = lc(i, {
			query: y,
			closeMenus: q,
			visible: () => p.value,
			refreshMembers: (e) => l.value?.refresh(e)
		}), { syncing: B, reverifying: V, trackedTasks: H, syncDisabled: U, handleSync: W, handleReverify: ee, handleOpenTasks: te, handleRoleChangeAccepted: G, handleMemberLeaveAccepted: K } = z;
		function q() {
			let e = s.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function J(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || q();
		}
		function ne() {
			T.value && (q(), o("open-edit", T.value));
		}
		function Y() {
			T.value && (q(), o("open-change-manager", T.value));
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
			document.addEventListener("click", J);
		}), a(p, (e) => {
			e || (y.abortDetail(), z.abortTasks(), m.value += 1);
		}, { flush: "sync" }), b(() => {
			y.abortDetail(), z.abortTasks(), document.removeEventListener("click", J);
		}), t({
			refresh: (e) => R(e),
			refreshAll: X,
			updateTeamSnapshot: y.updateTeamSnapshot
		}), (t, n) => (r(), j("div", {
			ref_key: "rootRef",
			ref: s,
			class: "tm-root"
		}, [
			v("nav", uc, [v("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: n[0] ||= (e) => o("back")
			}, " ← 返回工作区列表 "), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: S(x),
				onClick: X
			}, w(S(x) ? "刷新中…" : "刷新详情"), 9, dc)]),
			u(sc, {
				placement: "summary",
				team: S(T),
				error: S(C),
				actions: S(E),
				callbacks: e.callbacks,
				"sync-disabled": S(U),
				reverifying: S(V),
				"show-permission-banner": S(O),
				"permission-banner-message": S(k),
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
			S(T) ? (r(), _(Hs, {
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
				onOpenEdit: ne,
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
			])) : S(x) ? (r(), j("section", fc, [...n[12] ||= [v("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [v("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), v("strong", null, "正在加载工作区详情…")], -1)]])) : f("", !0),
			v("div", pc, [v("div", mc, [v("button", {
				type: "button",
				role: "tab",
				class: g(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: n[8] ||= (e) => o("update:section", "members")
			}, [n[13] ||= v("span", null, "成员", -1), v("span", gc, w(S(T) ? S($)(S(T).confirmed_member_count, "待同步") : "—"), 1)], 10, hc), v("button", {
				type: "button",
				role: "tab",
				class: g(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: n[9] ||= (e) => o("update:section", "invitations")
			}, [n[14] ||= v("span", null, "邀请", -1), v("span", vc, [S(T) ? (r(), j(h, { key: 0 }, [M(w((S(T).processing_count ?? 0) > 0 ? `${S($)(S(T).pending_invite_count, "待同步")} · 处理中 ${S(T).processing_count}` : S($)(S(T).pending_invite_count, "待同步")), 1)], 64)) : (r(), j(h, { key: 1 }, [M("—")], 64))])], 10, _c)])]),
			u(sc, {
				placement: "tasks",
				team: S(T),
				error: S(C),
				actions: S(E),
				callbacks: e.callbacks,
				"sync-disabled": S(U),
				reverifying: S(V),
				"show-permission-banner": S(O),
				"permission-banner-message": S(k),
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
			e.section === "members" ? (r(), _(cs, {
				key: 2,
				ref_key: "membersTabRef",
				ref: l,
				api: e.api,
				"team-id": e.teamId,
				team: S(T),
				visible: S(p) && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: S(G),
				onMemberLeaveAccepted: S(K)
			}, null, 8, [
				"api",
				"team-id",
				"team",
				"visible",
				"callbacks",
				"onRoleChangeAccepted",
				"onMemberLeaveAccepted"
			])) : (r(), _(ya, {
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
}), bc = ["aria-busy"], xc = { class: "tm-dialog__head" }, Sc = { class: "tm-dialog__desc" }, Cc = { class: "tm-mono" }, wc = ["disabled"], Tc = { class: "tm-banner tm-banner--info" }, Ec = { class: "tm-banner__copy" }, Dc = { class: "tm-field" }, Oc = ["placeholder", "disabled"], kc = { class: "tm-field__hint" }, Ac = { class: "tm-field" }, jc = ["disabled"], Mc = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Nc = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Pc = { class: "tm-banner__copy" }, Fc = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Ic = { class: "tm-field__hint" }, Lc = { class: "tm-dialog__foot-right" }, Rc = ["disabled"], zc = ["disabled"], Bc = /* @__PURE__ */ n({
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
		let n = e, i = t, s = C(() => n.open && n.visible), c = A();
		z(c, () => s.value, () => n.visible);
		let l = A(""), u = A(""), d = A(!1), p = A(""), m = A(!1), g = 0;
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
				if (e instanceof P) {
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
		return (t, n) => (r(), j("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamEditDialogTitle",
			"aria-busy": d.value,
			onCancel: x(D, ["prevent"]),
			onClick: O
		}, [v("div", xc, [v("div", null, [
			n[3] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			n[4] ||= v("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			v("p", Sc, [e.team ? (r(), j(h, { key: 0 }, [
				n[2] ||= M(" 工作区：", -1),
				v("strong", Cc, w(e.team.workspace_id), 1),
				M(" · 远端名称「" + w(e.team.name || "未返回") + "」 ", 1)
			], 64)) : f("", !0)])
		]), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: d.value,
			onClick: D
		}, " × ", 8, wc)]), v("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: x(T, ["prevent"])
		}, [
			v("div", Tc, [v("div", Ec, [
				v("span", null, [n[5] ||= M(" 当前远端已购席位：", -1), v("strong", null, w(_.value), 1)]),
				n[6] ||= v("span", null, "·", -1),
				n[7] ||= v("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			v("label", Dc, [
				n[8] ||= v("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[0] ||= (e) => l.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: d.value
				}, null, 8, Oc), [[E, l.value]]),
				v("span", kc, " 留空将清除自定义别名，恢复展示远端工作区名称「" + w(e.team?.name || "未返回") + "」。 ", 1)
			]),
			v("label", Ac, [
				n[9] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[1] ||= (e) => u.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: d.value
				}, null, 8, jc), [[E, u.value]]),
				n[10] ||= v("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (r(), j("div", Mc, [...n[11] ||= [v("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : f("", !0),
			p.value ? (r(), j("div", Nc, [v("div", Pc, w(p.value), 1)])) : f("", !0),
			v("div", Fc, [v("span", Ic, [e.team ? (r(), j(h, { key: 0 }, [M("当前修订版本 v" + w(e.team.revision), 1)], 64)) : f("", !0)]), v("div", Lc, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: d.value,
				onClick: D
			}, w(m.value ? "关闭并刷新" : "取消"), 9, Rc), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: d.value || !e.team
			}, w(d.value ? "保存中…" : "保存修改"), 9, zc)])])
		], 32)], 40, bc));
	}
}), Vc = ["aria-busy"], Hc = { class: "tm-dialog__head" }, Uc = { class: "tm-dialog__desc" }, Wc = { class: "tm-field" }, Gc = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Kc = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, qc = { class: "tm-banner__copy" }, Jc = { class: "tm-dialog__foot" }, Yc = { class: "tm-dialog__foot-right" }, Xc = ["disabled"], Zc = /* @__PURE__ */ n({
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
		let n = e, i = t, s = A(), c = C(() => n.open && n.visible);
		z(s, () => c.value, () => n.visible);
		let l = A(""), u = A(!1), d = A(""), p = A(!1), m = 0, g = null;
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
				d.value = e instanceof Error ? e.message : "外部邀请请求提交失败，请重试", p.value = e instanceof P && e.field === "email";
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
		return (t, n) => (r(), j("dialog", {
			ref_key: "dialogRef",
			ref: s,
			class: "tm-dialog",
			"aria-labelledby": "teamExternalInviteDialogTitle",
			"aria-busy": u.value,
			onCancel: x(T, ["prevent"]),
			onClick: D
		}, [
			v("div", Hc, [v("div", null, [
				n[1] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				n[2] ||= v("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				v("p", Uc, [e.team ? (r(), j(h, { key: 0 }, [M("邀请加入「" + w(S(ye)(e.team)) + "」", 1)], 64)) : f("", !0)])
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
				v("label", Wc, [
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
					}, null, 8, Gc), [[E, l.value]]),
					n[4] ||= v("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				d.value ? (r(), j("div", Kc, [v("div", qc, w(d.value), 1)])) : f("", !0)
			], 32),
			v("div", Jc, [n[6] ||= v("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), v("div", Yc, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: T
			}, "取消"), v("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: u.value || !e.team
			}, w(u.value ? "提交中…" : "发送邀请"), 9, Xc)])])
		], 40, Vc));
	}
}), Qc = 20;
function $c(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function el(e) {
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
function tl(e) {
	return e === "preparing" ? "正在准备" : Re(e);
}
function nl(e) {
	let t = A("preview"), n = A([]), r = A(!1), i = A(""), a = A(""), o = A(null), s = A(null), c = A(!1), l = A(""), u = A(""), d = A(!1), f = A(""), p = A(!1), m = A(""), h = A(""), g = A(null), _ = A(null), v = A(!1), y = A(""), b = { value: 0 }, x = C(() => e.open && e.visible), S = C(() => !e.initialTeam), w = C(() => o.value?.id || a.value || e.target?.targetTeamId || ""), T = C(() => s.value?.counts.eligible_count ?? 0), E = C(() => p.value || d.value || c.value || !o.value || !s.value ? !1 : s.value.capacity.can_submit && T.value > 0), D = C(() => {
		let e = s.value?.capacity;
		return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
	}), O = C(() => {
		let e = s.value?.capacity;
		if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
		let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
		return Math.min(Math.max(0, 100 - D.value), Math.max(0, t));
	}), k = C(() => {
		let e = s.value?.capacity;
		return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
	}), j = C(() => {
		let e = s.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
		return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
	}), M = C(() => {
		let e = s.value?.capacity;
		return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
	}), N = C(() => _.value?.page ?? 1), P = C(() => _.value?.pageSize ?? Qc);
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
		meterAddedPercent: O,
		remainingAfterSubmit: k,
		needsCapacityWait: j,
		meterToneClass: M,
		receiptPage: N,
		receiptPageSize: P,
		receiptTotalPages: C(() => Math.max(1, Math.ceil((_.value?.total ?? g.value?.counts.unique_count ?? 0) / P.value))),
		dialogEpoch: b
	};
}
// src/features/teams/useTeamJoinPreview.ts
function rl(e, t) {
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
			if ($c(e) || i.signal.aborted) return;
			c.value = null, u.value = e instanceof P || e instanceof Error ? e.message : "生成加入预览失败";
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
			if ($c(e) || l.signal.aborted) return;
			a.value = e instanceof P || e instanceof Error ? e.message : "获取目标 Team 信息失败";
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
			let i = await me(e.api, {
				page: 1,
				pageSize: 50
			}, t.signal);
			if (t.signal.aborted || !n.value) return;
			r.value = i.items, i.items.length === 1 && (o.value = i.items[0].id, s.value = i.items[0], await b(i.items[0].id));
		} catch (e) {
			if ($c(e) || t.signal.aborted) return;
			a.value = e instanceof P || e instanceof Error ? e.message : "加载可选 Team 列表失败";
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
async function il(e, t, n, r, i) {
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
function al(e, t) {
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
			let o = await il(e.api, r, c, {
				page: t,
				pageSize: l.value
			}, f.signal);
			if (f.signal.aborted || !n.value || i.value?.id !== c) return;
			i.value = o.request, a.value = o;
		} catch (e) {
			if ($c(e) || f.signal.aborted) return;
			s.value = e instanceof Error ? e.message : "加载回执明细失败";
		} finally {
			d === f && (d = null, o.value = !1);
		}
	}
	return Qr({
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
function ol(e, t, n, r) {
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
			if ($c(e) || !v()) return;
			u.value = e instanceof P || e instanceof Error ? e.message : "设置本地计划人数上限失败";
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
function sl(e, t, n, r) {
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
			if (e instanceof P) {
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
function cl(e, t) {
	let n = nl(e), { stage: r, availableTeams: i, teamsLoading: o, teamsError: s, selectedTeamId: c, selectedTeam: l, preview: u, previewLoading: d, previewError: f, inlineLimitInput: p, savingLimit: m, limitError: h, submitting: g, submitError: _, submitNotice: v, receipt: y, receiptItems: x, receiptLoading: S, receiptError: C, isActiveDialog: w, dialogEpoch: T } = n, E = rl(e, n), { runPreview: D, selectAndLoadTeam: O, loadTeamOptions: k, abortTeam: A, abortPreview: j } = E, { loadReceiptPage: M, abortReceipt: N } = al(e, n), { saveInlinePlannedLimit: P, abortLimit: F } = ol(e, n, t, D), { confirmJoin: I } = sl(e, n, t, {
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
var ll = {
	key: 0,
	class: "tm-field"
}, ul = ["value", "disabled"], dl = { value: "" }, fl = ["value"], pl = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ml = { class: "tm-banner__copy" }, hl = /* @__PURE__ */ n({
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
		return (t, i) => e.needsTeamPicker ? (r(), j("div", ll, [
			i[2] ||= v("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
			v("select", {
				value: e.selectedTeamId,
				disabled: e.teamsLoading || e.submitting || e.savingLimit,
				"aria-label": "选择目标 Team",
				onChange: i[0] ||= (e) => n("teamDropdownChange", e)
			}, [v("option", dl, w(e.teamsLoading ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (r(!0), j(h, null, s(e.availableTeams, (t) => (r(), j("option", {
				key: t.id,
				value: t.id
			}, w(t.display_name || t.name || t.workspace_id) + "（" + w(t.workspace_id) + " · 成员 " + w(e.formatNullableCount(t.confirmed_member_count, "待同步")) + "） ", 9, fl))), 128))], 40, ul),
			e.teamsError ? (r(), j("div", pl, [v("div", ml, w(e.teamsError), 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[1] ||= (e) => n("retry")
			}, " 重试 ")])) : f("", !0)
		])) : f("", !0);
	}
}), gl = { class: "tm-field" }, _l = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, vl = { class: "tm-field__label" }, yl = { class: "tm-field__hint" }, bl = { class: "tm-preview-grid" }, xl = { class: "tm-preview-stat is-highlight" }, Sl = { class: "tm-preview-stat" }, Cl = { class: "tm-preview-stat" }, wl = { class: "tm-preview-stat" }, Tl = { class: "tm-preview-stat" }, El = { class: "tm-preview-stat" }, Dl = { class: "tm-preview-stat" }, Ol = /* @__PURE__ */ n({
	__name: "TeamJoinPreviewSummary",
	props: {
		preview: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		return (t, n) => (r(), j("section", gl, [v("div", _l, [v("span", vl, " 本次选定名单拆解（去重共 " + w(e.preview.counts.unique_count) + " 个） ", 1), v("span", yl, " 最近同步：" + w(e.preview.team_last_synced_at ? e.formatDateTime(e.preview.team_last_synced_at) : "尚未同步"), 1)]), v("div", bl, [
			v("div", xl, [n[0] ||= v("span", null, "新加入目标", -1), v("strong", null, w(e.preview.counts.new_count), 1)]),
			v("div", Sl, [n[1] ||= v("span", null, "已有邀请直接续接", -1), v("strong", null, w(e.preview.counts.resume_invite_count), 1)]),
			v("div", Cl, [n[2] ||= v("span", null, "已是成员跳过", -1), v("strong", null, w(e.preview.counts.already_member_count), 1)]),
			v("div", wl, [n[3] ||= v("span", null, "同 Team 执行可复用", -1), v("strong", null, w(e.preview.counts.same_team_active_count), 1)]),
			v("div", Tl, [n[4] ||= v("span", null, "已属其他Team跳过", -1), v("strong", null, w(e.preview.counts.another_team_count), 1)]),
			v("div", El, [n[5] ||= v("span", null, "缺认证材料跳过", -1), v("strong", null, w(e.preview.counts.missing_auth_count), 1)]),
			v("div", Dl, [n[6] ||= v("span", null, "账号不可用或身份变化", -1), v("strong", null, w(e.preview.counts.unavailable_count), 1)])
		])]));
	}
}), kl = { class: "tm-seat-meter__head" }, Al = { class: "tm-badge tm-badge--neutral" }, jl = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, Ml = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, Nl = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, Pl = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Fl = ["disabled"], Il = ["disabled"], Ll = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, Rl = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, zl = { class: "tm-banner__copy" }, Bl = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, Vl = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, Hl = /* @__PURE__ */ n({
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
		return (t, n) => (r(), j(h, null, [
			v("section", { class: g(["tm-seat-meter", e.meterToneClass]) }, [
				v("div", kl, [n[2] ||= v("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), v("span", Al, " 依据：" + w(e.teamCapacityBasisLabel(e.preview.capacity.basis)), 1)]),
				v("div", jl, [v("div", {
					class: "tm-seat-meter__fill",
					style: O({ width: `${e.meterOccupiedPercent}%` })
				}, null, 4), v("div", {
					class: "tm-seat-meter__fill--added",
					style: O({ width: `${e.meterAddedPercent}%` })
				}, null, 4)]),
				v("div", Ml, [v("span", null, [
					n[3] ||= M(" 已购席位：", -1),
					v("strong", null, w(e.formatNullableCount(e.preview.capacity.purchased_seats, "未返回", " 席")), 1),
					n[4] ||= M(" · 本地计划上限：", -1),
					v("strong", null, w(e.preview.capacity.planned_member_limit !== null && e.preview.capacity.planned_member_limit !== void 0 ? `${e.preview.capacity.planned_member_limit} 人` : "未设置"), 1)
				]), v("span", null, [
					n[5] ||= M(" 当前占用：", -1),
					v("strong", null, w(e.formatNullableCount(e.preview.capacity.occupied_count, "待同步", " 席")), 1),
					n[6] ||= M(" · 本次新增占席：", -1),
					v("strong", null, w(e.formatNullableCount(e.preview.capacity.additional_required, "待同步", " 席")), 1),
					n[7] ||= M(" · 提交后剩余：", -1),
					v("strong", null, w(e.formatNullableCount(e.remainingAfterSubmit, "待同步", " 席")), 1)
				])])
			], 2),
			e.preview.capacity.blocking_reason_code === "team_limit_required" ? (r(), j("div", Nl, [
				n[8] ||= v("div", { class: "tm-banner__copy" }, [v("strong", null, "需先设置本地计划人数上限："), v("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
				v("div", Pl, [o(v("input", {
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
				}, null, 8, Fl), [[E, a.value]]), v("button", {
					type: "button",
					class: "tm-btn tm-btn--primary tm-btn--sm",
					disabled: e.savingLimit,
					onClick: n[1] ||= (e) => i("saveInlinePlannedLimit")
				}, w(e.savingLimit ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, Il)]),
				e.limitError ? (r(), j("span", Ll, w(e.limitError), 1)) : f("", !0)
			])) : !e.preview.capacity.can_submit && e.preview.capacity.blocking_reason_code ? (r(), j("div", Rl, [v("div", zl, w(e.teamReasonLabel(e.preview.capacity.blocking_reason_code)), 1)])) : f("", !0),
			e.needsCapacityWait ? (r(), j("div", Bl, [...n[9] ||= [v("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : f("", !0),
			e.preview.requires_sync ? (r(), j("div", Vl, [...n[10] ||= [v("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : f("", !0)
		], 64));
	}
}), Ul = { class: "tm-preview-grid" }, Wl = { class: "tm-preview-stat" }, Gl = { class: "tm-preview-stat is-highlight" }, Kl = { class: "tm-preview-stat" }, ql = { class: "tm-preview-stat" }, Jl = { class: "tm-preview-stat" }, Yl = ["disabled"], Xl = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Zl = { class: "tm-banner__copy" }, Ql = ["aria-busy"], $l = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, eu = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, tu = { class: "tm-cell-primary" }, nu = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, ru = { class: "tm-cell-sub" }, iu = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, au = ["onClick"], ou = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, su = ["disabled"], cu = { class: "tm-field__hint tm-tabular" }, lu = ["disabled"], uu = /* @__PURE__ */ n({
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
		return (t, i) => (r(), j(h, null, [
			v("div", Ul, [
				v("div", Wl, [i[3] ||= v("span", null, "待处理", -1), v("strong", null, w(e.receipt.counts.pending_count), 1)]),
				v("div", Gl, [i[4] ||= v("span", null, "已受理（含复用）", -1), v("strong", null, w(e.receipt.counts.accepted_count), 1)]),
				v("div", Kl, [i[5] ||= v("span", null, "复用进行中", -1), v("strong", null, w(e.receipt.counts.reused_count), 1)]),
				v("div", ql, [i[6] ||= v("span", null, "跳过", -1), v("strong", null, w(e.receipt.counts.skipped_count), 1)]),
				v("div", Jl, [i[7] ||= v("span", null, "受理失败", -1), v("strong", null, w(e.receipt.counts.failed_count), 1)])
			]),
			v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.receiptLoading,
				onClick: i[0] ||= (t) => n("loadReceiptPage", e.receiptPage)
			}, w(e.receiptLoading ? "正在刷新回执…" : "刷新回执"), 9, Yl),
			e.receiptError ? (r(), j("div", Xl, [v("div", Zl, w(e.receiptError), 1)])) : f("", !0),
			v("div", {
				class: "tm-candidate-list",
				style: { "max-height": "280px" },
				"aria-busy": e.receiptLoading
			}, [e.receiptItems?.items.length ? f("", !0) : (r(), j("div", $l, " 当前页暂无明细条目。 ")), (r(!0), j(h, null, s(e.receiptItems?.items ?? [], (t) => (r(), j("div", {
				key: t.ordinal,
				class: "tm-candidate-row"
			}, [v("div", eu, [v("div", tu, [i[8] ||= v("span", null, "目标账号", -1), v("span", nu, w(t.account_id ? `#${t.account_id}` : `目标 ${t.ordinal + 1}`), 1)]), v("div", ru, w(t.message || (t.reason_code ? e.teamReasonLabel(t.reason_code) : "等待后台处理")), 1)]), v("div", iu, [v("span", { class: g(["tm-badge", `tm-badge--${e.receiptOutcomeBadge(t.acceptance_status).tone}`]) }, w(e.receiptOutcomeBadge(t.acceptance_status).label), 3), t.task_id ? (r(), j("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				onClick: (e) => n("openTask", t.task_id, t.run_id)
			}, " 查看任务 ", 8, au)) : f("", !0)])]))), 128))], 8, Ql),
			e.receiptTotalPages > 1 ? (r(), j("div", ou, [
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage <= 1 || e.receiptLoading,
					onClick: i[1] ||= (t) => n("loadReceiptPage", e.receiptPage - 1)
				}, " 上一页 ", 8, su),
				v("span", cu, " 第 " + w(e.receiptPage) + " / " + w(e.receiptTotalPages) + " 页（共 " + w(e.receiptItems?.total ?? e.receipt.counts.unique_count) + " 条） ", 1),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage >= e.receiptTotalPages || e.receiptLoading,
					onClick: i[2] ||= (t) => n("loadReceiptPage", e.receiptPage + 1)
				}, " 下一页 ", 8, lu)
			])) : f("", !0)
		], 64));
	}
}), du = ["aria-busy"], fu = { class: "tm-dialog__head" }, pu = { class: "tm-dialog__kicker" }, mu = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, hu = { class: "tm-mono" }, gu = { class: "tm-dialog__desc" }, _u = { class: "tm-mono" }, vu = ["disabled"], yu = {
	key: 0,
	class: "tm-dialog__body"
}, bu = {
	key: 0,
	class: "tm-banner tm-banner--info",
	role: "status"
}, xu = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Su = { class: "tm-banner__copy" }, Cu = {
	key: 3,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, wu = { class: "tm-banner__copy" }, Tu = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Eu = { class: "tm-banner__copy" }, Du = {
	key: 1,
	class: "tm-dialog__body"
}, Ou = { class: "tm-dialog__foot" }, ku = { class: "tm-dialog__foot-right" }, Au = ["disabled"], ju = ["disabled"], Mu = { class: "tm-field__hint" }, Nu = { class: "tm-dialog__foot-right" }, Pu = /* @__PURE__ */ n({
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
		let n = e, i = t, a = A();
		z(a, () => n.open && n.visible, () => n.visible);
		let { stage: o, availableTeams: s, teamsLoading: c, teamsError: l, selectedTeamId: d, selectedTeam: p, preview: m, previewLoading: _, previewError: y, inlineLimitInput: b, savingLimit: C, limitError: T, submitting: E, submitError: D, submitNotice: O, receipt: k, receiptItems: N, receiptLoading: P, receiptError: F, needsTeamPicker: I, effectiveTeamId: L, canConfirmJoin: R, meterOccupiedPercent: B, meterAddedPercent: V, remainingAfterSubmit: H, needsCapacityWait: U, meterToneClass: W, receiptPage: ee, receiptTotalPages: te, onTeamDropdownChange: G, selectAndLoadTeam: K, loadTeamOptions: q, runPreview: J, saveInlinePlannedLimit: ne, confirmJoin: Y, loadReceiptPage: X, requestClose: Z } = cl(n, i);
		function re(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Z();
		}
		return (t, n) => (r(), j("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": S(E) || S(C) || S(_) || S(P),
			onCancel: n[9] ||= x((...e) => S(Z) && S(Z)(...e), ["prevent"]),
			onClick: re
		}, [
			v("div", fu, [v("div", null, [
				v("p", pu, w(S(o) === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				v("h3", mu, [M(w(S(o) === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), S(o) === "receipt" && S(k) ? (r(), j(h, { key: 0 }, [v("span", hu, "#" + w(S(k).id), 1), v("span", {
					class: g(["tm-badge", `tm-badge--${S(ze)(S(k).status)}`]),
					role: "status"
				}, w(S(tl)(S(k).status)), 3)], 64)) : f("", !0)]),
				v("p", gu, [S(p) ? (r(), j(h, { key: 0 }, [
					n[10] ||= M(" 目标工作区：", -1),
					v("strong", null, w(S(p).display_name || S(p).name || S(p).workspace_id), 1),
					n[11] ||= M(" （", -1),
					v("span", _u, w(S(p).workspace_id), 1),
					n[12] ||= M("） ", -1)
				], 64)) : (r(), j(h, { key: 1 }, [M(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: S(E) || S(C),
				onClick: n[0] ||= (...e) => S(Z) && S(Z)(...e)
			}, " × ", 8, vu)]),
			S(o) === "preview" ? (r(), j("div", yu, [
				u(hl, {
					"needs-team-picker": S(I),
					"selected-team-id": S(d),
					"teams-loading": S(c),
					submitting: S(E),
					"saving-limit": S(C),
					"available-teams": S(s),
					"teams-error": S(l),
					"format-nullable-count": S($),
					onTeamDropdownChange: S(G),
					onRetry: n[1] ||= (t) => e.target?.targetTeamId ? S(K)(e.target.targetTeamId) : S(q)()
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
				S(_) ? (r(), j("div", bu, [...n[13] ||= [v("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : f("", !0),
				S(y) ? (r(), j("div", xu, [v("div", Su, w(S(y)), 1), S(L) ? (r(), j("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[2] ||= (e) => S(J)(S(L))
				}, " 重新核算 ")) : f("", !0)])) : f("", !0),
				S(m) ? (r(), j(h, { key: 2 }, [u(Ol, {
					preview: S(m),
					"format-date-time": e.formatDateTime
				}, null, 8, ["preview", "format-date-time"]), u(Hl, {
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
					"team-capacity-basis-label": S(Ue),
					"team-reason-label": S(Q),
					"onUpdate:inlineLimitInput": n[3] ||= (e) => b.value = e,
					onSaveInlinePlannedLimit: S(ne)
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
				S(O) ? (r(), j("div", Cu, [v("div", wu, w(S(O)), 1)])) : f("", !0),
				S(D) ? (r(), j("div", Tu, [v("div", Eu, w(S(D)), 1)])) : f("", !0)
			])) : S(k) ? (r(), j("div", Du, [u(uu, {
				receipt: S(k),
				"receipt-items": S(N),
				"receipt-loading": S(P),
				"receipt-error": S(F),
				"receipt-page": S(ee),
				"receipt-total-pages": S(te),
				"receipt-outcome-badge": S(el),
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
			v("div", Ou, [S(o) === "preview" ? (r(), j(h, { key: 0 }, [n[14] ||= v("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), v("div", ku, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: S(E) || S(C),
				onClick: n[5] ||= (...e) => S(Z) && S(Z)(...e)
			}, " 取消 ", 8, Au), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !S(R),
				onClick: n[6] ||= (...e) => S(Y) && S(Y)(...e)
			}, w(S(E) ? "正在受理…" : "确认发起加入"), 9, ju)])], 64)) : (r(), j(h, { key: 1 }, [v("span", Mu, " 共请求 " + w(S(k)?.counts.requested_count ?? 0) + " 个目标账号 ", 1), v("div", Nu, [S(L) ? (r(), j("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: n[7] ||= (e) => i("openTeamDetail", S(L))
			}, " 进入 Team 邀请列表追踪 ")) : f("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: n[8] ||= (...e) => S(Z) && S(Z)(...e)
			}, " 完成并关闭 ")])], 64))])
		], 40, du));
	}
});
// src/features/teams/useTeamsList.ts
function Fu(t, n) {
	let r = In(() => t.visible), i = e({
		page: 1,
		pageSize: 20,
		filters: {
			q: "",
			role: "",
			lastSyncStatus: ""
		}
	}), o = A(!1), s = A(""), l = A([]), u = A(0), d = A({}), f = A(/* @__PURE__ */ new Set()), p = null, m = 0;
	function h() {
		m += 1, p?.abort(), p = null;
	}
	let g = kn(i, H, h), _ = C(() => l.value.length > 0 && l.value.every((e) => f.value.has(e.id))), v = C(() => !_.value && l.value.some((e) => f.value.has(e.id)));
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
		return i.filters.q && e.push({
			key: "q",
			label: `关键词：${i.filters.q}`,
			removeLabel: "清除关键词筛选"
		}), i.filters.role && e.push({
			key: "role",
			label: `母号角色：${Se(i.filters.role)}`,
			removeLabel: "清除母号角色筛选"
		}), i.filters.lastSyncStatus && e.push({
			key: "lastSyncStatus",
			label: `同步状态：${Te(i.filters.lastSyncStatus)}`,
			removeLabel: "清除同步状态筛选"
		}), e;
	}), T = C(() => w.value.length > 0);
	function E(e) {
		e === "q" ? L() : (e === "role" ? i.filters.role = "" : e === "lastSyncStatus" && (i.filters.lastSyncStatus = ""), i.page = 1, g.scheduleRead());
	}
	function D() {
		M(), i.filters.q = "", i.filters.role = "", i.filters.lastSyncStatus = "", i.page = 1, g.scheduleRead();
	}
	function O(e) {
		i.filters.q = e, i.page = 1, g.scheduleRead();
	}
	let { searchDraft: k, setSearchDraft: j, resetSearchDraft: M, submitSearch: N, flushPendingSearch: P, compositionStart: F, compositionEnd: I } = An(() => i.filters.q, O);
	function L() {
		M(), i.filters.q && O("");
	}
	function R(e) {
		i.filters.role = e, i.page = 1, n.closeFilters(), g.scheduleRead();
	}
	function z(e) {
		i.filters.lastSyncStatus = e, i.page = 1, n.closeFilters(), g.scheduleRead();
	}
	function B(e) {
		e !== i.page && (n.closeMenu(), g.setPage(e));
	}
	function V(e) {
		e !== i.pageSize && (n.closeMenu(), g.setSize(e));
	}
	async function H(e = {}) {
		if (!g.startRead(e.silent) || !r.value) return;
		p?.abort();
		let a = new AbortController();
		p = a;
		let c = ++m;
		e.silent || (o.value = !0), s.value = "";
		let f = {
			pageSize: i.pageSize,
			filters: { ...i.filters }
		}, h = e.includeFacets ?? !0, _ = () => !a.signal.aborted && c === m;
		try {
			let r = await g.readPage((e) => pe(t.api, {
				...f,
				page: e
			}, h, a.signal), _, {
				silent: e.silent,
				clearRows: () => {
					l.value = [], n.onResult(l.value);
				}
			});
			if (!r || !_()) return;
			let i = r.response;
			l.value = r.outOfRange ? [] : i.items, r.outOfRange && (s.value = On), u.value = i.total, n.onResult(l.value), i.facets && Object.keys(i.facets).length > 0 && (d.value = i.facets);
		} catch (t) {
			if (!_()) return;
			let n = t instanceof Error ? t.message : "加载 Team 工作区列表失败";
			e.silent || (s.value = n);
		} finally {
			p === a && (p = null), c === m && (o.value = !1);
		}
	}
	function U(e) {
		f.value = new Set([...f.value].filter((t) => t !== e)), l.value = l.value.filter((t) => t.id !== e), u.value = Math.max(0, u.value - 1);
	}
	return Qr({
		visible: () => t.visible,
		shouldPoll: () => l.value.some(Ze),
		onPoll: () => H({
			silent: !0,
			includeFacets: !1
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
		searchDraft: k,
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
function Iu(e, t) {
	let n = A(!1), r = A(/* @__PURE__ */ new Set());
	async function i(n) {
		if (r.value.has(n.id)) return;
		let i = new Set(r.value);
		i.add(n.id), r.value = i;
		try {
			let r = await e.api.syncTeam(n.id);
			e.callbacks.notify(r.reused ? `工作区「${ye(n)}」已有进行中的同步任务` : `已启动工作区「${ye(n)}」同步`), await t.fetchList({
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
var Lu = {
	scope: "col",
	class: "ui-col-check"
}, Ru = [
	"checked",
	"indeterminate",
	"disabled"
], zu = { scope: "col" }, Bu = { scope: "col" }, Vu = { class: "list-filter-options" }, Hu = { class: "list-filter-option" }, Uu = ["checked"], Wu = [
	"value",
	"checked",
	"onChange"
], Gu = { key: 0 }, Ku = { class: "list-filter-actions" }, qu = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, Ju = {
	scope: "col",
	title: "远端待接受的邀请数"
}, Yu = { scope: "col" }, Xu = { scope: "col" }, Zu = { scope: "col" }, Qu = { class: "list-filter-options" }, $u = { class: "list-filter-option" }, ed = ["checked"], td = [
	"value",
	"checked",
	"onChange"
], nd = { key: 0 }, rd = { class: "list-filter-actions" }, id = /* @__PURE__ */ n({
	__name: "TeamsListFilters",
	props: {
		filters: {},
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
		return (t, n) => (r(), j("thead", null, [v("tr", null, [
			v("th", Lu, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页工作区",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.empty,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, Ru)]),
			v("th", zu, [n[23] ||= M(" 工作区 ", -1), u(K, {
				label: "工作区",
				onStart: n[1] ||= (e) => a("resize", 1, e),
				onNudge: n[2] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", Bu, [u(H, {
				label: "管理母号",
				active: !!e.filters.role,
				summary: e.filters.role ? S(Se)(e.filters.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[6] ||= (e) => a("filter", e ? "role" : null)
			}, {
				default: i(() => [v("fieldset", Vu, [
					n[25] ||= v("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
					v("label", Hu, [v("input", {
						type: "radio",
						name: "team-role",
						value: "",
						checked: !e.filters.role,
						onChange: n[3] ||= (e) => a("role", "")
					}, null, 40, Uu), n[24] ||= v("span", null, "全部角色", -1)]),
					(r(), j(h, null, s(o, (t) => v("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						v("input", {
							type: "radio",
							name: "team-role",
							value: t.value,
							checked: e.filters.role === t.value,
							onChange: (e) => a("role", t.value)
						}, null, 40, Wu),
						v("span", null, w(t.label), 1),
						l("role", t.value) === null ? f("", !0) : (r(), j("small", Gu, w(l("role", t.value)), 1))
					])), 64))
				]), v("div", Ku, [v("button", {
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
			]), u(K, {
				label: "管理母号",
				onStart: n[7] ||= (e) => a("resize", 2, e),
				onNudge: n[8] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", qu, [n[26] ||= M(" 已确认 ", -1), u(K, {
				label: "已确认成员",
				onStart: n[9] ||= (e) => a("resize", 3, e),
				onNudge: n[10] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", Ju, [n[27] ||= M(" 待接受 ", -1), u(K, {
				label: "待接受邀请",
				onStart: n[11] ||= (e) => a("resize", 4, e),
				onNudge: n[12] ||= (e) => a("nudge", 4, e)
			})]),
			v("th", Yu, [n[28] ||= M(" 处理中 ", -1), u(K, {
				label: "处理中",
				onStart: n[13] ||= (e) => a("resize", 5, e),
				onNudge: n[14] ||= (e) => a("nudge", 5, e)
			})]),
			v("th", Xu, [n[29] ||= M(" 席位 / 上限 ", -1), u(K, {
				label: "席位 / 上限",
				onStart: n[15] ||= (e) => a("resize", 6, e),
				onNudge: n[16] ||= (e) => a("nudge", 6, e)
			})]),
			v("th", Zu, [u(H, {
				label: "最近同步",
				active: !!e.filters.lastSyncStatus,
				summary: e.filters.lastSyncStatus ? S(Te)(e.filters.lastSyncStatus) : "",
				open: e.visible && e.openFilter === "lastSyncStatus",
				"onUpdate:open": n[20] ||= (e) => a("filter", e ? "lastSyncStatus" : null)
			}, {
				default: i(() => [v("fieldset", Qu, [
					n[31] ||= v("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
					v("label", $u, [v("input", {
						type: "radio",
						name: "team-sync",
						value: "",
						checked: !e.filters.lastSyncStatus,
						onChange: n[17] ||= (e) => a("sync-status", "")
					}, null, 40, ed), n[30] ||= v("span", null, "全部同步状态", -1)]),
					(r(), j(h, null, s(c, (t) => v("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						v("input", {
							type: "radio",
							name: "team-sync",
							value: t.value,
							checked: e.filters.lastSyncStatus === t.value,
							onChange: (e) => a("sync-status", t.value)
						}, null, 40, td),
						v("span", null, w(t.label), 1),
						l("lastSyncStatus", t.value) === null ? f("", !0) : (r(), j("small", nd, w(l("lastSyncStatus", t.value)), 1))
					])), 64))
				]), v("div", rd, [v("button", {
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
			]), u(K, {
				label: "最近同步",
				onStart: n[21] ||= (e) => a("resize", 7, e),
				onNudge: n[22] ||= (e) => a("nudge", 7, e)
			})]),
			n[32] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), ad = { class: "ui-col-check" }, od = ["aria-label", "checked"], sd = { "data-label": "工作区" }, cd = { class: "tm-workspace-identity" }, ld = { class: "tm-workspace-copy" }, ud = { class: "tm-workspace-title-row" }, dd = ["title"], fd = { class: "tm-workspace-sub" }, pd = ["title"], md = { class: "tm-workspace-sub" }, hd = ["aria-label"], gd = { "data-label": "管理母号" }, _d = { class: "tm-cell-stack" }, vd = { class: "tm-cell-primary" }, yd = ["title"], bd = { key: 1 }, xd = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, Sd = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Cd = { "data-label": "已确认成员" }, wd = { class: "tm-metric-cell" }, Td = { "data-label": "待接受邀请" }, Ed = { class: "tm-metric-cell" }, Dd = { "data-label": "处理中" }, Od = { class: "tm-metric-cell" }, kd = { "data-label": "席位 / 上限" }, Ad = { class: "tm-cell-stack" }, jd = { class: "tm-cell-primary" }, Md = { class: "tm-cell-sub" }, Nd = { "data-label": "最近同步" }, Pd = { class: "tm-cell-stack" }, Fd = { class: "tm-cell-primary" }, Id = {
	key: 0,
	class: "tm-badge__dot"
}, Ld = { class: "tm-cell-sub tm-tabular" }, Rd = { "data-label": "操作" }, zd = { class: "tm-row-actions" }, Bd = ["disabled"], Vd = ["data-team-more"], Hd = /* @__PURE__ */ n({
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
		return (t, o) => (r(), j("tr", { class: g({ "is-selected": e.selected }) }, [
			v("td", ad, [v("input", {
				type: "checkbox",
				"aria-label": `选择工作区 ${S(ye)(e.team)}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.team.id, t.target.checked)
			}, null, 40, od)]),
			v("td", sd, [v("div", cd, [v("div", {
				class: "tm-workspace-avatar",
				style: O({ "--tm-hue": String(S(Ye)(e.team.workspace_id)) }),
				"aria-hidden": "true"
			}, w(S(Xe)(S(ye)(e.team))), 5), v("div", ld, [
				v("div", ud, [v("button", {
					type: "button",
					class: "tm-workspace-name-btn",
					title: S(ye)(e.team),
					onClick: o[1] ||= (t) => n("open-detail", e.team.id, "members")
				}, w(S(ye)(e.team)), 9, dd)]),
				v("div", fd, [v("span", {
					class: "tm-mono",
					title: e.team.workspace_id
				}, w(e.team.workspace_id), 9, pd)]),
				v("div", md, [v("span", { class: g(["tm-badge", a(S(Oe)(e.team.availability?.status))]) }, w(S(De)(e.team.availability?.status)), 3)]),
				e.team.last_sync_status === "failed" || S(ke)(e.team) ? (r(), j("div", {
					key: 0,
					class: g(["tm-cell-sub tm-availability-reason", { "is-danger": e.team.last_sync_status === "failed" }])
				}, w(e.team.last_sync_status === "failed" ? S(Ae)(e.team) : S(ke)(e.team)), 3)) : f("", !0),
				e.team.latest_sync_task?.task_id ? (r(), j("button", {
					key: 1,
					type: "button",
					class: "tm-link-btn tm-tabular",
					"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
					onClick: o[2] ||= (t) => n("task", e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
				}, " 同步任务 #" + w(e.team.latest_sync_task.task_id), 9, hd)) : f("", !0)
			])])]),
			v("td", gd, [v("div", _d, [v("div", vd, [e.team.manager_account.id ? (r(), j("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn",
				title: e.team.manager_account.email || void 0,
				onClick: o[3] ||= (t) => n("account", e.team.manager_account.id)
			}, w(e.team.manager_account.email || `#${e.team.manager_account.id}`), 9, yd)) : (r(), j("span", bd, w(e.team.manager_account.email || "—"), 1))]), v("div", xd, [v("span", { class: g(["tm-badge", a(S(Ce)(e.team.role))]) }, w(S(Se)(e.team.role)), 3), e.team.manager_account.archived ? (r(), j("span", Sd, "已归档")) : f("", !0)])])]),
			v("td", Cd, [v("div", wd, [v("span", { class: g(["tm-metric-val", { "is-null": e.team.confirmed_member_count === null }]) }, w(S($)(e.team.confirmed_member_count, "待同步")), 3)])]),
			v("td", Td, [v("div", Ed, [v("span", { class: g(["tm-metric-val", { "is-null": e.team.pending_invite_count === null }]) }, w(S($)(e.team.pending_invite_count, "待同步")), 3)])]),
			v("td", Dd, [v("div", Od, [v("span", { class: g(["tm-metric-val", { "is-processing": (e.team.processing_count ?? 0) > 0 }]) }, w(S($)(e.team.processing_count, "—")), 3)])]),
			v("td", kd, [v("div", Ad, [v("div", jd, [v("span", null, w(S(We)(e.team).primary), 1)]), v("div", Md, [v("span", { class: g(["tm-badge", a(S(We)(e.team).tone)]) }, w(S(We)(e.team).secondary), 3)])])]),
			v("td", Nd, [v("div", Pd, [v("div", Fd, [v("span", { class: g(["tm-badge", a(S(Ee)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), j("span", Id)) : f("", !0), M(" " + w(S(Te)(e.team.last_sync_status)), 1)], 2)]), v("div", Ld, w(e.team.last_synced_at ? e.formatDateTime(e.team.last_synced_at) : "暂无成功快照"), 1)])]),
			v("td", Rd, [v("div", zd, [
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
				}, w(e.syncing ? "同步中" : "同步"), 9, Bd),
				u(S(Y), {
					open: e.visible && e.openActionId === e.team.id,
					modal: !1,
					"onUpdate:open": o[12] ||= (t) => n("menu", t ? e.team.id : null)
				}, {
					default: i(() => [u(S(re), { "as-child": "" }, {
						default: i(() => [v("button", {
							type: "button",
							class: "tm-inline-menu-trigger",
							"data-team-more": e.team.id,
							"aria-label": "更多操作"
						}, "···", 8, Vd)]),
						_: 1
					}), u(S(X), null, {
						default: i(() => [u(S(Z), {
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
}), Ud = ["aria-busy"], Wd = /* @__PURE__ */ n({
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = G({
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
		return (t, d) => (r(), j("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "Team 工作区表格，可横向滚动",
			"aria-busy": e.loading,
			onScroll: d[18] ||= (e) => n("close-menu")
		}, [v("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: O({ "--ui-table-width": `${S(o)}px` })
		}, [
			d[19] ||= v("caption", { class: "ui-sr-only" }, "已绑定的 ChatGPT Team 工作区列表", -1),
			v("colgroup", null, [(r(!0), j(h, null, s(S(a), (e, t) => (r(), j("col", {
				key: t,
				style: O({ width: `${e}px` })
			}, null, 4))), 128))]),
			u(id, {
				filters: e.filters,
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
				"filters",
				"facets",
				"visible",
				"open-filter",
				"page-selected",
				"page-indeterminate",
				"empty",
				"onResize",
				"onNudge"
			]),
			v("tbody", null, [(r(!0), j(h, null, s(e.items, (t) => (r(), _(Hd, {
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
			]))), 128)), e.items.length ? f("", !0) : (r(), _(te, {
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
				default: i(() => [!e.loading && !e.error && !e.isFiltered ? (r(), j("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--primary",
					onClick: d[15] ||= (e) => n("open-bind")
				}, " 绑定已有 Team ")) : !e.loading && !e.error && e.isFiltered ? (r(), j("button", {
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
		], 4)], 40, Ud));
	}
}), Gd = ["aria-busy"], Kd = { class: "tm-dialog__head" }, qd = ["disabled"], Jd = {
	key: 0,
	class: "tm-cell-stack"
}, Yd = { class: "tm-field__hint tm-mono" }, Xd = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Zd = { class: "tm-banner__copy" }, Qd = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, $d = { class: "tm-dialog__foot-right" }, ef = ["disabled"], tf = ["disabled"], nf = /* @__PURE__ */ n({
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
		let n = e, i = t, o = A(), s = C(() => n.open && n.visible);
		z(o, () => s.value, () => n.visible);
		let c = A(!1), l = A(""), u = A(!1), d = 0, p = null;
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
		return (t, n) => (r(), j("dialog", {
			ref_key: "dialogRef",
			ref: o,
			class: "tm-dialog",
			"aria-labelledby": "teamDeleteTitle",
			"aria-describedby": "teamDeleteScope",
			"aria-busy": c.value,
			onCancel: x(h, ["prevent"]),
			onClick: _
		}, [v("div", Kd, [n[0] ||= v("div", null, [v("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), v("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: c.value,
			onClick: h
		}, "×", 8, qd)]), v("form", {
			class: "tm-dialog__body",
			onSubmit: x(g, ["prevent"])
		}, [
			e.team ? (r(), j("div", Jd, [v("strong", null, w(S(ye)(e.team)), 1), v("span", Yd, w(e.team.workspace_id), 1)])) : f("", !0),
			n[2] ||= v("div", { class: "tm-banner tm-banner--warning" }, [v("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, "将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。")], -1),
			l.value ? (r(), j("div", Xd, [v("div", Zd, w(l.value), 1)])) : f("", !0),
			v("div", Qd, [n[1] ||= v("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), v("div", $d, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: c.value,
				onClick: h
			}, w(u.value ? "关闭并刷新" : "取消"), 9, ef), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: c.value || !e.team || u.value
			}, w(c.value ? "删除中…" : "确认删除"), 9, tf)])])
		], 32)], 40, Gd));
	}
}), rf = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, af = { class: "ui-list-count" }, of = { key: 0 }, sf = { class: "tm-search-box" }, cf = ["value"], lf = ["disabled"], uf = ["disabled"], df = {
	key: 0,
	class: "ui-list-bulkbar"
}, ff = { class: "ui-list-bulkbar__count" }, pf = /* @__PURE__ */ n({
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
		let o = e, s = a, l = A(null), d = A(null), p = A(null), h = A(null), g = null;
		function _() {
			d.value = null;
		}
		function y(e) {
			e.target instanceof Element && e.target.closest(".tm-list-menu__panel") || _();
		}
		c(() => {
			window.addEventListener("scroll", y, !0), window.addEventListener("resize", _);
		});
		let x = Fu(o, {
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
		}), { query: C, searchDraft: T, loading: E, error: D, items: O, total: k, facets: N, selectedIds: P, pageSelected: F, pageIndeterminate: I, activeFilterChips: L, isFiltered: R, toggleSelectAllPage: z, toggleSelectRow: B, clearSelection: V, removeFilter: H, clearAllFilters: te, clearSearch: G, applyRoleFilter: K, applySyncStatusFilter: q, handlePageChange: J, handleSizeChange: ne, fetchList: Y, submitSearch: X, setSearchDraft: Z, compositionStart: re, compositionEnd: ie } = x, { bulkSyncing: ae, syncingIds: oe, handleSyncOne: se, handleBulkSync: ce } = Iu(o, x);
		function le(e) {
			_(), o.callbacks.openTasksForTeam(e.id, ye(e));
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
			let t = p.value ? ye(p.value) : e;
			x.removeDeleted(e), o.callbacks.notify(`已删除工作区「${t}」的本地管理记录`), await Y();
		}
		return b(() => {
			window.removeEventListener("scroll", y, !0), window.removeEventListener("resize", _);
		}), n({ refresh: (e) => Y({
			silent: e?.silent,
			includeFacets: !e?.silent
		}) }), (t, n) => (r(), j("div", {
			ref_key: "listRootRef",
			ref: h,
			class: "tm-root"
		}, [v("section", rf, [
			u(ee, { filtered: S(R) }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !S(P).size || S(ae),
						onClick: n[5] ||= (e) => void S(ce)()
					}, w(S(ae) ? "同步提交中…" : "同步选中"), 9, lf),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(E),
						onClick: n[6] ||= (e) => void S(Y)()
					}, w(S(E) ? "刷新中…" : "刷新"), 9, uf),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: n[7] ||= (e) => s("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: i(() => [
					v("span", af, [M(" 共 " + w(S(k).toLocaleString()) + " 个工作区 ", 1), S(P).size ? (r(), j("small", of, "已选 " + w(S(P).size) + " 项", 1)) : f("", !0)]),
					v("div", sf, [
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
						}, null, 40, cf),
						S(T) ? (r(), j("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => S(G) && S(G)(...e)
						}, " × ")) : f("", !0)
					]),
					u(U, {
						items: S(L),
						onRemove: S(H)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(P).size ? (r(), j("div", df, [v("span", ff, "已跨页选中 " + w(S(P).size) + " 个工作区", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => S(V) && S(V)(...e)
			}, " 清空选择 ")])) : f("", !0),
			u(Wd, {
				items: S(O),
				filters: S(C).filters,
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
				onRole: S(K),
				onSyncStatus: S(q),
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
			u(W, {
				page: S(C).page,
				size: S(C).pageSize,
				total: S(k),
				busy: S(E),
				label: "Team 工作区列表分页",
				"onUpdate:page": S(J),
				"onUpdate:size": S(ne)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]), u(nf, {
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
function mf(e) {
	return e?.view === "detail" && e.team_id ? {
		tab: "teams",
		view: "detail",
		team_id: F(e.team_id, "Team ID"),
		section: e.section === "invitations" ? "invitations" : "members"
	} : {
		tab: "teams",
		view: "list"
	};
}
function hf(e) {
	let { listRef: n } = e, r = mf(e.initialNavigation), i = A(r.view), a = A(r.team_id ?? null), o = A(r.section ?? "members"), s = A({}), c = C(() => a.value && s.value[a.value] || ""), l = A(0), u = y(null);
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
		let p = mf(r), m = i.value === "list";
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
function gf(e) {
	let { listRef: n, detailRef: r } = e, { view: i, activeTeamId: a, activeDetailTeam: o, joinRequestFilters: s, navigate: c } = e.navigation, l = A(!1), u = A("bind"), d = y(null), f = A(!1), p = y(null), m = A(!1), h = y(null), g = A(!1), _ = y(null), v = y(null), b = A(!1), x = y(null);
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
	function k(e) {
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
	function R(e = {}) {
		l.value = !1, f.value = !1, e.preserveCandidate || (m.value = !1), g.value = !1, b.value = !1;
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
		handleConfirmCandidates: k,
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
var _f = { class: "tm-page-shell" }, vf = /* @__PURE__ */ n({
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
		let n = e, i = A(n.initialVisible), a = A(null), s = A(null), c = hf({
			initialNavigation: n.initialNavigation,
			callbacks: () => n.callbacks,
			listRef: a,
			closeExternalInviteForNavigation: (e) => w.closeExternalInviteForNavigation(e)
		}), { view: l, activeTeamId: d, activeSection: p, joinRequestFilterId: m, activeDetailTeam: h, clearJoinRequestFilter: g, navigationState: v, navigate: y, handleOpenDetail: b, handleBackToList: x, handleUpdateSection: C } = c, w = gf({
			navigation: c,
			listRef: a,
			detailRef: s
		}), { bindModalOpen: T, bindModalMode: E, bindTargetTeam: D, editModalOpen: O, editingTeam: M, candidateModalOpen: N, candidateTeam: P, joinModalOpen: F, joinInitialTeam: I, joinTarget: L, externalInviteModalOpen: R, externalInviteTeam: z, openBindModal: B, handleOpenChangeManager: V, handleOpenEdit: H, handleOpenJoinFromTeam: U, handleOpenExternalInvite: W, openJoinFromAccounts: ee, handleConfirmCandidates: te, handleTeamBound: G, handleManagerUpdated: K, handleOpenExistingTeam: q, handleTeamUpdated: J, handleEditConflict: ne, handleJoinSubmitted: Y, handleExternalInviteSubmitted: X, closeDialogs: Z } = w;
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
		}), (t, n) => (r(), j("div", _f, [
			o(u(pf, {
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
			]), [[k, S(l) === "list"]]),
			S(l) === "detail" && S(d) ? (r(), _(yc, {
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
			u(Cn, {
				open: S(T),
				api: e.api,
				mode: S(E),
				team: S(D),
				visible: i.value,
				onClose: n[2] ||= (e) => T.value = !1,
				onBound: S(G),
				onManagerUpdated: S(K),
				onOpenExistingTeam: S(q),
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
			u(Bc, {
				open: S(O),
				api: e.api,
				team: S(M),
				visible: i.value,
				onClose: n[3] ||= (e) => O.value = !1,
				onUpdated: S(J),
				onConflict: S(ne),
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
			u(Jr, {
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
			u(Pu, {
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
				onTeamUpdated: S(J),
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
			u(Zc, {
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
function yf(e, t) {
	let n = t.api ?? R(), r = T(vf, {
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
export { yf as mountTeams };
