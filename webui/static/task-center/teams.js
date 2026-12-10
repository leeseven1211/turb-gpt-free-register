import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, Q as l, S as u, Z as d, _ as f, a as p, c as m, d as h, dt as g, g as _, h as v, it as y, j as ee, l as b, lt as x, m as S, mt as C, n as w, o as te, pt as T, s as E, tt as D, v as O, x as k, y as A } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { a as j, c as M, i as N, n as P, o as F, s as I, t as L } from "./teams-BNl7iKm1.js";
import { t as ne } from "./useNativeDialog-DfoB6vAx.js";
import { t as R } from "./errorLabels-BBfo7YJe.js";
import { n as z } from "./tasks-CZxXcv3L.js";
import { i as B } from "./taskIds-BlchWwUp.js";
import { n as V, t as H } from "./ColumnResizer-a0P1Gypo.js";
import { r as U, t as re } from "./ListFilterSummary-DYPOWdLS.js";
import { t as W } from "./ListPagination-JnIXFJcm.js";
import { t as G } from "./ListResult-V97G8jWC.js";
import { t as ie } from "./ListToolbar-BhIFtclu.js";
import { t as ae } from "./TableState-0Tih13KL.js";
import { i as K, n as q, r as J, t as oe } from "./PopoverTrigger-CyZVnFyy.js";
// src/features/teams/statusLabels.ts
var Y = Object.freeze({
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
function se(e, t) {
	let n = String(e || t?.code || "").trim();
	return Y[n] || (n ? R({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function X(e) {
	return e.display_name || e.name || e.workspace_id;
}
function ce(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var Z = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function Q(e) {
	return Z[e] || "待核验";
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
function $(e) {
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
	return t?.message?.trim() || (t?.reason_code ? se(t.reason_code) : "");
}
function he(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? se(t.code) : "") || me(e) || "同步任务未返回失败原因，请查看最近同步任务";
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
	let t = ce(e);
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
		secondary: [Ee(t.stage), t.waiting_reason_code ? se(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: we(t.status)
	};
}
function Pe(e) {
	let t = e.latest_execution, n = t.error_info;
	return n ? {
		label: se(n.code, n),
		secondary: n.code,
		detail: n.message,
		tone: "danger"
	} : t.waiting_reason_code ? {
		label: se(t.waiting_reason_code),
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
		], i = e, c = t, l = D();
		ne(l, () => i.open && i.visible, () => i.visible);
		let u = D(""), d = D(!1), p = D(""), _ = D([]), y = D(null), w = D({}), T = D(!1), E = D(""), A = D(null), M = D(!1), N = D(""), P = D(""), R = D(Date.now()), z = D(""), B = D(""), V = D(""), H = D(!1), U = D(null), re = D(!1), W = null, G = null, ie = null, ae = !1, K = null, q = null, J = null, oe = 0, Y = S(() => i.open && i.visible), X = S(() => i.mode === "change_manager"), ce = S(() => _.value.find((e) => e.id === y.value) ?? null), Z = S(() => M.value || A.value?.status === "queued" || A.value?.status === "running"), ue = S(() => {
			if (re.value) return !0;
			if (!A.value || !A.value.expires_at) return !1;
			let e = Date.parse(A.value.expires_at);
			return Number.isFinite(e) && e <= R.value;
		}), de = S(() => A.value?.workspaces.find((e) => e.workspace_id === P.value) ?? null), fe = S(() => {
			let e = A.value;
			if (!e) return -1;
			if (e.status === "success" || e.stage === "complete") return n.length;
			let t = n.findIndex((t) => t.key === e.stage);
			return t >= 0 ? t : e.status === "queued" ? 0 : 1;
		}), $ = S(() => {
			if (H.value || Z.value || ue.value || !A.value || A.value.status !== "success" || A.value.manager_account.id !== y.value) return !1;
			let e = de.value;
			return !(!e || !Ae(e) || X.value && !i.team);
		});
		function pe() {
			K !== null && (window.clearTimeout(K), K = null), q !== null && (window.clearInterval(q), q = null), J !== null && (window.clearTimeout(J), J = null);
		}
		function me() {
			K !== null && (window.clearTimeout(K), K = null), G &&= (G.abort(), null), M.value = !1;
		}
		function he() {
			J !== null && (window.clearTimeout(J), J = null), W &&= (W.abort(), null);
		}
		function ge() {
			ie?.abort(), ie = null, T.value = !1;
		}
		function _e() {
			he(), me(), ge(), pe(), u.value = "", d.value = !1, p.value = "", _.value = [], w.value = {}, ae = !1, E.value = "", y.value = null, A.value = null, N.value = "", P.value = "", z.value = "", B.value = "", V.value = "", U.value = null, re.value = !1, R.value = Date.now();
		}
		function ve(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		async function ye() {
			if (!Y.value || ae || ie) return;
			let e = new AbortController(), t = oe;
			ie = e, T.value = !0, E.value = "";
			let n = () => t === oe && ie === e && Y.value && !e.signal.aborted;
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
				w.value = a, ae = !0;
			} catch (e) {
				if (!n()) return;
				E.value = e instanceof Error ? e.message : "读取本地关联失败";
			} finally {
				n() && (ie = null, T.value = !1);
			}
		}
		function be(e) {
			if (!Array.isArray(e)) return [];
			let t = [];
			for (let n of e) {
				if (!n || typeof n != "object") continue;
				let e = n, r = j(e.team_id);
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
			if (!Y.value) return;
			he();
			let e = new AbortController();
			W = e, d.value = !0, p.value = "";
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
				if (e.signal.aborted || W !== e || !Y.value) return;
				let a = i ? F(i) : null;
				if (!r.ok || !a || a.ok === !1 || !Array.isArray(a.items)) {
					let e = a && typeof a.error == "string" && a.error || a && typeof a.message == "string" && a.message || `加载本地账号失败（HTTP ${r.status}）`;
					throw Error(e);
				}
				let o = [];
				for (let e of a.items) {
					if (!e || typeof e != "object") continue;
					let t = e, n = j(t.id);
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
				if (ve(t) || e.signal.aborted || W !== e) return;
				p.value = t instanceof Error ? t.message : "加载账号列表失败";
			} finally {
				W === e && (W = null, d.value = !1);
			}
		}
		function Se() {
			J !== null && window.clearTimeout(J), J = window.setTimeout(() => {
				J = null, xe();
			}, 260);
		}
		function Ce() {
			u.value = "", xe();
		}
		function we(e) {
			return X.value && i.team?.manager_account.id === e.id;
		}
		function Te(e) {
			Z.value || H.value || (y.value !== e && (me(), q !== null && (window.clearInterval(q), q = null), A.value = null, N.value = "", P.value = "", re.value = !1), y.value = e, V.value = "", U.value = null);
		}
		function Ee(e) {
			let t = e.workspaces || [];
			if (X.value) {
				let e = t.find((e) => Ae(e));
				P.value = e?.workspace_id ?? "";
				return;
			}
			if (e.suggested_workspace_id && t.some((t) => t.workspace_id === e.suggested_workspace_id && Ae(t))) {
				P.value = e.suggested_workspace_id;
				return;
			}
			let n = t.filter(Ae);
			P.value = n.length === 1 ? n[0].workspace_id : "";
		}
		function De() {
			q === null && (q = window.setInterval(() => {
				R.value = Date.now();
			}, 5e3));
		}
		async function Oe(e, t) {
			if (Y.value && !t.signal.aborted) try {
				let n = await i.api.getBindingProbe(e, t.signal);
				if (t.signal.aborted || !Y.value) return;
				if (A.value = n, R.value = Date.now(), n.status === "queued" || n.status === "running") {
					K = window.setTimeout(() => {
						K = null, Oe(e, t);
					}, 1500);
					return;
				}
				M.value = !1, n.status === "success" ? (Ee(n), De()) : (n.status === "failed" || n.status === "interrupted" || n.status === "cancelled") && (N.value = n.error_info?.message || se(n.error_info?.code) || "工作区核验失败");
			} catch (e) {
				if (ve(e) || t.signal.aborted) return;
				M.value = !1, N.value = e instanceof L || e instanceof Error ? e.message : "轮询探测状态失败";
			}
		}
		async function ke(e) {
			let t = e ?? y.value;
			if (!t || H.value) return;
			y.value = t, me();
			let n = new AbortController();
			G = n, M.value = !0, N.value = "", V.value = "", U.value = null, re.value = !1, P.value = "", A.value = null;
			try {
				let e = await i.api.createBindingProbe({
					manager_account_id: I(t, "管理母号 ID"),
					...X.value && i.team ? { target_workspace_id: i.team.workspace_id } : {}
				}, n.signal);
				if (n.signal.aborted || !Y.value) return;
				await Oe(e.probe_id, n);
			} catch (e) {
				if (ve(e) || n.signal.aborted) return;
				M.value = !1, N.value = e instanceof L || e instanceof Error ? e.message : "发起绑定探测失败";
			}
		}
		function Ae(e) {
			return e.workspace_type === "team" && e.can_manage === !0 && (!X.value || e.workspace_id === i.team?.workspace_id);
		}
		function je(e) {
			!Ae(e) || H.value || ue.value || (P.value = e.workspace_id, V.value = "", U.value = null);
		}
		function Me(e) {
			return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
		}
		function Ne(e) {
			return e.workspace_type === "team" ? e.can_manage === !0 ? X.value && e.workspace_id !== i.team?.workspace_id ? "更换母号仅核验当前工作区" : "当前工作区不可选" : "母号管理权限尚未确认" : "尚未确认是 Team 工作区";
		}
		function Pe(e) {
			let t = fe.value;
			return A.value?.status === "success" || e < t ? { "is-done": !0 } : e === t && Z.value ? { "is-current": !0 } : {};
		}
		function Fe() {
			let e = B.value.trim();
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
			if (!Y.value || !$.value || !A.value || !de.value) return;
			let e = oe, t = () => e === oe && i.open, n = A.value, r = de.value, a = i.team;
			if (V.value = "", U.value = null, !X.value) {
				let e = z.value.trim();
				if (e.length > 120) {
					V.value = "本地显示别名不能超过 120 个字符";
					return;
				}
				let a = Fe();
				if (!a.ok) {
					V.value = a.message;
					return;
				}
				H.value = !0;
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
					if (e instanceof L) {
						if (e.code === "team_probe_expired" || e.code === "probe_expired") {
							re.value = !0, V.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						if (e.code === "team_already_bound") {
							let t = j(e.details.existing_team_id);
							U.value = t, V.value = e.message || "该工作区已在本地绑定，可直接打开已有 Team";
							return;
						}
						V.value = e.message || se(e.code);
					} else V.value = e instanceof Error ? e.message : "绑定工作区失败";
				} finally {
					t() && (H.value = !1);
				}
			} else if (a) {
				H.value = !0;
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
					if (e instanceof L) {
						if (e.code === "team_probe_expired" || e.code === "probe_expired") {
							re.value = !0, V.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						V.value = e.message || se(e.code);
					} else V.value = e instanceof Error ? e.message : "更换管理母号失败";
				} finally {
					t() && (H.value = !1);
				}
			}
		}
		function Le() {
			H.value || (he(), me(), ge(), c("close"));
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
			++oe, H.value = !1, _e(), Y.value && (xe(), ye());
		}, {
			immediate: !0,
			flush: "sync"
		}), a(Y, (e) => {
			if (!e) he(), me(), ge(), pe();
			else if (W || xe(), ye(), A.value?.status === "queued" || A.value?.status === "running") {
				let e = new AbortController();
				G = e, M.value = !0, Oe(A.value.id, e);
			} else A.value?.status === "success" && (R.value = Date.now(), De());
		}, { flush: "sync" }), ee(() => {
			++oe, he(), me(), ge(), pe();
		}), (t, i) => (r(), O("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": H.value || Z.value,
			onCancel: b(Le, ["prevent"]),
			onClick: tn
		}, [
			v("div", ze, [v("div", null, [
				v("p", Be, C(X.value ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				v("h3", Ve, C(X.value ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				v("p", He, [X.value && e.team ? (r(), O(h, { key: 0 }, [
					i[7] ||= k(" 目标工作区：", -1),
					v("strong", null, C(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					i[8] ||= k(" （", -1),
					v("span", Ue, C(e.team.workspace_id), 1),
					i[9] ||= k("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (r(), O(h, { key: 1 }, [k(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: H.value,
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
							disabled: H.value,
							onInput: Se,
							onKeydown: m(b(xe, ["prevent"]), ["enter"])
						}, null, 40, Ye), [[te, u.value]]),
						u.value ? (r(), O("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Ce
						}, " × ")) : f("", !0)
					])]),
					p.value ? (r(), O("div", Xe, [v("div", Ze, C(p.value), 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: xe
					}, "重试")])) : f("", !0),
					T.value ? (r(), O("div", Qe, " 正在读取本地管理母号关联… ")) : f("", !0),
					E.value ? (r(), O("div", $e, [v("div", et, "读取本地管理母号关联失败：" + C(E.value) + "，暂未取得完整关联。", 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: ye
					}, "重试关联读取")])) : f("", !0),
					v("div", {
						class: "tm-candidate-list",
						style: { "max-height": "210px" },
						"aria-busy": d.value
					}, [d.value && !_.value.length ? (r(), O("div", nt, " 正在搜索本地账号… ")) : _.value.length ? f("", !0) : (r(), O("div", rt, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (r(!0), O(h, null, s(_.value, (e) => (r(), O("div", {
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
							v("span", null, C(e.email), 1),
							v("span", lt, "#" + C(e.id), 1),
							e.archived ? (r(), O("span", ut, "已归档")) : f("", !0),
							v("span", dt, C(e.account_status), 1),
							we(e) ? (r(), O("span", ft, "当前母号")) : f("", !0)
						]),
						w.value[e.id]?.length ? (r(), O("div", pt, [i[12] ||= v("span", null, "本地管理母号：", -1), (r(!0), O(h, null, s(w.value[e.id], (e) => (r(), O("span", {
							key: e.id,
							class: "acc-team-pill"
						}, C(e.display_name || e.name || e.workspace_id), 1))), 128))])) : f("", !0),
						e.team_memberships.length ? (r(), O("div", mt, [i[13] ||= v("span", null, "已关联 Team：", -1), (r(!0), O(h, null, s(e.team_memberships, (e) => (r(), O("span", {
							key: `${e.team_id}:${e.workspace_id}`,
							class: "acc-team-pill"
						}, C(e.display_name || e.name || `Team #${e.team_id}`) + " · " + C(x(Q)(e.role)), 1))), 128))])) : f("", !0)
					])]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: Z.value || H.value,
						onClick: b((t) => ke(e.id), ["stop"])
					}, C(Z.value && y.value === e.id ? "探测中…" : "探测并核验工作区"), 9, ht)], 10, it))), 128))], 8, tt),
					ce.value ? (r(), O("div", gt, [v("span", _t, [
						i[14] ||= k(" 已选账号：", -1),
						v("strong", null, C(ce.value.email), 1),
						k("（#" + C(ce.value.id) + "） ", 1)
					]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary tm-btn--sm",
						disabled: Z.value || H.value,
						onClick: i[1] ||= (e) => ke()
					}, C(Z.value ? "正在探测工作区…" : "探测并核验工作区"), 9, vt)])) : f("", !0)
				]),
				A.value || M.value || N.value ? (r(), O("section", yt, [
					i[15] ||= v("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
					v("div", bt, [(r(), O(h, null, s(n, (e, t) => v("div", {
						key: e.key,
						class: g(["tm-probe-step", Pe(t)])
					}, [v("span", xt, C(Pe(t)["is-done"] ? "✓" : t + 1), 1), v("span", null, C(e.label), 1)], 2)), 64))]),
					N.value ? (r(), O("div", St, [v("div", Ct, [v("span", null, C(N.value), 1)]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: !y.value || Z.value || H.value,
						onClick: i[2] ||= (e) => ke()
					}, " 重新探测 ", 8, wt)])) : f("", !0)
				])) : f("", !0),
				A.value && A.value.status === "success" && ue.value ? (r(), O("div", Tt, [i[16] ||= v("div", { class: "tm-banner__copy" }, [v("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: !y.value || Z.value || H.value,
					onClick: i[3] ||= (e) => ke()
				}, " 重新探测 ", 8, Et)])) : f("", !0),
				A.value && A.value.status === "success" ? (r(), O("section", Dt, [v("div", Ot, [i[17] ||= v("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), v("span", kt, " 核验账号：" + C(A.value.manager_account.email || `#${A.value.manager_account.id}`), 1)]), A.value.workspaces.length ? (r(), O("div", jt, [(r(!0), O(h, null, s(A.value.workspaces, (e) => (r(), O("div", {
					key: e.workspace_id,
					class: g(["tm-workspace-option", {
						"is-selected": P.value === e.workspace_id,
						"is-disabled": !Ae(e) || ue.value
					}]),
					role: "radio",
					"aria-checked": P.value === e.workspace_id,
					"aria-disabled": !Ae(e) || ue.value,
					onClick: (t) => je(e)
				}, [v("div", Nt, [v("input", {
					type: "radio",
					name: "tm_probe_workspace",
					checked: P.value === e.workspace_id,
					disabled: !Ae(e) || ue.value || H.value,
					style: { "margin-top": "3px" },
					onChange: (t) => je(e)
				}, null, 40, Pt), v("div", Ft, [
					v("div", It, [
						v("span", null, C(e.name || e.workspace_id), 1),
						v("span", Lt, C(e.workspace_id), 1),
						v("span", Rt, C(e.workspace_type === "team" ? "Team" : e.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
						v("span", { class: g(["tm-badge", `tm-badge--${x(le)(e.role)}`]) }, C(x(Q)(e.role)), 3),
						v("span", { class: g(["tm-badge", e.can_manage === !0 ? "tm-badge--success" : e.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, C(e.can_manage === !0 ? "可管理" : e.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
					]),
					v("div", zt, [v("span", null, C(Me(e.purchased_seats)), 1)]),
					Ae(e) ? f("", !0) : (r(), O("div", Bt, " 不可选原因：" + C(Ne(e)), 1))
				])])], 10, Mt))), 128))])) : (r(), O("div", At, [...i[18] ||= [v("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : f("", !0),
				!X.value && A.value && A.value.status === "success" && de.value ? (r(), O("section", Vt, [
					i[24] ||= v("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
					de.value.purchased_seats === null ? (r(), O("div", Ht, [...i[19] ||= [v("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : f("", !0),
					v("div", Ut, [v("label", Wt, [
						i[20] ||= v("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
						o(v("input", {
							"onUpdate:modelValue": i[4] ||= (e) => z.value = e,
							type: "text",
							maxlength: "120",
							placeholder: de.value.name || "留空则使用远端工作区名称",
							disabled: H.value
						}, null, 8, Gt), [[te, z.value]]),
						i[21] ||= v("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
					]), v("label", Kt, [
						i[22] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
						o(v("input", {
							"onUpdate:modelValue": i[5] ||= (e) => B.value = e,
							type: "text",
							inputmode: "numeric",
							placeholder: "正整数（含母号），留空不设上限",
							disabled: H.value
						}, null, 8, qt), [[te, B.value]]),
						i[23] ||= v("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
					])])
				])) : f("", !0),
				V.value ? (r(), O("div", Jt, [v("div", Yt, C(V.value), 1), U.value ? (r(), O("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: i[6] ||= (e) => c("openExistingTeam", U.value)
				}, " 打开已绑定 Team ")) : f("", !0)])) : f("", !0)
			]),
			v("div", Xt, [v("span", Zt, [X.value ? (r(), O(h, { key: 0 }, [k(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (r(), O(h, { key: 1 }, [k(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), v("div", Qt, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: H.value,
				onClick: Le
			}, " 取消 ", 8, $t), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !$.value,
				onClick: Ie
			}, C(H.value ? "提交中…" : X.value ? "确认更换母号" : "确认绑定工作区"), 9, en)])])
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
		let i = t, c = n, l = D();
		ne(l, () => i.open && i.visible, () => i.visible);
		let u = D(""), d = D(!0), p = D(!1), _ = D(!1), y = D(!1), x = D(!1), w = D(1), T = D(0), E = D(!1), A = D(""), j = D([]), M = D([]), N = e({}), P = D(!1), F = D(""), I = D(!1), R = D(""), z = D(null), B = null, V = null, H = null, U = S(() => i.open && i.visible), re = S(() => new Set(M.value)), W = S(() => Math.max(1, Math.ceil(T.value / dr))), G = S(() => j.value.filter((e) => !e.disabled)), ie = S(() => G.value.length > 0 && G.value.every((e) => re.value.has(e.account.id)));
		function ae(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function K() {
			H !== null && (window.clearTimeout(H), H = null), B &&= (B.abort(), null), V &&= (V.abort(), null), E.value = !1, I.value = !1;
		}
		function q() {
			M.value = [];
			for (let e of Object.keys(N)) delete N[e];
		}
		function J() {
			K(), u.value = "", d.value = !0, p.value = !1, _.value = !1, y.value = !1, x.value = !1, w.value = 1, T.value = 0, j.value = [], A.value = "", q(), P.value = !1, F.value = "", R.value = "", z.value = null;
		}
		function oe() {
			return {
				page: w.value,
				page_size: dr,
				...u.value.trim() ? { q: u.value.trim() } : {},
				scope: d.value ? "unassigned" : "all",
				archived: x.value ? "all" : "0",
				...p.value ? { has_access_token: "true" } : {},
				..._.value ? { has_password: "true" } : {},
				...y.value ? { totp_enabled: "true" } : {}
			};
		}
		async function Y() {
			if (!U.value || !i.team) return;
			B && B.abort();
			let e = new AbortController();
			B = e, E.value = !0, A.value = "";
			try {
				let t = await i.api.listCandidates(i.team.id, oe(), e.signal);
				if (e.signal.aborted || !U.value) return;
				j.value = t.items, T.value = t.total;
			} catch (t) {
				if (ae(t) || e.signal.aborted) return;
				A.value = t instanceof L || t instanceof Error ? t.message : "加载候选账号失败";
			} finally {
				B === e && (B = null, E.value = !1);
			}
		}
		function X() {
			w.value = 1, Y();
		}
		function ce() {
			H !== null && window.clearTimeout(H), H = window.setTimeout(() => {
				H = null, X();
			}, 260);
		}
		function Z() {
			u.value = "", X();
		}
		function Q(e, t) {
			re.value.has(e) || (M.value = [...M.value, e]), t && !Object.hasOwn(N, e) && (N[e] = t);
		}
		function le(e) {
			re.value.has(e) && (M.value = M.value.filter((t) => t !== e)), delete N[e];
		}
		function ue(e, t, n) {
			n && (re.value.has(e) ? le(e) : Q(e, t));
		}
		function de() {
			if (ie.value) {
				let e = new Set(G.value.map((e) => e.account.id));
				M.value = M.value.filter((t) => !e.has(t));
				for (let t of e) delete N[t];
			} else for (let e of G.value) Q(e.account.id, e.account.email);
		}
		function fe(e) {
			return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? se(e.reason_code) : $(e.category).label;
		}
		function $(e) {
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
			if (!i.team || I.value) return;
			let e = F.value.split(/[\r\n,;，；\t ]+/).map((e) => e.trim()).filter(Boolean);
			if (!e.length) {
				R.value = "请先粘贴邮箱地址或本地账号 ID";
				return;
			}
			V && V.abort();
			let t = new AbortController();
			V = t, I.value = !0, R.value = "";
			try {
				let n = await i.api.resolveCandidates(i.team.id, e, t.signal);
				if (t.signal.aborted || !U.value) return;
				let r = 0, a = [], o = [], s = [];
				for (let e of n.items) if (e.match_status === "not_found") o.push(e.input);
				else if (e.match_status === "ambiguous") s.push({
					input: e.input,
					candidates: e.candidates
				});
				else for (let t of e.candidates) t.disabled ? a.push({
					email: t.account.email || `#${t.account.id}`,
					account_id: t.account.id,
					reason: fe(t)
				}) : (Q(t.account.id, t.account.email), r++);
				z.value = a.length || o.length || s.length ? {
					matchedIneligible: a,
					notFound: o,
					ambiguous: s
				} : null, r > 0 ? c("notify", `已解析并勾选 ${r} 个可选账号`) : z.value || c("notify", "没有可勾选的账号");
			} catch (e) {
				if (ae(e) || t.signal.aborted) return;
				R.value = e instanceof L || e instanceof Error ? e.message : "解析输入账号失败";
			} finally {
				V === t && (V = null, I.value = !1);
			}
		}
		function me(e) {
			e < 1 || e > W.value || E.value || (w.value = e, Y());
		}
		function he() {
			i.team && c("openAdvancedInAccounts", {
				team_id: i.team.id,
				effective_name: i.team.display_name || i.team.name || i.team.workspace_id
			});
		}
		function ge() {
			M.value.length && c("confirmCandidates", {
				accountIds: [...M.value],
				expectedEmails: { ...N }
			});
		}
		function _e() {
			K(), c("close");
		}
		function ve(e) {
			let t = l.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && _e();
		}
		return a(() => [U.value, i.team?.id], ([e]) => {
			e ? (J(), Y()) : K();
		}, { immediate: !0 }), ee(() => {
			K();
		}), (e, n) => (r(), O("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": E.value || I.value,
			onCancel: b(_e, ["prevent"]),
			onClick: ve
		}, [
			v("div", rn, [v("div", null, [
				n[13] ||= v("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				n[14] ||= v("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				v("p", an, [t.team ? (r(), O(h, { key: 0 }, [
					n[10] ||= k(" 目标 Team：", -1),
					v("strong", null, C(t.team.display_name || t.team.name || t.team.workspace_id), 1),
					n[11] ||= k(" （", -1),
					v("span", on, C(t.team.workspace_id), 1),
					n[12] ||= k("），默认聚焦未归属任何 Team 的账号。 ", -1)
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
						onInput: ce,
						onKeydown: m(b(X, ["prevent"]), ["enter"])
					}, null, 40, fn), [[te, u.value]]),
					u.value ? (r(), O("button", {
						key: 0,
						type: "button",
						class: "tm-search-box__clear",
						"aria-label": "清空搜索",
						onClick: Z
					}, " × ")) : f("", !0)
				]), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[1] ||= (e) => P.value = !P.value
				}, C(P.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]),
				v("div", pn, [
					v("button", {
						type: "button",
						class: g(["tm-pill-toggle", { "is-active": d.value }]),
						onClick: n[2] ||= (e) => {
							d.value = !d.value, X();
						}
					}, " 仅未归属任何 Team ", 2),
					v("button", {
						type: "button",
						class: g(["tm-pill-toggle", { "is-active": p.value }]),
						onClick: n[3] ||= (e) => {
							p.value = !p.value, X();
						}
					}, " 有 Token ", 2),
					v("button", {
						type: "button",
						class: g(["tm-pill-toggle", { "is-active": _.value }]),
						onClick: n[4] ||= (e) => {
							_.value = !_.value, X();
						}
					}, " 有密码 ", 2),
					v("button", {
						type: "button",
						class: g(["tm-pill-toggle", { "is-active": y.value }]),
						onClick: n[5] ||= (e) => {
							y.value = !y.value, X();
						}
					}, " 已启用 2FA ", 2),
					v("button", {
						type: "button",
						class: g(["tm-pill-toggle", { "is-active": x.value }]),
						onClick: n[6] ||= (e) => {
							x.value = !x.value, X();
						}
					}, " 包含归档账号 ", 2)
				]),
				P.value ? (r(), O("section", mn, [
					v("div", hn, [n[16] ||= v("div", { style: {
						display: "flex",
						"align-items": "center",
						"justify-content": "space-between",
						gap: "8px"
					} }, [v("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), v("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), o(v("textarea", {
						"onUpdate:modelValue": n[7] ||= (e) => F.value = e,
						rows: "3",
						placeholder: "例如：\nuser-a@example.com\n1024, 1025",
						disabled: I.value
					}, null, 8, gn), [[te, F.value]])]),
					v("div", _n, [R.value ? (r(), O("span", vn, C(R.value), 1)) : (r(), O("span", yn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), v("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: I.value,
						onClick: pe
					}, C(I.value ? "解析中…" : "解析并勾选"), 9, bn)]),
					z.value ? (r(), O("div", xn, [
						v("div", Sn, [
							z.value.matchedIneligible.length ? (r(), O("span", Cn, [
								n[17] ||= k(" 不可选跳过：", -1),
								v("strong", null, C(z.value.matchedIneligible.length), 1),
								n[18] ||= k(" 个 ", -1)
							])) : f("", !0),
							z.value.notFound.length ? (r(), O("span", wn, [
								n[19] ||= k(" 未找到：", -1),
								v("strong", null, C(z.value.notFound.length), 1),
								n[20] ||= k(" 项 ", -1)
							])) : f("", !0),
							z.value.ambiguous.length ? (r(), O("span", Tn, [
								n[21] ||= k(" 同名冲突：", -1),
								v("strong", null, C(z.value.ambiguous.length), 1),
								n[22] ||= k(" 项 ", -1)
							])) : f("", !0)
						]),
						z.value.matchedIneligible.length ? (r(), O("div", En, [n[23] ||= v("strong", null, "不可选明细：", -1), (r(!0), O(h, null, s(z.value.matchedIneligible, (e) => (r(), O("div", { key: `skip:${e.account_id}` }, C(e.email) + " (#" + C(e.account_id) + ") — " + C(e.reason), 1))), 128))])) : f("", !0),
						z.value.notFound.length ? (r(), O("div", Dn, " 未找到项：" + C(z.value.notFound.join("、")), 1)) : f("", !0),
						z.value.ambiguous.length ? (r(), O("div", On, [n[25] ||= v("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (r(!0), O(h, null, s(z.value.ambiguous, (e) => (r(), O("div", {
							key: e.input,
							style: {
								padding: "8px 10px",
								border: "1px solid var(--ui-color-border)",
								"border-radius": "7px",
								background: "var(--ui-color-surface)",
								display: "grid",
								gap: "5px"
							}
						}, [v("div", null, [n[24] ||= k("输入项：", -1), v("span", kn, C(e.input), 1)]), (r(!0), O(h, null, s(e.candidates, (e) => (r(), O("label", {
							key: e.account.id,
							style: {
								display: "flex",
								"align-items": "center",
								gap: "8px"
							}
						}, [
							v("input", {
								type: "checkbox",
								checked: re.value.has(e.account.id),
								disabled: e.disabled,
								onChange: (t) => ue(e.account.id, e.account.email, !e.disabled)
							}, null, 40, An),
							v("span", null, C(e.account.email), 1),
							v("span", jn, "#" + C(e.account.id), 1),
							e.account.archived ? (r(), O("span", Mn, "已归档")) : f("", !0),
							v("span", { class: g(["tm-badge", `tm-badge--${$(e.category).tone}`]) }, C($(e.category).label), 3),
							e.disabled && e.reason_code ? (r(), O("span", Nn, C(fe(e)), 1)) : f("", !0)
						]))), 128))]))), 128))])) : f("", !0)
					])) : f("", !0)
				])) : f("", !0),
				A.value ? (r(), O("div", Pn, [v("div", Fn, C(A.value), 1), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: Y
				}, "重试")])) : f("", !0),
				v("div", In, [v("button", {
					type: "button",
					class: "tm-link-btn",
					disabled: !G.value.length,
					onClick: de
				}, C(ie.value ? "取消勾选本页可选" : `全选本页可选 (${G.value.length})`), 9, Ln), v("span", Rn, " 共 " + C(T.value) + " 条候选 · 第 " + C(w.value) + " / " + C(W.value) + " 页 ", 1)]),
				v("div", {
					class: "tm-candidate-list",
					"aria-busy": E.value
				}, [E.value && !j.value.length ? (r(), O("div", Bn, " 正在加载候选账号… ")) : j.value.length ? f("", !0) : (r(), O("div", Vn, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (r(!0), O(h, null, s(j.value, (e) => (r(), O("label", {
					key: e.account.id,
					class: g(["tm-candidate-row", { "is-disabled": e.disabled }])
				}, [v("div", Hn, [v("input", {
					type: "checkbox",
					checked: re.value.has(e.account.id),
					disabled: e.disabled,
					onChange: (t) => ue(e.account.id, e.account.email, !e.disabled)
				}, null, 40, Un), v("div", Wn, [v("div", Gn, [
					v("span", null, C(e.account.email), 1),
					v("span", Kn, "#" + C(e.account.id), 1),
					e.account.archived ? (r(), O("span", qn, "已归档")) : f("", !0),
					e.has_access_token ? (r(), O("span", Jn, "Token")) : f("", !0),
					e.has_password ? (r(), O("span", Yn, "密码")) : f("", !0),
					e.totp_enabled ? (r(), O("span", Xn, "2FA")) : f("", !0),
					e.email_status === "invalid" ? (r(), O("span", Zn, "邮箱失效")) : f("", !0)
				]), e.disabled || e.other_teams.length ? (r(), O("div", Qn, C(fe(e)), 1)) : f("", !0)])]), v("div", $n, [e.category === "another_team" && e.other_teams.length ? (r(), O("span", er, C(e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : f("", !0), v("span", { class: g(["tm-badge", `tm-badge--${$(e.category).tone}`]) }, C($(e.category).label), 3)])], 2))), 128))], 8, zn),
				W.value > 1 ? (r(), O("div", tr, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: w.value <= 1 || E.value,
						onClick: n[8] ||= (e) => me(w.value - 1)
					}, " 上一页 ", 8, nr),
					v("span", rr, C(w.value) + " / " + C(W.value), 1),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: w.value >= W.value || E.value,
						onClick: n[9] ||= (e) => me(w.value + 1)
					}, " 下一页 ", 8, ir)
				])) : f("", !0)
			]),
			v("div", ar, [v("div", or, [v("strong", sr, "已选 " + C(M.value.length) + " 个候选账号", 1), v("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !M.value.length,
				onClick: q
			}, " 清空已选 ", 8, cr)]), v("div", lr, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: _e
			}, "取消"), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !M.value.length,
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
	let t = Math.max(500, e.intervalMs ?? 3e3), n = D(!1), r, i = !1, o = !1, s = 0, c;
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
// src/features/teams/TeamInvitationsTab.vue?vue&type=script&setup=true&lang.ts
var hr = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, gr = { class: "ui-list-count" }, _r = { key: 0 }, vr = { class: "tm-search-box" }, yr = ["disabled"], br = ["disabled"], xr = ["disabled"], Sr = {
	key: 0,
	class: "ui-list-bulkbar"
}, Cr = { class: "ui-list-bulkbar__count" }, wr = ["aria-busy"], Tr = { scope: "col" }, Er = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, Dr = [
	"checked",
	"indeterminate",
	"disabled"
], Or = { scope: "col" }, kr = { style: {
	display: "grid",
	gap: "10px"
} }, Ar = { class: "tm-field" }, jr = ["value"], Mr = ["value"], Nr = { class: "tm-field" }, Pr = ["value"], Fr = ["value"], Ir = { class: "list-filter-actions" }, Lr = { scope: "col" }, Rr = { style: {
	display: "grid",
	gap: "10px"
} }, zr = { class: "tm-field" }, Br = ["value"], Vr = ["value"], Hr = { class: "tm-field" }, Ur = ["value"], Wr = ["value"], Gr = { class: "list-filter-actions" }, Kr = { scope: "col" }, qr = { scope: "col" }, Jr = { "data-label": "目标账号" }, Yr = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Xr = [
	"aria-label",
	"checked",
	"onChange"
], Zr = { class: "tm-cell-stack" }, Qr = { class: "tm-cell-primary" }, $r = ["title"], ei = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, ti = ["onClick"], ni = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, ri = { "data-label": "业务事实" }, ii = { class: "tm-cell-stack" }, ai = { class: "tm-cell-primary" }, oi = { class: "tm-cell-sub" }, si = { "data-label": "执行与阶段" }, ci = { class: "tm-cell-stack" }, li = { class: "tm-cell-primary" }, ui = {
	key: 0,
	class: "tm-badge__dot"
}, di = ["title"], fi = { "data-label": "结果摘要" }, pi = { key: 0 }, mi = { class: "tm-mono" }, hi = { "data-label": "时间" }, gi = { class: "tm-cell-stack" }, _i = { class: "tm-cell-sub" }, vi = { class: "tm-cell-sub" }, yi = { "data-label": "操作" }, bi = { class: "tm-row-actions" }, xi = ["disabled", "onClick"], Si = ["disabled", "onClick"], Ci = ["onClick"], wi = {
	key: 3,
	class: "tm-cell-sub"
}, Ti = /* @__PURE__ */ n({
	__name: "TeamInvitationsTab",
	props: {
		api: {},
		teamId: {},
		visible: { type: Boolean },
		callbacks: {},
		joinRequestId: {}
	},
	emits: ["refresh-team", "clear-join-request"],
	setup(t, { expose: n, emit: c }) {
		let l = t, d = c, p = [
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
		], y = [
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
		], w = Object.entries(xe).map(([e, t]) => ({
			value: e,
			label: t
		})), E = Object.entries(Te).map(([e, t]) => ({
			value: e,
			label: t
		})), j = e({
			page: 1,
			page_size: 20,
			q: "",
			invitation_state: "",
			membership_state: "",
			execution_status: "",
			stage: "",
			join_request_id: l.joinRequestId || ""
		}), M = D(""), N = D(null), P = D(!1), F = D(!1), I = D(""), L = D([]), ne = D(0), R = D({}), z = D(l.joinRequestId || ""), B = D(!!l.joinRequestId), K = D(/* @__PURE__ */ new Set()), q = D(/* @__PURE__ */ new Set()), J = D(/* @__PURE__ */ new Set()), { widths: oe, total: Y, resize: se, resizeWithKeyboard: X } = V({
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
		}), ce, Z = null, Q = 0, le = 0;
		function ue() {
			let e = l.teamId, t = le;
			return {
				teamId: e,
				current: () => t === le && e === l.teamId
			};
		}
		function de(e) {
			return `tm-badge--${e}`;
		}
		function fe(e, t) {
			let n = R.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let $ = S(() => L.value.length > 0 && L.value.every((e) => K.value.has(e.id))), pe = S(() => !$.value && L.value.some((e) => K.value.has(e.id))), me = S(() => K.value.size ? q.value.size === 0 : L.value.some((e) => !Me(e))), he = S(() => {
			let e = K.value.size, t = q.value.size;
			return e && t ? t === e ? "批量重试发送" : "批量重试处理" : !e && L.value.length && L.value.every(Me) ? "批量重试发送" : "批量重跑";
		});
		function ge(e) {
			let t = new Set(K.value), n = new Set(q.value);
			for (let r of L.value) e ? (t.add(r.id), Me(r) && n.add(r.id)) : (t.delete(r.id), n.delete(r.id));
			K.value = t, q.value = n;
		}
		function ve(e, t) {
			let n = new Set(K.value), r = new Set(q.value);
			t ? (n.add(e.id), Me(e) && r.add(e.id)) : (n.delete(e.id), r.delete(e.id)), K.value = n, q.value = r;
		}
		function ye() {
			K.value = /* @__PURE__ */ new Set(), q.value = /* @__PURE__ */ new Set();
		}
		let we = S(() => {
			let e = [];
			return j.join_request_id && e.push({
				key: "join_request_id",
				label: `入组批次：#${j.join_request_id}`,
				removeLabel: "清除批次过滤"
			}), j.q && e.push({
				key: "q",
				label: `关键词：${j.q}`,
				removeLabel: "清除关键词筛选"
			}), j.invitation_state && e.push({
				key: "invitation_state",
				label: `邀请状态：${be(j.invitation_state)}`,
				removeLabel: "清除邀请状态筛选"
			}), j.membership_state && e.push({
				key: "membership_state",
				label: `成员状态：${_e(j.membership_state)}`,
				removeLabel: "清除成员状态筛选"
			}), j.execution_status && e.push({
				key: "execution_status",
				label: `执行状态：${Ce(j.execution_status)}`,
				removeLabel: "清除执行状态筛选"
			}), j.stage && e.push({
				key: "stage",
				label: `阶段：${Ee(j.stage)}`,
				removeLabel: "清除阶段筛选"
			}), e;
		}), De = S(() => we.value.length > 0);
		function Oe(e) {
			e === "q" ? (clearTimeout(ce), M.value = "", j.q = "") : e === "join_request_id" ? (j.join_request_id = "", d("clear-join-request")) : e === "invitation_state" ? j.invitation_state = "" : e === "membership_state" ? j.membership_state = "" : e === "execution_status" ? j.execution_status = "" : e === "stage" && (j.stage = ""), j.page = 1, ze();
		}
		function ke() {
			clearTimeout(ce), M.value = "", j.q = "", j.invitation_state = "", j.membership_state = "", j.execution_status = "", j.stage = "", j.join_request_id && (j.join_request_id = "", d("clear-join-request")), j.page = 1, ze();
		}
		function Ae() {
			clearTimeout(ce), M.value = "", j.q !== "" && (j.q = "", j.page = 1, ze());
		}
		function Fe(e, t) {
			j[e] = t, j.page = 1, ze();
		}
		function Ie(e, t) {
			j[e] = t, j.page = 1, ze();
		}
		function Le(e) {
			j.page = e, ze();
		}
		function Re(e) {
			j.page_size = e, j.page = 1, ze();
		}
		async function ze(e = {}) {
			if (!l.visible || !l.teamId) return;
			Z?.abort();
			let t = new AbortController();
			Z = t;
			let n = ++Q, r = l.teamId;
			e.silent || (P.value = !0), I.value = "";
			let i = {
				page: j.page,
				page_size: j.page_size,
				include_facets: String(e.includeFacets ?? 1),
				...j.q ? { q: j.q } : {},
				...j.invitation_state ? { invitation_state: j.invitation_state } : {},
				...j.membership_state ? { membership_state: j.membership_state } : {},
				...j.execution_status ? { execution_status: j.execution_status } : {},
				...j.stage ? { stage: j.stage } : {},
				...j.join_request_id ? { join_request_id: j.join_request_id } : {}
			};
			try {
				let e = await l.api.listInvitations(r, i, t.signal);
				if (t.signal.aborted || n !== Q || l.teamId !== r) return;
				if (L.value = e.items, ne.value = e.total, z.value) {
					let e = await l.api.getJoinRequest(r, z.value, {
						page: 1,
						page_size: 1
					}, t.signal);
					if (t.signal.aborted || n !== Q) return;
					B.value = ["preparing", ...Se].includes(e.request.status);
				}
				e.facets && Object.keys(e.facets).length > 0 && (R.value = e.facets);
			} catch (r) {
				if (t.signal.aborted || n !== Q) return;
				let i = r instanceof Error ? r.message : "加载邀请与入组记录失败";
				e.silent || (I.value = i);
			} finally {
				Z === t && (Z = null), n === Q && (P.value = !1);
			}
		}
		async function Be(e) {
			if (Me(e)) return;
			let t = ue(), n = new Set(J.value);
			n.add(e.id), J.value = n;
			try {
				let n = await l.api.continueInvitation(t.teamId, e.id);
				if (!t.current()) return;
				z.value = n.id, B.value = !0, l.callbacks.notify(n.reused ? `已复用当前进行中的入组执行（${e.email_snapshot}）` : `已受理继续加入（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && d("refresh-team");
			} catch (e) {
				if (!t.current()) return;
				l.callbacks.notify(e instanceof Error ? e.message : "继续加入提交失败");
			} finally {
				if (t.current()) {
					let t = new Set(J.value);
					t.delete(e.id), J.value = t;
				}
			}
		}
		async function Ve(e) {
			let t = ue(), n = new Set(J.value);
			n.add(e.id), J.value = n;
			try {
				let n = await l.api.retryInvitation(t.teamId, e.id);
				if (!t.current()) return;
				z.value = n.id, B.value = !0, l.callbacks.notify(n.reused ? `已复用当前活跃执行（${e.email_snapshot}）` : Me(e) ? `已受理重新发送邀请（${e.email_snapshot}），由对方自行接受` : `已创建重跑任务（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && d("refresh-team");
			} catch (n) {
				if (!t.current()) return;
				l.callbacks.notify(n instanceof Error ? n.message : Me(e) ? "重试发送提交失败" : "重跑提交失败");
			} finally {
				if (t.current()) {
					let t = new Set(J.value);
					t.delete(e.id), J.value = t;
				}
			}
		}
		async function He() {
			let e = [...K.value];
			if (!e.length || F.value || q.value.size) return;
			let t = ue();
			F.value = !0;
			try {
				let n = await l.api.continueInvitationsBulk(t.teamId, e);
				if (!t.current()) return;
				z.value = n.id, B.value = !0, l.callbacks.notify(`批量继续加入已持久受理 ${n.counts.unique_count} 项，等待后台逐项处理`), ye(), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && d("refresh-team");
			} catch (e) {
				if (!t.current()) return;
				l.callbacks.notify(e instanceof Error ? e.message : "批量继续加入失败");
			} finally {
				t.current() && (F.value = !1);
			}
		}
		async function Ue() {
			let e = [...K.value];
			if (!e.length || F.value) return;
			let t = he.value, n = q.value.size === e.length, r = ue();
			F.value = !0;
			try {
				let i = await l.api.retryInvitationsBulk(r.teamId, e);
				if (!r.current()) return;
				z.value = i.id, B.value = !0, l.callbacks.notify(`${t}已持久受理 ${i.counts.unique_count} 项，${n ? "由对方自行接受邀请" : "等待后台逐项处理"}`), ye(), await ze({
					silent: !0,
					includeFacets: 0
				}), r.current() && d("refresh-team");
			} catch (e) {
				if (!r.current()) return;
				l.callbacks.notify(e instanceof Error ? e.message : `${t}失败`);
			} finally {
				r.current() && (F.value = !1);
			}
		}
		return mr({
			visible: () => l.visible,
			shouldPoll: () => B.value || L.value.some((e) => Se.has(e.latest_execution.status)),
			onPoll: async () => {
				await ze({
					silent: !0,
					includeFacets: 0
				}), d("refresh-team");
			},
			intervalMs: 3e3
		}), a(M, (e) => {
			clearTimeout(ce);
			let t = e.trim();
			t !== j.q && (ce = setTimeout(() => {
				j.q = t, j.page = 1, ze();
			}, 250));
		}), a(() => l.joinRequestId, (e) => {
			let t = e || "";
			t !== j.join_request_id && (j.join_request_id = t, z.value = t, B.value = !!t, j.page = 1, ze());
		}), a(() => l.teamId, () => {
			le += 1, J.value = /* @__PURE__ */ new Set(), F.value = !1, j.page = 1, ye(), z.value = l.joinRequestId || "", B.value = !!z.value, L.value = [], ne.value = 0, R.value = {}, ze();
		}, { immediate: !0 }), a(() => l.visible, (e) => {
			e ? ze() : (Z?.abort(), Z = null, Q += 1, P.value = !1);
		}), ee(() => {
			le += 1, clearTimeout(ce), Z?.abort();
		}), n({ refresh: () => ze() }), (e, n) => (r(), O("section", hr, [
			u(ie, { filtered: De.value }, {
				actions: i(() => [
					me.value ? (r(), O("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !K.value.size || F.value,
						onClick: n[2] ||= (e) => void He()
					}, C(F.value ? "处理中…" : "批量继续加入"), 9, yr)) : f("", !0),
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !K.value.size || F.value,
						onClick: n[3] ||= (e) => void Ue()
					}, C(he.value), 9, br),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P.value,
						onClick: n[4] ||= (e) => void ze()
					}, C(P.value ? "刷新中…" : "刷新"), 9, xr)
				]),
				default: i(() => [
					v("span", gr, [k(" 共 " + C(ne.value.toLocaleString()) + " 条邀请记录 ", 1), K.value.size ? (r(), O("small", _r, "已选 " + C(K.value.size) + " 项", 1)) : f("", !0)]),
					v("div", vr, [
						n[27] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						o(v("input", {
							"onUpdate:modelValue": n[0] ||= (e) => M.value = e,
							type: "search",
							"aria-label": "搜索邀请记录",
							placeholder: "搜索邮箱 / 本地账号 ID",
							onKeydown: n[1] ||= m(b((e) => {
								j.q = M.value.trim(), j.page = 1, ze();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, M.value]]),
						M.value ? (r(), O("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Ae
						}, " × ")) : f("", !0)
					]),
					u(re, {
						items: we.value,
						onRemove: Oe
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			K.value.size ? (r(), O("div", Sr, [v("span", Cr, "已跨页选中 " + C(K.value.size) + " 条邀请记录", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: ye
			}, " 清空选择 ")])) : f("", !0),
			v("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "邀请与入组表格，可横向滚动",
				"aria-busy": P.value
			}, [v("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: T({ "--ui-table-width": `${x(Y)}px` })
			}, [
				n[43] ||= v("caption", { class: "ui-sr-only" }, "工作区邀请记录与入组状态（严格六列）", -1),
				v("colgroup", null, [(r(!0), O(h, null, s(x(oe), (e, t) => (r(), O("col", {
					key: t,
					style: T({ width: `${e}px` })
				}, null, 4))), 128))]),
				v("thead", null, [v("tr", null, [
					v("th", Tr, [v("span", Er, [v("input", {
						type: "checkbox",
						"aria-label": "全选当前页邀请记录",
						checked: $.value,
						indeterminate: pe.value,
						disabled: !L.value.length,
						onChange: n[5] ||= (e) => ge(e.target.checked)
					}, null, 40, Dr), n[28] ||= v("span", null, "目标账号", -1)]), u(H, {
						label: "目标账号",
						onStart: n[6] ||= (e) => x(se)(0, e),
						onNudge: n[7] ||= (e) => x(X)(0, e)
					})]),
					v("th", Or, [u(U, {
						label: "业务事实",
						active: !!(j.invitation_state || j.membership_state),
						summary: [j.invitation_state ? x(be)(j.invitation_state) : "", j.membership_state ? x(_e)(j.membership_state) : ""].filter(Boolean).join(" · "),
						open: t.visible && N.value === "business",
						"onUpdate:open": n[12] ||= (e) => N.value = e ? "business" : null
					}, {
						default: i(() => [v("div", kr, [
							v("label", Ar, [n[30] ||= v("span", { class: "tm-field__label" }, "邀请状态", -1), v("select", {
								value: j.invitation_state,
								"aria-label": "筛选邀请状态",
								onChange: n[8] ||= (e) => Fe("invitation_state", e.target.value)
							}, [n[29] ||= v("option", { value: "" }, "全部邀请状态", -1), (r(), O(h, null, s(p, (e) => v("option", {
								key: e.value,
								value: e.value
							}, C(e.label) + C(fe("invitation_state", e.value) === null ? "" : ` (${fe("invitation_state", e.value)})`), 9, Mr)), 64))], 40, jr)]),
							v("label", Nr, [n[32] ||= v("span", { class: "tm-field__label" }, "成员状态", -1), v("select", {
								value: j.membership_state,
								"aria-label": "筛选成员状态",
								onChange: n[9] ||= (e) => Fe("membership_state", e.target.value)
							}, [n[31] ||= v("option", { value: "" }, "全部成员状态", -1), (r(), O(h, null, s(y, (e) => v("option", {
								key: e.value,
								value: e.value
							}, C(e.label) + C(fe("membership_state", e.value) === null ? "" : ` (${fe("membership_state", e.value)})`), 9, Fr)), 64))], 40, Pr)]),
							v("div", Ir, [v("button", {
								type: "button",
								onClick: n[10] ||= (e) => {
									j.invitation_state = "", j.membership_state = "", j.page = 1, N.value = null, ze();
								}
							}, " 清除 "), v("button", {
								type: "button",
								class: "list-filter-primary",
								onClick: n[11] ||= (e) => N.value = null
							}, "完成")])
						])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), u(H, {
						label: "业务事实",
						onStart: n[13] ||= (e) => x(se)(1, e),
						onNudge: n[14] ||= (e) => x(X)(1, e)
					})]),
					v("th", Lr, [u(U, {
						label: "执行与阶段",
						active: !!(j.execution_status || j.stage),
						summary: [j.execution_status ? x(Ce)(j.execution_status) : "", j.stage ? x(Ee)(j.stage) : ""].filter(Boolean).join(" · "),
						open: t.visible && N.value === "execution",
						"onUpdate:open": n[19] ||= (e) => N.value = e ? "execution" : null
					}, {
						default: i(() => [v("div", Rr, [
							v("label", zr, [n[34] ||= v("span", { class: "tm-field__label" }, "执行状态", -1), v("select", {
								value: j.execution_status,
								"aria-label": "筛选执行状态",
								onChange: n[15] ||= (e) => Ie("execution_status", e.target.value)
							}, [n[33] ||= v("option", { value: "" }, "全部执行状态", -1), (r(!0), O(h, null, s(x(w), (e) => (r(), O("option", {
								key: e.value,
								value: e.value
							}, C(e.label) + C(fe("execution_status", e.value) === null ? "" : ` (${fe("execution_status", e.value)})`), 9, Vr))), 128))], 40, Br)]),
							v("label", Hr, [n[36] ||= v("span", { class: "tm-field__label" }, "当前阶段", -1), v("select", {
								value: j.stage,
								"aria-label": "筛选当前阶段",
								onChange: n[16] ||= (e) => Ie("stage", e.target.value)
							}, [n[35] ||= v("option", { value: "" }, "全部阶段", -1), (r(!0), O(h, null, s(x(E), (e) => (r(), O("option", {
								key: e.value,
								value: e.value
							}, C(e.label) + C(fe("stage", e.value) === null ? "" : ` (${fe("stage", e.value)})`), 9, Wr))), 128))], 40, Ur)]),
							v("div", Gr, [v("button", {
								type: "button",
								onClick: n[17] ||= (e) => {
									j.execution_status = "", j.stage = "", j.page = 1, N.value = null, ze();
								}
							}, " 清除 "), v("button", {
								type: "button",
								class: "list-filter-primary",
								onClick: n[18] ||= (e) => N.value = null
							}, "完成")])
						])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), u(H, {
						label: "执行与阶段",
						onStart: n[20] ||= (e) => x(se)(2, e),
						onNudge: n[21] ||= (e) => x(X)(2, e)
					})]),
					v("th", Kr, [n[37] ||= k(" 结果摘要 ", -1), u(H, {
						label: "结果摘要",
						onStart: n[22] ||= (e) => x(se)(3, e),
						onNudge: n[23] ||= (e) => x(X)(3, e)
					})]),
					v("th", qr, [n[38] ||= k(" 时间 ", -1), u(H, {
						label: "时间",
						onStart: n[24] ||= (e) => x(se)(4, e),
						onNudge: n[25] ||= (e) => x(X)(4, e)
					})]),
					n[39] ||= v("th", { scope: "col" }, "操作", -1)
				])]),
				v("tbody", null, [(r(!0), O(h, null, s(L.value, (e) => (r(), O("tr", {
					key: e.id,
					class: g({ "is-selected": K.value.has(e.id) })
				}, [
					v("td", Jr, [v("div", Yr, [v("input", {
						type: "checkbox",
						style: { "margin-top": "3px" },
						"aria-label": `选择邀请记录 ${e.email_snapshot}`,
						checked: K.value.has(e.id),
						onChange: (t) => ve(e, t.target.checked)
					}, null, 40, Xr), v("div", Zr, [v("div", Qr, [v("span", { title: e.email_snapshot || void 0 }, C(e.email_snapshot || e.account?.email || "未返回"), 9, $r)]), v("div", ei, [e.account?.id ? (r(), O("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => t.callbacks.openAccountDetail(e.account.id)
					}, " #" + C(e.account?.id), 9, ti)) : (r(), O(h, { key: 1 }, [n[40] ||= v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), n[41] ||= v("span", null, "非本系统管理", -1)], 64)), e.account?.archived ? (r(), O("span", ni, "已归档")) : f("", !0)])])])]),
					v("td", ri, [v("div", ii, [v("div", ai, [v("span", { class: g(["tm-badge", de(x(je)(e).tone)]) }, C(x(je)(e).primary), 3)]), v("div", oi, C(x(je)(e).secondary), 1)])]),
					v("td", si, [v("div", ci, [v("div", li, [v("span", { class: g(["tm-badge", de(x(Ne)(e).tone)]) }, [x(Se).has(e.latest_execution.status) ? (r(), O("span", ui)) : f("", !0), k(" " + C(x(Ne)(e).primary), 1)], 2)]), v("div", {
						class: "tm-cell-sub",
						title: x(Ne)(e).secondary
					}, C(x(Ne)(e).secondary), 9, di)])]),
					v("td", fi, [u(G, {
						label: x(Pe)(e).label,
						secondary: x(Pe)(e).secondary,
						tone: x(Pe)(e).tone,
						title: x(Pe)(e).detail || x(Pe)(e).label
					}, A({ _: 2 }, [x(Pe)(e).detail ? {
						name: "details",
						fn: i(() => [e.latest_execution.error_info?.code ? (r(), O("p", pi, [n[42] ||= k(" 原因码：", -1), v("span", mi, C(e.latest_execution.error_info?.code), 1)])) : f("", !0), v("p", null, C(x(Pe)(e).detail), 1)]),
						key: "0"
					} : void 0]), 1032, [
						"label",
						"secondary",
						"tone",
						"title"
					])]),
					v("td", hi, [v("div", gi, [v("div", _i, " 核验于：" + C(e.last_verified_at ? t.callbacks.formatDateTime(e.last_verified_at) : "—"), 1), v("div", vi, " 更新于：" + C(t.callbacks.formatDateTime(e.updated_at)), 1)])]),
					v("td", yi, [v("div", bi, [
						e.actions.continue.enabled && !x(Me)(e) ? (r(), O("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--soft",
							disabled: J.value.has(e.id),
							onClick: (t) => void Be(e)
						}, " 继续加入 ", 8, xi)) : f("", !0),
						e.actions.retry.enabled ? (r(), O("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: J.value.has(e.id),
							onClick: (t) => void Ve(e)
						}, C(x(Me)(e) ? "重试发送" : "重跑"), 9, Si)) : f("", !0),
						e.actions.view_task.enabled && e.latest_execution.task_id ? (r(), O("button", {
							key: 2,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--ghost",
							onClick: (n) => t.callbacks.openTask(e.latest_execution.task_id, e.latest_execution.run_id)
						}, " 查看任务 ", 8, Ci)) : f("", !0),
						(!e.actions.continue.enabled || x(Me)(e)) && !e.actions.retry.enabled && !(e.actions.view_task.enabled && e.latest_execution.task_id) ? (r(), O("span", wi, " — ")) : f("", !0)
					])])
				], 2))), 128)), L.value.length ? f("", !0) : (r(), _(ae, {
					key: 0,
					colspan: 6,
					loading: P.value,
					error: I.value,
					"loading-title": "正在加载邀请与入组记录",
					"loading-text": "同步当前工作区的远端邀请与入组进度",
					"error-title": "加载邀请记录失败",
					title: De.value ? "没有匹配的邀请记录" : "暂无邀请与入组记录",
					text: De.value ? "可调整搜索或筛选条件后重试。" : "可通过「加入账号」或「邀请外部账号」发起邀请，也可同步工作区读取已有邀请。",
					"retry-label": "重试",
					onRetry: n[26] ||= (e) => void ze()
				}, {
					default: i(() => [!P.value && !I.value && De.value ? (r(), O("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: ke
					}, " 清除筛选条件 ")) : f("", !0)]),
					_: 1
				}, 8, [
					"loading",
					"error",
					"title",
					"text"
				]))])
			], 4)], 8, wr),
			u(W, {
				page: j.page,
				size: j.page_size,
				total: ne.value,
				busy: P.value,
				label: "邀请记录分页",
				"onUpdate:page": Le,
				"onUpdate:size": Re
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy"
			])
		]));
	}
}), Ei = ["aria-busy"], Di = { class: "tm-dialog__head" }, Oi = {
	id: "teamMemberRolesDialogTitle",
	class: "tm-dialog__title"
}, ki = {
	key: 0,
	class: "tm-dialog__desc"
}, Ai = {
	key: 1,
	class: "tm-dialog__desc"
}, ji = ["aria-label"], Mi = ["id"], Ni = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Pi = { class: "tm-cell-stack" }, Fi = { class: "tm-cell-sub" }, Ii = {
	key: 0,
	class: "tm-cell-sub"
}, Li = {
	key: 1,
	class: "tm-field"
}, Ri = ["disabled", "aria-describedby"], zi = ["value", "disabled"], Bi = {
	key: 2,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, Vi = {
	key: 3,
	class: "tm-field__hint"
}, Hi = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ui = { class: "tm-banner__copy" }, Wi = { class: "tm-dialog__foot" }, Gi = {
	key: 0,
	class: "tm-field__hint"
}, Ki = {
	key: 1,
	class: "tm-field__hint"
}, qi = { class: "tm-dialog__foot-right" }, Ji = ["form", "disabled"], Yi = /* @__PURE__ */ n({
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
		let n = e, i = t, c = D(), l = S(() => n.open && n.visible), u = S(() => n.action === "leave"), d = S(() => u.value ? "teamMemberLeaveForm" : "teamMemberRolesForm");
		ne(c, () => l.value, () => n.visible);
		let m = D("member"), _ = D(!1), y = D(""), w = [
			"owner",
			"admin",
			"member"
		], te = S(() => !!n.managerAccountId && n.members.some((e) => e.account?.id === n.managerAccountId)), T = S(() => n.members.length > 0 && n.members.every(N)), E = S(() => te.value && m.value !== "owner"), k = S(() => n.members.map((e) => ({
			member: e,
			reason: M(e, n.managerAccountId)
		}))), A = S(() => k.value.filter((e) => !e.reason).length), j = S(() => _.value || !n.members.length || (u.value ? A.value !== n.members.length : !T.value || E.value)), P = 0, F = null;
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
			m.value = te.value ? "owner" : w.includes(e) ? e : "member";
		}, {
			flush: "sync",
			immediate: !0
		}), ee(I);
		function L() {
			I(), i("close");
		}
		async function R() {
			if (!l.value || j.value) return;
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
		return (t, n) => (r(), O("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamMemberRolesDialogTitle",
			"aria-busy": _.value,
			onCancel: b(L, ["prevent"]),
			onClick: z
		}, [
			v("div", Di, [v("div", null, [v("h3", Oi, C(u.value ? "退出工作区" : "调整成员角色"), 1), u.value ? (r(), O("p", ki, "已选 " + C(e.members.length) + " 名成员，可退出 " + C(A.value) + " 名，无法退出 " + C(e.members.length - A.value) + " 名。", 1)) : (r(), O("p", Ai, "将调整所选 " + C(e.members.length) + " 名成员的工作区角色。", 1))]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": u.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: L
			}, "×", 8, ji)]),
			v("form", {
				id: d.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: b(R, ["prevent"])
			}, [
				u.value ? (r(), O("div", Ni, [...n[1] ||= [v("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : f("", !0),
				v("div", Pi, [(r(!0), O(h, null, s(k.value, (e) => (r(), O("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [v("span", Fi, C(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + C(x(Q)(e.member.role)), 1), u.value && e.reason ? (r(), O("span", Ii, C(e.reason), 1)) : f("", !0)]))), 128))]),
				u.value ? f("", !0) : (r(), O("label", Li, [n[2] ||= v("span", { class: "tm-field__label" }, "目标角色", -1), o(v("select", {
					"onUpdate:modelValue": n[0] ||= (e) => m.value = e,
					name: "member-role-target",
					disabled: _.value,
					"aria-describedby": te.value ? "teamMemberRolesManagerHint" : void 0
				}, [(r(), O(h, null, s(w, (e) => v("option", {
					key: e,
					value: e,
					disabled: te.value && e !== "owner"
				}, C(x(Q)(e)), 9, zi)), 64))], 8, Ri), [[p, m.value]])])),
				!u.value && te.value ? (r(), O("p", Bi, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : f("", !0),
				u.value && A.value !== e.members.length ? (r(), O("p", Vi, "请返回列表调整所选成员后再提交。")) : f("", !0),
				n[3] ||= v("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				y.value ? (r(), O("div", Hi, [v("div", Ui, C(y.value), 1)])) : f("", !0)
			], 40, Mi),
			v("div", Wi, [u.value ? (r(), O("span", Gi, "所选 " + C(e.members.length) + " 名成员", 1)) : (r(), O("span", Ki, C(e.members.length) + " 名成员 → " + C(x(Q)(m.value)), 1)), v("div", qi, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: L
			}, "取消"), v("button", {
				type: "submit",
				form: d.value,
				class: g(["tm-btn tm-btn--primary", { "tm-btn--danger": u.value }]),
				disabled: j.value
			}, C(_.value ? "提交中…" : u.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${x(Q)(m.value)}`), 11, Ji)])])
		], 40, Ei));
	}
}), Xi = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, Zi = { class: "ui-list-count" }, Qi = { class: "tm-search-box" }, $i = ["disabled"], ea = ["disabled"], ta = ["disabled"], na = {
	key: 0,
	class: "ui-list-bulkbar"
}, ra = { class: "ui-list-bulkbar__count" }, ia = ["aria-busy"], aa = {
	scope: "col",
	class: "ui-col-check"
}, oa = [
	"checked",
	"indeterminate",
	"disabled"
], sa = { scope: "col" }, ca = { scope: "col" }, la = { class: "list-filter-options" }, ua = [
	"value",
	"checked",
	"onChange"
], da = { key: 0 }, fa = { class: "list-filter-actions" }, pa = { scope: "col" }, ma = { class: "list-filter-options" }, ha = { class: "list-filter-option" }, ga = ["checked"], _a = [
	"value",
	"checked",
	"onChange"
], va = { key: 0 }, ya = { class: "list-filter-actions" }, ba = { scope: "col" }, xa = { class: "list-filter-options" }, Sa = [
	"value",
	"checked",
	"onChange"
], Ca = { key: 0 }, wa = { class: "list-filter-actions" }, Ta = { scope: "col" }, Ea = { scope: "col" }, Da = { class: "ui-col-check" }, Oa = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], ka = { "data-label": "成员" }, Aa = { class: "tm-cell-stack" }, ja = { class: "tm-cell-primary" }, Ma = ["title"], Na = { class: "tm-cell-sub" }, Pa = { "data-label": "本地账号" }, Fa = {
	key: 0,
	class: "tm-cell-stack"
}, Ia = { class: "tm-cell-primary" }, La = ["onClick"], Ra = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, za = {
	key: 0,
	class: "tm-cell-sub"
}, Ba = {
	key: 1,
	class: "tm-cell-stack"
}, Va = { "data-label": "角色" }, Ha = { "data-label": "成员状态" }, Ua = { class: "tm-cell-stack" }, Wa = { class: "tm-cell-primary" }, Ga = { class: "tm-cell-sub" }, Ka = { "data-label": "加入时间" }, qa = { class: "ui-time" }, Ja = { "data-label": "最近任务" }, Ya = ["onClick"], Xa = {
	key: 1,
	class: "tm-cell-sub"
}, Za = { "data-label": "操作" }, Qa = { class: "tm-row-actions" }, $a = [
	"disabled",
	"title",
	"onClick"
], eo = [
	"disabled",
	"title",
	"onClick"
], to = ["onClick"], no = ["onClick"], ro = {
	key: 2,
	class: "tm-cell-sub"
}, io = /* @__PURE__ */ n({
	__name: "TeamMembersTab",
	props: {
		api: {},
		teamId: {},
		team: {},
		visible: { type: Boolean },
		callbacks: {}
	},
	emits: ["role-change-accepted", "member-leave-accepted"],
	setup(t, { expose: n, emit: c }) {
		let l = t, d = c, p = [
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
		], y = [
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
		], w = [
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
		], E = e({
			page: 1,
			page_size: 20,
			q: "",
			role: "",
			membership_state: "joined",
			linked: "all"
		}), A = D(""), j = D(null), P = D(!1), F = D(""), I = D([]), L = D(0), ne = D({}), R = D(/* @__PURE__ */ new Set()), z = D([]), B = D(!1), G = D("roles"), K = S(() => I.value.filter((e) => R.value.has(e.id))), q = S(() => I.value.filter(N)), J = S(() => q.value.length > 0 && q.value.every((e) => R.value.has(e.id))), oe = S(() => !J.value && K.value.length > 0);
		function Y() {
			R.value = /* @__PURE__ */ new Set();
		}
		function se(e) {
			R.value = new Set(e ? q.value.map((e) => e.id) : []);
		}
		function X(e, t) {
			if (!N(e)) return;
			let n = new Set(R.value);
			t ? n.add(e.id) : n.delete(e.id), R.value = n;
		}
		function ce(e) {
			G.value = "roles", z.value = e.filter(N), B.value = z.value.length > 0;
		}
		function Z(e) {
			G.value = "leave", z.value = [...e], B.value = z.value.length > 0;
		}
		function ue(e) {
			Y(), G.value === "leave" ? (l.callbacks.notify(`已受理 ${z.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), d("member-leave-accepted", e)) : (l.callbacks.notify(`已受理 ${z.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), d("role-change-accepted", e));
		}
		let { widths: de, total: fe, resize: $, resizeWithKeyboard: pe } = V({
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
		}), me, he = null, ge = 0;
		function ye(e) {
			return `tm-badge--${e}`;
		}
		function be(e, t) {
			let n = ne.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let xe = S(() => {
			let e = [];
			if (E.q && e.push({
				key: "q",
				label: `关键词：${E.q}`,
				removeLabel: "清除关键词筛选"
			}), E.linked !== "all") {
				let t = w.find((e) => e.value === E.linked)?.label ?? E.linked;
				e.push({
					key: "linked",
					label: `本地账号：${t}`,
					removeLabel: "清除本地账号筛选"
				});
			}
			if (E.role && e.push({
				key: "role",
				label: `角色：${Q(E.role)}`,
				removeLabel: "清除角色筛选"
			}), E.membership_state !== "joined") {
				let t = y.find((e) => e.value === E.membership_state)?.label ?? _e(E.membership_state);
				e.push({
					key: "membership_state",
					label: `成员状态：${t}`,
					removeLabel: "恢复默认仅查看已加入"
				});
			}
			return e;
		}), Se = S(() => xe.value.length > 0);
		function Ce(e) {
			e === "q" ? (clearTimeout(me), A.value = "", E.q = "") : e === "linked" ? E.linked = "all" : e === "role" ? E.role = "" : e === "membership_state" && (E.membership_state = "joined"), E.page = 1, je();
		}
		function we() {
			clearTimeout(me), A.value = "", E.q = "", E.role = "", E.membership_state = "joined", E.linked = "all", E.page = 1, je();
		}
		function Te(e) {
			E.linked = e, E.page = 1, j.value = null, je();
		}
		function Ee(e) {
			E.role = e, E.page = 1, j.value = null, je();
		}
		function De(e) {
			E.membership_state = e, E.page = 1, j.value = null, je();
		}
		function Oe() {
			clearTimeout(me), A.value = "", E.q !== "" && (E.q = "", E.page = 1, je());
		}
		function ke(e) {
			E.page = e, je();
		}
		function Ae(e) {
			E.page_size = e, E.page = 1, je();
		}
		async function je(e = {}) {
			if (!l.visible || !l.teamId) return !1;
			he?.abort();
			let t = new AbortController();
			he = t;
			let n = ++ge;
			e.silent || (Y(), P.value = !0), F.value = "";
			let r = {
				page: E.page,
				page_size: E.page_size,
				include_facets: String(e.includeFacets ?? 1),
				...E.q ? { q: E.q } : {},
				...E.role ? { role: E.role } : {},
				membership_state: E.membership_state || "joined",
				linked: E.linked
			};
			try {
				let e = await l.api.listMembers(l.teamId, r, t.signal);
				return n === ge && (I.value = e.items, R.value = new Set(e.items.filter((e) => N(e) && R.value.has(e.id)).map((e) => e.id)), L.value = e.total, e.facets && Object.keys(e.facets).length > 0 && (ne.value = e.facets), !0);
			} catch (r) {
				if (t.signal.aborted || n !== ge) return !1;
				let i = r instanceof Error ? r.message : "加载工作区成员失败";
				return e.silent || (F.value = i), !1;
			} finally {
				he === t && (he = null), n === ge && (P.value = !1);
			}
		}
		return a(A, (e) => {
			clearTimeout(me);
			let t = e.trim();
			t !== E.q && (me = setTimeout(() => {
				E.q = t, E.page = 1, B.value = !1, Y(), je();
			}, 250));
		}), a(() => l.teamId, () => {
			E.page = 1, B.value = !1, z.value = [], Y(), I.value = [], L.value = 0, ne.value = {}, je();
		}, { immediate: !0 }), a(() => l.visible, (e) => {
			e ? je() : (he?.abort(), he = null, ge += 1, P.value = !1, B.value = !1);
		}), ee(() => {
			clearTimeout(me), he?.abort();
		}), n({ refresh: (e) => je(e) }), (e, n) => (r(), O("section", Xi, [
			u(ie, { filtered: Se.value }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: P.value || !K.value.length,
						onClick: n[2] ||= (e) => ce(K.value)
					}, " 批量调整角色 ", 8, $i),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: P.value || !K.value.length,
						onClick: n[3] ||= (e) => Z(K.value)
					}, " 批量退出工作区 ", 8, ea),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P.value,
						onClick: n[4] ||= (e) => void je()
					}, C(P.value ? "刷新中…" : "刷新"), 9, ta)
				]),
				default: i(() => [
					v("span", Zi, "共 " + C(L.value.toLocaleString()) + " 名成员", 1),
					v("div", Qi, [
						n[30] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						o(v("input", {
							"onUpdate:modelValue": n[0] ||= (e) => A.value = e,
							type: "search",
							"aria-label": "搜索工作区成员",
							placeholder: "搜索邮箱 / 显示名 / 本地 ID",
							onKeydown: n[1] ||= m(b((e) => {
								E.q = A.value.trim(), E.page = 1, je();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, A.value]]),
						A.value ? (r(), O("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Oe
						}, " × ")) : f("", !0)
					]),
					u(re, {
						items: xe.value,
						onRemove: Ce
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			K.value.length ? (r(), O("div", na, [v("span", ra, "当前页已选 " + C(K.value.length) + " 名成员，翻页或筛选后清空", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: Y
			}, "清空选择")])) : f("", !0),
			v("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "成员表格，可横向滚动",
				"aria-busy": P.value
			}, [v("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: T({ "--ui-table-width": `${x(fe)}px` })
			}, [
				n[40] ||= v("caption", { class: "ui-sr-only" }, "工作区已同步成员列表", -1),
				v("colgroup", null, [(r(!0), O(h, null, s(x(de), (e, t) => (r(), O("col", {
					key: t,
					style: T({ width: `${e}px` })
				}, null, 4))), 128))]),
				v("thead", null, [v("tr", null, [
					v("th", aa, [v("input", {
						type: "checkbox",
						"aria-label": "全选当前页可调整角色的成员",
						checked: J.value,
						indeterminate: oe.value,
						disabled: P.value || !q.value.length,
						onChange: n[5] ||= (e) => se(e.target.checked)
					}, null, 40, oa)]),
					v("th", sa, [n[31] ||= k(" 成员 ", -1), u(H, {
						label: "成员",
						onStart: n[6] ||= (e) => x($)(1, e),
						onNudge: n[7] ||= (e) => x(pe)(1, e)
					})]),
					v("th", ca, [u(U, {
						label: "本地账号",
						active: E.linked !== "all",
						summary: w.find((e) => e.value === E.linked)?.label,
						open: t.visible && j.value === "linked",
						"onUpdate:open": n[10] ||= (e) => j.value = e ? "linked" : null
					}, {
						default: i(() => [v("fieldset", la, [n[32] ||= v("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (r(), O(h, null, s(w, (e) => v("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							v("input", {
								type: "radio",
								name: "member-linked",
								value: e.value,
								checked: E.linked === e.value,
								onChange: (t) => Te(e.value)
							}, null, 40, ua),
							v("span", null, C(e.label), 1),
							be("linked", e.value) === null ? f("", !0) : (r(), O("small", da, C(be("linked", e.value)), 1))
						])), 64))]), v("div", fa, [v("button", {
							type: "button",
							onClick: n[8] ||= (e) => Te("all")
						}, "重置"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: n[9] ||= (e) => j.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), u(H, {
						label: "本地账号",
						onStart: n[11] ||= (e) => x($)(2, e),
						onNudge: n[12] ||= (e) => x(pe)(2, e)
					})]),
					v("th", pa, [u(U, {
						label: "角色",
						active: !!E.role,
						summary: E.role ? x(Q)(E.role) : "",
						open: t.visible && j.value === "role",
						"onUpdate:open": n[16] ||= (e) => j.value = e ? "role" : null
					}, {
						default: i(() => [v("fieldset", ma, [
							n[34] ||= v("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
							v("label", ha, [v("input", {
								type: "radio",
								name: "member-role",
								value: "",
								checked: !E.role,
								onChange: n[13] ||= (e) => Ee("")
							}, null, 40, ga), n[33] ||= v("span", null, "全部角色", -1)]),
							(r(), O(h, null, s(p, (e) => v("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								v("input", {
									type: "radio",
									name: "member-role",
									value: e.value,
									checked: E.role === e.value,
									onChange: (t) => Ee(e.value)
								}, null, 40, _a),
								v("span", null, C(e.label), 1),
								be("role", e.value) === null ? f("", !0) : (r(), O("small", va, C(be("role", e.value)), 1))
							])), 64))
						]), v("div", ya, [v("button", {
							type: "button",
							onClick: n[14] ||= (e) => Ee("")
						}, "清除"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: n[15] ||= (e) => j.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), u(H, {
						label: "角色",
						onStart: n[17] ||= (e) => x($)(3, e),
						onNudge: n[18] ||= (e) => x(pe)(3, e)
					})]),
					v("th", ba, [u(U, {
						label: "成员状态",
						active: E.membership_state !== "joined",
						summary: y.find((e) => e.value === E.membership_state)?.label,
						open: t.visible && j.value === "membership_state",
						"onUpdate:open": n[21] ||= (e) => j.value = e ? "membership_state" : null
					}, {
						default: i(() => [v("fieldset", xa, [n[35] ||= v("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (r(), O(h, null, s(y, (e) => v("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							v("input", {
								type: "radio",
								name: "member-state",
								value: e.value,
								checked: E.membership_state === e.value,
								onChange: (t) => De(e.value)
							}, null, 40, Sa),
							v("span", null, C(e.label), 1),
							be("membership_state", e.value) === null ? f("", !0) : (r(), O("small", Ca, C(be("membership_state", e.value)), 1))
						])), 64))]), v("div", wa, [v("button", {
							type: "button",
							onClick: n[19] ||= (e) => De("joined")
						}, "恢复已加入"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: n[20] ||= (e) => j.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), u(H, {
						label: "成员状态",
						onStart: n[22] ||= (e) => x($)(4, e),
						onNudge: n[23] ||= (e) => x(pe)(4, e)
					})]),
					v("th", Ta, [n[36] ||= k(" 加入时间 ", -1), u(H, {
						label: "加入时间",
						onStart: n[24] ||= (e) => x($)(5, e),
						onNudge: n[25] ||= (e) => x(pe)(5, e)
					})]),
					v("th", Ea, [n[37] ||= k(" 最近任务 ", -1), u(H, {
						label: "最近任务",
						onStart: n[26] ||= (e) => x($)(6, e),
						onNudge: n[27] ||= (e) => x(pe)(6, e)
					})]),
					n[38] ||= v("th", { scope: "col" }, "操作", -1)
				])]),
				v("tbody", null, [(r(!0), O(h, null, s(I.value, (e) => (r(), O("tr", { key: e.id }, [
					v("td", Da, [v("input", {
						type: "checkbox",
						"aria-label": `选择成员 ${e.email || e.remote_user_id || e.id}`,
						checked: R.value.has(e.id),
						disabled: P.value || !x(N)(e),
						title: x(N)(e) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
						onChange: (t) => X(e, t.target.checked)
					}, null, 40, Oa)]),
					v("td", ka, [v("div", Aa, [v("div", ja, [v("span", { title: e.email || void 0 }, C(e.email || "未返回"), 9, Ma)]), v("div", Na, C(e.remote_user_id ? `远端 ID：${e.remote_user_id}` : "—"), 1)])]),
					v("td", Pa, [e.account ? (r(), O("div", Fa, [v("div", Ia, [v("button", {
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => t.callbacks.openAccountDetail(e.account.id)
					}, " #" + C(e.account.id), 9, La), e.account.archived ? (r(), O("span", Ra, "已归档")) : f("", !0)]), e.account.email && e.account.email !== e.email ? (r(), O("div", za, C(e.account.email), 1)) : f("", !0)])) : (r(), O("div", Ba, [...n[39] ||= [v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), v("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
					v("td", Va, [v("span", { class: g(["tm-badge", ye(x(le)(e.role))]) }, C(x(Q)(e.role)), 3)]),
					v("td", Ha, [v("div", Ua, [v("div", Wa, [v("span", { class: g(["tm-badge", ye(x(ve)(e.membership_state))]) }, C(x(_e)(e.membership_state)), 3)]), v("div", Ga, C(e.last_verified_at ? `核验 ${t.callbacks.formatDateTime(e.last_verified_at)}` : "待核验"), 1)])]),
					v("td", Ka, [v("span", qa, C(e.joined_at ? t.callbacks.formatDateTime(e.joined_at) : "未返回"), 1)]),
					v("td", Ja, [e.latest_task?.task_id ? (r(), O("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => t.callbacks.openTask(e.latest_task.task_id, e.latest_task?.run_id)
					}, " 任务 #" + C(e.latest_task?.task_id), 9, Ya)) : (r(), O("span", Xa, "—"))]),
					v("td", Za, [v("div", Qa, [
						v("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: P.value || !x(N)(e),
							title: x(N)(e) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
							onClick: (t) => ce([e])
						}, " 调整角色 ", 8, $a),
						v("button", {
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--danger",
							disabled: P.value || !!x(M)(e, t.team?.manager_account.id),
							title: x(M)(e, t.team?.manager_account.id) || "使用此成员账号退出工作区",
							onClick: (t) => Z([e])
						}, " 退出工作区 ", 8, eo),
						e.account ? (r(), O("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => t.callbacks.openAccountDetail(e.account.id)
						}, " 查看本地账号 ", 8, to)) : f("", !0),
						e.latest_task?.task_id ? (r(), O("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => t.callbacks.openTask(e.latest_task.task_id, e.latest_task?.run_id)
						}, " 查看任务 ", 8, no)) : f("", !0),
						x(M)(e, t.team?.manager_account.id) ? (r(), O("span", ro, C(x(M)(e, t.team?.manager_account.id)), 1)) : f("", !0)
					])])
				]))), 128)), I.value.length ? f("", !0) : (r(), _(ae, {
					key: 0,
					colspan: 8,
					loading: P.value,
					error: F.value,
					"loading-title": "正在加载工作区成员",
					"loading-text": "读取已同步的工作区成员与本地账号关联关系",
					"error-title": "加载工作区成员失败",
					title: Se.value ? "没有匹配的成员记录" : "暂无已同步成员",
					text: Se.value ? "可调整搜索词或筛选条件后重新查询。" : "点击上方「同步」从工作区拉取最新成员名单。",
					"retry-label": "重试",
					onRetry: n[28] ||= (e) => void je()
				}, {
					default: i(() => [!P.value && !F.value && Se.value ? (r(), O("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: we
					}, " 清除筛选条件 ")) : f("", !0)]),
					_: 1
				}, 8, [
					"loading",
					"error",
					"title",
					"text"
				]))])
			], 4)], 8, ia),
			u(W, {
				page: E.page,
				size: E.page_size,
				total: L.value,
				busy: P.value,
				label: "成员列表分页",
				"onUpdate:page": ke,
				"onUpdate:size": Ae
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy"
			]),
			u(Yi, {
				api: t.api,
				"team-id": t.teamId,
				"manager-account-id": t.team?.manager_account.id,
				members: z.value,
				open: B.value,
				visible: t.visible,
				action: G.value,
				onClose: n[29] ||= (e) => B.value = !1,
				onAccepted: ue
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
}), ao = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, oo = ["disabled"], so = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, co = { class: "tm-banner__copy" }, lo = { class: "tm-row-actions" }, uo = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, fo = { class: "tm-banner__copy" }, po = { key: 0 }, mo = { key: 1 }, ho = { class: "tm-row-actions" }, go = ["aria-label"], _o = ["disabled"], vo = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, yo = { class: "tm-banner__copy" }, bo = { class: "tm-row-actions" }, xo = ["disabled"], So = {
	key: 3,
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, Co = { class: "tm-hero-top" }, wo = { class: "tm-hero-title-group" }, To = { class: "tm-hero-heading" }, Eo = { class: "tm-hero-name-row" }, Do = {
	key: 0,
	class: "tm-cell-sub"
}, Oo = { class: "tm-hero-meta-row" }, ko = {
	key: 0,
	class: "tm-availability-reason"
}, Ao = { class: "tm-hero-meta-row" }, jo = { class: "tm-mono" }, Mo = { key: 1 }, No = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Po = { class: "tm-hero-actions" }, Fo = ["disabled", "title"], Io = ["disabled", "title"], Lo = ["disabled"], Ro = { class: "tm-inline-menu" }, zo = { class: "tm-inline-menu__panel" }, Bo = ["disabled"], Vo = { class: "tm-facts-grid" }, Ho = { class: "tm-fact-tile" }, Uo = { class: "tm-fact-tile" }, Wo = { class: "tm-fact-tile" }, Go = { class: "tm-fact-tile__value" }, Ko = { class: "tm-fact-tile" }, qo = { class: "tm-fact-tile__value" }, Jo = {
	key: 0,
	class: "tm-badge__dot"
}, Yo = { class: "tm-fact-tile__sub" }, Xo = { class: "tm-seat-meter" }, Zo = { class: "tm-seat-meter__head" }, Qo = { class: "tm-seat-meter__foot" }, $o = { class: "tm-seat-meter__foot" }, es = {
	key: 4,
	class: "tm-hero-card",
	"aria-busy": "true"
}, ts = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, ns = { class: "tm-tabs" }, rs = ["aria-selected"], is = { class: "tm-tab-count" }, as = ["aria-selected"], os = { class: "tm-tab-count" }, ss = {
	key: 5,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, cs = { class: "tm-banner__copy" }, ls = ["onClick"], us = {
	key: 0,
	class: "tm-cell-sub"
}, ds = /* @__PURE__ */ n({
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
		let i = e, o = n, l = y(null), u = D(!1), d = D(""), p = D(!1), m = D(!1), b = D(null), w = D(null), te = D(null), E = D([]), A = /* @__PURE__ */ new Set([
			"success",
			"partial_success",
			"failed",
			"stopped",
			"cancelled",
			"interrupted",
			"deactivated",
			"unsupported"
		]), j = S(() => E.value.some((e) => !A.has(e.status))), M = D(!1), N = null, P = null, F = 0, I = S(() => l.value?.team ?? null), L = S(() => l.value?.actions ?? null), ne = S(() => l.value?.permission_verified_at ?? null);
		function R(e) {
			return `tm-badge--${e}`;
		}
		let V = S(() => {
			if (!I.value || !L.value) return !1;
			let e = L.value.join.reason_code;
			return e === "team_permission_denied" || e === "team_auth_required";
		}), H = S(() => L.value?.join.reason_code ? se(L.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), U = S(() => {
			let e = L.value?.join;
			return !e || !e.enabled && e.reason_code !== "team_limit_required";
		}), re = S(() => {
			let e = L.value?.join;
			return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : se(e.reason_code) : "正在读取工作区操作状态";
		}), W = S(() => L.value?.invite_external), G = S(() => {
			let e = W.value;
			return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : se(e.reason_code) : "正在读取外部邀请操作状态";
		}), ie = S(() => p.value || !I.value || I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? !0 : L.value ? !L.value.sync.enabled : !1), ae = S(() => I.value ? Ae(I.value) : null);
		function K() {
			let e = b.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function q(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || K();
		}
		async function J(e = {}) {
			if (!i.visible || !i.teamId) return !1;
			N?.abort();
			let t = new AbortController();
			N = t;
			let n = ++F;
			e.silent || (u.value = !0), d.value = "";
			try {
				let e = await i.api.detail(i.teamId, t.signal);
				return n === F && (l.value = e, o("team-loaded", e.team), !0);
			} catch (r) {
				if (t.signal.aborted || n !== F) return !1;
				let i = r instanceof Error ? r.message : "加载工作区详情失败";
				return e.silent && l.value || (d.value = i), !1;
			} finally {
				N === t && (N = null), n === F && (u.value = !1);
			}
		}
		async function oe() {
			if (I.value && !ie.value) {
				p.value = !0;
				try {
					let e = await i.api.syncTeam(I.value.id);
					ve(e, "同步工作区"), i.callbacks.notify(e.reused ? "当前已有进行中的同步任务，正在追踪进度" : "已启动工作区同步任务"), await J({ silent: !0 });
				} catch (e) {
					i.callbacks.notify(e instanceof Error ? e.message : "同步任务提交失败");
				} finally {
					p.value = !1;
				}
			}
		}
		async function Y() {
			if (I.value && !m.value) {
				K(), m.value = !0;
				try {
					let e = await i.api.reverifyTeam(I.value.id);
					ve(e, "核验管理权限"), i.callbacks.notify("已提交管理权限重新核验任务"), e.task_id && await J({ silent: !0 });
				} catch (e) {
					i.callbacks.notify(e instanceof Error ? e.message : "重新核验权限提交失败");
				} finally {
					m.value = !1;
				}
			}
		}
		function Z() {
			I.value && (K(), i.callbacks.openTasksForTeam(I.value.id, X(I.value)));
		}
		function ue() {
			I.value && (K(), o("open-edit", I.value));
		}
		function ge() {
			I.value && (K(), o("open-change-manager", I.value));
		}
		function _e() {
			J({ silent: !1 }), i.section === "members" ? w.value?.refresh() : te.value?.refresh();
		}
		function ve(e, t) {
			e.team_id === i.teamId && (E.value.some((t) => t.receipt.task_id === e.task_id && t.receipt.run_id === e.run_id) || (E.value = [...E.value, {
				receipt: e,
				label: t,
				status: e.status,
				progressError: ""
			}], M.value = !0));
		}
		function ye(e) {
			ve(e, "调整成员角色"), J({ silent: !0 });
		}
		function be(e) {
			ve(e, "退出工作区"), J({ silent: !0 });
		}
		async function xe() {
			let e = E.value.filter((e) => !A.has(e.status));
			if (!e.length) return;
			P?.abort();
			let t = new AbortController();
			P = t;
			let n = i.teamId;
			await Promise.allSettled(e.map(async (e) => {
				try {
					let r = await z.detail(e.receipt.task_id, t.signal);
					if (t.signal.aborted || n !== i.teamId) return;
					let a = r.task.runs?.find((t) => B(t.id, e.receipt.run_id)), o = B(r.task.last_run_id, e.receipt.run_id), s = a?.status || (o ? r.task.status : null);
					s && (e.status = s), e.progressError = "";
				} catch (r) {
					if (t.signal.aborted || n !== i.teamId) return;
					e.progressError = r instanceof Error ? r.message : "读取任务进度失败";
				}
			})), P === t && (P = null);
		}
		return mr({
			visible: () => i.visible,
			shouldPoll: () => Le(I.value) || j.value || M.value,
			onPoll: async () => {
				let e = i.teamId;
				if (M.value = !0, await xe(), i.teamId !== e) return;
				let t = await J({ silent: !0 }), n = !0;
				i.section === "members" && (n = !!await w.value?.refresh({ silent: !0 })), i.teamId === e && (M.value = !t || !n);
			},
			intervalMs: 3e3
		}), a(() => i.teamId, () => {
			l.value = null, P?.abort(), E.value = [], M.value = !1, d.value = "", J();
		}, { immediate: !0 }), c(() => {
			document.addEventListener("click", q);
		}), a(() => i.visible, (e) => {
			e ? J() : (N?.abort(), P?.abort(), N = null, F += 1, u.value = !1);
		}), ee(() => {
			N?.abort(), P?.abort(), document.removeEventListener("click", q);
		}), t({
			refresh: (e) => J(e),
			refreshAll: _e,
			updateTeamSnapshot: (e) => {
				l.value && l.value.team.id === e.id && (l.value = {
					...l.value,
					team: e
				}), J({ silent: !0 });
			}
		}), (t, n) => (r(), O("div", {
			ref_key: "rootRef",
			ref: b,
			class: "tm-root"
		}, [
			v("nav", ao, [v("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: n[0] ||= (e) => o("back")
			}, " ← 返回工作区列表 "), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: u.value,
				onClick: _e
			}, C(u.value ? "刷新中…" : "刷新详情"), 9, oo)]),
			d.value && !I.value ? (r(), O("div", so, [v("div", co, [n[14] ||= v("strong", null, "加载工作区详情失败：", -1), v("span", null, C(d.value), 1)]), v("div", lo, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[1] ||= (e) => void J()
			}, "重试")])])) : f("", !0),
			I.value && I.value.last_sync_status === "failed" ? (r(), O("div", uo, [v("div", fo, [
				n[15] ||= v("strong", null, "最近一次同步失败：", -1),
				v("span", null, C(x(he)(I.value)), 1),
				I.value.last_synced_at ? (r(), O("span", po, " 以下展示历史成员快照（" + C(e.callbacks.formatDateTime(I.value.last_synced_at)) + "）。 ", 1)) : (r(), O("span", mo, "暂无成功同步的成员快照。"))
			]), v("div", ho, [I.value.latest_sync_task?.task_id ? (r(), O("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${I.value.latest_sync_task.task_id}`,
				onClick: n[2] ||= (t) => e.callbacks.openTask(I.value.latest_sync_task.task_id, I.value.latest_sync_task.run_id)
			}, " 查看同步任务 #" + C(I.value.latest_sync_task.task_id), 9, go)) : f("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: ie.value,
				onClick: n[3] ||= (e) => void oe()
			}, " 立即重新同步 ", 8, _o)])])) : f("", !0),
			I.value && V.value ? (r(), O("div", vo, [v("div", yo, [n[16] ||= v("strong", null, "管理权限异常：", -1), v("span", null, C(H.value), 1)]), v("div", bo, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: m.value || (L.value ? !L.value.reverify.enabled : !1),
				onClick: n[4] ||= (e) => void Y()
			}, C(m.value ? "核验提交中…" : "重新核验权限"), 9, xo), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: ge
			}, " 更换管理母号 ")])])) : f("", !0),
			I.value ? (r(), O("section", So, [v("div", Co, [v("div", wo, [v("div", {
				class: "tm-workspace-avatar tm-workspace-avatar--lg",
				style: T({ "--tm-hue": String(x(Fe)(I.value.workspace_id)) }),
				"aria-hidden": "true"
			}, C(x(Ie)(x(X)(I.value))), 5), v("div", To, [
				v("div", Eo, [
					v("h2", null, C(x(X)(I.value)), 1),
					v("span", { class: g(["tm-badge", R(x(pe)(I.value.availability?.status))]) }, C(x($)(I.value.availability?.status)), 3),
					I.value.display_name && I.value.name && I.value.display_name !== I.value.name ? (r(), O("span", Do, " 原名：" + C(I.value.name), 1)) : f("", !0),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--ghost tm-btn--sm",
						title: "编辑工作区备注别名与本地人数上限",
						onClick: ue
					}, " 编辑别名与上限 ")
				]),
				v("div", Oo, [x(me)(I.value) ? (r(), O("span", ko, C(x(me)(I.value)), 1)) : f("", !0), v("span", null, " 可用性核验：" + C(I.value.availability?.checked_at ? e.callbacks.formatDateTime(I.value.availability.checked_at) : "待核验"), 1)]),
				v("div", Ao, [
					v("span", jo, C(I.value.workspace_id), 1),
					n[18] ||= v("span", null, "·", -1),
					v("span", null, [n[17] ||= k(" 管理母号： ", -1), I.value.manager_account.id ? (r(), O("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn",
						onClick: n[5] ||= (t) => e.callbacks.openAccountDetail(I.value.manager_account.id)
					}, C(I.value.manager_account.email || `#${I.value.manager_account.id}`), 1)) : (r(), O("span", Mo, C(I.value.manager_account.email || "—"), 1))]),
					v("span", { class: g(["tm-badge", R(x(le)(I.value.role))]) }, C(x(Q)(I.value.role)), 3),
					I.value.manager_account.archived ? (r(), O("span", No, "已归档")) : f("", !0),
					n[19] ||= v("span", null, "·", -1),
					v("span", null, " 权限核验：" + C(ne.value ? e.callbacks.formatDateTime(ne.value) : "待核验"), 1)
				])
			])]), v("div", Po, [
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--primary",
					disabled: U.value,
					title: re.value,
					onClick: n[6] ||= (e) => o("open-join", I.value)
				}, " 加入账号 ", 8, Fo),
				v("button", {
					type: "button",
					class: "tm-btn",
					disabled: !W.value?.enabled,
					title: G.value,
					onClick: n[7] ||= (e) => o("open-external-invite", I.value)
				}, " 邀请外部账号 ", 8, Io),
				v("button", {
					type: "button",
					class: "tm-btn",
					disabled: ie.value,
					title: "同步工作区成员、邀请与席位",
					onClick: n[8] ||= (e) => void oe()
				}, C(p.value || I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? "同步中…" : "同步"), 9, Lo),
				v("details", Ro, [n[20] ||= v("summary", { "aria-label": "工作区更多操作" }, "···", -1), v("div", zo, [
					v("button", {
						type: "button",
						onClick: Z
					}, "查看相关任务"),
					v("button", {
						type: "button",
						onClick: ue
					}, "设置别名与人数上限"),
					v("button", {
						type: "button",
						onClick: ge
					}, "更换管理母号"),
					v("button", {
						type: "button",
						disabled: m.value || (L.value ? !L.value.reverify.enabled : !1),
						onClick: n[9] ||= (e) => void Y()
					}, C(m.value ? "权限核验提交中…" : "重新核验权限"), 9, Bo)
				])])
			])]), v("div", Vo, [
				v("div", Ho, [
					n[21] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "已确认成员")], -1),
					v("div", { class: g(["tm-fact-tile__value", { "is-null": I.value.confirmed_member_count === null }]) }, C(x(ke)(I.value.confirmed_member_count, "待同步")), 3),
					n[22] ||= v("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
				]),
				v("div", Uo, [
					n[23] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "待接受邀请")], -1),
					v("div", { class: g(["tm-fact-tile__value", { "is-null": I.value.pending_invite_count === null }]) }, C(x(ke)(I.value.pending_invite_count, "待同步")), 3),
					n[24] ||= v("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
				]),
				v("div", Wo, [
					n[25] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "本系统处理中")], -1),
					v("div", Go, C(x(ke)(I.value.processing_count, "—")), 1),
					n[26] ||= v("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
				]),
				v("div", Ko, [
					n[27] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "同步状态")], -1),
					v("div", qo, [v("span", { class: g(["tm-badge", R(x(fe)(I.value.last_sync_status))]) }, [I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? (r(), O("span", Jo)) : f("", !0), k(" " + C(x(de)(I.value.last_sync_status)), 1)], 2)]),
					v("div", Yo, C(I.value.last_synced_at ? e.callbacks.formatDateTime(I.value.last_synced_at) : "待同步"), 1)
				]),
				v("div", Xo, [
					v("div", Zo, [n[28] ||= v("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), ae.value ? (r(), O("span", {
						key: 0,
						class: g(["tm-badge", R(ae.value.tone)])
					}, " 加入前核算容量 ", 2)) : f("", !0)]),
					v("div", Qo, [v("span", null, " 已占待预检 / 有效上限 " + C(x(ke)(x(ce)(I.value), "未设置")), 1), n[29] ||= v("span", null, " 可用余量待预检 ", -1)]),
					v("div", $o, [v("span", null, "已购 " + C(x(ke)(I.value.purchased_seats, "未返回", " 席")), 1), v("span", null, "本地上限 " + C(x(ke)(I.value.planned_member_limit, "未设置", " 人")), 1)])
				])
			])])) : u.value ? (r(), O("section", es, [...n[30] ||= [v("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [v("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), v("strong", null, "正在加载工作区详情…")], -1)]])) : f("", !0),
			v("div", ts, [v("div", ns, [v("button", {
				type: "button",
				role: "tab",
				class: g(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: n[10] ||= (e) => o("update:section", "members")
			}, [n[31] ||= v("span", null, "成员", -1), v("span", is, C(I.value ? x(ke)(I.value.confirmed_member_count, "待同步") : "—"), 1)], 10, rs), v("button", {
				type: "button",
				role: "tab",
				class: g(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: n[11] ||= (e) => o("update:section", "invitations")
			}, [n[32] ||= v("span", null, "邀请", -1), v("span", os, [I.value ? (r(), O(h, { key: 0 }, [k(C((I.value.processing_count ?? 0) > 0 ? `${x(ke)(I.value.pending_invite_count, "待同步")} · 处理中 ${I.value.processing_count}` : x(ke)(I.value.pending_invite_count, "待同步")), 1)], 64)) : (r(), O(h, { key: 1 }, [k("—")], 64))])], 10, as)])]),
			E.value.length ? (r(), O("div", ss, [v("div", cs, [(r(!0), O(h, null, s(E.value, (t) => (r(), O("div", {
				key: `${t.receipt.task_id}:${t.receipt.run_id}`,
				class: "tm-row-actions"
			}, [
				v("span", null, C(t.label), 1),
				v("span", { class: g(["tm-badge", R(x(we)(t.status))]) }, C(x(Ce)(t.status)), 3),
				v("button", {
					type: "button",
					class: "tm-link-btn",
					onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
				}, " 查看任务 #" + C(t.receipt.task_id) + " 及逐项结果 ", 9, ls),
				t.progressError ? (r(), O("span", us, "任务进度暂不可读取，" + C(t.progressError), 1)) : f("", !0)
			]))), 128))])])) : f("", !0),
			e.section === "members" ? (r(), _(io, {
				key: 6,
				ref_key: "membersTabRef",
				ref: w,
				api: e.api,
				"team-id": e.teamId,
				team: I.value,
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
			])) : (r(), _(Ti, {
				key: 7,
				ref_key: "invitationsTabRef",
				ref: te,
				api: e.api,
				"team-id": e.teamId,
				visible: e.visible && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: n[12] ||= (e) => void J({ silent: !0 }),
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
}), fs = ["aria-busy"], ps = { class: "tm-dialog__head" }, ms = { class: "tm-dialog__desc" }, hs = { class: "tm-mono" }, gs = ["disabled"], _s = { class: "tm-banner tm-banner--info" }, vs = { class: "tm-banner__copy" }, ys = { class: "tm-field" }, bs = ["placeholder", "disabled"], xs = { class: "tm-field__hint" }, Ss = { class: "tm-field" }, Cs = ["disabled"], ws = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Ts = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Es = { class: "tm-banner__copy" }, Ds = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Os = { class: "tm-field__hint" }, ks = { class: "tm-dialog__foot-right" }, As = ["disabled"], js = ["disabled"], Ms = /* @__PURE__ */ n({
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
		let n = e, i = t, s = S(() => n.open && n.visible), c = D();
		ne(c, () => s.value, () => n.visible);
		let l = D(""), u = D(""), d = D(!1), p = D(""), m = D(!1), g = 0;
		a([() => n.open, () => n.team?.id], () => {
			++g, d.value = !1, p.value = "", m.value = !1;
		}, { flush: "sync" }), ee(() => {
			++g;
		});
		let _ = S(() => {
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
		function x() {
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
		async function w() {
			let e = n.team;
			if (!n.open || !e || d.value) return;
			p.value = "", m.value = !1;
			let t = l.value.trim();
			if (t.length > 120) {
				p.value = "工作区别名不能超过 120 个字符";
				return;
			}
			let r = x();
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
				if (e instanceof L) {
					if (e.code === "team_revision_conflict" || e.code === "revision_conflict" || e.status === 409) {
						m.value = !0, p.value = "工作区状态已变更（版本冲突），请关闭后刷新最新信息再重新编辑", i("conflict");
						return;
					}
					p.value = e.message || se(e.code);
				} else p.value = e instanceof Error ? e.message : "保存工作区设置失败";
			} finally {
				o() && (d.value = !1);
			}
		}
		function T() {
			d.value || i("close");
		}
		function E(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && T();
		}
		return (t, n) => (r(), O("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamEditDialogTitle",
			"aria-busy": d.value,
			onCancel: b(T, ["prevent"]),
			onClick: E
		}, [v("div", ps, [v("div", null, [
			n[3] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			n[4] ||= v("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			v("p", ms, [e.team ? (r(), O(h, { key: 0 }, [
				n[2] ||= k(" 工作区：", -1),
				v("strong", hs, C(e.team.workspace_id), 1),
				k(" · 远端名称「" + C(e.team.name || "未返回") + "」 ", 1)
			], 64)) : f("", !0)])
		]), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: d.value,
			onClick: T
		}, " × ", 8, gs)]), v("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: b(w, ["prevent"])
		}, [
			v("div", _s, [v("div", vs, [
				v("span", null, [n[5] ||= k(" 当前远端已购席位：", -1), v("strong", null, C(_.value), 1)]),
				n[6] ||= v("span", null, "·", -1),
				n[7] ||= v("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			v("label", ys, [
				n[8] ||= v("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[0] ||= (e) => l.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: d.value
				}, null, 8, bs), [[te, l.value]]),
				v("span", xs, " 留空将清除自定义别名，恢复展示远端工作区名称「" + C(e.team?.name || "未返回") + "」。 ", 1)
			]),
			v("label", Ss, [
				n[9] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[1] ||= (e) => u.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: d.value
				}, null, 8, Cs), [[te, u.value]]),
				n[10] ||= v("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (r(), O("div", ws, [...n[11] ||= [v("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : f("", !0),
			p.value ? (r(), O("div", Ts, [v("div", Es, C(p.value), 1)])) : f("", !0),
			v("div", Ds, [v("span", Os, [e.team ? (r(), O(h, { key: 0 }, [k("当前修订版本 v" + C(e.team.revision), 1)], 64)) : f("", !0)]), v("div", ks, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: d.value,
				onClick: T
			}, C(m.value ? "关闭并刷新" : "取消"), 9, As), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: d.value || !e.team
			}, C(d.value ? "保存中…" : "保存修改"), 9, js)])])
		], 32)], 40, fs));
	}
}), Ns = ["aria-busy"], Ps = { class: "tm-dialog__head" }, Fs = { class: "tm-dialog__desc" }, Is = { class: "tm-field" }, Ls = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Rs = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, zs = { class: "tm-banner__copy" }, Bs = { class: "tm-dialog__foot" }, Vs = { class: "tm-dialog__foot-right" }, Hs = ["disabled"], Us = /* @__PURE__ */ n({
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
		let n = e, i = t, s = D(), c = S(() => n.open && n.visible);
		ne(s, () => c.value, () => n.visible);
		let l = D(""), u = D(!1), d = D(""), p = D(!1), m = 0, g = null;
		function _() {
			++m, g?.abort(), g = null, u.value = !1, d.value = "", p.value = !1;
		}
		a([
			() => n.open,
			() => n.team?.id,
			() => n.visible
		], ([e, t], n) => {
			_(), e && (n?.[0] !== e || n?.[1] !== t) && (l.value = "");
		}, { flush: "sync" }), ee(_);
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
				d.value = e instanceof Error ? e.message : "外部邀请请求提交失败，请重试", p.value = e instanceof L && e.field === "email";
			} finally {
				o() && (u.value = !1), g === a && (g = null);
			}
		}
		function w() {
			_(), i("close");
		}
		function T(e) {
			let t = s.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && w();
		}
		return (t, n) => (r(), O("dialog", {
			ref_key: "dialogRef",
			ref: s,
			class: "tm-dialog",
			"aria-labelledby": "teamExternalInviteDialogTitle",
			"aria-busy": u.value,
			onCancel: b(w, ["prevent"]),
			onClick: T
		}, [
			v("div", Ps, [v("div", null, [
				n[1] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				n[2] ||= v("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				v("p", Fs, [e.team ? (r(), O(h, { key: 0 }, [k("邀请加入「" + C(x(X)(e.team)) + "」", 1)], 64)) : f("", !0)])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭外部邀请弹窗",
				onClick: w
			}, "×")]),
			v("form", {
				id: "teamExternalInviteForm",
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: b(y, ["prevent"])
			}, [
				n[5] ||= v("div", { class: "tm-banner tm-banner--info" }, [v("div", { class: "tm-banner__copy" }, " 此邮箱将标记为外部账号，非本系统管理。邀请由对方自行接受。 ")], -1),
				v("label", Is, [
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
					}, null, 8, Ls), [[te, l.value]]),
					n[4] ||= v("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				d.value ? (r(), O("div", Rs, [v("div", zs, C(d.value), 1)])) : f("", !0)
			], 32),
			v("div", Bs, [n[6] ||= v("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), v("div", Vs, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: w
			}, "取消"), v("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: u.value || !e.team
			}, C(u.value ? "提交中…" : "发送邀请"), 9, Hs)])])
		], 40, Ns));
	}
}), Ws = ["aria-busy"], Gs = { class: "tm-dialog__head" }, Ks = { class: "tm-dialog__kicker" }, qs = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, Js = { class: "tm-mono" }, Ys = { class: "tm-dialog__desc" }, Xs = { class: "tm-mono" }, Zs = ["disabled"], Qs = {
	key: 0,
	class: "tm-dialog__body"
}, $s = {
	key: 0,
	class: "tm-field"
}, ec = ["value", "disabled"], tc = { value: "" }, nc = ["value"], rc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ic = { class: "tm-banner__copy" }, ac = {
	key: 1,
	class: "tm-banner tm-banner--info",
	role: "status"
}, oc = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, sc = { class: "tm-banner__copy" }, cc = { class: "tm-field" }, lc = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, uc = { class: "tm-field__label" }, dc = { class: "tm-field__hint" }, fc = { class: "tm-preview-grid" }, pc = { class: "tm-preview-stat is-highlight" }, mc = { class: "tm-preview-stat" }, hc = { class: "tm-preview-stat" }, gc = { class: "tm-preview-stat" }, _c = { class: "tm-preview-stat" }, vc = { class: "tm-preview-stat" }, yc = { class: "tm-preview-stat" }, bc = { class: "tm-seat-meter__head" }, xc = { class: "tm-badge tm-badge--neutral" }, Sc = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, Cc = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, wc = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, Tc = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Ec = ["disabled"], Dc = ["disabled"], Oc = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, kc = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ac = { class: "tm-banner__copy" }, jc = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, Mc = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, Nc = {
	key: 4,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, Pc = { class: "tm-banner__copy" }, Fc = {
	key: 5,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ic = { class: "tm-banner__copy" }, Lc = {
	key: 1,
	class: "tm-dialog__body"
}, Rc = { class: "tm-preview-grid" }, zc = { class: "tm-preview-stat" }, Bc = { class: "tm-preview-stat is-highlight" }, Vc = { class: "tm-preview-stat" }, Hc = { class: "tm-preview-stat" }, Uc = { class: "tm-preview-stat" }, Wc = ["disabled"], Gc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Kc = { class: "tm-banner__copy" }, qc = ["aria-busy"], Jc = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Yc = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Xc = { class: "tm-cell-primary" }, Zc = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Qc = { class: "tm-cell-sub" }, $c = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, el = ["onClick"], tl = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, nl = ["disabled"], rl = { class: "tm-field__hint tm-tabular" }, il = ["disabled"], al = { class: "tm-dialog__foot" }, ol = { class: "tm-dialog__foot-right" }, sl = ["disabled"], cl = ["disabled"], ll = { class: "tm-field__hint" }, ul = { class: "tm-dialog__foot-right" }, dl = /* @__PURE__ */ n({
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
		let n = e, i = t, c = D();
		ne(c, () => n.open && n.visible, () => n.visible);
		let l = D("preview"), u = D([]), d = D(!1), p = D(""), m = D(""), _ = D(null), y = D(null), w = D(!1), E = D(""), A = D(""), j = D(!1), M = D(""), N = D(!1), P = D(""), F = D(""), I = D(null), R = D(null), z = D(!1), B = D(""), V = null, H = null, U = null, re = null, W = 0, G = S(() => n.open && n.visible), ie = S(() => !n.initialTeam), ae = S(() => _.value?.id || m.value || n.target?.targetTeamId || ""), K = S(() => y.value?.counts.eligible_count ?? 0), q = S(() => N.value || j.value || w.value || !_.value || !y.value ? !1 : y.value.capacity.can_submit && K.value > 0), J = S(() => {
			let e = y.value?.capacity;
			return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
		}), oe = S(() => {
			let e = y.value?.capacity;
			if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
			let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
			return Math.min(Math.max(0, 100 - J.value), Math.max(0, t));
		}), Y = S(() => {
			let e = y.value?.capacity;
			return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
		}), X = S(() => {
			let e = y.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
			return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
		}), ce = S(() => {
			let e = y.value?.capacity;
			return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
		}), Z = S(() => R.value?.page ?? 1), Q = S(() => Math.max(1, Math.ceil((R.value?.total ?? I.value?.counts.unique_count ?? 0) / (R.value?.page_size ?? 20))));
		function le(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function ue() {
			V && (V.abort(), V = null, d.value = !1), H && (H.abort(), H = null, w.value = !1), U && (U.abort(), U = null, z.value = !1), re && (re.abort(), re = null, j.value = !1);
		}
		function de() {
			W++, ue(), l.value = "preview", u.value = [], d.value = !1, p.value = "", m.value = "", _.value = null, y.value = null, w.value = !1, E.value = "", A.value = "", j.value = !1, M.value = "", N.value = !1, P.value = "", F.value = "", I.value = null, R.value = null, z.value = !1, B.value = "";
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
		async function $(e) {
			let t = fe();
			if (!G.value || !e || !t) return;
			H && H.abort();
			let r = new AbortController();
			H = r, w.value = !0, E.value = "";
			try {
				let i = await n.api.previewJoin(e, t, r.signal);
				if (r.signal.aborted || !G.value) return;
				y.value = i;
			} catch (e) {
				if (le(e) || r.signal.aborted) return;
				y.value = null, E.value = e instanceof L || e instanceof Error ? e.message : "生成加入预览失败";
			} finally {
				H === r && (H = null, w.value = !1);
			}
		}
		async function pe(e) {
			if (!e) return;
			m.value = e;
			let t = u.value.find((t) => t.id === e);
			if (t) {
				_.value = t, await $(e);
				return;
			}
			V && V.abort();
			let r = new AbortController();
			V = r, d.value = !0, p.value = "";
			try {
				let t = await n.api.detail(e, r.signal);
				if (r.signal.aborted || !G.value) return;
				_.value = t.team, await $(t.team.id);
			} catch (e) {
				if (le(e) || r.signal.aborted) return;
				p.value = e instanceof L || e instanceof Error ? e.message : "获取目标 Team 信息失败";
			} finally {
				V === r && (V = null, d.value = !1);
			}
		}
		async function me() {
			if (!G.value) return;
			V && V.abort();
			let e = new AbortController();
			V = e, d.value = !0, p.value = "";
			try {
				let t = await n.api.list({
					page: 1,
					page_size: 50,
					include_facets: "0"
				}, e.signal);
				if (e.signal.aborted || !G.value) return;
				u.value = t.items, t.items.length === 1 && (m.value = t.items[0].id, _.value = t.items[0], await $(t.items[0].id));
			} catch (t) {
				if (le(t) || e.signal.aborted) return;
				p.value = t instanceof L || t instanceof Error ? t.message : "加载可选 Team 列表失败";
			} finally {
				V === e && (V = null, d.value = !1);
			}
		}
		async function he() {
			de(), G.value && n.target && (n.initialTeam ? (_.value = n.initialTeam, m.value = n.initialTeam.id, await $(n.initialTeam.id)) : n.target.targetTeamId ? await pe(n.target.targetTeamId) : await me());
		}
		function ge(e) {
			if (j.value || N.value) return;
			let t = e.target.value;
			y.value = null, E.value = "", P.value = "", F.value = "", t ? pe(t) : (m.value = "", _.value = null);
		}
		async function _e() {
			if (!G.value || !_.value || j.value) return;
			M.value = "";
			let e = A.value.trim();
			if (!/^[1-9]\d*$/.test(e)) {
				M.value = "请输入大于 0 的正整数作为本地计划人数上限";
				return;
			}
			let t = Number(e);
			if (!Number.isSafeInteger(t) || t <= 0) {
				M.value = "本地计划人数上限数值超出有效范围";
				return;
			}
			let r = _.value.id, a = _.value.revision, o = W, s = new AbortController();
			re = s;
			let c = () => !s.signal.aborted && o === W && G.value && _.value?.id === r && m.value === r;
			j.value = !0;
			try {
				let e = await n.api.updateTeam(r, {
					expected_revision: a,
					planned_member_limit: t
				}, s.signal);
				if (!c()) return;
				if (e.team.id !== r) throw Error("保存响应的工作区与当前目标不一致，请刷新后重试");
				_.value = e.team;
				let o = u.value.findIndex((t) => t.id === e.team.id);
				o >= 0 && u.value.splice(o, 1, e.team), i("teamUpdated", e.team), i("notify", "本地计划人数上限已更新，正在重新核算席位"), await $(r);
			} catch (e) {
				if (le(e) || !c()) return;
				M.value = e instanceof L || e instanceof Error ? e.message : "设置本地计划人数上限失败";
			} finally {
				re === s && (re = null, j.value = !1);
			}
		}
		async function ve() {
			if (!q.value || !_.value || !y.value) return;
			let e = fe();
			if (!e) return;
			let t = _.value.id, r = W;
			N.value = !0, P.value = "", F.value = "";
			try {
				let a = await n.api.submitJoin(t, e);
				if (i("submitted", a, t), r !== W) return;
				I.value = a, l.value = "receipt", i("notify", "批量加入请求已持久受理，逐项结果见回执。实际入组结果可在邀请列表或任务中心追踪。"), await ye(1);
			} catch (e) {
				if (r !== W) return;
				if (e instanceof L) {
					if (e.status === 409 && (e.code === "team_revision_conflict" || e.code === "revision_conflict")) {
						F.value = "工作区状态已变更，已自动重新核算最新席位与名单，请二次确认后提交。", await pe(t);
						return;
					}
					if (e.status === 409 && e.code === "team_limit_required") {
						F.value = "需要先配置本地计划人数上限，已重新加载席位核算。", await $(t);
						return;
					}
					P.value = e.message || se(e.code);
				} else P.value = e instanceof Error ? e.message : "发起加入请求失败";
			} finally {
				r === W && (N.value = !1);
			}
		}
		async function ye(e) {
			if (!G.value || !I.value || z.value || e < 1 || R.value && e > Q.value) return;
			let t = I.value.team_id, r = I.value.id;
			U && U.abort();
			let i = new AbortController();
			U = i, z.value = !0, B.value = "";
			try {
				let a = await n.api.getJoinRequest(t, r, {
					page: e,
					page_size: R.value?.page_size ?? 20
				}, i.signal);
				if (i.signal.aborted || !G.value || I.value?.id !== r) return;
				I.value = a.request, R.value = a;
			} catch (e) {
				if (le(e) || i.signal.aborted) return;
				B.value = e instanceof Error ? e.message : "加载回执明细失败";
			} finally {
				U === i && (U = null, z.value = !1);
			}
		}
		mr({
			visible: () => G.value && l.value === "receipt",
			shouldPoll: () => !!(I.value && [
				"preparing",
				"queued",
				"running",
				"waiting"
			].includes(I.value.status)),
			onPoll: () => ye(Z.value)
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
			N.value || j.value || (ue(), i("close"));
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
			n.open ? (de(), n.visible && he()) : (W++, ue(), N.value = !1);
		}, { immediate: !0 }), a(() => n.visible, (e) => {
			e ? n.open && (l.value === "receipt" && I.value || (_.value ? y.value || $(_.value.id) : he())) : ue();
		}), ee(() => {
			W++, ue();
		}), (t, n) => (r(), O("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": N.value || j.value || w.value || z.value,
			onCancel: b(Se, ["prevent"]),
			onClick: Te
		}, [
			v("div", Gs, [v("div", null, [
				v("p", Ks, C(l.value === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				v("h3", qs, [k(C(l.value === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), l.value === "receipt" && I.value ? (r(), O(h, { key: 0 }, [v("span", Js, "#" + C(I.value.id), 1), v("span", {
					class: g(["tm-badge", `tm-badge--${x(we)(I.value.status)}`]),
					role: "status"
				}, C(xe(I.value.status)), 3)], 64)) : f("", !0)]),
				v("p", Ys, [_.value ? (r(), O(h, { key: 0 }, [
					n[7] ||= k(" 目标工作区：", -1),
					v("strong", null, C(_.value.display_name || _.value.name || _.value.workspace_id), 1),
					n[8] ||= k(" （", -1),
					v("span", Xs, C(_.value.workspace_id), 1),
					n[9] ||= k("） ", -1)
				], 64)) : (r(), O(h, { key: 1 }, [k(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: N.value || j.value,
				onClick: Se
			}, " × ", 8, Zs)]),
			l.value === "preview" ? (r(), O("div", Qs, [
				ie.value ? (r(), O("div", $s, [
					n[10] ||= v("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
					v("select", {
						value: m.value,
						disabled: d.value || N.value || j.value,
						"aria-label": "选择目标 Team",
						onChange: ge
					}, [v("option", tc, C(d.value ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (r(!0), O(h, null, s(u.value, (e) => (r(), O("option", {
						key: e.id,
						value: e.id
					}, C(e.display_name || e.name || e.workspace_id) + "（" + C(e.workspace_id) + " · 成员 " + C(x(ke)(e.confirmed_member_count, "待同步")) + "） ", 9, nc))), 128))], 40, ec),
					p.value ? (r(), O("div", rc, [v("div", ic, C(p.value), 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: n[0] ||= (t) => e.target?.targetTeamId ? pe(e.target.targetTeamId) : me()
					}, " 重试 ")])) : f("", !0)
				])) : f("", !0),
				w.value ? (r(), O("div", ac, [...n[11] ||= [v("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : f("", !0),
				E.value ? (r(), O("div", oc, [v("div", sc, C(E.value), 1), ae.value ? (r(), O("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[1] ||= (e) => $(ae.value)
				}, " 重新核算 ")) : f("", !0)])) : f("", !0),
				y.value ? (r(), O(h, { key: 3 }, [
					v("section", cc, [v("div", lc, [v("span", uc, " 本次选定名单拆解（去重共 " + C(y.value.counts.unique_count) + " 个） ", 1), v("span", dc, " 最近同步：" + C(y.value.team_last_synced_at ? e.formatDateTime(y.value.team_last_synced_at) : "尚未同步"), 1)]), v("div", fc, [
						v("div", pc, [n[12] ||= v("span", null, "新加入目标", -1), v("strong", null, C(y.value.counts.new_count), 1)]),
						v("div", mc, [n[13] ||= v("span", null, "已有邀请直接续接", -1), v("strong", null, C(y.value.counts.resume_invite_count), 1)]),
						v("div", hc, [n[14] ||= v("span", null, "已是成员跳过", -1), v("strong", null, C(y.value.counts.already_member_count), 1)]),
						v("div", gc, [n[15] ||= v("span", null, "同 Team 执行可复用", -1), v("strong", null, C(y.value.counts.same_team_active_count), 1)]),
						v("div", _c, [n[16] ||= v("span", null, "已属其他Team跳过", -1), v("strong", null, C(y.value.counts.another_team_count), 1)]),
						v("div", vc, [n[17] ||= v("span", null, "缺认证材料跳过", -1), v("strong", null, C(y.value.counts.missing_auth_count), 1)]),
						v("div", yc, [n[18] ||= v("span", null, "账号不可用或身份变化", -1), v("strong", null, C(y.value.counts.unavailable_count), 1)])
					])]),
					v("section", { class: g(["tm-seat-meter", ce.value]) }, [
						v("div", bc, [n[19] ||= v("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), v("span", xc, " 依据：" + C(x(Oe)(y.value.capacity.basis)), 1)]),
						v("div", Sc, [v("div", {
							class: "tm-seat-meter__fill",
							style: T({ width: `${J.value}%` })
						}, null, 4), v("div", {
							class: "tm-seat-meter__fill--added",
							style: T({ width: `${oe.value}%` })
						}, null, 4)]),
						v("div", Cc, [v("span", null, [
							n[20] ||= k(" 已购席位：", -1),
							v("strong", null, C(x(ke)(y.value.capacity.purchased_seats, "未返回", " 席")), 1),
							n[21] ||= k(" · 本地计划上限：", -1),
							v("strong", null, C(y.value.capacity.planned_member_limit !== null && y.value.capacity.planned_member_limit !== void 0 ? `${y.value.capacity.planned_member_limit} 人` : "未设置"), 1)
						]), v("span", null, [
							n[22] ||= k(" 当前占用：", -1),
							v("strong", null, C(x(ke)(y.value.capacity.occupied_count, "待同步", " 席")), 1),
							n[23] ||= k(" · 本次新增占席：", -1),
							v("strong", null, C(x(ke)(y.value.capacity.additional_required, "待同步", " 席")), 1),
							n[24] ||= k(" · 提交后剩余：", -1),
							v("strong", null, C(x(ke)(Y.value, "待同步", " 席")), 1)
						])])
					], 2),
					y.value.capacity.blocking_reason_code === "team_limit_required" ? (r(), O("div", wc, [
						n[25] ||= v("div", { class: "tm-banner__copy" }, [v("strong", null, "需先设置本地计划人数上限："), v("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
						v("div", Tc, [o(v("input", {
							"onUpdate:modelValue": n[2] ||= (e) => A.value = e,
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
							disabled: j.value
						}, null, 8, Ec), [[te, A.value]]), v("button", {
							type: "button",
							class: "tm-btn tm-btn--primary tm-btn--sm",
							disabled: j.value,
							onClick: _e
						}, C(j.value ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, Dc)]),
						M.value ? (r(), O("span", Oc, C(M.value), 1)) : f("", !0)
					])) : !y.value.capacity.can_submit && y.value.capacity.blocking_reason_code ? (r(), O("div", kc, [v("div", Ac, C(x(se)(y.value.capacity.blocking_reason_code)), 1)])) : f("", !0),
					X.value ? (r(), O("div", jc, [...n[26] ||= [v("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : f("", !0),
					y.value.requires_sync ? (r(), O("div", Mc, [...n[27] ||= [v("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : f("", !0)
				], 64)) : f("", !0),
				F.value ? (r(), O("div", Nc, [v("div", Pc, C(F.value), 1)])) : f("", !0),
				P.value ? (r(), O("div", Fc, [v("div", Ic, C(P.value), 1)])) : f("", !0)
			])) : I.value ? (r(), O("div", Lc, [
				v("div", Rc, [
					v("div", zc, [n[28] ||= v("span", null, "待处理", -1), v("strong", null, C(I.value.counts.pending_count), 1)]),
					v("div", Bc, [n[29] ||= v("span", null, "已受理（含复用）", -1), v("strong", null, C(I.value.counts.accepted_count), 1)]),
					v("div", Vc, [n[30] ||= v("span", null, "复用进行中", -1), v("strong", null, C(I.value.counts.reused_count), 1)]),
					v("div", Hc, [n[31] ||= v("span", null, "跳过", -1), v("strong", null, C(I.value.counts.skipped_count), 1)]),
					v("div", Uc, [n[32] ||= v("span", null, "受理失败", -1), v("strong", null, C(I.value.counts.failed_count), 1)])
				]),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: z.value,
					onClick: n[3] ||= (e) => ye(Z.value)
				}, C(z.value ? "正在刷新回执…" : "刷新回执"), 9, Wc),
				B.value ? (r(), O("div", Gc, [v("div", Kc, C(B.value), 1)])) : f("", !0),
				v("div", {
					class: "tm-candidate-list",
					style: { "max-height": "280px" },
					"aria-busy": z.value
				}, [R.value?.items.length ? f("", !0) : (r(), O("div", Jc, " 当前页暂无明细条目。 ")), (r(!0), O(h, null, s(R.value?.items ?? [], (e) => (r(), O("div", {
					key: e.ordinal,
					class: "tm-candidate-row"
				}, [v("div", Yc, [v("div", Xc, [n[33] ||= v("span", null, "目标账号", -1), v("span", Zc, C(e.account_id ? `#${e.account_id}` : `目标 ${e.ordinal + 1}`), 1)]), v("div", Qc, C(e.message || (e.reason_code ? x(se)(e.reason_code) : "等待后台处理")), 1)]), v("div", $c, [v("span", { class: g(["tm-badge", `tm-badge--${be(e.acceptance_status).tone}`]) }, C(be(e.acceptance_status).label), 3), e.task_id ? (r(), O("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: (t) => i("openTask", e.task_id, e.run_id)
				}, " 查看任务 ", 8, el)) : f("", !0)])]))), 128))], 8, qc),
				Q.value > 1 ? (r(), O("div", tl, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Z.value <= 1 || z.value,
						onClick: n[4] ||= (e) => ye(Z.value - 1)
					}, " 上一页 ", 8, nl),
					v("span", rl, " 第 " + C(Z.value) + " / " + C(Q.value) + " 页（共 " + C(R.value?.total ?? I.value.counts.unique_count) + " 条） ", 1),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Z.value >= Q.value || z.value,
						onClick: n[5] ||= (e) => ye(Z.value + 1)
					}, " 下一页 ", 8, il)
				])) : f("", !0)
			])) : f("", !0),
			v("div", al, [l.value === "preview" ? (r(), O(h, { key: 0 }, [n[34] ||= v("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), v("div", ol, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: N.value || j.value,
				onClick: Se
			}, " 取消 ", 8, sl), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !q.value,
				onClick: ve
			}, C(N.value ? "正在受理…" : "确认发起加入"), 9, cl)])], 64)) : (r(), O(h, { key: 1 }, [v("span", ll, " 共请求 " + C(I.value?.counts.requested_count ?? 0) + " 个目标账号 ", 1), v("div", ul, [ae.value ? (r(), O("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: n[6] ||= (e) => i("openTeamDetail", ae.value)
			}, " 进入 Team 邀请列表追踪 ")) : f("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: Se
			}, " 完成并关闭 ")])], 64))])
		], 40, Ws));
	}
});
// src/features/teams/useTeamsList.ts
function fl(t, n) {
	let r = e({
		page: 1,
		page_size: 20,
		q: "",
		role: "",
		last_sync_status: ""
	}), i = D(""), o = D(!1), s = D(""), l = D([]), u = D(0), d = D({}), f = D(/* @__PURE__ */ new Set()), p, m = null, h = 0, g = S(() => l.value.length > 0 && l.value.every((e) => f.value.has(e.id))), _ = S(() => !g.value && l.value.some((e) => f.value.has(e.id)));
	function v(e) {
		let t = new Set(f.value);
		for (let n of l.value) e ? t.add(n.id) : t.delete(n.id);
		f.value = t;
	}
	function y(e, t) {
		let n = new Set(f.value);
		t ? n.add(e) : n.delete(e), f.value = n;
	}
	function b() {
		f.value = /* @__PURE__ */ new Set();
	}
	let x = S(() => {
		let e = [];
		return r.q && e.push({
			key: "q",
			label: `关键词：${r.q}`,
			removeLabel: "清除关键词筛选"
		}), r.role && e.push({
			key: "role",
			label: `母号角色：${Q(r.role)}`,
			removeLabel: "清除母号角色筛选"
		}), r.last_sync_status && e.push({
			key: "last_sync_status",
			label: `同步状态：${de(r.last_sync_status)}`,
			removeLabel: "清除同步状态筛选"
		}), e;
	}), C = S(() => x.value.length > 0);
	function w(e) {
		e === "q" ? (clearTimeout(p), i.value = "", r.q = "") : e === "role" ? r.role = "" : e === "last_sync_status" && (r.last_sync_status = ""), r.page = 1, j();
	}
	function te() {
		clearTimeout(p), i.value = "", r.q = "", r.role = "", r.last_sync_status = "", r.page = 1, j();
	}
	function T() {
		clearTimeout(p), i.value = "", r.q !== "" && (r.q = "", r.page = 1, j());
	}
	function E(e) {
		r.role = e, r.page = 1, n.closeFilters(), j();
	}
	function O(e) {
		r.last_sync_status = e, r.page = 1, n.closeFilters(), j();
	}
	function k(e) {
		n.closeMenu(), r.page = e, j();
	}
	function A(e) {
		n.closeMenu(), r.page_size = e, r.page = 1, j();
	}
	async function j(e = {}) {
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
	function M() {
		r.q = i.value.trim(), r.page = 1, j();
	}
	function N(e) {
		f.value = new Set([...f.value].filter((t) => t !== e)), l.value = l.value.filter((t) => t.id !== e), u.value = Math.max(0, u.value - 1);
	}
	async function P() {
		await j();
		let e = Math.max(1, Math.ceil(u.value / r.page_size));
		r.page > e && (r.page = e, await j());
	}
	return mr({
		visible: () => t.visible,
		shouldPoll: () => l.value.some(Le),
		onPoll: () => j({
			silent: !0,
			includeFacets: 0
		}),
		intervalMs: 3e3
	}), a(i, (e) => {
		clearTimeout(p);
		let t = e.trim();
		t !== r.q && (p = setTimeout(() => {
			r.q = t, r.page = 1, j();
		}, 250));
	}), c(() => {
		j();
	}), a(() => t.visible, (e) => {
		e ? j() : (n.onHidden(), m?.abort(), m = null, h += 1, o.value = !1);
	}), ee(() => {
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
		activeFilterChips: x,
		isFiltered: C,
		toggleSelectAllPage: v,
		toggleSelectRow: y,
		clearSelection: b,
		removeFilter: w,
		clearAllFilters: te,
		clearSearch: T,
		applyRoleFilter: E,
		applySyncStatusFilter: O,
		handlePageChange: k,
		handleSizeChange: A,
		fetchList: j,
		submitSearch: M,
		removeDeleted: N,
		refreshAfterDelete: P
	};
}
// src/features/teams/useTeamsListActions.ts
function pl(e, t) {
	let n = D(!1), r = D(/* @__PURE__ */ new Set());
	async function i(n) {
		if (r.value.has(n.id)) return;
		let i = new Set(r.value);
		i.add(n.id), r.value = i;
		try {
			let r = await e.api.syncTeam(n.id);
			e.callbacks.notify(r.reused ? `工作区「${X(n)}」已有进行中的同步任务` : `已启动工作区「${X(n)}」同步`), await t.fetchList({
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
var ml = {
	scope: "col",
	class: "ui-col-check"
}, hl = [
	"checked",
	"indeterminate",
	"disabled"
], gl = { scope: "col" }, _l = { scope: "col" }, vl = { class: "list-filter-options" }, yl = { class: "list-filter-option" }, bl = ["checked"], xl = [
	"value",
	"checked",
	"onChange"
], Sl = { key: 0 }, Cl = { class: "list-filter-actions" }, wl = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, Tl = {
	scope: "col",
	title: "远端待接受的邀请数"
}, El = { scope: "col" }, Dl = { scope: "col" }, Ol = { scope: "col" }, kl = { class: "list-filter-options" }, Al = { class: "list-filter-option" }, jl = ["checked"], Ml = [
	"value",
	"checked",
	"onChange"
], Nl = { key: 0 }, Pl = { class: "list-filter-actions" }, Fl = /* @__PURE__ */ n({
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
		return (t, n) => (r(), O("thead", null, [v("tr", null, [
			v("th", ml, [v("input", {
				type: "checkbox",
				"aria-label": "全选当前页工作区",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.empty,
				onChange: n[0] ||= (e) => a("select-page", e.target.checked)
			}, null, 40, hl)]),
			v("th", gl, [n[23] ||= k(" 工作区 ", -1), u(H, {
				label: "工作区",
				onStart: n[1] ||= (e) => a("resize", 1, e),
				onNudge: n[2] ||= (e) => a("nudge", 1, e)
			})]),
			v("th", _l, [u(U, {
				label: "管理母号",
				active: !!e.query.role,
				summary: e.query.role ? x(Q)(e.query.role) : "",
				open: e.visible && e.openFilter === "role",
				"onUpdate:open": n[6] ||= (e) => a("filter", e ? "role" : null)
			}, {
				default: i(() => [v("fieldset", vl, [
					n[25] ||= v("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
					v("label", yl, [v("input", {
						type: "radio",
						name: "team-role",
						value: "",
						checked: !e.query.role,
						onChange: n[3] ||= (e) => a("role", "")
					}, null, 40, bl), n[24] ||= v("span", null, "全部角色", -1)]),
					(r(), O(h, null, s(o, (t) => v("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						v("input", {
							type: "radio",
							name: "team-role",
							value: t.value,
							checked: e.query.role === t.value,
							onChange: (e) => a("role", t.value)
						}, null, 40, xl),
						v("span", null, C(t.label), 1),
						l("role", t.value) === null ? f("", !0) : (r(), O("small", Sl, C(l("role", t.value)), 1))
					])), 64))
				]), v("div", Cl, [v("button", {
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
			]), u(H, {
				label: "管理母号",
				onStart: n[7] ||= (e) => a("resize", 2, e),
				onNudge: n[8] ||= (e) => a("nudge", 2, e)
			})]),
			v("th", wl, [n[26] ||= k(" 已确认 ", -1), u(H, {
				label: "已确认成员",
				onStart: n[9] ||= (e) => a("resize", 3, e),
				onNudge: n[10] ||= (e) => a("nudge", 3, e)
			})]),
			v("th", Tl, [n[27] ||= k(" 待接受 ", -1), u(H, {
				label: "待接受邀请",
				onStart: n[11] ||= (e) => a("resize", 4, e),
				onNudge: n[12] ||= (e) => a("nudge", 4, e)
			})]),
			v("th", El, [n[28] ||= k(" 处理中 ", -1), u(H, {
				label: "处理中",
				onStart: n[13] ||= (e) => a("resize", 5, e),
				onNudge: n[14] ||= (e) => a("nudge", 5, e)
			})]),
			v("th", Dl, [n[29] ||= k(" 席位 / 上限 ", -1), u(H, {
				label: "席位 / 上限",
				onStart: n[15] ||= (e) => a("resize", 6, e),
				onNudge: n[16] ||= (e) => a("nudge", 6, e)
			})]),
			v("th", Ol, [u(U, {
				label: "最近同步",
				active: !!e.query.last_sync_status,
				summary: e.query.last_sync_status ? x(de)(e.query.last_sync_status) : "",
				open: e.visible && e.openFilter === "last_sync_status",
				"onUpdate:open": n[20] ||= (e) => a("filter", e ? "last_sync_status" : null)
			}, {
				default: i(() => [v("fieldset", kl, [
					n[31] ||= v("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
					v("label", Al, [v("input", {
						type: "radio",
						name: "team-sync",
						value: "",
						checked: !e.query.last_sync_status,
						onChange: n[17] ||= (e) => a("sync-status", "")
					}, null, 40, jl), n[30] ||= v("span", null, "全部同步状态", -1)]),
					(r(), O(h, null, s(c, (t) => v("label", {
						key: t.value,
						class: "list-filter-option"
					}, [
						v("input", {
							type: "radio",
							name: "team-sync",
							value: t.value,
							checked: e.query.last_sync_status === t.value,
							onChange: (e) => a("sync-status", t.value)
						}, null, 40, Ml),
						v("span", null, C(t.label), 1),
						l("last_sync_status", t.value) === null ? f("", !0) : (r(), O("small", Nl, C(l("last_sync_status", t.value)), 1))
					])), 64))
				]), v("div", Pl, [v("button", {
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
			]), u(H, {
				label: "最近同步",
				onStart: n[21] ||= (e) => a("resize", 7, e),
				onNudge: n[22] ||= (e) => a("nudge", 7, e)
			})]),
			n[32] ||= v("th", { scope: "col" }, "操作", -1)
		])]));
	}
}), Il = { class: "ui-col-check" }, Ll = ["aria-label", "checked"], Rl = { "data-label": "工作区" }, zl = { class: "tm-workspace-identity" }, Bl = { class: "tm-workspace-copy" }, Vl = { class: "tm-workspace-title-row" }, Hl = ["title"], Ul = { class: "tm-workspace-sub" }, Wl = ["title"], Gl = { class: "tm-workspace-sub" }, Kl = ["aria-label"], ql = { "data-label": "管理母号" }, Jl = { class: "tm-cell-stack" }, Yl = { class: "tm-cell-primary" }, Xl = ["title"], Zl = { key: 1 }, Ql = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, $l = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, eu = { "data-label": "已确认成员" }, tu = { class: "tm-metric-cell" }, nu = { "data-label": "待接受邀请" }, ru = { class: "tm-metric-cell" }, iu = { "data-label": "处理中" }, au = { class: "tm-metric-cell" }, ou = { "data-label": "席位 / 上限" }, su = { class: "tm-cell-stack" }, cu = { class: "tm-cell-primary" }, lu = { class: "tm-cell-sub" }, uu = { "data-label": "最近同步" }, du = { class: "tm-cell-stack" }, fu = { class: "tm-cell-primary" }, pu = {
	key: 0,
	class: "tm-badge__dot"
}, mu = { class: "tm-cell-sub tm-tabular" }, hu = { "data-label": "操作" }, gu = { class: "tm-row-actions" }, _u = ["disabled"], vu = ["data-team-more"], yu = /* @__PURE__ */ n({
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
		return (t, o) => (r(), O("tr", { class: g({ "is-selected": e.selected }) }, [
			v("td", Il, [v("input", {
				type: "checkbox",
				"aria-label": `选择工作区 ${x(X)(e.team)}`,
				checked: e.selected,
				onChange: o[0] ||= (t) => n("select", e.team.id, t.target.checked)
			}, null, 40, Ll)]),
			v("td", Rl, [v("div", zl, [v("div", {
				class: "tm-workspace-avatar",
				style: T({ "--tm-hue": String(x(Fe)(e.team.workspace_id)) }),
				"aria-hidden": "true"
			}, C(x(Ie)(x(X)(e.team))), 5), v("div", Bl, [
				v("div", Vl, [v("button", {
					type: "button",
					class: "tm-workspace-name-btn",
					title: x(X)(e.team),
					onClick: o[1] ||= (t) => n("open-detail", e.team.id, "members")
				}, C(x(X)(e.team)), 9, Hl)]),
				v("div", Ul, [v("span", {
					class: "tm-mono",
					title: e.team.workspace_id
				}, C(e.team.workspace_id), 9, Wl)]),
				v("div", Gl, [v("span", { class: g(["tm-badge", a(x(pe)(e.team.availability?.status))]) }, C(x($)(e.team.availability?.status)), 3)]),
				e.team.last_sync_status === "failed" || x(me)(e.team) ? (r(), O("div", {
					key: 0,
					class: g(["tm-cell-sub tm-availability-reason", { "is-danger": e.team.last_sync_status === "failed" }])
				}, C(e.team.last_sync_status === "failed" ? x(he)(e.team) : x(me)(e.team)), 3)) : f("", !0),
				e.team.latest_sync_task?.task_id ? (r(), O("button", {
					key: 1,
					type: "button",
					class: "tm-link-btn tm-tabular",
					"aria-label": `查看最近同步任务 #${e.team.latest_sync_task.task_id}`,
					onClick: o[2] ||= (t) => n("task", e.team.latest_sync_task.task_id, e.team.latest_sync_task.run_id)
				}, " 同步任务 #" + C(e.team.latest_sync_task.task_id), 9, Kl)) : f("", !0)
			])])]),
			v("td", ql, [v("div", Jl, [v("div", Yl, [e.team.manager_account.id ? (r(), O("button", {
				key: 0,
				type: "button",
				class: "tm-link-btn",
				title: e.team.manager_account.email || void 0,
				onClick: o[3] ||= (t) => n("account", e.team.manager_account.id)
			}, C(e.team.manager_account.email || `#${e.team.manager_account.id}`), 9, Xl)) : (r(), O("span", Zl, C(e.team.manager_account.email || "—"), 1))]), v("div", Ql, [v("span", { class: g(["tm-badge", a(x(le)(e.team.role))]) }, C(x(Q)(e.team.role)), 3), e.team.manager_account.archived ? (r(), O("span", $l, "已归档")) : f("", !0)])])]),
			v("td", eu, [v("div", tu, [v("span", { class: g(["tm-metric-val", { "is-null": e.team.confirmed_member_count === null }]) }, C(x(ke)(e.team.confirmed_member_count, "待同步")), 3)])]),
			v("td", nu, [v("div", ru, [v("span", { class: g(["tm-metric-val", { "is-null": e.team.pending_invite_count === null }]) }, C(x(ke)(e.team.pending_invite_count, "待同步")), 3)])]),
			v("td", iu, [v("div", au, [v("span", { class: g(["tm-metric-val", { "is-processing": (e.team.processing_count ?? 0) > 0 }]) }, C(x(ke)(e.team.processing_count, "—")), 3)])]),
			v("td", ou, [v("div", su, [v("div", cu, [v("span", null, C(x(Ae)(e.team).primary), 1)]), v("div", lu, [v("span", { class: g(["tm-badge", a(x(Ae)(e.team).tone)]) }, C(x(Ae)(e.team).secondary), 3)])])]),
			v("td", uu, [v("div", du, [v("div", fu, [v("span", { class: g(["tm-badge", a(x(fe)(e.team.last_sync_status))]) }, [e.team.last_sync_status === "queued" || e.team.last_sync_status === "running" ? (r(), O("span", pu)) : f("", !0), k(" " + C(x(de)(e.team.last_sync_status)), 1)], 2)]), v("div", mu, C(e.team.last_synced_at ? e.formatDateTime(e.team.last_synced_at) : "暂无成功快照"), 1)])]),
			v("td", hu, [v("div", gu, [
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
				}, C(e.syncing ? "同步中" : "同步"), 9, _u),
				u(x(K), {
					open: e.visible && e.openActionId === e.team.id,
					modal: !1,
					"onUpdate:open": o[12] ||= (t) => n("menu", t ? e.team.id : null)
				}, {
					default: i(() => [u(x(oe), { "as-child": "" }, {
						default: i(() => [v("button", {
							type: "button",
							class: "tm-inline-menu-trigger",
							"data-team-more": e.team.id,
							"aria-label": "更多操作"
						}, "···", 8, vu)]),
						_: 1
					}), u(x(q), null, {
						default: i(() => [u(x(J), {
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
}), bu = ["aria-busy"], xu = /* @__PURE__ */ n({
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
		let n = t, { widths: a, total: o, resize: c, resizeWithKeyboard: l } = V({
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
		return (t, d) => (r(), O("div", {
			class: "ui-table-wrap ui-table-scroll",
			tabindex: "0",
			"aria-label": "Team 工作区表格，可横向滚动",
			"aria-busy": e.loading,
			onScroll: d[18] ||= (e) => n("close-menu")
		}, [v("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards",
			style: T({ "--ui-table-width": `${x(o)}px` })
		}, [
			d[19] ||= v("caption", { class: "ui-sr-only" }, "已绑定的 ChatGPT Team 工作区列表", -1),
			v("colgroup", null, [(r(!0), O(h, null, s(x(a), (e, t) => (r(), O("col", {
				key: t,
				style: T({ width: `${e}px` })
			}, null, 4))), 128))]),
			u(Fl, {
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
				onResize: x(c),
				onNudge: x(l)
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
			v("tbody", null, [(r(!0), O(h, null, s(e.items, (t) => (r(), _(yu, {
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
			]))), 128)), e.items.length ? f("", !0) : (r(), _(ae, {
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
				default: i(() => [!e.loading && !e.error && !e.isFiltered ? (r(), O("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--primary",
					onClick: d[15] ||= (e) => n("open-bind")
				}, " 绑定已有 Team ")) : !e.loading && !e.error && e.isFiltered ? (r(), O("button", {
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
		], 4)], 40, bu));
	}
}), Su = ["aria-busy"], Cu = { class: "tm-dialog__head" }, wu = ["disabled"], Tu = {
	key: 0,
	class: "tm-cell-stack"
}, Eu = { class: "tm-field__hint tm-mono" }, Du = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ou = { class: "tm-banner__copy" }, ku = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Au = { class: "tm-dialog__foot-right" }, ju = ["disabled"], Mu = ["disabled"], Nu = /* @__PURE__ */ n({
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
		let n = e, i = t, o = D(), s = S(() => n.open && n.visible);
		ne(o, () => s.value, () => n.visible);
		let c = D(!1), l = D(""), u = D(!1), d = 0, p = null;
		function m() {
			d += 1, p?.abort(), p = null, c.value = !1, l.value = "", u.value = !1;
		}
		a([
			() => n.open,
			() => n.team?.id,
			() => n.visible
		], m, { flush: "sync" }), ee(m);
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
		return (t, n) => (r(), O("dialog", {
			ref_key: "dialogRef",
			ref: o,
			class: "tm-dialog",
			"aria-labelledby": "teamDeleteTitle",
			"aria-describedby": "teamDeleteScope",
			"aria-busy": c.value,
			onCancel: b(h, ["prevent"]),
			onClick: _
		}, [v("div", Cu, [n[0] ||= v("div", null, [v("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), v("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: c.value,
			onClick: h
		}, "×", 8, wu)]), v("form", {
			class: "tm-dialog__body",
			onSubmit: b(g, ["prevent"])
		}, [
			e.team ? (r(), O("div", Tu, [v("strong", null, C(x(X)(e.team)), 1), v("span", Eu, C(e.team.workspace_id), 1)])) : f("", !0),
			n[2] ||= v("div", { class: "tm-banner tm-banner--warning" }, [v("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, "将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。")], -1),
			l.value ? (r(), O("div", Du, [v("div", Ou, C(l.value), 1)])) : f("", !0),
			v("div", ku, [n[1] ||= v("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), v("div", Au, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: c.value,
				onClick: h
			}, C(u.value ? "关闭并刷新" : "取消"), 9, ju), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: c.value || !e.team || u.value
			}, C(c.value ? "删除中…" : "确认删除"), 9, Mu)])])
		], 32)], 40, Su));
	}
}), Pu = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, Fu = { class: "ui-list-count" }, Iu = { key: 0 }, Lu = { class: "tm-search-box" }, Ru = ["disabled"], zu = ["disabled"], Bu = {
	key: 0,
	class: "ui-list-bulkbar"
}, Vu = { class: "ui-list-bulkbar__count" }, Hu = /* @__PURE__ */ n({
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
		let s = e, l = a, p = D(null), h = D(null), g = D(null), _ = D(null), y = null;
		function S() {
			h.value = null;
		}
		function w(e) {
			e.target instanceof Element && e.target.closest(".tm-list-menu__panel") || S();
		}
		c(() => {
			window.addEventListener("scroll", w, !0), window.addEventListener("resize", S);
		});
		let T = fl(s, {
			closeMenu: S,
			closeFilters: () => {
				p.value = null;
			},
			onResult: (e) => {
				h.value && !e.some((e) => e.id === h.value) && S();
			},
			onHidden: () => {
				S(), g.value = null;
			}
		}), { query: E, searchDraft: A, loading: j, error: M, items: N, total: P, facets: F, selectedIds: I, pageSelected: L, pageIndeterminate: ne, activeFilterChips: R, isFiltered: z, toggleSelectAllPage: B, toggleSelectRow: V, clearSelection: H, removeFilter: U, clearAllFilters: G, clearSearch: ae, applyRoleFilter: K, applySyncStatusFilter: q, handlePageChange: J, handleSizeChange: oe, fetchList: Y, submitSearch: se } = T, { bulkSyncing: ce, syncingIds: Z, handleSyncOne: Q, handleBulkSync: le } = pl(s, T);
		function ue(e) {
			S(), s.callbacks.openTasksForTeam(e.id, X(e));
		}
		function de(e) {
			S(), l("open-edit", e);
		}
		function fe(e) {
			S(), l("open-change-manager", e);
		}
		function $(e) {
			y = _.value?.querySelector(`[data-team-more="${e.id}"]`) ?? null, S(), g.value = { ...e };
		}
		function pe() {
			g.value = null, t(() => {
				s.visible && (y?.isConnected ? y : _.value?.querySelector(".ui-table-scroll"))?.focus(), y = null;
			});
		}
		async function me(e) {
			let t = g.value ? X(g.value) : e;
			T.removeDeleted(e), s.callbacks.notify(`已删除工作区「${t}」的本地管理记录`), await T.refreshAfterDelete();
		}
		return ee(() => {
			window.removeEventListener("scroll", w, !0), window.removeEventListener("resize", S);
		}), n({ refresh: (e) => Y({
			silent: e?.silent,
			includeFacets: +!e?.silent
		}) }), (t, n) => (r(), O("div", {
			ref_key: "listRootRef",
			ref: _,
			class: "tm-root"
		}, [v("section", Pu, [
			u(ie, { filtered: x(z) }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !x(I).size || x(ce),
						onClick: n[3] ||= (e) => void x(le)()
					}, C(x(ce) ? "同步提交中…" : "同步选中"), 9, Ru),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: x(j),
						onClick: n[4] ||= (e) => void x(Y)()
					}, C(x(j) ? "刷新中…" : "刷新"), 9, zu),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: n[5] ||= (e) => l("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: i(() => [
					v("span", Fu, [k(" 共 " + C(x(P).toLocaleString()) + " 个工作区 ", 1), x(I).size ? (r(), O("small", Iu, "已选 " + C(x(I).size) + " 项", 1)) : f("", !0)]),
					v("div", Lu, [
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
							"onUpdate:modelValue": n[0] ||= (e) => d(A) ? A.value = e : null,
							type: "search",
							"aria-label": "搜索工作区",
							placeholder: "搜索名称 / workspace_id / 母号邮箱",
							onKeydown: n[1] ||= m(b((...e) => x(se) && x(se)(...e), ["prevent"]), ["enter"])
						}, null, 544), [[te, x(A)]]),
						x(A) ? (r(), O("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: n[2] ||= (...e) => x(ae) && x(ae)(...e)
						}, " × ")) : f("", !0)
					]),
					u(re, {
						items: x(R),
						onRemove: x(U)
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			x(I).size ? (r(), O("div", Bu, [v("span", Vu, "已跨页选中 " + C(x(I).size) + " 个工作区", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: n[6] ||= (...e) => x(H) && x(H)(...e)
			}, " 清空选择 ")])) : f("", !0),
			u(xu, {
				items: x(N),
				query: x(E),
				facets: x(F),
				"selected-ids": x(I),
				"syncing-ids": x(Z),
				loading: x(j),
				error: x(M),
				"is-filtered": x(z),
				visible: e.visible,
				"open-filter": p.value,
				"open-action-id": h.value,
				"delete-open": !!g.value,
				"page-selected": x(L),
				"page-indeterminate": x(ne),
				"format-date-time": (t) => e.callbacks.formatDateTime(t),
				onSelectPage: x(B),
				onSelect: x(V),
				onRole: x(K),
				onSyncStatus: x(q),
				onFilter: n[7] ||= (e) => p.value = e,
				onCloseMenu: S,
				onRefresh: n[8] ||= (e) => void x(Y)(),
				onClearFilters: x(G),
				onOpenBind: n[9] ||= (e) => l("open-bind"),
				onOpenDetail: n[10] ||= (e, t) => l("open-detail", e, t),
				onOpenJoin: n[11] ||= (e) => l("open-join", e),
				onSync: n[12] ||= (e) => void x(Q)(e),
				onMenu: n[13] ||= (e) => h.value = e,
				onTasks: ue,
				onEdit: de,
				onChangeManager: fe,
				onDelete: $,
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
				page: x(E).page,
				size: x(E).page_size,
				total: x(P),
				busy: x(j),
				label: "Team 工作区列表分页",
				"onUpdate:page": x(J),
				"onUpdate:size": x(oe)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]), u(Nu, {
			api: e.api,
			team: g.value,
			open: !!g.value,
			visible: e.visible,
			onClose: pe,
			onDeleted: n[16] ||= (e) => void me(e),
			onConflict: n[17] ||= (e) => void x(Y)({ silent: !0 })
		}, null, 8, [
			"api",
			"team",
			"open",
			"visible"
		])], 512));
	}
}), Uu = { class: "tm-page-shell" }, Wu = /* @__PURE__ */ n({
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
				team_id: I(e.team_id, "Team ID"),
				section: e.section === "invitations" ? "invitations" : "members"
			} : {
				tab: "teams",
				view: "list"
			};
		}
		let s = a(i.initialNavigation), c = D(i.initialVisible), l = D(s.view), d = D(s.team_id ?? null), p = D(s.section ?? "members"), m = D({}), h = S(() => d.value && m.value[d.value] || ""), g = D(0), v = y(null), ee = D(null), b = D(null), x = D(!1), C = D("bind"), w = y(null), te = D(!1), T = y(null), k = D(!1), A = y(null), j = D(!1), M = y(null), N = y(null), P = D(!1), F = y(null);
		function L(e = d.value) {
			if (!e) return;
			let t = { ...m.value };
			delete t[e], m.value = t;
		}
		function ne() {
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
		function R(e, n = "push", r = {}) {
			let o = a(e), s = l.value === "list";
			(o.view !== "detail" || o.team_id !== F.value?.id) && (P.value = !1), o.view === "detail" && o.team_id ? (s && typeof window < "u" && (g.value = window.scrollY || 0), l.value = "detail", d.value = o.team_id, p.value = o.section ?? "members", typeof window < "u" && s && t(() => window.scrollTo({ top: 0 }))) : (l.value = "list", d.value = null, p.value = "members", m.value = {}, v.value = null, t(() => {
				typeof window < "u" && window.scrollTo({ top: g.value }), ee.value?.refresh({ silent: !0 });
			})), r.emit !== !1 && i.callbacks.onNavigation(ne(), n);
		}
		function z(e, t = "members") {
			L(e), R({
				view: "detail",
				team_id: e,
				section: t
			}, "push");
		}
		function B() {
			R({ view: "list" }, "push");
		}
		function V(e) {
			p.value !== e && (p.value = e, i.callbacks.onNavigation(ne(), "replace"));
		}
		function H() {
			C.value = "bind", w.value = null, x.value = !0;
		}
		function U(e) {
			C.value = "change_manager", w.value = e, x.value = !0;
		}
		function re(e) {
			T.value = e, te.value = !0;
		}
		function W(e) {
			A.value = e, k.value = !0;
		}
		function G(e) {
			F.value = e, P.value = !0;
		}
		function ie(e) {
			M.value = e.targetTeamId && v.value?.id === e.targetTeamId ? v.value : null, N.value = e, j.value = !0;
		}
		function ae(e) {
			let t = A.value;
			k.value = !1, t && (M.value = t, N.value = {
				mode: "explicit",
				accountIds: e.accountIds,
				expectedEmails: e.expectedEmails,
				targetTeamId: t.id
			}, j.value = !0);
		}
		function K(e) {
			x.value = !1, ee.value?.refresh({ silent: !0 }), R({
				view: "detail",
				team_id: e.id,
				section: "members"
			}, "push");
		}
		function q(e) {
			x.value = !1, oe(e);
		}
		function J(e) {
			x.value = !1, R({
				view: "detail",
				team_id: e,
				section: "members"
			}, "push");
		}
		function oe(e) {
			te.value = !1, T.value?.id === e.id && (T.value = e), v.value?.id === e.id && (v.value = e), M.value?.id === e.id && (M.value = e), A.value?.id === e.id && (A.value = e), F.value?.id === e.id && (F.value = e), l.value === "detail" && d.value === e.id && b.value?.updateTeamSnapshot(e), ee.value?.refresh({ silent: !0 });
		}
		function Y() {
			l.value === "detail" && d.value && b.value?.refresh({ silent: !0 }), ee.value?.refresh({ silent: !0 });
		}
		function se(e, t) {
			m.value = {
				...m.value,
				[t]: e.id
			}, l.value === "detail" && d.value === t && b.value?.refreshAll(), ee.value?.refresh({ silent: !0 });
		}
		function X(e, n) {
			l.value === "detail" && d.value === n && (P.value = !1, m.value = {
				...m.value,
				[n]: e.id
			}, R({
				view: "detail",
				team_id: n,
				section: "invitations"
			}, "replace"), t(() => b.value?.refreshAll()), ee.value?.refresh({ silent: !0 }));
		}
		function ce() {
			x.value = !1, te.value = !1, k.value = !1, j.value = !1, P.value = !1;
		}
		function Z(e) {
			c.value = e;
		}
		async function Q() {
			l.value === "detail" && d.value ? b.value?.refreshAll() : await ee.value?.refresh();
		}
		return n({
			setVisible: Z,
			navigate: R,
			navigationState: ne,
			openJoinFromAccounts: ie,
			openBindModal: H,
			closeDialogs: ce,
			refresh: Q
		}), (t, n) => (r(), O("div", Uu, [
			o(u(Hu, {
				ref_key: "listRef",
				ref: ee,
				api: e.api,
				visible: c.value && l.value === "list",
				callbacks: e.callbacks,
				onOpenDetail: z,
				onOpenBind: H,
				onOpenEdit: re,
				onOpenChangeManager: U,
				onOpenJoin: W
			}, null, 8, [
				"api",
				"visible",
				"callbacks"
			]), [[E, l.value === "list"]]),
			l.value === "detail" && d.value ? (r(), _(ds, {
				key: 0,
				ref_key: "detailRef",
				ref: b,
				api: e.api,
				"team-id": d.value,
				section: p.value,
				visible: c.value && l.value === "detail",
				callbacks: e.callbacks,
				"join-request-id": h.value,
				onBack: B,
				"onUpdate:section": V,
				onOpenEdit: re,
				onOpenChangeManager: U,
				onOpenJoin: W,
				onOpenExternalInvite: G,
				onTeamLoaded: n[0] ||= (e) => v.value = e,
				onClearJoinRequest: n[1] ||= (e) => L()
			}, null, 8, [
				"api",
				"team-id",
				"section",
				"visible",
				"callbacks",
				"join-request-id"
			])) : f("", !0),
			u(tn, {
				open: x.value,
				api: e.api,
				mode: C.value,
				team: w.value,
				visible: c.value,
				onClose: n[2] ||= (e) => x.value = !1,
				onBound: K,
				onManagerUpdated: q,
				onOpenExistingTeam: J,
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"mode",
				"team",
				"visible",
				"onNotify"
			]),
			u(Ms, {
				open: te.value,
				api: e.api,
				team: T.value,
				visible: c.value,
				onClose: n[3] ||= (e) => te.value = !1,
				onUpdated: oe,
				onConflict: Y,
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onNotify"
			]),
			u(fr, {
				open: k.value,
				api: e.api,
				team: A.value,
				visible: c.value,
				onClose: n[4] ||= (e) => k.value = !1,
				onConfirmCandidates: ae,
				onOpenAdvancedInAccounts: n[5] ||= (t) => {
					k.value = !1, e.callbacks.openAccountsCandidateMode(t);
				},
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onNotify"
			]),
			u(dl, {
				open: j.value,
				api: e.api,
				"initial-team": M.value,
				target: N.value,
				visible: c.value,
				"format-date-time": e.callbacks.formatDateTime,
				onClose: n[6] ||= (e) => j.value = !1,
				onSubmitted: se,
				onOpenTask: n[7] ||= (t, n) => e.callbacks.openTask(t, n),
				onOpenTeamDetail: n[8] ||= (e) => {
					j.value = !1, R({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: oe,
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
			u(Us, {
				open: P.value,
				api: e.api,
				team: F.value,
				visible: c.value,
				onClose: n[9] ||= (e) => P.value = !1,
				onSubmitted: X,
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
function Gu(e, t) {
	let n = t.api ?? P(), r = w(Wu, {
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
export { Gu as mountTeams };
