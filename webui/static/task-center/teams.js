import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, Q as l, S as u, Z as d, _ as f, a as p, c as m, d as h, dt as g, g as _, h as v, it as y, j as b, l as x, lt as S, m as C, mt as w, n as T, o as E, pt as D, s as O, tt as k, v as A, x as j, y as M } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { a as N, i as P, o as F, r as I, t as L } from "./teams-CMgkRdWA.js";
import { t as R } from "./useNativeDialog-DfoB6vAx.js";
import { t as z } from "./errorLabels-BBfo7YJe.js";
import { n as B } from "./tasks-CZxXcv3L.js";
import { i as V } from "./taskIds-BlchWwUp.js";
import { r as H, t as U } from "./ListFilterSummary-DYPOWdLS.js";
import { t as W } from "./ListPagination-JnIXFJcm.js";
import { t as G } from "./ListToolbar-BhIFtclu.js";
import { t as K } from "./TableState-0Tih13KL.js";
import { n as q, t as J } from "./ColumnResizer-a0P1Gypo.js";
import { t as Y } from "./ListResult-V97G8jWC.js";
import { i as ee, n as te, r as X, t as ne } from "./PopoverTrigger-CyZVnFyy.js";
// src/features/teams/contracts.ts
function Z(e) {
	return e.membership_state === "joined" && !!e.remote_user_id;
}
function re(e, t) {
	return e.membership_state === "left" ? "成员已退出，可在任务中心查看结果或重试" : e.membership_state === "joined" ? e.account ? t && e.account.id === t ? "请先更换管理母号，再退出当前管理母号" : e.remote_user_id ? "" : "缺少远端用户标识，请先同步核验" : "外部账号未关联本地账号，无法执行退出" : "成员关系待确认，请先同步核验";
}
// src/features/teams/statusLabels.ts
var Q = Object.freeze({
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
function ie(e, t) {
	let n = String(e || t?.code || "").trim();
	return Q[n] || (n ? z({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function $(e) {
	return e.display_name || e.name || e.workspace_id;
}
function ae(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var oe = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function se(e) {
	return oe[e] || "待核验";
}
function ce(e) {
	return e === "owner" ? "active" : e === "admin" ? "success" : e === "unknown" ? "warning" : "neutral";
}
var le = Object.freeze({
	never: "未同步",
	queued: "排队同步",
	running: "同步中",
	success: "已同步",
	partial_success: "部分同步",
	failed: "同步失败",
	interrupted: "同步中断"
});
function ue(e) {
	return le[e || "never"] || "待同步";
}
function de(e) {
	return e === "success" ? "success" : e === "queued" || e === "running" ? "active" : e === "failed" ? "danger" : e === "partial_success" || e === "interrupted" ? "warning" : "neutral";
}
function fe(e) {
	return {
		available: "工作区可用",
		deactivated: "工作区已停用",
		unavailable: "工作区不可用",
		unknown: "可用性待核验"
	}[e || "unknown"] || "可用性待核验";
}
function pe(e) {
	return e === "available" ? "success" : e === "deactivated" ? "danger" : e === "unavailable" ? "warning" : "neutral";
}
function me(e) {
	let t = e.availability;
	return t?.message?.trim() || (t?.reason_code ? ie(t.reason_code) : "");
}
function he(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? ie(t.code) : "") || me(e) || "同步任务未返回失败原因，请查看最近同步任务";
}
var ge = Object.freeze({
	joined: "已加入",
	left: "已退出",
	unconfirmed: "待确认"
});
function _e(e) {
	return ge[e || "unconfirmed"] || "待确认";
}
function ve(e) {
	return e === "joined" ? "success" : e === "left" ? "danger" : "warning";
}
var ye = Object.freeze({
	not_sent: "未发邀请",
	pending: "待接受邀请",
	accepted: "邀请已接受",
	revoked: "邀请已撤回",
	expired: "邀请已过期",
	unconfirmed: "邀请待确认"
});
function be(e) {
	return ye[e || "unconfirmed"] || "邀请待确认";
}
var xe = Object.freeze({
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
}), Se = /* @__PURE__ */ new Set([
	"queued",
	"running",
	"waiting",
	"cancelling",
	"settling",
	"stopping"
]);
function Ce(e) {
	return xe[e || "none"] || "状态待核对";
}
function we(e) {
	return e === "success" ? "success" : Se.has(e || "") ? "active" : e === "failed" || e === "deactivated" ? "danger" : e === "partial_success" || e === "interrupted" || e === "unsupported" ? "warning" : "neutral";
}
var Te = Object.freeze({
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
function Ee(e) {
	return e ? Te[e] || e : "尚无活跃阶段";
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
var De = Object.freeze({
	purchased_seats: "已购席位",
	planned_member_limit: "本地计划上限",
	unavailable: "席位待确认"
});
function Oe(e) {
	return De[e || "unavailable"] || "席位待确认";
}
function ke(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function Ae(e) {
	let t = ae(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function je(e) {
	return {
		primary: be(e.invitation_state),
		secondary: `成员：${_e(e.membership_state)}`,
		tone: e.membership_state === "joined" ? "success" : e.invitation_state === "pending" ? "active" : e.invitation_state === "revoked" || e.invitation_state === "expired" ? "danger" : "neutral"
	};
}
function Me(e) {
	return e.invite_only === !0 || e.account === null;
}
function Ne(e) {
	let t = e.latest_execution;
	return {
		primary: (Me(e) ? {
			queued: "排队发送邀请",
			running: "正在发送邀请",
			waiting: "等待发送邀请"
		}[t.status] : void 0) || Ce(t.status),
		secondary: [Ee(t.stage), t.waiting_reason_code ? ie(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: we(t.status)
	};
}
function Pe(e) {
	let t = e.latest_execution, n = t.error_info;
	return n ? {
		label: ie(n.code, n),
		secondary: n.code,
		detail: n.message,
		tone: "danger"
	} : t.waiting_reason_code ? {
		label: ie(t.waiting_reason_code),
		secondary: "等待处理",
		detail: "",
		tone: "warning"
	} : e.membership_state === "joined" ? {
		label: "已确认入组",
		secondary: "",
		detail: "",
		tone: "success"
	} : Se.has(t.status) ? {
		label: Me(e) ? "正在发送邀请" : "正在处理加入",
		secondary: "",
		detail: "",
		tone: "active"
	} : Me(e) && e.invitation_state === "pending" ? {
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
function Fe(e) {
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
function Ie(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function Le(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/TeamBindModal.vue?vue&type=script&setup=true&lang.ts
var Re = ["aria-busy"], ze = { class: "tm-dialog__head" }, Be = { class: "tm-dialog__kicker" }, Ve = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, He = { class: "tm-dialog__desc" }, Ue = { class: "tm-mono" }, We = ["disabled"], Ge = { class: "tm-dialog__body" }, Ke = { class: "tm-field" }, qe = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, Je = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, Ye = ["disabled", "onKeydown"], Xe = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ze = { class: "tm-banner__copy" }, Qe = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, $e = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, et = { class: "tm-banner__copy" }, tt = ["aria-busy"], nt = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, rt = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, it = ["onClick"], at = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, ot = [
	"checked",
	"aria-label",
	"onChange"
], st = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, ct = { class: "tm-cell-primary" }, lt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, ut = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, dt = { class: "tm-badge tm-badge--neutral" }, ft = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, pt = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, mt = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, ht = ["disabled", "onClick"], gt = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, _t = { class: "tm-field__hint" }, vt = ["disabled"], yt = {
	key: 0,
	class: "tm-field"
}, bt = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, xt = { class: "tm-probe-step__dot" }, St = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ct = { class: "tm-banner__copy" }, wt = ["disabled"], Tt = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Et = ["disabled"], Dt = {
	key: 2,
	class: "tm-field"
}, Ot = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, kt = { class: "tm-field__hint" }, At = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, jt = {
	key: 1,
	class: "tm-workspace-list"
}, Mt = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], Nt = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, Pt = [
	"checked",
	"disabled",
	"onChange"
], Ft = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, It = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Lt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Rt = { class: "tm-plan-tag" }, zt = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, Bt = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, Vt = {
	key: 3,
	class: "tm-field"
}, Ht = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Ut = { class: "tm-form-grid" }, Wt = { class: "tm-field" }, Gt = ["placeholder", "disabled"], Kt = { class: "tm-field" }, qt = ["disabled"], Jt = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Yt = { class: "tm-banner__copy" }, Xt = { class: "tm-dialog__foot" }, Zt = { class: "tm-field__hint" }, Qt = { class: "tm-dialog__foot-right" }, $t = ["disabled"], en = ["disabled"], tn = /* @__PURE__ */ n({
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
		let n = [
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
		], i = e, c = t, l = k();
		R(l, () => i.open && i.visible, () => i.visible);
		let u = k(""), d = k(!1), p = k(""), _ = k([]), y = k(null), T = k({}), D = k(!1), O = k(""), M = k(null), L = k(!1), z = k(""), B = k(""), V = k(Date.now()), H = k(""), U = k(""), W = k(""), G = k(!1), K = k(null), q = k(!1), J = null, Y = null, ee = null, te = !1, X = null, ne = null, Z = null, re = 0, Q = C(() => i.open && i.visible), $ = C(() => i.mode === "change_manager"), ae = C(() => _.value.find((e) => e.id === y.value) ?? null), oe = C(() => L.value || M.value?.status === "queued" || M.value?.status === "running"), le = C(() => {
			if (q.value) return !0;
			if (!M.value || !M.value.expires_at) return !1;
			let e = Date.parse(M.value.expires_at);
			return Number.isFinite(e) && e <= V.value;
		}), ue = C(() => M.value?.workspaces.find((e) => e.workspace_id === B.value) ?? null), de = C(() => {
			let e = M.value;
			if (!e) return -1;
			if (e.status === "success" || e.stage === "complete") return n.length;
			let t = n.findIndex((t) => t.key === e.stage);
			return t >= 0 ? t : e.status === "queued" ? 0 : 1;
		}), fe = C(() => {
			if (G.value || oe.value || le.value || !M.value || M.value.status !== "success" || M.value.manager_account.id !== y.value) return !1;
			let e = ue.value;
			return !(!e || !Ae(e) || $.value && !i.team);
		});
		function pe() {
			X !== null && (window.clearTimeout(X), X = null), ne !== null && (window.clearInterval(ne), ne = null), Z !== null && (window.clearTimeout(Z), Z = null);
		}
		function me() {
			X !== null && (window.clearTimeout(X), X = null), Y &&= (Y.abort(), null), L.value = !1;
		}
		function he() {
			Z !== null && (window.clearTimeout(Z), Z = null), J &&= (J.abort(), null);
		}
		function ge() {
			ee?.abort(), ee = null, D.value = !1;
		}
		function _e() {
			he(), me(), ge(), pe(), u.value = "", d.value = !1, p.value = "", _.value = [], T.value = {}, te = !1, O.value = "", y.value = null, M.value = null, z.value = "", B.value = "", H.value = "", U.value = "", W.value = "", K.value = null, q.value = !1, V.value = Date.now();
		}
		function ve(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		async function ye() {
			if (!Q.value || te || ee) return;
			let e = new AbortController(), t = re;
			ee = e, D.value = !0, O.value = "";
			let n = () => t === re && ee === e && Q.value && !e.signal.aborted;
			try {
				let t = /* @__PURE__ */ new Map(), r = 1;
				for (;;) {
					let a = await i.api.list({
						page: r,
						page_size: 100,
						include_facets: "0"
					}, e.signal);
					if (!n()) return;
					for (let e of a.items) t.set(e.id, e);
					if (r * a.page_size >= a.total) break;
					++r;
				}
				let a = {};
				for (let e of t.values()) (a[e.manager_account.id] ??= []).push(e);
				T.value = a, te = !0;
			} catch (e) {
				if (!n()) return;
				O.value = e instanceof Error ? e.message : "读取本地关联失败";
			} finally {
				n() && (ee = null, D.value = !1);
			}
		}
		function be(e) {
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
		async function xe() {
			if (!Q.value) return;
			he();
			let e = new AbortController();
			J = e, d.value = !0, p.value = "";
			try {
				let t = new URLSearchParams({
					paged: "1",
					page: "1",
					page_size: "20",
					include_facets: "0",
					archived: "all"
				}), n = u.value.trim();
				n && t.set("q", n);
				let r = await fetch(`/api/accounts?${t.toString()}`, {
					credentials: "same-origin",
					headers: { Accept: "application/json" },
					signal: e.signal
				});
				if (r.status === 401 || r.redirected && new URL(r.url, window.location.origin).pathname === "/login") {
					let e = `${window.location.pathname}${window.location.search}${window.location.hash}`;
					window.location.assign(`/login?next=${encodeURIComponent(e)}`);
					return;
				}
				let i = await r.text();
				if (e.signal.aborted || J !== e || !Q.value) return;
				let a = i ? F(i) : null;
				if (!r.ok || !a || a.ok === !1 || !Array.isArray(a.items)) {
					let e = a && typeof a.error == "string" && a.error || a && typeof a.message == "string" && a.message || `加载本地账号失败（HTTP ${r.status}）`;
					throw Error(e);
				}
				let o = [];
				for (let e of a.items) {
					if (!e || typeof e != "object") continue;
					let t = e, n = I(t.id);
					n && o.push({
						id: n,
						email: String(t.email || `账号 #${n}`),
						archived: !!t.archived,
						account_status: String(t.account_status || "未知状态"),
						team_memberships: be(t.team_memberships)
					});
				}
				_.value = o, !y.value && o.length === 1 && !we(o[0]) && (y.value = o[0].id);
			} catch (t) {
				if (ve(t) || e.signal.aborted || J !== e) return;
				p.value = t instanceof Error ? t.message : "加载账号列表失败";
			} finally {
				J === e && (J = null, d.value = !1);
			}
		}
		function Se() {
			Z !== null && window.clearTimeout(Z), Z = window.setTimeout(() => {
				Z = null, xe();
			}, 260);
		}
		function Ce() {
			u.value = "", xe();
		}
		function we(e) {
			return $.value && i.team?.manager_account.id === e.id;
		}
		function Te(e) {
			oe.value || G.value || (y.value !== e && (me(), ne !== null && (window.clearInterval(ne), ne = null), M.value = null, z.value = "", B.value = "", q.value = !1), y.value = e, W.value = "", K.value = null);
		}
		function Ee(e) {
			let t = e.workspaces || [];
			if ($.value) {
				let e = t.find((e) => Ae(e));
				B.value = e?.workspace_id ?? "";
				return;
			}
			if (e.suggested_workspace_id && t.some((t) => t.workspace_id === e.suggested_workspace_id && Ae(t))) {
				B.value = e.suggested_workspace_id;
				return;
			}
			let n = t.filter(Ae);
			B.value = n.length === 1 ? n[0].workspace_id : "";
		}
		function De() {
			ne === null && (ne = window.setInterval(() => {
				V.value = Date.now();
			}, 5e3));
		}
		async function Oe(e, t) {
			if (Q.value && !t.signal.aborted) try {
				let n = await i.api.getBindingProbe(e, t.signal);
				if (t.signal.aborted || !Q.value) return;
				if (M.value = n, V.value = Date.now(), n.status === "queued" || n.status === "running") {
					X = window.setTimeout(() => {
						X = null, Oe(e, t);
					}, 1500);
					return;
				}
				L.value = !1, n.status === "success" ? (Ee(n), De()) : (n.status === "failed" || n.status === "interrupted" || n.status === "cancelled") && (z.value = n.error_info?.message || ie(n.error_info?.code) || "工作区核验失败");
			} catch (e) {
				if (ve(e) || t.signal.aborted) return;
				L.value = !1, z.value = e instanceof N || e instanceof Error ? e.message : "轮询探测状态失败";
			}
		}
		async function ke(e) {
			let t = e ?? y.value;
			if (!t || G.value) return;
			y.value = t, me();
			let n = new AbortController();
			Y = n, L.value = !0, z.value = "", W.value = "", K.value = null, q.value = !1, B.value = "", M.value = null;
			try {
				let e = await i.api.createBindingProbe({
					manager_account_id: P(t, "管理母号 ID"),
					...$.value && i.team ? { target_workspace_id: i.team.workspace_id } : {}
				}, n.signal);
				if (n.signal.aborted || !Q.value) return;
				await Oe(e.probe_id, n);
			} catch (e) {
				if (ve(e) || n.signal.aborted) return;
				L.value = !1, z.value = e instanceof N || e instanceof Error ? e.message : "发起绑定探测失败";
			}
		}
		function Ae(e) {
			return e.workspace_type === "team" && e.can_manage === !0 && (!$.value || e.workspace_id === i.team?.workspace_id);
		}
		function je(e) {
			!Ae(e) || G.value || le.value || (B.value = e.workspace_id, W.value = "", K.value = null);
		}
		function Me(e) {
			return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
		}
		function Ne(e) {
			return e.workspace_type === "team" ? e.can_manage === !0 ? $.value && e.workspace_id !== i.team?.workspace_id ? "更换母号仅核验当前工作区" : "当前工作区不可选" : "母号管理权限尚未确认" : "尚未确认是 Team 工作区";
		}
		function Pe(e) {
			let t = de.value;
			return M.value?.status === "success" || e < t ? { "is-done": !0 } : e === t && oe.value ? { "is-current": !0 } : {};
		}
		function Fe() {
			let e = U.value.trim();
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
		async function Ie() {
			if (!Q.value || !fe.value || !M.value || !ue.value) return;
			let e = re, t = () => e === re && i.open, n = M.value, r = ue.value, a = i.team;
			if (W.value = "", K.value = null, !$.value) {
				let e = H.value.trim();
				if (e.length > 120) {
					W.value = "本地显示别名不能超过 120 个字符";
					return;
				}
				let a = Fe();
				if (!a.ok) {
					W.value = a.message;
					return;
				}
				G.value = !0;
				try {
					let o = await i.api.createTeam({
						manager_account_id: n.manager_account.id,
						workspace_id: r.workspace_id,
						probe_id: n.id,
						probe_revision: n.revision,
						display_name: e || null,
						planned_member_limit: a.value
					});
					if (!t()) return;
					c("notify", "工作区绑定成功，正在后台同步成员快照"), c("bound", o.team), c("close");
				} catch (e) {
					if (!t()) return;
					if (e instanceof N) {
						if (e.code === "team_probe_expired" || e.code === "probe_expired") {
							q.value = !0, W.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						if (e.code === "team_already_bound") {
							let t = I(e.details.existing_team_id);
							K.value = t, W.value = e.message || "该工作区已在本地绑定，可直接打开已有 Team";
							return;
						}
						W.value = e.message || ie(e.code);
					} else W.value = e instanceof Error ? e.message : "绑定工作区失败";
				} finally {
					t() && (G.value = !1);
				}
			} else if (a) {
				G.value = !0;
				try {
					let e = await i.api.updateTeam(a.id, {
						expected_revision: a.revision,
						manager_account_id: n.manager_account.id,
						probe_id: n.id,
						probe_revision: n.revision
					});
					if (!t()) return;
					c("notify", "管理母号已更换"), c("managerUpdated", e.team), c("close");
				} catch (e) {
					if (!t()) return;
					if (e instanceof N) {
						if (e.code === "team_probe_expired" || e.code === "probe_expired") {
							q.value = !0, W.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						W.value = e.message || ie(e.code);
					} else W.value = e instanceof Error ? e.message : "更换管理母号失败";
				} finally {
					t() && (G.value = !1);
				}
			}
		}
		function Le() {
			G.value || (he(), me(), ge(), c("close"));
		}
		function tn(e) {
			let t = l.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Le();
		}
		return a([
			() => i.open,
			() => i.mode,
			() => i.team?.id,
			() => i.team?.workspace_id
		], () => {
			++re, G.value = !1, _e(), Q.value && (xe(), ye());
		}, {
			immediate: !0,
			flush: "sync"
		}), a(Q, (e) => {
			if (!e) he(), me(), ge(), pe();
			else if (J || xe(), ye(), M.value?.status === "queued" || M.value?.status === "running") {
				let e = new AbortController();
				Y = e, L.value = !0, Oe(M.value.id, e);
			} else M.value?.status === "success" && (V.value = Date.now(), De());
		}, { flush: "sync" }), b(() => {
			++re, he(), me(), ge(), pe();
		}), (t, i) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": G.value || oe.value,
			onCancel: x(Le, ["prevent"]),
			onClick: tn
		}, [
			v("div", ze, [v("div", null, [
				v("p", Be, w($.value ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				v("h3", Ve, w($.value ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				v("p", He, [$.value && e.team ? (r(), A(h, { key: 0 }, [
					i[7] ||= j(" 目标工作区：", -1),
					v("strong", null, w(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					i[8] ||= j(" （", -1),
					v("span", Ue, w(e.team.workspace_id), 1),
					i[9] ||= j("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (r(), A(h, { key: 1 }, [j(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: G.value,
				onClick: Le
			}, " × ", 8, We)]),
			v("div", Ge, [
				v("section", Ke, [
					v("div", qe, [i[11] ||= v("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), v("div", Je, [
						i[10] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 24 24",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "11",
							cy: "11",
							r: "7"
						}), v("path", { d: "m20 20-3.5-3.5" })], -1),
						o(v("input", {
							"onUpdate:modelValue": i[0] ||= (e) => u.value = e,
							type: "search",
							placeholder: "搜索账号邮箱或 #ID…",
							"aria-label": "搜索管理母号",
							disabled: G.value,
							onInput: Se,
							onKeydown: m(x(xe, ["prevent"]), ["enter"])
						}, null, 40, Ye), [[E, u.value]]),
						u.value ? (r(), A("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Ce
						}, " × ")) : f("", !0)
					])]),
					p.value ? (r(), A("div", Xe, [v("div", Ze, w(p.value), 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: xe
					}, "重试")])) : f("", !0),
					D.value ? (r(), A("div", Qe, " 正在读取本地管理母号关联… ")) : f("", !0),
					O.value ? (r(), A("div", $e, [v("div", et, "读取本地管理母号关联失败：" + w(O.value) + "，暂未取得完整关联。", 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: ye
					}, "重试关联读取")])) : f("", !0),
					v("div", {
						class: "tm-candidate-list",
						style: { "max-height": "210px" },
						"aria-busy": d.value
					}, [d.value && !_.value.length ? (r(), A("div", nt, " 正在搜索本地账号… ")) : _.value.length ? f("", !0) : (r(), A("div", rt, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (r(!0), A(h, null, s(_.value, (e) => (r(), A("div", {
						key: e.id,
						class: g(["tm-candidate-row", { "is-selected": y.value === e.id }]),
						style: { cursor: "pointer" },
						onClick: (t) => Te(e.id)
					}, [v("div", at, [v("input", {
						type: "radio",
						name: "tm_bind_manager_account",
						checked: y.value === e.id,
						"aria-label": `选择母号 ${e.email}`,
						onChange: (t) => Te(e.id)
					}, null, 40, ot), v("div", st, [
						v("div", ct, [
							v("span", null, w(e.email), 1),
							v("span", lt, "#" + w(e.id), 1),
							e.archived ? (r(), A("span", ut, "已归档")) : f("", !0),
							v("span", dt, w(e.account_status), 1),
							we(e) ? (r(), A("span", ft, "当前母号")) : f("", !0)
						]),
						T.value[e.id]?.length ? (r(), A("div", pt, [i[12] ||= v("span", null, "本地管理母号：", -1), (r(!0), A(h, null, s(T.value[e.id], (e) => (r(), A("span", {
							key: e.id,
							class: "acc-team-pill"
						}, w(e.display_name || e.name || e.workspace_id), 1))), 128))])) : f("", !0),
						e.team_memberships.length ? (r(), A("div", mt, [i[13] ||= v("span", null, "已关联 Team：", -1), (r(!0), A(h, null, s(e.team_memberships, (e) => (r(), A("span", {
							key: `${e.team_id}:${e.workspace_id}`,
							class: "acc-team-pill"
						}, w(e.display_name || e.name || `Team #${e.team_id}`) + " · " + w(S(se)(e.role)), 1))), 128))])) : f("", !0)
					])]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: oe.value || G.value,
						onClick: x((t) => ke(e.id), ["stop"])
					}, w(oe.value && y.value === e.id ? "探测中…" : "探测并核验工作区"), 9, ht)], 10, it))), 128))], 8, tt),
					ae.value ? (r(), A("div", gt, [v("span", _t, [
						i[14] ||= j(" 已选账号：", -1),
						v("strong", null, w(ae.value.email), 1),
						j("（#" + w(ae.value.id) + "） ", 1)
					]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary tm-btn--sm",
						disabled: oe.value || G.value,
						onClick: i[1] ||= (e) => ke()
					}, w(oe.value ? "正在探测工作区…" : "探测并核验工作区"), 9, vt)])) : f("", !0)
				]),
				M.value || L.value || z.value ? (r(), A("section", yt, [
					i[15] ||= v("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
					v("div", bt, [(r(), A(h, null, s(n, (e, t) => v("div", {
						key: e.key,
						class: g(["tm-probe-step", Pe(t)])
					}, [v("span", xt, w(Pe(t)["is-done"] ? "✓" : t + 1), 1), v("span", null, w(e.label), 1)], 2)), 64))]),
					z.value ? (r(), A("div", St, [v("div", Ct, [v("span", null, w(z.value), 1)]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: !y.value || oe.value || G.value,
						onClick: i[2] ||= (e) => ke()
					}, " 重新探测 ", 8, wt)])) : f("", !0)
				])) : f("", !0),
				M.value && M.value.status === "success" && le.value ? (r(), A("div", Tt, [i[16] ||= v("div", { class: "tm-banner__copy" }, [v("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: !y.value || oe.value || G.value,
					onClick: i[3] ||= (e) => ke()
				}, " 重新探测 ", 8, Et)])) : f("", !0),
				M.value && M.value.status === "success" ? (r(), A("section", Dt, [v("div", Ot, [i[17] ||= v("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), v("span", kt, " 核验账号：" + w(M.value.manager_account.email || `#${M.value.manager_account.id}`), 1)]), M.value.workspaces.length ? (r(), A("div", jt, [(r(!0), A(h, null, s(M.value.workspaces, (e) => (r(), A("div", {
					key: e.workspace_id,
					class: g(["tm-workspace-option", {
						"is-selected": B.value === e.workspace_id,
						"is-disabled": !Ae(e) || le.value
					}]),
					role: "radio",
					"aria-checked": B.value === e.workspace_id,
					"aria-disabled": !Ae(e) || le.value,
					onClick: (t) => je(e)
				}, [v("div", Nt, [v("input", {
					type: "radio",
					name: "tm_probe_workspace",
					checked: B.value === e.workspace_id,
					disabled: !Ae(e) || le.value || G.value,
					style: { "margin-top": "3px" },
					onChange: (t) => je(e)
				}, null, 40, Pt), v("div", Ft, [
					v("div", It, [
						v("span", null, w(e.name || e.workspace_id), 1),
						v("span", Lt, w(e.workspace_id), 1),
						v("span", Rt, w(e.workspace_type === "team" ? "Team" : e.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
						v("span", { class: g(["tm-badge", `tm-badge--${S(ce)(e.role)}`]) }, w(S(se)(e.role)), 3),
						v("span", { class: g(["tm-badge", e.can_manage === !0 ? "tm-badge--success" : e.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, w(e.can_manage === !0 ? "可管理" : e.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
					]),
					v("div", zt, [v("span", null, w(Me(e.purchased_seats)), 1)]),
					Ae(e) ? f("", !0) : (r(), A("div", Bt, " 不可选原因：" + w(Ne(e)), 1))
				])])], 10, Mt))), 128))])) : (r(), A("div", At, [...i[18] ||= [v("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : f("", !0),
				!$.value && M.value && M.value.status === "success" && ue.value ? (r(), A("section", Vt, [
					i[24] ||= v("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
					ue.value.purchased_seats === null ? (r(), A("div", Ht, [...i[19] ||= [v("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : f("", !0),
					v("div", Ut, [v("label", Wt, [
						i[20] ||= v("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
						o(v("input", {
							"onUpdate:modelValue": i[4] ||= (e) => H.value = e,
							type: "text",
							maxlength: "120",
							placeholder: ue.value.name || "留空则使用远端工作区名称",
							disabled: G.value
						}, null, 8, Gt), [[E, H.value]]),
						i[21] ||= v("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
					]), v("label", Kt, [
						i[22] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
						o(v("input", {
							"onUpdate:modelValue": i[5] ||= (e) => U.value = e,
							type: "text",
							inputmode: "numeric",
							placeholder: "正整数（含母号），留空不设上限",
							disabled: G.value
						}, null, 8, qt), [[E, U.value]]),
						i[23] ||= v("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
					])])
				])) : f("", !0),
				W.value ? (r(), A("div", Jt, [v("div", Yt, w(W.value), 1), K.value ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: i[6] ||= (e) => c("openExistingTeam", K.value)
				}, " 打开已绑定 Team ")) : f("", !0)])) : f("", !0)
			]),
			v("div", Xt, [v("span", Zt, [$.value ? (r(), A(h, { key: 0 }, [j(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (r(), A(h, { key: 1 }, [j(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), v("div", Qt, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: G.value,
				onClick: Le
			}, " 取消 ", 8, $t), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !fe.value,
				onClick: Ie
			}, w(G.value ? "提交中…" : $.value ? "确认更换母号" : "确认绑定工作区"), 9, en)])])
		], 40, Re));
	}
}), nn = ["aria-busy"], rn = { class: "tm-dialog__head" }, an = { class: "tm-dialog__desc" }, on = { class: "tm-mono" }, sn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, cn = ["disabled"], ln = { class: "tm-dialog__body" }, un = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, dn = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, fn = ["onKeydown"], pn = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, mn = {
	key: 0,
	style: {
		padding: "12px 14px",
		border: "1px solid var(--ui-color-border)",
		"border-radius": "9px",
		background: "var(--ui-color-surface-subtle)",
		display: "grid",
		gap: "10px"
	}
}, hn = { class: "tm-field" }, gn = ["disabled"], _n = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, vn = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, yn = {
	key: 1,
	class: "tm-field__hint"
}, bn = ["disabled"], xn = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, Sn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, Cn = { key: 0 }, wn = { key: 1 }, Tn = { key: 2 }, En = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, Dn = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, On = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, kn = { class: "tm-mono" }, An = [
	"checked",
	"disabled",
	"onChange"
], jn = { class: "tm-mono" }, Mn = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Nn = {
	key: 1,
	class: "tm-field__hint"
}, Pn = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Fn = { class: "tm-banner__copy" }, In = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, Ln = ["disabled"], Rn = { class: "tm-field__hint tm-tabular" }, zn = ["aria-busy"], Bn = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Vn = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Hn = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Un = [
	"checked",
	"disabled",
	"onChange"
], Wn = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, Gn = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Kn = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, qn = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Jn = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, Yn = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Xn = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, Zn = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, Qn = {
	key: 0,
	class: "tm-cell-sub"
}, $n = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, er = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, tr = {
	key: 2,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, nr = ["disabled"], rr = { class: "tm-field__hint tm-tabular" }, ir = ["disabled"], ar = { class: "tm-dialog__foot" }, or = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, sr = { class: "tm-tabular" }, cr = ["disabled"], lr = { class: "tm-dialog__foot-right" }, ur = ["disabled"], dr = 20, fr = /* @__PURE__ */ n({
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
	setup(t, { emit: n }) {
		let i = t, c = n, l = k();
		R(l, () => i.open && i.visible, () => i.visible);
		let u = k(""), d = k(!0), p = k(!1), _ = k(!1), y = k(!1), S = k(!1), T = k(1), D = k(0), O = k(!1), M = k(""), P = k([]), F = k([]), I = e({}), L = k(!1), z = k(""), B = k(!1), V = k(""), H = k(null), U = null, W = null, G = null, K = C(() => i.open && i.visible), q = C(() => new Set(F.value)), J = C(() => Math.max(1, Math.ceil(D.value / dr))), Y = C(() => P.value.filter((e) => !e.disabled)), ee = C(() => Y.value.length > 0 && Y.value.every((e) => q.value.has(e.account.id)));
		function te(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function X() {
			G !== null && (window.clearTimeout(G), G = null), U &&= (U.abort(), null), W &&= (W.abort(), null), O.value = !1, B.value = !1;
		}
		function ne() {
			F.value = [];
			for (let e of Object.keys(I)) delete I[e];
		}
		function Z() {
			X(), u.value = "", d.value = !0, p.value = !1, _.value = !1, y.value = !1, S.value = !1, T.value = 1, D.value = 0, P.value = [], M.value = "", ne(), L.value = !1, z.value = "", V.value = "", H.value = null;
		}
		function re() {
			return {
				page: T.value,
				page_size: dr,
				...u.value.trim() ? { q: u.value.trim() } : {},
				scope: d.value ? "unassigned" : "all",
				archived: S.value ? "all" : "0",
				...p.value ? { has_access_token: "true" } : {},
				..._.value ? { has_password: "true" } : {},
				...y.value ? { totp_enabled: "true" } : {}
			};
		}
		async function Q() {
			if (!K.value || !i.team) return;
			U && U.abort();
			let e = new AbortController();
			U = e, O.value = !0, M.value = "";
			try {
				let t = await i.api.listCandidates(i.team.id, re(), e.signal);
				if (e.signal.aborted || !K.value) return;
				P.value = t.items, D.value = t.total;
			} catch (t) {
				if (te(t) || e.signal.aborted) return;
				M.value = t instanceof N || t instanceof Error ? t.message : "加载候选账号失败";
			} finally {
				U === e && (U = null, O.value = !1);
			}
		}
		function $() {
			T.value = 1, Q();
		}
		function ae() {
			G !== null && window.clearTimeout(G), G = window.setTimeout(() => {
				G = null, $();
			}, 260);
		}
		function oe() {
			u.value = "", $();
		}
		function se(e, t) {
			q.value.has(e) || (F.value = [...F.value, e]), t && !Object.hasOwn(I, e) && (I[e] = t);
		}
		function ce(e) {
			q.value.has(e) && (F.value = F.value.filter((t) => t !== e)), delete I[e];
		}
		function le(e, t, n) {
			n && (q.value.has(e) ? ce(e) : se(e, t));
		}
		function ue() {
			if (ee.value) {
				let e = new Set(Y.value.map((e) => e.account.id));
				F.value = F.value.filter((t) => !e.has(t));
				for (let t of e) delete I[t];
			} else for (let e of Y.value) se(e.account.id, e.account.email);
		}
		function de(e) {
			return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? ie(e.reason_code) : fe(e.category).label;
		}
		function fe(e) {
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
		async function pe() {
			if (!i.team || B.value) return;
			let e = z.value.split(/[\r\n,;，；\t ]+/).map((e) => e.trim()).filter(Boolean);
			if (!e.length) {
				V.value = "请先粘贴邮箱地址或本地账号 ID";
				return;
			}
			W && W.abort();
			let t = new AbortController();
			W = t, B.value = !0, V.value = "";
			try {
				let n = await i.api.resolveCandidates(i.team.id, e, t.signal);
				if (t.signal.aborted || !K.value) return;
				let r = 0, a = [], o = [], s = [];
				for (let e of n.items) if (e.match_status === "not_found") o.push(e.input);
				else if (e.match_status === "ambiguous") s.push({
					input: e.input,
					candidates: e.candidates
				});
				else for (let t of e.candidates) t.disabled ? a.push({
					email: t.account.email || `#${t.account.id}`,
					account_id: t.account.id,
					reason: de(t)
				}) : (se(t.account.id, t.account.email), r++);
				H.value = a.length || o.length || s.length ? {
					matchedIneligible: a,
					notFound: o,
					ambiguous: s
				} : null, r > 0 ? c("notify", `已解析并勾选 ${r} 个可选账号`) : H.value || c("notify", "没有可勾选的账号");
			} catch (e) {
				if (te(e) || t.signal.aborted) return;
				V.value = e instanceof N || e instanceof Error ? e.message : "解析输入账号失败";
			} finally {
				W === t && (W = null, B.value = !1);
			}
		}
		function me(e) {
			e < 1 || e > J.value || O.value || (T.value = e, Q());
		}
		function he() {
			i.team && c("openAdvancedInAccounts", {
				team_id: i.team.id,
				effective_name: i.team.display_name || i.team.name || i.team.workspace_id
			});
		}
		function ge() {
			F.value.length && c("confirmCandidates", {
				accountIds: [...F.value],
				expectedEmails: { ...I }
			});
		}
		function _e() {
			X(), c("close");
		}
		function ve(e) {
			let t = l.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && _e();
		}
		return a(() => [K.value, i.team?.id], ([e]) => {
			e ? (Z(), Q()) : X();
		}, { immediate: !0 }), b(() => {
			X();
		}), (e, n) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": O.value || B.value,
			onCancel: x(_e, ["prevent"]),
			onClick: ve
		}, [
			v("div", rn, [v("div", null, [
				n[13] ||= v("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				n[14] ||= v("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				v("p", an, [t.team ? (r(), A(h, { key: 0 }, [
					n[10] ||= j(" 目标 Team：", -1),
					v("strong", null, w(t.team.display_name || t.team.name || t.team.workspace_id), 1),
					n[11] ||= j(" （", -1),
					v("span", on, w(t.team.workspace_id), 1),
					n[12] ||= j("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : f("", !0)])
			]), v("div", sn, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !t.team,
				onClick: he
			}, " 去账号页高级筛选选人 → ", 8, cn), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: _e
			}, " × ")])]),
			v("div", ln, [
				v("div", un, [v("div", dn, [
					n[15] ||= v("svg", {
						class: "tm-search-box__icon",
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [v("circle", {
						cx: "11",
						cy: "11",
						r: "7"
					}), v("path", { d: "m20 20-3.5-3.5" })], -1),
					o(v("input", {
						"onUpdate:modelValue": n[0] ||= (e) => u.value = e,
						type: "search",
						placeholder: "搜索候选账号邮箱或 #ID…",
						"aria-label": "搜索候选账号",
						onInput: ae,
						onKeydown: m(x($, ["prevent"]), ["enter"])
					}, null, 40, fn), [[E, u.value]]),
					u.value ? (r(), A("button", {
						key: 0,
						type: "button",
						class: "tm-search-box__clear",
						"aria-label": "清空搜索",
						onClick: oe
					}, " × ")) : f("", !0)
				]), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[1] ||= (e) => L.value = !L.value
				}, w(L.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]),
				v("div", pn, [
					v("button", {
						type: "button",
						class: g(["tm-pill-toggle", { "is-active": d.value }]),
						onClick: n[2] ||= (e) => {
							d.value = !d.value, $();
						}
					}, " 仅未归属任何 Team ", 2),
					v("button", {
						type: "button",
						class: g(["tm-pill-toggle", { "is-active": p.value }]),
						onClick: n[3] ||= (e) => {
							p.value = !p.value, $();
						}
					}, " 有 Token ", 2),
					v("button", {
						type: "button",
						class: g(["tm-pill-toggle", { "is-active": _.value }]),
						onClick: n[4] ||= (e) => {
							_.value = !_.value, $();
						}
					}, " 有密码 ", 2),
					v("button", {
						type: "button",
						class: g(["tm-pill-toggle", { "is-active": y.value }]),
						onClick: n[5] ||= (e) => {
							y.value = !y.value, $();
						}
					}, " 已启用 2FA ", 2),
					v("button", {
						type: "button",
						class: g(["tm-pill-toggle", { "is-active": S.value }]),
						onClick: n[6] ||= (e) => {
							S.value = !S.value, $();
						}
					}, " 包含归档账号 ", 2)
				]),
				L.value ? (r(), A("section", mn, [
					v("div", hn, [n[16] ||= v("div", { style: {
						display: "flex",
						"align-items": "center",
						"justify-content": "space-between",
						gap: "8px"
					} }, [v("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), v("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), o(v("textarea", {
						"onUpdate:modelValue": n[7] ||= (e) => z.value = e,
						rows: "3",
						placeholder: "例如：\nuser-a@example.com\n1024, 1025",
						disabled: B.value
					}, null, 8, gn), [[E, z.value]])]),
					v("div", _n, [V.value ? (r(), A("span", vn, w(V.value), 1)) : (r(), A("span", yn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), v("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: B.value,
						onClick: pe
					}, w(B.value ? "解析中…" : "解析并勾选"), 9, bn)]),
					H.value ? (r(), A("div", xn, [
						v("div", Sn, [
							H.value.matchedIneligible.length ? (r(), A("span", Cn, [
								n[17] ||= j(" 不可选跳过：", -1),
								v("strong", null, w(H.value.matchedIneligible.length), 1),
								n[18] ||= j(" 个 ", -1)
							])) : f("", !0),
							H.value.notFound.length ? (r(), A("span", wn, [
								n[19] ||= j(" 未找到：", -1),
								v("strong", null, w(H.value.notFound.length), 1),
								n[20] ||= j(" 项 ", -1)
							])) : f("", !0),
							H.value.ambiguous.length ? (r(), A("span", Tn, [
								n[21] ||= j(" 同名冲突：", -1),
								v("strong", null, w(H.value.ambiguous.length), 1),
								n[22] ||= j(" 项 ", -1)
							])) : f("", !0)
						]),
						H.value.matchedIneligible.length ? (r(), A("div", En, [n[23] ||= v("strong", null, "不可选明细：", -1), (r(!0), A(h, null, s(H.value.matchedIneligible, (e) => (r(), A("div", { key: `skip:${e.account_id}` }, w(e.email) + " (#" + w(e.account_id) + ") — " + w(e.reason), 1))), 128))])) : f("", !0),
						H.value.notFound.length ? (r(), A("div", Dn, " 未找到项：" + w(H.value.notFound.join("、")), 1)) : f("", !0),
						H.value.ambiguous.length ? (r(), A("div", On, [n[25] ||= v("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (r(!0), A(h, null, s(H.value.ambiguous, (e) => (r(), A("div", {
							key: e.input,
							style: {
								padding: "8px 10px",
								border: "1px solid var(--ui-color-border)",
								"border-radius": "7px",
								background: "var(--ui-color-surface)",
								display: "grid",
								gap: "5px"
							}
						}, [v("div", null, [n[24] ||= j("输入项：", -1), v("span", kn, w(e.input), 1)]), (r(!0), A(h, null, s(e.candidates, (e) => (r(), A("label", {
							key: e.account.id,
							style: {
								display: "flex",
								"align-items": "center",
								gap: "8px"
							}
						}, [
							v("input", {
								type: "checkbox",
								checked: q.value.has(e.account.id),
								disabled: e.disabled,
								onChange: (t) => le(e.account.id, e.account.email, !e.disabled)
							}, null, 40, An),
							v("span", null, w(e.account.email), 1),
							v("span", jn, "#" + w(e.account.id), 1),
							e.account.archived ? (r(), A("span", Mn, "已归档")) : f("", !0),
							v("span", { class: g(["tm-badge", `tm-badge--${fe(e.category).tone}`]) }, w(fe(e.category).label), 3),
							e.disabled && e.reason_code ? (r(), A("span", Nn, w(de(e)), 1)) : f("", !0)
						]))), 128))]))), 128))])) : f("", !0)
					])) : f("", !0)
				])) : f("", !0),
				M.value ? (r(), A("div", Pn, [v("div", Fn, w(M.value), 1), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: Q
				}, "重试")])) : f("", !0),
				v("div", In, [v("button", {
					type: "button",
					class: "tm-link-btn",
					disabled: !Y.value.length,
					onClick: ue
				}, w(ee.value ? "取消勾选本页可选" : `全选本页可选 (${Y.value.length})`), 9, Ln), v("span", Rn, " 共 " + w(D.value) + " 条候选 · 第 " + w(T.value) + " / " + w(J.value) + " 页 ", 1)]),
				v("div", {
					class: "tm-candidate-list",
					"aria-busy": O.value
				}, [O.value && !P.value.length ? (r(), A("div", Bn, " 正在加载候选账号… ")) : P.value.length ? f("", !0) : (r(), A("div", Vn, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (r(!0), A(h, null, s(P.value, (e) => (r(), A("label", {
					key: e.account.id,
					class: g(["tm-candidate-row", { "is-disabled": e.disabled }])
				}, [v("div", Hn, [v("input", {
					type: "checkbox",
					checked: q.value.has(e.account.id),
					disabled: e.disabled,
					onChange: (t) => le(e.account.id, e.account.email, !e.disabled)
				}, null, 40, Un), v("div", Wn, [v("div", Gn, [
					v("span", null, w(e.account.email), 1),
					v("span", Kn, "#" + w(e.account.id), 1),
					e.account.archived ? (r(), A("span", qn, "已归档")) : f("", !0),
					e.has_access_token ? (r(), A("span", Jn, "Token")) : f("", !0),
					e.has_password ? (r(), A("span", Yn, "密码")) : f("", !0),
					e.totp_enabled ? (r(), A("span", Xn, "2FA")) : f("", !0),
					e.email_status === "invalid" ? (r(), A("span", Zn, "邮箱失效")) : f("", !0)
				]), e.disabled || e.other_teams.length ? (r(), A("div", Qn, w(de(e)), 1)) : f("", !0)])]), v("div", $n, [e.category === "another_team" && e.other_teams.length ? (r(), A("span", er, w(e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : f("", !0), v("span", { class: g(["tm-badge", `tm-badge--${fe(e.category).tone}`]) }, w(fe(e.category).label), 3)])], 2))), 128))], 8, zn),
				J.value > 1 ? (r(), A("div", tr, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: T.value <= 1 || O.value,
						onClick: n[8] ||= (e) => me(T.value - 1)
					}, " 上一页 ", 8, nr),
					v("span", rr, w(T.value) + " / " + w(J.value), 1),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: T.value >= J.value || O.value,
						onClick: n[9] ||= (e) => me(T.value + 1)
					}, " 下一页 ", 8, ir)
				])) : f("", !0)
			]),
			v("div", ar, [v("div", or, [v("strong", sr, "已选 " + w(F.value.length) + " 个候选账号", 1), v("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !F.value.length,
				onClick: ne
			}, " 清空已选 ", 8, cr)]), v("div", lr, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: _e
			}, "取消"), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !F.value.length,
				onClick: ge
			}, " 下一步：本地预览与席位核对 ", 8, ur)])])
		], 40, nn));
	}
});
// src/features/teams/useTeamPolling.ts
function pr() {
	return typeof document < "u" && !!document.hidden;
}
function mr(e) {
	let t = Math.max(500, e.intervalMs ?? 3e3), n = k(!1), r, i = !1, o = !1, s = 0, c;
	function u() {
		r !== void 0 && (clearTimeout(r), r = void 0), n.value = !1;
	}
	function d() {
		return !o && e.visible() && !pr() && e.shouldPoll();
	}
	function f(e) {
		u(), d() && e === s && (n.value = !0, r = setTimeout(() => {
			r = void 0, !d() || e !== s ? n.value = !1 : p(e);
		}, t));
	}
	async function p(t) {
		if (d() && t === s) {
			if (i) c = t;
			else {
				i = !0, n.value = !0;
				try {
					await e.onPoll();
				} finally {
					i = !1;
					let e = c;
					c = void 0, e !== void 0 && e === s && d() ? p(e) : !o && t === s && d() ? f(t) : n.value = !1;
				}
			}
		}
	}
	async function m() {
		u(), s += 1, await p(s);
	}
	function h() {
		c = void 0, s += 1, u();
	}
	function g(e) {
		d() ? e ? m() : r === void 0 && !i && f(s) : h();
	}
	function _() {
		pr() ? h() : g(!0);
	}
	return typeof document < "u" && document.addEventListener("visibilitychange", _), a([() => e.visible(), () => e.shouldPoll()], ([e, t], n) => {
		g(n?.[0] === !1 && e === !0 && t);
	}, { immediate: !0 }), l(() => {
		o = !0, h(), typeof document < "u" && document.removeEventListener("visibilitychange", _);
	}), {
		isPolling: n,
		triggerNow: m,
		stop: h
	};
}
// src/features/teams/teamInvitationFilters.ts
var hr = [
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
], gr = [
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
], _r = Object.entries(xe).map(([e, t]) => ({
	value: e,
	label: t
})), vr = Object.entries(Te).map(([e, t]) => ({
	value: e,
	label: t
}));
function yr(e) {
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
		label: `邀请状态：${be(e.invitation_state)}`,
		removeLabel: "清除邀请状态筛选"
	}), e.membership_state && t.push({
		key: "membership_state",
		label: `成员状态：${_e(e.membership_state)}`,
		removeLabel: "清除成员状态筛选"
	}), e.execution_status && t.push({
		key: "execution_status",
		label: `执行状态：${Ce(e.execution_status)}`,
		removeLabel: "清除执行状态筛选"
	}), e.stage && t.push({
		key: "stage",
		label: `阶段：${Ee(e.stage)}`,
		removeLabel: "清除阶段筛选"
	}), t;
}
// src/features/teams/useTeamInvitationSelection.ts
function br(e) {
	let t = k(/* @__PURE__ */ new Set()), n = k(/* @__PURE__ */ new Set()), r = C(() => e.value.length > 0 && e.value.every((e) => t.value.has(e.id))), i = C(() => !r.value && e.value.some((e) => t.value.has(e.id))), a = C(() => t.value.size ? n.value.size === 0 : e.value.some((e) => !Me(e))), o = C(() => {
		let r = t.value.size, i = n.value.size;
		return r && i ? i === r ? "批量重试发送" : "批量重试处理" : !r && e.value.length && e.value.every(Me) ? "批量重试发送" : "批量重跑";
	});
	function s(r) {
		let i = new Set(t.value), a = new Set(n.value);
		for (let t of e.value) r ? (i.add(t.id), Me(t) && a.add(t.id)) : (i.delete(t.id), a.delete(t.id));
		t.value = i, n.value = a;
	}
	function c(e, r) {
		let i = new Set(t.value), a = new Set(n.value);
		r ? (i.add(e.id), Me(e) && a.add(e.id)) : (i.delete(e.id), a.delete(e.id)), t.value = i, n.value = a;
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
function xr(t, n) {
	let r = e({
		page: 1,
		page_size: 20,
		q: "",
		invitation_state: "",
		membership_state: "",
		execution_status: "",
		stage: "",
		join_request_id: t.joinRequestId || ""
	}), i = k(""), o = k(!1), s = k(!1), c = k(""), l = k([]), u = k(0), d = k({}), f = k(t.joinRequestId || ""), p = k(!!t.joinRequestId), m = k(/* @__PURE__ */ new Set()), h = br(l), { clearSelection: g } = h, _ = C(() => yr(r)), v, y = null, x = 0, S = 0;
	function w() {
		let e = t.teamId, n = S;
		return {
			teamId: e,
			current: () => n === S && e === t.teamId
		};
	}
	let T = C(() => _.value.length > 0);
	function E(e) {
		e === "q" ? (clearTimeout(v), i.value = "", r.q = "") : e === "join_request_id" ? (r.join_request_id = "", n.clearJoinRequest()) : e === "invitation_state" ? r.invitation_state = "" : e === "membership_state" ? r.membership_state = "" : e === "execution_status" ? r.execution_status = "" : e === "stage" && (r.stage = ""), r.page = 1, P();
	}
	function D() {
		clearTimeout(v), i.value = "", r.q = "", r.invitation_state = "", r.membership_state = "", r.execution_status = "", r.stage = "", r.join_request_id && (r.join_request_id = "", n.clearJoinRequest()), r.page = 1, P();
	}
	function O() {
		clearTimeout(v), i.value = "", r.q !== "" && (r.q = "", r.page = 1, P());
	}
	function A(e, t) {
		r[e] = t, r.page = 1, P();
	}
	function j(e, t) {
		r[e] = t, r.page = 1, P();
	}
	function M(e) {
		r.page = e, P();
	}
	function N(e) {
		r.page_size = e, r.page = 1, P();
	}
	async function P(e = {}) {
		if (!t.visible || !t.teamId) return;
		y?.abort();
		let n = new AbortController();
		y = n;
		let i = ++x, a = t.teamId;
		e.silent || (o.value = !0), c.value = "";
		let s = {
			page: r.page,
			page_size: r.page_size,
			include_facets: String(e.includeFacets ?? 1),
			...r.q ? { q: r.q } : {},
			...r.invitation_state ? { invitation_state: r.invitation_state } : {},
			...r.membership_state ? { membership_state: r.membership_state } : {},
			...r.execution_status ? { execution_status: r.execution_status } : {},
			...r.stage ? { stage: r.stage } : {},
			...r.join_request_id ? { join_request_id: r.join_request_id } : {}
		};
		try {
			let e = await t.api.listInvitations(a, s, n.signal);
			if (n.signal.aborted || i !== x || t.teamId !== a) return;
			if (l.value = e.items, u.value = e.total, f.value) {
				let e = await t.api.getJoinRequest(a, f.value, {
					page: 1,
					page_size: 1
				}, n.signal);
				if (n.signal.aborted || i !== x) return;
				p.value = ["preparing", ...Se].includes(e.request.status);
			}
			e.facets && Object.keys(e.facets).length > 0 && (d.value = e.facets);
		} catch (t) {
			if (n.signal.aborted || i !== x) return;
			let r = t instanceof Error ? t.message : "加载邀请与入组记录失败";
			e.silent || (c.value = r);
		} finally {
			y === n && (y = null), i === x && (o.value = !1);
		}
	}
	function F() {
		r.q = i.value.trim(), r.page = 1, P();
	}
	function I() {
		r.invitation_state = "", r.membership_state = "", r.page = 1, n.closeFilters(), P();
	}
	function L() {
		r.execution_status = "", r.stage = "", r.page = 1, n.closeFilters(), P();
	}
	return mr({
		visible: () => t.visible,
		shouldPoll: () => p.value || l.value.some((e) => Se.has(e.latest_execution.status)),
		onPoll: async () => {
			await P({
				silent: !0,
				includeFacets: 0
			}), n.refreshTeam();
		},
		intervalMs: 3e3
	}), a(i, (e) => {
		clearTimeout(v);
		let t = e.trim();
		t !== r.q && (v = setTimeout(() => {
			r.q = t, r.page = 1, P();
		}, 250));
	}), a(() => t.joinRequestId, (e) => {
		let t = e || "";
		t !== r.join_request_id && (r.join_request_id = t, f.value = t, p.value = !!t, r.page = 1, P());
	}), a(() => t.teamId, () => {
		S += 1, m.value = /* @__PURE__ */ new Set(), s.value = !1, r.page = 1, g(), f.value = t.joinRequestId || "", p.value = !!f.value, l.value = [], u.value = 0, d.value = {}, P();
	}, { immediate: !0 }), a(() => t.visible, (e) => {
		e ? P() : (y?.abort(), y = null, x += 1, o.value = !1);
	}), b(() => {
		S += 1, clearTimeout(v), y?.abort();
	}), {
		query: r,
		searchDraft: i,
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
		isFiltered: T,
		operationScope: w,
		fetchInvitations: P,
		removeFilter: E,
		clearAllFilters: D,
		clearSearch: O,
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
function Sr(e, t, n) {
	let { actingIds: r, bulkBusy: i, trackedRequestId: a, requestActive: o, selectedIds: s, selectedInviteOnlyIds: c, bulkRetryLabel: l, operationScope: u, clearSelection: d, fetchInvitations: f } = t;
	async function p(t) {
		if (Me(t)) return;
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
			a.value = r.id, o.value = !0, e.callbacks.notify(r.reused ? `已复用当前活跃执行（${t.email_snapshot}）` : Me(t) ? `已受理重新发送邀请（${t.email_snapshot}），由对方自行接受` : `已创建重跑任务（${t.email_snapshot}）`), await f({
				silent: !0,
				includeFacets: 0
			}), i.current() && n();
		} catch (n) {
			if (!i.current()) return;
			e.callbacks.notify(n instanceof Error ? n.message : Me(t) ? "重试发送提交失败" : "重跑提交失败");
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
var Cr = { scope: "col" }, wr = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, Tr = [
	"checked",
	"indeterminate",
	"disabled"
], Er = { scope: "col" }, Dr = { style: {
	display: "grid",
	gap: "10px"
} }, Or = { class: "tm-field" }, kr = ["value"], Ar = ["value"], jr = { class: "tm-field" }, Mr = ["value"], Nr = ["value"], Pr = { class: "list-filter-actions" }, Fr = { scope: "col" }, Ir = { style: {
	display: "grid",
	gap: "10px"
} }, Lr = { class: "tm-field" }, Rr = ["value"], zr = ["value"], Br = { class: "tm-field" }, Vr = ["value"], Hr = ["value"], Ur = { class: "list-filter-actions" }, Wr = { scope: "col" }, Gr = { scope: "col" }, Kr = /* @__PURE__ */ n({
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
			v("th", Cr, [v("span", wr, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页邀请记录",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.empty,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, Tr), n[21] ||= v("span", null, "目标账号", -1)]), u(J, {
				label: "目标账号",
				onStart: n[1] ||= (e) => a("resize", 0, e),
				onNudge: n[2] ||= (e) => a("nudge", 0, e)
			})]),
			v("th", Er, [u(H, {
				label: "业务事实",
				active: !!(e.query.invitation_state || e.query.membership_state),
				summary: [e.query.invitation_state ? S(be)(e.query.invitation_state) : "", e.query.membership_state ? S(_e)(e.query.membership_state) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "business",
				"onUpdate:open": n[7] ||= (e) => a("filter", e ? "business" : null)
			}, {
				default: i(() => [v("div", Dr, [
					v("label", Or, [n[23] ||= v("span", { class: "tm-field__label" }, "邀请状态", -1), v("select", {
						value: e.query.invitation_state,
						"aria-label": "筛选邀请状态",
						onChange: n[3] ||= (e) => a("business", "invitation_state", e.target.value)
					}, [n[22] ||= v("option", { value: "" }, "全部邀请状态", -1), (r(!0), A(h, null, s(S(hr), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("invitation_state", e.value) === null ? "" : ` (${o("invitation_state", e.value)})`), 9, Ar))), 128))], 40, kr)]),
					v("label", jr, [n[25] ||= v("span", { class: "tm-field__label" }, "成员状态", -1), v("select", {
						value: e.query.membership_state,
						"aria-label": "筛选成员状态",
						onChange: n[4] ||= (e) => a("business", "membership_state", e.target.value)
					}, [n[24] ||= v("option", { value: "" }, "全部成员状态", -1), (r(!0), A(h, null, s(S(gr), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("membership_state", e.value) === null ? "" : ` (${o("membership_state", e.value)})`), 9, Nr))), 128))], 40, Mr)]),
					v("div", Pr, [v("button", {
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
			]), u(J, {
				label: "业务事实",
				onStart: n[8] ||= (e) => a("resize", 1, e),
				onNudge: n[9] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", Fr, [u(H, {
				label: "执行与阶段",
				active: !!(e.query.execution_status || e.query.stage),
				summary: [e.query.execution_status ? S(Ce)(e.query.execution_status) : "", e.query.stage ? S(Ee)(e.query.stage) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "execution",
				"onUpdate:open": n[14] ||= (e) => a("filter", e ? "execution" : null)
			}, {
				default: i(() => [v("div", Ir, [
					v("label", Lr, [n[27] ||= v("span", { class: "tm-field__label" }, "执行状态", -1), v("select", {
						value: e.query.execution_status,
						"aria-label": "筛选执行状态",
						onChange: n[10] ||= (e) => a("execution", "execution_status", e.target.value)
					}, [n[26] ||= v("option", { value: "" }, "全部执行状态", -1), (r(!0), A(h, null, s(S(_r), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("execution_status", e.value) === null ? "" : ` (${o("execution_status", e.value)})`), 9, zr))), 128))], 40, Rr)]),
					v("label", Br, [n[29] ||= v("span", { class: "tm-field__label" }, "当前阶段", -1), v("select", {
						value: e.query.stage,
						"aria-label": "筛选当前阶段",
						onChange: n[11] ||= (e) => a("execution", "stage", e.target.value)
					}, [n[28] ||= v("option", { value: "" }, "全部阶段", -1), (r(!0), A(h, null, s(S(vr), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("stage", e.value) === null ? "" : ` (${o("stage", e.value)})`), 9, Hr))), 128))], 40, Vr)]),
					v("div", Ur, [v("button", {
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
			]), u(J, {
				label: "执行与阶段",
				onStart: n[15] ||= (e) => a("resize", 2, e),
				onNudge: n[16] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", Wr, [n[30] ||= j(" 结果摘要 ", -1), u(J, {
				label: "结果摘要",
				onStart: n[17] ||= (e) => a("resize", 3, e),
				onNudge: n[18] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", Gr, [n[31] ||= j(" 时间 ", -1), u(J, {
				label: "时间",
				onStart: n[19] ||= (e) => a("resize", 4, e),
				onNudge: n[20] ||= (e) => a("nudge", 4, e)
			})]),
			n[32] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), qr = { "data-label": "目标账号" }, Jr = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Yr = ["aria-label", "checked"], Xr = { class: "tm-cell-stack" }, Zr = { class: "tm-cell-primary" }, Qr = ["title"], $r = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, ei = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, ti = { "data-label": "业务事实" }, ni = { class: "tm-cell-stack" }, ri = { class: "tm-cell-primary" }, ii = { class: "tm-cell-sub" }, ai = { "data-label": "执行与阶段" }, oi = { class: "tm-cell-stack" }, si = { class: "tm-cell-primary" }, ci = {
	key: 0,
	class: "tm-badge__dot"
}, li = ["title"], ui = { "data-label": "结果摘要" }, di = { key: 0 }, fi = { class: "tm-mono" }, pi = { "data-label": "时间" }, mi = { class: "tm-cell-stack" }, hi = { class: "tm-cell-sub" }, gi = { class: "tm-cell-sub" }, _i = { "data-label": "操作" }, vi = { class: "tm-row-actions" }, yi = ["disabled"], bi = ["disabled"], xi = {
	key: 3,
	class: "tm-cell-sub"
}, Si = /* @__PURE__ */ n({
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
			v("td", qr, [v("div", Jr, [v("input", {
				type: "checkbox",
				style: { "margin-top": "3px" },
				"aria-label": `选择邀请记录 ${e.row.email_snapshot}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.row, t.target.checked)
			}, null, 40, Yr), v("div", Xr, [v("div", Zr, [v("span", { title: e.row.email_snapshot || void 0 }, w(e.row.email_snapshot || e.row.account?.email || "未返回"), 9, Qr)]), v("div", $r, [e.row.account?.id ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn tm-tabular",
				onClick: o[1] ||= (t) => n("account", e.row.account.id)
			}, " #" + w(e.row.account?.id), 1)) : (r(), A(h, { key: 1 }, [o[5] ||= v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), o[6] ||= v("span", null, "非本系统管理", -1)], 64)), e.row.account?.archived ? (r(), A("span", ei, "已归档")) : f("", !0)])])])]),
			v("td", ti, [v("div", ni, [v("div", ri, [v("span", { class: g(["tm-badge", a(S(je)(e.row).tone)]) }, w(S(je)(e.row).primary), 3)]), v("div", ii, w(S(je)(e.row).secondary), 1)])]),
			v("td", ai, [v("div", oi, [v("div", si, [v("span", { class: g(["tm-badge", a(S(Ne)(e.row).tone)]) }, [S(Se).has(e.row.latest_execution.status) ? (r(), A("span", ci)) : f("", !0), j(" " + w(S(Ne)(e.row).primary), 1)], 2)]), v("div", {
				class: "tm-cell-sub",
				title: S(Ne)(e.row).secondary
			}, w(S(Ne)(e.row).secondary), 9, li)])]),
			v("td", ui, [u(Y, {
				label: S(Pe)(e.row).label,
				secondary: S(Pe)(e.row).secondary,
				tone: S(Pe)(e.row).tone,
				title: S(Pe)(e.row).detail || S(Pe)(e.row).label
			}, M({ _: 2 }, [S(Pe)(e.row).detail ? {
				name: "details",
				fn: i(() => [e.row.latest_execution.error_info?.code ? (r(), A("p", di, [o[7] ||= j(" 原因码：", -1), v("span", fi, w(e.row.latest_execution.error_info?.code), 1)])) : f("", !0), v("p", null, w(S(Pe)(e.row).detail), 1)]),
				key: "0"
			} : void 0]), 1032, [
				"label",
				"secondary",
				"tone",
				"title"
			])]),
			v("td", pi, [v("div", mi, [v("div", hi, " 核验于：" + w(e.row.last_verified_at ? e.formatDateTime(e.row.last_verified_at) : "—"), 1), v("div", gi, " 更新于：" + w(e.formatDateTime(e.row.updated_at)), 1)])]),
			v("td", _i, [v("div", vi, [
				e.row.actions.continue.enabled && !S(Me)(e.row) ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					disabled: e.acting,
					onClick: o[2] ||= (t) => n("continue", e.row)
				}, " 继续加入 ", 8, yi)) : f("", !0),
				e.row.actions.retry.enabled ? (r(), A("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.acting,
					onClick: o[3] ||= (t) => n("retry", e.row)
				}, w(S(Me)(e.row) ? "重试发送" : "重跑"), 9, bi)) : f("", !0),
				e.row.actions.view_task.enabled && e.row.latest_execution.task_id ? (r(), A("button", {
					key: 2,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--ghost",
					onClick: o[4] ||= (t) => n("task", e.row.latest_execution.task_id, e.row.latest_execution.run_id)
				}, " 查看任务 ")) : f("", !0),
				(!e.row.actions.continue.enabled || S(Me)(e.row)) && !e.row.actions.retry.enabled && !(e.row.actions.view_task.enabled && e.row.latest_execution.task_id) ? (r(), A("span", xi, " — ")) : f("", !0)
			])])
		], 2));
	}
}), Ci = ["aria-busy"], wi = /* @__PURE__ */ n({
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = q({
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
			u(Kr, {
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
			v("tbody", null, [(r(!0), A(h, null, s(e.items, (t) => (r(), _(Si, {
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
			]))), 128)), e.items.length ? f("", !0) : (r(), _(K, {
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
		], 4)], 8, Ci));
	}
}), Ti = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, Ei = { class: "ui-list-count" }, Di = { key: 0 }, Oi = { class: "tm-search-box" }, ki = ["disabled"], Ai = ["disabled"], ji = ["disabled"], Mi = {
	key: 0,
	class: "ui-list-bulkbar"
}, Ni = { class: "ui-list-bulkbar__count" }, Pi = /* @__PURE__ */ n({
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
		let a = e, s = n, c = k(null), l = () => s("refresh-team"), p = xr(a, {
			clearJoinRequest: () => s("clear-join-request"),
			refreshTeam: l,
			closeFilters: () => {
				c.value = null;
			}
		}), { query: h, searchDraft: g, loading: _, bulkBusy: y, error: b, items: C, total: T, facets: D, selectedIds: O, actingIds: M, pageSelected: N, pageIndeterminate: P, showBulkContinue: F, bulkRetryLabel: I, activeFilterChips: L, isFiltered: R, toggleSelectAllPage: z, toggleSelectRow: B, clearSelection: V, fetchInvitations: H, removeFilter: K, clearAllFilters: q, clearSearch: J, applyBusinessFilter: Y, applyExecutionFilter: ee, handlePageChange: te, handleSizeChange: X, submitSearch: ne, clearBusinessFilters: Z, clearExecutionFilters: re } = p, { handleContinueRow: Q, handleRetryRow: ie, handleBulkContinue: $, handleBulkRetry: ae } = Sr(a, p, l);
		return t({ refresh: () => H() }), (t, n) => (r(), A("section", Ti, [
			u(G, { filtered: S(R) }, {
				actions: i(() => [
					S(F) ? (r(), A("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !S(O).size || S(y),
						onClick: n[3] ||= (e) => void S($)()
					}, w(S(y) ? "处理中…" : "批量继续加入"), 9, ki)) : f("", !0),
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !S(O).size || S(y),
						onClick: n[4] ||= (e) => void S(ae)()
					}, w(S(I)), 9, Ai),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(_),
						onClick: n[5] ||= (e) => void S(H)()
					}, w(S(_) ? "刷新中…" : "刷新"), 9, ji)
				]),
				default: i(() => [
					v("span", Ei, [j(" 共 " + w(S(T).toLocaleString()) + " 条邀请记录 ", 1), S(O).size ? (r(), A("small", Di, "已选 " + w(S(O).size) + " 项", 1)) : f("", !0)]),
					v("div", Oi, [
						n[13] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						o(v("input", {
							"onUpdate:modelValue": n[0] ||= (e) => d(g) ? g.value = e : null,
							type: "search",
							"aria-label": "搜索邀请记录",
							placeholder: "搜索邮箱 / 本地账号 ID",
							onKeydown: n[1] ||= m(x((...e) => S(ne) && S(ne)(...e), ["prevent"]), ["enter"])
						}, null, 544), [[E, S(g)]]),
						S(g) ? (r(), A("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[2] ||= (...e) => S(J) && S(J)(...e)
						}, " × ")) : f("", !0)
					]),
					u(U, {
						items: S(L),
						onRemove: S(K)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(O).size ? (r(), A("div", Mi, [v("span", Ni, "已跨页选中 " + w(S(O).size) + " 条邀请记录", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[6] ||= (...e) => S(V) && S(V)(...e)
			}, " 清空选择 ")])) : f("", !0),
			u(wi, {
				items: S(C),
				query: S(h),
				facets: S(D),
				"selected-ids": S(O),
				"acting-ids": S(M),
				loading: S(_),
				error: S(b),
				"is-filtered": S(R),
				visible: e.visible,
				"open-filter": c.value,
				"page-selected": S(N),
				"page-indeterminate": S(P),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: S(z),
				onSelect: S(B),
				onFilter: n[7] ||= (e) => c.value = e,
				onBusiness: S(Y),
				onExecution: S(ee),
				onClearBusiness: S(Z),
				onClearExecution: S(re),
				onClearFilters: S(q),
				onRefresh: n[8] ||= (e) => void S(H)(),
				onContinue: n[9] ||= (e) => void S(Q)(e),
				onRetry: n[10] ||= (e) => void S(ie)(e),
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
			u(W, {
				page: S(h).page,
				size: S(h).page_size,
				total: S(T),
				busy: S(_),
				label: "邀请记录分页",
				"onUpdate:page": S(te),
				"onUpdate:size": S(X)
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
}), Fi = ["aria-busy"], Ii = { class: "tm-dialog__head" }, Li = {
	id: "teamMemberRolesDialogTitle",
	class: "tm-dialog__title"
}, Ri = {
	key: 0,
	class: "tm-dialog__desc"
}, zi = {
	key: 1,
	class: "tm-dialog__desc"
}, Bi = ["aria-label"], Vi = ["id"], Hi = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Ui = { class: "tm-cell-stack" }, Wi = { class: "tm-cell-sub" }, Gi = {
	key: 0,
	class: "tm-cell-sub"
}, Ki = {
	key: 1,
	class: "tm-field"
}, qi = ["disabled", "aria-describedby"], Ji = ["value", "disabled"], Yi = {
	key: 2,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, Xi = {
	key: 3,
	class: "tm-field__hint"
}, Zi = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Qi = { class: "tm-banner__copy" }, $i = { class: "tm-dialog__foot" }, ea = {
	key: 0,
	class: "tm-field__hint"
}, ta = {
	key: 1,
	class: "tm-field__hint"
}, na = { class: "tm-dialog__foot-right" }, ra = ["form", "disabled"], ia = /* @__PURE__ */ n({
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
		], E = C(() => !!n.managerAccountId && n.members.some((e) => e.account?.id === n.managerAccountId)), D = C(() => n.members.length > 0 && n.members.every(Z)), O = C(() => E.value && m.value !== "owner"), j = C(() => n.members.map((e) => ({
			member: e,
			reason: re(e, n.managerAccountId)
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
			v("div", Ii, [v("div", null, [v("h3", Li, w(u.value ? "退出工作区" : "调整成员角色"), 1), u.value ? (r(), A("p", Ri, "已选 " + w(e.members.length) + " 名成员，可退出 " + w(M.value) + " 名，无法退出 " + w(e.members.length - M.value) + " 名。", 1)) : (r(), A("p", zi, "将调整所选 " + w(e.members.length) + " 名成员的工作区角色。", 1))]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": u.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: L
			}, "×", 8, Bi)]),
			v("form", {
				id: d.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: x(z, ["prevent"])
			}, [
				u.value ? (r(), A("div", Hi, [...n[1] ||= [v("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : f("", !0),
				v("div", Ui, [(r(!0), A(h, null, s(j.value, (e) => (r(), A("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [v("span", Wi, w(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + w(S(se)(e.member.role)), 1), u.value && e.reason ? (r(), A("span", Gi, w(e.reason), 1)) : f("", !0)]))), 128))]),
				u.value ? f("", !0) : (r(), A("label", Ki, [n[2] ||= v("span", { class: "tm-field__label" }, "目标角色", -1), o(v("select", {
					"onUpdate:modelValue": n[0] ||= (e) => m.value = e,
					name: "member-role-target",
					disabled: _.value,
					"aria-describedby": E.value ? "teamMemberRolesManagerHint" : void 0
				}, [(r(), A(h, null, s(T, (e) => v("option", {
					key: e,
					value: e,
					disabled: E.value && e !== "owner"
				}, w(S(se)(e)), 9, Ji)), 64))], 8, qi), [[p, m.value]])])),
				!u.value && E.value ? (r(), A("p", Yi, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : f("", !0),
				u.value && M.value !== e.members.length ? (r(), A("p", Xi, "请返回列表调整所选成员后再提交。")) : f("", !0),
				n[3] ||= v("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				y.value ? (r(), A("div", Zi, [v("div", Qi, w(y.value), 1)])) : f("", !0)
			], 40, Vi),
			v("div", $i, [u.value ? (r(), A("span", ea, "所选 " + w(e.members.length) + " 名成员", 1)) : (r(), A("span", ta, w(e.members.length) + " 名成员 → " + w(S(se)(m.value)), 1)), v("div", na, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: L
			}, "取消"), v("button", {
				type: "submit",
				form: d.value,
				class: g(["tm-btn tm-btn--primary", { "tm-btn--danger": u.value }]),
				disabled: N.value
			}, w(_.value ? "提交中…" : u.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${S(se)(m.value)}`), 11, ra)])])
		], 40, Fi));
	}
}), aa = [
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
], oa = [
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
], sa = [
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
], ca = {
	scope: "col",
	class: "ui-col-check"
}, la = [
	"checked",
	"indeterminate",
	"disabled"
], ua = { scope: "col" }, da = { scope: "col" }, fa = { class: "list-filter-options" }, pa = [
	"value",
	"checked",
	"onChange"
], ma = { key: 0 }, ha = { class: "list-filter-actions" }, ga = { scope: "col" }, _a = { class: "list-filter-options" }, va = { class: "list-filter-option" }, ya = ["checked"], ba = [
	"value",
	"checked",
	"onChange"
], xa = { key: 0 }, Sa = { class: "list-filter-actions" }, Ca = { scope: "col" }, wa = { class: "list-filter-options" }, Ta = [
	"value",
	"checked",
	"onChange"
], Ea = { key: 0 }, Da = { class: "list-filter-actions" }, Oa = { scope: "col" }, ka = { scope: "col" }, Aa = /* @__PURE__ */ n({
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
			v("th", ca, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页可调整角色的成员",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.loading || !e.selectableCount,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, la)]),
			v("th", ua, [n[23] ||= j(" 成员 ", -1), u(J, {
				label: "成员",
				onStart: n[1] ||= (e) => a("resize", 1, e),
				onNudge: n[2] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", da, [u(H, {
				label: "本地账号",
				active: e.query.linked !== "all",
				summary: S(sa).find((t) => t.value === e.query.linked)?.label,
				open: e.visible && e.openFilter === "linked",
				"onUpdate:open": n[5] ||= (e) => a("filter", e ? "linked" : null)
			}, {
				default: i(() => [v("fieldset", fa, [n[24] ||= v("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (r(!0), A(h, null, s(S(sa), (t) => (r(), A("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					v("input", {
						type: "radio",
						name: "member-linked",
						value: t.value,
						checked: e.query.linked === t.value,
						onChange: (e) => a("linked", t.value)
					}, null, 40, pa),
					v("span", null, w(t.label), 1),
					o("linked", t.value) === null ? f("", !0) : (r(), A("small", ma, w(o("linked", t.value)), 1))
				]))), 128))]), v("div", ha, [v("button", {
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
			]), u(J, {
				label: "本地账号",
				onStart: n[6] ||= (e) => a("resize", 2, e),
				onNudge: n[7] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", ga, [u(H, {
				label: "角色",
				active: !!e.query.role,
				summary: e.query.role ? S(se)(e.query.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[11] ||= (e) => a("filter", e ? "role" : null)
			}, {
				default: i(() => [v("fieldset", _a, [
					n[26] ||= v("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
					v("label", va, [v("input", {
						type: "radio",
						name: "member-role",
						value: "",
						checked: !e.query.role,
						onChange: n[8] ||= (e) => a("role", "")
					}, null, 40, ya), n[25] ||= v("span", null, "全部角色", -1)]),
					(r(!0), A(h, null, s(S(aa), (t) => (r(), A("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						v("input", {
							type: "radio",
							name: "member-role",
							value: t.value,
							checked: e.query.role === t.value,
							onChange: (e) => a("role", t.value)
						}, null, 40, ba),
						v("span", null, w(t.label), 1),
						o("role", t.value) === null ? f("", !0) : (r(), A("small", xa, w(o("role", t.value)), 1))
					]))), 128))
				]), v("div", Sa, [v("button", {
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
			]), u(J, {
				label: "角色",
				onStart: n[12] ||= (e) => a("resize", 3, e),
				onNudge: n[13] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", Ca, [u(H, {
				label: "成员状态",
				active: e.query.membership_state !== "joined",
				summary: S(oa).find((t) => t.value === e.query.membership_state)?.label,
				open: e.visible && e.openFilter === "membership_state",
				"onUpdate:open": n[16] ||= (e) => a("filter", e ? "membership_state" : null)
			}, {
				default: i(() => [v("fieldset", wa, [n[27] ||= v("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (r(!0), A(h, null, s(S(oa), (t) => (r(), A("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					v("input", {
						type: "radio",
						name: "member-state",
						value: t.value,
						checked: e.query.membership_state === t.value,
						onChange: (e) => a("membership", t.value)
					}, null, 40, Ta),
					v("span", null, w(t.label), 1),
					o("membership_state", t.value) === null ? f("", !0) : (r(), A("small", Ea, w(o("membership_state", t.value)), 1))
				]))), 128))]), v("div", Da, [v("button", {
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
			]), u(J, {
				label: "成员状态",
				onStart: n[17] ||= (e) => a("resize", 4, e),
				onNudge: n[18] ||= (e) => a("nudge", 4, e)
			})]),
			v("th", Oa, [n[28] ||= j(" 加入时间 ", -1), u(J, {
				label: "加入时间",
				onStart: n[19] ||= (e) => a("resize", 5, e),
				onNudge: n[20] ||= (e) => a("nudge", 5, e)
			})]),
			v("th", ka, [n[29] ||= j(" 最近任务 ", -1), u(J, {
				label: "最近任务",
				onStart: n[21] ||= (e) => a("resize", 6, e),
				onNudge: n[22] ||= (e) => a("nudge", 6, e)
			})]),
			n[30] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), ja = ["aria-busy"], Ma = { class: "ui-col-check" }, Na = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], Pa = { "data-label": "成员" }, Fa = { class: "tm-cell-stack" }, Ia = { class: "tm-cell-primary" }, La = ["title"], Ra = { class: "tm-cell-sub" }, za = { "data-label": "本地账号" }, Ba = {
	key: 0,
	class: "tm-cell-stack"
}, Va = { class: "tm-cell-primary" }, Ha = ["onClick"], Ua = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Wa = {
	key: 0,
	class: "tm-cell-sub"
}, Ga = {
	key: 1,
	class: "tm-cell-stack"
}, Ka = { "data-label": "角色" }, qa = { "data-label": "成员状态" }, Ja = { class: "tm-cell-stack" }, Ya = { class: "tm-cell-primary" }, Xa = { class: "tm-cell-sub" }, Za = { "data-label": "加入时间" }, Qa = { class: "ui-time" }, $a = { "data-label": "最近任务" }, eo = ["onClick"], to = {
	key: 1,
	class: "tm-cell-sub"
}, no = { "data-label": "操作" }, ro = { class: "tm-row-actions" }, io = [
	"disabled",
	"title",
	"onClick"
], ao = [
	"disabled",
	"title",
	"onClick"
], oo = ["onClick"], so = ["onClick"], co = {
	key: 2,
	class: "tm-cell-sub"
}, lo = /* @__PURE__ */ n({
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = q({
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
			u(Aa, {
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
				v("td", Ma, [v("input", {
					type: "checkbox",
					"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
					checked: e.selectedIds.has(t.id),
					disabled: e.loading || !S(Z)(t),
					title: S(Z)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
					onChange: (e) => n("select", t, e.target.checked)
				}, null, 40, Na)]),
				v("td", Pa, [v("div", Fa, [v("div", Ia, [v("span", { title: t.email || void 0 }, w(t.email || "未返回"), 9, La)]), v("div", Ra, w(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
				v("td", za, [t.account ? (r(), A("div", Ba, [v("div", Va, [v("button", {
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => n("account", t.account.id)
				}, " #" + w(t.account.id), 9, Ha), t.account.archived ? (r(), A("span", Ua, "已归档")) : f("", !0)]), t.account.email && t.account.email !== t.email ? (r(), A("div", Wa, w(t.account.email), 1)) : f("", !0)])) : (r(), A("div", Ga, [...p[7] ||= [v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), v("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
				v("td", Ka, [v("span", { class: g(["tm-badge", d(S(ce)(t.role))]) }, w(S(se)(t.role)), 3)]),
				v("td", qa, [v("div", Ja, [v("div", Ya, [v("span", { class: g(["tm-badge", d(S(ve)(t.membership_state))]) }, w(S(_e)(t.membership_state)), 3)]), v("div", Xa, w(t.last_verified_at ? `核验 ${e.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
				v("td", Za, [v("span", Qa, w(t.joined_at ? e.formatDateTime(t.joined_at) : "未返回"), 1)]),
				v("td", $a, [t.latest_task?.task_id ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => n("task", t.latest_task.task_id, t.latest_task?.run_id)
				}, " 任务 #" + w(t.latest_task?.task_id), 9, eo)) : (r(), A("span", to, "—"))]),
				v("td", no, [v("div", ro, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: e.loading || !S(Z)(t),
						title: S(Z)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
						onClick: (e) => n("roles", [t])
					}, " 调整角色 ", 8, io),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!S(re)(t, e.team?.manager_account.id),
						title: S(re)(t, e.team?.manager_account.id) || "使用此成员账号退出工作区",
						onClick: (e) => n("leave", [t])
					}, " 退出工作区 ", 8, ao),
					t.account ? (r(), A("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => n("account", t.account.id)
					}, " 查看本地账号 ", 8, oo)) : f("", !0),
					t.latest_task?.task_id ? (r(), A("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => n("task", t.latest_task.task_id, t.latest_task?.run_id)
					}, " 查看任务 ", 8, so)) : f("", !0),
					S(re)(t, e.team?.manager_account.id) ? (r(), A("span", co, w(S(re)(t, e.team?.manager_account.id)), 1)) : f("", !0)
				])])
			]))), 128)), e.items.length ? f("", !0) : (r(), _(K, {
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
		], 4)], 8, ja));
	}
});
// src/features/teams/useTeamMembersList.ts
function uo(t, n) {
	let r = e({
		page: 1,
		page_size: 20,
		q: "",
		role: "",
		membership_state: "joined",
		linked: "all"
	}), i = k(""), o = k(!1), s = k(""), c = k([]), l = k(0), u = k({}), d = k(/* @__PURE__ */ new Set()), f = C(() => c.value.filter((e) => d.value.has(e.id))), p = C(() => c.value.filter(Z)), m = C(() => p.value.length > 0 && p.value.every((e) => d.value.has(e.id))), h = C(() => !m.value && f.value.length > 0);
	function g() {
		d.value = /* @__PURE__ */ new Set();
	}
	function _(e) {
		d.value = new Set(e ? p.value.map((e) => e.id) : []);
	}
	function v(e, t) {
		if (!Z(e)) return;
		let n = new Set(d.value);
		t ? n.add(e.id) : n.delete(e.id), d.value = n;
	}
	let y, x = null, S = 0, w = C(() => {
		let e = [];
		if (r.q && e.push({
			key: "q",
			label: `关键词：${r.q}`,
			removeLabel: "清除关键词筛选"
		}), r.linked !== "all") {
			let t = sa.find((e) => e.value === r.linked)?.label ?? r.linked;
			e.push({
				key: "linked",
				label: `本地账号：${t}`,
				removeLabel: "清除本地账号筛选"
			});
		}
		if (r.role && e.push({
			key: "role",
			label: `角色：${se(r.role)}`,
			removeLabel: "清除角色筛选"
		}), r.membership_state !== "joined") {
			let t = oa.find((e) => e.value === r.membership_state)?.label ?? _e(r.membership_state);
			e.push({
				key: "membership_state",
				label: `成员状态：${t}`,
				removeLabel: "恢复默认仅查看已加入"
			});
		}
		return e;
	}), T = C(() => w.value.length > 0);
	function E(e) {
		e === "q" ? (clearTimeout(y), i.value = "", r.q = "") : e === "linked" ? r.linked = "all" : e === "role" ? r.role = "" : e === "membership_state" && (r.membership_state = "joined"), r.page = 1, F();
	}
	function D() {
		clearTimeout(y), i.value = "", r.q = "", r.role = "", r.membership_state = "joined", r.linked = "all", r.page = 1, F();
	}
	function O(e) {
		r.linked = e, r.page = 1, n.closeFilters(), F();
	}
	function A(e) {
		r.role = e, r.page = 1, n.closeFilters(), F();
	}
	function j(e) {
		r.membership_state = e, r.page = 1, n.closeFilters(), F();
	}
	function M() {
		clearTimeout(y), i.value = "", r.q !== "" && (r.q = "", r.page = 1, F());
	}
	function N(e) {
		r.page = e, F();
	}
	function P(e) {
		r.page_size = e, r.page = 1, F();
	}
	async function F(e = {}) {
		if (!t.visible || !t.teamId) return !1;
		x?.abort();
		let n = new AbortController();
		x = n;
		let i = ++S;
		e.silent || (g(), o.value = !0), s.value = "";
		let a = {
			page: r.page,
			page_size: r.page_size,
			include_facets: String(e.includeFacets ?? 1),
			...r.q ? { q: r.q } : {},
			...r.role ? { role: r.role } : {},
			membership_state: r.membership_state || "joined",
			linked: r.linked
		};
		try {
			let e = await t.api.listMembers(t.teamId, a, n.signal);
			return i === S && (c.value = e.items, d.value = new Set(e.items.filter((e) => Z(e) && d.value.has(e.id)).map((e) => e.id)), l.value = e.total, e.facets && Object.keys(e.facets).length > 0 && (u.value = e.facets), !0);
		} catch (t) {
			if (n.signal.aborted || i !== S) return !1;
			let r = t instanceof Error ? t.message : "加载工作区成员失败";
			return e.silent || (s.value = r), !1;
		} finally {
			x === n && (x = null), i === S && (o.value = !1);
		}
	}
	a(i, (e) => {
		clearTimeout(y);
		let t = e.trim();
		t !== r.q && (y = setTimeout(() => {
			r.q = t, r.page = 1, n.closeRoleModal(), g(), F();
		}, 250));
	}), a(() => t.teamId, () => {
		r.page = 1, n.closeRoleModal(), n.resetRoleTargets(), g(), c.value = [], l.value = 0, u.value = {}, F();
	}, { immediate: !0 }), a(() => t.visible, (e) => {
		e ? F() : (x?.abort(), x = null, S += 1, o.value = !1, n.closeRoleModal());
	}), b(() => {
		clearTimeout(y), x?.abort();
	});
	function I() {
		r.q = i.value.trim(), r.page = 1, F();
	}
	return {
		query: r,
		searchDraft: i,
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
		activeFilterChips: w,
		isFiltered: T,
		clearSelection: g,
		toggleSelectAllPage: _,
		toggleSelectRow: v,
		removeFilter: E,
		clearAllFilters: D,
		applyLinked: O,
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
var fo = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, po = { class: "ui-list-count" }, mo = { class: "tm-search-box" }, ho = ["disabled"], go = ["disabled"], _o = ["disabled"], vo = {
	key: 0,
	class: "ui-list-bulkbar"
}, yo = { class: "ui-list-bulkbar__count" }, bo = /* @__PURE__ */ n({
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
		let a = e, s = n, c = k(null), l = k([]), p = k(!1), h = k("roles"), { query: g, searchDraft: _, loading: y, error: b, items: C, total: T, facets: D, selectedIds: O, selectedMembers: j, selectableMembers: M, pageSelected: N, pageIndeterminate: P, activeFilterChips: F, isFiltered: I, clearSelection: L, toggleSelectAllPage: R, toggleSelectRow: z, removeFilter: B, clearAllFilters: V, applyLinked: H, applyRole: K, applyMembershipState: q, clearSearch: J, handlePageChange: Y, handleSizeChange: ee, fetchMembers: te, submitSearch: X } = uo(a, {
			closeFilters: () => {
				c.value = null;
			},
			closeRoleModal: () => {
				p.value = !1;
			},
			resetRoleTargets: () => {
				l.value = [];
			}
		});
		function ne(e) {
			h.value = "roles", l.value = e.filter(Z), p.value = l.value.length > 0;
		}
		function re(e) {
			h.value = "leave", l.value = [...e], p.value = l.value.length > 0;
		}
		function Q(e) {
			L(), h.value === "leave" ? (a.callbacks.notify(`已受理 ${l.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), s("member-leave-accepted", e)) : (a.callbacks.notify(`已受理 ${l.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), s("role-change-accepted", e));
		}
		return t({ refresh: (e) => te(e) }), (t, n) => (r(), A("section", fo, [
			u(G, { filtered: S(I) }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: S(y) || !S(j).length,
						onClick: n[3] ||= (e) => ne(S(j))
					}, " 批量调整角色 ", 8, ho),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: S(y) || !S(j).length,
						onClick: n[4] ||= (e) => re(S(j))
					}, " 批量退出工作区 ", 8, go),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(y),
						onClick: n[5] ||= (e) => void S(te)()
					}, w(S(y) ? "刷新中…" : "刷新"), 9, _o)
				]),
				default: i(() => [
					v("span", po, "共 " + w(S(T).toLocaleString()) + " 名成员", 1),
					v("div", mo, [
						n[12] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						o(v("input", {
							"onUpdate:modelValue": n[0] ||= (e) => d(_) ? _.value = e : null,
							type: "search",
							"aria-label": "搜索工作区成员",
							placeholder: "搜索邮箱 / 显示名 / 本地 ID",
							onKeydown: n[1] ||= m(x((...e) => S(X) && S(X)(...e), ["prevent"]), ["enter"])
						}, null, 544), [[E, S(_)]]),
						S(_) ? (r(), A("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[2] ||= (...e) => S(J) && S(J)(...e)
						}, " × ")) : f("", !0)
					]),
					u(U, {
						items: S(F),
						onRemove: S(B)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(j).length ? (r(), A("div", vo, [v("span", yo, "当前页已选 " + w(S(j).length) + " 名成员，翻页或筛选后清空", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[6] ||= (...e) => S(L) && S(L)(...e)
			}, "清空选择")])) : f("", !0),
			u(lo, {
				items: S(C),
				team: e.team,
				query: S(g),
				facets: S(D),
				"selected-ids": S(O),
				visible: e.visible,
				"open-filter": c.value,
				loading: S(y),
				error: S(b),
				"is-filtered": S(I),
				"selectable-count": S(M).length,
				"page-selected": S(N),
				"page-indeterminate": S(P),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: S(R),
				onSelect: S(z),
				onLinked: S(H),
				onRole: S(K),
				onMembership: S(q),
				onFilter: n[7] ||= (e) => c.value = e,
				onRoles: ne,
				onLeave: re,
				onAccount: n[8] ||= (t) => e.callbacks.openAccountDetail(t),
				onTask: n[9] ||= (t, n) => e.callbacks.openTask(t, n),
				onRefresh: n[10] ||= (e) => void S(te)(),
				onClearFilters: S(V)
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
			u(W, {
				page: S(g).page,
				size: S(g).page_size,
				total: S(T),
				busy: S(y),
				label: "成员列表分页",
				"onUpdate:page": S(Y),
				"onUpdate:size": S(ee)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			]),
			u(ia, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				members: l.value,
				open: p.value,
				visible: e.visible,
				action: h.value,
				onClose: n[11] ||= (e) => p.value = !1,
				onAccepted: Q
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
}), xo = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, So = ["disabled"], Co = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, wo = { class: "tm-banner__copy" }, To = { class: "tm-row-actions" }, Eo = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Do = { class: "tm-banner__copy" }, Oo = { key: 0 }, ko = { key: 1 }, Ao = { class: "tm-row-actions" }, jo = ["aria-label"], Mo = ["disabled"], No = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Po = { class: "tm-banner__copy" }, Fo = { class: "tm-row-actions" }, Io = ["disabled"], Lo = {
	key: 3,
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, Ro = { class: "tm-hero-top" }, zo = { class: "tm-hero-title-group" }, Bo = { class: "tm-hero-heading" }, Vo = { class: "tm-hero-name-row" }, Ho = {
	key: 0,
	class: "tm-cell-sub"
}, Uo = { class: "tm-hero-meta-row" }, Wo = {
	key: 0,
	class: "tm-availability-reason"
}, Go = { class: "tm-hero-meta-row" }, Ko = { class: "tm-mono" }, qo = { key: 1 }, Jo = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Yo = { class: "tm-hero-actions" }, Xo = ["disabled", "title"], Zo = ["disabled", "title"], Qo = ["disabled"], $o = { class: "tm-inline-menu" }, es = { class: "tm-inline-menu__panel" }, ts = ["disabled"], ns = { class: "tm-facts-grid" }, rs = { class: "tm-fact-tile" }, is = { class: "tm-fact-tile" }, as = { class: "tm-fact-tile" }, os = { class: "tm-fact-tile__value" }, ss = { class: "tm-fact-tile" }, cs = { class: "tm-fact-tile__value" }, ls = {
	key: 0,
	class: "tm-badge__dot"
}, us = { class: "tm-fact-tile__sub" }, ds = { class: "tm-seat-meter" }, fs = { class: "tm-seat-meter__head" }, ps = { class: "tm-seat-meter__foot" }, ms = { class: "tm-seat-meter__foot" }, hs = {
	key: 4,
	class: "tm-hero-card",
	"aria-busy": "true"
}, gs = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, _s = { class: "tm-tabs" }, vs = ["aria-selected"], ys = { class: "tm-tab-count" }, bs = ["aria-selected"], xs = { class: "tm-tab-count" }, Ss = {
	key: 5,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, Cs = { class: "tm-banner__copy" }, ws = ["onClick"], Ts = {
	key: 0,
	class: "tm-cell-sub"
}, Es = /* @__PURE__ */ n({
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
		let i = e, o = n, l = y(null), u = k(!1), d = k(""), p = k(!1), m = k(!1), x = k(null), T = k(null), E = k(null), O = k([]), M = /* @__PURE__ */ new Set([
			"success",
			"partial_success",
			"failed",
			"stopped",
			"cancelled",
			"interrupted",
			"deactivated",
			"unsupported"
		]), N = C(() => O.value.some((e) => !M.has(e.status))), P = k(!1), F = null, I = null, L = 0, R = C(() => l.value?.team ?? null), z = C(() => l.value?.actions ?? null), H = C(() => l.value?.permission_verified_at ?? null);
		function U(e) {
			return `tm-badge--${e}`;
		}
		let W = C(() => {
			if (!R.value || !z.value) return !1;
			let e = z.value.join.reason_code;
			return e === "team_permission_denied" || e === "team_auth_required";
		}), G = C(() => z.value?.join.reason_code ? ie(z.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), K = C(() => {
			let e = z.value?.join;
			return !e || !e.enabled && e.reason_code !== "team_limit_required";
		}), q = C(() => {
			let e = z.value?.join;
			return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : ie(e.reason_code) : "正在读取工作区操作状态";
		}), J = C(() => z.value?.invite_external), Y = C(() => {
			let e = J.value;
			return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : ie(e.reason_code) : "正在读取外部邀请操作状态";
		}), ee = C(() => p.value || !R.value || R.value.last_sync_status === "queued" || R.value.last_sync_status === "running" ? !0 : z.value ? !z.value.sync.enabled : !1), te = C(() => R.value ? Ae(R.value) : null);
		function X() {
			let e = x.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function ne(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || X();
		}
		async function Z(e = {}) {
			if (!i.visible || !i.teamId) return !1;
			F?.abort();
			let t = new AbortController();
			F = t;
			let n = ++L;
			e.silent || (u.value = !0), d.value = "";
			try {
				let e = await i.api.detail(i.teamId, t.signal);
				return n === L && (l.value = e, o("team-loaded", e.team), !0);
			} catch (r) {
				if (t.signal.aborted || n !== L) return !1;
				let i = r instanceof Error ? r.message : "加载工作区详情失败";
				return e.silent && l.value || (d.value = i), !1;
			} finally {
				F === t && (F = null), n === L && (u.value = !1);
			}
		}
		async function re() {
			if (R.value && !ee.value) {
				p.value = !0;
				try {
					let e = await i.api.syncTeam(R.value.id);
					ve(e, "同步工作区"), i.callbacks.notify(e.reused ? "当前已有进行中的同步任务，正在追踪进度" : "已启动工作区同步任务"), await Z({ silent: !0 });
				} catch (e) {
					i.callbacks.notify(e instanceof Error ? e.message : "同步任务提交失败");
				} finally {
					p.value = !1;
				}
			}
		}
		async function Q() {
			if (R.value && !m.value) {
				X(), m.value = !0;
				try {
					let e = await i.api.reverifyTeam(R.value.id);
					ve(e, "核验管理权限"), i.callbacks.notify("已提交管理权限重新核验任务"), e.task_id && await Z({ silent: !0 });
				} catch (e) {
					i.callbacks.notify(e instanceof Error ? e.message : "重新核验权限提交失败");
				} finally {
					m.value = !1;
				}
			}
		}
		function oe() {
			R.value && (X(), i.callbacks.openTasksForTeam(R.value.id, $(R.value)));
		}
		function le() {
			R.value && (X(), o("open-edit", R.value));
		}
		function ge() {
			R.value && (X(), o("open-change-manager", R.value));
		}
		function _e() {
			Z({ silent: !1 }), i.section === "members" ? T.value?.refresh() : E.value?.refresh();
		}
		function ve(e, t) {
			e.team_id === i.teamId && (O.value.some((t) => t.receipt.task_id === e.task_id && t.receipt.run_id === e.run_id) || (O.value = [...O.value, {
				receipt: e,
				label: t,
				status: e.status,
				progressError: ""
			}], P.value = !0));
		}
		function ye(e) {
			ve(e, "调整成员角色"), Z({ silent: !0 });
		}
		function be(e) {
			ve(e, "退出工作区"), Z({ silent: !0 });
		}
		async function xe() {
			let e = O.value.filter((e) => !M.has(e.status));
			if (!e.length) return;
			I?.abort();
			let t = new AbortController();
			I = t;
			let n = i.teamId;
			await Promise.allSettled(e.map(async (e) => {
				try {
					let r = await B.detail(e.receipt.task_id, t.signal);
					if (t.signal.aborted || n !== i.teamId) return;
					let a = r.task.runs?.find((t) => V(t.id, e.receipt.run_id)), o = V(r.task.last_run_id, e.receipt.run_id), s = a?.status || (o ? r.task.status : null);
					s && (e.status = s), e.progressError = "";
				} catch (r) {
					if (t.signal.aborted || n !== i.teamId) return;
					e.progressError = r instanceof Error ? r.message : "读取任务进度失败";
				}
			})), I === t && (I = null);
		}
		return mr({
			visible: () => i.visible,
			shouldPoll: () => Le(R.value) || N.value || P.value,
			onPoll: async () => {
				let e = i.teamId;
				if (P.value = !0, await xe(), i.teamId !== e) return;
				let t = await Z({ silent: !0 }), n = !0;
				i.section === "members" && (n = !!await T.value?.refresh({ silent: !0 })), i.teamId === e && (P.value = !t || !n);
			},
			intervalMs: 3e3
		}), a(() => i.teamId, () => {
			l.value = null, I?.abort(), O.value = [], P.value = !1, d.value = "", Z();
		}, { immediate: !0 }), c(() => {
			document.addEventListener("click", ne);
		}), a(() => i.visible, (e) => {
			e ? Z() : (F?.abort(), I?.abort(), F = null, L += 1, u.value = !1);
		}), b(() => {
			F?.abort(), I?.abort(), document.removeEventListener("click", ne);
		}), t({
			refresh: (e) => Z(e),
			refreshAll: _e,
			updateTeamSnapshot: (e) => {
				l.value && l.value.team.id === e.id && (l.value = {
					...l.value,
					team: e
				}), Z({ silent: !0 });
			}
		}), (t, n) => (r(), A("div", {
			ref_key: "rootRef",
			ref: x,
			class: "tm-root"
		}, [
			v("nav", xo, [v("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: n[0] ||= (e) => o("back")
			}, " ← 返回工作区列表 "), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: u.value,
				onClick: _e
			}, w(u.value ? "刷新中…" : "刷新详情"), 9, So)]),
			d.value && !R.value ? (r(), A("div", Co, [v("div", wo, [n[14] ||= v("strong", null, "加载工作区详情失败：", -1), v("span", null, w(d.value), 1)]), v("div", To, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[1] ||= (e) => void Z()
			}, "重试")])])) : f("", !0),
			R.value && R.value.last_sync_status === "failed" ? (r(), A("div", Eo, [v("div", Do, [
				n[15] ||= v("strong", null, "最近一次同步失败：", -1),
				v("span", null, w(S(he)(R.value)), 1),
				R.value.last_synced_at ? (r(), A("span", Oo, " 以下展示历史成员快照（" + w(e.callbacks.formatDateTime(R.value.last_synced_at)) + "）。 ", 1)) : (r(), A("span", ko, "暂无成功同步的成员快照。"))
			]), v("div", Ao, [R.value.latest_sync_task?.task_id ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${R.value.latest_sync_task.task_id}`,
				onClick: n[2] ||= (t) => e.callbacks.openTask(R.value.latest_sync_task.task_id, R.value.latest_sync_task.run_id)
			}, " 查看同步任务 #" + w(R.value.latest_sync_task.task_id), 9, jo)) : f("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: ee.value,
				onClick: n[3] ||= (e) => void re()
			}, " 立即重新同步 ", 8, Mo)])])) : f("", !0),
			R.value && W.value ? (r(), A("div", No, [v("div", Po, [n[16] ||= v("strong", null, "管理权限异常：", -1), v("span", null, w(G.value), 1)]), v("div", Fo, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: m.value || (z.value ? !z.value.reverify.enabled : !1),
				onClick: n[4] ||= (e) => void Q()
			}, w(m.value ? "核验提交中…" : "重新核验权限"), 9, Io), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: ge
			}, " 更换管理母号 ")])])) : f("", !0),
			R.value ? (r(), A("section", Lo, [v("div", Ro, [v("div", zo, [v("div", {
				class: "tm-workspace-avatar tm-workspace-avatar--lg",
				style: D({ "--tm-hue": String(S(Fe)(R.value.workspace_id)) }),
				"aria-hidden": "true"
			}, w(S(Ie)(S($)(R.value))), 5), v("div", Bo, [
				v("div", Vo, [
					v("h2", null, w(S($)(R.value)), 1),
					v("span", { class: g(["tm-badge", U(S(pe)(R.value.availability?.status))]) }, w(S(fe)(R.value.availability?.status)), 3),
					R.value.display_name && R.value.name && R.value.display_name !== R.value.name ? (r(), A("span", Ho, " 原名：" + w(R.value.name), 1)) : f("", !0),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--ghost tm-btn--sm",
						title: "编辑工作区备注别名与本地人数上限",
						onClick: le
					}, " 编辑别名与上限 ")
				]),
				v("div", Uo, [S(me)(R.value) ? (r(), A("span", Wo, w(S(me)(R.value)), 1)) : f("", !0), v("span", null, " 可用性核验：" + w(R.value.availability?.checked_at ? e.callbacks.formatDateTime(R.value.availability.checked_at) : "待核验"), 1)]),
				v("div", Go, [
					v("span", Ko, w(R.value.workspace_id), 1),
					n[18] ||= v("span", null, "·", -1),
					v("span", null, [n[17] ||= j(" 管理母号： ", -1), R.value.manager_account.id ? (r(), A("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn",
						onClick: n[5] ||= (t) => e.callbacks.openAccountDetail(R.value.manager_account.id)
					}, w(R.value.manager_account.email || `#${R.value.manager_account.id}`), 1)) : (r(), A("span", qo, w(R.value.manager_account.email || "—"), 1))]),
					v("span", { class: g(["tm-badge", U(S(ce)(R.value.role))]) }, w(S(se)(R.value.role)), 3),
					R.value.manager_account.archived ? (r(), A("span", Jo, "已归档")) : f("", !0),
					n[19] ||= v("span", null, "·", -1),
					v("span", null, " 权限核验：" + w(H.value ? e.callbacks.formatDateTime(H.value) : "待核验"), 1)
				])
			])]), v("div", Yo, [
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--primary",
					disabled: K.value,
					title: q.value,
					onClick: n[6] ||= (e) => o("open-join", R.value)
				}, " 加入账号 ", 8, Xo),
				v("button", {
					type: "button",
					class: "tm-btn",
					disabled: !J.value?.enabled,
					title: Y.value,
					onClick: n[7] ||= (e) => o("open-external-invite", R.value)
				}, " 邀请外部账号 ", 8, Zo),
				v("button", {
					type: "button",
					class: "tm-btn",
					disabled: ee.value,
					title: "同步工作区成员、邀请与席位",
					onClick: n[8] ||= (e) => void re()
				}, w(p.value || R.value.last_sync_status === "queued" || R.value.last_sync_status === "running" ? "同步中…" : "同步"), 9, Qo),
				v("details", $o, [n[20] ||= v("summary", { "aria-label": "工作区更多操作" }, "···", -1), v("div", es, [
					v("button", {
						type: "button",
						onClick: oe
					}, "查看相关任务"),
					v("button", {
						type: "button",
						onClick: le
					}, "设置别名与人数上限"),
					v("button", {
						type: "button",
						onClick: ge
					}, "更换管理母号"),
					v("button", {
						type: "button",
						disabled: m.value || (z.value ? !z.value.reverify.enabled : !1),
						onClick: n[9] ||= (e) => void Q()
					}, w(m.value ? "权限核验提交中…" : "重新核验权限"), 9, ts)
				])])
			])]), v("div", ns, [
				v("div", rs, [
					n[21] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "已确认成员")], -1),
					v("div", { class: g(["tm-fact-tile__value", { "is-null": R.value.confirmed_member_count === null }]) }, w(S(ke)(R.value.confirmed_member_count, "待同步")), 3),
					n[22] ||= v("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
				]),
				v("div", is, [
					n[23] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "待接受邀请")], -1),
					v("div", { class: g(["tm-fact-tile__value", { "is-null": R.value.pending_invite_count === null }]) }, w(S(ke)(R.value.pending_invite_count, "待同步")), 3),
					n[24] ||= v("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
				]),
				v("div", as, [
					n[25] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "本系统处理中")], -1),
					v("div", os, w(S(ke)(R.value.processing_count, "—")), 1),
					n[26] ||= v("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
				]),
				v("div", ss, [
					n[27] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "同步状态")], -1),
					v("div", cs, [v("span", { class: g(["tm-badge", U(S(de)(R.value.last_sync_status))]) }, [R.value.last_sync_status === "queued" || R.value.last_sync_status === "running" ? (r(), A("span", ls)) : f("", !0), j(" " + w(S(ue)(R.value.last_sync_status)), 1)], 2)]),
					v("div", us, w(R.value.last_synced_at ? e.callbacks.formatDateTime(R.value.last_synced_at) : "待同步"), 1)
				]),
				v("div", ds, [
					v("div", fs, [n[28] ||= v("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), te.value ? (r(), A("span", {
						key: 0,
						class: g(["tm-badge", U(te.value.tone)])
					}, " 加入前核算容量 ", 2)) : f("", !0)]),
					v("div", ps, [v("span", null, " 已占待预检 / 有效上限 " + w(S(ke)(S(ae)(R.value), "未设置")), 1), n[29] ||= v("span", null, " 可用余量待预检 ", -1)]),
					v("div", ms, [v("span", null, "已购 " + w(S(ke)(R.value.purchased_seats, "未返回", " 席")), 1), v("span", null, "本地上限 " + w(S(ke)(R.value.planned_member_limit, "未设置", " 人")), 1)])
				])
			])])) : u.value ? (r(), A("section", hs, [...n[30] ||= [v("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [v("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), v("strong", null, "正在加载工作区详情…")], -1)]])) : f("", !0),
			v("div", gs, [v("div", _s, [v("button", {
				type: "button",
				role: "tab",
				class: g(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: n[10] ||= (e) => o("update:section", "members")
			}, [n[31] ||= v("span", null, "成员", -1), v("span", ys, w(R.value ? S(ke)(R.value.confirmed_member_count, "待同步") : "—"), 1)], 10, vs), v("button", {
				type: "button",
				role: "tab",
				class: g(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: n[11] ||= (e) => o("update:section", "invitations")
			}, [n[32] ||= v("span", null, "邀请", -1), v("span", xs, [R.value ? (r(), A(h, { key: 0 }, [j(w((R.value.processing_count ?? 0) > 0 ? `${S(ke)(R.value.pending_invite_count, "待同步")} · 处理中 ${R.value.processing_count}` : S(ke)(R.value.pending_invite_count, "待同步")), 1)], 64)) : (r(), A(h, { key: 1 }, [j("—")], 64))])], 10, bs)])]),
			O.value.length ? (r(), A("div", Ss, [v("div", Cs, [(r(!0), A(h, null, s(O.value, (t) => (r(), A("div", {
				key: `${t.receipt.task_id}:${t.receipt.run_id}`,
				class: "tm-row-actions"
			}, [
				v("span", null, w(t.label), 1),
				v("span", { class: g(["tm-badge", U(S(we)(t.status))]) }, w(S(Ce)(t.status)), 3),
				v("button", {
					type: "button",
					class: "tm-link-btn",
					onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
				}, " 查看任务 #" + w(t.receipt.task_id) + " 及逐项结果 ", 9, ws),
				t.progressError ? (r(), A("span", Ts, "任务进度暂不可读取，" + w(t.progressError), 1)) : f("", !0)
			]))), 128))])])) : f("", !0),
			e.section === "members" ? (r(), _(bo, {
				key: 6,
				ref_key: "membersTabRef",
				ref: T,
				api: e.api,
				"team-id": e.teamId,
				team: R.value,
				visible: e.visible && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: ye,
				onMemberLeaveAccepted: be
			}, null, 8, [
				"api",
				"team-id",
				"team",
				"visible",
				"callbacks"
			])) : (r(), _(Pi, {
				key: 7,
				ref_key: "invitationsTabRef",
				ref: E,
				api: e.api,
				"team-id": e.teamId,
				visible: e.visible && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: n[12] ||= (e) => void Z({ silent: !0 }),
				onClearJoinRequest: n[13] ||= (e) => o("clear-join-request")
			}, null, 8, [
				"api",
				"team-id",
				"visible",
				"callbacks",
				"join-request-id"
			]))
		], 512));
	}
}), Ds = ["aria-busy"], Os = { class: "tm-dialog__head" }, ks = { class: "tm-dialog__desc" }, As = { class: "tm-mono" }, js = ["disabled"], Ms = { class: "tm-banner tm-banner--info" }, Ns = { class: "tm-banner__copy" }, Ps = { class: "tm-field" }, Fs = ["placeholder", "disabled"], Is = { class: "tm-field__hint" }, Ls = { class: "tm-field" }, Rs = ["disabled"], zs = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Bs = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Vs = { class: "tm-banner__copy" }, Hs = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Us = { class: "tm-field__hint" }, Ws = { class: "tm-dialog__foot-right" }, Gs = ["disabled"], Ks = ["disabled"], qs = /* @__PURE__ */ n({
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
					p.value = e.message || ie(e.code);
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
		}, [v("div", Os, [v("div", null, [
			n[3] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			n[4] ||= v("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			v("p", ks, [e.team ? (r(), A(h, { key: 0 }, [
				n[2] ||= j(" 工作区：", -1),
				v("strong", As, w(e.team.workspace_id), 1),
				j(" · 远端名称「" + w(e.team.name || "未返回") + "」 ", 1)
			], 64)) : f("", !0)])
		]), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: d.value,
			onClick: D
		}, " × ", 8, js)]), v("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: x(T, ["prevent"])
		}, [
			v("div", Ms, [v("div", Ns, [
				v("span", null, [n[5] ||= j(" 当前远端已购席位：", -1), v("strong", null, w(_.value), 1)]),
				n[6] ||= v("span", null, "·", -1),
				n[7] ||= v("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			v("label", Ps, [
				n[8] ||= v("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[0] ||= (e) => l.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: d.value
				}, null, 8, Fs), [[E, l.value]]),
				v("span", Is, " 留空将清除自定义别名，恢复展示远端工作区名称「" + w(e.team?.name || "未返回") + "」。 ", 1)
			]),
			v("label", Ls, [
				n[9] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[1] ||= (e) => u.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: d.value
				}, null, 8, Rs), [[E, u.value]]),
				n[10] ||= v("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (r(), A("div", zs, [...n[11] ||= [v("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : f("", !0),
			p.value ? (r(), A("div", Bs, [v("div", Vs, w(p.value), 1)])) : f("", !0),
			v("div", Hs, [v("span", Us, [e.team ? (r(), A(h, { key: 0 }, [j("当前修订版本 v" + w(e.team.revision), 1)], 64)) : f("", !0)]), v("div", Ws, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: d.value,
				onClick: D
			}, w(m.value ? "关闭并刷新" : "取消"), 9, Gs), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: d.value || !e.team
			}, w(d.value ? "保存中…" : "保存修改"), 9, Ks)])])
		], 32)], 40, Ds));
	}
}), Js = ["aria-busy"], Ys = { class: "tm-dialog__head" }, Xs = { class: "tm-dialog__desc" }, Zs = { class: "tm-field" }, Qs = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], $s = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ec = { class: "tm-banner__copy" }, tc = { class: "tm-dialog__foot" }, nc = { class: "tm-dialog__foot-right" }, rc = ["disabled"], ic = /* @__PURE__ */ n({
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
			v("div", Ys, [v("div", null, [
				n[1] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				n[2] ||= v("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				v("p", Xs, [e.team ? (r(), A(h, { key: 0 }, [j("邀请加入「" + w(S($)(e.team)) + "」", 1)], 64)) : f("", !0)])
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
				v("label", Zs, [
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
					}, null, 8, Qs), [[E, l.value]]),
					n[4] ||= v("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				d.value ? (r(), A("div", $s, [v("div", ec, w(d.value), 1)])) : f("", !0)
			], 32),
			v("div", tc, [n[6] ||= v("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), v("div", nc, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: T
			}, "取消"), v("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: u.value || !e.team
			}, w(u.value ? "提交中…" : "发送邀请"), 9, rc)])])
		], 40, Js));
	}
}), ac = ["aria-busy"], oc = { class: "tm-dialog__head" }, sc = { class: "tm-dialog__kicker" }, cc = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, lc = { class: "tm-mono" }, uc = { class: "tm-dialog__desc" }, dc = { class: "tm-mono" }, fc = ["disabled"], pc = {
	key: 0,
	class: "tm-dialog__body"
}, mc = {
	key: 0,
	class: "tm-field"
}, hc = ["value", "disabled"], gc = { value: "" }, _c = ["value"], vc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, yc = { class: "tm-banner__copy" }, bc = {
	key: 1,
	class: "tm-banner tm-banner--info",
	role: "status"
}, xc = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Sc = { class: "tm-banner__copy" }, Cc = { class: "tm-field" }, wc = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Tc = { class: "tm-field__label" }, Ec = { class: "tm-field__hint" }, Dc = { class: "tm-preview-grid" }, Oc = { class: "tm-preview-stat is-highlight" }, kc = { class: "tm-preview-stat" }, Ac = { class: "tm-preview-stat" }, jc = { class: "tm-preview-stat" }, Mc = { class: "tm-preview-stat" }, Nc = { class: "tm-preview-stat" }, Pc = { class: "tm-preview-stat" }, Fc = { class: "tm-seat-meter__head" }, Ic = { class: "tm-badge tm-badge--neutral" }, Lc = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, Rc = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, zc = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, Bc = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Vc = ["disabled"], Hc = ["disabled"], Uc = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, Wc = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Gc = { class: "tm-banner__copy" }, Kc = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, qc = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, Jc = {
	key: 4,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, Yc = { class: "tm-banner__copy" }, Xc = {
	key: 5,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Zc = { class: "tm-banner__copy" }, Qc = {
	key: 1,
	class: "tm-dialog__body"
}, $c = { class: "tm-preview-grid" }, el = { class: "tm-preview-stat" }, tl = { class: "tm-preview-stat is-highlight" }, nl = { class: "tm-preview-stat" }, rl = { class: "tm-preview-stat" }, il = { class: "tm-preview-stat" }, al = ["disabled"], ol = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, sl = { class: "tm-banner__copy" }, cl = ["aria-busy"], ll = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, ul = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, dl = { class: "tm-cell-primary" }, fl = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, pl = { class: "tm-cell-sub" }, ml = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, hl = ["onClick"], gl = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, _l = ["disabled"], vl = { class: "tm-field__hint tm-tabular" }, yl = ["disabled"], bl = { class: "tm-dialog__foot" }, xl = { class: "tm-dialog__foot-right" }, Sl = ["disabled"], Cl = ["disabled"], wl = { class: "tm-field__hint" }, Tl = { class: "tm-dialog__foot-right" }, El = /* @__PURE__ */ n({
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
		let n = e, i = t, c = k();
		R(c, () => n.open && n.visible, () => n.visible);
		let l = k("preview"), u = k([]), d = k(!1), p = k(""), m = k(""), _ = k(null), y = k(null), T = k(!1), O = k(""), M = k(""), P = k(!1), F = k(""), I = k(!1), L = k(""), z = k(""), B = k(null), V = k(null), H = k(!1), U = k(""), W = null, G = null, K = null, q = null, J = 0, Y = C(() => n.open && n.visible), ee = C(() => !n.initialTeam), te = C(() => _.value?.id || m.value || n.target?.targetTeamId || ""), X = C(() => y.value?.counts.eligible_count ?? 0), ne = C(() => I.value || P.value || T.value || !_.value || !y.value ? !1 : y.value.capacity.can_submit && X.value > 0), Z = C(() => {
			let e = y.value?.capacity;
			return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
		}), re = C(() => {
			let e = y.value?.capacity;
			if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
			let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
			return Math.min(Math.max(0, 100 - Z.value), Math.max(0, t));
		}), Q = C(() => {
			let e = y.value?.capacity;
			return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
		}), $ = C(() => {
			let e = y.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
			return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
		}), ae = C(() => {
			let e = y.value?.capacity;
			return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
		}), oe = C(() => V.value?.page ?? 1), se = C(() => Math.max(1, Math.ceil((V.value?.total ?? B.value?.counts.unique_count ?? 0) / (V.value?.page_size ?? 20))));
		function ce(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function le() {
			W && (W.abort(), W = null, d.value = !1), G && (G.abort(), G = null, T.value = !1), K && (K.abort(), K = null, H.value = !1), q && (q.abort(), q = null, P.value = !1);
		}
		function ue() {
			J++, le(), l.value = "preview", u.value = [], d.value = !1, p.value = "", m.value = "", _.value = null, y.value = null, T.value = !1, O.value = "", M.value = "", P.value = !1, F.value = "", I.value = !1, L.value = "", z.value = "", B.value = null, V.value = null, H.value = !1, U.value = "";
		}
		function de() {
			if (!n.target) return null;
			if (n.target.mode === "explicit") {
				let e = [...n.target.accountIds || []];
				if (!e.length) return null;
				let t = n.target.expectedEmails;
				return {
					account_ids: e,
					...t && Object.keys(t).length ? { expected_emails: t } : {}
				};
			}
			return !n.target.selectionId || !n.target.selectionRevision ? null : {
				selection_id: n.target.selectionId,
				selection_revision: n.target.selectionRevision
			};
		}
		async function fe(e) {
			let t = de();
			if (!Y.value || !e || !t) return;
			G && G.abort();
			let r = new AbortController();
			G = r, T.value = !0, O.value = "";
			try {
				let i = await n.api.previewJoin(e, t, r.signal);
				if (r.signal.aborted || !Y.value) return;
				y.value = i;
			} catch (e) {
				if (ce(e) || r.signal.aborted) return;
				y.value = null, O.value = e instanceof N || e instanceof Error ? e.message : "生成加入预览失败";
			} finally {
				G === r && (G = null, T.value = !1);
			}
		}
		async function pe(e) {
			if (!e) return;
			m.value = e;
			let t = u.value.find((t) => t.id === e);
			if (t) {
				_.value = t, await fe(e);
				return;
			}
			W && W.abort();
			let r = new AbortController();
			W = r, d.value = !0, p.value = "";
			try {
				let t = await n.api.detail(e, r.signal);
				if (r.signal.aborted || !Y.value) return;
				_.value = t.team, await fe(t.team.id);
			} catch (e) {
				if (ce(e) || r.signal.aborted) return;
				p.value = e instanceof N || e instanceof Error ? e.message : "获取目标 Team 信息失败";
			} finally {
				W === r && (W = null, d.value = !1);
			}
		}
		async function me() {
			if (!Y.value) return;
			W && W.abort();
			let e = new AbortController();
			W = e, d.value = !0, p.value = "";
			try {
				let t = await n.api.list({
					page: 1,
					page_size: 50,
					include_facets: "0"
				}, e.signal);
				if (e.signal.aborted || !Y.value) return;
				u.value = t.items, t.items.length === 1 && (m.value = t.items[0].id, _.value = t.items[0], await fe(t.items[0].id));
			} catch (t) {
				if (ce(t) || e.signal.aborted) return;
				p.value = t instanceof N || t instanceof Error ? t.message : "加载可选 Team 列表失败";
			} finally {
				W === e && (W = null, d.value = !1);
			}
		}
		async function he() {
			ue(), Y.value && n.target && (n.initialTeam ? (_.value = n.initialTeam, m.value = n.initialTeam.id, await fe(n.initialTeam.id)) : n.target.targetTeamId ? await pe(n.target.targetTeamId) : await me());
		}
		function ge(e) {
			if (P.value || I.value) return;
			let t = e.target.value;
			y.value = null, O.value = "", L.value = "", z.value = "", t ? pe(t) : (m.value = "", _.value = null);
		}
		async function _e() {
			if (!Y.value || !_.value || P.value) return;
			F.value = "";
			let e = M.value.trim();
			if (!/^[1-9]\d*$/.test(e)) {
				F.value = "请输入大于 0 的正整数作为本地计划人数上限";
				return;
			}
			let t = Number(e);
			if (!Number.isSafeInteger(t) || t <= 0) {
				F.value = "本地计划人数上限数值超出有效范围";
				return;
			}
			let r = _.value.id, a = _.value.revision, o = J, s = new AbortController();
			q = s;
			let c = () => !s.signal.aborted && o === J && Y.value && _.value?.id === r && m.value === r;
			P.value = !0;
			try {
				let e = await n.api.updateTeam(r, {
					expected_revision: a,
					planned_member_limit: t
				}, s.signal);
				if (!c()) return;
				if (e.team.id !== r) throw Error("保存响应的工作区与当前目标不一致，请刷新后重试");
				_.value = e.team;
				let o = u.value.findIndex((t) => t.id === e.team.id);
				o >= 0 && u.value.splice(o, 1, e.team), i("teamUpdated", e.team), i("notify", "本地计划人数上限已更新，正在重新核算席位"), await fe(r);
			} catch (e) {
				if (ce(e) || !c()) return;
				F.value = e instanceof N || e instanceof Error ? e.message : "设置本地计划人数上限失败";
			} finally {
				q === s && (q = null, P.value = !1);
			}
		}
		async function ve() {
			if (!ne.value || !_.value || !y.value) return;
			let e = de();
			if (!e) return;
			let t = _.value.id, r = J;
			I.value = !0, L.value = "", z.value = "";
			try {
				let a = await n.api.submitJoin(t, e);
				if (i("submitted", a, t), r !== J) return;
				B.value = a, l.value = "receipt", i("notify", "批量加入请求已持久受理，逐项结果见回执。实际入组结果可在邀请列表或任务中心追踪。"), await ye(1);
			} catch (e) {
				if (r !== J) return;
				if (e instanceof N) {
					if (e.status === 409 && (e.code === "team_revision_conflict" || e.code === "revision_conflict")) {
						z.value = "工作区状态已变更，已自动重新核算最新席位与名单，请二次确认后提交。", await pe(t);
						return;
					}
					if (e.status === 409 && e.code === "team_limit_required") {
						z.value = "需要先配置本地计划人数上限，已重新加载席位核算。", await fe(t);
						return;
					}
					L.value = e.message || ie(e.code);
				} else L.value = e instanceof Error ? e.message : "发起加入请求失败";
			} finally {
				r === J && (I.value = !1);
			}
		}
		async function ye(e) {
			if (!Y.value || !B.value || H.value || e < 1 || V.value && e > se.value) return;
			let t = B.value.team_id, r = B.value.id;
			K && K.abort();
			let i = new AbortController();
			K = i, H.value = !0, U.value = "";
			try {
				let a = await n.api.getJoinRequest(t, r, {
					page: e,
					page_size: V.value?.page_size ?? 20
				}, i.signal);
				if (i.signal.aborted || !Y.value || B.value?.id !== r) return;
				B.value = a.request, V.value = a;
			} catch (e) {
				if (ce(e) || i.signal.aborted) return;
				U.value = e instanceof Error ? e.message : "加载回执明细失败";
			} finally {
				K === i && (K = null, H.value = !1);
			}
		}
		mr({
			visible: () => Y.value && l.value === "receipt",
			shouldPoll: () => !!(B.value && [
				"preparing",
				"queued",
				"running",
				"waiting"
			].includes(B.value.status)),
			onPoll: () => ye(oe.value)
		});
		function be(e) {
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
		function xe(e) {
			return e === "preparing" ? "正在准备" : Ce(e);
		}
		function Se() {
			I.value || P.value || (le(), i("close"));
		}
		function Te(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Se();
		}
		return a(() => [
			n.open,
			n.initialTeam?.id,
			n.target
		], () => {
			n.open ? (ue(), n.visible && he()) : (J++, le(), I.value = !1);
		}, { immediate: !0 }), a(() => n.visible, (e) => {
			e ? n.open && (l.value === "receipt" && B.value || (_.value ? y.value || fe(_.value.id) : he())) : le();
		}), b(() => {
			J++, le();
		}), (t, n) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": I.value || P.value || T.value || H.value,
			onCancel: x(Se, ["prevent"]),
			onClick: Te
		}, [
			v("div", oc, [v("div", null, [
				v("p", sc, w(l.value === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				v("h3", cc, [j(w(l.value === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), l.value === "receipt" && B.value ? (r(), A(h, { key: 0 }, [v("span", lc, "#" + w(B.value.id), 1), v("span", {
					class: g(["tm-badge", `tm-badge--${S(we)(B.value.status)}`]),
					role: "status"
				}, w(xe(B.value.status)), 3)], 64)) : f("", !0)]),
				v("p", uc, [_.value ? (r(), A(h, { key: 0 }, [
					n[7] ||= j(" 目标工作区：", -1),
					v("strong", null, w(_.value.display_name || _.value.name || _.value.workspace_id), 1),
					n[8] ||= j(" （", -1),
					v("span", dc, w(_.value.workspace_id), 1),
					n[9] ||= j("） ", -1)
				], 64)) : (r(), A(h, { key: 1 }, [j(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: I.value || P.value,
				onClick: Se
			}, " × ", 8, fc)]),
			l.value === "preview" ? (r(), A("div", pc, [
				ee.value ? (r(), A("div", mc, [
					n[10] ||= v("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
					v("select", {
						value: m.value,
						disabled: d.value || I.value || P.value,
						"aria-label": "选择目标 Team",
						onChange: ge
					}, [v("option", gc, w(d.value ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (r(!0), A(h, null, s(u.value, (e) => (r(), A("option", {
						key: e.id,
						value: e.id
					}, w(e.display_name || e.name || e.workspace_id) + "（" + w(e.workspace_id) + " · 成员 " + w(S(ke)(e.confirmed_member_count, "待同步")) + "） ", 9, _c))), 128))], 40, hc),
					p.value ? (r(), A("div", vc, [v("div", yc, w(p.value), 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: n[0] ||= (t) => e.target?.targetTeamId ? pe(e.target.targetTeamId) : me()
					}, " 重试 ")])) : f("", !0)
				])) : f("", !0),
				T.value ? (r(), A("div", bc, [...n[11] ||= [v("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : f("", !0),
				O.value ? (r(), A("div", xc, [v("div", Sc, w(O.value), 1), te.value ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[1] ||= (e) => fe(te.value)
				}, " 重新核算 ")) : f("", !0)])) : f("", !0),
				y.value ? (r(), A(h, { key: 3 }, [
					v("section", Cc, [v("div", wc, [v("span", Tc, " 本次选定名单拆解（去重共 " + w(y.value.counts.unique_count) + " 个） ", 1), v("span", Ec, " 最近同步：" + w(y.value.team_last_synced_at ? e.formatDateTime(y.value.team_last_synced_at) : "尚未同步"), 1)]), v("div", Dc, [
						v("div", Oc, [n[12] ||= v("span", null, "新加入目标", -1), v("strong", null, w(y.value.counts.new_count), 1)]),
						v("div", kc, [n[13] ||= v("span", null, "已有邀请直接续接", -1), v("strong", null, w(y.value.counts.resume_invite_count), 1)]),
						v("div", Ac, [n[14] ||= v("span", null, "已是成员跳过", -1), v("strong", null, w(y.value.counts.already_member_count), 1)]),
						v("div", jc, [n[15] ||= v("span", null, "同 Team 执行可复用", -1), v("strong", null, w(y.value.counts.same_team_active_count), 1)]),
						v("div", Mc, [n[16] ||= v("span", null, "已属其他Team跳过", -1), v("strong", null, w(y.value.counts.another_team_count), 1)]),
						v("div", Nc, [n[17] ||= v("span", null, "缺认证材料跳过", -1), v("strong", null, w(y.value.counts.missing_auth_count), 1)]),
						v("div", Pc, [n[18] ||= v("span", null, "账号不可用或身份变化", -1), v("strong", null, w(y.value.counts.unavailable_count), 1)])
					])]),
					v("section", { class: g(["tm-seat-meter", ae.value]) }, [
						v("div", Fc, [n[19] ||= v("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), v("span", Ic, " 依据：" + w(S(Oe)(y.value.capacity.basis)), 1)]),
						v("div", Lc, [v("div", {
							class: "tm-seat-meter__fill",
							style: D({ width: `${Z.value}%` })
						}, null, 4), v("div", {
							class: "tm-seat-meter__fill--added",
							style: D({ width: `${re.value}%` })
						}, null, 4)]),
						v("div", Rc, [v("span", null, [
							n[20] ||= j(" 已购席位：", -1),
							v("strong", null, w(S(ke)(y.value.capacity.purchased_seats, "未返回", " 席")), 1),
							n[21] ||= j(" · 本地计划上限：", -1),
							v("strong", null, w(y.value.capacity.planned_member_limit !== null && y.value.capacity.planned_member_limit !== void 0 ? `${y.value.capacity.planned_member_limit} 人` : "未设置"), 1)
						]), v("span", null, [
							n[22] ||= j(" 当前占用：", -1),
							v("strong", null, w(S(ke)(y.value.capacity.occupied_count, "待同步", " 席")), 1),
							n[23] ||= j(" · 本次新增占席：", -1),
							v("strong", null, w(S(ke)(y.value.capacity.additional_required, "待同步", " 席")), 1),
							n[24] ||= j(" · 提交后剩余：", -1),
							v("strong", null, w(S(ke)(Q.value, "待同步", " 席")), 1)
						])])
					], 2),
					y.value.capacity.blocking_reason_code === "team_limit_required" ? (r(), A("div", zc, [
						n[25] ||= v("div", { class: "tm-banner__copy" }, [v("strong", null, "需先设置本地计划人数上限："), v("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
						v("div", Bc, [o(v("input", {
							"onUpdate:modelValue": n[2] ||= (e) => M.value = e,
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
							disabled: P.value
						}, null, 8, Vc), [[E, M.value]]), v("button", {
							type: "button",
							class: "tm-btn tm-btn--primary tm-btn--sm",
							disabled: P.value,
							onClick: _e
						}, w(P.value ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, Hc)]),
						F.value ? (r(), A("span", Uc, w(F.value), 1)) : f("", !0)
					])) : !y.value.capacity.can_submit && y.value.capacity.blocking_reason_code ? (r(), A("div", Wc, [v("div", Gc, w(S(ie)(y.value.capacity.blocking_reason_code)), 1)])) : f("", !0),
					$.value ? (r(), A("div", Kc, [...n[26] ||= [v("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : f("", !0),
					y.value.requires_sync ? (r(), A("div", qc, [...n[27] ||= [v("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : f("", !0)
				], 64)) : f("", !0),
				z.value ? (r(), A("div", Jc, [v("div", Yc, w(z.value), 1)])) : f("", !0),
				L.value ? (r(), A("div", Xc, [v("div", Zc, w(L.value), 1)])) : f("", !0)
			])) : B.value ? (r(), A("div", Qc, [
				v("div", $c, [
					v("div", el, [n[28] ||= v("span", null, "待处理", -1), v("strong", null, w(B.value.counts.pending_count), 1)]),
					v("div", tl, [n[29] ||= v("span", null, "已受理（含复用）", -1), v("strong", null, w(B.value.counts.accepted_count), 1)]),
					v("div", nl, [n[30] ||= v("span", null, "复用进行中", -1), v("strong", null, w(B.value.counts.reused_count), 1)]),
					v("div", rl, [n[31] ||= v("span", null, "跳过", -1), v("strong", null, w(B.value.counts.skipped_count), 1)]),
					v("div", il, [n[32] ||= v("span", null, "受理失败", -1), v("strong", null, w(B.value.counts.failed_count), 1)])
				]),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: H.value,
					onClick: n[3] ||= (e) => ye(oe.value)
				}, w(H.value ? "正在刷新回执…" : "刷新回执"), 9, al),
				U.value ? (r(), A("div", ol, [v("div", sl, w(U.value), 1)])) : f("", !0),
				v("div", {
					class: "tm-candidate-list",
					style: { "max-height": "280px" },
					"aria-busy": H.value
				}, [V.value?.items.length ? f("", !0) : (r(), A("div", ll, " 当前页暂无明细条目。 ")), (r(!0), A(h, null, s(V.value?.items ?? [], (e) => (r(), A("div", {
					key: e.ordinal,
					class: "tm-candidate-row"
				}, [v("div", ul, [v("div", dl, [n[33] ||= v("span", null, "目标账号", -1), v("span", fl, w(e.account_id ? `#${e.account_id}` : `目标 ${e.ordinal + 1}`), 1)]), v("div", pl, w(e.message || (e.reason_code ? S(ie)(e.reason_code) : "等待后台处理")), 1)]), v("div", ml, [v("span", { class: g(["tm-badge", `tm-badge--${be(e.acceptance_status).tone}`]) }, w(be(e.acceptance_status).label), 3), e.task_id ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: (t) => i("openTask", e.task_id, e.run_id)
				}, " 查看任务 ", 8, hl)) : f("", !0)])]))), 128))], 8, cl),
				se.value > 1 ? (r(), A("div", gl, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: oe.value <= 1 || H.value,
						onClick: n[4] ||= (e) => ye(oe.value - 1)
					}, " 上一页 ", 8, _l),
					v("span", vl, " 第 " + w(oe.value) + " / " + w(se.value) + " 页（共 " + w(V.value?.total ?? B.value.counts.unique_count) + " 条） ", 1),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: oe.value >= se.value || H.value,
						onClick: n[5] ||= (e) => ye(oe.value + 1)
					}, " 下一页 ", 8, yl)
				])) : f("", !0)
			])) : f("", !0),
			v("div", bl, [l.value === "preview" ? (r(), A(h, { key: 0 }, [n[34] ||= v("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), v("div", xl, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: I.value || P.value,
				onClick: Se
			}, " 取消 ", 8, Sl), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !ne.value,
				onClick: ve
			}, w(I.value ? "正在受理…" : "确认发起加入"), 9, Cl)])], 64)) : (r(), A(h, { key: 1 }, [v("span", wl, " 共请求 " + w(B.value?.counts.requested_count ?? 0) + " 个目标账号 ", 1), v("div", Tl, [te.value ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: n[6] ||= (e) => i("openTeamDetail", te.value)
			}, " 进入 Team 邀请列表追踪 ")) : f("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: Se
			}, " 完成并关闭 ")])], 64))])
		], 40, ac));
	}
});
// src/features/teams/useTeamsList.ts
function Dl(t, n) {
	let r = e({
		page: 1,
		page_size: 20,
		q: "",
		role: "",
		last_sync_status: ""
	}), i = k(""), o = k(!1), s = k(""), l = k([]), u = k(0), d = k({}), f = k(/* @__PURE__ */ new Set()), p, m = null, h = 0, g = C(() => l.value.length > 0 && l.value.every((e) => f.value.has(e.id))), _ = C(() => !g.value && l.value.some((e) => f.value.has(e.id)));
	function v(e) {
		let t = new Set(f.value);
		for (let n of l.value) e ? t.add(n.id) : t.delete(n.id);
		f.value = t;
	}
	function y(e, t) {
		let n = new Set(f.value);
		t ? n.add(e) : n.delete(e), f.value = n;
	}
	function x() {
		f.value = /* @__PURE__ */ new Set();
	}
	let S = C(() => {
		let e = [];
		return r.q && e.push({
			key: "q",
			label: `关键词：${r.q}`,
			removeLabel: "清除关键词筛选"
		}), r.role && e.push({
			key: "role",
			label: `母号角色：${se(r.role)}`,
			removeLabel: "清除母号角色筛选"
		}), r.last_sync_status && e.push({
			key: "last_sync_status",
			label: `同步状态：${ue(r.last_sync_status)}`,
			removeLabel: "清除同步状态筛选"
		}), e;
	}), w = C(() => S.value.length > 0);
	function T(e) {
		e === "q" ? (clearTimeout(p), i.value = "", r.q = "") : e === "role" ? r.role = "" : e === "last_sync_status" && (r.last_sync_status = ""), r.page = 1, N();
	}
	function E() {
		clearTimeout(p), i.value = "", r.q = "", r.role = "", r.last_sync_status = "", r.page = 1, N();
	}
	function D() {
		clearTimeout(p), i.value = "", r.q !== "" && (r.q = "", r.page = 1, N());
	}
	function O(e) {
		r.role = e, r.page = 1, n.closeFilters(), N();
	}
	function A(e) {
		r.last_sync_status = e, r.page = 1, n.closeFilters(), N();
	}
	function j(e) {
		n.closeMenu(), r.page = e, N();
	}
	function M(e) {
		n.closeMenu(), r.page_size = e, r.page = 1, N();
	}
	async function N(e = {}) {
		if (!t.visible) return;
		m?.abort();
		let i = new AbortController();
		m = i;
		let a = ++h;
		e.silent || (o.value = !0), s.value = "";
		let c = {
			page: r.page,
			page_size: r.page_size,
			include_facets: String(e.includeFacets ?? 1),
			...r.q ? { q: r.q } : {},
			...r.role ? { role: r.role } : {},
			...r.last_sync_status ? { last_sync_status: r.last_sync_status } : {}
		};
		try {
			let e = await t.api.list(c, i.signal);
			if (a !== h) return;
			l.value = e.items, u.value = e.total, n.onResult(l.value), e.facets && Object.keys(e.facets).length > 0 && (d.value = e.facets);
		} catch (t) {
			if (i.signal.aborted || a !== h) return;
			let n = t instanceof Error ? t.message : "加载 Team 工作区列表失败";
			e.silent || (s.value = n);
		} finally {
			m === i && (m = null), a === h && (o.value = !1);
		}
	}
	function P() {
		r.q = i.value.trim(), r.page = 1, N();
	}
	function F(e) {
		f.value = new Set([...f.value].filter((t) => t !== e)), l.value = l.value.filter((t) => t.id !== e), u.value = Math.max(0, u.value - 1);
	}
	async function I() {
		await N();
		let e = Math.max(1, Math.ceil(u.value / r.page_size));
		r.page > e && (r.page = e, await N());
	}
	return mr({
		visible: () => t.visible,
		shouldPoll: () => l.value.some(Le),
		onPoll: () => N({
			silent: !0,
			includeFacets: 0
		}),
		intervalMs: 3e3
	}), a(i, (e) => {
		clearTimeout(p);
		let t = e.trim();
		t !== r.q && (p = setTimeout(() => {
			r.q = t, r.page = 1, N();
		}, 250));
	}), c(() => {
		N();
	}), a(() => t.visible, (e) => {
		e ? N() : (n.onHidden(), m?.abort(), m = null, h += 1, o.value = !1);
	}), b(() => {
		clearTimeout(p), m?.abort();
	}), {
		query: r,
		searchDraft: i,
		loading: o,
		error: s,
		items: l,
		total: u,
		facets: d,
		selectedIds: f,
		pageSelected: g,
		pageIndeterminate: _,
		activeFilterChips: S,
		isFiltered: w,
		toggleSelectAllPage: v,
		toggleSelectRow: y,
		clearSelection: x,
		removeFilter: T,
		clearAllFilters: E,
		clearSearch: D,
		applyRoleFilter: O,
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
function Ol(e, t) {
	let n = k(!1), r = k(/* @__PURE__ */ new Set());
	async function i(n) {
		if (r.value.has(n.id)) return;
		let i = new Set(r.value);
		i.add(n.id), r.value = i;
		try {
			let r = await e.api.syncTeam(n.id);
			e.callbacks.notify(r.reused ? `工作区「${$(n)}」已有进行中的同步任务` : `已启动工作区「${$(n)}」同步`), await t.fetchList({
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
var kl = {
	scope: "col",
	class: "ui-col-check"
}, Al = [
	"checked",
	"indeterminate",
	"disabled"
], jl = { scope: "col" }, Ml = { scope: "col" }, Nl = { class: "list-filter-options" }, Pl = { class: "list-filter-option" }, Fl = ["checked"], Il = [
	"value",
	"checked",
	"onChange"
], Ll = { key: 0 }, Rl = { class: "list-filter-actions" }, zl = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, Bl = {
	scope: "col",
	title: "远端待接受的邀请数"
}, Vl = { scope: "col" }, Hl = { scope: "col" }, Ul = { scope: "col" }, Wl = { class: "list-filter-options" }, Gl = { class: "list-filter-option" }, Kl = ["checked"], ql = [
	"value",
	"checked",
	"onChange"
], Jl = { key: 0 }, Yl = { class: "list-filter-actions" }, Xl = /* @__PURE__ */ n({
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
			v("th", kl, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页工作区",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.empty,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, Al)]),
			v("th", jl, [n[23] ||= j(" 工作区 ", -1), u(J, {
				label: "工作区",
				onStart: n[1] ||= (e) => a("resize", 1, e),
				onNudge: n[2] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", Ml, [u(H, {
				label: "管理母号",
				active: !!e.query.role,
				summary: e.query.role ? S(se)(e.query.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[6] ||= (e) => a("filter", e ? "role" : null)
			}, {
				default: i(() => [v("fieldset", Nl, [
					n[25] ||= v("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
					v("label", Pl, [v("input", {
						type: "radio",
						name: "team-role",
						value: "",
						checked: !e.query.role,
						onChange: n[3] ||= (e) => a("role", "")
					}, null, 40, Fl), n[24] ||= v("span", null, "全部角色", -1)]),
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
						}, null, 40, Il),
						v("span", null, w(t.label), 1),
						l("role", t.value) === null ? f("", !0) : (r(), A("small", Ll, w(l("role", t.value)), 1))
					])), 64))
				]), v("div", Rl, [v("button", {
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
			]), u(J, {
				label: "管理母号",
				onStart: n[7] ||= (e) => a("resize", 2, e),
				onNudge: n[8] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", zl, [n[26] ||= j(" 已确认 ", -1), u(J, {
				label: "已确认成员",
				onStart: n[9] ||= (e) => a("resize", 3, e),
				onNudge: n[10] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", Bl, [n[27] ||= j(" 待接受 ", -1), u(J, {
				label: "待接受邀请",
				onStart: n[11] ||= (e) => a("resize", 4, e),
				onNudge: n[12] ||= (e) => a("nudge", 4, e)
			})]),
			v("th", Vl, [n[28] ||= j(" 处理中 ", -1), u(J, {
				label: "处理中",
				onStart: n[13] ||= (e) => a("resize", 5, e),
				onNudge: n[14] ||= (e) => a("nudge", 5, e)
			})]),
			v("th", Hl, [n[29] ||= j(" 席位 / 上限 ", -1), u(J, {
				label: "席位 / 上限",
				onStart: n[15] ||= (e) => a("resize", 6, e),
				onNudge: n[16] ||= (e) => a("nudge", 6, e)
			})]),
			v("th", Ul, [u(H, {
				label: "最近同步",
				active: !!e.query.last_sync_status,
				summary: e.query.last_sync_status ? S(ue)(e.query.last_sync_status) : "",
				open: e.visible && e.openFilter === "last_sync_status",
				"onUpdate:open": n[20] ||= (e) => a("filter", e ? "last_sync_status" : null)
			}, {
				default: i(() => [v("fieldset", Wl, [
					n[31] ||= v("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
					v("label", Gl, [v("input", {
						type: "radio",
						name: "team-sync",
						value: "",
						checked: !e.query.last_sync_status,
						onChange: n[17] ||= (e) => a("sync-status", "")
					}, null, 40, Kl), n[30] ||= v("span", null, "全部同步状态", -1)]),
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
						}, null, 40, ql),
						v("span", null, w(t.label), 1),
						l("last_sync_status", t.value) === null ? f("", !0) : (r(), A("small", Jl, w(l("last_sync_status", t.value)), 1))
					])), 64))
				]), v("div", Yl, [v("button", {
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
			]), u(J, {
				label: "最近同步",
				onStart: n[21] ||= (e) => a("resize", 7, e),
				onNudge: n[22] ||= (e) => a("nudge", 7, e)
			})]),
			n[32] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Zl = { class: "ui-col-check" }, Ql = ["aria-label", "checked"], $l = { "data-label": "工作区" }, eu = { class: "tm-workspace-identity" }, tu = { class: "tm-workspace-copy" }, nu = { class: "tm-workspace-title-row" }, ru = ["title"], iu = { class: "tm-workspace-sub" }, au = ["title"], ou = { class: "tm-workspace-sub" }, su = ["aria-label"], cu = { "data-label": "管理母号" }, lu = { class: "tm-cell-stack" }, uu = { class: "tm-cell-primary" }, du = ["title"], fu = { key: 1 }, pu = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, mu = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, hu = { "data-label": "已确认成员" }, gu = { class: "tm-metric-cell" }, _u = { "data-label": "待接受邀请" }, vu = { class: "tm-metric-cell" }, yu = { "data-label": "处理中" }, bu = { class: "tm-metric-cell" }, xu = { "data-label": "席位 / 上限" }, Su = { class: "tm-cell-stack" }, Cu = { class: "tm-cell-primary" }, wu = { class: "tm-cell-sub" }, Tu = { "data-label": "最近同步" }, Eu = { class: "tm-cell-stack" }, Du = { class: "tm-cell-primary" }, Ou = {
	key: 0,
	class: "tm-badge__dot"
}, ku = { class: "tm-cell-sub tm-tabular" }, Au = { "data-label": "操作" }, ju = { class: "tm-row-actions" }, Mu = ["disabled"], Nu = ["data-team-more"], Pu = /* @__PURE__ */ n({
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
			v("td", Zl, [v("input", {
				type: "checkbox",
				"aria-label": `选择工作区 ${S($)(e.team)}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.team.id, t.target.checked)
			}, null, 40, Ql)]),
			v("td", $l, [v("div", eu, [v("div", {
				class: "tm-workspace-avatar",
				style: D({ "--tm-hue": String(S(Fe)(e.team.workspace_id)) }),
				"aria-hidden": "true"
			}, w(S(Ie)(S($)(e.team))), 5), v("div", tu, [
				v("div", nu, [v("button", {
					type: "button",
					class: "tm-workspace-name-btn",
					title: S($)(e.team),
					onClick: o[1] ||= (t) => n("open-detail", e.team.id, "members")
				}, w(S($)(e.team)), 9, ru)]),
				v("div", iu, [v("span", {
					class: "tm-mono",
					title: e.team.workspace_id
				}, w(e.team.workspace_id), 9, au)]),
				v("div", ou, [v("span", { class: g(["tm-badge", a(S(pe)(e.team.availability?.status))]) }, w(S(fe)(e.team.availability?.status)), 3)]),
				e.team.last_sync_status === "failed" || S(me)(e.team) ? (r(), A("div", {
					key: 0,
					class: g(["tm-cell-sub tm-availability-reason", { "is-danger": e.team.last_sync_status === "failed" }])
				}, w(e.team.last_sync_status === "failed" ? S(he)(e.team) : S(me)(e.team)), 3)) : f("", !0),
				e.team.latest_sync_task?.task_id ? (r(), A("button", {
					key: 1,
					type: "button",
					class: "tm-link-btn tm-tabular",
					"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
					onClick: o[2] ||= (t) => n("task", e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
				}, " 同步任务 #" + w(e.team.latest_sync_task.task_id), 9, su)) : f("", !0)
			])])]),
			v("td", cu, [v("div", lu, [v("div", uu, [e.team.manager_account.id ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn",
				title: e.team.manager_account.email || void 0,
				onClick: o[3] ||= (t) => n("account", e.team.manager_account.id)
			}, w(e.team.manager_account.email || `#${e.team.manager_account.id}`), 9, du)) : (r(), A("span", fu, w(e.team.manager_account.email || "—"), 1))]), v("div", pu, [v("span", { class: g(["tm-badge", a(S(ce)(e.team.role))]) }, w(S(se)(e.team.role)), 3), e.team.manager_account.archived ? (r(), A("span", mu, "已归档")) : f("", !0)])])]),
			v("td", hu, [v("div", gu, [v("span", { class: g(["tm-metric-val", { "is-null": e.team.confirmed_member_count === null }]) }, w(S(ke)(e.team.confirmed_member_count, "待同步")), 3)])]),
			v("td", _u, [v("div", vu, [v("span", { class: g(["tm-metric-val", { "is-null": e.team.pending_invite_count === null }]) }, w(S(ke)(e.team.pending_invite_count, "待同步")), 3)])]),
			v("td", yu, [v("div", bu, [v("span", { class: g(["tm-metric-val", { "is-processing": (e.team.processing_count ?? 0) > 0 }]) }, w(S(ke)(e.team.processing_count, "—")), 3)])]),
			v("td", xu, [v("div", Su, [v("div", Cu, [v("span", null, w(S(Ae)(e.team).primary), 1)]), v("div", wu, [v("span", { class: g(["tm-badge", a(S(Ae)(e.team).tone)]) }, w(S(Ae)(e.team).secondary), 3)])])]),
			v("td", Tu, [v("div", Eu, [v("div", Du, [v("span", { class: g(["tm-badge", a(S(de)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), A("span", Ou)) : f("", !0), j(" " + w(S(ue)(e.team.last_sync_status)), 1)], 2)]), v("div", ku, w(e.team.last_synced_at ? e.formatDateTime(e.team.last_synced_at) : "暂无成功快照"), 1)])]),
			v("td", Au, [v("div", ju, [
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
				}, w(e.syncing ? "同步中" : "同步"), 9, Mu),
				u(S(ee), {
					open: e.visible && e.openActionId === e.team.id,
					modal: !1,
					"onUpdate:open": o[12] ||= (t) => n("menu", t ? e.team.id : null)
				}, {
					default: i(() => [u(S(ne), { "as-child": "" }, {
						default: i(() => [v("button", {
							type: "button",
							class: "tm-inline-menu-trigger",
							"data-team-more": e.team.id,
							"aria-label": "更多操作"
						}, "···", 8, Nu)]),
						_: 1
					}), u(S(te), null, {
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
}), Fu = ["aria-busy"], Iu = /* @__PURE__ */ n({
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = q({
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
			u(Xl, {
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
			v("tbody", null, [(r(!0), A(h, null, s(e.items, (t) => (r(), _(Pu, {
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
			]))), 128)), e.items.length ? f("", !0) : (r(), _(K, {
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
		], 4)], 40, Fu));
	}
}), Lu = ["aria-busy"], Ru = { class: "tm-dialog__head" }, zu = ["disabled"], Bu = {
	key: 0,
	class: "tm-cell-stack"
}, Vu = { class: "tm-field__hint tm-mono" }, Hu = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Uu = { class: "tm-banner__copy" }, Wu = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Gu = { class: "tm-dialog__foot-right" }, Ku = ["disabled"], qu = ["disabled"], Ju = /* @__PURE__ */ n({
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
		}, [v("div", Ru, [n[0] ||= v("div", null, [v("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), v("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: c.value,
			onClick: h
		}, "×", 8, zu)]), v("form", {
			class: "tm-dialog__body",
			onSubmit: x(g, ["prevent"])
		}, [
			e.team ? (r(), A("div", Bu, [v("strong", null, w(S($)(e.team)), 1), v("span", Vu, w(e.team.workspace_id), 1)])) : f("", !0),
			n[2] ||= v("div", { class: "tm-banner tm-banner--warning" }, [v("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, "将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。")], -1),
			l.value ? (r(), A("div", Hu, [v("div", Uu, w(l.value), 1)])) : f("", !0),
			v("div", Wu, [n[1] ||= v("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), v("div", Gu, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: c.value,
				onClick: h
			}, w(u.value ? "关闭并刷新" : "取消"), 9, Ku), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: c.value || !e.team || u.value
			}, w(c.value ? "删除中…" : "确认删除"), 9, qu)])])
		], 32)], 40, Lu));
	}
}), Yu = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, Xu = { class: "ui-list-count" }, Zu = { key: 0 }, Qu = { class: "tm-search-box" }, $u = ["disabled"], ed = ["disabled"], td = {
	key: 0,
	class: "ui-list-bulkbar"
}, nd = { class: "ui-list-bulkbar__count" }, rd = /* @__PURE__ */ n({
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
		let s = e, l = a, p = k(null), h = k(null), g = k(null), _ = k(null), y = null;
		function C() {
			h.value = null;
		}
		function T(e) {
			e.target instanceof Element && e.target.closest(".tm-list-menu__panel") || C();
		}
		c(() => {
			window.addEventListener("scroll", T, !0), window.addEventListener("resize", C);
		});
		let D = Dl(s, {
			closeMenu: C,
			closeFilters: () => {
				p.value = null;
			},
			onResult: (e) => {
				h.value && !e.some((e) => e.id === h.value) && C();
			},
			onHidden: () => {
				C(), g.value = null;
			}
		}), { query: O, searchDraft: M, loading: N, error: P, items: F, total: I, facets: L, selectedIds: R, pageSelected: z, pageIndeterminate: B, activeFilterChips: V, isFiltered: H, toggleSelectAllPage: K, toggleSelectRow: q, clearSelection: J, removeFilter: Y, clearAllFilters: ee, clearSearch: te, applyRoleFilter: X, applySyncStatusFilter: ne, handlePageChange: Z, handleSizeChange: re, fetchList: Q, submitSearch: ie } = D, { bulkSyncing: ae, syncingIds: oe, handleSyncOne: se, handleBulkSync: ce } = Ol(s, D);
		function le(e) {
			C(), s.callbacks.openTasksForTeam(e.id, $(e));
		}
		function ue(e) {
			C(), l("open-edit", e);
		}
		function de(e) {
			C(), l("open-change-manager", e);
		}
		function fe(e) {
			y = _.value?.querySelector(`[data-team-more="${e.id}"]`) ?? null, C(), g.value = { ...e };
		}
		function pe() {
			g.value = null, t(() => {
				s.visible && (y?.isConnected ? y : _.value?.querySelector(".ui-table-scroll"))?.focus(), y = null;
			});
		}
		async function me(e) {
			let t = g.value ? $(g.value) : e;
			D.removeDeleted(e), s.callbacks.notify(`已删除工作区「${t}」的本地管理记录`), await D.refreshAfterDelete();
		}
		return b(() => {
			window.removeEventListener("scroll", T, !0), window.removeEventListener("resize", C);
		}), n({ refresh: (e) => Q({
			silent: e?.silent,
			includeFacets: +!e?.silent
		}) }), (t, n) => (r(), A("div", {
			ref_key: "listRootRef",
			ref: _,
			class: "tm-root"
		}, [v("section", Yu, [
			u(G, { filtered: S(H) }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !S(R).size || S(ae),
						onClick: n[3] ||= (e) => void S(ce)()
					}, w(S(ae) ? "同步提交中…" : "同步选中"), 9, $u),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(N),
						onClick: n[4] ||= (e) => void S(Q)()
					}, w(S(N) ? "刷新中…" : "刷新"), 9, ed),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: n[5] ||= (e) => l("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: i(() => [
					v("span", Xu, [j(" 共 " + w(S(I).toLocaleString()) + " 个工作区 ", 1), S(R).size ? (r(), A("small", Zu, "已选 " + w(S(R).size) + " 项", 1)) : f("", !0)]),
					v("div", Qu, [
						n[18] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						o(v("input", {
							"onUpdate:modelValue": n[0] ||= (e) => d(M) ? M.value = e : null,
							type: "search",
							"aria-label": "搜索工作区",
							placeholder: "搜索名称 / workspace_id / 母号邮箱",
							onKeydown: n[1] ||= m(x((...e) => S(ie) && S(ie)(...e), ["prevent"]), ["enter"])
						}, null, 544), [[E, S(M)]]),
						S(M) ? (r(), A("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[2] ||= (...e) => S(te) && S(te)(...e)
						}, " × ")) : f("", !0)
					]),
					u(U, {
						items: S(V),
						onRemove: S(Y)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(R).size ? (r(), A("div", td, [v("span", nd, "已跨页选中 " + w(S(R).size) + " 个工作区", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[6] ||= (...e) => S(J) && S(J)(...e)
			}, " 清空选择 ")])) : f("", !0),
			u(Iu, {
				items: S(F),
				query: S(O),
				facets: S(L),
				"selected-ids": S(R),
				"syncing-ids": S(oe),
				loading: S(N),
				error: S(P),
				"is-filtered": S(H),
				visible: e.visible,
				"open-filter": p.value,
				"open-action-id": h.value,
				"delete-open": !!g.value,
				"page-selected": S(z),
				"page-indeterminate": S(B),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: S(K),
				onSelect: S(q),
				onRole: S(X),
				onSyncStatus: S(ne),
				onFilter: n[7] ||= (e) => p.value = e,
				onCloseMenu: C,
				onRefresh: n[8] ||= (e) => void S(Q)(),
				onClearFilters: S(ee),
				onOpenBind: n[9] ||= (e) => l("open-bind"),
				onOpenDetail: n[10] ||= (e, t) => l("open-detail", e, t),
				onOpenJoin: n[11] ||= (e) => l("open-join", e),
				onSync: n[12] ||= (e) => void S(se)(e),
				onMenu: n[13] ||= (e) => h.value = e,
				onTasks: le,
				onEdit: ue,
				onChangeManager: de,
				onDelete: fe,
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
			u(W, {
				page: S(O).page,
				size: S(O).page_size,
				total: S(I),
				busy: S(N),
				label: "Team 工作区列表分页",
				"onUpdate:page": S(Z),
				"onUpdate:size": S(re)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]), u(Ju, {
			api: e.api,
			team: g.value,
			open: !!g.value,
			visible: e.visible,
			onClose: pe,
			onDeleted: n[16] ||= (e) => void me(e),
			onConflict: n[17] ||= (e) => void S(Q)({ silent: !0 })
		}, null, 8, [
			"api",
			"team",
			"open",
			"visible"
		])], 512));
	}
}), id = { class: "tm-page-shell" }, ad = /* @__PURE__ */ n({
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
	setup(e, { expose: n }) {
		let i = e;
		function a(e) {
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
		let s = a(i.initialNavigation), c = k(i.initialVisible), l = k(s.view), d = k(s.team_id ?? null), p = k(s.section ?? "members"), m = k({}), h = C(() => d.value && m.value[d.value] || ""), g = k(0), v = y(null), b = k(null), x = k(null), S = k(!1), w = k("bind"), T = y(null), E = k(!1), D = y(null), j = k(!1), M = y(null), N = k(!1), F = y(null), I = y(null), L = k(!1), R = y(null);
		function z(e = d.value) {
			if (!e) return;
			let t = { ...m.value };
			delete t[e], m.value = t;
		}
		function B() {
			return l.value === "detail" && d.value ? {
				tab: "teams",
				view: "detail",
				team_id: d.value,
				section: p.value
			} : {
				tab: "teams",
				view: "list"
			};
		}
		function V(e, n = "push", r = {}) {
			let o = a(e), s = l.value === "list";
			(o.view !== "detail" || o.team_id !== R.value?.id) && (L.value = !1), o.view === "detail" && o.team_id ? (s && typeof window < "u" && (g.value = window.scrollY || 0), l.value = "detail", d.value = o.team_id, p.value = o.section ?? "members", typeof window < "u" && s && t(() => window.scrollTo({ top: 0 }))) : (l.value = "list", d.value = null, p.value = "members", m.value = {}, v.value = null, t(() => {
				typeof window < "u" && window.scrollTo({ top: g.value }), b.value?.refresh({ silent: !0 });
			})), r.emit !== !1 && i.callbacks.onNavigation(B(), n);
		}
		function H(e, t = "members") {
			z(e), V({
				view: "detail",
				team_id: e,
				section: t
			}, "push");
		}
		function U() {
			V({ view: "list" }, "push");
		}
		function W(e) {
			p.value !== e && (p.value = e, i.callbacks.onNavigation(B(), "replace"));
		}
		function G() {
			w.value = "bind", T.value = null, S.value = !0;
		}
		function K(e) {
			w.value = "change_manager", T.value = e, S.value = !0;
		}
		function q(e) {
			D.value = e, E.value = !0;
		}
		function J(e) {
			M.value = e, j.value = !0;
		}
		function Y(e) {
			R.value = e, L.value = !0;
		}
		function ee(e) {
			F.value = e.targetTeamId && v.value?.id === e.targetTeamId ? v.value : null, I.value = e, N.value = !0;
		}
		function te(e) {
			let t = M.value;
			j.value = !1, t && (F.value = t, I.value = {
				mode: "explicit",
				accountIds: e.accountIds,
				expectedEmails: e.expectedEmails,
				targetTeamId: t.id
			}, N.value = !0);
		}
		function X(e) {
			S.value = !1, b.value?.refresh({ silent: !0 }), V({
				view: "detail",
				team_id: e.id,
				section: "members"
			}, "push");
		}
		function ne(e) {
			S.value = !1, re(e);
		}
		function Z(e) {
			S.value = !1, V({
				view: "detail",
				team_id: e,
				section: "members"
			}, "push");
		}
		function re(e) {
			E.value = !1, D.value?.id === e.id && (D.value = e), v.value?.id === e.id && (v.value = e), F.value?.id === e.id && (F.value = e), M.value?.id === e.id && (M.value = e), R.value?.id === e.id && (R.value = e), l.value === "detail" && d.value === e.id && x.value?.updateTeamSnapshot(e), b.value?.refresh({ silent: !0 });
		}
		function Q() {
			l.value === "detail" && d.value && x.value?.refresh({ silent: !0 }), b.value?.refresh({ silent: !0 });
		}
		function ie(e, t) {
			m.value = {
				...m.value,
				[t]: e.id
			}, l.value === "detail" && d.value === t && x.value?.refreshAll(), b.value?.refresh({ silent: !0 });
		}
		function $(e, n) {
			l.value === "detail" && d.value === n && (L.value = !1, m.value = {
				...m.value,
				[n]: e.id
			}, V({
				view: "detail",
				team_id: n,
				section: "invitations"
			}, "replace"), t(() => x.value?.refreshAll()), b.value?.refresh({ silent: !0 }));
		}
		function ae() {
			S.value = !1, E.value = !1, j.value = !1, N.value = !1, L.value = !1;
		}
		function oe(e) {
			c.value = e;
		}
		async function se() {
			l.value === "detail" && d.value ? x.value?.refreshAll() : await b.value?.refresh();
		}
		return n({
			setVisible: oe,
			navigate: V,
			navigationState: B,
			openJoinFromAccounts: ee,
			openBindModal: G,
			closeDialogs: ae,
			refresh: se
		}), (t, n) => (r(), A("div", id, [
			o(u(rd, {
				ref_key: "listRef",
				ref: b,
				api: e.api,
				visible: c.value && l.value === "list",
				callbacks: e.callbacks,
				onOpenDetail: H,
				onOpenBind: G,
				onOpenEdit: q,
				onOpenChangeManager: K,
				onOpenJoin: J
			}, null, 8, [
				"api",
				"visible",
				"callbacks"
			]), [[O, l.value === "list"]]),
			l.value === "detail" && d.value ? (r(), _(Es, {
				key: 0,
				ref_key: "detailRef",
				ref: x,
				api: e.api,
				"team-id": d.value,
				section: p.value,
				visible: c.value && l.value === "detail",
				callbacks: e.callbacks,
				"join-request-id": h.value,
				onBack: U,
				"onUpdate:section": W,
				onOpenEdit: q,
				onOpenChangeManager: K,
				onOpenJoin: J,
				onOpenExternalInvite: Y,
				onTeamLoaded: n[0] ||= (e) => v.value = e,
				onClearJoinRequest: n[1] ||= (e) => z()
			}, null, 8, [
				"api",
				"team-id",
				"section",
				"visible",
				"callbacks",
				"join-request-id"
			])) : f("", !0),
			u(tn, {
				open: S.value,
				api: e.api,
				mode: w.value,
				team: T.value,
				visible: c.value,
				onClose: n[2] ||= (e) => S.value = !1,
				onBound: X,
				onManagerUpdated: ne,
				onOpenExistingTeam: Z,
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"mode",
				"team",
				"visible",
				"onNotify"
			]),
			u(qs, {
				open: E.value,
				api: e.api,
				team: D.value,
				visible: c.value,
				onClose: n[3] ||= (e) => E.value = !1,
				onUpdated: re,
				onConflict: Q,
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onNotify"
			]),
			u(fr, {
				open: j.value,
				api: e.api,
				team: M.value,
				visible: c.value,
				onClose: n[4] ||= (e) => j.value = !1,
				onConfirmCandidates: te,
				onOpenAdvancedInAccounts: n[5] ||= (t) => {
					j.value = !1, e.callbacks.openAccountsCandidateMode(t);
				},
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onNotify"
			]),
			u(El, {
				open: N.value,
				api: e.api,
				"initial-team": F.value,
				target: I.value,
				visible: c.value,
				"format-date-time": e.callbacks.formatDateTime,
				onClose: n[6] ||= (e) => N.value = !1,
				onSubmitted: ie,
				onOpenTask: n[7] ||= (t, n) => e.callbacks.openTask(t, n),
				onOpenTeamDetail: n[8] ||= (e) => {
					N.value = !1, V({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: re,
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"initial-team",
				"target",
				"visible",
				"format-date-time",
				"onNotify"
			]),
			u(ic, {
				open: L.value,
				api: e.api,
				team: R.value,
				visible: c.value,
				onClose: n[9] ||= (e) => L.value = !1,
				onSubmitted: $,
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onNotify"
			])
		]));
	}
});
// src/teams.ts
function od(e, t) {
	let n = t.api ?? L(), r = T(ad, {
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
export { od as mountTeams };
