import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, Q as c, S as l, Z as u, _ as d, a as f, c as p, d as m, dt as h, et as g, ft as _, g as v, h as y, j as ee, l as b, lt as x, m as S, n as C, nt as w, o as te, s as T, st as E, v as D, x as O, y as k } from "./_plugin-vue_export-helper-CBsH_ZoE.js";
import { a as A, i as j, n as M, o as N, s as P, t as F } from "./teams-DXQ9Scy6.js";
import { t as I } from "./useNativeDialog-BgHdu813.js";
import { t as L } from "./errorLabels-D-GIy0U3.js";
import { n as R } from "./tasks-DNVuPh6N.js";
import { i as z } from "./taskIds-BlchWwUp.js";
import { n as B, t as V } from "./ColumnResizer-XOclQup1.js";
import { r as H, t as U } from "./ListFilterSummary-BLlZK2hr.js";
import { t as ne } from "./ListPagination-CSFkV2Gz.js";
import { t as W } from "./ListResult-D-ICffSW.js";
import { t as G } from "./ListToolbar-B8ViQxj1.js";
import { t as re } from "./TableState-CxHYH8ID.js";
// src/features/teams/statusLabels.ts
var K = Object.freeze({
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
function q(e, t) {
	let n = String(e || t?.code || "").trim();
	return K[n] || (n ? L({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function J(e) {
	return e.display_name || e.name || e.workspace_id;
}
function Y(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var X = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function ie(e) {
	return X[e] || "待核验";
}
function ae(e) {
	return e === "owner" ? "active" : e === "admin" ? "success" : e === "unknown" ? "warning" : "neutral";
}
var Z = Object.freeze({
	never: "未同步",
	queued: "排队同步",
	running: "同步中",
	success: "已同步",
	partial_success: "部分同步",
	failed: "同步失败",
	interrupted: "同步中断"
});
function oe(e) {
	return Z[e || "never"] || "待同步";
}
function se(e) {
	return e === "success" ? "success" : e === "queued" || e === "running" ? "active" : e === "failed" ? "danger" : e === "partial_success" || e === "interrupted" ? "warning" : "neutral";
}
function Q(e) {
	return {
		available: "工作区可用",
		deactivated: "工作区已停用",
		unavailable: "工作区不可用",
		unknown: "可用性待核验"
	}[e || "unknown"] || "可用性待核验";
}
function ce(e) {
	return e === "available" ? "success" : e === "deactivated" ? "danger" : e === "unavailable" ? "warning" : "neutral";
}
function le(e) {
	let t = e.availability;
	return t?.message?.trim() || (t?.reason_code ? q(t.reason_code) : "");
}
function ue(e) {
	let t = e.last_sync_error;
	return t?.message?.trim() || (t?.code ? q(t.code) : "") || le(e) || "同步任务未返回失败原因，请查看最近同步任务";
}
var de = Object.freeze({
	joined: "已加入",
	left: "已退出",
	unconfirmed: "待确认"
});
function fe(e) {
	return de[e || "unconfirmed"] || "待确认";
}
function $(e) {
	return e === "joined" ? "success" : e === "left" ? "danger" : "warning";
}
var pe = Object.freeze({
	not_sent: "未发邀请",
	pending: "待接受邀请",
	accepted: "邀请已接受",
	revoked: "邀请已撤回",
	expired: "邀请已过期",
	unconfirmed: "邀请待确认"
});
function me(e) {
	return pe[e || "unconfirmed"] || "邀请待确认";
}
var he = Object.freeze({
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
}), ge = /* @__PURE__ */ new Set([
	"queued",
	"running",
	"waiting",
	"cancelling",
	"settling",
	"stopping"
]);
function _e(e) {
	return he[e || "none"] || "状态待核对";
}
function ve(e) {
	return e === "success" ? "success" : ge.has(e || "") ? "active" : e === "failed" || e === "deactivated" ? "danger" : e === "partial_success" || e === "interrupted" || e === "unsupported" ? "warning" : "neutral";
}
var ye = Object.freeze({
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
function be(e) {
	return e ? ye[e] || e : "尚无活跃阶段";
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
var xe = Object.freeze({
	purchased_seats: "已购席位",
	planned_member_limit: "本地计划上限",
	unavailable: "席位待确认"
});
function Se(e) {
	return xe[e || "unavailable"] || "席位待确认";
}
function Ce(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function we(e) {
	let t = Y(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function Te(e) {
	return {
		primary: me(e.invitation_state),
		secondary: `成员：${fe(e.membership_state)}`,
		tone: e.membership_state === "joined" ? "success" : e.invitation_state === "pending" ? "active" : e.invitation_state === "revoked" || e.invitation_state === "expired" ? "danger" : "neutral"
	};
}
function Ee(e) {
	return e.invite_only === !0 || e.account === null;
}
function De(e) {
	let t = e.latest_execution;
	return {
		primary: (Ee(e) ? {
			queued: "排队发送邀请",
			running: "正在发送邀请",
			waiting: "等待发送邀请"
		}[t.status] : void 0) || _e(t.status),
		secondary: [be(t.stage), t.waiting_reason_code ? q(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: ve(t.status)
	};
}
function Oe(e) {
	let t = e.latest_execution, n = t.error_info;
	return n ? {
		label: q(n.code, n),
		secondary: n.code,
		detail: n.message,
		tone: "danger"
	} : t.waiting_reason_code ? {
		label: q(t.waiting_reason_code),
		secondary: "等待处理",
		detail: "",
		tone: "warning"
	} : e.membership_state === "joined" ? {
		label: "已确认入组",
		secondary: "",
		detail: "",
		tone: "success"
	} : ge.has(t.status) ? {
		label: Ee(e) ? "正在发送邀请" : "正在处理加入",
		secondary: "",
		detail: "",
		tone: "active"
	} : Ee(e) && e.invitation_state === "pending" ? {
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
function ke(e) {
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
function Ae(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function je(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/TeamBindModal.vue?vue&type=script&setup=true&lang.ts
var Me = ["aria-busy"], Ne = { class: "tm-dialog__head" }, Pe = { class: "tm-dialog__kicker" }, Fe = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, Ie = { class: "tm-dialog__desc" }, Le = { class: "tm-mono" }, Re = ["disabled"], ze = { class: "tm-dialog__body" }, Be = { class: "tm-field" }, Ve = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, He = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, Ue = ["disabled", "onKeydown"], We = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ge = { class: "tm-banner__copy" }, Ke = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, qe = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Je = { class: "tm-banner__copy" }, Ye = ["aria-busy"], Xe = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Ze = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Qe = ["onClick"], $e = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, et = [
	"checked",
	"aria-label",
	"onChange"
], tt = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, nt = { class: "tm-cell-primary" }, rt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, it = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, at = { class: "tm-badge tm-badge--neutral" }, ot = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, st = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, ct = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, lt = ["disabled", "onClick"], ut = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, dt = { class: "tm-field__hint" }, ft = ["disabled"], pt = {
	key: 0,
	class: "tm-field"
}, mt = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, ht = { class: "tm-probe-step__dot" }, gt = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, _t = { class: "tm-banner__copy" }, vt = ["disabled"], yt = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, bt = ["disabled"], xt = {
	key: 2,
	class: "tm-field"
}, St = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, Ct = { class: "tm-field__hint" }, wt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Tt = {
	key: 1,
	class: "tm-workspace-list"
}, Et = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], Dt = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, Ot = [
	"checked",
	"disabled",
	"onChange"
], kt = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, At = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, jt = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Mt = { class: "tm-plan-tag" }, Nt = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, Pt = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, Ft = {
	key: 3,
	class: "tm-field"
}, It = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, Lt = { class: "tm-form-grid" }, Rt = { class: "tm-field" }, zt = ["placeholder", "disabled"], Bt = { class: "tm-field" }, Vt = ["disabled"], Ht = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ut = { class: "tm-banner__copy" }, Wt = { class: "tm-dialog__foot" }, Gt = { class: "tm-field__hint" }, Kt = { class: "tm-dialog__foot-right" }, qt = ["disabled"], Jt = ["disabled"], Yt = /* @__PURE__ */ t({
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
		I(l, () => s.open && s.visible, () => s.visible);
		let u = g(""), f = g(!1), h = g(""), v = g([]), C = g(null), w = g({}), T = g(!1), k = g(""), j = g(null), M = g(!1), L = g(""), R = g(""), z = g(Date.now()), B = g(""), V = g(""), H = g(""), U = g(!1), ne = g(null), W = g(!1), G = null, re = null, K = null, J = !1, Y = null, X = null, Z = null, oe = 0, se = S(() => s.open && s.visible), Q = S(() => s.mode === "change_manager"), ce = S(() => v.value.find((e) => e.id === C.value) ?? null), le = S(() => M.value || j.value?.status === "queued" || j.value?.status === "running"), ue = S(() => {
			if (W.value) return !0;
			if (!j.value || !j.value.expires_at) return !1;
			let e = Date.parse(j.value.expires_at);
			return Number.isFinite(e) && e <= z.value;
		}), de = S(() => j.value?.workspaces.find((e) => e.workspace_id === R.value) ?? null), fe = S(() => {
			let e = j.value;
			if (!e) return -1;
			if (e.status === "success" || e.stage === "complete") return r.length;
			let t = r.findIndex((t) => t.key === e.stage);
			return t >= 0 ? t : e.status === "queued" ? 0 : 1;
		}), $ = S(() => {
			if (U.value || le.value || ue.value || !j.value || j.value.status !== "success" || j.value.manager_account.id !== C.value) return !1;
			let e = de.value;
			return !(!e || !Ae(e) || Q.value && !s.team);
		});
		function pe() {
			Y !== null && (window.clearTimeout(Y), Y = null), X !== null && (window.clearInterval(X), X = null), Z !== null && (window.clearTimeout(Z), Z = null);
		}
		function me() {
			Y !== null && (window.clearTimeout(Y), Y = null), re &&= (re.abort(), null), M.value = !1;
		}
		function he() {
			Z !== null && (window.clearTimeout(Z), Z = null), G &&= (G.abort(), null);
		}
		function ge() {
			K?.abort(), K = null, T.value = !1;
		}
		function _e() {
			he(), me(), ge(), pe(), u.value = "", f.value = !1, h.value = "", v.value = [], w.value = {}, J = !1, k.value = "", C.value = null, j.value = null, L.value = "", R.value = "", B.value = "", V.value = "", H.value = "", ne.value = null, W.value = !1, z.value = Date.now();
		}
		function ve(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		async function ye() {
			if (!se.value || J || K) return;
			let e = new AbortController(), t = oe;
			K = e, T.value = !0, k.value = "";
			let n = () => t === oe && K === e && se.value && !e.signal.aborted;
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
				w.value = i, J = !0;
			} catch (e) {
				if (!n()) return;
				k.value = e instanceof Error ? e.message : "读取本地关联失败";
			} finally {
				n() && (K = null, T.value = !1);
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
			if (!se.value) return;
			he();
			let e = new AbortController();
			G = e, f.value = !0, h.value = "";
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
				if (e.signal.aborted || G !== e || !se.value) return;
				let a = i ? N(i) : null;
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
				if (ve(t) || e.signal.aborted || G !== e) return;
				h.value = t instanceof Error ? t.message : "加载账号列表失败";
			} finally {
				G === e && (G = null, f.value = !1);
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
			return Q.value && s.team?.manager_account.id === e.id;
		}
		function Te(e) {
			le.value || U.value || (C.value !== e && (me(), X !== null && (window.clearInterval(X), X = null), j.value = null, L.value = "", R.value = "", W.value = !1), C.value = e, H.value = "", ne.value = null);
		}
		function Ee(e) {
			let t = e.workspaces || [];
			if (Q.value) {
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
			X === null && (X = window.setInterval(() => {
				z.value = Date.now();
			}, 5e3));
		}
		async function Oe(e, t) {
			if (se.value && !t.signal.aborted) try {
				let n = await s.api.getBindingProbe(e, t.signal);
				if (t.signal.aborted || !se.value) return;
				if (j.value = n, z.value = Date.now(), n.status === "queued" || n.status === "running") {
					Y = window.setTimeout(() => {
						Y = null, Oe(e, t);
					}, 1500);
					return;
				}
				M.value = !1, n.status === "success" ? (Ee(n), De()) : (n.status === "failed" || n.status === "interrupted" || n.status === "cancelled") && (L.value = n.error_info?.message || q(n.error_info?.code) || "工作区核验失败");
			} catch (e) {
				if (ve(e) || t.signal.aborted) return;
				M.value = !1, L.value = e instanceof F || e instanceof Error ? e.message : "轮询探测状态失败";
			}
		}
		async function ke(e) {
			let t = e ?? C.value;
			if (!t || U.value) return;
			C.value = t, me();
			let n = new AbortController();
			re = n, M.value = !0, L.value = "", H.value = "", ne.value = null, W.value = !1, R.value = "", j.value = null;
			try {
				let e = await s.api.createBindingProbe({
					manager_account_id: P(t, "管理母号 ID"),
					...Q.value && s.team ? { target_workspace_id: s.team.workspace_id } : {}
				}, n.signal);
				if (n.signal.aborted || !se.value) return;
				await Oe(e.probe_id, n);
			} catch (e) {
				if (ve(e) || n.signal.aborted) return;
				M.value = !1, L.value = e instanceof F || e instanceof Error ? e.message : "发起绑定探测失败";
			}
		}
		function Ae(e) {
			return e.workspace_type === "team" && e.can_manage === !0 && (!Q.value || e.workspace_id === s.team?.workspace_id);
		}
		function je(e) {
			!Ae(e) || U.value || ue.value || (R.value = e.workspace_id, H.value = "", ne.value = null);
		}
		function Yt(e) {
			return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
		}
		function Xt(e) {
			return e.workspace_type === "team" ? e.can_manage === !0 ? Q.value && e.workspace_id !== s.team?.workspace_id ? "更换母号仅核验当前工作区" : "当前工作区不可选" : "母号管理权限尚未确认" : "尚未确认是 Team 工作区";
		}
		function Zt(e) {
			let t = fe.value;
			return j.value?.status === "success" || e < t ? { "is-done": !0 } : e === t && le.value ? { "is-current": !0 } : {};
		}
		function Qt() {
			let e = V.value.trim();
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
			if (!se.value || !$.value || !j.value || !de.value) return;
			let e = oe, t = () => e === oe && s.open, n = j.value, r = de.value, i = s.team;
			if (H.value = "", ne.value = null, !Q.value) {
				let e = B.value.trim();
				if (e.length > 120) {
					H.value = "本地显示别名不能超过 120 个字符";
					return;
				}
				let i = Qt();
				if (!i.ok) {
					H.value = i.message;
					return;
				}
				U.value = !0;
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
					if (e instanceof F) {
						if (e.code === "team_probe_expired" || e.code === "probe_expired") {
							W.value = !0, H.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						if (e.code === "team_already_bound") {
							let t = A(e.details.existing_team_id);
							ne.value = t, H.value = e.message || "该工作区已在本地绑定，可直接打开已有 Team";
							return;
						}
						H.value = e.message || q(e.code);
					} else H.value = e instanceof Error ? e.message : "绑定工作区失败";
				} finally {
					t() && (U.value = !1);
				}
			} else if (i) {
				U.value = !0;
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
					if (e instanceof F) {
						if (e.code === "team_probe_expired" || e.code === "probe_expired") {
							W.value = !0, H.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						H.value = e.message || q(e.code);
					} else H.value = e instanceof Error ? e.message : "更换管理母号失败";
				} finally {
					t() && (U.value = !1);
				}
			}
		}
		function en() {
			U.value || (he(), me(), ge(), c("close"));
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
			++oe, U.value = !1, _e(), se.value && (xe(), ye());
		}, {
			immediate: !0,
			flush: "sync"
		}), i(se, (e) => {
			if (!e) he(), me(), ge(), pe();
			else if (G || xe(), ye(), j.value?.status === "queued" || j.value?.status === "running") {
				let e = new AbortController();
				re = e, M.value = !0, Oe(j.value.id, e);
			} else j.value?.status === "success" && (z.value = Date.now(), De());
		}, { flush: "sync" }), ee(() => {
			++oe, he(), me(), ge(), pe();
		}), (t, i) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": U.value || le.value,
			onCancel: b(en, ["prevent"]),
			onClick: tn
		}, [
			y("div", Ne, [y("div", null, [
				y("p", Pe, _(Q.value ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				y("h3", Fe, _(Q.value ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				y("p", Ie, [Q.value && e.team ? (n(), D(m, { key: 0 }, [
					i[7] ||= O(" 目标工作区：", -1),
					y("strong", null, _(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					i[8] ||= O(" （", -1),
					y("span", Le, _(e.team.workspace_id), 1),
					i[9] ||= O("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (n(), D(m, { key: 1 }, [O(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: U.value,
				onClick: en
			}, " × ", 8, Re)]),
			y("div", ze, [
				y("section", Be, [
					y("div", Ve, [i[11] ||= y("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), y("div", He, [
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
							disabled: U.value,
							onInput: Se,
							onKeydown: p(b(xe, ["prevent"]), ["enter"])
						}, null, 40, Ue), [[te, u.value]]),
						u.value ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Ce
						}, " × ")) : d("", !0)
					])]),
					h.value ? (n(), D("div", We, [y("div", Ge, _(h.value), 1), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: xe
					}, "重试")])) : d("", !0),
					T.value ? (n(), D("div", Ke, " 正在读取本地管理母号关联… ")) : d("", !0),
					k.value ? (n(), D("div", qe, [y("div", Je, "读取本地管理母号关联失败：" + _(k.value) + "，暂未取得完整关联。", 1), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: ye
					}, "重试关联读取")])) : d("", !0),
					y("div", {
						class: "tm-candidate-list",
						style: { "max-height": "210px" },
						"aria-busy": f.value
					}, [f.value && !v.value.length ? (n(), D("div", Xe, " 正在搜索本地账号… ")) : v.value.length ? d("", !0) : (n(), D("div", Ze, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (n(!0), D(m, null, o(v.value, (e) => (n(), D("div", {
						key: e.id,
						class: x(["tm-candidate-row", { "is-selected": C.value === e.id }]),
						style: { cursor: "pointer" },
						onClick: (t) => Te(e.id)
					}, [y("div", $e, [y("input", {
						type: "radio",
						name: "tm_bind_manager_account",
						checked: C.value === e.id,
						"aria-label": `选择母号 ${e.email}`,
						onChange: (t) => Te(e.id)
					}, null, 40, et), y("div", tt, [
						y("div", nt, [
							y("span", null, _(e.email), 1),
							y("span", rt, "#" + _(e.id), 1),
							e.archived ? (n(), D("span", it, "已归档")) : d("", !0),
							y("span", at, _(e.account_status), 1),
							we(e) ? (n(), D("span", ot, "当前母号")) : d("", !0)
						]),
						w.value[e.id]?.length ? (n(), D("div", st, [i[12] ||= y("span", null, "本地管理母号：", -1), (n(!0), D(m, null, o(w.value[e.id], (e) => (n(), D("span", {
							key: e.id,
							class: "acc-team-pill"
						}, _(e.display_name || e.name || e.workspace_id), 1))), 128))])) : d("", !0),
						e.team_memberships.length ? (n(), D("div", ct, [i[13] ||= y("span", null, "已关联 Team：", -1), (n(!0), D(m, null, o(e.team_memberships, (e) => (n(), D("span", {
							key: `${e.team_id}:${e.workspace_id}`,
							class: "acc-team-pill"
						}, _(e.display_name || e.name || `Team #${e.team_id}`) + " · " + _(E(ie)(e.role)), 1))), 128))])) : d("", !0)
					])]), y("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: le.value || U.value,
						onClick: b((t) => ke(e.id), ["stop"])
					}, _(le.value && C.value === e.id ? "探测中…" : "探测并核验工作区"), 9, lt)], 10, Qe))), 128))], 8, Ye),
					ce.value ? (n(), D("div", ut, [y("span", dt, [
						i[14] ||= O(" 已选账号：", -1),
						y("strong", null, _(ce.value.email), 1),
						O("（#" + _(ce.value.id) + "） ", 1)
					]), y("button", {
						type: "button",
						class: "tm-btn tm-btn--primary tm-btn--sm",
						disabled: le.value || U.value,
						onClick: i[1] ||= (e) => ke()
					}, _(le.value ? "正在探测工作区…" : "探测并核验工作区"), 9, ft)])) : d("", !0)
				]),
				j.value || M.value || L.value ? (n(), D("section", pt, [
					i[15] ||= y("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
					y("div", mt, [(n(), D(m, null, o(r, (e, t) => y("div", {
						key: e.key,
						class: x(["tm-probe-step", Zt(t)])
					}, [y("span", ht, _(Zt(t)["is-done"] ? "✓" : t + 1), 1), y("span", null, _(e.label), 1)], 2)), 64))]),
					L.value ? (n(), D("div", gt, [y("div", _t, [y("span", null, _(L.value), 1)]), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: !C.value || le.value || U.value,
						onClick: i[2] ||= (e) => ke()
					}, " 重新探测 ", 8, vt)])) : d("", !0)
				])) : d("", !0),
				j.value && j.value.status === "success" && ue.value ? (n(), D("div", yt, [i[16] ||= y("div", { class: "tm-banner__copy" }, [y("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), y("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: !C.value || le.value || U.value,
					onClick: i[3] ||= (e) => ke()
				}, " 重新探测 ", 8, bt)])) : d("", !0),
				j.value && j.value.status === "success" ? (n(), D("section", xt, [y("div", St, [i[17] ||= y("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), y("span", Ct, " 核验账号：" + _(j.value.manager_account.email || `#${j.value.manager_account.id}`), 1)]), j.value.workspaces.length ? (n(), D("div", Tt, [(n(!0), D(m, null, o(j.value.workspaces, (e) => (n(), D("div", {
					key: e.workspace_id,
					class: x(["tm-workspace-option", {
						"is-selected": R.value === e.workspace_id,
						"is-disabled": !Ae(e) || ue.value
					}]),
					role: "radio",
					"aria-checked": R.value === e.workspace_id,
					"aria-disabled": !Ae(e) || ue.value,
					onClick: (t) => je(e)
				}, [y("div", Dt, [y("input", {
					type: "radio",
					name: "tm_probe_workspace",
					checked: R.value === e.workspace_id,
					disabled: !Ae(e) || ue.value || U.value,
					style: { "margin-top": "3px" },
					onChange: (t) => je(e)
				}, null, 40, Ot), y("div", kt, [
					y("div", At, [
						y("span", null, _(e.name || e.workspace_id), 1),
						y("span", jt, _(e.workspace_id), 1),
						y("span", Mt, _(e.workspace_type === "team" ? "Team" : e.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
						y("span", { class: x(["tm-badge", `tm-badge--${E(ae)(e.role)}`]) }, _(E(ie)(e.role)), 3),
						y("span", { class: x(["tm-badge", e.can_manage === !0 ? "tm-badge--success" : e.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, _(e.can_manage === !0 ? "可管理" : e.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
					]),
					y("div", Nt, [y("span", null, _(Yt(e.purchased_seats)), 1)]),
					Ae(e) ? d("", !0) : (n(), D("div", Pt, " 不可选原因：" + _(Xt(e)), 1))
				])])], 10, Et))), 128))])) : (n(), D("div", wt, [...i[18] ||= [y("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : d("", !0),
				!Q.value && j.value && j.value.status === "success" && de.value ? (n(), D("section", Ft, [
					i[24] ||= y("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
					de.value.purchased_seats === null ? (n(), D("div", It, [...i[19] ||= [y("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : d("", !0),
					y("div", Lt, [y("label", Rt, [
						i[20] ||= y("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
						a(y("input", {
							"onUpdate:modelValue": i[4] ||= (e) => B.value = e,
							type: "text",
							maxlength: "120",
							placeholder: de.value.name || "留空则使用远端工作区名称",
							disabled: U.value
						}, null, 8, zt), [[te, B.value]]),
						i[21] ||= y("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
					]), y("label", Bt, [
						i[22] ||= y("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
						a(y("input", {
							"onUpdate:modelValue": i[5] ||= (e) => V.value = e,
							type: "text",
							inputmode: "numeric",
							placeholder: "正整数（含母号），留空不设上限",
							disabled: U.value
						}, null, 8, Vt), [[te, V.value]]),
						i[23] ||= y("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
					])])
				])) : d("", !0),
				H.value ? (n(), D("div", Ht, [y("div", Ut, _(H.value), 1), ne.value ? (n(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: i[6] ||= (e) => c("openExistingTeam", ne.value)
				}, " 打开已绑定 Team ")) : d("", !0)])) : d("", !0)
			]),
			y("div", Wt, [y("span", Gt, [Q.value ? (n(), D(m, { key: 0 }, [O(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (n(), D(m, { key: 1 }, [O(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), y("div", Kt, [y("button", {
				type: "button",
				class: "tm-btn",
				disabled: U.value,
				onClick: en
			}, " 取消 ", 8, qt), y("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !$.value,
				onClick: $t
			}, _(U.value ? "提交中…" : Q.value ? "确认更换母号" : "确认绑定工作区"), 9, Jt)])])
		], 40, Me));
	}
}), Xt = ["aria-busy"], Zt = { class: "tm-dialog__head" }, Qt = { class: "tm-dialog__desc" }, $t = { class: "tm-mono" }, en = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, tn = ["disabled"], nn = { class: "tm-dialog__body" }, rn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, an = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, on = ["onKeydown"], sn = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, cn = {
	key: 0,
	style: {
		padding: "12px 14px",
		border: "1px solid var(--ui-color-border)",
		"border-radius": "9px",
		background: "var(--ui-color-surface-subtle)",
		display: "grid",
		gap: "10px"
	}
}, ln = { class: "tm-field" }, un = ["disabled"], dn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, fn = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, pn = {
	key: 1,
	class: "tm-field__hint"
}, mn = ["disabled"], hn = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, gn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, _n = { key: 0 }, vn = { key: 1 }, yn = { key: 2 }, bn = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, xn = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, Sn = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, Cn = { class: "tm-mono" }, wn = [
	"checked",
	"disabled",
	"onChange"
], Tn = { class: "tm-mono" }, En = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Dn = {
	key: 1,
	class: "tm-field__hint"
}, On = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, kn = { class: "tm-banner__copy" }, An = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, jn = ["disabled"], Mn = { class: "tm-field__hint tm-tabular" }, Nn = ["aria-busy"], Pn = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Fn = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, In = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Ln = [
	"checked",
	"disabled",
	"onChange"
], Rn = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, zn = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Bn = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Vn = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Hn = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, Un = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Wn = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, Gn = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, Kn = {
	key: 0,
	class: "tm-cell-sub"
}, qn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, Jn = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, Yn = {
	key: 2,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Xn = ["disabled"], Zn = { class: "tm-field__hint tm-tabular" }, Qn = ["disabled"], $n = { class: "tm-dialog__foot" }, er = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, tr = { class: "tm-tabular" }, nr = ["disabled"], rr = { class: "tm-dialog__foot-right" }, ir = ["disabled"], ar = 20, or = /* @__PURE__ */ t({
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
		I(l, () => r.open && r.visible, () => r.visible);
		let u = g(""), f = g(!0), h = g(!1), v = g(!1), C = g(!1), w = g(!1), T = g(1), E = g(0), k = g(!1), A = g(""), j = g([]), M = g([]), N = c({}), P = g(!1), L = g(""), R = g(!1), z = g(""), B = g(null), V = null, H = null, U = null, ne = S(() => r.open && r.visible), W = S(() => new Set(M.value)), G = S(() => Math.max(1, Math.ceil(E.value / ar))), re = S(() => j.value.filter((e) => !e.disabled)), K = S(() => re.value.length > 0 && re.value.every((e) => W.value.has(e.account.id)));
		function J(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function Y() {
			U !== null && (window.clearTimeout(U), U = null), V &&= (V.abort(), null), H &&= (H.abort(), null), k.value = !1, R.value = !1;
		}
		function X() {
			M.value = [];
			for (let e of Object.keys(N)) delete N[e];
		}
		function ie() {
			Y(), u.value = "", f.value = !0, h.value = !1, v.value = !1, C.value = !1, w.value = !1, T.value = 1, E.value = 0, j.value = [], A.value = "", X(), P.value = !1, L.value = "", z.value = "", B.value = null;
		}
		function ae() {
			return {
				page: T.value,
				page_size: ar,
				...u.value.trim() ? { q: u.value.trim() } : {},
				scope: f.value ? "unassigned" : "all",
				archived: w.value ? "all" : "0",
				...h.value ? { has_access_token: "true" } : {},
				...v.value ? { has_password: "true" } : {},
				...C.value ? { totp_enabled: "true" } : {}
			};
		}
		async function Z() {
			if (!ne.value || !r.team) return;
			V && V.abort();
			let e = new AbortController();
			V = e, k.value = !0, A.value = "";
			try {
				let t = await r.api.listCandidates(r.team.id, ae(), e.signal);
				if (e.signal.aborted || !ne.value) return;
				j.value = t.items, E.value = t.total;
			} catch (t) {
				if (J(t) || e.signal.aborted) return;
				A.value = t instanceof F || t instanceof Error ? t.message : "加载候选账号失败";
			} finally {
				V === e && (V = null, k.value = !1);
			}
		}
		function oe() {
			T.value = 1, Z();
		}
		function se() {
			U !== null && window.clearTimeout(U), U = window.setTimeout(() => {
				U = null, oe();
			}, 260);
		}
		function Q() {
			u.value = "", oe();
		}
		function ce(e, t) {
			W.value.has(e) || (M.value = [...M.value, e]), t && !Object.hasOwn(N, e) && (N[e] = t);
		}
		function le(e) {
			W.value.has(e) && (M.value = M.value.filter((t) => t !== e)), delete N[e];
		}
		function ue(e, t, n) {
			n && (W.value.has(e) ? le(e) : ce(e, t));
		}
		function de() {
			if (K.value) {
				let e = new Set(re.value.map((e) => e.account.id));
				M.value = M.value.filter((t) => !e.has(t));
				for (let t of e) delete N[t];
			} else for (let e of re.value) ce(e.account.id, e.account.email);
		}
		function fe(e) {
			return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? q(e.reason_code) : $(e.category).label;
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
			let e = L.value.split(/[\r\n,;，；\t ]+/).map((e) => e.trim()).filter(Boolean);
			if (!e.length) {
				z.value = "请先粘贴邮箱地址或本地账号 ID";
				return;
			}
			H && H.abort();
			let t = new AbortController();
			H = t, R.value = !0, z.value = "";
			try {
				let n = await r.api.resolveCandidates(r.team.id, e, t.signal);
				if (t.signal.aborted || !ne.value) return;
				let i = 0, a = [], o = [], c = [];
				for (let e of n.items) if (e.match_status === "not_found") o.push(e.input);
				else if (e.match_status === "ambiguous") c.push({
					input: e.input,
					candidates: e.candidates
				});
				else for (let t of e.candidates) t.disabled ? a.push({
					email: t.account.email || `#${t.account.id}`,
					account_id: t.account.id,
					reason: fe(t)
				}) : (ce(t.account.id, t.account.email), i++);
				B.value = a.length || o.length || c.length ? {
					matchedIneligible: a,
					notFound: o,
					ambiguous: c
				} : null, i > 0 ? s("notify", `已解析并勾选 ${i} 个可选账号`) : B.value || s("notify", "没有可勾选的账号");
			} catch (e) {
				if (J(e) || t.signal.aborted) return;
				z.value = e instanceof F || e instanceof Error ? e.message : "解析输入账号失败";
			} finally {
				H === t && (H = null, R.value = !1);
			}
		}
		function me(e) {
			e < 1 || e > G.value || k.value || (T.value = e, Z());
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
			Y(), s("close");
		}
		function ve(e) {
			let t = l.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && _e();
		}
		return i(() => [ne.value, r.team?.id], ([e]) => {
			e ? (ie(), Z()) : Y();
		}, { immediate: !0 }), ee(() => {
			Y();
		}), (t, r) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": k.value || R.value,
			onCancel: b(_e, ["prevent"]),
			onClick: ve
		}, [
			y("div", Zt, [y("div", null, [
				r[13] ||= y("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				r[14] ||= y("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				y("p", Qt, [e.team ? (n(), D(m, { key: 0 }, [
					r[10] ||= O(" 目标 Team：", -1),
					y("strong", null, _(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					r[11] ||= O(" （", -1),
					y("span", $t, _(e.team.workspace_id), 1),
					r[12] ||= O("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : d("", !0)])
			]), y("div", en, [y("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: he
			}, " 去账号页高级筛选选人 → ", 8, tn), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: _e
			}, " × ")])]),
			y("div", nn, [
				y("div", rn, [y("div", an, [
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
						onInput: se,
						onKeydown: p(b(oe, ["prevent"]), ["enter"])
					}, null, 40, on), [[te, u.value]]),
					u.value ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-search-box__clear",
						"aria-label": "清空搜索",
						onClick: Q
					}, " × ")) : d("", !0)
				]), y("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: r[1] ||= (e) => P.value = !P.value
				}, _(P.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]),
				y("div", sn, [
					y("button", {
						type: "button",
						class: x(["tm-pill-toggle", { "is-active": f.value }]),
						onClick: r[2] ||= (e) => {
							f.value = !f.value, oe();
						}
					}, " 仅未归属任何 Team ", 2),
					y("button", {
						type: "button",
						class: x(["tm-pill-toggle", { "is-active": h.value }]),
						onClick: r[3] ||= (e) => {
							h.value = !h.value, oe();
						}
					}, " 有 Token ", 2),
					y("button", {
						type: "button",
						class: x(["tm-pill-toggle", { "is-active": v.value }]),
						onClick: r[4] ||= (e) => {
							v.value = !v.value, oe();
						}
					}, " 有密码 ", 2),
					y("button", {
						type: "button",
						class: x(["tm-pill-toggle", { "is-active": C.value }]),
						onClick: r[5] ||= (e) => {
							C.value = !C.value, oe();
						}
					}, " 已启用 2FA ", 2),
					y("button", {
						type: "button",
						class: x(["tm-pill-toggle", { "is-active": w.value }]),
						onClick: r[6] ||= (e) => {
							w.value = !w.value, oe();
						}
					}, " 包含归档账号 ", 2)
				]),
				P.value ? (n(), D("section", cn, [
					y("div", ln, [r[16] ||= y("div", { style: {
						display: "flex",
						"align-items": "center",
						"justify-content": "space-between",
						gap: "8px"
					} }, [y("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), y("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), a(y("textarea", {
						"onUpdate:modelValue": r[7] ||= (e) => L.value = e,
						rows: "3",
						placeholder: "例如：\nuser-a@example.com\n1024, 1025",
						disabled: R.value
					}, null, 8, un), [[te, L.value]])]),
					y("div", dn, [z.value ? (n(), D("span", fn, _(z.value), 1)) : (n(), D("span", pn, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), y("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: R.value,
						onClick: pe
					}, _(R.value ? "解析中…" : "解析并勾选"), 9, mn)]),
					B.value ? (n(), D("div", hn, [
						y("div", gn, [
							B.value.matchedIneligible.length ? (n(), D("span", _n, [
								r[17] ||= O(" 不可选跳过：", -1),
								y("strong", null, _(B.value.matchedIneligible.length), 1),
								r[18] ||= O(" 个 ", -1)
							])) : d("", !0),
							B.value.notFound.length ? (n(), D("span", vn, [
								r[19] ||= O(" 未找到：", -1),
								y("strong", null, _(B.value.notFound.length), 1),
								r[20] ||= O(" 项 ", -1)
							])) : d("", !0),
							B.value.ambiguous.length ? (n(), D("span", yn, [
								r[21] ||= O(" 同名冲突：", -1),
								y("strong", null, _(B.value.ambiguous.length), 1),
								r[22] ||= O(" 项 ", -1)
							])) : d("", !0)
						]),
						B.value.matchedIneligible.length ? (n(), D("div", bn, [r[23] ||= y("strong", null, "不可选明细：", -1), (n(!0), D(m, null, o(B.value.matchedIneligible, (e) => (n(), D("div", { key: `skip:${e.account_id}` }, _(e.email) + " (#" + _(e.account_id) + ") — " + _(e.reason), 1))), 128))])) : d("", !0),
						B.value.notFound.length ? (n(), D("div", xn, " 未找到项：" + _(B.value.notFound.join("、")), 1)) : d("", !0),
						B.value.ambiguous.length ? (n(), D("div", Sn, [r[25] ||= y("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (n(!0), D(m, null, o(B.value.ambiguous, (e) => (n(), D("div", {
							key: e.input,
							style: {
								padding: "8px 10px",
								border: "1px solid var(--ui-color-border)",
								"border-radius": "7px",
								background: "var(--ui-color-surface)",
								display: "grid",
								gap: "5px"
							}
						}, [y("div", null, [r[24] ||= O("输入项：", -1), y("span", Cn, _(e.input), 1)]), (n(!0), D(m, null, o(e.candidates, (e) => (n(), D("label", {
							key: e.account.id,
							style: {
								display: "flex",
								"align-items": "center",
								gap: "8px"
							}
						}, [
							y("input", {
								type: "checkbox",
								checked: W.value.has(e.account.id),
								disabled: e.disabled,
								onChange: (t) => ue(e.account.id, e.account.email, !e.disabled)
							}, null, 40, wn),
							y("span", null, _(e.account.email), 1),
							y("span", Tn, "#" + _(e.account.id), 1),
							e.account.archived ? (n(), D("span", En, "已归档")) : d("", !0),
							y("span", { class: x(["tm-badge", `tm-badge--${$(e.category).tone}`]) }, _($(e.category).label), 3),
							e.disabled && e.reason_code ? (n(), D("span", Dn, _(fe(e)), 1)) : d("", !0)
						]))), 128))]))), 128))])) : d("", !0)
					])) : d("", !0)
				])) : d("", !0),
				A.value ? (n(), D("div", On, [y("div", kn, _(A.value), 1), y("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: Z
				}, "重试")])) : d("", !0),
				y("div", An, [y("button", {
					type: "button",
					class: "tm-link-btn",
					disabled: !re.value.length,
					onClick: de
				}, _(K.value ? "取消勾选本页可选" : `全选本页可选 (${re.value.length})`), 9, jn), y("span", Mn, " 共 " + _(E.value) + " 条候选 · 第 " + _(T.value) + " / " + _(G.value) + " 页 ", 1)]),
				y("div", {
					class: "tm-candidate-list",
					"aria-busy": k.value
				}, [k.value && !j.value.length ? (n(), D("div", Pn, " 正在加载候选账号… ")) : j.value.length ? d("", !0) : (n(), D("div", Fn, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (n(!0), D(m, null, o(j.value, (e) => (n(), D("label", {
					key: e.account.id,
					class: x(["tm-candidate-row", { "is-disabled": e.disabled }])
				}, [y("div", In, [y("input", {
					type: "checkbox",
					checked: W.value.has(e.account.id),
					disabled: e.disabled,
					onChange: (t) => ue(e.account.id, e.account.email, !e.disabled)
				}, null, 40, Ln), y("div", Rn, [y("div", zn, [
					y("span", null, _(e.account.email), 1),
					y("span", Bn, "#" + _(e.account.id), 1),
					e.account.archived ? (n(), D("span", Vn, "已归档")) : d("", !0),
					e.has_access_token ? (n(), D("span", Hn, "Token")) : d("", !0),
					e.has_password ? (n(), D("span", Un, "密码")) : d("", !0),
					e.totp_enabled ? (n(), D("span", Wn, "2FA")) : d("", !0),
					e.email_status === "invalid" ? (n(), D("span", Gn, "邮箱失效")) : d("", !0)
				]), e.disabled || e.other_teams.length ? (n(), D("div", Kn, _(fe(e)), 1)) : d("", !0)])]), y("div", qn, [e.category === "another_team" && e.other_teams.length ? (n(), D("span", Jn, _(e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : d("", !0), y("span", { class: x(["tm-badge", `tm-badge--${$(e.category).tone}`]) }, _($(e.category).label), 3)])], 2))), 128))], 8, Nn),
				G.value > 1 ? (n(), D("div", Yn, [
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: T.value <= 1 || k.value,
						onClick: r[8] ||= (e) => me(T.value - 1)
					}, " 上一页 ", 8, Xn),
					y("span", Zn, _(T.value) + " / " + _(G.value), 1),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: T.value >= G.value || k.value,
						onClick: r[9] ||= (e) => me(T.value + 1)
					}, " 下一页 ", 8, Qn)
				])) : d("", !0)
			]),
			y("div", $n, [y("div", er, [y("strong", tr, "已选 " + _(M.value.length) + " 个候选账号", 1), y("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !M.value.length,
				onClick: X
			}, " 清空已选 ", 8, nr)]), y("div", rr, [y("button", {
				type: "button",
				class: "tm-btn",
				onClick: _e
			}, "取消"), y("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !M.value.length,
				onClick: ge
			}, " 下一步：本地预览与席位核对 ", 8, ir)])])
		], 40, Xt));
	}
});
// src/features/teams/useTeamPolling.ts
function sr() {
	return typeof document < "u" && !!document.hidden;
}
function cr(e) {
	let t = Math.max(500, e.intervalMs ?? 3e3), n = g(!1), r, a = !1, o = !1, s = 0, c;
	function l() {
		r !== void 0 && (clearTimeout(r), r = void 0), n.value = !1;
	}
	function d() {
		return !o && e.visible() && !sr() && e.shouldPoll();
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
		sr() ? h() : _(!0);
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
var lr = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, ur = { class: "ui-list-count" }, dr = { key: 0 }, fr = { class: "tm-search-box" }, pr = ["disabled"], mr = ["disabled"], hr = ["disabled"], gr = {
	key: 0,
	class: "ui-list-bulkbar"
}, _r = { class: "ui-list-bulkbar__count" }, vr = ["aria-busy"], yr = { scope: "col" }, br = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, xr = [
	"checked",
	"indeterminate",
	"disabled"
], Sr = { scope: "col" }, Cr = { style: {
	display: "grid",
	gap: "10px"
} }, wr = { class: "tm-field" }, Tr = ["value"], Er = ["value"], Dr = { class: "tm-field" }, Or = ["value"], kr = ["value"], Ar = { class: "list-filter-actions" }, jr = { scope: "col" }, Mr = { style: {
	display: "grid",
	gap: "10px"
} }, Nr = { class: "tm-field" }, Pr = ["value"], Fr = ["value"], Ir = { class: "tm-field" }, Lr = ["value"], Rr = ["value"], zr = { class: "list-filter-actions" }, Br = { scope: "col" }, Vr = { scope: "col" }, Hr = { "data-label": "目标账号" }, Ur = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Wr = [
	"aria-label",
	"checked",
	"onChange"
], Gr = { class: "tm-cell-stack" }, Kr = { class: "tm-cell-primary" }, qr = ["title"], Jr = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Yr = ["onClick"], Xr = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Zr = { "data-label": "业务事实" }, Qr = { class: "tm-cell-stack" }, $r = { class: "tm-cell-primary" }, ei = { class: "tm-cell-sub" }, ti = { "data-label": "执行与阶段" }, ni = { class: "tm-cell-stack" }, ri = { class: "tm-cell-primary" }, ii = {
	key: 0,
	class: "tm-badge__dot"
}, ai = ["title"], oi = { "data-label": "结果摘要" }, si = { key: 0 }, ci = { class: "tm-mono" }, li = { "data-label": "时间" }, ui = { class: "tm-cell-stack" }, di = { class: "tm-cell-sub" }, fi = { class: "tm-cell-sub" }, pi = { "data-label": "操作" }, mi = { class: "tm-row-actions" }, hi = ["disabled", "onClick"], gi = ["disabled", "onClick"], _i = ["onClick"], vi = {
	key: 3,
	class: "tm-cell-sub"
}, yi = /* @__PURE__ */ t({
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
		], T = Object.entries(he).map(([e, t]) => ({
			value: e,
			label: t
		})), A = Object.entries(ye).map(([e, t]) => ({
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
		}), M = g(""), N = g(null), P = g(!1), F = g(!1), I = g(""), L = g([]), R = g(0), z = g({}), K = g(u.joinRequestId || ""), q = g(!!u.joinRequestId), J = g(/* @__PURE__ */ new Set()), Y = g(/* @__PURE__ */ new Set()), X = g(/* @__PURE__ */ new Set()), { widths: ie, total: ae, resize: Z, resizeWithKeyboard: oe } = B({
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
		}), se, Q = null, ce = 0, le = 0;
		function ue() {
			let e = u.teamId, t = le;
			return {
				teamId: e,
				current: () => t === le && e === u.teamId
			};
		}
		function de(e) {
			return `tm-badge--${e}`;
		}
		function $(e, t) {
			let n = z.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let pe = S(() => L.value.length > 0 && L.value.every((e) => J.value.has(e.id))), ve = S(() => !pe.value && L.value.some((e) => J.value.has(e.id))), xe = S(() => J.value.size ? Y.value.size === 0 : L.value.some((e) => !Ee(e))), Se = S(() => {
			let e = J.value.size, t = Y.value.size;
			return e && t ? t === e ? "批量重试发送" : "批量重试处理" : !e && L.value.length && L.value.every(Ee) ? "批量重试发送" : "批量重跑";
		});
		function Ce(e) {
			let t = new Set(J.value), n = new Set(Y.value);
			for (let r of L.value) e ? (t.add(r.id), Ee(r) && n.add(r.id)) : (t.delete(r.id), n.delete(r.id));
			J.value = t, Y.value = n;
		}
		function we(e, t) {
			let n = new Set(J.value), r = new Set(Y.value);
			t ? (n.add(e.id), Ee(e) && r.add(e.id)) : (n.delete(e.id), r.delete(e.id)), J.value = n, Y.value = r;
		}
		function ke() {
			J.value = /* @__PURE__ */ new Set(), Y.value = /* @__PURE__ */ new Set();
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
				label: `邀请状态：${me(j.invitation_state)}`,
				removeLabel: "清除邀请状态筛选"
			}), j.membership_state && e.push({
				key: "membership_state",
				label: `成员状态：${fe(j.membership_state)}`,
				removeLabel: "清除成员状态筛选"
			}), j.execution_status && e.push({
				key: "execution_status",
				label: `执行状态：${_e(j.execution_status)}`,
				removeLabel: "清除执行状态筛选"
			}), j.stage && e.push({
				key: "stage",
				label: `阶段：${be(j.stage)}`,
				removeLabel: "清除阶段筛选"
			}), e;
		}), je = S(() => Ae.value.length > 0);
		function Me(e) {
			e === "q" ? (clearTimeout(se), M.value = "", j.q = "") : e === "join_request_id" ? (j.join_request_id = "", f("clear-join-request")) : e === "invitation_state" ? j.invitation_state = "" : e === "membership_state" ? j.membership_state = "" : e === "execution_status" ? j.execution_status = "" : e === "stage" && (j.stage = ""), j.page = 1, ze();
		}
		function Ne() {
			clearTimeout(se), M.value = "", j.q = "", j.invitation_state = "", j.membership_state = "", j.execution_status = "", j.stage = "", j.join_request_id && (j.join_request_id = "", f("clear-join-request")), j.page = 1, ze();
		}
		function Pe() {
			clearTimeout(se), M.value = "", j.q !== "" && (j.q = "", j.page = 1, ze());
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
			Q?.abort();
			let t = new AbortController();
			Q = t;
			let n = ++ce, r = u.teamId;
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
				if (t.signal.aborted || n !== ce || u.teamId !== r) return;
				if (L.value = e.items, R.value = e.total, K.value) {
					let e = await u.api.getJoinRequest(r, K.value, {
						page: 1,
						page_size: 1
					}, t.signal);
					if (t.signal.aborted || n !== ce) return;
					q.value = ["preparing", ...ge].includes(e.request.status);
				}
				e.facets && Object.keys(e.facets).length > 0 && (z.value = e.facets);
			} catch (r) {
				if (t.signal.aborted || n !== ce) return;
				let i = r instanceof Error ? r.message : "加载邀请与入组记录失败";
				e.silent || (I.value = i);
			} finally {
				Q === t && (Q = null), n === ce && (P.value = !1);
			}
		}
		async function Be(e) {
			if (Ee(e)) return;
			let t = ue(), n = new Set(X.value);
			n.add(e.id), X.value = n;
			try {
				let n = await u.api.continueInvitation(t.teamId, e.id);
				if (!t.current()) return;
				K.value = n.id, q.value = !0, u.callbacks.notify(n.reused ? `已复用当前进行中的入组执行（${e.email_snapshot}）` : `已受理继续加入（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && f("refresh-team");
			} catch (e) {
				if (!t.current()) return;
				u.callbacks.notify(e instanceof Error ? e.message : "继续加入提交失败");
			} finally {
				if (t.current()) {
					let t = new Set(X.value);
					t.delete(e.id), X.value = t;
				}
			}
		}
		async function Ve(e) {
			let t = ue(), n = new Set(X.value);
			n.add(e.id), X.value = n;
			try {
				let n = await u.api.retryInvitation(t.teamId, e.id);
				if (!t.current()) return;
				K.value = n.id, q.value = !0, u.callbacks.notify(n.reused ? `已复用当前活跃执行（${e.email_snapshot}）` : Ee(e) ? `已受理重新发送邀请（${e.email_snapshot}），由对方自行接受` : `已创建重跑任务（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && f("refresh-team");
			} catch (n) {
				if (!t.current()) return;
				u.callbacks.notify(n instanceof Error ? n.message : Ee(e) ? "重试发送提交失败" : "重跑提交失败");
			} finally {
				if (t.current()) {
					let t = new Set(X.value);
					t.delete(e.id), X.value = t;
				}
			}
		}
		async function He() {
			let e = [...J.value];
			if (!e.length || F.value || Y.value.size) return;
			let t = ue();
			F.value = !0;
			try {
				let n = await u.api.continueInvitationsBulk(t.teamId, e);
				if (!t.current()) return;
				K.value = n.id, q.value = !0, u.callbacks.notify(`批量继续加入已持久受理 ${n.counts.unique_count} 项，等待后台逐项处理`), ke(), await ze({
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
			let e = [...J.value];
			if (!e.length || F.value) return;
			let t = Se.value, n = Y.value.size === e.length, r = ue();
			F.value = !0;
			try {
				let i = await u.api.retryInvitationsBulk(r.teamId, e);
				if (!r.current()) return;
				K.value = i.id, q.value = !0, u.callbacks.notify(`${t}已持久受理 ${i.counts.unique_count} 项，${n ? "由对方自行接受邀请" : "等待后台逐项处理"}`), ke(), await ze({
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
		return cr({
			visible: () => u.visible,
			shouldPoll: () => q.value || L.value.some((e) => ge.has(e.latest_execution.status)),
			onPoll: async () => {
				await ze({
					silent: !0,
					includeFacets: 0
				}), f("refresh-team");
			},
			intervalMs: 3e3
		}), i(M, (e) => {
			clearTimeout(se);
			let t = e.trim();
			t !== j.q && (se = setTimeout(() => {
				j.q = t, j.page = 1, ze();
			}, 250));
		}), i(() => u.joinRequestId, (e) => {
			let t = e || "";
			t !== j.join_request_id && (j.join_request_id = t, K.value = t, q.value = !!t, j.page = 1, ze());
		}), i(() => u.teamId, () => {
			le += 1, X.value = /* @__PURE__ */ new Set(), F.value = !1, j.page = 1, ke(), K.value = u.joinRequestId || "", q.value = !!K.value, L.value = [], R.value = 0, z.value = {}, ze();
		}, { immediate: !0 }), i(() => u.visible, (e) => {
			e ? ze() : (Q?.abort(), Q = null, ce += 1, P.value = !1);
		}), ee(() => {
			le += 1, clearTimeout(se), Q?.abort();
		}), t({ refresh: () => ze() }), (t, i) => (n(), D("section", lr, [
			l(G, { filtered: je.value }, {
				actions: r(() => [
					xe.value ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !J.value.size || F.value,
						onClick: i[2] ||= (e) => void He()
					}, _(F.value ? "处理中…" : "批量继续加入"), 9, pr)) : d("", !0),
					y("button", {
						type: "button",
						class: "tm-btn",
						disabled: !J.value.size || F.value,
						onClick: i[3] ||= (e) => void Ue()
					}, _(Se.value), 9, mr),
					y("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: P.value,
						onClick: i[4] ||= (e) => void ze()
					}, _(P.value ? "刷新中…" : "刷新"), 9, hr)
				]),
				default: r(() => [
					y("span", ur, [O(" 共 " + _(R.value.toLocaleString()) + " 条邀请记录 ", 1), J.value.size ? (n(), D("small", dr, "已选 " + _(J.value.size) + " 项", 1)) : d("", !0)]),
					y("div", fr, [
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
			J.value.size ? (n(), D("div", gr, [y("span", _r, "已跨页选中 " + _(J.value.size) + " 条邀请记录", 1), y("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: ke
			}, " 清空选择 ")])) : d("", !0),
			y("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "邀请与入组表格，可横向滚动",
				"aria-busy": P.value
			}, [y("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: h({ "--ui-table-width": `${E(ae)}px` })
			}, [
				i[43] ||= y("caption", { class: "ui-sr-only" }, "工作区邀请记录与入组状态（严格六列）", -1),
				y("colgroup", null, [(n(!0), D(m, null, o(E(ie), (e, t) => (n(), D("col", {
					key: t,
					style: h({ width: `${e}px` })
				}, null, 4))), 128))]),
				y("thead", null, [y("tr", null, [
					y("th", yr, [y("span", br, [y("input", {
						type: "checkbox",
						"aria-label": "全选当前页邀请记录",
						checked: pe.value,
						indeterminate: ve.value,
						disabled: !L.value.length,
						onChange: i[5] ||= (e) => Ce(e.target.checked)
					}, null, 40, xr), i[28] ||= y("span", null, "目标账号", -1)]), l(V, {
						label: "目标账号",
						onStart: i[6] ||= (e) => E(Z)(0, e),
						onNudge: i[7] ||= (e) => E(oe)(0, e)
					})]),
					y("th", Sr, [l(H, {
						label: "业务事实",
						active: !!(j.invitation_state || j.membership_state),
						summary: [j.invitation_state ? E(me)(j.invitation_state) : "", j.membership_state ? E(fe)(j.membership_state) : ""].filter(Boolean).join(" · "),
						open: e.visible && N.value === "business",
						"onUpdate:open": i[12] ||= (e) => N.value = e ? "business" : null
					}, {
						default: r(() => [y("div", Cr, [
							y("label", wr, [i[30] ||= y("span", { class: "tm-field__label" }, "邀请状态", -1), y("select", {
								value: j.invitation_state,
								"aria-label": "筛选邀请状态",
								onChange: i[8] ||= (e) => Fe("invitation_state", e.target.value)
							}, [i[29] ||= y("option", { value: "" }, "全部邀请状态", -1), (n(), D(m, null, o(C, (e) => y("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _($("invitation_state", e.value) === null ? "" : ` (${$("invitation_state", e.value)})`), 9, Er)), 64))], 40, Tr)]),
							y("label", Dr, [i[32] ||= y("span", { class: "tm-field__label" }, "成员状态", -1), y("select", {
								value: j.membership_state,
								"aria-label": "筛选成员状态",
								onChange: i[9] ||= (e) => Fe("membership_state", e.target.value)
							}, [i[31] ||= y("option", { value: "" }, "全部成员状态", -1), (n(), D(m, null, o(w, (e) => y("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _($("membership_state", e.value) === null ? "" : ` (${$("membership_state", e.value)})`), 9, kr)), 64))], 40, Or)]),
							y("div", Ar, [y("button", {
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
						onStart: i[13] ||= (e) => E(Z)(1, e),
						onNudge: i[14] ||= (e) => E(oe)(1, e)
					})]),
					y("th", jr, [l(H, {
						label: "执行与阶段",
						active: !!(j.execution_status || j.stage),
						summary: [j.execution_status ? E(_e)(j.execution_status) : "", j.stage ? E(be)(j.stage) : ""].filter(Boolean).join(" · "),
						open: e.visible && N.value === "execution",
						"onUpdate:open": i[19] ||= (e) => N.value = e ? "execution" : null
					}, {
						default: r(() => [y("div", Mr, [
							y("label", Nr, [i[34] ||= y("span", { class: "tm-field__label" }, "执行状态", -1), y("select", {
								value: j.execution_status,
								"aria-label": "筛选执行状态",
								onChange: i[15] ||= (e) => Ie("execution_status", e.target.value)
							}, [i[33] ||= y("option", { value: "" }, "全部执行状态", -1), (n(!0), D(m, null, o(E(T), (e) => (n(), D("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _($("execution_status", e.value) === null ? "" : ` (${$("execution_status", e.value)})`), 9, Fr))), 128))], 40, Pr)]),
							y("label", Ir, [i[36] ||= y("span", { class: "tm-field__label" }, "当前阶段", -1), y("select", {
								value: j.stage,
								"aria-label": "筛选当前阶段",
								onChange: i[16] ||= (e) => Ie("stage", e.target.value)
							}, [i[35] ||= y("option", { value: "" }, "全部阶段", -1), (n(!0), D(m, null, o(E(A), (e) => (n(), D("option", {
								key: e.value,
								value: e.value
							}, _(e.label) + _($("stage", e.value) === null ? "" : ` (${$("stage", e.value)})`), 9, Rr))), 128))], 40, Lr)]),
							y("div", zr, [y("button", {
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
						onStart: i[20] ||= (e) => E(Z)(2, e),
						onNudge: i[21] ||= (e) => E(oe)(2, e)
					})]),
					y("th", Br, [i[37] ||= O(" 结果摘要 ", -1), l(V, {
						label: "结果摘要",
						onStart: i[22] ||= (e) => E(Z)(3, e),
						onNudge: i[23] ||= (e) => E(oe)(3, e)
					})]),
					y("th", Vr, [i[38] ||= O(" 时间 ", -1), l(V, {
						label: "时间",
						onStart: i[24] ||= (e) => E(Z)(4, e),
						onNudge: i[25] ||= (e) => E(oe)(4, e)
					})]),
					i[39] ||= y("th", { scope: "col" }, "操作", -1)
				])]),
				y("tbody", null, [(n(!0), D(m, null, o(L.value, (t) => (n(), D("tr", {
					key: t.id,
					class: x({ "is-selected": J.value.has(t.id) })
				}, [
					y("td", Hr, [y("div", Ur, [y("input", {
						type: "checkbox",
						style: { "margin-top": "3px" },
						"aria-label": `选择邀请记录 ${t.email_snapshot}`,
						checked: J.value.has(t.id),
						onChange: (e) => we(t, e.target.checked)
					}, null, 40, Wr), y("div", Gr, [y("div", Kr, [y("span", { title: t.email_snapshot || void 0 }, _(t.email_snapshot || t.account?.email || "未返回"), 9, qr)]), y("div", Jr, [t.account?.id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
					}, " #" + _(t.account?.id), 9, Yr)) : (n(), D(m, { key: 1 }, [i[40] ||= y("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), i[41] ||= y("span", null, "非本系统管理", -1)], 64)), t.account?.archived ? (n(), D("span", Xr, "已归档")) : d("", !0)])])])]),
					y("td", Zr, [y("div", Qr, [y("div", $r, [y("span", { class: x(["tm-badge", de(E(Te)(t).tone)]) }, _(E(Te)(t).primary), 3)]), y("div", ei, _(E(Te)(t).secondary), 1)])]),
					y("td", ti, [y("div", ni, [y("div", ri, [y("span", { class: x(["tm-badge", de(E(De)(t).tone)]) }, [E(ge).has(t.latest_execution.status) ? (n(), D("span", ii)) : d("", !0), O(" " + _(E(De)(t).primary), 1)], 2)]), y("div", {
						class: "tm-cell-sub",
						title: E(De)(t).secondary
					}, _(E(De)(t).secondary), 9, ai)])]),
					y("td", oi, [l(W, {
						label: E(Oe)(t).label,
						secondary: E(Oe)(t).secondary,
						tone: E(Oe)(t).tone,
						title: E(Oe)(t).detail || E(Oe)(t).label
					}, k({ _: 2 }, [E(Oe)(t).detail ? {
						name: "details",
						fn: r(() => [t.latest_execution.error_info?.code ? (n(), D("p", si, [i[42] ||= O(" 原因码：", -1), y("span", ci, _(t.latest_execution.error_info?.code), 1)])) : d("", !0), y("p", null, _(E(Oe)(t).detail), 1)]),
						key: "0"
					} : void 0]), 1032, [
						"label",
						"secondary",
						"tone",
						"title"
					])]),
					y("td", li, [y("div", ui, [y("div", di, " 核验于：" + _(t.last_verified_at ? e.callbacks.formatDateTime(t.last_verified_at) : "—"), 1), y("div", fi, " 更新于：" + _(e.callbacks.formatDateTime(t.updated_at)), 1)])]),
					y("td", pi, [y("div", mi, [
						t.actions.continue.enabled && !E(Ee)(t) ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--soft",
							disabled: X.value.has(t.id),
							onClick: (e) => void Be(t)
						}, " 继续加入 ", 8, hi)) : d("", !0),
						t.actions.retry.enabled ? (n(), D("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: X.value.has(t.id),
							onClick: (e) => void Ve(t)
						}, _(E(Ee)(t) ? "重试发送" : "重跑"), 9, gi)) : d("", !0),
						t.actions.view_task.enabled && t.latest_execution.task_id ? (n(), D("button", {
							key: 2,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--ghost",
							onClick: (n) => e.callbacks.openTask(t.latest_execution.task_id, t.latest_execution.run_id)
						}, " 查看任务 ", 8, _i)) : d("", !0),
						(!t.actions.continue.enabled || E(Ee)(t)) && !t.actions.retry.enabled && !(t.actions.view_task.enabled && t.latest_execution.task_id) ? (n(), D("span", vi, " — ")) : d("", !0)
					])])
				], 2))), 128)), L.value.length ? d("", !0) : (n(), v(re, {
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
			], 4)], 8, vr),
			l(ne, {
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
}), bi = ["aria-busy"], xi = { class: "tm-dialog__head" }, Si = { class: "tm-dialog__desc" }, Ci = { class: "tm-cell-stack" }, wi = { class: "tm-field" }, Ti = ["disabled", "aria-describedby"], Ei = ["value", "disabled"], Di = {
	key: 0,
	id: "teamMemberRolesManagerHint",
	class: "tm-field__hint"
}, Oi = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ki = { class: "tm-banner__copy" }, Ai = { class: "tm-dialog__foot" }, ji = { class: "tm-field__hint" }, Mi = { class: "tm-dialog__foot-right" }, Ni = ["disabled"], Pi = /* @__PURE__ */ t({
	__name: "TeamMemberRolesModal",
	props: {
		api: {},
		teamId: {},
		managerAccountId: {},
		members: {},
		open: { type: Boolean },
		visible: { type: Boolean }
	},
	emits: ["close", "accepted"],
	setup(e, { emit: t }) {
		let r = e, s = t, c = g(), l = S(() => r.open && r.visible);
		I(c, () => l.value, () => r.visible);
		let u = g("member"), p = g(!1), h = g(""), v = [
			"owner",
			"admin",
			"member"
		], x = S(() => !!r.managerAccountId && r.members.some((e) => e.account?.id === r.managerAccountId)), C = S(() => r.members.length > 0 && r.members.every(j)), w = S(() => x.value && u.value !== "owner"), te = 0, T = null;
		function O() {
			te += 1, T?.abort(), T = null, p.value = !1, h.value = "";
		}
		i([
			() => r.open,
			() => r.teamId,
			() => r.visible,
			() => r.members
		], () => {
			O();
			let e = r.members[0]?.role;
			u.value = x.value ? "owner" : v.includes(e) ? e : "member";
		}, {
			flush: "sync",
			immediate: !0
		}), ee(O);
		function k() {
			O(), s("close");
		}
		async function A() {
			if (!l.value || p.value || !C.value || w.value) return;
			let e = r.teamId, t = r.members.map((e) => e.id), n = u.value, i = te, a = new AbortController();
			T = a;
			let o = () => i === te && l.value && r.teamId === e && !a.signal.aborted;
			p.value = !0, h.value = "";
			try {
				let i = await r.api.changeMemberRoles(e, {
					member_ids: t,
					role: n
				}, a.signal);
				if (!o()) return;
				s("accepted", i), s("close");
			} catch (e) {
				if (!o()) return;
				h.value = e instanceof Error ? e.message : "角色调整请求提交失败，请重试";
			} finally {
				o() && (p.value = !1), T === a && (T = null);
			}
		}
		function M(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && k();
		}
		return (t, r) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamMemberRolesDialogTitle",
			"aria-busy": p.value,
			onCancel: b(k, ["prevent"]),
			onClick: M
		}, [
			y("div", xi, [y("div", null, [r[1] ||= y("h3", {
				id: "teamMemberRolesDialogTitle",
				class: "tm-dialog__title"
			}, "调整成员角色", -1), y("p", Si, "将调整所选 " + _(e.members.length) + " 名成员的工作区角色。", 1)]), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭角色调整弹窗",
				onClick: k
			}, "×")]),
			y("form", {
				id: "teamMemberRolesForm",
				class: "tm-dialog__body",
				novalidate: "",
				onSubmit: b(A, ["prevent"])
			}, [
				y("div", Ci, [(n(!0), D(m, null, o(e.members, (e) => (n(), D("span", {
					key: e.id,
					class: "tm-cell-sub"
				}, _(e.email || e.remote_user_id || `成员 #${e.id}`) + " · " + _(E(ie)(e.role)), 1))), 128))]),
				y("label", wi, [r[2] ||= y("span", { class: "tm-field__label" }, "目标角色", -1), a(y("select", {
					"onUpdate:modelValue": r[0] ||= (e) => u.value = e,
					name: "member-role-target",
					disabled: p.value,
					"aria-describedby": x.value ? "teamMemberRolesManagerHint" : void 0
				}, [(n(), D(m, null, o(v, (e) => y("option", {
					key: e,
					value: e,
					disabled: x.value && e !== "owner"
				}, _(E(ie)(e)), 9, Ei)), 64))], 8, Ti), [[f, u.value]])]),
				x.value ? (n(), D("p", Di, " 所选成员包含现任管理母号，降级前请先更换管理母号。 ")) : d("", !0),
				r[3] ||= y("p", { class: "tm-field__hint" }, "提交后在任务中心查看每名成员的处理结果，完成后自动刷新成员列表。", -1),
				h.value ? (n(), D("div", Oi, [y("div", ki, _(h.value), 1)])) : d("", !0)
			], 32),
			y("div", Ai, [y("span", ji, _(e.members.length) + " 名成员 → " + _(E(ie)(u.value)), 1), y("div", Mi, [y("button", {
				type: "button",
				class: "tm-btn",
				onClick: k
			}, "取消"), y("button", {
				type: "submit",
				form: "teamMemberRolesForm",
				class: "tm-btn tm-btn--primary",
				disabled: p.value || !C.value || w.value
			}, _(p.value ? "提交中…" : `确认将 ${e.members.length} 名成员设为${E(ie)(u.value)}`), 9, Ni)])])
		], 40, bi));
	}
}), Fi = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, Ii = { class: "ui-list-count" }, Li = { class: "tm-search-box" }, Ri = ["disabled"], zi = ["disabled"], Bi = {
	key: 0,
	class: "ui-list-bulkbar"
}, Vi = { class: "ui-list-bulkbar__count" }, Hi = ["aria-busy"], Ui = {
	scope: "col",
	class: "ui-col-check"
}, Wi = [
	"checked",
	"indeterminate",
	"disabled"
], Gi = { scope: "col" }, Ki = { scope: "col" }, qi = { class: "list-filter-options" }, Ji = [
	"value",
	"checked",
	"onChange"
], Yi = { key: 0 }, Xi = { class: "list-filter-actions" }, Zi = { scope: "col" }, Qi = { class: "list-filter-options" }, $i = { class: "list-filter-option" }, ea = ["checked"], ta = [
	"value",
	"checked",
	"onChange"
], na = { key: 0 }, ra = { class: "list-filter-actions" }, ia = { scope: "col" }, aa = { class: "list-filter-options" }, oa = [
	"value",
	"checked",
	"onChange"
], sa = { key: 0 }, ca = { class: "list-filter-actions" }, la = { scope: "col" }, ua = { scope: "col" }, da = { class: "ui-col-check" }, fa = [
	"aria-label",
	"checked",
	"disabled",
	"title",
	"onChange"
], pa = { "data-label": "成员" }, ma = { class: "tm-cell-stack" }, ha = { class: "tm-cell-primary" }, ga = ["title"], _a = { class: "tm-cell-sub" }, va = { "data-label": "本地账号" }, ya = {
	key: 0,
	class: "tm-cell-stack"
}, ba = { class: "tm-cell-primary" }, xa = ["onClick"], Sa = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Ca = {
	key: 0,
	class: "tm-cell-sub"
}, wa = {
	key: 1,
	class: "tm-cell-stack"
}, Ta = { "data-label": "角色" }, Ea = { "data-label": "成员状态" }, Da = { class: "tm-cell-stack" }, Oa = { class: "tm-cell-primary" }, ka = { class: "tm-cell-sub" }, Aa = { "data-label": "加入时间" }, ja = { class: "ui-time" }, Ma = { "data-label": "最近任务" }, Na = ["onClick"], Pa = {
	key: 1,
	class: "tm-cell-sub"
}, Fa = { "data-label": "操作" }, Ia = { class: "tm-row-actions" }, La = [
	"disabled",
	"title",
	"onClick"
], Ra = ["onClick"], za = ["onClick"], Ba = /* @__PURE__ */ t({
	__name: "TeamMembersTab",
	props: {
		api: {},
		teamId: {},
		team: {},
		visible: { type: Boolean },
		callbacks: {}
	},
	emits: ["role-change-accepted"],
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
		}), A = g(""), M = g(null), N = g(!1), P = g(""), F = g([]), I = g(0), L = g({}), R = g(/* @__PURE__ */ new Set()), z = g([]), W = g(!1), K = S(() => F.value.filter((e) => R.value.has(e.id))), q = S(() => F.value.filter(j)), J = S(() => q.value.length > 0 && q.value.every((e) => R.value.has(e.id))), Y = S(() => !J.value && K.value.length > 0);
		function X() {
			R.value = /* @__PURE__ */ new Set();
		}
		function Z(e) {
			R.value = new Set(e ? q.value.map((e) => e.id) : []);
		}
		function oe(e, t) {
			if (!j(e)) return;
			let n = new Set(R.value);
			t ? n.add(e.id) : n.delete(e.id), R.value = n;
		}
		function se(e) {
			z.value = e.filter(j), W.value = z.value.length > 0;
		}
		function Q(e) {
			X(), u.callbacks.notify(`已受理 ${z.value.length} 名成员的角色调整，可在任务中心查看逐项结果`), f("role-change-accepted", e);
		}
		let { widths: ce, total: le, resize: ue, resizeWithKeyboard: de } = B({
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
		}), pe, me = null, he = 0;
		function ge(e) {
			return `tm-badge--${e}`;
		}
		function _e(e, t) {
			let n = L.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let ve = S(() => {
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
				label: `角色：${ie(k.role)}`,
				removeLabel: "清除角色筛选"
			}), k.membership_state !== "joined") {
				let t = w.find((e) => e.value === k.membership_state)?.label ?? fe(k.membership_state);
				e.push({
					key: "membership_state",
					label: `成员状态：${t}`,
					removeLabel: "恢复默认仅查看已加入"
				});
			}
			return e;
		}), ye = S(() => ve.value.length > 0);
		function be(e) {
			e === "q" ? (clearTimeout(pe), A.value = "", k.q = "") : e === "linked" ? k.linked = "all" : e === "role" ? k.role = "" : e === "membership_state" && (k.membership_state = "joined"), k.page = 1, Oe();
		}
		function xe() {
			clearTimeout(pe), A.value = "", k.q = "", k.role = "", k.membership_state = "joined", k.linked = "all", k.page = 1, Oe();
		}
		function Se(e) {
			k.linked = e, k.page = 1, M.value = null, Oe();
		}
		function Ce(e) {
			k.role = e, k.page = 1, M.value = null, Oe();
		}
		function we(e) {
			k.membership_state = e, k.page = 1, M.value = null, Oe();
		}
		function Te() {
			clearTimeout(pe), A.value = "", k.q !== "" && (k.q = "", k.page = 1, Oe());
		}
		function Ee(e) {
			k.page = e, Oe();
		}
		function De(e) {
			k.page_size = e, k.page = 1, Oe();
		}
		async function Oe(e = {}) {
			if (!u.visible || !u.teamId) return !1;
			me?.abort();
			let t = new AbortController();
			me = t;
			let n = ++he;
			e.silent || (X(), N.value = !0), P.value = "";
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
				return n === he && (F.value = e.items, R.value = new Set(e.items.filter((e) => j(e) && R.value.has(e.id)).map((e) => e.id)), I.value = e.total, e.facets && Object.keys(e.facets).length > 0 && (L.value = e.facets), !0);
			} catch (r) {
				if (t.signal.aborted || n !== he) return !1;
				let i = r instanceof Error ? r.message : "加载工作区成员失败";
				return e.silent || (P.value = i), !1;
			} finally {
				me === t && (me = null), n === he && (N.value = !1);
			}
		}
		return i(A, (e) => {
			clearTimeout(pe);
			let t = e.trim();
			t !== k.q && (pe = setTimeout(() => {
				k.q = t, k.page = 1, W.value = !1, X(), Oe();
			}, 250));
		}), i(() => u.teamId, () => {
			k.page = 1, W.value = !1, z.value = [], X(), F.value = [], I.value = 0, L.value = {}, Oe();
		}, { immediate: !0 }), i(() => u.visible, (e) => {
			e ? Oe() : (me?.abort(), me = null, he += 1, N.value = !1, W.value = !1);
		}), ee(() => {
			clearTimeout(pe), me?.abort();
		}), t({ refresh: (e) => Oe(e) }), (t, i) => (n(), D("section", Fi, [
			l(G, { filtered: ye.value }, {
				actions: r(() => [y("button", {
					type: "button",
					class: "tm-btn",
					disabled: N.value || !K.value.length,
					onClick: i[2] ||= (e) => se(K.value)
				}, " 批量调整角色 ", 8, Ri), y("button", {
					type: "button",
					class: "tm-btn ui-refresh-button",
					disabled: N.value,
					onClick: i[3] ||= (e) => void Oe()
				}, _(N.value ? "刷新中…" : "刷新"), 9, zi)]),
				default: r(() => [
					y("span", Ii, "共 " + _(I.value.toLocaleString()) + " 名成员", 1),
					y("div", Li, [
						i[29] ||= y("svg", {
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
								k.q = A.value.trim(), k.page = 1, Oe();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, A.value]]),
						A.value ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Te
						}, " × ")) : d("", !0)
					]),
					l(U, {
						items: ve.value,
						onRemove: be
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			K.value.length ? (n(), D("div", Bi, [y("span", Vi, "当前页已选 " + _(K.value.length) + " 名成员，翻页或筛选后清空", 1), y("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: X
			}, "清空选择")])) : d("", !0),
			y("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "成员表格，可横向滚动",
				"aria-busy": N.value
			}, [y("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: h({ "--ui-table-width": `${E(le)}px` })
			}, [
				i[39] ||= y("caption", { class: "ui-sr-only" }, "工作区已同步成员列表", -1),
				y("colgroup", null, [(n(!0), D(m, null, o(E(ce), (e, t) => (n(), D("col", {
					key: t,
					style: h({ width: `${e}px` })
				}, null, 4))), 128))]),
				y("thead", null, [y("tr", null, [
					y("th", Ui, [y("input", {
						type: "checkbox",
						"aria-label": "全选当前页可调整角色的成员",
						checked: J.value,
						indeterminate: Y.value,
						disabled: N.value || !q.value.length,
						onChange: i[4] ||= (e) => Z(e.target.checked)
					}, null, 40, Wi)]),
					y("th", Gi, [i[30] ||= O(" 成员 ", -1), l(V, {
						label: "成员",
						onStart: i[5] ||= (e) => E(ue)(1, e),
						onNudge: i[6] ||= (e) => E(de)(1, e)
					})]),
					y("th", Ki, [l(H, {
						label: "本地账号",
						active: k.linked !== "all",
						summary: T.find((e) => e.value === k.linked)?.label,
						open: e.visible && M.value === "linked",
						"onUpdate:open": i[9] ||= (e) => M.value = e ? "linked" : null
					}, {
						default: r(() => [y("fieldset", qi, [i[31] ||= y("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (n(), D(m, null, o(T, (e) => y("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							y("input", {
								type: "radio",
								name: "member-linked",
								value: e.value,
								checked: k.linked === e.value,
								onChange: (t) => Se(e.value)
							}, null, 40, Ji),
							y("span", null, _(e.label), 1),
							_e("linked", e.value) === null ? d("", !0) : (n(), D("small", Yi, _(_e("linked", e.value)), 1))
						])), 64))]), y("div", Xi, [y("button", {
							type: "button",
							onClick: i[7] ||= (e) => Se("all")
						}, "重置"), y("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[8] ||= (e) => M.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "本地账号",
						onStart: i[10] ||= (e) => E(ue)(2, e),
						onNudge: i[11] ||= (e) => E(de)(2, e)
					})]),
					y("th", Zi, [l(H, {
						label: "角色",
						active: !!k.role,
						summary: k.role ? E(ie)(k.role) : "",
						open: e.visible && M.value === "role",
						"onUpdate:open": i[15] ||= (e) => M.value = e ? "role" : null
					}, {
						default: r(() => [y("fieldset", Qi, [
							i[33] ||= y("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
							y("label", $i, [y("input", {
								type: "radio",
								name: "member-role",
								value: "",
								checked: !k.role,
								onChange: i[12] ||= (e) => Ce("")
							}, null, 40, ea), i[32] ||= y("span", null, "全部角色", -1)]),
							(n(), D(m, null, o(C, (e) => y("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								y("input", {
									type: "radio",
									name: "member-role",
									value: e.value,
									checked: k.role === e.value,
									onChange: (t) => Ce(e.value)
								}, null, 40, ta),
								y("span", null, _(e.label), 1),
								_e("role", e.value) === null ? d("", !0) : (n(), D("small", na, _(_e("role", e.value)), 1))
							])), 64))
						]), y("div", ra, [y("button", {
							type: "button",
							onClick: i[13] ||= (e) => Ce("")
						}, "清除"), y("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[14] ||= (e) => M.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "角色",
						onStart: i[16] ||= (e) => E(ue)(3, e),
						onNudge: i[17] ||= (e) => E(de)(3, e)
					})]),
					y("th", ia, [l(H, {
						label: "成员状态",
						active: k.membership_state !== "joined",
						summary: w.find((e) => e.value === k.membership_state)?.label,
						open: e.visible && M.value === "membership_state",
						"onUpdate:open": i[20] ||= (e) => M.value = e ? "membership_state" : null
					}, {
						default: r(() => [y("fieldset", aa, [i[34] ||= y("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (n(), D(m, null, o(w, (e) => y("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							y("input", {
								type: "radio",
								name: "member-state",
								value: e.value,
								checked: k.membership_state === e.value,
								onChange: (t) => we(e.value)
							}, null, 40, oa),
							y("span", null, _(e.label), 1),
							_e("membership_state", e.value) === null ? d("", !0) : (n(), D("small", sa, _(_e("membership_state", e.value)), 1))
						])), 64))]), y("div", ca, [y("button", {
							type: "button",
							onClick: i[18] ||= (e) => we("joined")
						}, "恢复已加入"), y("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[19] ||= (e) => M.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(V, {
						label: "成员状态",
						onStart: i[21] ||= (e) => E(ue)(4, e),
						onNudge: i[22] ||= (e) => E(de)(4, e)
					})]),
					y("th", la, [i[35] ||= O(" 加入时间 ", -1), l(V, {
						label: "加入时间",
						onStart: i[23] ||= (e) => E(ue)(5, e),
						onNudge: i[24] ||= (e) => E(de)(5, e)
					})]),
					y("th", ua, [i[36] ||= O(" 最近任务 ", -1), l(V, {
						label: "最近任务",
						onStart: i[25] ||= (e) => E(ue)(6, e),
						onNudge: i[26] ||= (e) => E(de)(6, e)
					})]),
					i[37] ||= y("th", { scope: "col" }, "操作", -1)
				])]),
				y("tbody", null, [(n(!0), D(m, null, o(F.value, (t) => (n(), D("tr", { key: t.id }, [
					y("td", da, [y("input", {
						type: "checkbox",
						"aria-label": `选择成员 ${t.email || t.remote_user_id || t.id}`,
						checked: R.value.has(t.id),
						disabled: N.value || !E(j)(t),
						title: E(j)(t) ? void 0 : "仅已加入且具有远端用户标识的成员可调整角色",
						onChange: (e) => oe(t, e.target.checked)
					}, null, 40, fa)]),
					y("td", pa, [y("div", ma, [y("div", ha, [y("span", { title: t.email || void 0 }, _(t.email || "未返回"), 9, ga)]), y("div", _a, _(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
					y("td", va, [t.account ? (n(), D("div", ya, [y("div", ba, [y("button", {
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
					}, " #" + _(t.account.id), 9, xa), t.account.archived ? (n(), D("span", Sa, "已归档")) : d("", !0)]), t.account.email && t.account.email !== t.email ? (n(), D("div", Ca, _(t.account.email), 1)) : d("", !0)])) : (n(), D("div", wa, [...i[38] ||= [y("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), y("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
					y("td", Ta, [y("span", { class: x(["tm-badge", ge(E(ae)(t.role))]) }, _(E(ie)(t.role)), 3)]),
					y("td", Ea, [y("div", Da, [y("div", Oa, [y("span", { class: x(["tm-badge", ge(E($)(t.membership_state))]) }, _(E(fe)(t.membership_state)), 3)]), y("div", ka, _(t.last_verified_at ? `核验 ${e.callbacks.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
					y("td", Aa, [y("span", ja, _(t.joined_at ? e.callbacks.formatDateTime(t.joined_at) : "未返回"), 1)]),
					y("td", Ma, [t.latest_task?.task_id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openTask(t.latest_task.task_id, t.latest_task?.run_id)
					}, " 任务 #" + _(t.latest_task?.task_id), 9, Na)) : (n(), D("span", Pa, "—"))]),
					y("td", Fa, [y("div", Ia, [
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: N.value || !E(j)(t),
							title: E(j)(t) ? "调整此成员的工作区角色" : "仅已加入且具有远端用户标识的成员可调整角色",
							onClick: (e) => se([t])
						}, " 调整角色 ", 8, La),
						t.account ? (n(), D("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
						}, " 查看本地账号 ", 8, Ra)) : d("", !0),
						t.latest_task?.task_id ? (n(), D("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => e.callbacks.openTask(t.latest_task.task_id, t.latest_task?.run_id)
						}, " 查看任务 ", 8, za)) : d("", !0)
					])])
				]))), 128)), F.value.length ? d("", !0) : (n(), v(re, {
					key: 0,
					colspan: 8,
					loading: N.value,
					error: P.value,
					"loading-title": "正在加载工作区成员",
					"loading-text": "读取已同步的工作区成员与本地账号关联关系",
					"error-title": "加载工作区成员失败",
					title: ye.value ? "没有匹配的成员记录" : "暂无已同步成员",
					text: ye.value ? "可调整搜索词或筛选条件后重新查询。" : "点击上方「同步」从工作区拉取最新成员名单。",
					"retry-label": "重试",
					onRetry: i[27] ||= (e) => void Oe()
				}, {
					default: r(() => [!N.value && !P.value && ye.value ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: xe
					}, " 清除筛选条件 ")) : d("", !0)]),
					_: 1
				}, 8, [
					"loading",
					"error",
					"title",
					"text"
				]))])
			], 4)], 8, Hi),
			l(ne, {
				page: k.page,
				size: k.page_size,
				total: I.value,
				busy: N.value,
				label: "成员列表分页",
				"onUpdate:page": Ee,
				"onUpdate:size": De
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy"
			]),
			l(Pi, {
				api: e.api,
				"team-id": e.teamId,
				"manager-account-id": e.team?.manager_account.id,
				members: z.value,
				open: W.value,
				visible: e.visible,
				onClose: i[28] ||= (e) => W.value = !1,
				onAccepted: Q
			}, null, 8, [
				"api",
				"team-id",
				"manager-account-id",
				"members",
				"open",
				"visible"
			])
		]));
	}
}), Va = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, Ha = ["disabled"], Ua = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Wa = { class: "tm-banner__copy" }, Ga = { class: "tm-row-actions" }, Ka = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, qa = { class: "tm-banner__copy" }, Ja = { key: 0 }, Ya = { key: 1 }, Xa = { class: "tm-row-actions" }, Za = ["aria-label"], Qa = ["disabled"], $a = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, eo = { class: "tm-banner__copy" }, to = { class: "tm-row-actions" }, no = ["disabled"], ro = {
	key: 3,
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, io = { class: "tm-hero-top" }, ao = { class: "tm-hero-title-group" }, oo = { class: "tm-hero-heading" }, so = { class: "tm-hero-name-row" }, co = {
	key: 0,
	class: "tm-cell-sub"
}, lo = { class: "tm-hero-meta-row" }, uo = {
	key: 0,
	class: "tm-availability-reason"
}, fo = { class: "tm-hero-meta-row" }, po = { class: "tm-mono" }, mo = { key: 1 }, ho = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, go = { class: "tm-hero-actions" }, _o = ["disabled", "title"], vo = ["disabled", "title"], yo = ["disabled"], bo = { class: "tm-inline-menu" }, xo = { class: "tm-inline-menu__panel" }, So = ["disabled"], Co = { class: "tm-facts-grid" }, wo = { class: "tm-fact-tile" }, To = { class: "tm-fact-tile" }, Eo = { class: "tm-fact-tile" }, Do = { class: "tm-fact-tile__value" }, Oo = { class: "tm-fact-tile" }, ko = { class: "tm-fact-tile__value" }, Ao = {
	key: 0,
	class: "tm-badge__dot"
}, jo = { class: "tm-fact-tile__sub" }, Mo = { class: "tm-seat-meter" }, No = { class: "tm-seat-meter__head" }, Po = { class: "tm-seat-meter__foot" }, Fo = { class: "tm-seat-meter__foot" }, Io = {
	key: 4,
	class: "tm-hero-card",
	"aria-busy": "true"
}, Lo = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, Ro = { class: "tm-tabs" }, zo = ["aria-selected"], Bo = { class: "tm-tab-count" }, Vo = ["aria-selected"], Ho = { class: "tm-tab-count" }, Uo = {
	key: 5,
	class: "tm-banner tm-banner--info",
	"aria-label": "本页提交的工作区任务",
	"aria-live": "polite"
}, Wo = { class: "tm-banner__copy" }, Go = ["onClick"], Ko = {
	key: 0,
	class: "tm-cell-sub"
}, qo = /* @__PURE__ */ t({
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
		]), j = S(() => k.value.some((e) => !A.has(e.status))), M = g(!1), N = null, P = null, F = 0, I = S(() => l.value?.team ?? null), L = S(() => l.value?.actions ?? null), B = S(() => l.value?.permission_verified_at ?? null);
		function V(e) {
			return `tm-badge--${e}`;
		}
		let H = S(() => {
			if (!I.value || !L.value) return !1;
			let e = L.value.join.reason_code;
			return e === "team_permission_denied" || e === "team_auth_required";
		}), U = S(() => L.value?.join.reason_code ? q(L.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), ne = S(() => {
			let e = L.value?.join;
			return !e || !e.enabled && e.reason_code !== "team_limit_required";
		}), W = S(() => {
			let e = L.value?.join;
			return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : q(e.reason_code) : "正在读取工作区操作状态";
		}), G = S(() => L.value?.invite_external), re = S(() => {
			let e = G.value;
			return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : q(e.reason_code) : "正在读取外部邀请操作状态";
		}), K = S(() => p.value || !I.value || I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? !0 : L.value ? !L.value.sync.enabled : !1), X = S(() => I.value ? we(I.value) : null);
		function Z() {
			let e = C.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function de(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || Z();
		}
		async function fe(e = {}) {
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
			if (I.value && !K.value) {
				p.value = !0;
				try {
					let e = await a.api.syncTeam(I.value.id);
					be(e, "同步工作区"), a.callbacks.notify(e.reused ? "当前已有进行中的同步任务，正在追踪进度" : "已启动工作区同步任务"), await fe({ silent: !0 });
				} catch (e) {
					a.callbacks.notify(e instanceof Error ? e.message : "同步任务提交失败");
				} finally {
					p.value = !1;
				}
			}
		}
		async function pe() {
			if (I.value && !b.value) {
				Z(), b.value = !0;
				try {
					let e = await a.api.reverifyTeam(I.value.id);
					be(e, "核验管理权限"), a.callbacks.notify("已提交管理权限重新核验任务"), e.task_id && await fe({ silent: !0 });
				} catch (e) {
					a.callbacks.notify(e instanceof Error ? e.message : "重新核验权限提交失败");
				} finally {
					b.value = !1;
				}
			}
		}
		function me() {
			I.value && (Z(), a.callbacks.openTasksForTeam(I.value.id, J(I.value)));
		}
		function he() {
			I.value && (Z(), c("open-edit", I.value));
		}
		function ge() {
			I.value && (Z(), c("open-change-manager", I.value));
		}
		function ye() {
			fe({ silent: !1 }), a.section === "members" ? te.value?.refresh() : T.value?.refresh();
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
			be(e, "调整成员角色"), fe({ silent: !0 });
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
					let r = await R.detail(e.receipt.task_id, t.signal);
					if (t.signal.aborted || n !== a.teamId) return;
					let i = r.task.runs?.find((t) => z(t.id, e.receipt.run_id)), o = z(r.task.last_run_id, e.receipt.run_id), s = i?.status || (o ? r.task.status : null);
					s && (e.status = s), e.progressError = "";
				} catch (r) {
					if (t.signal.aborted || n !== a.teamId) return;
					e.progressError = r instanceof Error ? r.message : "读取任务进度失败";
				}
			})), P === t && (P = null);
		}
		return cr({
			visible: () => a.visible,
			shouldPoll: () => je(I.value) || j.value || M.value,
			onPoll: async () => {
				let e = a.teamId;
				if (M.value = !0, await Se(), a.teamId !== e) return;
				let t = await fe({ silent: !0 }), n = !0;
				a.section === "members" && (n = !!await te.value?.refresh({ silent: !0 })), a.teamId === e && (M.value = !t || !n);
			},
			intervalMs: 3e3
		}), i(() => a.teamId, () => {
			l.value = null, P?.abort(), k.value = [], M.value = !1, f.value = "", fe();
		}, { immediate: !0 }), s(() => {
			document.addEventListener("click", de);
		}), i(() => a.visible, (e) => {
			e ? fe() : (N?.abort(), P?.abort(), N = null, F += 1, u.value = !1);
		}), ee(() => {
			N?.abort(), P?.abort(), document.removeEventListener("click", de);
		}), t({
			refresh: (e) => fe(e),
			refreshAll: ye,
			updateTeamSnapshot: (e) => {
				l.value && l.value.team.id === e.id && (l.value = {
					...l.value,
					team: e
				}), fe({ silent: !0 });
			}
		}), (t, r) => (n(), D("div", {
			ref_key: "rootRef",
			ref: C,
			class: "tm-root"
		}, [
			y("nav", Va, [y("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: r[0] ||= (e) => c("back")
			}, " ← 返回工作区列表 "), y("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: u.value,
				onClick: ye
			}, _(u.value ? "刷新中…" : "刷新详情"), 9, Ha)]),
			f.value && !I.value ? (n(), D("div", Ua, [y("div", Wa, [r[14] ||= y("strong", null, "加载工作区详情失败：", -1), y("span", null, _(f.value), 1)]), y("div", Ga, [y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: r[1] ||= (e) => void fe()
			}, "重试")])])) : d("", !0),
			I.value && I.value.last_sync_status === "failed" ? (n(), D("div", Ka, [y("div", qa, [
				r[15] ||= y("strong", null, "最近一次同步失败：", -1),
				y("span", null, _(E(ue)(I.value)), 1),
				I.value.last_synced_at ? (n(), D("span", Ja, " 以下展示历史成员快照（" + _(e.callbacks.formatDateTime(I.value.last_synced_at)) + "）。 ", 1)) : (n(), D("span", Ya, "暂无成功同步的成员快照。"))
			]), y("div", Xa, [I.value.latest_sync_task?.task_id ? (n(), D("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--sm",
				"aria-label": `查看最近同步任务 #${I.value.latest_sync_task.task_id}`,
				onClick: r[2] ||= (t) => e.callbacks.openTask(I.value.latest_sync_task.task_id, I.value.latest_sync_task.run_id)
			}, " 查看同步任务 #" + _(I.value.latest_sync_task.task_id), 9, Za)) : d("", !0), y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: K.value,
				onClick: r[3] ||= (e) => void $()
			}, " 立即重新同步 ", 8, Qa)])])) : d("", !0),
			I.value && H.value ? (n(), D("div", $a, [y("div", eo, [r[16] ||= y("strong", null, "管理权限异常：", -1), y("span", null, _(U.value), 1)]), y("div", to, [y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: b.value || (L.value ? !L.value.reverify.enabled : !1),
				onClick: r[4] ||= (e) => void pe()
			}, _(b.value ? "核验提交中…" : "重新核验权限"), 9, no), y("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: ge
			}, " 更换管理母号 ")])])) : d("", !0),
			I.value ? (n(), D("section", ro, [y("div", io, [y("div", ao, [y("div", {
				class: "tm-workspace-avatar tm-workspace-avatar--lg",
				style: h({ "--tm-hue": String(E(ke)(I.value.workspace_id)) }),
				"aria-hidden": "true"
			}, _(E(Ae)(E(J)(I.value))), 5), y("div", oo, [
				y("div", so, [
					y("h2", null, _(E(J)(I.value)), 1),
					y("span", { class: x(["tm-badge", V(E(ce)(I.value.availability?.status))]) }, _(E(Q)(I.value.availability?.status)), 3),
					I.value.display_name && I.value.name && I.value.display_name !== I.value.name ? (n(), D("span", co, " 原名：" + _(I.value.name), 1)) : d("", !0),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--ghost tm-btn--sm",
						title: "编辑工作区备注别名与本地人数上限",
						onClick: he
					}, " 编辑别名与上限 ")
				]),
				y("div", lo, [E(le)(I.value) ? (n(), D("span", uo, _(E(le)(I.value)), 1)) : d("", !0), y("span", null, " 可用性核验：" + _(I.value.availability?.checked_at ? e.callbacks.formatDateTime(I.value.availability.checked_at) : "待核验"), 1)]),
				y("div", fo, [
					y("span", po, _(I.value.workspace_id), 1),
					r[18] ||= y("span", null, "·", -1),
					y("span", null, [r[17] ||= O(" 管理母号： ", -1), I.value.manager_account.id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn",
						onClick: r[5] ||= (t) => e.callbacks.openAccountDetail(I.value.manager_account.id)
					}, _(I.value.manager_account.email || `#${I.value.manager_account.id}`), 1)) : (n(), D("span", mo, _(I.value.manager_account.email || "—"), 1))]),
					y("span", { class: x(["tm-badge", V(E(ae)(I.value.role))]) }, _(E(ie)(I.value.role)), 3),
					I.value.manager_account.archived ? (n(), D("span", ho, "已归档")) : d("", !0),
					r[19] ||= y("span", null, "·", -1),
					y("span", null, " 权限核验：" + _(B.value ? e.callbacks.formatDateTime(B.value) : "待核验"), 1)
				])
			])]), y("div", go, [
				y("button", {
					type: "button",
					class: "tm-btn tm-btn--primary",
					disabled: ne.value,
					title: W.value,
					onClick: r[6] ||= (e) => c("open-join", I.value)
				}, " 加入账号 ", 8, _o),
				y("button", {
					type: "button",
					class: "tm-btn",
					disabled: !G.value?.enabled,
					title: re.value,
					onClick: r[7] ||= (e) => c("open-external-invite", I.value)
				}, " 邀请外部账号 ", 8, vo),
				y("button", {
					type: "button",
					class: "tm-btn",
					disabled: K.value,
					title: "同步工作区成员、邀请与席位",
					onClick: r[8] ||= (e) => void $()
				}, _(p.value || I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? "同步中…" : "同步"), 9, yo),
				y("details", bo, [r[20] ||= y("summary", { "aria-label": "工作区更多操作" }, "···", -1), y("div", xo, [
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
					}, _(b.value ? "权限核验提交中…" : "重新核验权限"), 9, So)
				])])
			])]), y("div", Co, [
				y("div", wo, [
					r[21] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "已确认成员")], -1),
					y("div", { class: x(["tm-fact-tile__value", { "is-null": I.value.confirmed_member_count === null }]) }, _(E(Ce)(I.value.confirmed_member_count, "待同步")), 3),
					r[22] ||= y("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
				]),
				y("div", To, [
					r[23] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "待接受邀请")], -1),
					y("div", { class: x(["tm-fact-tile__value", { "is-null": I.value.pending_invite_count === null }]) }, _(E(Ce)(I.value.pending_invite_count, "待同步")), 3),
					r[24] ||= y("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
				]),
				y("div", Eo, [
					r[25] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "本系统处理中")], -1),
					y("div", Do, _(E(Ce)(I.value.processing_count, "—")), 1),
					r[26] ||= y("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
				]),
				y("div", Oo, [
					r[27] ||= y("div", { class: "tm-fact-tile__label" }, [y("span", null, "同步状态")], -1),
					y("div", ko, [y("span", { class: x(["tm-badge", V(E(se)(I.value.last_sync_status))]) }, [I.value.last_sync_status === "queued" || I.value.last_sync_status === "running" ? (n(), D("span", Ao)) : d("", !0), O(" " + _(E(oe)(I.value.last_sync_status)), 1)], 2)]),
					y("div", jo, _(I.value.last_synced_at ? e.callbacks.formatDateTime(I.value.last_synced_at) : "待同步"), 1)
				]),
				y("div", Mo, [
					y("div", No, [r[28] ||= y("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), X.value ? (n(), D("span", {
						key: 0,
						class: x(["tm-badge", V(X.value.tone)])
					}, " 加入前核算容量 ", 2)) : d("", !0)]),
					y("div", Po, [y("span", null, " 已占待预检 / 有效上限 " + _(E(Ce)(E(Y)(I.value), "未设置")), 1), r[29] ||= y("span", null, " 可用余量待预检 ", -1)]),
					y("div", Fo, [y("span", null, "已购 " + _(E(Ce)(I.value.purchased_seats, "未返回", " 席")), 1), y("span", null, "本地上限 " + _(E(Ce)(I.value.planned_member_limit, "未设置", " 人")), 1)])
				])
			])])) : u.value ? (n(), D("section", Io, [...r[30] ||= [y("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [y("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), y("strong", null, "正在加载工作区详情…")], -1)]])) : d("", !0),
			y("div", Lo, [y("div", Ro, [y("button", {
				type: "button",
				role: "tab",
				class: x(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: r[10] ||= (e) => c("update:section", "members")
			}, [r[31] ||= y("span", null, "成员", -1), y("span", Bo, _(I.value ? E(Ce)(I.value.confirmed_member_count, "待同步") : "—"), 1)], 10, zo), y("button", {
				type: "button",
				role: "tab",
				class: x(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: r[11] ||= (e) => c("update:section", "invitations")
			}, [r[32] ||= y("span", null, "邀请", -1), y("span", Ho, [I.value ? (n(), D(m, { key: 0 }, [O(_((I.value.processing_count ?? 0) > 0 ? `${E(Ce)(I.value.pending_invite_count, "待同步")} · 处理中 ${I.value.processing_count}` : E(Ce)(I.value.pending_invite_count, "待同步")), 1)], 64)) : (n(), D(m, { key: 1 }, [O("—")], 64))])], 10, Vo)])]),
			k.value.length ? (n(), D("div", Uo, [y("div", Wo, [(n(!0), D(m, null, o(k.value, (t) => (n(), D("div", {
				key: `${t.receipt.task_id}:${t.receipt.run_id}`,
				class: "tm-row-actions"
			}, [
				y("span", null, _(t.label), 1),
				y("span", { class: x(["tm-badge", V(E(ve)(t.status))]) }, _(E(_e)(t.status)), 3),
				y("button", {
					type: "button",
					class: "tm-link-btn",
					onClick: (n) => e.callbacks.openTask(t.receipt.task_id, t.receipt.run_id)
				}, " 查看任务 #" + _(t.receipt.task_id) + " 及逐项结果 ", 9, Go),
				t.progressError ? (n(), D("span", Ko, "任务进度暂不可读取，" + _(t.progressError), 1)) : d("", !0)
			]))), 128))])])) : d("", !0),
			e.section === "members" ? (n(), v(Ba, {
				key: 6,
				ref_key: "membersTabRef",
				ref: te,
				api: e.api,
				"team-id": e.teamId,
				team: I.value,
				visible: e.visible && e.section === "members",
				callbacks: e.callbacks,
				onRoleChangeAccepted: xe
			}, null, 8, [
				"api",
				"team-id",
				"team",
				"visible",
				"callbacks"
			])) : (n(), v(yi, {
				key: 7,
				ref_key: "invitationsTabRef",
				ref: T,
				api: e.api,
				"team-id": e.teamId,
				visible: e.visible && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: r[12] ||= (e) => void fe({ silent: !0 }),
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
}), Jo = ["aria-busy"], Yo = { class: "tm-dialog__head" }, Xo = { class: "tm-dialog__desc" }, Zo = { class: "tm-mono" }, Qo = ["disabled"], $o = { class: "tm-banner tm-banner--info" }, es = { class: "tm-banner__copy" }, ts = { class: "tm-field" }, ns = ["placeholder", "disabled"], rs = { class: "tm-field__hint" }, is = { class: "tm-field" }, as = ["disabled"], os = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, ss = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, cs = { class: "tm-banner__copy" }, ls = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, us = { class: "tm-field__hint" }, ds = { class: "tm-dialog__foot-right" }, fs = ["disabled"], ps = ["disabled"], ms = /* @__PURE__ */ t({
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
		I(c, () => s.value, () => r.visible);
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
				if (e instanceof F) {
					if (e.code === "team_revision_conflict" || e.code === "revision_conflict" || e.status === 409) {
						h.value = !0, p.value = "工作区状态已变更（版本冲突），请关闭后刷新最新信息再重新编辑", o("conflict");
						return;
					}
					p.value = e.message || q(e.code);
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
		}, [y("div", Yo, [y("div", null, [
			r[3] ||= y("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			r[4] ||= y("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			y("p", Xo, [e.team ? (n(), D(m, { key: 0 }, [
				r[2] ||= O(" 工作区：", -1),
				y("strong", Zo, _(e.team.workspace_id), 1),
				O(" · 远端名称「" + _(e.team.name || "未返回") + "」 ", 1)
			], 64)) : d("", !0)])
		]), y("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: f.value,
			onClick: E
		}, " × ", 8, Qo)]), y("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: b(T, ["prevent"])
		}, [
			y("div", $o, [y("div", es, [
				y("span", null, [r[5] ||= O(" 当前远端已购席位：", -1), y("strong", null, _(x.value), 1)]),
				r[6] ||= y("span", null, "·", -1),
				r[7] ||= y("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			y("label", ts, [
				r[8] ||= y("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				a(y("input", {
					"onUpdate:modelValue": r[0] ||= (e) => l.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: f.value
				}, null, 8, ns), [[te, l.value]]),
				y("span", rs, " 留空将清除自定义别名，恢复展示远端工作区名称「" + _(e.team?.name || "未返回") + "」。 ", 1)
			]),
			y("label", is, [
				r[9] ||= y("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				a(y("input", {
					"onUpdate:modelValue": r[1] ||= (e) => u.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: f.value
				}, null, 8, as), [[te, u.value]]),
				r[10] ||= y("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (n(), D("div", os, [...r[11] ||= [y("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : d("", !0),
			p.value ? (n(), D("div", ss, [y("div", cs, _(p.value), 1)])) : d("", !0),
			y("div", ls, [y("span", us, [e.team ? (n(), D(m, { key: 0 }, [O("当前修订版本 v" + _(e.team.revision), 1)], 64)) : d("", !0)]), y("div", ds, [y("button", {
				type: "button",
				class: "tm-btn",
				disabled: f.value,
				onClick: E
			}, _(h.value ? "关闭并刷新" : "取消"), 9, fs), y("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: f.value || !e.team
			}, _(f.value ? "保存中…" : "保存修改"), 9, ps)])])
		], 32)], 40, Jo));
	}
}), hs = ["aria-busy"], gs = { class: "tm-dialog__head" }, _s = { class: "tm-dialog__desc" }, vs = { class: "tm-field" }, ys = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], bs = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, xs = { class: "tm-banner__copy" }, Ss = { class: "tm-dialog__foot" }, Cs = { class: "tm-dialog__foot-right" }, ws = ["disabled"], Ts = /* @__PURE__ */ t({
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
		I(s, () => c.value, () => r.visible);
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
				f.value = e instanceof Error ? e.message : "外部邀请请求提交失败，请重试", p.value = e instanceof F && e.field === "email";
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
			y("div", gs, [y("div", null, [
				r[1] ||= y("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				r[2] ||= y("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				y("p", _s, [e.team ? (n(), D(m, { key: 0 }, [O("邀请加入「" + _(E(J)(e.team)) + "」", 1)], 64)) : d("", !0)])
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
				y("label", vs, [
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
					}, null, 8, ys), [[te, l.value]]),
					r[4] ||= y("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				f.value ? (n(), D("div", bs, [y("div", xs, _(f.value), 1)])) : d("", !0)
			], 32),
			y("div", Ss, [r[6] ||= y("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), y("div", Cs, [y("button", {
				type: "button",
				class: "tm-btn",
				onClick: w
			}, "取消"), y("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: u.value || !e.team
			}, _(u.value ? "提交中…" : "发送邀请"), 9, ws)])])
		], 40, hs));
	}
}), Es = ["aria-busy"], Ds = { class: "tm-dialog__head" }, Os = { class: "tm-dialog__kicker" }, ks = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, As = { class: "tm-mono" }, js = { class: "tm-dialog__desc" }, Ms = { class: "tm-mono" }, Ns = ["disabled"], Ps = {
	key: 0,
	class: "tm-dialog__body"
}, Fs = {
	key: 0,
	class: "tm-field"
}, Is = ["value", "disabled"], Ls = { value: "" }, Rs = ["value"], zs = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Bs = { class: "tm-banner__copy" }, Vs = {
	key: 1,
	class: "tm-banner tm-banner--info",
	role: "status"
}, Hs = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Us = { class: "tm-banner__copy" }, Ws = { class: "tm-field" }, Gs = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Ks = { class: "tm-field__label" }, qs = { class: "tm-field__hint" }, Js = { class: "tm-preview-grid" }, Ys = { class: "tm-preview-stat is-highlight" }, Xs = { class: "tm-preview-stat" }, Zs = { class: "tm-preview-stat" }, Qs = { class: "tm-preview-stat" }, $s = { class: "tm-preview-stat" }, ec = { class: "tm-preview-stat" }, tc = { class: "tm-preview-stat" }, nc = { class: "tm-seat-meter__head" }, rc = { class: "tm-badge tm-badge--neutral" }, ic = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, ac = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, oc = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, sc = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, cc = ["disabled"], lc = ["disabled"], uc = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, dc = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, fc = { class: "tm-banner__copy" }, pc = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, mc = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, hc = {
	key: 4,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, gc = { class: "tm-banner__copy" }, _c = {
	key: 5,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, vc = { class: "tm-banner__copy" }, yc = {
	key: 1,
	class: "tm-dialog__body"
}, bc = { class: "tm-preview-grid" }, xc = { class: "tm-preview-stat" }, Sc = { class: "tm-preview-stat is-highlight" }, Cc = { class: "tm-preview-stat" }, wc = { class: "tm-preview-stat" }, Tc = { class: "tm-preview-stat" }, Ec = ["disabled"], Dc = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Oc = { class: "tm-banner__copy" }, kc = ["aria-busy"], Ac = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, jc = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Mc = { class: "tm-cell-primary" }, Nc = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Pc = { class: "tm-cell-sub" }, Fc = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, Ic = ["onClick"], Lc = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Rc = ["disabled"], zc = { class: "tm-field__hint tm-tabular" }, Bc = ["disabled"], Vc = { class: "tm-dialog__foot" }, Hc = { class: "tm-dialog__foot-right" }, Uc = ["disabled"], Wc = ["disabled"], Gc = { class: "tm-field__hint" }, Kc = { class: "tm-dialog__foot-right" }, qc = /* @__PURE__ */ t({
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
		I(c, () => r.open && r.visible, () => r.visible);
		let l = g("preview"), u = g([]), f = g(!1), p = g(""), v = g(""), C = g(null), w = g(null), T = g(!1), k = g(""), A = g(""), j = g(!1), M = g(""), N = g(!1), P = g(""), L = g(""), R = g(null), z = g(null), B = g(!1), V = g(""), H = null, U = null, ne = null, W = null, G = 0, re = S(() => r.open && r.visible), K = S(() => !r.initialTeam), J = S(() => C.value?.id || v.value || r.target?.targetTeamId || ""), Y = S(() => w.value?.counts.eligible_count ?? 0), X = S(() => N.value || j.value || T.value || !C.value || !w.value ? !1 : w.value.capacity.can_submit && Y.value > 0), ie = S(() => {
			let e = w.value?.capacity;
			return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
		}), ae = S(() => {
			let e = w.value?.capacity;
			if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
			let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
			return Math.min(Math.max(0, 100 - ie.value), Math.max(0, t));
		}), Z = S(() => {
			let e = w.value?.capacity;
			return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
		}), oe = S(() => {
			let e = w.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
			return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
		}), se = S(() => {
			let e = w.value?.capacity;
			return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
		}), Q = S(() => z.value?.page ?? 1), ce = S(() => Math.max(1, Math.ceil((z.value?.total ?? R.value?.counts.unique_count ?? 0) / (z.value?.page_size ?? 20))));
		function le(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function ue() {
			H && (H.abort(), H = null, f.value = !1), U && (U.abort(), U = null, T.value = !1), ne && (ne.abort(), ne = null, B.value = !1), W && (W.abort(), W = null, j.value = !1);
		}
		function de() {
			G++, ue(), l.value = "preview", u.value = [], f.value = !1, p.value = "", v.value = "", C.value = null, w.value = null, T.value = !1, k.value = "", A.value = "", j.value = !1, M.value = "", N.value = !1, P.value = "", L.value = "", R.value = null, z.value = null, B.value = !1, V.value = "";
		}
		function fe() {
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
			let t = fe();
			if (!re.value || !e || !t) return;
			U && U.abort();
			let n = new AbortController();
			U = n, T.value = !0, k.value = "";
			try {
				let i = await r.api.previewJoin(e, t, n.signal);
				if (n.signal.aborted || !re.value) return;
				w.value = i;
			} catch (e) {
				if (le(e) || n.signal.aborted) return;
				w.value = null, k.value = e instanceof F || e instanceof Error ? e.message : "生成加入预览失败";
			} finally {
				U === n && (U = null, T.value = !1);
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
			H && H.abort();
			let n = new AbortController();
			H = n, f.value = !0, p.value = "";
			try {
				let t = await r.api.detail(e, n.signal);
				if (n.signal.aborted || !re.value) return;
				C.value = t.team, await $(t.team.id);
			} catch (e) {
				if (le(e) || n.signal.aborted) return;
				p.value = e instanceof F || e instanceof Error ? e.message : "获取目标 Team 信息失败";
			} finally {
				H === n && (H = null, f.value = !1);
			}
		}
		async function me() {
			if (!re.value) return;
			H && H.abort();
			let e = new AbortController();
			H = e, f.value = !0, p.value = "";
			try {
				let t = await r.api.list({
					page: 1,
					page_size: 50,
					include_facets: "0"
				}, e.signal);
				if (e.signal.aborted || !re.value) return;
				u.value = t.items, t.items.length === 1 && (v.value = t.items[0].id, C.value = t.items[0], await $(t.items[0].id));
			} catch (t) {
				if (le(t) || e.signal.aborted) return;
				p.value = t instanceof F || t instanceof Error ? t.message : "加载可选 Team 列表失败";
			} finally {
				H === e && (H = null, f.value = !1);
			}
		}
		async function he() {
			de(), re.value && r.target && (r.initialTeam ? (C.value = r.initialTeam, v.value = r.initialTeam.id, await $(r.initialTeam.id)) : r.target.targetTeamId ? await pe(r.target.targetTeamId) : await me());
		}
		function ge(e) {
			if (j.value || N.value) return;
			let t = e.target.value;
			w.value = null, k.value = "", P.value = "", L.value = "", t ? pe(t) : (v.value = "", C.value = null);
		}
		async function ye() {
			if (!re.value || !C.value || j.value) return;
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
			let n = C.value.id, i = C.value.revision, a = G, o = new AbortController();
			W = o;
			let c = () => !o.signal.aborted && a === G && re.value && C.value?.id === n && v.value === n;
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
				if (le(e) || !c()) return;
				M.value = e instanceof F || e instanceof Error ? e.message : "设置本地计划人数上限失败";
			} finally {
				W === o && (W = null, j.value = !1);
			}
		}
		async function be() {
			if (!X.value || !C.value || !w.value) return;
			let e = fe();
			if (!e) return;
			let t = C.value.id, n = G;
			N.value = !0, P.value = "", L.value = "";
			try {
				let i = await r.api.submitJoin(t, e);
				if (s("submitted", i, t), n !== G) return;
				R.value = i, l.value = "receipt", s("notify", "批量加入请求已持久受理，逐项结果见回执。实际入组结果可在邀请列表或任务中心追踪。"), await xe(1);
			} catch (e) {
				if (n !== G) return;
				if (e instanceof F) {
					if (e.status === 409 && (e.code === "team_revision_conflict" || e.code === "revision_conflict")) {
						L.value = "工作区状态已变更，已自动重新核算最新席位与名单，请二次确认后提交。", await pe(t);
						return;
					}
					if (e.status === 409 && e.code === "team_limit_required") {
						L.value = "需要先配置本地计划人数上限，已重新加载席位核算。", await $(t);
						return;
					}
					P.value = e.message || q(e.code);
				} else P.value = e instanceof Error ? e.message : "发起加入请求失败";
			} finally {
				n === G && (N.value = !1);
			}
		}
		async function xe(e) {
			if (!re.value || !R.value || B.value || e < 1 || z.value && e > ce.value) return;
			let t = R.value.team_id, n = R.value.id;
			ne && ne.abort();
			let i = new AbortController();
			ne = i, B.value = !0, V.value = "";
			try {
				let a = await r.api.getJoinRequest(t, n, {
					page: e,
					page_size: z.value?.page_size ?? 20
				}, i.signal);
				if (i.signal.aborted || !re.value || R.value?.id !== n) return;
				R.value = a.request, z.value = a;
			} catch (e) {
				if (le(e) || i.signal.aborted) return;
				V.value = e instanceof Error ? e.message : "加载回执明细失败";
			} finally {
				ne === i && (ne = null, B.value = !1);
			}
		}
		cr({
			visible: () => re.value && l.value === "receipt",
			shouldPoll: () => !!(R.value && [
				"preparing",
				"queued",
				"running",
				"waiting"
			].includes(R.value.status)),
			onPoll: () => xe(Q.value)
		});
		function we(e) {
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
			return e === "preparing" ? "正在准备" : _e(e);
		}
		function Ee() {
			N.value || j.value || (ue(), s("close"));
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
			r.open ? (de(), r.visible && he()) : (G++, ue(), N.value = !1);
		}, { immediate: !0 }), i(() => r.visible, (e) => {
			e ? r.open && (l.value === "receipt" && R.value || (C.value ? w.value || $(C.value.id) : he())) : ue();
		}), ee(() => {
			G++, ue();
		}), (t, r) => (n(), D("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": N.value || j.value || T.value || B.value,
			onCancel: b(Ee, ["prevent"]),
			onClick: De
		}, [
			y("div", Ds, [y("div", null, [
				y("p", Os, _(l.value === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				y("h3", ks, [O(_(l.value === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认") + " ", 1), l.value === "receipt" && R.value ? (n(), D(m, { key: 0 }, [y("span", As, "#" + _(R.value.id), 1), y("span", {
					class: x(["tm-badge", `tm-badge--${E(ve)(R.value.status)}`]),
					role: "status"
				}, _(Te(R.value.status)), 3)], 64)) : d("", !0)]),
				y("p", js, [C.value ? (n(), D(m, { key: 0 }, [
					r[7] ||= O(" 目标工作区：", -1),
					y("strong", null, _(C.value.display_name || C.value.name || C.value.workspace_id), 1),
					r[8] ||= O(" （", -1),
					y("span", Ms, _(C.value.workspace_id), 1),
					r[9] ||= O("） ", -1)
				], 64)) : (n(), D(m, { key: 1 }, [O(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), y("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: N.value || j.value,
				onClick: Ee
			}, " × ", 8, Ns)]),
			l.value === "preview" ? (n(), D("div", Ps, [
				K.value ? (n(), D("div", Fs, [
					r[10] ||= y("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
					y("select", {
						value: v.value,
						disabled: f.value || N.value || j.value,
						"aria-label": "选择目标 Team",
						onChange: ge
					}, [y("option", Ls, _(f.value ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (n(!0), D(m, null, o(u.value, (e) => (n(), D("option", {
						key: e.id,
						value: e.id
					}, _(e.display_name || e.name || e.workspace_id) + "（" + _(e.workspace_id) + " · 成员 " + _(E(Ce)(e.confirmed_member_count, "待同步")) + "） ", 9, Rs))), 128))], 40, Is),
					p.value ? (n(), D("div", zs, [y("div", Bs, _(p.value), 1), y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: r[0] ||= (t) => e.target?.targetTeamId ? pe(e.target.targetTeamId) : me()
					}, " 重试 ")])) : d("", !0)
				])) : d("", !0),
				T.value ? (n(), D("div", Vs, [...r[11] ||= [y("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : d("", !0),
				k.value ? (n(), D("div", Hs, [y("div", Us, _(k.value), 1), J.value ? (n(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: r[1] ||= (e) => $(J.value)
				}, " 重新核算 ")) : d("", !0)])) : d("", !0),
				w.value ? (n(), D(m, { key: 3 }, [
					y("section", Ws, [y("div", Gs, [y("span", Ks, " 本次选定名单拆解（去重共 " + _(w.value.counts.unique_count) + " 个） ", 1), y("span", qs, " 最近同步：" + _(w.value.team_last_synced_at ? e.formatDateTime(w.value.team_last_synced_at) : "尚未同步"), 1)]), y("div", Js, [
						y("div", Ys, [r[12] ||= y("span", null, "新加入目标", -1), y("strong", null, _(w.value.counts.new_count), 1)]),
						y("div", Xs, [r[13] ||= y("span", null, "已有邀请直接续接", -1), y("strong", null, _(w.value.counts.resume_invite_count), 1)]),
						y("div", Zs, [r[14] ||= y("span", null, "已是成员跳过", -1), y("strong", null, _(w.value.counts.already_member_count), 1)]),
						y("div", Qs, [r[15] ||= y("span", null, "同 Team 执行可复用", -1), y("strong", null, _(w.value.counts.same_team_active_count), 1)]),
						y("div", $s, [r[16] ||= y("span", null, "已属其他Team跳过", -1), y("strong", null, _(w.value.counts.another_team_count), 1)]),
						y("div", ec, [r[17] ||= y("span", null, "缺认证材料跳过", -1), y("strong", null, _(w.value.counts.missing_auth_count), 1)]),
						y("div", tc, [r[18] ||= y("span", null, "账号不可用或身份变化", -1), y("strong", null, _(w.value.counts.unavailable_count), 1)])
					])]),
					y("section", { class: x(["tm-seat-meter", se.value]) }, [
						y("div", nc, [r[19] ||= y("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), y("span", rc, " 依据：" + _(E(Se)(w.value.capacity.basis)), 1)]),
						y("div", ic, [y("div", {
							class: "tm-seat-meter__fill",
							style: h({ width: `${ie.value}%` })
						}, null, 4), y("div", {
							class: "tm-seat-meter__fill--added",
							style: h({ width: `${ae.value}%` })
						}, null, 4)]),
						y("div", ac, [y("span", null, [
							r[20] ||= O(" 已购席位：", -1),
							y("strong", null, _(E(Ce)(w.value.capacity.purchased_seats, "未返回", " 席")), 1),
							r[21] ||= O(" · 本地计划上限：", -1),
							y("strong", null, _(w.value.capacity.planned_member_limit !== null && w.value.capacity.planned_member_limit !== void 0 ? `${w.value.capacity.planned_member_limit} 人` : "未设置"), 1)
						]), y("span", null, [
							r[22] ||= O(" 当前占用：", -1),
							y("strong", null, _(E(Ce)(w.value.capacity.occupied_count, "待同步", " 席")), 1),
							r[23] ||= O(" · 本次新增占席：", -1),
							y("strong", null, _(E(Ce)(w.value.capacity.additional_required, "待同步", " 席")), 1),
							r[24] ||= O(" · 提交后剩余：", -1),
							y("strong", null, _(E(Ce)(Z.value, "待同步", " 席")), 1)
						])])
					], 2),
					w.value.capacity.blocking_reason_code === "team_limit_required" ? (n(), D("div", oc, [
						r[25] ||= y("div", { class: "tm-banner__copy" }, [y("strong", null, "需先设置本地计划人数上限："), y("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
						y("div", sc, [a(y("input", {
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
						}, null, 8, cc), [[te, A.value]]), y("button", {
							type: "button",
							class: "tm-btn tm-btn--primary tm-btn--sm",
							disabled: j.value,
							onClick: ye
						}, _(j.value ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, lc)]),
						M.value ? (n(), D("span", uc, _(M.value), 1)) : d("", !0)
					])) : !w.value.capacity.can_submit && w.value.capacity.blocking_reason_code ? (n(), D("div", dc, [y("div", fc, _(E(q)(w.value.capacity.blocking_reason_code)), 1)])) : d("", !0),
					oe.value ? (n(), D("div", pc, [...r[26] ||= [y("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : d("", !0),
					w.value.requires_sync ? (n(), D("div", mc, [...r[27] ||= [y("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : d("", !0)
				], 64)) : d("", !0),
				L.value ? (n(), D("div", hc, [y("div", gc, _(L.value), 1)])) : d("", !0),
				P.value ? (n(), D("div", _c, [y("div", vc, _(P.value), 1)])) : d("", !0)
			])) : R.value ? (n(), D("div", yc, [
				y("div", bc, [
					y("div", xc, [r[28] ||= y("span", null, "待处理", -1), y("strong", null, _(R.value.counts.pending_count), 1)]),
					y("div", Sc, [r[29] ||= y("span", null, "已受理（含复用）", -1), y("strong", null, _(R.value.counts.accepted_count), 1)]),
					y("div", Cc, [r[30] ||= y("span", null, "复用进行中", -1), y("strong", null, _(R.value.counts.reused_count), 1)]),
					y("div", wc, [r[31] ||= y("span", null, "跳过", -1), y("strong", null, _(R.value.counts.skipped_count), 1)]),
					y("div", Tc, [r[32] ||= y("span", null, "受理失败", -1), y("strong", null, _(R.value.counts.failed_count), 1)])
				]),
				y("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: B.value,
					onClick: r[3] ||= (e) => xe(Q.value)
				}, _(B.value ? "正在刷新回执…" : "刷新回执"), 9, Ec),
				V.value ? (n(), D("div", Dc, [y("div", Oc, _(V.value), 1)])) : d("", !0),
				y("div", {
					class: "tm-candidate-list",
					style: { "max-height": "280px" },
					"aria-busy": B.value
				}, [z.value?.items.length ? d("", !0) : (n(), D("div", Ac, " 当前页暂无明细条目。 ")), (n(!0), D(m, null, o(z.value?.items ?? [], (e) => (n(), D("div", {
					key: e.ordinal,
					class: "tm-candidate-row"
				}, [y("div", jc, [y("div", Mc, [r[33] ||= y("span", null, "目标账号", -1), y("span", Nc, _(e.account_id ? `#${e.account_id}` : `目标 ${e.ordinal + 1}`), 1)]), y("div", Pc, _(e.message || (e.reason_code ? E(q)(e.reason_code) : "等待后台处理")), 1)]), y("div", Fc, [y("span", { class: x(["tm-badge", `tm-badge--${we(e.acceptance_status).tone}`]) }, _(we(e.acceptance_status).label), 3), e.task_id ? (n(), D("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: (t) => s("openTask", e.task_id, e.run_id)
				}, " 查看任务 ", 8, Ic)) : d("", !0)])]))), 128))], 8, kc),
				ce.value > 1 ? (n(), D("div", Lc, [
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Q.value <= 1 || B.value,
						onClick: r[4] ||= (e) => xe(Q.value - 1)
					}, " 上一页 ", 8, Rc),
					y("span", zc, " 第 " + _(Q.value) + " / " + _(ce.value) + " 页（共 " + _(z.value?.total ?? R.value.counts.unique_count) + " 条） ", 1),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Q.value >= ce.value || B.value,
						onClick: r[5] ||= (e) => xe(Q.value + 1)
					}, " 下一页 ", 8, Bc)
				])) : d("", !0)
			])) : d("", !0),
			y("div", Vc, [l.value === "preview" ? (n(), D(m, { key: 0 }, [r[34] ||= y("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), y("div", Hc, [y("button", {
				type: "button",
				class: "tm-btn",
				disabled: N.value || j.value,
				onClick: Ee
			}, " 取消 ", 8, Uc), y("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !X.value,
				onClick: be
			}, _(N.value ? "正在受理…" : "确认发起加入"), 9, Wc)])], 64)) : (n(), D(m, { key: 1 }, [y("span", Gc, " 共请求 " + _(R.value?.counts.requested_count ?? 0) + " 个目标账号 ", 1), y("div", Kc, [J.value ? (n(), D("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: r[6] ||= (e) => s("openTeamDetail", J.value)
			}, " 进入 Team 邀请列表追踪 ")) : d("", !0), y("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: Ee
			}, " 完成并关闭 ")])], 64))])
		], 40, Es));
	}
}), Jc = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, Yc = { class: "ui-list-count" }, Xc = { key: 0 }, Zc = { class: "tm-search-box" }, Qc = ["disabled"], $c = ["disabled"], el = {
	key: 0,
	class: "ui-list-bulkbar"
}, tl = { class: "ui-list-bulkbar__count" }, nl = ["aria-busy"], rl = {
	scope: "col",
	class: "ui-col-check"
}, il = [
	"checked",
	"indeterminate",
	"disabled"
], al = { scope: "col" }, ol = { scope: "col" }, sl = { class: "list-filter-options" }, cl = { class: "list-filter-option" }, ll = ["checked"], ul = [
	"value",
	"checked",
	"onChange"
], dl = { key: 0 }, fl = { class: "list-filter-actions" }, pl = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, ml = {
	scope: "col",
	title: "远端待接受的邀请数"
}, hl = { scope: "col" }, gl = { scope: "col" }, _l = { scope: "col" }, vl = { class: "list-filter-options" }, yl = { class: "list-filter-option" }, bl = ["checked"], xl = [
	"value",
	"checked",
	"onChange"
], Sl = { key: 0 }, Cl = { class: "list-filter-actions" }, wl = { class: "ui-col-check" }, Tl = [
	"aria-label",
	"checked",
	"onChange"
], El = { "data-label": "工作区" }, Dl = { class: "tm-workspace-identity" }, Ol = { class: "tm-workspace-copy" }, kl = { class: "tm-workspace-title-row" }, Al = ["title", "onClick"], jl = { class: "tm-workspace-sub" }, Ml = ["title"], Nl = { class: "tm-workspace-sub" }, Pl = ["aria-label", "onClick"], Fl = { "data-label": "管理母号" }, Il = { class: "tm-cell-stack" }, Ll = { class: "tm-cell-primary" }, Rl = ["title", "onClick"], zl = { key: 1 }, Bl = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, Vl = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Hl = { "data-label": "已确认成员" }, Ul = { class: "tm-metric-cell" }, Wl = { "data-label": "待接受邀请" }, Gl = { class: "tm-metric-cell" }, Kl = { "data-label": "处理中" }, ql = { class: "tm-metric-cell" }, Jl = { "data-label": "席位 / 上限" }, Yl = { class: "tm-cell-stack" }, Xl = { class: "tm-cell-primary" }, Zl = { class: "tm-cell-sub" }, Ql = { "data-label": "最近同步" }, $l = { class: "tm-cell-stack" }, eu = { class: "tm-cell-primary" }, tu = {
	key: 0,
	class: "tm-badge__dot"
}, nu = { class: "tm-cell-sub tm-tabular" }, ru = { "data-label": "操作" }, iu = { class: "tm-row-actions" }, au = ["onClick"], ou = ["onClick"], su = ["disabled", "onClick"], cu = { class: "tm-inline-menu__panel" }, lu = ["onClick"], uu = ["onClick"], du = ["onClick"], fu = /* @__PURE__ */ t({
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
		}), A = g(""), j = g(null), M = g(!1), N = g(!1), P = g(""), F = g([]), I = g(0), L = g({}), R = g(/* @__PURE__ */ new Set()), z = g(/* @__PURE__ */ new Set()), W = g(null), { widths: K, total: q, resize: Y, resizeWithKeyboard: X } = B({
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
		}), Z, de = null, fe = 0;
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
				label: `母号角色：${ie(k.role)}`,
				removeLabel: "清除母号角色筛选"
			}), k.last_sync_status && e.push({
				key: "last_sync_status",
				label: `同步状态：${oe(k.last_sync_status)}`,
				removeLabel: "清除同步状态筛选"
			}), e;
		}), be = S(() => ye.value.length > 0);
		function xe(e) {
			e === "q" ? (clearTimeout(Z), A.value = "", k.q = "") : e === "role" ? k.role = "" : e === "last_sync_status" && (k.last_sync_status = ""), k.page = 1, Ie();
		}
		function Se() {
			clearTimeout(Z), A.value = "", k.q = "", k.role = "", k.last_sync_status = "", k.page = 1, Ie();
		}
		function Te() {
			clearTimeout(Z), A.value = "", k.q !== "" && (k.q = "", k.page = 1, Ie());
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
		function Me(e) {
			k.page_size = e, k.page = 1, Ie();
		}
		function Ne(e) {
			let t = W.value;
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
			de?.abort();
			let t = new AbortController();
			de = t;
			let n = ++fe;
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
				if (n !== fe) return;
				F.value = e.items, I.value = e.total, e.facets && Object.keys(e.facets).length > 0 && (L.value = e.facets);
			} catch (r) {
				if (t.signal.aborted || n !== fe) return;
				let i = r instanceof Error ? r.message : "加载 Team 工作区列表失败";
				e.silent || (P.value = i);
			} finally {
				de === t && (de = null), n === fe && (M.value = !1);
			}
		}
		async function Le(e) {
			if (z.value.has(e.id)) return;
			let t = new Set(z.value);
			t.add(e.id), z.value = t;
			try {
				let t = await f.api.syncTeam(e.id);
				f.callbacks.notify(t.reused ? `工作区「${J(e)}」已有进行中的同步任务` : `已启动工作区「${J(e)}」同步`), await Ie({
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
			n && (n.open = !1), f.callbacks.openTasksForTeam(t.id, J(t));
		}
		function Be(e, t) {
			let n = e.currentTarget?.closest("details");
			n && (n.open = !1), C("open-edit", t);
		}
		function Ve(e, t) {
			let n = e.currentTarget?.closest("details");
			n && (n.open = !1), C("open-change-manager", t);
		}
		return cr({
			visible: () => f.visible,
			shouldPoll: () => F.value.some(je),
			onPoll: () => Ie({
				silent: !0,
				includeFacets: 0
			}),
			intervalMs: 3e3
		}), i(A, (e) => {
			clearTimeout(Z);
			let t = e.trim();
			t !== k.q && (Z = setTimeout(() => {
				k.q = t, k.page = 1, Ie();
			}, 250));
		}), s(() => {
			document.addEventListener("click", Fe), Ie();
		}), i(() => f.visible, (e) => {
			e ? Ie() : (de?.abort(), de = null, fe += 1, M.value = !1);
		}), ee(() => {
			clearTimeout(Z), de?.abort(), document.removeEventListener("click", Fe);
		}), t({ refresh: (e) => Ie({
			silent: e?.silent,
			includeFacets: +!e?.silent
		}) }), (t, i) => (n(), D("div", {
			ref_key: "listRootRef",
			ref: W,
			class: "tm-root"
		}, [y("section", Jc, [
			l(G, { filtered: be.value }, {
				actions: r(() => [
					y("button", {
						type: "button",
						class: "tm-btn",
						disabled: !R.value.size || N.value,
						onClick: i[2] ||= (e) => void Re()
					}, _(N.value ? "同步提交中…" : "同步选中"), 9, Qc),
					y("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: M.value,
						onClick: i[3] ||= (e) => void Ie()
					}, _(M.value ? "刷新中…" : "刷新"), 9, $c),
					y("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: i[4] ||= (e) => C("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: r(() => [
					y("span", Yc, [O(" 共 " + _(I.value.toLocaleString()) + " 个工作区 ", 1), R.value.size ? (n(), D("small", Xc, "已选 " + _(R.value.size) + " 项", 1)) : d("", !0)]),
					y("div", Zc, [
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
							onClick: Te
						}, " × ")) : d("", !0)
					]),
					l(U, {
						items: ye.value,
						onRemove: xe
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			R.value.size ? (n(), D("div", el, [y("span", tl, "已跨页选中 " + _(R.value.size) + " 个工作区", 1), y("button", {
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
				style: h({ "--ui-table-width": `${E(q)}px` })
			}, [
				i[42] ||= y("caption", { class: "ui-sr-only" }, "已绑定的 ChatGPT Team 工作区列表", -1),
				y("colgroup", null, [(n(!0), D(m, null, o(E(K), (e, t) => (n(), D("col", {
					key: t,
					style: h({ width: `${e}px` })
				}, null, 4))), 128))]),
				y("thead", null, [y("tr", null, [
					y("th", rl, [y("input", {
						type: "checkbox",
						"aria-label": "全选当前页工作区",
						checked: me.value,
						indeterminate: he.value,
						disabled: !F.value.length,
						onChange: i[5] ||= (e) => ge(e.target.checked)
					}, null, 40, il)]),
					y("th", al, [i[31] ||= O(" 工作区 ", -1), l(V, {
						label: "工作区",
						onStart: i[6] ||= (e) => E(Y)(1, e),
						onNudge: i[7] ||= (e) => E(X)(1, e)
					})]),
					y("th", ol, [l(H, {
						label: "管理母号",
						active: !!k.role,
						summary: k.role ? E(ie)(k.role) : "",
						open: e.visible && j.value === "role",
						"onUpdate:open": i[11] ||= (e) => j.value = e ? "role" : null
					}, {
						default: r(() => [y("fieldset", sl, [
							i[33] ||= y("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
							y("label", cl, [y("input", {
								type: "radio",
								name: "team-role",
								value: "",
								checked: !k.role,
								onChange: i[8] ||= (e) => Ee("")
							}, null, 40, ll), i[32] ||= y("span", null, "全部角色", -1)]),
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
								}, null, 40, ul),
								y("span", null, _(e.label), 1),
								pe("role", e.value) === null ? d("", !0) : (n(), D("small", dl, _(pe("role", e.value)), 1))
							])), 64))
						]), y("div", fl, [y("button", {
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
						onStart: i[12] ||= (e) => E(Y)(2, e),
						onNudge: i[13] ||= (e) => E(X)(2, e)
					})]),
					y("th", pl, [i[34] ||= O(" 已确认 ", -1), l(V, {
						label: "已确认成员",
						onStart: i[14] ||= (e) => E(Y)(3, e),
						onNudge: i[15] ||= (e) => E(X)(3, e)
					})]),
					y("th", ml, [i[35] ||= O(" 待接受 ", -1), l(V, {
						label: "待接受邀请",
						onStart: i[16] ||= (e) => E(Y)(4, e),
						onNudge: i[17] ||= (e) => E(X)(4, e)
					})]),
					y("th", hl, [i[36] ||= O(" 处理中 ", -1), l(V, {
						label: "处理中",
						onStart: i[18] ||= (e) => E(Y)(5, e),
						onNudge: i[19] ||= (e) => E(X)(5, e)
					})]),
					y("th", gl, [i[37] ||= O(" 席位 / 上限 ", -1), l(V, {
						label: "席位 / 上限",
						onStart: i[20] ||= (e) => E(Y)(6, e),
						onNudge: i[21] ||= (e) => E(X)(6, e)
					})]),
					y("th", _l, [l(H, {
						label: "最近同步",
						active: !!k.last_sync_status,
						summary: k.last_sync_status ? E(oe)(k.last_sync_status) : "",
						open: e.visible && j.value === "last_sync_status",
						"onUpdate:open": i[25] ||= (e) => j.value = e ? "last_sync_status" : null
					}, {
						default: r(() => [y("fieldset", vl, [
							i[39] ||= y("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
							y("label", yl, [y("input", {
								type: "radio",
								name: "team-sync",
								value: "",
								checked: !k.last_sync_status,
								onChange: i[22] ||= (e) => De("")
							}, null, 40, bl), i[38] ||= y("span", null, "全部同步状态", -1)]),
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
								}, null, 40, xl),
								y("span", null, _(e.label), 1),
								pe("last_sync_status", e.value) === null ? d("", !0) : (n(), D("small", Sl, _(pe("last_sync_status", e.value)), 1))
							])), 64))
						]), y("div", Cl, [y("button", {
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
						onStart: i[26] ||= (e) => E(Y)(7, e),
						onNudge: i[27] ||= (e) => E(X)(7, e)
					})]),
					i[40] ||= y("th", { scope: "col" }, "操作", -1)
				])]),
				y("tbody", null, [(n(!0), D(m, null, o(F.value, (t) => (n(), D("tr", {
					key: t.id,
					class: x({ "is-selected": R.value.has(t.id) })
				}, [
					y("td", wl, [y("input", {
						type: "checkbox",
						"aria-label": `选择工作区 ${E(J)(t)}`,
						checked: R.value.has(t.id),
						onChange: (e) => _e(t.id, e.target.checked)
					}, null, 40, Tl)]),
					y("td", El, [y("div", Dl, [y("div", {
						class: "tm-workspace-avatar",
						style: h({ "--tm-hue": String(E(ke)(t.workspace_id)) }),
						"aria-hidden": "true"
					}, _(E(Ae)(E(J)(t))), 5), y("div", Ol, [
						y("div", kl, [y("button", {
							type: "button",
							class: "tm-workspace-name-btn",
							title: E(J)(t),
							onClick: (e) => C("open-detail", t.id, "members")
						}, _(E(J)(t)), 9, Al)]),
						y("div", jl, [y("span", {
							class: "tm-mono",
							title: t.workspace_id
						}, _(t.workspace_id), 9, Ml)]),
						y("div", Nl, [y("span", { class: x(["tm-badge", $(E(ce)(t.availability?.status))]) }, _(E(Q)(t.availability?.status)), 3)]),
						t.last_sync_status === "failed" || E(le)(t) ? (n(), D("div", {
							key: 0,
							class: x(["tm-cell-sub tm-availability-reason", { "is-danger": t.last_sync_status === "failed" }])
						}, _(t.last_sync_status === "failed" ? E(ue)(t) : E(le)(t)), 3)) : d("", !0),
						t.latest_sync_task?.task_id ? (n(), D("button", {
							key: 1,
							type: "button",
							class: "tm-link-btn tm-tabular",
							"aria-label": `查看最近同步任务 #${t.latest_sync_task.task_id}`,
							onClick: (n) => e.callbacks.openTask(t.latest_sync_task.task_id, t.latest_sync_task.run_id)
						}, " 同步任务 #" + _(t.latest_sync_task.task_id), 9, Pl)) : d("", !0)
					])])]),
					y("td", Fl, [y("div", Il, [y("div", Ll, [t.manager_account.id ? (n(), D("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn",
						title: t.manager_account.email || void 0,
						onClick: (n) => e.callbacks.openAccountDetail(t.manager_account.id)
					}, _(t.manager_account.email || `#${t.manager_account.id}`), 9, Rl)) : (n(), D("span", zl, _(t.manager_account.email || "—"), 1))]), y("div", Bl, [y("span", { class: x(["tm-badge", $(E(ae)(t.role))]) }, _(E(ie)(t.role)), 3), t.manager_account.archived ? (n(), D("span", Vl, "已归档")) : d("", !0)])])]),
					y("td", Hl, [y("div", Ul, [y("span", { class: x(["tm-metric-val", { "is-null": t.confirmed_member_count === null }]) }, _(E(Ce)(t.confirmed_member_count, "待同步")), 3)])]),
					y("td", Wl, [y("div", Gl, [y("span", { class: x(["tm-metric-val", { "is-null": t.pending_invite_count === null }]) }, _(E(Ce)(t.pending_invite_count, "待同步")), 3)])]),
					y("td", Kl, [y("div", ql, [y("span", { class: x(["tm-metric-val", { "is-processing": (t.processing_count ?? 0) > 0 }]) }, _(E(Ce)(t.processing_count, "—")), 3)])]),
					y("td", Jl, [y("div", Yl, [y("div", Xl, [y("span", null, _(E(we)(t).primary), 1)]), y("div", Zl, [y("span", { class: x(["tm-badge", $(E(we)(t).tone)]) }, _(E(we)(t).secondary), 3)])])]),
					y("td", Ql, [y("div", $l, [y("div", eu, [y("span", { class: x(["tm-badge", $(E(se)(t.last_sync_status))]) }, [t.last_sync_status === "queued" || t.last_sync_status === "running" ? (n(), D("span", tu)) : d("", !0), O(" " + _(E(oe)(t.last_sync_status)), 1)], 2)]), y("div", nu, _(t.last_synced_at ? e.callbacks.formatDateTime(t.last_synced_at) : "暂无成功快照"), 1)])]),
					y("td", ru, [y("div", iu, [
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (e) => C("open-detail", t.id, "members")
						}, " 查看 ", 8, au),
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--soft",
							title: "选择账号批量邀请并自动加入",
							onClick: (e) => C("open-join", t)
						}, " 拉人 ", 8, ou),
						y("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: z.value.has(t.id) || t.last_sync_status === "queued" || t.last_sync_status === "running",
							onClick: (e) => void Le(t)
						}, _(z.value.has(t.id) ? "同步中" : "同步"), 9, su),
						y("details", {
							class: "tm-inline-menu",
							onToggle: Pe
						}, [i[41] ||= y("summary", { "aria-label": "更多操作" }, "···", -1), y("div", cu, [
							y("button", {
								type: "button",
								onClick: (e) => ze(e, t)
							}, " 查看相关任务 ", 8, lu),
							y("button", {
								type: "button",
								onClick: (e) => Be(e, t)
							}, " 设置别名与上限 ", 8, uu),
							y("button", {
								type: "button",
								onClick: (e) => Ve(e, t)
							}, " 更换管理母号 ", 8, du)
						])], 32)
					])])
				], 2))), 128)), F.value.length ? d("", !0) : (n(), v(re, {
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
			], 4)], 8, nl),
			l(ne, {
				page: k.page,
				size: k.page_size,
				total: I.value,
				busy: M.value,
				label: "Team 工作区列表分页",
				"onUpdate:page": Oe,
				"onUpdate:size": Me
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy"
			])
		])], 512));
	}
}), pu = { class: "tm-page-shell" }, mu = /* @__PURE__ */ t({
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
				team_id: P(e.team_id, "Team ID"),
				section: e.section === "invitations" ? "invitations" : "members"
			} : {
				tab: "teams",
				view: "list"
			};
		}
		let s = o(i.initialNavigation), c = g(i.initialVisible), u = g(s.view), f = g(s.team_id ?? null), p = g(s.section ?? "members"), m = g({}), h = S(() => f.value && m.value[f.value] || ""), _ = g(0), y = w(null), ee = g(null), b = g(null), x = g(!1), C = g("bind"), te = w(null), E = g(!1), O = w(null), k = g(!1), A = w(null), j = g(!1), M = w(null), N = w(null), F = g(!1), I = w(null);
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
			(a.view !== "detail" || a.team_id !== I.value?.id) && (F.value = !1), a.view === "detail" && a.team_id ? (s && typeof window < "u" && (_.value = window.scrollY || 0), u.value = "detail", f.value = a.team_id, p.value = a.section ?? "members", typeof window < "u" && s && e(() => window.scrollTo({ top: 0 }))) : (u.value = "list", f.value = null, p.value = "members", m.value = {}, y.value = null, e(() => {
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
		function V() {
			z({ view: "list" }, "push");
		}
		function H(e) {
			p.value !== e && (p.value = e, i.callbacks.onNavigation(R(), "replace"));
		}
		function U() {
			C.value = "bind", te.value = null, x.value = !0;
		}
		function ne(e) {
			C.value = "change_manager", te.value = e, x.value = !0;
		}
		function W(e) {
			O.value = e, E.value = !0;
		}
		function G(e) {
			A.value = e, k.value = !0;
		}
		function re(e) {
			I.value = e, F.value = !0;
		}
		function K(e) {
			M.value = e.targetTeamId && y.value?.id === e.targetTeamId ? y.value : null, N.value = e, j.value = !0;
		}
		function q(e) {
			let t = A.value;
			k.value = !1, t && (M.value = t, N.value = {
				mode: "explicit",
				accountIds: e.accountIds,
				expectedEmails: e.expectedEmails,
				targetTeamId: t.id
			}, j.value = !0);
		}
		function J(e) {
			x.value = !1, ee.value?.refresh({ silent: !0 }), z({
				view: "detail",
				team_id: e.id,
				section: "members"
			}, "push");
		}
		function Y(e) {
			x.value = !1, ie(e);
		}
		function X(e) {
			x.value = !1, z({
				view: "detail",
				team_id: e,
				section: "members"
			}, "push");
		}
		function ie(e) {
			E.value = !1, O.value?.id === e.id && (O.value = e), y.value?.id === e.id && (y.value = e), M.value?.id === e.id && (M.value = e), A.value?.id === e.id && (A.value = e), I.value?.id === e.id && (I.value = e), u.value === "detail" && f.value === e.id && b.value?.updateTeamSnapshot(e), ee.value?.refresh({ silent: !0 });
		}
		function ae() {
			u.value === "detail" && f.value && b.value?.refresh({ silent: !0 }), ee.value?.refresh({ silent: !0 });
		}
		function Z(e, t) {
			m.value = {
				...m.value,
				[t]: e.id
			}, u.value === "detail" && f.value === t && b.value?.refreshAll(), ee.value?.refresh({ silent: !0 });
		}
		function oe(t, n) {
			u.value === "detail" && f.value === n && (F.value = !1, m.value = {
				...m.value,
				[n]: t.id
			}, z({
				view: "detail",
				team_id: n,
				section: "invitations"
			}, "replace"), e(() => b.value?.refreshAll()), ee.value?.refresh({ silent: !0 }));
		}
		function se() {
			x.value = !1, E.value = !1, k.value = !1, j.value = !1, F.value = !1;
		}
		function Q(e) {
			c.value = e;
		}
		async function ce() {
			u.value === "detail" && f.value ? b.value?.refreshAll() : await ee.value?.refresh();
		}
		return r({
			setVisible: Q,
			navigate: z,
			navigationState: R,
			openJoinFromAccounts: K,
			openBindModal: U,
			closeDialogs: se,
			refresh: ce
		}), (e, r) => (n(), D("div", pu, [
			a(l(fu, {
				ref_key: "listRef",
				ref: ee,
				api: t.api,
				visible: c.value && u.value === "list",
				callbacks: t.callbacks,
				onOpenDetail: B,
				onOpenBind: U,
				onOpenEdit: W,
				onOpenChangeManager: ne,
				onOpenJoin: G
			}, null, 8, [
				"api",
				"visible",
				"callbacks"
			]), [[T, u.value === "list"]]),
			u.value === "detail" && f.value ? (n(), v(qo, {
				key: 0,
				ref_key: "detailRef",
				ref: b,
				api: t.api,
				"team-id": f.value,
				section: p.value,
				visible: c.value && u.value === "detail",
				callbacks: t.callbacks,
				"join-request-id": h.value,
				onBack: V,
				"onUpdate:section": H,
				onOpenEdit: W,
				onOpenChangeManager: ne,
				onOpenJoin: G,
				onOpenExternalInvite: re,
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
			l(Yt, {
				open: x.value,
				api: t.api,
				mode: C.value,
				team: te.value,
				visible: c.value,
				onClose: r[2] ||= (e) => x.value = !1,
				onBound: J,
				onManagerUpdated: Y,
				onOpenExistingTeam: X,
				onNotify: t.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"mode",
				"team",
				"visible",
				"onNotify"
			]),
			l(ms, {
				open: E.value,
				api: t.api,
				team: O.value,
				visible: c.value,
				onClose: r[3] ||= (e) => E.value = !1,
				onUpdated: ie,
				onConflict: ae,
				onNotify: t.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onNotify"
			]),
			l(or, {
				open: k.value,
				api: t.api,
				team: A.value,
				visible: c.value,
				onClose: r[4] ||= (e) => k.value = !1,
				onConfirmCandidates: q,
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
			l(qc, {
				open: j.value,
				api: t.api,
				"initial-team": M.value,
				target: N.value,
				visible: c.value,
				"format-date-time": t.callbacks.formatDateTime,
				onClose: r[6] ||= (e) => j.value = !1,
				onSubmitted: Z,
				onOpenTask: r[7] ||= (e, n) => t.callbacks.openTask(e, n),
				onOpenTeamDetail: r[8] ||= (e) => {
					j.value = !1, z({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: ie,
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
			l(Ts, {
				open: F.value,
				api: t.api,
				team: I.value,
				visible: c.value,
				onClose: r[9] ||= (e) => F.value = !1,
				onSubmitted: oe,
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
function hu(e, t) {
	let n = t.api ?? M(), r = C(mu, {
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
export { hu as mountTeams };
