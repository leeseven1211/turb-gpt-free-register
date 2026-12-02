import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, Q as c, S as l, Z as u, _ as d, a as f, c as p, d as m, dt as h, et as g, ft as _, g as v, h as y, j as ee, l as b, lt as x, m as S, n as C, nt as w, o as te, s as T, st as E, v as D, x as O, y as k } from "./_plugin-vue_export-helper-CBsH_ZoE.js";
import { a as A, c as j, i as M, n as N, o as P, s as F, t as I } from "./teams-CX6Rx4Hh.js";
import { t as L } from "./useNativeDialog-BgHdu813.js";
import { t as R } from "./errorLabels-Dg8tCJdV.js";
import { n as z } from "./tasks-DNVuPh6N.js";
import { i as B } from "./taskIds-BlchWwUp.js";
import { n as ne, t as V } from "./ColumnResizer-XOclQup1.js";
import { r as H, t as U } from "./ListFilterSummary-BLlZK2hr.js";
import { t as re } from "./ListPagination-CSFkV2Gz.js";
import { t as W } from "./ListResult-D-ICffSW.js";
import { t as ie } from "./ListToolbar-B8ViQxj1.js";
import { t as ae } from "./TableState-CxHYH8ID.js";
// src/features/teams/statusLabels.ts
var G = Object.freeze({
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
	no_eligible_targets: "没有可处理目标",
	selection_expired: "固定名单已过期",
	selection_consumed: "固定名单已使用"
});
function K(e, t) {
	let n = String(e || t?.code || "").trim();
	return G[n] || (n ? R({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function q(e) {
	return e.display_name || e.name || e.workspace_id;
}
function J(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var Y = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function oe(e) {
	return Y[e] || "待核验";
}
function se(e) {
	return e === "owner" ? "active" : e === "admin" ? "success" : e === "unknown" ? "warning" : "neutral";
}
var X = Object.freeze({
	never: "未同步",
	queued: "排队同步",
	running: "同步中",
	success: "已同步",
	partial_success: "部分同步",
	failed: "同步失败",
	interrupted: "同步中断"
});
function ce(e) {
	return X[e || "never"] || "待同步";
}
function Z(e) {
	return e === "success" ? "success" : e === "queued" || e === "running" ? "active" : e === "failed" ? "danger" : e === "partial_success" || e === "interrupted" ? "warning" : "neutral";
}
function le(e) {
	return {
		available: "工作区可用",
		deactivated: "工作区已停用",
		unavailable: "工作区不可用",
		unknown: "可用性待核验"
	}[e || "unknown"] || "可用性待核验";
}
function ue(e) {
	return e === "available" ? "success" : e === "deactivated" ? "danger" : e === "unavailable" ? "warning" : "neutral";
}
function de(e) {
	let t = e.availability;
	return t?.message?.trim() || (t?.reason_code ? K(t.reason_code) : "");
}
function fe(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? K(t.code) : "") || de(e) || "同步任务未返回失败原因，请查看最近同步任务";
}
var Q = Object.freeze({
	joined: "已加入",
	left: "已退出",
	unconfirmed: "待确认"
});
function $(e) {
	return Q[e || "unconfirmed"] || "待确认";
}
function pe(e) {
	return e === "joined" ? "success" : e === "left" ? "danger" : "warning";
}
var me = Object.freeze({
	not_sent: "未发邀请",
	pending: "待接受邀请",
	accepted: "邀请已接受",
	revoked: "邀请已撤回",
	expired: "邀请已过期",
	unconfirmed: "邀请待确认"
});
function he(e) {
	return me[e || "unconfirmed"] || "邀请待确认";
}
var ge = Object.freeze({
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
}), _e = /* @__PURE__ */ new Set([
	"queued",
	"running",
	"waiting",
	"cancelling",
	"settling",
	"stopping"
]);
function ve(e) {
	return ge[e || "none"] || "状态待核对";
}
function ye(e) {
	return e === "success" ? "success" : _e.has(e || "") ? "active" : e === "failed" || e === "deactivated" ? "danger" : e === "partial_success" || e === "interrupted" || e === "unsupported" ? "warning" : "neutral";
}
var be = Object.freeze({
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
function xe(e) {
	return e ? be[e] || e : "尚无活跃阶段";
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
var Se = Object.freeze({
	purchased_seats: "已购席位",
	planned_member_limit: "本地计划上限",
	unavailable: "席位待确认"
});
function Ce(e) {
	return Se[e || "unavailable"] || "席位待确认";
}
function we(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function Te(e) {
	let t = J(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function Ee(e) {
	return {
		primary: he(e.invitation_state),
		secondary: `成员：${$(e.membership_state)}`,
		tone: e.membership_state === "joined" ? "success" : e.invitation_state === "pending" ? "active" : e.invitation_state === "revoked" || e.invitation_state === "expired" ? "danger" : "neutral"
	};
}
function De(e) {
	return e.invite_only === !0 || e.account === null;
}
function Oe(e) {
	let t = e.latest_execution;
	return {
		primary: (De(e) ? {
			queued: "排队发送邀请",
			running: "正在发送邀请",
			waiting: "等待发送邀请"
		}[t.status] : void 0) || ve(t.status),
		secondary: [xe(t.stage), t.waiting_reason_code ? K(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: ye(t.status)
	};
}
function ke(e) {
	let t = e.latest_execution, n = t.error_info;
	return n ? {
		label: K(n.code, n),
		secondary: n.code,
		detail: n.message,
		tone: "danger"
	} : t.waiting_reason_code ? {
		label: K(t.waiting_reason_code),
		secondary: "等待处理",
		detail: "",
		tone: "warning"
	} : e.membership_state === "joined" ? {
		label: "已确认入组",
		secondary: "",
		detail: "",
		tone: "success"
	} : _e.has(t.status) ? {
		label: De(e) ? "正在发送邀请" : "正在处理加入",
		secondary: "",
		detail: "",
		tone: "active"
	} : De(e) && e.invitation_state === "pending" ? {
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
function Ae(e) {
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
function je(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function Me(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/TeamBindModal.vue?vue&type=script&setup=true&lang.ts
var Ne = ["aria-busy"], Pe = { class: "tm-dialog__head" }, Fe = { class: "tm-dialog__kicker" }, Ie = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, Le = { class: "tm-dialog__desc" }, Re = { class: "tm-mono" }, ze = ["disabled"], Be = { class: "tm-dialog__body" }, Ve = { class: "tm-field" }, He = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, Ue = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, We = ["disabled", "onKeydown"], Ge = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ke = { class: "tm-banner__copy" }, qe = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, Je = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Ye = { class: "tm-banner__copy" }, Xe = ["aria-busy"], Ze = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Qe = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, $e = ["onClick"], et = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, tt = [
	"checked",
	"aria-label",
	"onChange"
], nt = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, rt = { class: "tm-cell-primary" }, it = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, at = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, ot = { class: "tm-badge tm-badge--neutral" }, st = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, ct = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, lt = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, ut = ["disabled", "onClick"], dt = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, ft = { class: "tm-field__hint" }, pt = ["disabled"], mt = {
	key: 0,
	class: "tm-field"
}, ht = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, gt = { class: "tm-probe-step__dot" }, _t = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, vt = { class: "tm-banner__copy" }, yt = ["disabled"], bt = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, xt = ["disabled"], St = {
	key: 2,
	class: "tm-field"
}, Ct = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, wt = { class: "tm-field__hint" }, Tt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Et = {
	key: 1,
	class: "tm-workspace-list"
}, Dt = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], Ot = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, kt = [
	"checked",
	"disabled",
	"onChange"
], At = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, jt = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Mt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Nt = { class: "tm-plan-tag" }, Pt = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, Ft = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, It = {
	key: 3,
	class: "tm-field"
}, Lt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Rt = { class: "tm-form-grid" }, zt = { class: "tm-field" }, Bt = ["placeholder", "disabled"], Vt = { class: "tm-field" }, Ht = ["disabled"], Ut = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Wt = { class: "tm-banner__copy" }, Gt = { class: "tm-dialog__foot" }, Kt = { class: "tm-field__hint" }, qt = { class: "tm-dialog__foot-right" }, Jt = ["disabled"], Yt = ["disabled"], Xt = /* @__PURE__ */ t({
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
		let r = [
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
		], s = e, c = t, l = g();
		L(l, () => s.open && s.visible, () => s.visible);
		let u = g(""), f = g(!1), h = g(""), v = g([]), C = g(null), w = g({}), T = g(!1), k = g(""), j = g(null), M = g(!1), N = g(""), R = g(""), z = g(Date.now()), B = g(""), ne = g(""), V = g(""), H = g(!1), U = g(null), re = g(!1), W = null, ie = null, ae = null, G = !1, q = null, J = null, Y = null, X = 0, ce = S(() => s.open && s.visible), Z = S(() => s.mode === "change_manager"), le = S(() => v.value.find((e) => e.id === C.value) ?? null), ue = S(() => M.value || j.value?.status === "queued" || j.value?.status === "running"), de = S(() => {
			if (re.value) return !0;
			if (!j.value || !j.value.expires_at) return !1;
			let e = Date.parse(j.value.expires_at);
			return Number.isFinite(e) && e <= z.value;
		}), fe = S(() => j.value?.workspaces.find((e) => e.workspace_id === R.value) ?? null), Q = S(() => {
			let e = j.value;
			if (!e) return -1;
			if (e.status === "success" || e.stage === "complete") return r.length;
			let t = r.findIndex((t) => t.key === e.stage);
			return t >= 0 ? t : e.status === "queued" ? 0 : 1;
		}), $ = S(() => {
			if (H.value || ue.value || de.value || !j.value || j.value.status !== "success" || j.value.manager_account.id !== C.value) return !1;
			let e = fe.value;
			return !(!e || !Ae(e) || Z.value && !s.team);
		});
		function pe() {
			q !== null && (window.clearTimeout(q), q = null), J !== null && (window.clearInterval(J), J = null), Y !== null && (window.clearTimeout(Y), Y = null);
		}
		function me() {
			q !== null && (window.clearTimeout(q), q = null), ie &&= (ie.abort(), null), M.value = !1;
		}
		function he() {
			Y !== null && (window.clearTimeout(Y), Y = null), W &&= (W.abort(), null);
		}
		function ge() {
			ae?.abort(), ae = null, T.value = !1;
		}
		function _e() {
			he(), me(), ge(), pe(), u.value = "", f.value = !1, h.value = "", v.value = [], w.value = {}, G = !1, k.value = "", C.value = null, j.value = null, N.value = "", R.value = "", B.value = "", ne.value = "", V.value = "", U.value = null, re.value = !1, z.value = Date.now();
		}
		function ve(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		async function ye() {
			if (!ce.value || G || ae) return;
			let e = new AbortController(), t = X;
			ae = e, T.value = !0, k.value = "";
			let n = () => t === X && ae === e && ce.value && !e.signal.aborted;
			try {
				let t = /* @__PURE__ */ new Map(), r = 1;
				for (;;) {
					let i = await s.api.list({
						page: r,
						page_size: 100,
						include_facets: "0"
					}, e.signal);
					if (!n()) return;
					for (let e of i.items) t.set(e.id, e);
					if (r * i.page_size >= i.total) break;
					++r;
				}
				let i = {};
				for (let e of t.values()) (i[e.manager_account.id] ??= []).push(e);
				w.value = i, G = !0;
			} catch (e) {
				if (!n()) return;
				k.value = e instanceof Error ? e.message : "读取本地关联失败";
			} finally {
				n() && (ae = null, T.value = !1);
			}
		}
		function be(e) {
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
		async function xe() {
			if (!ce.value) return;
			he();
			let e = new AbortController();
			W = e, f.value = !0, h.value = "";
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
				if (e.signal.aborted || W !== e || !ce.value) return;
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
						team_memberships: be(t.team_memberships)
					});
				}
				v.value = o, !C.value && o.length === 1 && !we(o[0]) && (C.value = o[0].id);
			} catch (t) {
				if (ve(t) || e.signal.aborted || W !== e) return;
				h.value = t instanceof Error ? t.message : "加载账号列表失败";
			} finally {
				W === e && (W = null, f.value = !1);
			}
		}
		function Se() {
			Y !== null && window.clearTimeout(Y), Y = window.setTimeout(() => {
				Y = null, xe();
			}, 260);
		}
		function Ce() {
			u.value = "", xe();
		}
		function we(e) {
			return Z.value && s.team?.manager_account.id === e.id;
		}
		function Te(e) {
			ue.value || H.value || (C.value !== e && (me(), J !== null && (window.clearInterval(J), J = null), j.value = null, N.value = "", R.value = "", re.value = !1), C.value = e, V.value = "", U.value = null);
		}
		function Ee(e) {
			let t = e.workspaces || [];
			if (Z.value) {
				let e = t.find((e) => Ae(e));
				R.value = e?.workspace_id ?? "";
				return;
			}
			if (e.suggested_workspace_id && t.some((t) => t.workspace_id === e.suggested_workspace_id && Ae(t))) {
				R.value = e.suggested_workspace_id;
				return;
			}
			let n = t.filter(Ae);
			R.value = n.length === 1 ? n[0].workspace_id : "";
		}
		function De() {
			J === null && (J = window.setInterval(() => {
				z.value = Date.now();
			}, 5e3));
		}
		async function Oe(e, t) {
			if (ce.value && !t.signal.aborted) try {
				let n = await s.api.getBindingProbe(e, t.signal);
				if (t.signal.aborted || !ce.value) return;
				if (j.value = n, z.value = Date.now(), n.status === "queued" || n.status === "running") {
					q = window.setTimeout(() => {
						q = null, Oe(e, t);
					}, 1500);
					return;
				}
				M.value = !1, n.status === "success" ? (Ee(n), De()) : (n.status === "failed" || n.status === "interrupted" || n.status === "cancelled") && (N.value = n.error_info?.message || K(n.error_info?.code) || "工作区核验失败");
			} catch (e) {
				if (ve(e) || t.signal.aborted) return;
				M.value = !1, N.value = e instanceof I || e instanceof Error ? e.message : "轮询探测状态失败";
			}
		}
		async function ke(e) {
			let t = e ?? C.value;
			if (!t || H.value) return;
			C.value = t, me();
			let n = new AbortController();
			ie = n, M.value = !0, N.value = "", V.value = "", U.value = null, re.value = !1, R.value = "", j.value = null;
			try {
				let e = await s.api.createBindingProbe({
					manager_account_id: F(t, "管理母号 ID"),
					...Z.value && s.team ? { target_workspace_id: s.team.workspace_id } : {}
				}, n.signal);
				if (n.signal.aborted || !ce.value) return;
				await Oe(e.probe_id, n);
			} catch (e) {
				if (ve(e) || n.signal.aborted) return;
				M.value = !1, N.value = e instanceof I || e instanceof Error ? e.message : "发起绑定探测失败";
			}
		}
		function Ae(e) {
			return e.workspace_type === "team" && e.can_manage === !0 && (!Z.value || e.workspace_id === s.team?.workspace_id);
		}
		function je(e) {
			!Ae(e) || H.value || de.value || (R.value = e.workspace_id, V.value = "", U.value = null);
		}
		function Me(e) {
			return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
		}
		function Xt(e) {
			return e.workspace_type === "team" ? e.can_manage === !0 ? Z.value && e.workspace_id !== s.team?.workspace_id ? "更换母号仅核验当前工作区" : "当前工作区不可选" : "母号管理权限尚未确认" : "尚未确认是 Team 工作区";
		}
		function Zt(e) {
			let t = Q.value;
			return j.value?.status === "success" || e < t ? { "is-done": !0 } : e === t && ue.value ? { "is-current": !0 } : {};
		}
		function Qt() {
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
		async function $t() {
			if (!ce.value || !$.value || !j.value || !fe.value) return;
			let e = X, t = () => e === X && s.open, n = j.value, r = fe.value, i = s.team;
			if (V.value = "", U.value = null, !Z.value) {
				let e = B.value.trim();
				if (e.length > 120) {
					V.value = "本地显示别名不能超过 120 个字符";
					return;
				}
				let i = Qt();
				if (!i.ok) {
					V.value = i.message;
					return;
				}
				H.value = !0;
				try {
					let a = await s.api.createTeam({
						manager_account_id: n.manager_account.id,
						workspace_id: r.workspace_id,
						probe_id: n.id,
						probe_revision: n.revision,
						display_name: e || null,
						planned_member_limit: i.value
					});
					if (!t()) return;
					c("notify", "工作区绑定成功，正在后台同步成员快照"), c("bound", a.team), c("close");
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
						V.value = e.message || K(e.code);
					} else V.value = e instanceof Error ? e.message : "绑定工作区失败";
				} finally {
					t() && (H.value = !1);
				}
			} else if (i) {
				H.value = !0;
				try {
					let e = await s.api.updateTeam(i.id, {
						expected_revision: i.revision,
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
						V.value = e.message || K(e.code);
					} else V.value = e instanceof Error ? e.message : "更换管理母号失败";
				} finally {
					t() && (H.value = !1);
				}
			}
		}
		function en() {
			H.value || (he(), me(), ge(), c("close"));
		}
		function tn(e) {
			let t = l.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && en();
		}
		return i([
			() => s.open,
			() => s.mode,
			() => s.team?.id,
			() => s.team?.workspace_id
		], () => {
			++X, H.value = !1, _e(), ce.value && (xe(), ye());
		}, {
			immediate: !0,
			flush: "sync"
		}), i(ce, (e) => {
			if (!e) he(), me(), ge(), pe();
			else if (W || xe(), ye(), j.value?.status === "queued" || j.value?.status === "running") {
				let e = new AbortController();
				ie = e, M.value = !0, Oe(j.value.id, e);
			} else j.value?.status === "success" && (z.value = Date.now(), De());
		}, { flush: "sync" }), ee(() => {
			++X, he(), me(), ge(), pe();
		}), (t, i) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": H.value || ue.value,
			onCancel: b(en, ["prevent"]),
			onClick: tn
		}, [
			y("div", Pe, [y("div", null, [
				y("p", Fe, _(Z.value ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				y("h3", Ie, _(Z.value ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				y("p", Le, [Z.value && e.team ? (n(), D(m, { key: 0 }, [
					i[7] ||= O(" 目标工作区：", -1),
					y("strong", null, _(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					i[8] ||= O(" （", -1),
					y("span", Re, _(e.team.workspace_id), 1),
					i[9] ||= O("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (n(), D(m, { key: 1 }, [O(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: H.value,
				onClick: en
			}, " × ", 8, ze)]),
			y("div", Be, [
				y("section", Ve, [
					y("div", He, [i[11] ||= y("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), y("div", Ue, [
						i[10] ||= y("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 24 24",
							"aria-hidden": "true"
						}, [y("circle", {
							cx: "11",
							cy: "11",
							r: "7"
						}), y("path", { d: "m20 20-3.5-3.5" })], -1),
						a(y("input", {
							"onUpdate:modelValue": i[0] ||= (e) => u.value = e,
							type: "search",
							placeholder: "搜索账号邮箱或 #ID…",
							"aria-label": "搜索管理母号",
							disabled: H.value,
							onInput: Se,
							onKeydown: p(b(xe, ["prevent"]), ["enter"])
						}, null, 40, We), [[te, u.value]]),
						u.value ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Ce
						}, " × ")) : d("", !0)
					])]),
					h.value ? (n(), D("div", Ge, [y("div", Ke, _(h.value), 1), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: xe
					}, "重试")])) : d("", !0),
					T.value ? (n(), D("div", qe, " 正在读取本地管理母号关联… ")) : d("", !0),
					k.value ? (n(), D("div", Je, [y("div", Ye, "读取本地管理母号关联失败：" + _(k.value) + "，暂未取得完整关联。", 1), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: ye
					}, "重试关联读取")])) : d("", !0),
					y("div", {
						class: "tm-candidate-list",
						style: { "max-height": "210px" },
						"aria-busy": f.value
					}, [f.value && !v.value.length ? (n(), D("div", Ze, " 正在搜索本地账号… ")) : v.value.length ? d("", !0) : (n(), D("div", Qe, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (n(!0), D(m, null, o(v.value, (e) => (n(), D("div", {
						key: e.id,
						class: x(["tm-candidate-row", { "is-selected": C.value === e.id }]),
						style: { cursor: "pointer" },
						onClick: (t) => Te(e.id)
					}, [y("div", et, [y("input", {
						type: "radio",
						name: "tm_bind_manager_account",
						checked: C.value === e.id,
						"aria-label": `选择母号 ${e.email}`,
						onChange: (t) => Te(e.id)
					}, null, 40, tt), y("div", nt, [
						y("div", rt, [
							y("span", null, _(e.email), 1),
							y("span", it, "#" + _(e.id), 1),
							e.archived ? (n(), D("span", at, "已归档")) : d("", !0),
							y("span", ot, _(e.account_status), 1),
							we(e) ? (n(), D("span", st, "当前母号")) : d("", !0)
						]),
						w.value[e.id]?.length ? (n(), D("div", ct, [i[12] ||= y("span", null, "本地管理母号：", -1), (n(!0), D(m, null, o(w.value[e.id], (e) => (n(), D("span", {
							key: e.id,
							class: "acc-team-pill"
						}, _(e.display_name || e.name || e.workspace_id), 1))), 128))])) : d("", !0),
						e.team_memberships.length ? (n(), D("div", lt, [i[13] ||= y("span", null, "已关联 Team：", -1), (n(!0), D(m, null, o(e.team_memberships, (e) => (n(), D("span", {
							key: `${e.team_id}:${e.workspace_id}`,
							class: "acc-team-pill"
						}, _(e.display_name || e.name || `Team #${e.team_id}`) + " · " + _(E(oe)(e.role)), 1))), 128))])) : d("", !0)
					])]), y("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: ue.value || H.value,
						onClick: b((t) => ke(e.id), ["stop"])
					}, _(ue.value && C.value === e.id ? "探测中…" : "探测并核验工作区"), 9, ut)], 10, $e))), 128))], 8, Xe),
					le.value ? (n(), D("div", dt, [y("span", ft, [
						i[14] ||= O(" 已选账号：", -1),
						y("strong", null, _(le.value.email), 1),
						O("（#" + _(le.value.id) + "） ", 1)
					]), y("button", {
						type: "button",
						class: "tm-btn tm-btn--primary tm-btn--sm",
						disabled: ue.value || H.value,
						onClick: i[1] ||= (e) => ke()
					}, _(ue.value ? "正在探测工作区…" : "探测并核验工作区"), 9, pt)])) : d("", !0)
				]),
				j.value || M.value || N.value ? (n(), D("section", mt, [
					i[15] ||= y("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
					y("div", ht, [(n(), D(m, null, o(r, (e, t) => y("div", {
						key: e.key,
						class: x(["tm-probe-step", Zt(t)])
					}, [y("span", gt, _(Zt(t)["is-done"] ? "✓" : t + 1), 1), y("span", null, _(e.label), 1)], 2)), 64))]),
					N.value ? (n(), D("div", _t, [y("div", vt, [y("span", null, _(N.value), 1)]), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: !C.value || ue.value || H.value,
						onClick: i[2] ||= (e) => ke()
					}, " 重新探测 ", 8, yt)])) : d("", !0)
				])) : d("", !0),
				j.value && j.value.status === "success" && de.value ? (n(), D("div", bt, [i[16] ||= y("div", { class: "tm-banner__copy" }, [y("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), y("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: !C.value || ue.value || H.value,
					onClick: i[3] ||= (e) => ke()
				}, " 重新探测 ", 8, xt)])) : d("", !0),
				j.value && j.value.status === "success" ? (n(), D("section", St, [y("div", Ct, [i[17] ||= y("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), y("span", wt, " 核验账号：" + _(j.value.manager_account.email || `#${j.value.manager_account.id}`), 1)]), j.value.workspaces.length ? (n(), D("div", Et, [(n(!0), D(m, null, o(j.value.workspaces, (e) => (n(), D("div", {
					key: e.workspace_id,
					class: x(["tm-workspace-option", {
						"is-selected": R.value === e.workspace_id,
						"is-disabled": !Ae(e) || de.value
					}]),
					role: "radio",
					"aria-checked": R.value === e.workspace_id,
					"aria-disabled": !Ae(e) || de.value,
					onClick: (t) => je(e)
				}, [y("div", Ot, [y("input", {
					type: "radio",
					name: "tm_probe_workspace",
					checked: R.value === e.workspace_id,
					disabled: !Ae(e) || de.value || H.value,
					style: { "margin-top": "3px" },
					onChange: (t) => je(e)
				}, null, 40, kt), y("div", At, [
					y("div", jt, [
						y("span", null, _(e.name || e.workspace_id), 1),
						y("span", Mt, _(e.workspace_id), 1),
						y("span", Nt, _(e.workspace_type === "team" ? "Team" : e.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
						y("span", { class: x(["tm-badge", `tm-badge--${E(se)(e.role)}`]) }, _(E(oe)(e.role)), 3),
						y("span", { class: x(["tm-badge", e.can_manage === !0 ? "tm-badge--success" : e.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, _(e.can_manage === !0 ? "可管理" : e.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
					]),
					y("div", Pt, [y("span", null, _(Me(e.purchased_seats)), 1)]),
					Ae(e) ? d("", !0) : (n(), D("div", Ft, " 不可选原因：" + _(Xt(e)), 1))
				])])], 10, Dt))), 128))])) : (n(), D("div", Tt, [...i[18] ||= [y("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : d("", !0),
				!Z.value && j.value && j.value.status === "success" && fe.value ? (n(), D("section", It, [
					i[24] ||= y("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
					fe.value.purchased_seats === null ? (n(), D("div", Lt, [...i[19] ||= [y("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : d("", !0),
					y("div", Rt, [y("label", zt, [
						i[20] ||= y("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
						a(y("input", {
							"onUpdate:modelValue": i[4] ||= (e) => B.value = e,
							type: "text",
							maxlength: "120",
							placeholder: fe.value.name || "留空则使用远端工作区名称",
							disabled: H.value
						}, null, 8, Bt), [[te, B.value]]),
						i[21] ||= y("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
					]), y("label", Vt, [
						i[22] ||= y("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
						a(y("input", {
							"onUpdate:modelValue": i[5] ||= (e) => ne.value = e,
							type: "text",
							inputmode: "numeric",
							placeholder: "正整数（含母号），留空不设上限",
							disabled: H.value
						}, null, 8, Ht), [[te, ne.value]]),
						i[23] ||= y("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
					])])
				])) : d("", !0),
				V.value ? (n(), D("div", Ut, [y("div", Wt, _(V.value), 1), U.value ? (n(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: i[6] ||= (e) => c("openExistingTeam", U.value)
				}, " 打开已绑定 Team ")) : d("", !0)])) : d("", !0)
			]),
			y("div", Gt, [y("span", Kt, [Z.value ? (n(), D(m, { key: 0 }, [O(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (n(), D(m, { key: 1 }, [O(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), y("div", qt, [y("button", {
				type: "button",
				class: "tm-btn",
				disabled: H.value,
				onClick: en
			}, " 取消 ", 8, Jt), y("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !$.value,
				onClick: $t
			}, _(H.value ? "提交中…" : Z.value ? "确认更换母号" : "确认绑定工作区"), 9, Yt)])])
		], 40, Ne));
	}
}), Zt = ["aria-busy"], Qt = { class: "tm-dialog__head" }, $t = { class: "tm-dialog__desc" }, en = { class: "tm-mono" }, tn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, nn = ["disabled"], rn = { class: "tm-dialog__body" }, an = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, on = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, sn = ["onKeydown"], cn = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, ln = {
	key: 0,
	style: {
		padding: "12px 14px",
		border: "1px solid var(--ui-color-border)",
		"border-radius": "9px",
		background: "var(--ui-color-surface-subtle)",
		display: "grid",
		gap: "10px"
	}
}, un = { class: "tm-field" }, dn = ["disabled"], fn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, pn = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, mn = {
	key: 1,
	class: "tm-field__hint"
}, hn = ["disabled"], gn = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, _n = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, vn = { key: 0 }, yn = { key: 1 }, bn = { key: 2 }, xn = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, Sn = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, Cn = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, wn = { class: "tm-mono" }, Tn = [
	"checked",
	"disabled",
	"onChange"
], En = { class: "tm-mono" }, Dn = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, On = {
	key: 1,
	class: "tm-field__hint"
}, kn = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, An = { class: "tm-banner__copy" }, jn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, Mn = ["disabled"], Nn = { class: "tm-field__hint tm-tabular" }, Pn = ["aria-busy"], Fn = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, In = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Ln = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Rn = [
	"checked",
	"disabled",
	"onChange"
], zn = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, Bn = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Vn = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Hn = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Un = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, Wn = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Gn = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, Kn = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, qn = {
	key: 0,
	class: "tm-cell-sub"
}, Jn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, Yn = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, Xn = {
	key: 2,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Zn = ["disabled"], Qn = { class: "tm-field__hint tm-tabular" }, $n = ["disabled"], er = { class: "tm-dialog__foot" }, tr = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, nr = { class: "tm-tabular" }, rr = ["disabled"], ir = { class: "tm-dialog__foot-right" }, ar = ["disabled"], or = 20, sr = /* @__PURE__ */ t({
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
		let r = e, s = t, l = g();
		L(l, () => r.open && r.visible, () => r.visible);
		let u = g(""), f = g(!0), h = g(!1), v = g(!1), C = g(!1), w = g(!1), T = g(1), E = g(0), k = g(!1), A = g(""), j = g([]), M = g([]), N = c({}), P = g(!1), F = g(""), R = g(!1), z = g(""), B = g(null), ne = null, V = null, H = null, U = S(() => r.open && r.visible), re = S(() => new Set(M.value)), W = S(() => Math.max(1, Math.ceil(E.value / or))), ie = S(() => j.value.filter((e) => !e.disabled)), ae = S(() => ie.value.length > 0 && ie.value.every((e) => re.value.has(e.account.id)));
		function G(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function q() {
			H !== null && (window.clearTimeout(H), H = null), ne &&= (ne.abort(), null), V &&= (V.abort(), null), k.value = !1, R.value = !1;
		}
		function J() {
			M.value = [];
			for (let e of Object.keys(N)) delete N[e];
		}
		function Y() {
			q(), u.value = "", f.value = !0, h.value = !1, v.value = !1, C.value = !1, w.value = !1, T.value = 1, E.value = 0, j.value = [], A.value = "", J(), P.value = !1, F.value = "", z.value = "", B.value = null;
		}
		function oe() {
			return {
				page: T.value,
				page_size: or,
				...u.value.trim() ? { q: u.value.trim() } : {},
				scope: f.value ? "unassigned" : "all",
				archived: w.value ? "all" : "0",
				...h.value ? { has_access_token: "true" } : {},
				...v.value ? { has_password: "true" } : {},
				...C.value ? { totp_enabled: "true" } : {}
			};
		}
		async function se() {
			if (!U.value || !r.team) return;
			ne && ne.abort();
			let e = new AbortController();
			ne = e, k.value = !0, A.value = "";
			try {
				let t = await r.api.listCandidates(r.team.id, oe(), e.signal);
				if (e.signal.aborted || !U.value) return;
				j.value = t.items, E.value = t.total;
			} catch (t) {
				if (G(t) || e.signal.aborted) return;
				A.value = t instanceof I || t instanceof Error ? t.message : "加载候选账号失败";
			} finally {
				ne === e && (ne = null, k.value = !1);
			}
		}
		function X() {
			T.value = 1, se();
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
		function Q(e) {
			return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? K(e.reason_code) : $(e.category).label;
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
			if (!r.team || R.value) return;
			let e = F.value.split(/[\r\n,;，；\t ]+/).map((e) => e.trim()).filter(Boolean);
			if (!e.length) {
				z.value = "请先粘贴邮箱地址或本地账号 ID";
				return;
			}
			V && V.abort();
			let t = new AbortController();
			V = t, R.value = !0, z.value = "";
			try {
				let n = await r.api.resolveCandidates(r.team.id, e, t.signal);
				if (t.signal.aborted || !U.value) return;
				let i = 0, a = [], o = [], c = [];
				for (let e of n.items) if (e.match_status === "not_found") o.push(e.input);
				else if (e.match_status === "ambiguous") c.push({
					input: e.input,
					candidates: e.candidates
				});
				else for (let t of e.candidates) t.disabled ? a.push({
					email: t.account.email || `#${t.account.id}`,
					account_id: t.account.id,
					reason: Q(t)
				}) : (le(t.account.id, t.account.email), i++);
				B.value = a.length || o.length || c.length ? {
					matchedIneligible: a,
					notFound: o,
					ambiguous: c
				} : null, i > 0 ? s("notify", `已解析并勾选 ${i} 个可选账号`) : B.value || s("notify", "没有可勾选的账号");
			} catch (e) {
				if (G(e) || t.signal.aborted) return;
				z.value = e instanceof I || e instanceof Error ? e.message : "解析输入账号失败";
			} finally {
				V === t && (V = null, R.value = !1);
			}
		}
		function me(e) {
			e < 1 || e > W.value || k.value || (T.value = e, se());
		}
		function he() {
			r.team && s("openAdvancedInAccounts", {
				team_id: r.team.id,
				effective_name: r.team.display_name || r.team.name || r.team.workspace_id
			});
		}
		function ge() {
			M.value.length && s("confirmCandidates", {
				accountIds: [...M.value],
				expectedEmails: { ...N }
			});
		}
		function _e() {
			q(), s("close");
		}
		function ve(e) {
			let t = l.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && _e();
		}
		return i(() => [U.value, r.team?.id], ([e]) => {
			e ? (Y(), se()) : q();
		}, { immediate: !0 }), ee(() => {
			q();
		}), (t, r) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": k.value || R.value,
			onCancel: b(_e, ["prevent"]),
			onClick: ve
		}, [
			y("div", Qt, [y("div", null, [
				r[13] ||= y("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				r[14] ||= y("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				y("p", $t, [e.team ? (n(), D(m, { key: 0 }, [
					r[10] ||= O(" 目标 Team：", -1),
					y("strong", null, _(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					r[11] ||= O(" （", -1),
					y("span", en, _(e.team.workspace_id), 1),
					r[12] ||= O("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : d("", !0)])
			]), y("div", tn, [y("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: he
			}, " 去账号页高级筛选选人 → ", 8, nn), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: _e
			}, " × ")])]),
			y("div", rn, [
				y("div", an, [y("div", on, [
					r[15] ||= y("svg", {
						class: "tm-search-box__icon",
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [y("circle", {
						cx: "11",
						cy: "11",
						r: "7"
					}), y("path", { d: "m20 20-3.5-3.5" })], -1),
					a(y("input", {
						"onUpdate:modelValue": r[0] ||= (e) => u.value = e,
						type: "search",
						placeholder: "搜索候选账号邮箱或 #ID…",
						"aria-label": "搜索候选账号",
						onInput: ce,
						onKeydown: p(b(X, ["prevent"]), ["enter"])
					}, null, 40, sn), [[te, u.value]]),
					u.value ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-search-box__clear",
						"aria-label": "清空搜索",
						onClick: Z
					}, " × ")) : d("", !0)
				]), y("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: r[1] ||= (e) => P.value = !P.value
				}, _(P.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]),
				y("div", cn, [
					y("button", {
						type: "button",
						class: x(["tm-pill-toggle", { "is-active": f.value }]),
						onClick: r[2] ||= (e) => {
							f.value = !f.value, X();
						}
					}, " 仅未归属任何 Team ", 2),
					y("button", {
						type: "button",
						class: x(["tm-pill-toggle", { "is-active": h.value }]),
						onClick: r[3] ||= (e) => {
							h.value = !h.value, X();
						}
					}, " 有 Token ", 2),
					y("button", {
						type: "button",
						class: x(["tm-pill-toggle", { "is-active": v.value }]),
						onClick: r[4] ||= (e) => {
							v.value = !v.value, X();
						}
					}, " 有密码 ", 2),
					y("button", {
						type: "button",
						class: x(["tm-pill-toggle", { "is-active": C.value }]),
						onClick: r[5] ||= (e) => {
							C.value = !C.value, X();
						}
					}, " 已启用 2FA ", 2),
					y("button", {
						type: "button",
						class: x(["tm-pill-toggle", { "is-active": w.value }]),
						onClick: r[6] ||= (e) => {
							w.value = !w.value, X();
						}
					}, " 包含归档账号 ", 2)
				]),
				P.value ? (n(), D("section", ln, [
					y("div", un, [r[16] ||= y("div", { style: {
						display: "flex",
						"align-items": "center",
						"justify-content": "space-between",
						gap: "8px"
					} }, [y("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), y("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), a(y("textarea", {
						"onUpdate:modelValue": r[7] ||= (e) => F.value = e,
						rows: "3",
						placeholder: "例如：\nuser-a@example.com\n1024, 1025",
						disabled: R.value
					}, null, 8, dn), [[te, F.value]])]),
					y("div", fn, [z.value ? (n(), D("span", pn, _(z.value), 1)) : (n(), D("span", mn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), y("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: R.value,
						onClick: pe
					}, _(R.value ? "解析中…" : "解析并勾选"), 9, hn)]),
					B.value ? (n(), D("div", gn, [
						y("div", _n, [
							B.value.matchedIneligible.length ? (n(), D("span", vn, [
								r[17] ||= O(" 不可选跳过：", -1),
								y("strong", null, _(B.value.matchedIneligible.length), 1),
								r[18] ||= O(" 个 ", -1)
							])) : d("", !0),
							B.value.notFound.length ? (n(), D("span", yn, [
								r[19] ||= O(" 未找到：", -1),
								y("strong", null, _(B.value.notFound.length), 1),
								r[20] ||= O(" 项 ", -1)
							])) : d("", !0),
							B.value.ambiguous.length ? (n(), D("span", bn, [
								r[21] ||= O(" 同名冲突：", -1),
								y("strong", null, _(B.value.ambiguous.length), 1),
								r[22] ||= O(" 项 ", -1)
							])) : d("", !0)
						]),
						B.value.matchedIneligible.length ? (n(), D("div", xn, [r[23] ||= y("strong", null, "不可选明细：", -1), (n(!0), D(m, null, o(B.value.matchedIneligible, (e) => (n(), D("div", { key: `skip:${e.account_id}` }, _(e.email) + " (#" + _(e.account_id) + ") — " + _(e.reason), 1))), 128))])) : d("", !0),
						B.value.notFound.length ? (n(), D("div", Sn, " 未找到项：" + _(B.value.notFound.join("、")), 1)) : d("", !0),
						B.value.ambiguous.length ? (n(), D("div", Cn, [r[25] ||= y("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (n(!0), D(m, null, o(B.value.ambiguous, (e) => (n(), D("div", {
							key: e.input,
							style: {
								padding: "8px 10px",
								border: "1px solid var(--ui-color-border)",
								"border-radius": "7px",
								background: "var(--ui-color-surface)",
								display: "grid",
								gap: "5px"
							}
						}, [y("div", null, [r[24] ||= O("输入项：", -1), y("span", wn, _(e.input), 1)]), (n(!0), D(m, null, o(e.candidates, (e) => (n(), D("label", {
							key: e.account.id,
							style: {
								display: "flex",
								"align-items": "center",
								gap: "8px"
							}
						}, [
							y("input", {
								type: "checkbox",
								checked: re.value.has(e.account.id),
								disabled: e.disabled,
								onChange: (t) => de(e.account.id, e.account.email, !e.disabled)
							}, null, 40, Tn),
							y("span", null, _(e.account.email), 1),
							y("span", En, "#" + _(e.account.id), 1),
							e.account.archived ? (n(), D("span", Dn, "已归档")) : d("", !0),
							y("span", { class: x(["tm-badge", `tm-badge--${$(e.category).tone}`]) }, _($(e.category).label), 3),
							e.disabled && e.reason_code ? (n(), D("span", On, _(Q(e)), 1)) : d("", !0)
						]))), 128))]))), 128))])) : d("", !0)
					])) : d("", !0)
				])) : d("", !0),
				A.value ? (n(), D("div", kn, [y("div", An, _(A.value), 1), y("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: se
				}, "重试")])) : d("", !0),
				y("div", jn, [y("button", {
					type: "button",
					class: "tm-link-btn",
					disabled: !ie.value.length,
					onClick: fe
				}, _(ae.value ? "取消勾选本页可选" : `全选本页可选 (${ie.value.length})`), 9, Mn), y("span", Nn, " 共 " + _(E.value) + " 条候选 · 第 " + _(T.value) + " / " + _(W.value) + " 页 ", 1)]),
				y("div", {
					class: "tm-candidate-list",
					"aria-busy": k.value
				}, [k.value && !j.value.length ? (n(), D("div", Fn, " 正在加载候选账号… ")) : j.value.length ? d("", !0) : (n(), D("div", In, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (n(!0), D(m, null, o(j.value, (e) => (n(), D("label", {
					key: e.account.id,
					class: x(["tm-candidate-row", { "is-disabled": e.disabled }])
				}, [y("div", Ln, [y("input", {
					type: "checkbox",
					checked: re.value.has(e.account.id),
					disabled: e.disabled,
					onChange: (t) => de(e.account.id, e.account.email, !e.disabled)
				}, null, 40, Rn), y("div", zn, [y("div", Bn, [
					y("span", null, _(e.account.email), 1),
					y("span", Vn, "#" + _(e.account.id), 1),
					e.account.archived ? (n(), D("span", Hn, "已归档")) : d("", !0),
					e.has_access_token ? (n(), D("span", Un, "Token")) : d("", !0),
					e.has_password ? (n(), D("span", Wn, "密码")) : d("", !0),
					e.totp_enabled ? (n(), D("span", Gn, "2FA")) : d("", !0),
					e.email_status === "invalid" ? (n(), D("span", Kn, "邮箱失效")) : d("", !0)
				]), e.disabled || e.other_teams.length ? (n(), D("div", qn, _(Q(e)), 1)) : d("", !0)])]), y("div", Jn, [e.category === "another_team" && e.other_teams.length ? (n(), D("span", Yn, _(e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : d("", !0), y("span", { class: x(["tm-badge", `tm-badge--${$(e.category).tone}`]) }, _($(e.category).label), 3)])], 2))), 128))], 8, Pn),
				W.value > 1 ? (n(), D("div", Xn, [
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: T.value <= 1 || k.value,
						onClick: r[8] ||= (e) => me(T.value - 1)
					}, " 上一页 ", 8, Zn),
					y("span", Qn, _(T.value) + " / " + _(W.value), 1),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: T.value >= W.value || k.value,
						onClick: r[9] ||= (e) => me(T.value + 1)
					}, " 下一页 ", 8, $n)
				])) : d("", !0)
			]),
			y("div", er, [y("div", tr, [y("strong", nr, "已选 " + _(M.value.length) + " 个候选账号", 1), y("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !M.value.length,
				onClick: J
			}, " 清空已选 ", 8, rr)]), y("div", ir, [y("button", {
				type: "button",
				class: "tm-btn",
				onClick: _e
			}, "取消"), y("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !M.value.length,
				onClick: ge
			}, " 下一步：本地预览与席位核对 ", 8, ar)])])
		], 40, Zt));
	}
});
// src/features/teams/useTeamPolling.ts
function cr() {
	return typeof document < "u" && !!document.hidden;
}
function lr(e) {
	let t = Math.max(500, e.intervalMs ?? 3e3), n = g(!1), r, a = !1, o = !1, s = 0, c;
	function l() {
		r !== void 0 && (clearTimeout(r), r = void 0), n.value = !1;
	}
	function d() {
		return !o && e.visible() && !cr() && e.shouldPoll();
	}
	function f(e) {
		l(), d() && e === s && (n.value = !0, r = setTimeout(() => {
			r = void 0, !d() || e !== s ? n.value = !1 : p(e);
		}, t));
	}
	async function p(t) {
		if (d() && t === s) {
			if (a) c = t;
			else {
				a = !0, n.value = !0;
				try {
					await e.onPoll();
				} finally {
					a = !1;
					let e = c;
					c = void 0, e !== void 0 && e === s && d() ? p(e) : !o && t === s && d() ? f(t) : n.value = !1;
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
	function _(e) {
		d() ? e ? m() : r === void 0 && !a && f(s) : h();
	}
	function v() {
		cr() ? h() : _(!0);
	}
	return typeof document < "u" && document.addEventListener("visibilitychange", v), i([() => e.visible(), () => e.shouldPoll()], ([e, t], n) => {
		_(n?.[0] === !1 && e === !0 && t);
	}, { immediate: !0 }), u(() => {
		o = !0, h(), typeof document < "u" && document.removeEventListener("visibilitychange", v);
	}), {
		isPolling: n,
		triggerNow: m,
		stop: h
	};
}
// src/features/teams/TeamInvitationsTab.vue?vue&type=script&setup=true&lang.ts
var ur = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, dr = { class: "ui-list-count" }, fr = { key: 0 }, pr = { class: "tm-search-box" }, mr = ["disabled"], hr = ["disabled"], gr = ["disabled"], _r = {
	key: 0,
	class: "ui-list-bulkbar"
}, vr = { class: "ui-list-bulkbar__count" }, yr = ["aria-busy"], br = { scope: "col" }, xr = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, Sr = [
	"checked",
	"indeterminate",
	"disabled"
], Cr = { scope: "col" }, wr = { style: {
	display: "grid",
	gap: "10px"
} }, Tr = { class: "tm-field" }, Er = ["value"], Dr = ["value"], Or = { class: "tm-field" }, kr = ["value"], Ar = ["value"], jr = { class: "list-filter-actions" }, Mr = { scope: "col" }, Nr = { style: {
	display: "grid",
	gap: "10px"
} }, Pr = { class: "tm-field" }, Fr = ["value"], Ir = ["value"], Lr = { class: "tm-field" }, Rr = ["value"], zr = ["value"], Br = { class: "list-filter-actions" }, Vr = { scope: "col" }, Hr = { scope: "col" }, Ur = { "data-label": "目标账号" }, Wr = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Gr = [
	"aria-label",
	"checked",
	"onChange"
], Kr = { class: "tm-cell-stack" }, qr = { class: "tm-cell-primary" }, Jr = ["title"], Yr = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Xr = ["onClick"], Zr = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Qr = { "data-label": "业务事实" }, $r = { class: "tm-cell-stack" }, ei = { class: "tm-cell-primary" }, ti = { class: "tm-cell-sub" }, ni = { "data-label": "执行与阶段" }, ri = { class: "tm-cell-stack" }, ii = { class: "tm-cell-primary" }, ai = {
	key: 0,
	class: "tm-badge__dot"
}, oi = ["title"], si = { "data-label": "结果摘要" }, ci = { key: 0 }, li = { class: "tm-mono" }, ui = { "data-label": "时间" }, di = { class: "tm-cell-stack" }, fi = { class: "tm-cell-sub" }, pi = { class: "tm-cell-sub" }, mi = { "data-label": "操作" }, hi = { class: "tm-row-actions" }, gi = ["disabled", "onClick"], _i = ["disabled", "onClick"], vi = ["onClick"], yi = {
	key: 3,
	class: "tm-cell-sub"
}, bi = /* @__PURE__ */ t({
	__name: "TeamInvitationsTab",
	props: {
		api: {},
		teamId: {},
		visible: { type: Boolean },
		callbacks: {},
		joinRequestId: {}
	},
	emits: ["refresh-team", "clear-join-request"],
	setup(e, { expose: t, emit: s }) {
		let u = e, f = s, C = [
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
		], w = [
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
		], T = Object.entries(ge).map(([e, t]) => ({
			value: e,
			label: t
		})), A = Object.entries(be).map(([e, t]) => ({
			value: e,
			label: t
		})), j = c({
			page: 1,
			page_size: 20,
			q: "",
			invitation_state: "",
			membership_state: "",
			execution_status: "",
			stage: "",
			join_request_id: u.joinRequestId || ""
		}), M = g(""), N = g(null), P = g(!1), F = g(!1), I = g(""), L = g([]), R = g(0), z = g({}), B = g(u.joinRequestId || ""), G = g(!!u.joinRequestId), K = g(/* @__PURE__ */ new Set()), q = g(/* @__PURE__ */ new Set()), J = g(/* @__PURE__ */ new Set()), { widths: Y, total: oe, resize: se, resizeWithKeyboard: X } = ne({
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
			let e = u.teamId, t = ue;
			return {
				teamId: e,
				current: () => t === ue && e === u.teamId
			};
		}
		function fe(e) {
			return `tm-badge--${e}`;
		}
		function Q(e, t) {
			let n = z.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let pe = S(() => L.value.length > 0 && L.value.every((e) => K.value.has(e.id))), me = S(() => !pe.value && L.value.some((e) => K.value.has(e.id))), ye = S(() => K.value.size ? q.value.size === 0 : L.value.some((e) => !De(e))), Se = S(() => {
			let e = K.value.size, t = q.value.size;
			return e && t ? t === e ? "批量重试发送" : "批量重试处理" : !e && L.value.length && L.value.every(De) ? "批量重试发送" : "批量重跑";
		});
		function Ce(e) {
			let t = new Set(K.value), n = new Set(q.value);
			for (let r of L.value) e ? (t.add(r.id), De(r) && n.add(r.id)) : (t.delete(r.id), n.delete(r.id));
			K.value = t, q.value = n;
		}
		function we(e, t) {
			let n = new Set(K.value), r = new Set(q.value);
			t ? (n.add(e.id), De(e) && r.add(e.id)) : (n.delete(e.id), r.delete(e.id)), K.value = n, q.value = r;
		}
		function Te() {
			K.value = /* @__PURE__ */ new Set(), q.value = /* @__PURE__ */ new Set();
		}
		let Ae = S(() => {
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
				label: `邀请状态：${he(j.invitation_state)}`,
				removeLabel: "清除邀请状态筛选"
			}), j.membership_state && e.push({
				key: "membership_state",
				label: `成员状态：${$(j.membership_state)}`,
				removeLabel: "清除成员状态筛选"
			}), j.execution_status && e.push({
				key: "execution_status",
				label: `执行状态：${ve(j.execution_status)}`,
				removeLabel: "清除执行状态筛选"
			}), j.stage && e.push({
				key: "stage",
				label: `阶段：${xe(j.stage)}`,
				removeLabel: "清除阶段筛选"
			}), e;
		}), je = S(() => Ae.value.length > 0);
		function Me(e) {
			e === "q" ? (clearTimeout(ce), M.value = "", j.q = "") : e === "join_request_id" ? (j.join_request_id = "", f("clear-join-request")) : e === "invitation_state" ? j.invitation_state = "" : e === "membership_state" ? j.membership_state = "" : e === "execution_status" ? j.execution_status = "" : e === "stage" && (j.stage = ""), j.page = 1, ze();
		}
		function Ne() {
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
			if (!u.visible || !u.teamId) return;
			Z?.abort();
			let t = new AbortController();
			Z = t;
			let n = ++le, r = u.teamId;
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
				let e = await u.api.listInvitations(r, i, t.signal);
				if (t.signal.aborted || n !== le || u.teamId !== r) return;
				if (L.value = e.items, R.value = e.total, B.value) {
					let e = await u.api.getJoinRequest(r, B.value, {
						page: 1,
						page_size: 1
					}, t.signal);
					if (t.signal.aborted || n !== le) return;
					G.value = ["preparing", ..._e].includes(e.request.status);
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
			if (De(e)) return;
			let t = de(), n = new Set(J.value);
			n.add(e.id), J.value = n;
			try {
				let n = await u.api.continueInvitation(t.teamId, e.id);
				if (!t.current()) return;
				B.value = n.id, G.value = !0, u.callbacks.notify(n.reused ? `已复用当前进行中的入组执行（${e.email_snapshot}）` : `已受理继续加入（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && f("refresh-team");
			} catch (e) {
				if (!t.current()) return;
				u.callbacks.notify(e instanceof Error ? e.message : "继续加入提交失败");
			} finally {
				if (t.current()) {
					let t = new Set(J.value);
					t.delete(e.id), J.value = t;
				}
			}
		}
		async function Ve(e) {
			let t = de(), n = new Set(J.value);
			n.add(e.id), J.value = n;
			try {
				let n = await u.api.retryInvitation(t.teamId, e.id);
				if (!t.current()) return;
				B.value = n.id, G.value = !0, u.callbacks.notify(n.reused ? `已复用当前活跃执行（${e.email_snapshot}）` : De(e) ? `已受理重新发送邀请（${e.email_snapshot}），由对方自行接受` : `已创建重跑任务（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && f("refresh-team");
			} catch (n) {
				if (!t.current()) return;
				u.callbacks.notify(n instanceof Error ? n.message : De(e) ? "重试发送提交失败" : "重跑提交失败");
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
			let t = de();
			F.value = !0;
			try {
				let n = await u.api.continueInvitationsBulk(t.teamId, e);
				if (!t.current()) return;
				B.value = n.id, G.value = !0, u.callbacks.notify(`批量继续加入已持久受理 ${n.counts.unique_count} 项，等待后台逐项处理`), Te(), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && f("refresh-team");
			} catch (e) {
				if (!t.current()) return;
				u.callbacks.notify(e instanceof Error ? e.message : "批量继续加入失败");
			} finally {
				t.current() && (F.value = !1);
			}
		}
		async function Ue() {
			let e = [...K.value];
			if (!e.length || F.value) return;
			let t = Se.value, n = q.value.size === e.length, r = de();
			F.value = !0;
			try {
				let i = await u.api.retryInvitationsBulk(r.teamId, e);
				if (!r.current()) return;
				B.value = i.id, G.value = !0, u.callbacks.notify(`${t}已持久受理 ${i.counts.unique_count} 项，${n ? "由对方自行接受邀请" : "等待后台逐项处理"}`), Te(), await ze({
					silent: !0,
					includeFacets: 0
				}), r.current() && f("refresh-team");
			} catch (e) {
				if (!r.current()) return;
				u.callbacks.notify(e instanceof Error ? e.message : `${t}失败`);
			} finally {
				r.current() && (F.value = !1);
			}
		}
		return lr({
			visible: () => u.visible,
			shouldPoll: () => G.value || L.value.some((e) => _e.has(e.latest_execution.status)),
			onPoll: async () => {
				await ze({
					silent: !0,
					includeFacets: 0
				}), f("refresh-team");
			},
			intervalMs: 3e3
		}), i(M, (e) => {
			clearTimeout(ce);
			let t = e.trim();
			t !== j.q && (ce = setTimeout(() => {
				j.q = t, j.page = 1, ze();
			}, 250));
		}), i(() => u.joinRequestId, (e) => {
			let t = e || "";
			t !== j.join_request_id && (j.join_request_id = t, B.value = t, G.value = !!t, j.page = 1, ze());
		}), i(() => u.teamId, () => {
			ue += 1, J.value = /* @__PURE__ */ new Set(), F.value = !1, j.page = 1, Te(), B.value = u.joinRequestId || "", G.value = !!B.value, L.value = [], R.value = 0, z.value = {}, ze();
		}, { immediate: !0 }), i(() => u.visible, (e) => {
			e ? ze() : (Z?.abort(), Z = null, le += 1, P.value = !1);
		}), ee(() => {
			ue += 1, clearTimeout(ce), Z?.abort();
		}), t({ refresh: () => ze() }), (t, i) => (n(), D("section", ur, [
			l(ie, { filtered: je.value }, {
				actions: r(() => [
					ye.value ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !K.value.size || F.value,
						onClick: i[2] ||= (e) => void He()
					}, _(F.value ? "处理中…" : "批量继续加入"), 9, mr)) : d("", !0),
					y("button", {
						type: "button",
						class: "tm-btn",
						disabled: !K.value.size || F.value,
						onClick: i[3] ||= (e) => void Ue()
					}, _(Se.value), 9, hr),
					y("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P.value,
						onClick: i[4] ||= (e) => void ze()
					}, _(P.value ? "刷新中…" : "刷新"), 9, gr)
				]),
				default: r(() => [
					y("span", dr, [O(" 共 " + _(R.value.toLocaleString()) + " 条邀请记录 ", 1), K.value.size ? (n(), D("small", fr, "已选 " + _(K.value.size) + " 项", 1)) : d("", !0)]),
					y("div", pr, [
						i[27] ||= y("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [y("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), y("path", { d: "m10.5 10.5 3 3" })], -1),
						a(y("input", {
							"onUpdate:modelValue": i[0] ||= (e) => M.value = e,
							type: "search",
							"aria-label": "搜索邀请记录",
							placeholder: "搜索邮箱 / 本地账号 ID",
							onKeydown: i[1] ||= p(b((e) => {
								j.q = M.value.trim(), j.page = 1, ze();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, M.value]]),
						M.value ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Pe
						}, " × ")) : d("", !0)
					]),
					l(U, {
						items: Ae.value,
						onRemove: Me
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			K.value.size ? (n(), D("div", _r, [y("span", vr, "已跨页选中 " + _(K.value.size) + " 条邀请记录", 1), y("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: Te
			}, " 清空选择 ")])) : d("", !0),
			y("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "邀请与入组表格，可横向滚动",
				"aria-busy": P.value
			}, [y("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: h({ "--ui-table-width": `${E(oe)}px` })
			}, [
				i[43] ||= y("caption", { class: "ui-sr-only" }, "工作区邀请记录与入组状态（严格六列）", -1),
				y("colgroup", null, [(n(!0), D(m, null, o(E(Y), (e, t) => (n(), D("col", {
					key: t,
					style: h({ width: `${e}px` })
				}, null, 4))), 128))]),
				y("thead", null, [y("tr", null, [
					y("th", br, [y("span", xr, [y("input", {
						type: "checkbox",
						"aria-label": "全选当前页邀请记录",
						checked: pe.value,
						indeterminate: me.value,
						disabled: !L.value.length,
						onChange: i[5] ||= (e) => Ce(e.target.checked)
					}, null, 40, Sr), i[28] ||= y("span", null, "目标账号", -1)]), l(V, {
						label: "目标账号",
						onStart: i[6] ||= (e) => E(se)(0, e),
						onNudge: i[7] ||= (e) => E(X)(0, e)
					})]),
					y("th", Cr, [l(H, {
						label: "业务事实",
						active: !!(j.invitation_state || j.membership_state),
						summary: [j.invitation_state ? E(he)(j.invitation_state) : "", j.membership_state ? E($)(j.membership_state) : ""].filter(Boolean).join(" · "),
						open: e.visible && N.value === "business",
						"onUpdate:open": i[12] ||= (e) => N.value = e ? "business" : null
					}, {
						default: r(() => [y("div", wr, [
							y("label", Tr, [i[30] ||= y("span", { class: "tm-field__label" }, "邀请状态", -1), y("select", {
								value: j.invitation_state,
								"aria-label": "筛选邀请状态",
								onChange: i[8] ||= (e) => Fe("invitation_state", e.target.value)
							}, [i[29] ||= y("option", { value: "" }, "全部邀请状态", -1), (n(), D(m, null, o(C, (e) => y("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _(Q("invitation_state", e.value) === null ? "" : ` (${Q("invitation_state", e.value)})`), 9, Dr)), 64))], 40, Er)]),
							y("label", Or, [i[32] ||= y("span", { class: "tm-field__label" }, "成员状态", -1), y("select", {
								value: j.membership_state,
								"aria-label": "筛选成员状态",
								onChange: i[9] ||= (e) => Fe("membership_state", e.target.value)
							}, [i[31] ||= y("option", { value: "" }, "全部成员状态", -1), (n(), D(m, null, o(w, (e) => y("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _(Q("membership_state", e.value) === null ? "" : ` (${Q("membership_state", e.value)})`), 9, Ar)), 64))], 40, kr)]),
							y("div", jr, [y("button", {
								type: "button",
								onClick: i[10] ||= (e) => {
									j.invitation_state = "", j.membership_state = "", j.page = 1, N.value = null, ze();
								}
							}, " 清除 "), y("button", {
								type: "button",
								class: "list-filter-primary",
								onClick: i[11] ||= (e) => N.value = null
							}, "完成")])
						])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "业务事实",
						onStart: i[13] ||= (e) => E(se)(1, e),
						onNudge: i[14] ||= (e) => E(X)(1, e)
					})]),
					y("th", Mr, [l(H, {
						label: "执行与阶段",
						active: !!(j.execution_status || j.stage),
						summary: [j.execution_status ? E(ve)(j.execution_status) : "", j.stage ? E(xe)(j.stage) : ""].filter(Boolean).join(" · "),
						open: e.visible && N.value === "execution",
						"onUpdate:open": i[19] ||= (e) => N.value = e ? "execution" : null
					}, {
						default: r(() => [y("div", Nr, [
							y("label", Pr, [i[34] ||= y("span", { class: "tm-field__label" }, "执行状态", -1), y("select", {
								value: j.execution_status,
								"aria-label": "筛选执行状态",
								onChange: i[15] ||= (e) => Ie("execution_status", e.target.value)
							}, [i[33] ||= y("option", { value: "" }, "全部执行状态", -1), (n(!0), D(m, null, o(E(T), (e) => (n(), D("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _(Q("execution_status", e.value) === null ? "" : ` (${Q("execution_status", e.value)})`), 9, Ir))), 128))], 40, Fr)]),
							y("label", Lr, [i[36] ||= y("span", { class: "tm-field__label" }, "当前阶段", -1), y("select", {
								value: j.stage,
								"aria-label": "筛选当前阶段",
								onChange: i[16] ||= (e) => Ie("stage", e.target.value)
							}, [i[35] ||= y("option", { value: "" }, "全部阶段", -1), (n(!0), D(m, null, o(E(A), (e) => (n(), D("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _(Q("stage", e.value) === null ? "" : ` (${Q("stage", e.value)})`), 9, zr))), 128))], 40, Rr)]),
							y("div", Br, [y("button", {
								type: "button",
								onClick: i[17] ||= (e) => {
									j.execution_status = "", j.stage = "", j.page = 1, N.value = null, ze();
								}
							}, " 清除 "), y("button", {
								type: "button",
								class: "list-filter-primary",
								onClick: i[18] ||= (e) => N.value = null
							}, "完成")])
						])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "执行与阶段",
						onStart: i[20] ||= (e) => E(se)(2, e),
						onNudge: i[21] ||= (e) => E(X)(2, e)
					})]),
					y("th", Vr, [i[37] ||= O(" 结果摘要 ", -1), l(V, {
						label: "结果摘要",
						onStart: i[22] ||= (e) => E(se)(3, e),
						onNudge: i[23] ||= (e) => E(X)(3, e)
					})]),
					y("th", Hr, [i[38] ||= O(" 时间 ", -1), l(V, {
						label: "时间",
						onStart: i[24] ||= (e) => E(se)(4, e),
						onNudge: i[25] ||= (e) => E(X)(4, e)
					})]),
					i[39] ||= y("th", { scope: "col" }, "操作", -1)
				])]),
				y("tbody", null, [(n(!0), D(m, null, o(L.value, (t) => (n(), D("tr", {
					key: t.id,
					class: x({ "is-selected": K.value.has(t.id) })
				}, [
					y("td", Ur, [y("div", Wr, [y("input", {
						type: "checkbox",
						style: { "margin-top": "3px" },
						"aria-label": `选择邀请记录 ${t.email_snapshot}`,
						checked: K.value.has(t.id),
						onChange: (e) => we(t, e.target.checked)
					}, null, 40, Gr), y("div", Kr, [y("div", qr, [y("span", { title: t.email_snapshot || void 0 }, _(t.email_snapshot || t.account?.email || "未返回"), 9, Jr)]), y("div", Yr, [t.account?.id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
					}, " #" + _(t.account?.id), 9, Xr)) : (n(), D(m, { key: 1 }, [i[40] ||= y("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), i[41] ||= y("span", null, "非本系统管理", -1)], 64)), t.account?.archived ? (n(), D("span", Zr, "已归档")) : d("", !0)])])])]),
					y("td", Qr, [y("div", $r, [y("div", ei, [y("span", { class: x(["tm-badge", fe(E(Ee)(t).tone)]) }, _(E(Ee)(t).primary), 3)]), y("div", ti, _(E(Ee)(t).secondary), 1)])]),
					y("td", ni, [y("div", ri, [y("div", ii, [y("span", { class: x(["tm-badge", fe(E(Oe)(t).tone)]) }, [E(_e).has(t.latest_execution.status) ? (n(), D("span", ai)) : d("", !0), O(" " + _(E(Oe)(t).primary), 1)], 2)]), y("div", {
						class: "tm-cell-sub",
						title: E(Oe)(t).secondary
					}, _(E(Oe)(t).secondary), 9, oi)])]),
					y("td", si, [l(W, {
						label: E(ke)(t).label,
						secondary: E(ke)(t).secondary,
						tone: E(ke)(t).tone,
						title: E(ke)(t).detail || E(ke)(t).label
					}, k({ _: 2 }, [E(ke)(t).detail ? {
						name: "details",
						fn: r(() => [t.latest_execution.error_info?.code ? (n(), D("p", ci, [i[42] ||= O(" 原因码：", -1), y("span", li, _(t.latest_execution.error_info?.code), 1)])) : d("", !0), y("p", null, _(E(ke)(t).detail), 1)]),
						key: "0"
					} : void 0]), 1032, [
						"label",
						"secondary",
						"tone",
						"title"
					])]),
					y("td", ui, [y("div", di, [y("div", fi, " 核验于：" + _(t.last_verified_at ? e.callbacks.formatDateTime(t.last_verified_at) : "—"), 1), y("div", pi, " 更新于：" + _(e.callbacks.formatDateTime(t.updated_at)), 1)])]),
					y("td", mi, [y("div", hi, [
						t.actions.continue.enabled && !E(De)(t) ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--soft",
							disabled: J.value.has(t.id),
							onClick: (e) => void Be(t)
						}, " 继续加入 ", 8, gi)) : d("", !0),
						t.actions.retry.enabled ? (n(), D("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: J.value.has(t.id),
							onClick: (e) => void Ve(t)
						}, _(E(De)(t) ? "重试发送" : "重跑"), 9, _i)) : d("", !0),
						t.actions.view_task.enabled && t.latest_execution.task_id ? (n(), D("button", {
							key: 2,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--ghost",
							onClick: (n) => e.callbacks.openTask(t.latest_execution.task_id, t.latest_execution.run_id)
						}, " 查看任务 ", 8, vi)) : d("", !0),
						(!t.actions.continue.enabled || E(De)(t)) && !t.actions.retry.enabled && !(t.actions.view_task.enabled && t.latest_execution.task_id) ? (n(), D("span", yi, " — ")) : d("", !0)
					])])
				], 2))), 128)), L.value.length ? d("", !0) : (n(), v(ae, {
					key: 0,
					colspan: 6,
					loading: P.value,
					error: I.value,
					"loading-title": "正在加载邀请与入组记录",
					"loading-text": "同步当前工作区的远端邀请与入组进度",
					"error-title": "加载邀请记录失败",
					title: je.value ? "没有匹配的邀请记录" : "暂无邀请与入组记录",
					text: je.value ? "可调整搜索或筛选条件后重试。" : "可通过「加入账号」或「邀请外部账号」发起邀请，也可同步工作区读取已有邀请。",
					"retry-label": "重试",
					onRetry: i[26] ||= (e) => void ze()
				}, {
					default: r(() => [!P.value && !I.value && je.value ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: Ne
					}, " 清除筛选条件 ")) : d("", !0)]),
					_: 1
				}, 8, [
					"loading",
					"error",
					"title",
					"text"
				]))])
			], 4)], 8, yr),
			l(re, {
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
}), xi = ["aria-busy"], Si = { class: "tm-dialog__head" }, Ci = {
	id: "teamMemberRolesDialogTitle",
	class: "tm-dialog__title"
}, wi = {
	key: 0,
	class: "tm-dialog__desc"
}, Ti = {
	key: 1,
	class: "tm-dialog__desc"
}, Ei = ["aria-label"], Di = ["id"], Oi = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, ki = { class: "tm-cell-stack" }, Ai = { class: "tm-cell-sub" }, ji = {
	key: 0,
	class: "tm-cell-sub"
}, Mi = {
	key: 1,
	class: "tm-field"
}, Ni = ["disabled", "aria-describedby"], Pi = ["value", "disabled"], Fi = {
	key: 2,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, Ii = {
	key: 3,
	class: "tm-field__hint"
}, Li = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ri = { class: "tm-banner__copy" }, zi = { class: "tm-dialog__foot" }, Bi = {
	key: 0,
	class: "tm-field__hint"
}, Vi = {
	key: 1,
	class: "tm-field__hint"
}, Hi = { class: "tm-dialog__foot-right" }, Ui = ["form", "disabled"], Wi = /* @__PURE__ */ t({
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
		let r = e, s = t, c = g(), l = S(() => r.open && r.visible), u = S(() => r.action === "leave"), p = S(() => u.value ? "teamMemberLeaveForm" : "teamMemberRolesForm");
		L(c, () => l.value, () => r.visible);
		let h = g("member"), v = g(!1), C = g(""), w = [
			"owner",
			"admin",
			"member"
		], te = S(() => !!r.managerAccountId && r.members.some((e) => e.account?.id === r.managerAccountId)), T = S(() => r.members.length > 0 && r.members.every(M)), O = S(() => te.value && h.value !== "owner"), k = S(() => r.members.map((e) => ({
			member: e,
			reason: j(e, r.managerAccountId)
		}))), A = S(() => k.value.filter((e) => !e.reason).length), N = S(() => v.value || !r.members.length || (u.value ? A.value !== r.members.length : !T.value || O.value)), P = 0, F = null;
		function I() {
			P += 1, F?.abort(), F = null, v.value = !1, C.value = "";
		}
		i([
			() => r.open,
			() => r.teamId,
			() => r.visible,
			() => r.members,
			() => r.action
		], () => {
			I();
			let e = r.members[0]?.role;
			h.value = te.value ? "owner" : w.includes(e) ? e : "member";
		}, {
			flush: "sync",
			immediate: !0
		}), ee(I);
		function R() {
			I(), s("close");
		}
		async function z() {
			if (!l.value || N.value) return;
			let e = r.teamId, t = r.members.map((e) => e.id), n = h.value, i = P, a = new AbortController();
			F = a;
			let o = () => i === P && l.value && r.teamId === e && !a.signal.aborted;
			v.value = !0, C.value = "";
			try {
				let i = u.value ? await r.api.leaveMembers(e, { member_ids: t }, a.signal) : await r.api.changeMemberRoles(e, {
					member_ids: t,
					role: n
				}, a.signal);
				if (!o()) return;
				s("accepted", i), s("close");
			} catch (e) {
				if (!o()) return;
				C.value = e instanceof Error ? e.message : u.value ? "退出请求提交失败，请重试" : "角色调整请求提交失败，请重试";
			} finally {
				o() && (v.value = !1), F === a && (F = null);
			}
		}
		function B(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && R();
		}
		return (t, r) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamMemberRolesDialogTitle",
			"aria-busy": v.value,
			onCancel: b(R, ["prevent"]),
			onClick: B
		}, [
			y("div", Si, [y("div", null, [y("h3", Ci, _(u.value ? "退出工作区" : "调整成员角色"), 1), u.value ? (n(), D("p", wi, "已选 " + _(e.members.length) + " 名成员，可退出 " + _(A.value) + " 名，无法退出 " + _(e.members.length - A.value) + " 名。", 1)) : (n(), D("p", Ti, "将调整所选 " + _(e.members.length) + " 名成员的工作区角色。", 1))]), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": u.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: R
			}, "×", 8, Ei)]),
			y("form", {
				id: p.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: b(z, ["prevent"])
			}, [
				u.value ? (n(), D("div", Oi, [...r[1] ||= [y("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : d("", !0),
				y("div", ki, [(n(!0), D(m, null, o(k.value, (e) => (n(), D("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [y("span", Ai, _(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + _(E(oe)(e.member.role)), 1), u.value && e.reason ? (n(), D("span", ji, _(e.reason), 1)) : d("", !0)]))), 128))]),
				u.value ? d("", !0) : (n(), D("label", Mi, [r[2] ||= y("span", { class: "tm-field__label" }, "目标角色", -1), a(y("select", {
					"onUpdate:modelValue": r[0] ||= (e) => h.value = e,
					name: "member-role-target",
					disabled: v.value,
					"aria-describedby": te.value ? "teamMemberRolesManagerHint" : void 0
				}, [(n(), D(m, null, o(w, (e) => y("option", {
					key: e,
					value: e,
					disabled: te.value && e !== "owner"
				}, _(E(oe)(e)), 9, Pi)), 64))], 8, Ni), [[f, h.value]])])),
				!u.value && te.value ? (n(), D("p", Fi, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : d("", !0),
				u.value && A.value !== e.members.length ? (n(), D("p", Ii, "请返回列表调整所选成员后再提交。")) : d("", !0),
				r[3] ||= y("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				C.value ? (n(), D("div", Li, [y("div", Ri, _(C.value), 1)])) : d("", !0)
			], 40, Di),
			y("div", zi, [u.value ? (n(), D("span", Bi, "所选 " + _(e.members.length) + " 名成员", 1)) : (n(), D("span", Vi, _(e.members.length) + " 名成员 → " + _(E(oe)(h.value)), 1)), y("div", Hi, [y("button", {
				type: "button",
				class: "tm-btn",
				onClick: R
			}, "取消"), y("button", {
				type: "submit",
				form: p.value,
				class: x(["tm-btn tm-btn--primary", { "tm-btn--danger": u.value }]),
				disabled: N.value
			}, _(v.value ? "提交中…" : u.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${E(oe)(h.value)}`), 11, Ui)])])
		], 40, xi));
	}
}), Gi = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, Ki = { class: "ui-list-count" }, qi = { class: "tm-search-box" }, Ji = ["disabled"], Yi = ["disabled"], Xi = ["disabled"], Zi = {
	key: 0,
	class: "ui-list-bulkbar"
}, Qi = { class: "ui-list-bulkbar__count" }, $i = ["aria-busy"], ea = {
	scope: "col",
	class: "ui-col-check"
}, ta = [
	"checked",
	"indeterminate",
	"disabled"
], na = { scope: "col" }, ra = { scope: "col" }, ia = { class: "list-filter-options" }, aa = [
	"value",
	"checked",
	"onChange"
], oa = { key: 0 }, sa = { class: "list-filter-actions" }, ca = { scope: "col" }, la = { class: "list-filter-options" }, ua = { class: "list-filter-option" }, da = ["checked"], fa = [
	"value",
	"checked",
	"onChange"
], pa = { key: 0 }, ma = { class: "list-filter-actions" }, ha = { scope: "col" }, ga = { class: "list-filter-options" }, _a = [
	"value",
	"checked",
	"onChange"
], va = { key: 0 }, ya = { class: "list-filter-actions" }, ba = { scope: "col" }, xa = { scope: "col" }, Sa = { class: "ui-col-check" }, Ca = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], wa = { "data-label": "成员" }, Ta = { class: "tm-cell-stack" }, Ea = { class: "tm-cell-primary" }, Da = ["title"], Oa = { class: "tm-cell-sub" }, ka = { "data-label": "本地账号" }, Aa = {
	key: 0,
	class: "tm-cell-stack"
}, ja = { class: "tm-cell-primary" }, Ma = ["onClick"], Na = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Pa = {
	key: 0,
	class: "tm-cell-sub"
}, Fa = {
	key: 1,
	class: "tm-cell-stack"
}, Ia = { "data-label": "角色" }, La = { "data-label": "成员状态" }, Ra = { class: "tm-cell-stack" }, za = { class: "tm-cell-primary" }, Ba = { class: "tm-cell-sub" }, Va = { "data-label": "加入时间" }, Ha = { class: "ui-time" }, Ua = { "data-label": "最近任务" }, Wa = ["onClick"], Ga = {
	key: 1,
	class: "tm-cell-sub"
}, Ka = { "data-label": "操作" }, qa = { class: "tm-row-actions" }, Ja = [
	"disabled",
	"title",
	"onClick"
], Ya = [
	"disabled",
	"title",
	"onClick"
], Xa = ["onClick"], Za = ["onClick"], Qa = {
	key: 2,
	class: "tm-cell-sub"
}, $a = /* @__PURE__ */ t({
	__name: "TeamMembersTab",
	props: {
		api: {},
		teamId: {},
		team: {},
		visible: { type: Boolean },
		callbacks: {}
	},
	emits: ["role-change-accepted", "member-leave-accepted"],
	setup(e, { expose: t, emit: s }) {
		let u = e, f = s, C = [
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
		], w = [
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
		], T = [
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
		], k = c({
			page: 1,
			page_size: 20,
			q: "",
			role: "",
			membership_state: "joined",
			linked: "all"
		}), A = g(""), N = g(null), P = g(!1), F = g(""), I = g([]), L = g(0), R = g({}), z = g(/* @__PURE__ */ new Set()), B = g([]), W = g(!1), G = g("roles"), K = S(() => I.value.filter((e) => z.value.has(e.id))), q = S(() => I.value.filter(M)), J = S(() => q.value.length > 0 && q.value.every((e) => z.value.has(e.id))), Y = S(() => !J.value && K.value.length > 0);
		function X() {
			z.value = /* @__PURE__ */ new Set();
		}
		function ce(e) {
			z.value = new Set(e ? q.value.map((e) => e.id) : []);
		}
		function Z(e, t) {
			if (!M(e)) return;
			let n = new Set(z.value);
			t ? n.add(e.id) : n.delete(e.id), z.value = n;
		}
		function le(e) {
			G.value = "roles", B.value = e.filter(M), W.value = B.value.length > 0;
		}
		function ue(e) {
			G.value = "leave", B.value = [...e], W.value = B.value.length > 0;
		}
		function de(e) {
			X(), G.value === "leave" ? (u.callbacks.notify(`已受理 ${B.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), f("member-leave-accepted", e)) : (u.callbacks.notify(`已受理 ${B.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), f("role-change-accepted", e));
		}
		let { widths: fe, total: Q, resize: me, resizeWithKeyboard: he } = ne({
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
		}), ge, _e = null, ve = 0;
		function ye(e) {
			return `tm-badge--${e}`;
		}
		function be(e, t) {
			let n = R.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let xe = S(() => {
			let e = [];
			if (k.q && e.push({
				key: "q",
				label: `关键词：${k.q}`,
				removeLabel: "清除关键词筛选"
			}), k.linked !== "all") {
				let t = T.find((e) => e.value === k.linked)?.label ?? k.linked;
				e.push({
					key: "linked",
					label: `本地账号：${t}`,
					removeLabel: "清除本地账号筛选"
				});
			}
			if (k.role && e.push({
				key: "role",
				label: `角色：${oe(k.role)}`,
				removeLabel: "清除角色筛选"
			}), k.membership_state !== "joined") {
				let t = w.find((e) => e.value === k.membership_state)?.label ?? $(k.membership_state);
				e.push({
					key: "membership_state",
					label: `成员状态：${t}`,
					removeLabel: "恢复默认仅查看已加入"
				});
			}
			return e;
		}), Se = S(() => xe.value.length > 0);
		function Ce(e) {
			e === "q" ? (clearTimeout(ge), A.value = "", k.q = "") : e === "linked" ? k.linked = "all" : e === "role" ? k.role = "" : e === "membership_state" && (k.membership_state = "joined"), k.page = 1, je();
		}
		function we() {
			clearTimeout(ge), A.value = "", k.q = "", k.role = "", k.membership_state = "joined", k.linked = "all", k.page = 1, je();
		}
		function Te(e) {
			k.linked = e, k.page = 1, N.value = null, je();
		}
		function Ee(e) {
			k.role = e, k.page = 1, N.value = null, je();
		}
		function De(e) {
			k.membership_state = e, k.page = 1, N.value = null, je();
		}
		function Oe() {
			clearTimeout(ge), A.value = "", k.q !== "" && (k.q = "", k.page = 1, je());
		}
		function ke(e) {
			k.page = e, je();
		}
		function Ae(e) {
			k.page_size = e, k.page = 1, je();
		}
		async function je(e = {}) {
			if (!u.visible || !u.teamId) return !1;
			_e?.abort();
			let t = new AbortController();
			_e = t;
			let n = ++ve;
			e.silent || (X(), P.value = !0), F.value = "";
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
				let e = await u.api.listMembers(u.teamId, r, t.signal);
				return n === ve && (I.value = e.items, z.value = new Set(e.items.filter((e) => M(e) && z.value.has(e.id)).map((e) => e.id)), L.value = e.total, e.facets && Object.keys(e.facets).length > 0 && (R.value = e.facets), !0);
			} catch (r) {
				if (t.signal.aborted || n !== ve) return !1;
				let i = r instanceof Error ? r.message : "加载工作区成员失败";
				return e.silent || (F.value = i), !1;
			} finally {
				_e === t && (_e = null), n === ve && (P.value = !1);
			}
		}
		return i(A, (e) => {
			clearTimeout(ge);
			let t = e.trim();
			t !== k.q && (ge = setTimeout(() => {
				k.q = t, k.page = 1, W.value = !1, X(), je();
			}, 250));
		}), i(() => u.teamId, () => {
			k.page = 1, W.value = !1, B.value = [], X(), I.value = [], L.value = 0, R.value = {}, je();
		}, { immediate: !0 }), i(() => u.visible, (e) => {
			e ? je() : (_e?.abort(), _e = null, ve += 1, P.value = !1, W.value = !1);
		}), ee(() => {
			clearTimeout(ge), _e?.abort();
		}), t({ refresh: (e) => je(e) }), (t, i) => (n(), D("section", Gi, [
			l(ie, { filtered: Se.value }, {
				actions: r(() => [
					y("button", {
						type: "button",
						class: "tm-btn",
						disabled: P.value || !K.value.length,
						onClick: i[2] ||= (e) => le(K.value)
					}, " 批量调整角色 ", 8, Ji),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: P.value || !K.value.length,
						onClick: i[3] ||= (e) => ue(K.value)
					}, " 批量退出工作区 ", 8, Yi),
					y("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P.value,
						onClick: i[4] ||= (e) => void je()
					}, _(P.value ? "刷新中…" : "刷新"), 9, Xi)
				]),
				default: r(() => [
					y("span", Ki, "共 " + _(L.value.toLocaleString()) + " 名成员", 1),
					y("div", qi, [
						i[30] ||= y("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [y("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), y("path", { d: "m10.5 10.5 3 3" })], -1),
						a(y("input", {
							"onUpdate:modelValue": i[0] ||= (e) => A.value = e,
							type: "search",
							"aria-label": "搜索工作区成员",
							placeholder: "搜索邮箱 / 显示名 / 本地 ID",
							onKeydown: i[1] ||= p(b((e) => {
								k.q = A.value.trim(), k.page = 1, je();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, A.value]]),
						A.value ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Oe
						}, " × ")) : d("", !0)
					]),
					l(U, {
						items: xe.value,
						onRemove: Ce
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			K.value.length ? (n(), D("div", Zi, [y("span", Qi, "当前页已选 " + _(K.value.length) + " 名成员，翻页或筛选后清空", 1), y("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: X
			}, "清空选择")])) : d("", !0),
			y("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "成员表格，可横向滚动",
				"aria-busy": P.value
			}, [y("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: h({ "--ui-table-width": `${E(Q)}px` })
			}, [
				i[40] ||= y("caption", { class: "ui-sr-only" }, "工作区已同步成员列表", -1),
				y("colgroup", null, [(n(!0), D(m, null, o(E(fe), (e, t) => (n(), D("col", {
					key: t,
					style: h({ width: `${e}px` })
				}, null, 4))), 128))]),
				y("thead", null, [y("tr", null, [
					y("th", ea, [y("input", {
						type: "checkbox",
						"aria-label": "全选当前页可调整角色的成员",
						checked: J.value,
						indeterminate: Y.value,
						disabled: P.value || !q.value.length,
						onChange: i[5] ||= (e) => ce(e.target.checked)
					}, null, 40, ta)]),
					y("th", na, [i[31] ||= O(" 成员 ", -1), l(V, {
						label: "成员",
						onStart: i[6] ||= (e) => E(me)(1, e),
						onNudge: i[7] ||= (e) => E(he)(1, e)
					})]),
					y("th", ra, [l(H, {
						label: "本地账号",
						active: k.linked !== "all",
						summary: T.find((e) => e.value === k.linked)?.label,
						open: e.visible && N.value === "linked",
						"onUpdate:open": i[10] ||= (e) => N.value = e ? "linked" : null
					}, {
						default: r(() => [y("fieldset", ia, [i[32] ||= y("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (n(), D(m, null, o(T, (e) => y("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							y("input", {
								type: "radio",
								name: "member-linked",
								value: e.value,
								checked: k.linked === e.value,
								onChange: (t) => Te(e.value)
							}, null, 40, aa),
							y("span", null, _(e.label), 1),
							be("linked", e.value) === null ? d("", !0) : (n(), D("small", oa, _(be("linked", e.value)), 1))
						])), 64))]), y("div", sa, [y("button", {
							type: "button",
							onClick: i[8] ||= (e) => Te("all")
						}, "重置"), y("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[9] ||= (e) => N.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "本地账号",
						onStart: i[11] ||= (e) => E(me)(2, e),
						onNudge: i[12] ||= (e) => E(he)(2, e)
					})]),
					y("th", ca, [l(H, {
						label: "角色",
						active: !!k.role,
						summary: k.role ? E(oe)(k.role) : "",
						open: e.visible && N.value === "role",
						"onUpdate:open": i[16] ||= (e) => N.value = e ? "role" : null
					}, {
						default: r(() => [y("fieldset", la, [
							i[34] ||= y("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
							y("label", ua, [y("input", {
								type: "radio",
								name: "member-role",
								value: "",
								checked: !k.role,
								onChange: i[13] ||= (e) => Ee("")
							}, null, 40, da), i[33] ||= y("span", null, "全部角色", -1)]),
							(n(), D(m, null, o(C, (e) => y("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								y("input", {
									type: "radio",
									name: "member-role",
									value: e.value,
									checked: k.role === e.value,
									onChange: (t) => Ee(e.value)
								}, null, 40, fa),
								y("span", null, _(e.label), 1),
								be("role", e.value) === null ? d("", !0) : (n(), D("small", pa, _(be("role", e.value)), 1))
							])), 64))
						]), y("div", ma, [y("button", {
							type: "button",
							onClick: i[14] ||= (e) => Ee("")
						}, "清除"), y("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[15] ||= (e) => N.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "角色",
						onStart: i[17] ||= (e) => E(me)(3, e),
						onNudge: i[18] ||= (e) => E(he)(3, e)
					})]),
					y("th", ha, [l(H, {
						label: "成员状态",
						active: k.membership_state !== "joined",
						summary: w.find((e) => e.value === k.membership_state)?.label,
						open: e.visible && N.value === "membership_state",
						"onUpdate:open": i[21] ||= (e) => N.value = e ? "membership_state" : null
					}, {
						default: r(() => [y("fieldset", ga, [i[35] ||= y("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (n(), D(m, null, o(w, (e) => y("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							y("input", {
								type: "radio",
								name: "member-state",
								value: e.value,
								checked: k.membership_state === e.value,
								onChange: (t) => De(e.value)
							}, null, 40, _a),
							y("span", null, _(e.label), 1),
							be("membership_state", e.value) === null ? d("", !0) : (n(), D("small", va, _(be("membership_state", e.value)), 1))
						])), 64))]), y("div", ya, [y("button", {
							type: "button",
							onClick: i[19] ||= (e) => De("joined")
						}, "恢复已加入"), y("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[20] ||= (e) => N.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "成员状态",
						onStart: i[22] ||= (e) => E(me)(4, e),
						onNudge: i[23] ||= (e) => E(he)(4, e)
					})]),
					y("th", ba, [i[36] ||= O(" 加入时间 ", -1), l(V, {
						label: "加入时间",
						onStart: i[24] ||= (e) => E(me)(5, e),
						onNudge: i[25] ||= (e) => E(he)(5, e)
					})]),
					y("th", xa, [i[37] ||= O(" 最近任务 ", -1), l(V, {
						label: "最近任务",
						onStart: i[26] ||= (e) => E(me)(6, e),
						onNudge: i[27] ||= (e) => E(he)(6, e)
					})]),
					i[38] ||= y("th", { scope: "col" }, "操作", -1)
				])]),
				y("tbody", null, [(n(!0), D(m, null, o(I.value, (t) => (n(), D("tr", { key: t.id }, [
					y("td", Sa, [y("input", {
						type: "checkbox",
						"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
						checked: z.value.has(t.id),
						disabled: P.value || !E(M)(t),
						title: E(M)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
						onChange: (e) => Z(t, e.target.checked)
					}, null, 40, Ca)]),
					y("td", wa, [y("div", Ta, [y("div", Ea, [y("span", { title: t.email || void 0 }, _(t.email || "未返回"), 9, Da)]), y("div", Oa, _(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
					y("td", ka, [t.account ? (n(), D("div", Aa, [y("div", ja, [y("button", {
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
					}, " #" + _(t.account.id), 9, Ma), t.account.archived ? (n(), D("span", Na, "已归档")) : d("", !0)]), t.account.email && t.account.email !== t.email ? (n(), D("div", Pa, _(t.account.email), 1)) : d("", !0)])) : (n(), D("div", Fa, [...i[39] ||= [y("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), y("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
					y("td", Ia, [y("span", { class: x(["tm-badge", ye(E(se)(t.role))]) }, _(E(oe)(t.role)), 3)]),
					y("td", La, [y("div", Ra, [y("div", za, [y("span", { class: x(["tm-badge", ye(E(pe)(t.membership_state))]) }, _(E($)(t.membership_state)), 3)]), y("div", Ba, _(t.last_verified_at ? `核验 ${e.callbacks.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
					y("td", Va, [y("span", Ha, _(t.joined_at ? e.callbacks.formatDateTime(t.joined_at) : "未返回"), 1)]),
					y("td", Ua, [t.latest_task?.task_id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openTask(t.latest_task.task_id, t.latest_task?.run_id)
					}, " 任务 #" + _(t.latest_task?.task_id), 9, Wa)) : (n(), D("span", Ga, "—"))]),
					y("td", Ka, [y("div", qa, [
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: P.value || !E(M)(t),
							title: E(M)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
							onClick: (e) => le([t])
						}, " 调整角色 ", 8, Ja),
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--danger",
							disabled: P.value || !!E(j)(t, e.team?.manager_account.id),
							title: E(j)(t, e.team?.manager_account.id) || "使用此成员账号退出工作区",
							onClick: (e) => ue([t])
						}, " 退出工作区 ", 8, Ya),
						t.account ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
						}, " 查看本地账号 ", 8, Xa)) : d("", !0),
						t.latest_task?.task_id ? (n(), D("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => e.callbacks.openTask(t.latest_task.task_id, t.latest_task?.run_id)
						}, " 查看任务 ", 8, Za)) : d("", !0),
						E(j)(t, e.team?.manager_account.id) ? (n(), D("span", Qa, _(E(j)(t, e.team?.manager_account.id)), 1)) : d("", !0)
					])])
				]))), 128)), I.value.length ? d("", !0) : (n(), v(ae, {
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
					onRetry: i[28] ||= (e) => void je()
				}, {
					default: r(() => [!P.value && !F.value && Se.value ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: we
					}, " 清除筛选条件 ")) : d("", !0)]),
					_: 1
				}, 8, [
					"loading",
					"error",
					"title",
					"text"
				]))])
			], 4)], 8, $i),
			l(re, {
				page: k.page,
				size: k.page_size,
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
			l(Wi, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				members: B.value,
				open: W.value,
				visible: e.visible,
				action: G.value,
				onClose: i[29] ||= (e) => W.value = !1,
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
}), eo = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, to = ["disabled"], no = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ro = { class: "tm-banner__copy" }, io = { class: "tm-row-actions" }, ao = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, oo = { class: "tm-banner__copy" }, so = { key: 0 }, co = { key: 1 }, lo = { class: "tm-row-actions" }, uo = ["aria-label"], fo = ["disabled"], po = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, mo = { class: "tm-banner__copy" }, ho = { class: "tm-row-actions" }, go = ["disabled"], _o = {
	key: 3,
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, vo = { class: "tm-hero-top" }, yo = { class: "tm-hero-title-group" }, bo = { class: "tm-hero-heading" }, xo = { class: "tm-hero-name-row" }, So = {
	key: 0,
	class: "tm-cell-sub"
}, Co = { class: "tm-hero-meta-row" }, wo = {
	key: 0,
	class: "tm-availability-reason"
}, To = { class: "tm-hero-meta-row" }, Eo = { class: "tm-mono" }, Do = { key: 1 }, Oo = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, ko = { class: "tm-hero-actions" }, Ao = ["disabled", "title"], jo = ["disabled", "title"], Mo = ["disabled"], No = { class: "tm-inline-menu" }, Po = { class: "tm-inline-menu__panel" }, Fo = ["disabled"], Io = { class: "tm-facts-grid" }, Lo = { class: "tm-fact-tile" }, Ro = { class: "tm-fact-tile" }, zo = { class: "tm-fact-tile" }, Bo = { class: "tm-fact-tile__value" }, Vo = { class: "tm-fact-tile" }, Ho = { class: "tm-fact-tile__value" }, Uo = {
	key: 0,
	class: "tm-badge__dot"
}, Wo = { class: "tm-fact-tile__sub" }, Go = { class: "tm-seat-meter" }, Ko = { class: "tm-seat-meter__head" }, qo = { class: "tm-seat-meter__foot" }, Jo = { class: "tm-seat-meter__foot" }, Yo = {
	key: 4,
	class: "tm-hero-card",
	"aria-busy": "true"
}, Xo = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, Zo = { class: "tm-tabs" }, Qo = ["aria-selected"], $o = { class: "tm-tab-count" }, es = ["aria-selected"], ts = { class: "tm-tab-count" }, ns = {
	key: 5,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, rs = { class: "tm-banner__copy" }, is = ["onClick"], as = {
	key: 0,
	class: "tm-cell-sub"
}, os = /* @__PURE__ */ t({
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
	setup(e, { expose: t, emit: r }) {
		let a = e, c = r, l = w(null), u = g(!1), f = g(""), p = g(!1), b = g(!1), C = g(null), te = g(null), T = g(null), k = g([]), A = /* @__PURE__ */ new Set([
			"success",
			"partial_success",
			"failed",
			"stopped",
			"cancelled",
			"interrupted",
			"deactivated",
			"unsupported"
		]), j = S(() => k.value.some((e) => !A.has(e.status))), M = g(!1), N = null, P = null, F = 0, I = S(() => l.value?.team ?? null), L = S(() => l.value?.actions ?? null), R = S(() => l.value?.permission_verified_at ?? null);
		function ne(e) {
			return `tm-badge--${e}`;
		}
		let V = S(() => {
			if (!I.value || !L.value) return !1;
			let e = L.value.join.reason_code;
			return e === "team_permission_denied" || e === "team_auth_required";
		}), H = S(() => L.value?.join.reason_code ? K(L.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), U = S(() => {
			let e = L.value?.join;
			return !e || !e.enabled && e.reason_code !== "team_limit_required";
		}), re = S(() => {
			let e = L.value?.join;
			return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : K(e.reason_code) : "正在读取工作区操作状态";
		}), W = S(() => L.value?.invite_external), ie = S(() => {
			let e = W.value;
			return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : K(e.reason_code) : "正在读取外部邀请操作状态";
		}), ae = S(() => p.value || !I.value || I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? !0 : L.value ? !L.value.sync.enabled : !1), G = S(() => I.value ? Te(I.value) : null);
		function Y() {
			let e = C.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function X(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || Y();
		}
		async function Q(e = {}) {
			if (!a.visible || !a.teamId) return !1;
			N?.abort();
			let t = new AbortController();
			N = t;
			let n = ++F;
			e.silent || (u.value = !0), f.value = "";
			try {
				let e = await a.api.detail(a.teamId, t.signal);
				return n === F && (l.value = e, c("team-loaded", e.team), !0);
			} catch (r) {
				if (t.signal.aborted || n !== F) return !1;
				let i = r instanceof Error ? r.message : "加载工作区详情失败";
				return e.silent && l.value || (f.value = i), !1;
			} finally {
				N === t && (N = null), n === F && (u.value = !1);
			}
		}
		async function $() {
			if (I.value && !ae.value) {
				p.value = !0;
				try {
					let e = await a.api.syncTeam(I.value.id);
					be(e, "同步工作区"), a.callbacks.notify(e.reused ? "当前已有进行中的同步任务，正在追踪进度" : "已启动工作区同步任务"), await Q({ silent: !0 });
				} catch (e) {
					a.callbacks.notify(e instanceof Error ? e.message : "同步任务提交失败");
				} finally {
					p.value = !1;
				}
			}
		}
		async function pe() {
			if (I.value && !b.value) {
				Y(), b.value = !0;
				try {
					let e = await a.api.reverifyTeam(I.value.id);
					be(e, "核验管理权限"), a.callbacks.notify("已提交管理权限重新核验任务"), e.task_id && await Q({ silent: !0 });
				} catch (e) {
					a.callbacks.notify(e instanceof Error ? e.message : "重新核验权限提交失败");
				} finally {
					b.value = !1;
				}
			}
		}
		function me() {
			I.value && (Y(), a.callbacks.openTasksForTeam(I.value.id, q(I.value)));
		}
		function he() {
			I.value && (Y(), c("open-edit", I.value));
		}
		function ge() {
			I.value && (Y(), c("open-change-manager", I.value));
		}
		function _e() {
			Q({ silent: !1 }), a.section === "members" ? te.value?.refresh() : T.value?.refresh();
		}
		function be(e, t) {
			e.team_id === a.teamId && (k.value.some((t) => t.receipt.task_id === e.task_id && t.receipt.run_id === e.run_id) || (k.value = [...k.value, {
				receipt: e,
				label: t,
				status: e.status,
				progressError: ""
			}], M.value = !0));
		}
		function xe(e) {
			be(e, "调整成员角色"), Q({ silent: !0 });
		}
		function Se(e) {
			be(e, "退出工作区"), Q({ silent: !0 });
		}
		async function Ce() {
			let e = k.value.filter((e) => !A.has(e.status));
			if (!e.length) return;
			P?.abort();
			let t = new AbortController();
			P = t;
			let n = a.teamId;
			await Promise.allSettled(e.map(async (e) => {
				try {
					let r = await z.detail(e.receipt.task_id, t.signal);
					if (t.signal.aborted || n !== a.teamId) return;
					let i = r.task.runs?.find((t) => B(t.id, e.receipt.run_id)), o = B(r.task.last_run_id, e.receipt.run_id), s = i?.status || (o ? r.task.status : null);
					s && (e.status = s), e.progressError = "";
				} catch (r) {
					if (t.signal.aborted || n !== a.teamId) return;
					e.progressError = r instanceof Error ? r.message : "读取任务进度失败";
				}
			})), P === t && (P = null);
		}
		return lr({
			visible: () => a.visible,
			shouldPoll: () => Me(I.value) || j.value || M.value,
			onPoll: async () => {
				let e = a.teamId;
				if (M.value = !0, await Ce(), a.teamId !== e) return;
				let t = await Q({ silent: !0 }), n = !0;
				a.section === "members" && (n = !!await te.value?.refresh({ silent: !0 })), a.teamId === e && (M.value = !t || !n);
			},
			intervalMs: 3e3
		}), i(() => a.teamId, () => {
			l.value = null, P?.abort(), k.value = [], M.value = !1, f.value = "", Q();
		}, { immediate: !0 }), s(() => {
			document.addEventListener("click", X);
		}), i(() => a.visible, (e) => {
			e ? Q() : (N?.abort(), P?.abort(), N = null, F += 1, u.value = !1);
		}), ee(() => {
			N?.abort(), P?.abort(), document.removeEventListener("click", X);
		}), t({
			refresh: (e) => Q(e),
			refreshAll: _e,
			updateTeamSnapshot: (e) => {
				l.value && l.value.team.id === e.id && (l.value = {
					...l.value,
					team: e
				}), Q({ silent: !0 });
			}
		}), (t, r) => (n(), D("div", {
			ref_key: "rootRef",
			ref: C,
			class: "tm-root"
		}, [
			y("nav", eo, [y("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: r[0] ||= (e) => c("back")
			}, " ← 返回工作区列表 "), y("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: u.value,
				onClick: _e
			}, _(u.value ? "刷新中…" : "刷新详情"), 9, to)]),
			f.value && !I.value ? (n(), D("div", no, [y("div", ro, [r[14] ||= y("strong", null, "加载工作区详情失败：", -1), y("span", null, _(f.value), 1)]), y("div", io, [y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: r[1] ||= (e) => void Q()
			}, "重试")])])) : d("", !0),
			I.value && I.value.last_sync_status === "failed" ? (n(), D("div", ao, [y("div", oo, [
				r[15] ||= y("strong", null, "最近一次同步失败：", -1),
				y("span", null, _(E(fe)(I.value)), 1),
				I.value.last_synced_at ? (n(), D("span", so, " 以下展示历史成员快照（" + _(e.callbacks.formatDateTime(I.value.last_synced_at)) + "）。 ", 1)) : (n(), D("span", co, "暂无成功同步的成员快照。"))
			]), y("div", lo, [I.value.latest_sync_task?.task_id ? (n(), D("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${I.value.latest_sync_task.task_id}`,
				onClick: r[2] ||= (t) => e.callbacks.openTask(I.value.latest_sync_task.task_id, I.value.latest_sync_task.run_id)
			}, " 查看同步任务 #" + _(I.value.latest_sync_task.task_id), 9, uo)) : d("", !0), y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: ae.value,
				onClick: r[3] ||= (e) => void $()
			}, " 立即重新同步 ", 8, fo)])])) : d("", !0),
			I.value && V.value ? (n(), D("div", po, [y("div", mo, [r[16] ||= y("strong", null, "管理权限异常：", -1), y("span", null, _(H.value), 1)]), y("div", ho, [y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: b.value || (L.value ? !L.value.reverify.enabled : !1),
				onClick: r[4] ||= (e) => void pe()
			}, _(b.value ? "核验提交中…" : "重新核验权限"), 9, go), y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: ge
			}, " 更换管理母号 ")])])) : d("", !0),
			I.value ? (n(), D("section", _o, [y("div", vo, [y("div", yo, [y("div", {
				class: "tm-workspace-avatar tm-workspace-avatar--lg",
				style: h({ "--tm-hue": String(E(Ae)(I.value.workspace_id)) }),
				"aria-hidden": "true"
			}, _(E(je)(E(q)(I.value))), 5), y("div", bo, [
				y("div", xo, [
					y("h2", null, _(E(q)(I.value)), 1),
					y("span", { class: x(["tm-badge", ne(E(ue)(I.value.availability?.status))]) }, _(E(le)(I.value.availability?.status)), 3),
					I.value.display_name && I.value.name && I.value.display_name !== I.value.name ? (n(), D("span", So, " 原名：" + _(I.value.name), 1)) : d("", !0),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--ghost tm-btn--sm",
						title: "编辑工作区备注别名与本地人数上限",
						onClick: he
					}, " 编辑别名与上限 ")
				]),
				y("div", Co, [E(de)(I.value) ? (n(), D("span", wo, _(E(de)(I.value)), 1)) : d("", !0), y("span", null, " 可用性核验：" + _(I.value.availability?.checked_at ? e.callbacks.formatDateTime(I.value.availability.checked_at) : "待核验"), 1)]),
				y("div", To, [
					y("span", Eo, _(I.value.workspace_id), 1),
					r[18] ||= y("span", null, "·", -1),
					y("span", null, [r[17] ||= O(" 管理母号： ", -1), I.value.manager_account.id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn",
						onClick: r[5] ||= (t) => e.callbacks.openAccountDetail(I.value.manager_account.id)
					}, _(I.value.manager_account.email || `#${I.value.manager_account.id}`), 1)) : (n(), D("span", Do, _(I.value.manager_account.email || "—"), 1))]),
					y("span", { class: x(["tm-badge", ne(E(se)(I.value.role))]) }, _(E(oe)(I.value.role)), 3),
					I.value.manager_account.archived ? (n(), D("span", Oo, "已归档")) : d("", !0),
					r[19] ||= y("span", null, "·", -1),
					y("span", null, " 权限核验：" + _(R.value ? e.callbacks.formatDateTime(R.value) : "待核验"), 1)
				])
			])]), y("div", ko, [
				y("button", {
					type: "button",
					class: "tm-btn tm-btn--primary",
					disabled: U.value,
					title: re.value,
					onClick: r[6] ||= (e) => c("open-join", I.value)
				}, " 加入账号 ", 8, Ao),
				y("button", {
					type: "button",
					class: "tm-btn",
					disabled: !W.value?.enabled,
					title: ie.value,
					onClick: r[7] ||= (e) => c("open-external-invite", I.value)
				}, " 邀请外部账号 ", 8, jo),
				y("button", {
					type: "button",
					class: "tm-btn",
					disabled: ae.value,
					title: "同步工作区成员、邀请与席位",
					onClick: r[8] ||= (e) => void $()
				}, _(p.value || I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? "同步中…" : "同步"), 9, Mo),
				y("details", No, [r[20] ||= y("summary", { "aria-label": "工作区更多操作" }, "···", -1), y("div", Po, [
					y("button", {
						type: "button",
						onClick: me
					}, "查看相关任务"),
					y("button", {
						type: "button",
						onClick: he
					}, "设置别名与人数上限"),
					y("button", {
						type: "button",
						onClick: ge
					}, "更换管理母号"),
					y("button", {
						type: "button",
						disabled: b.value || (L.value ? !L.value.reverify.enabled : !1),
						onClick: r[9] ||= (e) => void pe()
					}, _(b.value ? "权限核验提交中…" : "重新核验权限"), 9, Fo)
				])])
			])]), y("div", Io, [
				y("div", Lo, [
					r[21] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "已确认成员")], -1),
					y("div", { class: x(["tm-fact-tile__value", { "is-null": I.value.confirmed_member_count === null }]) }, _(E(we)(I.value.confirmed_member_count, "待同步")), 3),
					r[22] ||= y("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
				]),
				y("div", Ro, [
					r[23] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "待接受邀请")], -1),
					y("div", { class: x(["tm-fact-tile__value", { "is-null": I.value.pending_invite_count === null }]) }, _(E(we)(I.value.pending_invite_count, "待同步")), 3),
					r[24] ||= y("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
				]),
				y("div", zo, [
					r[25] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "本系统处理中")], -1),
					y("div", Bo, _(E(we)(I.value.processing_count, "—")), 1),
					r[26] ||= y("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
				]),
				y("div", Vo, [
					r[27] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "同步状态")], -1),
					y("div", Ho, [y("span", { class: x(["tm-badge", ne(E(Z)(I.value.last_sync_status))]) }, [I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? (n(), D("span", Uo)) : d("", !0), O(" " + _(E(ce)(I.value.last_sync_status)), 1)], 2)]),
					y("div", Wo, _(I.value.last_synced_at ? e.callbacks.formatDateTime(I.value.last_synced_at) : "待同步"), 1)
				]),
				y("div", Go, [
					y("div", Ko, [r[28] ||= y("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), G.value ? (n(), D("span", {
						key: 0,
						class: x(["tm-badge", ne(G.value.tone)])
					}, " 加入前核算容量 ", 2)) : d("", !0)]),
					y("div", qo, [y("span", null, " 已占待预检 / 有效上限 " + _(E(we)(E(J)(I.value), "未设置")), 1), r[29] ||= y("span", null, " 可用余量待预检 ", -1)]),
					y("div", Jo, [y("span", null, "已购 " + _(E(we)(I.value.purchased_seats, "未返回", " 席")), 1), y("span", null, "本地上限 " + _(E(we)(I.value.planned_member_limit, "未设置", " 人")), 1)])
				])
			])])) : u.value ? (n(), D("section", Yo, [...r[30] ||= [y("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [y("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), y("strong", null, "正在加载工作区详情…")], -1)]])) : d("", !0),
			y("div", Xo, [y("div", Zo, [y("button", {
				type: "button",
				role: "tab",
				class: x(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: r[10] ||= (e) => c("update:section", "members")
			}, [r[31] ||= y("span", null, "成员", -1), y("span", $o, _(I.value ? E(we)(I.value.confirmed_member_count, "待同步") : "—"), 1)], 10, Qo), y("button", {
				type: "button",
				role: "tab",
				class: x(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: r[11] ||= (e) => c("update:section", "invitations")
			}, [r[32] ||= y("span", null, "邀请", -1), y("span", ts, [I.value ? (n(), D(m, { key: 0 }, [O(_((I.value.processing_count ?? 0) > 0 ? `${E(we)(I.value.pending_invite_count, "待同步")} · 处理中 ${I.value.processing_count}` : E(we)(I.value.pending_invite_count, "待同步")), 1)], 64)) : (n(), D(m, { key: 1 }, [O("—")], 64))])], 10, es)])]),
			k.value.length ? (n(), D("div", ns, [y("div", rs, [(n(!0), D(m, null, o(k.value, (t) => (n(), D("div", {
				key: `${t.receipt.task_id}:${t.receipt.run_id}`,
				class: "tm-row-actions"
			}, [
				y("span", null, _(t.label), 1),
				y("span", { class: x(["tm-badge", ne(E(ye)(t.status))]) }, _(E(ve)(t.status)), 3),
				y("button", {
					type: "button",
					class: "tm-link-btn",
					onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
				}, " 查看任务 #" + _(t.receipt.task_id) + " 及逐项结果 ", 9, is),
				t.progressError ? (n(), D("span", as, "任务进度暂不可读取，" + _(t.progressError), 1)) : d("", !0)
			]))), 128))])])) : d("", !0),
			e.section === "members" ? (n(), v($a, {
				key: 6,
				ref_key: "membersTabRef",
				ref: te,
				api: e.api,
				"team-id": e.teamId,
				team: I.value,
				visible: e.visible && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: xe,
				onMemberLeaveAccepted: Se
			}, null, 8, [
				"api",
				"team-id",
				"team",
				"visible",
				"callbacks"
			])) : (n(), v(bi, {
				key: 7,
				ref_key: "invitationsTabRef",
				ref: T,
				api: e.api,
				"team-id": e.teamId,
				visible: e.visible && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: r[12] ||= (e) => void Q({ silent: !0 }),
				onClearJoinRequest: r[13] ||= (e) => c("clear-join-request")
			}, null, 8, [
				"api",
				"team-id",
				"visible",
				"callbacks",
				"join-request-id"
			]))
		], 512));
	}
}), ss = ["aria-busy"], cs = { class: "tm-dialog__head" }, ls = { class: "tm-dialog__desc" }, us = { class: "tm-mono" }, ds = ["disabled"], fs = { class: "tm-banner tm-banner--info" }, ps = { class: "tm-banner__copy" }, ms = { class: "tm-field" }, hs = ["placeholder", "disabled"], gs = { class: "tm-field__hint" }, _s = { class: "tm-field" }, vs = ["disabled"], ys = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, bs = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, xs = { class: "tm-banner__copy" }, Ss = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, Cs = { class: "tm-field__hint" }, ws = { class: "tm-dialog__foot-right" }, Ts = ["disabled"], Es = ["disabled"], Ds = /* @__PURE__ */ t({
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
		let r = e, o = t, s = S(() => r.open && r.visible), c = g();
		L(c, () => s.value, () => r.visible);
		let l = g(""), u = g(""), f = g(!1), p = g(""), h = g(!1), v = 0;
		i([() => r.open, () => r.team?.id], () => {
			++v, f.value = !1, p.value = "", h.value = !1;
		}, { flush: "sync" }), ee(() => {
			++v;
		});
		let x = S(() => {
			let e = r.team?.purchased_seats;
			return e == null || !Number.isFinite(e) ? "未返回" : `已购 ${e} 席`;
		});
		function C() {
			l.value = r.team?.display_name ?? "", u.value = r.team?.planned_member_limit !== null && r.team?.planned_member_limit !== void 0 ? String(r.team.planned_member_limit) : "", p.value = "", h.value = !1;
		}
		i([
			() => r.open,
			() => r.team?.id,
			() => r.team?.revision
		], ([e]) => {
			e && C();
		}, { immediate: !0 });
		function w() {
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
			let e = r.team;
			if (!r.open || !e || f.value) return;
			p.value = "", h.value = !1;
			let t = l.value.trim();
			if (t.length > 120) {
				p.value = "工作区别名不能超过 120 个字符";
				return;
			}
			let n = w();
			if (!n.ok) {
				p.value = n.message;
				return;
			}
			let i = v, a = () => i === v && r.open && r.team?.id === e.id;
			f.value = !0;
			try {
				let i = await r.api.updateTeam(e.id, {
					expected_revision: e.revision,
					display_name: t || null,
					planned_member_limit: n.value
				});
				if (!a()) return;
				o("notify", "工作区设置已保存"), o("updated", i.team), o("close");
			} catch (e) {
				if (!a()) return;
				if (e instanceof I) {
					if (e.code === "team_revision_conflict" || e.code === "revision_conflict" || e.status === 409) {
						h.value = !0, p.value = "工作区状态已变更（版本冲突），请关闭后刷新最新信息再重新编辑", o("conflict");
						return;
					}
					p.value = e.message || K(e.code);
				} else p.value = e instanceof Error ? e.message : "保存工作区设置失败";
			} finally {
				a() && (f.value = !1);
			}
		}
		function E() {
			f.value || o("close");
		}
		function k(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && E();
		}
		return (t, r) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamEditDialogTitle",
			"aria-busy": f.value,
			onCancel: b(E, ["prevent"]),
			onClick: k
		}, [y("div", cs, [y("div", null, [
			r[3] ||= y("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			r[4] ||= y("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			y("p", ls, [e.team ? (n(), D(m, { key: 0 }, [
				r[2] ||= O(" 工作区：", -1),
				y("strong", us, _(e.team.workspace_id), 1),
				O(" · 远端名称「" + _(e.team.name || "未返回") + "」 ", 1)
			], 64)) : d("", !0)])
		]), y("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: f.value,
			onClick: E
		}, " × ", 8, ds)]), y("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: b(T, ["prevent"])
		}, [
			y("div", fs, [y("div", ps, [
				y("span", null, [r[5] ||= O(" 当前远端已购席位：", -1), y("strong", null, _(x.value), 1)]),
				r[6] ||= y("span", null, "·", -1),
				r[7] ||= y("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			y("label", ms, [
				r[8] ||= y("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				a(y("input", {
					"onUpdate:modelValue": r[0] ||= (e) => l.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: f.value
				}, null, 8, hs), [[te, l.value]]),
				y("span", gs, " 留空将清除自定义别名，恢复展示远端工作区名称「" + _(e.team?.name || "未返回") + "」。 ", 1)
			]),
			y("label", _s, [
				r[9] ||= y("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				a(y("input", {
					"onUpdate:modelValue": r[1] ||= (e) => u.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: f.value
				}, null, 8, vs), [[te, u.value]]),
				r[10] ||= y("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (n(), D("div", ys, [...r[11] ||= [y("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : d("", !0),
			p.value ? (n(), D("div", bs, [y("div", xs, _(p.value), 1)])) : d("", !0),
			y("div", Ss, [y("span", Cs, [e.team ? (n(), D(m, { key: 0 }, [O("当前修订版本 v" + _(e.team.revision), 1)], 64)) : d("", !0)]), y("div", ws, [y("button", {
				type: "button",
				class: "tm-btn",
				disabled: f.value,
				onClick: E
			}, _(h.value ? "关闭并刷新" : "取消"), 9, Ts), y("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: f.value || !e.team
			}, _(f.value ? "保存中…" : "保存修改"), 9, Es)])])
		], 32)], 40, ss));
	}
}), Os = ["aria-busy"], ks = { class: "tm-dialog__head" }, As = { class: "tm-dialog__desc" }, js = { class: "tm-field" }, Ms = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Ns = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ps = { class: "tm-banner__copy" }, Fs = { class: "tm-dialog__foot" }, Is = { class: "tm-dialog__foot-right" }, Ls = ["disabled"], Rs = /* @__PURE__ */ t({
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
		let r = e, o = t, s = g(), c = S(() => r.open && r.visible);
		L(s, () => c.value, () => r.visible);
		let l = g(""), u = g(!1), f = g(""), p = g(!1), h = 0, v = null;
		function x() {
			++h, v?.abort(), v = null, u.value = !1, f.value = "", p.value = !1;
		}
		i([
			() => r.open,
			() => r.team?.id,
			() => r.visible
		], ([e, t], n) => {
			x(), e && (n?.[0] !== e || n?.[1] !== t) && (l.value = "");
		}, { flush: "sync" }), ee(x);
		async function C() {
			let e = r.team;
			if (!c.value || !e || u.value) return;
			let t = l.value.trim();
			if (f.value = "", p.value = !1, t.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(t)) {
				f.value = "请输入有效的邮箱地址", p.value = !0;
				return;
			}
			let n = h, i = new AbortController();
			v = i;
			let a = () => n === h && c.value && r.team?.id === e.id && !i.signal.aborted;
			u.value = !0;
			try {
				let n = await r.api.inviteExternal(e.id, { email: t }, i.signal);
				if (!a()) return;
				let { occupied_count: s, effective_limit: c, additional_required: l } = n.capacity, u = "外部邀请请求已受理，可在邀请列表查看发送进度";
				s === null || c === null || l === null ? u = "外部邀请请求已受理，等待同步核对工作区人数与可用名额" : l > 0 && s + l > c && (u = `外部邀请请求已受理，当前占用 ${s} 人，上限 ${c} 人，名额不足，等待可用名额`), o("notify", u), o("submitted", n, e.id), o("close");
			} catch (e) {
				if (!a()) return;
				f.value = e instanceof Error ? e.message : "外部邀请请求提交失败，请重试", p.value = e instanceof I && e.field === "email";
			} finally {
				a() && (u.value = !1), v === i && (v = null);
			}
		}
		function w() {
			x(), o("close");
		}
		function T(e) {
			let t = s.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && w();
		}
		return (t, r) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: s,
			class: "tm-dialog",
			"aria-labelledby": "teamExternalInviteDialogTitle",
			"aria-busy": u.value,
			onCancel: b(w, ["prevent"]),
			onClick: T
		}, [
			y("div", ks, [y("div", null, [
				r[1] ||= y("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				r[2] ||= y("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				y("p", As, [e.team ? (n(), D(m, { key: 0 }, [O("邀请加入「" + _(E(q)(e.team)) + "」", 1)], 64)) : d("", !0)])
			]), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭外部邀请弹窗",
				onClick: w
			}, "×")]),
			y("form", {
				id: "teamExternalInviteForm",
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: b(C, ["prevent"])
			}, [
				r[5] ||= y("div", { class: "tm-banner tm-banner--info" }, [y("div", { class: "tm-banner__copy" }, " 此邮箱将标记为外部账号，非本系统管理。邀请由对方自行接受。 ")], -1),
				y("label", js, [
					r[3] ||= y("span", { class: "tm-field__label" }, "朋友的邮箱", -1),
					a(y("input", {
						"onUpdate:modelValue": r[0] ||= (e) => l.value = e,
						type: "email",
						name: "external-invite-email",
						autocomplete: "email",
						maxlength: "254",
						placeholder: "friend@example.com",
						disabled: u.value,
						"aria-invalid": p.value ? "true" : void 0,
						"aria-describedby": f.value ? "teamExternalInviteError" : "teamExternalInviteHint"
					}, null, 8, Ms), [[te, l.value]]),
					r[4] ||= y("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				f.value ? (n(), D("div", Ns, [y("div", Ps, _(f.value), 1)])) : d("", !0)
			], 32),
			y("div", Fs, [r[6] ||= y("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), y("div", Is, [y("button", {
				type: "button",
				class: "tm-btn",
				onClick: w
			}, "取消"), y("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: u.value || !e.team
			}, _(u.value ? "提交中…" : "发送邀请"), 9, Ls)])])
		], 40, Os));
	}
}), zs = ["aria-busy"], Bs = { class: "tm-dialog__head" }, Vs = { class: "tm-dialog__kicker" }, Hs = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, Us = { class: "tm-mono" }, Ws = { class: "tm-dialog__desc" }, Gs = { class: "tm-mono" }, Ks = ["disabled"], qs = {
	key: 0,
	class: "tm-dialog__body"
}, Js = {
	key: 0,
	class: "tm-field"
}, Ys = ["value", "disabled"], Xs = { value: "" }, Zs = ["value"], Qs = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, $s = { class: "tm-banner__copy" }, ec = {
	key: 1,
	class: "tm-banner tm-banner--info",
	role: "status"
}, tc = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, nc = { class: "tm-banner__copy" }, rc = { class: "tm-field" }, ic = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, ac = { class: "tm-field__label" }, oc = { class: "tm-field__hint" }, sc = { class: "tm-preview-grid" }, cc = { class: "tm-preview-stat is-highlight" }, lc = { class: "tm-preview-stat" }, uc = { class: "tm-preview-stat" }, dc = { class: "tm-preview-stat" }, fc = { class: "tm-preview-stat" }, pc = { class: "tm-preview-stat" }, mc = { class: "tm-preview-stat" }, hc = { class: "tm-seat-meter__head" }, gc = { class: "tm-badge tm-badge--neutral" }, _c = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, vc = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, yc = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, bc = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, xc = ["disabled"], Sc = ["disabled"], Cc = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, wc = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Tc = { class: "tm-banner__copy" }, Ec = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, Dc = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, Oc = {
	key: 4,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, kc = { class: "tm-banner__copy" }, Ac = {
	key: 5,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, jc = { class: "tm-banner__copy" }, Mc = {
	key: 1,
	class: "tm-dialog__body"
}, Nc = { class: "tm-preview-grid" }, Pc = { class: "tm-preview-stat" }, Fc = { class: "tm-preview-stat is-highlight" }, Ic = { class: "tm-preview-stat" }, Lc = { class: "tm-preview-stat" }, Rc = { class: "tm-preview-stat" }, zc = ["disabled"], Bc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Vc = { class: "tm-banner__copy" }, Hc = ["aria-busy"], Uc = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Wc = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Gc = { class: "tm-cell-primary" }, Kc = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, qc = { class: "tm-cell-sub" }, Jc = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, Yc = ["onClick"], Xc = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Zc = ["disabled"], Qc = { class: "tm-field__hint tm-tabular" }, $c = ["disabled"], el = { class: "tm-dialog__foot" }, tl = { class: "tm-dialog__foot-right" }, nl = ["disabled"], rl = ["disabled"], il = { class: "tm-field__hint" }, al = { class: "tm-dialog__foot-right" }, ol = /* @__PURE__ */ t({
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
		let r = e, s = t, c = g();
		L(c, () => r.open && r.visible, () => r.visible);
		let l = g("preview"), u = g([]), f = g(!1), p = g(""), v = g(""), C = g(null), w = g(null), T = g(!1), k = g(""), A = g(""), j = g(!1), M = g(""), N = g(!1), P = g(""), F = g(""), R = g(null), z = g(null), B = g(!1), ne = g(""), V = null, H = null, U = null, re = null, W = 0, ie = S(() => r.open && r.visible), ae = S(() => !r.initialTeam), G = S(() => C.value?.id || v.value || r.target?.targetTeamId || ""), q = S(() => w.value?.counts.eligible_count ?? 0), J = S(() => N.value || j.value || T.value || !C.value || !w.value ? !1 : w.value.capacity.can_submit && q.value > 0), Y = S(() => {
			let e = w.value?.capacity;
			return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
		}), oe = S(() => {
			let e = w.value?.capacity;
			if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
			let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
			return Math.min(Math.max(0, 100 - Y.value), Math.max(0, t));
		}), se = S(() => {
			let e = w.value?.capacity;
			return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
		}), X = S(() => {
			let e = w.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
			return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
		}), ce = S(() => {
			let e = w.value?.capacity;
			return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
		}), Z = S(() => z.value?.page ?? 1), le = S(() => Math.max(1, Math.ceil((z.value?.total ?? R.value?.counts.unique_count ?? 0) / (z.value?.page_size ?? 20))));
		function ue(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function de() {
			V && (V.abort(), V = null, f.value = !1), H && (H.abort(), H = null, T.value = !1), U && (U.abort(), U = null, B.value = !1), re && (re.abort(), re = null, j.value = !1);
		}
		function fe() {
			W++, de(), l.value = "preview", u.value = [], f.value = !1, p.value = "", v.value = "", C.value = null, w.value = null, T.value = !1, k.value = "", A.value = "", j.value = !1, M.value = "", N.value = !1, P.value = "", F.value = "", R.value = null, z.value = null, B.value = !1, ne.value = "";
		}
		function Q() {
			if (!r.target) return null;
			if (r.target.mode === "explicit") {
				let e = [...r.target.accountIds || []];
				if (!e.length) return null;
				let t = r.target.expectedEmails;
				return {
					account_ids: e,
					...t && Object.keys(t).length ? { expected_emails: t } : {}
				};
			}
			return !r.target.selectionId || !r.target.selectionRevision ? null : {
				selection_id: r.target.selectionId,
				selection_revision: r.target.selectionRevision
			};
		}
		async function $(e) {
			let t = Q();
			if (!ie.value || !e || !t) return;
			H && H.abort();
			let n = new AbortController();
			H = n, T.value = !0, k.value = "";
			try {
				let i = await r.api.previewJoin(e, t, n.signal);
				if (n.signal.aborted || !ie.value) return;
				w.value = i;
			} catch (e) {
				if (ue(e) || n.signal.aborted) return;
				w.value = null, k.value = e instanceof I || e instanceof Error ? e.message : "生成加入预览失败";
			} finally {
				H === n && (H = null, T.value = !1);
			}
		}
		async function pe(e) {
			if (!e) return;
			v.value = e;
			let t = u.value.find((t) => t.id === e);
			if (t) {
				C.value = t, await $(e);
				return;
			}
			V && V.abort();
			let n = new AbortController();
			V = n, f.value = !0, p.value = "";
			try {
				let t = await r.api.detail(e, n.signal);
				if (n.signal.aborted || !ie.value) return;
				C.value = t.team, await $(t.team.id);
			} catch (e) {
				if (ue(e) || n.signal.aborted) return;
				p.value = e instanceof I || e instanceof Error ? e.message : "获取目标 Team 信息失败";
			} finally {
				V === n && (V = null, f.value = !1);
			}
		}
		async function me() {
			if (!ie.value) return;
			V && V.abort();
			let e = new AbortController();
			V = e, f.value = !0, p.value = "";
			try {
				let t = await r.api.list({
					page: 1,
					page_size: 50,
					include_facets: "0"
				}, e.signal);
				if (e.signal.aborted || !ie.value) return;
				u.value = t.items, t.items.length === 1 && (v.value = t.items[0].id, C.value = t.items[0], await $(t.items[0].id));
			} catch (t) {
				if (ue(t) || e.signal.aborted) return;
				p.value = t instanceof I || t instanceof Error ? t.message : "加载可选 Team 列表失败";
			} finally {
				V === e && (V = null, f.value = !1);
			}
		}
		async function he() {
			fe(), ie.value && r.target && (r.initialTeam ? (C.value = r.initialTeam, v.value = r.initialTeam.id, await $(r.initialTeam.id)) : r.target.targetTeamId ? await pe(r.target.targetTeamId) : await me());
		}
		function ge(e) {
			if (j.value || N.value) return;
			let t = e.target.value;
			w.value = null, k.value = "", P.value = "", F.value = "", t ? pe(t) : (v.value = "", C.value = null);
		}
		async function _e() {
			if (!ie.value || !C.value || j.value) return;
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
			let n = C.value.id, i = C.value.revision, a = W, o = new AbortController();
			re = o;
			let c = () => !o.signal.aborted && a === W && ie.value && C.value?.id === n && v.value === n;
			j.value = !0;
			try {
				let e = await r.api.updateTeam(n, {
					expected_revision: i,
					planned_member_limit: t
				}, o.signal);
				if (!c()) return;
				if (e.team.id !== n) throw Error("保存响应的工作区与当前目标不一致，请刷新后重试");
				C.value = e.team;
				let a = u.value.findIndex((t) => t.id === e.team.id);
				a >= 0 && u.value.splice(a, 1, e.team), s("teamUpdated", e.team), s("notify", "本地计划人数上限已更新，正在重新核算席位"), await $(n);
			} catch (e) {
				if (ue(e) || !c()) return;
				M.value = e instanceof I || e instanceof Error ? e.message : "设置本地计划人数上限失败";
			} finally {
				re === o && (re = null, j.value = !1);
			}
		}
		async function be() {
			if (!J.value || !C.value || !w.value) return;
			let e = Q();
			if (!e) return;
			let t = C.value.id, n = W;
			N.value = !0, P.value = "", F.value = "";
			try {
				let i = await r.api.submitJoin(t, e);
				if (s("submitted", i, t), n !== W) return;
				R.value = i, l.value = "receipt", s("notify", "批量加入请求已持久受理，逐项结果见回执。实际入组结果可在邀请列表或任务中心追踪。"), await xe(1);
			} catch (e) {
				if (n !== W) return;
				if (e instanceof I) {
					if (e.status === 409 && (e.code === "team_revision_conflict" || e.code === "revision_conflict")) {
						F.value = "工作区状态已变更，已自动重新核算最新席位与名单，请二次确认后提交。", await pe(t);
						return;
					}
					if (e.status === 409 && e.code === "team_limit_required") {
						F.value = "需要先配置本地计划人数上限，已重新加载席位核算。", await $(t);
						return;
					}
					P.value = e.message || K(e.code);
				} else P.value = e instanceof Error ? e.message : "发起加入请求失败";
			} finally {
				n === W && (N.value = !1);
			}
		}
		async function xe(e) {
			if (!ie.value || !R.value || B.value || e < 1 || z.value && e > le.value) return;
			let t = R.value.team_id, n = R.value.id;
			U && U.abort();
			let i = new AbortController();
			U = i, B.value = !0, ne.value = "";
			try {
				let a = await r.api.getJoinRequest(t, n, {
					page: e,
					page_size: z.value?.page_size ?? 20
				}, i.signal);
				if (i.signal.aborted || !ie.value || R.value?.id !== n) return;
				R.value = a.request, z.value = a;
			} catch (e) {
				if (ue(e) || i.signal.aborted) return;
				ne.value = e instanceof Error ? e.message : "加载回执明细失败";
			} finally {
				U === i && (U = null, B.value = !1);
			}
		}
		lr({
			visible: () => ie.value && l.value === "receipt",
			shouldPoll: () => !!(R.value && [
				"preparing",
				"queued",
				"running",
				"waiting"
			].includes(R.value.status)),
			onPoll: () => xe(Z.value)
		});
		function Se(e) {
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
		function Te(e) {
			return e === "preparing" ? "正在准备" : ve(e);
		}
		function Ee() {
			N.value || j.value || (de(), s("close"));
		}
		function De(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Ee();
		}
		return i(() => [
			r.open,
			r.initialTeam?.id,
			r.target
		], () => {
			r.open ? (fe(), r.visible && he()) : (W++, de(), N.value = !1);
		}, { immediate: !0 }), i(() => r.visible, (e) => {
			e ? r.open && (l.value === "receipt" && R.value || (C.value ? w.value || $(C.value.id) : he())) : de();
		}), ee(() => {
			W++, de();
		}), (t, r) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": N.value || j.value || T.value || B.value,
			onCancel: b(Ee, ["prevent"]),
			onClick: De
		}, [
			y("div", Bs, [y("div", null, [
				y("p", Vs, _(l.value === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				y("h3", Hs, [O(_(l.value === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), l.value === "receipt" && R.value ? (n(), D(m, { key: 0 }, [y("span", Us, "#" + _(R.value.id), 1), y("span", {
					class: x(["tm-badge", `tm-badge--${E(ye)(R.value.status)}`]),
					role: "status"
				}, _(Te(R.value.status)), 3)], 64)) : d("", !0)]),
				y("p", Ws, [C.value ? (n(), D(m, { key: 0 }, [
					r[7] ||= O(" 目标工作区：", -1),
					y("strong", null, _(C.value.display_name || C.value.name || C.value.workspace_id), 1),
					r[8] ||= O(" （", -1),
					y("span", Gs, _(C.value.workspace_id), 1),
					r[9] ||= O("） ", -1)
				], 64)) : (n(), D(m, { key: 1 }, [O(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: N.value || j.value,
				onClick: Ee
			}, " × ", 8, Ks)]),
			l.value === "preview" ? (n(), D("div", qs, [
				ae.value ? (n(), D("div", Js, [
					r[10] ||= y("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
					y("select", {
						value: v.value,
						disabled: f.value || N.value || j.value,
						"aria-label": "选择目标 Team",
						onChange: ge
					}, [y("option", Xs, _(f.value ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (n(!0), D(m, null, o(u.value, (e) => (n(), D("option", {
						key: e.id,
						value: e.id
					}, _(e.display_name || e.name || e.workspace_id) + "（" + _(e.workspace_id) + " · 成员 " + _(E(we)(e.confirmed_member_count, "待同步")) + "） ", 9, Zs))), 128))], 40, Ys),
					p.value ? (n(), D("div", Qs, [y("div", $s, _(p.value), 1), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: r[0] ||= (t) => e.target?.targetTeamId ? pe(e.target.targetTeamId) : me()
					}, " 重试 ")])) : d("", !0)
				])) : d("", !0),
				T.value ? (n(), D("div", ec, [...r[11] ||= [y("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : d("", !0),
				k.value ? (n(), D("div", tc, [y("div", nc, _(k.value), 1), G.value ? (n(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: r[1] ||= (e) => $(G.value)
				}, " 重新核算 ")) : d("", !0)])) : d("", !0),
				w.value ? (n(), D(m, { key: 3 }, [
					y("section", rc, [y("div", ic, [y("span", ac, " 本次选定名单拆解（去重共 " + _(w.value.counts.unique_count) + " 个） ", 1), y("span", oc, " 最近同步：" + _(w.value.team_last_synced_at ? e.formatDateTime(w.value.team_last_synced_at) : "尚未同步"), 1)]), y("div", sc, [
						y("div", cc, [r[12] ||= y("span", null, "新加入目标", -1), y("strong", null, _(w.value.counts.new_count), 1)]),
						y("div", lc, [r[13] ||= y("span", null, "已有邀请直接续接", -1), y("strong", null, _(w.value.counts.resume_invite_count), 1)]),
						y("div", uc, [r[14] ||= y("span", null, "已是成员跳过", -1), y("strong", null, _(w.value.counts.already_member_count), 1)]),
						y("div", dc, [r[15] ||= y("span", null, "同 Team 执行可复用", -1), y("strong", null, _(w.value.counts.same_team_active_count), 1)]),
						y("div", fc, [r[16] ||= y("span", null, "已属其他Team跳过", -1), y("strong", null, _(w.value.counts.another_team_count), 1)]),
						y("div", pc, [r[17] ||= y("span", null, "缺认证材料跳过", -1), y("strong", null, _(w.value.counts.missing_auth_count), 1)]),
						y("div", mc, [r[18] ||= y("span", null, "账号不可用或身份变化", -1), y("strong", null, _(w.value.counts.unavailable_count), 1)])
					])]),
					y("section", { class: x(["tm-seat-meter", ce.value]) }, [
						y("div", hc, [r[19] ||= y("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), y("span", gc, " 依据：" + _(E(Ce)(w.value.capacity.basis)), 1)]),
						y("div", _c, [y("div", {
							class: "tm-seat-meter__fill",
							style: h({ width: `${Y.value}%` })
						}, null, 4), y("div", {
							class: "tm-seat-meter__fill--added",
							style: h({ width: `${oe.value}%` })
						}, null, 4)]),
						y("div", vc, [y("span", null, [
							r[20] ||= O(" 已购席位：", -1),
							y("strong", null, _(E(we)(w.value.capacity.purchased_seats, "未返回", " 席")), 1),
							r[21] ||= O(" · 本地计划上限：", -1),
							y("strong", null, _(w.value.capacity.planned_member_limit !== null && w.value.capacity.planned_member_limit !== void 0 ? `${w.value.capacity.planned_member_limit} 人` : "未设置"), 1)
						]), y("span", null, [
							r[22] ||= O(" 当前占用：", -1),
							y("strong", null, _(E(we)(w.value.capacity.occupied_count, "待同步", " 席")), 1),
							r[23] ||= O(" · 本次新增占席：", -1),
							y("strong", null, _(E(we)(w.value.capacity.additional_required, "待同步", " 席")), 1),
							r[24] ||= O(" · 提交后剩余：", -1),
							y("strong", null, _(E(we)(se.value, "待同步", " 席")), 1)
						])])
					], 2),
					w.value.capacity.blocking_reason_code === "team_limit_required" ? (n(), D("div", yc, [
						r[25] ||= y("div", { class: "tm-banner__copy" }, [y("strong", null, "需先设置本地计划人数上限："), y("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
						y("div", bc, [a(y("input", {
							"onUpdate:modelValue": r[2] ||= (e) => A.value = e,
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
						}, null, 8, xc), [[te, A.value]]), y("button", {
							type: "button",
							class: "tm-btn tm-btn--primary tm-btn--sm",
							disabled: j.value,
							onClick: _e
						}, _(j.value ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, Sc)]),
						M.value ? (n(), D("span", Cc, _(M.value), 1)) : d("", !0)
					])) : !w.value.capacity.can_submit && w.value.capacity.blocking_reason_code ? (n(), D("div", wc, [y("div", Tc, _(E(K)(w.value.capacity.blocking_reason_code)), 1)])) : d("", !0),
					X.value ? (n(), D("div", Ec, [...r[26] ||= [y("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : d("", !0),
					w.value.requires_sync ? (n(), D("div", Dc, [...r[27] ||= [y("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : d("", !0)
				], 64)) : d("", !0),
				F.value ? (n(), D("div", Oc, [y("div", kc, _(F.value), 1)])) : d("", !0),
				P.value ? (n(), D("div", Ac, [y("div", jc, _(P.value), 1)])) : d("", !0)
			])) : R.value ? (n(), D("div", Mc, [
				y("div", Nc, [
					y("div", Pc, [r[28] ||= y("span", null, "待处理", -1), y("strong", null, _(R.value.counts.pending_count), 1)]),
					y("div", Fc, [r[29] ||= y("span", null, "已受理（含复用）", -1), y("strong", null, _(R.value.counts.accepted_count), 1)]),
					y("div", Ic, [r[30] ||= y("span", null, "复用进行中", -1), y("strong", null, _(R.value.counts.reused_count), 1)]),
					y("div", Lc, [r[31] ||= y("span", null, "跳过", -1), y("strong", null, _(R.value.counts.skipped_count), 1)]),
					y("div", Rc, [r[32] ||= y("span", null, "受理失败", -1), y("strong", null, _(R.value.counts.failed_count), 1)])
				]),
				y("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: B.value,
					onClick: r[3] ||= (e) => xe(Z.value)
				}, _(B.value ? "正在刷新回执…" : "刷新回执"), 9, zc),
				ne.value ? (n(), D("div", Bc, [y("div", Vc, _(ne.value), 1)])) : d("", !0),
				y("div", {
					class: "tm-candidate-list",
					style: { "max-height": "280px" },
					"aria-busy": B.value
				}, [z.value?.items.length ? d("", !0) : (n(), D("div", Uc, " 当前页暂无明细条目。 ")), (n(!0), D(m, null, o(z.value?.items ?? [], (e) => (n(), D("div", {
					key: e.ordinal,
					class: "tm-candidate-row"
				}, [y("div", Wc, [y("div", Gc, [r[33] ||= y("span", null, "目标账号", -1), y("span", Kc, _(e.account_id ? `#${e.account_id}` : `目标 ${e.ordinal + 1}`), 1)]), y("div", qc, _(e.message || (e.reason_code ? E(K)(e.reason_code) : "等待后台处理")), 1)]), y("div", Jc, [y("span", { class: x(["tm-badge", `tm-badge--${Se(e.acceptance_status).tone}`]) }, _(Se(e.acceptance_status).label), 3), e.task_id ? (n(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: (t) => s("openTask", e.task_id, e.run_id)
				}, " 查看任务 ", 8, Yc)) : d("", !0)])]))), 128))], 8, Hc),
				le.value > 1 ? (n(), D("div", Xc, [
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Z.value <= 1 || B.value,
						onClick: r[4] ||= (e) => xe(Z.value - 1)
					}, " 上一页 ", 8, Zc),
					y("span", Qc, " 第 " + _(Z.value) + " / " + _(le.value) + " 页（共 " + _(z.value?.total ?? R.value.counts.unique_count) + " 条） ", 1),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Z.value >= le.value || B.value,
						onClick: r[5] ||= (e) => xe(Z.value + 1)
					}, " 下一页 ", 8, $c)
				])) : d("", !0)
			])) : d("", !0),
			y("div", el, [l.value === "preview" ? (n(), D(m, { key: 0 }, [r[34] ||= y("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), y("div", tl, [y("button", {
				type: "button",
				class: "tm-btn",
				disabled: N.value || j.value,
				onClick: Ee
			}, " 取消 ", 8, nl), y("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !J.value,
				onClick: be
			}, _(N.value ? "正在受理…" : "确认发起加入"), 9, rl)])], 64)) : (n(), D(m, { key: 1 }, [y("span", il, " 共请求 " + _(R.value?.counts.requested_count ?? 0) + " 个目标账号 ", 1), y("div", al, [G.value ? (n(), D("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: r[6] ||= (e) => s("openTeamDetail", G.value)
			}, " 进入 Team 邀请列表追踪 ")) : d("", !0), y("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: Ee
			}, " 完成并关闭 ")])], 64))])
		], 40, zs));
	}
}), sl = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, cl = { class: "ui-list-count" }, ll = { key: 0 }, ul = { class: "tm-search-box" }, dl = ["disabled"], fl = ["disabled"], pl = {
	key: 0,
	class: "ui-list-bulkbar"
}, ml = { class: "ui-list-bulkbar__count" }, hl = ["aria-busy"], gl = {
	scope: "col",
	class: "ui-col-check"
}, _l = [
	"checked",
	"indeterminate",
	"disabled"
], vl = { scope: "col" }, yl = { scope: "col" }, bl = { class: "list-filter-options" }, xl = { class: "list-filter-option" }, Sl = ["checked"], Cl = [
	"value",
	"checked",
	"onChange"
], wl = { key: 0 }, Tl = { class: "list-filter-actions" }, El = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, Dl = {
	scope: "col",
	title: "远端待接受的邀请数"
}, Ol = { scope: "col" }, kl = { scope: "col" }, Al = { scope: "col" }, jl = { class: "list-filter-options" }, Ml = { class: "list-filter-option" }, Nl = ["checked"], Pl = [
	"value",
	"checked",
	"onChange"
], Fl = { key: 0 }, Il = { class: "list-filter-actions" }, Ll = { class: "ui-col-check" }, Rl = [
	"aria-label",
	"checked",
	"onChange"
], zl = { "data-label": "工作区" }, Bl = { class: "tm-workspace-identity" }, Vl = { class: "tm-workspace-copy" }, Hl = { class: "tm-workspace-title-row" }, Ul = ["title", "onClick"], Wl = { class: "tm-workspace-sub" }, Gl = ["title"], Kl = { class: "tm-workspace-sub" }, ql = ["aria-label", "onClick"], Jl = { "data-label": "管理母号" }, Yl = { class: "tm-cell-stack" }, Xl = { class: "tm-cell-primary" }, Zl = ["title", "onClick"], Ql = { key: 1 }, $l = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, eu = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, tu = { "data-label": "已确认成员" }, nu = { class: "tm-metric-cell" }, ru = { "data-label": "待接受邀请" }, iu = { class: "tm-metric-cell" }, au = { "data-label": "处理中" }, ou = { class: "tm-metric-cell" }, su = { "data-label": "席位 / 上限" }, cu = { class: "tm-cell-stack" }, lu = { class: "tm-cell-primary" }, uu = { class: "tm-cell-sub" }, du = { "data-label": "最近同步" }, fu = { class: "tm-cell-stack" }, pu = { class: "tm-cell-primary" }, mu = {
	key: 0,
	class: "tm-badge__dot"
}, hu = { class: "tm-cell-sub tm-tabular" }, gu = { "data-label": "操作" }, _u = { class: "tm-row-actions" }, vu = ["onClick"], yu = ["onClick"], bu = ["disabled", "onClick"], xu = { class: "tm-inline-menu__panel" }, Su = ["onClick"], Cu = ["onClick"], wu = ["onClick"], Tu = /* @__PURE__ */ t({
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
	setup(e, { expose: t, emit: u }) {
		let f = e, C = u, w = [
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
		], T = [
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
		], k = c({
			page: 1,
			page_size: 20,
			q: "",
			role: "",
			last_sync_status: ""
		}), A = g(""), j = g(null), M = g(!1), N = g(!1), P = g(""), F = g([]), I = g(0), L = g({}), R = g(/* @__PURE__ */ new Set()), z = g(/* @__PURE__ */ new Set()), B = g(null), { widths: W, total: G, resize: K, resizeWithKeyboard: J } = ne({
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
		}), Y, X = null, Q = 0;
		function $(e) {
			return `tm-badge--${e}`;
		}
		function pe(e, t) {
			let n = L.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let me = S(() => F.value.length > 0 && F.value.every((e) => R.value.has(e.id))), he = S(() => !me.value && F.value.some((e) => R.value.has(e.id)));
		function ge(e) {
			let t = new Set(R.value);
			for (let n of F.value) e ? t.add(n.id) : t.delete(n.id);
			R.value = t;
		}
		function _e(e, t) {
			let n = new Set(R.value);
			t ? n.add(e) : n.delete(e), R.value = n;
		}
		function ve() {
			R.value = /* @__PURE__ */ new Set();
		}
		let ye = S(() => {
			let e = [];
			return k.q && e.push({
				key: "q",
				label: `关键词：${k.q}`,
				removeLabel: "清除关键词筛选"
			}), k.role && e.push({
				key: "role",
				label: `母号角色：${oe(k.role)}`,
				removeLabel: "清除母号角色筛选"
			}), k.last_sync_status && e.push({
				key: "last_sync_status",
				label: `同步状态：${ce(k.last_sync_status)}`,
				removeLabel: "清除同步状态筛选"
			}), e;
		}), be = S(() => ye.value.length > 0);
		function xe(e) {
			e === "q" ? (clearTimeout(Y), A.value = "", k.q = "") : e === "role" ? k.role = "" : e === "last_sync_status" && (k.last_sync_status = ""), k.page = 1, Ie();
		}
		function Se() {
			clearTimeout(Y), A.value = "", k.q = "", k.role = "", k.last_sync_status = "", k.page = 1, Ie();
		}
		function Ce() {
			clearTimeout(Y), A.value = "", k.q !== "" && (k.q = "", k.page = 1, Ie());
		}
		function Ee(e) {
			k.role = e, k.page = 1, j.value = null, Ie();
		}
		function De(e) {
			k.last_sync_status = e, k.page = 1, j.value = null, Ie();
		}
		function Oe(e) {
			k.page = e, Ie();
		}
		function ke(e) {
			k.page_size = e, k.page = 1, Ie();
		}
		function Ne(e) {
			let t = B.value;
			t && t.querySelectorAll("details.tm-inline-menu[open]").forEach((t) => {
				e && t === e || (t.open = !1);
			});
		}
		function Pe(e) {
			let t = e.currentTarget;
			t?.open && Ne(t);
		}
		function Fe(e) {
			Ne((e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") ?? null);
		}
		async function Ie(e = {}) {
			if (!f.visible) return;
			X?.abort();
			let t = new AbortController();
			X = t;
			let n = ++Q;
			e.silent || (M.value = !0), P.value = "";
			let r = {
				page: k.page,
				page_size: k.page_size,
				include_facets: String(e.includeFacets ?? 1),
				...k.q ? { q: k.q } : {},
				...k.role ? { role: k.role } : {},
				...k.last_sync_status ? { last_sync_status: k.last_sync_status } : {}
			};
			try {
				let e = await f.api.list(r, t.signal);
				if (n !== Q) return;
				F.value = e.items, I.value = e.total, e.facets && Object.keys(e.facets).length > 0 && (L.value = e.facets);
			} catch (r) {
				if (t.signal.aborted || n !== Q) return;
				let i = r instanceof Error ? r.message : "加载 Team 工作区列表失败";
				e.silent || (P.value = i);
			} finally {
				X === t && (X = null), n === Q && (M.value = !1);
			}
		}
		async function Le(e) {
			if (z.value.has(e.id)) return;
			let t = new Set(z.value);
			t.add(e.id), z.value = t;
			try {
				let t = await f.api.syncTeam(e.id);
				f.callbacks.notify(t.reused ? `工作区「${q(e)}」已有进行中的同步任务` : `已启动工作区「${q(e)}」同步`), await Ie({
					silent: !0,
					includeFacets: 0
				});
			} catch (e) {
				f.callbacks.notify(e instanceof Error ? e.message : "同步工作区提交失败");
			} finally {
				let t = new Set(z.value);
				t.delete(e.id), z.value = t;
			}
		}
		async function Re() {
			let e = [...R.value];
			if (e.length && !N.value) {
				N.value = !0;
				try {
					let t = await f.api.syncTeamsBulk(e);
					f.callbacks.notify(`批量同步已受理：排队 ${t.accepted_count - t.reused_count}，复用 ${t.reused_count}，跳过 ${t.skipped_count}`), ve(), await Ie({
						silent: !0,
						includeFacets: 0
					});
				} catch (e) {
					f.callbacks.notify(e instanceof Error ? e.message : "批量同步提交失败");
				} finally {
					N.value = !1;
				}
			}
		}
		function ze(e, t) {
			let n = e.currentTarget?.closest("details");
			n && (n.open = !1), f.callbacks.openTasksForTeam(t.id, q(t));
		}
		function Be(e, t) {
			let n = e.currentTarget?.closest("details");
			n && (n.open = !1), C("open-edit", t);
		}
		function Ve(e, t) {
			let n = e.currentTarget?.closest("details");
			n && (n.open = !1), C("open-change-manager", t);
		}
		return lr({
			visible: () => f.visible,
			shouldPoll: () => F.value.some(Me),
			onPoll: () => Ie({
				silent: !0,
				includeFacets: 0
			}),
			intervalMs: 3e3
		}), i(A, (e) => {
			clearTimeout(Y);
			let t = e.trim();
			t !== k.q && (Y = setTimeout(() => {
				k.q = t, k.page = 1, Ie();
			}, 250));
		}), s(() => {
			document.addEventListener("click", Fe), Ie();
		}), i(() => f.visible, (e) => {
			e ? Ie() : (X?.abort(), X = null, Q += 1, M.value = !1);
		}), ee(() => {
			clearTimeout(Y), X?.abort(), document.removeEventListener("click", Fe);
		}), t({ refresh: (e) => Ie({
			silent: e?.silent,
			includeFacets: +!e?.silent
		}) }), (t, i) => (n(), D("div", {
			ref_key: "listRootRef",
			ref: B,
			class: "tm-root"
		}, [y("section", sl, [
			l(ie, { filtered: be.value }, {
				actions: r(() => [
					y("button", {
						type: "button",
						class: "tm-btn",
						disabled: !R.value.size || N.value,
						onClick: i[2] ||= (e) => void Re()
					}, _(N.value ? "同步提交中…" : "同步选中"), 9, dl),
					y("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: M.value,
						onClick: i[3] ||= (e) => void Ie()
					}, _(M.value ? "刷新中…" : "刷新"), 9, fl),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: i[4] ||= (e) => C("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: r(() => [
					y("span", cl, [O(" 共 " + _(I.value.toLocaleString()) + " 个工作区 ", 1), R.value.size ? (n(), D("small", ll, "已选 " + _(R.value.size) + " 项", 1)) : d("", !0)]),
					y("div", ul, [
						i[30] ||= y("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [y("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), y("path", { d: "m10.5 10.5 3 3" })], -1),
						a(y("input", {
							"onUpdate:modelValue": i[0] ||= (e) => A.value = e,
							type: "search",
							"aria-label": "搜索工作区",
							placeholder: "搜索名称 / workspace_id / 母号邮箱",
							onKeydown: i[1] ||= p(b((e) => {
								k.q = A.value.trim(), k.page = 1, Ie();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, A.value]]),
						A.value ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Ce
						}, " × ")) : d("", !0)
					]),
					l(U, {
						items: ye.value,
						onRemove: xe
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			R.value.size ? (n(), D("div", pl, [y("span", ml, "已跨页选中 " + _(R.value.size) + " 个工作区", 1), y("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: ve
			}, " 清空选择 ")])) : d("", !0),
			y("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "Team 工作区表格，可横向滚动",
				"aria-busy": M.value
			}, [y("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: h({ "--ui-table-width": `${E(G)}px` })
			}, [
				i[42] ||= y("caption", { class: "ui-sr-only" }, "已绑定的 ChatGPT Team 工作区列表", -1),
				y("colgroup", null, [(n(!0), D(m, null, o(E(W), (e, t) => (n(), D("col", {
					key: t,
					style: h({ width: `${e}px` })
				}, null, 4))), 128))]),
				y("thead", null, [y("tr", null, [
					y("th", gl, [y("input", {
						type: "checkbox",
						"aria-label": "全选当前页工作区",
						checked: me.value,
						indeterminate: he.value,
						disabled: !F.value.length,
						onChange: i[5] ||= (e) => ge(e.target.checked)
					}, null, 40, _l)]),
					y("th", vl, [i[31] ||= O(" 工作区 ", -1), l(V, {
						label: "工作区",
						onStart: i[6] ||= (e) => E(K)(1, e),
						onNudge: i[7] ||= (e) => E(J)(1, e)
					})]),
					y("th", yl, [l(H, {
						label: "管理母号",
						active: !!k.role,
						summary: k.role ? E(oe)(k.role) : "",
						open: e.visible && j.value === "role",
						"onUpdate:open": i[11] ||= (e) => j.value = e ? "role" : null
					}, {
						default: r(() => [y("fieldset", bl, [
							i[33] ||= y("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
							y("label", xl, [y("input", {
								type: "radio",
								name: "team-role",
								value: "",
								checked: !k.role,
								onChange: i[8] ||= (e) => Ee("")
							}, null, 40, Sl), i[32] ||= y("span", null, "全部角色", -1)]),
							(n(), D(m, null, o(w, (e) => y("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								y("input", {
									type: "radio",
									name: "team-role",
									value: e.value,
									checked: k.role === e.value,
									onChange: (t) => Ee(e.value)
								}, null, 40, Cl),
								y("span", null, _(e.label), 1),
								pe("role", e.value) === null ? d("", !0) : (n(), D("small", wl, _(pe("role", e.value)), 1))
							])), 64))
						]), y("div", Tl, [y("button", {
							type: "button",
							onClick: i[9] ||= (e) => Ee("")
						}, "清除"), y("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[10] ||= (e) => j.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "管理母号",
						onStart: i[12] ||= (e) => E(K)(2, e),
						onNudge: i[13] ||= (e) => E(J)(2, e)
					})]),
					y("th", El, [i[34] ||= O(" 已确认 ", -1), l(V, {
						label: "已确认成员",
						onStart: i[14] ||= (e) => E(K)(3, e),
						onNudge: i[15] ||= (e) => E(J)(3, e)
					})]),
					y("th", Dl, [i[35] ||= O(" 待接受 ", -1), l(V, {
						label: "待接受邀请",
						onStart: i[16] ||= (e) => E(K)(4, e),
						onNudge: i[17] ||= (e) => E(J)(4, e)
					})]),
					y("th", Ol, [i[36] ||= O(" 处理中 ", -1), l(V, {
						label: "处理中",
						onStart: i[18] ||= (e) => E(K)(5, e),
						onNudge: i[19] ||= (e) => E(J)(5, e)
					})]),
					y("th", kl, [i[37] ||= O(" 席位 / 上限 ", -1), l(V, {
						label: "席位 / 上限",
						onStart: i[20] ||= (e) => E(K)(6, e),
						onNudge: i[21] ||= (e) => E(J)(6, e)
					})]),
					y("th", Al, [l(H, {
						label: "最近同步",
						active: !!k.last_sync_status,
						summary: k.last_sync_status ? E(ce)(k.last_sync_status) : "",
						open: e.visible && j.value === "last_sync_status",
						"onUpdate:open": i[25] ||= (e) => j.value = e ? "last_sync_status" : null
					}, {
						default: r(() => [y("fieldset", jl, [
							i[39] ||= y("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
							y("label", Ml, [y("input", {
								type: "radio",
								name: "team-sync",
								value: "",
								checked: !k.last_sync_status,
								onChange: i[22] ||= (e) => De("")
							}, null, 40, Nl), i[38] ||= y("span", null, "全部同步状态", -1)]),
							(n(), D(m, null, o(T, (e) => y("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								y("input", {
									type: "radio",
									name: "team-sync",
									value: e.value,
									checked: k.last_sync_status === e.value,
									onChange: (t) => De(e.value)
								}, null, 40, Pl),
								y("span", null, _(e.label), 1),
								pe("last_sync_status", e.value) === null ? d("", !0) : (n(), D("small", Fl, _(pe("last_sync_status", e.value)), 1))
							])), 64))
						]), y("div", Il, [y("button", {
							type: "button",
							onClick: i[23] ||= (e) => De("")
						}, "清除"), y("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[24] ||= (e) => j.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "最近同步",
						onStart: i[26] ||= (e) => E(K)(7, e),
						onNudge: i[27] ||= (e) => E(J)(7, e)
					})]),
					i[40] ||= y("th", { scope: "col" }, "操作", -1)
				])]),
				y("tbody", null, [(n(!0), D(m, null, o(F.value, (t) => (n(), D("tr", {
					key: t.id,
					class: x({ "is-selected": R.value.has(t.id) })
				}, [
					y("td", Ll, [y("input", {
						type: "checkbox",
						"aria-label": `选择工作区 ${E(q)(t)}`,
						checked: R.value.has(t.id),
						onChange: (e) => _e(t.id, e.target.checked)
					}, null, 40, Rl)]),
					y("td", zl, [y("div", Bl, [y("div", {
						class: "tm-workspace-avatar",
						style: h({ "--tm-hue": String(E(Ae)(t.workspace_id)) }),
						"aria-hidden": "true"
					}, _(E(je)(E(q)(t))), 5), y("div", Vl, [
						y("div", Hl, [y("button", {
							type: "button",
							class: "tm-workspace-name-btn",
							title: E(q)(t),
							onClick: (e) => C("open-detail", t.id, "members")
						}, _(E(q)(t)), 9, Ul)]),
						y("div", Wl, [y("span", {
							class: "tm-mono",
							title: t.workspace_id
						}, _(t.workspace_id), 9, Gl)]),
						y("div", Kl, [y("span", { class: x(["tm-badge", $(E(ue)(t.availability?.status))]) }, _(E(le)(t.availability?.status)), 3)]),
						t.last_sync_status === "failed" || E(de)(t) ? (n(), D("div", {
							key: 0,
							class: x(["tm-cell-sub tm-availability-reason", { "is-danger": t.last_sync_status === "failed" }])
						}, _(t.last_sync_status === "failed" ? E(fe)(t) : E(de)(t)), 3)) : d("", !0),
						t.latest_sync_task?.task_id ? (n(), D("button", {
							key: 1,
							type: "button",
							class: "tm-link-btn tm-tabular",
							"aria-label": `查看最近同步任务 #${t.latest_sync_task.task_id}`,
							onClick: (n) => e.callbacks.openTask(t.latest_sync_task.task_id, t.latest_sync_task.run_id)
						}, " 同步任务 #" + _(t.latest_sync_task.task_id), 9, ql)) : d("", !0)
					])])]),
					y("td", Jl, [y("div", Yl, [y("div", Xl, [t.manager_account.id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn",
						title: t.manager_account.email || void 0,
						onClick: (n) => e.callbacks.openAccountDetail(t.manager_account.id)
					}, _(t.manager_account.email || `#${t.manager_account.id}`), 9, Zl)) : (n(), D("span", Ql, _(t.manager_account.email || "—"), 1))]), y("div", $l, [y("span", { class: x(["tm-badge", $(E(se)(t.role))]) }, _(E(oe)(t.role)), 3), t.manager_account.archived ? (n(), D("span", eu, "已归档")) : d("", !0)])])]),
					y("td", tu, [y("div", nu, [y("span", { class: x(["tm-metric-val", { "is-null": t.confirmed_member_count === null }]) }, _(E(we)(t.confirmed_member_count, "待同步")), 3)])]),
					y("td", ru, [y("div", iu, [y("span", { class: x(["tm-metric-val", { "is-null": t.pending_invite_count === null }]) }, _(E(we)(t.pending_invite_count, "待同步")), 3)])]),
					y("td", au, [y("div", ou, [y("span", { class: x(["tm-metric-val", { "is-processing": (t.processing_count ?? 0) > 0 }]) }, _(E(we)(t.processing_count, "—")), 3)])]),
					y("td", su, [y("div", cu, [y("div", lu, [y("span", null, _(E(Te)(t).primary), 1)]), y("div", uu, [y("span", { class: x(["tm-badge", $(E(Te)(t).tone)]) }, _(E(Te)(t).secondary), 3)])])]),
					y("td", du, [y("div", fu, [y("div", pu, [y("span", { class: x(["tm-badge", $(E(Z)(t.last_sync_status))]) }, [t.last_sync_status === "queued" || t.last_sync_status === "running" ? (n(), D("span", mu)) : d("", !0), O(" " + _(E(ce)(t.last_sync_status)), 1)], 2)]), y("div", hu, _(t.last_synced_at ? e.callbacks.formatDateTime(t.last_synced_at) : "暂无成功快照"), 1)])]),
					y("td", gu, [y("div", _u, [
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (e) => C("open-detail", t.id, "members")
						}, " 查看 ", 8, vu),
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--soft",
							title: "选择账号批量邀请并自动加入",
							onClick: (e) => C("open-join", t)
						}, " 拉人 ", 8, yu),
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: z.value.has(t.id) || t.last_sync_status === "queued" || t.last_sync_status === "running",
							onClick: (e) => void Le(t)
						}, _(z.value.has(t.id) ? "同步中" : "同步"), 9, bu),
						y("details", {
							class: "tm-inline-menu",
							onToggle: Pe
						}, [i[41] ||= y("summary", { "aria-label": "更多操作" }, "···", -1), y("div", xu, [
							y("button", {
								type: "button",
								onClick: (e) => ze(e, t)
							}, " 查看相关任务 ", 8, Su),
							y("button", {
								type: "button",
								onClick: (e) => Be(e, t)
							}, " 设置别名与上限 ", 8, Cu),
							y("button", {
								type: "button",
								onClick: (e) => Ve(e, t)
							}, " 更换管理母号 ", 8, wu)
						])], 32)
					])])
				], 2))), 128)), F.value.length ? d("", !0) : (n(), v(ae, {
					key: 0,
					colspan: 9,
					loading: M.value,
					error: P.value,
					"loading-title": "正在加载 Team 工作区",
					"loading-text": "获取已绑定的工作区、成员快照与同步状态",
					"error-title": "加载工作区列表失败",
					title: be.value ? "没有匹配的工作区" : "还没有绑定的 Team 工作区",
					text: be.value ? "可调整搜索关键词或清除筛选条件后再试。" : "选择一个已有 ChatGPT Team 管理权的主账号完成探测与绑定，即可统一管理成员、席位并自动批量拉人。",
					"retry-label": "重试",
					onRetry: i[29] ||= (e) => void Ie()
				}, {
					default: r(() => [!M.value && !P.value && !be.value ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: i[28] ||= (e) => C("open-bind")
					}, " 绑定已有 Team ")) : !M.value && !P.value && be.value ? (n(), D("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: Se
					}, " 清除筛选条件 ")) : d("", !0)]),
					_: 1
				}, 8, [
					"loading",
					"error",
					"title",
					"text"
				]))])
			], 4)], 8, hl),
			l(re, {
				page: k.page,
				size: k.page_size,
				total: I.value,
				busy: M.value,
				label: "Team 工作区列表分页",
				"onUpdate:page": Oe,
				"onUpdate:size": ke
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy"
			])
		])], 512));
	}
}), Eu = { class: "tm-page-shell" }, Du = /* @__PURE__ */ t({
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
	setup(t, { expose: r }) {
		let i = t;
		function o(e) {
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
		let s = o(i.initialNavigation), c = g(i.initialVisible), u = g(s.view), f = g(s.team_id ?? null), p = g(s.section ?? "members"), m = g({}), h = S(() => f.value && m.value[f.value] || ""), _ = g(0), y = w(null), ee = g(null), b = g(null), x = g(!1), C = g("bind"), te = w(null), E = g(!1), O = w(null), k = g(!1), A = w(null), j = g(!1), M = w(null), N = w(null), P = g(!1), I = w(null);
		function L(e = f.value) {
			if (!e) return;
			let t = { ...m.value };
			delete t[e], m.value = t;
		}
		function R() {
			return u.value === "detail" && f.value ? {
				tab: "teams",
				view: "detail",
				team_id: f.value,
				section: p.value
			} : {
				tab: "teams",
				view: "list"
			};
		}
		function z(t, n = "push", r = {}) {
			let a = o(t), s = u.value === "list";
			(a.view !== "detail" || a.team_id !== I.value?.id) && (P.value = !1), a.view === "detail" && a.team_id ? (s && typeof window < "u" && (_.value = window.scrollY || 0), u.value = "detail", f.value = a.team_id, p.value = a.section ?? "members", typeof window < "u" && s && e(() => window.scrollTo({ top: 0 }))) : (u.value = "list", f.value = null, p.value = "members", m.value = {}, y.value = null, e(() => {
				typeof window < "u" && window.scrollTo({ top: _.value }), ee.value?.refresh({ silent: !0 });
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
			C.value = "bind", te.value = null, x.value = !0;
		}
		function U(e) {
			C.value = "change_manager", te.value = e, x.value = !0;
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
			M.value = e.targetTeamId && y.value?.id === e.targetTeamId ? y.value : null, N.value = e, j.value = !0;
		}
		function G(e) {
			let t = A.value;
			k.value = !1, t && (M.value = t, N.value = {
				mode: "explicit",
				accountIds: e.accountIds,
				expectedEmails: e.expectedEmails,
				targetTeamId: t.id
			}, j.value = !0);
		}
		function K(e) {
			x.value = !1, ee.value?.refresh({ silent: !0 }), z({
				view: "detail",
				team_id: e.id,
				section: "members"
			}, "push");
		}
		function q(e) {
			x.value = !1, Y(e);
		}
		function J(e) {
			x.value = !1, z({
				view: "detail",
				team_id: e,
				section: "members"
			}, "push");
		}
		function Y(e) {
			E.value = !1, O.value?.id === e.id && (O.value = e), y.value?.id === e.id && (y.value = e), M.value?.id === e.id && (M.value = e), A.value?.id === e.id && (A.value = e), I.value?.id === e.id && (I.value = e), u.value === "detail" && f.value === e.id && b.value?.updateTeamSnapshot(e), ee.value?.refresh({ silent: !0 });
		}
		function oe() {
			u.value === "detail" && f.value && b.value?.refresh({ silent: !0 }), ee.value?.refresh({ silent: !0 });
		}
		function se(e, t) {
			m.value = {
				...m.value,
				[t]: e.id
			}, u.value === "detail" && f.value === t && b.value?.refreshAll(), ee.value?.refresh({ silent: !0 });
		}
		function X(t, n) {
			u.value === "detail" && f.value === n && (P.value = !1, m.value = {
				...m.value,
				[n]: t.id
			}, z({
				view: "detail",
				team_id: n,
				section: "invitations"
			}, "replace"), e(() => b.value?.refreshAll()), ee.value?.refresh({ silent: !0 }));
		}
		function ce() {
			x.value = !1, E.value = !1, k.value = !1, j.value = !1, P.value = !1;
		}
		function Z(e) {
			c.value = e;
		}
		async function le() {
			u.value === "detail" && f.value ? b.value?.refreshAll() : await ee.value?.refresh();
		}
		return r({
			setVisible: Z,
			navigate: z,
			navigationState: R,
			openJoinFromAccounts: ae,
			openBindModal: H,
			closeDialogs: ce,
			refresh: le
		}), (e, r) => (n(), D("div", Eu, [
			a(l(Tu, {
				ref_key: "listRef",
				ref: ee,
				api: t.api,
				visible: c.value && u.value === "list",
				callbacks: t.callbacks,
				onOpenDetail: B,
				onOpenBind: H,
				onOpenEdit: re,
				onOpenChangeManager: U,
				onOpenJoin: W
			}, null, 8, [
				"api",
				"visible",
				"callbacks"
			]), [[T, u.value === "list"]]),
			u.value === "detail" && f.value ? (n(), v(os, {
				key: 0,
				ref_key: "detailRef",
				ref: b,
				api: t.api,
				"team-id": f.value,
				section: p.value,
				visible: c.value && u.value === "detail",
				callbacks: t.callbacks,
				"join-request-id": h.value,
				onBack: ne,
				"onUpdate:section": V,
				onOpenEdit: re,
				onOpenChangeManager: U,
				onOpenJoin: W,
				onOpenExternalInvite: ie,
				onTeamLoaded: r[0] ||= (e) => y.value = e,
				onClearJoinRequest: r[1] ||= (e) => L()
			}, null, 8, [
				"api",
				"team-id",
				"section",
				"visible",
				"callbacks",
				"join-request-id"
			])) : d("", !0),
			l(Xt, {
				open: x.value,
				api: t.api,
				mode: C.value,
				team: te.value,
				visible: c.value,
				onClose: r[2] ||= (e) => x.value = !1,
				onBound: K,
				onManagerUpdated: q,
				onOpenExistingTeam: J,
				onNotify: t.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"mode",
				"team",
				"visible",
				"onNotify"
			]),
			l(Ds, {
				open: E.value,
				api: t.api,
				team: O.value,
				visible: c.value,
				onClose: r[3] ||= (e) => E.value = !1,
				onUpdated: Y,
				onConflict: oe,
				onNotify: t.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onNotify"
			]),
			l(sr, {
				open: k.value,
				api: t.api,
				team: A.value,
				visible: c.value,
				onClose: r[4] ||= (e) => k.value = !1,
				onConfirmCandidates: G,
				onOpenAdvancedInAccounts: r[5] ||= (e) => {
					k.value = !1, t.callbacks.openAccountsCandidateMode(e);
				},
				onNotify: t.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onNotify"
			]),
			l(ol, {
				open: j.value,
				api: t.api,
				"initial-team": M.value,
				target: N.value,
				visible: c.value,
				"format-date-time": t.callbacks.formatDateTime,
				onClose: r[6] ||= (e) => j.value = !1,
				onSubmitted: se,
				onOpenTask: r[7] ||= (e, n) => t.callbacks.openTask(e, n),
				onOpenTeamDetail: r[8] ||= (e) => {
					j.value = !1, z({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: Y,
				onNotify: t.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"initial-team",
				"target",
				"visible",
				"format-date-time",
				"onNotify"
			]),
			l(Rs, {
				open: P.value,
				api: t.api,
				team: I.value,
				visible: c.value,
				onClose: r[9] ||= (e) => P.value = !1,
				onSubmitted: X,
				onNotify: t.callbacks.notify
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
function Ou(e, t) {
	let n = t.api ?? N(), r = C(Du, {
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
export { Ou as mountTeams };
