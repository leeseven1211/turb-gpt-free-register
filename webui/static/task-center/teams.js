import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, Q as l, S as u, Z as d, _ as f, a as p, c as m, d as h, dt as g, g as _, h as v, it as y, j as b, l as x, lt as S, m as C, mt as w, n as T, o as E, pt as D, s as O, tt as k, v as A, x as j, y as M } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { a as N, i as P, o as F, r as I, t as L } from "./teams-CMgkRdWA.js";
import { t as ee } from "./useNativeDialog-DfoB6vAx.js";
import { t as R } from "./errorLabels-BBfo7YJe.js";
import { r as z, t as B } from "./ListFilterSummary-DYPOWdLS.js";
import { t as V } from "./ListPagination-JnIXFJcm.js";
import { t as te } from "./ListToolbar-BhIFtclu.js";
import { t as H } from "./TableState-0Tih13KL.js";
import { n as U, t as W } from "./ColumnResizer-a0P1Gypo.js";
import { t as G } from "./ListResult-V97G8jWC.js";
import { n as K } from "./tasks-CZxXcv3L.js";
import { i as q } from "./taskIds-BlchWwUp.js";
import { i as ne, n as J, r as re, t as ie } from "./PopoverTrigger-CyZVnFyy.js";
// src/features/teams/contracts.ts
function Y(e) {
	return e.membership_state === "joined" && !!e.remote_user_id;
}
function ae(e, t) {
	return e.membership_state === "left" ? "成员已退出，可在任务中心查看结果或重试" : e.membership_state === "joined" ? e.account ? t && e.account.id === t ? "请先更换管理母号，再退出当前管理母号" : e.remote_user_id ? "" : "缺少远端用户标识，请先同步核验" : "外部账号未关联本地账号，无法执行退出" : "成员关系待确认，请先同步核验";
}
// src/features/teams/statusLabels.ts
var X = Object.freeze({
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
function oe(e, t) {
	let n = String(e || t?.code || "").trim();
	return X[n] || (n ? R({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function Z(e) {
	return e.display_name || e.name || e.workspace_id;
}
function se(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var Q = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function ce(e) {
	return Q[e] || "待核验";
}
function le(e) {
	return e === "owner" ? "active" : e === "admin" ? "success" : e === "unknown" ? "warning" : "neutral";
}
var ue = Object.freeze({
	never: "未同步",
	queued: "排队同步",
	running: "同步中",
	success: "已同步",
	partial_success: "部分同步",
	failed: "同步失败",
	interrupted: "同步中断"
});
function de(e) {
	return ue[e || "never"] || "待同步";
}
function fe(e) {
	return e === "success" ? "success" : e === "queued" || e === "running" ? "active" : e === "failed" ? "danger" : e === "partial_success" || e === "interrupted" ? "warning" : "neutral";
}
function pe(e) {
	return {
		available: "工作区可用",
		deactivated: "工作区已停用",
		unavailable: "工作区不可用",
		unknown: "可用性待核验"
	}[e || "unknown"] || "可用性待核验";
}
function me(e) {
	return e === "available" ? "success" : e === "deactivated" ? "danger" : e === "unavailable" ? "warning" : "neutral";
}
function he(e) {
	let t = e.availability;
	return t?.message?.trim() || (t?.reason_code ? oe(t.reason_code) : "");
}
function ge(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? oe(t.code) : "") || he(e) || "同步任务未返回失败原因，请查看最近同步任务";
}
var _e = Object.freeze({
	joined: "已加入",
	left: "已退出",
	unconfirmed: "待确认"
});
function ve(e) {
	return _e[e || "unconfirmed"] || "待确认";
}
function ye(e) {
	return e === "joined" ? "success" : e === "left" ? "danger" : "warning";
}
var be = Object.freeze({
	not_sent: "未发邀请",
	pending: "待接受邀请",
	accepted: "邀请已接受",
	revoked: "邀请已撤回",
	expired: "邀请已过期",
	unconfirmed: "邀请待确认"
});
function xe(e) {
	return be[e || "unconfirmed"] || "邀请待确认";
}
var Se = Object.freeze({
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
}), Ce = /* @__PURE__ */ new Set([
	"queued",
	"running",
	"waiting",
	"cancelling",
	"settling",
	"stopping"
]);
function we(e) {
	return Se[e || "none"] || "状态待核对";
}
function Te(e) {
	return e === "success" ? "success" : Ce.has(e || "") ? "active" : e === "failed" || e === "deactivated" ? "danger" : e === "partial_success" || e === "interrupted" || e === "unsupported" ? "warning" : "neutral";
}
var Ee = Object.freeze({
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
function De(e) {
	return e ? Ee[e] || e : "尚无活跃阶段";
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
var Oe = Object.freeze({
	purchased_seats: "已购席位",
	planned_member_limit: "本地计划上限",
	unavailable: "席位待确认"
});
function ke(e) {
	return Oe[e || "unavailable"] || "席位待确认";
}
function $(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function Ae(e) {
	let t = se(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function je(e) {
	return {
		primary: xe(e.invitation_state),
		secondary: `成员：${ve(e.membership_state)}`,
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
		}[t.status] : void 0) || we(t.status),
		secondary: [De(t.stage), t.waiting_reason_code ? oe(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: Te(t.status)
	};
}
function Pe(e) {
	let t = e.latest_execution, n = t.error_info;
	return n ? {
		label: oe(n.code, n),
		secondary: n.code,
		detail: n.message,
		tone: "danger"
	} : t.waiting_reason_code ? {
		label: oe(t.waiting_reason_code),
		secondary: "等待处理",
		detail: "",
		tone: "warning"
	} : e.membership_state === "joined" ? {
		label: "已确认入组",
		secondary: "",
		detail: "",
		tone: "success"
	} : Ce.has(t.status) ? {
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
		ee(l, () => i.open && i.visible, () => i.visible);
		let u = k(""), d = k(!1), p = k(""), _ = k([]), y = k(null), T = k({}), D = k(!1), O = k(""), M = k(null), L = k(!1), R = k(""), z = k(""), B = k(Date.now()), V = k(""), te = k(""), H = k(""), U = k(!1), W = k(null), G = k(!1), K = null, q = null, ne = null, J = !1, re = null, ie = null, Y = null, ae = 0, X = C(() => i.open && i.visible), Z = C(() => i.mode === "change_manager"), se = C(() => _.value.find((e) => e.id === y.value) ?? null), Q = C(() => L.value || M.value?.status === "queued" || M.value?.status === "running"), ue = C(() => {
			if (G.value) return !0;
			if (!M.value || !M.value.expires_at) return !1;
			let e = Date.parse(M.value.expires_at);
			return Number.isFinite(e) && e <= B.value;
		}), de = C(() => M.value?.workspaces.find((e) => e.workspace_id === z.value) ?? null), fe = C(() => {
			let e = M.value;
			if (!e) return -1;
			if (e.status === "success" || e.stage === "complete") return n.length;
			let t = n.findIndex((t) => t.key === e.stage);
			return t >= 0 ? t : e.status === "queued" ? 0 : 1;
		}), pe = C(() => {
			if (U.value || Q.value || ue.value || !M.value || M.value.status !== "success" || M.value.manager_account.id !== y.value) return !1;
			let e = de.value;
			return !(!e || !Ae(e) || Z.value && !i.team);
		});
		function me() {
			re !== null && (window.clearTimeout(re), re = null), ie !== null && (window.clearInterval(ie), ie = null), Y !== null && (window.clearTimeout(Y), Y = null);
		}
		function he() {
			re !== null && (window.clearTimeout(re), re = null), q &&= (q.abort(), null), L.value = !1;
		}
		function ge() {
			Y !== null && (window.clearTimeout(Y), Y = null), K &&= (K.abort(), null);
		}
		function _e() {
			ne?.abort(), ne = null, D.value = !1;
		}
		function ve() {
			ge(), he(), _e(), me(), u.value = "", d.value = !1, p.value = "", _.value = [], T.value = {}, J = !1, O.value = "", y.value = null, M.value = null, R.value = "", z.value = "", V.value = "", te.value = "", H.value = "", W.value = null, G.value = !1, B.value = Date.now();
		}
		function ye(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		async function be() {
			if (!X.value || J || ne) return;
			let e = new AbortController(), t = ae;
			ne = e, D.value = !0, O.value = "";
			let n = () => t === ae && ne === e && X.value && !e.signal.aborted;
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
				T.value = a, J = !0;
			} catch (e) {
				if (!n()) return;
				O.value = e instanceof Error ? e.message : "读取本地关联失败";
			} finally {
				n() && (ne = null, D.value = !1);
			}
		}
		function xe(e) {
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
		async function Se() {
			if (!X.value) return;
			ge();
			let e = new AbortController();
			K = e, d.value = !0, p.value = "";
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
				if (e.signal.aborted || K !== e || !X.value) return;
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
						team_memberships: xe(t.team_memberships)
					});
				}
				_.value = o, !y.value && o.length === 1 && !Te(o[0]) && (y.value = o[0].id);
			} catch (t) {
				if (ye(t) || e.signal.aborted || K !== e) return;
				p.value = t instanceof Error ? t.message : "加载账号列表失败";
			} finally {
				K === e && (K = null, d.value = !1);
			}
		}
		function Ce() {
			Y !== null && window.clearTimeout(Y), Y = window.setTimeout(() => {
				Y = null, Se();
			}, 260);
		}
		function we() {
			u.value = "", Se();
		}
		function Te(e) {
			return Z.value && i.team?.manager_account.id === e.id;
		}
		function Ee(e) {
			Q.value || U.value || (y.value !== e && (he(), ie !== null && (window.clearInterval(ie), ie = null), M.value = null, R.value = "", z.value = "", G.value = !1), y.value = e, H.value = "", W.value = null);
		}
		function De(e) {
			let t = e.workspaces || [];
			if (Z.value) {
				let e = t.find((e) => Ae(e));
				z.value = e?.workspace_id ?? "";
				return;
			}
			if (e.suggested_workspace_id && t.some((t) => t.workspace_id === e.suggested_workspace_id && Ae(t))) {
				z.value = e.suggested_workspace_id;
				return;
			}
			let n = t.filter(Ae);
			z.value = n.length === 1 ? n[0].workspace_id : "";
		}
		function Oe() {
			ie === null && (ie = window.setInterval(() => {
				B.value = Date.now();
			}, 5e3));
		}
		async function ke(e, t) {
			if (X.value && !t.signal.aborted) try {
				let n = await i.api.getBindingProbe(e, t.signal);
				if (t.signal.aborted || !X.value) return;
				if (M.value = n, B.value = Date.now(), n.status === "queued" || n.status === "running") {
					re = window.setTimeout(() => {
						re = null, ke(e, t);
					}, 1500);
					return;
				}
				L.value = !1, n.status === "success" ? (De(n), Oe()) : (n.status === "failed" || n.status === "interrupted" || n.status === "cancelled") && (R.value = n.error_info?.message || oe(n.error_info?.code) || "工作区核验失败");
			} catch (e) {
				if (ye(e) || t.signal.aborted) return;
				L.value = !1, R.value = e instanceof N || e instanceof Error ? e.message : "轮询探测状态失败";
			}
		}
		async function $(e) {
			let t = e ?? y.value;
			if (!t || U.value) return;
			y.value = t, he();
			let n = new AbortController();
			q = n, L.value = !0, R.value = "", H.value = "", W.value = null, G.value = !1, z.value = "", M.value = null;
			try {
				let e = await i.api.createBindingProbe({
					manager_account_id: P(t, "管理母号 ID"),
					...Z.value && i.team ? { target_workspace_id: i.team.workspace_id } : {}
				}, n.signal);
				if (n.signal.aborted || !X.value) return;
				await ke(e.probe_id, n);
			} catch (e) {
				if (ye(e) || n.signal.aborted) return;
				L.value = !1, R.value = e instanceof N || e instanceof Error ? e.message : "发起绑定探测失败";
			}
		}
		function Ae(e) {
			return e.workspace_type === "team" && e.can_manage === !0 && (!Z.value || e.workspace_id === i.team?.workspace_id);
		}
		function je(e) {
			!Ae(e) || U.value || ue.value || (z.value = e.workspace_id, H.value = "", W.value = null);
		}
		function Me(e) {
			return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
		}
		function Ne(e) {
			return e.workspace_type === "team" ? e.can_manage === !0 ? Z.value && e.workspace_id !== i.team?.workspace_id ? "更换母号仅核验当前工作区" : "当前工作区不可选" : "母号管理权限尚未确认" : "尚未确认是 Team 工作区";
		}
		function Pe(e) {
			let t = fe.value;
			return M.value?.status === "success" || e < t ? { "is-done": !0 } : e === t && Q.value ? { "is-current": !0 } : {};
		}
		function Fe() {
			let e = te.value.trim();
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
			if (!X.value || !pe.value || !M.value || !de.value) return;
			let e = ae, t = () => e === ae && i.open, n = M.value, r = de.value, a = i.team;
			if (H.value = "", W.value = null, !Z.value) {
				let e = V.value.trim();
				if (e.length > 120) {
					H.value = "本地显示别名不能超过 120 个字符";
					return;
				}
				let a = Fe();
				if (!a.ok) {
					H.value = a.message;
					return;
				}
				U.value = !0;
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
							G.value = !0, H.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						if (e.code === "team_already_bound") {
							let t = I(e.details.existing_team_id);
							W.value = t, H.value = e.message || "该工作区已在本地绑定，可直接打开已有 Team";
							return;
						}
						H.value = e.message || oe(e.code);
					} else H.value = e instanceof Error ? e.message : "绑定工作区失败";
				} finally {
					t() && (U.value = !1);
				}
			} else if (a) {
				U.value = !0;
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
							G.value = !0, H.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						H.value = e.message || oe(e.code);
					} else H.value = e instanceof Error ? e.message : "更换管理母号失败";
				} finally {
					t() && (U.value = !1);
				}
			}
		}
		function Le() {
			U.value || (ge(), he(), _e(), c("close"));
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
			++ae, U.value = !1, ve(), X.value && (Se(), be());
		}, {
			immediate: !0,
			flush: "sync"
		}), a(X, (e) => {
			if (!e) ge(), he(), _e(), me();
			else if (K || Se(), be(), M.value?.status === "queued" || M.value?.status === "running") {
				let e = new AbortController();
				q = e, L.value = !0, ke(M.value.id, e);
			} else M.value?.status === "success" && (B.value = Date.now(), Oe());
		}, { flush: "sync" }), b(() => {
			++ae, ge(), he(), _e(), me();
		}), (t, i) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": U.value || Q.value,
			onCancel: x(Le, ["prevent"]),
			onClick: tn
		}, [
			v("div", ze, [v("div", null, [
				v("p", Be, w(Z.value ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				v("h3", Ve, w(Z.value ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				v("p", He, [Z.value && e.team ? (r(), A(h, { key: 0 }, [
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
				disabled: U.value,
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
							disabled: U.value,
							onInput: Ce,
							onKeydown: m(x(Se, ["prevent"]), ["enter"])
						}, null, 40, Ye), [[E, u.value]]),
						u.value ? (r(), A("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: we
						}, " × ")) : f("", !0)
					])]),
					p.value ? (r(), A("div", Xe, [v("div", Ze, w(p.value), 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: Se
					}, "重试")])) : f("", !0),
					D.value ? (r(), A("div", Qe, " 正在读取本地管理母号关联… ")) : f("", !0),
					O.value ? (r(), A("div", $e, [v("div", et, "读取本地管理母号关联失败：" + w(O.value) + "，暂未取得完整关联。", 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: be
					}, "重试关联读取")])) : f("", !0),
					v("div", {
						class: "tm-candidate-list",
						style: { "max-height": "210px" },
						"aria-busy": d.value
					}, [d.value && !_.value.length ? (r(), A("div", nt, " 正在搜索本地账号… ")) : _.value.length ? f("", !0) : (r(), A("div", rt, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (r(!0), A(h, null, s(_.value, (e) => (r(), A("div", {
						key: e.id,
						class: g(["tm-candidate-row", { "is-selected": y.value === e.id }]),
						style: { cursor: "pointer" },
						onClick: (t) => Ee(e.id)
					}, [v("div", at, [v("input", {
						type: "radio",
						name: "tm_bind_manager_account",
						checked: y.value === e.id,
						"aria-label": `选择母号 ${e.email}`,
						onChange: (t) => Ee(e.id)
					}, null, 40, ot), v("div", st, [
						v("div", ct, [
							v("span", null, w(e.email), 1),
							v("span", lt, "#" + w(e.id), 1),
							e.archived ? (r(), A("span", ut, "已归档")) : f("", !0),
							v("span", dt, w(e.account_status), 1),
							Te(e) ? (r(), A("span", ft, "当前母号")) : f("", !0)
						]),
						T.value[e.id]?.length ? (r(), A("div", pt, [i[12] ||= v("span", null, "本地管理母号：", -1), (r(!0), A(h, null, s(T.value[e.id], (e) => (r(), A("span", {
							key: e.id,
							class: "acc-team-pill"
						}, w(e.display_name || e.name || e.workspace_id), 1))), 128))])) : f("", !0),
						e.team_memberships.length ? (r(), A("div", mt, [i[13] ||= v("span", null, "已关联 Team：", -1), (r(!0), A(h, null, s(e.team_memberships, (e) => (r(), A("span", {
							key: `${e.team_id}:${e.workspace_id}`,
							class: "acc-team-pill"
						}, w(e.display_name || e.name || `Team #${e.team_id}`) + " · " + w(S(ce)(e.role)), 1))), 128))])) : f("", !0)
					])]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: Q.value || U.value,
						onClick: x((t) => $(e.id), ["stop"])
					}, w(Q.value && y.value === e.id ? "探测中…" : "探测并核验工作区"), 9, ht)], 10, it))), 128))], 8, tt),
					se.value ? (r(), A("div", gt, [v("span", _t, [
						i[14] ||= j(" 已选账号：", -1),
						v("strong", null, w(se.value.email), 1),
						j("（#" + w(se.value.id) + "） ", 1)
					]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary tm-btn--sm",
						disabled: Q.value || U.value,
						onClick: i[1] ||= (e) => $()
					}, w(Q.value ? "正在探测工作区…" : "探测并核验工作区"), 9, vt)])) : f("", !0)
				]),
				M.value || L.value || R.value ? (r(), A("section", yt, [
					i[15] ||= v("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
					v("div", bt, [(r(), A(h, null, s(n, (e, t) => v("div", {
						key: e.key,
						class: g(["tm-probe-step", Pe(t)])
					}, [v("span", xt, w(Pe(t)["is-done"] ? "✓" : t + 1), 1), v("span", null, w(e.label), 1)], 2)), 64))]),
					R.value ? (r(), A("div", St, [v("div", Ct, [v("span", null, w(R.value), 1)]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: !y.value || Q.value || U.value,
						onClick: i[2] ||= (e) => $()
					}, " 重新探测 ", 8, wt)])) : f("", !0)
				])) : f("", !0),
				M.value && M.value.status === "success" && ue.value ? (r(), A("div", Tt, [i[16] ||= v("div", { class: "tm-banner__copy" }, [v("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: !y.value || Q.value || U.value,
					onClick: i[3] ||= (e) => $()
				}, " 重新探测 ", 8, Et)])) : f("", !0),
				M.value && M.value.status === "success" ? (r(), A("section", Dt, [v("div", Ot, [i[17] ||= v("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), v("span", kt, " 核验账号：" + w(M.value.manager_account.email || `#${M.value.manager_account.id}`), 1)]), M.value.workspaces.length ? (r(), A("div", jt, [(r(!0), A(h, null, s(M.value.workspaces, (e) => (r(), A("div", {
					key: e.workspace_id,
					class: g(["tm-workspace-option", {
						"is-selected": z.value === e.workspace_id,
						"is-disabled": !Ae(e) || ue.value
					}]),
					role: "radio",
					"aria-checked": z.value === e.workspace_id,
					"aria-disabled": !Ae(e) || ue.value,
					onClick: (t) => je(e)
				}, [v("div", Nt, [v("input", {
					type: "radio",
					name: "tm_probe_workspace",
					checked: z.value === e.workspace_id,
					disabled: !Ae(e) || ue.value || U.value,
					style: { "margin-top": "3px" },
					onChange: (t) => je(e)
				}, null, 40, Pt), v("div", Ft, [
					v("div", It, [
						v("span", null, w(e.name || e.workspace_id), 1),
						v("span", Lt, w(e.workspace_id), 1),
						v("span", Rt, w(e.workspace_type === "team" ? "Team" : e.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
						v("span", { class: g(["tm-badge", `tm-badge--${S(le)(e.role)}`]) }, w(S(ce)(e.role)), 3),
						v("span", { class: g(["tm-badge", e.can_manage === !0 ? "tm-badge--success" : e.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, w(e.can_manage === !0 ? "可管理" : e.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
					]),
					v("div", zt, [v("span", null, w(Me(e.purchased_seats)), 1)]),
					Ae(e) ? f("", !0) : (r(), A("div", Bt, " 不可选原因：" + w(Ne(e)), 1))
				])])], 10, Mt))), 128))])) : (r(), A("div", At, [...i[18] ||= [v("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : f("", !0),
				!Z.value && M.value && M.value.status === "success" && de.value ? (r(), A("section", Vt, [
					i[24] ||= v("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
					de.value.purchased_seats === null ? (r(), A("div", Ht, [...i[19] ||= [v("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : f("", !0),
					v("div", Ut, [v("label", Wt, [
						i[20] ||= v("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
						o(v("input", {
							"onUpdate:modelValue": i[4] ||= (e) => V.value = e,
							type: "text",
							maxlength: "120",
							placeholder: de.value.name || "留空则使用远端工作区名称",
							disabled: U.value
						}, null, 8, Gt), [[E, V.value]]),
						i[21] ||= v("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
					]), v("label", Kt, [
						i[22] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
						o(v("input", {
							"onUpdate:modelValue": i[5] ||= (e) => te.value = e,
							type: "text",
							inputmode: "numeric",
							placeholder: "正整数（含母号），留空不设上限",
							disabled: U.value
						}, null, 8, qt), [[E, te.value]]),
						i[23] ||= v("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
					])])
				])) : f("", !0),
				H.value ? (r(), A("div", Jt, [v("div", Yt, w(H.value), 1), W.value ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: i[6] ||= (e) => c("openExistingTeam", W.value)
				}, " 打开已绑定 Team ")) : f("", !0)])) : f("", !0)
			]),
			v("div", Xt, [v("span", Zt, [Z.value ? (r(), A(h, { key: 0 }, [j(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (r(), A(h, { key: 1 }, [j(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), v("div", Qt, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: U.value,
				onClick: Le
			}, " 取消 ", 8, $t), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !pe.value,
				onClick: Ie
			}, w(U.value ? "提交中…" : Z.value ? "确认更换母号" : "确认绑定工作区"), 9, en)])])
		], 40, Re));
	}
});
// src/features/teams/teamCandidatePickerState.ts
function nn(e) {
	return e instanceof DOMException && e.name === "AbortError";
}
function rn(e) {
	return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? oe(e.reason_code) : an(e.category).label;
}
function an(e) {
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
function on(e) {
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
			if (nn(e) || t.signal.aborted) return;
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
function sn(t) {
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
function cn(e, t, n, r) {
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
				reason: rn(t)
			}) : (n(t.account.id, t.account.email), o++);
			c.value = s.length || l.length || d.length ? {
				matchedIneligible: s,
				notFound: l,
				ambiguous: d
			} : null, o > 0 ? r(`已解析并勾选 ${o} 个可选账号`) : c.value || r("没有可勾选的账号");
		} catch (e) {
			if (nn(e) || u.signal.aborted) return;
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
var ln = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, un = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, dn = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, fn = /* @__PURE__ */ n({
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
		return (e, t) => (r(), A(h, null, [v("div", ln, [v("div", un, [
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
		}, w(p.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]), v("div", dn, [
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
}), pn = { style: {
	padding: "12px 14px",
	border: "1px solid var(--ui-color-border)",
	"border-radius": "9px",
	background: "var(--ui-color-surface-subtle)",
	display: "grid",
	gap: "10px"
} }, mn = { class: "tm-field" }, hn = ["disabled"], gn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, _n = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, vn = {
	key: 1,
	class: "tm-field__hint"
}, yn = ["disabled"], bn = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, xn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, Sn = { key: 0 }, Cn = { key: 1 }, wn = { key: 2 }, Tn = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, En = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, Dn = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, On = { class: "tm-mono" }, kn = [
	"checked",
	"disabled",
	"onChange"
], An = { class: "tm-mono" }, jn = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Mn = {
	key: 1,
	class: "tm-field__hint"
}, Nn = /* @__PURE__ */ n({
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
		return (t, n) => (r(), A("section", pn, [
			v("div", mn, [n[2] ||= v("div", { style: {
				display: "flex",
				"align-items": "center",
				"justify-content": "space-between",
				gap: "8px"
			} }, [v("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), v("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), o(v("textarea", {
				"onUpdate:modelValue": n[0] ||= (e) => a.value = e,
				rows: "3",
				placeholder: "例如：\nuser-a@example.com\n1024, 1025",
				disabled: e.resolving
			}, null, 8, hn), [[E, a.value]])]),
			v("div", gn, [e.resolveError ? (r(), A("span", _n, w(e.resolveError), 1)) : (r(), A("span", vn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), v("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: e.resolving,
				onClick: n[1] ||= (e) => i("resolve")
			}, w(e.resolving ? "解析中…" : "解析并勾选"), 9, yn)]),
			e.resolveSummary ? (r(), A("div", bn, [
				v("div", xn, [
					e.resolveSummary.matchedIneligible.length ? (r(), A("span", Sn, [
						n[3] ||= j(" 不可选跳过：", -1),
						v("strong", null, w(e.resolveSummary.matchedIneligible.length), 1),
						n[4] ||= j(" 个 ", -1)
					])) : f("", !0),
					e.resolveSummary.notFound.length ? (r(), A("span", Cn, [
						n[5] ||= j(" 未找到：", -1),
						v("strong", null, w(e.resolveSummary.notFound.length), 1),
						n[6] ||= j(" 项 ", -1)
					])) : f("", !0),
					e.resolveSummary.ambiguous.length ? (r(), A("span", wn, [
						n[7] ||= j(" 同名冲突：", -1),
						v("strong", null, w(e.resolveSummary.ambiguous.length), 1),
						n[8] ||= j(" 项 ", -1)
					])) : f("", !0)
				]),
				e.resolveSummary.matchedIneligible.length ? (r(), A("div", Tn, [n[9] ||= v("strong", null, "不可选明细：", -1), (r(!0), A(h, null, s(e.resolveSummary.matchedIneligible, (e) => (r(), A("div", { key: `skip:${e.account_id}` }, w(e.email) + " (#" + w(e.account_id) + ") — " + w(e.reason), 1))), 128))])) : f("", !0),
				e.resolveSummary.notFound.length ? (r(), A("div", En, " 未找到项：" + w(e.resolveSummary.notFound.join("、")), 1)) : f("", !0),
				e.resolveSummary.ambiguous.length ? (r(), A("div", Dn, [n[11] ||= v("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (r(!0), A(h, null, s(e.resolveSummary.ambiguous, (t) => (r(), A("div", {
					key: t.input,
					style: {
						padding: "8px 10px",
						border: "1px solid var(--ui-color-border)",
						"border-radius": "7px",
						background: "var(--ui-color-surface)",
						display: "grid",
						gap: "5px"
					}
				}, [v("div", null, [n[10] ||= j("输入项：", -1), v("span", On, w(t.input), 1)]), (r(!0), A(h, null, s(t.candidates, (t) => (r(), A("label", {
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
					}, null, 40, kn),
					v("span", null, w(t.account.email), 1),
					v("span", An, "#" + w(t.account.id), 1),
					t.account.archived ? (r(), A("span", jn, "已归档")) : f("", !0),
					v("span", { class: g(["tm-badge", `tm-badge--${S(an)(t.category).tone}`]) }, w(S(an)(t.category).label), 3),
					t.disabled && t.reason_code ? (r(), A("span", Mn, w(S(rn)(t)), 1)) : f("", !0)
				]))), 128))]))), 128))])) : f("", !0)
			])) : f("", !0)
		]));
	}
}), Pn = {
	key: 0,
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
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, nr = ["disabled"], rr = { class: "tm-field__hint tm-tabular" }, ir = ["disabled"], ar = /* @__PURE__ */ n({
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
			e.loadError ? (r(), A("div", Pn, [v("div", Fn, w(e.loadError), 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: i[0] ||= (e) => n("retry")
			}, "重试")])) : f("", !0),
			v("div", In, [v("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !e.selectableOnPage.length,
				onClick: i[1] ||= (e) => n("toggleSelectAllPage")
			}, w(e.allPageSelectableChecked ? "取消勾选本页可选" : `全选本页可选 (${e.selectableOnPage.length})`), 9, Ln), v("span", Rn, " 共 " + w(e.total) + " 条候选 · 第 " + w(e.page) + " / " + w(e.totalPages) + " 页 ", 1)]),
			v("div", {
				class: "tm-candidate-list",
				"aria-busy": e.loading
			}, [e.loading && !e.items.length ? (r(), A("div", Bn, " 正在加载候选账号… ")) : e.items.length ? f("", !0) : (r(), A("div", Vn, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (r(!0), A(h, null, s(e.items, (t) => (r(), A("label", {
				key: t.account.id,
				class: g(["tm-candidate-row", { "is-disabled": t.disabled }])
			}, [v("div", Hn, [v("input", {
				type: "checkbox",
				checked: e.selectedSet.has(t.account.id),
				disabled: t.disabled,
				onChange: (e) => n("toggleCandidate", t.account.id, t.account.email, !t.disabled)
			}, null, 40, Un), v("div", Wn, [v("div", Gn, [
				v("span", null, w(t.account.email), 1),
				v("span", Kn, "#" + w(t.account.id), 1),
				t.account.archived ? (r(), A("span", qn, "已归档")) : f("", !0),
				t.has_access_token ? (r(), A("span", Jn, "Token")) : f("", !0),
				t.has_password ? (r(), A("span", Yn, "密码")) : f("", !0),
				t.totp_enabled ? (r(), A("span", Xn, "2FA")) : f("", !0),
				t.email_status === "invalid" ? (r(), A("span", Zn, "邮箱失效")) : f("", !0)
			]), t.disabled || t.other_teams.length ? (r(), A("div", Qn, w(S(rn)(t)), 1)) : f("", !0)])]), v("div", $n, [t.category === "another_team" && t.other_teams.length ? (r(), A("span", er, w(t.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : f("", !0), v("span", { class: g(["tm-badge", `tm-badge--${S(an)(t.category).tone}`]) }, w(S(an)(t.category).label), 3)])], 2))), 128))], 8, zn),
			e.totalPages > 1 ? (r(), A("div", tr, [
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page <= 1 || e.loading,
					onClick: i[2] ||= (t) => n("goPage", e.page - 1)
				}, " 上一页 ", 8, nr),
				v("span", rr, w(e.page) + " / " + w(e.totalPages), 1),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.page >= e.totalPages || e.loading,
					onClick: i[3] ||= (t) => n("goPage", e.page + 1)
				}, " 下一页 ", 8, ir)
			])) : f("", !0)
		], 64));
	}
}), or = ["aria-busy"], sr = { class: "tm-dialog__head" }, cr = { class: "tm-dialog__desc" }, lr = { class: "tm-mono" }, ur = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, dr = ["disabled"], fr = { class: "tm-dialog__body" }, pr = { class: "tm-dialog__foot" }, mr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, hr = { class: "tm-tabular" }, gr = ["disabled"], _r = { class: "tm-dialog__foot-right" }, vr = ["disabled"], yr = /* @__PURE__ */ n({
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
		ee(o, () => n.open && n.visible, () => n.visible);
		let s = on(n), { searchQuery: c, scopeUnassignedOnly: l, filterHasToken: p, filterHasPassword: m, filterTotpEnabled: g, filterIncludeArchived: y, page: C, total: T, loading: E, loadError: D, items: O, isActiveDialog: M, totalPages: N, fetchCandidates: P, triggerFilterReload: F, scheduleSearch: I, clearSearch: L, goPage: R } = s, z = sn(O), { selectedIds: B, expectedEmails: V, selectedSet: te, selectableOnPage: H, allPageSelectableChecked: U, clearSelection: W, toggleCandidate: G, toggleSelectAllPage: K } = z, q = cn(n, M, z.addSelection, (e) => i("notify", e)), { showPastePanel: ne, pasteText: J, resolving: re, resolveError: ie, resolveSummary: Y, resolvePastedValues: ae } = q;
		function X() {
			s.abortCandidates(), q.abortResolve(), E.value = !1, re.value = !1;
		}
		function oe() {
			X(), c.value = "", l.value = !0, p.value = !1, m.value = !1, g.value = !1, y.value = !1, C.value = 1, T.value = 0, O.value = [], D.value = "", W(), ne.value = !1, J.value = "", ie.value = "", Y.value = null;
		}
		function Z() {
			n.team && i("openAdvancedInAccounts", {
				team_id: n.team.id,
				effective_name: n.team.display_name || n.team.name || n.team.workspace_id
			});
		}
		function se() {
			B.value.length && i("confirmCandidates", {
				accountIds: [...B.value],
				expectedEmails: { ...V }
			});
		}
		function Q() {
			X(), i("close");
		}
		function ce(e) {
			let t = o.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Q();
		}
		return a(() => [M.value, n.team?.id], ([e]) => {
			e ? (oe(), P()) : X();
		}, { immediate: !0 }), b(() => {
			X();
		}), (t, n) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: o,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": S(E) || S(re),
			onCancel: x(Q, ["prevent"]),
			onClick: ce
		}, [
			v("div", sr, [v("div", null, [
				n[12] ||= v("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				n[13] ||= v("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				v("p", cr, [e.team ? (r(), A(h, { key: 0 }, [
					n[9] ||= j(" 目标 Team：", -1),
					v("strong", null, w(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					n[10] ||= j(" （", -1),
					v("span", lr, w(e.team.workspace_id), 1),
					n[11] ||= j("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : f("", !0)])
			]), v("div", ur, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: Z
			}, " 去账号页高级筛选选人 → ", 8, dr), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: Q
			}, " × ")])]),
			v("div", fr, [
				u(fn, {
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
					"show-paste-panel": S(ne),
					"onUpdate:showPastePanel": n[6] ||= (e) => d(ne) ? ne.value = e : null,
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
				S(ne) ? (r(), _(Nn, {
					key: 0,
					"paste-text": S(J),
					"onUpdate:pasteText": n[7] ||= (e) => d(J) ? J.value = e : null,
					resolving: S(re),
					"resolve-error": S(ie),
					"resolve-summary": S(Y),
					"selected-set": S(te),
					onResolve: S(ae),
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
				u(ar, {
					items: S(O),
					loading: S(E),
					"load-error": S(D),
					page: S(C),
					total: S(T),
					"total-pages": S(N),
					"selected-set": S(te),
					"selectable-on-page": S(H),
					"all-page-selectable-checked": S(U),
					onRetry: S(P),
					onToggleCandidate: S(G),
					onToggleSelectAllPage: S(K),
					onGoPage: S(R)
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
			v("div", pr, [v("div", mr, [v("strong", hr, "已选 " + w(S(B).length) + " 个候选账号", 1), v("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !S(B).length,
				onClick: n[8] ||= (...e) => S(W) && S(W)(...e)
			}, " 清空已选 ", 8, gr)]), v("div", _r, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: Q
			}, "取消"), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !S(B).length,
				onClick: se
			}, " 下一步：本地预览与席位核对 ", 8, vr)])])
		], 40, or));
	}
});
// src/features/teams/useTeamPolling.ts
function br() {
	return typeof document < "u" && !!document.hidden;
}
function xr(e) {
	let t = Math.max(500, e.intervalMs ?? 3e3), n = k(!1), r, i = !1, o = !1, s = 0, c;
	function u() {
		r !== void 0 && (clearTimeout(r), r = void 0), n.value = !1;
	}
	function d() {
		return !o && e.visible() && !br() && e.shouldPoll();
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
		br() ? h() : g(!0);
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
var Sr = [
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
], Cr = [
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
], wr = Object.entries(Se).map(([e, t]) => ({
	value: e,
	label: t
})), Tr = Object.entries(Ee).map(([e, t]) => ({
	value: e,
	label: t
}));
function Er(e) {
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
		label: `邀请状态：${xe(e.invitation_state)}`,
		removeLabel: "清除邀请状态筛选"
	}), e.membership_state && t.push({
		key: "membership_state",
		label: `成员状态：${ve(e.membership_state)}`,
		removeLabel: "清除成员状态筛选"
	}), e.execution_status && t.push({
		key: "execution_status",
		label: `执行状态：${we(e.execution_status)}`,
		removeLabel: "清除执行状态筛选"
	}), e.stage && t.push({
		key: "stage",
		label: `阶段：${De(e.stage)}`,
		removeLabel: "清除阶段筛选"
	}), t;
}
// src/features/teams/useTeamInvitationSelection.ts
function Dr(e) {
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
function Or(t, n) {
	let r = e({
		page: 1,
		page_size: 20,
		q: "",
		invitation_state: "",
		membership_state: "",
		execution_status: "",
		stage: "",
		join_request_id: t.joinRequestId || ""
	}), i = k(""), o = k(!1), s = k(!1), c = k(""), l = k([]), u = k(0), d = k({}), f = k(t.joinRequestId || ""), p = k(!!t.joinRequestId), m = k(/* @__PURE__ */ new Set()), h = Dr(l), { clearSelection: g } = h, _ = C(() => Er(r)), v, y = null, x = 0, S = 0;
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
				p.value = ["preparing", ...Ce].includes(e.request.status);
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
	return xr({
		visible: () => t.visible,
		shouldPoll: () => p.value || l.value.some((e) => Ce.has(e.latest_execution.status)),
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
function kr(e, t, n) {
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
var Ar = { scope: "col" }, jr = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, Mr = [
	"checked",
	"indeterminate",
	"disabled"
], Nr = { scope: "col" }, Pr = { style: {
	display: "grid",
	gap: "10px"
} }, Fr = { class: "tm-field" }, Ir = ["value"], Lr = ["value"], Rr = { class: "tm-field" }, zr = ["value"], Br = ["value"], Vr = { class: "list-filter-actions" }, Hr = { scope: "col" }, Ur = { style: {
	display: "grid",
	gap: "10px"
} }, Wr = { class: "tm-field" }, Gr = ["value"], Kr = ["value"], qr = { class: "tm-field" }, Jr = ["value"], Yr = ["value"], Xr = { class: "list-filter-actions" }, Zr = { scope: "col" }, Qr = { scope: "col" }, $r = /* @__PURE__ */ n({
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
			v("th", Ar, [v("span", jr, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页邀请记录",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.empty,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, Mr), n[21] ||= v("span", null, "目标账号", -1)]), u(W, {
				label: "目标账号",
				onStart: n[1] ||= (e) => a("resize", 0, e),
				onNudge: n[2] ||= (e) => a("nudge", 0, e)
			})]),
			v("th", Nr, [u(z, {
				label: "业务事实",
				active: !!(e.query.invitation_state || e.query.membership_state),
				summary: [e.query.invitation_state ? S(xe)(e.query.invitation_state) : "", e.query.membership_state ? S(ve)(e.query.membership_state) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "business",
				"onUpdate:open": n[7] ||= (e) => a("filter", e ? "business" : null)
			}, {
				default: i(() => [v("div", Pr, [
					v("label", Fr, [n[23] ||= v("span", { class: "tm-field__label" }, "邀请状态", -1), v("select", {
						value: e.query.invitation_state,
						"aria-label": "筛选邀请状态",
						onChange: n[3] ||= (e) => a("business", "invitation_state", e.target.value)
					}, [n[22] ||= v("option", { value: "" }, "全部邀请状态", -1), (r(!0), A(h, null, s(S(Sr), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("invitation_state", e.value) === null ? "" : ` (${o("invitation_state", e.value)})`), 9, Lr))), 128))], 40, Ir)]),
					v("label", Rr, [n[25] ||= v("span", { class: "tm-field__label" }, "成员状态", -1), v("select", {
						value: e.query.membership_state,
						"aria-label": "筛选成员状态",
						onChange: n[4] ||= (e) => a("business", "membership_state", e.target.value)
					}, [n[24] ||= v("option", { value: "" }, "全部成员状态", -1), (r(!0), A(h, null, s(S(Cr), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("membership_state", e.value) === null ? "" : ` (${o("membership_state", e.value)})`), 9, Br))), 128))], 40, zr)]),
					v("div", Vr, [v("button", {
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
			]), u(W, {
				label: "业务事实",
				onStart: n[8] ||= (e) => a("resize", 1, e),
				onNudge: n[9] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", Hr, [u(z, {
				label: "执行与阶段",
				active: !!(e.query.execution_status || e.query.stage),
				summary: [e.query.execution_status ? S(we)(e.query.execution_status) : "", e.query.stage ? S(De)(e.query.stage) : ""].filter(Boolean).join(" · "),
				open: e.visible && e.openFilter === "execution",
				"onUpdate:open": n[14] ||= (e) => a("filter", e ? "execution" : null)
			}, {
				default: i(() => [v("div", Ur, [
					v("label", Wr, [n[27] ||= v("span", { class: "tm-field__label" }, "执行状态", -1), v("select", {
						value: e.query.execution_status,
						"aria-label": "筛选执行状态",
						onChange: n[10] ||= (e) => a("execution", "execution_status", e.target.value)
					}, [n[26] ||= v("option", { value: "" }, "全部执行状态", -1), (r(!0), A(h, null, s(S(wr), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("execution_status", e.value) === null ? "" : ` (${o("execution_status", e.value)})`), 9, Kr))), 128))], 40, Gr)]),
					v("label", qr, [n[29] ||= v("span", { class: "tm-field__label" }, "当前阶段", -1), v("select", {
						value: e.query.stage,
						"aria-label": "筛选当前阶段",
						onChange: n[11] ||= (e) => a("execution", "stage", e.target.value)
					}, [n[28] ||= v("option", { value: "" }, "全部阶段", -1), (r(!0), A(h, null, s(S(Tr), (e) => (r(), A("option", {
						key: e.value,
						value: e.value
					}, w(e.label) + w(o("stage", e.value) === null ? "" : ` (${o("stage", e.value)})`), 9, Yr))), 128))], 40, Jr)]),
					v("div", Xr, [v("button", {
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
			]), u(W, {
				label: "执行与阶段",
				onStart: n[15] ||= (e) => a("resize", 2, e),
				onNudge: n[16] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", Zr, [n[30] ||= j(" 结果摘要 ", -1), u(W, {
				label: "结果摘要",
				onStart: n[17] ||= (e) => a("resize", 3, e),
				onNudge: n[18] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", Qr, [n[31] ||= j(" 时间 ", -1), u(W, {
				label: "时间",
				onStart: n[19] ||= (e) => a("resize", 4, e),
				onNudge: n[20] ||= (e) => a("nudge", 4, e)
			})]),
			n[32] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), ei = { "data-label": "目标账号" }, ti = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, ni = ["aria-label", "checked"], ri = { class: "tm-cell-stack" }, ii = { class: "tm-cell-primary" }, ai = ["title"], oi = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, si = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, ci = { "data-label": "业务事实" }, li = { class: "tm-cell-stack" }, ui = { class: "tm-cell-primary" }, di = { class: "tm-cell-sub" }, fi = { "data-label": "执行与阶段" }, pi = { class: "tm-cell-stack" }, mi = { class: "tm-cell-primary" }, hi = {
	key: 0,
	class: "tm-badge__dot"
}, gi = ["title"], _i = { "data-label": "结果摘要" }, vi = { key: 0 }, yi = { class: "tm-mono" }, bi = { "data-label": "时间" }, xi = { class: "tm-cell-stack" }, Si = { class: "tm-cell-sub" }, Ci = { class: "tm-cell-sub" }, wi = { "data-label": "操作" }, Ti = { class: "tm-row-actions" }, Ei = ["disabled"], Di = ["disabled"], Oi = {
	key: 3,
	class: "tm-cell-sub"
}, ki = /* @__PURE__ */ n({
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
			v("td", ei, [v("div", ti, [v("input", {
				type: "checkbox",
				style: { "margin-top": "3px" },
				"aria-label": `选择邀请记录 ${e.row.email_snapshot}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.row, t.target.checked)
			}, null, 40, ni), v("div", ri, [v("div", ii, [v("span", { title: e.row.email_snapshot || void 0 }, w(e.row.email_snapshot || e.row.account?.email || "未返回"), 9, ai)]), v("div", oi, [e.row.account?.id ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn tm-tabular",
				onClick: o[1] ||= (t) => n("account", e.row.account.id)
			}, " #" + w(e.row.account?.id), 1)) : (r(), A(h, { key: 1 }, [o[5] ||= v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), o[6] ||= v("span", null, "非本系统管理", -1)], 64)), e.row.account?.archived ? (r(), A("span", si, "已归档")) : f("", !0)])])])]),
			v("td", ci, [v("div", li, [v("div", ui, [v("span", { class: g(["tm-badge", a(S(je)(e.row).tone)]) }, w(S(je)(e.row).primary), 3)]), v("div", di, w(S(je)(e.row).secondary), 1)])]),
			v("td", fi, [v("div", pi, [v("div", mi, [v("span", { class: g(["tm-badge", a(S(Ne)(e.row).tone)]) }, [S(Ce).has(e.row.latest_execution.status) ? (r(), A("span", hi)) : f("", !0), j(" " + w(S(Ne)(e.row).primary), 1)], 2)]), v("div", {
				class: "tm-cell-sub",
				title: S(Ne)(e.row).secondary
			}, w(S(Ne)(e.row).secondary), 9, gi)])]),
			v("td", _i, [u(G, {
				label: S(Pe)(e.row).label,
				secondary: S(Pe)(e.row).secondary,
				tone: S(Pe)(e.row).tone,
				title: S(Pe)(e.row).detail || S(Pe)(e.row).label
			}, M({ _: 2 }, [S(Pe)(e.row).detail ? {
				name: "details",
				fn: i(() => [e.row.latest_execution.error_info?.code ? (r(), A("p", vi, [o[7] ||= j(" 原因码：", -1), v("span", yi, w(e.row.latest_execution.error_info?.code), 1)])) : f("", !0), v("p", null, w(S(Pe)(e.row).detail), 1)]),
				key: "0"
			} : void 0]), 1032, [
				"label",
				"secondary",
				"tone",
				"title"
			])]),
			v("td", bi, [v("div", xi, [v("div", Si, " 核验于：" + w(e.row.last_verified_at ? e.formatDateTime(e.row.last_verified_at) : "—"), 1), v("div", Ci, " 更新于：" + w(e.formatDateTime(e.row.updated_at)), 1)])]),
			v("td", wi, [v("div", Ti, [
				e.row.actions.continue.enabled && !S(Me)(e.row) ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--soft",
					disabled: e.acting,
					onClick: o[2] ||= (t) => n("continue", e.row)
				}, " 继续加入 ", 8, Ei)) : f("", !0),
				e.row.actions.retry.enabled ? (r(), A("button", {
					key: 1,
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: e.acting,
					onClick: o[3] ||= (t) => n("retry", e.row)
				}, w(S(Me)(e.row) ? "重试发送" : "重跑"), 9, Di)) : f("", !0),
				e.row.actions.view_task.enabled && e.row.latest_execution.task_id ? (r(), A("button", {
					key: 2,
					type: "button",
					class: "tm-btn tm-btn--sm tm-btn--ghost",
					onClick: o[4] ||= (t) => n("task", e.row.latest_execution.task_id, e.row.latest_execution.run_id)
				}, " 查看任务 ")) : f("", !0),
				(!e.row.actions.continue.enabled || S(Me)(e.row)) && !e.row.actions.retry.enabled && !(e.row.actions.view_task.enabled && e.row.latest_execution.task_id) ? (r(), A("span", Oi, " — ")) : f("", !0)
			])])
		], 2));
	}
}), Ai = ["aria-busy"], ji = /* @__PURE__ */ n({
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = U({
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
			u($r, {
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
			v("tbody", null, [(r(!0), A(h, null, s(e.items, (t) => (r(), _(ki, {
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
			]))), 128)), e.items.length ? f("", !0) : (r(), _(H, {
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
		], 4)], 8, Ai));
	}
}), Mi = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, Ni = { class: "ui-list-count" }, Pi = { key: 0 }, Fi = { class: "tm-search-box" }, Ii = ["disabled"], Li = ["disabled"], Ri = ["disabled"], zi = {
	key: 0,
	class: "ui-list-bulkbar"
}, Bi = { class: "ui-list-bulkbar__count" }, Vi = /* @__PURE__ */ n({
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
		let a = e, s = n, c = k(null), l = () => s("refresh-team"), p = Or(a, {
			clearJoinRequest: () => s("clear-join-request"),
			refreshTeam: l,
			closeFilters: () => {
				c.value = null;
			}
		}), { query: h, searchDraft: g, loading: _, bulkBusy: y, error: b, items: C, total: T, facets: D, selectedIds: O, actingIds: M, pageSelected: N, pageIndeterminate: P, showBulkContinue: F, bulkRetryLabel: I, activeFilterChips: L, isFiltered: ee, toggleSelectAllPage: R, toggleSelectRow: z, clearSelection: H, fetchInvitations: U, removeFilter: W, clearAllFilters: G, clearSearch: K, applyBusinessFilter: q, applyExecutionFilter: ne, handlePageChange: J, handleSizeChange: re, submitSearch: ie, clearBusinessFilters: Y, clearExecutionFilters: ae } = p, { handleContinueRow: X, handleRetryRow: oe, handleBulkContinue: Z, handleBulkRetry: se } = kr(a, p, l);
		return t({ refresh: () => U() }), (t, n) => (r(), A("section", Mi, [
			u(te, { filtered: S(ee) }, {
				actions: i(() => [
					S(F) ? (r(), A("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !S(O).size || S(y),
						onClick: n[3] ||= (e) => void S(Z)()
					}, w(S(y) ? "处理中…" : "批量继续加入"), 9, Ii)) : f("", !0),
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !S(O).size || S(y),
						onClick: n[4] ||= (e) => void S(se)()
					}, w(S(I)), 9, Li),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(_),
						onClick: n[5] ||= (e) => void S(U)()
					}, w(S(_) ? "刷新中…" : "刷新"), 9, Ri)
				]),
				default: i(() => [
					v("span", Ni, [j(" 共 " + w(S(T).toLocaleString()) + " 条邀请记录 ", 1), S(O).size ? (r(), A("small", Pi, "已选 " + w(S(O).size) + " 项", 1)) : f("", !0)]),
					v("div", Fi, [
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
							onKeydown: n[1] ||= m(x((...e) => S(ie) && S(ie)(...e), ["prevent"]), ["enter"])
						}, null, 544), [[E, S(g)]]),
						S(g) ? (r(), A("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[2] ||= (...e) => S(K) && S(K)(...e)
						}, " × ")) : f("", !0)
					]),
					u(B, {
						items: S(L),
						onRemove: S(W)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(O).size ? (r(), A("div", zi, [v("span", Bi, "已跨页选中 " + w(S(O).size) + " 条邀请记录", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[6] ||= (...e) => S(H) && S(H)(...e)
			}, " 清空选择 ")])) : f("", !0),
			u(ji, {
				items: S(C),
				query: S(h),
				facets: S(D),
				"selected-ids": S(O),
				"acting-ids": S(M),
				loading: S(_),
				error: S(b),
				"is-filtered": S(ee),
				visible: e.visible,
				"open-filter": c.value,
				"page-selected": S(N),
				"page-indeterminate": S(P),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: S(R),
				onSelect: S(z),
				onFilter: n[7] ||= (e) => c.value = e,
				onBusiness: S(q),
				onExecution: S(ne),
				onClearBusiness: S(Y),
				onClearExecution: S(ae),
				onClearFilters: S(G),
				onRefresh: n[8] ||= (e) => void S(U)(),
				onContinue: n[9] ||= (e) => void S(X)(e),
				onRetry: n[10] ||= (e) => void S(oe)(e),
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
			u(V, {
				page: S(h).page,
				size: S(h).page_size,
				total: S(T),
				busy: S(_),
				label: "邀请记录分页",
				"onUpdate:page": S(J),
				"onUpdate:size": S(re)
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
}), Hi = ["aria-busy"], Ui = { class: "tm-dialog__head" }, Wi = {
	id: "teamMemberRolesDialogTitle",
	class: "tm-dialog__title"
}, Gi = {
	key: 0,
	class: "tm-dialog__desc"
}, Ki = {
	key: 1,
	class: "tm-dialog__desc"
}, qi = ["aria-label"], Ji = ["id"], Yi = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Xi = { class: "tm-cell-stack" }, Zi = { class: "tm-cell-sub" }, Qi = {
	key: 0,
	class: "tm-cell-sub"
}, $i = {
	key: 1,
	class: "tm-field"
}, ea = ["disabled", "aria-describedby"], ta = ["value", "disabled"], na = {
	key: 2,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, ra = {
	key: 3,
	class: "tm-field__hint"
}, ia = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, aa = { class: "tm-banner__copy" }, oa = { class: "tm-dialog__foot" }, sa = {
	key: 0,
	class: "tm-field__hint"
}, ca = {
	key: 1,
	class: "tm-field__hint"
}, la = { class: "tm-dialog__foot-right" }, ua = ["form", "disabled"], da = /* @__PURE__ */ n({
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
		ee(c, () => l.value, () => n.visible);
		let m = k("member"), _ = k(!1), y = k(""), T = [
			"owner",
			"admin",
			"member"
		], E = C(() => !!n.managerAccountId && n.members.some((e) => e.account?.id === n.managerAccountId)), D = C(() => n.members.length > 0 && n.members.every(Y)), O = C(() => E.value && m.value !== "owner"), j = C(() => n.members.map((e) => ({
			member: e,
			reason: ae(e, n.managerAccountId)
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
		function z(e) {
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
			onClick: z
		}, [
			v("div", Ui, [v("div", null, [v("h3", Wi, w(u.value ? "退出工作区" : "调整成员角色"), 1), u.value ? (r(), A("p", Gi, "已选 " + w(e.members.length) + " 名成员，可退出 " + w(M.value) + " 名，无法退出 " + w(e.members.length - M.value) + " 名。", 1)) : (r(), A("p", Ki, "将调整所选 " + w(e.members.length) + " 名成员的工作区角色。", 1))]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": u.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: L
			}, "×", 8, qi)]),
			v("form", {
				id: d.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: x(R, ["prevent"])
			}, [
				u.value ? (r(), A("div", Yi, [...n[1] ||= [v("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : f("", !0),
				v("div", Xi, [(r(!0), A(h, null, s(j.value, (e) => (r(), A("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [v("span", Zi, w(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + w(S(ce)(e.member.role)), 1), u.value && e.reason ? (r(), A("span", Qi, w(e.reason), 1)) : f("", !0)]))), 128))]),
				u.value ? f("", !0) : (r(), A("label", $i, [n[2] ||= v("span", { class: "tm-field__label" }, "目标角色", -1), o(v("select", {
					"onUpdate:modelValue": n[0] ||= (e) => m.value = e,
					name: "member-role-target",
					disabled: _.value,
					"aria-describedby": E.value ? "teamMemberRolesManagerHint" : void 0
				}, [(r(), A(h, null, s(T, (e) => v("option", {
					key: e,
					value: e,
					disabled: E.value && e !== "owner"
				}, w(S(ce)(e)), 9, ta)), 64))], 8, ea), [[p, m.value]])])),
				!u.value && E.value ? (r(), A("p", na, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : f("", !0),
				u.value && M.value !== e.members.length ? (r(), A("p", ra, "请返回列表调整所选成员后再提交。")) : f("", !0),
				n[3] ||= v("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				y.value ? (r(), A("div", ia, [v("div", aa, w(y.value), 1)])) : f("", !0)
			], 40, Ji),
			v("div", oa, [u.value ? (r(), A("span", sa, "所选 " + w(e.members.length) + " 名成员", 1)) : (r(), A("span", ca, w(e.members.length) + " 名成员 → " + w(S(ce)(m.value)), 1)), v("div", la, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: L
			}, "取消"), v("button", {
				type: "submit",
				form: d.value,
				class: g(["tm-btn tm-btn--primary", { "tm-btn--danger": u.value }]),
				disabled: N.value
			}, w(_.value ? "提交中…" : u.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${S(ce)(m.value)}`), 11, ua)])])
		], 40, Hi));
	}
}), fa = [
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
], pa = [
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
], ma = [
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
], ha = {
	scope: "col",
	class: "ui-col-check"
}, ga = [
	"checked",
	"indeterminate",
	"disabled"
], _a = { scope: "col" }, va = { scope: "col" }, ya = { class: "list-filter-options" }, ba = [
	"value",
	"checked",
	"onChange"
], xa = { key: 0 }, Sa = { class: "list-filter-actions" }, Ca = { scope: "col" }, wa = { class: "list-filter-options" }, Ta = { class: "list-filter-option" }, Ea = ["checked"], Da = [
	"value",
	"checked",
	"onChange"
], Oa = { key: 0 }, ka = { class: "list-filter-actions" }, Aa = { scope: "col" }, ja = { class: "list-filter-options" }, Ma = [
	"value",
	"checked",
	"onChange"
], Na = { key: 0 }, Pa = { class: "list-filter-actions" }, Fa = { scope: "col" }, Ia = { scope: "col" }, La = /* @__PURE__ */ n({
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
			v("th", ha, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页可调整角色的成员",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.loading || !e.selectableCount,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, ga)]),
			v("th", _a, [n[23] ||= j(" 成员 ", -1), u(W, {
				label: "成员",
				onStart: n[1] ||= (e) => a("resize", 1, e),
				onNudge: n[2] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", va, [u(z, {
				label: "本地账号",
				active: e.query.linked !== "all",
				summary: S(ma).find((t) => t.value === e.query.linked)?.label,
				open: e.visible && e.openFilter === "linked",
				"onUpdate:open": n[5] ||= (e) => a("filter", e ? "linked" : null)
			}, {
				default: i(() => [v("fieldset", ya, [n[24] ||= v("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (r(!0), A(h, null, s(S(ma), (t) => (r(), A("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					v("input", {
						type: "radio",
						name: "member-linked",
						value: t.value,
						checked: e.query.linked === t.value,
						onChange: (e) => a("linked", t.value)
					}, null, 40, ba),
					v("span", null, w(t.label), 1),
					o("linked", t.value) === null ? f("", !0) : (r(), A("small", xa, w(o("linked", t.value)), 1))
				]))), 128))]), v("div", Sa, [v("button", {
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
			]), u(W, {
				label: "本地账号",
				onStart: n[6] ||= (e) => a("resize", 2, e),
				onNudge: n[7] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", Ca, [u(z, {
				label: "角色",
				active: !!e.query.role,
				summary: e.query.role ? S(ce)(e.query.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[11] ||= (e) => a("filter", e ? "role" : null)
			}, {
				default: i(() => [v("fieldset", wa, [
					n[26] ||= v("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
					v("label", Ta, [v("input", {
						type: "radio",
						name: "member-role",
						value: "",
						checked: !e.query.role,
						onChange: n[8] ||= (e) => a("role", "")
					}, null, 40, Ea), n[25] ||= v("span", null, "全部角色", -1)]),
					(r(!0), A(h, null, s(S(fa), (t) => (r(), A("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						v("input", {
							type: "radio",
							name: "member-role",
							value: t.value,
							checked: e.query.role === t.value,
							onChange: (e) => a("role", t.value)
						}, null, 40, Da),
						v("span", null, w(t.label), 1),
						o("role", t.value) === null ? f("", !0) : (r(), A("small", Oa, w(o("role", t.value)), 1))
					]))), 128))
				]), v("div", ka, [v("button", {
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
			]), u(W, {
				label: "角色",
				onStart: n[12] ||= (e) => a("resize", 3, e),
				onNudge: n[13] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", Aa, [u(z, {
				label: "成员状态",
				active: e.query.membership_state !== "joined",
				summary: S(pa).find((t) => t.value === e.query.membership_state)?.label,
				open: e.visible && e.openFilter === "membership_state",
				"onUpdate:open": n[16] ||= (e) => a("filter", e ? "membership_state" : null)
			}, {
				default: i(() => [v("fieldset", ja, [n[27] ||= v("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (r(!0), A(h, null, s(S(pa), (t) => (r(), A("label", {
					key: t.value,
					class: "list-filter-option"
				}, [
					v("input", {
						type: "radio",
						name: "member-state",
						value: t.value,
						checked: e.query.membership_state === t.value,
						onChange: (e) => a("membership", t.value)
					}, null, 40, Ma),
					v("span", null, w(t.label), 1),
					o("membership_state", t.value) === null ? f("", !0) : (r(), A("small", Na, w(o("membership_state", t.value)), 1))
				]))), 128))]), v("div", Pa, [v("button", {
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
			]), u(W, {
				label: "成员状态",
				onStart: n[17] ||= (e) => a("resize", 4, e),
				onNudge: n[18] ||= (e) => a("nudge", 4, e)
			})]),
			v("th", Fa, [n[28] ||= j(" 加入时间 ", -1), u(W, {
				label: "加入时间",
				onStart: n[19] ||= (e) => a("resize", 5, e),
				onNudge: n[20] ||= (e) => a("nudge", 5, e)
			})]),
			v("th", Ia, [n[29] ||= j(" 最近任务 ", -1), u(W, {
				label: "最近任务",
				onStart: n[21] ||= (e) => a("resize", 6, e),
				onNudge: n[22] ||= (e) => a("nudge", 6, e)
			})]),
			n[30] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Ra = ["aria-busy"], za = { class: "ui-col-check" }, Ba = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], Va = { "data-label": "成员" }, Ha = { class: "tm-cell-stack" }, Ua = { class: "tm-cell-primary" }, Wa = ["title"], Ga = { class: "tm-cell-sub" }, Ka = { "data-label": "本地账号" }, qa = {
	key: 0,
	class: "tm-cell-stack"
}, Ja = { class: "tm-cell-primary" }, Ya = ["onClick"], Xa = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Za = {
	key: 0,
	class: "tm-cell-sub"
}, Qa = {
	key: 1,
	class: "tm-cell-stack"
}, $a = { "data-label": "角色" }, eo = { "data-label": "成员状态" }, to = { class: "tm-cell-stack" }, no = { class: "tm-cell-primary" }, ro = { class: "tm-cell-sub" }, io = { "data-label": "加入时间" }, ao = { class: "ui-time" }, oo = { "data-label": "最近任务" }, so = ["onClick"], co = {
	key: 1,
	class: "tm-cell-sub"
}, lo = { "data-label": "操作" }, uo = { class: "tm-row-actions" }, fo = [
	"disabled",
	"title",
	"onClick"
], po = [
	"disabled",
	"title",
	"onClick"
], mo = ["onClick"], ho = ["onClick"], go = {
	key: 2,
	class: "tm-cell-sub"
}, _o = /* @__PURE__ */ n({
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = U({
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
			u(La, {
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
				v("td", za, [v("input", {
					type: "checkbox",
					"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
					checked: e.selectedIds.has(t.id),
					disabled: e.loading || !S(Y)(t),
					title: S(Y)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
					onChange: (e) => n("select", t, e.target.checked)
				}, null, 40, Ba)]),
				v("td", Va, [v("div", Ha, [v("div", Ua, [v("span", { title: t.email || void 0 }, w(t.email || "未返回"), 9, Wa)]), v("div", Ga, w(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
				v("td", Ka, [t.account ? (r(), A("div", qa, [v("div", Ja, [v("button", {
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => n("account", t.account.id)
				}, " #" + w(t.account.id), 9, Ya), t.account.archived ? (r(), A("span", Xa, "已归档")) : f("", !0)]), t.account.email && t.account.email !== t.email ? (r(), A("div", Za, w(t.account.email), 1)) : f("", !0)])) : (r(), A("div", Qa, [...p[7] ||= [v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), v("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
				v("td", $a, [v("span", { class: g(["tm-badge", d(S(le)(t.role))]) }, w(S(ce)(t.role)), 3)]),
				v("td", eo, [v("div", to, [v("div", no, [v("span", { class: g(["tm-badge", d(S(ye)(t.membership_state))]) }, w(S(ve)(t.membership_state)), 3)]), v("div", ro, w(t.last_verified_at ? `核验 ${e.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
				v("td", io, [v("span", ao, w(t.joined_at ? e.formatDateTime(t.joined_at) : "未返回"), 1)]),
				v("td", oo, [t.latest_task?.task_id ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn tm-tabular",
					onClick: (e) => n("task", t.latest_task.task_id, t.latest_task?.run_id)
				}, " 任务 #" + w(t.latest_task?.task_id), 9, so)) : (r(), A("span", co, "—"))]),
				v("td", lo, [v("div", uo, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: e.loading || !S(Y)(t),
						title: S(Y)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
						onClick: (e) => n("roles", [t])
					}, " 调整角色 ", 8, fo),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm tm-btn--danger",
						disabled: e.loading || !!S(ae)(t, e.team?.manager_account.id),
						title: S(ae)(t, e.team?.manager_account.id) || "使用此成员账号退出工作区",
						onClick: (e) => n("leave", [t])
					}, " 退出工作区 ", 8, po),
					t.account ? (r(), A("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => n("account", t.account.id)
					}, " 查看本地账号 ", 8, mo)) : f("", !0),
					t.latest_task?.task_id ? (r(), A("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: (e) => n("task", t.latest_task.task_id, t.latest_task?.run_id)
					}, " 查看任务 ", 8, ho)) : f("", !0),
					S(ae)(t, e.team?.manager_account.id) ? (r(), A("span", go, w(S(ae)(t, e.team?.manager_account.id)), 1)) : f("", !0)
				])])
			]))), 128)), e.items.length ? f("", !0) : (r(), _(H, {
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
		], 4)], 8, Ra));
	}
});
// src/features/teams/useTeamMembersList.ts
function vo(t, n) {
	let r = e({
		page: 1,
		page_size: 20,
		q: "",
		role: "",
		membership_state: "joined",
		linked: "all"
	}), i = k(""), o = k(!1), s = k(""), c = k([]), l = k(0), u = k({}), d = k(/* @__PURE__ */ new Set()), f = C(() => c.value.filter((e) => d.value.has(e.id))), p = C(() => c.value.filter(Y)), m = C(() => p.value.length > 0 && p.value.every((e) => d.value.has(e.id))), h = C(() => !m.value && f.value.length > 0);
	function g() {
		d.value = /* @__PURE__ */ new Set();
	}
	function _(e) {
		d.value = new Set(e ? p.value.map((e) => e.id) : []);
	}
	function v(e, t) {
		if (!Y(e)) return;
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
			let t = ma.find((e) => e.value === r.linked)?.label ?? r.linked;
			e.push({
				key: "linked",
				label: `本地账号：${t}`,
				removeLabel: "清除本地账号筛选"
			});
		}
		if (r.role && e.push({
			key: "role",
			label: `角色：${ce(r.role)}`,
			removeLabel: "清除角色筛选"
		}), r.membership_state !== "joined") {
			let t = pa.find((e) => e.value === r.membership_state)?.label ?? ve(r.membership_state);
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
			return i === S && (c.value = e.items, d.value = new Set(e.items.filter((e) => Y(e) && d.value.has(e.id)).map((e) => e.id)), l.value = e.total, e.facets && Object.keys(e.facets).length > 0 && (u.value = e.facets), !0);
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
var yo = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, bo = { class: "ui-list-count" }, xo = { class: "tm-search-box" }, So = ["disabled"], Co = ["disabled"], wo = ["disabled"], To = {
	key: 0,
	class: "ui-list-bulkbar"
}, Eo = { class: "ui-list-bulkbar__count" }, Do = /* @__PURE__ */ n({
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
		let a = e, s = n, c = k(null), l = k([]), p = k(!1), h = k("roles"), { query: g, searchDraft: _, loading: y, error: b, items: C, total: T, facets: D, selectedIds: O, selectedMembers: j, selectableMembers: M, pageSelected: N, pageIndeterminate: P, activeFilterChips: F, isFiltered: I, clearSelection: L, toggleSelectAllPage: ee, toggleSelectRow: R, removeFilter: z, clearAllFilters: H, applyLinked: U, applyRole: W, applyMembershipState: G, clearSearch: K, handlePageChange: q, handleSizeChange: ne, fetchMembers: J, submitSearch: re } = vo(a, {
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
		function ie(e) {
			h.value = "roles", l.value = e.filter(Y), p.value = l.value.length > 0;
		}
		function ae(e) {
			h.value = "leave", l.value = [...e], p.value = l.value.length > 0;
		}
		function X(e) {
			L(), h.value === "leave" ? (a.callbacks.notify(`已受理 ${l.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), s("member-leave-accepted", e)) : (a.callbacks.notify(`已受理 ${l.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), s("role-change-accepted", e));
		}
		return t({ refresh: (e) => J(e) }), (t, n) => (r(), A("section", yo, [
			u(te, { filtered: S(I) }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: S(y) || !S(j).length,
						onClick: n[3] ||= (e) => ie(S(j))
					}, " 批量调整角色 ", 8, So),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: S(y) || !S(j).length,
						onClick: n[4] ||= (e) => ae(S(j))
					}, " 批量退出工作区 ", 8, Co),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(y),
						onClick: n[5] ||= (e) => void S(J)()
					}, w(S(y) ? "刷新中…" : "刷新"), 9, wo)
				]),
				default: i(() => [
					v("span", bo, "共 " + w(S(T).toLocaleString()) + " 名成员", 1),
					v("div", xo, [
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
							onKeydown: n[1] ||= m(x((...e) => S(re) && S(re)(...e), ["prevent"]), ["enter"])
						}, null, 544), [[E, S(_)]]),
						S(_) ? (r(), A("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[2] ||= (...e) => S(K) && S(K)(...e)
						}, " × ")) : f("", !0)
					]),
					u(B, {
						items: S(F),
						onRemove: S(z)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(j).length ? (r(), A("div", To, [v("span", Eo, "当前页已选 " + w(S(j).length) + " 名成员，翻页或筛选后清空", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[6] ||= (...e) => S(L) && S(L)(...e)
			}, "清空选择")])) : f("", !0),
			u(_o, {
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
				onSelectPage: S(ee),
				onSelect: S(R),
				onLinked: S(U),
				onRole: S(W),
				onMembership: S(G),
				onFilter: n[7] ||= (e) => c.value = e,
				onRoles: ie,
				onLeave: ae,
				onAccount: n[8] ||= (t) => e.callbacks.openAccountDetail(t),
				onTask: n[9] ||= (t, n) => e.callbacks.openTask(t, n),
				onRefresh: n[10] ||= (e) => void S(J)(),
				onClearFilters: S(H)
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
			u(V, {
				page: S(g).page,
				size: S(g).page_size,
				total: S(T),
				busy: S(y),
				label: "成员列表分页",
				"onUpdate:page": S(q),
				"onUpdate:size": S(ne)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			]),
			u(da, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				members: l.value,
				open: p.value,
				visible: e.visible,
				action: h.value,
				onClose: n[11] ||= (e) => p.value = !1,
				onAccepted: X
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
}), Oo = { class: "tm-facts-grid" }, ko = { class: "tm-fact-tile" }, Ao = { class: "tm-fact-tile" }, jo = { class: "tm-fact-tile" }, Mo = { class: "tm-fact-tile__value" }, No = { class: "tm-fact-tile" }, Po = { class: "tm-fact-tile__value" }, Fo = {
	key: 0,
	class: "tm-badge__dot"
}, Io = { class: "tm-fact-tile__sub" }, Lo = { class: "tm-seat-meter" }, Ro = { class: "tm-seat-meter__head" }, zo = { class: "tm-seat-meter__foot" }, Bo = { class: "tm-seat-meter__foot" }, Vo = /* @__PURE__ */ n({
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
		return (n, i) => (r(), A("div", Oo, [
			v("div", ko, [
				i[0] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "已确认成员")], -1),
				v("div", { class: g(["tm-fact-tile__value", { "is-null": e.team.confirmed_member_count === null }]) }, w(S($)(e.team.confirmed_member_count, "待同步")), 3),
				i[1] ||= v("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
			]),
			v("div", Ao, [
				i[2] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "待接受邀请")], -1),
				v("div", { class: g(["tm-fact-tile__value", { "is-null": e.team.pending_invite_count === null }]) }, w(S($)(e.team.pending_invite_count, "待同步")), 3),
				i[3] ||= v("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
			]),
			v("div", jo, [
				i[4] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "本系统处理中")], -1),
				v("div", Mo, w(S($)(e.team.processing_count, "—")), 1),
				i[5] ||= v("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
			]),
			v("div", No, [
				i[6] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "同步状态")], -1),
				v("div", Po, [v("span", { class: g(["tm-badge", t(S(fe)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), A("span", Fo)) : f("", !0), j(" " + w(S(de)(e.team.last_sync_status)), 1)], 2)]),
				v("div", Io, w(e.team.last_synced_at ? e.callbacks.formatDateTime(e.team.last_synced_at) : "待同步"), 1)
			]),
			v("div", Lo, [
				v("div", Ro, [i[7] ||= v("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), e.seatDisplay ? (r(), A("span", {
					key: 0,
					class: g(["tm-badge", t(e.seatDisplay.tone)])
				}, " 加入前核算容量 ", 2)) : f("", !0)]),
				v("div", zo, [v("span", null, " 已占待预检 / 有效上限 " + w(S($)(S(se)(e.team), "未设置")), 1), i[8] ||= v("span", null, " 可用余量待预检 ", -1)]),
				v("div", Bo, [v("span", null, "已购 " + w(S($)(e.team.purchased_seats, "未返回", " 席")), 1), v("span", null, "本地上限 " + w(S($)(e.team.planned_member_limit, "未设置", " 人")), 1)])
			])
		]));
	}
}), Ho = {
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, Uo = { class: "tm-hero-top" }, Wo = { class: "tm-hero-title-group" }, Go = { class: "tm-hero-heading" }, Ko = { class: "tm-hero-name-row" }, qo = {
	key: 0,
	class: "tm-cell-sub"
}, Jo = { class: "tm-hero-meta-row" }, Yo = {
	key: 0,
	class: "tm-availability-reason"
}, Xo = { class: "tm-hero-meta-row" }, Zo = { class: "tm-mono" }, Qo = { key: 1 }, $o = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, es = { class: "tm-hero-actions" }, ts = ["disabled", "title"], ns = ["disabled", "title"], rs = ["disabled"], is = { class: "tm-inline-menu" }, as = { class: "tm-inline-menu__panel" }, os = ["disabled"], ss = /* @__PURE__ */ n({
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
		return (t, a) => (r(), A("section", Ho, [v("div", Uo, [v("div", Wo, [v("div", {
			class: "tm-workspace-avatar tm-workspace-avatar--lg",
			style: D({ "--tm-hue": String(S(Fe)(e.team.workspace_id)) }),
			"aria-hidden": "true"
		}, w(S(Ie)(S(Z)(e.team))), 5), v("div", Go, [
			v("div", Ko, [
				v("h2", null, w(S(Z)(e.team)), 1),
				v("span", { class: g(["tm-badge", i(S(me)(e.team.availability?.status))]) }, w(S(pe)(e.team.availability?.status)), 3),
				e.team.display_name && e.team.name && e.team.display_name !== e.team.name ? (r(), A("span", qo, " 原名：" + w(e.team.name), 1)) : f("", !0),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--ghost tm-btn--sm",
					title: "编辑工作区备注别名与本地人数上限",
					onClick: a[0] ||= (e) => n("open-edit")
				}, " 编辑别名与上限 ")
			]),
			v("div", Jo, [S(he)(e.team) ? (r(), A("span", Yo, w(S(he)(e.team)), 1)) : f("", !0), v("span", null, " 可用性核验：" + w(e.team.availability?.checked_at ? e.callbacks.formatDateTime(e.team.availability.checked_at) : "待核验"), 1)]),
			v("div", Xo, [
				v("span", Zo, w(e.team.workspace_id), 1),
				a[10] ||= v("span", null, "·", -1),
				v("span", null, [a[9] ||= j(" 管理母号： ", -1), e.team.manager_account.id ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn",
					onClick: a[1] ||= (t) => e.callbacks.openAccountDetail(e.team.manager_account.id)
				}, w(e.team.manager_account.email || `#${e.team.manager_account.id}`), 1)) : (r(), A("span", Qo, w(e.team.manager_account.email || "—"), 1))]),
				v("span", { class: g(["tm-badge", i(S(le)(e.team.role))]) }, w(S(ce)(e.team.role)), 3),
				e.team.manager_account.archived ? (r(), A("span", $o, "已归档")) : f("", !0),
				a[11] ||= v("span", null, "·", -1),
				v("span", null, " 权限核验：" + w(e.permissionVerifiedAt ? e.callbacks.formatDateTime(e.permissionVerifiedAt) : "待核验"), 1)
			])
		])]), v("div", es, [
			v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: e.joinButtonDisabled,
				title: e.joinButtonTitle,
				onClick: a[2] ||= (t) => n("open-join", e.team)
			}, " 加入账号 ", 8, ts),
			v("button", {
				type: "button",
				class: "tm-btn",
				disabled: !e.externalInviteAction?.enabled,
				title: e.externalInviteTitle,
				onClick: a[3] ||= (t) => n("open-external-invite", e.team)
			}, " 邀请外部账号 ", 8, ns),
			v("button", {
				type: "button",
				class: "tm-btn",
				disabled: e.syncDisabled,
				title: "同步工作区成员、邀请与席位",
				onClick: a[4] ||= (e) => n("sync")
			}, w(e.syncing || e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? "同步中…" : "同步"), 9, rs),
			v("details", is, [a[12] ||= v("summary", { "aria-label": "工作区更多操作" }, "···", -1), v("div", as, [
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
				}, w(e.reverifying ? "权限核验提交中…" : "重新核验权限"), 9, os)
			])])
		])]), u(Vo, {
			team: e.team,
			callbacks: e.callbacks,
			"seat-display": e.seatDisplay
		}, null, 8, [
			"team",
			"callbacks",
			"seat-display"
		])]));
	}
}), cs = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ls = { class: "tm-banner__copy" }, us = { class: "tm-row-actions" }, ds = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, fs = { class: "tm-banner__copy" }, ps = { key: 0 }, ms = { key: 1 }, hs = { class: "tm-row-actions" }, gs = ["aria-label"], _s = ["disabled"], vs = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ys = { class: "tm-banner__copy" }, bs = { class: "tm-row-actions" }, xs = ["disabled"], Ss = {
	key: 0,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, Cs = { class: "tm-banner__copy" }, ws = ["onClick"], Ts = {
	key: 0,
	class: "tm-cell-sub"
}, Es = /* @__PURE__ */ n({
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
			e.error && !e.team ? (r(), A("div", cs, [v("div", ls, [a[5] ||= v("strong", null, "加载工作区详情失败：", -1), v("span", null, w(e.error), 1)]), v("div", us, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: a[0] ||= (e) => n("retry")
			}, "重试")])])) : f("", !0),
			e.team && e.team.last_sync_status === "failed" ? (r(), A("div", ds, [v("div", fs, [
				a[6] ||= v("strong", null, "最近一次同步失败：", -1),
				v("span", null, w(S(ge)(e.team)), 1),
				e.team.last_synced_at ? (r(), A("span", ps, " 以下展示历史成员快照（" + w(e.callbacks.formatDateTime(e.team.last_synced_at)) + "）。 ", 1)) : (r(), A("span", ms, "暂无成功同步的成员快照。"))
			]), v("div", hs, [e.team.latest_sync_task?.task_id ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
				onClick: a[1] ||= (t) => e.callbacks.openTask(e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
			}, " 查看同步任务 #" + w(e.team.latest_sync_task.task_id), 9, gs)) : f("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.syncDisabled,
				onClick: a[2] ||= (e) => n("sync")
			}, " 立即重新同步 ", 8, _s)])])) : f("", !0),
			e.team && e.showPermissionBanner ? (r(), A("div", vs, [v("div", ys, [a[7] ||= v("strong", null, "管理权限异常：", -1), v("span", null, w(e.permissionBannerMessage), 1)]), v("div", bs, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: e.reverifying || (e.actions ? !e.actions.reverify.enabled : !1),
				onClick: a[3] ||= (e) => n("reverify")
			}, w(e.reverifying ? "核验提交中…" : "重新核验权限"), 9, xs), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: a[4] ||= (e) => n("open-change-manager")
			}, " 更换管理母号 ")])])) : f("", !0)
		], 64)) : (r(), A(h, { key: 1 }, [e.trackedTasks.length ? (r(), A("div", Ss, [v("div", Cs, [(r(!0), A(h, null, s(e.trackedTasks, (t) => (r(), A("div", {
			key: `${t.receipt.task_id}:${t.receipt.run_id}`,
			class: "tm-row-actions"
		}, [
			v("span", null, w(t.label), 1),
			v("span", { class: g(["tm-badge", i(S(Te)(t.status))]) }, w(S(we)(t.status)), 3),
			v("button", {
				type: "button",
				class: "tm-link-btn",
				onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
			}, " 查看任务 #" + w(t.receipt.task_id) + " 及逐项结果 ", 9, ws),
			t.progressError ? (r(), A("span", Ts, "任务进度暂不可读取，" + w(t.progressError), 1)) : f("", !0)
		]))), 128))])])) : f("", !0)], 64));
	}
});
// src/features/teams/useTeamDetailQuery.ts
function Ds(e, t) {
	let n = y(null), r = k(!1), i = k(""), a = null, o = 0, s = C(() => n.value?.team ?? null), c = C(() => n.value?.actions ?? null), l = C(() => n.value?.permission_verified_at ?? null), u = C(() => {
		if (!s.value || !c.value) return !1;
		let e = c.value.join.reason_code;
		return e === "team_permission_denied" || e === "team_auth_required";
	}), d = C(() => c.value?.join.reason_code ? oe(c.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), f = C(() => {
		let e = c.value?.join;
		return !e || !e.enabled && e.reason_code !== "team_limit_required";
	}), p = C(() => {
		let e = c.value?.join;
		return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : oe(e.reason_code) : "正在读取工作区操作状态";
	}), m = C(() => c.value?.invite_external), h = C(() => {
		let e = m.value;
		return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : oe(e.reason_code) : "正在读取外部邀请操作状态";
	}), g = C(() => s.value ? Ae(s.value) : null);
	async function _(s = {}) {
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
	function v() {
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
	function w(e) {
		n.value && n.value.team.id === e.id && (n.value = {
			...n.value,
			team: e
		}), _({ silent: !0 });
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
		joinButtonTitle: p,
		externalInviteAction: m,
		externalInviteTitle: h,
		seatDisplay: g,
		fetchDetail: _,
		clearSnapshot: v,
		clearError: b,
		abortDetail: x,
		invalidateDetail: S,
		updateTeamSnapshot: w
	};
}
// src/features/teams/useTeamDetailTasks.ts
function Os(e, t) {
	let { team: n, actions: r, fetchDetail: i } = t.query, { closeMenus: a } = t, o = k(!1), s = k(!1), c = k([]), l = /* @__PURE__ */ new Set([
		"success",
		"partial_success",
		"failed",
		"stopped",
		"cancelled",
		"interrupted",
		"deactivated",
		"unsupported"
	]), u = C(() => c.value.some((e) => !l.has(e.status))), d = k(!1), f = null, p = C(() => o.value || !n.value || n.value.last_sync_status === "queued" || n.value.last_sync_status === "running" ? !0 : r.value ? !r.value.sync.enabled : !1);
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
		n.value && (a(), e.callbacks.openTasksForTeam(n.value.id, Z(n.value)));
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
				let i = await K.detail(t.receipt.task_id, n.signal);
				if (n.signal.aborted || r !== e.teamId) return;
				let a = i.task.runs?.find((e) => q(e.id, t.receipt.run_id)), o = q(i.task.last_run_id, t.receipt.run_id), s = a?.status || (o ? i.task.status : null);
				s && (t.status = s), t.progressError = "";
			} catch (i) {
				if (n.signal.aborted || r !== e.teamId) return;
				t.progressError = i instanceof Error ? i.message : "读取任务进度失败";
			}
		})), f === n && (f = null);
	}
	xr({
		visible: () => e.visible,
		shouldPoll: () => Le(n.value) || u.value || d.value,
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
var ks = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, As = ["disabled"], js = {
	key: 1,
	class: "tm-hero-card",
	"aria-busy": "true"
}, Ms = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, Ns = { class: "tm-tabs" }, Ps = ["aria-selected"], Fs = { class: "tm-tab-count" }, Is = ["aria-selected"], Ls = { class: "tm-tab-count" }, Rs = /* @__PURE__ */ n({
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
		let i = e, o = n, s = k(null), l = k(null), d = k(null), p = Ds(i, (e) => o("team-loaded", e)), { loading: m, error: y, team: x, actions: C, permissionVerifiedAt: T, showPermissionBanner: E, permissionBannerMessage: D, joinButtonDisabled: O, joinButtonTitle: M, externalInviteAction: N, externalInviteTitle: P, seatDisplay: F, fetchDetail: I } = p, L = Os(i, {
			query: p,
			closeMenus: G,
			refreshMembers: (e) => l.value?.refresh(e)
		}), { syncing: ee, reverifying: R, trackedTasks: z, syncDisabled: B, handleSync: V, handleReverify: te, handleOpenTasks: H, handleRoleChangeAccepted: U, handleMemberLeaveAccepted: W } = L;
		function G() {
			let e = s.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function K(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || G();
		}
		function q() {
			x.value && (G(), o("open-edit", x.value));
		}
		function ne() {
			x.value && (G(), o("open-change-manager", x.value));
		}
		function J() {
			I({ silent: !1 }), i.section === "members" ? l.value?.refresh() : d.value?.refresh();
		}
		return a(() => i.teamId, () => {
			p.clearSnapshot(), L.resetTasks(), p.clearError(), I();
		}, { immediate: !0 }), c(() => {
			document.addEventListener("click", K);
		}), a(() => i.visible, (e) => {
			e ? I() : (p.abortDetail(), L.abortTasks(), p.invalidateDetail());
		}), b(() => {
			p.abortDetail(), L.abortTasks(), document.removeEventListener("click", K);
		}), t({
			refresh: (e) => I(e),
			refreshAll: J,
			updateTeamSnapshot: p.updateTeamSnapshot
		}), (t, n) => (r(), A("div", {
			ref_key: "rootRef",
			ref: s,
			class: "tm-root"
		}, [
			v("nav", ks, [v("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: n[0] ||= (e) => o("back")
			}, " ← 返回工作区列表 "), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: S(m),
				onClick: J
			}, w(S(m) ? "刷新中…" : "刷新详情"), 9, As)]),
			u(Es, {
				placement: "summary",
				team: S(x),
				error: S(y),
				actions: S(C),
				callbacks: e.callbacks,
				"sync-disabled": S(B),
				reverifying: S(R),
				"show-permission-banner": S(E),
				"permission-banner-message": S(D),
				"tracked-tasks": S(z),
				onRetry: n[1] ||= (e) => void S(I)(),
				onSync: n[2] ||= (e) => void S(V)(),
				onReverify: n[3] ||= (e) => void S(te)(),
				onOpenChangeManager: ne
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
			S(x) ? (r(), _(ss, {
				key: 0,
				team: S(x),
				actions: S(C),
				callbacks: e.callbacks,
				"permission-verified-at": S(T),
				"join-button-disabled": S(O),
				"join-button-title": S(M),
				"external-invite-action": S(N),
				"external-invite-title": S(P),
				"sync-disabled": S(B),
				syncing: S(ee),
				reverifying: S(R),
				"seat-display": S(F),
				onOpenEdit: q,
				onOpenChangeManager: ne,
				onOpenTasks: S(H),
				onOpenJoin: n[4] ||= (e) => o("open-join", e),
				onOpenExternalInvite: n[5] ||= (e) => o("open-external-invite", e),
				onSync: n[6] ||= (e) => void S(V)(),
				onReverify: n[7] ||= (e) => void S(te)()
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
			])) : S(m) ? (r(), A("section", js, [...n[12] ||= [v("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [v("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), v("strong", null, "正在加载工作区详情…")], -1)]])) : f("", !0),
			v("div", Ms, [v("div", Ns, [v("button", {
				type: "button",
				role: "tab",
				class: g(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: n[8] ||= (e) => o("update:section", "members")
			}, [n[13] ||= v("span", null, "成员", -1), v("span", Fs, w(S(x) ? S($)(S(x).confirmed_member_count, "待同步") : "—"), 1)], 10, Ps), v("button", {
				type: "button",
				role: "tab",
				class: g(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: n[9] ||= (e) => o("update:section", "invitations")
			}, [n[14] ||= v("span", null, "邀请", -1), v("span", Ls, [S(x) ? (r(), A(h, { key: 0 }, [j(w((S(x).processing_count ?? 0) > 0 ? `${S($)(S(x).pending_invite_count, "待同步")} · 处理中 ${S(x).processing_count}` : S($)(S(x).pending_invite_count, "待同步")), 1)], 64)) : (r(), A(h, { key: 1 }, [j("—")], 64))])], 10, Is)])]),
			u(Es, {
				placement: "tasks",
				team: S(x),
				error: S(y),
				actions: S(C),
				callbacks: e.callbacks,
				"sync-disabled": S(B),
				reverifying: S(R),
				"show-permission-banner": S(E),
				"permission-banner-message": S(D),
				"tracked-tasks": S(z)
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
			e.section === "members" ? (r(), _(Do, {
				key: 2,
				ref_key: "membersTabRef",
				ref: l,
				api: e.api,
				"team-id": e.teamId,
				team: S(x),
				visible: e.visible && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: S(U),
				onMemberLeaveAccepted: S(W)
			}, null, 8, [
				"api",
				"team-id",
				"team",
				"visible",
				"callbacks",
				"onRoleChangeAccepted",
				"onMemberLeaveAccepted"
			])) : (r(), _(Vi, {
				key: 3,
				ref_key: "invitationsTabRef",
				ref: d,
				api: e.api,
				"team-id": e.teamId,
				visible: e.visible && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: n[10] ||= (e) => void S(I)({ silent: !0 }),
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
}), zs = ["aria-busy"], Bs = { class: "tm-dialog__head" }, Vs = { class: "tm-dialog__desc" }, Hs = { class: "tm-mono" }, Us = ["disabled"], Ws = { class: "tm-banner tm-banner--info" }, Gs = { class: "tm-banner__copy" }, Ks = { class: "tm-field" }, qs = ["placeholder", "disabled"], Js = { class: "tm-field__hint" }, Ys = { class: "tm-field" }, Xs = ["disabled"], Zs = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Qs = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, $s = { class: "tm-banner__copy" }, ec = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, tc = { class: "tm-field__hint" }, nc = { class: "tm-dialog__foot-right" }, rc = ["disabled"], ic = ["disabled"], ac = /* @__PURE__ */ n({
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
		ee(c, () => s.value, () => n.visible);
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
					p.value = e.message || oe(e.code);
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
		}, [v("div", Bs, [v("div", null, [
			n[3] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			n[4] ||= v("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			v("p", Vs, [e.team ? (r(), A(h, { key: 0 }, [
				n[2] ||= j(" 工作区：", -1),
				v("strong", Hs, w(e.team.workspace_id), 1),
				j(" · 远端名称「" + w(e.team.name || "未返回") + "」 ", 1)
			], 64)) : f("", !0)])
		]), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: d.value,
			onClick: D
		}, " × ", 8, Us)]), v("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: x(T, ["prevent"])
		}, [
			v("div", Ws, [v("div", Gs, [
				v("span", null, [n[5] ||= j(" 当前远端已购席位：", -1), v("strong", null, w(_.value), 1)]),
				n[6] ||= v("span", null, "·", -1),
				n[7] ||= v("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			v("label", Ks, [
				n[8] ||= v("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[0] ||= (e) => l.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: d.value
				}, null, 8, qs), [[E, l.value]]),
				v("span", Js, " 留空将清除自定义别名，恢复展示远端工作区名称「" + w(e.team?.name || "未返回") + "」。 ", 1)
			]),
			v("label", Ys, [
				n[9] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[1] ||= (e) => u.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: d.value
				}, null, 8, Xs), [[E, u.value]]),
				n[10] ||= v("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (r(), A("div", Zs, [...n[11] ||= [v("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : f("", !0),
			p.value ? (r(), A("div", Qs, [v("div", $s, w(p.value), 1)])) : f("", !0),
			v("div", ec, [v("span", tc, [e.team ? (r(), A(h, { key: 0 }, [j("当前修订版本 v" + w(e.team.revision), 1)], 64)) : f("", !0)]), v("div", nc, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: d.value,
				onClick: D
			}, w(m.value ? "关闭并刷新" : "取消"), 9, rc), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: d.value || !e.team
			}, w(d.value ? "保存中…" : "保存修改"), 9, ic)])])
		], 32)], 40, zs));
	}
}), oc = ["aria-busy"], sc = { class: "tm-dialog__head" }, cc = { class: "tm-dialog__desc" }, lc = { class: "tm-field" }, uc = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], dc = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, fc = { class: "tm-banner__copy" }, pc = { class: "tm-dialog__foot" }, mc = { class: "tm-dialog__foot-right" }, hc = ["disabled"], gc = /* @__PURE__ */ n({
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
		ee(s, () => c.value, () => n.visible);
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
			v("div", sc, [v("div", null, [
				n[1] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				n[2] ||= v("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				v("p", cc, [e.team ? (r(), A(h, { key: 0 }, [j("邀请加入「" + w(S(Z)(e.team)) + "」", 1)], 64)) : f("", !0)])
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
				v("label", lc, [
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
					}, null, 8, uc), [[E, l.value]]),
					n[4] ||= v("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				d.value ? (r(), A("div", dc, [v("div", fc, w(d.value), 1)])) : f("", !0)
			], 32),
			v("div", pc, [n[6] ||= v("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), v("div", mc, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: T
			}, "取消"), v("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: u.value || !e.team
			}, w(u.value ? "提交中…" : "发送邀请"), 9, hc)])])
		], 40, oc));
	}
}), _c = ["aria-busy"], vc = { class: "tm-dialog__head" }, yc = { class: "tm-dialog__kicker" }, bc = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, xc = { class: "tm-mono" }, Sc = { class: "tm-dialog__desc" }, Cc = { class: "tm-mono" }, wc = ["disabled"], Tc = {
	key: 0,
	class: "tm-dialog__body"
}, Ec = {
	key: 0,
	class: "tm-field"
}, Dc = ["value", "disabled"], Oc = { value: "" }, kc = ["value"], Ac = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, jc = { class: "tm-banner__copy" }, Mc = {
	key: 1,
	class: "tm-banner tm-banner--info",
	role: "status"
}, Nc = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Pc = { class: "tm-banner__copy" }, Fc = { class: "tm-field" }, Ic = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Lc = { class: "tm-field__label" }, Rc = { class: "tm-field__hint" }, zc = { class: "tm-preview-grid" }, Bc = { class: "tm-preview-stat is-highlight" }, Vc = { class: "tm-preview-stat" }, Hc = { class: "tm-preview-stat" }, Uc = { class: "tm-preview-stat" }, Wc = { class: "tm-preview-stat" }, Gc = { class: "tm-preview-stat" }, Kc = { class: "tm-preview-stat" }, qc = { class: "tm-seat-meter__head" }, Jc = { class: "tm-badge tm-badge--neutral" }, Yc = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, Xc = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, Zc = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, Qc = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, $c = ["disabled"], el = ["disabled"], tl = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, nl = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, rl = { class: "tm-banner__copy" }, il = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, al = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, ol = {
	key: 4,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, sl = { class: "tm-banner__copy" }, cl = {
	key: 5,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ll = { class: "tm-banner__copy" }, ul = {
	key: 1,
	class: "tm-dialog__body"
}, dl = { class: "tm-preview-grid" }, fl = { class: "tm-preview-stat" }, pl = { class: "tm-preview-stat is-highlight" }, ml = { class: "tm-preview-stat" }, hl = { class: "tm-preview-stat" }, gl = { class: "tm-preview-stat" }, _l = ["disabled"], vl = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, yl = { class: "tm-banner__copy" }, bl = ["aria-busy"], xl = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Sl = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Cl = { class: "tm-cell-primary" }, wl = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Tl = { class: "tm-cell-sub" }, El = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, Dl = ["onClick"], Ol = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, kl = ["disabled"], Al = { class: "tm-field__hint tm-tabular" }, jl = ["disabled"], Ml = { class: "tm-dialog__foot" }, Nl = { class: "tm-dialog__foot-right" }, Pl = ["disabled"], Fl = ["disabled"], Il = { class: "tm-field__hint" }, Ll = { class: "tm-dialog__foot-right" }, Rl = /* @__PURE__ */ n({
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
		ee(c, () => n.open && n.visible, () => n.visible);
		let l = k("preview"), u = k([]), d = k(!1), p = k(""), m = k(""), _ = k(null), y = k(null), T = k(!1), O = k(""), M = k(""), P = k(!1), F = k(""), I = k(!1), L = k(""), R = k(""), z = k(null), B = k(null), V = k(!1), te = k(""), H = null, U = null, W = null, G = null, K = 0, q = C(() => n.open && n.visible), ne = C(() => !n.initialTeam), J = C(() => _.value?.id || m.value || n.target?.targetTeamId || ""), re = C(() => y.value?.counts.eligible_count ?? 0), ie = C(() => I.value || P.value || T.value || !_.value || !y.value ? !1 : y.value.capacity.can_submit && re.value > 0), Y = C(() => {
			let e = y.value?.capacity;
			return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
		}), ae = C(() => {
			let e = y.value?.capacity;
			if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
			let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
			return Math.min(Math.max(0, 100 - Y.value), Math.max(0, t));
		}), X = C(() => {
			let e = y.value?.capacity;
			return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
		}), Z = C(() => {
			let e = y.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
			return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
		}), se = C(() => {
			let e = y.value?.capacity;
			return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
		}), Q = C(() => B.value?.page ?? 1), ce = C(() => Math.max(1, Math.ceil((B.value?.total ?? z.value?.counts.unique_count ?? 0) / (B.value?.page_size ?? 20))));
		function le(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function ue() {
			H && (H.abort(), H = null, d.value = !1), U && (U.abort(), U = null, T.value = !1), W && (W.abort(), W = null, V.value = !1), G && (G.abort(), G = null, P.value = !1);
		}
		function de() {
			K++, ue(), l.value = "preview", u.value = [], d.value = !1, p.value = "", m.value = "", _.value = null, y.value = null, T.value = !1, O.value = "", M.value = "", P.value = !1, F.value = "", I.value = !1, L.value = "", R.value = "", z.value = null, B.value = null, V.value = !1, te.value = "";
		}
		function fe() {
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
		async function pe(e) {
			let t = fe();
			if (!q.value || !e || !t) return;
			U && U.abort();
			let r = new AbortController();
			U = r, T.value = !0, O.value = "";
			try {
				let i = await n.api.previewJoin(e, t, r.signal);
				if (r.signal.aborted || !q.value) return;
				y.value = i;
			} catch (e) {
				if (le(e) || r.signal.aborted) return;
				y.value = null, O.value = e instanceof N || e instanceof Error ? e.message : "生成加入预览失败";
			} finally {
				U === r && (U = null, T.value = !1);
			}
		}
		async function me(e) {
			if (!e) return;
			m.value = e;
			let t = u.value.find((t) => t.id === e);
			if (t) {
				_.value = t, await pe(e);
				return;
			}
			H && H.abort();
			let r = new AbortController();
			H = r, d.value = !0, p.value = "";
			try {
				let t = await n.api.detail(e, r.signal);
				if (r.signal.aborted || !q.value) return;
				_.value = t.team, await pe(t.team.id);
			} catch (e) {
				if (le(e) || r.signal.aborted) return;
				p.value = e instanceof N || e instanceof Error ? e.message : "获取目标 Team 信息失败";
			} finally {
				H === r && (H = null, d.value = !1);
			}
		}
		async function he() {
			if (!q.value) return;
			H && H.abort();
			let e = new AbortController();
			H = e, d.value = !0, p.value = "";
			try {
				let t = await n.api.list({
					page: 1,
					page_size: 50,
					include_facets: "0"
				}, e.signal);
				if (e.signal.aborted || !q.value) return;
				u.value = t.items, t.items.length === 1 && (m.value = t.items[0].id, _.value = t.items[0], await pe(t.items[0].id));
			} catch (t) {
				if (le(t) || e.signal.aborted) return;
				p.value = t instanceof N || t instanceof Error ? t.message : "加载可选 Team 列表失败";
			} finally {
				H === e && (H = null, d.value = !1);
			}
		}
		async function ge() {
			de(), q.value && n.target && (n.initialTeam ? (_.value = n.initialTeam, m.value = n.initialTeam.id, await pe(n.initialTeam.id)) : n.target.targetTeamId ? await me(n.target.targetTeamId) : await he());
		}
		function _e(e) {
			if (P.value || I.value) return;
			let t = e.target.value;
			y.value = null, O.value = "", L.value = "", R.value = "", t ? me(t) : (m.value = "", _.value = null);
		}
		async function ve() {
			if (!q.value || !_.value || P.value) return;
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
			let r = _.value.id, a = _.value.revision, o = K, s = new AbortController();
			G = s;
			let c = () => !s.signal.aborted && o === K && q.value && _.value?.id === r && m.value === r;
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
				o >= 0 && u.value.splice(o, 1, e.team), i("teamUpdated", e.team), i("notify", "本地计划人数上限已更新，正在重新核算席位"), await pe(r);
			} catch (e) {
				if (le(e) || !c()) return;
				F.value = e instanceof N || e instanceof Error ? e.message : "设置本地计划人数上限失败";
			} finally {
				G === s && (G = null, P.value = !1);
			}
		}
		async function ye() {
			if (!ie.value || !_.value || !y.value) return;
			let e = fe();
			if (!e) return;
			let t = _.value.id, r = K;
			I.value = !0, L.value = "", R.value = "";
			try {
				let a = await n.api.submitJoin(t, e);
				if (i("submitted", a, t), r !== K) return;
				z.value = a, l.value = "receipt", i("notify", "批量加入请求已持久受理，逐项结果见回执。实际入组结果可在邀请列表或任务中心追踪。"), await be(1);
			} catch (e) {
				if (r !== K) return;
				if (e instanceof N) {
					if (e.status === 409 && (e.code === "team_revision_conflict" || e.code === "revision_conflict")) {
						R.value = "工作区状态已变更，已自动重新核算最新席位与名单，请二次确认后提交。", await me(t);
						return;
					}
					if (e.status === 409 && e.code === "team_limit_required") {
						R.value = "需要先配置本地计划人数上限，已重新加载席位核算。", await pe(t);
						return;
					}
					L.value = e.message || oe(e.code);
				} else L.value = e instanceof Error ? e.message : "发起加入请求失败";
			} finally {
				r === K && (I.value = !1);
			}
		}
		async function be(e) {
			if (!q.value || !z.value || V.value || e < 1 || B.value && e > ce.value) return;
			let t = z.value.team_id, r = z.value.id;
			W && W.abort();
			let i = new AbortController();
			W = i, V.value = !0, te.value = "";
			try {
				let a = await n.api.getJoinRequest(t, r, {
					page: e,
					page_size: B.value?.page_size ?? 20
				}, i.signal);
				if (i.signal.aborted || !q.value || z.value?.id !== r) return;
				z.value = a.request, B.value = a;
			} catch (e) {
				if (le(e) || i.signal.aborted) return;
				te.value = e instanceof Error ? e.message : "加载回执明细失败";
			} finally {
				W === i && (W = null, V.value = !1);
			}
		}
		xr({
			visible: () => q.value && l.value === "receipt",
			shouldPoll: () => !!(z.value && [
				"preparing",
				"queued",
				"running",
				"waiting"
			].includes(z.value.status)),
			onPoll: () => be(Q.value)
		});
		function xe(e) {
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
		function Se(e) {
			return e === "preparing" ? "正在准备" : we(e);
		}
		function Ce() {
			I.value || P.value || (ue(), i("close"));
		}
		function Ee(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Ce();
		}
		return a(() => [
			n.open,
			n.initialTeam?.id,
			n.target
		], () => {
			n.open ? (de(), n.visible && ge()) : (K++, ue(), I.value = !1);
		}, { immediate: !0 }), a(() => n.visible, (e) => {
			e ? n.open && (l.value === "receipt" && z.value || (_.value ? y.value || pe(_.value.id) : ge())) : ue();
		}), b(() => {
			K++, ue();
		}), (t, n) => (r(), A("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": I.value || P.value || T.value || V.value,
			onCancel: x(Ce, ["prevent"]),
			onClick: Ee
		}, [
			v("div", vc, [v("div", null, [
				v("p", yc, w(l.value === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				v("h3", bc, [j(w(l.value === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), l.value === "receipt" && z.value ? (r(), A(h, { key: 0 }, [v("span", xc, "#" + w(z.value.id), 1), v("span", {
					class: g(["tm-badge", `tm-badge--${S(Te)(z.value.status)}`]),
					role: "status"
				}, w(Se(z.value.status)), 3)], 64)) : f("", !0)]),
				v("p", Sc, [_.value ? (r(), A(h, { key: 0 }, [
					n[7] ||= j(" 目标工作区：", -1),
					v("strong", null, w(_.value.display_name || _.value.name || _.value.workspace_id), 1),
					n[8] ||= j(" （", -1),
					v("span", Cc, w(_.value.workspace_id), 1),
					n[9] ||= j("） ", -1)
				], 64)) : (r(), A(h, { key: 1 }, [j(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: I.value || P.value,
				onClick: Ce
			}, " × ", 8, wc)]),
			l.value === "preview" ? (r(), A("div", Tc, [
				ne.value ? (r(), A("div", Ec, [
					n[10] ||= v("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
					v("select", {
						value: m.value,
						disabled: d.value || I.value || P.value,
						"aria-label": "选择目标 Team",
						onChange: _e
					}, [v("option", Oc, w(d.value ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (r(!0), A(h, null, s(u.value, (e) => (r(), A("option", {
						key: e.id,
						value: e.id
					}, w(e.display_name || e.name || e.workspace_id) + "（" + w(e.workspace_id) + " · 成员 " + w(S($)(e.confirmed_member_count, "待同步")) + "） ", 9, kc))), 128))], 40, Dc),
					p.value ? (r(), A("div", Ac, [v("div", jc, w(p.value), 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: n[0] ||= (t) => e.target?.targetTeamId ? me(e.target.targetTeamId) : he()
					}, " 重试 ")])) : f("", !0)
				])) : f("", !0),
				T.value ? (r(), A("div", Mc, [...n[11] ||= [v("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : f("", !0),
				O.value ? (r(), A("div", Nc, [v("div", Pc, w(O.value), 1), J.value ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[1] ||= (e) => pe(J.value)
				}, " 重新核算 ")) : f("", !0)])) : f("", !0),
				y.value ? (r(), A(h, { key: 3 }, [
					v("section", Fc, [v("div", Ic, [v("span", Lc, " 本次选定名单拆解（去重共 " + w(y.value.counts.unique_count) + " 个） ", 1), v("span", Rc, " 最近同步：" + w(y.value.team_last_synced_at ? e.formatDateTime(y.value.team_last_synced_at) : "尚未同步"), 1)]), v("div", zc, [
						v("div", Bc, [n[12] ||= v("span", null, "新加入目标", -1), v("strong", null, w(y.value.counts.new_count), 1)]),
						v("div", Vc, [n[13] ||= v("span", null, "已有邀请直接续接", -1), v("strong", null, w(y.value.counts.resume_invite_count), 1)]),
						v("div", Hc, [n[14] ||= v("span", null, "已是成员跳过", -1), v("strong", null, w(y.value.counts.already_member_count), 1)]),
						v("div", Uc, [n[15] ||= v("span", null, "同 Team 执行可复用", -1), v("strong", null, w(y.value.counts.same_team_active_count), 1)]),
						v("div", Wc, [n[16] ||= v("span", null, "已属其他Team跳过", -1), v("strong", null, w(y.value.counts.another_team_count), 1)]),
						v("div", Gc, [n[17] ||= v("span", null, "缺认证材料跳过", -1), v("strong", null, w(y.value.counts.missing_auth_count), 1)]),
						v("div", Kc, [n[18] ||= v("span", null, "账号不可用或身份变化", -1), v("strong", null, w(y.value.counts.unavailable_count), 1)])
					])]),
					v("section", { class: g(["tm-seat-meter", se.value]) }, [
						v("div", qc, [n[19] ||= v("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), v("span", Jc, " 依据：" + w(S(ke)(y.value.capacity.basis)), 1)]),
						v("div", Yc, [v("div", {
							class: "tm-seat-meter__fill",
							style: D({ width: `${Y.value}%` })
						}, null, 4), v("div", {
							class: "tm-seat-meter__fill--added",
							style: D({ width: `${ae.value}%` })
						}, null, 4)]),
						v("div", Xc, [v("span", null, [
							n[20] ||= j(" 已购席位：", -1),
							v("strong", null, w(S($)(y.value.capacity.purchased_seats, "未返回", " 席")), 1),
							n[21] ||= j(" · 本地计划上限：", -1),
							v("strong", null, w(y.value.capacity.planned_member_limit !== null && y.value.capacity.planned_member_limit !== void 0 ? `${y.value.capacity.planned_member_limit} 人` : "未设置"), 1)
						]), v("span", null, [
							n[22] ||= j(" 当前占用：", -1),
							v("strong", null, w(S($)(y.value.capacity.occupied_count, "待同步", " 席")), 1),
							n[23] ||= j(" · 本次新增占席：", -1),
							v("strong", null, w(S($)(y.value.capacity.additional_required, "待同步", " 席")), 1),
							n[24] ||= j(" · 提交后剩余：", -1),
							v("strong", null, w(S($)(X.value, "待同步", " 席")), 1)
						])])
					], 2),
					y.value.capacity.blocking_reason_code === "team_limit_required" ? (r(), A("div", Zc, [
						n[25] ||= v("div", { class: "tm-banner__copy" }, [v("strong", null, "需先设置本地计划人数上限："), v("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
						v("div", Qc, [o(v("input", {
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
						}, null, 8, $c), [[E, M.value]]), v("button", {
							type: "button",
							class: "tm-btn tm-btn--primary tm-btn--sm",
							disabled: P.value,
							onClick: ve
						}, w(P.value ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, el)]),
						F.value ? (r(), A("span", tl, w(F.value), 1)) : f("", !0)
					])) : !y.value.capacity.can_submit && y.value.capacity.blocking_reason_code ? (r(), A("div", nl, [v("div", rl, w(S(oe)(y.value.capacity.blocking_reason_code)), 1)])) : f("", !0),
					Z.value ? (r(), A("div", il, [...n[26] ||= [v("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : f("", !0),
					y.value.requires_sync ? (r(), A("div", al, [...n[27] ||= [v("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : f("", !0)
				], 64)) : f("", !0),
				R.value ? (r(), A("div", ol, [v("div", sl, w(R.value), 1)])) : f("", !0),
				L.value ? (r(), A("div", cl, [v("div", ll, w(L.value), 1)])) : f("", !0)
			])) : z.value ? (r(), A("div", ul, [
				v("div", dl, [
					v("div", fl, [n[28] ||= v("span", null, "待处理", -1), v("strong", null, w(z.value.counts.pending_count), 1)]),
					v("div", pl, [n[29] ||= v("span", null, "已受理（含复用）", -1), v("strong", null, w(z.value.counts.accepted_count), 1)]),
					v("div", ml, [n[30] ||= v("span", null, "复用进行中", -1), v("strong", null, w(z.value.counts.reused_count), 1)]),
					v("div", hl, [n[31] ||= v("span", null, "跳过", -1), v("strong", null, w(z.value.counts.skipped_count), 1)]),
					v("div", gl, [n[32] ||= v("span", null, "受理失败", -1), v("strong", null, w(z.value.counts.failed_count), 1)])
				]),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: V.value,
					onClick: n[3] ||= (e) => be(Q.value)
				}, w(V.value ? "正在刷新回执…" : "刷新回执"), 9, _l),
				te.value ? (r(), A("div", vl, [v("div", yl, w(te.value), 1)])) : f("", !0),
				v("div", {
					class: "tm-candidate-list",
					style: { "max-height": "280px" },
					"aria-busy": V.value
				}, [B.value?.items.length ? f("", !0) : (r(), A("div", xl, " 当前页暂无明细条目。 ")), (r(!0), A(h, null, s(B.value?.items ?? [], (e) => (r(), A("div", {
					key: e.ordinal,
					class: "tm-candidate-row"
				}, [v("div", Sl, [v("div", Cl, [n[33] ||= v("span", null, "目标账号", -1), v("span", wl, w(e.account_id ? `#${e.account_id}` : `目标 ${e.ordinal + 1}`), 1)]), v("div", Tl, w(e.message || (e.reason_code ? S(oe)(e.reason_code) : "等待后台处理")), 1)]), v("div", El, [v("span", { class: g(["tm-badge", `tm-badge--${xe(e.acceptance_status).tone}`]) }, w(xe(e.acceptance_status).label), 3), e.task_id ? (r(), A("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: (t) => i("openTask", e.task_id, e.run_id)
				}, " 查看任务 ", 8, Dl)) : f("", !0)])]))), 128))], 8, bl),
				ce.value > 1 ? (r(), A("div", Ol, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Q.value <= 1 || V.value,
						onClick: n[4] ||= (e) => be(Q.value - 1)
					}, " 上一页 ", 8, kl),
					v("span", Al, " 第 " + w(Q.value) + " / " + w(ce.value) + " 页（共 " + w(B.value?.total ?? z.value.counts.unique_count) + " 条） ", 1),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Q.value >= ce.value || V.value,
						onClick: n[5] ||= (e) => be(Q.value + 1)
					}, " 下一页 ", 8, jl)
				])) : f("", !0)
			])) : f("", !0),
			v("div", Ml, [l.value === "preview" ? (r(), A(h, { key: 0 }, [n[34] ||= v("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), v("div", Nl, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: I.value || P.value,
				onClick: Ce
			}, " 取消 ", 8, Pl), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !ie.value,
				onClick: ye
			}, w(I.value ? "正在受理…" : "确认发起加入"), 9, Fl)])], 64)) : (r(), A(h, { key: 1 }, [v("span", Il, " 共请求 " + w(z.value?.counts.requested_count ?? 0) + " 个目标账号 ", 1), v("div", Ll, [J.value ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: n[6] ||= (e) => i("openTeamDetail", J.value)
			}, " 进入 Team 邀请列表追踪 ")) : f("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: Ce
			}, " 完成并关闭 ")])], 64))])
		], 40, _c));
	}
});
// src/features/teams/useTeamsList.ts
function zl(t, n) {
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
			label: `母号角色：${ce(r.role)}`,
			removeLabel: "清除母号角色筛选"
		}), r.last_sync_status && e.push({
			key: "last_sync_status",
			label: `同步状态：${de(r.last_sync_status)}`,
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
	return xr({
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
function Bl(e, t) {
	let n = k(!1), r = k(/* @__PURE__ */ new Set());
	async function i(n) {
		if (r.value.has(n.id)) return;
		let i = new Set(r.value);
		i.add(n.id), r.value = i;
		try {
			let r = await e.api.syncTeam(n.id);
			e.callbacks.notify(r.reused ? `工作区「${Z(n)}」已有进行中的同步任务` : `已启动工作区「${Z(n)}」同步`), await t.fetchList({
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
var Vl = {
	scope: "col",
	class: "ui-col-check"
}, Hl = [
	"checked",
	"indeterminate",
	"disabled"
], Ul = { scope: "col" }, Wl = { scope: "col" }, Gl = { class: "list-filter-options" }, Kl = { class: "list-filter-option" }, ql = ["checked"], Jl = [
	"value",
	"checked",
	"onChange"
], Yl = { key: 0 }, Xl = { class: "list-filter-actions" }, Zl = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, Ql = {
	scope: "col",
	title: "远端待接受的邀请数"
}, $l = { scope: "col" }, eu = { scope: "col" }, tu = { scope: "col" }, nu = { class: "list-filter-options" }, ru = { class: "list-filter-option" }, iu = ["checked"], au = [
	"value",
	"checked",
	"onChange"
], ou = { key: 0 }, su = { class: "list-filter-actions" }, cu = /* @__PURE__ */ n({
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
			v("th", Vl, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页工作区",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.empty,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, Hl)]),
			v("th", Ul, [n[23] ||= j(" 工作区 ", -1), u(W, {
				label: "工作区",
				onStart: n[1] ||= (e) => a("resize", 1, e),
				onNudge: n[2] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", Wl, [u(z, {
				label: "管理母号",
				active: !!e.query.role,
				summary: e.query.role ? S(ce)(e.query.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[6] ||= (e) => a("filter", e ? "role" : null)
			}, {
				default: i(() => [v("fieldset", Gl, [
					n[25] ||= v("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
					v("label", Kl, [v("input", {
						type: "radio",
						name: "team-role",
						value: "",
						checked: !e.query.role,
						onChange: n[3] ||= (e) => a("role", "")
					}, null, 40, ql), n[24] ||= v("span", null, "全部角色", -1)]),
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
						}, null, 40, Jl),
						v("span", null, w(t.label), 1),
						l("role", t.value) === null ? f("", !0) : (r(), A("small", Yl, w(l("role", t.value)), 1))
					])), 64))
				]), v("div", Xl, [v("button", {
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
			]), u(W, {
				label: "管理母号",
				onStart: n[7] ||= (e) => a("resize", 2, e),
				onNudge: n[8] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", Zl, [n[26] ||= j(" 已确认 ", -1), u(W, {
				label: "已确认成员",
				onStart: n[9] ||= (e) => a("resize", 3, e),
				onNudge: n[10] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", Ql, [n[27] ||= j(" 待接受 ", -1), u(W, {
				label: "待接受邀请",
				onStart: n[11] ||= (e) => a("resize", 4, e),
				onNudge: n[12] ||= (e) => a("nudge", 4, e)
			})]),
			v("th", $l, [n[28] ||= j(" 处理中 ", -1), u(W, {
				label: "处理中",
				onStart: n[13] ||= (e) => a("resize", 5, e),
				onNudge: n[14] ||= (e) => a("nudge", 5, e)
			})]),
			v("th", eu, [n[29] ||= j(" 席位 / 上限 ", -1), u(W, {
				label: "席位 / 上限",
				onStart: n[15] ||= (e) => a("resize", 6, e),
				onNudge: n[16] ||= (e) => a("nudge", 6, e)
			})]),
			v("th", tu, [u(z, {
				label: "最近同步",
				active: !!e.query.last_sync_status,
				summary: e.query.last_sync_status ? S(de)(e.query.last_sync_status) : "",
				open: e.visible && e.openFilter === "last_sync_status",
				"onUpdate:open": n[20] ||= (e) => a("filter", e ? "last_sync_status" : null)
			}, {
				default: i(() => [v("fieldset", nu, [
					n[31] ||= v("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
					v("label", ru, [v("input", {
						type: "radio",
						name: "team-sync",
						value: "",
						checked: !e.query.last_sync_status,
						onChange: n[17] ||= (e) => a("sync-status", "")
					}, null, 40, iu), n[30] ||= v("span", null, "全部同步状态", -1)]),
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
						}, null, 40, au),
						v("span", null, w(t.label), 1),
						l("last_sync_status", t.value) === null ? f("", !0) : (r(), A("small", ou, w(l("last_sync_status", t.value)), 1))
					])), 64))
				]), v("div", su, [v("button", {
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
			]), u(W, {
				label: "最近同步",
				onStart: n[21] ||= (e) => a("resize", 7, e),
				onNudge: n[22] ||= (e) => a("nudge", 7, e)
			})]),
			n[32] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), lu = { class: "ui-col-check" }, uu = ["aria-label", "checked"], du = { "data-label": "工作区" }, fu = { class: "tm-workspace-identity" }, pu = { class: "tm-workspace-copy" }, mu = { class: "tm-workspace-title-row" }, hu = ["title"], gu = { class: "tm-workspace-sub" }, _u = ["title"], vu = { class: "tm-workspace-sub" }, yu = ["aria-label"], bu = { "data-label": "管理母号" }, xu = { class: "tm-cell-stack" }, Su = { class: "tm-cell-primary" }, Cu = ["title"], wu = { key: 1 }, Tu = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, Eu = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Du = { "data-label": "已确认成员" }, Ou = { class: "tm-metric-cell" }, ku = { "data-label": "待接受邀请" }, Au = { class: "tm-metric-cell" }, ju = { "data-label": "处理中" }, Mu = { class: "tm-metric-cell" }, Nu = { "data-label": "席位 / 上限" }, Pu = { class: "tm-cell-stack" }, Fu = { class: "tm-cell-primary" }, Iu = { class: "tm-cell-sub" }, Lu = { "data-label": "最近同步" }, Ru = { class: "tm-cell-stack" }, zu = { class: "tm-cell-primary" }, Bu = {
	key: 0,
	class: "tm-badge__dot"
}, Vu = { class: "tm-cell-sub tm-tabular" }, Hu = { "data-label": "操作" }, Uu = { class: "tm-row-actions" }, Wu = ["disabled"], Gu = ["data-team-more"], Ku = /* @__PURE__ */ n({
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
			v("td", lu, [v("input", {
				type: "checkbox",
				"aria-label": `选择工作区 ${S(Z)(e.team)}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.team.id, t.target.checked)
			}, null, 40, uu)]),
			v("td", du, [v("div", fu, [v("div", {
				class: "tm-workspace-avatar",
				style: D({ "--tm-hue": String(S(Fe)(e.team.workspace_id)) }),
				"aria-hidden": "true"
			}, w(S(Ie)(S(Z)(e.team))), 5), v("div", pu, [
				v("div", mu, [v("button", {
					type: "button",
					class: "tm-workspace-name-btn",
					title: S(Z)(e.team),
					onClick: o[1] ||= (t) => n("open-detail", e.team.id, "members")
				}, w(S(Z)(e.team)), 9, hu)]),
				v("div", gu, [v("span", {
					class: "tm-mono",
					title: e.team.workspace_id
				}, w(e.team.workspace_id), 9, _u)]),
				v("div", vu, [v("span", { class: g(["tm-badge", a(S(me)(e.team.availability?.status))]) }, w(S(pe)(e.team.availability?.status)), 3)]),
				e.team.last_sync_status === "failed" || S(he)(e.team) ? (r(), A("div", {
					key: 0,
					class: g(["tm-cell-sub tm-availability-reason", { "is-danger": e.team.last_sync_status === "failed" }])
				}, w(e.team.last_sync_status === "failed" ? S(ge)(e.team) : S(he)(e.team)), 3)) : f("", !0),
				e.team.latest_sync_task?.task_id ? (r(), A("button", {
					key: 1,
					type: "button",
					class: "tm-link-btn tm-tabular",
					"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
					onClick: o[2] ||= (t) => n("task", e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
				}, " 同步任务 #" + w(e.team.latest_sync_task.task_id), 9, yu)) : f("", !0)
			])])]),
			v("td", bu, [v("div", xu, [v("div", Su, [e.team.manager_account.id ? (r(), A("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn",
				title: e.team.manager_account.email || void 0,
				onClick: o[3] ||= (t) => n("account", e.team.manager_account.id)
			}, w(e.team.manager_account.email || `#${e.team.manager_account.id}`), 9, Cu)) : (r(), A("span", wu, w(e.team.manager_account.email || "—"), 1))]), v("div", Tu, [v("span", { class: g(["tm-badge", a(S(le)(e.team.role))]) }, w(S(ce)(e.team.role)), 3), e.team.manager_account.archived ? (r(), A("span", Eu, "已归档")) : f("", !0)])])]),
			v("td", Du, [v("div", Ou, [v("span", { class: g(["tm-metric-val", { "is-null": e.team.confirmed_member_count === null }]) }, w(S($)(e.team.confirmed_member_count, "待同步")), 3)])]),
			v("td", ku, [v("div", Au, [v("span", { class: g(["tm-metric-val", { "is-null": e.team.pending_invite_count === null }]) }, w(S($)(e.team.pending_invite_count, "待同步")), 3)])]),
			v("td", ju, [v("div", Mu, [v("span", { class: g(["tm-metric-val", { "is-processing": (e.team.processing_count ?? 0) > 0 }]) }, w(S($)(e.team.processing_count, "—")), 3)])]),
			v("td", Nu, [v("div", Pu, [v("div", Fu, [v("span", null, w(S(Ae)(e.team).primary), 1)]), v("div", Iu, [v("span", { class: g(["tm-badge", a(S(Ae)(e.team).tone)]) }, w(S(Ae)(e.team).secondary), 3)])])]),
			v("td", Lu, [v("div", Ru, [v("div", zu, [v("span", { class: g(["tm-badge", a(S(fe)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), A("span", Bu)) : f("", !0), j(" " + w(S(de)(e.team.last_sync_status)), 1)], 2)]), v("div", Vu, w(e.team.last_synced_at ? e.formatDateTime(e.team.last_synced_at) : "暂无成功快照"), 1)])]),
			v("td", Hu, [v("div", Uu, [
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
				}, w(e.syncing ? "同步中" : "同步"), 9, Wu),
				u(S(ne), {
					open: e.visible && e.openActionId === e.team.id,
					modal: !1,
					"onUpdate:open": o[12] ||= (t) => n("menu", t ? e.team.id : null)
				}, {
					default: i(() => [u(S(ie), { "as-child": "" }, {
						default: i(() => [v("button", {
							type: "button",
							class: "tm-inline-menu-trigger",
							"data-team-more": e.team.id,
							"aria-label": "更多操作"
						}, "···", 8, Gu)]),
						_: 1
					}), u(S(J), null, {
						default: i(() => [u(S(re), {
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
}), qu = ["aria-busy"], Ju = /* @__PURE__ */ n({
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = U({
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
			u(cu, {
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
			v("tbody", null, [(r(!0), A(h, null, s(e.items, (t) => (r(), _(Ku, {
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
			]))), 128)), e.items.length ? f("", !0) : (r(), _(H, {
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
		], 4)], 40, qu));
	}
}), Yu = ["aria-busy"], Xu = { class: "tm-dialog__head" }, Zu = ["disabled"], Qu = {
	key: 0,
	class: "tm-cell-stack"
}, $u = { class: "tm-field__hint tm-mono" }, ed = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, td = { class: "tm-banner__copy" }, nd = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, rd = { class: "tm-dialog__foot-right" }, id = ["disabled"], ad = ["disabled"], od = /* @__PURE__ */ n({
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
		ee(o, () => s.value, () => n.visible);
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
		}, [v("div", Xu, [n[0] ||= v("div", null, [v("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), v("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: c.value,
			onClick: h
		}, "×", 8, Zu)]), v("form", {
			class: "tm-dialog__body",
			onSubmit: x(g, ["prevent"])
		}, [
			e.team ? (r(), A("div", Qu, [v("strong", null, w(S(Z)(e.team)), 1), v("span", $u, w(e.team.workspace_id), 1)])) : f("", !0),
			n[2] ||= v("div", { class: "tm-banner tm-banner--warning" }, [v("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, "将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。")], -1),
			l.value ? (r(), A("div", ed, [v("div", td, w(l.value), 1)])) : f("", !0),
			v("div", nd, [n[1] ||= v("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), v("div", rd, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: c.value,
				onClick: h
			}, w(u.value ? "关闭并刷新" : "取消"), 9, id), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: c.value || !e.team || u.value
			}, w(c.value ? "删除中…" : "确认删除"), 9, ad)])])
		], 32)], 40, Yu));
	}
}), sd = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, cd = { class: "ui-list-count" }, ld = { key: 0 }, ud = { class: "tm-search-box" }, dd = ["disabled"], fd = ["disabled"], pd = {
	key: 0,
	class: "ui-list-bulkbar"
}, md = { class: "ui-list-bulkbar__count" }, hd = /* @__PURE__ */ n({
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
		let D = zl(s, {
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
		}), { query: O, searchDraft: M, loading: N, error: P, items: F, total: I, facets: L, selectedIds: ee, pageSelected: R, pageIndeterminate: z, activeFilterChips: H, isFiltered: U, toggleSelectAllPage: W, toggleSelectRow: G, clearSelection: K, removeFilter: q, clearAllFilters: ne, clearSearch: J, applyRoleFilter: re, applySyncStatusFilter: ie, handlePageChange: Y, handleSizeChange: ae, fetchList: X, submitSearch: oe } = D, { bulkSyncing: se, syncingIds: Q, handleSyncOne: ce, handleBulkSync: le } = Bl(s, D);
		function ue(e) {
			C(), s.callbacks.openTasksForTeam(e.id, Z(e));
		}
		function de(e) {
			C(), l("open-edit", e);
		}
		function fe(e) {
			C(), l("open-change-manager", e);
		}
		function pe(e) {
			y = _.value?.querySelector(`[data-team-more="${e.id}"]`) ?? null, C(), g.value = { ...e };
		}
		function me() {
			g.value = null, t(() => {
				s.visible && (y?.isConnected ? y : _.value?.querySelector(".ui-table-scroll"))?.focus(), y = null;
			});
		}
		async function he(e) {
			let t = g.value ? Z(g.value) : e;
			D.removeDeleted(e), s.callbacks.notify(`已删除工作区「${t}」的本地管理记录`), await D.refreshAfterDelete();
		}
		return b(() => {
			window.removeEventListener("scroll", T, !0), window.removeEventListener("resize", C);
		}), n({ refresh: (e) => X({
			silent: e?.silent,
			includeFacets: +!e?.silent
		}) }), (t, n) => (r(), A("div", {
			ref_key: "listRootRef",
			ref: _,
			class: "tm-root"
		}, [v("section", sd, [
			u(te, { filtered: S(U) }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !S(ee).size || S(se),
						onClick: n[3] ||= (e) => void S(le)()
					}, w(S(se) ? "同步提交中…" : "同步选中"), 9, dd),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: S(N),
						onClick: n[4] ||= (e) => void S(X)()
					}, w(S(N) ? "刷新中…" : "刷新"), 9, fd),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: n[5] ||= (e) => l("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: i(() => [
					v("span", cd, [j(" 共 " + w(S(I).toLocaleString()) + " 个工作区 ", 1), S(ee).size ? (r(), A("small", ld, "已选 " + w(S(ee).size) + " 项", 1)) : f("", !0)]),
					v("div", ud, [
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
							onKeydown: n[1] ||= m(x((...e) => S(oe) && S(oe)(...e), ["prevent"]), ["enter"])
						}, null, 544), [[E, S(M)]]),
						S(M) ? (r(), A("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[2] ||= (...e) => S(J) && S(J)(...e)
						}, " × ")) : f("", !0)
					]),
					u(B, {
						items: S(H),
						onRemove: S(q)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S(ee).size ? (r(), A("div", pd, [v("span", md, "已跨页选中 " + w(S(ee).size) + " 个工作区", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[6] ||= (...e) => S(K) && S(K)(...e)
			}, " 清空选择 ")])) : f("", !0),
			u(Ju, {
				items: S(F),
				query: S(O),
				facets: S(L),
				"selected-ids": S(ee),
				"syncing-ids": S(Q),
				loading: S(N),
				error: S(P),
				"is-filtered": S(U),
				visible: e.visible,
				"open-filter": p.value,
				"open-action-id": h.value,
				"delete-open": !!g.value,
				"page-selected": S(R),
				"page-indeterminate": S(z),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: S(W),
				onSelect: S(G),
				onRole: S(re),
				onSyncStatus: S(ie),
				onFilter: n[7] ||= (e) => p.value = e,
				onCloseMenu: C,
				onRefresh: n[8] ||= (e) => void S(X)(),
				onClearFilters: S(ne),
				onOpenBind: n[9] ||= (e) => l("open-bind"),
				onOpenDetail: n[10] ||= (e, t) => l("open-detail", e, t),
				onOpenJoin: n[11] ||= (e) => l("open-join", e),
				onSync: n[12] ||= (e) => void S(ce)(e),
				onMenu: n[13] ||= (e) => h.value = e,
				onTasks: ue,
				onEdit: de,
				onChangeManager: fe,
				onDelete: pe,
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
			u(V, {
				page: S(O).page,
				size: S(O).page_size,
				total: S(I),
				busy: S(N),
				label: "Team 工作区列表分页",
				"onUpdate:page": S(Y),
				"onUpdate:size": S(ae)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]), u(od, {
			api: e.api,
			team: g.value,
			open: !!g.value,
			visible: e.visible,
			onClose: me,
			onDeleted: n[16] ||= (e) => void he(e),
			onConflict: n[17] ||= (e) => void S(X)({ silent: !0 })
		}, null, 8, [
			"api",
			"team",
			"open",
			"visible"
		])], 512));
	}
});
// src/features/teams/useTeamsNavigation.ts
function gd(e) {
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
function _d(e) {
	let { listRef: n } = e, r = gd(e.initialNavigation), i = k(r.view), a = k(r.team_id ?? null), o = k(r.section ?? "members"), s = k({}), c = C(() => a.value && s.value[a.value] || ""), l = k(0), u = y(null);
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
		let p = gd(r), m = i.value === "list";
		e.closeExternalInviteForNavigation(p), p.view === "detail" && p.team_id ? (m && typeof window < "u" && (l.value = window.scrollY || 0), i.value = "detail", a.value = p.team_id, o.value = p.section ?? "members", typeof window < "u" && m && t(() => window.scrollTo({ top: 0 }))) : (i.value = "list", a.value = null, o.value = "members", s.value = {}, u.value = null, t(() => {
			typeof window < "u" && window.scrollTo({ top: l.value }), n.value?.refresh({ silent: !0 });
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
function vd(e) {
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
	function ee() {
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
		closeDialogs: ee
	};
}
// src/features/teams/TeamsPageShell.vue?vue&type=script&setup=true&lang.ts
var yd = { class: "tm-page-shell" }, bd = /* @__PURE__ */ n({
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
		let n = e, i = k(n.initialVisible), a = k(null), s = k(null), c = _d({
			initialNavigation: n.initialNavigation,
			callbacks: () => n.callbacks,
			listRef: a,
			closeExternalInviteForNavigation: (e) => w.closeExternalInviteForNavigation(e)
		}), { view: l, activeTeamId: d, activeSection: p, joinRequestFilterId: m, activeDetailTeam: h, clearJoinRequestFilter: g, navigationState: v, navigate: y, handleOpenDetail: b, handleBackToList: x, handleUpdateSection: C } = c, w = vd({
			navigation: c,
			listRef: a,
			detailRef: s
		}), { bindModalOpen: T, bindModalMode: E, bindTargetTeam: D, editModalOpen: j, editingTeam: M, candidateModalOpen: N, candidateTeam: P, joinModalOpen: F, joinInitialTeam: I, joinTarget: L, externalInviteModalOpen: ee, externalInviteTeam: R, openBindModal: z, handleOpenChangeManager: B, handleOpenEdit: V, handleOpenJoinFromTeam: te, handleOpenExternalInvite: H, openJoinFromAccounts: U, handleConfirmCandidates: W, handleTeamBound: G, handleManagerUpdated: K, handleOpenExistingTeam: q, handleTeamUpdated: ne, handleEditConflict: J, handleJoinSubmitted: re, handleExternalInviteSubmitted: ie, closeDialogs: Y } = w;
		function ae(e) {
			i.value = e;
		}
		async function X() {
			l.value === "detail" && d.value ? s.value?.refreshAll() : await a.value?.refresh();
		}
		return t({
			setVisible: ae,
			navigate: y,
			navigationState: v,
			openJoinFromAccounts: U,
			openBindModal: z,
			closeDialogs: Y,
			refresh: X
		}), (t, n) => (r(), A("div", yd, [
			o(u(hd, {
				ref_key: "listRef",
				ref: a,
				api: e.api,
				visible: i.value && S(l) === "list",
				callbacks: e.callbacks,
				onOpenDetail: S(b),
				onOpenBind: S(z),
				onOpenEdit: S(V),
				onOpenChangeManager: S(B),
				onOpenJoin: S(te)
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
			S(l) === "detail" && S(d) ? (r(), _(Rs, {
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
				onOpenEdit: S(V),
				onOpenChangeManager: S(B),
				onOpenJoin: S(te),
				onOpenExternalInvite: S(H),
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
			u(tn, {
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
			u(ac, {
				open: S(j),
				api: e.api,
				team: S(M),
				visible: i.value,
				onClose: n[3] ||= (e) => j.value = !1,
				onUpdated: S(ne),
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
			u(yr, {
				open: S(N),
				api: e.api,
				team: S(P),
				visible: i.value,
				onClose: n[4] ||= (e) => N.value = !1,
				onConfirmCandidates: S(W),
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
			u(Rl, {
				open: S(F),
				api: e.api,
				"initial-team": S(I),
				target: S(L),
				visible: i.value,
				"format-date-time": e.callbacks.formatDateTime,
				onClose: n[6] ||= (e) => F.value = !1,
				onSubmitted: S(re),
				onOpenTask: n[7] ||= (t, n) => e.callbacks.openTask(t, n),
				onOpenTeamDetail: n[8] ||= (e) => {
					F.value = !1, S(y)({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: S(ne),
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
			u(gc, {
				open: S(ee),
				api: e.api,
				team: S(R),
				visible: i.value,
				onClose: n[9] ||= (e) => ee.value = !1,
				onSubmitted: S(ie),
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
function xd(e, t) {
	let n = t.api ?? L(), r = T(bd, {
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
export { xd as mountTeams };
