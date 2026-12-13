import { $ as e, A as t, C as n, F as r, H as i, K as a, L as o, M as s, Q as c, S as l, U as u, _ as d, a as f, at as p, c as m, d as h, et as g, f as _, ft as v, g as y, h as b, ht as x, j as S, k as C, l as w, m as T, mt as E, n as D, nt as O, o as k, q as A, s as j, ut as M, v as N, x as P, y as F } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { a as I, i as L, o as R, r as z, t as B } from "./teams-CMgkRdWA.js";
import { t as V } from "./useNativeDialog-dX46RJjf.js";
import { t as H } from "./errorLabels-BBfo7YJe.js";
import { r as U, t as ee } from "./ListFilterSummary-8Ot7gR5M.js";
import { t as te } from "./ListPagination-BPrxmoJH.js";
import { t as ne } from "./ListToolbar-DcggJyU2.js";
import { t as W } from "./MobileListTools-BoCZQrpr.js";
import { n as G } from "./usePageScroll-LtKp46lw.js";
import { n as re, t as K } from "./ColumnResizer-CQJ5BWt2.js";
import { t as q } from "./ListResult-CKrP-yPD.js";
import { n as J } from "./tasks-CZxXcv3L.js";
import { i as Y } from "./taskIds-BlchWwUp.js";
import { a as X, i as ie, n as ae, r as oe } from "./ChoiceSurface-B-5fEs9P.js";
// src/features/teams/teamBindingState.ts
var se = [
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
function ce(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function le(e) {
	return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
}
function ue(e) {
	let t = O(""), n = O(!1), r = O(""), i = O([]), a = O(null), o = O({}), s = O(!1), c = O(""), l = O(null), u = O(!1), d = O(""), f = O(""), p = O(Date.now()), m = O(""), h = O(""), g = O(""), _ = O(!1), v = O(null), y = O(!1), b = { value: 0 }, x = T(() => e.open && e.visible), S = T(() => e.mode === "change_manager"), C = T(() => i.value.find((e) => e.id === a.value) ?? null), w = T(() => u.value || l.value?.status === "queued" || l.value?.status === "running"), E = T(() => {
		if (y.value) return !0;
		if (!l.value || !l.value.expires_at) return !1;
		let e = Date.parse(l.value.expires_at);
		return Number.isFinite(e) && e <= p.value;
	}), D = T(() => l.value?.workspaces.find((e) => e.workspace_id === f.value) ?? null), k = T(() => {
		let e = l.value;
		if (!e) return -1;
		if (e.status === "success" || e.stage === "complete") return se.length;
		let t = se.findIndex((t) => t.key === e.stage);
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
function de(e) {
	if (!Array.isArray(e)) return [];
	let t = [];
	for (let n of e) {
		if (!n || typeof n != "object") continue;
		let e = n, r = z(e.team_id);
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
async function fe(e, t) {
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
function pe({ response: e, rawText: t }) {
	let n = t ? R(t) : null;
	if (!e.ok || !n || n.ok === !1 || !Array.isArray(n.items)) {
		let t = n && typeof n.error == "string" && n.error || n && typeof n.message == "string" && n.message || `加载本地账号失败（HTTP ${e.status}）`;
		throw Error(t);
	}
	let r = [];
	for (let e of n.items) {
		if (!e || typeof e != "object") continue;
		let t = e, n = z(t.id);
		n && r.push({
			id: n,
			email: String(t.email || `账号 #${n}`),
			archived: !!t.archived,
			account_status: String(t.account_status || "未知状态"),
			team_memberships: de(t.team_memberships)
		});
	}
	return r;
}
// src/features/teams/useTeamBindingAccounts.ts
function me(e) {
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
			let r = await fe(n.value, e.signal);
			if (!r || e.signal.aborted || c !== e || !t.value) return;
			let i = pe(r);
			a.value = i, !o.value && i.length === 1 && !s(i[0]) && (o.value = i[0].id);
		} catch (t) {
			if (ce(t) || e.signal.aborted || c !== e) return;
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
function Z(e, t) {
	let n = String(e || t?.code || "").trim();
	return ve[n] || (n ? H({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function Q(e) {
	return e.display_name || e.name || e.workspace_id;
}
function ye(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var be = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function xe(e) {
	return be[e] || "待核验";
}
function Se(e) {
	return e === "owner" ? "active" : e === "admin" ? "success" : e === "unknown" ? "warning" : "neutral";
}
var Ce = Object.freeze({
	never: "未同步",
	queued: "排队同步",
	running: "同步中",
	success: "已同步",
	partial_success: "部分同步",
	failed: "同步失败",
	interrupted: "同步中断"
});
function we(e) {
	return Ce[e || "never"] || "待同步";
}
function Te(e) {
	return e === "success" ? "success" : e === "queued" || e === "running" ? "active" : e === "failed" ? "danger" : e === "partial_success" || e === "interrupted" ? "warning" : "neutral";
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
	return t?.message?.trim() || (t?.reason_code ? Z(t.reason_code) : "");
}
function ke(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? Z(t.code) : "") || Oe(e) || "同步任务未返回失败原因，请查看最近同步任务";
}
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
var Ve = Object.freeze({
	purchased_seats: "已购席位",
	planned_member_limit: "本地计划上限",
	unavailable: "席位待确认"
});
function He(e) {
	return Ve[e || "unavailable"] || "席位待确认";
}
function $(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function Ue(e) {
	let t = ye(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function We(e) {
	return {
		primary: Pe(e.invitation_state),
		secondary: `成员：${je(e.membership_state)}`,
		tone: e.membership_state === "joined" ? "success" : e.invitation_state === "pending" ? "active" : e.invitation_state === "revoked" || e.invitation_state === "expired" ? "danger" : "neutral"
	};
}
function Ge(e) {
	return e.invite_only === !0 || e.account === null;
}
function Ke(e) {
	let t = e.latest_execution;
	return {
		primary: (Ge(e) ? {
			queued: "排队发送邀请",
			running: "正在发送邀请",
			waiting: "等待发送邀请"
		}[t.status] : void 0) || Le(t.status),
		secondary: [Be(t.stage), t.waiting_reason_code ? Z(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: Re(t.status)
	};
}
function qe(e) {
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
	} : Ie.has(t.status) ? {
		label: Ge(e) ? "正在发送邀请" : "正在处理加入",
		secondary: "",
		detail: "",
		tone: "active"
	} : Ge(e) && e.invitation_state === "pending" ? {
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
function Je(e) {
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
function Ye(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function Xe(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/useTeamBindingProbe.ts
function Ze(e, t) {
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
			if (ce(e) || r.signal.aborted) return;
			o.value = !1, s.value = e instanceof I || e instanceof Error ? e.message : "轮询探测状态失败";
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
				manager_account_id: L(l, "管理母号 ID"),
				...r.value && e.team ? { target_workspace_id: e.team.workspace_id } : {}
			}, u.signal);
			if (u.signal.aborted || !n.value) return;
			await E(t.probe_id, u);
		} catch (e) {
			if (ce(e) || u.signal.aborted) return;
			o.value = !1, s.value = e instanceof I || e instanceof Error ? e.message : "发起绑定探测失败";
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
function Qe(e, t, n) {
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
				if (e instanceof I) {
					if (e.code === "team_probe_expired" || e.code === "probe_expired") {
						m.value = !0, l.value = "核验结果已过期，请重新探测后再提交";
						return;
					}
					if (e.code === "team_already_bound") {
						let t = z(e.details.existing_team_id);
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
				if (e instanceof I) {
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
function $e(e, t) {
	let n = ue(e), { searchQuery: r, accountsLoading: i, accountsError: a, accounts: o, selectedAccountId: s, probe: c, probeError: l, selectedWorkspaceId: d, displayNameInput: f, plannedLimitInput: p, formError: m, conflictExistingTeamId: h, forceProbeExpired: g, nowMs: _, submitting: v, dialogSession: y, isActiveDialog: b } = n, x = me(n), { abortSearch: C, fetchAccounts: w, clearSearchTimer: T, hasSearchController: E } = x, { abortManagerAssociations: D, fetchManagerAssociations: O, resetManagerAssociations: k } = he(e, n), A = Ze(e, n), { abortProbePolling: j, clearProbeTimers: M, resumeProbe: N } = A, { submit: P } = Qe(e, n, t);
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
var et = { class: "tm-field" }, tt = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, nt = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, rt = ["disabled"], it = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, at = { class: "tm-banner__copy" }, ot = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, st = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, ct = { class: "tm-banner__copy" }, lt = ["aria-busy"], ut = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, dt = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, ft = ["onClick"], pt = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, mt = [
	"checked",
	"aria-label",
	"onChange"
], ht = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, gt = { class: "tm-cell-primary" }, _t = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, vt = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, yt = { class: "tm-badge tm-badge--neutral" }, bt = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, xt = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, St = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Ct = ["disabled", "onClick"], wt = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, Tt = { class: "tm-field__hint" }, Et = ["disabled"], Dt = /* @__PURE__ */ n({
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
		return (t, n) => (r(), N("section", et, [
			b("div", tt, [n[8] ||= b("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), b("div", nt, [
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
				}, null, 40, rt), [[k, a.value]]),
				a.value ? (r(), N("button", {
					key: 0,
					type: "button",
					class: "tm-search-box__clear",
					"aria-label": "清空搜索",
					onClick: n[3] ||= (e) => i("clearSearch")
				}, " × ")) : d("", !0)
			])]),
			e.accountsError ? (r(), N("div", it, [b("div", at, x(e.accountsError), 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[4] ||= (e) => i("fetchAccounts")
			}, "重试")])) : d("", !0),
			e.managerAssociationsLoading ? (r(), N("div", ot, " 正在读取本地管理母号关联… ")) : d("", !0),
			e.managerAssociationsError ? (r(), N("div", st, [b("div", ct, "读取本地管理母号关联失败：" + x(e.managerAssociationsError) + "，暂未取得完整关联。", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[5] ||= (e) => i("fetchManagerAssociations")
			}, "重试关联读取")])) : d("", !0),
			b("div", {
				class: "tm-candidate-list",
				style: { "max-height": "210px" },
				"aria-busy": e.accountsLoading
			}, [e.accountsLoading && !e.accounts.length ? (r(), N("div", ut, " 正在搜索本地账号… ")) : e.accounts.length ? d("", !0) : (r(), N("div", dt, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (r(!0), N(h, null, o(e.accounts, (t) => (r(), N("div", {
				key: t.id,
				class: v(["tm-candidate-row", { "is-selected": e.selectedAccountId === t.id }]),
				style: { cursor: "pointer" },
				onClick: (e) => i("selectAccount", t.id)
			}, [b("div", pt, [b("input", {
				type: "radio",
				name: "tm_bind_manager_account",
				checked: e.selectedAccountId === t.id,
				"aria-label": `选择母号 ${t.email}`,
				onChange: (e) => i("selectAccount", t.id)
			}, null, 40, mt), b("div", ht, [
				b("div", gt, [
					b("span", null, x(t.email), 1),
					b("span", _t, "#" + x(t.id), 1),
					t.archived ? (r(), N("span", vt, "已归档")) : d("", !0),
					b("span", yt, x(t.account_status), 1),
					e.isCurrentManager(t) ? (r(), N("span", bt, "当前母号")) : d("", !0)
				]),
				e.localManagerTeamsByAccountId[t.id]?.length ? (r(), N("div", xt, [n[9] ||= b("span", null, "本地管理母号：", -1), (r(!0), N(h, null, o(e.localManagerTeamsByAccountId[t.id], (e) => (r(), N("span", {
					key: e.id,
					class: "acc-team-pill"
				}, x(e.display_name || e.name || e.workspace_id), 1))), 128))])) : d("", !0),
				t.team_memberships.length ? (r(), N("div", St, [n[10] ||= b("span", null, "已关联 Team：", -1), (r(!0), N(h, null, o(t.team_memberships, (t) => (r(), N("span", {
					key: `${t.team_id}:${t.workspace_id}`,
					class: "acc-team-pill"
				}, x(t.display_name || t.name || `Team #${t.team_id}`) + " · " + x(e.teamRoleLabel(t.role)), 1))), 128))])) : d("", !0)
			])]), b("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: w((e) => i("startProbe", t.id), ["stop"])
			}, x(e.isProbeRunning && e.selectedAccountId === t.id ? "探测中…" : "探测并核验工作区"), 9, Ct)], 10, ft))), 128))], 8, lt),
			e.selectedAccount ? (r(), N("div", wt, [b("span", Tt, [
				n[11] ||= P(" 已选账号：", -1),
				b("strong", null, x(e.selectedAccount.email), 1),
				P("（#" + x(e.selectedAccount.id) + "） ", 1)
			]), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary tm-btn--sm",
				disabled: e.isProbeRunning || e.submitting,
				onClick: n[6] ||= (e) => i("startProbe")
			}, x(e.isProbeRunning ? "正在探测工作区…" : "探测并核验工作区"), 9, Et)])) : d("", !0)
		]));
	}
}), Ot = {
	key: 0,
	class: "tm-field"
}, kt = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, At = { class: "tm-probe-step__dot" }, jt = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Mt = { class: "tm-banner__copy" }, Nt = ["disabled"], Pt = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Ft = ["disabled"], It = /* @__PURE__ */ n({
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
		return (t, i) => (r(), N(h, null, [e.probe || e.probeLoading || e.probeError ? (r(), N("section", Ot, [
			i[2] ||= b("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
			b("div", kt, [(r(!0), N(h, null, o(e.probeStageSteps, (t, n) => (r(), N("div", {
				key: t.key,
				class: v(["tm-probe-step", e.stepClass(n)])
			}, [b("span", At, x(e.stepClass(n)["is-done"] ? "✓" : n + 1), 1), b("span", null, x(t.label), 1)], 2))), 128))]),
			e.probeError ? (r(), N("div", jt, [b("div", Mt, [b("span", null, x(e.probeError), 1)]), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
				onClick: i[0] ||= (e) => n("startProbe")
			}, " 重新探测 ", 8, Nt)])) : d("", !0)
		])) : d("", !0), e.probe && e.probe.status === "success" && e.isProbeExpired ? (r(), N("div", Pt, [i[3] ||= b("div", { class: "tm-banner__copy" }, [b("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), b("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			disabled: !e.selectedAccountId || e.isProbeRunning || e.submitting,
			onClick: i[1] ||= (e) => n("startProbe")
		}, " 重新探测 ", 8, Ft)])) : d("", !0)], 64));
	}
}), Lt = {
	key: 0,
	class: "tm-field"
}, Rt = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, zt = { class: "tm-field__hint" }, Bt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Vt = {
	key: 1,
	class: "tm-workspace-list"
}, Ht = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], Ut = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, Wt = [
	"checked",
	"disabled",
	"onChange"
], Gt = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Kt = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, qt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Jt = { class: "tm-plan-tag" }, Yt = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, Xt = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, Zt = /* @__PURE__ */ n({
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
		return (t, i) => e.probe && e.probe.status === "success" ? (r(), N("section", Lt, [b("div", Rt, [i[0] ||= b("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), b("span", zt, " 核验账号：" + x(e.probe.manager_account.email || `#${e.probe.manager_account.id}`), 1)]), e.probe.workspaces.length ? (r(), N("div", Vt, [(r(!0), N(h, null, o(e.probe.workspaces, (t) => (r(), N("div", {
			key: t.workspace_id,
			class: v(["tm-workspace-option", {
				"is-selected": e.selectedWorkspaceId === t.workspace_id,
				"is-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired
			}]),
			role: "radio",
			"aria-checked": e.selectedWorkspaceId === t.workspace_id,
			"aria-disabled": !e.isWorkspaceSelectable(t) || e.isProbeExpired,
			onClick: (e) => n("selectWorkspace", t)
		}, [b("div", Ut, [b("input", {
			type: "radio",
			name: "tm_probe_workspace",
			checked: e.selectedWorkspaceId === t.workspace_id,
			disabled: !e.isWorkspaceSelectable(t) || e.isProbeExpired || e.submitting,
			style: { "margin-top": "3px" },
			onChange: (e) => n("selectWorkspace", t)
		}, null, 40, Wt), b("div", Gt, [
			b("div", Kt, [
				b("span", null, x(t.name || t.workspace_id), 1),
				b("span", qt, x(t.workspace_id), 1),
				b("span", Jt, x(t.workspace_type === "team" ? "Team" : t.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
				b("span", { class: v(["tm-badge", `tm-badge--${e.teamRoleTone(t.role)}`]) }, x(e.teamRoleLabel(t.role)), 3),
				b("span", { class: v(["tm-badge", t.can_manage === !0 ? "tm-badge--success" : t.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, x(t.can_manage === !0 ? "可管理" : t.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
			]),
			b("div", Yt, [b("span", null, x(e.formatWorkspaceSeats(t.purchased_seats)), 1)]),
			e.isWorkspaceSelectable(t) ? d("", !0) : (r(), N("div", Xt, " 不可选原因：" + x(e.workspaceDisabledReason(t)), 1))
		])])], 10, Ht))), 128))])) : (r(), N("div", Bt, [...i[1] ||= [b("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : d("", !0);
	}
}), Qt = {
	key: 0,
	class: "tm-field"
}, $t = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, en = { class: "tm-form-grid" }, tn = { class: "tm-field" }, nn = ["placeholder", "disabled"], rn = { class: "tm-field" }, an = ["disabled"], on = /* @__PURE__ */ n({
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
		return (t, n) => !e.isChangeManager && e.probe && e.probe.status === "success" && e.selectedWorkspace ? (r(), N("section", Qt, [
			n[7] ||= b("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
			e.selectedWorkspace.purchased_seats === null ? (r(), N("div", $t, [...n[2] ||= [b("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : d("", !0),
			b("div", en, [b("label", tn, [
				n[3] ||= b("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.selectedWorkspace.name || "留空则使用远端工作区名称",
					disabled: e.submitting
				}, null, 8, nn), [[k, a.value]]),
				n[4] ||= b("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
			]), b("label", rn, [
				n[5] ||= b("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[1] ||= (e) => o.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "正整数（含母号），留空不设上限",
					disabled: e.submitting
				}, null, 8, an), [[k, o.value]]),
				n[6] ||= b("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
			])])
		])) : d("", !0);
	}
}), sn = ["aria-busy"], cn = { class: "tm-dialog__head" }, ln = { class: "tm-dialog__kicker" }, un = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, dn = { class: "tm-dialog__desc" }, fn = { class: "tm-mono" }, pn = ["disabled"], mn = { class: "tm-dialog__body" }, hn = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, gn = { class: "tm-banner__copy" }, _n = { class: "tm-dialog__foot" }, vn = { class: "tm-field__hint" }, yn = { class: "tm-dialog__foot-right" }, bn = ["disabled"], xn = ["disabled"], Sn = /* @__PURE__ */ n({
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
		V(a, () => n.open && n.visible, () => n.visible);
		let { searchQuery: o, accountsLoading: s, accountsError: u, accounts: f, selectedAccountId: p, localManagerTeamsByAccountId: m, managerAssociationsLoading: g, managerAssociationsError: _, probe: v, probeLoading: y, probeError: S, selectedWorkspaceId: C, displayNameInput: T, plannedLimitInput: E, formError: D, submitting: k, conflictExistingTeamId: A, isChangeManager: j, selectedAccount: F, isProbeRunning: I, isProbeExpired: L, selectedWorkspace: R, canSubmit: z, isCurrentManager: B, isWorkspaceSelectable: H, workspaceDisabledReason: U, stepClass: ee, fetchAccounts: te, scheduleSearch: ne, clearSearch: W, fetchManagerAssociations: G, selectAccount: re, startProbe: K, selectWorkspace: q, submit: J, requestClose: Y } = $e(n, i);
		function X(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Y();
		}
		return (t, n) => (r(), N("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": M(k) || M(I),
			onCancel: n[8] ||= w((...e) => M(Y) && M(Y)(...e), ["prevent"]),
			onClick: X
		}, [
			b("div", cn, [b("div", null, [
				b("p", ln, x(M(j) ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				b("h3", un, x(M(j) ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				b("p", dn, [M(j) && e.team ? (r(), N(h, { key: 0 }, [
					n[9] ||= P(" 目标工作区：", -1),
					b("strong", null, x(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[10] ||= P(" （", -1),
					b("span", fn, x(e.team.workspace_id), 1),
					n[11] ||= P("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (r(), N(h, { key: 1 }, [P(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: M(k),
				onClick: n[0] ||= (...e) => M(Y) && M(Y)(...e)
			}, " × ", 8, pn)]),
			b("div", mn, [
				l(Dt, {
					"search-query": M(o),
					"onUpdate:searchQuery": n[1] ||= (e) => c(o) ? o.value = e : null,
					submitting: M(k),
					"accounts-error": M(u),
					"manager-associations-loading": M(g),
					"manager-associations-error": M(_),
					"accounts-loading": M(s),
					accounts: M(f),
					"selected-account-id": M(p),
					"local-manager-teams-by-account-id": M(m),
					"is-probe-running": M(I),
					"selected-account": M(F),
					"is-current-manager": M(B),
					"team-role-label": M(xe),
					onScheduleSearch: M(ne),
					onFetchAccounts: M(te),
					onClearSearch: M(W),
					onFetchManagerAssociations: M(G),
					onSelectAccount: M(re),
					onStartProbe: M(K)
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
				l(It, {
					probe: M(v),
					"probe-loading": M(y),
					"probe-error": M(S),
					"probe-stage-steps": M(se),
					"step-class": M(ee),
					"selected-account-id": M(p),
					"is-probe-running": M(I),
					submitting: M(k),
					"is-probe-expired": M(L),
					onStartProbe: n[2] ||= (e) => M(K)()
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
				l(Zt, {
					probe: M(v),
					"selected-workspace-id": M(C),
					"is-probe-expired": M(L),
					submitting: M(k),
					"is-workspace-selectable": M(H),
					"format-workspace-seats": M(le),
					"workspace-disabled-reason": M(U),
					"team-role-label": M(xe),
					"team-role-tone": M(Se),
					onSelectWorkspace: M(q)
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
				l(on, {
					"display-name-input": M(T),
					"onUpdate:displayNameInput": n[3] ||= (e) => c(T) ? T.value = e : null,
					"planned-limit-input": M(E),
					"onUpdate:plannedLimitInput": n[4] ||= (e) => c(E) ? E.value = e : null,
					"is-change-manager": M(j),
					probe: M(v),
					"selected-workspace": M(R),
					submitting: M(k)
				}, null, 8, [
					"display-name-input",
					"planned-limit-input",
					"is-change-manager",
					"probe",
					"selected-workspace",
					"submitting"
				]),
				M(D) ? (r(), N("div", hn, [b("div", gn, x(M(D)), 1), M(A) ? (r(), N("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: n[5] ||= (e) => i("openExistingTeam", M(A))
				}, " 打开已绑定 Team ")) : d("", !0)])) : d("", !0)
			]),
			b("div", _n, [b("span", vn, [M(j) ? (r(), N(h, { key: 0 }, [P(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (r(), N(h, { key: 1 }, [P(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), b("div", yn, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: M(k),
				onClick: n[6] ||= (...e) => M(Y) && M(Y)(...e)
			}, " 取消 ", 8, bn), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !M(z),
				onClick: n[7] ||= (...e) => M(J) && M(J)(...e)
			}, x(M(k) ? "提交中…" : M(j) ? "确认更换母号" : "确认绑定工作区"), 9, xn)])])
		], 40, sn));
	}
});
// src/features/teams/teamCandidatePickerState.ts
function Cn(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function wn(e) {
	return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? Z(e.reason_code) : Tn(e.category).label;
}
function Tn(e) {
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
function En(e) {
	let t = O(""), n = O(!0), r = O(!1), i = O(!1), a = O(!1), o = O(!1), s = O(1), c = O(0), l = O(!1), u = O(""), d = O([]), f = null, p = null, m = T(() => e.open && e.visible), h = T(() => Math.max(1, Math.ceil(c.value / 20)));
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
			if (Cn(e) || t.signal.aborted) return;
			u.value = e instanceof I || e instanceof Error ? e.message : "加载候选账号失败";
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
function Dn(e) {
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
function On(e, t, n, r) {
	let i = O(!1), a = O(""), o = O(!1), s = O(""), c = O(null), l = null;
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
				reason: wn(t)
			}) : (n(t.account.id, t.account.email), o++);
			c.value = s.length || l.length || d.length ? {
				matchedIneligible: s,
				notFound: l,
				ambiguous: d
			} : null, o > 0 ? r(`已解析并勾选 ${o} 个可选账号`) : c.value || r("没有可勾选的账号");
		} catch (e) {
			if (Cn(e) || u.signal.aborted) return;
			s.value = e instanceof I || e instanceof Error ? e.message : "解析输入账号失败";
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
var kn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, An = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, jn = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, Mn = /* @__PURE__ */ n({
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
		let n = e, i = t, a = T({
			get: () => n.searchQuery,
			set: (e) => i("update:searchQuery", e)
		}), o = T({
			get: () => n.scopeUnassignedOnly,
			set: (e) => i("update:scopeUnassignedOnly", e)
		}), s = T({
			get: () => n.filterHasToken,
			set: (e) => i("update:filterHasToken", e)
		}), c = T({
			get: () => n.filterHasPassword,
			set: (e) => i("update:filterHasPassword", e)
		}), l = T({
			get: () => n.filterTotpEnabled,
			set: (e) => i("update:filterTotpEnabled", e)
		}), u = T({
			get: () => n.filterIncludeArchived,
			set: (e) => i("update:filterIncludeArchived", e)
		}), f = T({
			get: () => n.showPastePanel,
			set: (e) => i("update:showPastePanel", e)
		});
		return (e, t) => (r(), N(h, null, [b("div", kn, [b("div", An, [
			t[10] ||= b("svg", {
				class: "tm-search-box__icon",
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [b("circle", {
				cx: "11",
				cy: "11",
				r: "7"
			}), b("path", { d: "m20 20-3.5-3.5" })], -1),
			A(b("input", {
				"onUpdate:modelValue": t[0] ||= (e) => a.value = e,
				type: "search",
				placeholder: "搜索候选账号邮箱或 #ID…",
				"aria-label": "搜索候选账号",
				onInput: t[1] ||= (e) => i("search"),
				onKeydown: t[2] ||= m(w((e) => i("reload"), ["prevent"]), ["enter"])
			}, null, 544), [[k, a.value]]),
			a.value ? (r(), N("button", {
				key: 0,
				type: "button",
				class: "tm-search-box__clear",
				"aria-label": "清空搜索",
				onClick: t[3] ||= (e) => i("clear")
			}, " × ")) : d("", !0)
		]), b("button", {
			type: "button",
			class: "tm-btn tm-btn--sm",
			onClick: t[4] ||= (e) => f.value = !f.value
		}, x(f.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]), b("div", jn, [
			b("button", {
				type: "button",
				class: v(["tm-pill-toggle", { "is-active": o.value }]),
				onClick: t[5] ||= (e) => {
					o.value = !o.value, i("reload");
				}
			}, " 仅未归属任何 Team ", 2),
			b("button", {
				type: "button",
				class: v(["tm-pill-toggle", { "is-active": s.value }]),
				onClick: t[6] ||= (e) => {
					s.value = !s.value, i("reload");
				}
			}, " 有 Token ", 2),
			b("button", {
				type: "button",
				class: v(["tm-pill-toggle", { "is-active": c.value }]),
				onClick: t[7] ||= (e) => {
					c.value = !c.value, i("reload");
				}
			}, " 有密码 ", 2),
			b("button", {
				type: "button",
				class: v(["tm-pill-toggle", { "is-active": l.value }]),
				onClick: t[8] ||= (e) => {
					l.value = !l.value, i("reload");
				}
			}, " 已启用 2FA ", 2),
			b("button", {
				type: "button",
				class: v(["tm-pill-toggle", { "is-active": u.value }]),
				onClick: t[9] ||= (e) => {
					u.value = !u.value, i("reload");
				}
			}, " 包含归档账号 ", 2)
		])], 64));
	}
}), Nn = { style: {
	padding: "12px 14px",
	border: "1px solid var(--ui-color-border)",
	"border-radius": "9px",
	background: "var(--ui-color-surface-subtle)",
	display: "grid",
	gap: "10px"
} }, Pn = { class: "tm-field" }, Fn = ["disabled"], In = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, Ln = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, Rn = {
	key: 1,
	class: "tm-field__hint"
}, zn = ["disabled"], Bn = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, Vn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, Hn = { key: 0 }, Un = { key: 1 }, Wn = { key: 2 }, Gn = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, Kn = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, qn = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, Jn = { class: "tm-mono" }, Yn = [
	"checked",
	"disabled",
	"onChange"
], Xn = { class: "tm-mono" }, Zn = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Qn = {
	key: 1,
	class: "tm-field__hint"
}, $n = /* @__PURE__ */ n({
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
		return (t, n) => (r(), N("section", Nn, [
			b("div", Pn, [n[2] ||= b("div", { style: {
				display: "flex",
				"align-items": "center",
				"justify-content": "space-between",
				gap: "8px"
			} }, [b("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), b("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), A(b("textarea", {
				"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
				rows: "3",
				placeholder: "例如：\nuser-a@example.com\n1024, 1025",
				disabled: e.resolving
			}, null, 8, Fn), [[k, a.value]])]),
			b("div", In, [e.resolveError ? (r(), N("span", Ln, x(e.resolveError), 1)) : (r(), N("span", Rn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), b("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.resolving,
				onClick: n[1] ||= (e) => i("resolve")
			}, x(e.resolving ? "解析中…" : "解析并勾选"), 9, zn)]),
			e.resolveSummary ? (r(), N("div", Bn, [
				b("div", Vn, [
					e.resolveSummary.matchedIneligible.length ? (r(), N("span", Hn, [
						n[3] ||= P(" 不可选跳过：", -1),
						b("strong", null, x(e.resolveSummary.matchedIneligible.length), 1),
						n[4] ||= P(" 个 ", -1)
					])) : d("", !0),
					e.resolveSummary.notFound.length ? (r(), N("span", Un, [
						n[5] ||= P(" 未找到：", -1),
						b("strong", null, x(e.resolveSummary.notFound.length), 1),
						n[6] ||= P(" 项 ", -1)
					])) : d("", !0),
					e.resolveSummary.ambiguous.length ? (r(), N("span", Wn, [
						n[7] ||= P(" 同名冲突：", -1),
						b("strong", null, x(e.resolveSummary.ambiguous.length), 1),
						n[8] ||= P(" 项 ", -1)
					])) : d("", !0)
				]),
				e.resolveSummary.matchedIneligible.length ? (r(), N("div", Gn, [n[9] ||= b("strong", null, "不可选明细：", -1), (r(!0), N(h, null, o(e.resolveSummary.matchedIneligible, (e) => (r(), N("div", { key: `skip:${e.account_id}` }, x(e.email) + " (#" + x(e.account_id) + ") — " + x(e.reason), 1))), 128))])) : d("", !0),
				e.resolveSummary.notFound.length ? (r(), N("div", Kn, " 未找到项：" + x(e.resolveSummary.notFound.join("、")), 1)) : d("", !0),
				e.resolveSummary.ambiguous.length ? (r(), N("div", qn, [n[11] ||= b("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (r(!0), N(h, null, o(e.resolveSummary.ambiguous, (t) => (r(), N("div", {
					key: t.input,
					style: {
						padding: "8px 10px",
						border: "1px solid var(--ui-color-border)",
						"border-radius": "7px",
						background: "var(--ui-color-surface)",
						display: "grid",
						gap: "5px"
					}
				}, [b("div", null, [n[10] ||= P("输入项：", -1), b("span", Jn, x(t.input), 1)]), (r(!0), N(h, null, o(t.candidates, (t) => (r(), N("label", {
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
					}, null, 40, Yn),
					b("span", null, x(t.account.email), 1),
					b("span", Xn, "#" + x(t.account.id), 1),
					t.account.archived ? (r(), N("span", Zn, "已归档")) : d("", !0),
					b("span", { class: v(["tm-badge", `tm-badge--${M(Tn)(t.category).tone}`]) }, x(M(Tn)(t.category).label), 3),
					t.disabled && t.reason_code ? (r(), N("span", Qn, x(M(wn)(t)), 1)) : d("", !0)
				]))), 128))]))), 128))])) : d("", !0)
			])) : d("", !0)
		]));
	}
}), er = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, tr = { class: "tm-banner__copy" }, nr = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, rr = ["disabled"], ir = { class: "tm-field__hint tm-tabular" }, ar = ["aria-busy"], or = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, sr = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, cr = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, lr = [
	"checked",
	"disabled",
	"onChange"
], ur = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, dr = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, fr = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, pr = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, mr = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, hr = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, gr = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, _r = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, vr = {
	key: 0,
	class: "tm-cell-sub"
}, yr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, br = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, xr = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Sr = ["disabled"], Cr = { class: "tm-field__hint tm-tabular" }, wr = ["disabled"], Tr = /* @__PURE__ */ n({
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
		return (t, i) => (r(), N(h, null, [
			e.loadError ? (r(), N("div", er, [b("div", tr, x(e.loadError), 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[0] ||= (e) => n("retry")
			}, "重试")])) : d("", !0),
			b("div", nr, [b("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !e.selectableOnPage.length,
				onClick: i[1] ||= (e) => n("toggleSelectAllPage")
			}, x(e.allPageSelectableChecked ? "取消勾选本页可选" : `全选本页可选 (${e.selectableOnPage.length})`), 9, rr), b("span", ir, " 共 " + x(e.total) + " 条候选 · 第 " + x(e.page) + " / " + x(e.totalPages) + " 页 ", 1)]),
			b("div", {
				class: "tm-candidate-list",
				"aria-busy": e.loading
			}, [e.loading && !e.items.length ? (r(), N("div", or, " 正在加载候选账号… ")) : e.items.length ? d("", !0) : (r(), N("div", sr, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (r(!0), N(h, null, o(e.items, (t) => (r(), N("label", {
				key: t.account.id,
				class: v(["tm-candidate-row", { "is-disabled": t.disabled }])
			}, [b("div", cr, [b("input", {
				type: "checkbox",
				checked: e.selectedSet.has(t.account.id),
				disabled: t.disabled,
				onChange: (e) => n("toggleCandidate", t.account.id, t.account.email, !t.disabled)
			}, null, 40, lr), b("div", ur, [b("div", dr, [
				b("span", null, x(t.account.email), 1),
				b("span", fr, "#" + x(t.account.id), 1),
				t.account.archived ? (r(), N("span", pr, "已归档")) : d("", !0),
				t.has_access_token ? (r(), N("span", mr, "Token")) : d("", !0),
				t.has_password ? (r(), N("span", hr, "密码")) : d("", !0),
				t.totp_enabled ? (r(), N("span", gr, "2FA")) : d("", !0),
				t.email_status === "invalid" ? (r(), N("span", _r, "邮箱失效")) : d("", !0)
			]), t.disabled || t.other_teams.length ? (r(), N("div", vr, x(M(wn)(t)), 1)) : d("", !0)])]), b("div", yr, [t.category === "another_team" && t.other_teams.length ? (r(), N("span", br, x(t.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : d("", !0), b("span", { class: v(["tm-badge", `tm-badge--${M(Tn)(t.category).tone}`]) }, x(M(Tn)(t.category).label), 3)])], 2))), 128))], 8, ar),
			e.totalPages > 1 ? (r(), N("div", xr, [
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page <= 1 || e.loading,
					onClick: i[2] ||= (t) => n("goPage", e.page - 1)
				}, " 上一页 ", 8, Sr),
				b("span", Cr, x(e.page) + " / " + x(e.totalPages), 1),
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page >= e.totalPages || e.loading,
					onClick: i[3] ||= (t) => n("goPage", e.page + 1)
				}, " 下一页 ", 8, wr)
			])) : d("", !0)
		], 64));
	}
}), Er = ["aria-busy"], Dr = { class: "tm-dialog__head" }, Or = { class: "tm-dialog__desc" }, kr = { class: "tm-mono" }, Ar = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, jr = ["disabled"], Mr = { class: "tm-dialog__body" }, Nr = { class: "tm-dialog__foot" }, Pr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, Fr = { class: "tm-tabular" }, Ir = ["disabled"], Lr = { class: "tm-dialog__foot-right" }, Rr = ["disabled"], zr = /* @__PURE__ */ n({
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
		let n = e, i = t, a = O();
		V(a, () => n.open && n.visible, () => n.visible);
		let o = En(n), { searchQuery: s, scopeUnassignedOnly: f, filterHasToken: p, filterHasPassword: m, filterTotpEnabled: g, filterIncludeArchived: _, page: v, total: C, loading: T, loadError: E, items: D, isActiveDialog: k, totalPages: A, fetchCandidates: j, triggerFilterReload: F, scheduleSearch: I, clearSearch: L, goPage: R } = o, z = Dn(D), { selectedIds: B, expectedEmails: H, selectedSet: U, selectableOnPage: ee, allPageSelectableChecked: te, clearSelection: ne, toggleCandidate: W, toggleSelectAllPage: G } = z, re = On(n, k, z.addSelection, (e) => i("notify", e)), { showPastePanel: K, pasteText: q, resolving: J, resolveError: Y, resolveSummary: X, resolvePastedValues: ie } = re;
		function ae() {
			o.abortCandidates(), re.abortResolve(), T.value = !1, J.value = !1;
		}
		function oe() {
			ae(), s.value = "", f.value = !0, p.value = !1, m.value = !1, g.value = !1, _.value = !1, v.value = 1, C.value = 0, D.value = [], E.value = "", ne(), K.value = !1, q.value = "", Y.value = "", X.value = null;
		}
		function se() {
			n.team && i("openAdvancedInAccounts", {
				team_id: n.team.id,
				effective_name: n.team.display_name || n.team.name || n.team.workspace_id
			});
		}
		function ce() {
			B.value.length && i("confirmCandidates", {
				accountIds: [...B.value],
				expectedEmails: { ...H }
			});
		}
		function le() {
			ae(), i("close");
		}
		function ue(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && le();
		}
		return u(() => [k.value, n.team?.id], ([e]) => {
			e ? (oe(), j()) : ae();
		}, { immediate: !0 }), S(() => {
			ae();
		}), (t, n) => (r(), N("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": M(T) || M(J),
			onCancel: w(le, ["prevent"]),
			onClick: ue
		}, [
			b("div", Dr, [b("div", null, [
				n[12] ||= b("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				n[13] ||= b("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				b("p", Or, [e.team ? (r(), N(h, { key: 0 }, [
					n[9] ||= P(" 目标 Team：", -1),
					b("strong", null, x(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[10] ||= P(" （", -1),
					b("span", kr, x(e.team.workspace_id), 1),
					n[11] ||= P("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : d("", !0)])
			]), b("div", Ar, [b("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: se
			}, " 去账号页高级筛选选人 → ", 8, jr), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: le
			}, " × ")])]),
			b("div", Mr, [
				l(Mn, {
					"search-query": M(s),
					"onUpdate:searchQuery": n[0] ||= (e) => c(s) ? s.value = e : null,
					"scope-unassigned-only": M(f),
					"onUpdate:scopeUnassignedOnly": n[1] ||= (e) => c(f) ? f.value = e : null,
					"filter-has-token": M(p),
					"onUpdate:filterHasToken": n[2] ||= (e) => c(p) ? p.value = e : null,
					"filter-has-password": M(m),
					"onUpdate:filterHasPassword": n[3] ||= (e) => c(m) ? m.value = e : null,
					"filter-totp-enabled": M(g),
					"onUpdate:filterTotpEnabled": n[4] ||= (e) => c(g) ? g.value = e : null,
					"filter-include-archived": M(_),
					"onUpdate:filterIncludeArchived": n[5] ||= (e) => c(_) ? _.value = e : null,
					"show-paste-panel": M(K),
					"onUpdate:showPastePanel": n[6] ||= (e) => c(K) ? K.value = e : null,
					onSearch: M(I),
					onReload: M(F),
					onClear: M(L)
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
				M(K) ? (r(), y($n, {
					key: 0,
					"paste-text": M(q),
					"onUpdate:pasteText": n[7] ||= (e) => c(q) ? q.value = e : null,
					resolving: M(J),
					"resolve-error": M(Y),
					"resolve-summary": M(X),
					"selected-set": M(U),
					onResolve: M(ie),
					onToggleCandidate: M(W)
				}, null, 8, [
					"paste-text",
					"resolving",
					"resolve-error",
					"resolve-summary",
					"selected-set",
					"onResolve",
					"onToggleCandidate"
				])) : d("", !0),
				l(Tr, {
					items: M(D),
					loading: M(T),
					"load-error": M(E),
					page: M(v),
					total: M(C),
					"total-pages": M(A),
					"selected-set": M(U),
					"selectable-on-page": M(ee),
					"all-page-selectable-checked": M(te),
					onRetry: M(j),
					onToggleCandidate: M(W),
					onToggleSelectAllPage: M(G),
					onGoPage: M(R)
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
			b("div", Nr, [b("div", Pr, [b("strong", Fr, "已选 " + x(M(B).length) + " 个候选账号", 1), b("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !M(B).length,
				onClick: n[8] ||= (...e) => M(ne) && M(ne)(...e)
			}, " 清空已选 ", 8, Ir)]), b("div", Lr, [b("button", {
				type: "button",
				class: "tm-btn",
				onClick: le
			}, "取消"), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !M(B).length,
				onClick: ce
			}, " 下一步：本地预览与席位核对 ", 8, Rr)])])
		], 40, Er));
	}
});
// src/features/teams/useTeamPolling.ts
function Br() {
	return typeof document < "u" && !!document.hidden;
}
function Vr(t) {
	let n = Math.max(500, t.intervalMs ?? 3e3), r = O(!1), i, a = !1, o = !1, s = 0, c;
	function l() {
		i !== void 0 && (clearTimeout(i), i = void 0), r.value = !1;
	}
	function d() {
		return !o && t.visible() && !Br() && t.shouldPoll();
	}
	function f(e) {
		l(), d() && e === s && (r.value = !0, i = setTimeout(() => {
			i = void 0, !d() || e !== s ? r.value = !1 : p(e);
		}, n));
	}
	async function p(e) {
		if (d() && e === s) {
			if (a) c = e;
			else {
				a = !0, r.value = !0;
				try {
					await t.onPoll();
				} finally {
					a = !1;
					let t = c;
					c = void 0, t !== void 0 && t === s && d() ? p(t) : !o && e === s && d() ? f(e) : r.value = !1;
				}
			}
		}
	}
	async function m() {
		l(), s += 1, await p(s);
	}
	function h() {
		c = void 0, s += 1, l();
	}
	function g(e) {
		d() ? e ? m() : i === void 0 && !a && f(s) : h();
	}
	function _() {
		Br() ? h() : g(!0);
	}
	return typeof document < "u" && document.addEventListener("visibilitychange", _), u([() => t.visible(), () => t.shouldPoll()], ([e, t], n) => {
		g(n?.[0] === !1 && e === !0 && t);
	}, { immediate: !0 }), e(() => {
		o = !0, h(), typeof document < "u" && document.removeEventListener("visibilitychange", _);
	}), {
		isPolling: r,
		triggerNow: m,
		stop: h
	};
}
// src/features/teams/teamInvitationFilters.ts
var Hr = [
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
], Ur = [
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
], Wr = Object.entries(Fe).map(([e, t]) => ({
	value: e,
	label: t
})), Gr = Object.entries(ze).map(([e, t]) => ({
	value: e,
	label: t
}));
function Kr(e) {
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
		label: `邀请状态：${Pe(e.invitation_state)}`,
		removeLabel: "清除邀请状态筛选"
	}), e.membership_state && t.push({
		key: "membership_state",
		label: `成员状态：${je(e.membership_state)}`,
		removeLabel: "清除成员状态筛选"
	}), e.execution_status && t.push({
		key: "execution_status",
		label: `执行状态：${Le(e.execution_status)}`,
		removeLabel: "清除执行状态筛选"
	}), e.stage && t.push({
		key: "stage",
		label: `阶段：${Be(e.stage)}`,
		removeLabel: "清除阶段筛选"
	}), t;
}
// src/features/teams/useTeamInvitationSelection.ts
function qr(e) {
	let t = O(/* @__PURE__ */ new Set()), n = O(/* @__PURE__ */ new Set()), r = T(() => e.value.length > 0 && e.value.every((e) => t.value.has(e.id))), i = T(() => !r.value && e.value.some((e) => t.value.has(e.id))), a = T(() => t.value.size ? n.value.size === 0 : e.value.some((e) => !Ge(e))), o = T(() => {
		let r = t.value.size, i = n.value.size;
		return r && i ? i === r ? "批量重试发送" : "批量重试处理" : !r && e.value.length && e.value.every(Ge) ? "批量重试发送" : "批量重跑";
	});
	function s(r) {
		let i = new Set(t.value), a = new Set(n.value);
		for (let t of e.value) r ? (i.add(t.id), Ge(t) && a.add(t.id)) : (i.delete(t.id), a.delete(t.id));
		t.value = i, n.value = a;
	}
	function c(e, r) {
		let i = new Set(t.value), a = new Set(n.value);
		r ? (i.add(e.id), Ge(e) && a.add(e.id)) : (i.delete(e.id), a.delete(e.id)), t.value = i, n.value = a;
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
function Jr(e, t) {
	let n = g({
		page: 1,
		page_size: 20,
		q: "",
		invitation_state: "",
		membership_state: "",
		execution_status: "",
		stage: "",
		join_request_id: e.joinRequestId || ""
	}), r = O(""), i = O(!1), a = O(!1), o = O(""), s = O([]), c = O(0), l = O({}), d = O(e.joinRequestId || ""), f = O(!!e.joinRequestId), p = O(/* @__PURE__ */ new Set()), m = qr(s), { clearSelection: h } = m, _ = T(() => Kr(n)), v, y = null, b = 0, x = 0;
	function C() {
		let t = e.teamId, n = x;
		return {
			teamId: t,
			current: () => n === x && t === e.teamId
		};
	}
	let w = T(() => _.value.length > 0);
	function E(e) {
		e === "q" ? (clearTimeout(v), r.value = "", n.q = "") : e === "join_request_id" ? (n.join_request_id = "", t.clearJoinRequest()) : e === "invitation_state" ? n.invitation_state = "" : e === "membership_state" ? n.membership_state = "" : e === "execution_status" ? n.execution_status = "" : e === "stage" && (n.stage = ""), n.page = 1, P();
	}
	function D() {
		clearTimeout(v), r.value = "", n.q = "", n.invitation_state = "", n.membership_state = "", n.execution_status = "", n.stage = "", n.join_request_id && (n.join_request_id = "", t.clearJoinRequest()), n.page = 1, P();
	}
	function k() {
		clearTimeout(v), r.value = "", n.q !== "" && (n.q = "", n.page = 1, P());
	}
	function A(e, t) {
		n[e] = t, n.page = 1, P();
	}
	function j(e, t) {
		n[e] = t, n.page = 1, P();
	}
	function M(e) {
		n.page = e, P();
	}
	function N(e) {
		n.page_size = e, n.page = 1, P();
	}
	async function P(t = {}) {
		if (!e.visible || !e.teamId) return;
		y?.abort();
		let r = new AbortController();
		y = r;
		let a = ++b, u = e.teamId;
		t.silent || (i.value = !0), o.value = "";
		let p = {
			page: n.page,
			page_size: n.page_size,
			include_facets: String(t.includeFacets ?? 1),
			...n.q ? { q: n.q } : {},
			...n.invitation_state ? { invitation_state: n.invitation_state } : {},
			...n.membership_state ? { membership_state: n.membership_state } : {},
			...n.execution_status ? { execution_status: n.execution_status } : {},
			...n.stage ? { stage: n.stage } : {},
			...n.join_request_id ? { join_request_id: n.join_request_id } : {}
		};
		try {
			let t = await e.api.listInvitations(u, p, r.signal);
			if (r.signal.aborted || a !== b || e.teamId !== u) return;
			if (s.value = t.items, c.value = t.total, d.value) {
				let t = await e.api.getJoinRequest(u, d.value, {
					page: 1,
					page_size: 1
				}, r.signal);
				if (r.signal.aborted || a !== b) return;
				f.value = ["preparing", ...Ie].includes(t.request.status);
			}
			t.facets && Object.keys(t.facets).length > 0 && (l.value = t.facets);
		} catch (e) {
			if (r.signal.aborted || a !== b) return;
			let n = e instanceof Error ? e.message : "加载邀请与入组记录失败";
			t.silent || (o.value = n);
		} finally {
			y === r && (y = null), a === b && (i.value = !1);
		}
	}
	function F() {
		n.q = r.value.trim(), n.page = 1, P();
	}
	function I() {
		n.invitation_state = "", n.membership_state = "", n.page = 1, t.closeFilters(), P();
	}
	function L() {
		n.execution_status = "", n.stage = "", n.page = 1, t.closeFilters(), P();
	}
	return Vr({
		visible: () => e.visible,
		shouldPoll: () => f.value || s.value.some((e) => Ie.has(e.latest_execution.status)),
		onPoll: async () => {
			await P({
				silent: !0,
				includeFacets: 0
			}), t.refreshTeam();
		},
		intervalMs: 3e3
	}), u(r, (e) => {
		clearTimeout(v);
		let t = e.trim();
		t !== n.q && (v = setTimeout(() => {
			n.q = t, n.page = 1, P();
		}, 250));
	}), u(() => e.joinRequestId, (e) => {
		let t = e || "";
		t !== n.join_request_id && (n.join_request_id = t, d.value = t, f.value = !!t, n.page = 1, P());
	}), u(() => e.teamId, () => {
		x += 1, p.value = /* @__PURE__ */ new Set(), a.value = !1, n.page = 1, h(), d.value = e.joinRequestId || "", f.value = !!d.value, s.value = [], c.value = 0, l.value = {}, P();
	}, { immediate: !0 }), u(() => e.visible, (e) => {
		e ? P() : (y?.abort(), y = null, b += 1, i.value = !1);
	}), S(() => {
		x += 1, clearTimeout(v), y?.abort();
	}), {
		query: n,
		searchDraft: r,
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
		isFiltered: w,
		operationScope: C,
		fetchInvitations: P,
		removeFilter: E,
		clearAllFilters: D,
		clearSearch: k,
		applyBusinessFilter: A,
		applyExecutionFilter: j,
		handlePageChange: M,
		handleSizeChange: N,
		submitSearch: F,
		clearBusinessFilters: I,
		clearExecutionFilters: L
	};
}
// src/features/teams/useTeamInvitationActions.ts
function Yr(e, t, n) {
	let { actingIds: r, bulkBusy: i, trackedRequestId: a, requestActive: o, selectedIds: s, selectedInviteOnlyIds: c, bulkRetryLabel: l, operationScope: u, clearSelection: d, fetchInvitations: f } = t;
	async function p(t) {
		if (Ge(t)) return;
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
			a.value = r.id, o.value = !0, e.callbacks.notify(r.reused ? `已复用当前活跃执行（${t.email_snapshot}）` : Ge(t) ? `已受理重新发送邀请（${t.email_snapshot}），由对方自行接受` : `已创建重跑任务（${t.email_snapshot}）`), await f({
				silent: !0,
				includeFacets: 0
			}), i.current() && n();
		} catch (n) {
			if (!i.current()) return;
			e.callbacks.notify(n instanceof Error ? n.message : Ge(t) ? "重试发送提交失败" : "重跑提交失败");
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
// src/features/teams/useTeamTableTools.ts
function Xr(e, t, n) {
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
var Zr = { scope: "col" }, Qr = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, $r = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], ei = { scope: "col" }, ti = { style: {
	display: "grid",
	gap: "10px"
} }, ni = { class: "tm-field" }, ri = ["value"], ii = ["value"], ai = { class: "tm-field" }, oi = ["value"], si = ["value"], ci = { class: "list-filter-actions" }, li = { scope: "col" }, ui = { style: {
	display: "grid",
	gap: "10px"
} }, di = { class: "tm-field" }, fi = ["value"], pi = ["value"], mi = { class: "tm-field" }, hi = ["value"], gi = ["value"], _i = { class: "list-filter-actions" }, vi = { scope: "col" }, yi = { scope: "col" }, bi = /* @__PURE__ */ n({
	__name: "TeamInvitationsFilters",
	props: {
		query: {},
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
		return (t, n) => (r(), N("thead", null, [b("tr", null, [
			b("th", Zr, [b("span", Qr, [e.mobileFilters ? d("", !0) : (r(), N("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, $r)), n[21] ||= b("span", null, "目标账号", -1)]), l(K, {
				label: "目标账号",
				onStart: n[1] ||= (e) => i("resize", 0, e),
				onNudge: n[2] ||= (e) => i("nudge", 0, e)
			})]),
			b("th", ei, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(U, {
				label: "业务事实",
				active: !!(e.query.invitation_state || e.query.membership_state),
				summary: [e.query.invitation_state ? M(Pe)(e.query.invitation_state) : "", e.query.membership_state ? M(je)(e.query.membership_state) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "business",
				"onUpdate:open": n[7] ||= (e) => i("filter", e ? "business" : null)
			}, {
				default: a(() => [b("div", ti, [
					b("label", ni, [n[23] ||= b("span", { class: "tm-field__label" }, "邀请状态", -1), b("select", {
						value: e.query.invitation_state,
						"aria-label": "筛选邀请状态",
						onChange: n[3] ||= (e) => i("business", "invitation_state", e.target.value)
					}, [n[22] ||= b("option", { value: "" }, "全部邀请状态", -1), (r(!0), N(h, null, o(M(Hr), (e) => (r(), N("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("invitation_state", e.value) === null ? "" : ` (${s("invitation_state", e.value)})`), 9, ii))), 128))], 40, ri)]),
					b("label", ai, [n[25] ||= b("span", { class: "tm-field__label" }, "成员状态", -1), b("select", {
						value: e.query.membership_state,
						"aria-label": "筛选成员状态",
						onChange: n[4] ||= (e) => i("business", "membership_state", e.target.value)
					}, [n[24] ||= b("option", { value: "" }, "全部成员状态", -1), (r(!0), N(h, null, o(M(Ur), (e) => (r(), N("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("membership_state", e.value) === null ? "" : ` (${s("membership_state", e.value)})`), 9, si))), 128))], 40, oi)]),
					b("div", ci, [b("button", {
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
			])], 8, ["to", "disabled"])), l(K, {
				label: "业务事实",
				onStart: n[8] ||= (e) => i("resize", 1, e),
				onNudge: n[9] ||= (e) => i("nudge", 1, e)
			})]),
			b("th", li, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(U, {
				label: "执行与阶段",
				active: !!(e.query.execution_status || e.query.stage),
				summary: [e.query.execution_status ? M(Le)(e.query.execution_status) : "", e.query.stage ? M(Be)(e.query.stage) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "execution",
				"onUpdate:open": n[14] ||= (e) => i("filter", e ? "execution" : null)
			}, {
				default: a(() => [b("div", ui, [
					b("label", di, [n[27] ||= b("span", { class: "tm-field__label" }, "执行状态", -1), b("select", {
						value: e.query.execution_status,
						"aria-label": "筛选执行状态",
						onChange: n[10] ||= (e) => i("execution", "execution_status", e.target.value)
					}, [n[26] ||= b("option", { value: "" }, "全部执行状态", -1), (r(!0), N(h, null, o(M(Wr), (e) => (r(), N("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("execution_status", e.value) === null ? "" : ` (${s("execution_status", e.value)})`), 9, pi))), 128))], 40, fi)]),
					b("label", mi, [n[29] ||= b("span", { class: "tm-field__label" }, "当前阶段", -1), b("select", {
						value: e.query.stage,
						"aria-label": "筛选当前阶段",
						onChange: n[11] ||= (e) => i("execution", "stage", e.target.value)
					}, [n[28] ||= b("option", { value: "" }, "全部阶段", -1), (r(!0), N(h, null, o(M(Gr), (e) => (r(), N("option", {
						key: e.value,
						value: e.value
					}, x(e.label) + x(s("stage", e.value) === null ? "" : ` (${s("stage", e.value)})`), 9, gi))), 128))], 40, hi)]),
					b("div", _i, [b("button", {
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
			])], 8, ["to", "disabled"])), l(K, {
				label: "执行与阶段",
				onStart: n[15] ||= (e) => i("resize", 2, e),
				onNudge: n[16] ||= (e) => i("nudge", 2, e)
			})]),
			b("th", vi, [n[30] ||= P(" 结果摘要 ", -1), l(K, {
				label: "结果摘要",
				onStart: n[17] ||= (e) => i("resize", 3, e),
				onNudge: n[18] ||= (e) => i("nudge", 3, e)
			})]),
			b("th", yi, [n[31] ||= P(" 时间 ", -1), l(K, {
				label: "时间",
				onStart: n[19] ||= (e) => i("resize", 4, e),
				onNudge: n[20] ||= (e) => i("nudge", 4, e)
			})]),
			n[32] ||= b("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), xi = { "data-label": "目标账号" }, Si = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Ci = ["aria-label", "checked"], wi = { class: "tm-cell-stack" }, Ti = { class: "tm-cell-primary" }, Ei = ["title"], Di = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Oi = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, ki = { "data-label": "业务事实" }, Ai = { class: "tm-cell-stack" }, ji = { class: "tm-cell-primary" }, Mi = { class: "tm-cell-sub" }, Ni = { "data-label": "执行与阶段" }, Pi = { class: "tm-cell-stack" }, Fi = { class: "tm-cell-primary" }, Ii = {
	key: 0,
	class: "tm-badge__dot"
}, Li = ["title"], Ri = { "data-label": "结果摘要" }, zi = { key: 0 }, Bi = { class: "tm-mono" }, Vi = { "data-label": "时间" }, Hi = { class: "tm-cell-stack" }, Ui = { class: "tm-cell-sub" }, Wi = { class: "tm-cell-sub" }, Gi = { "data-label": "操作" }, Ki = { class: "tm-row-actions" }, qi = ["disabled"], Ji = ["disabled"], Yi = {
	key: 3,
	class: "tm-cell-sub"
}, Xi = /* @__PURE__ */ n({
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
		return (t, o) => (r(), N("tr", { class: v({ "is-selected": e.selected }) }, [
			b("td", xi, [b("div", Si, [b("input", {
				type: "checkbox",
				style: { "margin-top": "3px" },
				"aria-label": `选择邀请记录 ${e.row.email_snapshot}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.row, t.target.checked)
			}, null, 40, Ci), b("div", wi, [b("div", Ti, [b("span", { title: e.row.email_snapshot || void 0 }, x(e.row.email_snapshot || e.row.account?.email || "未返回"), 9, Ei)]), b("div", Di, [e.row.account?.id ? (r(), N("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn tm-tabular",
				onClick: o[1] ||= (t) => n("account", e.row.account.id)
			}, " #" + x(e.row.account?.id), 1)) : (r(), N(h, { key: 1 }, [o[5] ||= b("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), o[6] ||= b("span", null, "非本系统管理", -1)], 64)), e.row.account?.archived ? (r(), N("span", Oi, "已归档")) : d("", !0)])])])]),
			b("td", ki, [b("div", Ai, [b("div", ji, [b("span", { class: v(["tm-badge", i(M(We)(e.row).tone)]) }, x(M(We)(e.row).primary), 3)]), b("div", Mi, x(M(We)(e.row).secondary), 1)])]),
			b("td", Ni, [b("div", Pi, [b("div", Fi, [b("span", { class: v(["tm-badge", i(M(Ke)(e.row).tone)]) }, [M(Ie).has(e.row.latest_execution.status) ? (r(), N("span", Ii)) : d("", !0), P(" " + x(M(Ke)(e.row).primary), 1)], 2)]), b("div", {
				class: "tm-cell-sub",
				title: M(Ke)(e.row).secondary
			}, x(M(Ke)(e.row).secondary), 9, Li)])]),
			b("td", Ri, [l(q, {
				label: M(qe)(e.row).label,
				secondary: M(qe)(e.row).secondary,
				tone: M(qe)(e.row).tone,
				title: M(qe)(e.row).detail || M(qe)(e.row).label
			}, F({ _: 2 }, [M(qe)(e.row).detail ? {
				name: "details",
				fn: a(() => [e.row.latest_execution.error_info?.code ? (r(), N("p", zi, [o[7] ||= P(" 原因码：", -1), b("span", Bi, x(e.row.latest_execution.error_info?.code), 1)])) : d("", !0), b("p", null, x(M(qe)(e.row).detail), 1)]),
				key: "0"
			} : void 0]), 1032, [
				"label",
				"secondary",
				"tone",
				"title"
			])]),
			b("td", Vi, [b("div", Hi, [b("div", Ui, " 核验于：" + x(e.row.last_verified_at ? e.formatDateTime(e.row.last_verified_at) : "—"), 1), b("div", Wi, " 更新于：" + x(e.formatDateTime(e.row.updated_at)), 1)])]),
			b("td", Gi, [b("div", Ki, [
				e.row.actions.continue.enabled && !M(Ge)(e.row) ? (r(), N("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					disabled: e.acting,
					onClick: o[2] ||= (t) => n("continue", e.row)
				}, " 继续加入 ", 8, qi)) : d("", !0),
				e.row.actions.retry.enabled ? (r(), N("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.acting,
					onClick: o[3] ||= (t) => n("retry", e.row)
				}, x(M(Ge)(e.row) ? "重试发送" : "重跑"), 9, Ji)) : d("", !0),
				e.row.actions.view_task.enabled && e.row.latest_execution.task_id ? (r(), N("button", {
					key: 2,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--ghost",
					onClick: o[4] ||= (t) => n("task", e.row.latest_execution.task_id, e.row.latest_execution.run_id)
				}, " 查看任务 ")) : d("", !0),
				(!e.row.actions.continue.enabled || M(Ge)(e.row)) && !e.row.actions.retry.enabled && !(e.row.actions.view_task.enabled && e.row.latest_execution.task_id) ? (r(), N("span", Yi, " — ")) : d("", !0)
			])])
		], 2));
	}
}), Zi = ["aria-busy"], Qi = /* @__PURE__ */ n({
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
		let n = e, { mobileFilters: i, selection: s } = Xr(n, "全选当前页邀请记录", () => !n.items.length), c = t, { widths: u, total: f, resize: p, resizeWithKeyboard: m } = re({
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
		return (t, n) => (r(), N(h, null, [l(W, C({ breakpoint: 680 }, M(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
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
			style: E({ "--ui-table-width": `${M(f)}px` })
		}, [
			n[14] ||= b("caption", { class: "ui-sr-only" }, "工作区邀请记录与入组状态（严格六列）", -1),
			b("colgroup", null, [(r(!0), N(h, null, o(M(u), (e, t) => (r(), N("col", {
				key: t,
				style: E({ width: `${e}px` })
			}, null, 4))), 128))]),
			l(bi, {
				query: e.query,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				selection: M(s),
				"mobile-filters": M(i),
				onSelectPage: n[1] ||= (e) => c("select-page", e),
				onFilter: n[2] ||= (e) => c("filter", e),
				onBusiness: n[3] ||= (e, t) => c("business", e, t),
				onExecution: n[4] ||= (e, t) => c("execution", e, t),
				onClearBusiness: n[5] ||= (e) => c("clear-business"),
				onClearExecution: n[6] ||= (e) => c("clear-execution"),
				onResize: M(p),
				onNudge: M(m)
			}, null, 8, [
				"query",
				"facets",
				"visible",
				"open-filter",
				"selection",
				"mobile-filters",
				"onResize",
				"onNudge"
			]),
			b("tbody", null, [(r(!0), N(h, null, o(e.items, (t) => (r(), y(Xi, {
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
			]))), 128)), e.items.length ? d("", !0) : (r(), y(G, {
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
				default: a(() => [!e.loading && !e.error && e.isFiltered ? (r(), N("button", {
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
		], 4)], 8, Zi)], 64));
	}
}), $i = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, ea = { class: "ui-list-count" }, ta = { key: 0 }, na = { class: "tm-search-box" }, ra = ["disabled"], ia = ["disabled"], aa = ["disabled"], oa = {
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
		let i = e, o = n, s = O(null), u = () => o("refresh-team"), f = Jr(i, {
			clearJoinRequest: () => o("clear-join-request"),
			refreshTeam: u,
			closeFilters: () => {
				s.value = null;
			}
		}), { query: p, searchDraft: h, loading: g, bulkBusy: _, error: v, items: y, total: S, facets: C, selectedIds: T, actingIds: E, pageSelected: D, pageIndeterminate: j, showBulkContinue: F, bulkRetryLabel: I, activeFilterChips: L, isFiltered: R, toggleSelectAllPage: z, toggleSelectRow: B, clearSelection: V, fetchInvitations: H, removeFilter: U, clearAllFilters: W, clearSearch: G, applyBusinessFilter: re, applyExecutionFilter: K, handlePageChange: q, handleSizeChange: J, submitSearch: Y, clearBusinessFilters: X, clearExecutionFilters: ie } = f, { handleContinueRow: ae, handleRetryRow: oe, handleBulkContinue: se, handleBulkRetry: ce } = Yr(i, f, u);
		return t({ refresh: () => H() }), (t, n) => (r(), N("section", $i, [
			l(ne, { filtered: M(R) }, {
				actions: a(() => [
					M(F) ? (r(), N("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !M(T).size || M(_),
						onClick: n[3] ||= (e) => void M(se)()
					}, x(M(_) ? "处理中…" : "批量继续加入"), 9, ra)) : d("", !0),
					b("button", {
						type: "button",
						class: "tm-btn",
						disabled: !M(T).size || M(_),
						onClick: n[4] ||= (e) => void M(ce)()
					}, x(M(I)), 9, ia),
					b("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: M(g),
						onClick: n[5] ||= (e) => void M(H)()
					}, x(M(g) ? "刷新中…" : "刷新"), 9, aa)
				]),
				default: a(() => [
					b("span", ea, [P(" 共 " + x(M(S).toLocaleString()) + " 条邀请记录 ", 1), M(T).size ? (r(), N("small", ta, "已选 " + x(M(T).size) + " 项", 1)) : d("", !0)]),
					b("div", na, [
						n[13] ||= b("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [b("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), b("path", { d: "m10.5 10.5 3 3" })], -1),
						A(b("input", {
							"onUpdate:modelValue": n[0] ||= (e) => c(h) ? h.value = e : null,
							type: "search",
							"aria-label": "搜索邀请记录",
							placeholder: "搜索邮箱 / 本地账号 ID",
							onKeydown: n[1] ||= m(w((...e) => M(Y) && M(Y)(...e), ["prevent"]), ["enter"])
						}, null, 544), [[k, M(h)]]),
						M(h) ? (r(), N("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[2] ||= (...e) => M(G) && M(G)(...e)
						}, " × ")) : d("", !0)
					]),
					l(ee, {
						items: M(L),
						onRemove: M(U)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			M(T).size ? (r(), N("div", oa, [b("span", sa, "已跨页选中 " + x(M(T).size) + " 条邀请记录", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[6] ||= (...e) => M(V) && M(V)(...e)
			}, " 清空选择 ")])) : d("", !0),
			l(Qi, {
				items: M(y),
				query: M(p),
				facets: M(C),
				"selected-ids": M(T),
				"acting-ids": M(E),
				loading: M(g),
				error: M(v),
				"is-filtered": M(R),
				visible: e.visible,
				"open-filter": s.value,
				"page-selected": M(D),
				"page-indeterminate": M(j),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: M(z),
				onSelect: M(B),
				onFilter: n[7] ||= (e) => s.value = e,
				onBusiness: M(re),
				onExecution: M(K),
				onClearBusiness: M(X),
				onClearExecution: M(ie),
				onClearFilters: M(W),
				onRefresh: n[8] ||= (e) => void M(H)(),
				onContinue: n[9] ||= (e) => void M(ae)(e),
				onRetry: n[10] ||= (e) => void M(oe)(e),
				onTask: n[11] ||= (t, n) => e.callbacks.openTask(t, n),
				onAccount: n[12] ||= (t) => e.callbacks.openAccountDetail(t)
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
			l(te, {
				page: M(p).page,
				size: M(p).page_size,
				total: M(S),
				busy: M(g),
				label: "邀请记录分页",
				"onUpdate:page": M(q),
				"onUpdate:size": M(J)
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
		let n = e, i = t, a = O(), s = T(() => n.open && n.visible), c = T(() => n.action === "leave"), l = T(() => c.value ? "teamMemberLeaveForm" : "teamMemberRolesForm");
		V(a, () => s.value, () => n.visible);
		let p = O("member"), m = O(!1), g = O(""), _ = [
			"owner",
			"admin",
			"member"
		], y = T(() => !!n.managerAccountId && n.members.some((e) => e.account?.id === n.managerAccountId)), C = T(() => n.members.length > 0 && n.members.every(ge)), E = T(() => y.value && p.value !== "owner"), D = T(() => n.members.map((e) => ({
			member: e,
			reason: _e(e, n.managerAccountId)
		}))), k = T(() => D.value.filter((e) => !e.reason).length), j = T(() => m.value || !n.members.length || (c.value ? k.value !== n.members.length : !C.value || E.value)), P = 0, F = null;
		function I() {
			P += 1, F?.abort(), F = null, m.value = !1, g.value = "";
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
			let e = n.teamId, t = n.members.map((e) => e.id), r = p.value, a = P, o = new AbortController();
			F = o;
			let l = () => a === P && s.value && n.teamId === e && !o.signal.aborted;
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
		return (t, n) => (r(), N("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog",
			"aria-labelledby": "teamMemberRolesDialogTitle",
			"aria-busy": m.value,
			onCancel: w(L, ["prevent"]),
			onClick: z
		}, [
			b("div", ua, [b("div", null, [b("h3", da, x(c.value ? "退出工作区" : "调整成员角色"), 1), c.value ? (r(), N("p", fa, "已选 " + x(e.members.length) + " 名成员，可退出 " + x(k.value) + " 名，无法退出 " + x(e.members.length - k.value) + " 名。", 1)) : (r(), N("p", pa, "将调整所选 " + x(e.members.length) + " 名成员的工作区角色。", 1))]), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": c.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: L
			}, "×", 8, ma)]),
			b("form", {
				id: l.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: w(R, ["prevent"])
			}, [
				c.value ? (r(), N("div", ga, [...n[1] ||= [b("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : d("", !0),
				b("div", _a, [(r(!0), N(h, null, o(D.value, (e) => (r(), N("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [b("span", va, x(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + x(M(xe)(e.member.role)), 1), c.value && e.reason ? (r(), N("span", ya, x(e.reason), 1)) : d("", !0)]))), 128))]),
				c.value ? d("", !0) : (r(), N("label", ba, [n[2] ||= b("span", { class: "tm-field__label" }, "目标角色", -1), A(b("select", {
					"onUpdate:modelValue": n[0] ||= (e) => p.value = e,
					name: "member-role-target",
					disabled: m.value,
					"aria-describedby": y.value ? "teamMemberRolesManagerHint" : void 0
				}, [(r(), N(h, null, o(_, (e) => b("option", {
					key: e,
					value: e,
					disabled: y.value && e !== "owner"
				}, x(M(xe)(e)), 9, Sa)), 64))], 8, xa), [[f, p.value]])])),
				!c.value && y.value ? (r(), N("p", Ca, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : d("", !0),
				c.value && k.value !== e.members.length ? (r(), N("p", wa, "请返回列表调整所选成员后再提交。")) : d("", !0),
				n[3] ||= b("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				g.value ? (r(), N("div", Ta, [b("div", Ea, x(g.value), 1)])) : d("", !0)
			], 40, ha),
			b("div", Da, [c.value ? (r(), N("span", Oa, "所选 " + x(e.members.length) + " 名成员", 1)) : (r(), N("span", ka, x(e.members.length) + " 名成员 → " + x(M(xe)(p.value)), 1)), b("div", Aa, [b("button", {
				type: "button",
				class: "tm-btn",
				onClick: L
			}, "取消"), b("button", {
				type: "submit",
				form: l.value,
				class: v(["tm-btn tm-btn--primary", { "tm-btn--danger": c.value }]),
				disabled: j.value
			}, x(m.value ? "提交中…" : c.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${M(xe)(p.value)}`), 11, ja)])])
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
	"aria-label",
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
		return (t, n) => (r(), N("thead", null, [b("tr", null, [
			b("th", Ia, [e.mobileFilters ? d("", !0) : (r(), N("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, La))]),
			b("th", Ra, [n[23] ||= P(" 成员 ", -1), l(K, {
				label: "成员",
				onStart: n[1] ||= (e) => i("resize", 1, e),
				onNudge: n[2] ||= (e) => i("nudge", 1, e)
			})]),
			b("th", za, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(U, {
				label: "本地账号",
				active: e.query.linked !== "all",
				summary: M(Fa).find((t) => t.value === e.query.linked)?.label,
				open: e.visible && e.openFilter === "linked",
				"onUpdate:open": n[5] ||= (e) => i("filter", e ? "linked" : null)
			}, {
				default: a(() => [b("fieldset", Ba, [n[24] ||= b("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (r(!0), N(h, null, o(M(Fa), (t) => (r(), N("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					b("input", {
						type: "radio",
						name: "member-linked",
						value: t.value,
						checked: e.query.linked === t.value,
						onChange: (e) => i("linked", t.value)
					}, null, 40, Va),
					b("span", null, x(t.label), 1),
					s("linked", t.value) === null ? d("", !0) : (r(), N("small", Ha, x(s("linked", t.value)), 1))
				]))), 128))]), b("div", Ua, [b("button", {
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
			])], 8, ["to", "disabled"])), l(K, {
				label: "本地账号",
				onStart: n[6] ||= (e) => i("resize", 2, e),
				onNudge: n[7] ||= (e) => i("nudge", 2, e)
			})]),
			b("th", Wa, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(U, {
				label: "角色",
				active: !!e.query.role,
				summary: e.query.role ? M(xe)(e.query.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[11] ||= (e) => i("filter", e ? "role" : null)
			}, {
				default: a(() => [b("fieldset", Ga, [
					n[26] ||= b("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
					b("label", Ka, [b("input", {
						type: "radio",
						name: "member-role",
						value: "",
						checked: !e.query.role,
						onChange: n[8] ||= (e) => i("role", "")
					}, null, 40, qa), n[25] ||= b("span", null, "全部角色", -1)]),
					(r(!0), N(h, null, o(M(Na), (t) => (r(), N("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						b("input", {
							type: "radio",
							name: "member-role",
							value: t.value,
							checked: e.query.role === t.value,
							onChange: (e) => i("role", t.value)
						}, null, 40, Ja),
						b("span", null, x(t.label), 1),
						s("role", t.value) === null ? d("", !0) : (r(), N("small", Ya, x(s("role", t.value)), 1))
					]))), 128))
				]), b("div", Xa, [b("button", {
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
			])], 8, ["to", "disabled"])), l(K, {
				label: "角色",
				onStart: n[12] ||= (e) => i("resize", 3, e),
				onNudge: n[13] ||= (e) => i("nudge", 3, e)
			})]),
			b("th", Za, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(U, {
				label: "成员状态",
				active: e.query.membership_state !== "joined",
				summary: M(Pa).find((t) => t.value === e.query.membership_state)?.label,
				open: e.visible && e.openFilter === "membership_state",
				"onUpdate:open": n[16] ||= (e) => i("filter", e ? "membership_state" : null)
			}, {
				default: a(() => [b("fieldset", Qa, [n[27] ||= b("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (r(!0), N(h, null, o(M(Pa), (t) => (r(), N("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					b("input", {
						type: "radio",
						name: "member-state",
						value: t.value,
						checked: e.query.membership_state === t.value,
						onChange: (e) => i("membership", t.value)
					}, null, 40, $a),
					b("span", null, x(t.label), 1),
					s("membership_state", t.value) === null ? d("", !0) : (r(), N("small", eo, x(s("membership_state", t.value)), 1))
				]))), 128))]), b("div", to, [b("button", {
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
			])], 8, ["to", "disabled"])), l(K, {
				label: "成员状态",
				onStart: n[17] ||= (e) => i("resize", 4, e),
				onNudge: n[18] ||= (e) => i("nudge", 4, e)
			})]),
			b("th", no, [n[28] ||= P(" 加入时间 ", -1), l(K, {
				label: "加入时间",
				onStart: n[19] ||= (e) => i("resize", 5, e),
				onNudge: n[20] ||= (e) => i("nudge", 5, e)
			})]),
			b("th", ro, [n[29] ||= P(" 最近任务 ", -1), l(K, {
				label: "最近任务",
				onStart: n[21] ||= (e) => i("resize", 6, e),
				onNudge: n[22] ||= (e) => i("nudge", 6, e)
			})]),
			n[30] ||= b("th", { scope: "col" }, "操作", -1)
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
		let n = e, { mobileFilters: i, selection: s } = Xr(n, "全选当前页可调整角色的成员", () => n.loading || !n.selectableCount), c = t, { widths: u, total: f, resize: p, resizeWithKeyboard: m } = re({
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
		return (t, n) => (r(), N(h, null, [l(W, C({ breakpoint: 680 }, M(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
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
			style: E({ "--ui-table-width": `${M(f)}px` })
		}, [
			n[9] ||= b("caption", { class: "ui-sr-only" }, "工作区已同步成员列表", -1),
			b("colgroup", null, [(r(!0), N(h, null, o(M(u), (e, t) => (r(), N("col", {
				key: t,
				style: E({ width: `${e}px` })
			}, null, 4))), 128))]),
			l(io, {
				query: e.query,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				selection: M(s),
				"mobile-filters": M(i),
				onSelectPage: n[1] ||= (e) => c("select-page", e),
				onLinked: n[2] ||= (e) => c("linked", e),
				onRole: n[3] ||= (e) => c("role", e),
				onMembership: n[4] ||= (e) => c("membership", e),
				onFilter: n[5] ||= (e) => c("filter", e),
				onResize: M(p),
				onNudge: M(m)
			}, null, 8, [
				"query",
				"facets",
				"visible",
				"open-filter",
				"selection",
				"mobile-filters",
				"onResize",
				"onNudge"
			]),
			b("tbody", null, [(r(!0), N(h, null, o(e.items, (t) => (r(), N("tr", { key: t.id }, [
				b("td", oo, [b("input", {
					type: "checkbox",
					"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
					checked: e.selectedIds.has(t.id),
					disabled: e.loading || !M(ge)(t),
					title: M(ge)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
					onChange: (e) => c("select", t, e.target.checked)
				}, null, 40, so)]),
				b("td", co, [b("div", lo, [b("div", uo, [b("span", { title: t.email || void 0 }, x(t.email || "未返回"), 9, fo)]), b("div", po, x(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
				b("td", mo, [t.account ? (r(), N("div", ho, [b("div", go, [b("button", {
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => c("account", t.account.id)
				}, " #" + x(t.account.id), 9, _o), t.account.archived ? (r(), N("span", vo, "已归档")) : d("", !0)]), t.account.email && t.account.email !== t.email ? (r(), N("div", yo, x(t.account.email), 1)) : d("", !0)])) : (r(), N("div", bo, [...n[8] ||= [b("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), b("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
				b("td", xo, [b("span", { class: v(["tm-badge", g(M(Se)(t.role))]) }, x(M(xe)(t.role)), 3)]),
				b("td", So, [b("div", Co, [b("div", wo, [b("span", { class: v(["tm-badge", g(M(Me)(t.membership_state))]) }, x(M(je)(t.membership_state)), 3)]), b("div", To, x(t.last_verified_at ? `核验 ${e.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
				b("td", Eo, [b("span", Do, x(t.joined_at ? e.formatDateTime(t.joined_at) : "未返回"), 1)]),
				b("td", Oo, [t.latest_task?.task_id ? (r(), N("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => c("task", t.latest_task.task_id, t.latest_task?.run_id)
				}, " 任务 #" + x(t.latest_task?.task_id), 9, ko)) : (r(), N("span", Ao, "—"))]),
				b("td", jo, [b("div", Mo, [
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: e.loading || !M(ge)(t),
						title: M(ge)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
						onClick: (e) => c("roles", [t])
					}, " 调整角色 ", 8, No),
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!M(_e)(t, e.team?.manager_account.id),
						title: M(_e)(t, e.team?.manager_account.id) || "使用此成员账号退出工作区",
						onClick: (e) => c("leave", [t])
					}, " 退出工作区 ", 8, Po),
					t.account ? (r(), N("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => c("account", t.account.id)
					}, " 查看本地账号 ", 8, Fo)) : d("", !0),
					t.latest_task?.task_id ? (r(), N("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => c("task", t.latest_task.task_id, t.latest_task?.run_id)
					}, " 查看任务 ", 8, Io)) : d("", !0),
					M(_e)(t, e.team?.manager_account.id) ? (r(), N("span", Lo, x(M(_e)(t, e.team?.manager_account.id)), 1)) : d("", !0)
				])])
			]))), 128)), e.items.length ? d("", !0) : (r(), y(G, {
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
				default: a(() => [!e.loading && !e.error && e.isFiltered ? (r(), N("button", {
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
		], 4)], 8, ao)], 64));
	}
});
// src/features/teams/useTeamMembersList.ts
function zo(e, t) {
	let n = g({
		page: 1,
		page_size: 20,
		q: "",
		role: "",
		membership_state: "joined",
		linked: "all"
	}), r = O(""), i = O(!1), a = O(""), o = O([]), s = O(0), c = O({}), l = O(/* @__PURE__ */ new Set()), d = T(() => o.value.filter((e) => l.value.has(e.id))), f = T(() => o.value.filter(ge)), p = T(() => f.value.length > 0 && f.value.every((e) => l.value.has(e.id))), m = T(() => !p.value && d.value.length > 0);
	function h() {
		l.value = /* @__PURE__ */ new Set();
	}
	function _(e) {
		l.value = new Set(e ? f.value.map((e) => e.id) : []);
	}
	function v(e, t) {
		if (!ge(e)) return;
		let n = new Set(l.value);
		t ? n.add(e.id) : n.delete(e.id), l.value = n;
	}
	let y, b = null, x = 0, C = T(() => {
		let e = [];
		if (n.q && e.push({
			key: "q",
			label: `关键词：${n.q}`,
			removeLabel: "清除关键词筛选"
		}), n.linked !== "all") {
			let t = Fa.find((e) => e.value === n.linked)?.label ?? n.linked;
			e.push({
				key: "linked",
				label: `本地账号：${t}`,
				removeLabel: "清除本地账号筛选"
			});
		}
		if (n.role && e.push({
			key: "role",
			label: `角色：${xe(n.role)}`,
			removeLabel: "清除角色筛选"
		}), n.membership_state !== "joined") {
			let t = Pa.find((e) => e.value === n.membership_state)?.label ?? je(n.membership_state);
			e.push({
				key: "membership_state",
				label: `成员状态：${t}`,
				removeLabel: "恢复默认仅查看已加入"
			});
		}
		return e;
	}), w = T(() => C.value.length > 0);
	function E(e) {
		e === "q" ? (clearTimeout(y), r.value = "", n.q = "") : e === "linked" ? n.linked = "all" : e === "role" ? n.role = "" : e === "membership_state" && (n.membership_state = "joined"), n.page = 1, F();
	}
	function D() {
		clearTimeout(y), r.value = "", n.q = "", n.role = "", n.membership_state = "joined", n.linked = "all", n.page = 1, F();
	}
	function k(e) {
		n.linked = e, n.page = 1, t.closeFilters(), F();
	}
	function A(e) {
		n.role = e, n.page = 1, t.closeFilters(), F();
	}
	function j(e) {
		n.membership_state = e, n.page = 1, t.closeFilters(), F();
	}
	function M() {
		clearTimeout(y), r.value = "", n.q !== "" && (n.q = "", n.page = 1, F());
	}
	function N(e) {
		n.page = e, F();
	}
	function P(e) {
		n.page_size = e, n.page = 1, F();
	}
	async function F(t = {}) {
		if (!e.visible || !e.teamId) return !1;
		b?.abort();
		let r = new AbortController();
		b = r;
		let u = ++x;
		t.silent || (h(), i.value = !0), a.value = "";
		let d = {
			page: n.page,
			page_size: n.page_size,
			include_facets: String(t.includeFacets ?? 1),
			...n.q ? { q: n.q } : {},
			...n.role ? { role: n.role } : {},
			membership_state: n.membership_state || "joined",
			linked: n.linked
		};
		try {
			let t = await e.api.listMembers(e.teamId, d, r.signal);
			return u === x && (o.value = t.items, l.value = new Set(t.items.filter((e) => ge(e) && l.value.has(e.id)).map((e) => e.id)), s.value = t.total, t.facets && Object.keys(t.facets).length > 0 && (c.value = t.facets), !0);
		} catch (e) {
			if (r.signal.aborted || u !== x) return !1;
			let n = e instanceof Error ? e.message : "加载工作区成员失败";
			return t.silent || (a.value = n), !1;
		} finally {
			b === r && (b = null), u === x && (i.value = !1);
		}
	}
	u(r, (e) => {
		clearTimeout(y);
		let r = e.trim();
		r !== n.q && (y = setTimeout(() => {
			n.q = r, n.page = 1, t.closeRoleModal(), h(), F();
		}, 250));
	}), u(() => e.teamId, () => {
		n.page = 1, t.closeRoleModal(), t.resetRoleTargets(), h(), o.value = [], s.value = 0, c.value = {}, F();
	}, { immediate: !0 }), u(() => e.visible, (e) => {
		e ? F() : (b?.abort(), b = null, x += 1, i.value = !1, t.closeRoleModal());
	}), S(() => {
		clearTimeout(y), b?.abort();
	});
	function I() {
		n.q = r.value.trim(), n.page = 1, F();
	}
	return {
		query: n,
		searchDraft: r,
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
		activeFilterChips: C,
		isFiltered: w,
		clearSelection: h,
		toggleSelectAllPage: _,
		toggleSelectRow: v,
		removeFilter: E,
		clearAllFilters: D,
		applyLinked: k,
		applyRole: A,
		applyMembershipState: j,
		clearSearch: M,
		handlePageChange: N,
		handleSizeChange: P,
		fetchMembers: F,
		submitSearch: I
	};
}
// src/features/teams/TeamMembersTab.vue?vue&type=script&setup=true&lang.ts
var Bo = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, Vo = { class: "ui-list-count" }, Ho = { class: "tm-search-box" }, Uo = ["disabled"], Wo = ["disabled"], Go = ["disabled"], Ko = {
	key: 0,
	class: "ui-list-bulkbar"
}, qo = { class: "ui-list-bulkbar__count" }, Jo = /* @__PURE__ */ n({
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
		let i = e, o = n, s = O(null), u = O([]), f = O(!1), p = O("roles"), { query: h, searchDraft: g, loading: _, error: v, items: y, total: S, facets: C, selectedIds: T, selectedMembers: E, selectableMembers: D, pageSelected: j, pageIndeterminate: P, activeFilterChips: F, isFiltered: I, clearSelection: L, toggleSelectAllPage: R, toggleSelectRow: z, removeFilter: B, clearAllFilters: V, applyLinked: H, applyRole: U, applyMembershipState: W, clearSearch: G, handlePageChange: re, handleSizeChange: K, fetchMembers: q, submitSearch: J } = zo(i, {
			closeFilters: () => {
				s.value = null;
			},
			closeRoleModal: () => {
				f.value = !1;
			},
			resetRoleTargets: () => {
				u.value = [];
			}
		});
		function Y(e) {
			p.value = "roles", u.value = e.filter(ge), f.value = u.value.length > 0;
		}
		function X(e) {
			p.value = "leave", u.value = [...e], f.value = u.value.length > 0;
		}
		function ie(e) {
			L(), p.value === "leave" ? (i.callbacks.notify(`已受理 ${u.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), o("member-leave-accepted", e)) : (i.callbacks.notify(`已受理 ${u.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), o("role-change-accepted", e));
		}
		return t({ refresh: (e) => q(e) }), (t, n) => (r(), N("section", Bo, [
			l(ne, { filtered: M(I) }, {
				actions: a(() => [
					b("button", {
						type: "button",
						class: "tm-btn",
						disabled: M(_) || !M(E).length,
						onClick: n[3] ||= (e) => Y(M(E))
					}, " 批量调整角色 ", 8, Uo),
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: M(_) || !M(E).length,
						onClick: n[4] ||= (e) => X(M(E))
					}, " 批量退出工作区 ", 8, Wo),
					b("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: M(_),
						onClick: n[5] ||= (e) => void M(q)()
					}, x(M(_) ? "刷新中…" : "刷新"), 9, Go)
				]),
				default: a(() => [
					b("span", Vo, "共 " + x(M(S).toLocaleString()) + " 名成员", 1),
					b("div", Ho, [
						n[12] ||= b("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [b("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), b("path", { d: "m10.5 10.5 3 3" })], -1),
						A(b("input", {
							"onUpdate:modelValue": n[0] ||= (e) => c(g) ? g.value = e : null,
							type: "search",
							"aria-label": "搜索工作区成员",
							placeholder: "搜索邮箱 / 显示名 / 本地 ID",
							onKeydown: n[1] ||= m(w((...e) => M(J) && M(J)(...e), ["prevent"]), ["enter"])
						}, null, 544), [[k, M(g)]]),
						M(g) ? (r(), N("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[2] ||= (...e) => M(G) && M(G)(...e)
						}, " × ")) : d("", !0)
					]),
					l(ee, {
						items: M(F),
						onRemove: M(B)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			M(E).length ? (r(), N("div", Ko, [b("span", qo, "当前页已选 " + x(M(E).length) + " 名成员，翻页或筛选后清空", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[6] ||= (...e) => M(L) && M(L)(...e)
			}, "清空选择")])) : d("", !0),
			l(Ro, {
				items: M(y),
				team: e.team,
				query: M(h),
				facets: M(C),
				"selected-ids": M(T),
				visible: e.visible,
				"open-filter": s.value,
				loading: M(_),
				error: M(v),
				"is-filtered": M(I),
				"selectable-count": M(D).length,
				"page-selected": M(j),
				"page-indeterminate": M(P),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: M(R),
				onSelect: M(z),
				onLinked: M(H),
				onRole: M(U),
				onMembership: M(W),
				onFilter: n[7] ||= (e) => s.value = e,
				onRoles: Y,
				onLeave: X,
				onAccount: n[8] ||= (t) => e.callbacks.openAccountDetail(t),
				onTask: n[9] ||= (t, n) => e.callbacks.openTask(t, n),
				onRefresh: n[10] ||= (e) => void M(q)(),
				onClearFilters: M(V)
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
			l(te, {
				page: M(h).page,
				size: M(h).page_size,
				total: M(S),
				busy: M(_),
				label: "成员列表分页",
				"onUpdate:page": M(re),
				"onUpdate:size": M(K)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			]),
			l(Ma, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				members: u.value,
				open: f.value,
				visible: e.visible,
				action: p.value,
				onClose: n[11] ||= (e) => f.value = !1,
				onAccepted: ie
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
}), Yo = { class: "tm-facts-grid" }, Xo = { class: "tm-fact-tile" }, Zo = { class: "tm-fact-tile" }, Qo = { class: "tm-fact-tile" }, $o = { class: "tm-fact-tile__value" }, es = { class: "tm-fact-tile" }, ts = { class: "tm-fact-tile__value" }, ns = {
	key: 0,
	class: "tm-badge__dot"
}, rs = { class: "tm-fact-tile__sub" }, is = { class: "tm-seat-meter" }, as = { class: "tm-seat-meter__head" }, os = { class: "tm-seat-meter__foot" }, ss = { class: "tm-seat-meter__foot" }, cs = /* @__PURE__ */ n({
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
		return (n, i) => (r(), N("div", Yo, [
			b("div", Xo, [
				i[0] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "已确认成员")], -1),
				b("div", { class: v(["tm-fact-tile__value", { "is-null": e.team.confirmed_member_count === null }]) }, x(M($)(e.team.confirmed_member_count, "待同步")), 3),
				i[1] ||= b("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
			]),
			b("div", Zo, [
				i[2] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "待接受邀请")], -1),
				b("div", { class: v(["tm-fact-tile__value", { "is-null": e.team.pending_invite_count === null }]) }, x(M($)(e.team.pending_invite_count, "待同步")), 3),
				i[3] ||= b("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
			]),
			b("div", Qo, [
				i[4] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "本系统处理中")], -1),
				b("div", $o, x(M($)(e.team.processing_count, "—")), 1),
				i[5] ||= b("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
			]),
			b("div", es, [
				i[6] ||= b("div", { class: "tm-fact-tile__label" }, [b("span", null, "同步状态")], -1),
				b("div", ts, [b("span", { class: v(["tm-badge", t(M(Te)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), N("span", ns)) : d("", !0), P(" " + x(M(we)(e.team.last_sync_status)), 1)], 2)]),
				b("div", rs, x(e.team.last_synced_at ? e.callbacks.formatDateTime(e.team.last_synced_at) : "待同步"), 1)
			]),
			b("div", is, [
				b("div", as, [i[7] ||= b("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), e.seatDisplay ? (r(), N("span", {
					key: 0,
					class: v(["tm-badge", t(e.seatDisplay.tone)])
				}, " 加入前核算容量 ", 2)) : d("", !0)]),
				b("div", os, [b("span", null, " 已占待预检 / 有效上限 " + x(M($)(M(ye)(e.team), "未设置")), 1), i[8] ||= b("span", null, " 可用余量待预检 ", -1)]),
				b("div", ss, [b("span", null, "已购 " + x(M($)(e.team.purchased_seats, "未返回", " 席")), 1), b("span", null, "本地上限 " + x(M($)(e.team.planned_member_limit, "未设置", " 人")), 1)])
			])
		]));
	}
}), ls = {
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, us = { class: "tm-hero-top" }, ds = { class: "tm-hero-title-group" }, fs = { class: "tm-hero-heading" }, ps = { class: "tm-hero-name-row" }, ms = {
	key: 0,
	class: "tm-cell-sub"
}, hs = { class: "tm-hero-meta-row" }, gs = {
	key: 0,
	class: "tm-availability-reason"
}, _s = { class: "tm-hero-meta-row" }, vs = { class: "tm-mono" }, ys = { key: 1 }, bs = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, xs = { class: "tm-hero-actions" }, Ss = ["disabled", "title"], Cs = ["disabled", "title"], ws = ["disabled"], Ts = { class: "tm-inline-menu" }, Es = { class: "tm-inline-menu__panel" }, Ds = ["disabled"], Os = /* @__PURE__ */ n({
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
		return (t, a) => (r(), N("section", ls, [b("div", us, [b("div", ds, [b("div", {
			class: "tm-workspace-avatar tm-workspace-avatar--lg",
			style: E({ "--tm-hue": String(M(Je)(e.team.workspace_id)) }),
			"aria-hidden": "true"
		}, x(M(Ye)(M(Q)(e.team))), 5), b("div", fs, [
			b("div", ps, [
				b("h2", null, x(M(Q)(e.team)), 1),
				b("span", { class: v(["tm-badge", i(M(De)(e.team.availability?.status))]) }, x(M(Ee)(e.team.availability?.status)), 3),
				e.team.display_name && e.team.name && e.team.display_name !== e.team.name ? (r(), N("span", ms, " 原名：" + x(e.team.name), 1)) : d("", !0),
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--ghost tm-btn--sm",
					title: "编辑工作区备注别名与本地人数上限",
					onClick: a[0] ||= (e) => n("open-edit")
				}, " 编辑别名与上限 ")
			]),
			b("div", hs, [M(Oe)(e.team) ? (r(), N("span", gs, x(M(Oe)(e.team)), 1)) : d("", !0), b("span", null, " 可用性核验：" + x(e.team.availability?.checked_at ? e.callbacks.formatDateTime(e.team.availability.checked_at) : "待核验"), 1)]),
			b("div", _s, [
				b("span", vs, x(e.team.workspace_id), 1),
				a[10] ||= b("span", null, "·", -1),
				b("span", null, [a[9] ||= P(" 管理母号： ", -1), e.team.manager_account.id ? (r(), N("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn",
					onClick: a[1] ||= (t) => e.callbacks.openAccountDetail(e.team.manager_account.id)
				}, x(e.team.manager_account.email || `#${e.team.manager_account.id}`), 1)) : (r(), N("span", ys, x(e.team.manager_account.email || "—"), 1))]),
				b("span", { class: v(["tm-badge", i(M(Se)(e.team.role))]) }, x(M(xe)(e.team.role)), 3),
				e.team.manager_account.archived ? (r(), N("span", bs, "已归档")) : d("", !0),
				a[11] ||= b("span", null, "·", -1),
				b("span", null, " 权限核验：" + x(e.permissionVerifiedAt ? e.callbacks.formatDateTime(e.permissionVerifiedAt) : "待核验"), 1)
			])
		])]), b("div", xs, [
			b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: e.joinButtonDisabled,
				title: e.joinButtonTitle,
				onClick: a[2] ||= (t) => n("open-join", e.team)
			}, " 加入账号 ", 8, Ss),
			b("button", {
				type: "button",
				class: "tm-btn",
				disabled: !e.externalInviteAction?.enabled,
				title: e.externalInviteTitle,
				onClick: a[3] ||= (t) => n("open-external-invite", e.team)
			}, " 邀请外部账号 ", 8, Cs),
			b("button", {
				type: "button",
				class: "tm-btn",
				disabled: e.syncDisabled,
				title: "同步工作区成员、邀请与席位",
				onClick: a[4] ||= (e) => n("sync")
			}, x(e.syncing || e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? "同步中…" : "同步"), 9, ws),
			b("details", Ts, [a[12] ||= b("summary", { "aria-label": "工作区更多操作" }, "···", -1), b("div", Es, [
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
				}, x(e.reverifying ? "权限核验提交中…" : "重新核验权限"), 9, Ds)
			])])
		])]), l(cs, {
			team: e.team,
			callbacks: e.callbacks,
			"seat-display": e.seatDisplay
		}, null, 8, [
			"team",
			"callbacks",
			"seat-display"
		])]));
	}
}), ks = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, As = { class: "tm-banner__copy" }, js = { class: "tm-row-actions" }, Ms = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Ns = { class: "tm-banner__copy" }, Ps = { key: 0 }, Fs = { key: 1 }, Is = { class: "tm-row-actions" }, Ls = ["aria-label"], Rs = ["disabled"], zs = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Bs = { class: "tm-banner__copy" }, Vs = { class: "tm-row-actions" }, Hs = ["disabled"], Us = {
	key: 0,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, Ws = { class: "tm-banner__copy" }, Gs = ["onClick"], Ks = {
	key: 0,
	class: "tm-cell-sub"
}, qs = /* @__PURE__ */ n({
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
		return (t, a) => e.placement === "summary" ? (r(), N(h, { key: 0 }, [
			e.error && !e.team ? (r(), N("div", ks, [b("div", As, [a[5] ||= b("strong", null, "加载工作区详情失败：", -1), b("span", null, x(e.error), 1)]), b("div", js, [b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: a[0] ||= (e) => n("retry")
			}, "重试")])])) : d("", !0),
			e.team && e.team.last_sync_status === "failed" ? (r(), N("div", Ms, [b("div", Ns, [
				a[6] ||= b("strong", null, "最近一次同步失败：", -1),
				b("span", null, x(M(ke)(e.team)), 1),
				e.team.last_synced_at ? (r(), N("span", Ps, " 以下展示历史成员快照（" + x(e.callbacks.formatDateTime(e.team.last_synced_at)) + "）。 ", 1)) : (r(), N("span", Fs, "暂无成功同步的成员快照。"))
			]), b("div", Is, [e.team.latest_sync_task?.task_id ? (r(), N("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
				onClick: a[1] ||= (t) => e.callbacks.openTask(e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
			}, " 查看同步任务 #" + x(e.team.latest_sync_task.task_id), 9, Ls)) : d("", !0), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.syncDisabled,
				onClick: a[2] ||= (e) => n("sync")
			}, " 立即重新同步 ", 8, Rs)])])) : d("", !0),
			e.team && e.showPermissionBanner ? (r(), N("div", zs, [b("div", Bs, [a[7] ||= b("strong", null, "管理权限异常：", -1), b("span", null, x(e.permissionBannerMessage), 1)]), b("div", Vs, [b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.reverifying || (e.actions ? !e.actions.reverify.enabled : !1),
				onClick: a[3] ||= (e) => n("reverify")
			}, x(e.reverifying ? "核验提交中…" : "重新核验权限"), 9, Hs), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: a[4] ||= (e) => n("open-change-manager")
			}, " 更换管理母号 ")])])) : d("", !0)
		], 64)) : (r(), N(h, { key: 1 }, [e.trackedTasks.length ? (r(), N("div", Us, [b("div", Ws, [(r(!0), N(h, null, o(e.trackedTasks, (t) => (r(), N("div", {
			key: `${t.receipt.task_id}:${t.receipt.run_id}`,
			class: "tm-row-actions"
		}, [
			b("span", null, x(t.label), 1),
			b("span", { class: v(["tm-badge", i(M(Re)(t.status))]) }, x(M(Le)(t.status)), 3),
			b("button", {
				type: "button",
				class: "tm-link-btn",
				onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
			}, " 查看任务 #" + x(t.receipt.task_id) + " 及逐项结果 ", 9, Gs),
			t.progressError ? (r(), N("span", Ks, "任务进度暂不可读取，" + x(t.progressError), 1)) : d("", !0)
		]))), 128))])])) : d("", !0)], 64));
	}
});
// src/features/teams/useTeamDetailQuery.ts
function Js(e, t) {
	let n = p(null), r = O(!1), i = O(""), a = null, o = 0, s = T(() => n.value?.team ?? null), c = T(() => n.value?.actions ?? null), l = T(() => n.value?.permission_verified_at ?? null), u = T(() => {
		if (!s.value || !c.value) return !1;
		let e = c.value.join.reason_code;
		return e === "team_permission_denied" || e === "team_auth_required";
	}), d = T(() => c.value?.join.reason_code ? Z(c.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), f = T(() => {
		let e = c.value?.join;
		return !e || !e.enabled && e.reason_code !== "team_limit_required";
	}), m = T(() => {
		let e = c.value?.join;
		return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : Z(e.reason_code) : "正在读取工作区操作状态";
	}), h = T(() => c.value?.invite_external), g = T(() => {
		let e = h.value;
		return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : Z(e.reason_code) : "正在读取外部邀请操作状态";
	}), _ = T(() => s.value ? Ue(s.value) : null);
	async function v(s = {}) {
		if (!e.visible || !e.teamId) return !1;
		a?.abort();
		let c = new AbortController();
		a = c;
		let l = ++o;
		s.silent || (r.value = !0), i.value = "";
		try {
			let r = await e.api.detail(e.teamId, c.signal);
			return l === o && (n.value = r, t(r.team), !0);
		} catch (e) {
			if (c.signal.aborted || l !== o) return !1;
			let t = e instanceof Error ? e.message : "加载工作区详情失败";
			return s.silent && n.value || (i.value = t), !1;
		} finally {
			a === c && (a = null), l === o && (r.value = !1);
		}
	}
	function y() {
		n.value = null;
	}
	function b() {
		i.value = "";
	}
	function x() {
		a?.abort();
	}
	function S() {
		a = null, o += 1, r.value = !1;
	}
	function C(e) {
		n.value && n.value.team.id === e.id && (n.value = {
			...n.value,
			team: e
		}), v({ silent: !0 });
	}
	return {
		loading: r,
		error: i,
		team: s,
		actions: c,
		permissionVerifiedAt: l,
		showPermissionBanner: u,
		permissionBannerMessage: d,
		joinButtonDisabled: f,
		joinButtonTitle: m,
		externalInviteAction: h,
		externalInviteTitle: g,
		seatDisplay: _,
		fetchDetail: v,
		clearSnapshot: y,
		clearError: b,
		abortDetail: x,
		invalidateDetail: S,
		updateTeamSnapshot: C
	};
}
// src/features/teams/useTeamDetailTasks.ts
function Ys(e, t) {
	let { team: n, actions: r, fetchDetail: i } = t.query, { closeMenus: a } = t, o = O(!1), s = O(!1), c = O([]), l = /* @__PURE__ */ new Set([
		"success",
		"partial_success",
		"failed",
		"stopped",
		"cancelled",
		"interrupted",
		"deactivated",
		"unsupported"
	]), u = T(() => c.value.some((e) => !l.has(e.status))), d = O(!1), f = null, p = T(() => o.value || !n.value || n.value.last_sync_status === "queued" || n.value.last_sync_status === "running" ? !0 : r.value ? !r.value.sync.enabled : !1);
	async function m() {
		if (n.value && !p.value) {
			o.value = !0;
			try {
				let t = await e.api.syncTeam(n.value.id);
				_(t, "同步工作区"), e.callbacks.notify(t.reused ? "当前已有进行中的同步任务，正在追踪进度" : "已启动工作区同步任务"), await i({ silent: !0 });
			} catch (t) {
				e.callbacks.notify(t instanceof Error ? t.message : "同步任务提交失败");
			} finally {
				o.value = !1;
			}
		}
	}
	async function h() {
		if (n.value && !s.value) {
			a(), s.value = !0;
			try {
				let t = await e.api.reverifyTeam(n.value.id);
				_(t, "核验管理权限"), e.callbacks.notify("已提交管理权限重新核验任务"), t.task_id && await i({ silent: !0 });
			} catch (t) {
				e.callbacks.notify(t instanceof Error ? t.message : "重新核验权限提交失败");
			} finally {
				s.value = !1;
			}
		}
	}
	function g() {
		n.value && (a(), e.callbacks.openTasksForTeam(n.value.id, Q(n.value)));
	}
	function _(t, n) {
		t.team_id === e.teamId && (c.value.some((e) => e.receipt.task_id === t.task_id && e.receipt.run_id === t.run_id) || (c.value = [...c.value, {
			receipt: t,
			label: n,
			status: t.status,
			progressError: ""
		}], d.value = !0));
	}
	function v(e) {
		_(e, "调整成员角色"), i({ silent: !0 });
	}
	function y(e) {
		_(e, "退出工作区"), i({ silent: !0 });
	}
	async function b() {
		let t = c.value.filter((e) => !l.has(e.status));
		if (!t.length) return;
		f?.abort();
		let n = new AbortController();
		f = n;
		let r = e.teamId;
		await Promise.allSettled(t.map(async (t) => {
			try {
				let i = await J.detail(t.receipt.task_id, n.signal);
				if (n.signal.aborted || r !== e.teamId) return;
				let a = i.task.runs?.find((e) => Y(e.id, t.receipt.run_id)), o = Y(i.task.last_run_id, t.receipt.run_id), s = a?.status || (o ? i.task.status : null);
				s && (t.status = s), t.progressError = "";
			} catch (i) {
				if (n.signal.aborted || r !== e.teamId) return;
				t.progressError = i instanceof Error ? i.message : "读取任务进度失败";
			}
		})), f === n && (f = null);
	}
	Vr({
		visible: () => e.visible,
		shouldPoll: () => Xe(n.value) || u.value || d.value,
		onPoll: async () => {
			let n = e.teamId;
			if (d.value = !0, await b(), e.teamId !== n) return;
			let r = await i({ silent: !0 }), a = !0;
			e.section === "members" && (a = !!await t.refreshMembers({ silent: !0 })), e.teamId === n && (d.value = !r || !a);
		},
		intervalMs: 3e3
	});
	function x() {
		f?.abort(), c.value = [], d.value = !1;
	}
	function S() {
		f?.abort();
	}
	return {
		syncing: o,
		reverifying: s,
		trackedTasks: c,
		syncDisabled: p,
		handleSync: m,
		handleReverify: h,
		handleOpenTasks: g,
		handleRoleChangeAccepted: v,
		handleMemberLeaveAccepted: y,
		resetTasks: x,
		abortTasks: S
	};
}
// src/features/teams/TeamDetailView.vue?vue&type=script&setup=true&lang.ts
var Xs = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, Zs = ["disabled"], Qs = {
	key: 1,
	class: "tm-hero-card",
	"aria-busy": "true"
}, $s = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, ec = { class: "tm-tabs" }, tc = ["aria-selected"], nc = { class: "tm-tab-count" }, rc = ["aria-selected"], ic = { class: "tm-tab-count" }, ac = /* @__PURE__ */ n({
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
		let i = e, a = n, o = O(null), c = O(null), f = O(null), p = Js(i, (e) => a("team-loaded", e)), { loading: m, error: g, team: _, actions: C, permissionVerifiedAt: w, showPermissionBanner: T, permissionBannerMessage: E, joinButtonDisabled: D, joinButtonTitle: k, externalInviteAction: A, externalInviteTitle: j, seatDisplay: F, fetchDetail: I } = p, L = Ys(i, {
			query: p,
			closeMenus: W,
			refreshMembers: (e) => c.value?.refresh(e)
		}), { syncing: R, reverifying: z, trackedTasks: B, syncDisabled: V, handleSync: H, handleReverify: U, handleOpenTasks: ee, handleRoleChangeAccepted: te, handleMemberLeaveAccepted: ne } = L;
		function W() {
			let e = o.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function G(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || W();
		}
		function re() {
			_.value && (W(), a("open-edit", _.value));
		}
		function K() {
			_.value && (W(), a("open-change-manager", _.value));
		}
		function q() {
			I({ silent: !1 }), i.section === "members" ? c.value?.refresh() : f.value?.refresh();
		}
		return u(() => i.teamId, () => {
			p.clearSnapshot(), L.resetTasks(), p.clearError(), I();
		}, { immediate: !0 }), s(() => {
			document.addEventListener("click", G);
		}), u(() => i.visible, (e) => {
			e ? I() : (p.abortDetail(), L.abortTasks(), p.invalidateDetail());
		}), S(() => {
			p.abortDetail(), L.abortTasks(), document.removeEventListener("click", G);
		}), t({
			refresh: (e) => I(e),
			refreshAll: q,
			updateTeamSnapshot: p.updateTeamSnapshot
		}), (t, n) => (r(), N("div", {
			ref_key: "rootRef",
			ref: o,
			class: "tm-root"
		}, [
			b("nav", Xs, [b("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: n[0] ||= (e) => a("back")
			}, " ← 返回工作区列表 "), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: M(m),
				onClick: q
			}, x(M(m) ? "刷新中…" : "刷新详情"), 9, Zs)]),
			l(qs, {
				placement: "summary",
				team: M(_),
				error: M(g),
				actions: M(C),
				callbacks: e.callbacks,
				"sync-disabled": M(V),
				reverifying: M(z),
				"show-permission-banner": M(T),
				"permission-banner-message": M(E),
				"tracked-tasks": M(B),
				onRetry: n[1] ||= (e) => void M(I)(),
				onSync: n[2] ||= (e) => void M(H)(),
				onReverify: n[3] ||= (e) => void M(U)(),
				onOpenChangeManager: K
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
			M(_) ? (r(), y(Os, {
				key: 0,
				team: M(_),
				actions: M(C),
				callbacks: e.callbacks,
				"permission-verified-at": M(w),
				"join-button-disabled": M(D),
				"join-button-title": M(k),
				"external-invite-action": M(A),
				"external-invite-title": M(j),
				"sync-disabled": M(V),
				syncing: M(R),
				reverifying: M(z),
				"seat-display": M(F),
				onOpenEdit: re,
				onOpenChangeManager: K,
				onOpenTasks: M(ee),
				onOpenJoin: n[4] ||= (e) => a("open-join", e),
				onOpenExternalInvite: n[5] ||= (e) => a("open-external-invite", e),
				onSync: n[6] ||= (e) => void M(H)(),
				onReverify: n[7] ||= (e) => void M(U)()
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
			])) : M(m) ? (r(), N("section", Qs, [...n[12] ||= [b("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [b("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), b("strong", null, "正在加载工作区详情…")], -1)]])) : d("", !0),
			b("div", $s, [b("div", ec, [b("button", {
				type: "button",
				role: "tab",
				class: v(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: n[8] ||= (e) => a("update:section", "members")
			}, [n[13] ||= b("span", null, "成员", -1), b("span", nc, x(M(_) ? M($)(M(_).confirmed_member_count, "待同步") : "—"), 1)], 10, tc), b("button", {
				type: "button",
				role: "tab",
				class: v(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: n[9] ||= (e) => a("update:section", "invitations")
			}, [n[14] ||= b("span", null, "邀请", -1), b("span", ic, [M(_) ? (r(), N(h, { key: 0 }, [P(x((M(_).processing_count ?? 0) > 0 ? `${M($)(M(_).pending_invite_count, "待同步")} · 处理中 ${M(_).processing_count}` : M($)(M(_).pending_invite_count, "待同步")), 1)], 64)) : (r(), N(h, { key: 1 }, [P("—")], 64))])], 10, rc)])]),
			l(qs, {
				placement: "tasks",
				team: M(_),
				error: M(g),
				actions: M(C),
				callbacks: e.callbacks,
				"sync-disabled": M(V),
				reverifying: M(z),
				"show-permission-banner": M(T),
				"permission-banner-message": M(E),
				"tracked-tasks": M(B)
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
			e.section === "members" ? (r(), y(Jo, {
				key: 2,
				ref_key: "membersTabRef",
				ref: c,
				api: e.api,
				"team-id": e.teamId,
				team: M(_),
				visible: e.visible && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: M(te),
				onMemberLeaveAccepted: M(ne)
			}, null, 8, [
				"api",
				"team-id",
				"team",
				"visible",
				"callbacks",
				"onRoleChangeAccepted",
				"onMemberLeaveAccepted"
			])) : (r(), y(ca, {
				key: 3,
				ref_key: "invitationsTabRef",
				ref: f,
				api: e.api,
				"team-id": e.teamId,
				visible: e.visible && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: n[10] ||= (e) => void M(I)({ silent: !0 }),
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
}), oc = ["aria-busy"], sc = { class: "tm-dialog__head" }, cc = { class: "tm-dialog__desc" }, lc = { class: "tm-mono" }, uc = ["disabled"], dc = { class: "tm-banner tm-banner--info" }, fc = { class: "tm-banner__copy" }, pc = { class: "tm-field" }, mc = ["placeholder", "disabled"], hc = { class: "tm-field__hint" }, gc = { class: "tm-field" }, _c = ["disabled"], vc = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, yc = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, bc = { class: "tm-banner__copy" }, xc = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Sc = { class: "tm-field__hint" }, Cc = { class: "tm-dialog__foot-right" }, wc = ["disabled"], Tc = ["disabled"], Ec = /* @__PURE__ */ n({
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
		V(o, () => a.value, () => n.visible);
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
				if (e instanceof I) {
					if (e.code === "team_revision_conflict" || e.code === "revision_conflict" || e.status === 409) {
						p.value = !0, f.value = "工作区状态已变更（版本冲突），请关闭后刷新最新信息再重新编辑", i("conflict");
						return;
					}
					f.value = e.message || Z(e.code);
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
		return (t, n) => (r(), N("dialog", {
			ref_key: "dialogRef",
			ref: o,
			class: "tm-dialog",
			"aria-labelledby": "teamEditDialogTitle",
			"aria-busy": l.value,
			onCancel: w(C, ["prevent"]),
			onClick: E
		}, [b("div", sc, [b("div", null, [
			n[3] ||= b("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			n[4] ||= b("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			b("p", cc, [e.team ? (r(), N(h, { key: 0 }, [
				n[2] ||= P(" 工作区：", -1),
				b("strong", lc, x(e.team.workspace_id), 1),
				P(" · 远端名称「" + x(e.team.name || "未返回") + "」 ", 1)
			], 64)) : d("", !0)])
		]), b("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: l.value,
			onClick: C
		}, " × ", 8, uc)]), b("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: w(y, ["prevent"])
		}, [
			b("div", dc, [b("div", fc, [
				b("span", null, [n[5] ||= P(" 当前远端已购席位：", -1), b("strong", null, x(g.value), 1)]),
				n[6] ||= b("span", null, "·", -1),
				n[7] ||= b("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			b("label", pc, [
				n[8] ||= b("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: l.value
				}, null, 8, mc), [[k, s.value]]),
				b("span", hc, " 留空将清除自定义别名，恢复展示远端工作区名称「" + x(e.team?.name || "未返回") + "」。 ", 1)
			]),
			b("label", gc, [
				n[9] ||= b("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				A(b("input", {
					"onUpdate:modelValue": n[1] ||= (e) => c.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: l.value
				}, null, 8, _c), [[k, c.value]]),
				n[10] ||= b("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (r(), N("div", vc, [...n[11] ||= [b("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : d("", !0),
			f.value ? (r(), N("div", yc, [b("div", bc, x(f.value), 1)])) : d("", !0),
			b("div", xc, [b("span", Sc, [e.team ? (r(), N(h, { key: 0 }, [P("当前修订版本 v" + x(e.team.revision), 1)], 64)) : d("", !0)]), b("div", Cc, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: l.value,
				onClick: C
			}, x(p.value ? "关闭并刷新" : "取消"), 9, wc), b("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: l.value || !e.team
			}, x(l.value ? "保存中…" : "保存修改"), 9, Tc)])])
		], 32)], 40, oc));
	}
}), Dc = ["aria-busy"], Oc = { class: "tm-dialog__head" }, kc = { class: "tm-dialog__desc" }, Ac = { class: "tm-field" }, jc = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Mc = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Nc = { class: "tm-banner__copy" }, Pc = { class: "tm-dialog__foot" }, Fc = { class: "tm-dialog__foot-right" }, Ic = ["disabled"], Lc = /* @__PURE__ */ n({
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
		V(a, () => o.value, () => n.visible);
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
				l.value = e instanceof Error ? e.message : "外部邀请请求提交失败，请重试", f.value = e instanceof I && e.field === "email";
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
		return (t, n) => (r(), N("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog",
			"aria-labelledby": "teamExternalInviteDialogTitle",
			"aria-busy": c.value,
			onCancel: w(v, ["prevent"]),
			onClick: y
		}, [
			b("div", Oc, [b("div", null, [
				n[1] ||= b("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				n[2] ||= b("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				b("p", kc, [e.team ? (r(), N(h, { key: 0 }, [P("邀请加入「" + x(M(Q)(e.team)) + "」", 1)], 64)) : d("", !0)])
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
				b("label", Ac, [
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
					}, null, 8, jc), [[k, s.value]]),
					n[4] ||= b("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				l.value ? (r(), N("div", Mc, [b("div", Nc, x(l.value), 1)])) : d("", !0)
			], 32),
			b("div", Pc, [n[6] ||= b("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), b("div", Fc, [b("button", {
				type: "button",
				class: "tm-btn",
				onClick: v
			}, "取消"), b("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: c.value || !e.team
			}, x(c.value ? "提交中…" : "发送邀请"), 9, Ic)])])
		], 40, Dc));
	}
});
// src/features/teams/teamJoinState.ts
function Rc(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function zc(e) {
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
function Bc(e) {
	return e === "preparing" ? "正在准备" : Le(e);
}
function Vc(e) {
	let t = O("preview"), n = O([]), r = O(!1), i = O(""), a = O(""), o = O(null), s = O(null), c = O(!1), l = O(""), u = O(""), d = O(!1), f = O(""), p = O(!1), m = O(""), h = O(""), g = O(null), _ = O(null), v = O(!1), y = O(""), b = { value: 0 }, x = T(() => e.open && e.visible), S = T(() => !e.initialTeam), C = T(() => o.value?.id || a.value || e.target?.targetTeamId || ""), w = T(() => s.value?.counts.eligible_count ?? 0), E = T(() => p.value || d.value || c.value || !o.value || !s.value ? !1 : s.value.capacity.can_submit && w.value > 0), D = T(() => {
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
		effectiveTeamId: C,
		eligibleJoinCount: w,
		canConfirmJoin: E,
		meterOccupiedPercent: D,
		meterAddedPercent: T(() => {
			let e = s.value?.capacity;
			if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
			let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
			return Math.min(Math.max(0, 100 - D.value), Math.max(0, t));
		}),
		remainingAfterSubmit: T(() => {
			let e = s.value?.capacity;
			return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
		}),
		needsCapacityWait: T(() => {
			let e = s.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
			return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
		}),
		meterToneClass: T(() => {
			let e = s.value?.capacity;
			return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
		}),
		receiptPage: T(() => _.value?.page ?? 1),
		receiptTotalPages: T(() => Math.max(1, Math.ceil((_.value?.total ?? g.value?.counts.unique_count ?? 0) / (_.value?.page_size ?? 20)))),
		dialogEpoch: b
	};
}
// src/features/teams/useTeamJoinPreview.ts
function Hc(e, t) {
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
			if (Rc(e) || i.signal.aborted) return;
			c.value = null, u.value = e instanceof I || e instanceof Error ? e.message : "生成加入预览失败";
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
			if (Rc(e) || l.signal.aborted) return;
			a.value = e instanceof I || e instanceof Error ? e.message : "获取目标 Team 信息失败";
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
			if (Rc(e) || t.signal.aborted) return;
			a.value = e instanceof I || e instanceof Error ? e.message : "加载可选 Team 列表失败";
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
function Uc(e, t) {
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
			if (Rc(e) || d.signal.aborted) return;
			s.value = e instanceof Error ? e.message : "加载回执明细失败";
		} finally {
			u === d && (u = null, o.value = !1);
		}
	}
	return Vr({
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
function Wc(e, t, n, r) {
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
			if (Rc(e) || !v()) return;
			u.value = e instanceof I || e instanceof Error ? e.message : "设置本地计划人数上限失败";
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
function Gc(e, t, n, r) {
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
			if (e instanceof I) {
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
function Kc(e, t) {
	let n = Vc(e), { stage: r, availableTeams: i, teamsLoading: a, teamsError: o, selectedTeamId: s, selectedTeam: c, preview: l, previewLoading: d, previewError: f, inlineLimitInput: p, savingLimit: m, limitError: h, submitting: g, submitError: _, submitNotice: v, receipt: y, receiptItems: b, receiptLoading: x, receiptError: C, isActiveDialog: w, dialogEpoch: T } = n, E = Hc(e, n), { runPreview: D, selectAndLoadTeam: O, loadTeamOptions: k, abortTeam: A, abortPreview: j } = E, { loadReceiptPage: M, abortReceipt: N } = Uc(e, n), { saveInlinePlannedLimit: P, abortLimit: F } = Wc(e, n, t, D), { confirmJoin: I } = Gc(e, n, t, {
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
var qc = {
	key: 0,
	class: "tm-field"
}, Jc = ["value", "disabled"], Yc = { value: "" }, Xc = ["value"], Zc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Qc = { class: "tm-banner__copy" }, $c = /* @__PURE__ */ n({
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
		return (t, i) => e.needsTeamPicker ? (r(), N("div", qc, [
			i[2] ||= b("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
			b("select", {
				value: e.selectedTeamId,
				disabled: e.teamsLoading || e.submitting || e.savingLimit,
				"aria-label": "选择目标 Team",
				onChange: i[0] ||= (e) => n("teamDropdownChange", e)
			}, [b("option", Yc, x(e.teamsLoading ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (r(!0), N(h, null, o(e.availableTeams, (t) => (r(), N("option", {
				key: t.id,
				value: t.id
			}, x(t.display_name || t.name || t.workspace_id) + "（" + x(t.workspace_id) + " · 成员 " + x(e.formatNullableCount(t.confirmed_member_count, "待同步")) + "） ", 9, Xc))), 128))], 40, Jc),
			e.teamsError ? (r(), N("div", Zc, [b("div", Qc, x(e.teamsError), 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[1] ||= (e) => n("retry")
			}, " 重试 ")])) : d("", !0)
		])) : d("", !0);
	}
}), el = { class: "tm-field" }, tl = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, nl = { class: "tm-field__label" }, rl = { class: "tm-field__hint" }, il = { class: "tm-preview-grid" }, al = { class: "tm-preview-stat is-highlight" }, ol = { class: "tm-preview-stat" }, sl = { class: "tm-preview-stat" }, cl = { class: "tm-preview-stat" }, ll = { class: "tm-preview-stat" }, ul = { class: "tm-preview-stat" }, dl = { class: "tm-preview-stat" }, fl = /* @__PURE__ */ n({
	__name: "TeamJoinPreviewSummary",
	props: {
		preview: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		return (t, n) => (r(), N("section", el, [b("div", tl, [b("span", nl, " 本次选定名单拆解（去重共 " + x(e.preview.counts.unique_count) + " 个） ", 1), b("span", rl, " 最近同步：" + x(e.preview.team_last_synced_at ? e.formatDateTime(e.preview.team_last_synced_at) : "尚未同步"), 1)]), b("div", il, [
			b("div", al, [n[0] ||= b("span", null, "新加入目标", -1), b("strong", null, x(e.preview.counts.new_count), 1)]),
			b("div", ol, [n[1] ||= b("span", null, "已有邀请直接续接", -1), b("strong", null, x(e.preview.counts.resume_invite_count), 1)]),
			b("div", sl, [n[2] ||= b("span", null, "已是成员跳过", -1), b("strong", null, x(e.preview.counts.already_member_count), 1)]),
			b("div", cl, [n[3] ||= b("span", null, "同 Team 执行可复用", -1), b("strong", null, x(e.preview.counts.same_team_active_count), 1)]),
			b("div", ll, [n[4] ||= b("span", null, "已属其他Team跳过", -1), b("strong", null, x(e.preview.counts.another_team_count), 1)]),
			b("div", ul, [n[5] ||= b("span", null, "缺认证材料跳过", -1), b("strong", null, x(e.preview.counts.missing_auth_count), 1)]),
			b("div", dl, [n[6] ||= b("span", null, "账号不可用或身份变化", -1), b("strong", null, x(e.preview.counts.unavailable_count), 1)])
		])]));
	}
}), pl = { class: "tm-seat-meter__head" }, ml = { class: "tm-badge tm-badge--neutral" }, hl = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, gl = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, _l = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, vl = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, yl = ["disabled"], bl = ["disabled"], xl = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, Sl = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Cl = { class: "tm-banner__copy" }, wl = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, Tl = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, El = /* @__PURE__ */ n({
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
		return (t, n) => (r(), N(h, null, [
			b("section", { class: v(["tm-seat-meter", e.meterToneClass]) }, [
				b("div", pl, [n[2] ||= b("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), b("span", ml, " 依据：" + x(e.teamCapacityBasisLabel(e.preview.capacity.basis)), 1)]),
				b("div", hl, [b("div", {
					class: "tm-seat-meter__fill",
					style: E({ width: `${e.meterOccupiedPercent}%` })
				}, null, 4), b("div", {
					class: "tm-seat-meter__fill--added",
					style: E({ width: `${e.meterAddedPercent}%` })
				}, null, 4)]),
				b("div", gl, [b("span", null, [
					n[3] ||= P(" 已购席位：", -1),
					b("strong", null, x(e.formatNullableCount(e.preview.capacity.purchased_seats, "未返回", " 席")), 1),
					n[4] ||= P(" · 本地计划上限：", -1),
					b("strong", null, x(e.preview.capacity.planned_member_limit !== null && e.preview.capacity.planned_member_limit !== void 0 ? `${e.preview.capacity.planned_member_limit} 人` : "未设置"), 1)
				]), b("span", null, [
					n[5] ||= P(" 当前占用：", -1),
					b("strong", null, x(e.formatNullableCount(e.preview.capacity.occupied_count, "待同步", " 席")), 1),
					n[6] ||= P(" · 本次新增占席：", -1),
					b("strong", null, x(e.formatNullableCount(e.preview.capacity.additional_required, "待同步", " 席")), 1),
					n[7] ||= P(" · 提交后剩余：", -1),
					b("strong", null, x(e.formatNullableCount(e.remainingAfterSubmit, "待同步", " 席")), 1)
				])])
			], 2),
			e.preview.capacity.blocking_reason_code === "team_limit_required" ? (r(), N("div", _l, [
				n[8] ||= b("div", { class: "tm-banner__copy" }, [b("strong", null, "需先设置本地计划人数上限："), b("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
				b("div", vl, [A(b("input", {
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
				}, null, 8, yl), [[k, a.value]]), b("button", {
					type: "button",
					class: "tm-btn tm-btn--primary tm-btn--sm",
					disabled: e.savingLimit,
					onClick: n[1] ||= (e) => i("saveInlinePlannedLimit")
				}, x(e.savingLimit ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, bl)]),
				e.limitError ? (r(), N("span", xl, x(e.limitError), 1)) : d("", !0)
			])) : !e.preview.capacity.can_submit && e.preview.capacity.blocking_reason_code ? (r(), N("div", Sl, [b("div", Cl, x(e.teamReasonLabel(e.preview.capacity.blocking_reason_code)), 1)])) : d("", !0),
			e.needsCapacityWait ? (r(), N("div", wl, [...n[9] ||= [b("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : d("", !0),
			e.preview.requires_sync ? (r(), N("div", Tl, [...n[10] ||= [b("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : d("", !0)
		], 64));
	}
}), Dl = { class: "tm-preview-grid" }, Ol = { class: "tm-preview-stat" }, kl = { class: "tm-preview-stat is-highlight" }, Al = { class: "tm-preview-stat" }, jl = { class: "tm-preview-stat" }, Ml = { class: "tm-preview-stat" }, Nl = ["disabled"], Pl = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Fl = { class: "tm-banner__copy" }, Il = ["aria-busy"], Ll = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Rl = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, zl = { class: "tm-cell-primary" }, Bl = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Vl = { class: "tm-cell-sub" }, Hl = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, Ul = ["onClick"], Wl = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Gl = ["disabled"], Kl = { class: "tm-field__hint tm-tabular" }, ql = ["disabled"], Jl = /* @__PURE__ */ n({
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
		return (t, i) => (r(), N(h, null, [
			b("div", Dl, [
				b("div", Ol, [i[3] ||= b("span", null, "待处理", -1), b("strong", null, x(e.receipt.counts.pending_count), 1)]),
				b("div", kl, [i[4] ||= b("span", null, "已受理（含复用）", -1), b("strong", null, x(e.receipt.counts.accepted_count), 1)]),
				b("div", Al, [i[5] ||= b("span", null, "复用进行中", -1), b("strong", null, x(e.receipt.counts.reused_count), 1)]),
				b("div", jl, [i[6] ||= b("span", null, "跳过", -1), b("strong", null, x(e.receipt.counts.skipped_count), 1)]),
				b("div", Ml, [i[7] ||= b("span", null, "受理失败", -1), b("strong", null, x(e.receipt.counts.failed_count), 1)])
			]),
			b("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.receiptLoading,
				onClick: i[0] ||= (t) => n("loadReceiptPage", e.receiptPage)
			}, x(e.receiptLoading ? "正在刷新回执…" : "刷新回执"), 9, Nl),
			e.receiptError ? (r(), N("div", Pl, [b("div", Fl, x(e.receiptError), 1)])) : d("", !0),
			b("div", {
				class: "tm-candidate-list",
				style: { "max-height": "280px" },
				"aria-busy": e.receiptLoading
			}, [e.receiptItems?.items.length ? d("", !0) : (r(), N("div", Ll, " 当前页暂无明细条目。 ")), (r(!0), N(h, null, o(e.receiptItems?.items ?? [], (t) => (r(), N("div", {
				key: t.ordinal,
				class: "tm-candidate-row"
			}, [b("div", Rl, [b("div", zl, [i[8] ||= b("span", null, "目标账号", -1), b("span", Bl, x(t.account_id ? `#${t.account_id}` : `目标 ${t.ordinal + 1}`), 1)]), b("div", Vl, x(t.message || (t.reason_code ? e.teamReasonLabel(t.reason_code) : "等待后台处理")), 1)]), b("div", Hl, [b("span", { class: v(["tm-badge", `tm-badge--${e.receiptOutcomeBadge(t.acceptance_status).tone}`]) }, x(e.receiptOutcomeBadge(t.acceptance_status).label), 3), t.task_id ? (r(), N("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				onClick: (e) => n("openTask", t.task_id, t.run_id)
			}, " 查看任务 ", 8, Ul)) : d("", !0)])]))), 128))], 8, Il),
			e.receiptTotalPages > 1 ? (r(), N("div", Wl, [
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage <= 1 || e.receiptLoading,
					onClick: i[1] ||= (t) => n("loadReceiptPage", e.receiptPage - 1)
				}, " 上一页 ", 8, Gl),
				b("span", Kl, " 第 " + x(e.receiptPage) + " / " + x(e.receiptTotalPages) + " 页（共 " + x(e.receiptItems?.total ?? e.receipt.counts.unique_count) + " 条） ", 1),
				b("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.receiptPage >= e.receiptTotalPages || e.receiptLoading,
					onClick: i[2] ||= (t) => n("loadReceiptPage", e.receiptPage + 1)
				}, " 下一页 ", 8, ql)
			])) : d("", !0)
		], 64));
	}
}), Yl = ["aria-busy"], Xl = { class: "tm-dialog__head" }, Zl = { class: "tm-dialog__kicker" }, Ql = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, $l = { class: "tm-mono" }, eu = { class: "tm-dialog__desc" }, tu = { class: "tm-mono" }, nu = ["disabled"], ru = {
	key: 0,
	class: "tm-dialog__body"
}, iu = {
	key: 0,
	class: "tm-banner tm-banner--info",
	role: "status"
}, au = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ou = { class: "tm-banner__copy" }, su = {
	key: 3,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, cu = { class: "tm-banner__copy" }, lu = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, uu = { class: "tm-banner__copy" }, du = {
	key: 1,
	class: "tm-dialog__body"
}, fu = { class: "tm-dialog__foot" }, pu = { class: "tm-dialog__foot-right" }, mu = ["disabled"], hu = ["disabled"], gu = { class: "tm-field__hint" }, _u = { class: "tm-dialog__foot-right" }, vu = /* @__PURE__ */ n({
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
		V(a, () => n.open && n.visible, () => n.visible);
		let { stage: o, availableTeams: s, teamsLoading: c, teamsError: u, selectedTeamId: f, selectedTeam: p, preview: m, previewLoading: g, previewError: _, inlineLimitInput: y, savingLimit: S, limitError: C, submitting: T, submitError: E, submitNotice: D, receipt: k, receiptItems: A, receiptLoading: j, receiptError: F, needsTeamPicker: I, effectiveTeamId: L, canConfirmJoin: R, meterOccupiedPercent: z, meterAddedPercent: B, remainingAfterSubmit: H, needsCapacityWait: U, meterToneClass: ee, receiptPage: te, receiptTotalPages: ne, onTeamDropdownChange: W, selectAndLoadTeam: G, loadTeamOptions: re, runPreview: K, saveInlinePlannedLimit: q, confirmJoin: J, loadReceiptPage: Y, requestClose: X } = Kc(n, i);
		function ie(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && X();
		}
		return (t, n) => (r(), N("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": M(T) || M(S) || M(g) || M(j),
			onCancel: n[9] ||= w((...e) => M(X) && M(X)(...e), ["prevent"]),
			onClick: ie
		}, [
			b("div", Xl, [b("div", null, [
				b("p", Zl, x(M(o) === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				b("h3", Ql, [P(x(M(o) === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), M(o) === "receipt" && M(k) ? (r(), N(h, { key: 0 }, [b("span", $l, "#" + x(M(k).id), 1), b("span", {
					class: v(["tm-badge", `tm-badge--${M(Re)(M(k).status)}`]),
					role: "status"
				}, x(M(Bc)(M(k).status)), 3)], 64)) : d("", !0)]),
				b("p", eu, [M(p) ? (r(), N(h, { key: 0 }, [
					n[10] ||= P(" 目标工作区：", -1),
					b("strong", null, x(M(p).display_name || M(p).name || M(p).workspace_id), 1),
					n[11] ||= P(" （", -1),
					b("span", tu, x(M(p).workspace_id), 1),
					n[12] ||= P("） ", -1)
				], 64)) : (r(), N(h, { key: 1 }, [P(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), b("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: M(T) || M(S),
				onClick: n[0] ||= (...e) => M(X) && M(X)(...e)
			}, " × ", 8, nu)]),
			M(o) === "preview" ? (r(), N("div", ru, [
				l($c, {
					"needs-team-picker": M(I),
					"selected-team-id": M(f),
					"teams-loading": M(c),
					submitting: M(T),
					"saving-limit": M(S),
					"available-teams": M(s),
					"teams-error": M(u),
					"format-nullable-count": M($),
					onTeamDropdownChange: M(W),
					onRetry: n[1] ||= (t) => e.target?.targetTeamId ? M(G)(e.target.targetTeamId) : M(re)()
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
				M(g) ? (r(), N("div", iu, [...n[13] ||= [b("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : d("", !0),
				M(_) ? (r(), N("div", au, [b("div", ou, x(M(_)), 1), M(L) ? (r(), N("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[2] ||= (e) => M(K)(M(L))
				}, " 重新核算 ")) : d("", !0)])) : d("", !0),
				M(m) ? (r(), N(h, { key: 2 }, [l(fl, {
					preview: M(m),
					"format-date-time": e.formatDateTime
				}, null, 8, ["preview", "format-date-time"]), l(El, {
					preview: M(m),
					"meter-tone-class": M(ee),
					"meter-occupied-percent": M(z),
					"meter-added-percent": M(B),
					"remaining-after-submit": M(H),
					"needs-capacity-wait": M(U),
					"inline-limit-input": M(y),
					"saving-limit": M(S),
					"limit-error": M(C),
					"format-nullable-count": M($),
					"team-capacity-basis-label": M(He),
					"team-reason-label": M(Z),
					"onUpdate:inlineLimitInput": n[3] ||= (e) => y.value = e,
					onSaveInlinePlannedLimit: M(q)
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
				M(D) ? (r(), N("div", su, [b("div", cu, x(M(D)), 1)])) : d("", !0),
				M(E) ? (r(), N("div", lu, [b("div", uu, x(M(E)), 1)])) : d("", !0)
			])) : M(k) ? (r(), N("div", du, [l(Jl, {
				receipt: M(k),
				"receipt-items": M(A),
				"receipt-loading": M(j),
				"receipt-error": M(F),
				"receipt-page": M(te),
				"receipt-total-pages": M(ne),
				"receipt-outcome-badge": M(zc),
				"team-reason-label": M(Z),
				onLoadReceiptPage: M(Y),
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
			b("div", fu, [M(o) === "preview" ? (r(), N(h, { key: 0 }, [n[14] ||= b("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), b("div", pu, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: M(T) || M(S),
				onClick: n[5] ||= (...e) => M(X) && M(X)(...e)
			}, " 取消 ", 8, mu), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !M(R),
				onClick: n[6] ||= (...e) => M(J) && M(J)(...e)
			}, x(M(T) ? "正在受理…" : "确认发起加入"), 9, hu)])], 64)) : (r(), N(h, { key: 1 }, [b("span", gu, " 共请求 " + x(M(k)?.counts.requested_count ?? 0) + " 个目标账号 ", 1), b("div", _u, [M(L) ? (r(), N("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: n[7] ||= (e) => i("openTeamDetail", M(L))
			}, " 进入 Team 邀请列表追踪 ")) : d("", !0), b("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: n[8] ||= (...e) => M(X) && M(X)(...e)
			}, " 完成并关闭 ")])], 64))])
		], 40, Yl));
	}
});
// src/features/teams/useTeamsList.ts
function yu(e, t) {
	let n = g({
		page: 1,
		page_size: 20,
		q: "",
		role: "",
		last_sync_status: ""
	}), r = O(""), i = O(!1), a = O(""), o = O([]), c = O(0), l = O({}), d = O(/* @__PURE__ */ new Set()), f, p = null, m = 0, h = T(() => o.value.length > 0 && o.value.every((e) => d.value.has(e.id))), _ = T(() => !h.value && o.value.some((e) => d.value.has(e.id)));
	function v(e) {
		let t = new Set(d.value);
		for (let n of o.value) e ? t.add(n.id) : t.delete(n.id);
		d.value = t;
	}
	function y(e, t) {
		let n = new Set(d.value);
		t ? n.add(e) : n.delete(e), d.value = n;
	}
	function b() {
		d.value = /* @__PURE__ */ new Set();
	}
	let x = T(() => {
		let e = [];
		return n.q && e.push({
			key: "q",
			label: `关键词：${n.q}`,
			removeLabel: "清除关键词筛选"
		}), n.role && e.push({
			key: "role",
			label: `母号角色：${xe(n.role)}`,
			removeLabel: "清除母号角色筛选"
		}), n.last_sync_status && e.push({
			key: "last_sync_status",
			label: `同步状态：${we(n.last_sync_status)}`,
			removeLabel: "清除同步状态筛选"
		}), e;
	}), C = T(() => x.value.length > 0);
	function w(e) {
		e === "q" ? (clearTimeout(f), r.value = "", n.q = "") : e === "role" ? n.role = "" : e === "last_sync_status" && (n.last_sync_status = ""), n.page = 1, N();
	}
	function E() {
		clearTimeout(f), r.value = "", n.q = "", n.role = "", n.last_sync_status = "", n.page = 1, N();
	}
	function D() {
		clearTimeout(f), r.value = "", n.q !== "" && (n.q = "", n.page = 1, N());
	}
	function k(e) {
		n.role = e, n.page = 1, t.closeFilters(), N();
	}
	function A(e) {
		n.last_sync_status = e, n.page = 1, t.closeFilters(), N();
	}
	function j(e) {
		t.closeMenu(), n.page = e, N();
	}
	function M(e) {
		t.closeMenu(), n.page_size = e, n.page = 1, N();
	}
	async function N(r = {}) {
		if (!e.visible) return;
		p?.abort();
		let s = new AbortController();
		p = s;
		let u = ++m;
		r.silent || (i.value = !0), a.value = "";
		let d = {
			page: n.page,
			page_size: n.page_size,
			include_facets: String(r.includeFacets ?? 1),
			...n.q ? { q: n.q } : {},
			...n.role ? { role: n.role } : {},
			...n.last_sync_status ? { last_sync_status: n.last_sync_status } : {}
		};
		try {
			let n = await e.api.list(d, s.signal);
			if (u !== m) return;
			o.value = n.items, c.value = n.total, t.onResult(o.value), n.facets && Object.keys(n.facets).length > 0 && (l.value = n.facets);
		} catch (e) {
			if (s.signal.aborted || u !== m) return;
			let t = e instanceof Error ? e.message : "加载 Team 工作区列表失败";
			r.silent || (a.value = t);
		} finally {
			p === s && (p = null), u === m && (i.value = !1);
		}
	}
	function P() {
		n.q = r.value.trim(), n.page = 1, N();
	}
	function F(e) {
		d.value = new Set([...d.value].filter((t) => t !== e)), o.value = o.value.filter((t) => t.id !== e), c.value = Math.max(0, c.value - 1);
	}
	async function I() {
		await N();
		let e = Math.max(1, Math.ceil(c.value / n.page_size));
		n.page > e && (n.page = e, await N());
	}
	return Vr({
		visible: () => e.visible,
		shouldPoll: () => o.value.some(Xe),
		onPoll: () => N({
			silent: !0,
			includeFacets: 0
		}),
		intervalMs: 3e3
	}), u(r, (e) => {
		clearTimeout(f);
		let t = e.trim();
		t !== n.q && (f = setTimeout(() => {
			n.q = t, n.page = 1, N();
		}, 250));
	}), s(() => {
		N();
	}), u(() => e.visible, (e) => {
		e ? N() : (t.onHidden(), p?.abort(), p = null, m += 1, i.value = !1);
	}), S(() => {
		clearTimeout(f), p?.abort();
	}), {
		query: n,
		searchDraft: r,
		loading: i,
		error: a,
		items: o,
		total: c,
		facets: l,
		selectedIds: d,
		pageSelected: h,
		pageIndeterminate: _,
		activeFilterChips: x,
		isFiltered: C,
		toggleSelectAllPage: v,
		toggleSelectRow: y,
		clearSelection: b,
		removeFilter: w,
		clearAllFilters: E,
		clearSearch: D,
		applyRoleFilter: k,
		applySyncStatusFilter: A,
		handlePageChange: j,
		handleSizeChange: M,
		fetchList: N,
		submitSearch: P,
		removeDeleted: F,
		refreshAfterDelete: I
	};
}
// src/features/teams/useTeamsListActions.ts
function bu(e, t) {
	let n = O(!1), r = O(/* @__PURE__ */ new Set());
	async function i(n) {
		if (r.value.has(n.id)) return;
		let i = new Set(r.value);
		i.add(n.id), r.value = i;
		try {
			let r = await e.api.syncTeam(n.id);
			e.callbacks.notify(r.reused ? `工作区「${Q(n)}」已有进行中的同步任务` : `已启动工作区「${Q(n)}」同步`), await t.fetchList({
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
var xu = {
	scope: "col",
	class: "ui-col-check"
}, Su = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], Cu = { scope: "col" }, wu = { scope: "col" }, Tu = { class: "list-filter-options" }, Eu = { class: "list-filter-option" }, Du = ["checked"], Ou = [
	"value",
	"checked",
	"onChange"
], ku = { key: 0 }, Au = { class: "list-filter-actions" }, ju = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, Mu = {
	scope: "col",
	title: "远端待接受的邀请数"
}, Nu = { scope: "col" }, Pu = { scope: "col" }, Fu = { scope: "col" }, Iu = { class: "list-filter-options" }, Lu = { class: "list-filter-option" }, Ru = ["checked"], zu = [
	"value",
	"checked",
	"onChange"
], Bu = { key: 0 }, Vu = { class: "list-filter-actions" }, Hu = /* @__PURE__ */ n({
	__name: "TeamsListFilters",
	props: {
		query: {},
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
		return (t, n) => (r(), N("thead", null, [b("tr", null, [
			b("th", xu, [e.mobileFilters ? d("", !0) : (r(), N("input", {
				key: 0,
				type: "checkbox",
				"aria-label": e.selection.label,
				checked: e.selection.checked,
				indeterminate: e.selection.indeterminate,
				disabled: e.selection.disabled,
				onChange: n[0] ||= (e) => i("select-page", e.target.checked)
			}, null, 40, Su))]),
			b("th", Cu, [n[23] ||= P(" 工作区 ", -1), l(K, {
				label: "工作区",
				onStart: n[1] ||= (e) => i("resize", 1, e),
				onNudge: n[2] ||= (e) => i("nudge", 1, e)
			})]),
			b("th", wu, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(U, {
				label: "管理母号",
				active: !!e.query.role,
				summary: e.query.role ? M(xe)(e.query.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[6] ||= (e) => i("filter", e ? "role" : null)
			}, {
				default: a(() => [b("fieldset", Tu, [
					n[25] ||= b("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
					b("label", Eu, [b("input", {
						type: "radio",
						name: "team-role",
						value: "",
						checked: !e.query.role,
						onChange: n[3] ||= (e) => i("role", "")
					}, null, 40, Du), n[24] ||= b("span", null, "全部角色", -1)]),
					(r(), N(h, null, o(s, (t) => b("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						b("input", {
							type: "radio",
							name: "team-role",
							value: t.value,
							checked: e.query.role === t.value,
							onChange: (e) => i("role", t.value)
						}, null, 40, Ou),
						b("span", null, x(t.label), 1),
						u("role", t.value) === null ? d("", !0) : (r(), N("small", ku, x(u("role", t.value)), 1))
					])), 64))
				]), b("div", Au, [b("button", {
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
			])], 8, ["to", "disabled"])), l(K, {
				label: "管理母号",
				onStart: n[7] ||= (e) => i("resize", 2, e),
				onNudge: n[8] ||= (e) => i("nudge", 2, e)
			})]),
			b("th", ju, [n[26] ||= P(" 已确认 ", -1), l(K, {
				label: "已确认成员",
				onStart: n[9] ||= (e) => i("resize", 3, e),
				onNudge: n[10] ||= (e) => i("nudge", 3, e)
			})]),
			b("th", Mu, [n[27] ||= P(" 待接受 ", -1), l(K, {
				label: "待接受邀请",
				onStart: n[11] ||= (e) => i("resize", 4, e),
				onNudge: n[12] ||= (e) => i("nudge", 4, e)
			})]),
			b("th", Nu, [n[28] ||= P(" 处理中 ", -1), l(K, {
				label: "处理中",
				onStart: n[13] ||= (e) => i("resize", 5, e),
				onNudge: n[14] ||= (e) => i("nudge", 5, e)
			})]),
			b("th", Pu, [n[29] ||= P(" 席位 / 上限 ", -1), l(K, {
				label: "席位 / 上限",
				onStart: n[15] ||= (e) => i("resize", 6, e),
				onNudge: n[16] ||= (e) => i("nudge", 6, e)
			})]),
			b("th", Fu, [(r(), y(_, {
				to: e.mobileFilters,
				disabled: !e.mobileFilters
			}, [l(U, {
				label: "最近同步",
				active: !!e.query.last_sync_status,
				summary: e.query.last_sync_status ? M(we)(e.query.last_sync_status) : "",
				open: e.visible && e.openFilter === "last_sync_status",
				"onUpdate:open": n[20] ||= (e) => i("filter", e ? "last_sync_status" : null)
			}, {
				default: a(() => [b("fieldset", Iu, [
					n[31] ||= b("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
					b("label", Lu, [b("input", {
						type: "radio",
						name: "team-sync",
						value: "",
						checked: !e.query.last_sync_status,
						onChange: n[17] ||= (e) => i("sync-status", "")
					}, null, 40, Ru), n[30] ||= b("span", null, "全部同步状态", -1)]),
					(r(), N(h, null, o(c, (t) => b("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						b("input", {
							type: "radio",
							name: "team-sync",
							value: t.value,
							checked: e.query.last_sync_status === t.value,
							onChange: (e) => i("sync-status", t.value)
						}, null, 40, zu),
						b("span", null, x(t.label), 1),
						u("last_sync_status", t.value) === null ? d("", !0) : (r(), N("small", Bu, x(u("last_sync_status", t.value)), 1))
					])), 64))
				]), b("div", Vu, [b("button", {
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
			])], 8, ["to", "disabled"])), l(K, {
				label: "最近同步",
				onStart: n[21] ||= (e) => i("resize", 7, e),
				onNudge: n[22] ||= (e) => i("nudge", 7, e)
			})]),
			n[32] ||= b("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Uu = { class: "ui-col-check" }, Wu = ["aria-label", "checked"], Gu = { "data-label": "工作区" }, Ku = { class: "tm-workspace-identity" }, qu = { class: "tm-workspace-copy" }, Ju = { class: "tm-workspace-title-row" }, Yu = ["title"], Xu = { class: "tm-workspace-sub" }, Zu = ["title"], Qu = { class: "tm-workspace-sub" }, $u = ["aria-label"], ed = { "data-label": "管理母号" }, td = { class: "tm-cell-stack" }, nd = { class: "tm-cell-primary" }, rd = ["title"], id = { key: 1 }, ad = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, od = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, sd = { "data-label": "已确认成员" }, cd = { class: "tm-metric-cell" }, ld = { "data-label": "待接受邀请" }, ud = { class: "tm-metric-cell" }, dd = { "data-label": "处理中" }, fd = { class: "tm-metric-cell" }, pd = { "data-label": "席位 / 上限" }, md = { class: "tm-cell-stack" }, hd = { class: "tm-cell-primary" }, gd = { class: "tm-cell-sub" }, _d = { "data-label": "最近同步" }, vd = { class: "tm-cell-stack" }, yd = { class: "tm-cell-primary" }, bd = {
	key: 0,
	class: "tm-badge__dot"
}, xd = { class: "tm-cell-sub tm-tabular" }, Sd = { "data-label": "操作" }, Cd = { class: "tm-row-actions" }, wd = ["disabled"], Td = ["data-team-more"], Ed = /* @__PURE__ */ n({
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
		return (t, o) => (r(), N("tr", { class: v({ "is-selected": e.selected }) }, [
			b("td", Uu, [b("input", {
				type: "checkbox",
				"aria-label": `选择工作区 ${M(Q)(e.team)}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.team.id, t.target.checked)
			}, null, 40, Wu)]),
			b("td", Gu, [b("div", Ku, [b("div", {
				class: "tm-workspace-avatar",
				style: E({ "--tm-hue": String(M(Je)(e.team.workspace_id)) }),
				"aria-hidden": "true"
			}, x(M(Ye)(M(Q)(e.team))), 5), b("div", qu, [
				b("div", Ju, [b("button", {
					type: "button",
					class: "tm-workspace-name-btn",
					title: M(Q)(e.team),
					onClick: o[1] ||= (t) => n("open-detail", e.team.id, "members")
				}, x(M(Q)(e.team)), 9, Yu)]),
				b("div", Xu, [b("span", {
					class: "tm-mono",
					title: e.team.workspace_id
				}, x(e.team.workspace_id), 9, Zu)]),
				b("div", Qu, [b("span", { class: v(["tm-badge", i(M(De)(e.team.availability?.status))]) }, x(M(Ee)(e.team.availability?.status)), 3)]),
				e.team.last_sync_status === "failed" || M(Oe)(e.team) ? (r(), N("div", {
					key: 0,
					class: v(["tm-cell-sub tm-availability-reason", { "is-danger": e.team.last_sync_status === "failed" }])
				}, x(e.team.last_sync_status === "failed" ? M(ke)(e.team) : M(Oe)(e.team)), 3)) : d("", !0),
				e.team.latest_sync_task?.task_id ? (r(), N("button", {
					key: 1,
					type: "button",
					class: "tm-link-btn tm-tabular",
					"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
					onClick: o[2] ||= (t) => n("task", e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
				}, " 同步任务 #" + x(e.team.latest_sync_task.task_id), 9, $u)) : d("", !0)
			])])]),
			b("td", ed, [b("div", td, [b("div", nd, [e.team.manager_account.id ? (r(), N("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn",
				title: e.team.manager_account.email || void 0,
				onClick: o[3] ||= (t) => n("account", e.team.manager_account.id)
			}, x(e.team.manager_account.email || `#${e.team.manager_account.id}`), 9, rd)) : (r(), N("span", id, x(e.team.manager_account.email || "—"), 1))]), b("div", ad, [b("span", { class: v(["tm-badge", i(M(Se)(e.team.role))]) }, x(M(xe)(e.team.role)), 3), e.team.manager_account.archived ? (r(), N("span", od, "已归档")) : d("", !0)])])]),
			b("td", sd, [b("div", cd, [b("span", { class: v(["tm-metric-val", { "is-null": e.team.confirmed_member_count === null }]) }, x(M($)(e.team.confirmed_member_count, "待同步")), 3)])]),
			b("td", ld, [b("div", ud, [b("span", { class: v(["tm-metric-val", { "is-null": e.team.pending_invite_count === null }]) }, x(M($)(e.team.pending_invite_count, "待同步")), 3)])]),
			b("td", dd, [b("div", fd, [b("span", { class: v(["tm-metric-val", { "is-processing": (e.team.processing_count ?? 0) > 0 }]) }, x(M($)(e.team.processing_count, "—")), 3)])]),
			b("td", pd, [b("div", md, [b("div", hd, [b("span", null, x(M(Ue)(e.team).primary), 1)]), b("div", gd, [b("span", { class: v(["tm-badge", i(M(Ue)(e.team).tone)]) }, x(M(Ue)(e.team).secondary), 3)])])]),
			b("td", _d, [b("div", vd, [b("div", yd, [b("span", { class: v(["tm-badge", i(M(Te)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), N("span", bd)) : d("", !0), P(" " + x(M(we)(e.team.last_sync_status)), 1)], 2)]), b("div", xd, x(e.team.last_synced_at ? e.formatDateTime(e.team.last_synced_at) : "暂无成功快照"), 1)])]),
			b("td", Sd, [b("div", Cd, [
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
				}, x(e.syncing ? "同步中" : "同步"), 9, wd),
				l(M(X), {
					open: e.visible && e.openActionId === e.team.id,
					modal: !1,
					"onUpdate:open": o[12] ||= (t) => n("menu", t ? e.team.id : null)
				}, {
					default: a(() => [l(M(ae), { "as-child": "" }, {
						default: a(() => [b("button", {
							type: "button",
							class: "tm-inline-menu-trigger",
							"data-team-more": e.team.id,
							"aria-label": "更多操作"
						}, "···", 8, Td)]),
						_: 1
					}), l(M(oe), null, {
						default: a(() => [l(M(ie), {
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
}), Dd = ["aria-busy"], Od = /* @__PURE__ */ n({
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
		let n = e, { mobileFilters: i, selection: s } = Xr(n, "全选当前页工作区", () => !n.items.length), c = t, { widths: u, total: f, resize: p, resizeWithKeyboard: m } = re({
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
		return (t, n) => (r(), N(h, null, [l(W, C({ breakpoint: 680 }, M(s), { onChange: n[0] ||= (e) => c("select-page", e) }), {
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
			style: E({ "--ui-table-width": `${M(f)}px` })
		}, [
			n[20] ||= b("caption", { class: "ui-sr-only" }, "已绑定的 ChatGPT Team 工作区列表", -1),
			b("colgroup", null, [(r(!0), N(h, null, o(M(u), (e, t) => (r(), N("col", {
				key: t,
				style: E({ width: `${e}px` })
			}, null, 4))), 128))]),
			l(Hu, {
				query: e.query,
				facets: e.facets,
				visible: e.visible,
				"open-filter": e.openFilter,
				selection: M(s),
				"mobile-filters": M(i),
				onSelectPage: n[1] ||= (e) => c("select-page", e),
				onRole: n[2] ||= (e) => c("role", e),
				onSyncStatus: n[3] ||= (e) => c("sync-status", e),
				onFilter: n[4] ||= (e) => c("filter", e),
				onResize: M(p),
				onNudge: M(m)
			}, null, 8, [
				"query",
				"facets",
				"visible",
				"open-filter",
				"selection",
				"mobile-filters",
				"onResize",
				"onNudge"
			]),
			b("tbody", null, [(r(!0), N(h, null, o(e.items, (t) => (r(), y(Ed, {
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
			]))), 128)), e.items.length ? d("", !0) : (r(), y(G, {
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
				default: a(() => [!e.loading && !e.error && !e.isFiltered ? (r(), N("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--primary",
					onClick: n[16] ||= (e) => c("open-bind")
				}, " 绑定已有 Team ")) : !e.loading && !e.error && e.isFiltered ? (r(), N("button", {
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
		], 4)], 40, Dd)], 64));
	}
}), kd = ["aria-busy"], Ad = { class: "tm-dialog__head" }, jd = ["disabled"], Md = {
	key: 0,
	class: "tm-cell-stack"
}, Nd = { class: "tm-field__hint tm-mono" }, Pd = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Fd = { class: "tm-banner__copy" }, Id = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Ld = { class: "tm-dialog__foot-right" }, Rd = ["disabled"], zd = ["disabled"], Bd = /* @__PURE__ */ n({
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
		V(a, () => o.value, () => n.visible);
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
		return (t, n) => (r(), N("dialog", {
			ref_key: "dialogRef",
			ref: a,
			class: "tm-dialog",
			"aria-labelledby": "teamDeleteTitle",
			"aria-describedby": "teamDeleteScope",
			"aria-busy": s.value,
			onCancel: w(h, ["prevent"]),
			onClick: _
		}, [b("div", Ad, [n[0] ||= b("div", null, [b("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), b("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), b("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: s.value,
			onClick: h
		}, "×", 8, jd)]), b("form", {
			class: "tm-dialog__body",
			onSubmit: w(g, ["prevent"])
		}, [
			e.team ? (r(), N("div", Md, [b("strong", null, x(M(Q)(e.team)), 1), b("span", Nd, x(e.team.workspace_id), 1)])) : d("", !0),
			n[2] ||= b("div", { class: "tm-banner tm-banner--warning" }, [b("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, "将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。")], -1),
			c.value ? (r(), N("div", Pd, [b("div", Fd, x(c.value), 1)])) : d("", !0),
			b("div", Id, [n[1] ||= b("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), b("div", Ld, [b("button", {
				type: "button",
				class: "tm-btn",
				disabled: s.value,
				onClick: h
			}, x(l.value ? "关闭并刷新" : "取消"), 9, Rd), b("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: s.value || !e.team || l.value
			}, x(s.value ? "删除中…" : "确认删除"), 9, zd)])])
		], 32)], 40, kd));
	}
}), Vd = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, Hd = { class: "ui-list-count" }, Ud = { key: 0 }, Wd = { class: "tm-search-box" }, Gd = ["disabled"], Kd = ["disabled"], qd = {
	key: 0,
	class: "ui-list-bulkbar"
}, Jd = { class: "ui-list-bulkbar__count" }, Yd = /* @__PURE__ */ n({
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
		let o = e, u = i, f = O(null), p = O(null), h = O(null), g = O(null), _ = null;
		function v() {
			p.value = null;
		}
		function y(e) {
			e.target instanceof Element && e.target.closest(".tm-list-menu__panel") || v();
		}
		s(() => {
			window.addEventListener("scroll", y, !0), window.addEventListener("resize", v);
		});
		let C = yu(o, {
			closeMenu: v,
			closeFilters: () => {
				f.value = null;
			},
			onResult: (e) => {
				p.value && !e.some((e) => e.id === p.value) && v();
			},
			onHidden: () => {
				v(), h.value = null;
			}
		}), { query: T, searchDraft: E, loading: D, error: j, items: F, total: I, facets: L, selectedIds: R, pageSelected: z, pageIndeterminate: B, activeFilterChips: V, isFiltered: H, toggleSelectAllPage: U, toggleSelectRow: W, clearSelection: G, removeFilter: re, clearAllFilters: K, clearSearch: q, applyRoleFilter: J, applySyncStatusFilter: Y, handlePageChange: X, handleSizeChange: ie, fetchList: ae, submitSearch: oe } = C, { bulkSyncing: se, syncingIds: ce, handleSyncOne: le, handleBulkSync: ue } = bu(o, C);
		function de(e) {
			v(), o.callbacks.openTasksForTeam(e.id, Q(e));
		}
		function fe(e) {
			v(), u("open-edit", e);
		}
		function pe(e) {
			v(), u("open-change-manager", e);
		}
		function me(e) {
			_ = g.value?.querySelector(`[data-team-more="${e.id}"]`) ?? null, v(), h.value = { ...e };
		}
		function he() {
			h.value = null, t(() => {
				o.visible && (_?.isConnected ? _ : g.value?.querySelector(".ui-table-scroll"))?.focus(), _ = null;
			});
		}
		async function ge(e) {
			let t = h.value ? Q(h.value) : e;
			C.removeDeleted(e), o.callbacks.notify(`已删除工作区「${t}」的本地管理记录`), await C.refreshAfterDelete();
		}
		return S(() => {
			window.removeEventListener("scroll", y, !0), window.removeEventListener("resize", v);
		}), n({ refresh: (e) => ae({
			silent: e?.silent,
			includeFacets: +!e?.silent
		}) }), (t, n) => (r(), N("div", {
			ref_key: "listRootRef",
			ref: g,
			class: "tm-root"
		}, [b("section", Vd, [
			l(ne, { filtered: M(H) }, {
				actions: a(() => [
					b("button", {
						type: "button",
						class: "tm-btn",
						disabled: !M(R).size || M(se),
						onClick: n[3] ||= (e) => void M(ue)()
					}, x(M(se) ? "同步提交中…" : "同步选中"), 9, Gd),
					b("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: M(D),
						onClick: n[4] ||= (e) => void M(ae)()
					}, x(M(D) ? "刷新中…" : "刷新"), 9, Kd),
					b("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: n[5] ||= (e) => u("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: a(() => [
					b("span", Hd, [P(" 共 " + x(M(I).toLocaleString()) + " 个工作区 ", 1), M(R).size ? (r(), N("small", Ud, "已选 " + x(M(R).size) + " 项", 1)) : d("", !0)]),
					b("div", Wd, [
						n[18] ||= b("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [b("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), b("path", { d: "m10.5 10.5 3 3" })], -1),
						A(b("input", {
							"onUpdate:modelValue": n[0] ||= (e) => c(E) ? E.value = e : null,
							type: "search",
							"aria-label": "搜索工作区",
							placeholder: "搜索名称 / workspace_id / 母号邮箱",
							onKeydown: n[1] ||= m(w((...e) => M(oe) && M(oe)(...e), ["prevent"]), ["enter"])
						}, null, 544), [[k, M(E)]]),
						M(E) ? (r(), N("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[2] ||= (...e) => M(q) && M(q)(...e)
						}, " × ")) : d("", !0)
					]),
					l(ee, {
						items: M(V),
						onRemove: M(re)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			M(R).size ? (r(), N("div", qd, [b("span", Jd, "已跨页选中 " + x(M(R).size) + " 个工作区", 1), b("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[6] ||= (...e) => M(G) && M(G)(...e)
			}, " 清空选择 ")])) : d("", !0),
			l(Od, {
				items: M(F),
				query: M(T),
				facets: M(L),
				"selected-ids": M(R),
				"syncing-ids": M(ce),
				loading: M(D),
				error: M(j),
				"is-filtered": M(H),
				visible: e.visible,
				"open-filter": f.value,
				"open-action-id": p.value,
				"delete-open": !!h.value,
				"page-selected": M(z),
				"page-indeterminate": M(B),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: M(U),
				onSelect: M(W),
				onRole: M(J),
				onSyncStatus: M(Y),
				onFilter: n[7] ||= (e) => f.value = e,
				onCloseMenu: v,
				onRefresh: n[8] ||= (e) => void M(ae)(),
				onClearFilters: M(K),
				onOpenBind: n[9] ||= (e) => u("open-bind"),
				onOpenDetail: n[10] ||= (e, t) => u("open-detail", e, t),
				onOpenJoin: n[11] ||= (e) => u("open-join", e),
				onSync: n[12] ||= (e) => void M(le)(e),
				onMenu: n[13] ||= (e) => p.value = e,
				onTasks: de,
				onEdit: fe,
				onChangeManager: pe,
				onDelete: me,
				onTask: n[14] ||= (t, n) => e.callbacks.openTask(t, n),
				onAccount: n[15] ||= (t) => e.callbacks.openAccountDetail(t)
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
			l(te, {
				page: M(T).page,
				size: M(T).page_size,
				total: M(I),
				busy: M(D),
				label: "Team 工作区列表分页",
				"onUpdate:page": M(X),
				"onUpdate:size": M(ie)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]), l(Bd, {
			api: e.api,
			team: h.value,
			open: !!h.value,
			visible: e.visible,
			onClose: he,
			onDeleted: n[16] ||= (e) => void ge(e),
			onConflict: n[17] ||= (e) => void M(ae)({ silent: !0 })
		}, null, 8, [
			"api",
			"team",
			"open",
			"visible"
		])], 512));
	}
});
// src/features/teams/useTeamsNavigation.ts
function Xd(e) {
	return e?.view === "detail" && e.team_id ? {
		tab: "teams",
		view: "detail",
		team_id: L(e.team_id, "Team ID"),
		section: e.section === "invitations" ? "invitations" : "members"
	} : {
		tab: "teams",
		view: "list"
	};
}
function Zd(e) {
	let { listRef: n } = e, r = Xd(e.initialNavigation), i = O(r.view), a = O(r.team_id ?? null), o = O(r.section ?? "members"), s = O({}), c = T(() => a.value && s.value[a.value] || ""), l = O(0), u = p(null);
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
		let p = Xd(r), m = i.value === "list";
		e.closeExternalInviteForNavigation(p), p.view === "detail" && p.team_id ? (m && typeof window < "u" && (l.value = window.scrollY || 0), i.value = "detail", a.value = p.team_id, o.value = p.section ?? "members", typeof window < "u" && m && t(() => window.scrollTo({ top: 0 }))) : (i.value = "list", a.value = null, o.value = "members", s.value = {}, u.value = null, t(() => {
			typeof window < "u" && window.scrollTo({ top: l.value }), n.value?.refresh({ silent: !0 });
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
function Qd(e) {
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
	function R() {
		l.value = !1, f.value = !1, h.value = !1, _.value = !1, b.value = !1;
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
var $d = { class: "tm-page-shell" }, ef = /* @__PURE__ */ n({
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
		let n = e, i = O(n.initialVisible), a = O(null), o = O(null), s = Zd({
			initialNavigation: n.initialNavigation,
			callbacks: () => n.callbacks,
			listRef: a,
			closeExternalInviteForNavigation: (e) => S.closeExternalInviteForNavigation(e)
		}), { view: c, activeTeamId: u, activeSection: f, joinRequestFilterId: p, activeDetailTeam: m, clearJoinRequestFilter: h, navigationState: g, navigate: _, handleOpenDetail: v, handleBackToList: b, handleUpdateSection: x } = s, S = Qd({
			navigation: s,
			listRef: a,
			detailRef: o
		}), { bindModalOpen: C, bindModalMode: w, bindTargetTeam: T, editModalOpen: E, editingTeam: D, candidateModalOpen: k, candidateTeam: P, joinModalOpen: F, joinInitialTeam: I, joinTarget: L, externalInviteModalOpen: R, externalInviteTeam: z, openBindModal: B, handleOpenChangeManager: V, handleOpenEdit: H, handleOpenJoinFromTeam: U, handleOpenExternalInvite: ee, openJoinFromAccounts: te, handleConfirmCandidates: ne, handleTeamBound: W, handleManagerUpdated: G, handleOpenExistingTeam: re, handleTeamUpdated: K, handleEditConflict: q, handleJoinSubmitted: J, handleExternalInviteSubmitted: Y, closeDialogs: X } = S;
		function ie(e) {
			i.value = e;
		}
		async function ae() {
			c.value === "detail" && u.value ? o.value?.refreshAll() : await a.value?.refresh();
		}
		return t({
			setVisible: ie,
			navigate: _,
			navigationState: g,
			openJoinFromAccounts: te,
			openBindModal: B,
			closeDialogs: X,
			refresh: ae
		}), (t, n) => (r(), N("div", $d, [
			A(l(Yd, {
				ref_key: "listRef",
				ref: a,
				api: e.api,
				visible: i.value && M(c) === "list",
				callbacks: e.callbacks,
				onOpenDetail: M(v),
				onOpenBind: M(B),
				onOpenEdit: M(H),
				onOpenChangeManager: M(V),
				onOpenJoin: M(U)
			}, null, 8, [
				"api",
				"visible",
				"callbacks",
				"onOpenDetail",
				"onOpenBind",
				"onOpenEdit",
				"onOpenChangeManager",
				"onOpenJoin"
			]), [[j, M(c) === "list"]]),
			M(c) === "detail" && M(u) ? (r(), y(ac, {
				key: 0,
				ref_key: "detailRef",
				ref: o,
				api: e.api,
				"team-id": M(u),
				section: M(f),
				visible: i.value && M(c) === "detail",
				callbacks: e.callbacks,
				"join-request-id": M(p),
				onBack: M(b),
				"onUpdate:section": M(x),
				onOpenEdit: M(H),
				onOpenChangeManager: M(V),
				onOpenJoin: M(U),
				onOpenExternalInvite: M(ee),
				onTeamLoaded: n[0] ||= (e) => m.value = e,
				onClearJoinRequest: n[1] ||= (e) => M(h)()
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
			l(Sn, {
				open: M(C),
				api: e.api,
				mode: M(w),
				team: M(T),
				visible: i.value,
				onClose: n[2] ||= (e) => C.value = !1,
				onBound: M(W),
				onManagerUpdated: M(G),
				onOpenExistingTeam: M(re),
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
			l(Ec, {
				open: M(E),
				api: e.api,
				team: M(D),
				visible: i.value,
				onClose: n[3] ||= (e) => E.value = !1,
				onUpdated: M(K),
				onConflict: M(q),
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
			l(zr, {
				open: M(k),
				api: e.api,
				team: M(P),
				visible: i.value,
				onClose: n[4] ||= (e) => k.value = !1,
				onConfirmCandidates: M(ne),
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
			l(vu, {
				open: M(F),
				api: e.api,
				"initial-team": M(I),
				target: M(L),
				visible: i.value,
				"format-date-time": e.callbacks.formatDateTime,
				onClose: n[6] ||= (e) => F.value = !1,
				onSubmitted: M(J),
				onOpenTask: n[7] ||= (t, n) => e.callbacks.openTask(t, n),
				onOpenTeamDetail: n[8] ||= (e) => {
					F.value = !1, M(_)({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: M(K),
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
			l(Lc, {
				open: M(R),
				api: e.api,
				team: M(z),
				visible: i.value,
				onClose: n[9] ||= (e) => R.value = !1,
				onSubmitted: M(Y),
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
function tf(e, t) {
	let n = t.api ?? B(), r = D(ef, {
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
export { tf as mountTeams };
