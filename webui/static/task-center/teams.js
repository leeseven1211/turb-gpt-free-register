import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, Q as c, S as l, Z as u, _ as d, a as f, c as p, d as m, dt as h, et as g, ft as _, g as v, h as y, j as ee, l as b, lt as x, m as S, n as C, nt as w, o as te, s as T, st as E, v as D, x as O, y as k } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { a as A, c as j, i as M, n as N, o as P, s as F, t as I } from "./teams-BNl7iKm1.js";
import { t as L } from "./useNativeDialog-DWisXYg9.js";
import { t as R } from "./errorLabels-BVDq84hb.js";
import { n as z } from "./tasks-DASuZ-am.js";
import { i as B } from "./taskIds-BlchWwUp.js";
import { n as ne, t as V } from "./ColumnResizer-SH_iGXBa.js";
import { r as H, t as U } from "./ListFilterSummary-BHj5oP71.js";
import { t as re } from "./ListPagination-DkDYBtdx.js";
import { t as W } from "./ListResult-DB6ymNQb.js";
import { t as ie } from "./ListToolbar-DKzsGzeg.js";
import { t as ae } from "./TableState-DIqc-308.js";
import { i as oe, n as G, r as K, t as q } from "./PopoverTrigger-CYkW8izb.js";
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
}, Jt = { class: "tm-banner__copy" }, Yt = { class: "tm-dialog__foot" }, Xt = { class: "tm-field__hint" }, Zt = { class: "tm-dialog__foot-right" }, Qt = ["disabled"], $t = ["disabled"], en = /* @__PURE__ */ t({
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
		let u = g(""), f = g(!1), h = g(""), v = g([]), C = g(null), w = g({}), T = g(!1), k = g(""), j = g(null), M = g(!1), N = g(""), R = g(""), z = g(Date.now()), B = g(""), ne = g(""), V = g(""), H = g(!1), U = g(null), re = g(!1), W = null, ie = null, ae = null, oe = !1, G = null, K = null, q = null, se = 0, Y = S(() => s.open && s.visible), X = S(() => s.mode === "change_manager"), ce = S(() => v.value.find((e) => e.id === C.value) ?? null), ue = S(() => M.value || j.value?.status === "queued" || j.value?.status === "running"), de = S(() => {
			if (re.value) return !0;
			if (!j.value || !j.value.expires_at) return !1;
			let e = Date.parse(j.value.expires_at);
			return Number.isFinite(e) && e <= z.value;
		}), fe = S(() => j.value?.workspaces.find((e) => e.workspace_id === R.value) ?? null), pe = S(() => {
			let e = j.value;
			if (!e) return -1;
			if (e.status === "success" || e.stage === "complete") return r.length;
			let t = r.findIndex((t) => t.key === e.stage);
			return t >= 0 ? t : e.status === "queued" ? 0 : 1;
		}), me = S(() => {
			if (H.value || ue.value || de.value || !j.value || j.value.status !== "success" || j.value.manager_account.id !== C.value) return !1;
			let e = fe.value;
			return !(!e || !je(e) || X.value && !s.team);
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
			ae?.abort(), ae = null, T.value = !1;
		}
		function ve() {
			Q(), ge(), _e(), he(), u.value = "", f.value = !1, h.value = "", v.value = [], w.value = {}, oe = !1, k.value = "", C.value = null, j.value = null, N.value = "", R.value = "", B.value = "", ne.value = "", V.value = "", U.value = null, re.value = !1, z.value = Date.now();
		}
		function ye(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		async function be() {
			if (!Y.value || oe || ae) return;
			let e = new AbortController(), t = se;
			ae = e, T.value = !0, k.value = "";
			let n = () => t === se && ae === e && Y.value && !e.signal.aborted;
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
				w.value = i, oe = !0;
			} catch (e) {
				if (!n()) return;
				k.value = e instanceof Error ? e.message : "读取本地关联失败";
			} finally {
				n() && (ae = null, T.value = !1);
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
				v.value = o, !C.value && o.length === 1 && !Te(o[0]) && (C.value = o[0].id);
			} catch (t) {
				if (ye(t) || e.signal.aborted || W !== e) return;
				h.value = t instanceof Error ? t.message : "加载账号列表失败";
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
			return X.value && s.team?.manager_account.id === e.id;
		}
		function Ee(e) {
			ue.value || H.value || (C.value !== e && (ge(), K !== null && (window.clearInterval(K), K = null), j.value = null, N.value = "", R.value = "", re.value = !1), C.value = e, V.value = "", U.value = null);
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
				let n = await s.api.getBindingProbe(e, t.signal);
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
			let t = e ?? C.value;
			if (!t || H.value) return;
			C.value = t, ge();
			let n = new AbortController();
			ie = n, M.value = !0, N.value = "", V.value = "", U.value = null, re.value = !1, R.value = "", j.value = null;
			try {
				let e = await s.api.createBindingProbe({
					manager_account_id: F(t, "管理母号 ID"),
					...X.value && s.team ? { target_workspace_id: s.team.workspace_id } : {}
				}, n.signal);
				if (n.signal.aborted || !Y.value) return;
				await ke(e.probe_id, n);
			} catch (e) {
				if (ye(e) || n.signal.aborted) return;
				M.value = !1, N.value = e instanceof I || e instanceof Error ? e.message : "发起绑定探测失败";
			}
		}
		function je(e) {
			return e.workspace_type === "team" && e.can_manage === !0 && (!X.value || e.workspace_id === s.team?.workspace_id);
		}
		function $(e) {
			!je(e) || H.value || de.value || (R.value = e.workspace_id, V.value = "", U.value = null);
		}
		function Me(e) {
			return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
		}
		function Ne(e) {
			return e.workspace_type === "team" ? e.can_manage === !0 ? X.value && e.workspace_id !== s.team?.workspace_id ? "更换母号仅核验当前工作区" : "当前工作区不可选" : "母号管理权限尚未确认" : "尚未确认是 Team 工作区";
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
			let e = se, t = () => e === se && s.open, n = j.value, r = fe.value, i = s.team;
			if (V.value = "", U.value = null, !X.value) {
				let e = B.value.trim();
				if (e.length > 120) {
					V.value = "本地显示别名不能超过 120 个字符";
					return;
				}
				let i = Fe();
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
						V.value = e.message || J(e.code);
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
		return i([
			() => s.open,
			() => s.mode,
			() => s.team?.id,
			() => s.team?.workspace_id
		], () => {
			++se, H.value = !1, ve(), Y.value && (Se(), be());
		}, {
			immediate: !0,
			flush: "sync"
		}), i(Y, (e) => {
			if (!e) Q(), ge(), _e(), he();
			else if (W || Se(), be(), j.value?.status === "queued" || j.value?.status === "running") {
				let e = new AbortController();
				ie = e, M.value = !0, ke(j.value.id, e);
			} else j.value?.status === "success" && (z.value = Date.now(), Oe());
		}, { flush: "sync" }), ee(() => {
			++se, Q(), ge(), _e(), he();
		}), (t, i) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": H.value || ue.value,
			onCancel: b(en, ["prevent"]),
			onClick: tn
		}, [
			y("div", Re, [y("div", null, [
				y("p", ze, _(X.value ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				y("h3", Be, _(X.value ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				y("p", Ve, [X.value && e.team ? (n(), D(m, { key: 0 }, [
					i[7] ||= O(" 目标工作区：", -1),
					y("strong", null, _(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					i[8] ||= O(" （", -1),
					y("span", He, _(e.team.workspace_id), 1),
					i[9] ||= O("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (n(), D(m, { key: 1 }, [O(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: H.value,
				onClick: en
			}, " × ", 8, Ue)]),
			y("div", We, [
				y("section", Ge, [
					y("div", Ke, [i[11] ||= y("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), y("div", qe, [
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
							onInput: Ce,
							onKeydown: p(b(Se, ["prevent"]), ["enter"])
						}, null, 40, Je), [[te, u.value]]),
						u.value ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: we
						}, " × ")) : d("", !0)
					])]),
					h.value ? (n(), D("div", Ye, [y("div", Xe, _(h.value), 1), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: Se
					}, "重试")])) : d("", !0),
					T.value ? (n(), D("div", Ze, " 正在读取本地管理母号关联… ")) : d("", !0),
					k.value ? (n(), D("div", Qe, [y("div", $e, "读取本地管理母号关联失败：" + _(k.value) + "，暂未取得完整关联。", 1), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: be
					}, "重试关联读取")])) : d("", !0),
					y("div", {
						class: "tm-candidate-list",
						style: { "max-height": "210px" },
						"aria-busy": f.value
					}, [f.value && !v.value.length ? (n(), D("div", tt, " 正在搜索本地账号… ")) : v.value.length ? d("", !0) : (n(), D("div", nt, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (n(!0), D(m, null, o(v.value, (e) => (n(), D("div", {
						key: e.id,
						class: x(["tm-candidate-row", { "is-selected": C.value === e.id }]),
						style: { cursor: "pointer" },
						onClick: (t) => Ee(e.id)
					}, [y("div", it, [y("input", {
						type: "radio",
						name: "tm_bind_manager_account",
						checked: C.value === e.id,
						"aria-label": `选择母号 ${e.email}`,
						onChange: (t) => Ee(e.id)
					}, null, 40, at), y("div", ot, [
						y("div", st, [
							y("span", null, _(e.email), 1),
							y("span", ct, "#" + _(e.id), 1),
							e.archived ? (n(), D("span", lt, "已归档")) : d("", !0),
							y("span", ut, _(e.account_status), 1),
							Te(e) ? (n(), D("span", dt, "当前母号")) : d("", !0)
						]),
						w.value[e.id]?.length ? (n(), D("div", ft, [i[12] ||= y("span", null, "本地管理母号：", -1), (n(!0), D(m, null, o(w.value[e.id], (e) => (n(), D("span", {
							key: e.id,
							class: "acc-team-pill"
						}, _(e.display_name || e.name || e.workspace_id), 1))), 128))])) : d("", !0),
						e.team_memberships.length ? (n(), D("div", pt, [i[13] ||= y("span", null, "已关联 Team：", -1), (n(!0), D(m, null, o(e.team_memberships, (e) => (n(), D("span", {
							key: `${e.team_id}:${e.workspace_id}`,
							class: "acc-team-pill"
						}, _(e.display_name || e.name || `Team #${e.team_id}`) + " · " + _(E(Z)(e.role)), 1))), 128))])) : d("", !0)
					])]), y("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: ue.value || H.value,
						onClick: b((t) => Ae(e.id), ["stop"])
					}, _(ue.value && C.value === e.id ? "探测中…" : "探测并核验工作区"), 9, mt)], 10, rt))), 128))], 8, et),
					ce.value ? (n(), D("div", ht, [y("span", gt, [
						i[14] ||= O(" 已选账号：", -1),
						y("strong", null, _(ce.value.email), 1),
						O("（#" + _(ce.value.id) + "） ", 1)
					]), y("button", {
						type: "button",
						class: "tm-btn tm-btn--primary tm-btn--sm",
						disabled: ue.value || H.value,
						onClick: i[1] ||= (e) => Ae()
					}, _(ue.value ? "正在探测工作区…" : "探测并核验工作区"), 9, _t)])) : d("", !0)
				]),
				j.value || M.value || N.value ? (n(), D("section", vt, [
					i[15] ||= y("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
					y("div", yt, [(n(), D(m, null, o(r, (e, t) => y("div", {
						key: e.key,
						class: x(["tm-probe-step", Pe(t)])
					}, [y("span", bt, _(Pe(t)["is-done"] ? "✓" : t + 1), 1), y("span", null, _(e.label), 1)], 2)), 64))]),
					N.value ? (n(), D("div", xt, [y("div", St, [y("span", null, _(N.value), 1)]), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: !C.value || ue.value || H.value,
						onClick: i[2] ||= (e) => Ae()
					}, " 重新探测 ", 8, Ct)])) : d("", !0)
				])) : d("", !0),
				j.value && j.value.status === "success" && de.value ? (n(), D("div", wt, [i[16] ||= y("div", { class: "tm-banner__copy" }, [y("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), y("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: !C.value || ue.value || H.value,
					onClick: i[3] ||= (e) => Ae()
				}, " 重新探测 ", 8, Tt)])) : d("", !0),
				j.value && j.value.status === "success" ? (n(), D("section", Et, [y("div", Dt, [i[17] ||= y("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), y("span", Ot, " 核验账号：" + _(j.value.manager_account.email || `#${j.value.manager_account.id}`), 1)]), j.value.workspaces.length ? (n(), D("div", At, [(n(!0), D(m, null, o(j.value.workspaces, (e) => (n(), D("div", {
					key: e.workspace_id,
					class: x(["tm-workspace-option", {
						"is-selected": R.value === e.workspace_id,
						"is-disabled": !je(e) || de.value
					}]),
					role: "radio",
					"aria-checked": R.value === e.workspace_id,
					"aria-disabled": !je(e) || de.value,
					onClick: (t) => $(e)
				}, [y("div", Mt, [y("input", {
					type: "radio",
					name: "tm_probe_workspace",
					checked: R.value === e.workspace_id,
					disabled: !je(e) || de.value || H.value,
					style: { "margin-top": "3px" },
					onChange: (t) => $(e)
				}, null, 40, Nt), y("div", Pt, [
					y("div", Ft, [
						y("span", null, _(e.name || e.workspace_id), 1),
						y("span", It, _(e.workspace_id), 1),
						y("span", Lt, _(e.workspace_type === "team" ? "Team" : e.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
						y("span", { class: x(["tm-badge", `tm-badge--${E(le)(e.role)}`]) }, _(E(Z)(e.role)), 3),
						y("span", { class: x(["tm-badge", e.can_manage === !0 ? "tm-badge--success" : e.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, _(e.can_manage === !0 ? "可管理" : e.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
					]),
					y("div", Rt, [y("span", null, _(Me(e.purchased_seats)), 1)]),
					je(e) ? d("", !0) : (n(), D("div", zt, " 不可选原因：" + _(Ne(e)), 1))
				])])], 10, jt))), 128))])) : (n(), D("div", kt, [...i[18] ||= [y("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : d("", !0),
				!X.value && j.value && j.value.status === "success" && fe.value ? (n(), D("section", Bt, [
					i[24] ||= y("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
					fe.value.purchased_seats === null ? (n(), D("div", Vt, [...i[19] ||= [y("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : d("", !0),
					y("div", Ht, [y("label", Ut, [
						i[20] ||= y("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
						a(y("input", {
							"onUpdate:modelValue": i[4] ||= (e) => B.value = e,
							type: "text",
							maxlength: "120",
							placeholder: fe.value.name || "留空则使用远端工作区名称",
							disabled: H.value
						}, null, 8, Wt), [[te, B.value]]),
						i[21] ||= y("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
					]), y("label", Gt, [
						i[22] ||= y("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
						a(y("input", {
							"onUpdate:modelValue": i[5] ||= (e) => ne.value = e,
							type: "text",
							inputmode: "numeric",
							placeholder: "正整数（含母号），留空不设上限",
							disabled: H.value
						}, null, 8, Kt), [[te, ne.value]]),
						i[23] ||= y("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
					])])
				])) : d("", !0),
				V.value ? (n(), D("div", qt, [y("div", Jt, _(V.value), 1), U.value ? (n(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: i[6] ||= (e) => c("openExistingTeam", U.value)
				}, " 打开已绑定 Team ")) : d("", !0)])) : d("", !0)
			]),
			y("div", Yt, [y("span", Xt, [X.value ? (n(), D(m, { key: 0 }, [O(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (n(), D(m, { key: 1 }, [O(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), y("div", Zt, [y("button", {
				type: "button",
				class: "tm-btn",
				disabled: H.value,
				onClick: en
			}, " 取消 ", 8, Qt), y("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !me.value,
				onClick: Ie
			}, _(H.value ? "提交中…" : X.value ? "确认更换母号" : "确认绑定工作区"), 9, $t)])])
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
} }, or = { class: "tm-tabular" }, sr = ["disabled"], cr = { class: "tm-dialog__foot-right" }, lr = ["disabled"], ur = 20, dr = /* @__PURE__ */ t({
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
		let u = g(""), f = g(!0), h = g(!1), v = g(!1), C = g(!1), w = g(!1), T = g(1), E = g(0), k = g(!1), A = g(""), j = g([]), M = g([]), N = c({}), P = g(!1), F = g(""), R = g(!1), z = g(""), B = g(null), ne = null, V = null, H = null, U = S(() => r.open && r.visible), re = S(() => new Set(M.value)), W = S(() => Math.max(1, Math.ceil(E.value / ur))), ie = S(() => j.value.filter((e) => !e.disabled)), ae = S(() => ie.value.length > 0 && ie.value.every((e) => re.value.has(e.account.id)));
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
			G(), u.value = "", f.value = !0, h.value = !1, v.value = !1, C.value = !1, w.value = !1, T.value = 1, E.value = 0, j.value = [], A.value = "", K(), P.value = !1, F.value = "", z.value = "", B.value = null;
		}
		function se() {
			return {
				page: T.value,
				page_size: ur,
				...u.value.trim() ? { q: u.value.trim() } : {},
				scope: f.value ? "unassigned" : "all",
				archived: w.value ? "all" : "0",
				...h.value ? { has_access_token: "true" } : {},
				...v.value ? { has_password: "true" } : {},
				...C.value ? { totp_enabled: "true" } : {}
			};
		}
		async function Y() {
			if (!U.value || !r.team) return;
			ne && ne.abort();
			let e = new AbortController();
			ne = e, k.value = !0, A.value = "";
			try {
				let t = await r.api.listCandidates(r.team.id, se(), e.signal);
				if (e.signal.aborted || !U.value) return;
				j.value = t.items, E.value = t.total;
			} catch (t) {
				if (oe(t) || e.signal.aborted) return;
				A.value = t instanceof I || t instanceof Error ? t.message : "加载候选账号失败";
			} finally {
				ne === e && (ne = null, k.value = !1);
			}
		}
		function X() {
			T.value = 1, Y();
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
					reason: pe(t)
				}) : (le(t.account.id, t.account.email), i++);
				B.value = a.length || o.length || c.length ? {
					matchedIneligible: a,
					notFound: o,
					ambiguous: c
				} : null, i > 0 ? s("notify", `已解析并勾选 ${i} 个可选账号`) : B.value || s("notify", "没有可勾选的账号");
			} catch (e) {
				if (oe(e) || t.signal.aborted) return;
				z.value = e instanceof I || e instanceof Error ? e.message : "解析输入账号失败";
			} finally {
				V === t && (V = null, R.value = !1);
			}
		}
		function ge(e) {
			e < 1 || e > W.value || k.value || (T.value = e, Y());
		}
		function Q() {
			r.team && s("openAdvancedInAccounts", {
				team_id: r.team.id,
				effective_name: r.team.display_name || r.team.name || r.team.workspace_id
			});
		}
		function _e() {
			M.value.length && s("confirmCandidates", {
				accountIds: [...M.value],
				expectedEmails: { ...N }
			});
		}
		function ve() {
			G(), s("close");
		}
		function ye(e) {
			let t = l.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && ve();
		}
		return i(() => [U.value, r.team?.id], ([e]) => {
			e ? (q(), Y()) : G();
		}, { immediate: !0 }), ee(() => {
			G();
		}), (t, r) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": k.value || R.value,
			onCancel: b(ve, ["prevent"]),
			onClick: ye
		}, [
			y("div", nn, [y("div", null, [
				r[13] ||= y("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				r[14] ||= y("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				y("p", rn, [e.team ? (n(), D(m, { key: 0 }, [
					r[10] ||= O(" 目标 Team：", -1),
					y("strong", null, _(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					r[11] ||= O(" （", -1),
					y("span", an, _(e.team.workspace_id), 1),
					r[12] ||= O("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : d("", !0)])
			]), y("div", on, [y("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: Q
			}, " 去账号页高级筛选选人 → ", 8, sn), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: ve
			}, " × ")])]),
			y("div", cn, [
				y("div", ln, [y("div", un, [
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
					}, null, 40, dn), [[te, u.value]]),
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
				y("div", fn, [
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
				P.value ? (n(), D("section", pn, [
					y("div", mn, [r[16] ||= y("div", { style: {
						display: "flex",
						"align-items": "center",
						"justify-content": "space-between",
						gap: "8px"
					} }, [y("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), y("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), a(y("textarea", {
						"onUpdate:modelValue": r[7] ||= (e) => F.value = e,
						rows: "3",
						placeholder: "例如：\nuser-a@example.com\n1024, 1025",
						disabled: R.value
					}, null, 8, hn), [[te, F.value]])]),
					y("div", gn, [z.value ? (n(), D("span", _n, _(z.value), 1)) : (n(), D("span", vn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), y("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: R.value,
						onClick: he
					}, _(R.value ? "解析中…" : "解析并勾选"), 9, yn)]),
					B.value ? (n(), D("div", bn, [
						y("div", xn, [
							B.value.matchedIneligible.length ? (n(), D("span", Sn, [
								r[17] ||= O(" 不可选跳过：", -1),
								y("strong", null, _(B.value.matchedIneligible.length), 1),
								r[18] ||= O(" 个 ", -1)
							])) : d("", !0),
							B.value.notFound.length ? (n(), D("span", Cn, [
								r[19] ||= O(" 未找到：", -1),
								y("strong", null, _(B.value.notFound.length), 1),
								r[20] ||= O(" 项 ", -1)
							])) : d("", !0),
							B.value.ambiguous.length ? (n(), D("span", wn, [
								r[21] ||= O(" 同名冲突：", -1),
								y("strong", null, _(B.value.ambiguous.length), 1),
								r[22] ||= O(" 项 ", -1)
							])) : d("", !0)
						]),
						B.value.matchedIneligible.length ? (n(), D("div", Tn, [r[23] ||= y("strong", null, "不可选明细：", -1), (n(!0), D(m, null, o(B.value.matchedIneligible, (e) => (n(), D("div", { key: `skip:${e.account_id}` }, _(e.email) + " (#" + _(e.account_id) + ") — " + _(e.reason), 1))), 128))])) : d("", !0),
						B.value.notFound.length ? (n(), D("div", En, " 未找到项：" + _(B.value.notFound.join("、")), 1)) : d("", !0),
						B.value.ambiguous.length ? (n(), D("div", Dn, [r[25] ||= y("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (n(!0), D(m, null, o(B.value.ambiguous, (e) => (n(), D("div", {
							key: e.input,
							style: {
								padding: "8px 10px",
								border: "1px solid var(--ui-color-border)",
								"border-radius": "7px",
								background: "var(--ui-color-surface)",
								display: "grid",
								gap: "5px"
							}
						}, [y("div", null, [r[24] ||= O("输入项：", -1), y("span", On, _(e.input), 1)]), (n(!0), D(m, null, o(e.candidates, (e) => (n(), D("label", {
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
							}, null, 40, kn),
							y("span", null, _(e.account.email), 1),
							y("span", An, "#" + _(e.account.id), 1),
							e.account.archived ? (n(), D("span", jn, "已归档")) : d("", !0),
							y("span", { class: x(["tm-badge", `tm-badge--${me(e.category).tone}`]) }, _(me(e.category).label), 3),
							e.disabled && e.reason_code ? (n(), D("span", Mn, _(pe(e)), 1)) : d("", !0)
						]))), 128))]))), 128))])) : d("", !0)
					])) : d("", !0)
				])) : d("", !0),
				A.value ? (n(), D("div", Nn, [y("div", Pn, _(A.value), 1), y("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: Y
				}, "重试")])) : d("", !0),
				y("div", Fn, [y("button", {
					type: "button",
					class: "tm-link-btn",
					disabled: !ie.value.length,
					onClick: fe
				}, _(ae.value ? "取消勾选本页可选" : `全选本页可选 (${ie.value.length})`), 9, In), y("span", Ln, " 共 " + _(E.value) + " 条候选 · 第 " + _(T.value) + " / " + _(W.value) + " 页 ", 1)]),
				y("div", {
					class: "tm-candidate-list",
					"aria-busy": k.value
				}, [k.value && !j.value.length ? (n(), D("div", zn, " 正在加载候选账号… ")) : j.value.length ? d("", !0) : (n(), D("div", Bn, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (n(!0), D(m, null, o(j.value, (e) => (n(), D("label", {
					key: e.account.id,
					class: x(["tm-candidate-row", { "is-disabled": e.disabled }])
				}, [y("div", Vn, [y("input", {
					type: "checkbox",
					checked: re.value.has(e.account.id),
					disabled: e.disabled,
					onChange: (t) => de(e.account.id, e.account.email, !e.disabled)
				}, null, 40, Hn), y("div", Un, [y("div", Wn, [
					y("span", null, _(e.account.email), 1),
					y("span", Gn, "#" + _(e.account.id), 1),
					e.account.archived ? (n(), D("span", Kn, "已归档")) : d("", !0),
					e.has_access_token ? (n(), D("span", qn, "Token")) : d("", !0),
					e.has_password ? (n(), D("span", Jn, "密码")) : d("", !0),
					e.totp_enabled ? (n(), D("span", Yn, "2FA")) : d("", !0),
					e.email_status === "invalid" ? (n(), D("span", Xn, "邮箱失效")) : d("", !0)
				]), e.disabled || e.other_teams.length ? (n(), D("div", Zn, _(pe(e)), 1)) : d("", !0)])]), y("div", Qn, [e.category === "another_team" && e.other_teams.length ? (n(), D("span", $n, _(e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : d("", !0), y("span", { class: x(["tm-badge", `tm-badge--${me(e.category).tone}`]) }, _(me(e.category).label), 3)])], 2))), 128))], 8, Rn),
				W.value > 1 ? (n(), D("div", er, [
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: T.value <= 1 || k.value,
						onClick: r[8] ||= (e) => ge(T.value - 1)
					}, " 上一页 ", 8, tr),
					y("span", nr, _(T.value) + " / " + _(W.value), 1),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: T.value >= W.value || k.value,
						onClick: r[9] ||= (e) => ge(T.value + 1)
					}, " 下一页 ", 8, rr)
				])) : d("", !0)
			]),
			y("div", ir, [y("div", ar, [y("strong", or, "已选 " + _(M.value.length) + " 个候选账号", 1), y("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !M.value.length,
				onClick: K
			}, " 清空已选 ", 8, sr)]), y("div", cr, [y("button", {
				type: "button",
				class: "tm-btn",
				onClick: ve
			}, "取消"), y("button", {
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
	let t = Math.max(500, e.intervalMs ?? 3e3), n = g(!1), r, a = !1, o = !1, s = 0, c;
	function l() {
		r !== void 0 && (clearTimeout(r), r = void 0), n.value = !1;
	}
	function d() {
		return !o && e.visible() && !fr() && e.shouldPoll();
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
		fr() ? h() : _(!0);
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
}, wi = /* @__PURE__ */ t({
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
		], T = Object.entries(xe).map(([e, t]) => ({
			value: e,
			label: t
		})), A = Object.entries(Te).map(([e, t]) => ({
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
		}), M = g(""), N = g(null), P = g(!1), F = g(!1), I = g(""), L = g([]), R = g(0), z = g({}), B = g(u.joinRequestId || ""), oe = g(!!u.joinRequestId), G = g(/* @__PURE__ */ new Set()), K = g(/* @__PURE__ */ new Set()), q = g(/* @__PURE__ */ new Set()), { widths: se, total: J, resize: Y, resizeWithKeyboard: X } = ne({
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
		function pe(e, t) {
			let n = z.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let me = S(() => L.value.length > 0 && L.value.every((e) => G.value.has(e.id))), he = S(() => !me.value && L.value.some((e) => G.value.has(e.id))), ge = S(() => G.value.size ? K.value.size === 0 : L.value.some((e) => !$(e))), Q = S(() => {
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
		let De = S(() => {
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
		}), Oe = S(() => De.value.length > 0);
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
				let n = await u.api.continueInvitation(t.teamId, e.id);
				if (!t.current()) return;
				B.value = n.id, oe.value = !0, u.callbacks.notify(n.reused ? `已复用当前进行中的入组执行（${e.email_snapshot}）` : `已受理继续加入（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && f("refresh-team");
			} catch (e) {
				if (!t.current()) return;
				u.callbacks.notify(e instanceof Error ? e.message : "继续加入提交失败");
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
				let n = await u.api.retryInvitation(t.teamId, e.id);
				if (!t.current()) return;
				B.value = n.id, oe.value = !0, u.callbacks.notify(n.reused ? `已复用当前活跃执行（${e.email_snapshot}）` : $(e) ? `已受理重新发送邀请（${e.email_snapshot}），由对方自行接受` : `已创建重跑任务（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && f("refresh-team");
			} catch (n) {
				if (!t.current()) return;
				u.callbacks.notify(n instanceof Error ? n.message : $(e) ? "重试发送提交失败" : "重跑提交失败");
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
				let n = await u.api.continueInvitationsBulk(t.teamId, e);
				if (!t.current()) return;
				B.value = n.id, oe.value = !0, u.callbacks.notify(`批量继续加入已持久受理 ${n.counts.unique_count} 项，等待后台逐项处理`), we(), await ze({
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
			let e = [...G.value];
			if (!e.length || F.value) return;
			let t = Q.value, n = K.value.size === e.length, r = de();
			F.value = !0;
			try {
				let i = await u.api.retryInvitationsBulk(r.teamId, e);
				if (!r.current()) return;
				B.value = i.id, oe.value = !0, u.callbacks.notify(`${t}已持久受理 ${i.counts.unique_count} 项，${n ? "由对方自行接受邀请" : "等待后台逐项处理"}`), we(), await ze({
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
		return pr({
			visible: () => u.visible,
			shouldPoll: () => oe.value || L.value.some((e) => Se.has(e.latest_execution.status)),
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
			t !== j.join_request_id && (j.join_request_id = t, B.value = t, oe.value = !!t, j.page = 1, ze());
		}), i(() => u.teamId, () => {
			ue += 1, q.value = /* @__PURE__ */ new Set(), F.value = !1, j.page = 1, we(), B.value = u.joinRequestId || "", oe.value = !!B.value, L.value = [], R.value = 0, z.value = {}, ze();
		}, { immediate: !0 }), i(() => u.visible, (e) => {
			e ? ze() : (Z?.abort(), Z = null, le += 1, P.value = !1);
		}), ee(() => {
			ue += 1, clearTimeout(ce), Z?.abort();
		}), t({ refresh: () => ze() }), (t, i) => (n(), D("section", mr, [
			l(ie, { filtered: Oe.value }, {
				actions: r(() => [
					ge.value ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !G.value.size || F.value,
						onClick: i[2] ||= (e) => void He()
					}, _(F.value ? "处理中…" : "批量继续加入"), 9, vr)) : d("", !0),
					y("button", {
						type: "button",
						class: "tm-btn",
						disabled: !G.value.size || F.value,
						onClick: i[3] ||= (e) => void Ue()
					}, _(Q.value), 9, yr),
					y("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P.value,
						onClick: i[4] ||= (e) => void ze()
					}, _(P.value ? "刷新中…" : "刷新"), 9, br)
				]),
				default: r(() => [
					y("span", hr, [O(" 共 " + _(R.value.toLocaleString()) + " 条邀请记录 ", 1), G.value.size ? (n(), D("small", gr, "已选 " + _(G.value.size) + " 项", 1)) : d("", !0)]),
					y("div", _r, [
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
						items: De.value,
						onRemove: ke
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			G.value.size ? (n(), D("div", xr, [y("span", Sr, "已跨页选中 " + _(G.value.size) + " 条邀请记录", 1), y("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: we
			}, " 清空选择 ")])) : d("", !0),
			y("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "邀请与入组表格，可横向滚动",
				"aria-busy": P.value
			}, [y("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: h({ "--ui-table-width": `${E(J)}px` })
			}, [
				i[43] ||= y("caption", { class: "ui-sr-only" }, "工作区邀请记录与入组状态（严格六列）", -1),
				y("colgroup", null, [(n(!0), D(m, null, o(E(se), (e, t) => (n(), D("col", {
					key: t,
					style: h({ width: `${e}px` })
				}, null, 4))), 128))]),
				y("thead", null, [y("tr", null, [
					y("th", wr, [y("span", Tr, [y("input", {
						type: "checkbox",
						"aria-label": "全选当前页邀请记录",
						checked: me.value,
						indeterminate: he.value,
						disabled: !L.value.length,
						onChange: i[5] ||= (e) => ve(e.target.checked)
					}, null, 40, Er), i[28] ||= y("span", null, "目标账号", -1)]), l(V, {
						label: "目标账号",
						onStart: i[6] ||= (e) => E(Y)(0, e),
						onNudge: i[7] ||= (e) => E(X)(0, e)
					})]),
					y("th", Dr, [l(H, {
						label: "业务事实",
						active: !!(j.invitation_state || j.membership_state),
						summary: [j.invitation_state ? E(be)(j.invitation_state) : "", j.membership_state ? E(_e)(j.membership_state) : ""].filter(Boolean).join(" · "),
						open: e.visible && N.value === "business",
						"onUpdate:open": i[12] ||= (e) => N.value = e ? "business" : null
					}, {
						default: r(() => [y("div", Or, [
							y("label", kr, [i[30] ||= y("span", { class: "tm-field__label" }, "邀请状态", -1), y("select", {
								value: j.invitation_state,
								"aria-label": "筛选邀请状态",
								onChange: i[8] ||= (e) => Fe("invitation_state", e.target.value)
							}, [i[29] ||= y("option", { value: "" }, "全部邀请状态", -1), (n(), D(m, null, o(C, (e) => y("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _(pe("invitation_state", e.value) === null ? "" : ` (${pe("invitation_state", e.value)})`), 9, jr)), 64))], 40, Ar)]),
							y("label", Mr, [i[32] ||= y("span", { class: "tm-field__label" }, "成员状态", -1), y("select", {
								value: j.membership_state,
								"aria-label": "筛选成员状态",
								onChange: i[9] ||= (e) => Fe("membership_state", e.target.value)
							}, [i[31] ||= y("option", { value: "" }, "全部成员状态", -1), (n(), D(m, null, o(w, (e) => y("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _(pe("membership_state", e.value) === null ? "" : ` (${pe("membership_state", e.value)})`), 9, Pr)), 64))], 40, Nr)]),
							y("div", Fr, [y("button", {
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
						onStart: i[13] ||= (e) => E(Y)(1, e),
						onNudge: i[14] ||= (e) => E(X)(1, e)
					})]),
					y("th", Ir, [l(H, {
						label: "执行与阶段",
						active: !!(j.execution_status || j.stage),
						summary: [j.execution_status ? E(Ce)(j.execution_status) : "", j.stage ? E(Ee)(j.stage) : ""].filter(Boolean).join(" · "),
						open: e.visible && N.value === "execution",
						"onUpdate:open": i[19] ||= (e) => N.value = e ? "execution" : null
					}, {
						default: r(() => [y("div", Lr, [
							y("label", Rr, [i[34] ||= y("span", { class: "tm-field__label" }, "执行状态", -1), y("select", {
								value: j.execution_status,
								"aria-label": "筛选执行状态",
								onChange: i[15] ||= (e) => Ie("execution_status", e.target.value)
							}, [i[33] ||= y("option", { value: "" }, "全部执行状态", -1), (n(!0), D(m, null, o(E(T), (e) => (n(), D("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _(pe("execution_status", e.value) === null ? "" : ` (${pe("execution_status", e.value)})`), 9, Br))), 128))], 40, zr)]),
							y("label", Vr, [i[36] ||= y("span", { class: "tm-field__label" }, "当前阶段", -1), y("select", {
								value: j.stage,
								"aria-label": "筛选当前阶段",
								onChange: i[16] ||= (e) => Ie("stage", e.target.value)
							}, [i[35] ||= y("option", { value: "" }, "全部阶段", -1), (n(!0), D(m, null, o(E(A), (e) => (n(), D("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _(pe("stage", e.value) === null ? "" : ` (${pe("stage", e.value)})`), 9, Ur))), 128))], 40, Hr)]),
							y("div", Wr, [y("button", {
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
						onStart: i[20] ||= (e) => E(Y)(2, e),
						onNudge: i[21] ||= (e) => E(X)(2, e)
					})]),
					y("th", Gr, [i[37] ||= O(" 结果摘要 ", -1), l(V, {
						label: "结果摘要",
						onStart: i[22] ||= (e) => E(Y)(3, e),
						onNudge: i[23] ||= (e) => E(X)(3, e)
					})]),
					y("th", Kr, [i[38] ||= O(" 时间 ", -1), l(V, {
						label: "时间",
						onStart: i[24] ||= (e) => E(Y)(4, e),
						onNudge: i[25] ||= (e) => E(X)(4, e)
					})]),
					i[39] ||= y("th", { scope: "col" }, "操作", -1)
				])]),
				y("tbody", null, [(n(!0), D(m, null, o(L.value, (t) => (n(), D("tr", {
					key: t.id,
					class: x({ "is-selected": G.value.has(t.id) })
				}, [
					y("td", qr, [y("div", Jr, [y("input", {
						type: "checkbox",
						style: { "margin-top": "3px" },
						"aria-label": `选择邀请记录 ${t.email_snapshot}`,
						checked: G.value.has(t.id),
						onChange: (e) => ye(t, e.target.checked)
					}, null, 40, Yr), y("div", Xr, [y("div", Zr, [y("span", { title: t.email_snapshot || void 0 }, _(t.email_snapshot || t.account?.email || "未返回"), 9, Qr)]), y("div", $r, [t.account?.id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
					}, " #" + _(t.account?.id), 9, ei)) : (n(), D(m, { key: 1 }, [i[40] ||= y("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), i[41] ||= y("span", null, "非本系统管理", -1)], 64)), t.account?.archived ? (n(), D("span", ti, "已归档")) : d("", !0)])])])]),
					y("td", ni, [y("div", ri, [y("div", ii, [y("span", { class: x(["tm-badge", fe(E(je)(t).tone)]) }, _(E(je)(t).primary), 3)]), y("div", ai, _(E(je)(t).secondary), 1)])]),
					y("td", oi, [y("div", si, [y("div", ci, [y("span", { class: x(["tm-badge", fe(E(Me)(t).tone)]) }, [E(Se).has(t.latest_execution.status) ? (n(), D("span", li)) : d("", !0), O(" " + _(E(Me)(t).primary), 1)], 2)]), y("div", {
						class: "tm-cell-sub",
						title: E(Me)(t).secondary
					}, _(E(Me)(t).secondary), 9, ui)])]),
					y("td", di, [l(W, {
						label: E(Ne)(t).label,
						secondary: E(Ne)(t).secondary,
						tone: E(Ne)(t).tone,
						title: E(Ne)(t).detail || E(Ne)(t).label
					}, k({ _: 2 }, [E(Ne)(t).detail ? {
						name: "details",
						fn: r(() => [t.latest_execution.error_info?.code ? (n(), D("p", fi, [i[42] ||= O(" 原因码：", -1), y("span", pi, _(t.latest_execution.error_info?.code), 1)])) : d("", !0), y("p", null, _(E(Ne)(t).detail), 1)]),
						key: "0"
					} : void 0]), 1032, [
						"label",
						"secondary",
						"tone",
						"title"
					])]),
					y("td", mi, [y("div", hi, [y("div", gi, " 核验于：" + _(t.last_verified_at ? e.callbacks.formatDateTime(t.last_verified_at) : "—"), 1), y("div", _i, " 更新于：" + _(e.callbacks.formatDateTime(t.updated_at)), 1)])]),
					y("td", vi, [y("div", yi, [
						t.actions.continue.enabled && !E($)(t) ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--soft",
							disabled: q.value.has(t.id),
							onClick: (e) => void Be(t)
						}, " 继续加入 ", 8, bi)) : d("", !0),
						t.actions.retry.enabled ? (n(), D("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: q.value.has(t.id),
							onClick: (e) => void Ve(t)
						}, _(E($)(t) ? "重试发送" : "重跑"), 9, xi)) : d("", !0),
						t.actions.view_task.enabled && t.latest_execution.task_id ? (n(), D("button", {
							key: 2,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--ghost",
							onClick: (n) => e.callbacks.openTask(t.latest_execution.task_id, t.latest_execution.run_id)
						}, " 查看任务 ", 8, Si)) : d("", !0),
						(!t.actions.continue.enabled || E($)(t)) && !t.actions.retry.enabled && !(t.actions.view_task.enabled && t.latest_execution.task_id) ? (n(), D("span", Ci, " — ")) : d("", !0)
					])])
				], 2))), 128)), L.value.length ? d("", !0) : (n(), v(ae, {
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
					onRetry: i[26] ||= (e) => void ze()
				}, {
					default: r(() => [!P.value && !I.value && Oe.value ? (n(), D("button", {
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
}, Ki = { class: "tm-dialog__foot-right" }, qi = ["form", "disabled"], Ji = /* @__PURE__ */ t({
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
			y("div", Ei, [y("div", null, [y("h3", Di, _(u.value ? "退出工作区" : "调整成员角色"), 1), u.value ? (n(), D("p", Oi, "已选 " + _(e.members.length) + " 名成员，可退出 " + _(A.value) + " 名，无法退出 " + _(e.members.length - A.value) + " 名。", 1)) : (n(), D("p", ki, "将调整所选 " + _(e.members.length) + " 名成员的工作区角色。", 1))]), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": u.value ? "关闭退出工作区弹窗" : "关闭角色调整弹窗",
				onClick: R
			}, "×", 8, Ai)]),
			y("form", {
				id: p.value,
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: b(z, ["prevent"])
			}, [
				u.value ? (n(), D("div", Mi, [...r[1] ||= [y("div", { class: "tm-banner__copy" }, "确认后，所选账号将退出此工作区，并失去该工作区的访问权限。", -1)]])) : d("", !0),
				y("div", Ni, [(n(!0), D(m, null, o(k.value, (e) => (n(), D("div", {
					key: e.member.id,
					class: "tm-cell-stack"
				}, [y("span", Pi, _(e.member.email || e.member.remote_user_id || `成员 #${e.member.id}`) + " · " + _(E(Z)(e.member.role)), 1), u.value && e.reason ? (n(), D("span", Fi, _(e.reason), 1)) : d("", !0)]))), 128))]),
				u.value ? d("", !0) : (n(), D("label", Ii, [r[2] ||= y("span", { class: "tm-field__label" }, "目标角色", -1), a(y("select", {
					"onUpdate:modelValue": r[0] ||= (e) => h.value = e,
					name: "member-role-target",
					disabled: v.value,
					"aria-describedby": te.value ? "teamMemberRolesManagerHint" : void 0
				}, [(n(), D(m, null, o(w, (e) => y("option", {
					key: e,
					value: e,
					disabled: te.value && e !== "owner"
				}, _(E(Z)(e)), 9, Ri)), 64))], 8, Li), [[f, h.value]])])),
				!u.value && te.value ? (n(), D("p", zi, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : d("", !0),
				u.value && A.value !== e.members.length ? (n(), D("p", Bi, "请返回列表调整所选成员后再提交。")) : d("", !0),
				r[3] ||= y("p", { class: "tm-field__hint" }, "提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。", -1),
				C.value ? (n(), D("div", Vi, [y("div", Hi, _(C.value), 1)])) : d("", !0)
			], 40, ji),
			y("div", Ui, [u.value ? (n(), D("span", Wi, "所选 " + _(e.members.length) + " 名成员", 1)) : (n(), D("span", Gi, _(e.members.length) + " 名成员 → " + _(E(Z)(h.value)), 1)), y("div", Ki, [y("button", {
				type: "button",
				class: "tm-btn",
				onClick: R
			}, "取消"), y("button", {
				type: "submit",
				form: p.value,
				class: x(["tm-btn tm-btn--primary", { "tm-btn--danger": u.value }]),
				disabled: N.value
			}, _(v.value ? "提交中…" : u.value ? `确认让 ${e.members.length} 名成员退出` : `确认将 ${e.members.length} 名成员设为${E(Z)(h.value)}`), 11, qi)])])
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
}, ro = /* @__PURE__ */ t({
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
		}), A = g(""), N = g(null), P = g(!1), F = g(""), I = g([]), L = g(0), R = g({}), z = g(/* @__PURE__ */ new Set()), B = g([]), W = g(!1), oe = g("roles"), G = S(() => I.value.filter((e) => z.value.has(e.id))), K = S(() => I.value.filter(M)), q = S(() => K.value.length > 0 && K.value.every((e) => z.value.has(e.id))), se = S(() => !q.value && G.value.length > 0);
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
			J(), oe.value === "leave" ? (u.callbacks.notify(`已受理 ${B.value.length} 名成员的退出请求，可在任务中心查看逐项结果`), f("member-leave-accepted", e)) : (u.callbacks.notify(`已受理 ${B.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), f("role-change-accepted", e));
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
		let Se = S(() => {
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
				label: `角色：${Z(k.role)}`,
				removeLabel: "清除角色筛选"
			}), k.membership_state !== "joined") {
				let t = w.find((e) => e.value === k.membership_state)?.label ?? _e(k.membership_state);
				e.push({
					key: "membership_state",
					label: `成员状态：${t}`,
					removeLabel: "恢复默认仅查看已加入"
				});
			}
			return e;
		}), Ce = S(() => Se.value.length > 0);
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
			if (!u.visible || !u.teamId) return !1;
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
				let e = await u.api.listMembers(u.teamId, r, t.signal);
				return n === ye && (I.value = e.items, z.value = new Set(e.items.filter((e) => M(e) && z.value.has(e.id)).map((e) => e.id)), L.value = e.total, e.facets && Object.keys(e.facets).length > 0 && (R.value = e.facets), !0);
			} catch (r) {
				if (t.signal.aborted || n !== ye) return !1;
				let i = r instanceof Error ? r.message : "加载工作区成员失败";
				return e.silent || (F.value = i), !1;
			} finally {
				Q === t && (Q = null), n === ye && (P.value = !1);
			}
		}
		return i(A, (e) => {
			clearTimeout(ge);
			let t = e.trim();
			t !== k.q && (ge = setTimeout(() => {
				k.q = t, k.page = 1, W.value = !1, J(), $();
			}, 250));
		}), i(() => u.teamId, () => {
			k.page = 1, W.value = !1, B.value = [], J(), I.value = [], L.value = 0, R.value = {}, $();
		}, { immediate: !0 }), i(() => u.visible, (e) => {
			e ? $() : (Q?.abort(), Q = null, ye += 1, P.value = !1, W.value = !1);
		}), ee(() => {
			clearTimeout(ge), Q?.abort();
		}), t({ refresh: (e) => $(e) }), (t, i) => (n(), D("section", Yi, [
			l(ie, { filtered: Ce.value }, {
				actions: r(() => [
					y("button", {
						type: "button",
						class: "tm-btn",
						disabled: P.value || !G.value.length,
						onClick: i[2] ||= (e) => ce(G.value)
					}, " 批量调整角色 ", 8, Qi),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--danger",
						disabled: P.value || !G.value.length,
						onClick: i[3] ||= (e) => ue(G.value)
					}, " 批量退出工作区 ", 8, $i),
					y("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P.value,
						onClick: i[4] ||= (e) => void $()
					}, _(P.value ? "刷新中…" : "刷新"), 9, ea)
				]),
				default: r(() => [
					y("span", Xi, "共 " + _(L.value.toLocaleString()) + " 名成员", 1),
					y("div", Zi, [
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
								k.q = A.value.trim(), k.page = 1, $();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, A.value]]),
						A.value ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: ke
						}, " × ")) : d("", !0)
					]),
					l(U, {
						items: Se.value,
						onRemove: we
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			G.value.length ? (n(), D("div", ta, [y("span", na, "当前页已选 " + _(G.value.length) + " 名成员，翻页或筛选后清空", 1), y("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: J
			}, "清空选择")])) : d("", !0),
			y("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "成员表格，可横向滚动",
				"aria-busy": P.value
			}, [y("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: h({ "--ui-table-width": `${E(pe)}px` })
			}, [
				i[40] ||= y("caption", { class: "ui-sr-only" }, "工作区已同步成员列表", -1),
				y("colgroup", null, [(n(!0), D(m, null, o(E(fe), (e, t) => (n(), D("col", {
					key: t,
					style: h({ width: `${e}px` })
				}, null, 4))), 128))]),
				y("thead", null, [y("tr", null, [
					y("th", ia, [y("input", {
						type: "checkbox",
						"aria-label": "全选当前页可调整角色的成员",
						checked: q.value,
						indeterminate: se.value,
						disabled: P.value || !K.value.length,
						onChange: i[5] ||= (e) => Y(e.target.checked)
					}, null, 40, aa)]),
					y("th", oa, [i[31] ||= O(" 成员 ", -1), l(V, {
						label: "成员",
						onStart: i[6] ||= (e) => E(me)(1, e),
						onNudge: i[7] ||= (e) => E(he)(1, e)
					})]),
					y("th", sa, [l(H, {
						label: "本地账号",
						active: k.linked !== "all",
						summary: T.find((e) => e.value === k.linked)?.label,
						open: e.visible && N.value === "linked",
						"onUpdate:open": i[10] ||= (e) => N.value = e ? "linked" : null
					}, {
						default: r(() => [y("fieldset", ca, [i[32] ||= y("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (n(), D(m, null, o(T, (e) => y("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							y("input", {
								type: "radio",
								name: "member-linked",
								value: e.value,
								checked: k.linked === e.value,
								onChange: (t) => Ee(e.value)
							}, null, 40, la),
							y("span", null, _(e.label), 1),
							xe("linked", e.value) === null ? d("", !0) : (n(), D("small", ua, _(xe("linked", e.value)), 1))
						])), 64))]), y("div", da, [y("button", {
							type: "button",
							onClick: i[8] ||= (e) => Ee("all")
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
					y("th", fa, [l(H, {
						label: "角色",
						active: !!k.role,
						summary: k.role ? E(Z)(k.role) : "",
						open: e.visible && N.value === "role",
						"onUpdate:open": i[16] ||= (e) => N.value = e ? "role" : null
					}, {
						default: r(() => [y("fieldset", pa, [
							i[34] ||= y("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
							y("label", ma, [y("input", {
								type: "radio",
								name: "member-role",
								value: "",
								checked: !k.role,
								onChange: i[13] ||= (e) => De("")
							}, null, 40, ha), i[33] ||= y("span", null, "全部角色", -1)]),
							(n(), D(m, null, o(C, (e) => y("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								y("input", {
									type: "radio",
									name: "member-role",
									value: e.value,
									checked: k.role === e.value,
									onChange: (t) => De(e.value)
								}, null, 40, ga),
								y("span", null, _(e.label), 1),
								xe("role", e.value) === null ? d("", !0) : (n(), D("small", _a, _(xe("role", e.value)), 1))
							])), 64))
						]), y("div", va, [y("button", {
							type: "button",
							onClick: i[14] ||= (e) => De("")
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
					y("th", ya, [l(H, {
						label: "成员状态",
						active: k.membership_state !== "joined",
						summary: w.find((e) => e.value === k.membership_state)?.label,
						open: e.visible && N.value === "membership_state",
						"onUpdate:open": i[21] ||= (e) => N.value = e ? "membership_state" : null
					}, {
						default: r(() => [y("fieldset", ba, [i[35] ||= y("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (n(), D(m, null, o(w, (e) => y("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							y("input", {
								type: "radio",
								name: "member-state",
								value: e.value,
								checked: k.membership_state === e.value,
								onChange: (t) => Oe(e.value)
							}, null, 40, xa),
							y("span", null, _(e.label), 1),
							xe("membership_state", e.value) === null ? d("", !0) : (n(), D("small", Sa, _(xe("membership_state", e.value)), 1))
						])), 64))]), y("div", Ca, [y("button", {
							type: "button",
							onClick: i[19] ||= (e) => Oe("joined")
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
					y("th", wa, [i[36] ||= O(" 加入时间 ", -1), l(V, {
						label: "加入时间",
						onStart: i[24] ||= (e) => E(me)(5, e),
						onNudge: i[25] ||= (e) => E(he)(5, e)
					})]),
					y("th", Ta, [i[37] ||= O(" 最近任务 ", -1), l(V, {
						label: "最近任务",
						onStart: i[26] ||= (e) => E(me)(6, e),
						onNudge: i[27] ||= (e) => E(he)(6, e)
					})]),
					i[38] ||= y("th", { scope: "col" }, "操作", -1)
				])]),
				y("tbody", null, [(n(!0), D(m, null, o(I.value, (t) => (n(), D("tr", { key: t.id }, [
					y("td", Ea, [y("input", {
						type: "checkbox",
						"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
						checked: z.value.has(t.id),
						disabled: P.value || !E(M)(t),
						title: E(M)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
						onChange: (e) => X(t, e.target.checked)
					}, null, 40, Da)]),
					y("td", Oa, [y("div", ka, [y("div", Aa, [y("span", { title: t.email || void 0 }, _(t.email || "未返回"), 9, ja)]), y("div", Ma, _(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
					y("td", Na, [t.account ? (n(), D("div", Pa, [y("div", Fa, [y("button", {
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
					}, " #" + _(t.account.id), 9, Ia), t.account.archived ? (n(), D("span", La, "已归档")) : d("", !0)]), t.account.email && t.account.email !== t.email ? (n(), D("div", Ra, _(t.account.email), 1)) : d("", !0)])) : (n(), D("div", za, [...i[39] ||= [y("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), y("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
					y("td", Ba, [y("span", { class: x(["tm-badge", be(E(le)(t.role))]) }, _(E(Z)(t.role)), 3)]),
					y("td", Va, [y("div", Ha, [y("div", Ua, [y("span", { class: x(["tm-badge", be(E(ve)(t.membership_state))]) }, _(E(_e)(t.membership_state)), 3)]), y("div", Wa, _(t.last_verified_at ? `核验 ${e.callbacks.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
					y("td", Ga, [y("span", Ka, _(t.joined_at ? e.callbacks.formatDateTime(t.joined_at) : "未返回"), 1)]),
					y("td", qa, [t.latest_task?.task_id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openTask(t.latest_task.task_id, t.latest_task?.run_id)
					}, " 任务 #" + _(t.latest_task?.task_id), 9, Ja)) : (n(), D("span", Ya, "—"))]),
					y("td", Xa, [y("div", Za, [
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: P.value || !E(M)(t),
							title: E(M)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
							onClick: (e) => ce([t])
						}, " 调整角色 ", 8, Qa),
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--danger",
							disabled: P.value || !!E(j)(t, e.team?.manager_account.id),
							title: E(j)(t, e.team?.manager_account.id) || "使用此成员账号退出工作区",
							onClick: (e) => ue([t])
						}, " 退出工作区 ", 8, $a),
						t.account ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
						}, " 查看本地账号 ", 8, eo)) : d("", !0),
						t.latest_task?.task_id ? (n(), D("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => e.callbacks.openTask(t.latest_task.task_id, t.latest_task?.run_id)
						}, " 查看任务 ", 8, to)) : d("", !0),
						E(j)(t, e.team?.manager_account.id) ? (n(), D("span", no, _(E(j)(t, e.team?.manager_account.id)), 1)) : d("", !0)
					])])
				]))), 128)), I.value.length ? d("", !0) : (n(), v(ae, {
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
					onRetry: i[28] ||= (e) => void $()
				}, {
					default: r(() => [!P.value && !F.value && Ce.value ? (n(), D("button", {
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
			l(re, {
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
			l(Ji, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				members: B.value,
				open: W.value,
				visible: e.visible,
				action: oe.value,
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
}, us = /* @__PURE__ */ t({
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
		}), H = S(() => L.value?.join.reason_code ? J(L.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), U = S(() => {
			let e = L.value?.join;
			return !e || !e.enabled && e.reason_code !== "team_limit_required";
		}), re = S(() => {
			let e = L.value?.join;
			return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : J(e.reason_code) : "正在读取工作区操作状态";
		}), W = S(() => L.value?.invite_external), ie = S(() => {
			let e = W.value;
			return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : J(e.reason_code) : "正在读取外部邀请操作状态";
		}), ae = S(() => p.value || !I.value || I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? !0 : L.value ? !L.value.sync.enabled : !1), oe = S(() => I.value ? Ae(I.value) : null);
		function G() {
			let e = C.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function K(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || G();
		}
		async function q(e = {}) {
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
		async function se() {
			if (I.value && !ae.value) {
				p.value = !0;
				try {
					let e = await a.api.syncTeam(I.value.id);
					ye(e, "同步工作区"), a.callbacks.notify(e.reused ? "当前已有进行中的同步任务，正在追踪进度" : "已启动工作区同步任务"), await q({ silent: !0 });
				} catch (e) {
					a.callbacks.notify(e instanceof Error ? e.message : "同步任务提交失败");
				} finally {
					p.value = !1;
				}
			}
		}
		async function ce() {
			if (I.value && !b.value) {
				G(), b.value = !0;
				try {
					let e = await a.api.reverifyTeam(I.value.id);
					ye(e, "核验管理权限"), a.callbacks.notify("已提交管理权限重新核验任务"), e.task_id && await q({ silent: !0 });
				} catch (e) {
					a.callbacks.notify(e instanceof Error ? e.message : "重新核验权限提交失败");
				} finally {
					b.value = !1;
				}
			}
		}
		function ue() {
			I.value && (G(), a.callbacks.openTasksForTeam(I.value.id, Y(I.value)));
		}
		function Q() {
			I.value && (G(), c("open-edit", I.value));
		}
		function _e() {
			I.value && (G(), c("open-change-manager", I.value));
		}
		function ve() {
			q({ silent: !1 }), a.section === "members" ? te.value?.refresh() : T.value?.refresh();
		}
		function ye(e, t) {
			e.team_id === a.teamId && (k.value.some((t) => t.receipt.task_id === e.task_id && t.receipt.run_id === e.run_id) || (k.value = [...k.value, {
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
		return pr({
			visible: () => a.visible,
			shouldPoll: () => Ie(I.value) || j.value || M.value,
			onPoll: async () => {
				let e = a.teamId;
				if (M.value = !0, await Se(), a.teamId !== e) return;
				let t = await q({ silent: !0 }), n = !0;
				a.section === "members" && (n = !!await te.value?.refresh({ silent: !0 })), a.teamId === e && (M.value = !t || !n);
			},
			intervalMs: 3e3
		}), i(() => a.teamId, () => {
			l.value = null, P?.abort(), k.value = [], M.value = !1, f.value = "", q();
		}, { immediate: !0 }), s(() => {
			document.addEventListener("click", K);
		}), i(() => a.visible, (e) => {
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
		}), (t, r) => (n(), D("div", {
			ref_key: "rootRef",
			ref: C,
			class: "tm-root"
		}, [
			y("nav", io, [y("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: r[0] ||= (e) => c("back")
			}, " ← 返回工作区列表 "), y("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: u.value,
				onClick: ve
			}, _(u.value ? "刷新中…" : "刷新详情"), 9, ao)]),
			f.value && !I.value ? (n(), D("div", oo, [y("div", so, [r[14] ||= y("strong", null, "加载工作区详情失败：", -1), y("span", null, _(f.value), 1)]), y("div", co, [y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: r[1] ||= (e) => void q()
			}, "重试")])])) : d("", !0),
			I.value && I.value.last_sync_status === "failed" ? (n(), D("div", lo, [y("div", uo, [
				r[15] ||= y("strong", null, "最近一次同步失败：", -1),
				y("span", null, _(E(ge)(I.value)), 1),
				I.value.last_synced_at ? (n(), D("span", fo, " 以下展示历史成员快照（" + _(e.callbacks.formatDateTime(I.value.last_synced_at)) + "）。 ", 1)) : (n(), D("span", po, "暂无成功同步的成员快照。"))
			]), y("div", mo, [I.value.latest_sync_task?.task_id ? (n(), D("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${I.value.latest_sync_task.task_id}`,
				onClick: r[2] ||= (t) => e.callbacks.openTask(I.value.latest_sync_task.task_id, I.value.latest_sync_task.run_id)
			}, " 查看同步任务 #" + _(I.value.latest_sync_task.task_id), 9, ho)) : d("", !0), y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: ae.value,
				onClick: r[3] ||= (e) => void se()
			}, " 立即重新同步 ", 8, go)])])) : d("", !0),
			I.value && V.value ? (n(), D("div", _o, [y("div", vo, [r[16] ||= y("strong", null, "管理权限异常：", -1), y("span", null, _(H.value), 1)]), y("div", yo, [y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: b.value || (L.value ? !L.value.reverify.enabled : !1),
				onClick: r[4] ||= (e) => void ce()
			}, _(b.value ? "核验提交中…" : "重新核验权限"), 9, bo), y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: _e
			}, " 更换管理母号 ")])])) : d("", !0),
			I.value ? (n(), D("section", xo, [y("div", So, [y("div", Co, [y("div", {
				class: "tm-workspace-avatar tm-workspace-avatar--lg",
				style: h({ "--tm-hue": String(E(Pe)(I.value.workspace_id)) }),
				"aria-hidden": "true"
			}, _(E(Fe)(E(Y)(I.value))), 5), y("div", wo, [
				y("div", To, [
					y("h2", null, _(E(Y)(I.value)), 1),
					y("span", { class: x(["tm-badge", ne(E(me)(I.value.availability?.status))]) }, _(E(pe)(I.value.availability?.status)), 3),
					I.value.display_name && I.value.name && I.value.display_name !== I.value.name ? (n(), D("span", Eo, " 原名：" + _(I.value.name), 1)) : d("", !0),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--ghost tm-btn--sm",
						title: "编辑工作区备注别名与本地人数上限",
						onClick: Q
					}, " 编辑别名与上限 ")
				]),
				y("div", Do, [E(he)(I.value) ? (n(), D("span", Oo, _(E(he)(I.value)), 1)) : d("", !0), y("span", null, " 可用性核验：" + _(I.value.availability?.checked_at ? e.callbacks.formatDateTime(I.value.availability.checked_at) : "待核验"), 1)]),
				y("div", ko, [
					y("span", Ao, _(I.value.workspace_id), 1),
					r[18] ||= y("span", null, "·", -1),
					y("span", null, [r[17] ||= O(" 管理母号： ", -1), I.value.manager_account.id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn",
						onClick: r[5] ||= (t) => e.callbacks.openAccountDetail(I.value.manager_account.id)
					}, _(I.value.manager_account.email || `#${I.value.manager_account.id}`), 1)) : (n(), D("span", jo, _(I.value.manager_account.email || "—"), 1))]),
					y("span", { class: x(["tm-badge", ne(E(le)(I.value.role))]) }, _(E(Z)(I.value.role)), 3),
					I.value.manager_account.archived ? (n(), D("span", Mo, "已归档")) : d("", !0),
					r[19] ||= y("span", null, "·", -1),
					y("span", null, " 权限核验：" + _(R.value ? e.callbacks.formatDateTime(R.value) : "待核验"), 1)
				])
			])]), y("div", No, [
				y("button", {
					type: "button",
					class: "tm-btn tm-btn--primary",
					disabled: U.value,
					title: re.value,
					onClick: r[6] ||= (e) => c("open-join", I.value)
				}, " 加入账号 ", 8, Po),
				y("button", {
					type: "button",
					class: "tm-btn",
					disabled: !W.value?.enabled,
					title: ie.value,
					onClick: r[7] ||= (e) => c("open-external-invite", I.value)
				}, " 邀请外部账号 ", 8, Fo),
				y("button", {
					type: "button",
					class: "tm-btn",
					disabled: ae.value,
					title: "同步工作区成员、邀请与席位",
					onClick: r[8] ||= (e) => void se()
				}, _(p.value || I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? "同步中…" : "同步"), 9, Io),
				y("details", Lo, [r[20] ||= y("summary", { "aria-label": "工作区更多操作" }, "···", -1), y("div", Ro, [
					y("button", {
						type: "button",
						onClick: ue
					}, "查看相关任务"),
					y("button", {
						type: "button",
						onClick: Q
					}, "设置别名与人数上限"),
					y("button", {
						type: "button",
						onClick: _e
					}, "更换管理母号"),
					y("button", {
						type: "button",
						disabled: b.value || (L.value ? !L.value.reverify.enabled : !1),
						onClick: r[9] ||= (e) => void ce()
					}, _(b.value ? "权限核验提交中…" : "重新核验权限"), 9, zo)
				])])
			])]), y("div", Bo, [
				y("div", Vo, [
					r[21] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "已确认成员")], -1),
					y("div", { class: x(["tm-fact-tile__value", { "is-null": I.value.confirmed_member_count === null }]) }, _(E(ke)(I.value.confirmed_member_count, "待同步")), 3),
					r[22] ||= y("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
				]),
				y("div", Ho, [
					r[23] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "待接受邀请")], -1),
					y("div", { class: x(["tm-fact-tile__value", { "is-null": I.value.pending_invite_count === null }]) }, _(E(ke)(I.value.pending_invite_count, "待同步")), 3),
					r[24] ||= y("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
				]),
				y("div", Uo, [
					r[25] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "本系统处理中")], -1),
					y("div", Wo, _(E(ke)(I.value.processing_count, "—")), 1),
					r[26] ||= y("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
				]),
				y("div", Go, [
					r[27] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "同步状态")], -1),
					y("div", Ko, [y("span", { class: x(["tm-badge", ne(E(fe)(I.value.last_sync_status))]) }, [I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? (n(), D("span", qo)) : d("", !0), O(" " + _(E(de)(I.value.last_sync_status)), 1)], 2)]),
					y("div", Jo, _(I.value.last_synced_at ? e.callbacks.formatDateTime(I.value.last_synced_at) : "待同步"), 1)
				]),
				y("div", Yo, [
					y("div", Xo, [r[28] ||= y("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), oe.value ? (n(), D("span", {
						key: 0,
						class: x(["tm-badge", ne(oe.value.tone)])
					}, " 加入前核算容量 ", 2)) : d("", !0)]),
					y("div", Zo, [y("span", null, " 已占待预检 / 有效上限 " + _(E(ke)(E(X)(I.value), "未设置")), 1), r[29] ||= y("span", null, " 可用余量待预检 ", -1)]),
					y("div", Qo, [y("span", null, "已购 " + _(E(ke)(I.value.purchased_seats, "未返回", " 席")), 1), y("span", null, "本地上限 " + _(E(ke)(I.value.planned_member_limit, "未设置", " 人")), 1)])
				])
			])])) : u.value ? (n(), D("section", $o, [...r[30] ||= [y("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [y("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), y("strong", null, "正在加载工作区详情…")], -1)]])) : d("", !0),
			y("div", es, [y("div", ts, [y("button", {
				type: "button",
				role: "tab",
				class: x(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: r[10] ||= (e) => c("update:section", "members")
			}, [r[31] ||= y("span", null, "成员", -1), y("span", rs, _(I.value ? E(ke)(I.value.confirmed_member_count, "待同步") : "—"), 1)], 10, ns), y("button", {
				type: "button",
				role: "tab",
				class: x(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: r[11] ||= (e) => c("update:section", "invitations")
			}, [r[32] ||= y("span", null, "邀请", -1), y("span", as, [I.value ? (n(), D(m, { key: 0 }, [O(_((I.value.processing_count ?? 0) > 0 ? `${E(ke)(I.value.pending_invite_count, "待同步")} · 处理中 ${I.value.processing_count}` : E(ke)(I.value.pending_invite_count, "待同步")), 1)], 64)) : (n(), D(m, { key: 1 }, [O("—")], 64))])], 10, is)])]),
			k.value.length ? (n(), D("div", os, [y("div", ss, [(n(!0), D(m, null, o(k.value, (t) => (n(), D("div", {
				key: `${t.receipt.task_id}:${t.receipt.run_id}`,
				class: "tm-row-actions"
			}, [
				y("span", null, _(t.label), 1),
				y("span", { class: x(["tm-badge", ne(E(we)(t.status))]) }, _(E(Ce)(t.status)), 3),
				y("button", {
					type: "button",
					class: "tm-link-btn",
					onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
				}, " 查看任务 #" + _(t.receipt.task_id) + " 及逐项结果 ", 9, cs),
				t.progressError ? (n(), D("span", ls, "任务进度暂不可读取，" + _(t.progressError), 1)) : d("", !0)
			]))), 128))])])) : d("", !0),
			e.section === "members" ? (n(), v(ro, {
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
			])) : (n(), v(wi, {
				key: 7,
				ref_key: "invitationsTabRef",
				ref: T,
				api: e.api,
				"team-id": e.teamId,
				visible: e.visible && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: r[12] ||= (e) => void q({ silent: !0 }),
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
}, Ds = { class: "tm-field__hint" }, Os = { class: "tm-dialog__foot-right" }, ks = ["disabled"], As = ["disabled"], js = /* @__PURE__ */ t({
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
					p.value = e.message || J(e.code);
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
		}, [y("div", fs, [y("div", null, [
			r[3] ||= y("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			r[4] ||= y("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			y("p", ps, [e.team ? (n(), D(m, { key: 0 }, [
				r[2] ||= O(" 工作区：", -1),
				y("strong", ms, _(e.team.workspace_id), 1),
				O(" · 远端名称「" + _(e.team.name || "未返回") + "」 ", 1)
			], 64)) : d("", !0)])
		]), y("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: f.value,
			onClick: E
		}, " × ", 8, hs)]), y("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: b(T, ["prevent"])
		}, [
			y("div", gs, [y("div", _s, [
				y("span", null, [r[5] ||= O(" 当前远端已购席位：", -1), y("strong", null, _(x.value), 1)]),
				r[6] ||= y("span", null, "·", -1),
				r[7] ||= y("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			y("label", vs, [
				r[8] ||= y("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				a(y("input", {
					"onUpdate:modelValue": r[0] ||= (e) => l.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: f.value
				}, null, 8, ys), [[te, l.value]]),
				y("span", bs, " 留空将清除自定义别名，恢复展示远端工作区名称「" + _(e.team?.name || "未返回") + "」。 ", 1)
			]),
			y("label", xs, [
				r[9] ||= y("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				a(y("input", {
					"onUpdate:modelValue": r[1] ||= (e) => u.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: f.value
				}, null, 8, Ss), [[te, u.value]]),
				r[10] ||= y("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (n(), D("div", Cs, [...r[11] ||= [y("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : d("", !0),
			p.value ? (n(), D("div", ws, [y("div", Ts, _(p.value), 1)])) : d("", !0),
			y("div", Es, [y("span", Ds, [e.team ? (n(), D(m, { key: 0 }, [O("当前修订版本 v" + _(e.team.revision), 1)], 64)) : d("", !0)]), y("div", Os, [y("button", {
				type: "button",
				class: "tm-btn",
				disabled: f.value,
				onClick: E
			}, _(h.value ? "关闭并刷新" : "取消"), 9, ks), y("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: f.value || !e.team
			}, _(f.value ? "保存中…" : "保存修改"), 9, As)])])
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
}, Rs = { class: "tm-banner__copy" }, zs = { class: "tm-dialog__foot" }, Bs = { class: "tm-dialog__foot-right" }, Vs = ["disabled"], Hs = /* @__PURE__ */ t({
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
			y("div", Ns, [y("div", null, [
				r[1] ||= y("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				r[2] ||= y("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				y("p", Ps, [e.team ? (n(), D(m, { key: 0 }, [O("邀请加入「" + _(E(Y)(e.team)) + "」", 1)], 64)) : d("", !0)])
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
				y("label", Fs, [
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
					}, null, 8, Is), [[te, l.value]]),
					r[4] ||= y("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				f.value ? (n(), D("div", Ls, [y("div", Rs, _(f.value), 1)])) : d("", !0)
			], 32),
			y("div", zs, [r[6] ||= y("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), y("div", Bs, [y("button", {
				type: "button",
				class: "tm-btn",
				onClick: w
			}, "取消"), y("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: u.value || !e.team
			}, _(u.value ? "提交中…" : "发送邀请"), 9, Vs)])])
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
}, tl = ["disabled"], nl = { class: "tm-field__hint tm-tabular" }, rl = ["disabled"], il = { class: "tm-dialog__foot" }, al = { class: "tm-dialog__foot-right" }, ol = ["disabled"], sl = ["disabled"], cl = { class: "tm-field__hint" }, ll = { class: "tm-dialog__foot-right" }, ul = /* @__PURE__ */ t({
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
		let l = g("preview"), u = g([]), f = g(!1), p = g(""), v = g(""), C = g(null), w = g(null), T = g(!1), k = g(""), A = g(""), j = g(!1), M = g(""), N = g(!1), P = g(""), F = g(""), R = g(null), z = g(null), B = g(!1), ne = g(""), V = null, H = null, U = null, re = null, W = 0, ie = S(() => r.open && r.visible), ae = S(() => !r.initialTeam), oe = S(() => C.value?.id || v.value || r.target?.targetTeamId || ""), G = S(() => w.value?.counts.eligible_count ?? 0), K = S(() => N.value || j.value || T.value || !C.value || !w.value ? !1 : w.value.capacity.can_submit && G.value > 0), q = S(() => {
			let e = w.value?.capacity;
			return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
		}), se = S(() => {
			let e = w.value?.capacity;
			if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
			let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
			return Math.min(Math.max(0, 100 - q.value), Math.max(0, t));
		}), Y = S(() => {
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
		function pe() {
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
		async function me(e) {
			let t = pe();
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
		async function he(e) {
			if (!e) return;
			v.value = e;
			let t = u.value.find((t) => t.id === e);
			if (t) {
				C.value = t, await me(e);
				return;
			}
			V && V.abort();
			let n = new AbortController();
			V = n, f.value = !0, p.value = "";
			try {
				let t = await r.api.detail(e, n.signal);
				if (n.signal.aborted || !ie.value) return;
				C.value = t.team, await me(t.team.id);
			} catch (e) {
				if (ue(e) || n.signal.aborted) return;
				p.value = e instanceof I || e instanceof Error ? e.message : "获取目标 Team 信息失败";
			} finally {
				V === n && (V = null, f.value = !1);
			}
		}
		async function ge() {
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
				u.value = t.items, t.items.length === 1 && (v.value = t.items[0].id, C.value = t.items[0], await me(t.items[0].id));
			} catch (t) {
				if (ue(t) || e.signal.aborted) return;
				p.value = t instanceof I || t instanceof Error ? t.message : "加载可选 Team 列表失败";
			} finally {
				V === e && (V = null, f.value = !1);
			}
		}
		async function Q() {
			fe(), ie.value && r.target && (r.initialTeam ? (C.value = r.initialTeam, v.value = r.initialTeam.id, await me(r.initialTeam.id)) : r.target.targetTeamId ? await he(r.target.targetTeamId) : await ge());
		}
		function _e(e) {
			if (j.value || N.value) return;
			let t = e.target.value;
			w.value = null, k.value = "", P.value = "", F.value = "", t ? he(t) : (v.value = "", C.value = null);
		}
		async function ve() {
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
				a >= 0 && u.value.splice(a, 1, e.team), s("teamUpdated", e.team), s("notify", "本地计划人数上限已更新，正在重新核算席位"), await me(n);
			} catch (e) {
				if (ue(e) || !c()) return;
				M.value = e instanceof I || e instanceof Error ? e.message : "设置本地计划人数上限失败";
			} finally {
				re === o && (re = null, j.value = !1);
			}
		}
		async function ye() {
			if (!K.value || !C.value || !w.value) return;
			let e = pe();
			if (!e) return;
			let t = C.value.id, n = W;
			N.value = !0, P.value = "", F.value = "";
			try {
				let i = await r.api.submitJoin(t, e);
				if (s("submitted", i, t), n !== W) return;
				R.value = i, l.value = "receipt", s("notify", "批量加入请求已持久受理，逐项结果见回执。实际入组结果可在邀请列表或任务中心追踪。"), await be(1);
			} catch (e) {
				if (n !== W) return;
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
				n === W && (N.value = !1);
			}
		}
		async function be(e) {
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
			N.value || j.value || (de(), s("close"));
		}
		function Ee(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Te();
		}
		return i(() => [
			r.open,
			r.initialTeam?.id,
			r.target
		], () => {
			r.open ? (fe(), r.visible && Q()) : (W++, de(), N.value = !1);
		}, { immediate: !0 }), i(() => r.visible, (e) => {
			e ? r.open && (l.value === "receipt" && R.value || (C.value ? w.value || me(C.value.id) : Q())) : de();
		}), ee(() => {
			W++, de();
		}), (t, r) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": N.value || j.value || T.value || B.value,
			onCancel: b(Te, ["prevent"]),
			onClick: Ee
		}, [
			y("div", Ws, [y("div", null, [
				y("p", Gs, _(l.value === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				y("h3", Ks, [O(_(l.value === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), l.value === "receipt" && R.value ? (n(), D(m, { key: 0 }, [y("span", qs, "#" + _(R.value.id), 1), y("span", {
					class: x(["tm-badge", `tm-badge--${E(we)(R.value.status)}`]),
					role: "status"
				}, _(Se(R.value.status)), 3)], 64)) : d("", !0)]),
				y("p", Js, [C.value ? (n(), D(m, { key: 0 }, [
					r[7] ||= O(" 目标工作区：", -1),
					y("strong", null, _(C.value.display_name || C.value.name || C.value.workspace_id), 1),
					r[8] ||= O(" （", -1),
					y("span", Ys, _(C.value.workspace_id), 1),
					r[9] ||= O("） ", -1)
				], 64)) : (n(), D(m, { key: 1 }, [O(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: N.value || j.value,
				onClick: Te
			}, " × ", 8, Xs)]),
			l.value === "preview" ? (n(), D("div", Zs, [
				ae.value ? (n(), D("div", Qs, [
					r[10] ||= y("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
					y("select", {
						value: v.value,
						disabled: f.value || N.value || j.value,
						"aria-label": "选择目标 Team",
						onChange: _e
					}, [y("option", ec, _(f.value ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (n(!0), D(m, null, o(u.value, (e) => (n(), D("option", {
						key: e.id,
						value: e.id
					}, _(e.display_name || e.name || e.workspace_id) + "（" + _(e.workspace_id) + " · 成员 " + _(E(ke)(e.confirmed_member_count, "待同步")) + "） ", 9, tc))), 128))], 40, $s),
					p.value ? (n(), D("div", nc, [y("div", rc, _(p.value), 1), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: r[0] ||= (t) => e.target?.targetTeamId ? he(e.target.targetTeamId) : ge()
					}, " 重试 ")])) : d("", !0)
				])) : d("", !0),
				T.value ? (n(), D("div", ic, [...r[11] ||= [y("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : d("", !0),
				k.value ? (n(), D("div", ac, [y("div", oc, _(k.value), 1), oe.value ? (n(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: r[1] ||= (e) => me(oe.value)
				}, " 重新核算 ")) : d("", !0)])) : d("", !0),
				w.value ? (n(), D(m, { key: 3 }, [
					y("section", sc, [y("div", cc, [y("span", lc, " 本次选定名单拆解（去重共 " + _(w.value.counts.unique_count) + " 个） ", 1), y("span", uc, " 最近同步：" + _(w.value.team_last_synced_at ? e.formatDateTime(w.value.team_last_synced_at) : "尚未同步"), 1)]), y("div", dc, [
						y("div", fc, [r[12] ||= y("span", null, "新加入目标", -1), y("strong", null, _(w.value.counts.new_count), 1)]),
						y("div", pc, [r[13] ||= y("span", null, "已有邀请直接续接", -1), y("strong", null, _(w.value.counts.resume_invite_count), 1)]),
						y("div", mc, [r[14] ||= y("span", null, "已是成员跳过", -1), y("strong", null, _(w.value.counts.already_member_count), 1)]),
						y("div", hc, [r[15] ||= y("span", null, "同 Team 执行可复用", -1), y("strong", null, _(w.value.counts.same_team_active_count), 1)]),
						y("div", gc, [r[16] ||= y("span", null, "已属其他Team跳过", -1), y("strong", null, _(w.value.counts.another_team_count), 1)]),
						y("div", _c, [r[17] ||= y("span", null, "缺认证材料跳过", -1), y("strong", null, _(w.value.counts.missing_auth_count), 1)]),
						y("div", vc, [r[18] ||= y("span", null, "账号不可用或身份变化", -1), y("strong", null, _(w.value.counts.unavailable_count), 1)])
					])]),
					y("section", { class: x(["tm-seat-meter", ce.value]) }, [
						y("div", yc, [r[19] ||= y("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), y("span", bc, " 依据：" + _(E(Oe)(w.value.capacity.basis)), 1)]),
						y("div", xc, [y("div", {
							class: "tm-seat-meter__fill",
							style: h({ width: `${q.value}%` })
						}, null, 4), y("div", {
							class: "tm-seat-meter__fill--added",
							style: h({ width: `${se.value}%` })
						}, null, 4)]),
						y("div", Sc, [y("span", null, [
							r[20] ||= O(" 已购席位：", -1),
							y("strong", null, _(E(ke)(w.value.capacity.purchased_seats, "未返回", " 席")), 1),
							r[21] ||= O(" · 本地计划上限：", -1),
							y("strong", null, _(w.value.capacity.planned_member_limit !== null && w.value.capacity.planned_member_limit !== void 0 ? `${w.value.capacity.planned_member_limit} 人` : "未设置"), 1)
						]), y("span", null, [
							r[22] ||= O(" 当前占用：", -1),
							y("strong", null, _(E(ke)(w.value.capacity.occupied_count, "待同步", " 席")), 1),
							r[23] ||= O(" · 本次新增占席：", -1),
							y("strong", null, _(E(ke)(w.value.capacity.additional_required, "待同步", " 席")), 1),
							r[24] ||= O(" · 提交后剩余：", -1),
							y("strong", null, _(E(ke)(Y.value, "待同步", " 席")), 1)
						])])
					], 2),
					w.value.capacity.blocking_reason_code === "team_limit_required" ? (n(), D("div", Cc, [
						r[25] ||= y("div", { class: "tm-banner__copy" }, [y("strong", null, "需先设置本地计划人数上限："), y("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
						y("div", wc, [a(y("input", {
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
						}, null, 8, Tc), [[te, A.value]]), y("button", {
							type: "button",
							class: "tm-btn tm-btn--primary tm-btn--sm",
							disabled: j.value,
							onClick: ve
						}, _(j.value ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, Ec)]),
						M.value ? (n(), D("span", Dc, _(M.value), 1)) : d("", !0)
					])) : !w.value.capacity.can_submit && w.value.capacity.blocking_reason_code ? (n(), D("div", Oc, [y("div", kc, _(E(J)(w.value.capacity.blocking_reason_code)), 1)])) : d("", !0),
					X.value ? (n(), D("div", Ac, [...r[26] ||= [y("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : d("", !0),
					w.value.requires_sync ? (n(), D("div", jc, [...r[27] ||= [y("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : d("", !0)
				], 64)) : d("", !0),
				F.value ? (n(), D("div", Mc, [y("div", Nc, _(F.value), 1)])) : d("", !0),
				P.value ? (n(), D("div", Pc, [y("div", Fc, _(P.value), 1)])) : d("", !0)
			])) : R.value ? (n(), D("div", Ic, [
				y("div", Lc, [
					y("div", Rc, [r[28] ||= y("span", null, "待处理", -1), y("strong", null, _(R.value.counts.pending_count), 1)]),
					y("div", zc, [r[29] ||= y("span", null, "已受理（含复用）", -1), y("strong", null, _(R.value.counts.accepted_count), 1)]),
					y("div", Bc, [r[30] ||= y("span", null, "复用进行中", -1), y("strong", null, _(R.value.counts.reused_count), 1)]),
					y("div", Vc, [r[31] ||= y("span", null, "跳过", -1), y("strong", null, _(R.value.counts.skipped_count), 1)]),
					y("div", Hc, [r[32] ||= y("span", null, "受理失败", -1), y("strong", null, _(R.value.counts.failed_count), 1)])
				]),
				y("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: B.value,
					onClick: r[3] ||= (e) => be(Z.value)
				}, _(B.value ? "正在刷新回执…" : "刷新回执"), 9, Uc),
				ne.value ? (n(), D("div", Wc, [y("div", Gc, _(ne.value), 1)])) : d("", !0),
				y("div", {
					class: "tm-candidate-list",
					style: { "max-height": "280px" },
					"aria-busy": B.value
				}, [z.value?.items.length ? d("", !0) : (n(), D("div", qc, " 当前页暂无明细条目。 ")), (n(!0), D(m, null, o(z.value?.items ?? [], (e) => (n(), D("div", {
					key: e.ordinal,
					class: "tm-candidate-row"
				}, [y("div", Jc, [y("div", Yc, [r[33] ||= y("span", null, "目标账号", -1), y("span", Xc, _(e.account_id ? `#${e.account_id}` : `目标 ${e.ordinal + 1}`), 1)]), y("div", Zc, _(e.message || (e.reason_code ? E(J)(e.reason_code) : "等待后台处理")), 1)]), y("div", Qc, [y("span", { class: x(["tm-badge", `tm-badge--${xe(e.acceptance_status).tone}`]) }, _(xe(e.acceptance_status).label), 3), e.task_id ? (n(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: (t) => s("openTask", e.task_id, e.run_id)
				}, " 查看任务 ", 8, $c)) : d("", !0)])]))), 128))], 8, Kc),
				le.value > 1 ? (n(), D("div", el, [
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Z.value <= 1 || B.value,
						onClick: r[4] ||= (e) => be(Z.value - 1)
					}, " 上一页 ", 8, tl),
					y("span", nl, " 第 " + _(Z.value) + " / " + _(le.value) + " 页（共 " + _(z.value?.total ?? R.value.counts.unique_count) + " 条） ", 1),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Z.value >= le.value || B.value,
						onClick: r[5] ||= (e) => be(Z.value + 1)
					}, " 下一页 ", 8, rl)
				])) : d("", !0)
			])) : d("", !0),
			y("div", il, [l.value === "preview" ? (n(), D(m, { key: 0 }, [r[34] ||= y("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), y("div", al, [y("button", {
				type: "button",
				class: "tm-btn",
				disabled: N.value || j.value,
				onClick: Te
			}, " 取消 ", 8, ol), y("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !K.value,
				onClick: ye
			}, _(N.value ? "正在受理…" : "确认发起加入"), 9, sl)])], 64)) : (n(), D(m, { key: 1 }, [y("span", cl, " 共请求 " + _(R.value?.counts.requested_count ?? 0) + " 个目标账号 ", 1), y("div", ll, [oe.value ? (n(), D("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: r[6] ||= (e) => s("openTeamDetail", oe.value)
			}, " 进入 Team 邀请列表追踪 ")) : d("", !0), y("button", {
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
}, yl = { class: "tm-dialog__foot-right" }, bl = ["disabled"], xl = ["disabled"], Sl = /* @__PURE__ */ t({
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
		let r = e, a = t, o = g(), s = S(() => r.open && r.visible);
		L(o, () => s.value, () => r.visible);
		let c = g(!1), l = g(""), u = g(!1), f = 0, p = null;
		function m() {
			f += 1, p?.abort(), p = null, c.value = !1, l.value = "", u.value = !1;
		}
		i([
			() => r.open,
			() => r.team?.id,
			() => r.visible
		], m, { flush: "sync" }), ee(m);
		function h() {
			c.value || (m(), a("close"));
		}
		async function v() {
			let e = r.team;
			if (!s.value || !e || c.value || u.value) return;
			let t = f, n = new AbortController();
			p = n, c.value = !0, l.value = "";
			let i = () => f === t && s.value && r.team?.id === e.id && !n.signal.aborted;
			try {
				if (await r.api.deleteTeam(e.id, { expected_revision: e.revision }, n.signal), !i()) return;
				a("deleted", e.id), a("close");
			} catch (e) {
				if (!i()) return;
				l.value = e instanceof Error ? e.message : "删除工作区失败，请重试", e && typeof e == "object" && "code" in e && e.code === "revision_conflict" && (u.value = !0, a("conflict"));
			} finally {
				i() && (c.value = !1), p === n && (p = null);
			}
		}
		function x(e) {
			let t = o.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(!n.width && !n.height || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && h();
		}
		return (t, r) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: o,
			class: "tm-dialog",
			"aria-labelledby": "teamDeleteTitle",
			"aria-describedby": "teamDeleteScope",
			"aria-busy": c.value,
			onCancel: b(h, ["prevent"]),
			onClick: x
		}, [y("div", fl, [r[0] ||= y("div", null, [y("h3", {
			id: "teamDeleteTitle",
			class: "tm-dialog__title"
		}, "删除工作区"), y("p", { class: "tm-dialog__desc" }, "确认移除工作区的本地管理记录。")], -1), y("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭删除工作区弹窗",
			disabled: c.value,
			onClick: h
		}, "×", 8, pl)]), y("form", {
			class: "tm-dialog__body",
			onSubmit: b(v, ["prevent"])
		}, [
			e.team ? (n(), D("div", ml, [y("strong", null, _(E(Y)(e.team)), 1), y("span", hl, _(e.team.workspace_id), 1)])) : d("", !0),
			r[2] ||= y("div", { class: "tm-banner tm-banner--warning" }, [y("div", {
				id: "teamDeleteScope",
				class: "tm-banner__copy"
			}, "将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。")], -1),
			l.value ? (n(), D("div", gl, [y("div", _l, _(l.value), 1)])) : d("", !0),
			y("div", vl, [r[1] ||= y("span", { class: "tm-field__hint" }, "已有任务历史保留", -1), y("div", yl, [y("button", {
				type: "button",
				class: "tm-btn",
				disabled: c.value,
				onClick: h
			}, _(u.value ? "关闭并刷新" : "取消"), 9, bl), y("button", {
				type: "submit",
				class: "tm-btn tm-btn--danger",
				disabled: c.value || !e.team || u.value
			}, _(c.value ? "删除中…" : "确认删除"), 9, xl)])])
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
}, ju = { class: "tm-cell-sub tm-tabular" }, Mu = { "data-label": "操作" }, Nu = { class: "tm-row-actions" }, Pu = ["onClick"], Fu = ["onClick"], Iu = ["disabled", "onClick"], Lu = ["data-team-more"], Ru = ["onClick"], zu = ["onClick"], Bu = ["onClick"], Vu = ["onClick"], Hu = /* @__PURE__ */ t({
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
	setup(t, { expose: u, emit: f }) {
		let C = t, w = f, T = [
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
		], A = c({
			page: 1,
			page_size: 20,
			q: "",
			role: "",
			last_sync_status: ""
		}), j = g(""), M = g(null), N = g(!1), P = g(!1), F = g(""), I = g([]), L = g(0), R = g({}), z = g(/* @__PURE__ */ new Set()), B = g(/* @__PURE__ */ new Set()), W = g(null), se = g(null), J = g(null), X = null, { widths: ce, total: ue, resize: Q, resizeWithKeyboard: _e } = ne({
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
		let Ce = S(() => I.value.length > 0 && I.value.every((e) => z.value.has(e.id))), we = S(() => !Ce.value && I.value.some((e) => z.value.has(e.id)));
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
		let Oe = S(() => {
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
		}), je = S(() => Oe.value.length > 0);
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
			if (!C.visible) return;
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
				let e = await C.api.list(r, t.signal);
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
				let t = await C.api.syncTeam(e.id);
				C.callbacks.notify(t.reused ? `工作区「${Y(e)}」已有进行中的同步任务` : `已启动工作区「${Y(e)}」同步`), await Ue({
					silent: !0,
					includeFacets: 0
				});
			} catch (e) {
				C.callbacks.notify(e instanceof Error ? e.message : "同步工作区提交失败");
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
					let t = await C.api.syncTeamsBulk(e);
					C.callbacks.notify(`批量同步已受理：排队 ${t.accepted_count - t.reused_count}，复用 ${t.reused_count}，跳过 ${t.skipped_count}`), De(), await Ue({
						silent: !0,
						includeFacets: 0
					});
				} catch (e) {
					C.callbacks.notify(e instanceof Error ? e.message : "批量同步提交失败");
				} finally {
					P.value = !1;
				}
			}
		}
		function Ke(e) {
			Ve(), C.callbacks.openTasksForTeam(e.id, Y(e));
		}
		function qe(e) {
			Ve(), w("open-edit", e);
		}
		function Je(e) {
			Ve(), w("open-change-manager", e);
		}
		function Ye(e) {
			X = J.value?.querySelector(`[data-team-more="${e.id}"]`) ?? null, Ve(), se.value = { ...e };
		}
		function Xe() {
			se.value = null, e(() => {
				C.visible && (X?.isConnected ? X : J.value?.querySelector(".ui-table-scroll"))?.focus(), X = null;
			});
		}
		async function Ze(e) {
			let t = se.value ? Y(se.value) : e;
			z.value = new Set([...z.value].filter((t) => t !== e)), I.value = I.value.filter((t) => t.id !== e), L.value = Math.max(0, L.value - 1), C.callbacks.notify(`已删除工作区「${t}」的本地管理记录`), await Ue();
			let n = Math.max(1, Math.ceil(L.value / A.page_size));
			A.page > n && (A.page = n, await Ue());
		}
		return pr({
			visible: () => C.visible,
			shouldPoll: () => I.value.some(Ie),
			onPoll: () => Ue({
				silent: !0,
				includeFacets: 0
			}),
			intervalMs: 3e3
		}), i(j, (e) => {
			clearTimeout(ve);
			let t = e.trim();
			t !== A.q && (ve = setTimeout(() => {
				A.q = t, A.page = 1, Ue();
			}, 250));
		}), s(() => {
			window.addEventListener("scroll", He, !0), window.addEventListener("resize", Ve), Ue();
		}), i(() => C.visible, (e) => {
			e ? Ue() : (Ve(), se.value = null, ye?.abort(), ye = null, be += 1, N.value = !1);
		}), ee(() => {
			clearTimeout(ve), ye?.abort(), window.removeEventListener("scroll", He, !0), window.removeEventListener("resize", Ve);
		}), u({ refresh: (e) => Ue({
			silent: e?.silent,
			includeFacets: +!e?.silent
		}) }), (e, i) => (n(), D("div", {
			ref_key: "listRootRef",
			ref: J,
			class: "tm-root"
		}, [y("section", Cl, [
			l(ie, { filtered: je.value }, {
				actions: r(() => [
					y("button", {
						type: "button",
						class: "tm-btn",
						disabled: !z.value.size || P.value,
						onClick: i[2] ||= (e) => void Ge()
					}, _(P.value ? "同步提交中…" : "同步选中"), 9, Dl),
					y("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: N.value,
						onClick: i[3] ||= (e) => void Ue()
					}, _(N.value ? "刷新中…" : "刷新"), 9, Ol),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: i[4] ||= (e) => w("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: r(() => [
					y("span", wl, [O(" 共 " + _(L.value.toLocaleString()) + " 个工作区 ", 1), z.value.size ? (n(), D("small", Tl, "已选 " + _(z.value.size) + " 项", 1)) : d("", !0)]),
					y("div", El, [
						i[33] ||= y("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [y("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), y("path", { d: "m10.5 10.5 3 3" })], -1),
						a(y("input", {
							"onUpdate:modelValue": i[0] ||= (e) => j.value = e,
							type: "search",
							"aria-label": "搜索工作区",
							placeholder: "搜索名称 / workspace_id / 母号邮箱",
							onKeydown: i[1] ||= p(b((e) => {
								A.q = j.value.trim(), A.page = 1, Ue();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, j.value]]),
						j.value ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Ne
						}, " × ")) : d("", !0)
					]),
					l(U, {
						items: Oe.value,
						onRemove: $
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			z.value.size ? (n(), D("div", kl, [y("span", Al, "已跨页选中 " + _(z.value.size) + " 个工作区", 1), y("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: De
			}, " 清空选择 ")])) : d("", !0),
			y("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "Team 工作区表格，可横向滚动",
				"aria-busy": N.value,
				onScroll: Ve
			}, [y("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: h({ "--ui-table-width": `${E(ue)}px` })
			}, [
				i[44] ||= y("caption", { class: "ui-sr-only" }, "已绑定的 ChatGPT Team 工作区列表", -1),
				y("colgroup", null, [(n(!0), D(m, null, o(E(ce), (e, t) => (n(), D("col", {
					key: t,
					style: h({ width: `${e}px` })
				}, null, 4))), 128))]),
				y("thead", null, [y("tr", null, [
					y("th", Ml, [y("input", {
						type: "checkbox",
						"aria-label": "全选当前页工作区",
						checked: Ce.value,
						indeterminate: we.value,
						disabled: !I.value.length,
						onChange: i[5] ||= (e) => Te(e.target.checked)
					}, null, 40, Nl)]),
					y("th", Pl, [i[34] ||= O(" 工作区 ", -1), l(V, {
						label: "工作区",
						onStart: i[6] ||= (e) => E(Q)(1, e),
						onNudge: i[7] ||= (e) => E(_e)(1, e)
					})]),
					y("th", Fl, [l(H, {
						label: "管理母号",
						active: !!A.role,
						summary: A.role ? E(Z)(A.role) : "",
						open: t.visible && M.value === "role",
						"onUpdate:open": i[11] ||= (e) => M.value = e ? "role" : null
					}, {
						default: r(() => [y("fieldset", Il, [
							i[36] ||= y("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
							y("label", Ll, [y("input", {
								type: "radio",
								name: "team-role",
								value: "",
								checked: !A.role,
								onChange: i[8] ||= (e) => Le("")
							}, null, 40, Rl), i[35] ||= y("span", null, "全部角色", -1)]),
							(n(), D(m, null, o(T, (e) => y("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								y("input", {
									type: "radio",
									name: "team-role",
									value: e.value,
									checked: A.role === e.value,
									onChange: (t) => Le(e.value)
								}, null, 40, zl),
								y("span", null, _(e.label), 1),
								Se("role", e.value) === null ? d("", !0) : (n(), D("small", Bl, _(Se("role", e.value)), 1))
							])), 64))
						]), y("div", Vl, [y("button", {
							type: "button",
							onClick: i[9] ||= (e) => Le("")
						}, "清除"), y("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[10] ||= (e) => M.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "管理母号",
						onStart: i[12] ||= (e) => E(Q)(2, e),
						onNudge: i[13] ||= (e) => E(_e)(2, e)
					})]),
					y("th", Hl, [i[37] ||= O(" 已确认 ", -1), l(V, {
						label: "已确认成员",
						onStart: i[14] ||= (e) => E(Q)(3, e),
						onNudge: i[15] ||= (e) => E(_e)(3, e)
					})]),
					y("th", Ul, [i[38] ||= O(" 待接受 ", -1), l(V, {
						label: "待接受邀请",
						onStart: i[16] ||= (e) => E(Q)(4, e),
						onNudge: i[17] ||= (e) => E(_e)(4, e)
					})]),
					y("th", Wl, [i[39] ||= O(" 处理中 ", -1), l(V, {
						label: "处理中",
						onStart: i[18] ||= (e) => E(Q)(5, e),
						onNudge: i[19] ||= (e) => E(_e)(5, e)
					})]),
					y("th", Gl, [i[40] ||= O(" 席位 / 上限 ", -1), l(V, {
						label: "席位 / 上限",
						onStart: i[20] ||= (e) => E(Q)(6, e),
						onNudge: i[21] ||= (e) => E(_e)(6, e)
					})]),
					y("th", Kl, [l(H, {
						label: "最近同步",
						active: !!A.last_sync_status,
						summary: A.last_sync_status ? E(de)(A.last_sync_status) : "",
						open: t.visible && M.value === "last_sync_status",
						"onUpdate:open": i[25] ||= (e) => M.value = e ? "last_sync_status" : null
					}, {
						default: r(() => [y("fieldset", ql, [
							i[42] ||= y("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
							y("label", Jl, [y("input", {
								type: "radio",
								name: "team-sync",
								value: "",
								checked: !A.last_sync_status,
								onChange: i[22] ||= (e) => Re("")
							}, null, 40, Yl), i[41] ||= y("span", null, "全部同步状态", -1)]),
							(n(), D(m, null, o(k, (e) => y("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								y("input", {
									type: "radio",
									name: "team-sync",
									value: e.value,
									checked: A.last_sync_status === e.value,
									onChange: (t) => Re(e.value)
								}, null, 40, Xl),
								y("span", null, _(e.label), 1),
								Se("last_sync_status", e.value) === null ? d("", !0) : (n(), D("small", Zl, _(Se("last_sync_status", e.value)), 1))
							])), 64))
						]), y("div", Ql, [y("button", {
							type: "button",
							onClick: i[23] ||= (e) => Re("")
						}, "清除"), y("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[24] ||= (e) => M.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "最近同步",
						onStart: i[26] ||= (e) => E(Q)(7, e),
						onNudge: i[27] ||= (e) => E(_e)(7, e)
					})]),
					i[43] ||= y("th", { scope: "col" }, "操作", -1)
				])]),
				y("tbody", null, [(n(!0), D(m, null, o(I.value, (e) => (n(), D("tr", {
					key: e.id,
					class: x({ "is-selected": z.value.has(e.id) })
				}, [
					y("td", $l, [y("input", {
						type: "checkbox",
						"aria-label": `选择工作区 ${E(Y)(e)}`,
						checked: z.value.has(e.id),
						onChange: (t) => Ee(e.id, t.target.checked)
					}, null, 40, eu)]),
					y("td", tu, [y("div", nu, [y("div", {
						class: "tm-workspace-avatar",
						style: h({ "--tm-hue": String(E(Pe)(e.workspace_id)) }),
						"aria-hidden": "true"
					}, _(E(Fe)(E(Y)(e))), 5), y("div", ru, [
						y("div", iu, [y("button", {
							type: "button",
							class: "tm-workspace-name-btn",
							title: E(Y)(e),
							onClick: (t) => w("open-detail", e.id, "members")
						}, _(E(Y)(e)), 9, au)]),
						y("div", ou, [y("span", {
							class: "tm-mono",
							title: e.workspace_id
						}, _(e.workspace_id), 9, su)]),
						y("div", cu, [y("span", { class: x(["tm-badge", xe(E(me)(e.availability?.status))]) }, _(E(pe)(e.availability?.status)), 3)]),
						e.last_sync_status === "failed" || E(he)(e) ? (n(), D("div", {
							key: 0,
							class: x(["tm-cell-sub tm-availability-reason", { "is-danger": e.last_sync_status === "failed" }])
						}, _(e.last_sync_status === "failed" ? E(ge)(e) : E(he)(e)), 3)) : d("", !0),
						e.latest_sync_task?.task_id ? (n(), D("button", {
							key: 1,
							type: "button",
							class: "tm-link-btn tm-tabular",
							"aria-label": `查看最近同步任务 #${e.latest_sync_task.task_id}`,
							onClick: (n) => t.callbacks.openTask(e.latest_sync_task.task_id, e.latest_sync_task.run_id)
						}, " 同步任务 #" + _(e.latest_sync_task.task_id), 9, lu)) : d("", !0)
					])])]),
					y("td", uu, [y("div", du, [y("div", fu, [e.manager_account.id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn",
						title: e.manager_account.email || void 0,
						onClick: (n) => t.callbacks.openAccountDetail(e.manager_account.id)
					}, _(e.manager_account.email || `#${e.manager_account.id}`), 9, pu)) : (n(), D("span", mu, _(e.manager_account.email || "—"), 1))]), y("div", hu, [y("span", { class: x(["tm-badge", xe(E(le)(e.role))]) }, _(E(Z)(e.role)), 3), e.manager_account.archived ? (n(), D("span", gu, "已归档")) : d("", !0)])])]),
					y("td", _u, [y("div", vu, [y("span", { class: x(["tm-metric-val", { "is-null": e.confirmed_member_count === null }]) }, _(E(ke)(e.confirmed_member_count, "待同步")), 3)])]),
					y("td", yu, [y("div", bu, [y("span", { class: x(["tm-metric-val", { "is-null": e.pending_invite_count === null }]) }, _(E(ke)(e.pending_invite_count, "待同步")), 3)])]),
					y("td", xu, [y("div", Su, [y("span", { class: x(["tm-metric-val", { "is-processing": (e.processing_count ?? 0) > 0 }]) }, _(E(ke)(e.processing_count, "—")), 3)])]),
					y("td", Cu, [y("div", wu, [y("div", Tu, [y("span", null, _(E(Ae)(e).primary), 1)]), y("div", Eu, [y("span", { class: x(["tm-badge", xe(E(Ae)(e).tone)]) }, _(E(Ae)(e).secondary), 3)])])]),
					y("td", Du, [y("div", Ou, [y("div", ku, [y("span", { class: x(["tm-badge", xe(E(fe)(e.last_sync_status))]) }, [e.last_sync_status === "queued" || e.last_sync_status === "running" ? (n(), D("span", Au)) : d("", !0), O(" " + _(E(de)(e.last_sync_status)), 1)], 2)]), y("div", ju, _(e.last_synced_at ? t.callbacks.formatDateTime(e.last_synced_at) : "暂无成功快照"), 1)])]),
					y("td", Mu, [y("div", Nu, [
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (t) => w("open-detail", e.id, "members")
						}, " 查看 ", 8, Pu),
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--soft",
							title: "选择账号批量邀请并自动加入",
							onClick: (t) => w("open-join", e)
						}, " 拉人 ", 8, Fu),
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: B.value.has(e.id) || e.last_sync_status === "queued" || e.last_sync_status === "running",
							onClick: (t) => void We(e)
						}, _(B.value.has(e.id) ? "同步中" : "同步"), 9, Iu),
						l(E(oe), {
							open: t.visible && W.value === e.id,
							modal: !1,
							"onUpdate:open": (t) => W.value = t ? e.id : null
						}, {
							default: r(() => [l(E(q), { "as-child": "" }, {
								default: r(() => [y("button", {
									type: "button",
									class: "tm-inline-menu-trigger",
									"data-team-more": e.id,
									"aria-label": "更多操作"
								}, "···", 8, Lu)]),
								_: 2
							}, 1024), l(E(G), null, {
								default: r(() => [l(E(K), {
									class: "tm-inline-menu__panel tm-list-menu__panel",
									"data-team-menu": e.id,
									side: "bottom",
									align: "end",
									"side-offset": 5,
									"collision-padding": 8,
									onCloseAutoFocus: i[28] ||= (e) => {
										se.value && e.preventDefault();
									}
								}, {
									default: r(() => [
										y("button", {
											type: "button",
											onClick: (t) => Ke(e)
										}, " 查看相关任务 ", 8, Ru),
										y("button", {
											type: "button",
											onClick: (t) => qe(e)
										}, " 设置别名与上限 ", 8, zu),
										y("button", {
											type: "button",
											onClick: (t) => Je(e)
										}, " 更换管理母号 ", 8, Bu),
										y("button", {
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
				], 2))), 128)), I.value.length ? d("", !0) : (n(), v(ae, {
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
					onRetry: i[30] ||= (e) => void Ue()
				}, {
					default: r(() => [!N.value && !F.value && !je.value ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: i[29] ||= (e) => w("open-bind")
					}, " 绑定已有 Team ")) : !N.value && !F.value && je.value ? (n(), D("button", {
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
			l(re, {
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
		]), l(Sl, {
			api: t.api,
			team: se.value,
			open: !!se.value,
			visible: t.visible,
			onClose: Xe,
			onDeleted: i[31] ||= (e) => void Ze(e),
			onConflict: i[32] ||= (e) => void Ue({ silent: !0 })
		}, null, 8, [
			"api",
			"team",
			"open",
			"visible"
		])], 512));
	}
}), Uu = { class: "tm-page-shell" }, Wu = /* @__PURE__ */ t({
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
			E.value = !1, O.value?.id === e.id && (O.value = e), y.value?.id === e.id && (y.value = e), M.value?.id === e.id && (M.value = e), A.value?.id === e.id && (A.value = e), I.value?.id === e.id && (I.value = e), u.value === "detail" && f.value === e.id && b.value?.updateTeamSnapshot(e), ee.value?.refresh({ silent: !0 });
		}
		function J() {
			u.value === "detail" && f.value && b.value?.refresh({ silent: !0 }), ee.value?.refresh({ silent: !0 });
		}
		function Y(e, t) {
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
		}), (e, r) => (n(), D("div", Uu, [
			a(l(Hu, {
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
			u.value === "detail" && f.value ? (n(), v(us, {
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
			l(en, {
				open: x.value,
				api: t.api,
				mode: C.value,
				team: te.value,
				visible: c.value,
				onClose: r[2] ||= (e) => x.value = !1,
				onBound: G,
				onManagerUpdated: K,
				onOpenExistingTeam: q,
				onNotify: t.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"mode",
				"team",
				"visible",
				"onNotify"
			]),
			l(js, {
				open: E.value,
				api: t.api,
				team: O.value,
				visible: c.value,
				onClose: r[3] ||= (e) => E.value = !1,
				onUpdated: se,
				onConflict: J,
				onNotify: t.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onNotify"
			]),
			l(dr, {
				open: k.value,
				api: t.api,
				team: A.value,
				visible: c.value,
				onClose: r[4] ||= (e) => k.value = !1,
				onConfirmCandidates: oe,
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
			l(ul, {
				open: j.value,
				api: t.api,
				"initial-team": M.value,
				target: N.value,
				visible: c.value,
				"format-date-time": t.callbacks.formatDateTime,
				onClose: r[6] ||= (e) => j.value = !1,
				onSubmitted: Y,
				onOpenTask: r[7] ||= (e, n) => t.callbacks.openTask(e, n),
				onOpenTeamDetail: r[8] ||= (e) => {
					j.value = !1, z({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: se,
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
			l(Hs, {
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
function Gu(e, t) {
	let n = t.api ?? N(), r = C(Wu, {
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
