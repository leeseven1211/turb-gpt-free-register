import { $ as e, A as t, C as n, F as r, H as i, K as a, L as o, M as s, Q as c, S as l, U as u, _ as d, a as f, at as p, c as m, d as h, et as g, f as _, ft as v, g as y, h as b, ht as x, j as S, k as C, l as w, m as T, mt as E, n as D, nt as O, o as k, q as A, s as j, st as M, ut as N, v as P, x as F, y as I } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { a as L, i as R, o as z, r as B, t as V } from "./teams-BMq_f65f.js";
import { t as H } from "./useNativeDialog-dX46RJjf.js";
import { t as U } from "./errorLabels-Bhdqzgv8.js";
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
function Se(e, t, n, r) {
	return e.membership_state === "left" ? "成员已移出，可在任务中心查看结果" : e.membership_state === "joined" ? t && e.account?.id === t || r && e.email?.trim().toLowerCase() === r.trim().toLowerCase() ? "请先更换管理母号，再移出当前管理母号" : e.remote_user_id ? n === "admin" && e.role !== "member" ? "管理母号为管理员，只能移出普通成员" : n && !["owner", "admin"].includes(n) ? "管理母号权限待核验，请先重新核验权限" : "" : "缺少远端用户标识，请先同步核验" : "成员关系待确认，请先同步核验";
}
// src/features/teams/statusLabels.ts
var Ce = Object.freeze({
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
	return Ce[n] || (n ? U({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function we(e) {
	return e.display_name || e.name || e.workspace_id;
}
function Te(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var Ee = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function $(e) {
	return Ee[e] || "待核验";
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
function Je(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function Ye(e) {
	let t = Te(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function Xe(e) {
	return {
		primary: ze(e.invitation_state),
		secondary: `成员：${Ie(e.membership_state)}`,
		tone: e.membership_state === "joined" ? "success" : e.invitation_state === "pending" ? "active" : e.invitation_state === "revoked" || e.invitation_state === "expired" ? "danger" : "neutral"
	};
}
function Ze(e) {
	return e.invite_only === !0 || e.account === null;
}
function Qe(e) {
	let t = e.latest_execution;
	return {
		primary: (Ze(e) ? {
			queued: "排队发送邀请",
			running: "正在发送邀请",
			waiting: "等待发送邀请"
		}[t.status] : void 0) || He(t.status),
		secondary: [Ge(t.stage), t.waiting_reason_code ? Q(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: Ue(t.status)
	};
}
function $e(e) {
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
		label: Ze(e) ? "正在发送邀请" : "正在处理加入",
		secondary: "",
		detail: "",
		tone: "active"
	} : Ze(e) && e.invitation_state === "pending" ? {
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
function et(e) {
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
function tt(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function nt(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/useTeamBindingProbe.ts
function rt(e, t) {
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
function it(e, t, n) {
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
function at(e, t) {
	let n = de(e), { searchQuery: r, accountsLoading: i, accountsError: a, accounts: o, selectedAccountId: s, probe: c, probeError: l, selectedWorkspaceId: d, displayNameInput: f, plannedLimitInput: p, formError: m, conflictExistingTeamId: h, forceProbeExpired: g, nowMs: _, submitting: v, dialogSession: y, isActiveDialog: b } = n, x = he(n), { abortSearch: C, fetchAccounts: w, clearSearchTimer: T, hasSearchController: E } = x, { abortManagerAssociations: D, fetchManagerAssociations: O, resetManagerAssociations: k } = ye(e, n), A = rt(e, n), { abortProbePolling: j, clearProbeTimers: M, resumeProbe: N } = A, { submit: P } = it(e, n, t);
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
var ot = { class: "tm-field" }, st = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, ct = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, lt = ["disabled"], ut = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, dt = { class: "tm-banner__copy" }, ft = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, pt = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, mt = { class: "tm-banner__copy" }, ht = ["aria-busy"], gt = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, _t = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, vt = ["onClick"], yt = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, bt = [
	"checked",
	"aria-label",
	"onChange"
], xt = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, St = { class: "tm-cell-primary" }, Ct = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, wt = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Tt = { class: "tm-badge tm-badge--neutral" }, Et = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, Dt = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Ot = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, kt = ["disabled", "onClick"], At = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, jt = { class: "tm-field__hint" }, Mt = ["disabled"], Nt = /* @__PURE__ */ n({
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
		return (t, n) => (r(), P("section", ot, [
			b("div", st, [n[8] ||= b("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), b("div", ct, [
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
				}, null, 40, lt), [[k, a.value]]),
				a.value ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-search-box__clear",
					"aria-label": "清空搜索",
					onClick: n[3] ||= (e) => i("clearSearch")
				}, " × ")) : d("", !0)
			])]),
			e.accountsError ? (r(), P("div", ut, [b("div", dt, x(e.accountsError), 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[4] ||= (e) => i("fetchAccounts")
			}, "重试")])) : d("", !0),
			e.managerAssociationsLoading ? (r(), P("div", ft, " 正在读取本地管理母号关联… ")) : d("", !0),
			e.managerAssociationsError ? (r(), P("div", pt, [b("div", mt, "读取本地管理母号关联失败：" + x(e.managerAssociationsError) + "，暂未取得完整关联。", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[5] ||= (e) => i("fetchManagerAssociations")
			}, "重试关联读取")])) : d("", !0),
			b("div", {
				class: "tm-candidate-list",
				style: { "max-height": "210px" },
				"aria-busy": e.accountsLoading
			}, [e.accountsLoading && !e.accounts.length ? (r(), P("div", gt, " 正在搜索本地账号… ")) : e.accounts.length ? d("", !0) : (r(), P("div", _t, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (r(!0), P(h, null, o(e.accounts, (t) => (r(), P("div", {
				key: t.id,
				class: v(["tm-candidate-row", { "is-selected": e.selectedAccountId === t.id }]),
				style: { cursor: "pointer" },
				onClick: (e) => i("selectAccount", t.id)
			}, [b("div", yt, [b("input", {
				type: "radio",
				name: "tm_bind_manager_account",
				checked: e.selectedAccountId === t.id,
				"aria-label": `选择母号 ${t.email}`,
				onChange: (e) => i("selectAccount", t.id)
			}, null, 40, bt), b("div", xt, [
				b("div", St, [
					b("span", null, x(t.email), 1),
					b("span", Ct, "#" + x(t.id), 1),
					t.archived ? (r(), P("span", wt, "已归档")) : d("", !0),
					b("span", Tt, x(t.account_status), 1),
					e.isCurrentManager(t) ? (r(), P("span", Et, "当前母号")) : d("", !0)
				]),
				e.localManagerTeamsByAccountId[t.id]?.length ? (r(), P("div", Dt, [n[9] ||= b("span", null, "本地管理母号：", -1), (r(!0), P(h, null, o(e.localManagerTeamsByAccountId[t.id], (e) => (r(), P("span", {
					key: e.id,
					class: "acc-team-pill"
				}, x(e.display_name || e.name || e.workspace_id), 1))), 128))])) : d("", !0),
				t.team_memberships.length ? (r(), P("div", Ot, [n[10] ||= b("span", null, "已关联 Team：", -1), (r(!0), P(h, null, o(t.team_memberships, (t) => (r(), P("span", {
					key: `${t.team_id}:${t.workspace_id}`,
					class: "acc-team-pill"
				}, x(t.display_name || t.name || `Team #${t.team_id}`) + " · " + x(e.teamRoleLabel(t.role)), 1))), 128))])) : d("", !0)
			])]), b("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: w((e) => i("startProbe", t.id), ["stop"])
			}, x(e.isProbeRunning && e.selectedAccountId === t.id ? "探测中…" : "探测并核验工作区"), 9, kt)], 10, vt))), 128))], 8, ht),
			e.selectedAccount ? (r(), P("div", At, [b("span", jt, [
				n[11] ||= F(" 已选账号：", -1),
				b("strong", null, x(e.selectedAccount.email), 1),
				F("（#" + x(e.selectedAccount.id) + "） ", 1)
			]), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: n[6] ||= (e) => i("startProbe")
			}, x(e.isProbeRunning ? "正在探测工作区…" : "探测并核验工作区"), 9, Mt)])) : d("", !0)
		]));
	}
}), Pt = {
	key: 0,
	class: "tm-field"
}, Ft = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, It = { class: "tm-probe-step__dot" }, Lt = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Rt = { class: "tm-banner__copy" }, zt = ["disabled"], Bt = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Vt = ["disabled"], Ht = /* @__PURE__ */ n({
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
		return (t, i) => (r(), P(h, null, [e.probe || e.probeLoading || e.probeError ? (r(), P("section", Pt, [
			i[2] ||= b("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
			b("div", Ft, [(r(!0), P(h, null, o(e.probeStageSteps, (t, n) => (r(), P("div", {
				key: t.key,
				class: v(["tm-probe-step", e.stepClass(n)])
			}, [b("span", It, x(e.stepClass(n)["is-done"] ? "✓" : n + 1), 1), b("span", null, x(t.label), 1)], 2))), 128))]),
			e.probeError ? (r(), P("div", Lt, [b("div", Rt, [b("span", null, x(e.probeError), 1)]), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
				onClick: i[0] ||= (e) => n("startProbe")
			}, " 重新探测 ", 8, zt)])) : d("", !0)
		])) : d("", !0), e.probe && e.probe.status === "success" && e.isProbeExpired ? (r(), P("div", Bt, [i[3] ||= b("div", { class: "tm-banner__copy" }, [b("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), b("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
			onClick: i[1] ||= (e) => n("startProbe")
		}, " 重新探测 ", 8, Vt)])) : d("", !0)], 64));
	}
}), Ut = {
	key: 0,
	class: "tm-field"
}, Wt = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, Gt = { class: "tm-field__hint" }, Kt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, qt = {
	key: 1,
	class: "tm-workspace-list"
}, Jt = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], Yt = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, Xt = [
	"checked",
	"disabled",
	"onChange"
], Zt = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Qt = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, $t = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, en = { class: "tm-plan-tag" }, tn = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, nn = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, rn = /* @__PURE__ */ n({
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
		return (t, i) => e.probe && e.probe.status === "success" ? (r(), P("section", Ut, [b("div", Wt, [i[0] ||= b("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), b("span", Gt, " 核验账号：" + x(e.probe.manager_account.email || `#${e.probe.manager_account.id}`), 1)]), e.probe.workspaces.length ? (r(), P("div", qt, [(r(!0), P(h, null, o(e.probe.workspaces, (t) => (r(), P("div", {
			key: t.workspace_id,
			class: v(["tm-workspace-option", {
				"is-selected": e.selectedWorkspaceId === t.workspace_id,
				"is-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired
			}]),
			role: "radio",
			"aria-checked": e.selectedWorkspaceId === t.workspace_id,
			"aria-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired,
			onClick: (e) => n("selectWorkspace", t)
		}, [b("div", Yt, [b("input", {
			type: "radio",
			name: "tm_probe_workspace",
			checked: e.selectedWorkspaceId === t.workspace_id,
			disabled: !e.isWorkspaceSelectable(t) || e.isProbeExpired || e.submitting,
			style: { "margin-top": "3px" },
			onChange: (e) => n("selectWorkspace", t)
		}, null, 40, Xt), b("div", Zt, [
			b("div", Qt, [
				b("span", null, x(t.name || t.workspace_id), 1),
				b("span", $t, x(t.workspace_id), 1),
				b("span", en, x(t.workspace_type === "team" ? "Team" : t.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
				b("span", { class: v(["tm-badge", `tm-badge--${e.teamRoleTone(t.role)}`]) }, x(e.teamRoleLabel(t.role)), 3),
				b("span", { class: v(["tm-badge", t.can_manage === !0 ? "tm-badge--success" : t.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, x(t.can_manage === !0 ? "可管理" : t.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
			]),
			b("div", tn, [b("span", null, x(e.formatWorkspaceSeats(t.purchased_seats)), 1)]),
			e.isWorkspaceSelectable(t) ? d("", !0) : (r(), P("div", nn, " 不可选原因：" + x(e.workspaceDisabledReason(t)), 1))
		])])], 10, Jt))), 128))])) : (r(), P("div", Kt, [...i[1] ||= [b("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : d("", !0);
	}
}), an = {
	key: 0,
	class: "tm-field"
}, on = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, sn = { class: "tm-form-grid" }, cn = { class: "tm-field" }, ln = ["placeholder", "disabled"], un = { class: "tm-field" }, dn = ["disabled"], fn = /* @__PURE__ */ n({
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
		return (t, n) => !e.isChangeManager && e.probe && e.probe.status === "success" && e.selectedWorkspace ? (r(), P("section", an, [
			n[7] ||= b("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
			e.selectedWorkspace.purchased_seats === null ? (r(), P("div", on, [...n[2] ||= [b("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : d("", !0),
			b("div", sn, [b("label", cn, [
				n[3] ||= b("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.selectedWorkspace.name || "留空则使用远端工作区名称",
					disabled: e.submitting
				}, null, 8, ln), [[k, a.value]]),
				n[4] ||= b("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
			]), b("label", un, [
				n[5] ||= b("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[1] ||= (e) => o.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "正整数（含母号），留空不设上限",
					disabled: e.submitting
				}, null, 8, dn), [[k, o.value]]),
				n[6] ||= b("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
			])])
		])) : d("", !0);
	}
}), pn = ["aria-busy"], mn = { class: "tm-dialog__head" }, hn = { class: "tm-dialog__kicker" }, gn = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, _n = { class: "tm-dialog__desc" }, vn = { class: "tm-mono" }, yn = ["disabled"], bn = { class: "tm-dialog__body" }, xn = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Sn = { class: "tm-banner__copy" }, Cn = { class: "tm-dialog__foot" }, wn = { class: "tm-field__hint" }, Tn = { class: "tm-dialog__foot-right" }, En = ["disabled"], Dn = ["disabled"], On = /* @__PURE__ */ n({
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
		let { searchQuery: o, accountsLoading: s, accountsError: u, accounts: f, selectedAccountId: p, localManagerTeamsByAccountId: m, managerAssociationsLoading: g, managerAssociationsError: _, probe: v, probeLoading: y, probeError: S, selectedWorkspaceId: C, displayNameInput: T, plannedLimitInput: E, formError: D, submitting: k, conflictExistingTeamId: A, isChangeManager: j, selectedAccount: M, isProbeRunning: I, isProbeExpired: L, selectedWorkspace: R, canSubmit: z, isCurrentManager: B, isWorkspaceSelectable: V, workspaceDisabledReason: U, stepClass: W, fetchAccounts: G, scheduleSearch: ee, clearSearch: te, fetchManagerAssociations: ne, selectAccount: K, startProbe: q, selectWorkspace: J, submit: Y, requestClose: X } = at(n, i);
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
			b("div", mn, [b("div", null, [
				b("p", hn, x(N(j) ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				b("h3", gn, x(N(j) ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				b("p", _n, [N(j) && e.team ? (r(), P(h, { key: 0 }, [
					n[9] ||= F(" 目标工作区：", -1),
					b("strong", null, x(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[10] ||= F(" （", -1),
					b("span", vn, x(e.team.workspace_id), 1),
					n[11] ||= F("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (r(), P(h, { key: 1 }, [F(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: N(k),
				onClick: n[0] ||= (...e) => N(X) && N(X)(...e)
			}, " × ", 8, yn)]),
			b("div", bn, [
				l(Nt, {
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
					"team-role-label": N($),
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
				l(Ht, {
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
				l(rn, {
					probe: N(v),
					"selected-workspace-id": N(C),
					"is-probe-expired": N(L),
					submitting: N(k),
					"is-workspace-selectable": N(V),
					"format-workspace-seats": N(ue),
					"workspace-disabled-reason": N(U),
					"team-role-label": N($),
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
				l(fn, {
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
				N(D) ? (r(), P("div", xn, [b("div", Sn, x(N(D)), 1), N(A) ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: n[5] ||= (e) => i("openExistingTeam", N(A))
				}, " 打开已绑定 Team ")) : d("", !0)])) : d("", !0)
			]),
			b("div", Cn, [b("span", wn, [N(j) ? (r(), P(h, { key: 0 }, [F(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (r(), P(h, { key: 1 }, [F(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), b("div", Tn, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: N(k),
				onClick: n[6] ||= (...e) => N(X) && N(X)(...e)
			}, " 取消 ", 8, En), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !N(z),
				onClick: n[7] ||= (...e) => N(Y) && N(Y)(...e)
			}, x(N(k) ? "提交中…" : N(j) ? "确认更换母号" : "确认绑定工作区"), 9, Dn)])])
		], 40, pn));
	}
});
// src/api/teams/candidateRead.ts
function kn(e, t, n, r) {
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
function An(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function jn(e) {
	return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? Q(e.reason_code) : Mn(e.category).label;
}
function Mn(e) {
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
var Nn = "列表结果已变化，请刷新后重试。";
function Pn(e, n, r) {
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
function Fn(e, t, n = 250) {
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
var In = 20;
function Ln() {
	return {
		q: "",
		scopeUnassignedOnly: !0,
		includeArchived: !1,
		hasAccessToken: !1,
		hasPassword: !1,
		totpEnabled: !1
	};
}
function Rn(e, t) {
	let n = g({
		page: 1,
		pageSize: In,
		filters: Ln()
	}), { page: r } = M(n), { scopeUnassignedOnly: i, includeArchived: a, hasAccessToken: o, hasPassword: s, totpEnabled: c } = M(n.filters), l = O(0), u = O(!1), d = O(""), f = O([]), p = T(() => W(l.value, n.pageSize)), m = null, h = Pn(n, S, v), _ = Fn(() => n.filters.q, w, 260);
	function v() {
		m?.abort(), m = null;
	}
	function y() {
		h.cancel(), v(), u.value = !1;
	}
	function b() {
		y(), _.resetSearchDraft(), n.page = 1, Object.assign(n.filters, Ln()), l.value = 0, f.value = [], d.value = "";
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
			let t = await h.readPage((t) => kn(e.api, r, {
				...a,
				page: t
			}, i.signal), o, { clearRows: () => {
				f.value = [];
			} });
			if (!t || !o()) return;
			f.value = t.outOfRange ? [] : t.response.items, l.value = t.response.total, t.outOfRange && (d.value = Nn);
		} catch (e) {
			if (!o() || An(e)) return;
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
function zn(e) {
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
function Bn(e, t, n, r) {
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
				reason: jn(t)
			}) : (n(t.account.id, t.account.email), a++);
			c.value = o.length || s.length || l.length ? {
				matchedIneligible: o,
				notFound: s,
				ambiguous: l
			} : null, a > 0 ? r(`已解析并勾选 ${a} 个可选账号`) : c.value || r("没有可勾选的账号");
		} catch (e) {
			if (!f() || An(e)) return;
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
function Vn(t) {
	let n = typeof document > "u" ? null : document, r = O(!n?.hidden), i = () => {
		r.value = !n?.hidden;
	};
	return n?.addEventListener("visibilitychange", i), e(() => n?.removeEventListener("visibilitychange", i)), T(() => t() && r.value);
}
// src/features/teams/TeamCandidateFilters.vue?vue&type=script&setup=true&lang.ts
var Hn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, Un = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, Wn = ["value"], Gn = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, Kn = /* @__PURE__ */ n({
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
		return (t, n) => (r(), P(h, null, [b("div", Hn, [b("div", Un, [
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
			}, null, 40, Wn),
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
		}, x(u.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]), b("div", Gn, [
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
}), qn = { style: {
	padding: "12px 14px",
	border: "1px solid var(--ui-color-border)",
	"border-radius": "9px",
	background: "var(--ui-color-surface-subtle)",
	display: "grid",
	gap: "10px"
} }, Jn = { class: "tm-field" }, Yn = ["disabled"], Xn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, Zn = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, Qn = {
	key: 1,
	class: "tm-field__hint"
}, $n = ["disabled"], er = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, tr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, nr = { key: 0 }, rr = { key: 1 }, ir = { key: 2 }, ar = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, or = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, sr = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, cr = { class: "tm-mono" }, lr = [
	"checked",
	"disabled",
	"onChange"
], ur = { class: "tm-mono" }, dr = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, fr = {
	key: 1,
	class: "tm-field__hint"
}, pr = /* @__PURE__ */ n({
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
		return (t, n) => (r(), P("section", qn, [
			b("div", Jn, [n[2] ||= b("div", { style: {
				display: "flex",
				"align-items": "center",
				"justify-content": "space-between",
				gap: "8px"
			} }, [b("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), b("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), A(b("textarea", {
				"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
				rows: "3",
				placeholder: "例如：\nuser-a@example.com\n1024, 1025",
				disabled: e.resolving
			}, null, 8, Yn), [[k, a.value]])]),
			b("div", Xn, [e.resolveError ? (r(), P("span", Zn, x(e.resolveError), 1)) : (r(), P("span", Qn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), b("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.resolving,
				onClick: n[1] ||= (e) => i("resolve")
			}, x(e.resolving ? "解析中…" : "解析并勾选"), 9, $n)]),
			e.resolveSummary ? (r(), P("div", er, [
				b("div", tr, [
					e.resolveSummary.matchedIneligible.length ? (r(), P("span", nr, [
						n[3] ||= F(" 不可选跳过：", -1),
						b("strong", null, x(e.resolveSummary.matchedIneligible.length), 1),
						n[4] ||= F(" 个 ", -1)
					])) : d("", !0),
					e.resolveSummary.notFound.length ? (r(), P("span", rr, [
						n[5] ||= F(" 未找到：", -1),
						b("strong", null, x(e.resolveSummary.notFound.length), 1),
						n[6] ||= F(" 项 ", -1)
					])) : d("", !0),
					e.resolveSummary.ambiguous.length ? (r(), P("span", ir, [
						n[7] ||= F(" 同名冲突：", -1),
						b("strong", null, x(e.resolveSummary.ambiguous.length), 1),
						n[8] ||= F(" 项 ", -1)
					])) : d("", !0)
				]),
				e.resolveSummary.matchedIneligible.length ? (r(), P("div", ar, [n[9] ||= b("strong", null, "不可选明细：", -1), (r(!0), P(h, null, o(e.resolveSummary.matchedIneligible, (e) => (r(), P("div", { key: `skip:${e.account_id}` }, x(e.email) + " (#" + x(e.account_id) + ") — " + x(e.reason), 1))), 128))])) : d("", !0),
				e.resolveSummary.notFound.length ? (r(), P("div", or, " 未找到项：" + x(e.resolveSummary.notFound.join("、")), 1)) : d("", !0),
				e.resolveSummary.ambiguous.length ? (r(), P("div", sr, [n[11] ||= b("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (r(!0), P(h, null, o(e.resolveSummary.ambiguous, (t) => (r(), P("div", {
					key: t.input,
					style: {
						padding: "8px 10px",
						border: "1px solid var(--ui-color-border)",
						"border-radius": "7px",
						background: "var(--ui-color-surface)",
						display: "grid",
						gap: "5px"
					}
				}, [b("div", null, [n[10] ||= F("输入项：", -1), b("span", cr, x(t.input), 1)]), (r(!0), P(h, null, o(t.candidates, (t) => (r(), P("label", {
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
					}, null, 40, lr),
					b("span", null, x(t.account.email), 1),
					b("span", ur, "#" + x(t.account.id), 1),
					t.account.archived ? (r(), P("span", dr, "已归档")) : d("", !0),
					b("span", { class: v(["tm-badge", `tm-badge--${N(Mn)(t.category).tone}`]) }, x(N(Mn)(t.category).label), 3),
					t.disabled && t.reason_code ? (r(), P("span", fr, x(N(jn)(t)), 1)) : d("", !0)
				]))), 128))]))), 128))])) : d("", !0)
			])) : d("", !0)
		]));
	}
}), mr = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, hr = { class: "tm-banner__copy" }, gr = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, _r = ["disabled"], vr = { class: "tm-field__hint tm-tabular" }, yr = ["aria-busy"], br = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, xr = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Sr = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Cr = [
	"checked",
	"disabled",
	"onChange"
], wr = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, Tr = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Er = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Dr = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Or = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, kr = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Ar = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, jr = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, Mr = {
	key: 0,
	class: "tm-cell-sub"
}, Nr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, Pr = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, Fr = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Ir = ["disabled"], Lr = { class: "tm-field__hint tm-tabular" }, Rr = ["disabled"], zr = /* @__PURE__ */ n({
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
			e.loadError ? (r(), P("div", mr, [b("div", hr, x(e.loadError), 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[0] ||= (e) => n("retry")
			}, "重试")])) : d("", !0),
			b("div", gr, [b("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !e.selectableOnPage.length,
				onClick: i[1] ||= (e) => n("toggleSelectAllPage")
			}, x(e.allPageSelectableChecked ? "取消勾选本页可选" : `全选本页可选 (${e.selectableOnPage.length})`), 9, _r), b("span", vr, " 共 " + x(e.total) + " 条候选 · 第 " + x(e.page) + " / " + x(e.totalPages) + " 页 ", 1)]),
			b("div", {
				class: "tm-candidate-list",
				"aria-busy": e.loading
			}, [e.loading && !e.items.length ? (r(), P("div", br, " 正在加载候选账号… ")) : e.items.length ? d("", !0) : (r(), P("div", xr, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (r(!0), P(h, null, o(e.items, (t) => (r(), P("label", {
				key: t.account.id,
				class: v(["tm-candidate-row", { "is-disabled": t.disabled }])
			}, [b("div", Sr, [b("input", {
				type: "checkbox",
				checked: e.selectedSet.has(t.account.id),
				disabled: t.disabled,
				onChange: (e) => n("toggleCandidate", t.account.id, t.account.email, !t.disabled)
			}, null, 40, Cr), b("div", wr, [b("div", Tr, [
				b("span", null, x(t.account.email), 1),
				b("span", Er, "#" + x(t.account.id), 1),
				t.account.archived ? (r(), P("span", Dr, "已归档")) : d("", !0),
				t.has_access_token ? (r(), P("span", Or, "Token")) : d("", !0),
				t.has_password ? (r(), P("span", kr, "密码")) : d("", !0),
				t.totp_enabled ? (r(), P("span", Ar, "2FA")) : d("", !0),
				t.email_status === "invalid" ? (r(), P("span", jr, "邮箱失效")) : d("", !0)
			]), t.disabled || t.other_teams.length ? (r(), P("div", Mr, x(N(jn)(t)), 1)) : d("", !0)])]), b("div", Nr, [t.category === "another_team" && t.other_teams.length ? (r(), P("span", Pr, x(t.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : d("", !0), b("span", { class: v(["tm-badge", `tm-badge--${N(Mn)(t.category).tone}`]) }, x(N(Mn)(t.category).label), 3)])], 2))), 128))], 8, yr),
			e.totalPages > 1 ? (r(), P("div", Fr, [
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page <= 1 || e.loading,
					onClick: i[2] ||= (t) => n("goPage", e.page - 1)
				}, " 上一页 ", 8, Ir),
				b("span", Lr, x(e.page) + " / " + x(e.totalPages), 1),
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page >= e.totalPages || e.loading,
					onClick: i[3] ||= (t) => n("goPage", e.page + 1)
				}, " 下一页 ", 8, Rr)
			])) : d("", !0)
		], 64));
	}
}), Br = ["aria-busy"], Vr = { class: "tm-dialog__head" }, Hr = { class: "tm-dialog__desc" }, Ur = { class: "tm-mono" }, Wr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, Gr = ["disabled"], Kr = { class: "tm-dialog__body" }, qr = { class: "tm-dialog__foot" }, Jr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, Yr = { class: "tm-tabular" }, Xr = ["disabled"], Zr = { class: "tm-dialog__foot-right" }, Qr = ["disabled"], $r = /* @__PURE__ */ n({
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
		let n = e, i = t, a = O(), o = Vn(() => n.open && n.visible);
		H(a, () => o.value, () => n.visible);
		let s = Rn(n, o), { searchDraft: f, scopeUnassignedOnly: p, filterHasToken: m, filterHasPassword: g, filterTotpEnabled: _, filterIncludeArchived: v, page: C, total: T, loading: E, loadError: D, items: k, totalPages: A, fetchCandidates: j, applyFilters: M, clearSearch: I, goPage: L, setSearchDraft: R, submitSearch: z, compositionStart: B, compositionEnd: V } = s, U = zn(k), { selectedIds: W, expectedEmails: G, selectedSet: ee, selectableOnPage: te, allPageSelectableChecked: ne, clearSelection: K, toggleCandidate: q, toggleSelectAllPage: J } = U, Y = Bn(n, o, U.addSelection, (e) => i("notify", e)), { showPastePanel: X, pasteText: Z, resolving: re, resolveError: ie, resolveSummary: ae, resolvePastedValues: oe } = Y;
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
			b("div", Vr, [b("div", null, [
				n[11] ||= b("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				n[12] ||= b("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				b("p", Hr, [e.team ? (r(), P(h, { key: 0 }, [
					n[8] ||= F(" 目标 Team：", -1),
					b("strong", null, x(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[9] ||= F(" （", -1),
					b("span", Ur, x(e.team.workspace_id), 1),
					n[10] ||= F("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : d("", !0)])
			]), b("div", Wr, [b("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: le
			}, " 去账号页高级筛选选人 → ", 8, Gr), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: de
			}, " × ")])]),
			b("div", Kr, [
				l(Kn, {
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
				N(X) ? (r(), y(pr, {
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
				l(zr, {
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
			b("div", qr, [b("div", Jr, [b("strong", Yr, "已选 " + x(N(W).length) + " 个候选账号", 1), b("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !N(W).length,
				onClick: n[7] ||= (...e) => N(K) && N(K)(...e)
			}, " 清空已选 ", 8, Xr)]), b("div", Zr, [b("button", {
				type: "button",
				class: "tm-btn",
				onClick: de
			}, "取消"), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !N(W).length,
				onClick: ue
			}, " 下一步：本地预览与席位核对 ", 8, Qr)])])
		], 40, Br));
	}
});
// src/api/teams/invitationRead.ts
function ei(e, t, n, r, i) {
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
function ti(e, t, n, r) {
	return e.getJoinRequest(t, n, {
		page: 1,
		page_size: 1
	}, r);
}
function ni(e) {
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
function ri(t) {
	let n = Math.max(500, t.intervalMs ?? 3e3), r = O(!1), i = Vn(t.visible), a = O(0), o, s = !1, c = !1, l = 0, d;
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
var ii = [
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
], ai = [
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
], oi = Object.entries(Be).map(([e, t]) => ({
	value: e,
	label: t
})), si = Object.entries(We).map(([e, t]) => ({
	value: e,
	label: t
}));
function ci(e) {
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
function li(e) {
	let t = O(/* @__PURE__ */ new Set()), n = O(/* @__PURE__ */ new Set()), r = T(() => e.value.length > 0 && e.value.every((e) => t.value.has(e.id))), i = T(() => !r.value && e.value.some((e) => t.value.has(e.id))), a = T(() => t.value.size ? n.value.size === 0 : e.value.some((e) => !Ze(e))), o = T(() => {
		let r = t.value.size, i = n.value.size;
		return r && i ? i === r ? "批量重试发送" : "批量重试处理" : !r && e.value.length && e.value.every(Ze) ? "批量重试发送" : "批量重跑";
	});
	function s(r) {
		let i = new Set(t.value), a = new Set(n.value);
		for (let t of e.value) r ? (i.add(t.id), Ze(t) && a.add(t.id)) : (i.delete(t.id), a.delete(t.id));
		t.value = i, n.value = a;
	}
	function c(e, r) {
		let i = new Set(t.value), a = new Set(n.value);
		r ? (i.add(e.id), Ze(e) && a.add(e.id)) : (i.delete(e.id), a.delete(e.id)), t.value = i, n.value = a;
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
function ui(e, t) {
	let n = Vn(() => e.visible), r = g({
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
	}), i = O(!1), a = O(!1), o = O(""), s = O([]), c = O(0), l = O({}), d = O(e.joinRequestId || ""), f = O(!!e.joinRequestId), p = O(/* @__PURE__ */ new Set()), m = li(s), { clearSelection: h } = m, _ = T(() => ci(r.filters)), v = null, y = 0;
	function b() {
		y += 1, v?.abort(), v = null;
	}
	let x = Pn(r, U, b), C = 0;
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
	let { searchDraft: j, setSearchDraft: M, resetSearchDraft: N, submitSearch: P, flushPendingSearch: F, compositionStart: I, compositionEnd: L } = Fn(() => r.filters.q, A);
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
			let n = await x.readPage((t) => ei(e.api, p, {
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
			s.value = n.outOfRange ? [] : r.items, n.outOfRange && (o.value = Nn), c.value = r.total;
			let i = d.value;
			if (i && !n.outOfRange) {
				let t = await ti(e.api, p, i, a.signal);
				if (!g()) return;
				d.value === i && (f.value = ["preparing", ...Ve].includes(t.request.status));
			}
			let u = ni(r.facets);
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
	return ri({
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
function di(e, t, n) {
	let { actingIds: r, bulkBusy: i, trackedRequestId: a, requestActive: o, selectedIds: s, selectedInviteOnlyIds: c, bulkRetryLabel: l, operationScope: u, clearSelection: d, fetchInvitations: f } = t;
	async function p(t) {
		if (Ze(t)) return;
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
			a.value = r.id, o.value = !0, e.callbacks.notify(r.reused ? `已复用当前活跃执行（${t.email_snapshot}）` : Ze(t) ? `已受理重新发送邀请（${t.email_snapshot}），由对方自行接受` : `已创建重跑任务（${t.email_snapshot}）`), await f({
				silent: !0,
				includeFacets: !1
			}), i.current() && n();
		} catch (n) {
			if (!i.current()) return;
			e.callbacks.notify(n instanceof Error ? n.message : Ze(t) ? "重试发送提交失败" : "重跑提交失败");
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
function fi(e, t, n) {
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
var pi = { scope: "col" }, mi = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, hi = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], gi = { scope: "col" }, _i = { style: {
	display: "grid",
	gap: "10px"
} }, vi = { class: "tm-field" }, yi = ["value"], bi = ["value"], xi = { class: "tm-field" }, Si = ["value"], Ci = ["value"], wi = { class: "list-filter-actions" }, Ti = { scope: "col" }, Ei = { style: {
	display: "grid",
	gap: "10px"
} }, Di = { class: "tm-field" }, Oi = ["value"], ki = ["value"], Ai = { class: "tm-field" }, ji = ["value"], Mi = ["value"], Ni = { class: "list-filter-actions" }, Pi = { scope: "col" }, Fi = { scope: "col" }, Ii = /* @__PURE__ */ n({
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
			b("th", pi, [b("span", mi, [e.mobileFilters ? d("", !0) : (r(), P("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, hi)), n[21] ||= b("span", null, "目标账号", -1)]), l(Y, {
				label: "目标账号",
				onStart: n[1] ||= (e) => i("resize", 0, e),
				onNudge: n[2] ||= (e) => i("nudge", 0, e)
			})]),
			b("th", gi, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "业务事实",
				active: !!(e.filters.invitationState || e.filters.membershipState),
				summary: [e.filters.invitationState ? N(ze)(e.filters.invitationState) : "", e.filters.membershipState ? N(Ie)(e.filters.membershipState) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "business",
				"onUpdate:open": n[7] ||= (e) => i("filter", e ? "business" : null)
			}, {
				default: a(() => [b("div", _i, [
					b("label", vi, [n[23] ||= b("span", { class: "tm-field__label" }, "邀请状态", -1), b("select", {
						value: e.filters.invitationState,
						"aria-label": "筛选邀请状态",
						onChange: n[3] ||= (e) => i("business", "invitationState", e.target.value)
					}, [n[22] ||= b("option", { value: "" }, "全部邀请状态", -1), (r(!0), P(h, null, o(N(ii), (e) => (r(), P("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("invitationState", e.value) === null ? "" : ` (${s("invitationState", e.value)})`), 9, bi))), 128))], 40, yi)]),
					b("label", xi, [n[25] ||= b("span", { class: "tm-field__label" }, "成员状态", -1), b("select", {
						value: e.filters.membershipState,
						"aria-label": "筛选成员状态",
						onChange: n[4] ||= (e) => i("business", "membershipState", e.target.value)
					}, [n[24] ||= b("option", { value: "" }, "全部成员状态", -1), (r(!0), P(h, null, o(N(ai), (e) => (r(), P("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("membershipState", e.value) === null ? "" : ` (${s("membershipState", e.value)})`), 9, Ci))), 128))], 40, Si)]),
					b("div", wi, [b("button", {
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
			b("th", Ti, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "执行与阶段",
				active: !!(e.filters.executionStatus || e.filters.stage),
				summary: [e.filters.executionStatus ? N(He)(e.filters.executionStatus) : "", e.filters.stage ? N(Ge)(e.filters.stage) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "execution",
				"onUpdate:open": n[14] ||= (e) => i("filter", e ? "execution" : null)
			}, {
				default: a(() => [b("div", Ei, [
					b("label", Di, [n[27] ||= b("span", { class: "tm-field__label" }, "执行状态", -1), b("select", {
						value: e.filters.executionStatus,
						"aria-label": "筛选执行状态",
						onChange: n[10] ||= (e) => i("execution", "executionStatus", e.target.value)
					}, [n[26] ||= b("option", { value: "" }, "全部执行状态", -1), (r(!0), P(h, null, o(N(oi), (e) => (r(), P("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("executionStatus", e.value) === null ? "" : ` (${s("executionStatus", e.value)})`), 9, ki))), 128))], 40, Oi)]),
					b("label", Ai, [n[29] ||= b("span", { class: "tm-field__label" }, "当前阶段", -1), b("select", {
						value: e.filters.stage,
						"aria-label": "筛选当前阶段",
						onChange: n[11] ||= (e) => i("execution", "stage", e.target.value)
					}, [n[28] ||= b("option", { value: "" }, "全部阶段", -1), (r(!0), P(h, null, o(N(si), (e) => (r(), P("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("stage", e.value) === null ? "" : ` (${s("stage", e.value)})`), 9, Mi))), 128))], 40, ji)]),
					b("div", Ni, [b("button", {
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
			b("th", Pi, [n[30] ||= F(" 结果摘要 ", -1), l(Y, {
				label: "结果摘要",
				onStart: n[17] ||= (e) => i("resize", 3, e),
				onNudge: n[18] ||= (e) => i("nudge", 3, e)
			})]),
			b("th", Fi, [n[31] ||= F(" 时间 ", -1), l(Y, {
				label: "时间",
				onStart: n[19] ||= (e) => i("resize", 4, e),
				onNudge: n[20] ||= (e) => i("nudge", 4, e)
			})]),
			n[32] ||= b("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Li = { "data-label": "目标账号" }, Ri = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, zi = ["aria-label", "checked"], Bi = { class: "tm-cell-stack" }, Vi = { class: "tm-cell-primary" }, Hi = ["title"], Ui = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Wi = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Gi = { "data-label": "业务事实" }, Ki = { class: "tm-cell-stack" }, qi = { class: "tm-cell-primary" }, Ji = { class: "tm-cell-sub" }, Yi = { "data-label": "执行与阶段" }, Xi = { class: "tm-cell-stack" }, Zi = { class: "tm-cell-primary" }, Qi = {
	key: 0,
	class: "tm-badge__dot"
}, $i = ["title"], ea = { "data-label": "结果摘要" }, ta = { key: 0 }, na = { class: "tm-mono" }, ra = { "data-label": "时间" }, ia = { class: "tm-cell-stack" }, aa = { class: "tm-cell-sub" }, oa = { class: "tm-cell-sub" }, sa = { "data-label": "操作" }, ca = { class: "tm-row-actions" }, la = ["disabled"], ua = ["disabled"], da = {
	key: 3,
	class: "tm-cell-sub"
}, fa = /* @__PURE__ */ n({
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
			b("td", Li, [b("div", Ri, [b("input", {
				type: "checkbox",
				style: { "margin-top": "3px" },
				"aria-label": `选择邀请记录 ${e.row.email_snapshot}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.row, t.target.checked)
			}, null, 40, zi), b("div", Bi, [b("div", Vi, [b("span", { title: e.row.email_snapshot || void 0 }, x(e.row.email_snapshot || e.row.account?.email || "未返回"), 9, Hi)]), b("div", Ui, [e.row.account?.id ? (r(), P("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn tm-tabular",
				onClick: o[1] ||= (t) => n("account", e.row.account.id)
			}, " #" + x(e.row.account?.id), 1)) : (r(), P(h, { key: 1 }, [o[5] ||= b("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), o[6] ||= b("span", null, "非本系统管理", -1)], 64)), e.row.account?.archived ? (r(), P("span", Wi, "已归档")) : d("", !0)])])])]),
			b("td", Gi, [b("div", Ki, [b("div", qi, [b("span", { class: v(["tm-badge", i(N(Xe)(e.row).tone)]) }, x(N(Xe)(e.row).primary), 3)]), b("div", Ji, x(N(Xe)(e.row).secondary), 1)])]),
			b("td", Yi, [b("div", Xi, [b("div", Zi, [b("span", { class: v(["tm-badge", i(N(Qe)(e.row).tone)]) }, [N(Ve).has(e.row.latest_execution.status) ? (r(), P("span", Qi)) : d("", !0), F(" " + x(N(Qe)(e.row).primary), 1)], 2)]), b("div", {
				class: "tm-cell-sub",
				title: N(Qe)(e.row).secondary
			}, x(N(Qe)(e.row).secondary), 9, $i)])]),
			b("td", ea, [l(X, {
				label: N($e)(e.row).label,
				secondary: N($e)(e.row).secondary,
				tone: N($e)(e.row).tone,
				title: N($e)(e.row).detail || N($e)(e.row).label
			}, I({ _: 2 }, [N($e)(e.row).detail ? {
				name: "details",
				fn: a(() => [e.row.latest_execution.error_info?.code ? (r(), P("p", ta, [o[7] ||= F(" 原因码：", -1), b("span", na, x(e.row.latest_execution.error_info?.code), 1)])) : d("", !0), b("p", null, x(N($e)(e.row).detail), 1)]),
				key: "0"
			} : void 0]), 1032, [
				"label",
				"secondary",
				"tone",
				"title"
			])]),
			b("td", ra, [b("div", ia, [b("div", aa, " 核验于：" + x(e.row.last_verified_at ? e.formatDateTime(e.row.last_verified_at) : "—"), 1), b("div", oa, " 更新于：" + x(e.formatDateTime(e.row.updated_at)), 1)])]),
			b("td", sa, [b("div", ca, [
				e.row.actions.continue.enabled && !N(Ze)(e.row) ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					disabled: e.acting,
					onClick: o[2] ||= (t) => n("continue", e.row)
				}, " 继续加入 ", 8, la)) : d("", !0),
				e.row.actions.retry.enabled ? (r(), P("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.acting,
					onClick: o[3] ||= (t) => n("retry", e.row)
				}, x(N(Ze)(e.row) ? "重试发送" : "重跑"), 9, ua)) : d("", !0),
				e.row.actions.view_task.enabled && e.row.latest_execution.task_id ? (r(), P("button", {
					key: 2,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--ghost",
					onClick: o[4] ||= (t) => n("task", e.row.latest_execution.task_id, e.row.latest_execution.run_id)
				}, " 查看任务 ")) : d("", !0),
				(!e.row.actions.continue.enabled || N(Ze)(e.row)) && !e.row.actions.retry.enabled && !(e.row.actions.view_task.enabled && e.row.latest_execution.task_id) ? (r(), P("span", da, " — ")) : d("", !0)
			])])
		], 2));
	}
}), pa = ["aria-busy"], ma = /* @__PURE__ */ n({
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
		let n = e, { mobileFilters: i, selection: s } = fi(n, "全选当前页邀请记录", () => !n.items.length), c = t, { widths: u, total: f, resize: p, resizeWithKeyboard: m } = J({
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
			l(Ii, {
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
			b("tbody", null, [(r(!0), P(h, null, o(e.items, (t) => (r(), y(fa, {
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
		], 4)], 8, pa)], 64));
	}
}), ha = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, ga = { class: "ui-list-count" }, _a = { key: 0 }, va = { class: "tm-search-box" }, ya = ["value"], ba = ["disabled"], xa = ["disabled"], Sa = ["disabled"], Ca = {
	key: 0,
	class: "ui-list-bulkbar"
}, wa = { class: "ui-list-bulkbar__count" }, Ta = /* @__PURE__ */ n({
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
		let i = e, o = n, s = O(null), c = () => o("refresh-team"), u = ui(i, {
			clearJoinRequest: () => o("clear-join-request"),
			refreshTeam: c,
			closeFilters: () => {
				s.value = null;
			}
		}), { query: f, searchDraft: p, loading: h, bulkBusy: g, error: _, items: v, total: y, facets: S, selectedIds: C, actingIds: w, pageSelected: T, pageIndeterminate: E, showBulkContinue: D, bulkRetryLabel: k, activeFilterChips: A, isFiltered: j, toggleSelectAllPage: M, toggleSelectRow: I, clearSelection: L, fetchInvitations: R, removeFilter: z, clearAllFilters: B, clearSearch: V, applyBusinessFilter: H, applyExecutionFilter: U, handlePageChange: W, handleSizeChange: G, submitSearch: K, setSearchDraft: q, compositionStart: J, compositionEnd: Y, clearBusinessFilters: X, clearExecutionFilters: Z } = u, { handleContinueRow: re, handleRetryRow: ie, handleBulkContinue: ae, handleBulkRetry: oe } = di(i, u, c);
		return t({ refresh: () => R() }), (t, n) => (r(), P("section", ha, [
			l(ne, { filtered: N(j) }, {
				actions: a(() => [
					N(D) ? (r(), P("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !N(C).size || N(g),
						onClick: n[5] ||= (e) => void N(ae)()
					}, x(N(g) ? "处理中…" : "批量继续加入"), 9, ba)) : d("", !0),
					b("button", {
						type: "button",
						class: "tm-btn",
						disabled: !N(C).size || N(g),
						onClick: n[6] ||= (e) => void N(oe)()
					}, x(N(k)), 9, xa),
					b("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: N(h),
						onClick: n[7] ||= (e) => void N(R)()
					}, x(N(h) ? "刷新中…" : "刷新"), 9, Sa)
				]),
				default: a(() => [
					b("span", ga, [F(" 共 " + x(N(y).toLocaleString()) + " 条邀请记录 ", 1), N(C).size ? (r(), P("small", _a, "已选 " + x(N(C).size) + " 项", 1)) : d("", !0)]),
					b("div", va, [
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
						}, null, 40, ya),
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
			N(C).size ? (r(), P("div", Ca, [b("span", wa, "已跨页选中 " + x(N(C).size) + " 条邀请记录", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => N(L) && N(L)(...e)
			}, " 清空选择 ")])) : d("", !0),
			l(ma, {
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
}), Ea = ["aria-busy"], Da = { class: "tm-dialog__head" }, Oa = {
	id: "teamMemberRolesDialogTitle",
	class: "tm-dialog__title"
}, ka = {
	key: 0,
	class: "tm-dialog__desc"
}, Aa = {
	key: 1,
	class: "tm-dialog__desc"
}, ja = ["aria-label"], Ma = ["id"], Na = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Pa = { class: "tm-cell-stack" }, Fa = { class: "tm-cell-sub" }, Ia = {
	key: 0,
	class: "tm-cell-sub"
}, La = {
	key: 1,
	class: "tm-field"
}, Ra = ["disabled", "aria-describedby"], za = ["value", "disabled"], Ba = {
	key: 2,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, Va = {
	key: 3,
	class: "tm-field__hint"
}, Ha = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ua = { class: "tm-banner__copy" }, Wa = { class: "tm-dialog__foot" }, Ga = {
	key: 0,
	class: "tm-field__hint"
}, Ka = {
	key: 1,
	class: "tm-field__hint"
}, qa = { class: "tm-dialog__foot-right" }, Ja = ["form", "disabled"], Ya = /* @__PURE__ */ n({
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
			b("div", Da, [b("div", null, [b("h3", Oa, x(c.value ? "退出工作区" : "调整成员角色"), 1), c.value ? (r(), P("p", ka, "已选 " + x(e.members.length) + " 名成员，可退出 " + x(k.value) + " 名，无法退出 " + x(e.members.length - k.value) + " 名。", 1)) : (r(), P("p", Aa, "将调整所选 " + x(e.members.length) + " 名成员的工作区角色。", 1))]), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": c.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: L
			}, "×", 8, ja)]),
			b("form", {
				id: l.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: w(R, ["prevent"])
			}, [
				c.value ? (r(), P("div", Na, [...n[1] ||= [b("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : d("", !0),
				b("div", Pa, [(r(!0), P(h, null, o(D.value, (e) => (r(), P("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [b("span", Fa, x(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + x(N($)(e.member.role)), 1), c.value && e.reason ? (r(), P("span", Ia, x(e.reason), 1)) : d("", !0)]))), 128))]),
				c.value ? d("", !0) : (r(), P("label", La, [n[2] ||= b("span", { class: "tm-field__label" }, "目标角色", -1), A(b("select", {
					"onUpdate:modelValue": n[0] ||= (e) => p.value = e,
					name: "member-role-target",
					disabled: m.value,
					"aria-describedby": y.value ? "teamMemberRolesManagerHint" : void 0
				}, [(r(), P(h, null, o(_, (e) => b("option", {
					key: e,
					value: e,
					disabled: y.value && e !== "owner"
				}, x(N($)(e)), 9, za)), 64))], 8, Ra), [[f, p.value]])])),
				!c.value && y.value ? (r(), P("p", Ba, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : d("", !0),
				c.value && k.value !== e.members.length ? (r(), P("p", Va, "请返回列表调整所选成员后再提交。")) : d("", !0),
				n[3] ||= b("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				g.value ? (r(), P("div", Ha, [b("div", Ua, x(g.value), 1)])) : d("", !0)
			], 40, Ma),
			b("div", Wa, [c.value ? (r(), P("span", Ga, "所选 " + x(e.members.length) + " 名成员", 1)) : (r(), P("span", Ka, x(e.members.length) + " 名成员 → " + x(N($)(p.value)), 1)), b("div", qa, [b("button", {
				type: "button",
				class: "tm-btn",
				onClick: L
			}, "取消"), b("button", {
				type: "submit",
				form: l.value,
				class: v(["tm-btn tm-btn--primary", { "tm-btn--danger": c.value }]),
				disabled: j.value
			}, x(m.value ? "提交中…" : c.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${N($)(p.value)}`), 11, Ja)])])
		], 40, Ea));
	}
}), Xa = ["aria-busy"], Za = { class: "tm-dialog__head" }, Qa = { class: "tm-dialog__desc" }, $a = { class: "tm-cell-stack" }, eo = { class: "tm-cell-sub" }, to = {
	key: 0,
	class: "tm-cell-sub"
}, no = {
	key: 0,
	class: "tm-field__hint"
}, ro = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, io = { class: "tm-banner__copy" }, ao = { class: "tm-dialog__foot" }, oo = { class: "tm-field__hint" }, so = { class: "tm-dialog__foot-right" }, co = ["disabled"], lo = /* @__PURE__ */ n({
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
		let n = e, i = t, a = O(), s = T(() => n.open && n.visible);
		H(a, () => s.value, () => n.visible);
		let c = O(!1), l = O(""), f = T(() => n.members.map((e) => ({
			member: e,
			reason: Se(e, n.managerAccountId, n.managerRole, n.managerEmail)
		}))), p = T(() => f.value.filter((e) => !e.reason).length), m = T(() => c.value || !n.members.length || p.value !== n.members.length), g = 0, _ = null;
		function v() {
			g += 1, _?.abort(), _ = null, c.value = !1, l.value = "";
		}
		u([
			() => n.open,
			() => n.visible,
			() => n.teamId,
			() => n.members,
			() => n.managerAccountId,
			() => n.managerRole,
			() => n.managerEmail
		], v, { flush: "sync" }), S(v);
		function y() {
			v(), i("close");
		}
		async function C() {
			if (!s.value || m.value) return;
			let e = n.teamId, t = n.members.map((e) => e.id), r = g, a = new AbortController();
			_ = a;
			let o = () => r === g && s.value && n.teamId === e && !a.signal.aborted;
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
		function E(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && y();
		}
		return (t, n) => (r(), P("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog",
			"aria-labelledby": "teamMemberRemoveDialogTitle",
			"aria-busy": c.value,
			onCancel: w(y, ["prevent"]),
			onClick: E
		}, [
			b("div", Za, [b("div", null, [n[0] ||= b("h3", {
				id: "teamMemberRemoveDialogTitle",
				class: "tm-dialog__title"
			}, "移出成员", -1), b("p", Qa, "已选 " + x(e.members.length) + " 名成员，可移出 " + x(p.value) + " 名，无法移出 " + x(e.members.length - p.value) + " 名。", 1)]), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭移出成员弹窗",
				onClick: y
			}, "×")]),
			b("form", {
				id: "teamMemberRemoveForm",
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: w(C, ["prevent"])
			}, [
				n[1] ||= b("div", { class: "tm-banner tm-banner--warning" }, [b("div", { class: "tm-banner__copy" }, "确认后，管理母号会将所选成员移出此工作区，成员将失去该工作区的访问权限。")], -1),
				n[2] ||= b("p", { class: "tm-field__hint" }, "由管理母号执行，无需成员登录凭据；已停用的账号和未关联本地账号的成员也可移出。", -1),
				b("div", $a, [(r(!0), P(h, null, o(f.value, (e) => (r(), P("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [b("span", eo, x(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + x(N($)(e.member.role)), 1), e.reason ? (r(), P("span", to, x(e.reason), 1)) : d("", !0)]))), 128))]),
				p.value === e.members.length ? d("", !0) : (r(), P("p", no, "请返回列表调整所选成员后再提交。")),
				n[3] ||= b("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重跑，完成后自动刷新成员列表。", -1),
				l.value ? (r(), P("div", ro, [b("div", io, x(l.value), 1)])) : d("", !0)
			], 32),
			b("div", ao, [b("span", oo, "所选 " + x(e.members.length) + " 名成员", 1), b("div", so, [b("button", {
				type: "button",
				class: "tm-btn",
				onClick: y
			}, "取消"), b("button", {
				type: "submit",
				form: "teamMemberRemoveForm",
				class: "tm-btn tm-btn--danger",
				disabled: m.value
			}, x(c.value ? "提交中…" : `确认移出 ${e.members.length} 名成员`), 9, co)])])
		], 40, Xa));
	}
}), uo = [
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
], fo = [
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
], po = [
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
], mo = {
	scope: "col",
	class: "ui-col-check"
}, ho = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], go = { scope: "col" }, _o = { scope: "col" }, vo = { class: "list-filter-options" }, yo = [
	"value",
	"checked",
	"onChange"
], bo = { key: 0 }, xo = { class: "list-filter-actions" }, So = { scope: "col" }, Co = { class: "list-filter-options" }, wo = { class: "list-filter-option" }, To = ["checked"], Eo = [
	"value",
	"checked",
	"onChange"
], Do = { key: 0 }, Oo = { class: "list-filter-actions" }, ko = { scope: "col" }, Ao = { class: "list-filter-options" }, jo = [
	"value",
	"checked",
	"onChange"
], Mo = { key: 0 }, No = { class: "list-filter-actions" }, Po = { scope: "col" }, Fo = { scope: "col" }, Io = /* @__PURE__ */ n({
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
			b("th", mo, [e.mobileFilters ? d("", !0) : (r(), P("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, ho))]),
			b("th", go, [n[23] ||= F(" 成员 ", -1), l(Y, {
				label: "成员",
				onStart: n[1] ||= (e) => i("resize", 1, e),
				onNudge: n[2] ||= (e) => i("nudge", 1, e)
			})]),
			b("th", _o, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "本地账号",
				active: e.filters.linked !== "all",
				summary: N(po).find((t) => t.value === e.filters.linked)?.label,
				open: e.visible && e.openFilter === "linked",
				"onUpdate:open": n[5] ||= (e) => i("filter", e ? "linked" : null)
			}, {
				default: a(() => [b("fieldset", vo, [n[24] ||= b("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (r(!0), P(h, null, o(N(po), (t) => (r(), P("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					b("input", {
						type: "radio",
						name: "member-linked",
						value: t.value,
						checked: e.filters.linked === t.value,
						onChange: (e) => i("linked", t.value)
					}, null, 40, yo),
					b("span", null, x(t.label), 1),
					s("linked", t.value) === null ? d("", !0) : (r(), P("small", bo, x(s("linked", t.value)), 1))
				]))), 128))]), b("div", xo, [b("button", {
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
			b("th", So, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "角色",
				active: !!e.filters.role,
				summary: e.filters.role ? N($)(e.filters.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[11] ||= (e) => i("filter", e ? "role" : null)
			}, {
				default: a(() => [b("fieldset", Co, [
					n[26] ||= b("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
					b("label", wo, [b("input", {
						type: "radio",
						name: "member-role",
						value: "",
						checked: !e.filters.role,
						onChange: n[8] ||= (e) => i("role", "")
					}, null, 40, To), n[25] ||= b("span", null, "全部角色", -1)]),
					(r(!0), P(h, null, o(N(uo), (t) => (r(), P("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						b("input", {
							type: "radio",
							name: "member-role",
							value: t.value,
							checked: e.filters.role === t.value,
							onChange: (e) => i("role", t.value)
						}, null, 40, Eo),
						b("span", null, x(t.label), 1),
						s("role", t.value) === null ? d("", !0) : (r(), P("small", Do, x(s("role", t.value)), 1))
					]))), 128))
				]), b("div", Oo, [b("button", {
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
			b("th", ko, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "成员状态",
				active: e.filters.membershipState !== "joined",
				summary: N(fo).find((t) => t.value === e.filters.membershipState)?.label,
				open: e.visible && e.openFilter === "membershipState",
				"onUpdate:open": n[16] ||= (e) => i("filter", e ? "membershipState" : null)
			}, {
				default: a(() => [b("fieldset", Ao, [n[27] ||= b("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (r(!0), P(h, null, o(N(fo), (t) => (r(), P("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					b("input", {
						type: "radio",
						name: "member-state",
						value: t.value,
						checked: e.filters.membershipState === t.value,
						onChange: (e) => i("membership", t.value)
					}, null, 40, jo),
					b("span", null, x(t.label), 1),
					s("membershipState", t.value) === null ? d("", !0) : (r(), P("small", Mo, x(s("membershipState", t.value)), 1))
				]))), 128))]), b("div", No, [b("button", {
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
			b("th", Po, [n[28] ||= F(" 加入时间 ", -1), l(Y, {
				label: "加入时间",
				onStart: n[19] ||= (e) => i("resize", 5, e),
				onNudge: n[20] ||= (e) => i("nudge", 5, e)
			})]),
			b("th", Fo, [n[29] ||= F(" 最近任务 ", -1), l(Y, {
				label: "最近任务",
				onStart: n[21] ||= (e) => i("resize", 6, e),
				onNudge: n[22] ||= (e) => i("nudge", 6, e)
			})]),
			n[30] ||= b("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Lo = ["aria-busy"], Ro = { class: "ui-col-check" }, zo = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], Bo = { "data-label": "成员" }, Vo = { class: "tm-cell-stack" }, Ho = { class: "tm-cell-primary" }, Uo = ["title"], Wo = { class: "tm-cell-sub" }, Go = { "data-label": "本地账号" }, Ko = {
	key: 0,
	class: "tm-cell-stack"
}, qo = { class: "tm-cell-primary" }, Jo = ["onClick"], Yo = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Xo = {
	key: 0,
	class: "tm-cell-sub"
}, Zo = {
	key: 1,
	class: "tm-cell-stack"
}, Qo = { "data-label": "角色" }, $o = { "data-label": "成员状态" }, es = { class: "tm-cell-stack" }, ts = { class: "tm-cell-primary" }, ns = { class: "tm-cell-sub" }, rs = { "data-label": "加入时间" }, is = { class: "ui-time" }, as = { "data-label": "最近任务" }, os = ["onClick"], ss = {
	key: 1,
	class: "tm-cell-sub"
}, cs = { "data-label": "操作" }, ls = { class: "tm-row-actions" }, us = [
	"disabled",
	"title",
	"onClick"
], ds = [
	"disabled",
	"title",
	"onClick"
], fs = [
	"disabled",
	"title",
	"onClick"
], ps = ["onClick"], ms = ["onClick"], hs = {
	key: 2,
	class: "tm-cell-sub"
}, gs = /* @__PURE__ */ n({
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
		let n = e, { mobileFilters: i, selection: s } = fi(n, "全选当前页可调整角色的成员", () => n.loading || !n.selectableCount), c = t, { widths: u, total: f, resize: p, resizeWithKeyboard: m } = J({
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
			l(Io, {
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
				b("td", Ro, [b("input", {
					type: "checkbox",
					"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
					checked: e.selectedIds.has(t.id),
					disabled: e.loading || !N(be)(t),
					title: N(be)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
					onChange: (e) => c("select", t, e.target.checked)
				}, null, 40, zo)]),
				b("td", Bo, [b("div", Vo, [b("div", Ho, [b("span", { title: t.email || void 0 }, x(t.email || "未返回"), 9, Uo)]), b("div", Wo, x(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
				b("td", Go, [t.account ? (r(), P("div", Ko, [b("div", qo, [b("button", {
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => c("account", t.account.id)
				}, " #" + x(t.account.id), 9, Jo), t.account.archived ? (r(), P("span", Yo, "已归档")) : d("", !0)]), t.account.email && t.account.email !== t.email ? (r(), P("div", Xo, x(t.account.email), 1)) : d("", !0)])) : (r(), P("div", Zo, [...n[8] ||= [b("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), b("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
				b("td", Qo, [b("span", { class: v(["tm-badge", g(N(De)(t.role))]) }, x(N($)(t.role)), 3)]),
				b("td", $o, [b("div", es, [b("div", ts, [b("span", { class: v(["tm-badge", g(N(Le)(t.membership_state))]) }, x(N(Ie)(t.membership_state)), 3)]), b("div", ns, x(t.last_verified_at ? `核验 ${e.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
				b("td", rs, [b("span", is, x(t.joined_at ? e.formatDateTime(t.joined_at) : "未返回"), 1)]),
				b("td", as, [t.latest_task?.task_id ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => c("task", t.latest_task.task_id, t.latest_task?.run_id)
				}, " 任务 #" + x(t.latest_task?.task_id), 9, os)) : (r(), P("span", ss, "—"))]),
				b("td", cs, [b("div", ls, [
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: e.loading || !N(be)(t),
						title: N(be)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
						onClick: (e) => c("roles", [t])
					}, " 调整角色 ", 8, us),
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!N(xe)(t, e.team?.manager_account.id),
						title: N(xe)(t, e.team?.manager_account.id) || "使用此成员账号退出工作区",
						onClick: (e) => c("leave", [t])
					}, " 退出工作区 ", 8, ds),
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!N(Se)(t, e.team?.manager_account.id, e.team?.role, e.team?.manager_account.email),
						title: N(Se)(t, e.team?.manager_account.id, e.team?.role, e.team?.manager_account.email) || "由管理母号移出此成员，已停用账号也可移出",
						onClick: (e) => c("remove", [t])
					}, " 移出成员 ", 8, fs),
					t.account ? (r(), P("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => c("account", t.account.id)
					}, " 查看本地账号 ", 8, ps)) : d("", !0),
					t.latest_task?.task_id ? (r(), P("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => c("task", t.latest_task.task_id, t.latest_task?.run_id)
					}, " 查看任务 ", 8, ms)) : d("", !0),
					N(xe)(t, e.team?.manager_account.id) ? (r(), P("span", hs, x(N(xe)(t, e.team?.manager_account.id)), 1)) : d("", !0)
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
		], 4)], 8, Lo)], 64));
	}
});
// src/api/teams/memberRead.ts
function _s(e, t, n, r = {}) {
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
function vs(e) {
	let { membership_state: t, ...n } = e;
	return t === void 0 ? n : {
		...n,
		membershipState: t
	};
}
// src/features/teams/useTeamMembersList.ts
function ys(e, t) {
	let n = Vn(() => e.visible), r = g({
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
	let C = Pn(r, W, x), w = T(() => {
		let e = [];
		if (r.filters.q && e.push({
			key: "q",
			label: `关键词：${r.filters.q}`,
			removeLabel: "清除关键词筛选"
		}), r.filters.linked !== "all") {
			let t = po.find((e) => e.value === r.filters.linked)?.label ?? r.filters.linked;
			e.push({
				key: "linked",
				label: `本地账号：${t}`,
				removeLabel: "清除本地账号筛选"
			});
		}
		if (r.filters.role && e.push({
			key: "role",
			label: `角色：${$(r.filters.role)}`,
			removeLabel: "清除角色筛选"
		}), r.filters.membershipState !== "joined") {
			let t = fo.find((e) => e.value === r.filters.membershipState)?.label ?? Ie(r.filters.membershipState);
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
	let { searchDraft: P, setSearchDraft: F, resetSearchDraft: I, submitSearch: L, flushPendingSearch: R, compositionStart: z, compositionEnd: B } = Fn(() => r.filters.q, N);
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
			let n = await C.readPage((t) => _s(e.api, u, {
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
			return o.value = n.outOfRange ? [] : r.items, n.outOfRange && (a.value = Nn), l.value = new Set(o.value.filter((e) => be(e) && l.value.has(e.id)).map((e) => e.id)), s.value = r.total, r.facets && Object.keys(r.facets).length > 0 && (c.value = vs(r.facets)), !n.outOfRange;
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
var bs = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, xs = { class: "ui-list-count" }, Ss = { class: "tm-search-box" }, Cs = ["value"], ws = ["disabled"], Ts = ["disabled"], Es = ["disabled"], Ds = ["disabled"], Os = {
	key: 0,
	class: "ui-list-bulkbar"
}, ks = { class: "ui-list-bulkbar__count" }, As = /* @__PURE__ */ n({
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
		let i = e, o = n, s = O(null), c = O([]), u = O(!1), f = O([]), p = O(!1), h = O("roles"), { query: g, searchDraft: _, loading: v, error: y, items: S, total: C, facets: w, selectedIds: T, selectedMembers: E, selectableMembers: D, pageSelected: k, pageIndeterminate: A, activeFilterChips: j, isFiltered: M, clearSelection: F, toggleSelectAllPage: I, toggleSelectRow: L, removeFilter: R, clearAllFilters: z, applyLinked: B, applyRole: V, applyMembershipState: H, clearSearch: U, handlePageChange: W, handleSizeChange: G, fetchMembers: K, submitSearch: q, setSearchDraft: J, compositionStart: Y, compositionEnd: X } = ys(i, {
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
			h.value = "roles", c.value = e.filter(be), u.value = c.value.length > 0;
		}
		function re(e) {
			h.value = "leave", c.value = [...e], u.value = c.value.length > 0;
		}
		function ie(e) {
			f.value = [...e], p.value = f.value.length > 0;
		}
		function ae(e) {
			F(), i.callbacks.notify(`已受理 ${f.value.length} 名成员的移出请求，可在任务中心查看逐项结果`), o("member-remove-accepted", e);
		}
		function oe(e) {
			F(), h.value === "leave" ? (i.callbacks.notify(`已受理 ${c.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), o("member-leave-accepted", e)) : (i.callbacks.notify(`已受理 ${c.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), o("role-change-accepted", e));
		}
		return t({ refresh: (e) => K(e) }), (t, n) => (r(), P("section", bs, [
			l(ne, { filtered: N(M) }, {
				actions: a(() => [
					b("button", {
						type: "button",
						class: "tm-btn",
						disabled: N(v) || !N(E).length,
						onClick: n[5] ||= (e) => Z(N(E))
					}, " 批量调整角色 ", 8, ws),
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: N(v) || !N(E).length,
						onClick: n[6] ||= (e) => re(N(E))
					}, " 批量退出工作区 ", 8, Ts),
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: N(v) || !N(E).length,
						onClick: n[7] ||= (e) => ie(N(E))
					}, " 批量移出成员 ", 8, Es),
					b("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: N(v),
						onClick: n[8] ||= (e) => void N(K)()
					}, x(N(v) ? "刷新中…" : "刷新"), 9, Ds)
				]),
				default: a(() => [
					b("span", xs, "共 " + x(N(C).toLocaleString()) + " 名成员", 1),
					b("div", Ss, [
						n[16] ||= b("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [b("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), b("path", { d: "m10.5 10.5 3 3" })], -1),
						b("input", {
							value: N(_),
							type: "search",
							"aria-label": "搜索工作区成员",
							placeholder: "搜索邮箱 / 显示名 / 本地 ID",
							onInput: n[0] ||= (...e) => N(J) && N(J)(...e),
							onKeydown: n[1] ||= m((...e) => N(q) && N(q)(...e), ["enter"]),
							onCompositionstart: n[2] ||= (...e) => N(Y) && N(Y)(...e),
							onCompositionend: n[3] ||= (...e) => N(X) && N(X)(...e)
						}, null, 40, Cs),
						N(_) ? (r(), P("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[4] ||= (...e) => N(U) && N(U)(...e)
						}, " × ")) : d("", !0)
					]),
					l(ee, {
						items: N(j),
						onRemove: N(R)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			N(E).length ? (r(), P("div", Os, [b("span", ks, "当前页已选 " + x(N(E).length) + " 名成员，翻页或筛选后清空", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[9] ||= (...e) => N(F) && N(F)(...e)
			}, "清空选择")])) : d("", !0),
			l(gs, {
				items: N(S),
				team: e.team,
				filters: N(g).filters,
				facets: N(w),
				"selected-ids": N(T),
				visible: e.visible,
				"open-filter": s.value,
				loading: N(v),
				error: N(y),
				"is-filtered": N(M),
				"selectable-count": N(D).length,
				"page-selected": N(k),
				"page-indeterminate": N(A),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: N(I),
				onSelect: N(L),
				onLinked: N(B),
				onRole: N(V),
				onMembership: N(H),
				onFilter: n[10] ||= (e) => s.value = e,
				onRoles: Z,
				onLeave: re,
				onRemove: ie,
				onAccount: n[11] ||= (t) => e.callbacks.openAccountDetail(t),
				onTask: n[12] ||= (t, n) => e.callbacks.openTask(t, n),
				onRefresh: n[13] ||= (e) => void N(K)(),
				onClearFilters: N(z)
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
				page: N(g).page,
				size: N(g).pageSize,
				total: N(C),
				busy: N(v),
				label: "成员列表分页",
				"onUpdate:page": N(W),
				"onUpdate:size": N(G)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			]),
			l(Ya, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				members: c.value,
				open: u.value,
				visible: e.visible,
				action: h.value,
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
			l(lo, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				"manager-role": e.team?.role,
				"manager-email": e.team?.manager_account.email,
				members: f.value,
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
}), js = { class: "tm-facts-grid" }, Ms = { class: "tm-fact-tile" }, Ns = { class: "tm-fact-tile" }, Ps = { class: "tm-fact-tile" }, Fs = { class: "tm-fact-tile__value" }, Is = { class: "tm-fact-tile" }, Ls = { class: "tm-fact-tile__value" }, Rs = {
	key: 0,
	class: "tm-badge__dot"
}, zs = { class: "tm-fact-tile__sub" }, Bs = { class: "tm-seat-meter" }, Vs = { class: "tm-seat-meter__head" }, Hs = { class: "tm-seat-meter__foot" }, Us = { class: "tm-seat-meter__foot" }, Ws = /* @__PURE__ */ n({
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
		return (n, i) => (r(), P("div", js, [
			b("div", Ms, [
				i[0] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "已确认成员")], -1),
				b("div", { class: v(["tm-fact-tile__value", { "is-null": e.team.confirmed_member_count === null }]) }, x(N(Je)(e.team.confirmed_member_count, "待同步")), 3),
				i[1] ||= b("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
			]),
			b("div", Ns, [
				i[2] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "待接受邀请")], -1),
				b("div", { class: v(["tm-fact-tile__value", { "is-null": e.team.pending_invite_count === null }]) }, x(N(Je)(e.team.pending_invite_count, "待同步")), 3),
				i[3] ||= b("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
			]),
			b("div", Ps, [
				i[4] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "本系统处理中")], -1),
				b("div", Fs, x(N(Je)(e.team.processing_count, "—")), 1),
				i[5] ||= b("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
			]),
			b("div", Is, [
				i[6] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "同步状态")], -1),
				b("div", Ls, [b("span", { class: v(["tm-badge", t(N(Ae)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), P("span", Rs)) : d("", !0), F(" " + x(N(ke)(e.team.last_sync_status)), 1)], 2)]),
				b("div", zs, x(e.team.last_synced_at ? e.callbacks.formatDateTime(e.team.last_synced_at) : "待同步"), 1)
			]),
			b("div", Bs, [
				b("div", Vs, [i[7] ||= b("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), e.seatDisplay ? (r(), P("span", {
					key: 0,
					class: v(["tm-badge", t(e.seatDisplay.tone)])
				}, " 加入前核算容量 ", 2)) : d("", !0)]),
				b("div", Hs, [b("span", null, " 已占待预检 / 有效上限 " + x(N(Je)(N(Te)(e.team), "未设置")), 1), i[8] ||= b("span", null, " 可用余量待预检 ", -1)]),
				b("div", Us, [b("span", null, "已购 " + x(N(Je)(e.team.purchased_seats, "未返回", " 席")), 1), b("span", null, "本地上限 " + x(N(Je)(e.team.planned_member_limit, "未设置", " 人")), 1)])
			])
		]));
	}
}), Gs = {
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, Ks = { class: "tm-hero-top" }, qs = { class: "tm-hero-title-group" }, Js = { class: "tm-hero-heading" }, Ys = { class: "tm-hero-name-row" }, Xs = {
	key: 0,
	class: "tm-cell-sub"
}, Zs = { class: "tm-hero-meta-row" }, Qs = {
	key: 0,
	class: "tm-availability-reason"
}, $s = { class: "tm-hero-meta-row" }, ec = { class: "tm-mono" }, tc = { key: 1 }, nc = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, rc = { class: "tm-hero-actions" }, ic = ["disabled", "title"], ac = ["disabled", "title"], oc = ["disabled"], sc = { class: "tm-inline-menu" }, cc = { class: "tm-inline-menu__panel" }, lc = ["disabled"], uc = /* @__PURE__ */ n({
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
		return (t, a) => (r(), P("section", Gs, [b("div", Ks, [b("div", qs, [b("div", {
			class: "tm-workspace-avatar tm-workspace-avatar--lg",
			style: E({ "--tm-hue": String(N(et)(e.team.workspace_id)) }),
			"aria-hidden": "true"
		}, x(N(tt)(N(we)(e.team))), 5), b("div", Js, [
			b("div", Ys, [
				b("h2", null, x(N(we)(e.team)), 1),
				b("span", { class: v(["tm-badge", i(N(Me)(e.team.availability?.status))]) }, x(N(je)(e.team.availability?.status)), 3),
				e.team.display_name && e.team.name && e.team.display_name !== e.team.name ? (r(), P("span", Xs, " 原名：" + x(e.team.name), 1)) : d("", !0),
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--ghost tm-btn--sm",
					title: "编辑工作区备注别名与本地人数上限",
					onClick: a[0] ||= (e) => n("open-edit")
				}, " 编辑别名与上限 ")
			]),
			b("div", Zs, [N(Ne)(e.team) ? (r(), P("span", Qs, x(N(Ne)(e.team)), 1)) : d("", !0), b("span", null, " 可用性核验：" + x(e.team.availability?.checked_at ? e.callbacks.formatDateTime(e.team.availability.checked_at) : "待核验"), 1)]),
			b("div", $s, [
				b("span", ec, x(e.team.workspace_id), 1),
				a[10] ||= b("span", null, "·", -1),
				b("span", null, [a[9] ||= F(" 管理母号： ", -1), e.team.manager_account.id ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn",
					onClick: a[1] ||= (t) => e.callbacks.openAccountDetail(e.team.manager_account.id)
				}, x(e.team.manager_account.email || `#${e.team.manager_account.id}`), 1)) : (r(), P("span", tc, x(e.team.manager_account.email || "—"), 1))]),
				b("span", { class: v(["tm-badge", i(N(De)(e.team.role))]) }, x(N($)(e.team.role)), 3),
				e.team.manager_account.archived ? (r(), P("span", nc, "已归档")) : d("", !0),
				a[11] ||= b("span", null, "·", -1),
				b("span", null, " 权限核验：" + x(e.permissionVerifiedAt ? e.callbacks.formatDateTime(e.permissionVerifiedAt) : "待核验"), 1)
			])
		])]), b("div", rc, [
			b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: e.joinButtonDisabled,
				title: e.joinButtonTitle,
				onClick: a[2] ||= (t) => n("open-join", e.team)
			}, " 加入账号 ", 8, ic),
			b("button", {
				type: "button",
				class: "tm-btn",
				disabled: !e.externalInviteAction?.enabled,
				title: e.externalInviteTitle,
				onClick: a[3] ||= (t) => n("open-external-invite", e.team)
			}, " 邀请外部账号 ", 8, ac),
			b("button", {
				type: "button",
				class: "tm-btn",
				disabled: e.syncDisabled,
				title: "同步工作区成员、邀请与席位",
				onClick: a[4] ||= (e) => n("sync")
			}, x(e.syncing || e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? "同步中…" : "同步"), 9, oc),
			b("details", sc, [a[12] ||= b("summary", { "aria-label": "工作区更多操作" }, "···", -1), b("div", cc, [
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
				}, x(e.reverifying ? "权限核验提交中…" : "重新核验权限"), 9, lc)
			])])
		])]), l(Ws, {
			team: e.team,
			callbacks: e.callbacks,
			"seat-display": e.seatDisplay
		}, null, 8, [
			"team",
			"callbacks",
			"seat-display"
		])]));
	}
}), dc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, fc = { class: "tm-banner__copy" }, pc = { class: "tm-row-actions" }, mc = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, hc = { class: "tm-banner__copy" }, gc = { key: 0 }, _c = { key: 1 }, vc = { class: "tm-row-actions" }, yc = ["aria-label"], bc = ["disabled"], xc = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Sc = { class: "tm-banner__copy" }, Cc = { class: "tm-row-actions" }, wc = ["disabled"], Tc = {
	key: 0,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, Ec = { class: "tm-banner__copy" }, Dc = ["onClick"], Oc = {
	key: 0,
	class: "tm-cell-sub"
}, kc = /* @__PURE__ */ n({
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
			e.error && !e.team ? (r(), P("div", dc, [b("div", fc, [a[5] ||= b("strong", null, "加载工作区详情失败：", -1), b("span", null, x(e.error), 1)]), b("div", pc, [b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: a[0] ||= (e) => n("retry")
			}, "重试")])])) : d("", !0),
			e.team && e.team.last_sync_status === "failed" ? (r(), P("div", mc, [b("div", hc, [
				a[6] ||= b("strong", null, "最近一次同步失败：", -1),
				b("span", null, x(N(Pe)(e.team)), 1),
				e.team.last_synced_at ? (r(), P("span", gc, " 以下展示历史成员快照（" + x(e.callbacks.formatDateTime(e.team.last_synced_at)) + "）。 ", 1)) : (r(), P("span", _c, "暂无成功同步的成员快照。"))
			]), b("div", vc, [e.team.latest_sync_task?.task_id ? (r(), P("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
				onClick: a[1] ||= (t) => e.callbacks.openTask(e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
			}, " 查看同步任务 #" + x(e.team.latest_sync_task.task_id), 9, yc)) : d("", !0), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.syncDisabled,
				onClick: a[2] ||= (e) => n("sync")
			}, " 立即重新同步 ", 8, bc)])])) : d("", !0),
			e.team && e.showPermissionBanner ? (r(), P("div", xc, [b("div", Sc, [a[7] ||= b("strong", null, "管理权限异常：", -1), b("span", null, x(e.permissionBannerMessage), 1)]), b("div", Cc, [b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.reverifying || (e.actions ? !e.actions.reverify.enabled : !1),
				onClick: a[3] ||= (e) => n("reverify")
			}, x(e.reverifying ? "核验提交中…" : "重新核验权限"), 9, wc), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: a[4] ||= (e) => n("open-change-manager")
			}, " 更换管理母号 ")])])) : d("", !0)
		], 64)) : (r(), P(h, { key: 1 }, [e.trackedTasks.length ? (r(), P("div", Tc, [b("div", Ec, [(r(!0), P(h, null, o(e.trackedTasks, (t) => (r(), P("div", {
			key: `${t.receipt.task_id}:${t.receipt.run_id}`,
			class: "tm-row-actions"
		}, [
			b("span", null, x(t.label), 1),
			b("span", { class: v(["tm-badge", i(N(Ue)(t.status))]) }, x(N(He)(t.status)), 3),
			b("button", {
				type: "button",
				class: "tm-link-btn",
				onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
			}, " 查看任务 #" + x(t.receipt.task_id) + " 及逐项结果 ", 9, Dc),
			t.progressError ? (r(), P("span", Oc, "任务进度暂不可读取，" + x(t.progressError), 1)) : d("", !0)
		]))), 128))])])) : d("", !0)], 64));
	}
});
// src/features/teams/useTeamDetailQuery.ts
function Ac(e, t, n) {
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
	}), v = T(() => c.value ? Ye(c.value) : null);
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
function jc(e, t) {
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
		n.value && (o(), e.callbacks.openTasksForTeam(n.value.id, we(n.value)));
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
	ri({
		visible: t.visible,
		shouldPoll: () => nt(n.value) || d.value || f.value,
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
		E(), l.value = [], f.value = !1;
	}
	function E() {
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
		abortTasks: E
	};
}
// src/features/teams/TeamDetailView.vue?vue&type=script&setup=true&lang.ts
var Mc = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, Nc = ["disabled"], Pc = {
	key: 1,
	class: "tm-hero-card",
	"aria-busy": "true"
}, Fc = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, Ic = { class: "tm-tabs" }, Lc = ["aria-selected"], Rc = { class: "tm-tab-count" }, zc = ["aria-selected"], Bc = { class: "tm-tab-count" }, Vc = /* @__PURE__ */ n({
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
		let i = e, a = n, o = O(null), c = O(null), f = O(null), p = Vn(() => i.visible), m = O(0), g = Ac(i, () => p.value, (e) => a("team-loaded", e)), { loading: _, error: C, team: w, actions: T, permissionVerifiedAt: E, showPermissionBanner: D, permissionBannerMessage: k, joinButtonDisabled: A, joinButtonTitle: j, externalInviteAction: M, externalInviteTitle: I, seatDisplay: L, fetchDetail: R } = g, z = jc(i, {
			query: g,
			closeMenus: q,
			visible: () => p.value,
			refreshMembers: (e) => c.value?.refresh(e)
		}), { syncing: B, reverifying: V, trackedTasks: H, syncDisabled: U, handleSync: W, handleReverify: G, handleOpenTasks: ee, handleRoleChangeAccepted: te, handleMemberLeaveAccepted: ne, handleMemberRemoveAccepted: K } = z;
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
			R({ silent: !1 }), i.section === "members" ? c.value?.refresh() : f.value?.refresh();
		}
		return u([
			() => i.teamId,
			p,
			m
		], ([e, t], [n]) => {
			e !== n && (g.clearSnapshot(), z.resetTasks(), g.clearError()), t && R();
		}, { immediate: !0 }), s(() => {
			document.addEventListener("click", J);
		}), u(p, (e) => {
			e || (g.abortDetail(), z.abortTasks(), m.value += 1);
		}, { flush: "sync" }), S(() => {
			g.abortDetail(), z.abortTasks(), document.removeEventListener("click", J);
		}), t({
			refresh: (e) => R(e),
			refreshAll: Z,
			updateTeamSnapshot: g.updateTeamSnapshot
		}), (t, n) => (r(), P("div", {
			ref_key: "rootRef",
			ref: o,
			class: "tm-root"
		}, [
			b("nav", Mc, [b("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: n[0] ||= (e) => a("back")
			}, " ← 返回工作区列表 "), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: N(_),
				onClick: Z
			}, x(N(_) ? "刷新中…" : "刷新详情"), 9, Nc)]),
			l(kc, {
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
			N(w) ? (r(), y(uc, {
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
				onOpenEdit: Y,
				onOpenChangeManager: X,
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
			])) : N(_) ? (r(), P("section", Pc, [...n[12] ||= [b("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [b("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), b("strong", null, "正在加载工作区详情…")], -1)]])) : d("", !0),
			b("div", Fc, [b("div", Ic, [b("button", {
				type: "button",
				role: "tab",
				class: v(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: n[8] ||= (e) => a("update:section", "members")
			}, [n[13] ||= b("span", null, "成员", -1), b("span", Rc, x(N(w) ? N(Je)(N(w).confirmed_member_count, "待同步") : "—"), 1)], 10, Lc), b("button", {
				type: "button",
				role: "tab",
				class: v(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: n[9] ||= (e) => a("update:section", "invitations")
			}, [n[14] ||= b("span", null, "邀请", -1), b("span", Bc, [N(w) ? (r(), P(h, { key: 0 }, [F(x((N(w).processing_count ?? 0) > 0 ? `${N(Je)(N(w).pending_invite_count, "待同步")} · 处理中 ${N(w).processing_count}` : N(Je)(N(w).pending_invite_count, "待同步")), 1)], 64)) : (r(), P(h, { key: 1 }, [F("—")], 64))])], 10, zc)])]),
			l(kc, {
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
			e.section === "members" ? (r(), y(As, {
				key: 2,
				ref_key: "membersTabRef",
				ref: c,
				api: e.api,
				"team-id": e.teamId,
				team: N(w),
				visible: N(p) && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: N(te),
				onMemberLeaveAccepted: N(ne),
				onMemberRemoveAccepted: N(K)
			}, null, 8, [
				"api",
				"team-id",
				"team",
				"visible",
				"callbacks",
				"onRoleChangeAccepted",
				"onMemberLeaveAccepted",
				"onMemberRemoveAccepted"
			])) : (r(), y(Ta, {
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
}), Hc = ["aria-busy"], Uc = { class: "tm-dialog__head" }, Wc = { class: "tm-dialog__desc" }, Gc = { class: "tm-mono" }, Kc = ["disabled"], qc = { class: "tm-banner tm-banner--info" }, Jc = { class: "tm-banner__copy" }, Yc = { class: "tm-field" }, Xc = ["placeholder", "disabled"], Zc = { class: "tm-field__hint" }, Qc = { class: "tm-field" }, $c = ["disabled"], el = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, tl = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, nl = { class: "tm-banner__copy" }, rl = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, il = { class: "tm-field__hint" }, al = { class: "tm-dialog__foot-right" }, ol = ["disabled"], sl = ["disabled"], cl = /* @__PURE__ */ n({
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
		}, [b("div", Uc, [b("div", null, [
			n[3] ||= b("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			n[4] ||= b("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			b("p", Wc, [e.team ? (r(), P(h, { key: 0 }, [
				n[2] ||= F(" 工作区：", -1),
				b("strong", Gc, x(e.team.workspace_id), 1),
				F(" · 远端名称「" + x(e.team.name || "未返回") + "」 ", 1)
			], 64)) : d("", !0)])
		]), b("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: l.value,
			onClick: C
		}, " × ", 8, Kc)]), b("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: w(y, ["prevent"])
		}, [
			b("div", qc, [b("div", Jc, [
				b("span", null, [n[5] ||= F(" 当前远端已购席位：", -1), b("strong", null, x(g.value), 1)]),
				n[6] ||= b("span", null, "·", -1),
				n[7] ||= b("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			b("label", Yc, [
				n[8] ||= b("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: l.value
				}, null, 8, Xc), [[k, s.value]]),
				b("span", Zc, " 留空将清除自定义别名，恢复展示远端工作区名称「" + x(e.team?.name || "未返回") + "」。 ", 1)
			]),
			b("label", Qc, [
				n[9] ||= b("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[1] ||= (e) => c.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: l.value
				}, null, 8, $c), [[k, c.value]]),
				n[10] ||= b("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (r(), P("div", el, [...n[11] ||= [b("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : d("", !0),
			f.value ? (r(), P("div", tl, [b("div", nl, x(f.value), 1)])) : d("", !0),
			b("div", rl, [b("span", il, [e.team ? (r(), P(h, { key: 0 }, [F("当前修订版本 v" + x(e.team.revision), 1)], 64)) : d("", !0)]), b("div", al, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: l.value,
				onClick: C
			}, x(p.value ? "关闭并刷新" : "取消"), 9, ol), b("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: l.value || !e.team
			}, x(l.value ? "保存中…" : "保存修改"), 9, sl)])])
		], 32)], 40, Hc));
	}
}), ll = ["aria-busy"], ul = { class: "tm-dialog__head" }, dl = { class: "tm-dialog__desc" }, fl = { class: "tm-field" }, pl = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], ml = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, hl = { class: "tm-banner__copy" }, gl = { class: "tm-dialog__foot" }, _l = { class: "tm-dialog__foot-right" }, vl = ["disabled"], yl = /* @__PURE__ */ n({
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
			b("div", ul, [b("div", null, [
				n[1] ||= b("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				n[2] ||= b("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				b("p", dl, [e.team ? (r(), P(h, { key: 0 }, [F("邀请加入「" + x(N(we)(e.team)) + "」", 1)], 64)) : d("", !0)])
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
				b("label", fl, [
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
					}, null, 8, pl), [[k, s.value]]),
					n[4] ||= b("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				l.value ? (r(), P("div", ml, [b("div", hl, x(l.value), 1)])) : d("", !0)
			], 32),
			b("div", gl, [n[6] ||= b("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), b("div", _l, [b("button", {
				type: "button",
				class: "tm-btn",
				onClick: v
			}, "取消"), b("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: c.value || !e.team
			}, x(c.value ? "提交中…" : "发送邀请"), 9, vl)])])
		], 40, ll));
	}
}), bl = 20;
function xl(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function Sl(e) {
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
function Cl(e) {
	return e === "preparing" ? "正在准备" : He(e);
}
function wl(e) {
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
	}), N = T(() => _.value?.page ?? 1), P = T(() => _.value?.pageSize ?? bl);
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
function Tl(e, t) {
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
			if (xl(e) || i.signal.aborted) return;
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
			if (xl(e) || l.signal.aborted) return;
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
			if (xl(e) || t.signal.aborted) return;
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
async function El(e, t, n, r, i) {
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
function Dl(e, t) {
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
			let o = await El(e.api, r, c, {
				page: t,
				pageSize: l.value
			}, f.signal);
			if (f.signal.aborted || !n.value || i.value?.id !== c) return;
			i.value = o.request, a.value = o;
		} catch (e) {
			if (xl(e) || f.signal.aborted) return;
			s.value = e instanceof Error ? e.message : "加载回执明细失败";
		} finally {
			d === f && (d = null, o.value = !1);
		}
	}
	return ri({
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
function Ol(e, t, n, r) {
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
			if (xl(e) || !v()) return;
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
function kl(e, t, n, r) {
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
function Al(e, t) {
	let n = wl(e), { stage: r, availableTeams: i, teamsLoading: a, teamsError: o, selectedTeamId: s, selectedTeam: c, preview: l, previewLoading: d, previewError: f, inlineLimitInput: p, savingLimit: m, limitError: h, submitting: g, submitError: _, submitNotice: v, receipt: y, receiptItems: b, receiptLoading: x, receiptError: C, isActiveDialog: w, dialogEpoch: T } = n, E = Tl(e, n), { runPreview: D, selectAndLoadTeam: O, loadTeamOptions: k, abortTeam: A, abortPreview: j } = E, { loadReceiptPage: M, abortReceipt: N } = Dl(e, n), { saveInlinePlannedLimit: P, abortLimit: F } = Ol(e, n, t, D), { confirmJoin: I } = kl(e, n, t, {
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
var jl = {
	key: 0,
	class: "tm-field"
}, Ml = ["value", "disabled"], Nl = { value: "" }, Pl = ["value"], Fl = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Il = { class: "tm-banner__copy" }, Ll = /* @__PURE__ */ n({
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
		return (t, i) => e.needsTeamPicker ? (r(), P("div", jl, [
			i[2] ||= b("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
			b("select", {
				value: e.selectedTeamId,
				disabled: e.teamsLoading || e.submitting || e.savingLimit,
				"aria-label": "选择目标 Team",
				onChange: i[0] ||= (e) => n("teamDropdownChange", e)
			}, [b("option", Nl, x(e.teamsLoading ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (r(!0), P(h, null, o(e.availableTeams, (t) => (r(), P("option", {
				key: t.id,
				value: t.id
			}, x(t.display_name || t.name || t.workspace_id) + "（" + x(t.workspace_id) + " · 成员 " + x(e.formatNullableCount(t.confirmed_member_count, "待同步")) + "） ", 9, Pl))), 128))], 40, Ml),
			e.teamsError ? (r(), P("div", Fl, [b("div", Il, x(e.teamsError), 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[1] ||= (e) => n("retry")
			}, " 重试 ")])) : d("", !0)
		])) : d("", !0);
	}
}), Rl = { class: "tm-field" }, zl = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Bl = { class: "tm-field__label" }, Vl = { class: "tm-field__hint" }, Hl = { class: "tm-preview-grid" }, Ul = { class: "tm-preview-stat is-highlight" }, Wl = { class: "tm-preview-stat" }, Gl = { class: "tm-preview-stat" }, Kl = { class: "tm-preview-stat" }, ql = { class: "tm-preview-stat" }, Jl = { class: "tm-preview-stat" }, Yl = { class: "tm-preview-stat" }, Xl = /* @__PURE__ */ n({
	__name: "TeamJoinPreviewSummary",
	props: {
		preview: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		return (t, n) => (r(), P("section", Rl, [b("div", zl, [b("span", Bl, " 本次选定名单拆解（去重共 " + x(e.preview.counts.unique_count) + " 个） ", 1), b("span", Vl, " 最近同步：" + x(e.preview.team_last_synced_at ? e.formatDateTime(e.preview.team_last_synced_at) : "尚未同步"), 1)]), b("div", Hl, [
			b("div", Ul, [n[0] ||= b("span", null, "新加入目标", -1), b("strong", null, x(e.preview.counts.new_count), 1)]),
			b("div", Wl, [n[1] ||= b("span", null, "已有邀请直接续接", -1), b("strong", null, x(e.preview.counts.resume_invite_count), 1)]),
			b("div", Gl, [n[2] ||= b("span", null, "已是成员跳过", -1), b("strong", null, x(e.preview.counts.already_member_count), 1)]),
			b("div", Kl, [n[3] ||= b("span", null, "同 Team 执行可复用", -1), b("strong", null, x(e.preview.counts.same_team_active_count), 1)]),
			b("div", ql, [n[4] ||= b("span", null, "已属其他Team跳过", -1), b("strong", null, x(e.preview.counts.another_team_count), 1)]),
			b("div", Jl, [n[5] ||= b("span", null, "缺认证材料跳过", -1), b("strong", null, x(e.preview.counts.missing_auth_count), 1)]),
			b("div", Yl, [n[6] ||= b("span", null, "账号不可用或身份变化", -1), b("strong", null, x(e.preview.counts.unavailable_count), 1)])
		])]));
	}
}), Zl = { class: "tm-seat-meter__head" }, Ql = { class: "tm-badge tm-badge--neutral" }, $l = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, eu = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, tu = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, nu = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, ru = ["disabled"], iu = ["disabled"], au = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, ou = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, su = { class: "tm-banner__copy" }, cu = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, lu = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, uu = /* @__PURE__ */ n({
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
				b("div", Zl, [n[2] ||= b("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), b("span", Ql, " 依据：" + x(e.teamCapacityBasisLabel(e.preview.capacity.basis)), 1)]),
				b("div", $l, [b("div", {
					class: "tm-seat-meter__fill",
					style: E({ width: `${e.meterOccupiedPercent}%` })
				}, null, 4), b("div", {
					class: "tm-seat-meter__fill--added",
					style: E({ width: `${e.meterAddedPercent}%` })
				}, null, 4)]),
				b("div", eu, [b("span", null, [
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
			e.preview.capacity.blocking_reason_code === "team_limit_required" ? (r(), P("div", tu, [
				n[8] ||= b("div", { class: "tm-banner__copy" }, [b("strong", null, "需先设置本地计划人数上限："), b("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
				b("div", nu, [A(b("input", {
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
				}, null, 8, ru), [[k, a.value]]), b("button", {
					type: "button",
					class: "tm-btn tm-btn--primary tm-btn--sm",
					disabled: e.savingLimit,
					onClick: n[1] ||= (e) => i("saveInlinePlannedLimit")
				}, x(e.savingLimit ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, iu)]),
				e.limitError ? (r(), P("span", au, x(e.limitError), 1)) : d("", !0)
			])) : !e.preview.capacity.can_submit && e.preview.capacity.blocking_reason_code ? (r(), P("div", ou, [b("div", su, x(e.teamReasonLabel(e.preview.capacity.blocking_reason_code)), 1)])) : d("", !0),
			e.needsCapacityWait ? (r(), P("div", cu, [...n[9] ||= [b("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : d("", !0),
			e.preview.requires_sync ? (r(), P("div", lu, [...n[10] ||= [b("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : d("", !0)
		], 64));
	}
}), du = { class: "tm-preview-grid" }, fu = { class: "tm-preview-stat" }, pu = { class: "tm-preview-stat is-highlight" }, mu = { class: "tm-preview-stat" }, hu = { class: "tm-preview-stat" }, gu = { class: "tm-preview-stat" }, _u = ["disabled"], vu = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, yu = { class: "tm-banner__copy" }, bu = ["aria-busy"], xu = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Su = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Cu = { class: "tm-cell-primary" }, wu = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Tu = { class: "tm-cell-sub" }, Eu = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, Du = ["onClick"], Ou = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, ku = ["disabled"], Au = { class: "tm-field__hint tm-tabular" }, ju = ["disabled"], Mu = /* @__PURE__ */ n({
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
			b("div", du, [
				b("div", fu, [i[3] ||= b("span", null, "待处理", -1), b("strong", null, x(e.receipt.counts.pending_count), 1)]),
				b("div", pu, [i[4] ||= b("span", null, "已受理（含复用）", -1), b("strong", null, x(e.receipt.counts.accepted_count), 1)]),
				b("div", mu, [i[5] ||= b("span", null, "复用进行中", -1), b("strong", null, x(e.receipt.counts.reused_count), 1)]),
				b("div", hu, [i[6] ||= b("span", null, "跳过", -1), b("strong", null, x(e.receipt.counts.skipped_count), 1)]),
				b("div", gu, [i[7] ||= b("span", null, "受理失败", -1), b("strong", null, x(e.receipt.counts.failed_count), 1)])
			]),
			b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.receiptLoading,
				onClick: i[0] ||= (t) => n("loadReceiptPage", e.receiptPage)
			}, x(e.receiptLoading ? "正在刷新回执…" : "刷新回执"), 9, _u),
			e.receiptError ? (r(), P("div", vu, [b("div", yu, x(e.receiptError), 1)])) : d("", !0),
			b("div", {
				class: "tm-candidate-list",
				style: { "max-height": "280px" },
				"aria-busy": e.receiptLoading
			}, [e.receiptItems?.items.length ? d("", !0) : (r(), P("div", xu, " 当前页暂无明细条目。 ")), (r(!0), P(h, null, o(e.receiptItems?.items ?? [], (t) => (r(), P("div", {
				key: t.ordinal,
				class: "tm-candidate-row"
			}, [b("div", Su, [b("div", Cu, [i[8] ||= b("span", null, "目标账号", -1), b("span", wu, x(t.account_id ? `#${t.account_id}` : `目标 ${t.ordinal + 1}`), 1)]), b("div", Tu, x(t.message || (t.reason_code ? e.teamReasonLabel(t.reason_code) : "等待后台处理")), 1)]), b("div", Eu, [b("span", { class: v(["tm-badge", `tm-badge--${e.receiptOutcomeBadge(t.acceptance_status).tone}`]) }, x(e.receiptOutcomeBadge(t.acceptance_status).label), 3), t.task_id ? (r(), P("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				onClick: (e) => n("openTask", t.task_id, t.run_id)
			}, " 查看任务 ", 8, Du)) : d("", !0)])]))), 128))], 8, bu),
			e.receiptTotalPages > 1 ? (r(), P("div", Ou, [
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage <= 1 || e.receiptLoading,
					onClick: i[1] ||= (t) => n("loadReceiptPage", e.receiptPage - 1)
				}, " 上一页 ", 8, ku),
				b("span", Au, " 第 " + x(e.receiptPage) + " / " + x(e.receiptTotalPages) + " 页（共 " + x(e.receiptItems?.total ?? e.receipt.counts.unique_count) + " 条） ", 1),
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage >= e.receiptTotalPages || e.receiptLoading,
					onClick: i[2] ||= (t) => n("loadReceiptPage", e.receiptPage + 1)
				}, " 下一页 ", 8, ju)
			])) : d("", !0)
		], 64));
	}
}), Nu = ["aria-busy"], Pu = { class: "tm-dialog__head" }, Fu = { class: "tm-dialog__kicker" }, Iu = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, Lu = { class: "tm-mono" }, Ru = { class: "tm-dialog__desc" }, zu = { class: "tm-mono" }, Bu = ["disabled"], Vu = {
	key: 0,
	class: "tm-dialog__body"
}, Hu = {
	key: 0,
	class: "tm-banner tm-banner--info",
	role: "status"
}, Uu = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Wu = { class: "tm-banner__copy" }, Gu = {
	key: 3,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, Ku = { class: "tm-banner__copy" }, qu = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ju = { class: "tm-banner__copy" }, Yu = {
	key: 1,
	class: "tm-dialog__body"
}, Xu = { class: "tm-dialog__foot" }, Zu = { class: "tm-dialog__foot-right" }, Qu = ["disabled"], $u = ["disabled"], ed = { class: "tm-field__hint" }, td = { class: "tm-dialog__foot-right" }, nd = /* @__PURE__ */ n({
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
		let { stage: o, availableTeams: s, teamsLoading: c, teamsError: u, selectedTeamId: f, selectedTeam: p, preview: m, previewLoading: g, previewError: _, inlineLimitInput: y, savingLimit: S, limitError: C, submitting: T, submitError: E, submitNotice: D, receipt: k, receiptItems: A, receiptLoading: j, receiptError: M, needsTeamPicker: I, effectiveTeamId: L, canConfirmJoin: R, meterOccupiedPercent: z, meterAddedPercent: B, remainingAfterSubmit: V, needsCapacityWait: U, meterToneClass: W, receiptPage: G, receiptTotalPages: ee, onTeamDropdownChange: te, selectAndLoadTeam: ne, loadTeamOptions: K, runPreview: q, saveInlinePlannedLimit: J, confirmJoin: Y, loadReceiptPage: X, requestClose: Z } = Al(n, i);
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
			b("div", Pu, [b("div", null, [
				b("p", Fu, x(N(o) === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				b("h3", Iu, [F(x(N(o) === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), N(o) === "receipt" && N(k) ? (r(), P(h, { key: 0 }, [b("span", Lu, "#" + x(N(k).id), 1), b("span", {
					class: v(["tm-badge", `tm-badge--${N(Ue)(N(k).status)}`]),
					role: "status"
				}, x(N(Cl)(N(k).status)), 3)], 64)) : d("", !0)]),
				b("p", Ru, [N(p) ? (r(), P(h, { key: 0 }, [
					n[10] ||= F(" 目标工作区：", -1),
					b("strong", null, x(N(p).display_name || N(p).name || N(p).workspace_id), 1),
					n[11] ||= F(" （", -1),
					b("span", zu, x(N(p).workspace_id), 1),
					n[12] ||= F("） ", -1)
				], 64)) : (r(), P(h, { key: 1 }, [F(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: N(T) || N(S),
				onClick: n[0] ||= (...e) => N(Z) && N(Z)(...e)
			}, " × ", 8, Bu)]),
			N(o) === "preview" ? (r(), P("div", Vu, [
				l(Ll, {
					"needs-team-picker": N(I),
					"selected-team-id": N(f),
					"teams-loading": N(c),
					submitting: N(T),
					"saving-limit": N(S),
					"available-teams": N(s),
					"teams-error": N(u),
					"format-nullable-count": N(Je),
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
				N(g) ? (r(), P("div", Hu, [...n[13] ||= [b("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : d("", !0),
				N(_) ? (r(), P("div", Uu, [b("div", Wu, x(N(_)), 1), N(L) ? (r(), P("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[2] ||= (e) => N(q)(N(L))
				}, " 重新核算 ")) : d("", !0)])) : d("", !0),
				N(m) ? (r(), P(h, { key: 2 }, [l(Xl, {
					preview: N(m),
					"format-date-time": e.formatDateTime
				}, null, 8, ["preview", "format-date-time"]), l(uu, {
					preview: N(m),
					"meter-tone-class": N(W),
					"meter-occupied-percent": N(z),
					"meter-added-percent": N(B),
					"remaining-after-submit": N(V),
					"needs-capacity-wait": N(U),
					"inline-limit-input": N(y),
					"saving-limit": N(S),
					"limit-error": N(C),
					"format-nullable-count": N(Je),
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
				N(D) ? (r(), P("div", Gu, [b("div", Ku, x(N(D)), 1)])) : d("", !0),
				N(E) ? (r(), P("div", qu, [b("div", Ju, x(N(E)), 1)])) : d("", !0)
			])) : N(k) ? (r(), P("div", Yu, [l(Mu, {
				receipt: N(k),
				"receipt-items": N(A),
				"receipt-loading": N(j),
				"receipt-error": N(M),
				"receipt-page": N(G),
				"receipt-total-pages": N(ee),
				"receipt-outcome-badge": N(Sl),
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
			b("div", Xu, [N(o) === "preview" ? (r(), P(h, { key: 0 }, [n[14] ||= b("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), b("div", Zu, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: N(T) || N(S),
				onClick: n[5] ||= (...e) => N(Z) && N(Z)(...e)
			}, " 取消 ", 8, Qu), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !N(R),
				onClick: n[6] ||= (...e) => N(Y) && N(Y)(...e)
			}, x(N(T) ? "正在受理…" : "确认发起加入"), 9, $u)])], 64)) : (r(), P(h, { key: 1 }, [b("span", ed, " 共请求 " + x(N(k)?.counts.requested_count ?? 0) + " 个目标账号 ", 1), b("div", td, [N(L) ? (r(), P("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: n[7] ||= (e) => i("openTeamDetail", N(L))
			}, " 进入 Team 邀请列表追踪 ")) : d("", !0), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: n[8] ||= (...e) => N(Z) && N(Z)(...e)
			}, " 完成并关闭 ")])], 64))])
		], 40, Nu));
	}
});
// src/features/teams/useTeamsList.ts
function rd(e, t) {
	let n = Vn(() => e.visible), r = g({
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
	let h = Pn(r, H, m), _ = T(() => o.value.length > 0 && o.value.every((e) => d.value.has(e.id))), v = T(() => !_.value && o.value.some((e) => d.value.has(e.id)));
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
			label: `母号角色：${$(r.filters.role)}`,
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
	let { searchDraft: A, setSearchDraft: j, resetSearchDraft: M, submitSearch: N, flushPendingSearch: P, compositionStart: F, compositionEnd: I } = Fn(() => r.filters.q, k);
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
			o.value = n.outOfRange ? [] : r.items, n.outOfRange && (a.value = Nn), c.value = r.total, t.onResult(o.value), r.facets && Object.keys(r.facets).length > 0 && (l.value = r.facets);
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
	return ri({
		visible: () => e.visible,
		shouldPoll: () => o.value.some(nt),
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
function id(e, t) {
	let n = O(!1), r = O(/* @__PURE__ */ new Set());
	async function i(n) {
		if (r.value.has(n.id)) return;
		let i = new Set(r.value);
		i.add(n.id), r.value = i;
		try {
			let r = await e.api.syncTeam(n.id);
			e.callbacks.notify(r.reused ? `工作区「${we(n)}」已有进行中的同步任务` : `已启动工作区「${we(n)}」同步`), await t.fetchList({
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
var ad = {
	scope: "col",
	class: "ui-col-check"
}, od = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], sd = { scope: "col" }, cd = { scope: "col" }, ld = { class: "list-filter-options" }, ud = { class: "list-filter-option" }, dd = ["checked"], fd = [
	"value",
	"checked",
	"onChange"
], pd = { key: 0 }, md = { class: "list-filter-actions" }, hd = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, gd = {
	scope: "col",
	title: "远端待接受的邀请数"
}, _d = { scope: "col" }, vd = { scope: "col" }, yd = { scope: "col" }, bd = { class: "list-filter-options" }, xd = { class: "list-filter-option" }, Sd = ["checked"], Cd = [
	"value",
	"checked",
	"onChange"
], wd = { key: 0 }, Td = { class: "list-filter-actions" }, Ed = /* @__PURE__ */ n({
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
			b("th", ad, [e.mobileFilters ? d("", !0) : (r(), P("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, od))]),
			b("th", sd, [n[23] ||= F(" 工作区 ", -1), l(Y, {
				label: "工作区",
				onStart: n[1] ||= (e) => i("resize", 1, e),
				onNudge: n[2] ||= (e) => i("nudge", 1, e)
			})]),
			b("th", cd, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "管理母号",
				active: !!e.filters.role,
				summary: e.filters.role ? N($)(e.filters.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[6] ||= (e) => i("filter", e ? "role" : null)
			}, {
				default: a(() => [b("fieldset", ld, [
					n[25] ||= b("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
					b("label", ud, [b("input", {
						type: "radio",
						name: "team-role",
						value: "",
						checked: !e.filters.role,
						onChange: n[3] ||= (e) => i("role", "")
					}, null, 40, dd), n[24] ||= b("span", null, "全部角色", -1)]),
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
						}, null, 40, fd),
						b("span", null, x(t.label), 1),
						u("role", t.value) === null ? d("", !0) : (r(), P("small", pd, x(u("role", t.value)), 1))
					])), 64))
				]), b("div", md, [b("button", {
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
			b("th", hd, [n[26] ||= F(" 已确认 ", -1), l(Y, {
				label: "已确认成员",
				onStart: n[9] ||= (e) => i("resize", 3, e),
				onNudge: n[10] ||= (e) => i("nudge", 3, e)
			})]),
			b("th", gd, [n[27] ||= F(" 待接受 ", -1), l(Y, {
				label: "待接受邀请",
				onStart: n[11] ||= (e) => i("resize", 4, e),
				onNudge: n[12] ||= (e) => i("nudge", 4, e)
			})]),
			b("th", _d, [n[28] ||= F(" 处理中 ", -1), l(Y, {
				label: "处理中",
				onStart: n[13] ||= (e) => i("resize", 5, e),
				onNudge: n[14] ||= (e) => i("nudge", 5, e)
			})]),
			b("th", vd, [n[29] ||= F(" 席位 / 上限 ", -1), l(Y, {
				label: "席位 / 上限",
				onStart: n[15] ||= (e) => i("resize", 6, e),
				onNudge: n[16] ||= (e) => i("nudge", 6, e)
			})]),
			b("th", yd, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(G, {
				label: "最近同步",
				active: !!e.filters.lastSyncStatus,
				summary: e.filters.lastSyncStatus ? N(ke)(e.filters.lastSyncStatus) : "",
				open: e.visible && e.openFilter === "lastSyncStatus",
				"onUpdate:open": n[20] ||= (e) => i("filter", e ? "lastSyncStatus" : null)
			}, {
				default: a(() => [b("fieldset", bd, [
					n[31] ||= b("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
					b("label", xd, [b("input", {
						type: "radio",
						name: "team-sync",
						value: "",
						checked: !e.filters.lastSyncStatus,
						onChange: n[17] ||= (e) => i("sync-status", "")
					}, null, 40, Sd), n[30] ||= b("span", null, "全部同步状态", -1)]),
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
						}, null, 40, Cd),
						b("span", null, x(t.label), 1),
						u("lastSyncStatus", t.value) === null ? d("", !0) : (r(), P("small", wd, x(u("lastSyncStatus", t.value)), 1))
					])), 64))
				]), b("div", Td, [b("button", {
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
}), Dd = { class: "ui-col-check" }, Od = ["aria-label", "checked"], kd = { "data-label": "工作区" }, Ad = { class: "tm-workspace-identity" }, jd = { class: "tm-workspace-copy" }, Md = { class: "tm-workspace-title-row" }, Nd = ["title"], Pd = { class: "tm-workspace-sub" }, Fd = ["title"], Id = { class: "tm-workspace-sub" }, Ld = ["aria-label"], Rd = { "data-label": "管理母号" }, zd = { class: "tm-cell-stack" }, Bd = { class: "tm-cell-primary" }, Vd = ["title"], Hd = { key: 1 }, Ud = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, Wd = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Gd = { "data-label": "已确认成员" }, Kd = { class: "tm-metric-cell" }, qd = { "data-label": "待接受邀请" }, Jd = { class: "tm-metric-cell" }, Yd = { "data-label": "处理中" }, Xd = { class: "tm-metric-cell" }, Zd = { "data-label": "席位 / 上限" }, Qd = { class: "tm-cell-stack" }, $d = { class: "tm-cell-primary" }, ef = { class: "tm-cell-sub" }, tf = { "data-label": "最近同步" }, nf = { class: "tm-cell-stack" }, rf = { class: "tm-cell-primary" }, af = {
	key: 0,
	class: "tm-badge__dot"
}, of = { class: "tm-cell-sub tm-tabular" }, sf = { "data-label": "操作" }, cf = { class: "tm-row-actions" }, lf = ["disabled"], uf = ["data-team-more"], df = /* @__PURE__ */ n({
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
			b("td", Dd, [b("input", {
				type: "checkbox",
				"aria-label": `选择工作区 ${N(we)(e.team)}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.team.id, t.target.checked)
			}, null, 40, Od)]),
			b("td", kd, [b("div", Ad, [b("div", {
				class: "tm-workspace-avatar",
				style: E({ "--tm-hue": String(N(et)(e.team.workspace_id)) }),
				"aria-hidden": "true"
			}, x(N(tt)(N(we)(e.team))), 5), b("div", jd, [
				b("div", Md, [b("button", {
					type: "button",
					class: "tm-workspace-name-btn",
					title: N(we)(e.team),
					onClick: o[1] ||= (t) => n("open-detail", e.team.id, "members")
				}, x(N(we)(e.team)), 9, Nd)]),
				b("div", Pd, [b("span", {
					class: "tm-mono",
					title: e.team.workspace_id
				}, x(e.team.workspace_id), 9, Fd)]),
				b("div", Id, [b("span", { class: v(["tm-badge", i(N(Me)(e.team.availability?.status))]) }, x(N(je)(e.team.availability?.status)), 3)]),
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
				}, " 同步任务 #" + x(e.team.latest_sync_task.task_id), 9, Ld)) : d("", !0)
			])])]),
			b("td", Rd, [b("div", zd, [b("div", Bd, [e.team.manager_account.id ? (r(), P("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn",
				title: e.team.manager_account.email || void 0,
				onClick: o[3] ||= (t) => n("account", e.team.manager_account.id)
			}, x(e.team.manager_account.email || `#${e.team.manager_account.id}`), 9, Vd)) : (r(), P("span", Hd, x(e.team.manager_account.email || "—"), 1))]), b("div", Ud, [b("span", { class: v(["tm-badge", i(N(De)(e.team.role))]) }, x(N($)(e.team.role)), 3), e.team.manager_account.archived ? (r(), P("span", Wd, "已归档")) : d("", !0)])])]),
			b("td", Gd, [b("div", Kd, [b("span", { class: v(["tm-metric-val", { "is-null": e.team.confirmed_member_count === null }]) }, x(N(Je)(e.team.confirmed_member_count, "待同步")), 3)])]),
			b("td", qd, [b("div", Jd, [b("span", { class: v(["tm-metric-val", { "is-null": e.team.pending_invite_count === null }]) }, x(N(Je)(e.team.pending_invite_count, "待同步")), 3)])]),
			b("td", Yd, [b("div", Xd, [b("span", { class: v(["tm-metric-val", { "is-processing": (e.team.processing_count ?? 0) > 0 }]) }, x(N(Je)(e.team.processing_count, "—")), 3)])]),
			b("td", Zd, [b("div", Qd, [b("div", $d, [b("span", null, x(N(Ye)(e.team).primary), 1)]), b("div", ef, [b("span", { class: v(["tm-badge", i(N(Ye)(e.team).tone)]) }, x(N(Ye)(e.team).secondary), 3)])])]),
			b("td", tf, [b("div", nf, [b("div", rf, [b("span", { class: v(["tm-badge", i(N(Ae)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), P("span", af)) : d("", !0), F(" " + x(N(ke)(e.team.last_sync_status)), 1)], 2)]), b("div", of, x(e.team.last_synced_at ? e.formatDateTime(e.team.last_synced_at) : "暂无成功快照"), 1)])]),
			b("td", sf, [b("div", cf, [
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
				}, x(e.syncing ? "同步中" : "同步"), 9, lf),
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
						}, "···", 8, uf)]),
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
}), ff = ["aria-busy"], pf = /* @__PURE__ */ n({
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
		let n = e, { mobileFilters: i, selection: s } = fi(n, "全选当前页工作区", () => !n.items.length), c = t, { widths: u, total: f, resize: p, resizeWithKeyboard: m } = J({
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
			l(Ed, {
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
			b("tbody", null, [(r(!0), P(h, null, o(e.items, (t) => (r(), y(df, {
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
		], 4)], 40, ff)], 64));
	}
}), mf = ["aria-busy"], hf = { class: "tm-dialog__head" }, gf = ["disabled"], _f = {
	key: 0,
	class: "tm-cell-stack"
}, vf = { class: "tm-field__hint tm-mono" }, yf = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, bf = { class: "tm-banner__copy" }, xf = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Sf = { class: "tm-dialog__foot-right" }, Cf = ["disabled"], wf = ["disabled"], Tf = /* @__PURE__ */ n({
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
		}, [b("div", hf, [n[0] ||= b("div", null, [b("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), b("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), b("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: s.value,
			onClick: h
		}, "×", 8, gf)]), b("form", {
			class: "tm-dialog__body",
			onSubmit: w(g, ["prevent"])
		}, [
			e.team ? (r(), P("div", _f, [b("strong", null, x(N(we)(e.team)), 1), b("span", vf, x(e.team.workspace_id), 1)])) : d("", !0),
			n[2] ||= b("div", { class: "tm-banner tm-banner--warning" }, [b("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, "将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。")], -1),
			c.value ? (r(), P("div", yf, [b("div", bf, x(c.value), 1)])) : d("", !0),
			b("div", xf, [n[1] ||= b("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), b("div", Sf, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: s.value,
				onClick: h
			}, x(l.value ? "关闭并刷新" : "取消"), 9, Cf), b("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: s.value || !e.team || l.value
			}, x(s.value ? "删除中…" : "确认删除"), 9, wf)])])
		], 32)], 40, mf));
	}
}), Ef = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, Df = { class: "ui-list-count" }, Of = { key: 0 }, kf = { class: "tm-search-box" }, Af = ["value"], jf = ["disabled"], Mf = ["disabled"], Nf = {
	key: 0,
	class: "ui-list-bulkbar"
}, Pf = { class: "ui-list-bulkbar__count" }, Ff = /* @__PURE__ */ n({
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
		let y = rd(o, {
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
		}), { query: C, searchDraft: w, loading: T, error: E, items: D, total: k, facets: A, selectedIds: j, pageSelected: M, pageIndeterminate: I, activeFilterChips: L, isFiltered: R, toggleSelectAllPage: z, toggleSelectRow: B, clearSelection: V, removeFilter: H, clearAllFilters: U, clearSearch: W, applyRoleFilter: G, applySyncStatusFilter: K, handlePageChange: q, handleSizeChange: J, fetchList: Y, submitSearch: X, setSearchDraft: Z, compositionStart: re, compositionEnd: ie } = y, { bulkSyncing: ae, syncingIds: oe, handleSyncOne: se, handleBulkSync: ce } = id(o, y);
		function le(e) {
			_(), o.callbacks.openTasksForTeam(e.id, we(e));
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
			let t = p.value ? we(p.value) : e;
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
		}, [b("section", Ef, [
			l(ne, { filtered: N(R) }, {
				actions: a(() => [
					b("button", {
						type: "button",
						class: "tm-btn",
						disabled: !N(j).size || N(ae),
						onClick: n[5] ||= (e) => void N(ce)()
					}, x(N(ae) ? "同步提交中…" : "同步选中"), 9, jf),
					b("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: N(T),
						onClick: n[6] ||= (e) => void N(Y)()
					}, x(N(T) ? "刷新中…" : "刷新"), 9, Mf),
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: n[7] ||= (e) => c("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: a(() => [
					b("span", Df, [F(" 共 " + x(N(k).toLocaleString()) + " 个工作区 ", 1), N(j).size ? (r(), P("small", Of, "已选 " + x(N(j).size) + " 项", 1)) : d("", !0)]),
					b("div", kf, [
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
						}, null, 40, Af),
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
			N(j).size ? (r(), P("div", Nf, [b("span", Pf, "已跨页选中 " + x(N(j).size) + " 个工作区", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[8] ||= (...e) => N(V) && N(V)(...e)
			}, " 清空选择 ")])) : d("", !0),
			l(pf, {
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
		]), l(Tf, {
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
function If(e) {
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
function Lf(e) {
	let { listRef: n } = e, r = If(e.initialNavigation), i = O(r.view), a = O(r.team_id ?? null), o = O(r.section ?? "members"), s = O({}), c = T(() => a.value && s.value[a.value] || ""), l = O(0), u = p(null);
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
		let p = If(r), m = i.value === "list";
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
function Rf(e) {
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
var zf = { class: "tm-page-shell" }, Bf = /* @__PURE__ */ n({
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
		let n = e, i = O(n.initialVisible), a = O(null), o = O(null), s = Lf({
			initialNavigation: n.initialNavigation,
			callbacks: () => n.callbacks,
			listRef: a,
			closeExternalInviteForNavigation: (e) => S.closeExternalInviteForNavigation(e)
		}), { view: c, activeTeamId: u, activeSection: f, joinRequestFilterId: p, activeDetailTeam: m, clearJoinRequestFilter: h, navigationState: g, navigate: _, handleOpenDetail: v, handleBackToList: b, handleUpdateSection: x } = s, S = Rf({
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
		}), (t, n) => (r(), P("div", zf, [
			A(l(Ff, {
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
			N(c) === "detail" && N(u) ? (r(), y(Vc, {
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
			l(On, {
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
			l(cl, {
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
			l($r, {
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
			l(nd, {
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
			l(yl, {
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
function Vf(e, t) {
	let n = t.api ?? V(), r = D(Bf, {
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
export { Vf as mountTeams };
