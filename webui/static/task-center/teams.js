import { $ as e, A as t, C as n, F as r, H as i, K as a, L as o, M as s, Q as c, S as l, U as u, Z as d, _ as f, a as p, at as m, c as h, d as g, et as _, f as v, ft as y, g as b, h as x, ht as S, j as C, k as w, l as T, m as E, mt as D, n as O, nt as k, o as A, q as j, s as M, st as N, ut as P, v as F, x as I, y as L } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { a as R, i as z, o as ee, r as B, t as V } from "./teams-DmIVfcJB.js";
import { t as H } from "./useNativeDialog-CEe8I01x.js";
import { t as U } from "./errorLabels-DFP5AAjD.js";
import { n as W } from "./pagination-Zv8HJD-5.js";
import { t as G } from "./useVisibilityGate-DALiip42.js";
import { r as K, t as te } from "./ListFilterSummary-3Ygd-SvC.js";
import { t as ne } from "./ListPagination-tUD_RcyW.js";
import { t as q } from "./ListToolbar-DcggJyU2.js";
import { t as J } from "./MobileListTools-Cp-udG4g.js";
import { n as Y } from "./usePageScroll-LtKp46lw.js";
import { n as X, t as Z } from "./ColumnResizer-CQJ5BWt2.js";
import { t as re } from "./ListResult-jCAlyfG_.js";
import { n as ie } from "./tasks-CZxXcv3L.js";
import { i as ae } from "./taskIds-BlchWwUp.js";
import { a as oe, i as se, n as ce, r as le } from "./ChoiceSurface-qEdZMeq6.js";
// src/features/teams/teamBindingState.ts
var ue = [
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
function de(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function fe(e) {
	return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
}
function pe(e) {
	let t = k(""), n = k(!1), r = k(""), i = k([]), a = k(null), o = k({}), s = k(!1), c = k(""), l = k(null), u = k(!1), d = k(""), f = k(""), p = k(Date.now()), m = k(""), h = k(""), g = k(""), _ = k(!1), v = k(null), y = k(!1), b = { value: 0 }, x = E(() => e.open && e.visible), S = E(() => e.mode === "change_manager"), C = E(() => i.value.find((e) => e.id === a.value) ?? null), w = E(() => u.value || l.value?.status === "queued" || l.value?.status === "running"), T = E(() => {
		if (y.value) return !0;
		if (!l.value || !l.value.expires_at) return !1;
		let e = Date.parse(l.value.expires_at);
		return Number.isFinite(e) && e <= p.value;
	}), D = E(() => l.value?.workspaces.find((e) => e.workspace_id === f.value) ?? null), O = E(() => {
		let e = l.value;
		if (!e) return -1;
		if (e.status === "success" || e.stage === "complete") return ue.length;
		let t = ue.findIndex((t) => t.key === e.stage);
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
function me(e) {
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
async function he(e, t) {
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
function ge({ response: e, rawText: t }) {
	let n = t ? ee(t) : null;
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
			team_memberships: me(t.team_memberships)
		});
	}
	return r;
}
// src/features/teams/useTeamBindingAccounts.ts
function _e(e) {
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
			let r = await he(n.value, e.signal);
			if (!r || e.signal.aborted || c !== e || !t.value) return;
			let i = ge(r);
			a.value = i, !o.value && i.length === 1 && !s(i[0]) && (o.value = i[0].id);
		} catch (t) {
			if (de(t) || e.signal.aborted || c !== e) return;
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
function ve({ page_size: e, facets: t, ...n }) {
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
async function ye(e, t, n, r) {
	let { q: i, role: a, lastSyncStatus: o } = t.filters;
	return ve(await e.list({
		page_size: t.pageSize,
		include_facets: n ? "1" : "0",
		...i ? { q: i } : {},
		...a ? { role: a } : {},
		...o ? { last_sync_status: o } : {},
		page: t.page
	}, r));
}
async function be(e, t, n) {
	return ve(await e.list({
		page: t.page,
		page_size: t.pageSize,
		include_facets: "0"
	}, n));
}
// src/features/teams/useTeamManagerAssociations.ts
function xe(e, t) {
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
				let i = await be(e.api, {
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
function Se(e) {
	return e.membership_state === "joined" && !!e.remote_user_id;
}
function Ce(e, t) {
	return e.membership_state === "left" ? "成员已退出，可在任务中心查看结果或重试" : e.membership_state === "joined" ? e.account ? t && e.account.id === t ? "请先更换管理母号，再退出当前管理母号" : e.remote_user_id ? "" : "缺少远端用户标识，请先同步核验" : "外部账号未关联本地账号，无法执行退出" : "成员关系待确认，请先同步核验";
}
function we(e, t, n, r) {
	return e.membership_state === "left" ? "成员已移出，可在任务中心查看结果" : e.membership_state === "joined" ? t && e.account?.id === t || r && e.email?.trim().toLowerCase() === r.trim().toLowerCase() ? "请先更换管理母号，再移出当前管理母号" : e.remote_user_id ? n === "admin" && e.role !== "member" ? "管理母号为管理员，只能移出普通成员" : n && !["owner", "admin"].includes(n) ? "管理母号权限待核验，请先重新核验权限" : "" : "缺少远端用户标识，请先同步核验" : "成员关系待确认，请先同步核验";
}
// src/features/teams/statusReasonLabels.ts
var Te = Object.freeze({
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
	return Te[n] || (n ? U({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function Ee(e) {
	return {
		available: "工作区可用",
		deactivated: "工作区已停用",
		unavailable: "工作区不可用",
		unknown: "可用性待核验"
	}[e || "unknown"] || "可用性待核验";
}
function De(e) {
	return e === "available" ? "success" : e === "deactivated" ? "danger" : e === "unavailable" ? "warning" : "neutral";
}
function Oe(e) {
	let t = e.availability;
	return t?.message?.trim() || (t?.reason_code ? Q(t.reason_code) : "");
}
function ke(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? Q(t.code) : "") || Oe(e) || "同步任务未返回失败原因，请查看最近同步任务";
}
// src/features/teams/invitationPresentation.ts
var Ae = Object.freeze({
	joined: "已加入",
	left: "已退出",
	unconfirmed: "待确认"
});
function je(e) {
	return Ae[e || "unconfirmed"] || "待确认";
}
function Me(e) {
	return e === "joined" ? "success" : e === "left" ? "danger" : "warning";
}
var Ne = Object.freeze({
	not_sent: "未发邀请",
	pending: "待接受邀请",
	accepted: "邀请已接受",
	revoked: "邀请已撤回",
	expired: "邀请已过期",
	unconfirmed: "邀请待确认"
});
function Pe(e) {
	return Ne[e || "unconfirmed"] || "邀请待确认";
}
var Fe = Object.freeze({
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
}), Ie = /* @__PURE__ */ new Set([
	"queued",
	"running",
	"waiting",
	"cancelling",
	"settling",
	"stopping"
]);
function Le(e) {
	return Fe[e || "none"] || "状态待核对";
}
function Re(e) {
	return e === "success" ? "success" : Ie.has(e || "") ? "active" : e === "failed" || e === "deactivated" ? "danger" : e === "partial_success" || e === "interrupted" || e === "unsupported" ? "warning" : "neutral";
}
var ze = Object.freeze({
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
function Be(e) {
	return e ? ze[e] || e : "尚无活跃阶段";
}
function Ve(e) {
	return {
		primary: Pe(e.invitation_state),
		secondary: `成员：${je(e.membership_state)}`,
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
		}[t.status] : void 0) || Le(t.status),
		secondary: [Be(t.stage), t.waiting_reason_code ? Q(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: Re(t.status)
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
	} : Ie.has(t.status) ? {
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
// src/features/teams/statusLabels.ts
function Ge(e) {
	return e.display_name || e.name || e.workspace_id;
}
function Ke(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var qe = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function $(e) {
	return qe[e] || "待核验";
}
function Je(e) {
	return e === "owner" ? "active" : e === "admin" ? "success" : e === "unknown" ? "warning" : "neutral";
}
var Ye = Object.freeze({
	never: "未同步",
	queued: "排队同步",
	running: "同步中",
	success: "已同步",
	partial_success: "部分同步",
	failed: "同步失败",
	interrupted: "同步中断"
});
function Xe(e) {
	return Ye[e || "never"] || "待同步";
}
function Ze(e) {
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
var Qe = Object.freeze({
	purchased_seats: "已购席位",
	planned_member_limit: "本地计划上限",
	unavailable: "席位待确认"
});
function $e(e) {
	return Qe[e || "unavailable"] || "席位待确认";
}
function et(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function tt(e) {
	let t = Ke(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function nt(e) {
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
function rt(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function it(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/useTeamBindingProbe.ts
function at(e, t) {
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
			if (de(e) || r.signal.aborted) return;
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
			if (de(e) || u.signal.aborted) return;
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
function ot(e, t, n) {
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
				if (e instanceof R) {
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
function st(e, t) {
	let n = pe(e), { searchQuery: r, accountsLoading: i, accountsError: a, accounts: o, selectedAccountId: s, probe: c, probeError: l, selectedWorkspaceId: d, displayNameInput: f, plannedLimitInput: p, formError: m, conflictExistingTeamId: h, forceProbeExpired: g, nowMs: _, submitting: v, dialogSession: y, isActiveDialog: b } = n, x = _e(n), { abortSearch: S, fetchAccounts: w, clearSearchTimer: T, hasSearchController: E } = x, { abortManagerAssociations: D, fetchManagerAssociations: O, resetManagerAssociations: k } = xe(e, n), A = at(e, n), { abortProbePolling: j, clearProbeTimers: M, resumeProbe: N } = A, { submit: P } = ot(e, n, t);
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
var ct = { class: "tm-field" }, lt = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, ut = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, dt = ["disabled"], ft = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, pt = { class: "tm-banner__copy" }, mt = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, ht = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, gt = { class: "tm-banner__copy" }, _t = ["aria-busy"], vt = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, yt = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, bt = ["onClick"], xt = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, St = [
	"checked",
	"aria-label",
	"onChange"
], Ct = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, wt = { class: "tm-cell-primary" }, Tt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Et = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Dt = { class: "tm-badge tm-badge--neutral" }, Ot = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, kt = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, At = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, jt = ["disabled", "onClick"], Mt = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, Nt = { class: "tm-field__hint" }, Pt = ["disabled"], Ft = /* @__PURE__ */ n({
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
		return (t, n) => (r(), F("section", ct, [
			x("div", lt, [n[8] ||= x("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), x("div", ut, [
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
				}, null, 40, dt), [[A, a.value]]),
				a.value ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-search-box__clear",
					"aria-label": "清空搜索",
					onClick: n[3] ||= (e) => i("clearSearch")
				}, " × ")) : f("", !0)
			])]),
			e.accountsError ? (r(), F("div", ft, [x("div", pt, S(e.accountsError), 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[4] ||= (e) => i("fetchAccounts")
			}, "重试")])) : f("", !0),
			e.managerAssociationsLoading ? (r(), F("div", mt, " 正在读取本地管理母号关联… ")) : f("", !0),
			e.managerAssociationsError ? (r(), F("div", ht, [x("div", gt, " 读取本地管理母号关联失败：" + S(e.managerAssociationsError) + "，暂未取得完整关联。 ", 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[5] ||= (e) => i("fetchManagerAssociations")
			}, " 重试关联读取 ")])) : f("", !0),
			x("div", {
				class: "tm-candidate-list",
				style: { "max-height": "210px" },
				"aria-busy": e.accountsLoading
			}, [e.accountsLoading && !e.accounts.length ? (r(), F("div", vt, " 正在搜索本地账号… ")) : e.accounts.length ? f("", !0) : (r(), F("div", yt, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (r(!0), F(g, null, o(e.accounts, (t) => (r(), F("div", {
				key: t.id,
				class: y(["tm-candidate-row", { "is-selected": e.selectedAccountId === t.id }]),
				style: { cursor: "pointer" },
				onClick: (e) => i("selectAccount", t.id)
			}, [x("div", xt, [x("input", {
				type: "radio",
				name: "tm_bind_manager_account",
				checked: e.selectedAccountId === t.id,
				"aria-label": `选择母号 ${t.email}`,
				onChange: (e) => i("selectAccount", t.id)
			}, null, 40, St), x("div", Ct, [
				x("div", wt, [
					x("span", null, S(t.email), 1),
					x("span", Tt, "#" + S(t.id), 1),
					t.archived ? (r(), F("span", Et, "已归档")) : f("", !0),
					x("span", Dt, S(t.account_status), 1),
					e.isCurrentManager(t) ? (r(), F("span", Ot, "当前母号")) : f("", !0)
				]),
				e.localManagerTeamsByAccountId[t.id]?.length ? (r(), F("div", kt, [n[9] ||= x("span", null, "本地管理母号：", -1), (r(!0), F(g, null, o(e.localManagerTeamsByAccountId[t.id], (e) => (r(), F("span", {
					key: e.id,
					class: "acc-team-pill"
				}, S(e.display_name || e.name || e.workspace_id), 1))), 128))])) : f("", !0),
				t.team_memberships.length ? (r(), F("div", At, [n[10] ||= x("span", null, "已关联 Team：", -1), (r(!0), F(g, null, o(t.team_memberships, (t) => (r(), F("span", {
					key: `${t.team_id}:${t.workspace_id}`,
					class: "acc-team-pill"
				}, S(t.display_name || t.name || `Team #${t.team_id}`) + " · " + S(e.teamRoleLabel(t.role)), 1))), 128))])) : f("", !0)
			])]), x("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: T((e) => i("startProbe", t.id), ["stop"])
			}, S(e.isProbeRunning && e.selectedAccountId === t.id ? "探测中…" : "探测并核验工作区"), 9, jt)], 10, bt))), 128))], 8, _t),
			e.selectedAccount ? (r(), F("div", Mt, [x("span", Nt, [
				n[11] ||= I(" 已选账号：", -1),
				x("strong", null, S(e.selectedAccount.email), 1),
				I("（#" + S(e.selectedAccount.id) + "） ", 1)
			]), x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: n[6] ||= (e) => i("startProbe")
			}, S(e.isProbeRunning ? "正在探测工作区…" : "探测并核验工作区"), 9, Pt)])) : f("", !0)
		]));
	}
}), It = {
	key: 0,
	class: "tm-field"
}, Lt = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, Rt = { class: "tm-probe-step__dot" }, zt = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Bt = { class: "tm-banner__copy" }, Vt = ["disabled"], Ht = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Ut = ["disabled"], Wt = /* @__PURE__ */ n({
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
		return (t, i) => (r(), F(g, null, [e.probe || e.probeLoading || e.probeError ? (r(), F("section", It, [
			i[2] ||= x("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
			x("div", Lt, [(r(!0), F(g, null, o(e.probeStageSteps, (t, n) => (r(), F("div", {
				key: t.key,
				class: y(["tm-probe-step", e.stepClass(n)])
			}, [x("span", Rt, S(e.stepClass(n)["is-done"] ? "✓" : n + 1), 1), x("span", null, S(t.label), 1)], 2))), 128))]),
			e.probeError ? (r(), F("div", zt, [x("div", Bt, [x("span", null, S(e.probeError), 1)]), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
				onClick: i[0] ||= (e) => n("startProbe")
			}, " 重新探测 ", 8, Vt)])) : f("", !0)
		])) : f("", !0), e.probe && e.probe.status === "success" && e.isProbeExpired ? (r(), F("div", Ht, [i[3] ||= x("div", { class: "tm-banner__copy" }, [x("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), x("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
			onClick: i[1] ||= (e) => n("startProbe")
		}, " 重新探测 ", 8, Ut)])) : f("", !0)], 64));
	}
}), Gt = {
	key: 0,
	class: "tm-field"
}, Kt = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, qt = { class: "tm-field__hint" }, Jt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Yt = {
	key: 1,
	class: "tm-workspace-list"
}, Xt = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], Zt = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, Qt = [
	"checked",
	"disabled",
	"onChange"
], $t = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, en = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, tn = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, nn = { class: "tm-plan-tag" }, rn = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, an = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, on = /* @__PURE__ */ n({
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
		return (t, i) => e.probe && e.probe.status === "success" ? (r(), F("section", Gt, [x("div", Kt, [i[0] ||= x("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), x("span", qt, " 核验账号：" + S(e.probe.manager_account.email || `#${e.probe.manager_account.id}`), 1)]), e.probe.workspaces.length ? (r(), F("div", Yt, [(r(!0), F(g, null, o(e.probe.workspaces, (t) => (r(), F("div", {
			key: t.workspace_id,
			class: y(["tm-workspace-option", {
				"is-selected": e.selectedWorkspaceId === t.workspace_id,
				"is-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired
			}]),
			role: "radio",
			"aria-checked": e.selectedWorkspaceId === t.workspace_id,
			"aria-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired,
			onClick: (e) => n("selectWorkspace", t)
		}, [x("div", Zt, [x("input", {
			type: "radio",
			name: "tm_probe_workspace",
			checked: e.selectedWorkspaceId === t.workspace_id,
			disabled: !e.isWorkspaceSelectable(t) || e.isProbeExpired || e.submitting,
			style: { "margin-top": "3px" },
			onChange: (e) => n("selectWorkspace", t)
		}, null, 40, Qt), x("div", $t, [
			x("div", en, [
				x("span", null, S(t.name || t.workspace_id), 1),
				x("span", tn, S(t.workspace_id), 1),
				x("span", nn, S(t.workspace_type === "team" ? "Team" : t.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
				x("span", { class: y(["tm-badge", `tm-badge--${e.teamRoleTone(t.role)}`]) }, S(e.teamRoleLabel(t.role)), 3),
				x("span", { class: y(["tm-badge", t.can_manage === !0 ? "tm-badge--success" : t.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, S(t.can_manage === !0 ? "可管理" : t.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
			]),
			x("div", rn, [x("span", null, S(e.formatWorkspaceSeats(t.purchased_seats)), 1)]),
			e.isWorkspaceSelectable(t) ? f("", !0) : (r(), F("div", an, " 不可选原因：" + S(e.workspaceDisabledReason(t)), 1))
		])])], 10, Xt))), 128))])) : (r(), F("div", Jt, [...i[1] ||= [x("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : f("", !0);
	}
}), sn = {
	key: 0,
	class: "tm-field"
}, cn = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, ln = { class: "tm-form-grid" }, un = { class: "tm-field" }, dn = ["placeholder", "disabled"], fn = { class: "tm-field" }, pn = ["disabled"], mn = /* @__PURE__ */ n({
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
		return (t, n) => !e.isChangeManager && e.probe && e.probe.status === "success" && e.selectedWorkspace ? (r(), F("section", sn, [
			n[7] ||= x("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
			e.selectedWorkspace.purchased_seats === null ? (r(), F("div", cn, [...n[2] ||= [x("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : f("", !0),
			x("div", ln, [x("label", un, [
				n[3] ||= x("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
				j(x("input", {
					"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.selectedWorkspace.name || "留空则使用远端工作区名称",
					disabled: e.submitting
				}, null, 8, dn), [[A, a.value]]),
				n[4] ||= x("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
			]), x("label", fn, [
				n[5] ||= x("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				j(x("input", {
					"onUpdate:modelValue": n[1] ||= (e) => o.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "正整数（含母号），留空不设上限",
					disabled: e.submitting
				}, null, 8, pn), [[A, o.value]]),
				n[6] ||= x("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
			])])
		])) : f("", !0);
	}
}), hn = ["aria-busy"], gn = { class: "tm-dialog__head" }, _n = { class: "tm-dialog__kicker" }, vn = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, yn = { class: "tm-dialog__desc" }, bn = { class: "tm-mono" }, xn = ["disabled"], Sn = { class: "tm-dialog__body" }, Cn = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, wn = { class: "tm-banner__copy" }, Tn = { class: "tm-dialog__foot" }, En = { class: "tm-field__hint" }, Dn = { class: "tm-dialog__foot-right" }, On = ["disabled"], kn = ["disabled"], An = /* @__PURE__ */ n({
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
		H(a, () => n.open && n.visible, () => n.visible);
		let { searchQuery: o, accountsLoading: s, accountsError: u, accounts: d, selectedAccountId: p, localManagerTeamsByAccountId: m, managerAssociationsLoading: h, managerAssociationsError: _, probe: v, probeLoading: y, probeError: b, selectedWorkspaceId: C, displayNameInput: w, plannedLimitInput: E, formError: D, submitting: O, conflictExistingTeamId: A, isChangeManager: j, selectedAccount: M, isProbeRunning: N, isProbeExpired: L, selectedWorkspace: R, canSubmit: z, isCurrentManager: ee, isWorkspaceSelectable: B, workspaceDisabledReason: V, stepClass: U, fetchAccounts: W, scheduleSearch: G, clearSearch: K, fetchManagerAssociations: te, selectAccount: ne, startProbe: q, selectWorkspace: J, submit: Y, requestClose: X } = st(n, i);
		function Z(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && X();
		}
		return (t, n) => (r(), F("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": P(O) || P(N),
			onCancel: n[8] ||= T((...e) => P(X) && P(X)(...e), ["prevent"]),
			onClick: Z
		}, [
			x("div", gn, [x("div", null, [
				x("p", _n, S(P(j) ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				x("h3", vn, S(P(j) ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				x("p", yn, [P(j) && e.team ? (r(), F(g, { key: 0 }, [
					n[9] ||= I(" 目标工作区：", -1),
					x("strong", null, S(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[10] ||= I(" （", -1),
					x("span", bn, S(e.team.workspace_id), 1),
					n[11] ||= I("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (r(), F(g, { key: 1 }, [I(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), x("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: P(O),
				onClick: n[0] ||= (...e) => P(X) && P(X)(...e)
			}, " × ", 8, xn)]),
			x("div", Sn, [
				l(Ft, {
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
					"is-current-manager": P(ee),
					"team-role-label": P($),
					onScheduleSearch: P(G),
					onFetchAccounts: P(W),
					onClearSearch: P(K),
					onFetchManagerAssociations: P(te),
					onSelectAccount: P(ne),
					onStartProbe: P(q)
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
				l(Wt, {
					probe: P(v),
					"probe-loading": P(y),
					"probe-error": P(b),
					"probe-stage-steps": P(ue),
					"step-class": P(U),
					"selected-account-id": P(p),
					"is-probe-running": P(N),
					submitting: P(O),
					"is-probe-expired": P(L),
					onStartProbe: n[2] ||= (e) => P(q)()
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
				l(on, {
					probe: P(v),
					"selected-workspace-id": P(C),
					"is-probe-expired": P(L),
					submitting: P(O),
					"is-workspace-selectable": P(B),
					"format-workspace-seats": P(fe),
					"workspace-disabled-reason": P(V),
					"team-role-label": P($),
					"team-role-tone": P(Je),
					onSelectWorkspace: P(J)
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
				l(mn, {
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
				P(D) ? (r(), F("div", Cn, [x("div", wn, S(P(D)), 1), P(A) ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: n[5] ||= (e) => i("openExistingTeam", P(A))
				}, " 打开已绑定 Team ")) : f("", !0)])) : f("", !0)
			]),
			x("div", Tn, [x("span", En, [P(j) ? (r(), F(g, { key: 0 }, [I(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (r(), F(g, { key: 1 }, [I(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), x("div", Dn, [x("button", {
				type: "button",
				class: "tm-btn",
				disabled: P(O),
				onClick: n[6] ||= (...e) => P(X) && P(X)(...e)
			}, "取消", 8, On), x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !P(z),
				onClick: n[7] ||= (...e) => P(Y) && P(Y)(...e)
			}, S(P(O) ? "提交中…" : P(j) ? "确认更换母号" : "确认绑定工作区"), 9, kn)])])
		], 40, hn));
	}
});
// src/api/teams/candidateRead.ts
function jn(e, t, n, r) {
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
function Mn(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function Nn(e) {
	return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? Q(e.reason_code) : Pn(e.category).label;
}
function Pn(e) {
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
function Fn(n, r, i) {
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
		let s = W(o.total, a);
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
		let l = W(c.total, a), u = s > l;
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
var In = "列表结果已变化，请刷新后重试。", Ln = Fn;
// src/features/teams/useTeamSearch.ts
function Rn(e, t, n = 250) {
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
var zn = 20;
function Bn() {
	return {
		q: "",
		scopeUnassignedOnly: !0,
		includeArchived: !1,
		hasAccessToken: !1,
		hasPassword: !1,
		totpEnabled: !1
	};
}
function Vn(e, t) {
	let n = _({
		page: 1,
		pageSize: zn,
		filters: Bn()
	}), { page: r } = N(n), { scopeUnassignedOnly: i, includeArchived: a, hasAccessToken: o, hasPassword: s, totpEnabled: c } = N(n.filters), l = k(0), u = k(!1), d = k(""), f = k([]), p = E(() => W(l.value, n.pageSize)), m = null, h = Ln(n, S, v), g = Rn(() => n.filters.q, w, 260);
	function v() {
		m?.abort(), m = null;
	}
	function y() {
		h.cancel(), v(), u.value = !1;
	}
	function b() {
		y(), g.resetSearchDraft(), n.page = 1, Object.assign(n.filters, Bn()), l.value = 0, f.value = [], d.value = "";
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
			let t = await h.readPage((t) => jn(e.api, r, {
				...a,
				page: t
			}, i.signal), o, { clearRows: () => {
				f.value = [];
			} });
			if (!t || !o()) return;
			f.value = t.outOfRange ? [] : t.response.items, l.value = t.response.total, t.outOfRange && (d.value = In);
		} catch (e) {
			if (!o() || Mn(e)) return;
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
function Hn(e) {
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
function Un(e, t, n, r) {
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
				reason: Nn(t)
			}) : (n(t.account.id, t.account.email), a++);
			c.value = o.length || s.length || l.length ? {
				matchedIneligible: o,
				notFound: s,
				ambiguous: l
			} : null, a > 0 ? r(`已解析并勾选 ${a} 个可选账号`) : c.value || r("没有可勾选的账号");
		} catch (e) {
			if (!f() || Mn(e)) return;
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
var Wn = G, Gn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, Kn = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, qn = ["value"], Jn = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, Yn = /* @__PURE__ */ n({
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
		return (t, n) => (r(), F(g, null, [x("div", Gn, [x("div", Kn, [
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
			}, null, 40, qn),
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
		}, S(u.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]), x("div", Jn, [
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
}), Xn = { style: {
	padding: "12px 14px",
	border: "1px solid var(--ui-color-border)",
	"border-radius": "9px",
	background: "var(--ui-color-surface-subtle)",
	display: "grid",
	gap: "10px"
} }, Zn = { class: "tm-field" }, Qn = ["disabled"], $n = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, er = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, tr = {
	key: 1,
	class: "tm-field__hint"
}, nr = ["disabled"], rr = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, ir = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, ar = { key: 0 }, or = { key: 1 }, sr = { key: 2 }, cr = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, lr = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, ur = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, dr = { class: "tm-mono" }, fr = [
	"checked",
	"disabled",
	"onChange"
], pr = { class: "tm-mono" }, mr = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, hr = {
	key: 1,
	class: "tm-field__hint"
}, gr = /* @__PURE__ */ n({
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
		return (t, n) => (r(), F("section", Xn, [
			x("div", Zn, [n[2] ||= x("div", { style: {
				display: "flex",
				"align-items": "center",
				"justify-content": "space-between",
				gap: "8px"
			} }, [x("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), x("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), j(x("textarea", {
				"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
				rows: "3",
				placeholder: "例如：\nuser-a@example.com\n1024, 1025",
				disabled: e.resolving
			}, null, 8, Qn), [[A, a.value]])]),
			x("div", $n, [e.resolveError ? (r(), F("span", er, S(e.resolveError), 1)) : (r(), F("span", tr, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), x("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.resolving,
				onClick: n[1] ||= (e) => i("resolve")
			}, S(e.resolving ? "解析中…" : "解析并勾选"), 9, nr)]),
			e.resolveSummary ? (r(), F("div", rr, [
				x("div", ir, [
					e.resolveSummary.matchedIneligible.length ? (r(), F("span", ar, [
						n[3] ||= I(" 不可选跳过：", -1),
						x("strong", null, S(e.resolveSummary.matchedIneligible.length), 1),
						n[4] ||= I(" 个 ", -1)
					])) : f("", !0),
					e.resolveSummary.notFound.length ? (r(), F("span", or, [
						n[5] ||= I(" 未找到：", -1),
						x("strong", null, S(e.resolveSummary.notFound.length), 1),
						n[6] ||= I(" 项 ", -1)
					])) : f("", !0),
					e.resolveSummary.ambiguous.length ? (r(), F("span", sr, [
						n[7] ||= I(" 同名冲突：", -1),
						x("strong", null, S(e.resolveSummary.ambiguous.length), 1),
						n[8] ||= I(" 项 ", -1)
					])) : f("", !0)
				]),
				e.resolveSummary.matchedIneligible.length ? (r(), F("div", cr, [n[9] ||= x("strong", null, "不可选明细：", -1), (r(!0), F(g, null, o(e.resolveSummary.matchedIneligible, (e) => (r(), F("div", { key: `skip:${e.account_id}` }, S(e.email) + " (#" + S(e.account_id) + ") — " + S(e.reason), 1))), 128))])) : f("", !0),
				e.resolveSummary.notFound.length ? (r(), F("div", lr, " 未找到项：" + S(e.resolveSummary.notFound.join("、")), 1)) : f("", !0),
				e.resolveSummary.ambiguous.length ? (r(), F("div", ur, [n[11] ||= x("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (r(!0), F(g, null, o(e.resolveSummary.ambiguous, (t) => (r(), F("div", {
					key: t.input,
					style: {
						padding: "8px 10px",
						border: "1px solid var(--ui-color-border)",
						"border-radius": "7px",
						background: "var(--ui-color-surface)",
						display: "grid",
						gap: "5px"
					}
				}, [x("div", null, [n[10] ||= I(" 输入项：", -1), x("span", dr, S(t.input), 1)]), (r(!0), F(g, null, o(t.candidates, (t) => (r(), F("label", {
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
					}, null, 40, fr),
					x("span", null, S(t.account.email), 1),
					x("span", pr, "#" + S(t.account.id), 1),
					t.account.archived ? (r(), F("span", mr, "已归档")) : f("", !0),
					x("span", { class: y(["tm-badge", `tm-badge--${P(Pn)(t.category).tone}`]) }, S(P(Pn)(t.category).label), 3),
					t.disabled && t.reason_code ? (r(), F("span", hr, S(P(Nn)(t)), 1)) : f("", !0)
				]))), 128))]))), 128))])) : f("", !0)
			])) : f("", !0)
		]));
	}
}), _r = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, vr = { class: "tm-banner__copy" }, yr = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, br = ["disabled"], xr = { class: "tm-field__hint tm-tabular" }, Sr = ["aria-busy"], Cr = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, wr = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Tr = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Er = [
	"checked",
	"disabled",
	"onChange"
], Dr = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, Or = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, kr = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Ar = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, jr = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, Mr = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Nr = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, Pr = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, Fr = {
	key: 0,
	class: "tm-cell-sub"
}, Ir = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, Lr = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, Rr = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, zr = ["disabled"], Br = { class: "tm-field__hint tm-tabular" }, Vr = ["disabled"], Hr = /* @__PURE__ */ n({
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
			e.loadError ? (r(), F("div", _r, [x("div", vr, S(e.loadError), 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[0] ||= (e) => n("retry")
			}, "重试")])) : f("", !0),
			x("div", yr, [x("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !e.selectableOnPage.length,
				onClick: i[1] ||= (e) => n("toggleSelectAllPage")
			}, S(e.allPageSelectableChecked ? "取消勾选本页可选" : `全选本页可选 (${e.selectableOnPage.length})`), 9, br), x("span", xr, " 共 " + S(e.total) + " 条候选 · 第 " + S(e.page) + " / " + S(e.totalPages) + " 页 ", 1)]),
			x("div", {
				class: "tm-candidate-list",
				"aria-busy": e.loading
			}, [e.loading && !e.items.length ? (r(), F("div", Cr, " 正在加载候选账号… ")) : e.items.length ? f("", !0) : (r(), F("div", wr, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (r(!0), F(g, null, o(e.items, (t) => (r(), F("label", {
				key: t.account.id,
				class: y(["tm-candidate-row", { "is-disabled": t.disabled }])
			}, [x("div", Tr, [x("input", {
				type: "checkbox",
				checked: e.selectedSet.has(t.account.id),
				disabled: t.disabled,
				onChange: (e) => n("toggleCandidate", t.account.id, t.account.email, !t.disabled)
			}, null, 40, Er), x("div", Dr, [x("div", Or, [
				x("span", null, S(t.account.email), 1),
				x("span", kr, "#" + S(t.account.id), 1),
				t.account.archived ? (r(), F("span", Ar, "已归档")) : f("", !0),
				t.has_access_token ? (r(), F("span", jr, "Token")) : f("", !0),
				t.has_password ? (r(), F("span", Mr, "密码")) : f("", !0),
				t.totp_enabled ? (r(), F("span", Nr, "2FA")) : f("", !0),
				t.email_status === "invalid" ? (r(), F("span", Pr, "邮箱失效")) : f("", !0)
			]), t.disabled || t.other_teams.length ? (r(), F("div", Fr, S(P(Nn)(t)), 1)) : f("", !0)])]), x("div", Ir, [t.category === "another_team" && t.other_teams.length ? (r(), F("span", Lr, S(t.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : f("", !0), x("span", { class: y(["tm-badge", `tm-badge--${P(Pn)(t.category).tone}`]) }, S(P(Pn)(t.category).label), 3)])], 2))), 128))], 8, Sr),
			e.totalPages > 1 ? (r(), F("div", Rr, [
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page <= 1 || e.loading,
					onClick: i[2] ||= (t) => n("goPage", e.page - 1)
				}, " 上一页 ", 8, zr),
				x("span", Br, S(e.page) + " / " + S(e.totalPages), 1),
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page >= e.totalPages || e.loading,
					onClick: i[3] ||= (t) => n("goPage", e.page + 1)
				}, " 下一页 ", 8, Vr)
			])) : f("", !0)
		], 64));
	}
}), Ur = ["aria-busy"], Wr = { class: "tm-dialog__head" }, Gr = { class: "tm-dialog__desc" }, Kr = { class: "tm-mono" }, qr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, Jr = ["disabled"], Yr = { class: "tm-dialog__body" }, Xr = { class: "tm-dialog__foot" }, Zr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, Qr = { class: "tm-tabular" }, $r = ["disabled"], ei = { class: "tm-dialog__foot-right" }, ti = ["disabled"], ni = /* @__PURE__ */ n({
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
		let n = e, i = t, a = k(), o = Wn(() => n.open && n.visible);
		H(a, () => o.value, () => n.visible);
		let s = Vn(n, o), { searchDraft: d, scopeUnassignedOnly: p, filterHasToken: m, filterHasPassword: h, filterTotpEnabled: _, filterIncludeArchived: v, page: y, total: w, loading: E, loadError: D, items: O, totalPages: A, fetchCandidates: j, applyFilters: M, clearSearch: N, goPage: L, setSearchDraft: R, submitSearch: z, compositionStart: ee, compositionEnd: B } = s, V = Hn(O), { selectedIds: U, expectedEmails: W, selectedSet: G, selectableOnPage: K, allPageSelectableChecked: te, clearSelection: ne, toggleCandidate: q, toggleSelectAllPage: J } = V, Y = Un(n, o, V.addSelection, (e) => i("notify", e)), { showPastePanel: X, pasteText: Z, resolving: re, resolveError: ie, resolveSummary: ae, resolvePastedValues: oe } = Y;
		function se() {
			s.abortCandidates(), Y.abortResolve();
		}
		function ce() {
			s.resetCandidates(), Y.resetResolve(), ne();
		}
		function le() {
			n.team && i("openAdvancedInAccounts", {
				team_id: n.team.id,
				effective_name: n.team.display_name || n.team.name || n.team.workspace_id
			});
		}
		function ue() {
			U.value.length && i("confirmCandidates", {
				accountIds: [...U.value],
				expectedEmails: { ...W }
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
		}, { immediate: !0 }), C(() => {
			se();
		}), (t, n) => (r(), F("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": P(E) || P(re),
			onCancel: T(de, ["prevent"]),
			onClick: fe
		}, [
			x("div", Wr, [x("div", null, [
				n[11] ||= x("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				n[12] ||= x("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, "选择待加入账号", -1),
				x("p", Gr, [e.team ? (r(), F(g, { key: 0 }, [
					n[8] ||= I(" 目标 Team：", -1),
					x("strong", null, S(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[9] ||= I(" （", -1),
					x("span", Kr, S(e.team.workspace_id), 1),
					n[10] ||= I("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : f("", !0)])
			]), x("div", qr, [x("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: le
			}, " 去账号页高级筛选选人 → ", 8, Jr), x("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: de
			}, " × ")])]),
			x("div", Yr, [
				l(Yn, {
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
					"show-paste-panel": P(X),
					"onUpdate:showPastePanel": n[5] ||= (e) => c(X) ? X.value = e : null,
					onSearchInput: P(R),
					onSubmitSearch: P(z),
					onCompositionStart: P(ee),
					onCompositionEnd: P(B),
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
				P(X) ? (r(), b(gr, {
					key: 0,
					"paste-text": P(Z),
					"onUpdate:pasteText": n[6] ||= (e) => c(Z) ? Z.value = e : null,
					resolving: P(re),
					"resolve-error": P(ie),
					"resolve-summary": P(ae),
					"selected-set": P(G),
					onResolve: P(oe),
					onToggleCandidate: P(q)
				}, null, 8, [
					"paste-text",
					"resolving",
					"resolve-error",
					"resolve-summary",
					"selected-set",
					"onResolve",
					"onToggleCandidate"
				])) : f("", !0),
				l(Hr, {
					items: P(O),
					loading: P(E),
					"load-error": P(D),
					page: P(y),
					total: P(w),
					"total-pages": P(A),
					"selected-set": P(G),
					"selectable-on-page": P(K),
					"all-page-selectable-checked": P(te),
					onRetry: P(j),
					onToggleCandidate: P(q),
					onToggleSelectAllPage: P(J),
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
			x("div", Xr, [x("div", Zr, [x("strong", Qr, "已选 " + S(P(U).length) + " 个候选账号", 1), x("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !P(U).length,
				onClick: n[7] ||= (...e) => P(ne) && P(ne)(...e)
			}, " 清空已选 ", 8, $r)]), x("div", ei, [x("button", {
				type: "button",
				class: "tm-btn",
				onClick: de
			}, "取消"), x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !P(U).length,
				onClick: ue
			}, " 下一步：本地预览与席位核对 ", 8, ti)])])
		], 40, Ur));
	}
});
// src/api/teams/invitationRead.ts
function ri(e, t, n, r, i) {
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
function ii(e, t, n, r) {
	return e.getJoinRequest(t, n, {
		page: 1,
		page_size: 1
	}, r);
}
function ai(e) {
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
function oi(t) {
	let n = k(!1), r = G(t.visible), i = k(0), a = t.shouldPoll ?? (() => !0), o, s = !1, c = !1, l = 0, d;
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
function si(e) {
	return oi(e);
}
// src/features/teams/teamInvitationFilters.ts
var ci = [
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
], li = [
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
], ui = Object.entries(Fe).map(([e, t]) => ({
	value: e,
	label: t
})), di = Object.entries(ze).map(([e, t]) => ({
	value: e,
	label: t
}));
function fi(e) {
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
		label: `邀请状态：${Pe(e.invitationState)}`,
		removeLabel: "清除邀请状态筛选"
	}), e.membershipState && t.push({
		key: "membershipState",
		label: `成员状态：${je(e.membershipState)}`,
		removeLabel: "清除成员状态筛选"
	}), e.executionStatus && t.push({
		key: "executionStatus",
		label: `执行状态：${Le(e.executionStatus)}`,
		removeLabel: "清除执行状态筛选"
	}), e.stage && t.push({
		key: "stage",
		label: `阶段：${Be(e.stage)}`,
		removeLabel: "清除阶段筛选"
	}), t;
}
// src/features/teams/useTeamInvitationFilters.ts
function pi(e, t, n) {
	let r = E(() => fi(e.filters)), i = E(() => r.value.length > 0);
	function a(t) {
		e.filters.q = t, e.page = 1, n();
	}
	let { searchDraft: o, setSearchDraft: s, resetSearchDraft: c, submitSearch: l, flushPendingSearch: u, compositionStart: d, compositionEnd: f } = Rn(() => e.filters.q, a);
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
function mi(e) {
	let t = k(/* @__PURE__ */ new Set()), n = k(/* @__PURE__ */ new Set()), r = E(() => e.value.length > 0 && e.value.every((e) => t.value.has(e.id))), i = E(() => !r.value && e.value.some((e) => t.value.has(e.id))), a = E(() => t.value.size ? n.value.size === 0 : e.value.some((e) => !He(e))), o = E(() => {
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
// src/features/teams/useTeamInvitationsList.ts
function hi(e, t) {
	let n = Wn(() => e.visible), r = _({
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
	}), i = k(!1), a = k(!1), o = k(""), s = k([]), c = k(0), l = k({}), d = k(e.joinRequestId || ""), f = k(!!e.joinRequestId), p = k(/* @__PURE__ */ new Set()), m = mi(s), { clearSelection: h } = m, g = null, v = 0;
	function y() {
		v += 1, g?.abort(), g = null;
	}
	let b = Ln(r, H, y), x = 0;
	function S() {
		let t = e.teamId, n = x;
		return {
			teamId: t,
			current: () => n === x && t === e.teamId
		};
	}
	let { activeFilterChips: w, isFiltered: T, searchDraft: E, setSearchDraft: D, resetSearchDraft: O, submitSearch: A, flushPendingSearch: j, compositionStart: M, compositionEnd: N, removeFilter: P, clearAllFilters: F, clearSearch: I, applyBusinessFilter: L, applyExecutionFilter: R, clearBusinessFilters: z, clearExecutionFilters: ee } = pi(r, t, b.scheduleRead), { setPage: B, setSize: V } = b;
	async function H(t = {}) {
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
			let n = await b.readPage((t) => ri(e.api, p, {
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
			s.value = n.outOfRange ? [] : r.items, n.outOfRange && (o.value = In), c.value = r.total;
			let i = d.value;
			if (i && !n.outOfRange) {
				let t = await ii(e.api, p, i, a.signal);
				if (!_()) return;
				d.value === i && (f.value = ["preparing", ...Ie].includes(t.request.status));
			}
			let u = ai(r.facets);
			u && (l.value = u);
		} catch (e) {
			if (!_()) return;
			let n = e instanceof Error ? e.message : "加载邀请与入组记录失败";
			t.silent || (o.value = n);
		} finally {
			g === a && (g = null), u === v && (i.value = !1);
		}
	}
	return si({
		visible: () => e.visible,
		shouldPoll: () => f.value || s.value.some((e) => Ie.has(e.latest_execution.status)),
		onPoll: async () => {
			let r = e.teamId, i = v, a = H({
				silent: !0,
				includeFacets: !1
			}), o = v;
			await a, o !== i && n.value && e.teamId === r && o === v && t.refreshTeam();
		},
		onResume: !1,
		intervalMs: 3e3
	}), u([() => e.teamId, () => e.joinRequestId], ([e, t], [n]) => {
		let i = t || "", o = e !== n;
		(o || i !== r.filters.joinRequestId) && (o && (x += 1, p.value = /* @__PURE__ */ new Set(), a.value = !1, O(r.filters.q), h(), s.value = [], c.value = 0, l.value = {}), r.filters.joinRequestId = i, d.value = i, f.value = !!i, r.page = 1, n === void 0 ? H() : b.scheduleRead());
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
		fetchInvitations: H,
		removeFilter: P,
		clearAllFilters: F,
		clearSearch: I,
		applyBusinessFilter: L,
		applyExecutionFilter: R,
		handlePageChange: B,
		handleSizeChange: V,
		clearBusinessFilters: z,
		clearExecutionFilters: ee
	};
}
// src/features/teams/useTeamInvitationActions.ts
function gi(e, t, n) {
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
			a.value = r.id, o.value = !0, e.callbacks.notify(r.reused ? `已复用当前活跃执行（${t.email_snapshot}）` : He(t) ? `已受理重新发送邀请（${t.email_snapshot}），由对方自行接受` : `已创建重跑任务（${t.email_snapshot}）`), await f({
				silent: !0,
				includeFacets: !1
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
function _i(e, t, n) {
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
var vi = { scope: "col" }, yi = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, bi = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], xi = { scope: "col" }, Si = { style: {
	display: "grid",
	gap: "10px"
} }, Ci = { class: "tm-field" }, wi = ["value"], Ti = ["value"], Ei = { class: "tm-field" }, Di = ["value"], Oi = ["value"], ki = { class: "list-filter-actions" }, Ai = { scope: "col" }, ji = { style: {
	display: "grid",
	gap: "10px"
} }, Mi = { class: "tm-field" }, Ni = ["value"], Pi = ["value"], Fi = { class: "tm-field" }, Ii = ["value"], Li = ["value"], Ri = { class: "list-filter-actions" }, zi = { scope: "col" }, Bi = { scope: "col" }, Vi = /* @__PURE__ */ n({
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
			x("th", vi, [x("span", yi, [e.mobileFilters ? f("", !0) : (r(), F("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, bi)), n[21] ||= x("span", null, "目标账号", -1)]), l(Z, {
				label: "目标账号",
				onStart: n[1] ||= (e) => i("resize", 0, e),
				onNudge: n[2] ||= (e) => i("nudge", 0, e)
			})]),
			x("th", xi, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "业务事实",
				active: !!(e.filters.invitationState || e.filters.membershipState),
				summary: [e.filters.invitationState ? P(Pe)(e.filters.invitationState) : "", e.filters.membershipState ? P(je)(e.filters.membershipState) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "business",
				"onUpdate:open": n[7] ||= (e) => i("filter", e ? "business" : null)
			}, {
				default: a(() => [x("div", Si, [
					x("label", Ci, [n[23] ||= x("span", { class: "tm-field__label" }, "邀请状态", -1), x("select", {
						value: e.filters.invitationState,
						"aria-label": "筛选邀请状态",
						onChange: n[3] ||= (e) => i("business", "invitationState", e.target.value)
					}, [n[22] ||= x("option", { value: "" }, "全部邀请状态", -1), (r(!0), F(g, null, o(P(ci), (e) => (r(), F("option", {
						key: e.value,
						value: e.value
					}, S(e.label) + S(s("invitationState", e.value) === null ? "" : ` (${s("invitationState", e.value)})`), 9, Ti))), 128))], 40, wi)]),
					x("label", Ei, [n[25] ||= x("span", { class: "tm-field__label" }, "成员状态", -1), x("select", {
						value: e.filters.membershipState,
						"aria-label": "筛选成员状态",
						onChange: n[4] ||= (e) => i("business", "membershipState", e.target.value)
					}, [n[24] ||= x("option", { value: "" }, "全部成员状态", -1), (r(!0), F(g, null, o(P(li), (e) => (r(), F("option", {
						key: e.value,
						value: e.value
					}, S(e.label) + S(s("membershipState", e.value) === null ? "" : ` (${s("membershipState", e.value)})`), 9, Oi))), 128))], 40, Di)]),
					x("div", ki, [x("button", {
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
			])], 8, ["to", "disabled"])), l(Z, {
				label: "业务事实",
				onStart: n[8] ||= (e) => i("resize", 1, e),
				onNudge: n[9] ||= (e) => i("nudge", 1, e)
			})]),
			x("th", Ai, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "执行与阶段",
				active: !!(e.filters.executionStatus || e.filters.stage),
				summary: [e.filters.executionStatus ? P(Le)(e.filters.executionStatus) : "", e.filters.stage ? P(Be)(e.filters.stage) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "execution",
				"onUpdate:open": n[14] ||= (e) => i("filter", e ? "execution" : null)
			}, {
				default: a(() => [x("div", ji, [
					x("label", Mi, [n[27] ||= x("span", { class: "tm-field__label" }, "执行状态", -1), x("select", {
						value: e.filters.executionStatus,
						"aria-label": "筛选执行状态",
						onChange: n[10] ||= (e) => i("execution", "executionStatus", e.target.value)
					}, [n[26] ||= x("option", { value: "" }, "全部执行状态", -1), (r(!0), F(g, null, o(P(ui), (e) => (r(), F("option", {
						key: e.value,
						value: e.value
					}, S(e.label) + S(s("executionStatus", e.value) === null ? "" : ` (${s("executionStatus", e.value)})`), 9, Pi))), 128))], 40, Ni)]),
					x("label", Fi, [n[29] ||= x("span", { class: "tm-field__label" }, "当前阶段", -1), x("select", {
						value: e.filters.stage,
						"aria-label": "筛选当前阶段",
						onChange: n[11] ||= (e) => i("execution", "stage", e.target.value)
					}, [n[28] ||= x("option", { value: "" }, "全部阶段", -1), (r(!0), F(g, null, o(P(di), (e) => (r(), F("option", {
						key: e.value,
						value: e.value
					}, S(e.label) + S(s("stage", e.value) === null ? "" : ` (${s("stage", e.value)})`), 9, Li))), 128))], 40, Ii)]),
					x("div", Ri, [x("button", {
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
			])], 8, ["to", "disabled"])), l(Z, {
				label: "执行与阶段",
				onStart: n[15] ||= (e) => i("resize", 2, e),
				onNudge: n[16] ||= (e) => i("nudge", 2, e)
			})]),
			x("th", zi, [n[30] ||= I(" 结果摘要 ", -1), l(Z, {
				label: "结果摘要",
				onStart: n[17] ||= (e) => i("resize", 3, e),
				onNudge: n[18] ||= (e) => i("nudge", 3, e)
			})]),
			x("th", Bi, [n[31] ||= I(" 时间 ", -1), l(Z, {
				label: "时间",
				onStart: n[19] ||= (e) => i("resize", 4, e),
				onNudge: n[20] ||= (e) => i("nudge", 4, e)
			})]),
			n[32] ||= x("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Hi = { "data-label": "目标账号" }, Ui = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Wi = ["aria-label", "checked"], Gi = { class: "tm-cell-stack" }, Ki = { class: "tm-cell-primary" }, qi = ["title"], Ji = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Yi = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Xi = { "data-label": "业务事实" }, Zi = { class: "tm-cell-stack" }, Qi = { class: "tm-cell-primary" }, $i = { class: "tm-cell-sub" }, ea = { "data-label": "执行与阶段" }, ta = { class: "tm-cell-stack" }, na = { class: "tm-cell-primary" }, ra = {
	key: 0,
	class: "tm-badge__dot"
}, ia = ["title"], aa = { "data-label": "结果摘要" }, oa = { key: 0 }, sa = { class: "tm-mono" }, ca = { "data-label": "时间" }, la = { class: "tm-cell-stack" }, ua = { class: "tm-cell-sub" }, da = { class: "tm-cell-sub" }, fa = { "data-label": "操作" }, pa = { class: "tm-row-actions" }, ma = ["disabled"], ha = ["disabled"], ga = {
	key: 3,
	class: "tm-cell-sub"
}, _a = /* @__PURE__ */ n({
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
			x("td", Hi, [x("div", Ui, [x("input", {
				type: "checkbox",
				style: { "margin-top": "3px" },
				"aria-label": `选择邀请记录 ${e.row.email_snapshot}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.row, t.target.checked)
			}, null, 40, Wi), x("div", Gi, [x("div", Ki, [x("span", { title: e.row.email_snapshot || void 0 }, S(e.row.email_snapshot || e.row.account?.email || "未返回"), 9, qi)]), x("div", Ji, [e.row.account?.id ? (r(), F("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn tm-tabular",
				onClick: o[1] ||= (t) => n("account", e.row.account.id)
			}, " #" + S(e.row.account?.id), 1)) : (r(), F(g, { key: 1 }, [o[5] ||= x("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), o[6] ||= x("span", null, "非本系统管理", -1)], 64)), e.row.account?.archived ? (r(), F("span", Yi, "已归档")) : f("", !0)])])])]),
			x("td", Xi, [x("div", Zi, [x("div", Qi, [x("span", { class: y(["tm-badge", i(P(Ve)(e.row).tone)]) }, S(P(Ve)(e.row).primary), 3)]), x("div", $i, S(P(Ve)(e.row).secondary), 1)])]),
			x("td", ea, [x("div", ta, [x("div", na, [x("span", { class: y(["tm-badge", i(P(Ue)(e.row).tone)]) }, [P(Ie).has(e.row.latest_execution.status) ? (r(), F("span", ra)) : f("", !0), I(" " + S(P(Ue)(e.row).primary), 1)], 2)]), x("div", {
				class: "tm-cell-sub",
				title: P(Ue)(e.row).secondary
			}, S(P(Ue)(e.row).secondary), 9, ia)])]),
			x("td", aa, [l(re, {
				label: P(We)(e.row).label,
				secondary: P(We)(e.row).secondary,
				tone: P(We)(e.row).tone,
				title: P(We)(e.row).detail || P(We)(e.row).label
			}, L({ _: 2 }, [P(We)(e.row).detail ? {
				name: "details",
				fn: a(() => [e.row.latest_execution.error_info?.code ? (r(), F("p", oa, [o[7] ||= I(" 原因码：", -1), x("span", sa, S(e.row.latest_execution.error_info?.code), 1)])) : f("", !0), x("p", null, S(P(We)(e.row).detail), 1)]),
				key: "0"
			} : void 0]), 1032, [
				"label",
				"secondary",
				"tone",
				"title"
			])]),
			x("td", ca, [x("div", la, [x("div", ua, " 核验于：" + S(e.row.last_verified_at ? e.formatDateTime(e.row.last_verified_at) : "—"), 1), x("div", da, "更新于：" + S(e.formatDateTime(e.row.updated_at)), 1)])]),
			x("td", fa, [x("div", pa, [
				e.row.actions.continue.enabled && !P(He)(e.row) ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					disabled: e.acting,
					onClick: o[2] ||= (t) => n("continue", e.row)
				}, " 继续加入 ", 8, ma)) : f("", !0),
				e.row.actions.retry.enabled ? (r(), F("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.acting,
					onClick: o[3] ||= (t) => n("retry", e.row)
				}, S(P(He)(e.row) ? "重试发送" : "重跑"), 9, ha)) : f("", !0),
				e.row.actions.view_task.enabled && e.row.latest_execution.task_id ? (r(), F("button", {
					key: 2,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--ghost",
					onClick: o[4] ||= (t) => n("task", e.row.latest_execution.task_id, e.row.latest_execution.run_id)
				}, " 查看任务 ")) : f("", !0),
				(!e.row.actions.continue.enabled || P(He)(e.row)) && !e.row.actions.retry.enabled && !(e.row.actions.view_task.enabled && e.row.latest_execution.task_id) ? (r(), F("span", ga, " — ")) : f("", !0)
			])])
		], 2));
	}
}), va = ["aria-busy"], ya = /* @__PURE__ */ n({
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
		let n = e, { mobileFilters: i, selection: s } = _i(n, "全选当前页邀请记录", () => !n.items.length), c = t, { widths: u, total: d, resize: p, resizeWithKeyboard: m } = X({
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
		return (t, n) => (r(), F(g, null, [l(J, w({ breakpoint: 680 }, P(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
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
			l(Vi, {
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
			x("tbody", null, [(r(!0), F(g, null, o(e.items, (t) => (r(), b(_a, {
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
			]))), 128)), e.items.length ? f("", !0) : (r(), b(Y, {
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
		], 4)], 8, va)], 64));
	}
}), ba = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, xa = { class: "ui-list-count" }, Sa = { key: 0 }, Ca = { class: "tm-search-box" }, wa = ["value"], Ta = ["disabled"], Ea = ["disabled"], Da = ["disabled"], Oa = {
	key: 0,
	class: "ui-list-bulkbar"
}, ka = { class: "ui-list-bulkbar__count" }, Aa = /* @__PURE__ */ n({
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
		let i = e, o = n, s = k(null), c = () => o("refresh-team"), u = hi(i, {
			clearJoinRequest: () => o("clear-join-request"),
			refreshTeam: c,
			closeFilters: () => {
				s.value = null;
			}
		}), { query: d, searchDraft: p, loading: m, bulkBusy: g, error: _, items: v, total: y, facets: b, selectedIds: C, actingIds: w, pageSelected: T, pageIndeterminate: E, showBulkContinue: D, bulkRetryLabel: O, activeFilterChips: A, isFiltered: j, toggleSelectAllPage: M, toggleSelectRow: N, clearSelection: L, fetchInvitations: R, removeFilter: z, clearAllFilters: ee, clearSearch: B, applyBusinessFilter: V, applyExecutionFilter: H, handlePageChange: U, handleSizeChange: W, submitSearch: G, setSearchDraft: K, compositionStart: J, compositionEnd: Y, clearBusinessFilters: X, clearExecutionFilters: Z } = u, { handleContinueRow: re, handleRetryRow: ie, handleBulkContinue: ae, handleBulkRetry: oe } = gi(i, u, c);
		return t({ refresh: () => R() }), (t, n) => (r(), F("section", ba, [
			l(q, { filtered: P(j) }, {
				actions: a(() => [
					P(D) ? (r(), F("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !P(C).size || P(g),
						onClick: n[5] ||= (e) => void P(ae)()
					}, S(P(g) ? "处理中…" : "批量继续加入"), 9, Ta)) : f("", !0),
					x("button", {
						type: "button",
						class: "tm-btn",
						disabled: !P(C).size || P(g),
						onClick: n[6] ||= (e) => void P(oe)()
					}, S(P(O)), 9, Ea),
					x("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P(m),
						onClick: n[7] ||= (e) => void P(R)()
					}, S(P(m) ? "刷新中…" : "刷新"), 9, Da)
				]),
				default: a(() => [
					x("span", xa, [I(" 共 " + S(P(y).toLocaleString()) + " 条邀请记录 ", 1), P(C).size ? (r(), F("small", Sa, "已选 " + S(P(C).size) + " 项", 1)) : f("", !0)]),
					x("div", Ca, [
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
							onInput: n[0] ||= (...e) => P(K) && P(K)(...e),
							onKeydown: n[1] ||= h((...e) => P(G) && P(G)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => P(J) && P(J)(...e),
							onCompositionend: n[3] ||= (...e) => P(Y) && P(Y)(...e)
						}, null, 40, wa),
						P(p) ? (r(), F("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => P(B) && P(B)(...e)
						}, " × ")) : f("", !0)
					]),
					l(te, {
						items: P(A),
						onRemove: P(z)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			P(C).size ? (r(), F("div", Oa, [x("span", ka, "已跨页选中 " + S(P(C).size) + " 条邀请记录", 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => P(L) && P(L)(...e)
			}, "清空选择")])) : f("", !0),
			l(ya, {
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
				onBusiness: P(V),
				onExecution: P(H),
				onClearBusiness: P(X),
				onClearExecution: P(Z),
				onClearFilters: P(ee),
				onRefresh: n[10] ||= (e) => void P(R)(),
				onContinue: n[11] ||= (e) => void P(re)(e),
				onRetry: n[12] ||= (e) => void P(ie)(e),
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
			l(ne, {
				page: P(d).page,
				size: P(d).pageSize,
				total: P(y),
				busy: P(m),
				label: "邀请记录分页",
				"onUpdate:page": P(U),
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
}), ja = ["aria-busy"], Ma = { class: "tm-dialog__head" }, Na = {
	id: "teamMemberRolesDialogTitle",
	class: "tm-dialog__title"
}, Pa = {
	key: 0,
	class: "tm-dialog__desc"
}, Fa = {
	key: 1,
	class: "tm-dialog__desc"
}, Ia = ["aria-label"], La = ["id"], Ra = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, za = { class: "tm-cell-stack" }, Ba = { class: "tm-cell-sub" }, Va = {
	key: 0,
	class: "tm-cell-sub"
}, Ha = {
	key: 1,
	class: "tm-field"
}, Ua = ["disabled", "aria-describedby"], Wa = ["value", "disabled"], Ga = {
	key: 2,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, Ka = {
	key: 3,
	class: "tm-field__hint"
}, qa = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ja = { class: "tm-banner__copy" }, Ya = { class: "tm-dialog__foot" }, Xa = {
	key: 0,
	class: "tm-field__hint"
}, Za = {
	key: 1,
	class: "tm-field__hint"
}, Qa = { class: "tm-dialog__foot-right" }, $a = ["form", "disabled"], eo = /* @__PURE__ */ n({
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
		H(a, () => s.value, () => n.visible);
		let d = k("member"), m = k(!1), h = k(""), _ = [
			"owner",
			"admin",
			"member"
		], v = E(() => !!n.managerAccountId && n.members.some((e) => e.account?.id === n.managerAccountId)), b = E(() => n.members.length > 0 && n.members.every(Se)), w = E(() => v.value && d.value !== "owner"), D = E(() => n.members.map((e) => ({
			member: e,
			reason: Ce(e, n.managerAccountId)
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
			x("div", Ma, [x("div", null, [x("h3", Na, S(c.value ? "退出工作区" : "调整成员角色"), 1), c.value ? (r(), F("p", Pa, " 已选 " + S(e.members.length) + " 名成员，可退出 " + S(O.value) + " 名，无法退出 " + S(e.members.length - O.value) + " 名。 ", 1)) : (r(), F("p", Fa, "将调整所选 " + S(e.members.length) + " 名成员的工作区角色。", 1))]), x("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": c.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: L
			}, " × ", 8, Ia)]),
			x("form", {
				id: l.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: T(R, ["prevent"])
			}, [
				c.value ? (r(), F("div", Ra, [...n[1] ||= [x("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : f("", !0),
				x("div", za, [(r(!0), F(g, null, o(D.value, (e) => (r(), F("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [x("span", Ba, S(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + S(P($)(e.member.role)), 1), c.value && e.reason ? (r(), F("span", Va, S(e.reason), 1)) : f("", !0)]))), 128))]),
				c.value ? f("", !0) : (r(), F("label", Ha, [n[2] ||= x("span", { class: "tm-field__label" }, "目标角色", -1), j(x("select", {
					"onUpdate:modelValue": n[0] ||= (e) => d.value = e,
					name: "member-role-target",
					disabled: m.value,
					"aria-describedby": v.value ? "teamMemberRolesManagerHint" : void 0
				}, [(r(), F(g, null, o(_, (e) => x("option", {
					key: e,
					value: e,
					disabled: v.value && e !== "owner"
				}, S(P($)(e)), 9, Wa)), 64))], 8, Ua), [[p, d.value]])])),
				!c.value && v.value ? (r(), F("p", Ga, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : f("", !0),
				c.value && O.value !== e.members.length ? (r(), F("p", Ka, " 请返回列表调整所选成员后再提交。 ")) : f("", !0),
				n[3] ||= x("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				h.value ? (r(), F("div", qa, [x("div", Ja, S(h.value), 1)])) : f("", !0)
			], 40, La),
			x("div", Ya, [c.value ? (r(), F("span", Xa, "所选 " + S(e.members.length) + " 名成员", 1)) : (r(), F("span", Za, S(e.members.length) + " 名成员 → " + S(P($)(d.value)), 1)), x("div", Qa, [x("button", {
				type: "button",
				class: "tm-btn",
				onClick: L
			}, "取消"), x("button", {
				type: "submit",
				form: l.value,
				class: y(["tm-btn tm-btn--primary", { "tm-btn--danger": c.value }]),
				disabled: A.value
			}, S(m.value ? "提交中…" : c.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${P($)(d.value)}`), 11, $a)])])
		], 40, ja));
	}
}), to = ["aria-busy"], no = { class: "tm-dialog__head" }, ro = { class: "tm-dialog__desc" }, io = { class: "tm-cell-stack" }, ao = { class: "tm-cell-sub" }, oo = {
	key: 0,
	class: "tm-cell-sub"
}, so = {
	key: 0,
	class: "tm-field__hint"
}, co = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, lo = { class: "tm-banner__copy" }, uo = { class: "tm-dialog__foot" }, fo = { class: "tm-field__hint" }, po = { class: "tm-dialog__foot-right" }, mo = ["disabled"], ho = /* @__PURE__ */ n({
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
		H(a, () => s.value, () => n.visible);
		let c = k(!1), l = k(""), d = E(() => n.members.map((e) => ({
			member: e,
			reason: we(e, n.managerAccountId, n.managerRole, n.managerEmail)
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
			x("div", no, [x("div", null, [n[0] ||= x("h3", {
				id: "teamMemberRemoveDialogTitle",
				class: "tm-dialog__title"
			}, "移出成员", -1), x("p", ro, " 已选 " + S(e.members.length) + " 名成员，可移出 " + S(p.value) + " 名，无法移出 " + S(e.members.length - p.value) + " 名。 ", 1)]), x("button", {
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
				x("div", io, [(r(!0), F(g, null, o(d.value, (e) => (r(), F("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [x("span", ao, S(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + S(P($)(e.member.role)), 1), e.reason ? (r(), F("span", oo, S(e.reason), 1)) : f("", !0)]))), 128))]),
				p.value === e.members.length ? f("", !0) : (r(), F("p", so, "请返回列表调整所选成员后再提交。")),
				n[3] ||= x("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重跑，完成后自动刷新成员列表。", -1),
				l.value ? (r(), F("div", co, [x("div", lo, S(l.value), 1)])) : f("", !0)
			], 32),
			x("div", uo, [x("span", fo, "所选 " + S(e.members.length) + " 名成员", 1), x("div", po, [x("button", {
				type: "button",
				class: "tm-btn",
				onClick: y
			}, "取消"), x("button", {
				type: "submit",
				form: "teamMemberRemoveForm",
				class: "tm-btn tm-btn--danger",
				disabled: m.value
			}, S(c.value ? "提交中…" : `确认移出 ${e.members.length} 名成员`), 9, mo)])])
		], 40, to));
	}
}), go = [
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
], _o = [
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
], vo = [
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
function yo(e) {
	let t = [];
	if (e.q && t.push({
		key: "q",
		label: `关键词：${e.q}`,
		removeLabel: "清除关键词筛选"
	}), e.linked !== "all") {
		let n = vo.find((t) => t.value === e.linked)?.label ?? e.linked;
		t.push({
			key: "linked",
			label: `本地账号：${n}`,
			removeLabel: "清除本地账号筛选"
		});
	}
	if (e.role && t.push({
		key: "role",
		label: `角色：${$(e.role)}`,
		removeLabel: "清除角色筛选"
	}), e.membershipState !== "joined") {
		let n = _o.find((t) => t.value === e.membershipState)?.label ?? je(e.membershipState);
		t.push({
			key: "membershipState",
			label: `成员状态：${n}`,
			removeLabel: "恢复默认仅查看已加入"
		});
	}
	return t;
}
// src/features/teams/TeamMembersFilters.vue?vue&type=script&setup=true&lang.ts
var bo = {
	scope: "col",
	class: "ui-col-check"
}, xo = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], So = { scope: "col" }, Co = { scope: "col" }, wo = { class: "list-filter-options" }, To = [
	"value",
	"checked",
	"onChange"
], Eo = { key: 0 }, Do = { class: "list-filter-actions" }, Oo = { scope: "col" }, ko = { class: "list-filter-options" }, Ao = { class: "list-filter-option" }, jo = ["checked"], Mo = [
	"value",
	"checked",
	"onChange"
], No = { key: 0 }, Po = { class: "list-filter-actions" }, Fo = { scope: "col" }, Io = { class: "list-filter-options" }, Lo = [
	"value",
	"checked",
	"onChange"
], Ro = { key: 0 }, zo = { class: "list-filter-actions" }, Bo = { scope: "col" }, Vo = { scope: "col" }, Ho = /* @__PURE__ */ n({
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
			x("th", bo, [e.mobileFilters ? f("", !0) : (r(), F("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, xo))]),
			x("th", So, [n[23] ||= I(" 成员 ", -1), l(Z, {
				label: "成员",
				onStart: n[1] ||= (e) => i("resize", 1, e),
				onNudge: n[2] ||= (e) => i("nudge", 1, e)
			})]),
			x("th", Co, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "本地账号",
				active: e.filters.linked !== "all",
				summary: P(vo).find((t) => t.value === e.filters.linked)?.label,
				open: e.visible && e.openFilter === "linked",
				"onUpdate:open": n[5] ||= (e) => i("filter", e ? "linked" : null)
			}, {
				default: a(() => [x("fieldset", wo, [n[24] ||= x("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (r(!0), F(g, null, o(P(vo), (t) => (r(), F("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					x("input", {
						type: "radio",
						name: "member-linked",
						value: t.value,
						checked: e.filters.linked === t.value,
						onChange: (e) => i("linked", t.value)
					}, null, 40, To),
					x("span", null, S(t.label), 1),
					s("linked", t.value) === null ? f("", !0) : (r(), F("small", Eo, S(s("linked", t.value)), 1))
				]))), 128))]), x("div", Do, [x("button", {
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
			])], 8, ["to", "disabled"])), l(Z, {
				label: "本地账号",
				onStart: n[6] ||= (e) => i("resize", 2, e),
				onNudge: n[7] ||= (e) => i("nudge", 2, e)
			})]),
			x("th", Oo, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "角色",
				active: !!e.filters.role,
				summary: e.filters.role ? P($)(e.filters.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[11] ||= (e) => i("filter", e ? "role" : null)
			}, {
				default: a(() => [x("fieldset", ko, [
					n[26] ||= x("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
					x("label", Ao, [x("input", {
						type: "radio",
						name: "member-role",
						value: "",
						checked: !e.filters.role,
						onChange: n[8] ||= (e) => i("role", "")
					}, null, 40, jo), n[25] ||= x("span", null, "全部角色", -1)]),
					(r(!0), F(g, null, o(P(go), (t) => (r(), F("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						x("input", {
							type: "radio",
							name: "member-role",
							value: t.value,
							checked: e.filters.role === t.value,
							onChange: (e) => i("role", t.value)
						}, null, 40, Mo),
						x("span", null, S(t.label), 1),
						s("role", t.value) === null ? f("", !0) : (r(), F("small", No, S(s("role", t.value)), 1))
					]))), 128))
				]), x("div", Po, [x("button", {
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
			])], 8, ["to", "disabled"])), l(Z, {
				label: "角色",
				onStart: n[12] ||= (e) => i("resize", 3, e),
				onNudge: n[13] ||= (e) => i("nudge", 3, e)
			})]),
			x("th", Fo, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "成员状态",
				active: e.filters.membershipState !== "joined",
				summary: P(_o).find((t) => t.value === e.filters.membershipState)?.label,
				open: e.visible && e.openFilter === "membershipState",
				"onUpdate:open": n[16] ||= (e) => i("filter", e ? "membershipState" : null)
			}, {
				default: a(() => [x("fieldset", Io, [n[27] ||= x("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (r(!0), F(g, null, o(P(_o), (t) => (r(), F("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					x("input", {
						type: "radio",
						name: "member-state",
						value: t.value,
						checked: e.filters.membershipState === t.value,
						onChange: (e) => i("membership", t.value)
					}, null, 40, Lo),
					x("span", null, S(t.label), 1),
					s("membershipState", t.value) === null ? f("", !0) : (r(), F("small", Ro, S(s("membershipState", t.value)), 1))
				]))), 128))]), x("div", zo, [x("button", {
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
			])], 8, ["to", "disabled"])), l(Z, {
				label: "成员状态",
				onStart: n[17] ||= (e) => i("resize", 4, e),
				onNudge: n[18] ||= (e) => i("nudge", 4, e)
			})]),
			x("th", Bo, [n[28] ||= I(" 加入时间 ", -1), l(Z, {
				label: "加入时间",
				onStart: n[19] ||= (e) => i("resize", 5, e),
				onNudge: n[20] ||= (e) => i("nudge", 5, e)
			})]),
			x("th", Vo, [n[29] ||= I(" 最近任务 ", -1), l(Z, {
				label: "最近任务",
				onStart: n[21] ||= (e) => i("resize", 6, e),
				onNudge: n[22] ||= (e) => i("nudge", 6, e)
			})]),
			n[30] ||= x("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Uo = ["aria-busy"], Wo = { class: "ui-col-check" }, Go = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], Ko = { "data-label": "成员" }, qo = { class: "tm-cell-stack" }, Jo = { class: "tm-cell-primary" }, Yo = ["title"], Xo = { class: "tm-cell-sub" }, Zo = { "data-label": "本地账号" }, Qo = {
	key: 0,
	class: "tm-cell-stack"
}, $o = { class: "tm-cell-primary" }, es = ["onClick"], ts = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, ns = {
	key: 0,
	class: "tm-cell-sub"
}, rs = {
	key: 1,
	class: "tm-cell-stack"
}, is = { "data-label": "角色" }, as = { "data-label": "成员状态" }, os = { class: "tm-cell-stack" }, ss = { class: "tm-cell-primary" }, cs = { class: "tm-cell-sub" }, ls = { "data-label": "加入时间" }, us = { class: "ui-time" }, ds = { "data-label": "最近任务" }, fs = ["onClick"], ps = {
	key: 1,
	class: "tm-cell-sub"
}, ms = { "data-label": "操作" }, hs = { class: "tm-row-actions" }, gs = [
	"disabled",
	"title",
	"onClick"
], _s = [
	"disabled",
	"title",
	"onClick"
], vs = [
	"disabled",
	"title",
	"onClick"
], ys = ["onClick"], bs = ["onClick"], xs = {
	key: 2,
	class: "tm-cell-sub"
}, Ss = /* @__PURE__ */ n({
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
		let n = e, { mobileFilters: i, selection: s } = _i(n, "全选当前页可调整角色的成员", () => n.loading || !n.selectableCount), c = t, { widths: u, total: d, resize: p, resizeWithKeyboard: m } = X({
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
		return (t, n) => (r(), F(g, null, [l(J, w({ breakpoint: 680 }, P(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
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
			l(Ho, {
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
				x("td", Wo, [x("input", {
					type: "checkbox",
					"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
					checked: e.selectedIds.has(t.id),
					disabled: e.loading || !P(Se)(t),
					title: P(Se)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
					onChange: (e) => c("select", t, e.target.checked)
				}, null, 40, Go)]),
				x("td", Ko, [x("div", qo, [x("div", Jo, [x("span", { title: t.email || void 0 }, S(t.email || "未返回"), 9, Yo)]), x("div", Xo, S(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
				x("td", Zo, [t.account ? (r(), F("div", Qo, [x("div", $o, [x("button", {
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => c("account", t.account.id)
				}, " #" + S(t.account.id), 9, es), t.account.archived ? (r(), F("span", ts, "已归档")) : f("", !0)]), t.account.email && t.account.email !== t.email ? (r(), F("div", ns, S(t.account.email), 1)) : f("", !0)])) : (r(), F("div", rs, [...n[8] ||= [x("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), x("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
				x("td", is, [x("span", { class: y(["tm-badge", h(P(Je)(t.role))]) }, S(P($)(t.role)), 3)]),
				x("td", as, [x("div", os, [x("div", ss, [x("span", { class: y(["tm-badge", h(P(Me)(t.membership_state))]) }, S(P(je)(t.membership_state)), 3)]), x("div", cs, S(t.last_verified_at ? `核验 ${e.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
				x("td", ls, [x("span", us, S(t.joined_at ? e.formatDateTime(t.joined_at) : "未返回"), 1)]),
				x("td", ds, [t.latest_task?.task_id ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => c("task", t.latest_task.task_id, t.latest_task?.run_id)
				}, " 任务 #" + S(t.latest_task?.task_id), 9, fs)) : (r(), F("span", ps, "—"))]),
				x("td", ms, [x("div", hs, [
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: e.loading || !P(Se)(t),
						title: P(Se)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
						onClick: (e) => c("roles", [t])
					}, " 调整角色 ", 8, gs),
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!P(Ce)(t, e.team?.manager_account.id),
						title: P(Ce)(t, e.team?.manager_account.id) || "使用此成员账号退出工作区",
						onClick: (e) => c("leave", [t])
					}, " 退出工作区 ", 8, _s),
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!P(we)(t, e.team?.manager_account.id, e.team?.role, e.team?.manager_account.email),
						title: P(we)(t, e.team?.manager_account.id, e.team?.role, e.team?.manager_account.email) || "由管理母号移出此成员，已停用账号也可移出",
						onClick: (e) => c("remove", [t])
					}, " 移出成员 ", 8, vs),
					t.account ? (r(), F("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => c("account", t.account.id)
					}, " 查看本地账号 ", 8, ys)) : f("", !0),
					t.latest_task?.task_id ? (r(), F("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => c("task", t.latest_task.task_id, t.latest_task?.run_id)
					}, " 查看任务 ", 8, bs)) : f("", !0),
					P(Ce)(t, e.team?.manager_account.id) ? (r(), F("span", xs, S(P(Ce)(t, e.team?.manager_account.id)), 1)) : f("", !0)
				])])
			]))), 128)), e.items.length ? f("", !0) : (r(), b(Y, {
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
		], 4)], 8, Uo)], 64));
	}
});
// src/api/teams/memberRead.ts
function Cs(e, t, n, r = {}) {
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
function ws(e) {
	let { membership_state: t, ...n } = e;
	return t === void 0 ? n : {
		...n,
		membershipState: t
	};
}
// src/features/teams/useTeamMemberSelection.ts
function Ts(e) {
	let t = k(/* @__PURE__ */ new Set()), n = E(() => e.value.filter((e) => t.value.has(e.id))), r = E(() => e.value.filter(Se)), i = E(() => r.value.length > 0 && r.value.every((e) => t.value.has(e.id))), a = E(() => !i.value && n.value.length > 0);
	function o() {
		t.value = /* @__PURE__ */ new Set();
	}
	function s(e) {
		t.value = new Set(e ? r.value.map((e) => e.id) : []);
	}
	function c(e, n) {
		if (!Se(e)) return;
		let r = new Set(t.value);
		n ? r.add(e.id) : r.delete(e.id), t.value = r;
	}
	function l() {
		t.value = new Set(e.value.filter((e) => Se(e) && t.value.has(e.id)).map((e) => e.id));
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
function Es(e, t) {
	let n = Wn(() => e.visible), r = _({
		page: 1,
		pageSize: 20,
		filters: {
			q: "",
			role: "",
			membershipState: "joined",
			linked: "all"
		}
	}), i = k(!1), a = k(""), o = k([]), s = k(0), c = k({}), { selectedIds: l, selectedMembers: d, selectableMembers: f, pageSelected: p, pageIndeterminate: m, clearSelection: h, toggleSelectAllPage: g, toggleSelectRow: v, retainSelectableMembers: y } = Ts(o), b = null, x = 0;
	function S() {
		x += 1, b?.abort(), b = null;
	}
	let w = Ln(r, W, S), T = E(() => yo(r.filters)), D = E(() => T.value.length > 0);
	function O(e) {
		e === "q" ? V() : (e === "linked" ? r.filters.linked = "all" : e === "role" ? r.filters.role = "" : e === "membershipState" && (r.filters.membershipState = "joined"), r.page = 1, w.scheduleRead());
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
	let { searchDraft: F, setSearchDraft: I, resetSearchDraft: L, submitSearch: R, flushPendingSearch: z, compositionStart: ee, compositionEnd: B } = Rn(() => r.filters.q, P);
	function V() {
		L(), r.filters.q && P("");
	}
	let { setPage: H, setSize: U } = w;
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
			let n = await w.readPage((t) => Cs(e.api, l, {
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
			return o.value = n.outOfRange ? [] : r.items, n.outOfRange && (a.value = In), y(), s.value = r.total, r.facets && Object.keys(r.facets).length > 0 && (c.value = ws(r.facets)), !n.outOfRange;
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
		compositionStart: ee,
		compositionEnd: B,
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
		clearSearch: V,
		handlePageChange: H,
		handleSizeChange: U,
		fetchMembers: W
	};
}
// src/features/teams/TeamMembersTab.vue?vue&type=script&setup=true&lang.ts
var Ds = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, Os = { class: "ui-list-count" }, ks = { class: "tm-search-box" }, As = ["value"], js = ["disabled"], Ms = ["disabled"], Ns = ["disabled"], Ps = ["disabled"], Fs = {
	key: 0,
	class: "ui-list-bulkbar"
}, Is = { class: "ui-list-bulkbar__count" }, Ls = /* @__PURE__ */ n({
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
		let i = e, o = n, s = k(null), c = k([]), u = k(!1), d = k([]), p = k(!1), m = k("roles"), { query: g, searchDraft: _, loading: v, error: y, items: b, total: C, facets: w, selectedIds: T, selectedMembers: E, selectableMembers: D, pageSelected: O, pageIndeterminate: A, activeFilterChips: j, isFiltered: M, clearSelection: N, toggleSelectAllPage: I, toggleSelectRow: L, removeFilter: R, clearAllFilters: z, applyLinked: ee, applyRole: B, applyMembershipState: V, clearSearch: H, handlePageChange: U, handleSizeChange: W, fetchMembers: G, submitSearch: K, setSearchDraft: J, compositionStart: Y, compositionEnd: X } = Es(i, {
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
		function Z(e) {
			m.value = "roles", c.value = e.filter(Se), u.value = c.value.length > 0;
		}
		function re(e) {
			m.value = "leave", c.value = [...e], u.value = c.value.length > 0;
		}
		function ie(e) {
			d.value = [...e], p.value = d.value.length > 0;
		}
		function ae(e) {
			N(), i.callbacks.notify(`已受理 ${d.value.length} 名成员的移出请求，可在任务中心查看逐项结果`), o("member-remove-accepted", e);
		}
		function oe(e) {
			N(), m.value === "leave" ? (i.callbacks.notify(`已受理 ${c.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), o("member-leave-accepted", e)) : (i.callbacks.notify(`已受理 ${c.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), o("role-change-accepted", e));
		}
		return t({ refresh: (e) => G(e) }), (t, n) => (r(), F("section", Ds, [
			l(q, { filtered: P(M) }, {
				actions: a(() => [
					x("button", {
						type: "button",
						class: "tm-btn",
						disabled: P(v) || !P(E).length,
						onClick: n[5] ||= (e) => Z(P(E))
					}, " 批量调整角色 ", 8, js),
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: P(v) || !P(E).length,
						onClick: n[6] ||= (e) => re(P(E))
					}, " 批量退出工作区 ", 8, Ms),
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: P(v) || !P(E).length,
						onClick: n[7] ||= (e) => ie(P(E))
					}, " 批量移出成员 ", 8, Ns),
					x("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P(v),
						onClick: n[8] ||= (e) => void P(G)()
					}, S(P(v) ? "刷新中…" : "刷新"), 9, Ps)
				]),
				default: a(() => [
					x("span", Os, "共 " + S(P(C).toLocaleString()) + " 名成员", 1),
					x("div", ks, [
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
							onInput: n[0] ||= (...e) => P(J) && P(J)(...e),
							onKeydown: n[1] ||= h((...e) => P(K) && P(K)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => P(Y) && P(Y)(...e),
							onCompositionend: n[3] ||= (...e) => P(X) && P(X)(...e)
						}, null, 40, As),
						P(_) ? (r(), F("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => P(H) && P(H)(...e)
						}, " × ")) : f("", !0)
					]),
					l(te, {
						items: P(j),
						onRemove: P(R)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			P(E).length ? (r(), F("div", Fs, [x("span", Is, "当前页已选 " + S(P(E).length) + " 名成员，翻页或筛选后清空", 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[9] ||= (...e) => P(N) && P(N)(...e)
			}, "清空选择")])) : f("", !0),
			l(Ss, {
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
				onLinked: P(ee),
				onRole: P(B),
				onMembership: P(V),
				onFilter: n[10] ||= (e) => s.value = e,
				onRoles: Z,
				onLeave: re,
				onRemove: ie,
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
			l(ne, {
				page: P(g).page,
				size: P(g).pageSize,
				total: P(C),
				busy: P(v),
				label: "成员列表分页",
				"onUpdate:page": P(U),
				"onUpdate:size": P(W)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			]),
			l(eo, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				members: c.value,
				open: u.value,
				visible: e.visible,
				action: m.value,
				onClose: n[14] ||= (e) => u.value = !1,
				onAccepted: oe
			}, null, 8, [
				"api",
				"team-id",
				"manager-account-id",
				"members",
				"open",
				"visible",
				"action"
			]),
			l(ho, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				"manager-role": e.team?.role,
				"manager-email": e.team?.manager_account.email,
				members: d.value,
				open: p.value,
				visible: e.visible,
				onClose: n[15] ||= (e) => p.value = !1,
				onAccepted: ae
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
}), Rs = { class: "tm-facts-grid" }, zs = { class: "tm-fact-tile" }, Bs = { class: "tm-fact-tile" }, Vs = { class: "tm-fact-tile" }, Hs = { class: "tm-fact-tile__value" }, Us = { class: "tm-fact-tile" }, Ws = { class: "tm-fact-tile__value" }, Gs = {
	key: 0,
	class: "tm-badge__dot"
}, Ks = { class: "tm-fact-tile__sub" }, qs = { class: "tm-seat-meter" }, Js = { class: "tm-seat-meter__head" }, Ys = { class: "tm-seat-meter__foot" }, Xs = { class: "tm-seat-meter__foot" }, Zs = /* @__PURE__ */ n({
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
		return (n, i) => (r(), F("div", Rs, [
			x("div", zs, [
				i[0] ||= x("div", { class: "tm-fact-tile__label" }, [x("span", null, "已确认成员")], -1),
				x("div", { class: y(["tm-fact-tile__value", { "is-null": e.team.confirmed_member_count === null }]) }, S(P(et)(e.team.confirmed_member_count, "待同步")), 3),
				i[1] ||= x("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
			]),
			x("div", Bs, [
				i[2] ||= x("div", { class: "tm-fact-tile__label" }, [x("span", null, "待接受邀请")], -1),
				x("div", { class: y(["tm-fact-tile__value", { "is-null": e.team.pending_invite_count === null }]) }, S(P(et)(e.team.pending_invite_count, "待同步")), 3),
				i[3] ||= x("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
			]),
			x("div", Vs, [
				i[4] ||= x("div", { class: "tm-fact-tile__label" }, [x("span", null, "本系统处理中")], -1),
				x("div", Hs, S(P(et)(e.team.processing_count, "—")), 1),
				i[5] ||= x("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
			]),
			x("div", Us, [
				i[6] ||= x("div", { class: "tm-fact-tile__label" }, [x("span", null, "同步状态")], -1),
				x("div", Ws, [x("span", { class: y(["tm-badge", t(P(Ze)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), F("span", Gs)) : f("", !0), I(" " + S(P(Xe)(e.team.last_sync_status)), 1)], 2)]),
				x("div", Ks, S(e.team.last_synced_at ? e.callbacks.formatDateTime(e.team.last_synced_at) : "待同步"), 1)
			]),
			x("div", qs, [
				x("div", Js, [i[7] ||= x("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), e.seatDisplay ? (r(), F("span", {
					key: 0,
					class: y(["tm-badge", t(e.seatDisplay.tone)])
				}, " 加入前核算容量 ", 2)) : f("", !0)]),
				x("div", Ys, [x("span", null, " 已占待预检 / 有效上限 " + S(P(et)(P(Ke)(e.team), "未设置")), 1), i[8] ||= x("span", null, " 可用余量待预检 ", -1)]),
				x("div", Xs, [x("span", null, "已购 " + S(P(et)(e.team.purchased_seats, "未返回", " 席")), 1), x("span", null, "本地上限 " + S(P(et)(e.team.planned_member_limit, "未设置", " 人")), 1)])
			])
		]));
	}
}), Qs = {
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, $s = { class: "tm-hero-top" }, ec = { class: "tm-hero-title-group" }, tc = { class: "tm-hero-heading" }, nc = { class: "tm-hero-name-row" }, rc = {
	key: 0,
	class: "tm-cell-sub"
}, ic = { class: "tm-hero-meta-row" }, ac = {
	key: 0,
	class: "tm-availability-reason"
}, oc = { class: "tm-hero-meta-row" }, sc = { class: "tm-mono" }, cc = { key: 1 }, lc = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, uc = { class: "tm-hero-actions" }, dc = ["disabled", "title"], fc = ["disabled", "title"], pc = ["disabled"], mc = { class: "tm-inline-menu" }, hc = { class: "tm-inline-menu__panel" }, gc = ["disabled"], _c = /* @__PURE__ */ n({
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
		return (t, a) => (r(), F("section", Qs, [x("div", $s, [x("div", ec, [x("div", {
			class: "tm-workspace-avatar tm-workspace-avatar--lg",
			style: D({ "--tm-hue": String(P(nt)(e.team.workspace_id)) }),
			"aria-hidden": "true"
		}, S(P(rt)(P(Ge)(e.team))), 5), x("div", tc, [
			x("div", nc, [
				x("h2", null, S(P(Ge)(e.team)), 1),
				x("span", { class: y(["tm-badge", i(P(De)(e.team.availability?.status))]) }, S(P(Ee)(e.team.availability?.status)), 3),
				e.team.display_name && e.team.name && e.team.display_name !== e.team.name ? (r(), F("span", rc, " 原名：" + S(e.team.name), 1)) : f("", !0),
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--ghost tm-btn--sm",
					title: "编辑工作区备注别名与本地人数上限",
					onClick: a[0] ||= (e) => n("open-edit")
				}, " 编辑别名与上限 ")
			]),
			x("div", ic, [P(Oe)(e.team) ? (r(), F("span", ac, S(P(Oe)(e.team)), 1)) : f("", !0), x("span", null, " 可用性核验：" + S(e.team.availability?.checked_at ? e.callbacks.formatDateTime(e.team.availability.checked_at) : "待核验"), 1)]),
			x("div", oc, [
				x("span", sc, S(e.team.workspace_id), 1),
				a[10] ||= x("span", null, "·", -1),
				x("span", null, [a[9] ||= I(" 管理母号： ", -1), e.team.manager_account.id ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn",
					onClick: a[1] ||= (t) => e.callbacks.openAccountDetail(e.team.manager_account.id)
				}, S(e.team.manager_account.email || `#${e.team.manager_account.id}`), 1)) : (r(), F("span", cc, S(e.team.manager_account.email || "—"), 1))]),
				x("span", { class: y(["tm-badge", i(P(Je)(e.team.role))]) }, S(P($)(e.team.role)), 3),
				e.team.manager_account.archived ? (r(), F("span", lc, "已归档")) : f("", !0),
				a[11] ||= x("span", null, "·", -1),
				x("span", null, " 权限核验：" + S(e.permissionVerifiedAt ? e.callbacks.formatDateTime(e.permissionVerifiedAt) : "待核验"), 1)
			])
		])]), x("div", uc, [
			x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: e.joinButtonDisabled,
				title: e.joinButtonTitle,
				onClick: a[2] ||= (t) => n("open-join", e.team)
			}, " 加入账号 ", 8, dc),
			x("button", {
				type: "button",
				class: "tm-btn",
				disabled: !e.externalInviteAction?.enabled,
				title: e.externalInviteTitle,
				onClick: a[3] ||= (t) => n("open-external-invite", e.team)
			}, " 邀请外部账号 ", 8, fc),
			x("button", {
				type: "button",
				class: "tm-btn",
				disabled: e.syncDisabled,
				title: "同步工作区成员、邀请与席位",
				onClick: a[4] ||= (e) => n("sync")
			}, S(e.syncing || e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? "同步中…" : "同步"), 9, pc),
			x("details", mc, [a[12] ||= x("summary", { "aria-label": "工作区更多操作" }, "···", -1), x("div", hc, [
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
				}, S(e.reverifying ? "权限核验提交中…" : "重新核验权限"), 9, gc)
			])])
		])]), l(Zs, {
			team: e.team,
			callbacks: e.callbacks,
			"seat-display": e.seatDisplay
		}, null, 8, [
			"team",
			"callbacks",
			"seat-display"
		])]));
	}
}), vc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, yc = { class: "tm-banner__copy" }, bc = { class: "tm-row-actions" }, xc = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Sc = { class: "tm-banner__copy" }, Cc = { key: 0 }, wc = { key: 1 }, Tc = { class: "tm-row-actions" }, Ec = ["aria-label"], Dc = ["disabled"], Oc = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, kc = { class: "tm-banner__copy" }, Ac = { class: "tm-row-actions" }, jc = ["disabled"], Mc = {
	key: 0,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, Nc = { class: "tm-banner__copy" }, Pc = ["onClick"], Fc = {
	key: 0,
	class: "tm-cell-sub"
}, Ic = /* @__PURE__ */ n({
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
			e.error && !e.team ? (r(), F("div", vc, [x("div", yc, [a[5] ||= x("strong", null, "加载工作区详情失败：", -1), x("span", null, S(e.error), 1)]), x("div", bc, [x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: a[0] ||= (e) => n("retry")
			}, "重试")])])) : f("", !0),
			e.team && e.team.last_sync_status === "failed" ? (r(), F("div", xc, [x("div", Sc, [
				a[6] ||= x("strong", null, "最近一次同步失败：", -1),
				x("span", null, S(P(ke)(e.team)), 1),
				e.team.last_synced_at ? (r(), F("span", Cc, " 以下展示历史成员快照（" + S(e.callbacks.formatDateTime(e.team.last_synced_at)) + "）。 ", 1)) : (r(), F("span", wc, "暂无成功同步的成员快照。"))
			]), x("div", Tc, [e.team.latest_sync_task?.task_id ? (r(), F("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
				onClick: a[1] ||= (t) => e.callbacks.openTask(e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
			}, " 查看同步任务 #" + S(e.team.latest_sync_task.task_id), 9, Ec)) : f("", !0), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.syncDisabled,
				onClick: a[2] ||= (e) => n("sync")
			}, " 立即重新同步 ", 8, Dc)])])) : f("", !0),
			e.team && e.showPermissionBanner ? (r(), F("div", Oc, [x("div", kc, [a[7] ||= x("strong", null, "管理权限异常：", -1), x("span", null, S(e.permissionBannerMessage), 1)]), x("div", Ac, [x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.reverifying || (e.actions ? !e.actions.reverify.enabled : !1),
				onClick: a[3] ||= (e) => n("reverify")
			}, S(e.reverifying ? "核验提交中…" : "重新核验权限"), 9, jc), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: a[4] ||= (e) => n("open-change-manager")
			}, " 更换管理母号 ")])])) : f("", !0)
		], 64)) : (r(), F(g, { key: 1 }, [e.trackedTasks.length ? (r(), F("div", Mc, [x("div", Nc, [(r(!0), F(g, null, o(e.trackedTasks, (t) => (r(), F("div", {
			key: `${t.receipt.task_id}:${t.receipt.run_id}`,
			class: "tm-row-actions"
		}, [
			x("span", null, S(t.label), 1),
			x("span", { class: y(["tm-badge", i(P(Re)(t.status))]) }, S(P(Le)(t.status)), 3),
			x("button", {
				type: "button",
				class: "tm-link-btn",
				onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
			}, " 查看任务 #" + S(t.receipt.task_id) + " 及逐项结果 ", 9, Pc),
			t.progressError ? (r(), F("span", Fc, "任务进度暂不可读取，" + S(t.progressError), 1)) : f("", !0)
		]))), 128))])])) : f("", !0)], 64));
	}
});
// src/features/teams/useTeamDetailQuery.ts
function Lc(e, t, n) {
	let r = m(null), i = k(!1), a = k(""), o = null, s = 0, c = E(() => r.value?.team ?? null), l = E(() => r.value?.actions ?? null), u = E(() => r.value?.permission_verified_at ?? null), d = E(() => {
		if (!c.value || !l.value) return !1;
		let e = l.value.join.reason_code;
		return e === "team_permission_denied" || e === "team_auth_required";
	}), f = E(() => l.value?.join.reason_code ? Q(l.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), p = E(() => {
		let e = l.value?.join;
		return !e || !e.enabled && e.reason_code !== "team_limit_required";
	}), h = E(() => {
		let e = l.value?.join;
		return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : Q(e.reason_code) : "正在读取工作区操作状态";
	}), g = E(() => l.value?.invite_external), _ = E(() => {
		let e = g.value;
		return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : Q(e.reason_code) : "正在读取外部邀请操作状态";
	}), v = E(() => c.value ? tt(c.value) : null);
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
function Rc(e, t) {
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
		n.value && (o(), e.callbacks.openTasksForTeam(n.value.id, Ge(n.value)));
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
				let i = await ie.detail(t.receipt.task_id, n.signal);
				if (n.signal.aborted || r !== e.teamId) return;
				let a = i.task.runs?.find((e) => ae(e.id, t.receipt.run_id)), o = ae(i.task.last_run_id, t.receipt.run_id), s = a?.status || (o ? i.task.status : null);
				s && (t.status = s), t.progressError = "";
			} catch (i) {
				if (n.signal.aborted || r !== e.teamId) return;
				t.progressError = i instanceof Error ? i.message : "读取任务进度失败";
			}
		})), p === n && (p = null);
	}
	si({
		visible: t.visible,
		shouldPoll: () => it(n.value) || d.value || f.value,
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
var zc = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, Bc = ["disabled"], Vc = {
	key: 1,
	class: "tm-hero-card",
	"aria-busy": "true"
}, Hc = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, Uc = { class: "tm-tabs" }, Wc = ["aria-selected"], Gc = { class: "tm-tab-count" }, Kc = ["aria-selected"], qc = { class: "tm-tab-count" }, Jc = /* @__PURE__ */ n({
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
		let i = e, a = n, o = k(null), c = k(null), d = k(null), p = Wn(() => i.visible), m = k(0), h = Lc(i, () => p.value, (e) => a("team-loaded", e)), { loading: _, error: v, team: w, actions: T, permissionVerifiedAt: E, showPermissionBanner: D, permissionBannerMessage: O, joinButtonDisabled: A, joinButtonTitle: j, externalInviteAction: M, externalInviteTitle: N, seatDisplay: L, fetchDetail: R } = h, z = Rc(i, {
			query: h,
			closeMenus: q,
			visible: () => p.value,
			refreshMembers: (e) => c.value?.refresh(e)
		}), { syncing: ee, reverifying: B, trackedTasks: V, syncDisabled: H, handleSync: U, handleReverify: W, handleOpenTasks: G, handleRoleChangeAccepted: K, handleMemberLeaveAccepted: te, handleMemberRemoveAccepted: ne } = z;
		function q() {
			let e = o.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function J(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || q();
		}
		function Y() {
			w.value && (q(), a("open-edit", w.value));
		}
		function X() {
			w.value && (q(), a("open-change-manager", w.value));
		}
		function Z() {
			R({ silent: !1 }), i.section === "members" ? c.value?.refresh() : d.value?.refresh();
		}
		return u([
			() => i.teamId,
			p,
			m
		], ([e, t], [n]) => {
			e !== n && (h.clearSnapshot(), z.resetTasks(), h.clearError()), t && R();
		}, { immediate: !0 }), s(() => {
			document.addEventListener("click", J);
		}), u(p, (e) => {
			e || (h.abortDetail(), z.abortTasks(), m.value += 1);
		}, { flush: "sync" }), C(() => {
			h.abortDetail(), z.abortTasks(), document.removeEventListener("click", J);
		}), t({
			refresh: (e) => R(e),
			refreshAll: Z,
			updateTeamSnapshot: h.updateTeamSnapshot
		}), (t, n) => (r(), F("div", {
			ref_key: "rootRef",
			ref: o,
			class: "tm-root"
		}, [
			x("nav", zc, [x("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: n[0] ||= (e) => a("back")
			}, "← 返回工作区列表"), x("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: P(_),
				onClick: Z
			}, S(P(_) ? "刷新中…" : "刷新详情"), 9, Bc)]),
			l(Ic, {
				placement: "summary",
				team: P(w),
				error: P(v),
				actions: P(T),
				callbacks: e.callbacks,
				"sync-disabled": P(H),
				reverifying: P(B),
				"show-permission-banner": P(D),
				"permission-banner-message": P(O),
				"tracked-tasks": P(V),
				onRetry: n[1] ||= (e) => void P(R)(),
				onSync: n[2] ||= (e) => void P(U)(),
				onReverify: n[3] ||= (e) => void P(W)(),
				onOpenChangeManager: X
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
			P(w) ? (r(), b(_c, {
				key: 0,
				team: P(w),
				actions: P(T),
				callbacks: e.callbacks,
				"permission-verified-at": P(E),
				"join-button-disabled": P(A),
				"join-button-title": P(j),
				"external-invite-action": P(M),
				"external-invite-title": P(N),
				"sync-disabled": P(H),
				syncing: P(ee),
				reverifying: P(B),
				"seat-display": P(L),
				onOpenEdit: Y,
				onOpenChangeManager: X,
				onOpenTasks: P(G),
				onOpenJoin: n[4] ||= (e) => a("open-join", e),
				onOpenExternalInvite: n[5] ||= (e) => a("open-external-invite", e),
				onSync: n[6] ||= (e) => void P(U)(),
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
			])) : P(_) ? (r(), F("section", Vc, [...n[12] ||= [x("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [x("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), x("strong", null, "正在加载工作区详情…")], -1)]])) : f("", !0),
			x("div", Hc, [x("div", Uc, [x("button", {
				type: "button",
				role: "tab",
				class: y(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: n[8] ||= (e) => a("update:section", "members")
			}, [n[13] ||= x("span", null, "成员", -1), x("span", Gc, S(P(w) ? P(et)(P(w).confirmed_member_count, "待同步") : "—"), 1)], 10, Wc), x("button", {
				type: "button",
				role: "tab",
				class: y(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: n[9] ||= (e) => a("update:section", "invitations")
			}, [n[14] ||= x("span", null, "邀请", -1), x("span", qc, [P(w) ? (r(), F(g, { key: 0 }, [I(S((P(w).processing_count ?? 0) > 0 ? `${P(et)(P(w).pending_invite_count, "待同步")} · 处理中 ${P(w).processing_count}` : P(et)(P(w).pending_invite_count, "待同步")), 1)], 64)) : (r(), F(g, { key: 1 }, [I("—")], 64))])], 10, Kc)])]),
			l(Ic, {
				placement: "tasks",
				team: P(w),
				error: P(v),
				actions: P(T),
				callbacks: e.callbacks,
				"sync-disabled": P(H),
				reverifying: P(B),
				"show-permission-banner": P(D),
				"permission-banner-message": P(O),
				"tracked-tasks": P(V)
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
			e.section === "members" ? (r(), b(Ls, {
				key: 2,
				ref_key: "membersTabRef",
				ref: c,
				api: e.api,
				"team-id": e.teamId,
				team: P(w),
				visible: P(p) && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: P(K),
				onMemberLeaveAccepted: P(te),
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
			])) : (r(), b(Aa, {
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
}), Yc = ["aria-busy"], Xc = { class: "tm-dialog__head" }, Zc = { class: "tm-dialog__desc" }, Qc = { class: "tm-mono" }, $c = ["disabled"], el = { class: "tm-banner tm-banner--info" }, tl = { class: "tm-banner__copy" }, nl = { class: "tm-field" }, rl = ["placeholder", "disabled"], il = { class: "tm-field__hint" }, al = { class: "tm-field" }, ol = ["disabled"], sl = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, cl = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ll = { class: "tm-banner__copy" }, ul = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, dl = { class: "tm-field__hint" }, fl = { class: "tm-dialog__foot-right" }, pl = ["disabled"], ml = ["disabled"], hl = /* @__PURE__ */ n({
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
		H(o, () => a.value, () => n.visible);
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
					d.value = e.message || Q(e.code);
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
		}, [x("div", Xc, [x("div", null, [
			n[3] ||= x("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			n[4] ||= x("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			x("p", Zc, [e.team ? (r(), F(g, { key: 0 }, [
				n[2] ||= I(" 工作区：", -1),
				x("strong", Qc, S(e.team.workspace_id), 1),
				I(" · 远端名称「" + S(e.team.name || "未返回") + "」 ", 1)
			], 64)) : f("", !0)])
		]), x("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: l.value,
			onClick: b
		}, " × ", 8, $c)]), x("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: T(y, ["prevent"])
		}, [
			x("div", el, [x("div", tl, [
				x("span", null, [n[5] ||= I(" 当前远端已购席位：", -1), x("strong", null, S(h.value), 1)]),
				n[6] ||= x("span", null, "·", -1),
				n[7] ||= x("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			x("label", nl, [
				n[8] ||= x("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				j(x("input", {
					"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: l.value
				}, null, 8, rl), [[A, s.value]]),
				x("span", il, " 留空将清除自定义别名，恢复展示远端工作区名称「" + S(e.team?.name || "未返回") + "」。 ", 1)
			]),
			x("label", al, [
				n[9] ||= x("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				j(x("input", {
					"onUpdate:modelValue": n[1] ||= (e) => c.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: l.value
				}, null, 8, ol), [[A, c.value]]),
				n[10] ||= x("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (r(), F("div", sl, [...n[11] ||= [x("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : f("", !0),
			d.value ? (r(), F("div", cl, [x("div", ll, S(d.value), 1)])) : f("", !0),
			x("div", ul, [x("span", dl, [e.team ? (r(), F(g, { key: 0 }, [I("当前修订版本 v" + S(e.team.revision), 1)], 64)) : f("", !0)]), x("div", fl, [x("button", {
				type: "button",
				class: "tm-btn",
				disabled: l.value,
				onClick: b
			}, S(p.value ? "关闭并刷新" : "取消"), 9, pl), x("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: l.value || !e.team
			}, S(l.value ? "保存中…" : "保存修改"), 9, ml)])])
		], 32)], 40, Yc));
	}
}), gl = ["aria-busy"], _l = { class: "tm-dialog__head" }, vl = { class: "tm-dialog__desc" }, yl = { class: "tm-field" }, bl = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], xl = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Sl = { class: "tm-banner__copy" }, Cl = { class: "tm-dialog__foot" }, wl = { class: "tm-dialog__foot-right" }, Tl = ["disabled"], El = /* @__PURE__ */ n({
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
		H(a, () => o.value, () => n.visible);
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
			x("div", _l, [x("div", null, [
				n[1] ||= x("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				n[2] ||= x("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				x("p", vl, [e.team ? (r(), F(g, { key: 0 }, [I("邀请加入「" + S(P(Ge)(e.team)) + "」", 1)], 64)) : f("", !0)])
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
				x("label", yl, [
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
					}, null, 8, bl), [[A, s.value]]),
					n[4] ||= x("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				l.value ? (r(), F("div", xl, [x("div", Sl, S(l.value), 1)])) : f("", !0)
			], 32),
			x("div", Cl, [n[6] ||= x("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), x("div", wl, [x("button", {
				type: "button",
				class: "tm-btn",
				onClick: v
			}, "取消"), x("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: c.value || !e.team
			}, S(c.value ? "提交中…" : "发送邀请"), 9, Tl)])])
		], 40, gl));
	}
}), Dl = 20;
function Ol(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function kl(e) {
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
function Al(e) {
	return e === "preparing" ? "正在准备" : Le(e);
}
function jl(e) {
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
	}), N = E(() => _.value?.page ?? 1), P = E(() => _.value?.pageSize ?? Dl);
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
function Ml(e, t) {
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
			if (Ol(e) || i.signal.aborted) return;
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
			if (Ol(e) || l.signal.aborted) return;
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
			let i = await be(e.api, {
				page: 1,
				pageSize: 50
			}, t.signal);
			if (t.signal.aborted || !n.value) return;
			r.value = i.items, i.items.length === 1 && (o.value = i.items[0].id, s.value = i.items[0], await b(i.items[0].id));
		} catch (e) {
			if (Ol(e) || t.signal.aborted) return;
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
async function Nl(e, t, n, r, i) {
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
function Pl(e, t) {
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
			let o = await Nl(e.api, r, c, {
				page: t,
				pageSize: l.value
			}, f.signal);
			if (f.signal.aborted || !n.value || i.value?.id !== c) return;
			i.value = o.request, a.value = o;
		} catch (e) {
			if (Ol(e) || f.signal.aborted) return;
			s.value = e instanceof Error ? e.message : "加载回执明细失败";
		} finally {
			d === f && (d = null, o.value = !1);
		}
	}
	return si({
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
function Fl(e, t, n, r) {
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
			if (Ol(e) || !v()) return;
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
function Il(e, t, n, r) {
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
				l.value = e.message || Q(e.code);
			} else l.value = e instanceof Error ? e.message : "发起加入请求失败";
		} finally {
			_ === s.value && (c.value = !1);
		}
	}
	return { confirmJoin: _ };
}
// src/features/teams/useTeamJoin.ts
function Ll(e, t) {
	let n = jl(e), { stage: r, availableTeams: i, teamsLoading: a, teamsError: o, selectedTeamId: s, selectedTeam: c, preview: l, previewLoading: d, previewError: f, inlineLimitInput: p, savingLimit: m, limitError: h, submitting: g, submitError: _, submitNotice: v, receipt: y, receiptItems: b, receiptLoading: x, receiptError: S, isActiveDialog: w, dialogEpoch: T } = n, E = Ml(e, n), { runPreview: D, selectAndLoadTeam: O, loadTeamOptions: k, abortTeam: A, abortPreview: j } = E, { loadReceiptPage: M, abortReceipt: N } = Pl(e, n), { saveInlinePlannedLimit: P, abortLimit: F } = Fl(e, n, t, D), { confirmJoin: I } = Il(e, n, t, {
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
	function ee() {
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
		requestClose: ee
	};
}
// src/features/teams/TeamJoinTeamPicker.vue?vue&type=script&setup=true&lang.ts
var Rl = {
	key: 0,
	class: "tm-field"
}, zl = ["value", "disabled"], Bl = { value: "" }, Vl = ["value"], Hl = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ul = { class: "tm-banner__copy" }, Wl = /* @__PURE__ */ n({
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
		return (t, i) => e.needsTeamPicker ? (r(), F("div", Rl, [
			i[2] ||= x("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
			x("select", {
				value: e.selectedTeamId,
				disabled: e.teamsLoading || e.submitting || e.savingLimit,
				"aria-label": "选择目标 Team",
				onChange: i[0] ||= (e) => n("teamDropdownChange", e)
			}, [x("option", Bl, S(e.teamsLoading ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (r(!0), F(g, null, o(e.availableTeams, (t) => (r(), F("option", {
				key: t.id,
				value: t.id
			}, S(t.display_name || t.name || t.workspace_id) + "（" + S(t.workspace_id) + " · 成员 " + S(e.formatNullableCount(t.confirmed_member_count, "待同步")) + "） ", 9, Vl))), 128))], 40, zl),
			e.teamsError ? (r(), F("div", Hl, [x("div", Ul, S(e.teamsError), 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[1] ||= (e) => n("retry")
			}, "重试")])) : f("", !0)
		])) : f("", !0);
	}
}), Gl = { class: "tm-field" }, Kl = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, ql = { class: "tm-field__label" }, Jl = { class: "tm-field__hint" }, Yl = { class: "tm-preview-grid" }, Xl = { class: "tm-preview-stat is-highlight" }, Zl = { class: "tm-preview-stat" }, Ql = { class: "tm-preview-stat" }, $l = { class: "tm-preview-stat" }, eu = { class: "tm-preview-stat" }, tu = { class: "tm-preview-stat" }, nu = { class: "tm-preview-stat" }, ru = /* @__PURE__ */ n({
	__name: "TeamJoinPreviewSummary",
	props: {
		preview: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		return (t, n) => (r(), F("section", Gl, [x("div", Kl, [x("span", ql, " 本次选定名单拆解（去重共 " + S(e.preview.counts.unique_count) + " 个） ", 1), x("span", Jl, " 最近同步：" + S(e.preview.team_last_synced_at ? e.formatDateTime(e.preview.team_last_synced_at) : "尚未同步"), 1)]), x("div", Yl, [
			x("div", Xl, [n[0] ||= x("span", null, "新加入目标", -1), x("strong", null, S(e.preview.counts.new_count), 1)]),
			x("div", Zl, [n[1] ||= x("span", null, "已有邀请直接续接", -1), x("strong", null, S(e.preview.counts.resume_invite_count), 1)]),
			x("div", Ql, [n[2] ||= x("span", null, "已是成员跳过", -1), x("strong", null, S(e.preview.counts.already_member_count), 1)]),
			x("div", $l, [n[3] ||= x("span", null, "同 Team 执行可复用", -1), x("strong", null, S(e.preview.counts.same_team_active_count), 1)]),
			x("div", eu, [n[4] ||= x("span", null, "已属其他Team跳过", -1), x("strong", null, S(e.preview.counts.another_team_count), 1)]),
			x("div", tu, [n[5] ||= x("span", null, "缺认证材料跳过", -1), x("strong", null, S(e.preview.counts.missing_auth_count), 1)]),
			x("div", nu, [n[6] ||= x("span", null, "账号不可用或身份变化", -1), x("strong", null, S(e.preview.counts.unavailable_count), 1)])
		])]));
	}
}), iu = { class: "tm-seat-meter__head" }, au = { class: "tm-badge tm-badge--neutral" }, ou = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, su = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, cu = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, lu = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, uu = ["disabled"], du = ["disabled"], fu = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, pu = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, mu = { class: "tm-banner__copy" }, hu = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, gu = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, _u = /* @__PURE__ */ n({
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
				x("div", iu, [n[2] ||= x("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), x("span", au, " 依据：" + S(e.teamCapacityBasisLabel(e.preview.capacity.basis)), 1)]),
				x("div", ou, [x("div", {
					class: "tm-seat-meter__fill",
					style: D({ width: `${e.meterOccupiedPercent}%` })
				}, null, 4), x("div", {
					class: "tm-seat-meter__fill--added",
					style: D({ width: `${e.meterAddedPercent}%` })
				}, null, 4)]),
				x("div", su, [x("span", null, [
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
			e.preview.capacity.blocking_reason_code === "team_limit_required" ? (r(), F("div", cu, [
				n[8] ||= x("div", { class: "tm-banner__copy" }, [x("strong", null, "需先设置本地计划人数上限："), x("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
				x("div", lu, [j(x("input", {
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
				}, null, 8, uu), [[A, a.value]]), x("button", {
					type: "button",
					class: "tm-btn tm-btn--primary tm-btn--sm",
					disabled: e.savingLimit,
					onClick: n[1] ||= (e) => i("saveInlinePlannedLimit")
				}, S(e.savingLimit ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, du)]),
				e.limitError ? (r(), F("span", fu, S(e.limitError), 1)) : f("", !0)
			])) : !e.preview.capacity.can_submit && e.preview.capacity.blocking_reason_code ? (r(), F("div", pu, [x("div", mu, S(e.teamReasonLabel(e.preview.capacity.blocking_reason_code)), 1)])) : f("", !0),
			e.needsCapacityWait ? (r(), F("div", hu, [...n[9] ||= [x("div", { class: "tm-banner__copy" }, "请求受理后将等待可用席位，不会超额增购。", -1)]])) : f("", !0),
			e.preview.requires_sync ? (r(), F("div", gu, [...n[10] ||= [x("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : f("", !0)
		], 64));
	}
}), vu = { class: "tm-preview-grid" }, yu = { class: "tm-preview-stat" }, bu = { class: "tm-preview-stat is-highlight" }, xu = { class: "tm-preview-stat" }, Su = { class: "tm-preview-stat" }, Cu = { class: "tm-preview-stat" }, wu = ["disabled"], Tu = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Eu = { class: "tm-banner__copy" }, Du = ["aria-busy"], Ou = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, ku = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Au = { class: "tm-cell-primary" }, ju = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Mu = { class: "tm-cell-sub" }, Nu = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, Pu = ["onClick"], Fu = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Iu = ["disabled"], Lu = { class: "tm-field__hint tm-tabular" }, Ru = ["disabled"], zu = /* @__PURE__ */ n({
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
			x("div", vu, [
				x("div", yu, [i[3] ||= x("span", null, "待处理", -1), x("strong", null, S(e.receipt.counts.pending_count), 1)]),
				x("div", bu, [i[4] ||= x("span", null, "已受理（含复用）", -1), x("strong", null, S(e.receipt.counts.accepted_count), 1)]),
				x("div", xu, [i[5] ||= x("span", null, "复用进行中", -1), x("strong", null, S(e.receipt.counts.reused_count), 1)]),
				x("div", Su, [i[6] ||= x("span", null, "跳过", -1), x("strong", null, S(e.receipt.counts.skipped_count), 1)]),
				x("div", Cu, [i[7] ||= x("span", null, "受理失败", -1), x("strong", null, S(e.receipt.counts.failed_count), 1)])
			]),
			x("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.receiptLoading,
				onClick: i[0] ||= (t) => n("loadReceiptPage", e.receiptPage)
			}, S(e.receiptLoading ? "正在刷新回执…" : "刷新回执"), 9, wu),
			e.receiptError ? (r(), F("div", Tu, [x("div", Eu, S(e.receiptError), 1)])) : f("", !0),
			x("div", {
				class: "tm-candidate-list",
				style: { "max-height": "280px" },
				"aria-busy": e.receiptLoading
			}, [e.receiptItems?.items.length ? f("", !0) : (r(), F("div", Ou, " 当前页暂无明细条目。 ")), (r(!0), F(g, null, o(e.receiptItems?.items ?? [], (t) => (r(), F("div", {
				key: t.ordinal,
				class: "tm-candidate-row"
			}, [x("div", ku, [x("div", Au, [i[8] ||= x("span", null, "目标账号", -1), x("span", ju, S(t.account_id ? `#${t.account_id}` : `目标 ${t.ordinal + 1}`), 1)]), x("div", Mu, S(t.message || (t.reason_code ? e.teamReasonLabel(t.reason_code) : "等待后台处理")), 1)]), x("div", Nu, [x("span", { class: y(["tm-badge", `tm-badge--${e.receiptOutcomeBadge(t.acceptance_status).tone}`]) }, S(e.receiptOutcomeBadge(t.acceptance_status).label), 3), t.task_id ? (r(), F("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				onClick: (e) => n("openTask", t.task_id, t.run_id)
			}, " 查看任务 ", 8, Pu)) : f("", !0)])]))), 128))], 8, Du),
			e.receiptTotalPages > 1 ? (r(), F("div", Fu, [
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage <= 1 || e.receiptLoading,
					onClick: i[1] ||= (t) => n("loadReceiptPage", e.receiptPage - 1)
				}, " 上一页 ", 8, Iu),
				x("span", Lu, " 第 " + S(e.receiptPage) + " / " + S(e.receiptTotalPages) + " 页（共 " + S(e.receiptItems?.total ?? e.receipt.counts.unique_count) + " 条） ", 1),
				x("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage >= e.receiptTotalPages || e.receiptLoading,
					onClick: i[2] ||= (t) => n("loadReceiptPage", e.receiptPage + 1)
				}, " 下一页 ", 8, Ru)
			])) : f("", !0)
		], 64));
	}
}), Bu = ["aria-busy"], Vu = { class: "tm-dialog__head" }, Hu = { class: "tm-dialog__kicker" }, Uu = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, Wu = { class: "tm-mono" }, Gu = { class: "tm-dialog__desc" }, Ku = { class: "tm-mono" }, qu = ["disabled"], Ju = {
	key: 0,
	class: "tm-dialog__body"
}, Yu = {
	key: 0,
	class: "tm-banner tm-banner--info",
	role: "status"
}, Xu = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Zu = { class: "tm-banner__copy" }, Qu = {
	key: 3,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, $u = { class: "tm-banner__copy" }, ed = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, td = { class: "tm-banner__copy" }, nd = {
	key: 1,
	class: "tm-dialog__body"
}, rd = { class: "tm-dialog__foot" }, id = { class: "tm-dialog__foot-right" }, ad = ["disabled"], od = ["disabled"], sd = { class: "tm-field__hint" }, cd = { class: "tm-dialog__foot-right" }, ld = /* @__PURE__ */ n({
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
		H(a, () => n.open && n.visible, () => n.visible);
		let { stage: o, availableTeams: s, teamsLoading: c, teamsError: u, selectedTeamId: d, selectedTeam: p, preview: m, previewLoading: h, previewError: _, inlineLimitInput: v, savingLimit: b, limitError: C, submitting: w, submitError: E, submitNotice: D, receipt: O, receiptItems: A, receiptLoading: j, receiptError: M, needsTeamPicker: N, effectiveTeamId: L, canConfirmJoin: R, meterOccupiedPercent: z, meterAddedPercent: ee, remainingAfterSubmit: B, needsCapacityWait: V, meterToneClass: U, receiptPage: W, receiptTotalPages: G, onTeamDropdownChange: K, selectAndLoadTeam: te, loadTeamOptions: ne, runPreview: q, saveInlinePlannedLimit: J, confirmJoin: Y, loadReceiptPage: X, requestClose: Z } = Ll(n, i);
		function re(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Z();
		}
		return (t, n) => (r(), F("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": P(w) || P(b) || P(h) || P(j),
			onCancel: n[9] ||= T((...e) => P(Z) && P(Z)(...e), ["prevent"]),
			onClick: re
		}, [
			x("div", Vu, [x("div", null, [
				x("p", Hu, S(P(o) === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				x("h3", Uu, [I(S(P(o) === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), P(o) === "receipt" && P(O) ? (r(), F(g, { key: 0 }, [x("span", Wu, "#" + S(P(O).id), 1), x("span", {
					class: y(["tm-badge", `tm-badge--${P(Re)(P(O).status)}`]),
					role: "status"
				}, S(P(Al)(P(O).status)), 3)], 64)) : f("", !0)]),
				x("p", Gu, [P(p) ? (r(), F(g, { key: 0 }, [
					n[10] ||= I(" 目标工作区：", -1),
					x("strong", null, S(P(p).display_name || P(p).name || P(p).workspace_id), 1),
					n[11] ||= I(" （", -1),
					x("span", Ku, S(P(p).workspace_id), 1),
					n[12] ||= I("） ", -1)
				], 64)) : (r(), F(g, { key: 1 }, [I(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), x("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: P(w) || P(b),
				onClick: n[0] ||= (...e) => P(Z) && P(Z)(...e)
			}, " × ", 8, qu)]),
			P(o) === "preview" ? (r(), F("div", Ju, [
				l(Wl, {
					"needs-team-picker": P(N),
					"selected-team-id": P(d),
					"teams-loading": P(c),
					submitting: P(w),
					"saving-limit": P(b),
					"available-teams": P(s),
					"teams-error": P(u),
					"format-nullable-count": P(et),
					onTeamDropdownChange: P(K),
					onRetry: n[1] ||= (t) => e.target?.targetTeamId ? P(te)(e.target.targetTeamId) : P(ne)()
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
				P(h) ? (r(), F("div", Yu, [...n[13] ||= [x("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : f("", !0),
				P(_) ? (r(), F("div", Xu, [x("div", Zu, S(P(_)), 1), P(L) ? (r(), F("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[2] ||= (e) => P(q)(P(L))
				}, " 重新核算 ")) : f("", !0)])) : f("", !0),
				P(m) ? (r(), F(g, { key: 2 }, [l(ru, {
					preview: P(m),
					"format-date-time": e.formatDateTime
				}, null, 8, ["preview", "format-date-time"]), l(_u, {
					preview: P(m),
					"meter-tone-class": P(U),
					"meter-occupied-percent": P(z),
					"meter-added-percent": P(ee),
					"remaining-after-submit": P(B),
					"needs-capacity-wait": P(V),
					"inline-limit-input": P(v),
					"saving-limit": P(b),
					"limit-error": P(C),
					"format-nullable-count": P(et),
					"team-capacity-basis-label": P($e),
					"team-reason-label": P(Q),
					"onUpdate:inlineLimitInput": n[3] ||= (e) => v.value = e,
					onSaveInlinePlannedLimit: P(J)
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
				P(D) ? (r(), F("div", Qu, [x("div", $u, S(P(D)), 1)])) : f("", !0),
				P(E) ? (r(), F("div", ed, [x("div", td, S(P(E)), 1)])) : f("", !0)
			])) : P(O) ? (r(), F("div", nd, [l(zu, {
				receipt: P(O),
				"receipt-items": P(A),
				"receipt-loading": P(j),
				"receipt-error": P(M),
				"receipt-page": P(W),
				"receipt-total-pages": P(G),
				"receipt-outcome-badge": P(kl),
				"team-reason-label": P(Q),
				onLoadReceiptPage: P(X),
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
			x("div", rd, [P(o) === "preview" ? (r(), F(g, { key: 0 }, [n[14] ||= x("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), x("div", id, [x("button", {
				type: "button",
				class: "tm-btn",
				disabled: P(w) || P(b),
				onClick: n[5] ||= (...e) => P(Z) && P(Z)(...e)
			}, " 取消 ", 8, ad), x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !P(R),
				onClick: n[6] ||= (...e) => P(Y) && P(Y)(...e)
			}, S(P(w) ? "正在受理…" : "确认发起加入"), 9, od)])], 64)) : (r(), F(g, { key: 1 }, [x("span", sd, " 共请求 " + S(P(O)?.counts.requested_count ?? 0) + " 个目标账号 ", 1), x("div", cd, [P(L) ? (r(), F("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: n[7] ||= (e) => i("openTeamDetail", P(L))
			}, " 进入 Team 邀请列表追踪 ")) : f("", !0), x("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: n[8] ||= (...e) => P(Z) && P(Z)(...e)
			}, "完成并关闭")])], 64))])
		], 40, Bu));
	}
});
// src/features/teams/useTeamsList.ts
function ud(e, t) {
	let n = Wn(() => e.visible), r = _({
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
	let h = Ln(r, V, m), g = E(() => o.value.length > 0 && o.value.every((e) => d.value.has(e.id))), v = E(() => !g.value && o.value.some((e) => d.value.has(e.id)));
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
			label: `母号角色：${$(r.filters.role)}`,
			removeLabel: "清除母号角色筛选"
		}), r.filters.lastSyncStatus && e.push({
			key: "lastSyncStatus",
			label: `同步状态：${Xe(r.filters.lastSyncStatus)}`,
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
	let { searchDraft: A, setSearchDraft: j, resetSearchDraft: M, submitSearch: N, flushPendingSearch: P, compositionStart: F, compositionEnd: I } = Rn(() => r.filters.q, O);
	function L() {
		M(), r.filters.q && O("");
	}
	function R(e) {
		r.filters.role = e, r.page = 1, t.closeFilters(), h.scheduleRead();
	}
	function z(e) {
		r.filters.lastSyncStatus = e, r.page = 1, t.closeFilters(), h.scheduleRead();
	}
	function ee(e) {
		e !== r.page && (t.closeMenu(), h.setPage(e));
	}
	function B(e) {
		e !== r.pageSize && (t.closeMenu(), h.setSize(e));
	}
	async function V(s = {}) {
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
			let n = await h.readPage((t) => ye(e.api, {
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
			o.value = n.outOfRange ? [] : r.items, n.outOfRange && (a.value = In), c.value = r.total, t.onResult(o.value), r.facets && Object.keys(r.facets).length > 0 && (l.value = r.facets);
		} catch (e) {
			if (!_()) return;
			let t = e instanceof Error ? e.message : "加载 Team 工作区列表失败";
			s.silent || (a.value = t);
		} finally {
			f === u && (f = null), d === p && (i.value = !1);
		}
	}
	function H(e) {
		d.value = new Set([...d.value].filter((t) => t !== e)), o.value = o.value.filter((t) => t.id !== e), c.value = Math.max(0, c.value - 1);
	}
	return si({
		visible: () => e.visible,
		shouldPoll: () => o.value.some(it),
		onPoll: () => V({
			silent: !0,
			includeFacets: !1
		}),
		onResume: !1,
		intervalMs: 3e3
	}), s(() => {
		V();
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
		handlePageChange: ee,
		handleSizeChange: B,
		fetchList: V,
		removeDeleted: H
	};
}
// src/features/teams/useTeamsListActions.ts
function dd(e, t) {
	let n = k(!1), r = k(/* @__PURE__ */ new Set());
	async function i(n) {
		if (r.value.has(n.id)) return;
		let i = new Set(r.value);
		i.add(n.id), r.value = i;
		try {
			let r = await e.api.syncTeam(n.id);
			e.callbacks.notify(r.reused ? `工作区「${Ge(n)}」已有进行中的同步任务` : `已启动工作区「${Ge(n)}」同步`), await t.fetchList({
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
var fd = {
	scope: "col",
	class: "ui-col-check"
}, pd = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], md = { scope: "col" }, hd = { scope: "col" }, gd = { class: "list-filter-options" }, _d = { class: "list-filter-option" }, vd = ["checked"], yd = [
	"value",
	"checked",
	"onChange"
], bd = { key: 0 }, xd = { class: "list-filter-actions" }, Sd = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, Cd = {
	scope: "col",
	title: "远端待接受的邀请数"
}, wd = { scope: "col" }, Td = { scope: "col" }, Ed = { scope: "col" }, Dd = { class: "list-filter-options" }, Od = { class: "list-filter-option" }, kd = ["checked"], Ad = [
	"value",
	"checked",
	"onChange"
], jd = { key: 0 }, Md = { class: "list-filter-actions" }, Nd = /* @__PURE__ */ n({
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
			x("th", fd, [e.mobileFilters ? f("", !0) : (r(), F("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, pd))]),
			x("th", md, [n[23] ||= I(" 工作区 ", -1), l(Z, {
				label: "工作区",
				onStart: n[1] ||= (e) => i("resize", 1, e),
				onNudge: n[2] ||= (e) => i("nudge", 1, e)
			})]),
			x("th", hd, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "管理母号",
				active: !!e.filters.role,
				summary: e.filters.role ? P($)(e.filters.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[6] ||= (e) => i("filter", e ? "role" : null)
			}, {
				default: a(() => [x("fieldset", gd, [
					n[25] ||= x("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
					x("label", _d, [x("input", {
						type: "radio",
						name: "team-role",
						value: "",
						checked: !e.filters.role,
						onChange: n[3] ||= (e) => i("role", "")
					}, null, 40, vd), n[24] ||= x("span", null, "全部角色", -1)]),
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
						}, null, 40, yd),
						x("span", null, S(t.label), 1),
						u("role", t.value) === null ? f("", !0) : (r(), F("small", bd, S(u("role", t.value)), 1))
					])), 64))
				]), x("div", xd, [x("button", {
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
			])], 8, ["to", "disabled"])), l(Z, {
				label: "管理母号",
				onStart: n[7] ||= (e) => i("resize", 2, e),
				onNudge: n[8] ||= (e) => i("nudge", 2, e)
			})]),
			x("th", Sd, [n[26] ||= I(" 已确认 ", -1), l(Z, {
				label: "已确认成员",
				onStart: n[9] ||= (e) => i("resize", 3, e),
				onNudge: n[10] ||= (e) => i("nudge", 3, e)
			})]),
			x("th", Cd, [n[27] ||= I(" 待接受 ", -1), l(Z, {
				label: "待接受邀请",
				onStart: n[11] ||= (e) => i("resize", 4, e),
				onNudge: n[12] ||= (e) => i("nudge", 4, e)
			})]),
			x("th", wd, [n[28] ||= I(" 处理中 ", -1), l(Z, {
				label: "处理中",
				onStart: n[13] ||= (e) => i("resize", 5, e),
				onNudge: n[14] ||= (e) => i("nudge", 5, e)
			})]),
			x("th", Td, [n[29] ||= I(" 席位 / 上限 ", -1), l(Z, {
				label: "席位 / 上限",
				onStart: n[15] ||= (e) => i("resize", 6, e),
				onNudge: n[16] ||= (e) => i("nudge", 6, e)
			})]),
			x("th", Ed, [(r(), b(v, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(K, {
				label: "最近同步",
				active: !!e.filters.lastSyncStatus,
				summary: e.filters.lastSyncStatus ? P(Xe)(e.filters.lastSyncStatus) : "",
				open: e.visible && e.openFilter === "lastSyncStatus",
				"onUpdate:open": n[20] ||= (e) => i("filter", e ? "lastSyncStatus" : null)
			}, {
				default: a(() => [x("fieldset", Dd, [
					n[31] ||= x("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
					x("label", Od, [x("input", {
						type: "radio",
						name: "team-sync",
						value: "",
						checked: !e.filters.lastSyncStatus,
						onChange: n[17] ||= (e) => i("sync-status", "")
					}, null, 40, kd), n[30] ||= x("span", null, "全部同步状态", -1)]),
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
						}, null, 40, Ad),
						x("span", null, S(t.label), 1),
						u("lastSyncStatus", t.value) === null ? f("", !0) : (r(), F("small", jd, S(u("lastSyncStatus", t.value)), 1))
					])), 64))
				]), x("div", Md, [x("button", {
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
			])], 8, ["to", "disabled"])), l(Z, {
				label: "最近同步",
				onStart: n[21] ||= (e) => i("resize", 7, e),
				onNudge: n[22] ||= (e) => i("nudge", 7, e)
			})]),
			n[32] ||= x("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Pd = { class: "ui-col-check" }, Fd = ["aria-label", "checked"], Id = { "data-label": "工作区" }, Ld = { class: "tm-workspace-identity" }, Rd = { class: "tm-workspace-copy" }, zd = { class: "tm-workspace-title-row" }, Bd = ["title"], Vd = { class: "tm-workspace-sub" }, Hd = ["title"], Ud = { class: "tm-workspace-sub" }, Wd = ["aria-label"], Gd = { "data-label": "管理母号" }, Kd = { class: "tm-cell-stack" }, qd = { class: "tm-cell-primary" }, Jd = ["title"], Yd = { key: 1 }, Xd = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, Zd = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Qd = { "data-label": "已确认成员" }, $d = { class: "tm-metric-cell" }, ef = { "data-label": "待接受邀请" }, tf = { class: "tm-metric-cell" }, nf = { "data-label": "处理中" }, rf = { class: "tm-metric-cell" }, af = { "data-label": "席位 / 上限" }, of = { class: "tm-cell-stack" }, sf = { class: "tm-cell-primary" }, cf = { class: "tm-cell-sub" }, lf = { "data-label": "最近同步" }, uf = { class: "tm-cell-stack" }, df = { class: "tm-cell-primary" }, ff = {
	key: 0,
	class: "tm-badge__dot"
}, pf = { class: "tm-cell-sub tm-tabular" }, mf = { "data-label": "操作" }, hf = { class: "tm-row-actions" }, gf = ["disabled"], _f = ["data-team-more"], vf = /* @__PURE__ */ n({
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
			x("td", Pd, [x("input", {
				type: "checkbox",
				"aria-label": `选择工作区 ${P(Ge)(e.team)}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.team.id, t.target.checked)
			}, null, 40, Fd)]),
			x("td", Id, [x("div", Ld, [x("div", {
				class: "tm-workspace-avatar",
				style: D({ "--tm-hue": String(P(nt)(e.team.workspace_id)) }),
				"aria-hidden": "true"
			}, S(P(rt)(P(Ge)(e.team))), 5), x("div", Rd, [
				x("div", zd, [x("button", {
					type: "button",
					class: "tm-workspace-name-btn",
					title: P(Ge)(e.team),
					onClick: o[1] ||= (t) => n("open-detail", e.team.id, "members")
				}, S(P(Ge)(e.team)), 9, Bd)]),
				x("div", Vd, [x("span", {
					class: "tm-mono",
					title: e.team.workspace_id
				}, S(e.team.workspace_id), 9, Hd)]),
				x("div", Ud, [x("span", { class: y(["tm-badge", i(P(De)(e.team.availability?.status))]) }, S(P(Ee)(e.team.availability?.status)), 3)]),
				e.team.last_sync_status === "failed" || P(Oe)(e.team) ? (r(), F("div", {
					key: 0,
					class: y(["tm-cell-sub tm-availability-reason", { "is-danger": e.team.last_sync_status === "failed" }])
				}, S(e.team.last_sync_status === "failed" ? P(ke)(e.team) : P(Oe)(e.team)), 3)) : f("", !0),
				e.team.latest_sync_task?.task_id ? (r(), F("button", {
					key: 1,
					type: "button",
					class: "tm-link-btn tm-tabular",
					"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
					onClick: o[2] ||= (t) => n("task", e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
				}, " 同步任务 #" + S(e.team.latest_sync_task.task_id), 9, Wd)) : f("", !0)
			])])]),
			x("td", Gd, [x("div", Kd, [x("div", qd, [e.team.manager_account.id ? (r(), F("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn",
				title: e.team.manager_account.email || void 0,
				onClick: o[3] ||= (t) => n("account", e.team.manager_account.id)
			}, S(e.team.manager_account.email || `#${e.team.manager_account.id}`), 9, Jd)) : (r(), F("span", Yd, S(e.team.manager_account.email || "—"), 1))]), x("div", Xd, [x("span", { class: y(["tm-badge", i(P(Je)(e.team.role))]) }, S(P($)(e.team.role)), 3), e.team.manager_account.archived ? (r(), F("span", Zd, "已归档")) : f("", !0)])])]),
			x("td", Qd, [x("div", $d, [x("span", { class: y(["tm-metric-val", { "is-null": e.team.confirmed_member_count === null }]) }, S(P(et)(e.team.confirmed_member_count, "待同步")), 3)])]),
			x("td", ef, [x("div", tf, [x("span", { class: y(["tm-metric-val", { "is-null": e.team.pending_invite_count === null }]) }, S(P(et)(e.team.pending_invite_count, "待同步")), 3)])]),
			x("td", nf, [x("div", rf, [x("span", { class: y(["tm-metric-val", { "is-processing": (e.team.processing_count ?? 0) > 0 }]) }, S(P(et)(e.team.processing_count, "—")), 3)])]),
			x("td", af, [x("div", of, [x("div", sf, [x("span", null, S(P(tt)(e.team).primary), 1)]), x("div", cf, [x("span", { class: y(["tm-badge", i(P(tt)(e.team).tone)]) }, S(P(tt)(e.team).secondary), 3)])])]),
			x("td", lf, [x("div", uf, [x("div", df, [x("span", { class: y(["tm-badge", i(P(Ze)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), F("span", ff)) : f("", !0), I(" " + S(P(Xe)(e.team.last_sync_status)), 1)], 2)]), x("div", pf, S(e.team.last_synced_at ? e.formatDateTime(e.team.last_synced_at) : "暂无成功快照"), 1)])]),
			x("td", mf, [x("div", hf, [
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
				}, S(e.syncing ? "同步中" : "同步"), 9, gf),
				l(P(oe), {
					open: e.visible && e.openActionId === e.team.id,
					modal: !1,
					"onUpdate:open": o[12] ||= (t) => n("menu", t ? e.team.id : null)
				}, {
					default: a(() => [l(P(ce), { "as-child": "" }, {
						default: a(() => [x("button", {
							type: "button",
							class: "tm-inline-menu-trigger",
							"data-team-more": e.team.id,
							"aria-label": "更多操作"
						}, " ··· ", 8, _f)]),
						_: 1
					}), l(P(le), null, {
						default: a(() => [l(P(se), {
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
}), yf = ["aria-busy"], bf = /* @__PURE__ */ n({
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
		let n = e, { mobileFilters: i, selection: s } = _i(n, "全选当前页工作区", () => !n.items.length), c = t, { widths: u, total: d, resize: p, resizeWithKeyboard: m } = X({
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
		return (t, n) => (r(), F(g, null, [l(J, w({ breakpoint: 680 }, P(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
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
			l(Nd, {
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
			x("tbody", null, [(r(!0), F(g, null, o(e.items, (t) => (r(), b(vf, {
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
			]))), 128)), e.items.length ? f("", !0) : (r(), b(Y, {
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
		], 4)], 40, yf)], 64));
	}
}), xf = ["aria-busy"], Sf = { class: "tm-dialog__head" }, Cf = ["disabled"], wf = {
	key: 0,
	class: "tm-cell-stack"
}, Tf = { class: "tm-field__hint tm-mono" }, Ef = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Df = { class: "tm-banner__copy" }, Of = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, kf = { class: "tm-dialog__foot-right" }, Af = ["disabled"], jf = ["disabled"], Mf = /* @__PURE__ */ n({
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
		H(a, () => o.value, () => n.visible);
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
		}, [x("div", Sf, [n[0] ||= x("div", null, [x("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), x("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), x("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: s.value,
			onClick: h
		}, " × ", 8, Cf)]), x("form", {
			class: "tm-dialog__body",
			onSubmit: T(g, ["prevent"])
		}, [
			e.team ? (r(), F("div", wf, [x("strong", null, S(P(Ge)(e.team)), 1), x("span", Tf, S(e.team.workspace_id), 1)])) : f("", !0),
			n[2] ||= x("div", { class: "tm-banner tm-banner--warning" }, [x("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, " 将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。 ")], -1),
			c.value ? (r(), F("div", Ef, [x("div", Df, S(c.value), 1)])) : f("", !0),
			x("div", Of, [n[1] ||= x("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), x("div", kf, [x("button", {
				type: "button",
				class: "tm-btn",
				disabled: s.value,
				onClick: h
			}, S(l.value ? "关闭并刷新" : "取消"), 9, Af), x("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: s.value || !e.team || l.value
			}, S(s.value ? "删除中…" : "确认删除"), 9, jf)])])
		], 32)], 40, xf));
	}
}), Nf = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, Pf = { class: "ui-list-count" }, Ff = { key: 0 }, If = { class: "tm-search-box" }, Lf = ["value"], Rf = ["disabled"], zf = ["disabled"], Bf = {
	key: 0,
	class: "ui-list-bulkbar"
}, Vf = { class: "ui-list-bulkbar__count" }, Hf = /* @__PURE__ */ n({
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
		let y = ud(o, {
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
		}), { query: b, searchDraft: w, loading: T, error: E, items: D, total: O, facets: A, selectedIds: j, pageSelected: M, pageIndeterminate: N, activeFilterChips: L, isFiltered: R, toggleSelectAllPage: z, toggleSelectRow: ee, clearSelection: B, removeFilter: V, clearAllFilters: H, clearSearch: U, applyRoleFilter: W, applySyncStatusFilter: G, handlePageChange: K, handleSizeChange: J, fetchList: Y, submitSearch: X, setSearchDraft: Z, compositionStart: re, compositionEnd: ie } = y, { bulkSyncing: ae, syncingIds: oe, handleSyncOne: se, handleBulkSync: ce } = dd(o, y);
		function le(e) {
			_(), o.callbacks.openTasksForTeam(e.id, Ge(e));
		}
		function ue(e) {
			_(), c("open-edit", e);
		}
		function de(e) {
			_(), c("open-change-manager", e);
		}
		function fe(e) {
			g = m.value?.querySelector(`[data-team-more="${e.id}"]`) ?? null, _(), p.value = { ...e };
		}
		function pe() {
			p.value = null, t(() => {
				o.visible && (g?.isConnected ? g : m.value?.querySelector(".ui-table-scroll"))?.focus(), g = null;
			});
		}
		async function me(e) {
			let t = p.value ? Ge(p.value) : e;
			y.removeDeleted(e), o.callbacks.notify(`已删除工作区「${t}」的本地管理记录`), await Y();
		}
		return C(() => {
			window.removeEventListener("scroll", v, !0), window.removeEventListener("resize", _);
		}), n({ refresh: (e) => Y({
			silent: e?.silent,
			includeFacets: !e?.silent
		}) }), (t, n) => (r(), F("div", {
			ref_key: "listRootRef",
			ref: m,
			class: "tm-root"
		}, [x("section", Nf, [
			l(q, { filtered: P(R) }, {
				actions: a(() => [
					x("button", {
						type: "button",
						class: "tm-btn",
						disabled: !P(j).size || P(ae),
						onClick: n[5] ||= (e) => void P(ce)()
					}, S(P(ae) ? "同步提交中…" : "同步选中"), 9, Rf),
					x("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P(T),
						onClick: n[6] ||= (e) => void P(Y)()
					}, S(P(T) ? "刷新中…" : "刷新"), 9, zf),
					x("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: n[7] ||= (e) => c("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: a(() => [
					x("span", Pf, [I(" 共 " + S(P(O).toLocaleString()) + " 个工作区 ", 1), P(j).size ? (r(), F("small", Ff, "已选 " + S(P(j).size) + " 项", 1)) : f("", !0)]),
					x("div", If, [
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
							onInput: n[0] ||= (...e) => P(Z) && P(Z)(...e),
							onKeydown: n[1] ||= h((...e) => P(X) && P(X)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => P(re) && P(re)(...e),
							onCompositionend: n[3] ||= (...e) => P(ie) && P(ie)(...e)
						}, null, 40, Lf),
						P(w) ? (r(), F("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => P(U) && P(U)(...e)
						}, " × ")) : f("", !0)
					]),
					l(te, {
						items: P(L),
						onRemove: P(V)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			P(j).size ? (r(), F("div", Bf, [x("span", Vf, "已跨页选中 " + S(P(j).size) + " 个工作区", 1), x("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => P(B) && P(B)(...e)
			}, " 清空选择 ")])) : f("", !0),
			l(bf, {
				items: P(D),
				filters: P(b).filters,
				facets: P(A),
				"selected-ids": P(j),
				"syncing-ids": P(oe),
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
				onSelect: P(ee),
				onRole: P(W),
				onSyncStatus: P(G),
				onFilter: n[9] ||= (e) => u.value = e,
				onCloseMenu: _,
				onRefresh: n[10] ||= (e) => void P(Y)(),
				onClearFilters: P(H),
				onOpenBind: n[11] ||= (e) => c("open-bind"),
				onOpenDetail: n[12] ||= (e, t) => c("open-detail", e, t),
				onOpenJoin: n[13] ||= (e) => c("open-join", e),
				onSync: n[14] ||= (e) => void P(se)(e),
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
			l(ne, {
				page: P(b).page,
				size: P(b).pageSize,
				total: P(O),
				busy: P(T),
				label: "Team 工作区列表分页",
				"onUpdate:page": P(K),
				"onUpdate:size": P(J)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]), l(Mf, {
			api: e.api,
			team: p.value,
			open: !!p.value,
			visible: e.visible,
			onClose: pe,
			onDeleted: n[18] ||= (e) => void me(e),
			onConflict: n[19] ||= (e) => void P(Y)({ silent: !0 })
		}, null, 8, [
			"api",
			"team",
			"open",
			"visible"
		])], 512));
	}
});
// src/features/teams/useTeamsNavigation.ts
function Uf(e) {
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
function Wf(e) {
	let { listRef: n } = e, r = Uf(e.initialNavigation), i = k(r.view), a = k(r.team_id ?? null), o = k(r.section ?? "members"), s = k({}), c = E(() => a.value && s.value[a.value] || ""), l = k(0), u = m(null);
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
		let p = Uf(r), m = i.value === "list";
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
function Gf(e) {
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
var Kf = { class: "tm-page-shell" }, qf = /* @__PURE__ */ n({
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
		let n = e, i = k(n.initialVisible), a = k(null), o = k(null), s = Wf({
			initialNavigation: n.initialNavigation,
			callbacks: () => n.callbacks,
			listRef: a,
			closeExternalInviteForNavigation: (e) => S.closeExternalInviteForNavigation(e)
		}), { view: c, activeTeamId: u, activeSection: d, joinRequestFilterId: p, activeDetailTeam: m, clearJoinRequestFilter: h, navigationState: g, navigate: _, handleOpenDetail: v, handleBackToList: y, handleUpdateSection: x } = s, S = Gf({
			navigation: s,
			listRef: a,
			detailRef: o
		}), { bindModalOpen: C, bindModalMode: w, bindTargetTeam: T, editModalOpen: E, editingTeam: D, candidateModalOpen: O, candidateTeam: A, joinModalOpen: N, joinInitialTeam: I, joinTarget: L, externalInviteModalOpen: R, externalInviteTeam: z, openBindModal: ee, handleOpenChangeManager: B, handleOpenEdit: V, handleOpenJoinFromTeam: H, handleOpenExternalInvite: U, openJoinFromAccounts: W, handleConfirmCandidates: G, handleTeamBound: K, handleManagerUpdated: te, handleOpenExistingTeam: ne, handleTeamUpdated: q, handleEditConflict: J, handleJoinSubmitted: Y, handleExternalInviteSubmitted: X, closeDialogs: Z } = S;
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
			openJoinFromAccounts: W,
			openBindModal: ee,
			closeDialogs: Z,
			refresh: ie
		}), (t, n) => (r(), F("div", Kf, [
			j(l(Hf, {
				ref_key: "listRef",
				ref: a,
				api: e.api,
				visible: i.value && P(c) === "list",
				callbacks: e.callbacks,
				onOpenDetail: P(v),
				onOpenBind: P(ee),
				onOpenEdit: P(V),
				onOpenChangeManager: P(B),
				onOpenJoin: P(H)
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
			P(c) === "detail" && P(u) ? (r(), b(Jc, {
				key: 0,
				ref_key: "detailRef",
				ref: o,
				api: e.api,
				"team-id": P(u),
				section: P(d),
				visible: i.value && P(c) === "detail",
				callbacks: e.callbacks,
				"join-request-id": P(p),
				onBack: P(y),
				"onUpdate:section": P(x),
				onOpenEdit: P(V),
				onOpenChangeManager: P(B),
				onOpenJoin: P(H),
				onOpenExternalInvite: P(U),
				onTeamLoaded: n[0] ||= (e) => m.value = e,
				onClearJoinRequest: n[1] ||= (e) => P(h)()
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
			l(An, {
				open: P(C),
				api: e.api,
				mode: P(w),
				team: P(T),
				visible: i.value,
				onClose: n[2] ||= (e) => C.value = !1,
				onBound: P(K),
				onManagerUpdated: P(te),
				onOpenExistingTeam: P(ne),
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
			l(hl, {
				open: P(E),
				api: e.api,
				team: P(D),
				visible: i.value,
				onClose: n[3] ||= (e) => E.value = !1,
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
			l(ni, {
				open: P(O),
				api: e.api,
				team: P(A),
				visible: i.value,
				onClose: n[4] ||= (e) => O.value = !1,
				onConfirmCandidates: P(G),
				onOpenAdvancedInAccounts: n[5] ||= (t) => {
					O.value = !1, e.callbacks.openAccountsCandidateMode(t);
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
			l(ld, {
				open: P(N),
				api: e.api,
				"initial-team": P(I),
				target: P(L),
				visible: i.value,
				"format-date-time": e.callbacks.formatDateTime,
				onClose: n[6] ||= (e) => N.value = !1,
				onSubmitted: P(Y),
				onOpenTask: n[7] ||= (t, n) => e.callbacks.openTask(t, n),
				onOpenTeamDetail: n[8] ||= (e) => {
					N.value = !1, P(_)({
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
			l(El, {
				open: P(R),
				api: e.api,
				team: P(z),
				visible: i.value,
				onClose: n[9] ||= (e) => R.value = !1,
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
function Jf(e, t) {
	let n = t.api ?? V(), r = O(qf, {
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
export { Jf as mountTeams };
