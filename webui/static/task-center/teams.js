import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, Q as l, S as u, _ as d, a as f, c as p, ct as m, d as h, ft as g, g as _, h as v, j as ee, l as y, m as b, n as x, o as te, pt as S, rt as C, s as w, tt as T, ut as E, v as D, x as O, y as k } from "./_plugin-vue_export-helper-Di6Ipbtt.js";
import { a as A, c as j, i as M, n as N, o as P, s as F, t as I } from "./teams-BNl7iKm1.js";
import { t as L } from "./useNativeDialog-3ggJgljj.js";
import { t as R } from "./errorLabels-BB7SFA-7.js";
import { n as z } from "./tasks-DASuZ-am.js";
import { i as B } from "./taskIds-BlchWwUp.js";
import { n as ne, t as V } from "./ColumnResizer-DyQYHpdY.js";
import { r as H, t as U } from "./ListFilterSummary-DZ46yAOW.js";
import { t as re } from "./ListPagination-CsTmungi.js";
import { t as W } from "./ListResult-DlNYDfF1.js";
import { t as ie } from "./ListToolbar-Bu74qPgN.js";
import { t as ae } from "./TableState-Cu7jYcl_.js";
import { i as oe, n as G, r as K, t as q } from "./PopoverTrigger-1TvoLytg.js";
// src/features/teams/statusLabels.ts
var se = Object.freeze({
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
function J(e, t) {
	let n = String(e || t?.code || "").trim();
	return se[n] || (n ? R({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function Y(e) {
	return e.display_name || e.name || e.workspace_id;
}
function X(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var ce = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function Z(e) {
	return ce[e] || "待核验";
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
	return t?.message?.trim() || (t?.reason_code ? J(t.reason_code) : "");
}
function ge(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? J(t.code) : "") || he(e) || "同步任务未返回失败原因，请查看最近同步任务";
}
var Q = Object.freeze({
	joined: "已加入",
	left: "已退出",
	unconfirmed: "待确认"
});
function _e(e) {
	return Q[e || "unconfirmed"] || "待确认";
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
	let t = X(e);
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
function $(e) {
	return e.invite_only === !0 || e.account === null;
}
function Me(e) {
	let t = e.latest_execution;
	return {
		primary: ($(e) ? {
			queued: "排队发送邀请",
			running: "正在发送邀请",
			waiting: "等待发送邀请"
		}[t.status] : void 0) || Ce(t.status),
		secondary: [Ee(t.stage), t.waiting_reason_code ? J(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: we(t.status)
	};
}
function Ne(e) {
	let t = e.latest_execution, n = t.error_info;
	return n ? {
		label: J(n.code, n),
		secondary: n.code,
		detail: n.message,
		tone: "danger"
	} : t.waiting_reason_code ? {
		label: J(t.waiting_reason_code),
		secondary: "等待处理",
		detail: "",
		tone: "warning"
	} : e.membership_state === "joined" ? {
		label: "已确认入组",
		secondary: "",
		detail: "",
		tone: "success"
	} : Se.has(t.status) ? {
		label: $(e) ? "正在发送邀请" : "正在处理加入",
		secondary: "",
		detail: "",
		tone: "active"
	} : $(e) && e.invitation_state === "pending" ? {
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
function Pe(e) {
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
function Fe(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function Ie(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/TeamBindModal.vue?vue&type=script&setup=true&lang.ts
var Le = ["aria-busy"], Re = { class: "tm-dialog__head" }, ze = { class: "tm-dialog__kicker" }, Be = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, Ve = { class: "tm-dialog__desc" }, He = { class: "tm-mono" }, Ue = ["disabled"], We = { class: "tm-dialog__body" }, Ge = { class: "tm-field" }, Ke = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, qe = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, Je = ["disabled", "onKeydown"], Ye = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Xe = { class: "tm-banner__copy" }, Ze = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, Qe = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, $e = { class: "tm-banner__copy" }, et = ["aria-busy"], tt = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, nt = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, rt = ["onClick"], it = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, at = [
	"checked",
	"aria-label",
	"onChange"
], ot = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, st = { class: "tm-cell-primary" }, ct = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, lt = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, ut = { class: "tm-badge tm-badge--neutral" }, dt = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, ft = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, pt = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, mt = ["disabled", "onClick"], ht = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, gt = { class: "tm-field__hint" }, _t = ["disabled"], vt = {
	key: 0,
	class: "tm-field"
}, yt = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, bt = { class: "tm-probe-step__dot" }, xt = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, St = { class: "tm-banner__copy" }, Ct = ["disabled"], wt = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Tt = ["disabled"], Et = {
	key: 2,
	class: "tm-field"
}, Dt = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, Ot = { class: "tm-field__hint" }, kt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, At = {
	key: 1,
	class: "tm-workspace-list"
}, jt = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], Mt = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, Nt = [
	"checked",
	"disabled",
	"onChange"
], Pt = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Ft = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, It = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Lt = { class: "tm-plan-tag" }, Rt = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, zt = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, Bt = {
	key: 3,
	class: "tm-field"
}, Vt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Ht = { class: "tm-form-grid" }, Ut = { class: "tm-field" }, Wt = ["placeholder", "disabled"], Gt = { class: "tm-field" }, Kt = ["disabled"], qt = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Jt = { class: "tm-banner__copy" }, Yt = { class: "tm-dialog__foot" }, Xt = { class: "tm-field__hint" }, Zt = { class: "tm-dialog__foot-right" }, Qt = ["disabled"], $t = ["disabled"], en = /* @__PURE__ */ n({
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
		], i = e, c = t, l = T();
		L(l, () => i.open && i.visible, () => i.visible);
		let u = T(""), f = T(!1), g = T(""), _ = T([]), x = T(null), C = T({}), w = T(!1), k = T(""), j = T(null), M = T(!1), N = T(""), R = T(""), z = T(Date.now()), B = T(""), ne = T(""), V = T(""), H = T(!1), U = T(null), re = T(!1), W = null, ie = null, ae = null, oe = !1, G = null, K = null, q = null, se = 0, Y = b(() => i.open && i.visible), X = b(() => i.mode === "change_manager"), ce = b(() => _.value.find((e) => e.id === x.value) ?? null), ue = b(() => M.value || j.value?.status === "queued" || j.value?.status === "running"), de = b(() => {
			if (re.value) return !0;
			if (!j.value || !j.value.expires_at) return !1;
			let e = Date.parse(j.value.expires_at);
			return Number.isFinite(e) && e <= z.value;
		}), fe = b(() => j.value?.workspaces.find((e) => e.workspace_id === R.value) ?? null), pe = b(() => {
			let e = j.value;
			if (!e) return -1;
			if (e.status === "success" || e.stage === "complete") return n.length;
			let t = n.findIndex((t) => t.key === e.stage);
			return t >= 0 ? t : e.status === "queued" ? 0 : 1;
		}), me = b(() => {
			if (H.value || ue.value || de.value || !j.value || j.value.status !== "success" || j.value.manager_account.id !== x.value) return !1;
			let e = fe.value;
			return !(!e || !je(e) || X.value && !i.team);
		});
		function he() {
			G !== null && (window.clearTimeout(G), G = null), K !== null && (window.clearInterval(K), K = null), q !== null && (window.clearTimeout(q), q = null);
		}
		function ge() {
			G !== null && (window.clearTimeout(G), G = null), ie &&= (ie.abort(), null), M.value = !1;
		}
		function Q() {
			q !== null && (window.clearTimeout(q), q = null), W &&= (W.abort(), null);
		}
		function _e() {
			ae?.abort(), ae = null, w.value = !1;
		}
		function ve() {
			Q(), ge(), _e(), he(), u.value = "", f.value = !1, g.value = "", _.value = [], C.value = {}, oe = !1, k.value = "", x.value = null, j.value = null, N.value = "", R.value = "", B.value = "", ne.value = "", V.value = "", U.value = null, re.value = !1, z.value = Date.now();
		}
		function ye(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		async function be() {
			if (!Y.value || oe || ae) return;
			let e = new AbortController(), t = se;
			ae = e, w.value = !0, k.value = "";
			let n = () => t === se && ae === e && Y.value && !e.signal.aborted;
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
				C.value = a, oe = !0;
			} catch (e) {
				if (!n()) return;
				k.value = e instanceof Error ? e.message : "读取本地关联失败";
			} finally {
				n() && (ae = null, w.value = !1);
			}
		}
		function xe(e) {
			if (!Array.isArray(e)) return [];
			let t = [];
			for (let n of e) {
				if (!n || typeof n != "object") continue;
				let e = n, r = A(e.team_id);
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
			if (!Y.value) return;
			Q();
			let e = new AbortController();
			W = e, f.value = !0, g.value = "";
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
				let a = i ? P(i) : null;
				if (!r.ok || !a || a.ok === !1 || !Array.isArray(a.items)) {
					let e = a && typeof a.error == "string" && a.error || a && typeof a.message == "string" && a.message || `加载本地账号失败（HTTP ${r.status}）`;
					throw Error(e);
				}
				let o = [];
				for (let e of a.items) {
					if (!e || typeof e != "object") continue;
					let t = e, n = A(t.id);
					n && o.push({
						id: n,
						email: String(t.email || `账号 #${n}`),
						archived: !!t.archived,
						account_status: String(t.account_status || "未知状态"),
						team_memberships: xe(t.team_memberships)
					});
				}
				_.value = o, !x.value && o.length === 1 && !Te(o[0]) && (x.value = o[0].id);
			} catch (t) {
				if (ye(t) || e.signal.aborted || W !== e) return;
				g.value = t instanceof Error ? t.message : "加载账号列表失败";
			} finally {
				W === e && (W = null, f.value = !1);
			}
		}
		function Ce() {
			q !== null && window.clearTimeout(q), q = window.setTimeout(() => {
				q = null, Se();
			}, 260);
		}
		function we() {
			u.value = "", Se();
		}
		function Te(e) {
			return X.value && i.team?.manager_account.id === e.id;
		}
		function Ee(e) {
			ue.value || H.value || (x.value !== e && (ge(), K !== null && (window.clearInterval(K), K = null), j.value = null, N.value = "", R.value = "", re.value = !1), x.value = e, V.value = "", U.value = null);
		}
		function De(e) {
			let t = e.workspaces || [];
			if (X.value) {
				let e = t.find((e) => je(e));
				R.value = e?.workspace_id ?? "";
				return;
			}
			if (e.suggested_workspace_id && t.some((t) => t.workspace_id === e.suggested_workspace_id && je(t))) {
				R.value = e.suggested_workspace_id;
				return;
			}
			let n = t.filter(je);
			R.value = n.length === 1 ? n[0].workspace_id : "";
		}
		function Oe() {
			K === null && (K = window.setInterval(() => {
				z.value = Date.now();
			}, 5e3));
		}
		async function ke(e, t) {
			if (Y.value && !t.signal.aborted) try {
				let n = await i.api.getBindingProbe(e, t.signal);
				if (t.signal.aborted || !Y.value) return;
				if (j.value = n, z.value = Date.now(), n.status === "queued" || n.status === "running") {
					G = window.setTimeout(() => {
						G = null, ke(e, t);
					}, 1500);
					return;
				}
				M.value = !1, n.status === "success" ? (De(n), Oe()) : (n.status === "failed" || n.status === "interrupted" || n.status === "cancelled") && (N.value = n.error_info?.message || J(n.error_info?.code) || "工作区核验失败");
			} catch (e) {
				if (ye(e) || t.signal.aborted) return;
				M.value = !1, N.value = e instanceof I || e instanceof Error ? e.message : "轮询探测状态失败";
			}
		}
		async function Ae(e) {
			let t = e ?? x.value;
			if (!t || H.value) return;
			x.value = t, ge();
			let n = new AbortController();
			ie = n, M.value = !0, N.value = "", V.value = "", U.value = null, re.value = !1, R.value = "", j.value = null;
			try {
				let e = await i.api.createBindingProbe({
					manager_account_id: F(t, "管理母号 ID"),
					...X.value && i.team ? { target_workspace_id: i.team.workspace_id } : {}
				}, n.signal);
				if (n.signal.aborted || !Y.value) return;
				await ke(e.probe_id, n);
			} catch (e) {
				if (ye(e) || n.signal.aborted) return;
				M.value = !1, N.value = e instanceof I || e instanceof Error ? e.message : "发起绑定探测失败";
			}
		}
		function je(e) {
			return e.workspace_type === "team" && e.can_manage === !0 && (!X.value || e.workspace_id === i.team?.workspace_id);
		}
		function $(e) {
			!je(e) || H.value || de.value || (R.value = e.workspace_id, V.value = "", U.value = null);
		}
		function Me(e) {
			return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
		}
		function Ne(e) {
			return e.workspace_type === "team" ? e.can_manage === !0 ? X.value && e.workspace_id !== i.team?.workspace_id ? "更换母号仅核验当前工作区" : "当前工作区不可选" : "母号管理权限尚未确认" : "尚未确认是 Team 工作区";
		}
		function Pe(e) {
			let t = pe.value;
			return j.value?.status === "success" || e < t ? { "is-done": !0 } : e === t && ue.value ? { "is-current": !0 } : {};
		}
		function Fe() {
			let e = ne.value.trim();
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
			if (!Y.value || !me.value || !j.value || !fe.value) return;
			let e = se, t = () => e === se && i.open, n = j.value, r = fe.value, a = i.team;
			if (V.value = "", U.value = null, !X.value) {
				let e = B.value.trim();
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
					if (e instanceof I) {
						if (e.code === "team_probe_expired" || e.code === "probe_expired") {
							re.value = !0, V.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						if (e.code === "team_already_bound") {
							let t = A(e.details.existing_team_id);
							U.value = t, V.value = e.message || "该工作区已在本地绑定，可直接打开已有 Team";
							return;
						}
						V.value = e.message || J(e.code);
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
					if (e instanceof I) {
						if (e.code === "team_probe_expired" || e.code === "probe_expired") {
							re.value = !0, V.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						V.value = e.message || J(e.code);
					} else V.value = e instanceof Error ? e.message : "更换管理母号失败";
				} finally {
					t() && (H.value = !1);
				}
			}
		}
		function en() {
			H.value || (Q(), ge(), _e(), c("close"));
		}
		function tn(e) {
			let t = l.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && en();
		}
		return a([
			() => i.open,
			() => i.mode,
			() => i.team?.id,
			() => i.team?.workspace_id
		], () => {
			++se, H.value = !1, ve(), Y.value && (Se(), be());
		}, {
			immediate: !0,
			flush: "sync"
		}), a(Y, (e) => {
			if (!e) Q(), ge(), _e(), he();
			else if (W || Se(), be(), j.value?.status === "queued" || j.value?.status === "running") {
				let e = new AbortController();
				ie = e, M.value = !0, ke(j.value.id, e);
			} else j.value?.status === "success" && (z.value = Date.now(), Oe());
		}, { flush: "sync" }), ee(() => {
			++se, Q(), ge(), _e(), he();
		}), (t, i) => (r(), D("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": H.value || ue.value,
			onCancel: y(en, ["prevent"]),
			onClick: tn
		}, [
			v("div", Re, [v("div", null, [
				v("p", ze, S(X.value ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				v("h3", Be, S(X.value ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				v("p", Ve, [X.value && e.team ? (r(), D(h, { key: 0 }, [
					i[7] ||= O(" 目标工作区：", -1),
					v("strong", null, S(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					i[8] ||= O(" （", -1),
					v("span", He, S(e.team.workspace_id), 1),
					i[9] ||= O("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (r(), D(h, { key: 1 }, [O(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: H.value,
				onClick: en
			}, " × ", 8, Ue)]),
			v("div", We, [
				v("section", Ge, [
					v("div", Ke, [i[11] ||= v("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), v("div", qe, [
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
							onInput: Ce,
							onKeydown: p(y(Se, ["prevent"]), ["enter"])
						}, null, 40, Je), [[te, u.value]]),
						u.value ? (r(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: we
						}, " × ")) : d("", !0)
					])]),
					g.value ? (r(), D("div", Ye, [v("div", Xe, S(g.value), 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: Se
					}, "重试")])) : d("", !0),
					w.value ? (r(), D("div", Ze, " 正在读取本地管理母号关联… ")) : d("", !0),
					k.value ? (r(), D("div", Qe, [v("div", $e, "读取本地管理母号关联失败：" + S(k.value) + "，暂未取得完整关联。", 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: be
					}, "重试关联读取")])) : d("", !0),
					v("div", {
						class: "tm-candidate-list",
						style: { "max-height": "210px" },
						"aria-busy": f.value
					}, [f.value && !_.value.length ? (r(), D("div", tt, " 正在搜索本地账号… ")) : _.value.length ? d("", !0) : (r(), D("div", nt, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (r(!0), D(h, null, s(_.value, (e) => (r(), D("div", {
						key: e.id,
						class: E(["tm-candidate-row", { "is-selected": x.value === e.id }]),
						style: { cursor: "pointer" },
						onClick: (t) => Ee(e.id)
					}, [v("div", it, [v("input", {
						type: "radio",
						name: "tm_bind_manager_account",
						checked: x.value === e.id,
						"aria-label": `选择母号 ${e.email}`,
						onChange: (t) => Ee(e.id)
					}, null, 40, at), v("div", ot, [
						v("div", st, [
							v("span", null, S(e.email), 1),
							v("span", ct, "#" + S(e.id), 1),
							e.archived ? (r(), D("span", lt, "已归档")) : d("", !0),
							v("span", ut, S(e.account_status), 1),
							Te(e) ? (r(), D("span", dt, "当前母号")) : d("", !0)
						]),
						C.value[e.id]?.length ? (r(), D("div", ft, [i[12] ||= v("span", null, "本地管理母号：", -1), (r(!0), D(h, null, s(C.value[e.id], (e) => (r(), D("span", {
							key: e.id,
							class: "acc-team-pill"
						}, S(e.display_name || e.name || e.workspace_id), 1))), 128))])) : d("", !0),
						e.team_memberships.length ? (r(), D("div", pt, [i[13] ||= v("span", null, "已关联 Team：", -1), (r(!0), D(h, null, s(e.team_memberships, (e) => (r(), D("span", {
							key: `${e.team_id}:${e.workspace_id}`,
							class: "acc-team-pill"
						}, S(e.display_name || e.name || `Team #${e.team_id}`) + " · " + S(m(Z)(e.role)), 1))), 128))])) : d("", !0)
					])]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: ue.value || H.value,
						onClick: y((t) => Ae(e.id), ["stop"])
					}, S(ue.value && x.value === e.id ? "探测中…" : "探测并核验工作区"), 9, mt)], 10, rt))), 128))], 8, et),
					ce.value ? (r(), D("div", ht, [v("span", gt, [
						i[14] ||= O(" 已选账号：", -1),
						v("strong", null, S(ce.value.email), 1),
						O("（#" + S(ce.value.id) + "） ", 1)
					]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary tm-btn--sm",
						disabled: ue.value || H.value,
						onClick: i[1] ||= (e) => Ae()
					}, S(ue.value ? "正在探测工作区…" : "探测并核验工作区"), 9, _t)])) : d("", !0)
				]),
				j.value || M.value || N.value ? (r(), D("section", vt, [
					i[15] ||= v("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
					v("div", yt, [(r(), D(h, null, s(n, (e, t) => v("div", {
						key: e.key,
						class: E(["tm-probe-step", Pe(t)])
					}, [v("span", bt, S(Pe(t)["is-done"] ? "✓" : t + 1), 1), v("span", null, S(e.label), 1)], 2)), 64))]),
					N.value ? (r(), D("div", xt, [v("div", St, [v("span", null, S(N.value), 1)]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: !x.value || ue.value || H.value,
						onClick: i[2] ||= (e) => Ae()
					}, " 重新探测 ", 8, Ct)])) : d("", !0)
				])) : d("", !0),
				j.value && j.value.status === "success" && de.value ? (r(), D("div", wt, [i[16] ||= v("div", { class: "tm-banner__copy" }, [v("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: !x.value || ue.value || H.value,
					onClick: i[3] ||= (e) => Ae()
				}, " 重新探测 ", 8, Tt)])) : d("", !0),
				j.value && j.value.status === "success" ? (r(), D("section", Et, [v("div", Dt, [i[17] ||= v("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), v("span", Ot, " 核验账号：" + S(j.value.manager_account.email || `#${j.value.manager_account.id}`), 1)]), j.value.workspaces.length ? (r(), D("div", At, [(r(!0), D(h, null, s(j.value.workspaces, (e) => (r(), D("div", {
					key: e.workspace_id,
					class: E(["tm-workspace-option", {
						"is-selected": R.value === e.workspace_id,
						"is-disabled": !je(e) || de.value
					}]),
					role: "radio",
					"aria-checked": R.value === e.workspace_id,
					"aria-disabled": !je(e) || de.value,
					onClick: (t) => $(e)
				}, [v("div", Mt, [v("input", {
					type: "radio",
					name: "tm_probe_workspace",
					checked: R.value === e.workspace_id,
					disabled: !je(e) || de.value || H.value,
					style: { "margin-top": "3px" },
					onChange: (t) => $(e)
				}, null, 40, Nt), v("div", Pt, [
					v("div", Ft, [
						v("span", null, S(e.name || e.workspace_id), 1),
						v("span", It, S(e.workspace_id), 1),
						v("span", Lt, S(e.workspace_type === "team" ? "Team" : e.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
						v("span", { class: E(["tm-badge", `tm-badge--${m(le)(e.role)}`]) }, S(m(Z)(e.role)), 3),
						v("span", { class: E(["tm-badge", e.can_manage === !0 ? "tm-badge--success" : e.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, S(e.can_manage === !0 ? "可管理" : e.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
					]),
					v("div", Rt, [v("span", null, S(Me(e.purchased_seats)), 1)]),
					je(e) ? d("", !0) : (r(), D("div", zt, " 不可选原因：" + S(Ne(e)), 1))
				])])], 10, jt))), 128))])) : (r(), D("div", kt, [...i[18] ||= [v("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : d("", !0),
				!X.value && j.value && j.value.status === "success" && fe.value ? (r(), D("section", Bt, [
					i[24] ||= v("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
					fe.value.purchased_seats === null ? (r(), D("div", Vt, [...i[19] ||= [v("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : d("", !0),
					v("div", Ht, [v("label", Ut, [
						i[20] ||= v("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
						o(v("input", {
							"onUpdate:modelValue": i[4] ||= (e) => B.value = e,
							type: "text",
							maxlength: "120",
							placeholder: fe.value.name || "留空则使用远端工作区名称",
							disabled: H.value
						}, null, 8, Wt), [[te, B.value]]),
						i[21] ||= v("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
					]), v("label", Gt, [
						i[22] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
						o(v("input", {
							"onUpdate:modelValue": i[5] ||= (e) => ne.value = e,
							type: "text",
							inputmode: "numeric",
							placeholder: "正整数（含母号），留空不设上限",
							disabled: H.value
						}, null, 8, Kt), [[te, ne.value]]),
						i[23] ||= v("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
					])])
				])) : d("", !0),
				V.value ? (r(), D("div", qt, [v("div", Jt, S(V.value), 1), U.value ? (r(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: i[6] ||= (e) => c("openExistingTeam", U.value)
				}, " 打开已绑定 Team ")) : d("", !0)])) : d("", !0)
			]),
			v("div", Yt, [v("span", Xt, [X.value ? (r(), D(h, { key: 0 }, [O(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (r(), D(h, { key: 1 }, [O(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), v("div", Zt, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: H.value,
				onClick: en
			}, " 取消 ", 8, Qt), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !me.value,
				onClick: Ie
			}, S(H.value ? "提交中…" : X.value ? "确认更换母号" : "确认绑定工作区"), 9, $t)])])
		], 40, Le));
	}
}), tn = ["aria-busy"], nn = { class: "tm-dialog__head" }, rn = { class: "tm-dialog__desc" }, an = { class: "tm-mono" }, on = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, sn = ["disabled"], cn = { class: "tm-dialog__body" }, ln = { style: {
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
}, dn = ["onKeydown"], fn = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, pn = {
	key: 0,
	style: {
		padding: "12px 14px",
		border: "1px solid var(--ui-color-border)",
		"border-radius": "9px",
		background: "var(--ui-color-surface-subtle)",
		display: "grid",
		gap: "10px"
	}
}, mn = { class: "tm-field" }, hn = ["disabled"], gn = { style: {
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
}, Nn = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Pn = { class: "tm-banner__copy" }, Fn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, In = ["disabled"], Ln = { class: "tm-field__hint tm-tabular" }, Rn = ["aria-busy"], zn = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Bn = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Vn = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Hn = [
	"checked",
	"disabled",
	"onChange"
], Un = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, Wn = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Gn = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Kn = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, qn = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, Jn = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Yn = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, Xn = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, Zn = {
	key: 0,
	class: "tm-cell-sub"
}, Qn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, $n = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, er = {
	key: 2,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, tr = ["disabled"], nr = { class: "tm-field__hint tm-tabular" }, rr = ["disabled"], ir = { class: "tm-dialog__foot" }, ar = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, or = { class: "tm-tabular" }, sr = ["disabled"], cr = { class: "tm-dialog__foot-right" }, lr = ["disabled"], ur = 20, dr = /* @__PURE__ */ n({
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
		let i = t, c = n, l = T();
		L(l, () => i.open && i.visible, () => i.visible);
		let u = T(""), f = T(!0), m = T(!1), g = T(!1), _ = T(!1), x = T(!1), C = T(1), w = T(0), k = T(!1), A = T(""), j = T([]), M = T([]), N = e({}), P = T(!1), F = T(""), R = T(!1), z = T(""), B = T(null), ne = null, V = null, H = null, U = b(() => i.open && i.visible), re = b(() => new Set(M.value)), W = b(() => Math.max(1, Math.ceil(w.value / ur))), ie = b(() => j.value.filter((e) => !e.disabled)), ae = b(() => ie.value.length > 0 && ie.value.every((e) => re.value.has(e.account.id)));
		function oe(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function G() {
			H !== null && (window.clearTimeout(H), H = null), ne &&= (ne.abort(), null), V &&= (V.abort(), null), k.value = !1, R.value = !1;
		}
		function K() {
			M.value = [];
			for (let e of Object.keys(N)) delete N[e];
		}
		function q() {
			G(), u.value = "", f.value = !0, m.value = !1, g.value = !1, _.value = !1, x.value = !1, C.value = 1, w.value = 0, j.value = [], A.value = "", K(), P.value = !1, F.value = "", z.value = "", B.value = null;
		}
		function se() {
			return {
				page: C.value,
				page_size: ur,
				...u.value.trim() ? { q: u.value.trim() } : {},
				scope: f.value ? "unassigned" : "all",
				archived: x.value ? "all" : "0",
				...m.value ? { has_access_token: "true" } : {},
				...g.value ? { has_password: "true" } : {},
				..._.value ? { totp_enabled: "true" } : {}
			};
		}
		async function Y() {
			if (!U.value || !i.team) return;
			ne && ne.abort();
			let e = new AbortController();
			ne = e, k.value = !0, A.value = "";
			try {
				let t = await i.api.listCandidates(i.team.id, se(), e.signal);
				if (e.signal.aborted || !U.value) return;
				j.value = t.items, w.value = t.total;
			} catch (t) {
				if (oe(t) || e.signal.aborted) return;
				A.value = t instanceof I || t instanceof Error ? t.message : "加载候选账号失败";
			} finally {
				ne === e && (ne = null, k.value = !1);
			}
		}
		function X() {
			C.value = 1, Y();
		}
		function ce() {
			H !== null && window.clearTimeout(H), H = window.setTimeout(() => {
				H = null, X();
			}, 260);
		}
		function Z() {
			u.value = "", X();
		}
		function le(e, t) {
			re.value.has(e) || (M.value = [...M.value, e]), t && !Object.hasOwn(N, e) && (N[e] = t);
		}
		function ue(e) {
			re.value.has(e) && (M.value = M.value.filter((t) => t !== e)), delete N[e];
		}
		function de(e, t, n) {
			n && (re.value.has(e) ? ue(e) : le(e, t));
		}
		function fe() {
			if (ae.value) {
				let e = new Set(ie.value.map((e) => e.account.id));
				M.value = M.value.filter((t) => !e.has(t));
				for (let t of e) delete N[t];
			} else for (let e of ie.value) le(e.account.id, e.account.email);
		}
		function pe(e) {
			return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? J(e.reason_code) : me(e.category).label;
		}
		function me(e) {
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
		async function he() {
			if (!i.team || R.value) return;
			let e = F.value.split(/[\r\n,;，；\t ]+/).map((e) => e.trim()).filter(Boolean);
			if (!e.length) {
				z.value = "请先粘贴邮箱地址或本地账号 ID";
				return;
			}
			V && V.abort();
			let t = new AbortController();
			V = t, R.value = !0, z.value = "";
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
					reason: pe(t)
				}) : (le(t.account.id, t.account.email), r++);
				B.value = a.length || o.length || s.length ? {
					matchedIneligible: a,
					notFound: o,
					ambiguous: s
				} : null, r > 0 ? c("notify", `已解析并勾选 ${r} 个可选账号`) : B.value || c("notify", "没有可勾选的账号");
			} catch (e) {
				if (oe(e) || t.signal.aborted) return;
				z.value = e instanceof I || e instanceof Error ? e.message : "解析输入账号失败";
			} finally {
				V === t && (V = null, R.value = !1);
			}
		}
		function ge(e) {
			e < 1 || e > W.value || k.value || (C.value = e, Y());
		}
		function Q() {
			i.team && c("openAdvancedInAccounts", {
				team_id: i.team.id,
				effective_name: i.team.display_name || i.team.name || i.team.workspace_id
			});
		}
		function _e() {
			M.value.length && c("confirmCandidates", {
				accountIds: [...M.value],
				expectedEmails: { ...N }
			});
		}
		function ve() {
			G(), c("close");
		}
		function ye(e) {
			let t = l.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && ve();
		}
		return a(() => [U.value, i.team?.id], ([e]) => {
			e ? (q(), Y()) : G();
		}, { immediate: !0 }), ee(() => {
			G();
		}), (e, n) => (r(), D("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": k.value || R.value,
			onCancel: y(ve, ["prevent"]),
			onClick: ye
		}, [
			v("div", nn, [v("div", null, [
				n[13] ||= v("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				n[14] ||= v("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				v("p", rn, [t.team ? (r(), D(h, { key: 0 }, [
					n[10] ||= O(" 目标 Team：", -1),
					v("strong", null, S(t.team.display_name || t.team.name || t.team.workspace_id), 1),
					n[11] ||= O(" （", -1),
					v("span", an, S(t.team.workspace_id), 1),
					n[12] ||= O("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : d("", !0)])
			]), v("div", on, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !t.team,
				onClick: Q
			}, " 去账号页高级筛选选人 → ", 8, sn), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: ve
			}, " × ")])]),
			v("div", cn, [
				v("div", ln, [v("div", un, [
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
						onKeydown: p(y(X, ["prevent"]), ["enter"])
					}, null, 40, dn), [[te, u.value]]),
					u.value ? (r(), D("button", {
						key: 0,
						type: "button",
						class: "tm-search-box__clear",
						"aria-label": "清空搜索",
						onClick: Z
					}, " × ")) : d("", !0)
				]), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[1] ||= (e) => P.value = !P.value
				}, S(P.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]),
				v("div", fn, [
					v("button", {
						type: "button",
						class: E(["tm-pill-toggle", { "is-active": f.value }]),
						onClick: n[2] ||= (e) => {
							f.value = !f.value, X();
						}
					}, " 仅未归属任何 Team ", 2),
					v("button", {
						type: "button",
						class: E(["tm-pill-toggle", { "is-active": m.value }]),
						onClick: n[3] ||= (e) => {
							m.value = !m.value, X();
						}
					}, " 有 Token ", 2),
					v("button", {
						type: "button",
						class: E(["tm-pill-toggle", { "is-active": g.value }]),
						onClick: n[4] ||= (e) => {
							g.value = !g.value, X();
						}
					}, " 有密码 ", 2),
					v("button", {
						type: "button",
						class: E(["tm-pill-toggle", { "is-active": _.value }]),
						onClick: n[5] ||= (e) => {
							_.value = !_.value, X();
						}
					}, " 已启用 2FA ", 2),
					v("button", {
						type: "button",
						class: E(["tm-pill-toggle", { "is-active": x.value }]),
						onClick: n[6] ||= (e) => {
							x.value = !x.value, X();
						}
					}, " 包含归档账号 ", 2)
				]),
				P.value ? (r(), D("section", pn, [
					v("div", mn, [n[16] ||= v("div", { style: {
						display: "flex",
						"align-items": "center",
						"justify-content": "space-between",
						gap: "8px"
					} }, [v("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), v("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), o(v("textarea", {
						"onUpdate:modelValue": n[7] ||= (e) => F.value = e,
						rows: "3",
						placeholder: "例如：\nuser-a@example.com\n1024, 1025",
						disabled: R.value
					}, null, 8, hn), [[te, F.value]])]),
					v("div", gn, [z.value ? (r(), D("span", _n, S(z.value), 1)) : (r(), D("span", vn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), v("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: R.value,
						onClick: he
					}, S(R.value ? "解析中…" : "解析并勾选"), 9, yn)]),
					B.value ? (r(), D("div", bn, [
						v("div", xn, [
							B.value.matchedIneligible.length ? (r(), D("span", Sn, [
								n[17] ||= O(" 不可选跳过：", -1),
								v("strong", null, S(B.value.matchedIneligible.length), 1),
								n[18] ||= O(" 个 ", -1)
							])) : d("", !0),
							B.value.notFound.length ? (r(), D("span", Cn, [
								n[19] ||= O(" 未找到：", -1),
								v("strong", null, S(B.value.notFound.length), 1),
								n[20] ||= O(" 项 ", -1)
							])) : d("", !0),
							B.value.ambiguous.length ? (r(), D("span", wn, [
								n[21] ||= O(" 同名冲突：", -1),
								v("strong", null, S(B.value.ambiguous.length), 1),
								n[22] ||= O(" 项 ", -1)
							])) : d("", !0)
						]),
						B.value.matchedIneligible.length ? (r(), D("div", Tn, [n[23] ||= v("strong", null, "不可选明细：", -1), (r(!0), D(h, null, s(B.value.matchedIneligible, (e) => (r(), D("div", { key: `skip:${e.account_id}` }, S(e.email) + " (#" + S(e.account_id) + ") — " + S(e.reason), 1))), 128))])) : d("", !0),
						B.value.notFound.length ? (r(), D("div", En, " 未找到项：" + S(B.value.notFound.join("、")), 1)) : d("", !0),
						B.value.ambiguous.length ? (r(), D("div", Dn, [n[25] ||= v("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (r(!0), D(h, null, s(B.value.ambiguous, (e) => (r(), D("div", {
							key: e.input,
							style: {
								padding: "8px 10px",
								border: "1px solid var(--ui-color-border)",
								"border-radius": "7px",
								background: "var(--ui-color-surface)",
								display: "grid",
								gap: "5px"
							}
						}, [v("div", null, [n[24] ||= O("输入项：", -1), v("span", On, S(e.input), 1)]), (r(!0), D(h, null, s(e.candidates, (e) => (r(), D("label", {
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
								onChange: (t) => de(e.account.id, e.account.email, !e.disabled)
							}, null, 40, kn),
							v("span", null, S(e.account.email), 1),
							v("span", An, "#" + S(e.account.id), 1),
							e.account.archived ? (r(), D("span", jn, "已归档")) : d("", !0),
							v("span", { class: E(["tm-badge", `tm-badge--${me(e.category).tone}`]) }, S(me(e.category).label), 3),
							e.disabled && e.reason_code ? (r(), D("span", Mn, S(pe(e)), 1)) : d("", !0)
						]))), 128))]))), 128))])) : d("", !0)
					])) : d("", !0)
				])) : d("", !0),
				A.value ? (r(), D("div", Nn, [v("div", Pn, S(A.value), 1), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: Y
				}, "重试")])) : d("", !0),
				v("div", Fn, [v("button", {
					type: "button",
					class: "tm-link-btn",
					disabled: !ie.value.length,
					onClick: fe
				}, S(ae.value ? "取消勾选本页可选" : `全选本页可选 (${ie.value.length})`), 9, In), v("span", Ln, " 共 " + S(w.value) + " 条候选 · 第 " + S(C.value) + " / " + S(W.value) + " 页 ", 1)]),
				v("div", {
					class: "tm-candidate-list",
					"aria-busy": k.value
				}, [k.value && !j.value.length ? (r(), D("div", zn, " 正在加载候选账号… ")) : j.value.length ? d("", !0) : (r(), D("div", Bn, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (r(!0), D(h, null, s(j.value, (e) => (r(), D("label", {
					key: e.account.id,
					class: E(["tm-candidate-row", { "is-disabled": e.disabled }])
				}, [v("div", Vn, [v("input", {
					type: "checkbox",
					checked: re.value.has(e.account.id),
					disabled: e.disabled,
					onChange: (t) => de(e.account.id, e.account.email, !e.disabled)
				}, null, 40, Hn), v("div", Un, [v("div", Wn, [
					v("span", null, S(e.account.email), 1),
					v("span", Gn, "#" + S(e.account.id), 1),
					e.account.archived ? (r(), D("span", Kn, "已归档")) : d("", !0),
					e.has_access_token ? (r(), D("span", qn, "Token")) : d("", !0),
					e.has_password ? (r(), D("span", Jn, "密码")) : d("", !0),
					e.totp_enabled ? (r(), D("span", Yn, "2FA")) : d("", !0),
					e.email_status === "invalid" ? (r(), D("span", Xn, "邮箱失效")) : d("", !0)
				]), e.disabled || e.other_teams.length ? (r(), D("div", Zn, S(pe(e)), 1)) : d("", !0)])]), v("div", Qn, [e.category === "another_team" && e.other_teams.length ? (r(), D("span", $n, S(e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : d("", !0), v("span", { class: E(["tm-badge", `tm-badge--${me(e.category).tone}`]) }, S(me(e.category).label), 3)])], 2))), 128))], 8, Rn),
				W.value > 1 ? (r(), D("div", er, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: C.value <= 1 || k.value,
						onClick: n[8] ||= (e) => ge(C.value - 1)
					}, " 上一页 ", 8, tr),
					v("span", nr, S(C.value) + " / " + S(W.value), 1),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: C.value >= W.value || k.value,
						onClick: n[9] ||= (e) => ge(C.value + 1)
					}, " 下一页 ", 8, rr)
				])) : d("", !0)
			]),
			v("div", ir, [v("div", ar, [v("strong", or, "已选 " + S(M.value.length) + " 个候选账号", 1), v("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !M.value.length,
				onClick: K
			}, " 清空已选 ", 8, sr)]), v("div", cr, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: ve
			}, "取消"), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !M.value.length,
				onClick: _e
			}, " 下一步：本地预览与席位核对 ", 8, lr)])])
		], 40, tn));
	}
});
// src/features/teams/useTeamPolling.ts
function fr() {
	return typeof document < "u" && !!document.hidden;
}
function pr(e) {
	let t = Math.max(500, e.intervalMs ?? 3e3), n = T(!1), r, i = !1, o = !1, s = 0, c;
	function u() {
		r !== void 0 && (clearTimeout(r), r = void 0), n.value = !1;
	}
	function d() {
		return !o && e.visible() && !fr() && e.shouldPoll();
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
		fr() ? h() : g(!0);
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
var mr = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, hr = { class: "ui-list-count" }, gr = { key: 0 }, _r = { class: "tm-search-box" }, vr = ["disabled"], yr = ["disabled"], br = ["disabled"], xr = {
	key: 0,
	class: "ui-list-bulkbar"
}, Sr = { class: "ui-list-bulkbar__count" }, Cr = ["aria-busy"], wr = { scope: "col" }, Tr = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, Er = [
	"checked",
	"indeterminate",
	"disabled"
], Dr = { scope: "col" }, Or = { style: {
	display: "grid",
	gap: "10px"
} }, kr = { class: "tm-field" }, Ar = ["value"], jr = ["value"], Mr = { class: "tm-field" }, Nr = ["value"], Pr = ["value"], Fr = { class: "list-filter-actions" }, Ir = { scope: "col" }, Lr = { style: {
	display: "grid",
	gap: "10px"
} }, Rr = { class: "tm-field" }, zr = ["value"], Br = ["value"], Vr = { class: "tm-field" }, Hr = ["value"], Ur = ["value"], Wr = { class: "list-filter-actions" }, Gr = { scope: "col" }, Kr = { scope: "col" }, qr = { "data-label": "目标账号" }, Jr = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Yr = [
	"aria-label",
	"checked",
	"onChange"
], Xr = { class: "tm-cell-stack" }, Zr = { class: "tm-cell-primary" }, Qr = ["title"], $r = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, ei = ["onClick"], ti = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, ni = { "data-label": "业务事实" }, ri = { class: "tm-cell-stack" }, ii = { class: "tm-cell-primary" }, ai = { class: "tm-cell-sub" }, oi = { "data-label": "执行与阶段" }, si = { class: "tm-cell-stack" }, ci = { class: "tm-cell-primary" }, li = {
	key: 0,
	class: "tm-badge__dot"
}, ui = ["title"], di = { "data-label": "结果摘要" }, fi = { key: 0 }, pi = { class: "tm-mono" }, mi = { "data-label": "时间" }, hi = { class: "tm-cell-stack" }, gi = { class: "tm-cell-sub" }, _i = { class: "tm-cell-sub" }, vi = { "data-label": "操作" }, yi = { class: "tm-row-actions" }, bi = ["disabled", "onClick"], xi = ["disabled", "onClick"], Si = ["onClick"], Ci = {
	key: 3,
	class: "tm-cell-sub"
}, wi = /* @__PURE__ */ n({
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
		let l = t, f = c, x = [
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
		], C = [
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
		})), A = Object.entries(Te).map(([e, t]) => ({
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
		}), M = T(""), N = T(null), P = T(!1), F = T(!1), I = T(""), L = T([]), R = T(0), z = T({}), B = T(l.joinRequestId || ""), oe = T(!!l.joinRequestId), G = T(/* @__PURE__ */ new Set()), K = T(/* @__PURE__ */ new Set()), q = T(/* @__PURE__ */ new Set()), { widths: se, total: J, resize: Y, resizeWithKeyboard: X } = ne({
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
		}), ce, Z = null, le = 0, ue = 0;
		function de() {
			let e = l.teamId, t = ue;
			return {
				teamId: e,
				current: () => t === ue && e === l.teamId
			};
		}
		function fe(e) {
			return `tm-badge--${e}`;
		}
		function pe(e, t) {
			let n = z.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let me = b(() => L.value.length > 0 && L.value.every((e) => G.value.has(e.id))), he = b(() => !me.value && L.value.some((e) => G.value.has(e.id))), ge = b(() => G.value.size ? K.value.size === 0 : L.value.some((e) => !$(e))), Q = b(() => {
			let e = G.value.size, t = K.value.size;
			return e && t ? t === e ? "批量重试发送" : "批量重试处理" : !e && L.value.length && L.value.every($) ? "批量重试发送" : "批量重跑";
		});
		function ve(e) {
			let t = new Set(G.value), n = new Set(K.value);
			for (let r of L.value) e ? (t.add(r.id), $(r) && n.add(r.id)) : (t.delete(r.id), n.delete(r.id));
			G.value = t, K.value = n;
		}
		function ye(e, t) {
			let n = new Set(G.value), r = new Set(K.value);
			t ? (n.add(e.id), $(e) && r.add(e.id)) : (n.delete(e.id), r.delete(e.id)), G.value = n, K.value = r;
		}
		function we() {
			G.value = /* @__PURE__ */ new Set(), K.value = /* @__PURE__ */ new Set();
		}
		let De = b(() => {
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
		}), Oe = b(() => De.value.length > 0);
		function ke(e) {
			e === "q" ? (clearTimeout(ce), M.value = "", j.q = "") : e === "join_request_id" ? (j.join_request_id = "", f("clear-join-request")) : e === "invitation_state" ? j.invitation_state = "" : e === "membership_state" ? j.membership_state = "" : e === "execution_status" ? j.execution_status = "" : e === "stage" && (j.stage = ""), j.page = 1, ze();
		}
		function Ae() {
			clearTimeout(ce), M.value = "", j.q = "", j.invitation_state = "", j.membership_state = "", j.execution_status = "", j.stage = "", j.join_request_id && (j.join_request_id = "", f("clear-join-request")), j.page = 1, ze();
		}
		function Pe() {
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
			let n = ++le, r = l.teamId;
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
				if (t.signal.aborted || n !== le || l.teamId !== r) return;
				if (L.value = e.items, R.value = e.total, B.value) {
					let e = await l.api.getJoinRequest(r, B.value, {
						page: 1,
						page_size: 1
					}, t.signal);
					if (t.signal.aborted || n !== le) return;
					oe.value = ["preparing", ...Se].includes(e.request.status);
				}
				e.facets && Object.keys(e.facets).length > 0 && (z.value = e.facets);
			} catch (r) {
				if (t.signal.aborted || n !== le) return;
				let i = r instanceof Error ? r.message : "加载邀请与入组记录失败";
				e.silent || (I.value = i);
			} finally {
				Z === t && (Z = null), n === le && (P.value = !1);
			}
		}
		async function Be(e) {
			if ($(e)) return;
			let t = de(), n = new Set(q.value);
			n.add(e.id), q.value = n;
			try {
				let n = await l.api.continueInvitation(t.teamId, e.id);
				if (!t.current()) return;
				B.value = n.id, oe.value = !0, l.callbacks.notify(n.reused ? `已复用当前进行中的入组执行（${e.email_snapshot}）` : `已受理继续加入（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && f("refresh-team");
			} catch (e) {
				if (!t.current()) return;
				l.callbacks.notify(e instanceof Error ? e.message : "继续加入提交失败");
			} finally {
				if (t.current()) {
					let t = new Set(q.value);
					t.delete(e.id), q.value = t;
				}
			}
		}
		async function Ve(e) {
			let t = de(), n = new Set(q.value);
			n.add(e.id), q.value = n;
			try {
				let n = await l.api.retryInvitation(t.teamId, e.id);
				if (!t.current()) return;
				B.value = n.id, oe.value = !0, l.callbacks.notify(n.reused ? `已复用当前活跃执行（${e.email_snapshot}）` : $(e) ? `已受理重新发送邀请（${e.email_snapshot}），由对方自行接受` : `已创建重跑任务（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && f("refresh-team");
			} catch (n) {
				if (!t.current()) return;
				l.callbacks.notify(n instanceof Error ? n.message : $(e) ? "重试发送提交失败" : "重跑提交失败");
			} finally {
				if (t.current()) {
					let t = new Set(q.value);
					t.delete(e.id), q.value = t;
				}
			}
		}
		async function He() {
			let e = [...G.value];
			if (!e.length || F.value || K.value.size) return;
			let t = de();
			F.value = !0;
			try {
				let n = await l.api.continueInvitationsBulk(t.teamId, e);
				if (!t.current()) return;
				B.value = n.id, oe.value = !0, l.callbacks.notify(`批量继续加入已持久受理 ${n.counts.unique_count} 项，等待后台逐项处理`), we(), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && f("refresh-team");
			} catch (e) {
				if (!t.current()) return;
				l.callbacks.notify(e instanceof Error ? e.message : "批量继续加入失败");
			} finally {
				t.current() && (F.value = !1);
			}
		}
		async function Ue() {
			let e = [...G.value];
			if (!e.length || F.value) return;
			let t = Q.value, n = K.value.size === e.length, r = de();
			F.value = !0;
			try {
				let i = await l.api.retryInvitationsBulk(r.teamId, e);
				if (!r.current()) return;
				B.value = i.id, oe.value = !0, l.callbacks.notify(`${t}已持久受理 ${i.counts.unique_count} 项，${n ? "由对方自行接受邀请" : "等待后台逐项处理"}`), we(), await ze({
					silent: !0,
					includeFacets: 0
				}), r.current() && f("refresh-team");
			} catch (e) {
				if (!r.current()) return;
				l.callbacks.notify(e instanceof Error ? e.message : `${t}失败`);
			} finally {
				r.current() && (F.value = !1);
			}
		}
		return pr({
			visible: () => l.visible,
			shouldPoll: () => oe.value || L.value.some((e) => Se.has(e.latest_execution.status)),
			onPoll: async () => {
				await ze({
					silent: !0,
					includeFacets: 0
				}), f("refresh-team");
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
			t !== j.join_request_id && (j.join_request_id = t, B.value = t, oe.value = !!t, j.page = 1, ze());
		}), a(() => l.teamId, () => {
			ue += 1, q.value = /* @__PURE__ */ new Set(), F.value = !1, j.page = 1, we(), B.value = l.joinRequestId || "", oe.value = !!B.value, L.value = [], R.value = 0, z.value = {}, ze();
		}, { immediate: !0 }), a(() => l.visible, (e) => {
			e ? ze() : (Z?.abort(), Z = null, le += 1, P.value = !1);
		}), ee(() => {
			ue += 1, clearTimeout(ce), Z?.abort();
		}), n({ refresh: () => ze() }), (e, n) => (r(), D("section", mr, [
			u(ie, { filtered: Oe.value }, {
				actions: i(() => [
					ge.value ? (r(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !G.value.size || F.value,
						onClick: n[2] ||= (e) => void He()
					}, S(F.value ? "处理中…" : "批量继续加入"), 9, vr)) : d("", !0),
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !G.value.size || F.value,
						onClick: n[3] ||= (e) => void Ue()
					}, S(Q.value), 9, yr),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P.value,
						onClick: n[4] ||= (e) => void ze()
					}, S(P.value ? "刷新中…" : "刷新"), 9, br)
				]),
				default: i(() => [
					v("span", hr, [O(" 共 " + S(R.value.toLocaleString()) + " 条邀请记录 ", 1), G.value.size ? (r(), D("small", gr, "已选 " + S(G.value.size) + " 项", 1)) : d("", !0)]),
					v("div", _r, [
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
							onKeydown: n[1] ||= p(y((e) => {
								j.q = M.value.trim(), j.page = 1, ze();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, M.value]]),
						M.value ? (r(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Pe
						}, " × ")) : d("", !0)
					]),
					u(U, {
						items: De.value,
						onRemove: ke
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			G.value.size ? (r(), D("div", xr, [v("span", Sr, "已跨页选中 " + S(G.value.size) + " 条邀请记录", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: we
			}, " 清空选择 ")])) : d("", !0),
			v("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "邀请与入组表格，可横向滚动",
				"aria-busy": P.value
			}, [v("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: g({ "--ui-table-width": `${m(J)}px` })
			}, [
				n[43] ||= v("caption", { class: "ui-sr-only" }, "工作区邀请记录与入组状态（严格六列）", -1),
				v("colgroup", null, [(r(!0), D(h, null, s(m(se), (e, t) => (r(), D("col", {
					key: t,
					style: g({ width: `${e}px` })
				}, null, 4))), 128))]),
				v("thead", null, [v("tr", null, [
					v("th", wr, [v("span", Tr, [v("input", {
						type: "checkbox",
						"aria-label": "全选当前页邀请记录",
						checked: me.value,
						indeterminate: he.value,
						disabled: !L.value.length,
						onChange: n[5] ||= (e) => ve(e.target.checked)
					}, null, 40, Er), n[28] ||= v("span", null, "目标账号", -1)]), u(V, {
						label: "目标账号",
						onStart: n[6] ||= (e) => m(Y)(0, e),
						onNudge: n[7] ||= (e) => m(X)(0, e)
					})]),
					v("th", Dr, [u(H, {
						label: "业务事实",
						active: !!(j.invitation_state || j.membership_state),
						summary: [j.invitation_state ? m(be)(j.invitation_state) : "", j.membership_state ? m(_e)(j.membership_state) : ""].filter(Boolean).join(" · "),
						open: t.visible && N.value === "business",
						"onUpdate:open": n[12] ||= (e) => N.value = e ? "business" : null
					}, {
						default: i(() => [v("div", Or, [
							v("label", kr, [n[30] ||= v("span", { class: "tm-field__label" }, "邀请状态", -1), v("select", {
								value: j.invitation_state,
								"aria-label": "筛选邀请状态",
								onChange: n[8] ||= (e) => Fe("invitation_state", e.target.value)
							}, [n[29] ||= v("option", { value: "" }, "全部邀请状态", -1), (r(), D(h, null, s(x, (e) => v("option", {
								key: e.value,
								value: e.value
							}, S(e.label) + S(pe("invitation_state", e.value) === null ? "" : ` (${pe("invitation_state", e.value)})`), 9, jr)), 64))], 40, Ar)]),
							v("label", Mr, [n[32] ||= v("span", { class: "tm-field__label" }, "成员状态", -1), v("select", {
								value: j.membership_state,
								"aria-label": "筛选成员状态",
								onChange: n[9] ||= (e) => Fe("membership_state", e.target.value)
							}, [n[31] ||= v("option", { value: "" }, "全部成员状态", -1), (r(), D(h, null, s(C, (e) => v("option", {
								key: e.value,
								value: e.value
							}, S(e.label) + S(pe("membership_state", e.value) === null ? "" : ` (${pe("membership_state", e.value)})`), 9, Pr)), 64))], 40, Nr)]),
							v("div", Fr, [v("button", {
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
					]), u(V, {
						label: "业务事实",
						onStart: n[13] ||= (e) => m(Y)(1, e),
						onNudge: n[14] ||= (e) => m(X)(1, e)
					})]),
					v("th", Ir, [u(H, {
						label: "执行与阶段",
						active: !!(j.execution_status || j.stage),
						summary: [j.execution_status ? m(Ce)(j.execution_status) : "", j.stage ? m(Ee)(j.stage) : ""].filter(Boolean).join(" · "),
						open: t.visible && N.value === "execution",
						"onUpdate:open": n[19] ||= (e) => N.value = e ? "execution" : null
					}, {
						default: i(() => [v("div", Lr, [
							v("label", Rr, [n[34] ||= v("span", { class: "tm-field__label" }, "执行状态", -1), v("select", {
								value: j.execution_status,
								"aria-label": "筛选执行状态",
								onChange: n[15] ||= (e) => Ie("execution_status", e.target.value)
							}, [n[33] ||= v("option", { value: "" }, "全部执行状态", -1), (r(!0), D(h, null, s(m(w), (e) => (r(), D("option", {
								key: e.value,
								value: e.value
							}, S(e.label) + S(pe("execution_status", e.value) === null ? "" : ` (${pe("execution_status", e.value)})`), 9, Br))), 128))], 40, zr)]),
							v("label", Vr, [n[36] ||= v("span", { class: "tm-field__label" }, "当前阶段", -1), v("select", {
								value: j.stage,
								"aria-label": "筛选当前阶段",
								onChange: n[16] ||= (e) => Ie("stage", e.target.value)
							}, [n[35] ||= v("option", { value: "" }, "全部阶段", -1), (r(!0), D(h, null, s(m(A), (e) => (r(), D("option", {
								key: e.value,
								value: e.value
							}, S(e.label) + S(pe("stage", e.value) === null ? "" : ` (${pe("stage", e.value)})`), 9, Ur))), 128))], 40, Hr)]),
							v("div", Wr, [v("button", {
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
					]), u(V, {
						label: "执行与阶段",
						onStart: n[20] ||= (e) => m(Y)(2, e),
						onNudge: n[21] ||= (e) => m(X)(2, e)
					})]),
					v("th", Gr, [n[37] ||= O(" 结果摘要 ", -1), u(V, {
						label: "结果摘要",
						onStart: n[22] ||= (e) => m(Y)(3, e),
						onNudge: n[23] ||= (e) => m(X)(3, e)
					})]),
					v("th", Kr, [n[38] ||= O(" 时间 ", -1), u(V, {
						label: "时间",
						onStart: n[24] ||= (e) => m(Y)(4, e),
						onNudge: n[25] ||= (e) => m(X)(4, e)
					})]),
					n[39] ||= v("th", { scope: "col" }, "操作", -1)
				])]),
				v("tbody", null, [(r(!0), D(h, null, s(L.value, (e) => (r(), D("tr", {
					key: e.id,
					class: E({ "is-selected": G.value.has(e.id) })
				}, [
					v("td", qr, [v("div", Jr, [v("input", {
						type: "checkbox",
						style: { "margin-top": "3px" },
						"aria-label": `选择邀请记录 ${e.email_snapshot}`,
						checked: G.value.has(e.id),
						onChange: (t) => ye(e, t.target.checked)
					}, null, 40, Yr), v("div", Xr, [v("div", Zr, [v("span", { title: e.email_snapshot || void 0 }, S(e.email_snapshot || e.account?.email || "未返回"), 9, Qr)]), v("div", $r, [e.account?.id ? (r(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => t.callbacks.openAccountDetail(e.account.id)
					}, " #" + S(e.account?.id), 9, ei)) : (r(), D(h, { key: 1 }, [n[40] ||= v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), n[41] ||= v("span", null, "非本系统管理", -1)], 64)), e.account?.archived ? (r(), D("span", ti, "已归档")) : d("", !0)])])])]),
					v("td", ni, [v("div", ri, [v("div", ii, [v("span", { class: E(["tm-badge", fe(m(je)(e).tone)]) }, S(m(je)(e).primary), 3)]), v("div", ai, S(m(je)(e).secondary), 1)])]),
					v("td", oi, [v("div", si, [v("div", ci, [v("span", { class: E(["tm-badge", fe(m(Me)(e).tone)]) }, [m(Se).has(e.latest_execution.status) ? (r(), D("span", li)) : d("", !0), O(" " + S(m(Me)(e).primary), 1)], 2)]), v("div", {
						class: "tm-cell-sub",
						title: m(Me)(e).secondary
					}, S(m(Me)(e).secondary), 9, ui)])]),
					v("td", di, [u(W, {
						label: m(Ne)(e).label,
						secondary: m(Ne)(e).secondary,
						tone: m(Ne)(e).tone,
						title: m(Ne)(e).detail || m(Ne)(e).label
					}, k({ _: 2 }, [m(Ne)(e).detail ? {
						name: "details",
						fn: i(() => [e.latest_execution.error_info?.code ? (r(), D("p", fi, [n[42] ||= O(" 原因码：", -1), v("span", pi, S(e.latest_execution.error_info?.code), 1)])) : d("", !0), v("p", null, S(m(Ne)(e).detail), 1)]),
						key: "0"
					} : void 0]), 1032, [
						"label",
						"secondary",
						"tone",
						"title"
					])]),
					v("td", mi, [v("div", hi, [v("div", gi, " 核验于：" + S(e.last_verified_at ? t.callbacks.formatDateTime(e.last_verified_at) : "—"), 1), v("div", _i, " 更新于：" + S(t.callbacks.formatDateTime(e.updated_at)), 1)])]),
					v("td", vi, [v("div", yi, [
						e.actions.continue.enabled && !m($)(e) ? (r(), D("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--soft",
							disabled: q.value.has(e.id),
							onClick: (t) => void Be(e)
						}, " 继续加入 ", 8, bi)) : d("", !0),
						e.actions.retry.enabled ? (r(), D("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: q.value.has(e.id),
							onClick: (t) => void Ve(e)
						}, S(m($)(e) ? "重试发送" : "重跑"), 9, xi)) : d("", !0),
						e.actions.view_task.enabled && e.latest_execution.task_id ? (r(), D("button", {
							key: 2,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--ghost",
							onClick: (n) => t.callbacks.openTask(e.latest_execution.task_id, e.latest_execution.run_id)
						}, " 查看任务 ", 8, Si)) : d("", !0),
						(!e.actions.continue.enabled || m($)(e)) && !e.actions.retry.enabled && !(e.actions.view_task.enabled && e.latest_execution.task_id) ? (r(), D("span", Ci, " — ")) : d("", !0)
					])])
				], 2))), 128)), L.value.length ? d("", !0) : (r(), _(ae, {
					key: 0,
					colspan: 6,
					loading: P.value,
					error: I.value,
					"loading-title": "正在加载邀请与入组记录",
					"loading-text": "同步当前工作区的远端邀请与入组进度",
					"error-title": "加载邀请记录失败",
					title: Oe.value ? "没有匹配的邀请记录" : "暂无邀请与入组记录",
					text: Oe.value ? "可调整搜索或筛选条件后重试。" : "可通过「加入账号」或「邀请外部账号」发起邀请，也可同步工作区读取已有邀请。",
					"retry-label": "重试",
					onRetry: n[26] ||= (e) => void ze()
				}, {
					default: i(() => [!P.value && !I.value && Oe.value ? (r(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: Ae
					}, " 清除筛选条件 ")) : d("", !0)]),
					_: 1
				}, 8, [
					"loading",
					"error",
					"title",
					"text"
				]))])
			], 4)], 8, Cr),
			u(re, {
				page: j.page,
				size: j.page_size,
				total: R.value,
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
}), Ti = ["aria-busy"], Ei = { class: "tm-dialog__head" }, Di = {
	id: "teamMemberRolesDialogTitle",
	class: "tm-dialog__title"
}, Oi = {
	key: 0,
	class: "tm-dialog__desc"
}, ki = {
	key: 1,
	class: "tm-dialog__desc"
}, Ai = ["aria-label"], ji = ["id"], Mi = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Ni = { class: "tm-cell-stack" }, Pi = { class: "tm-cell-sub" }, Fi = {
	key: 0,
	class: "tm-cell-sub"
}, Ii = {
	key: 1,
	class: "tm-field"
}, Li = ["disabled", "aria-describedby"], Ri = ["value", "disabled"], zi = {
	key: 2,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, Bi = {
	key: 3,
	class: "tm-field__hint"
}, Vi = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Hi = { class: "tm-banner__copy" }, Ui = { class: "tm-dialog__foot" }, Wi = {
	key: 0,
	class: "tm-field__hint"
}, Gi = {
	key: 1,
	class: "tm-field__hint"
}, Ki = { class: "tm-dialog__foot-right" }, qi = ["form", "disabled"], Ji = /* @__PURE__ */ n({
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
		let n = e, i = t, c = T(), l = b(() => n.open && n.visible), u = b(() => n.action === "leave"), p = b(() => u.value ? "teamMemberLeaveForm" : "teamMemberRolesForm");
		L(c, () => l.value, () => n.visible);
		let g = T("member"), _ = T(!1), x = T(""), te = [
			"owner",
			"admin",
			"member"
		], C = b(() => !!n.managerAccountId && n.members.some((e) => e.account?.id === n.managerAccountId)), w = b(() => n.members.length > 0 && n.members.every(M)), O = b(() => C.value && g.value !== "owner"), k = b(() => n.members.map((e) => ({
			member: e,
			reason: j(e, n.managerAccountId)
		}))), A = b(() => k.value.filter((e) => !e.reason).length), N = b(() => _.value || !n.members.length || (u.value ? A.value !== n.members.length : !w.value || O.value)), P = 0, F = null;
		function I() {
			P += 1, F?.abort(), F = null, _.value = !1, x.value = "";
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
			g.value = C.value ? "owner" : te.includes(e) ? e : "member";
		}, {
			flush: "sync",
			immediate: !0
		}), ee(I);
		function R() {
			I(), i("close");
		}
		async function z() {
			if (!l.value || N.value) return;
			let e = n.teamId, t = n.members.map((e) => e.id), r = g.value, a = P, o = new AbortController();
			F = o;
			let s = () => a === P && l.value && n.teamId === e && !o.signal.aborted;
			_.value = !0, x.value = "";
			try {
				let a = u.value ? await n.api.leaveMembers(e, { member_ids: t }, o.signal) : await n.api.changeMemberRoles(e, {
					member_ids: t,
					role: r
				}, o.signal);
				if (!s()) return;
				i("accepted", a), i("close");
			} catch (e) {
				if (!s()) return;
				x.value = e instanceof Error ? e.message : u.value ? "退出请求提交失败，请重试" : "角色调整请求提交失败，请重试";
			} finally {
				s() && (_.value = !1), F === o && (F = null);
			}
		}
		function B(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && R();
		}
		return (t, n) => (r(), D("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamMemberRolesDialogTitle",
			"aria-busy": _.value,
			onCancel: y(R, ["prevent"]),
			onClick: B
		}, [
			v("div", Ei, [v("div", null, [v("h3", Di, S(u.value ? "退出工作区" : "调整成员角色"), 1), u.value ? (r(), D("p", Oi, "已选 " + S(e.members.length) + " 名成员，可退出 " + S(A.value) + " 名，无法退出 " + S(e.members.length - A.value) + " 名。", 1)) : (r(), D("p", ki, "将调整所选 " + S(e.members.length) + " 名成员的工作区角色。", 1))]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": u.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: R
			}, "×", 8, Ai)]),
			v("form", {
				id: p.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: y(z, ["prevent"])
			}, [
				u.value ? (r(), D("div", Mi, [...n[1] ||= [v("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : d("", !0),
				v("div", Ni, [(r(!0), D(h, null, s(k.value, (e) => (r(), D("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [v("span", Pi, S(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + S(m(Z)(e.member.role)), 1), u.value && e.reason ? (r(), D("span", Fi, S(e.reason), 1)) : d("", !0)]))), 128))]),
				u.value ? d("", !0) : (r(), D("label", Ii, [n[2] ||= v("span", { class: "tm-field__label" }, "目标角色", -1), o(v("select", {
					"onUpdate:modelValue": n[0] ||= (e) => g.value = e,
					name: "member-role-target",
					disabled: _.value,
					"aria-describedby": C.value ? "teamMemberRolesManagerHint" : void 0
				}, [(r(), D(h, null, s(te, (e) => v("option", {
					key: e,
					value: e,
					disabled: C.value && e !== "owner"
				}, S(m(Z)(e)), 9, Ri)), 64))], 8, Li), [[f, g.value]])])),
				!u.value && C.value ? (r(), D("p", zi, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : d("", !0),
				u.value && A.value !== e.members.length ? (r(), D("p", Bi, "请返回列表调整所选成员后再提交。")) : d("", !0),
				n[3] ||= v("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				x.value ? (r(), D("div", Vi, [v("div", Hi, S(x.value), 1)])) : d("", !0)
			], 40, ji),
			v("div", Ui, [u.value ? (r(), D("span", Wi, "所选 " + S(e.members.length) + " 名成员", 1)) : (r(), D("span", Gi, S(e.members.length) + " 名成员 → " + S(m(Z)(g.value)), 1)), v("div", Ki, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: R
			}, "取消"), v("button", {
				type: "submit",
				form: p.value,
				class: E(["tm-btn tm-btn--primary", { "tm-btn--danger": u.value }]),
				disabled: N.value
			}, S(_.value ? "提交中…" : u.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${m(Z)(g.value)}`), 11, qi)])])
		], 40, Ti));
	}
}), Yi = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, Xi = { class: "ui-list-count" }, Zi = { class: "tm-search-box" }, Qi = ["disabled"], $i = ["disabled"], ea = ["disabled"], ta = {
	key: 0,
	class: "ui-list-bulkbar"
}, na = { class: "ui-list-bulkbar__count" }, ra = ["aria-busy"], ia = {
	scope: "col",
	class: "ui-col-check"
}, aa = [
	"checked",
	"indeterminate",
	"disabled"
], oa = { scope: "col" }, sa = { scope: "col" }, ca = { class: "list-filter-options" }, la = [
	"value",
	"checked",
	"onChange"
], ua = { key: 0 }, da = { class: "list-filter-actions" }, fa = { scope: "col" }, pa = { class: "list-filter-options" }, ma = { class: "list-filter-option" }, ha = ["checked"], ga = [
	"value",
	"checked",
	"onChange"
], _a = { key: 0 }, va = { class: "list-filter-actions" }, ya = { scope: "col" }, ba = { class: "list-filter-options" }, xa = [
	"value",
	"checked",
	"onChange"
], Sa = { key: 0 }, Ca = { class: "list-filter-actions" }, wa = { scope: "col" }, Ta = { scope: "col" }, Ea = { class: "ui-col-check" }, Da = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], Oa = { "data-label": "成员" }, ka = { class: "tm-cell-stack" }, Aa = { class: "tm-cell-primary" }, ja = ["title"], Ma = { class: "tm-cell-sub" }, Na = { "data-label": "本地账号" }, Pa = {
	key: 0,
	class: "tm-cell-stack"
}, Fa = { class: "tm-cell-primary" }, Ia = ["onClick"], La = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Ra = {
	key: 0,
	class: "tm-cell-sub"
}, za = {
	key: 1,
	class: "tm-cell-stack"
}, Ba = { "data-label": "角色" }, Va = { "data-label": "成员状态" }, Ha = { class: "tm-cell-stack" }, Ua = { class: "tm-cell-primary" }, Wa = { class: "tm-cell-sub" }, Ga = { "data-label": "加入时间" }, Ka = { class: "ui-time" }, qa = { "data-label": "最近任务" }, Ja = ["onClick"], Ya = {
	key: 1,
	class: "tm-cell-sub"
}, Xa = { "data-label": "操作" }, Za = { class: "tm-row-actions" }, Qa = [
	"disabled",
	"title",
	"onClick"
], $a = [
	"disabled",
	"title",
	"onClick"
], eo = ["onClick"], to = ["onClick"], no = {
	key: 2,
	class: "tm-cell-sub"
}, ro = /* @__PURE__ */ n({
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
		let l = t, f = c, x = [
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
		], C = [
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
		], k = e({
			page: 1,
			page_size: 20,
			q: "",
			role: "",
			membership_state: "joined",
			linked: "all"
		}), A = T(""), N = T(null), P = T(!1), F = T(""), I = T([]), L = T(0), R = T({}), z = T(/* @__PURE__ */ new Set()), B = T([]), W = T(!1), oe = T("roles"), G = b(() => I.value.filter((e) => z.value.has(e.id))), K = b(() => I.value.filter(M)), q = b(() => K.value.length > 0 && K.value.every((e) => z.value.has(e.id))), se = b(() => !q.value && G.value.length > 0);
		function J() {
			z.value = /* @__PURE__ */ new Set();
		}
		function Y(e) {
			z.value = new Set(e ? K.value.map((e) => e.id) : []);
		}
		function X(e, t) {
			if (!M(e)) return;
			let n = new Set(z.value);
			t ? n.add(e.id) : n.delete(e.id), z.value = n;
		}
		function ce(e) {
			oe.value = "roles", B.value = e.filter(M), W.value = B.value.length > 0;
		}
		function ue(e) {
			oe.value = "leave", B.value = [...e], W.value = B.value.length > 0;
		}
		function de(e) {
			J(), oe.value === "leave" ? (l.callbacks.notify(`已受理 ${B.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), f("member-leave-accepted", e)) : (l.callbacks.notify(`已受理 ${B.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), f("role-change-accepted", e));
		}
		let { widths: fe, total: pe, resize: me, resizeWithKeyboard: he } = ne({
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
		}), ge, Q = null, ye = 0;
		function be(e) {
			return `tm-badge--${e}`;
		}
		function xe(e, t) {
			let n = R.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let Se = b(() => {
			let e = [];
			if (k.q && e.push({
				key: "q",
				label: `关键词：${k.q}`,
				removeLabel: "清除关键词筛选"
			}), k.linked !== "all") {
				let t = w.find((e) => e.value === k.linked)?.label ?? k.linked;
				e.push({
					key: "linked",
					label: `本地账号：${t}`,
					removeLabel: "清除本地账号筛选"
				});
			}
			if (k.role && e.push({
				key: "role",
				label: `角色：${Z(k.role)}`,
				removeLabel: "清除角色筛选"
			}), k.membership_state !== "joined") {
				let t = C.find((e) => e.value === k.membership_state)?.label ?? _e(k.membership_state);
				e.push({
					key: "membership_state",
					label: `成员状态：${t}`,
					removeLabel: "恢复默认仅查看已加入"
				});
			}
			return e;
		}), Ce = b(() => Se.value.length > 0);
		function we(e) {
			e === "q" ? (clearTimeout(ge), A.value = "", k.q = "") : e === "linked" ? k.linked = "all" : e === "role" ? k.role = "" : e === "membership_state" && (k.membership_state = "joined"), k.page = 1, $();
		}
		function Te() {
			clearTimeout(ge), A.value = "", k.q = "", k.role = "", k.membership_state = "joined", k.linked = "all", k.page = 1, $();
		}
		function Ee(e) {
			k.linked = e, k.page = 1, N.value = null, $();
		}
		function De(e) {
			k.role = e, k.page = 1, N.value = null, $();
		}
		function Oe(e) {
			k.membership_state = e, k.page = 1, N.value = null, $();
		}
		function ke() {
			clearTimeout(ge), A.value = "", k.q !== "" && (k.q = "", k.page = 1, $());
		}
		function Ae(e) {
			k.page = e, $();
		}
		function je(e) {
			k.page_size = e, k.page = 1, $();
		}
		async function $(e = {}) {
			if (!l.visible || !l.teamId) return !1;
			Q?.abort();
			let t = new AbortController();
			Q = t;
			let n = ++ye;
			e.silent || (J(), P.value = !0), F.value = "";
			let r = {
				page: k.page,
				page_size: k.page_size,
				include_facets: String(e.includeFacets ?? 1),
				...k.q ? { q: k.q } : {},
				...k.role ? { role: k.role } : {},
				membership_state: k.membership_state || "joined",
				linked: k.linked
			};
			try {
				let e = await l.api.listMembers(l.teamId, r, t.signal);
				return n === ye && (I.value = e.items, z.value = new Set(e.items.filter((e) => M(e) && z.value.has(e.id)).map((e) => e.id)), L.value = e.total, e.facets && Object.keys(e.facets).length > 0 && (R.value = e.facets), !0);
			} catch (r) {
				if (t.signal.aborted || n !== ye) return !1;
				let i = r instanceof Error ? r.message : "加载工作区成员失败";
				return e.silent || (F.value = i), !1;
			} finally {
				Q === t && (Q = null), n === ye && (P.value = !1);
			}
		}
		return a(A, (e) => {
			clearTimeout(ge);
			let t = e.trim();
			t !== k.q && (ge = setTimeout(() => {
				k.q = t, k.page = 1, W.value = !1, J(), $();
			}, 250));
		}), a(() => l.teamId, () => {
			k.page = 1, W.value = !1, B.value = [], J(), I.value = [], L.value = 0, R.value = {}, $();
		}, { immediate: !0 }), a(() => l.visible, (e) => {
			e ? $() : (Q?.abort(), Q = null, ye += 1, P.value = !1, W.value = !1);
		}), ee(() => {
			clearTimeout(ge), Q?.abort();
		}), n({ refresh: (e) => $(e) }), (e, n) => (r(), D("section", Yi, [
			u(ie, { filtered: Ce.value }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: P.value || !G.value.length,
						onClick: n[2] ||= (e) => ce(G.value)
					}, " 批量调整角色 ", 8, Qi),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: P.value || !G.value.length,
						onClick: n[3] ||= (e) => ue(G.value)
					}, " 批量退出工作区 ", 8, $i),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P.value,
						onClick: n[4] ||= (e) => void $()
					}, S(P.value ? "刷新中…" : "刷新"), 9, ea)
				]),
				default: i(() => [
					v("span", Xi, "共 " + S(L.value.toLocaleString()) + " 名成员", 1),
					v("div", Zi, [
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
							onKeydown: n[1] ||= p(y((e) => {
								k.q = A.value.trim(), k.page = 1, $();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, A.value]]),
						A.value ? (r(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: ke
						}, " × ")) : d("", !0)
					]),
					u(U, {
						items: Se.value,
						onRemove: we
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			G.value.length ? (r(), D("div", ta, [v("span", na, "当前页已选 " + S(G.value.length) + " 名成员，翻页或筛选后清空", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: J
			}, "清空选择")])) : d("", !0),
			v("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "成员表格，可横向滚动",
				"aria-busy": P.value
			}, [v("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: g({ "--ui-table-width": `${m(pe)}px` })
			}, [
				n[40] ||= v("caption", { class: "ui-sr-only" }, "工作区已同步成员列表", -1),
				v("colgroup", null, [(r(!0), D(h, null, s(m(fe), (e, t) => (r(), D("col", {
					key: t,
					style: g({ width: `${e}px` })
				}, null, 4))), 128))]),
				v("thead", null, [v("tr", null, [
					v("th", ia, [v("input", {
						type: "checkbox",
						"aria-label": "全选当前页可调整角色的成员",
						checked: q.value,
						indeterminate: se.value,
						disabled: P.value || !K.value.length,
						onChange: n[5] ||= (e) => Y(e.target.checked)
					}, null, 40, aa)]),
					v("th", oa, [n[31] ||= O(" 成员 ", -1), u(V, {
						label: "成员",
						onStart: n[6] ||= (e) => m(me)(1, e),
						onNudge: n[7] ||= (e) => m(he)(1, e)
					})]),
					v("th", sa, [u(H, {
						label: "本地账号",
						active: k.linked !== "all",
						summary: w.find((e) => e.value === k.linked)?.label,
						open: t.visible && N.value === "linked",
						"onUpdate:open": n[10] ||= (e) => N.value = e ? "linked" : null
					}, {
						default: i(() => [v("fieldset", ca, [n[32] ||= v("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (r(), D(h, null, s(w, (e) => v("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							v("input", {
								type: "radio",
								name: "member-linked",
								value: e.value,
								checked: k.linked === e.value,
								onChange: (t) => Ee(e.value)
							}, null, 40, la),
							v("span", null, S(e.label), 1),
							xe("linked", e.value) === null ? d("", !0) : (r(), D("small", ua, S(xe("linked", e.value)), 1))
						])), 64))]), v("div", da, [v("button", {
							type: "button",
							onClick: n[8] ||= (e) => Ee("all")
						}, "重置"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: n[9] ||= (e) => N.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), u(V, {
						label: "本地账号",
						onStart: n[11] ||= (e) => m(me)(2, e),
						onNudge: n[12] ||= (e) => m(he)(2, e)
					})]),
					v("th", fa, [u(H, {
						label: "角色",
						active: !!k.role,
						summary: k.role ? m(Z)(k.role) : "",
						open: t.visible && N.value === "role",
						"onUpdate:open": n[16] ||= (e) => N.value = e ? "role" : null
					}, {
						default: i(() => [v("fieldset", pa, [
							n[34] ||= v("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
							v("label", ma, [v("input", {
								type: "radio",
								name: "member-role",
								value: "",
								checked: !k.role,
								onChange: n[13] ||= (e) => De("")
							}, null, 40, ha), n[33] ||= v("span", null, "全部角色", -1)]),
							(r(), D(h, null, s(x, (e) => v("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								v("input", {
									type: "radio",
									name: "member-role",
									value: e.value,
									checked: k.role === e.value,
									onChange: (t) => De(e.value)
								}, null, 40, ga),
								v("span", null, S(e.label), 1),
								xe("role", e.value) === null ? d("", !0) : (r(), D("small", _a, S(xe("role", e.value)), 1))
							])), 64))
						]), v("div", va, [v("button", {
							type: "button",
							onClick: n[14] ||= (e) => De("")
						}, "清除"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: n[15] ||= (e) => N.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), u(V, {
						label: "角色",
						onStart: n[17] ||= (e) => m(me)(3, e),
						onNudge: n[18] ||= (e) => m(he)(3, e)
					})]),
					v("th", ya, [u(H, {
						label: "成员状态",
						active: k.membership_state !== "joined",
						summary: C.find((e) => e.value === k.membership_state)?.label,
						open: t.visible && N.value === "membership_state",
						"onUpdate:open": n[21] ||= (e) => N.value = e ? "membership_state" : null
					}, {
						default: i(() => [v("fieldset", ba, [n[35] ||= v("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (r(), D(h, null, s(C, (e) => v("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							v("input", {
								type: "radio",
								name: "member-state",
								value: e.value,
								checked: k.membership_state === e.value,
								onChange: (t) => Oe(e.value)
							}, null, 40, xa),
							v("span", null, S(e.label), 1),
							xe("membership_state", e.value) === null ? d("", !0) : (r(), D("small", Sa, S(xe("membership_state", e.value)), 1))
						])), 64))]), v("div", Ca, [v("button", {
							type: "button",
							onClick: n[19] ||= (e) => Oe("joined")
						}, "恢复已加入"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: n[20] ||= (e) => N.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), u(V, {
						label: "成员状态",
						onStart: n[22] ||= (e) => m(me)(4, e),
						onNudge: n[23] ||= (e) => m(he)(4, e)
					})]),
					v("th", wa, [n[36] ||= O(" 加入时间 ", -1), u(V, {
						label: "加入时间",
						onStart: n[24] ||= (e) => m(me)(5, e),
						onNudge: n[25] ||= (e) => m(he)(5, e)
					})]),
					v("th", Ta, [n[37] ||= O(" 最近任务 ", -1), u(V, {
						label: "最近任务",
						onStart: n[26] ||= (e) => m(me)(6, e),
						onNudge: n[27] ||= (e) => m(he)(6, e)
					})]),
					n[38] ||= v("th", { scope: "col" }, "操作", -1)
				])]),
				v("tbody", null, [(r(!0), D(h, null, s(I.value, (e) => (r(), D("tr", { key: e.id }, [
					v("td", Ea, [v("input", {
						type: "checkbox",
						"aria-label": `选择成员 ${e.email || e.remote_user_id || e.id}`,
						checked: z.value.has(e.id),
						disabled: P.value || !m(M)(e),
						title: m(M)(e) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
						onChange: (t) => X(e, t.target.checked)
					}, null, 40, Da)]),
					v("td", Oa, [v("div", ka, [v("div", Aa, [v("span", { title: e.email || void 0 }, S(e.email || "未返回"), 9, ja)]), v("div", Ma, S(e.remote_user_id ? `远端 ID：${e.remote_user_id}` : "—"), 1)])]),
					v("td", Na, [e.account ? (r(), D("div", Pa, [v("div", Fa, [v("button", {
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => t.callbacks.openAccountDetail(e.account.id)
					}, " #" + S(e.account.id), 9, Ia), e.account.archived ? (r(), D("span", La, "已归档")) : d("", !0)]), e.account.email && e.account.email !== e.email ? (r(), D("div", Ra, S(e.account.email), 1)) : d("", !0)])) : (r(), D("div", za, [...n[39] ||= [v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), v("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
					v("td", Ba, [v("span", { class: E(["tm-badge", be(m(le)(e.role))]) }, S(m(Z)(e.role)), 3)]),
					v("td", Va, [v("div", Ha, [v("div", Ua, [v("span", { class: E(["tm-badge", be(m(ve)(e.membership_state))]) }, S(m(_e)(e.membership_state)), 3)]), v("div", Wa, S(e.last_verified_at ? `核验 ${t.callbacks.formatDateTime(e.last_verified_at)}` : "待核验"), 1)])]),
					v("td", Ga, [v("span", Ka, S(e.joined_at ? t.callbacks.formatDateTime(e.joined_at) : "未返回"), 1)]),
					v("td", qa, [e.latest_task?.task_id ? (r(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => t.callbacks.openTask(e.latest_task.task_id, e.latest_task?.run_id)
					}, " 任务 #" + S(e.latest_task?.task_id), 9, Ja)) : (r(), D("span", Ya, "—"))]),
					v("td", Xa, [v("div", Za, [
						v("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: P.value || !m(M)(e),
							title: m(M)(e) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
							onClick: (t) => ce([e])
						}, " 调整角色 ", 8, Qa),
						v("button", {
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--danger",
							disabled: P.value || !!m(j)(e, t.team?.manager_account.id),
							title: m(j)(e, t.team?.manager_account.id) || "使用此成员账号退出工作区",
							onClick: (t) => ue([e])
						}, " 退出工作区 ", 8, $a),
						e.account ? (r(), D("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => t.callbacks.openAccountDetail(e.account.id)
						}, " 查看本地账号 ", 8, eo)) : d("", !0),
						e.latest_task?.task_id ? (r(), D("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => t.callbacks.openTask(e.latest_task.task_id, e.latest_task?.run_id)
						}, " 查看任务 ", 8, to)) : d("", !0),
						m(j)(e, t.team?.manager_account.id) ? (r(), D("span", no, S(m(j)(e, t.team?.manager_account.id)), 1)) : d("", !0)
					])])
				]))), 128)), I.value.length ? d("", !0) : (r(), _(ae, {
					key: 0,
					colspan: 8,
					loading: P.value,
					error: F.value,
					"loading-title": "正在加载工作区成员",
					"loading-text": "读取已同步的工作区成员与本地账号关联关系",
					"error-title": "加载工作区成员失败",
					title: Ce.value ? "没有匹配的成员记录" : "暂无已同步成员",
					text: Ce.value ? "可调整搜索词或筛选条件后重新查询。" : "点击上方「同步」从工作区拉取最新成员名单。",
					"retry-label": "重试",
					onRetry: n[28] ||= (e) => void $()
				}, {
					default: i(() => [!P.value && !F.value && Ce.value ? (r(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: Te
					}, " 清除筛选条件 ")) : d("", !0)]),
					_: 1
				}, 8, [
					"loading",
					"error",
					"title",
					"text"
				]))])
			], 4)], 8, ra),
			u(re, {
				page: k.page,
				size: k.page_size,
				total: L.value,
				busy: P.value,
				label: "成员列表分页",
				"onUpdate:page": Ae,
				"onUpdate:size": je
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy"
			]),
			u(Ji, {
				api: t.api,
				"team-id": t.teamId,
				"manager-account-id": t.team?.manager_account.id,
				members: B.value,
				open: W.value,
				visible: t.visible,
				action: oe.value,
				onClose: n[29] ||= (e) => W.value = !1,
				onAccepted: de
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
}), io = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, ao = ["disabled"], oo = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, so = { class: "tm-banner__copy" }, co = { class: "tm-row-actions" }, lo = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, uo = { class: "tm-banner__copy" }, fo = { key: 0 }, po = { key: 1 }, mo = { class: "tm-row-actions" }, ho = ["aria-label"], go = ["disabled"], _o = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, vo = { class: "tm-banner__copy" }, yo = { class: "tm-row-actions" }, bo = ["disabled"], xo = {
	key: 3,
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, So = { class: "tm-hero-top" }, Co = { class: "tm-hero-title-group" }, wo = { class: "tm-hero-heading" }, To = { class: "tm-hero-name-row" }, Eo = {
	key: 0,
	class: "tm-cell-sub"
}, Do = { class: "tm-hero-meta-row" }, Oo = {
	key: 0,
	class: "tm-availability-reason"
}, ko = { class: "tm-hero-meta-row" }, Ao = { class: "tm-mono" }, jo = { key: 1 }, Mo = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, No = { class: "tm-hero-actions" }, Po = ["disabled", "title"], Fo = ["disabled", "title"], Io = ["disabled"], Lo = { class: "tm-inline-menu" }, Ro = { class: "tm-inline-menu__panel" }, zo = ["disabled"], Bo = { class: "tm-facts-grid" }, Vo = { class: "tm-fact-tile" }, Ho = { class: "tm-fact-tile" }, Uo = { class: "tm-fact-tile" }, Wo = { class: "tm-fact-tile__value" }, Go = { class: "tm-fact-tile" }, Ko = { class: "tm-fact-tile__value" }, qo = {
	key: 0,
	class: "tm-badge__dot"
}, Jo = { class: "tm-fact-tile__sub" }, Yo = { class: "tm-seat-meter" }, Xo = { class: "tm-seat-meter__head" }, Zo = { class: "tm-seat-meter__foot" }, Qo = { class: "tm-seat-meter__foot" }, $o = {
	key: 4,
	class: "tm-hero-card",
	"aria-busy": "true"
}, es = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, ts = { class: "tm-tabs" }, ns = ["aria-selected"], rs = { class: "tm-tab-count" }, is = ["aria-selected"], as = { class: "tm-tab-count" }, os = {
	key: 5,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, ss = { class: "tm-banner__copy" }, cs = ["onClick"], ls = {
	key: 0,
	class: "tm-cell-sub"
}, us = /* @__PURE__ */ n({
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
		let i = e, o = n, l = C(null), u = T(!1), f = T(""), p = T(!1), y = T(!1), x = T(null), te = T(null), w = T(null), k = T([]), A = /* @__PURE__ */ new Set([
			"success",
			"partial_success",
			"failed",
			"stopped",
			"cancelled",
			"interrupted",
			"deactivated",
			"unsupported"
		]), j = b(() => k.value.some((e) => !A.has(e.status))), M = T(!1), N = null, P = null, F = 0, I = b(() => l.value?.team ?? null), L = b(() => l.value?.actions ?? null), R = b(() => l.value?.permission_verified_at ?? null);
		function ne(e) {
			return `tm-badge--${e}`;
		}
		let V = b(() => {
			if (!I.value || !L.value) return !1;
			let e = L.value.join.reason_code;
			return e === "team_permission_denied" || e === "team_auth_required";
		}), H = b(() => L.value?.join.reason_code ? J(L.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), U = b(() => {
			let e = L.value?.join;
			return !e || !e.enabled && e.reason_code !== "team_limit_required";
		}), re = b(() => {
			let e = L.value?.join;
			return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : J(e.reason_code) : "正在读取工作区操作状态";
		}), W = b(() => L.value?.invite_external), ie = b(() => {
			let e = W.value;
			return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : J(e.reason_code) : "正在读取外部邀请操作状态";
		}), ae = b(() => p.value || !I.value || I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? !0 : L.value ? !L.value.sync.enabled : !1), oe = b(() => I.value ? Ae(I.value) : null);
		function G() {
			let e = x.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function K(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || G();
		}
		async function q(e = {}) {
			if (!i.visible || !i.teamId) return !1;
			N?.abort();
			let t = new AbortController();
			N = t;
			let n = ++F;
			e.silent || (u.value = !0), f.value = "";
			try {
				let e = await i.api.detail(i.teamId, t.signal);
				return n === F && (l.value = e, o("team-loaded", e.team), !0);
			} catch (r) {
				if (t.signal.aborted || n !== F) return !1;
				let i = r instanceof Error ? r.message : "加载工作区详情失败";
				return e.silent && l.value || (f.value = i), !1;
			} finally {
				N === t && (N = null), n === F && (u.value = !1);
			}
		}
		async function se() {
			if (I.value && !ae.value) {
				p.value = !0;
				try {
					let e = await i.api.syncTeam(I.value.id);
					ye(e, "同步工作区"), i.callbacks.notify(e.reused ? "当前已有进行中的同步任务，正在追踪进度" : "已启动工作区同步任务"), await q({ silent: !0 });
				} catch (e) {
					i.callbacks.notify(e instanceof Error ? e.message : "同步任务提交失败");
				} finally {
					p.value = !1;
				}
			}
		}
		async function ce() {
			if (I.value && !y.value) {
				G(), y.value = !0;
				try {
					let e = await i.api.reverifyTeam(I.value.id);
					ye(e, "核验管理权限"), i.callbacks.notify("已提交管理权限重新核验任务"), e.task_id && await q({ silent: !0 });
				} catch (e) {
					i.callbacks.notify(e instanceof Error ? e.message : "重新核验权限提交失败");
				} finally {
					y.value = !1;
				}
			}
		}
		function ue() {
			I.value && (G(), i.callbacks.openTasksForTeam(I.value.id, Y(I.value)));
		}
		function Q() {
			I.value && (G(), o("open-edit", I.value));
		}
		function _e() {
			I.value && (G(), o("open-change-manager", I.value));
		}
		function ve() {
			q({ silent: !1 }), i.section === "members" ? te.value?.refresh() : w.value?.refresh();
		}
		function ye(e, t) {
			e.team_id === i.teamId && (k.value.some((t) => t.receipt.task_id === e.task_id && t.receipt.run_id === e.run_id) || (k.value = [...k.value, {
				receipt: e,
				label: t,
				status: e.status,
				progressError: ""
			}], M.value = !0));
		}
		function be(e) {
			ye(e, "调整成员角色"), q({ silent: !0 });
		}
		function xe(e) {
			ye(e, "退出工作区"), q({ silent: !0 });
		}
		async function Se() {
			let e = k.value.filter((e) => !A.has(e.status));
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
		return pr({
			visible: () => i.visible,
			shouldPoll: () => Ie(I.value) || j.value || M.value,
			onPoll: async () => {
				let e = i.teamId;
				if (M.value = !0, await Se(), i.teamId !== e) return;
				let t = await q({ silent: !0 }), n = !0;
				i.section === "members" && (n = !!await te.value?.refresh({ silent: !0 })), i.teamId === e && (M.value = !t || !n);
			},
			intervalMs: 3e3
		}), a(() => i.teamId, () => {
			l.value = null, P?.abort(), k.value = [], M.value = !1, f.value = "", q();
		}, { immediate: !0 }), c(() => {
			document.addEventListener("click", K);
		}), a(() => i.visible, (e) => {
			e ? q() : (N?.abort(), P?.abort(), N = null, F += 1, u.value = !1);
		}), ee(() => {
			N?.abort(), P?.abort(), document.removeEventListener("click", K);
		}), t({
			refresh: (e) => q(e),
			refreshAll: ve,
			updateTeamSnapshot: (e) => {
				l.value && l.value.team.id === e.id && (l.value = {
					...l.value,
					team: e
				}), q({ silent: !0 });
			}
		}), (t, n) => (r(), D("div", {
			ref_key: "rootRef",
			ref: x,
			class: "tm-root"
		}, [
			v("nav", io, [v("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: n[0] ||= (e) => o("back")
			}, " ← 返回工作区列表 "), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: u.value,
				onClick: ve
			}, S(u.value ? "刷新中…" : "刷新详情"), 9, ao)]),
			f.value && !I.value ? (r(), D("div", oo, [v("div", so, [n[14] ||= v("strong", null, "加载工作区详情失败：", -1), v("span", null, S(f.value), 1)]), v("div", co, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: n[1] ||= (e) => void q()
			}, "重试")])])) : d("", !0),
			I.value && I.value.last_sync_status === "failed" ? (r(), D("div", lo, [v("div", uo, [
				n[15] ||= v("strong", null, "最近一次同步失败：", -1),
				v("span", null, S(m(ge)(I.value)), 1),
				I.value.last_synced_at ? (r(), D("span", fo, " 以下展示历史成员快照（" + S(e.callbacks.formatDateTime(I.value.last_synced_at)) + "）。 ", 1)) : (r(), D("span", po, "暂无成功同步的成员快照。"))
			]), v("div", mo, [I.value.latest_sync_task?.task_id ? (r(), D("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${I.value.latest_sync_task.task_id}`,
				onClick: n[2] ||= (t) => e.callbacks.openTask(I.value.latest_sync_task.task_id, I.value.latest_sync_task.run_id)
			}, " 查看同步任务 #" + S(I.value.latest_sync_task.task_id), 9, ho)) : d("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: ae.value,
				onClick: n[3] ||= (e) => void se()
			}, " 立即重新同步 ", 8, go)])])) : d("", !0),
			I.value && V.value ? (r(), D("div", _o, [v("div", vo, [n[16] ||= v("strong", null, "管理权限异常：", -1), v("span", null, S(H.value), 1)]), v("div", yo, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: y.value || (L.value ? !L.value.reverify.enabled : !1),
				onClick: n[4] ||= (e) => void ce()
			}, S(y.value ? "核验提交中…" : "重新核验权限"), 9, bo), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: _e
			}, " 更换管理母号 ")])])) : d("", !0),
			I.value ? (r(), D("section", xo, [v("div", So, [v("div", Co, [v("div", {
				class: "tm-workspace-avatar tm-workspace-avatar--lg",
				style: g({ "--tm-hue": String(m(Pe)(I.value.workspace_id)) }),
				"aria-hidden": "true"
			}, S(m(Fe)(m(Y)(I.value))), 5), v("div", wo, [
				v("div", To, [
					v("h2", null, S(m(Y)(I.value)), 1),
					v("span", { class: E(["tm-badge", ne(m(me)(I.value.availability?.status))]) }, S(m(pe)(I.value.availability?.status)), 3),
					I.value.display_name && I.value.name && I.value.display_name !== I.value.name ? (r(), D("span", Eo, " 原名：" + S(I.value.name), 1)) : d("", !0),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--ghost tm-btn--sm",
						title: "编辑工作区备注别名与本地人数上限",
						onClick: Q
					}, " 编辑别名与上限 ")
				]),
				v("div", Do, [m(he)(I.value) ? (r(), D("span", Oo, S(m(he)(I.value)), 1)) : d("", !0), v("span", null, " 可用性核验：" + S(I.value.availability?.checked_at ? e.callbacks.formatDateTime(I.value.availability.checked_at) : "待核验"), 1)]),
				v("div", ko, [
					v("span", Ao, S(I.value.workspace_id), 1),
					n[18] ||= v("span", null, "·", -1),
					v("span", null, [n[17] ||= O(" 管理母号： ", -1), I.value.manager_account.id ? (r(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn",
						onClick: n[5] ||= (t) => e.callbacks.openAccountDetail(I.value.manager_account.id)
					}, S(I.value.manager_account.email || `#${I.value.manager_account.id}`), 1)) : (r(), D("span", jo, S(I.value.manager_account.email || "—"), 1))]),
					v("span", { class: E(["tm-badge", ne(m(le)(I.value.role))]) }, S(m(Z)(I.value.role)), 3),
					I.value.manager_account.archived ? (r(), D("span", Mo, "已归档")) : d("", !0),
					n[19] ||= v("span", null, "·", -1),
					v("span", null, " 权限核验：" + S(R.value ? e.callbacks.formatDateTime(R.value) : "待核验"), 1)
				])
			])]), v("div", No, [
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--primary",
					disabled: U.value,
					title: re.value,
					onClick: n[6] ||= (e) => o("open-join", I.value)
				}, " 加入账号 ", 8, Po),
				v("button", {
					type: "button",
					class: "tm-btn",
					disabled: !W.value?.enabled,
					title: ie.value,
					onClick: n[7] ||= (e) => o("open-external-invite", I.value)
				}, " 邀请外部账号 ", 8, Fo),
				v("button", {
					type: "button",
					class: "tm-btn",
					disabled: ae.value,
					title: "同步工作区成员、邀请与席位",
					onClick: n[8] ||= (e) => void se()
				}, S(p.value || I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? "同步中…" : "同步"), 9, Io),
				v("details", Lo, [n[20] ||= v("summary", { "aria-label": "工作区更多操作" }, "···", -1), v("div", Ro, [
					v("button", {
						type: "button",
						onClick: ue
					}, "查看相关任务"),
					v("button", {
						type: "button",
						onClick: Q
					}, "设置别名与人数上限"),
					v("button", {
						type: "button",
						onClick: _e
					}, "更换管理母号"),
					v("button", {
						type: "button",
						disabled: y.value || (L.value ? !L.value.reverify.enabled : !1),
						onClick: n[9] ||= (e) => void ce()
					}, S(y.value ? "权限核验提交中…" : "重新核验权限"), 9, zo)
				])])
			])]), v("div", Bo, [
				v("div", Vo, [
					n[21] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "已确认成员")], -1),
					v("div", { class: E(["tm-fact-tile__value", { "is-null": I.value.confirmed_member_count === null }]) }, S(m(ke)(I.value.confirmed_member_count, "待同步")), 3),
					n[22] ||= v("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
				]),
				v("div", Ho, [
					n[23] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "待接受邀请")], -1),
					v("div", { class: E(["tm-fact-tile__value", { "is-null": I.value.pending_invite_count === null }]) }, S(m(ke)(I.value.pending_invite_count, "待同步")), 3),
					n[24] ||= v("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
				]),
				v("div", Uo, [
					n[25] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "本系统处理中")], -1),
					v("div", Wo, S(m(ke)(I.value.processing_count, "—")), 1),
					n[26] ||= v("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
				]),
				v("div", Go, [
					n[27] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "同步状态")], -1),
					v("div", Ko, [v("span", { class: E(["tm-badge", ne(m(fe)(I.value.last_sync_status))]) }, [I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? (r(), D("span", qo)) : d("", !0), O(" " + S(m(de)(I.value.last_sync_status)), 1)], 2)]),
					v("div", Jo, S(I.value.last_synced_at ? e.callbacks.formatDateTime(I.value.last_synced_at) : "待同步"), 1)
				]),
				v("div", Yo, [
					v("div", Xo, [n[28] ||= v("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), oe.value ? (r(), D("span", {
						key: 0,
						class: E(["tm-badge", ne(oe.value.tone)])
					}, " 加入前核算容量 ", 2)) : d("", !0)]),
					v("div", Zo, [v("span", null, " 已占待预检 / 有效上限 " + S(m(ke)(m(X)(I.value), "未设置")), 1), n[29] ||= v("span", null, " 可用余量待预检 ", -1)]),
					v("div", Qo, [v("span", null, "已购 " + S(m(ke)(I.value.purchased_seats, "未返回", " 席")), 1), v("span", null, "本地上限 " + S(m(ke)(I.value.planned_member_limit, "未设置", " 人")), 1)])
				])
			])])) : u.value ? (r(), D("section", $o, [...n[30] ||= [v("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [v("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), v("strong", null, "正在加载工作区详情…")], -1)]])) : d("", !0),
			v("div", es, [v("div", ts, [v("button", {
				type: "button",
				role: "tab",
				class: E(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: n[10] ||= (e) => o("update:section", "members")
			}, [n[31] ||= v("span", null, "成员", -1), v("span", rs, S(I.value ? m(ke)(I.value.confirmed_member_count, "待同步") : "—"), 1)], 10, ns), v("button", {
				type: "button",
				role: "tab",
				class: E(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: n[11] ||= (e) => o("update:section", "invitations")
			}, [n[32] ||= v("span", null, "邀请", -1), v("span", as, [I.value ? (r(), D(h, { key: 0 }, [O(S((I.value.processing_count ?? 0) > 0 ? `${m(ke)(I.value.pending_invite_count, "待同步")} · 处理中 ${I.value.processing_count}` : m(ke)(I.value.pending_invite_count, "待同步")), 1)], 64)) : (r(), D(h, { key: 1 }, [O("—")], 64))])], 10, is)])]),
			k.value.length ? (r(), D("div", os, [v("div", ss, [(r(!0), D(h, null, s(k.value, (t) => (r(), D("div", {
				key: `${t.receipt.task_id}:${t.receipt.run_id}`,
				class: "tm-row-actions"
			}, [
				v("span", null, S(t.label), 1),
				v("span", { class: E(["tm-badge", ne(m(we)(t.status))]) }, S(m(Ce)(t.status)), 3),
				v("button", {
					type: "button",
					class: "tm-link-btn",
					onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
				}, " 查看任务 #" + S(t.receipt.task_id) + " 及逐项结果 ", 9, cs),
				t.progressError ? (r(), D("span", ls, "任务进度暂不可读取，" + S(t.progressError), 1)) : d("", !0)
			]))), 128))])])) : d("", !0),
			e.section === "members" ? (r(), _(ro, {
				key: 6,
				ref_key: "membersTabRef",
				ref: te,
				api: e.api,
				"team-id": e.teamId,
				team: I.value,
				visible: e.visible && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: be,
				onMemberLeaveAccepted: xe
			}, null, 8, [
				"api",
				"team-id",
				"team",
				"visible",
				"callbacks"
			])) : (r(), _(wi, {
				key: 7,
				ref_key: "invitationsTabRef",
				ref: w,
				api: e.api,
				"team-id": e.teamId,
				visible: e.visible && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: n[12] ||= (e) => void q({ silent: !0 }),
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
}), ds = ["aria-busy"], fs = { class: "tm-dialog__head" }, ps = { class: "tm-dialog__desc" }, ms = { class: "tm-mono" }, hs = ["disabled"], gs = { class: "tm-banner tm-banner--info" }, _s = { class: "tm-banner__copy" }, vs = { class: "tm-field" }, ys = ["placeholder", "disabled"], bs = { class: "tm-field__hint" }, xs = { class: "tm-field" }, Ss = ["disabled"], Cs = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, ws = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ts = { class: "tm-banner__copy" }, Es = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Ds = { class: "tm-field__hint" }, Os = { class: "tm-dialog__foot-right" }, ks = ["disabled"], As = ["disabled"], js = /* @__PURE__ */ n({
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
		let n = e, i = t, s = b(() => n.open && n.visible), c = T();
		L(c, () => s.value, () => n.visible);
		let l = T(""), u = T(""), f = T(!1), p = T(""), m = T(!1), g = 0;
		a([() => n.open, () => n.team?.id], () => {
			++g, f.value = !1, p.value = "", m.value = !1;
		}, { flush: "sync" }), ee(() => {
			++g;
		});
		let _ = b(() => {
			let e = n.team?.purchased_seats;
			return e == null || !Number.isFinite(e) ? "未返回" : `已购 ${e} 席`;
		});
		function x() {
			l.value = n.team?.display_name ?? "", u.value = n.team?.planned_member_limit !== null && n.team?.planned_member_limit !== void 0 ? String(n.team.planned_member_limit) : "", p.value = "", m.value = !1;
		}
		a([
			() => n.open,
			() => n.team?.id,
			() => n.team?.revision
		], ([e]) => {
			e && x();
		}, { immediate: !0 });
		function C() {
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
			if (!n.open || !e || f.value) return;
			p.value = "", m.value = !1;
			let t = l.value.trim();
			if (t.length > 120) {
				p.value = "工作区别名不能超过 120 个字符";
				return;
			}
			let r = C();
			if (!r.ok) {
				p.value = r.message;
				return;
			}
			let a = g, o = () => a === g && n.open && n.team?.id === e.id;
			f.value = !0;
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
						m.value = !0, p.value = "工作区状态已变更（版本冲突），请关闭后刷新最新信息再重新编辑", i("conflict");
						return;
					}
					p.value = e.message || J(e.code);
				} else p.value = e instanceof Error ? e.message : "保存工作区设置失败";
			} finally {
				o() && (f.value = !1);
			}
		}
		function E() {
			f.value || i("close");
		}
		function k(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && E();
		}
		return (t, n) => (r(), D("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamEditDialogTitle",
			"aria-busy": f.value,
			onCancel: y(E, ["prevent"]),
			onClick: k
		}, [v("div", fs, [v("div", null, [
			n[3] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			n[4] ||= v("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			v("p", ps, [e.team ? (r(), D(h, { key: 0 }, [
				n[2] ||= O(" 工作区：", -1),
				v("strong", ms, S(e.team.workspace_id), 1),
				O(" · 远端名称「" + S(e.team.name || "未返回") + "」 ", 1)
			], 64)) : d("", !0)])
		]), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: f.value,
			onClick: E
		}, " × ", 8, hs)]), v("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: y(w, ["prevent"])
		}, [
			v("div", gs, [v("div", _s, [
				v("span", null, [n[5] ||= O(" 当前远端已购席位：", -1), v("strong", null, S(_.value), 1)]),
				n[6] ||= v("span", null, "·", -1),
				n[7] ||= v("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			v("label", vs, [
				n[8] ||= v("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[0] ||= (e) => l.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: f.value
				}, null, 8, ys), [[te, l.value]]),
				v("span", bs, " 留空将清除自定义别名，恢复展示远端工作区名称「" + S(e.team?.name || "未返回") + "」。 ", 1)
			]),
			v("label", xs, [
				n[9] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				o(v("input", {
					"onUpdate:modelValue": n[1] ||= (e) => u.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: f.value
				}, null, 8, Ss), [[te, u.value]]),
				n[10] ||= v("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (r(), D("div", Cs, [...n[11] ||= [v("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : d("", !0),
			p.value ? (r(), D("div", ws, [v("div", Ts, S(p.value), 1)])) : d("", !0),
			v("div", Es, [v("span", Ds, [e.team ? (r(), D(h, { key: 0 }, [O("当前修订版本 v" + S(e.team.revision), 1)], 64)) : d("", !0)]), v("div", Os, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: f.value,
				onClick: E
			}, S(m.value ? "关闭并刷新" : "取消"), 9, ks), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: f.value || !e.team
			}, S(f.value ? "保存中…" : "保存修改"), 9, As)])])
		], 32)], 40, ds));
	}
}), Ms = ["aria-busy"], Ns = { class: "tm-dialog__head" }, Ps = { class: "tm-dialog__desc" }, Fs = { class: "tm-field" }, Is = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Ls = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Rs = { class: "tm-banner__copy" }, zs = { class: "tm-dialog__foot" }, Bs = { class: "tm-dialog__foot-right" }, Vs = ["disabled"], Hs = /* @__PURE__ */ n({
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
		let n = e, i = t, s = T(), c = b(() => n.open && n.visible);
		L(s, () => c.value, () => n.visible);
		let l = T(""), u = T(!1), f = T(""), p = T(!1), g = 0, _ = null;
		function x() {
			++g, _?.abort(), _ = null, u.value = !1, f.value = "", p.value = !1;
		}
		a([
			() => n.open,
			() => n.team?.id,
			() => n.visible
		], ([e, t], n) => {
			x(), e && (n?.[0] !== e || n?.[1] !== t) && (l.value = "");
		}, { flush: "sync" }), ee(x);
		async function C() {
			let e = n.team;
			if (!c.value || !e || u.value) return;
			let t = l.value.trim();
			if (f.value = "", p.value = !1, t.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(t)) {
				f.value = "请输入有效的邮箱地址", p.value = !0;
				return;
			}
			let r = g, a = new AbortController();
			_ = a;
			let o = () => r === g && c.value && n.team?.id === e.id && !a.signal.aborted;
			u.value = !0;
			try {
				let r = await n.api.inviteExternal(e.id, { email: t }, a.signal);
				if (!o()) return;
				let { occupied_count: s, effective_limit: c, additional_required: l } = r.capacity, u = "外部邀请请求已受理，可在邀请列表查看发送进度";
				s === null || c === null || l === null ? u = "外部邀请请求已受理，等待同步核对工作区人数与可用名额" : l > 0 && s + l > c && (u = `外部邀请请求已受理，当前占用 ${s} 人，上限 ${c} 人，名额不足，等待可用名额`), i("notify", u), i("submitted", r, e.id), i("close");
			} catch (e) {
				if (!o()) return;
				f.value = e instanceof Error ? e.message : "外部邀请请求提交失败，请重试", p.value = e instanceof I && e.field === "email";
			} finally {
				o() && (u.value = !1), _ === a && (_ = null);
			}
		}
		function w() {
			x(), i("close");
		}
		function E(e) {
			let t = s.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && w();
		}
		return (t, n) => (r(), D("dialog", {
			ref_key: "dialogRef",
			ref: s,
			class: "tm-dialog",
			"aria-labelledby": "teamExternalInviteDialogTitle",
			"aria-busy": u.value,
			onCancel: y(w, ["prevent"]),
			onClick: E
		}, [
			v("div", Ns, [v("div", null, [
				n[1] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				n[2] ||= v("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				v("p", Ps, [e.team ? (r(), D(h, { key: 0 }, [O("邀请加入「" + S(m(Y)(e.team)) + "」", 1)], 64)) : d("", !0)])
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
				onSubmit: y(C, ["prevent"])
			}, [
				n[5] ||= v("div", { class: "tm-banner tm-banner--info" }, [v("div", { class: "tm-banner__copy" }, " 此邮箱将标记为外部账号，非本系统管理。邀请由对方自行接受。 ")], -1),
				v("label", Fs, [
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
						"aria-describedby": f.value ? "teamExternalInviteError" : "teamExternalInviteHint"
					}, null, 8, Is), [[te, l.value]]),
					n[4] ||= v("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				f.value ? (r(), D("div", Ls, [v("div", Rs, S(f.value), 1)])) : d("", !0)
			], 32),
			v("div", zs, [n[6] ||= v("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), v("div", Bs, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: w
			}, "取消"), v("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: u.value || !e.team
			}, S(u.value ? "提交中…" : "发送邀请"), 9, Vs)])])
		], 40, Ms));
	}
}), Us = ["aria-busy"], Ws = { class: "tm-dialog__head" }, Gs = { class: "tm-dialog__kicker" }, Ks = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, qs = { class: "tm-mono" }, Js = { class: "tm-dialog__desc" }, Ys = { class: "tm-mono" }, Xs = ["disabled"], Zs = {
	key: 0,
	class: "tm-dialog__body"
}, Qs = {
	key: 0,
	class: "tm-field"
}, $s = ["value", "disabled"], ec = { value: "" }, tc = ["value"], nc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, rc = { class: "tm-banner__copy" }, ic = {
	key: 1,
	class: "tm-banner tm-banner--info",
	role: "status"
}, ac = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, oc = { class: "tm-banner__copy" }, sc = { class: "tm-field" }, cc = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, lc = { class: "tm-field__label" }, uc = { class: "tm-field__hint" }, dc = { class: "tm-preview-grid" }, fc = { class: "tm-preview-stat is-highlight" }, pc = { class: "tm-preview-stat" }, mc = { class: "tm-preview-stat" }, hc = { class: "tm-preview-stat" }, gc = { class: "tm-preview-stat" }, _c = { class: "tm-preview-stat" }, vc = { class: "tm-preview-stat" }, yc = { class: "tm-seat-meter__head" }, bc = { class: "tm-badge tm-badge--neutral" }, xc = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, Sc = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, Cc = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, wc = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Tc = ["disabled"], Ec = ["disabled"], Dc = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, Oc = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, kc = { class: "tm-banner__copy" }, Ac = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, jc = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, Mc = {
	key: 4,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, Nc = { class: "tm-banner__copy" }, Pc = {
	key: 5,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Fc = { class: "tm-banner__copy" }, Ic = {
	key: 1,
	class: "tm-dialog__body"
}, Lc = { class: "tm-preview-grid" }, Rc = { class: "tm-preview-stat" }, zc = { class: "tm-preview-stat is-highlight" }, Bc = { class: "tm-preview-stat" }, Vc = { class: "tm-preview-stat" }, Hc = { class: "tm-preview-stat" }, Uc = ["disabled"], Wc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Gc = { class: "tm-banner__copy" }, Kc = ["aria-busy"], qc = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Jc = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Yc = { class: "tm-cell-primary" }, Xc = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Zc = { class: "tm-cell-sub" }, Qc = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, $c = ["onClick"], el = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, tl = ["disabled"], nl = { class: "tm-field__hint tm-tabular" }, rl = ["disabled"], il = { class: "tm-dialog__foot" }, al = { class: "tm-dialog__foot-right" }, ol = ["disabled"], sl = ["disabled"], cl = { class: "tm-field__hint" }, ll = { class: "tm-dialog__foot-right" }, ul = /* @__PURE__ */ n({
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
		let n = e, i = t, c = T();
		L(c, () => n.open && n.visible, () => n.visible);
		let l = T("preview"), u = T([]), f = T(!1), p = T(""), _ = T(""), x = T(null), C = T(null), w = T(!1), k = T(""), A = T(""), j = T(!1), M = T(""), N = T(!1), P = T(""), F = T(""), R = T(null), z = T(null), B = T(!1), ne = T(""), V = null, H = null, U = null, re = null, W = 0, ie = b(() => n.open && n.visible), ae = b(() => !n.initialTeam), oe = b(() => x.value?.id || _.value || n.target?.targetTeamId || ""), G = b(() => C.value?.counts.eligible_count ?? 0), K = b(() => N.value || j.value || w.value || !x.value || !C.value ? !1 : C.value.capacity.can_submit && G.value > 0), q = b(() => {
			let e = C.value?.capacity;
			return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
		}), se = b(() => {
			let e = C.value?.capacity;
			if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
			let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
			return Math.min(Math.max(0, 100 - q.value), Math.max(0, t));
		}), Y = b(() => {
			let e = C.value?.capacity;
			return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
		}), X = b(() => {
			let e = C.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
			return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
		}), ce = b(() => {
			let e = C.value?.capacity;
			return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
		}), Z = b(() => z.value?.page ?? 1), le = b(() => Math.max(1, Math.ceil((z.value?.total ?? R.value?.counts.unique_count ?? 0) / (z.value?.page_size ?? 20))));
		function ue(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function de() {
			V && (V.abort(), V = null, f.value = !1), H && (H.abort(), H = null, w.value = !1), U && (U.abort(), U = null, B.value = !1), re && (re.abort(), re = null, j.value = !1);
		}
		function fe() {
			W++, de(), l.value = "preview", u.value = [], f.value = !1, p.value = "", _.value = "", x.value = null, C.value = null, w.value = !1, k.value = "", A.value = "", j.value = !1, M.value = "", N.value = !1, P.value = "", F.value = "", R.value = null, z.value = null, B.value = !1, ne.value = "";
		}
		function pe() {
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
		async function me(e) {
			let t = pe();
			if (!ie.value || !e || !t) return;
			H && H.abort();
			let r = new AbortController();
			H = r, w.value = !0, k.value = "";
			try {
				let i = await n.api.previewJoin(e, t, r.signal);
				if (r.signal.aborted || !ie.value) return;
				C.value = i;
			} catch (e) {
				if (ue(e) || r.signal.aborted) return;
				C.value = null, k.value = e instanceof I || e instanceof Error ? e.message : "生成加入预览失败";
			} finally {
				H === r && (H = null, w.value = !1);
			}
		}
		async function he(e) {
			if (!e) return;
			_.value = e;
			let t = u.value.find((t) => t.id === e);
			if (t) {
				x.value = t, await me(e);
				return;
			}
			V && V.abort();
			let r = new AbortController();
			V = r, f.value = !0, p.value = "";
			try {
				let t = await n.api.detail(e, r.signal);
				if (r.signal.aborted || !ie.value) return;
				x.value = t.team, await me(t.team.id);
			} catch (e) {
				if (ue(e) || r.signal.aborted) return;
				p.value = e instanceof I || e instanceof Error ? e.message : "获取目标 Team 信息失败";
			} finally {
				V === r && (V = null, f.value = !1);
			}
		}
		async function ge() {
			if (!ie.value) return;
			V && V.abort();
			let e = new AbortController();
			V = e, f.value = !0, p.value = "";
			try {
				let t = await n.api.list({
					page: 1,
					page_size: 50,
					include_facets: "0"
				}, e.signal);
				if (e.signal.aborted || !ie.value) return;
				u.value = t.items, t.items.length === 1 && (_.value = t.items[0].id, x.value = t.items[0], await me(t.items[0].id));
			} catch (t) {
				if (ue(t) || e.signal.aborted) return;
				p.value = t instanceof I || t instanceof Error ? t.message : "加载可选 Team 列表失败";
			} finally {
				V === e && (V = null, f.value = !1);
			}
		}
		async function Q() {
			fe(), ie.value && n.target && (n.initialTeam ? (x.value = n.initialTeam, _.value = n.initialTeam.id, await me(n.initialTeam.id)) : n.target.targetTeamId ? await he(n.target.targetTeamId) : await ge());
		}
		function _e(e) {
			if (j.value || N.value) return;
			let t = e.target.value;
			C.value = null, k.value = "", P.value = "", F.value = "", t ? he(t) : (_.value = "", x.value = null);
		}
		async function ve() {
			if (!ie.value || !x.value || j.value) return;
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
			let r = x.value.id, a = x.value.revision, o = W, s = new AbortController();
			re = s;
			let c = () => !s.signal.aborted && o === W && ie.value && x.value?.id === r && _.value === r;
			j.value = !0;
			try {
				let e = await n.api.updateTeam(r, {
					expected_revision: a,
					planned_member_limit: t
				}, s.signal);
				if (!c()) return;
				if (e.team.id !== r) throw Error("保存响应的工作区与当前目标不一致，请刷新后重试");
				x.value = e.team;
				let o = u.value.findIndex((t) => t.id === e.team.id);
				o >= 0 && u.value.splice(o, 1, e.team), i("teamUpdated", e.team), i("notify", "本地计划人数上限已更新，正在重新核算席位"), await me(r);
			} catch (e) {
				if (ue(e) || !c()) return;
				M.value = e instanceof I || e instanceof Error ? e.message : "设置本地计划人数上限失败";
			} finally {
				re === s && (re = null, j.value = !1);
			}
		}
		async function ye() {
			if (!K.value || !x.value || !C.value) return;
			let e = pe();
			if (!e) return;
			let t = x.value.id, r = W;
			N.value = !0, P.value = "", F.value = "";
			try {
				let a = await n.api.submitJoin(t, e);
				if (i("submitted", a, t), r !== W) return;
				R.value = a, l.value = "receipt", i("notify", "批量加入请求已持久受理，逐项结果见回执。实际入组结果可在邀请列表或任务中心追踪。"), await be(1);
			} catch (e) {
				if (r !== W) return;
				if (e instanceof I) {
					if (e.status === 409 && (e.code === "team_revision_conflict" || e.code === "revision_conflict")) {
						F.value = "工作区状态已变更，已自动重新核算最新席位与名单，请二次确认后提交。", await he(t);
						return;
					}
					if (e.status === 409 && e.code === "team_limit_required") {
						F.value = "需要先配置本地计划人数上限，已重新加载席位核算。", await me(t);
						return;
					}
					P.value = e.message || J(e.code);
				} else P.value = e instanceof Error ? e.message : "发起加入请求失败";
			} finally {
				r === W && (N.value = !1);
			}
		}
		async function be(e) {
			if (!ie.value || !R.value || B.value || e < 1 || z.value && e > le.value) return;
			let t = R.value.team_id, r = R.value.id;
			U && U.abort();
			let i = new AbortController();
			U = i, B.value = !0, ne.value = "";
			try {
				let a = await n.api.getJoinRequest(t, r, {
					page: e,
					page_size: z.value?.page_size ?? 20
				}, i.signal);
				if (i.signal.aborted || !ie.value || R.value?.id !== r) return;
				R.value = a.request, z.value = a;
			} catch (e) {
				if (ue(e) || i.signal.aborted) return;
				ne.value = e instanceof Error ? e.message : "加载回执明细失败";
			} finally {
				U === i && (U = null, B.value = !1);
			}
		}
		pr({
			visible: () => ie.value && l.value === "receipt",
			shouldPoll: () => !!(R.value && [
				"preparing",
				"queued",
				"running",
				"waiting"
			].includes(R.value.status)),
			onPoll: () => be(Z.value)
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
			return e === "preparing" ? "正在准备" : Ce(e);
		}
		function Te() {
			N.value || j.value || (de(), i("close"));
		}
		function Ee(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Te();
		}
		return a(() => [
			n.open,
			n.initialTeam?.id,
			n.target
		], () => {
			n.open ? (fe(), n.visible && Q()) : (W++, de(), N.value = !1);
		}, { immediate: !0 }), a(() => n.visible, (e) => {
			e ? n.open && (l.value === "receipt" && R.value || (x.value ? C.value || me(x.value.id) : Q())) : de();
		}), ee(() => {
			W++, de();
		}), (t, n) => (r(), D("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": N.value || j.value || w.value || B.value,
			onCancel: y(Te, ["prevent"]),
			onClick: Ee
		}, [
			v("div", Ws, [v("div", null, [
				v("p", Gs, S(l.value === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				v("h3", Ks, [O(S(l.value === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), l.value === "receipt" && R.value ? (r(), D(h, { key: 0 }, [v("span", qs, "#" + S(R.value.id), 1), v("span", {
					class: E(["tm-badge", `tm-badge--${m(we)(R.value.status)}`]),
					role: "status"
				}, S(Se(R.value.status)), 3)], 64)) : d("", !0)]),
				v("p", Js, [x.value ? (r(), D(h, { key: 0 }, [
					n[7] ||= O(" 目标工作区：", -1),
					v("strong", null, S(x.value.display_name || x.value.name || x.value.workspace_id), 1),
					n[8] ||= O(" （", -1),
					v("span", Ys, S(x.value.workspace_id), 1),
					n[9] ||= O("） ", -1)
				], 64)) : (r(), D(h, { key: 1 }, [O(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: N.value || j.value,
				onClick: Te
			}, " × ", 8, Xs)]),
			l.value === "preview" ? (r(), D("div", Zs, [
				ae.value ? (r(), D("div", Qs, [
					n[10] ||= v("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
					v("select", {
						value: _.value,
						disabled: f.value || N.value || j.value,
						"aria-label": "选择目标 Team",
						onChange: _e
					}, [v("option", ec, S(f.value ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (r(!0), D(h, null, s(u.value, (e) => (r(), D("option", {
						key: e.id,
						value: e.id
					}, S(e.display_name || e.name || e.workspace_id) + "（" + S(e.workspace_id) + " · 成员 " + S(m(ke)(e.confirmed_member_count, "待同步")) + "） ", 9, tc))), 128))], 40, $s),
					p.value ? (r(), D("div", nc, [v("div", rc, S(p.value), 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: n[0] ||= (t) => e.target?.targetTeamId ? he(e.target.targetTeamId) : ge()
					}, " 重试 ")])) : d("", !0)
				])) : d("", !0),
				w.value ? (r(), D("div", ic, [...n[11] ||= [v("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : d("", !0),
				k.value ? (r(), D("div", ac, [v("div", oc, S(k.value), 1), oe.value ? (r(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: n[1] ||= (e) => me(oe.value)
				}, " 重新核算 ")) : d("", !0)])) : d("", !0),
				C.value ? (r(), D(h, { key: 3 }, [
					v("section", sc, [v("div", cc, [v("span", lc, " 本次选定名单拆解（去重共 " + S(C.value.counts.unique_count) + " 个） ", 1), v("span", uc, " 最近同步：" + S(C.value.team_last_synced_at ? e.formatDateTime(C.value.team_last_synced_at) : "尚未同步"), 1)]), v("div", dc, [
						v("div", fc, [n[12] ||= v("span", null, "新加入目标", -1), v("strong", null, S(C.value.counts.new_count), 1)]),
						v("div", pc, [n[13] ||= v("span", null, "已有邀请直接续接", -1), v("strong", null, S(C.value.counts.resume_invite_count), 1)]),
						v("div", mc, [n[14] ||= v("span", null, "已是成员跳过", -1), v("strong", null, S(C.value.counts.already_member_count), 1)]),
						v("div", hc, [n[15] ||= v("span", null, "同 Team 执行可复用", -1), v("strong", null, S(C.value.counts.same_team_active_count), 1)]),
						v("div", gc, [n[16] ||= v("span", null, "已属其他Team跳过", -1), v("strong", null, S(C.value.counts.another_team_count), 1)]),
						v("div", _c, [n[17] ||= v("span", null, "缺认证材料跳过", -1), v("strong", null, S(C.value.counts.missing_auth_count), 1)]),
						v("div", vc, [n[18] ||= v("span", null, "账号不可用或身份变化", -1), v("strong", null, S(C.value.counts.unavailable_count), 1)])
					])]),
					v("section", { class: E(["tm-seat-meter", ce.value]) }, [
						v("div", yc, [n[19] ||= v("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), v("span", bc, " 依据：" + S(m(Oe)(C.value.capacity.basis)), 1)]),
						v("div", xc, [v("div", {
							class: "tm-seat-meter__fill",
							style: g({ width: `${q.value}%` })
						}, null, 4), v("div", {
							class: "tm-seat-meter__fill--added",
							style: g({ width: `${se.value}%` })
						}, null, 4)]),
						v("div", Sc, [v("span", null, [
							n[20] ||= O(" 已购席位：", -1),
							v("strong", null, S(m(ke)(C.value.capacity.purchased_seats, "未返回", " 席")), 1),
							n[21] ||= O(" · 本地计划上限：", -1),
							v("strong", null, S(C.value.capacity.planned_member_limit !== null && C.value.capacity.planned_member_limit !== void 0 ? `${C.value.capacity.planned_member_limit} 人` : "未设置"), 1)
						]), v("span", null, [
							n[22] ||= O(" 当前占用：", -1),
							v("strong", null, S(m(ke)(C.value.capacity.occupied_count, "待同步", " 席")), 1),
							n[23] ||= O(" · 本次新增占席：", -1),
							v("strong", null, S(m(ke)(C.value.capacity.additional_required, "待同步", " 席")), 1),
							n[24] ||= O(" · 提交后剩余：", -1),
							v("strong", null, S(m(ke)(Y.value, "待同步", " 席")), 1)
						])])
					], 2),
					C.value.capacity.blocking_reason_code === "team_limit_required" ? (r(), D("div", Cc, [
						n[25] ||= v("div", { class: "tm-banner__copy" }, [v("strong", null, "需先设置本地计划人数上限："), v("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
						v("div", wc, [o(v("input", {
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
						}, null, 8, Tc), [[te, A.value]]), v("button", {
							type: "button",
							class: "tm-btn tm-btn--primary tm-btn--sm",
							disabled: j.value,
							onClick: ve
						}, S(j.value ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, Ec)]),
						M.value ? (r(), D("span", Dc, S(M.value), 1)) : d("", !0)
					])) : !C.value.capacity.can_submit && C.value.capacity.blocking_reason_code ? (r(), D("div", Oc, [v("div", kc, S(m(J)(C.value.capacity.blocking_reason_code)), 1)])) : d("", !0),
					X.value ? (r(), D("div", Ac, [...n[26] ||= [v("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : d("", !0),
					C.value.requires_sync ? (r(), D("div", jc, [...n[27] ||= [v("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : d("", !0)
				], 64)) : d("", !0),
				F.value ? (r(), D("div", Mc, [v("div", Nc, S(F.value), 1)])) : d("", !0),
				P.value ? (r(), D("div", Pc, [v("div", Fc, S(P.value), 1)])) : d("", !0)
			])) : R.value ? (r(), D("div", Ic, [
				v("div", Lc, [
					v("div", Rc, [n[28] ||= v("span", null, "待处理", -1), v("strong", null, S(R.value.counts.pending_count), 1)]),
					v("div", zc, [n[29] ||= v("span", null, "已受理（含复用）", -1), v("strong", null, S(R.value.counts.accepted_count), 1)]),
					v("div", Bc, [n[30] ||= v("span", null, "复用进行中", -1), v("strong", null, S(R.value.counts.reused_count), 1)]),
					v("div", Vc, [n[31] ||= v("span", null, "跳过", -1), v("strong", null, S(R.value.counts.skipped_count), 1)]),
					v("div", Hc, [n[32] ||= v("span", null, "受理失败", -1), v("strong", null, S(R.value.counts.failed_count), 1)])
				]),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: B.value,
					onClick: n[3] ||= (e) => be(Z.value)
				}, S(B.value ? "正在刷新回执…" : "刷新回执"), 9, Uc),
				ne.value ? (r(), D("div", Wc, [v("div", Gc, S(ne.value), 1)])) : d("", !0),
				v("div", {
					class: "tm-candidate-list",
					style: { "max-height": "280px" },
					"aria-busy": B.value
				}, [z.value?.items.length ? d("", !0) : (r(), D("div", qc, " 当前页暂无明细条目。 ")), (r(!0), D(h, null, s(z.value?.items ?? [], (e) => (r(), D("div", {
					key: e.ordinal,
					class: "tm-candidate-row"
				}, [v("div", Jc, [v("div", Yc, [n[33] ||= v("span", null, "目标账号", -1), v("span", Xc, S(e.account_id ? `#${e.account_id}` : `目标 ${e.ordinal + 1}`), 1)]), v("div", Zc, S(e.message || (e.reason_code ? m(J)(e.reason_code) : "等待后台处理")), 1)]), v("div", Qc, [v("span", { class: E(["tm-badge", `tm-badge--${xe(e.acceptance_status).tone}`]) }, S(xe(e.acceptance_status).label), 3), e.task_id ? (r(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: (t) => i("openTask", e.task_id, e.run_id)
				}, " 查看任务 ", 8, $c)) : d("", !0)])]))), 128))], 8, Kc),
				le.value > 1 ? (r(), D("div", el, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Z.value <= 1 || B.value,
						onClick: n[4] ||= (e) => be(Z.value - 1)
					}, " 上一页 ", 8, tl),
					v("span", nl, " 第 " + S(Z.value) + " / " + S(le.value) + " 页（共 " + S(z.value?.total ?? R.value.counts.unique_count) + " 条） ", 1),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Z.value >= le.value || B.value,
						onClick: n[5] ||= (e) => be(Z.value + 1)
					}, " 下一页 ", 8, rl)
				])) : d("", !0)
			])) : d("", !0),
			v("div", il, [l.value === "preview" ? (r(), D(h, { key: 0 }, [n[34] ||= v("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), v("div", al, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: N.value || j.value,
				onClick: Te
			}, " 取消 ", 8, ol), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !K.value,
				onClick: ye
			}, S(N.value ? "正在受理…" : "确认发起加入"), 9, sl)])], 64)) : (r(), D(h, { key: 1 }, [v("span", cl, " 共请求 " + S(R.value?.counts.requested_count ?? 0) + " 个目标账号 ", 1), v("div", ll, [oe.value ? (r(), D("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: n[6] ||= (e) => i("openTeamDetail", oe.value)
			}, " 进入 Team 邀请列表追踪 ")) : d("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: Te
			}, " 完成并关闭 ")])], 64))])
		], 40, Us));
	}
}), dl = ["aria-busy"], fl = { class: "tm-dialog__head" }, pl = ["disabled"], ml = {
	key: 0,
	class: "tm-cell-stack"
}, hl = { class: "tm-field__hint tm-mono" }, gl = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, _l = { class: "tm-banner__copy" }, vl = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, yl = { class: "tm-dialog__foot-right" }, bl = ["disabled"], xl = ["disabled"], Sl = /* @__PURE__ */ n({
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
		let n = e, i = t, o = T(), s = b(() => n.open && n.visible);
		L(o, () => s.value, () => n.visible);
		let c = T(!1), l = T(""), u = T(!1), f = 0, p = null;
		function h() {
			f += 1, p?.abort(), p = null, c.value = !1, l.value = "", u.value = !1;
		}
		a([
			() => n.open,
			() => n.team?.id,
			() => n.visible
		], h, { flush: "sync" }), ee(h);
		function g() {
			c.value || (h(), i("close"));
		}
		async function _() {
			let e = n.team;
			if (!s.value || !e || c.value || u.value) return;
			let t = f, r = new AbortController();
			p = r, c.value = !0, l.value = "";
			let a = () => f === t && s.value && n.team?.id === e.id && !r.signal.aborted;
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
		function x(e) {
			let t = o.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(!n.width && !n.height || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && g();
		}
		return (t, n) => (r(), D("dialog", {
			ref_key: "dialogRef",
			ref: o,
			class: "tm-dialog",
			"aria-labelledby": "teamDeleteTitle",
			"aria-describedby": "teamDeleteScope",
			"aria-busy": c.value,
			onCancel: y(g, ["prevent"]),
			onClick: x
		}, [v("div", fl, [n[0] ||= v("div", null, [v("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), v("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: c.value,
			onClick: g
		}, "×", 8, pl)]), v("form", {
			class: "tm-dialog__body",
			onSubmit: y(_, ["prevent"])
		}, [
			e.team ? (r(), D("div", ml, [v("strong", null, S(m(Y)(e.team)), 1), v("span", hl, S(e.team.workspace_id), 1)])) : d("", !0),
			n[2] ||= v("div", { class: "tm-banner tm-banner--warning" }, [v("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, "将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。")], -1),
			l.value ? (r(), D("div", gl, [v("div", _l, S(l.value), 1)])) : d("", !0),
			v("div", vl, [n[1] ||= v("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), v("div", yl, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: c.value,
				onClick: g
			}, S(u.value ? "关闭并刷新" : "取消"), 9, bl), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: c.value || !e.team || u.value
			}, S(c.value ? "删除中…" : "确认删除"), 9, xl)])])
		], 32)], 40, dl));
	}
}), Cl = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, wl = { class: "ui-list-count" }, Tl = { key: 0 }, El = { class: "tm-search-box" }, Dl = ["disabled"], Ol = ["disabled"], kl = {
	key: 0,
	class: "ui-list-bulkbar"
}, Al = { class: "ui-list-bulkbar__count" }, jl = ["aria-busy"], Ml = {
	scope: "col",
	class: "ui-col-check"
}, Nl = [
	"checked",
	"indeterminate",
	"disabled"
], Pl = { scope: "col" }, Fl = { scope: "col" }, Il = { class: "list-filter-options" }, Ll = { class: "list-filter-option" }, Rl = ["checked"], zl = [
	"value",
	"checked",
	"onChange"
], Bl = { key: 0 }, Vl = { class: "list-filter-actions" }, Hl = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, Ul = {
	scope: "col",
	title: "远端待接受的邀请数"
}, Wl = { scope: "col" }, Gl = { scope: "col" }, Kl = { scope: "col" }, ql = { class: "list-filter-options" }, Jl = { class: "list-filter-option" }, Yl = ["checked"], Xl = [
	"value",
	"checked",
	"onChange"
], Zl = { key: 0 }, Ql = { class: "list-filter-actions" }, $l = { class: "ui-col-check" }, eu = [
	"aria-label",
	"checked",
	"onChange"
], tu = { "data-label": "工作区" }, nu = { class: "tm-workspace-identity" }, ru = { class: "tm-workspace-copy" }, iu = { class: "tm-workspace-title-row" }, au = ["title", "onClick"], ou = { class: "tm-workspace-sub" }, su = ["title"], cu = { class: "tm-workspace-sub" }, lu = ["aria-label", "onClick"], uu = { "data-label": "管理母号" }, du = { class: "tm-cell-stack" }, fu = { class: "tm-cell-primary" }, pu = ["title", "onClick"], mu = { key: 1 }, hu = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, gu = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, _u = { "data-label": "已确认成员" }, vu = { class: "tm-metric-cell" }, yu = { "data-label": "待接受邀请" }, bu = { class: "tm-metric-cell" }, xu = { "data-label": "处理中" }, Su = { class: "tm-metric-cell" }, Cu = { "data-label": "席位 / 上限" }, wu = { class: "tm-cell-stack" }, Tu = { class: "tm-cell-primary" }, Eu = { class: "tm-cell-sub" }, Du = { "data-label": "最近同步" }, Ou = { class: "tm-cell-stack" }, ku = { class: "tm-cell-primary" }, Au = {
	key: 0,
	class: "tm-badge__dot"
}, ju = { class: "tm-cell-sub tm-tabular" }, Mu = { "data-label": "操作" }, Nu = { class: "tm-row-actions" }, Pu = ["onClick"], Fu = ["onClick"], Iu = ["disabled", "onClick"], Lu = ["data-team-more"], Ru = ["onClick"], zu = ["onClick"], Bu = ["onClick"], Vu = ["onClick"], Hu = /* @__PURE__ */ n({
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
	setup(n, { expose: l, emit: f }) {
		let x = n, C = f, w = [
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
		], k = [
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
		], A = e({
			page: 1,
			page_size: 20,
			q: "",
			role: "",
			last_sync_status: ""
		}), j = T(""), M = T(null), N = T(!1), P = T(!1), F = T(""), I = T([]), L = T(0), R = T({}), z = T(/* @__PURE__ */ new Set()), B = T(/* @__PURE__ */ new Set()), W = T(null), se = T(null), J = T(null), X = null, { widths: ce, total: ue, resize: Q, resizeWithKeyboard: _e } = ne({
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
		}), ve, ye = null, be = 0;
		function xe(e) {
			return `tm-badge--${e}`;
		}
		function Se(e, t) {
			let n = R.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let Ce = b(() => I.value.length > 0 && I.value.every((e) => z.value.has(e.id))), we = b(() => !Ce.value && I.value.some((e) => z.value.has(e.id)));
		function Te(e) {
			let t = new Set(z.value);
			for (let n of I.value) e ? t.add(n.id) : t.delete(n.id);
			z.value = t;
		}
		function Ee(e, t) {
			let n = new Set(z.value);
			t ? n.add(e) : n.delete(e), z.value = n;
		}
		function De() {
			z.value = /* @__PURE__ */ new Set();
		}
		let Oe = b(() => {
			let e = [];
			return A.q && e.push({
				key: "q",
				label: `关键词：${A.q}`,
				removeLabel: "清除关键词筛选"
			}), A.role && e.push({
				key: "role",
				label: `母号角色：${Z(A.role)}`,
				removeLabel: "清除母号角色筛选"
			}), A.last_sync_status && e.push({
				key: "last_sync_status",
				label: `同步状态：${de(A.last_sync_status)}`,
				removeLabel: "清除同步状态筛选"
			}), e;
		}), je = b(() => Oe.value.length > 0);
		function $(e) {
			e === "q" ? (clearTimeout(ve), j.value = "", A.q = "") : e === "role" ? A.role = "" : e === "last_sync_status" && (A.last_sync_status = ""), A.page = 1, Ue();
		}
		function Me() {
			clearTimeout(ve), j.value = "", A.q = "", A.role = "", A.last_sync_status = "", A.page = 1, Ue();
		}
		function Ne() {
			clearTimeout(ve), j.value = "", A.q !== "" && (A.q = "", A.page = 1, Ue());
		}
		function Le(e) {
			A.role = e, A.page = 1, M.value = null, Ue();
		}
		function Re(e) {
			A.last_sync_status = e, A.page = 1, M.value = null, Ue();
		}
		function ze(e) {
			Ve(), A.page = e, Ue();
		}
		function Be(e) {
			Ve(), A.page_size = e, A.page = 1, Ue();
		}
		function Ve() {
			W.value = null;
		}
		function He(e) {
			e.target instanceof Element && e.target.closest(".tm-list-menu__panel") || Ve();
		}
		async function Ue(e = {}) {
			if (!x.visible) return;
			ye?.abort();
			let t = new AbortController();
			ye = t;
			let n = ++be;
			e.silent || (N.value = !0), F.value = "";
			let r = {
				page: A.page,
				page_size: A.page_size,
				include_facets: String(e.includeFacets ?? 1),
				...A.q ? { q: A.q } : {},
				...A.role ? { role: A.role } : {},
				...A.last_sync_status ? { last_sync_status: A.last_sync_status } : {}
			};
			try {
				let e = await x.api.list(r, t.signal);
				if (n !== be) return;
				I.value = e.items, L.value = e.total, W.value && !I.value.some((e) => e.id === W.value) && Ve(), e.facets && Object.keys(e.facets).length > 0 && (R.value = e.facets);
			} catch (r) {
				if (t.signal.aborted || n !== be) return;
				let i = r instanceof Error ? r.message : "加载 Team 工作区列表失败";
				e.silent || (F.value = i);
			} finally {
				ye === t && (ye = null), n === be && (N.value = !1);
			}
		}
		async function We(e) {
			if (B.value.has(e.id)) return;
			let t = new Set(B.value);
			t.add(e.id), B.value = t;
			try {
				let t = await x.api.syncTeam(e.id);
				x.callbacks.notify(t.reused ? `工作区「${Y(e)}」已有进行中的同步任务` : `已启动工作区「${Y(e)}」同步`), await Ue({
					silent: !0,
					includeFacets: 0
				});
			} catch (e) {
				x.callbacks.notify(e instanceof Error ? e.message : "同步工作区提交失败");
			} finally {
				let t = new Set(B.value);
				t.delete(e.id), B.value = t;
			}
		}
		async function Ge() {
			let e = [...z.value];
			if (e.length && !P.value) {
				P.value = !0;
				try {
					let t = await x.api.syncTeamsBulk(e);
					x.callbacks.notify(`批量同步已受理：排队 ${t.accepted_count - t.reused_count}，复用 ${t.reused_count}，跳过 ${t.skipped_count}`), De(), await Ue({
						silent: !0,
						includeFacets: 0
					});
				} catch (e) {
					x.callbacks.notify(e instanceof Error ? e.message : "批量同步提交失败");
				} finally {
					P.value = !1;
				}
			}
		}
		function Ke(e) {
			Ve(), x.callbacks.openTasksForTeam(e.id, Y(e));
		}
		function qe(e) {
			Ve(), C("open-edit", e);
		}
		function Je(e) {
			Ve(), C("open-change-manager", e);
		}
		function Ye(e) {
			X = J.value?.querySelector(`[data-team-more="${e.id}"]`) ?? null, Ve(), se.value = { ...e };
		}
		function Xe() {
			se.value = null, t(() => {
				x.visible && (X?.isConnected ? X : J.value?.querySelector(".ui-table-scroll"))?.focus(), X = null;
			});
		}
		async function Ze(e) {
			let t = se.value ? Y(se.value) : e;
			z.value = new Set([...z.value].filter((t) => t !== e)), I.value = I.value.filter((t) => t.id !== e), L.value = Math.max(0, L.value - 1), x.callbacks.notify(`已删除工作区「${t}」的本地管理记录`), await Ue();
			let n = Math.max(1, Math.ceil(L.value / A.page_size));
			A.page > n && (A.page = n, await Ue());
		}
		return pr({
			visible: () => x.visible,
			shouldPoll: () => I.value.some(Ie),
			onPoll: () => Ue({
				silent: !0,
				includeFacets: 0
			}),
			intervalMs: 3e3
		}), a(j, (e) => {
			clearTimeout(ve);
			let t = e.trim();
			t !== A.q && (ve = setTimeout(() => {
				A.q = t, A.page = 1, Ue();
			}, 250));
		}), c(() => {
			window.addEventListener("scroll", He, !0), window.addEventListener("resize", Ve), Ue();
		}), a(() => x.visible, (e) => {
			e ? Ue() : (Ve(), se.value = null, ye?.abort(), ye = null, be += 1, N.value = !1);
		}), ee(() => {
			clearTimeout(ve), ye?.abort(), window.removeEventListener("scroll", He, !0), window.removeEventListener("resize", Ve);
		}), l({ refresh: (e) => Ue({
			silent: e?.silent,
			includeFacets: +!e?.silent
		}) }), (e, t) => (r(), D("div", {
			ref_key: "listRootRef",
			ref: J,
			class: "tm-root"
		}, [v("section", Cl, [
			u(ie, { filtered: je.value }, {
				actions: i(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !z.value.size || P.value,
						onClick: t[2] ||= (e) => void Ge()
					}, S(P.value ? "同步提交中…" : "同步选中"), 9, Dl),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: N.value,
						onClick: t[3] ||= (e) => void Ue()
					}, S(N.value ? "刷新中…" : "刷新"), 9, Ol),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: t[4] ||= (e) => C("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: i(() => [
					v("span", wl, [O(" 共 " + S(L.value.toLocaleString()) + " 个工作区 ", 1), z.value.size ? (r(), D("small", Tl, "已选 " + S(z.value.size) + " 项", 1)) : d("", !0)]),
					v("div", El, [
						t[33] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						o(v("input", {
							"onUpdate:modelValue": t[0] ||= (e) => j.value = e,
							type: "search",
							"aria-label": "搜索工作区",
							placeholder: "搜索名称 / workspace_id / 母号邮箱",
							onKeydown: t[1] ||= p(y((e) => {
								A.q = j.value.trim(), A.page = 1, Ue();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, j.value]]),
						j.value ? (r(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Ne
						}, " × ")) : d("", !0)
					]),
					u(U, {
						items: Oe.value,
						onRemove: $
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			z.value.size ? (r(), D("div", kl, [v("span", Al, "已跨页选中 " + S(z.value.size) + " 个工作区", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: De
			}, " 清空选择 ")])) : d("", !0),
			v("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "Team 工作区表格，可横向滚动",
				"aria-busy": N.value,
				onScroll: Ve
			}, [v("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: g({ "--ui-table-width": `${m(ue)}px` })
			}, [
				t[44] ||= v("caption", { class: "ui-sr-only" }, "已绑定的 ChatGPT Team 工作区列表", -1),
				v("colgroup", null, [(r(!0), D(h, null, s(m(ce), (e, t) => (r(), D("col", {
					key: t,
					style: g({ width: `${e}px` })
				}, null, 4))), 128))]),
				v("thead", null, [v("tr", null, [
					v("th", Ml, [v("input", {
						type: "checkbox",
						"aria-label": "全选当前页工作区",
						checked: Ce.value,
						indeterminate: we.value,
						disabled: !I.value.length,
						onChange: t[5] ||= (e) => Te(e.target.checked)
					}, null, 40, Nl)]),
					v("th", Pl, [t[34] ||= O(" 工作区 ", -1), u(V, {
						label: "工作区",
						onStart: t[6] ||= (e) => m(Q)(1, e),
						onNudge: t[7] ||= (e) => m(_e)(1, e)
					})]),
					v("th", Fl, [u(H, {
						label: "管理母号",
						active: !!A.role,
						summary: A.role ? m(Z)(A.role) : "",
						open: n.visible && M.value === "role",
						"onUpdate:open": t[11] ||= (e) => M.value = e ? "role" : null
					}, {
						default: i(() => [v("fieldset", Il, [
							t[36] ||= v("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
							v("label", Ll, [v("input", {
								type: "radio",
								name: "team-role",
								value: "",
								checked: !A.role,
								onChange: t[8] ||= (e) => Le("")
							}, null, 40, Rl), t[35] ||= v("span", null, "全部角色", -1)]),
							(r(), D(h, null, s(w, (e) => v("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								v("input", {
									type: "radio",
									name: "team-role",
									value: e.value,
									checked: A.role === e.value,
									onChange: (t) => Le(e.value)
								}, null, 40, zl),
								v("span", null, S(e.label), 1),
								Se("role", e.value) === null ? d("", !0) : (r(), D("small", Bl, S(Se("role", e.value)), 1))
							])), 64))
						]), v("div", Vl, [v("button", {
							type: "button",
							onClick: t[9] ||= (e) => Le("")
						}, "清除"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: t[10] ||= (e) => M.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), u(V, {
						label: "管理母号",
						onStart: t[12] ||= (e) => m(Q)(2, e),
						onNudge: t[13] ||= (e) => m(_e)(2, e)
					})]),
					v("th", Hl, [t[37] ||= O(" 已确认 ", -1), u(V, {
						label: "已确认成员",
						onStart: t[14] ||= (e) => m(Q)(3, e),
						onNudge: t[15] ||= (e) => m(_e)(3, e)
					})]),
					v("th", Ul, [t[38] ||= O(" 待接受 ", -1), u(V, {
						label: "待接受邀请",
						onStart: t[16] ||= (e) => m(Q)(4, e),
						onNudge: t[17] ||= (e) => m(_e)(4, e)
					})]),
					v("th", Wl, [t[39] ||= O(" 处理中 ", -1), u(V, {
						label: "处理中",
						onStart: t[18] ||= (e) => m(Q)(5, e),
						onNudge: t[19] ||= (e) => m(_e)(5, e)
					})]),
					v("th", Gl, [t[40] ||= O(" 席位 / 上限 ", -1), u(V, {
						label: "席位 / 上限",
						onStart: t[20] ||= (e) => m(Q)(6, e),
						onNudge: t[21] ||= (e) => m(_e)(6, e)
					})]),
					v("th", Kl, [u(H, {
						label: "最近同步",
						active: !!A.last_sync_status,
						summary: A.last_sync_status ? m(de)(A.last_sync_status) : "",
						open: n.visible && M.value === "last_sync_status",
						"onUpdate:open": t[25] ||= (e) => M.value = e ? "last_sync_status" : null
					}, {
						default: i(() => [v("fieldset", ql, [
							t[42] ||= v("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
							v("label", Jl, [v("input", {
								type: "radio",
								name: "team-sync",
								value: "",
								checked: !A.last_sync_status,
								onChange: t[22] ||= (e) => Re("")
							}, null, 40, Yl), t[41] ||= v("span", null, "全部同步状态", -1)]),
							(r(), D(h, null, s(k, (e) => v("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								v("input", {
									type: "radio",
									name: "team-sync",
									value: e.value,
									checked: A.last_sync_status === e.value,
									onChange: (t) => Re(e.value)
								}, null, 40, Xl),
								v("span", null, S(e.label), 1),
								Se("last_sync_status", e.value) === null ? d("", !0) : (r(), D("small", Zl, S(Se("last_sync_status", e.value)), 1))
							])), 64))
						]), v("div", Ql, [v("button", {
							type: "button",
							onClick: t[23] ||= (e) => Re("")
						}, "清除"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: t[24] ||= (e) => M.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), u(V, {
						label: "最近同步",
						onStart: t[26] ||= (e) => m(Q)(7, e),
						onNudge: t[27] ||= (e) => m(_e)(7, e)
					})]),
					t[43] ||= v("th", { scope: "col" }, "操作", -1)
				])]),
				v("tbody", null, [(r(!0), D(h, null, s(I.value, (e) => (r(), D("tr", {
					key: e.id,
					class: E({ "is-selected": z.value.has(e.id) })
				}, [
					v("td", $l, [v("input", {
						type: "checkbox",
						"aria-label": `选择工作区 ${m(Y)(e)}`,
						checked: z.value.has(e.id),
						onChange: (t) => Ee(e.id, t.target.checked)
					}, null, 40, eu)]),
					v("td", tu, [v("div", nu, [v("div", {
						class: "tm-workspace-avatar",
						style: g({ "--tm-hue": String(m(Pe)(e.workspace_id)) }),
						"aria-hidden": "true"
					}, S(m(Fe)(m(Y)(e))), 5), v("div", ru, [
						v("div", iu, [v("button", {
							type: "button",
							class: "tm-workspace-name-btn",
							title: m(Y)(e),
							onClick: (t) => C("open-detail", e.id, "members")
						}, S(m(Y)(e)), 9, au)]),
						v("div", ou, [v("span", {
							class: "tm-mono",
							title: e.workspace_id
						}, S(e.workspace_id), 9, su)]),
						v("div", cu, [v("span", { class: E(["tm-badge", xe(m(me)(e.availability?.status))]) }, S(m(pe)(e.availability?.status)), 3)]),
						e.last_sync_status === "failed" || m(he)(e) ? (r(), D("div", {
							key: 0,
							class: E(["tm-cell-sub tm-availability-reason", { "is-danger": e.last_sync_status === "failed" }])
						}, S(e.last_sync_status === "failed" ? m(ge)(e) : m(he)(e)), 3)) : d("", !0),
						e.latest_sync_task?.task_id ? (r(), D("button", {
							key: 1,
							type: "button",
							class: "tm-link-btn tm-tabular",
							"aria-label": `查看最近同步任务 #${e.latest_sync_task.task_id}`,
							onClick: (t) => n.callbacks.openTask(e.latest_sync_task.task_id, e.latest_sync_task.run_id)
						}, " 同步任务 #" + S(e.latest_sync_task.task_id), 9, lu)) : d("", !0)
					])])]),
					v("td", uu, [v("div", du, [v("div", fu, [e.manager_account.id ? (r(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn",
						title: e.manager_account.email || void 0,
						onClick: (t) => n.callbacks.openAccountDetail(e.manager_account.id)
					}, S(e.manager_account.email || `#${e.manager_account.id}`), 9, pu)) : (r(), D("span", mu, S(e.manager_account.email || "—"), 1))]), v("div", hu, [v("span", { class: E(["tm-badge", xe(m(le)(e.role))]) }, S(m(Z)(e.role)), 3), e.manager_account.archived ? (r(), D("span", gu, "已归档")) : d("", !0)])])]),
					v("td", _u, [v("div", vu, [v("span", { class: E(["tm-metric-val", { "is-null": e.confirmed_member_count === null }]) }, S(m(ke)(e.confirmed_member_count, "待同步")), 3)])]),
					v("td", yu, [v("div", bu, [v("span", { class: E(["tm-metric-val", { "is-null": e.pending_invite_count === null }]) }, S(m(ke)(e.pending_invite_count, "待同步")), 3)])]),
					v("td", xu, [v("div", Su, [v("span", { class: E(["tm-metric-val", { "is-processing": (e.processing_count ?? 0) > 0 }]) }, S(m(ke)(e.processing_count, "—")), 3)])]),
					v("td", Cu, [v("div", wu, [v("div", Tu, [v("span", null, S(m(Ae)(e).primary), 1)]), v("div", Eu, [v("span", { class: E(["tm-badge", xe(m(Ae)(e).tone)]) }, S(m(Ae)(e).secondary), 3)])])]),
					v("td", Du, [v("div", Ou, [v("div", ku, [v("span", { class: E(["tm-badge", xe(m(fe)(e.last_sync_status))]) }, [e.last_sync_status === "queued" || e.last_sync_status === "running" ? (r(), D("span", Au)) : d("", !0), O(" " + S(m(de)(e.last_sync_status)), 1)], 2)]), v("div", ju, S(e.last_synced_at ? n.callbacks.formatDateTime(e.last_synced_at) : "暂无成功快照"), 1)])]),
					v("td", Mu, [v("div", Nu, [
						v("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (t) => C("open-detail", e.id, "members")
						}, " 查看 ", 8, Pu),
						v("button", {
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--soft",
							title: "选择账号批量邀请并自动加入",
							onClick: (t) => C("open-join", e)
						}, " 拉人 ", 8, Fu),
						v("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: B.value.has(e.id) || e.last_sync_status === "queued" || e.last_sync_status === "running",
							onClick: (t) => void We(e)
						}, S(B.value.has(e.id) ? "同步中" : "同步"), 9, Iu),
						u(m(oe), {
							open: n.visible && W.value === e.id,
							modal: !1,
							"onUpdate:open": (t) => W.value = t ? e.id : null
						}, {
							default: i(() => [u(m(q), { "as-child": "" }, {
								default: i(() => [v("button", {
									type: "button",
									class: "tm-inline-menu-trigger",
									"data-team-more": e.id,
									"aria-label": "更多操作"
								}, "···", 8, Lu)]),
								_: 2
							}, 1024), u(m(G), null, {
								default: i(() => [u(m(K), {
									class: "tm-inline-menu__panel tm-list-menu__panel",
									"data-team-menu": e.id,
									side: "bottom",
									align: "end",
									"side-offset": 5,
									"collision-padding": 8,
									onCloseAutoFocus: t[28] ||= (e) => {
										se.value && e.preventDefault();
									}
								}, {
									default: i(() => [
										v("button", {
											type: "button",
											onClick: (t) => Ke(e)
										}, " 查看相关任务 ", 8, Ru),
										v("button", {
											type: "button",
											onClick: (t) => qe(e)
										}, " 设置别名与上限 ", 8, zu),
										v("button", {
											type: "button",
											onClick: (t) => Je(e)
										}, " 更换管理母号 ", 8, Bu),
										v("button", {
											type: "button",
											class: "tm-menu-danger",
											onClick: (t) => Ye(e)
										}, "删除工作区", 8, Vu)
									]),
									_: 2
								}, 1032, ["data-team-menu"])]),
								_: 2
							}, 1024)]),
							_: 2
						}, 1032, ["open", "onUpdate:open"])
					])])
				], 2))), 128)), I.value.length ? d("", !0) : (r(), _(ae, {
					key: 0,
					colspan: 9,
					loading: N.value,
					error: F.value,
					"loading-title": "正在加载 Team 工作区",
					"loading-text": "获取已绑定的工作区、成员快照与同步状态",
					"error-title": "加载工作区列表失败",
					title: je.value ? "没有匹配的工作区" : "还没有绑定的 Team 工作区",
					text: je.value ? "可调整搜索关键词或清除筛选条件后再试。" : "选择一个已有 ChatGPT Team 管理权的主账号完成探测与绑定，即可统一管理成员、席位并自动批量拉人。",
					"retry-label": "重试",
					onRetry: t[30] ||= (e) => void Ue()
				}, {
					default: i(() => [!N.value && !F.value && !je.value ? (r(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: t[29] ||= (e) => C("open-bind")
					}, " 绑定已有 Team ")) : !N.value && !F.value && je.value ? (r(), D("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: Me
					}, " 清除筛选条件 ")) : d("", !0)]),
					_: 1
				}, 8, [
					"loading",
					"error",
					"title",
					"text"
				]))])
			], 4)], 40, jl),
			u(re, {
				page: A.page,
				size: A.page_size,
				total: L.value,
				busy: N.value,
				label: "Team 工作区列表分页",
				"onUpdate:page": ze,
				"onUpdate:size": Be
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy"
			])
		]), u(Sl, {
			api: n.api,
			team: se.value,
			open: !!se.value,
			visible: n.visible,
			onClose: Xe,
			onDeleted: t[31] ||= (e) => void Ze(e),
			onConflict: t[32] ||= (e) => void Ue({ silent: !0 })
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
				team_id: F(e.team_id, "Team ID"),
				section: e.section === "invitations" ? "invitations" : "members"
			} : {
				tab: "teams",
				view: "list"
			};
		}
		let s = a(i.initialNavigation), c = T(i.initialVisible), l = T(s.view), f = T(s.team_id ?? null), p = T(s.section ?? "members"), m = T({}), h = b(() => f.value && m.value[f.value] || ""), g = T(0), v = C(null), ee = T(null), y = T(null), x = T(!1), te = T("bind"), S = C(null), E = T(!1), O = C(null), k = T(!1), A = C(null), j = T(!1), M = C(null), N = C(null), P = T(!1), I = C(null);
		function L(e = f.value) {
			if (!e) return;
			let t = { ...m.value };
			delete t[e], m.value = t;
		}
		function R() {
			return l.value === "detail" && f.value ? {
				tab: "teams",
				view: "detail",
				team_id: f.value,
				section: p.value
			} : {
				tab: "teams",
				view: "list"
			};
		}
		function z(e, n = "push", r = {}) {
			let o = a(e), s = l.value === "list";
			(o.view !== "detail" || o.team_id !== I.value?.id) && (P.value = !1), o.view === "detail" && o.team_id ? (s && typeof window < "u" && (g.value = window.scrollY || 0), l.value = "detail", f.value = o.team_id, p.value = o.section ?? "members", typeof window < "u" && s && t(() => window.scrollTo({ top: 0 }))) : (l.value = "list", f.value = null, p.value = "members", m.value = {}, v.value = null, t(() => {
				typeof window < "u" && window.scrollTo({ top: g.value }), ee.value?.refresh({ silent: !0 });
			})), r.emit !== !1 && i.callbacks.onNavigation(R(), n);
		}
		function B(e, t = "members") {
			L(e), z({
				view: "detail",
				team_id: e,
				section: t
			}, "push");
		}
		function ne() {
			z({ view: "list" }, "push");
		}
		function V(e) {
			p.value !== e && (p.value = e, i.callbacks.onNavigation(R(), "replace"));
		}
		function H() {
			te.value = "bind", S.value = null, x.value = !0;
		}
		function U(e) {
			te.value = "change_manager", S.value = e, x.value = !0;
		}
		function re(e) {
			O.value = e, E.value = !0;
		}
		function W(e) {
			A.value = e, k.value = !0;
		}
		function ie(e) {
			I.value = e, P.value = !0;
		}
		function ae(e) {
			M.value = e.targetTeamId && v.value?.id === e.targetTeamId ? v.value : null, N.value = e, j.value = !0;
		}
		function oe(e) {
			let t = A.value;
			k.value = !1, t && (M.value = t, N.value = {
				mode: "explicit",
				accountIds: e.accountIds,
				expectedEmails: e.expectedEmails,
				targetTeamId: t.id
			}, j.value = !0);
		}
		function G(e) {
			x.value = !1, ee.value?.refresh({ silent: !0 }), z({
				view: "detail",
				team_id: e.id,
				section: "members"
			}, "push");
		}
		function K(e) {
			x.value = !1, se(e);
		}
		function q(e) {
			x.value = !1, z({
				view: "detail",
				team_id: e,
				section: "members"
			}, "push");
		}
		function se(e) {
			E.value = !1, O.value?.id === e.id && (O.value = e), v.value?.id === e.id && (v.value = e), M.value?.id === e.id && (M.value = e), A.value?.id === e.id && (A.value = e), I.value?.id === e.id && (I.value = e), l.value === "detail" && f.value === e.id && y.value?.updateTeamSnapshot(e), ee.value?.refresh({ silent: !0 });
		}
		function J() {
			l.value === "detail" && f.value && y.value?.refresh({ silent: !0 }), ee.value?.refresh({ silent: !0 });
		}
		function Y(e, t) {
			m.value = {
				...m.value,
				[t]: e.id
			}, l.value === "detail" && f.value === t && y.value?.refreshAll(), ee.value?.refresh({ silent: !0 });
		}
		function X(e, n) {
			l.value === "detail" && f.value === n && (P.value = !1, m.value = {
				...m.value,
				[n]: e.id
			}, z({
				view: "detail",
				team_id: n,
				section: "invitations"
			}, "replace"), t(() => y.value?.refreshAll()), ee.value?.refresh({ silent: !0 }));
		}
		function ce() {
			x.value = !1, E.value = !1, k.value = !1, j.value = !1, P.value = !1;
		}
		function Z(e) {
			c.value = e;
		}
		async function le() {
			l.value === "detail" && f.value ? y.value?.refreshAll() : await ee.value?.refresh();
		}
		return n({
			setVisible: Z,
			navigate: z,
			navigationState: R,
			openJoinFromAccounts: ae,
			openBindModal: H,
			closeDialogs: ce,
			refresh: le
		}), (t, n) => (r(), D("div", Uu, [
			o(u(Hu, {
				ref_key: "listRef",
				ref: ee,
				api: e.api,
				visible: c.value && l.value === "list",
				callbacks: e.callbacks,
				onOpenDetail: B,
				onOpenBind: H,
				onOpenEdit: re,
				onOpenChangeManager: U,
				onOpenJoin: W
			}, null, 8, [
				"api",
				"visible",
				"callbacks"
			]), [[w, l.value === "list"]]),
			l.value === "detail" && f.value ? (r(), _(us, {
				key: 0,
				ref_key: "detailRef",
				ref: y,
				api: e.api,
				"team-id": f.value,
				section: p.value,
				visible: c.value && l.value === "detail",
				callbacks: e.callbacks,
				"join-request-id": h.value,
				onBack: ne,
				"onUpdate:section": V,
				onOpenEdit: re,
				onOpenChangeManager: U,
				onOpenJoin: W,
				onOpenExternalInvite: ie,
				onTeamLoaded: n[0] ||= (e) => v.value = e,
				onClearJoinRequest: n[1] ||= (e) => L()
			}, null, 8, [
				"api",
				"team-id",
				"section",
				"visible",
				"callbacks",
				"join-request-id"
			])) : d("", !0),
			u(en, {
				open: x.value,
				api: e.api,
				mode: te.value,
				team: S.value,
				visible: c.value,
				onClose: n[2] ||= (e) => x.value = !1,
				onBound: G,
				onManagerUpdated: K,
				onOpenExistingTeam: q,
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"mode",
				"team",
				"visible",
				"onNotify"
			]),
			u(js, {
				open: E.value,
				api: e.api,
				team: O.value,
				visible: c.value,
				onClose: n[3] ||= (e) => E.value = !1,
				onUpdated: se,
				onConflict: J,
				onNotify: e.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onNotify"
			]),
			u(dr, {
				open: k.value,
				api: e.api,
				team: A.value,
				visible: c.value,
				onClose: n[4] ||= (e) => k.value = !1,
				onConfirmCandidates: oe,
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
			u(ul, {
				open: j.value,
				api: e.api,
				"initial-team": M.value,
				target: N.value,
				visible: c.value,
				"format-date-time": e.callbacks.formatDateTime,
				onClose: n[6] ||= (e) => j.value = !1,
				onSubmitted: Y,
				onOpenTask: n[7] ||= (t, n) => e.callbacks.openTask(t, n),
				onOpenTeamDetail: n[8] ||= (e) => {
					j.value = !1, z({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: se,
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
			u(Hs, {
				open: P.value,
				api: e.api,
				team: I.value,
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
	let n = t.api ?? N(), r = x(Wu, {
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
