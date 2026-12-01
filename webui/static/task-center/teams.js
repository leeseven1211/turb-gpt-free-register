import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, Q as c, S as l, Z as u, _ as d, c as f, d as p, dt as m, et as h, ft as g, g as _, h as v, j as ee, l as y, lt as b, m as x, n as S, nt as C, o as te, s as w, st as T, v as E, x as D, y as O } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { a as k, i as A, n as j, o as M, t as N } from "./teams-VDDS7DlO.js";
import { t as ne } from "./useNativeDialog-DWisXYg9.js";
import { t as P } from "./errorLabels-DD_9Zgl1.js";
import { n as F, t as I } from "./ColumnResizer-SH_iGXBa.js";
import { r as L, t as R } from "./ListFilterSummary-DN3J0ibO.js";
import { t as z } from "./ListPagination-DkDYBtdx.js";
import { t as re } from "./ListResult-CDSUTaxx.js";
import { t as B } from "./ListToolbar-DKzsGzeg.js";
import { t as V } from "./TableState-DIqc-308.js";
// src/features/teams/statusLabels.ts
var H = Object.freeze({
	probe_expired: "核验结果已过期",
	probe_not_found: "核验记录不存在",
	team_workspace_unavailable: "工作区暂不可用",
	team_workspace_mismatch: "工作区身份不符",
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
function U(e, t) {
	let n = String(e || t?.code || "").trim();
	return H[n] || (n ? P({
		code: n,
		error_code: n
	}) : t?.message || "状态待核对");
}
function W(e) {
	return e.display_name || e.name || e.workspace_id;
}
function G(e) {
	return e.purchased_seats === null ? e.planned_member_limit : e.planned_member_limit === null ? e.purchased_seats : Math.min(e.purchased_seats, e.planned_member_limit);
}
var K = Object.freeze({
	owner: "所有者",
	admin: "管理员",
	member: "成员",
	unknown: "待核验"
});
function ie(e) {
	return K[e] || "待核验";
}
function q(e) {
	return e === "owner" ? "active" : e === "admin" ? "success" : e === "unknown" ? "warning" : "neutral";
}
var ae = Object.freeze({
	never: "未同步",
	queued: "排队同步",
	running: "同步中",
	success: "已同步",
	partial_success: "部分同步",
	failed: "同步失败",
	interrupted: "同步中断"
});
function J(e) {
	return ae[e || "never"] || "待同步";
}
function oe(e) {
	return e === "success" ? "success" : e === "queued" || e === "running" ? "active" : e === "failed" ? "danger" : e === "partial_success" || e === "interrupted" ? "warning" : "neutral";
}
var se = Object.freeze({
	joined: "已加入",
	left: "已退出",
	unconfirmed: "待确认"
});
function Y(e) {
	return se[e || "unconfirmed"] || "待确认";
}
function X(e) {
	return e === "joined" ? "success" : e === "left" ? "danger" : "warning";
}
var Z = Object.freeze({
	not_sent: "未发邀请",
	pending: "待接受邀请",
	accepted: "邀请已接受",
	revoked: "邀请已撤回",
	expired: "邀请已过期",
	unconfirmed: "邀请待确认"
});
function Q(e) {
	return Z[e || "unconfirmed"] || "邀请待确认";
}
var ce = Object.freeze({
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
}), le = /* @__PURE__ */ new Set([
	"queued",
	"running",
	"waiting",
	"cancelling",
	"settling",
	"stopping"
]);
function ue(e) {
	return ce[e || "none"] || "状态待核对";
}
function de(e) {
	return e === "success" ? "success" : le.has(e || "") ? "active" : e === "failed" || e === "deactivated" ? "danger" : e === "partial_success" || e === "interrupted" || e === "unsupported" ? "warning" : "neutral";
}
var fe = Object.freeze({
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
function pe(e) {
	return e ? fe[e] || e : "尚无活跃阶段";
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
var $ = Object.freeze({
	purchased_seats: "已购席位",
	planned_member_limit: "本地计划上限",
	unavailable: "席位待确认"
});
function me(e) {
	return $[e || "unavailable"] || "席位待确认";
}
function he(e, t = "待同步", n = "") {
	return e == null || !Number.isFinite(e) ? t : `${e}${n}`;
}
function ge(e) {
	let t = G(e);
	return {
		primary: `已购${e.purchased_seats === null ? "未返回" : ` ${e.purchased_seats} 席`}${e.planned_member_limit === null ? "" : ` · 上限 ${e.planned_member_limit}`}`,
		secondary: t === null ? "需设本地上限" : "余量待预检",
		tone: t === null ? "warning" : "neutral"
	};
}
function _e(e) {
	return {
		primary: Q(e.invitation_state),
		secondary: `成员：${Y(e.membership_state)}`,
		tone: e.membership_state === "joined" ? "success" : e.invitation_state === "pending" ? "active" : e.invitation_state === "revoked" || e.invitation_state === "expired" ? "danger" : "neutral"
	};
}
function ve(e) {
	return e.invite_only === !0 || e.account === null;
}
function ye(e) {
	let t = e.latest_execution;
	return {
		primary: (ve(e) ? {
			queued: "排队发送邀请",
			running: "正在发送邀请",
			waiting: "等待发送邀请"
		}[t.status] : void 0) || ue(t.status),
		secondary: [pe(t.stage), t.waiting_reason_code ? U(t.waiting_reason_code) : ""].filter(Boolean).join(" · "),
		tone: de(t.status)
	};
}
function be(e) {
	let t = e.latest_execution, n = t.error_info;
	return n ? {
		label: U(n.code, n),
		secondary: n.code,
		detail: n.message,
		tone: "danger"
	} : t.waiting_reason_code ? {
		label: U(t.waiting_reason_code),
		secondary: "等待处理",
		detail: "",
		tone: "warning"
	} : e.membership_state === "joined" ? {
		label: "已确认入组",
		secondary: "",
		detail: "",
		tone: "success"
	} : le.has(t.status) ? {
		label: ve(e) ? "正在发送邀请" : "正在处理加入",
		secondary: "",
		detail: "",
		tone: "active"
	} : ve(e) && e.invitation_state === "pending" ? {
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
function xe(e) {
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
function Se(e) {
	let t = String(e || "").trim();
	if (!t) return "TM";
	let n = t.split(/[\s\-_·]+/).filter(Boolean);
	return (n.length >= 2 ? Array.from(n[0])[0] + Array.from(n[1])[0] : Array.from(t).slice(0, 2).join("")).toUpperCase();
}
function Ce(e) {
	return !!(e && (e.last_sync_status === "queued" || e.last_sync_status === "running" || (e.processing_count ?? 0) > 0));
}
// src/features/teams/TeamBindModal.vue?vue&type=script&setup=true&lang.ts
var we = ["aria-busy"], Te = { class: "tm-dialog__head" }, Ee = { class: "tm-dialog__kicker" }, De = {
	id: "teamBindDialogTitle",
	class: "tm-dialog__title"
}, Oe = { class: "tm-dialog__desc" }, ke = { class: "tm-mono" }, Ae = ["disabled"], je = { class: "tm-dialog__body" }, Me = { class: "tm-field" }, Ne = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, Pe = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, Fe = ["disabled", "onKeydown"], Ie = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Le = { class: "tm-banner__copy" }, Re = {
	key: 1,
	class: "tm-field__hint",
	role: "status"
}, ze = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, Be = { class: "tm-banner__copy" }, Ve = ["aria-busy"], He = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Ue = {
	key: 1,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, We = ["onClick"], Ge = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Ke = [
	"checked",
	"aria-label",
	"onChange"
], qe = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, Je = { class: "tm-cell-primary" }, Ye = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Xe = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Ze = { class: "tm-badge tm-badge--neutral" }, Qe = {
	key: 1,
	class: "tm-badge tm-badge--active"
}, $e = {
	key: 0,
	class: "tm-cell-sub tm-local-manager-associations",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, et = {
	key: 1,
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, tt = ["disabled", "onClick"], nt = {
	key: 3,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "space-between",
		gap: "8px",
		"padding-top": "2px"
	}
}, rt = { class: "tm-field__hint" }, it = ["disabled"], at = {
	key: 0,
	class: "tm-field"
}, ot = {
	class: "tm-probe-stepper",
	role: "status",
	"aria-live": "polite"
}, st = { class: "tm-probe-step__dot" }, ct = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, lt = { class: "tm-banner__copy" }, ut = ["disabled"], dt = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, ft = ["disabled"], pt = {
	key: 2,
	class: "tm-field"
}, mt = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, ht = { class: "tm-field__hint" }, gt = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, _t = {
	key: 1,
	class: "tm-workspace-list"
}, vt = [
	"aria-checked",
	"aria-disabled",
	"onClick"
], yt = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0",
	flex: "1"
} }, bt = [
	"checked",
	"disabled",
	"onChange"
], xt = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, St = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Ct = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, wt = { class: "tm-plan-tag" }, Tt = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "10px",
		"flex-wrap": "wrap"
	}
}, Et = {
	key: 0,
	class: "tm-cell-sub is-danger"
}, Dt = {
	key: 3,
	class: "tm-field"
}, Ot = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, kt = { class: "tm-form-grid" }, At = { class: "tm-field" }, jt = ["placeholder", "disabled"], Mt = { class: "tm-field" }, Nt = ["disabled"], Pt = {
	key: 4,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ft = { class: "tm-banner__copy" }, It = { class: "tm-dialog__foot" }, Lt = { class: "tm-field__hint" }, Rt = { class: "tm-dialog__foot-right" }, zt = ["disabled"], Bt = ["disabled"], Vt = /* @__PURE__ */ t({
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
		], s = e, c = t, l = h();
		ne(l, () => s.open && s.visible, () => s.visible);
		let u = h(""), m = h(!1), _ = h(""), S = h([]), C = h(null), w = h({}), O = h(!1), j = h(""), P = h(null), F = h(!1), I = h(""), L = h(""), R = h(Date.now()), z = h(""), re = h(""), B = h(""), V = h(!1), H = h(null), W = h(!1), G = null, K = null, ae = null, J = !1, oe = null, se = null, Y = null, X = 0, Z = x(() => s.open && s.visible), Q = x(() => s.mode === "change_manager"), ce = x(() => S.value.find((e) => e.id === C.value) ?? null), le = x(() => F.value || P.value?.status === "queued" || P.value?.status === "running"), ue = x(() => {
			if (W.value) return !0;
			if (!P.value || !P.value.expires_at) return !1;
			let e = Date.parse(P.value.expires_at);
			return Number.isFinite(e) && e <= R.value;
		}), de = x(() => P.value?.workspaces.find((e) => e.workspace_id === L.value) ?? null), fe = x(() => {
			let e = P.value;
			if (!e) return -1;
			if (e.status === "success" || e.stage === "complete") return r.length;
			let t = r.findIndex((t) => t.key === e.stage);
			return t >= 0 ? t : e.status === "queued" ? 0 : 1;
		}), pe = x(() => {
			if (V.value || le.value || ue.value || !P.value || P.value.status !== "success" || P.value.manager_account.id !== C.value) return !1;
			let e = de.value;
			return !(!e || !qt(e) || Q.value && !s.team);
		});
		function $() {
			oe !== null && (window.clearTimeout(oe), oe = null), se !== null && (window.clearInterval(se), se = null), Y !== null && (window.clearTimeout(Y), Y = null);
		}
		function me() {
			oe !== null && (window.clearTimeout(oe), oe = null), K &&= (K.abort(), null), F.value = !1;
		}
		function he() {
			Y !== null && (window.clearTimeout(Y), Y = null), G &&= (G.abort(), null);
		}
		function ge() {
			ae?.abort(), ae = null, O.value = !1;
		}
		function _e() {
			he(), me(), ge(), $(), u.value = "", m.value = !1, _.value = "", S.value = [], w.value = {}, J = !1, j.value = "", C.value = null, P.value = null, I.value = "", L.value = "", z.value = "", re.value = "", B.value = "", H.value = null, W.value = !1, R.value = Date.now();
		}
		function ve(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		async function ye() {
			if (!Z.value || J || ae) return;
			let e = new AbortController(), t = X;
			ae = e, O.value = !0, j.value = "";
			let n = () => t === X && ae === e && Z.value && !e.signal.aborted;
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
				j.value = e instanceof Error ? e.message : "读取本地关联失败";
			} finally {
				n() && (ae = null, O.value = !1);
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
			if (!Z.value) return;
			he();
			let e = new AbortController();
			G = e, m.value = !0, _.value = "";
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
				if (e.signal.aborted || G !== e || !Z.value) return;
				let a = i ? k(i) : null;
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
				S.value = o, !C.value && o.length === 1 && !Vt(o[0]) && (C.value = o[0].id);
			} catch (t) {
				if (ve(t) || e.signal.aborted || G !== e) return;
				_.value = t instanceof Error ? t.message : "加载账号列表失败";
			} finally {
				G === e && (G = null, m.value = !1);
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
		function Vt(e) {
			return Q.value && s.team?.manager_account.id === e.id;
		}
		function Ht(e) {
			le.value || V.value || (C.value !== e && (me(), se !== null && (window.clearInterval(se), se = null), P.value = null, I.value = "", L.value = "", W.value = !1), C.value = e, B.value = "", H.value = null);
		}
		function Ut(e) {
			let t = e.workspaces || [];
			if (Q.value) {
				let e = t.find((e) => qt(e));
				L.value = e?.workspace_id ?? "";
				return;
			}
			if (e.suggested_workspace_id && t.some((t) => t.workspace_id === e.suggested_workspace_id && qt(t))) {
				L.value = e.suggested_workspace_id;
				return;
			}
			let n = t.filter(qt);
			L.value = n.length === 1 ? n[0].workspace_id : "";
		}
		function Wt() {
			se === null && (se = window.setInterval(() => {
				R.value = Date.now();
			}, 5e3));
		}
		async function Gt(e, t) {
			if (Z.value && !t.signal.aborted) try {
				let n = await s.api.getBindingProbe(e, t.signal);
				if (t.signal.aborted || !Z.value) return;
				if (P.value = n, R.value = Date.now(), n.status === "queued" || n.status === "running") {
					oe = window.setTimeout(() => {
						oe = null, Gt(e, t);
					}, 1500);
					return;
				}
				F.value = !1, n.status === "success" ? (Ut(n), Wt()) : (n.status === "failed" || n.status === "interrupted" || n.status === "cancelled") && (I.value = n.error_info?.message || U(n.error_info?.code) || "工作区核验失败");
			} catch (e) {
				if (ve(e) || t.signal.aborted) return;
				F.value = !1, I.value = e instanceof N || e instanceof Error ? e.message : "轮询探测状态失败";
			}
		}
		async function Kt(e) {
			let t = e ?? C.value;
			if (!t || V.value) return;
			C.value = t, me();
			let n = new AbortController();
			K = n, F.value = !0, I.value = "", B.value = "", H.value = null, W.value = !1, L.value = "", P.value = null;
			try {
				let e = await s.api.createBindingProbe({
					manager_account_id: M(t, "管理母号 ID"),
					...Q.value && s.team ? { target_workspace_id: s.team.workspace_id } : {}
				}, n.signal);
				if (n.signal.aborted || !Z.value) return;
				await Gt(e.probe_id, n);
			} catch (e) {
				if (ve(e) || n.signal.aborted) return;
				F.value = !1, I.value = e instanceof N || e instanceof Error ? e.message : "发起绑定探测失败";
			}
		}
		function qt(e) {
			return e.workspace_type === "team" && e.can_manage === !0 && (!Q.value || e.workspace_id === s.team?.workspace_id);
		}
		function Jt(e) {
			!qt(e) || V.value || ue.value || (L.value = e.workspace_id, B.value = "", H.value = null);
		}
		function Yt(e) {
			return e == null || !Number.isFinite(e) ? "未返回席位" : `已购 ${e} 席`;
		}
		function Xt(e) {
			return e.workspace_type === "team" ? e.can_manage === !0 ? Q.value && e.workspace_id !== s.team?.workspace_id ? "更换母号仅核验当前工作区" : "当前工作区不可选" : "母号管理权限尚未确认" : "尚未确认是 Team 工作区";
		}
		function Zt(e) {
			let t = fe.value;
			return P.value?.status === "success" || e < t ? { "is-done": !0 } : e === t && le.value ? { "is-current": !0 } : {};
		}
		function Qt() {
			let e = re.value.trim();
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
			if (!Z.value || !pe.value || !P.value || !de.value) return;
			let e = X, t = () => e === X && s.open, n = P.value, r = de.value, i = s.team;
			if (B.value = "", H.value = null, !Q.value) {
				let e = z.value.trim();
				if (e.length > 120) {
					B.value = "本地显示别名不能超过 120 个字符";
					return;
				}
				let i = Qt();
				if (!i.ok) {
					B.value = i.message;
					return;
				}
				V.value = !0;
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
					if (e instanceof N) {
						if (e.code === "team_probe_expired" || e.code === "probe_expired") {
							W.value = !0, B.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						if (e.code === "team_already_bound") {
							let t = A(e.details.existing_team_id);
							H.value = t, B.value = e.message || "该工作区已在本地绑定，可直接打开已有 Team";
							return;
						}
						B.value = e.message || U(e.code);
					} else B.value = e instanceof Error ? e.message : "绑定工作区失败";
				} finally {
					t() && (V.value = !1);
				}
			} else if (i) {
				V.value = !0;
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
					if (e instanceof N) {
						if (e.code === "team_probe_expired" || e.code === "probe_expired") {
							W.value = !0, B.value = "核验结果已过期，请重新探测后再提交";
							return;
						}
						B.value = e.message || U(e.code);
					} else B.value = e instanceof Error ? e.message : "更换管理母号失败";
				} finally {
					t() && (V.value = !1);
				}
			}
		}
		function en() {
			V.value || (he(), me(), ge(), c("close"));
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
			++X, V.value = !1, _e(), Z.value && (xe(), ye());
		}, {
			immediate: !0,
			flush: "sync"
		}), i(Z, (e) => {
			if (!e) he(), me(), ge(), $();
			else if (G || xe(), ye(), P.value?.status === "queued" || P.value?.status === "running") {
				let e = new AbortController();
				K = e, F.value = !0, Gt(P.value.id, e);
			} else P.value?.status === "success" && (R.value = Date.now(), Wt());
		}, { flush: "sync" }), ee(() => {
			++X, he(), me(), ge(), $();
		}), (t, i) => (n(), E("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamBindDialogTitle",
			"aria-busy": V.value || le.value,
			onCancel: y(en, ["prevent"]),
			onClick: tn
		}, [
			v("div", Te, [v("div", null, [
				v("p", Ee, g(Q.value ? "TEAM MANAGER HANDOVER" : "TEAM WORKSPACE BINDING"), 1),
				v("h3", De, g(Q.value ? "更换管理母号" : "绑定已有 Team 工作区"), 1),
				v("p", Oe, [Q.value && e.team ? (n(), E(p, { key: 0 }, [
					i[7] ||= D(" 目标工作区：", -1),
					v("strong", null, g(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					i[8] ||= D(" （", -1),
					v("span", ke, g(e.team.workspace_id), 1),
					i[9] ||= D("），仅切换执行管理的本地母号，不转移远端所有权。 ", -1)
				], 64)) : (n(), E(p, { key: 1 }, [D(" 选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭弹窗",
				disabled: V.value,
				onClick: en
			}, " × ", 8, Ae)]),
			v("div", je, [
				v("section", Me, [
					v("div", Ne, [i[11] ||= v("span", { class: "tm-field__label" }, "1. 选择管理母号（包含已归档账号）", -1), v("div", Pe, [
						i[10] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 24 24",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "11",
							cy: "11",
							r: "7"
						}), v("path", { d: "m20 20-3.5-3.5" })], -1),
						a(v("input", {
							"onUpdate:modelValue": i[0] ||= (e) => u.value = e,
							type: "search",
							placeholder: "搜索账号邮箱或 #ID…",
							"aria-label": "搜索管理母号",
							disabled: V.value,
							onInput: Se,
							onKeydown: f(y(xe, ["prevent"]), ["enter"])
						}, null, 40, Fe), [[te, u.value]]),
						u.value ? (n(), E("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Ce
						}, " × ")) : d("", !0)
					])]),
					_.value ? (n(), E("div", Ie, [v("div", Le, g(_.value), 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: xe
					}, "重试")])) : d("", !0),
					O.value ? (n(), E("div", Re, " 正在读取本地管理母号关联… ")) : d("", !0),
					j.value ? (n(), E("div", ze, [v("div", Be, "读取本地管理母号关联失败：" + g(j.value) + "，暂未取得完整关联。", 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: ye
					}, "重试关联读取")])) : d("", !0),
					v("div", {
						class: "tm-candidate-list",
						style: { "max-height": "210px" },
						"aria-busy": m.value
					}, [m.value && !S.value.length ? (n(), E("div", He, " 正在搜索本地账号… ")) : S.value.length ? d("", !0) : (n(), E("div", Ue, " 未找到匹配的本地账号，请调整搜索关键字。 ")), (n(!0), E(p, null, o(S.value, (e) => (n(), E("div", {
						key: e.id,
						class: b(["tm-candidate-row", { "is-selected": C.value === e.id }]),
						style: { cursor: "pointer" },
						onClick: (t) => Ht(e.id)
					}, [v("div", Ge, [v("input", {
						type: "radio",
						name: "tm_bind_manager_account",
						checked: C.value === e.id,
						"aria-label": `选择母号 ${e.email}`,
						onChange: (t) => Ht(e.id)
					}, null, 40, Ke), v("div", qe, [
						v("div", Je, [
							v("span", null, g(e.email), 1),
							v("span", Ye, "#" + g(e.id), 1),
							e.archived ? (n(), E("span", Xe, "已归档")) : d("", !0),
							v("span", Ze, g(e.account_status), 1),
							Vt(e) ? (n(), E("span", Qe, "当前母号")) : d("", !0)
						]),
						w.value[e.id]?.length ? (n(), E("div", $e, [i[12] ||= v("span", null, "本地管理母号：", -1), (n(!0), E(p, null, o(w.value[e.id], (e) => (n(), E("span", {
							key: e.id,
							class: "acc-team-pill"
						}, g(e.display_name || e.name || e.workspace_id), 1))), 128))])) : d("", !0),
						e.team_memberships.length ? (n(), E("div", et, [i[13] ||= v("span", null, "已关联 Team：", -1), (n(!0), E(p, null, o(e.team_memberships, (e) => (n(), E("span", {
							key: `${e.team_id}:${e.workspace_id}`,
							class: "acc-team-pill"
						}, g(e.display_name || e.name || `Team #${e.team_id}`) + " · " + g(T(ie)(e.role)), 1))), 128))])) : d("", !0)
					])]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: le.value || V.value,
						onClick: y((t) => Kt(e.id), ["stop"])
					}, g(le.value && C.value === e.id ? "探测中…" : "探测并核验工作区"), 9, tt)], 10, We))), 128))], 8, Ve),
					ce.value ? (n(), E("div", nt, [v("span", rt, [
						i[14] ||= D(" 已选账号：", -1),
						v("strong", null, g(ce.value.email), 1),
						D("（#" + g(ce.value.id) + "） ", 1)
					]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary tm-btn--sm",
						disabled: le.value || V.value,
						onClick: i[1] ||= (e) => Kt()
					}, g(le.value ? "正在探测工作区…" : "探测并核验工作区"), 9, it)])) : d("", !0)
				]),
				P.value || F.value || I.value ? (n(), E("section", at, [
					i[15] ||= v("span", { class: "tm-field__label" }, "2. 工作区核验进度", -1),
					v("div", ot, [(n(), E(p, null, o(r, (e, t) => v("div", {
						key: e.key,
						class: b(["tm-probe-step", Zt(t)])
					}, [v("span", st, g(Zt(t)["is-done"] ? "✓" : t + 1), 1), v("span", null, g(e.label), 1)], 2)), 64))]),
					I.value ? (n(), E("div", ct, [v("div", lt, [v("span", null, g(I.value), 1)]), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: !C.value || le.value || V.value,
						onClick: i[2] ||= (e) => Kt()
					}, " 重新探测 ", 8, ut)])) : d("", !0)
				])) : d("", !0),
				P.value && P.value.status === "success" && ue.value ? (n(), E("div", dt, [i[16] ||= v("div", { class: "tm-banner__copy" }, [v("span", null, "核验结果已过期，请重新探测后继续确认绑定。")], -1), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: !C.value || le.value || V.value,
					onClick: i[3] ||= (e) => Kt()
				}, " 重新探测 ", 8, ft)])) : d("", !0),
				P.value && P.value.status === "success" ? (n(), E("section", pt, [v("div", mt, [i[17] ||= v("span", { class: "tm-field__label" }, "3. 选择目标工作区（单选确认）", -1), v("span", ht, " 核验账号：" + g(P.value.manager_account.email || `#${P.value.manager_account.id}`), 1)]), P.value.workspaces.length ? (n(), E("div", _t, [(n(!0), E(p, null, o(P.value.workspaces, (e) => (n(), E("div", {
					key: e.workspace_id,
					class: b(["tm-workspace-option", {
						"is-selected": L.value === e.workspace_id,
						"is-disabled": !qt(e) || ue.value
					}]),
					role: "radio",
					"aria-checked": L.value === e.workspace_id,
					"aria-disabled": !qt(e) || ue.value,
					onClick: (t) => Jt(e)
				}, [v("div", yt, [v("input", {
					type: "radio",
					name: "tm_probe_workspace",
					checked: L.value === e.workspace_id,
					disabled: !qt(e) || ue.value || V.value,
					style: { "margin-top": "3px" },
					onChange: (t) => Jt(e)
				}, null, 40, bt), v("div", xt, [
					v("div", St, [
						v("span", null, g(e.name || e.workspace_id), 1),
						v("span", Ct, g(e.workspace_id), 1),
						v("span", wt, g(e.workspace_type === "team" ? "Team" : e.workspace_type === "personal" ? "个人空间" : "类型待确认"), 1),
						v("span", { class: b(["tm-badge", `tm-badge--${T(q)(e.role)}`]) }, g(T(ie)(e.role)), 3),
						v("span", { class: b(["tm-badge", e.can_manage === !0 ? "tm-badge--success" : e.can_manage === !1 ? "tm-badge--danger" : "tm-badge--neutral"]) }, g(e.can_manage === !0 ? "可管理" : e.can_manage === !1 ? "无管理权限" : "权限待确认"), 3)
					]),
					v("div", Tt, [v("span", null, g(Yt(e.purchased_seats)), 1)]),
					qt(e) ? d("", !0) : (n(), E("div", Et, " 不可选原因：" + g(Xt(e)), 1))
				])])], 10, vt))), 128))])) : (n(), E("div", gt, [...i[18] ||= [v("div", { class: "tm-banner__copy" }, "未在该账号下发现任何工作区。", -1)]]))])) : d("", !0),
				!Q.value && P.value && P.value.status === "success" && de.value ? (n(), E("section", Dt, [
					i[24] ||= v("span", { class: "tm-field__label" }, "4. 本地显示与席位上限设置（可选）", -1),
					de.value.purchased_seats === null ? (n(), E("div", Ot, [...i[19] ||= [v("div", { class: "tm-banner__copy" }, " 远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。 ", -1)]])) : d("", !0),
					v("div", kt, [v("label", At, [
						i[20] ||= v("span", { class: "tm-field__label" }, "本地显示别名（display_name）", -1),
						a(v("input", {
							"onUpdate:modelValue": i[4] ||= (e) => z.value = e,
							type: "text",
							maxlength: "120",
							placeholder: de.value.name || "留空则使用远端工作区名称",
							disabled: V.value
						}, null, 8, jt), [[te, z.value]]),
						i[21] ||= v("span", { class: "tm-field__hint" }, "留空将展示远端工作区名称，最多 120 字符。", -1)
					]), v("label", Mt, [
						i[22] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
						a(v("input", {
							"onUpdate:modelValue": i[5] ||= (e) => re.value = e,
							type: "text",
							inputmode: "numeric",
							placeholder: "正整数（含母号），留空不设上限",
							disabled: V.value
						}, null, 8, Nt), [[te, re.value]]),
						i[23] ||= v("span", { class: "tm-field__hint" }, " 默认策略仅使用已购剩余席位；同时设置时取两者较小值。 ", -1)
					])])
				])) : d("", !0),
				B.value ? (n(), E("div", Pt, [v("div", Ft, g(B.value), 1), H.value ? (n(), E("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: i[6] ||= (e) => c("openExistingTeam", H.value)
				}, " 打开已绑定 Team ")) : d("", !0)])) : d("", !0)
			]),
			v("div", It, [v("span", Lt, [Q.value ? (n(), E(p, { key: 0 }, [D(" 仅更新本地执行管理身份，不自动退出或修改原有成员事实 ")], 64)) : (n(), E(p, { key: 1 }, [D(" 确认绑定后将立即入队后台首次成员与邀请同步任务 ")], 64))]), v("div", Rt, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: V.value,
				onClick: en
			}, " 取消 ", 8, zt), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !pe.value,
				onClick: $t
			}, g(V.value ? "提交中…" : Q.value ? "确认更换母号" : "确认绑定工作区"), 9, Bt)])])
		], 40, we));
	}
}), Ht = ["aria-busy"], Ut = { class: "tm-dialog__head" }, Wt = { class: "tm-dialog__desc" }, Gt = { class: "tm-mono" }, Kt = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px"
} }, qt = ["disabled"], Jt = { class: "tm-dialog__body" }, Yt = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "10px",
	"flex-wrap": "wrap"
} }, Xt = {
	class: "tm-search-box",
	style: {
		flex: "1 1 260px",
		"max-width": "340px"
	}
}, Zt = ["onKeydown"], Qt = {
	class: "tm-filter-pills",
	role: "group",
	"aria-label": "候选筛选条件"
}, $t = {
	key: 0,
	style: {
		padding: "12px 14px",
		border: "1px solid var(--ui-color-border)",
		"border-radius": "9px",
		background: "var(--ui-color-surface-subtle)",
		display: "grid",
		gap: "10px"
	}
}, en = { class: "tm-field" }, tn = ["disabled"], nn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px"
} }, rn = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, an = {
	key: 1,
	class: "tm-field__hint"
}, on = ["disabled"], sn = {
	key: 0,
	style: {
		display: "grid",
		gap: "8px",
		"padding-top": "8px",
		"border-top": "1px solid var(--ui-color-border)",
		"font-size": "12px"
	}
}, cn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "12px",
	"flex-wrap": "wrap"
} }, ln = { key: 0 }, un = { key: 1 }, dn = { key: 2 }, fn = {
	key: 0,
	style: {
		display: "grid",
		gap: "3px",
		color: "var(--ui-color-text-secondary)"
	}
}, pn = {
	key: 1,
	style: { color: "var(--ui-color-danger, #b91c1c)" }
}, mn = {
	key: 2,
	style: {
		display: "grid",
		gap: "6px"
	}
}, hn = { class: "tm-mono" }, gn = [
	"checked",
	"disabled",
	"onChange"
], _n = { class: "tm-mono" }, vn = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, yn = {
	key: 1,
	class: "tm-field__hint"
}, bn = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, xn = { class: "tm-banner__copy" }, Sn = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"font-size": "12px"
} }, Cn = ["disabled"], wn = { class: "tm-field__hint tm-tabular" }, Tn = ["aria-busy"], En = {
	key: 0,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Dn = {
	key: 1,
	style: {
		padding: "24px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, On = {
	class: "tm-candidate-row__left",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, kn = [
	"checked",
	"disabled",
	"onChange"
], An = {
	class: "tm-cell-stack",
	style: { "min-width": "0" }
}, jn = {
	class: "tm-cell-primary",
	style: { "flex-wrap": "wrap" }
}, Mn = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Nn = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Pn = {
	key: 1,
	class: "tm-badge tm-badge--success"
}, Fn = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, In = {
	key: 3,
	class: "tm-badge tm-badge--neutral"
}, Ln = {
	key: 4,
	class: "tm-badge tm-badge--danger"
}, Rn = {
	key: 0,
	class: "tm-cell-sub"
}, zn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "6px",
	flex: "none"
} }, Bn = {
	key: 0,
	class: "tm-badge tm-badge--warning"
}, Vn = {
	key: 2,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, Hn = ["disabled"], Un = { class: "tm-field__hint tm-tabular" }, Wn = ["disabled"], Gn = { class: "tm-dialog__foot" }, Kn = { style: {
	display: "flex",
	"align-items": "center",
	gap: "10px"
} }, qn = { class: "tm-tabular" }, Jn = ["disabled"], Yn = { class: "tm-dialog__foot-right" }, Xn = ["disabled"], Zn = 20, Qn = /* @__PURE__ */ t({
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
		let r = e, s = t, l = h();
		ne(l, () => r.open && r.visible, () => r.visible);
		let u = h(""), m = h(!0), _ = h(!1), S = h(!1), C = h(!1), w = h(!1), T = h(1), O = h(0), k = h(!1), A = h(""), j = h([]), M = h([]), P = c({}), F = h(!1), I = h(""), L = h(!1), R = h(""), z = h(null), re = null, B = null, V = null, H = x(() => r.open && r.visible), W = x(() => new Set(M.value)), G = x(() => Math.max(1, Math.ceil(O.value / Zn))), K = x(() => j.value.filter((e) => !e.disabled)), ie = x(() => K.value.length > 0 && K.value.every((e) => W.value.has(e.account.id)));
		function q(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function ae() {
			V !== null && (window.clearTimeout(V), V = null), re &&= (re.abort(), null), B &&= (B.abort(), null), k.value = !1, L.value = !1;
		}
		function J() {
			M.value = [];
			for (let e of Object.keys(P)) delete P[e];
		}
		function oe() {
			ae(), u.value = "", m.value = !0, _.value = !1, S.value = !1, C.value = !1, w.value = !1, T.value = 1, O.value = 0, j.value = [], A.value = "", J(), F.value = !1, I.value = "", R.value = "", z.value = null;
		}
		function se() {
			return {
				page: T.value,
				page_size: Zn,
				...u.value.trim() ? { q: u.value.trim() } : {},
				scope: m.value ? "unassigned" : "all",
				archived: w.value ? "all" : "0",
				..._.value ? { has_access_token: "true" } : {},
				...S.value ? { has_password: "true" } : {},
				...C.value ? { totp_enabled: "true" } : {}
			};
		}
		async function Y() {
			if (!H.value || !r.team) return;
			re && re.abort();
			let e = new AbortController();
			re = e, k.value = !0, A.value = "";
			try {
				let t = await r.api.listCandidates(r.team.id, se(), e.signal);
				if (e.signal.aborted || !H.value) return;
				j.value = t.items, O.value = t.total;
			} catch (t) {
				if (q(t) || e.signal.aborted) return;
				A.value = t instanceof N || t instanceof Error ? t.message : "加载候选账号失败";
			} finally {
				re === e && (re = null, k.value = !1);
			}
		}
		function X() {
			T.value = 1, Y();
		}
		function Z() {
			V !== null && window.clearTimeout(V), V = window.setTimeout(() => {
				V = null, X();
			}, 260);
		}
		function Q() {
			u.value = "", X();
		}
		function ce(e, t) {
			W.value.has(e) || (M.value = [...M.value, e]), t && !Object.hasOwn(P, e) && (P[e] = t);
		}
		function le(e) {
			W.value.has(e) && (M.value = M.value.filter((t) => t !== e)), delete P[e];
		}
		function ue(e, t, n) {
			n && (W.value.has(e) ? le(e) : ce(e, t));
		}
		function de() {
			if (ie.value) {
				let e = new Set(K.value.map((e) => e.account.id));
				M.value = M.value.filter((t) => !e.has(t));
				for (let t of e) delete P[t];
			} else for (let e of K.value) ce(e.account.id, e.account.email);
		}
		function fe(e) {
			return e.category === "another_team" && e.other_teams.length ? `已归属「${e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")}」` : e.reason_code ? U(e.reason_code) : pe(e.category).label;
		}
		function pe(e) {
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
		async function $() {
			if (!r.team || L.value) return;
			let e = I.value.split(/[\r\n,;，；\t ]+/).map((e) => e.trim()).filter(Boolean);
			if (!e.length) {
				R.value = "请先粘贴邮箱地址或本地账号 ID";
				return;
			}
			B && B.abort();
			let t = new AbortController();
			B = t, L.value = !0, R.value = "";
			try {
				let n = await r.api.resolveCandidates(r.team.id, e, t.signal);
				if (t.signal.aborted || !H.value) return;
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
				z.value = {
					matchedSelectable: i,
					matchedIneligible: a,
					notFound: o,
					ambiguous: c
				}, i > 0 && s("notify", `已解析并勾选 ${i} 个可选账号`);
			} catch (e) {
				if (q(e) || t.signal.aborted) return;
				R.value = e instanceof N || e instanceof Error ? e.message : "解析输入账号失败";
			} finally {
				B === t && (B = null, L.value = !1);
			}
		}
		function me(e) {
			e < 1 || e > G.value || k.value || (T.value = e, Y());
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
				expectedEmails: { ...P }
			});
		}
		function _e() {
			ae(), s("close");
		}
		function ve(e) {
			let t = l.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && _e();
		}
		return i(() => [H.value, r.team?.id], ([e]) => {
			e ? (oe(), Y()) : ae();
		}, { immediate: !0 }), ee(() => {
			ae();
		}), (t, r) => (n(), E("dialog", {
			ref_key: "dialogRef",
			ref: l,
			class: "tm-dialog tm-dialog--xl",
			"aria-labelledby": "teamCandidatePickerTitle",
			"aria-busy": k.value || L.value,
			onCancel: y(_e, ["prevent"]),
			onClick: ve
		}, [
			v("div", Ut, [v("div", null, [
				r[13] ||= v("p", { class: "tm-dialog__kicker" }, "CANDIDATE PICKER", -1),
				r[14] ||= v("h3", {
					id: "teamCandidatePickerTitle",
					class: "tm-dialog__title"
				}, " 选择待加入账号 ", -1),
				v("p", Wt, [e.team ? (n(), E(p, { key: 0 }, [
					r[10] ||= D(" 目标 Team：", -1),
					v("strong", null, g(e.team.display_name || e.team.name || e.team.workspace_id), 1),
					r[11] ||= D(" （", -1),
					v("span", Gt, g(e.team.workspace_id), 1),
					r[12] ||= D("），默认聚焦未归属任何 Team 的账号。 ", -1)
				], 64)) : d("", !0)])
			]), v("div", Kt, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--soft tm-btn--sm",
				disabled: !e.team,
				onClick: he
			}, " 去账号页高级筛选选人 → ", 8, qt), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭候选选人器",
				onClick: _e
			}, " × ")])]),
			v("div", Jt, [
				v("div", Yt, [v("div", Xt, [
					r[15] ||= v("svg", {
						class: "tm-search-box__icon",
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [v("circle", {
						cx: "11",
						cy: "11",
						r: "7"
					}), v("path", { d: "m20 20-3.5-3.5" })], -1),
					a(v("input", {
						"onUpdate:modelValue": r[0] ||= (e) => u.value = e,
						type: "search",
						placeholder: "搜索候选账号邮箱或 #ID…",
						"aria-label": "搜索候选账号",
						onInput: Z,
						onKeydown: f(y(X, ["prevent"]), ["enter"])
					}, null, 40, Zt), [[te, u.value]]),
					u.value ? (n(), E("button", {
						key: 0,
						type: "button",
						class: "tm-search-box__clear",
						"aria-label": "清空搜索",
						onClick: Q
					}, " × ")) : d("", !0)
				]), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: r[1] ||= (e) => F.value = !F.value
				}, g(F.value ? "收起批量粘贴解析" : "批量粘贴邮箱或账号 ID"), 1)]),
				v("div", Qt, [
					v("button", {
						type: "button",
						class: b(["tm-pill-toggle", { "is-active": m.value }]),
						onClick: r[2] ||= (e) => {
							m.value = !m.value, X();
						}
					}, " 仅未归属任何 Team ", 2),
					v("button", {
						type: "button",
						class: b(["tm-pill-toggle", { "is-active": _.value }]),
						onClick: r[3] ||= (e) => {
							_.value = !_.value, X();
						}
					}, " 有 Token ", 2),
					v("button", {
						type: "button",
						class: b(["tm-pill-toggle", { "is-active": S.value }]),
						onClick: r[4] ||= (e) => {
							S.value = !S.value, X();
						}
					}, " 有密码 ", 2),
					v("button", {
						type: "button",
						class: b(["tm-pill-toggle", { "is-active": C.value }]),
						onClick: r[5] ||= (e) => {
							C.value = !C.value, X();
						}
					}, " 已启用 2FA ", 2),
					v("button", {
						type: "button",
						class: b(["tm-pill-toggle", { "is-active": w.value }]),
						onClick: r[6] ||= (e) => {
							w.value = !w.value, X();
						}
					}, " 包含归档账号 ", 2)
				]),
				F.value ? (n(), E("section", $t, [
					v("div", en, [r[16] ||= v("div", { style: {
						display: "flex",
						"align-items": "center",
						"justify-content": "space-between",
						gap: "8px"
					} }, [v("span", { class: "tm-field__label" }, "粘贴多行或逗号分隔的邮箱 / 本地账号 ID"), v("span", { class: "tm-field__hint" }, "仅查询本地账号集合，不触发登录或远端请求")], -1), a(v("textarea", {
						"onUpdate:modelValue": r[7] ||= (e) => I.value = e,
						rows: "3",
						placeholder: "例如：\nuser-a@example.com\n1024, 1025",
						disabled: L.value
					}, null, 8, tn), [[te, I.value]])]),
					v("div", nn, [R.value ? (n(), E("span", rn, g(R.value), 1)) : (n(), E("span", an, "系统将自动识别可选账号并勾选，列出未命中与同名冲突项")), v("button", {
						type: "button",
						class: "tm-btn tm-btn--soft tm-btn--sm",
						disabled: L.value,
						onClick: $
					}, g(L.value ? "解析中…" : "解析并勾选"), 9, on)]),
					z.value ? (n(), E("div", sn, [
						v("div", cn, [
							v("span", null, [
								r[17] ||= D(" 自动勾选可选：", -1),
								v("strong", null, g(z.value.matchedSelectable), 1),
								r[18] ||= D(" 个 ", -1)
							]),
							z.value.matchedIneligible.length ? (n(), E("span", ln, [
								r[19] ||= D(" 不可选跳过：", -1),
								v("strong", null, g(z.value.matchedIneligible.length), 1),
								r[20] ||= D(" 个 ", -1)
							])) : d("", !0),
							z.value.notFound.length ? (n(), E("span", un, [
								r[21] ||= D(" 未找到：", -1),
								v("strong", null, g(z.value.notFound.length), 1),
								r[22] ||= D(" 项 ", -1)
							])) : d("", !0),
							z.value.ambiguous.length ? (n(), E("span", dn, [
								r[23] ||= D(" 同名冲突：", -1),
								v("strong", null, g(z.value.ambiguous.length), 1),
								r[24] ||= D(" 项 ", -1)
							])) : d("", !0)
						]),
						z.value.matchedIneligible.length ? (n(), E("div", fn, [r[25] ||= v("strong", null, "不可选明细：", -1), (n(!0), E(p, null, o(z.value.matchedIneligible, (e) => (n(), E("div", { key: `skip:${e.account_id}` }, g(e.email) + " (#" + g(e.account_id) + ") — " + g(e.reason), 1))), 128))])) : d("", !0),
						z.value.notFound.length ? (n(), E("div", pn, " 未找到项：" + g(z.value.notFound.join("、")), 1)) : d("", !0),
						z.value.ambiguous.length ? (n(), E("div", mn, [r[27] ||= v("strong", null, "同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：", -1), (n(!0), E(p, null, o(z.value.ambiguous, (e) => (n(), E("div", {
							key: e.input,
							style: {
								padding: "8px 10px",
								border: "1px solid var(--ui-color-border)",
								"border-radius": "7px",
								background: "var(--ui-color-surface)",
								display: "grid",
								gap: "5px"
							}
						}, [v("div", null, [r[26] ||= D("输入项：", -1), v("span", hn, g(e.input), 1)]), (n(!0), E(p, null, o(e.candidates, (e) => (n(), E("label", {
							key: e.account.id,
							style: {
								display: "flex",
								"align-items": "center",
								gap: "8px"
							}
						}, [
							v("input", {
								type: "checkbox",
								checked: W.value.has(e.account.id),
								disabled: e.disabled,
								onChange: (t) => ue(e.account.id, e.account.email, !e.disabled)
							}, null, 40, gn),
							v("span", null, g(e.account.email), 1),
							v("span", _n, "#" + g(e.account.id), 1),
							e.account.archived ? (n(), E("span", vn, "已归档")) : d("", !0),
							v("span", { class: b(["tm-badge", `tm-badge--${pe(e.category).tone}`]) }, g(pe(e.category).label), 3),
							e.disabled && e.reason_code ? (n(), E("span", yn, g(fe(e)), 1)) : d("", !0)
						]))), 128))]))), 128))])) : d("", !0)
					])) : d("", !0)
				])) : d("", !0),
				A.value ? (n(), E("div", bn, [v("div", xn, g(A.value), 1), v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: Y
				}, "重试")])) : d("", !0),
				v("div", Sn, [v("button", {
					type: "button",
					class: "tm-link-btn",
					disabled: !K.value.length,
					onClick: de
				}, g(ie.value ? "取消勾选本页可选" : `全选本页可选 (${K.value.length})`), 9, Cn), v("span", wn, " 共 " + g(O.value) + " 条候选 · 第 " + g(T.value) + " / " + g(G.value) + " 页 ", 1)]),
				v("div", {
					class: "tm-candidate-list",
					"aria-busy": k.value
				}, [k.value && !j.value.length ? (n(), E("div", En, " 正在加载候选账号… ")) : j.value.length ? d("", !0) : (n(), E("div", Dn, " 当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。 ")), (n(!0), E(p, null, o(j.value, (e) => (n(), E("label", {
					key: e.account.id,
					class: b(["tm-candidate-row", { "is-disabled": e.disabled }])
				}, [v("div", On, [v("input", {
					type: "checkbox",
					checked: W.value.has(e.account.id),
					disabled: e.disabled,
					onChange: (t) => ue(e.account.id, e.account.email, !e.disabled)
				}, null, 40, kn), v("div", An, [v("div", jn, [
					v("span", null, g(e.account.email), 1),
					v("span", Mn, "#" + g(e.account.id), 1),
					e.account.archived ? (n(), E("span", Nn, "已归档")) : d("", !0),
					e.has_access_token ? (n(), E("span", Pn, "Token")) : d("", !0),
					e.has_password ? (n(), E("span", Fn, "密码")) : d("", !0),
					e.totp_enabled ? (n(), E("span", In, "2FA")) : d("", !0),
					e.email_status === "invalid" ? (n(), E("span", Ln, "邮箱失效")) : d("", !0)
				]), e.disabled || e.other_teams.length ? (n(), E("div", Rn, g(fe(e)), 1)) : d("", !0)])]), v("div", zn, [e.category === "another_team" && e.other_teams.length ? (n(), E("span", Bn, g(e.other_teams.map((e) => e.display_name || e.name || e.workspace_id).join("、")), 1)) : d("", !0), v("span", { class: b(["tm-badge", `tm-badge--${pe(e.category).tone}`]) }, g(pe(e.category).label), 3)])], 2))), 128))], 8, Tn),
				G.value > 1 ? (n(), E("div", Vn, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: T.value <= 1 || k.value,
						onClick: r[8] ||= (e) => me(T.value - 1)
					}, " 上一页 ", 8, Hn),
					v("span", Un, g(T.value) + " / " + g(G.value), 1),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: T.value >= G.value || k.value,
						onClick: r[9] ||= (e) => me(T.value + 1)
					}, " 下一页 ", 8, Wn)
				])) : d("", !0)
			]),
			v("div", Gn, [v("div", Kn, [v("strong", qn, "已选 " + g(M.value.length) + " 个候选账号", 1), v("button", {
				type: "button",
				class: "tm-link-btn",
				disabled: !M.value.length,
				onClick: J
			}, " 清空已选 ", 8, Jn)]), v("div", Yn, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: _e
			}, "取消"), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !M.value.length,
				onClick: ge
			}, " 下一步：本地预览与席位核对 ", 8, Xn)])])
		], 40, Ht));
	}
});
// src/features/teams/useTeamPolling.ts
function $n() {
	return typeof document < "u" && !!document.hidden;
}
function er(e) {
	let t = Math.max(500, e.intervalMs ?? 3e3), n = h(!1), r, a = !1, o = !1, s = 0, c;
	function l() {
		r !== void 0 && (clearTimeout(r), r = void 0), n.value = !1;
	}
	function d() {
		return !o && e.visible() && !$n() && e.shouldPoll();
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
	function g() {
		c = void 0, s += 1, l();
	}
	function _(e) {
		d() ? e ? m() : r === void 0 && !a && f(s) : g();
	}
	function v() {
		$n() ? g() : _(!0);
	}
	return typeof document < "u" && document.addEventListener("visibilitychange", v), i([() => e.visible(), () => e.shouldPoll()], ([e, t], n) => {
		_(n?.[0] === !1 && e === !0 && t);
	}, { immediate: !0 }), u(() => {
		o = !0, g(), typeof document < "u" && document.removeEventListener("visibilitychange", v);
	}), {
		isPolling: n,
		triggerNow: m,
		stop: g
	};
}
// src/features/teams/TeamInvitationsTab.vue?vue&type=script&setup=true&lang.ts
var tr = {
	class: "ui-list",
	"aria-label": "邀请与入组记录"
}, nr = { class: "ui-list-count" }, rr = { key: 0 }, ir = { class: "tm-search-box" }, ar = ["disabled"], or = ["disabled"], sr = ["disabled"], cr = {
	key: 0,
	class: "ui-list-bulkbar"
}, lr = { class: "ui-list-bulkbar__count" }, ur = ["aria-busy"], dr = { scope: "col" }, fr = { style: {
	display: "inline-flex",
	"align-items": "center",
	gap: "10px"
} }, pr = [
	"checked",
	"indeterminate",
	"disabled"
], mr = { scope: "col" }, hr = { style: {
	display: "grid",
	gap: "10px"
} }, gr = { class: "tm-field" }, _r = ["value"], vr = ["value"], yr = { class: "tm-field" }, br = ["value"], xr = ["value"], Sr = { class: "list-filter-actions" }, Cr = { scope: "col" }, wr = { style: {
	display: "grid",
	gap: "10px"
} }, Tr = { class: "tm-field" }, Er = ["value"], Dr = ["value"], Or = { class: "tm-field" }, kr = ["value"], Ar = ["value"], jr = { class: "list-filter-actions" }, Mr = { scope: "col" }, Nr = { scope: "col" }, Pr = { "data-label": "目标账号" }, Fr = { style: {
	display: "flex",
	"align-items": "flex-start",
	gap: "10px",
	"min-width": "0"
} }, Ir = [
	"aria-label",
	"checked",
	"onChange"
], Lr = { class: "tm-cell-stack" }, Rr = { class: "tm-cell-primary" }, zr = ["title"], Br = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "6px",
		"flex-wrap": "wrap"
	}
}, Vr = ["onClick"], Hr = {
	key: 2,
	class: "tm-badge tm-badge--neutral"
}, Ur = { "data-label": "业务事实" }, Wr = { class: "tm-cell-stack" }, Gr = { class: "tm-cell-primary" }, Kr = { class: "tm-cell-sub" }, qr = { "data-label": "执行与阶段" }, Jr = { class: "tm-cell-stack" }, Yr = { class: "tm-cell-primary" }, Xr = {
	key: 0,
	class: "tm-badge__dot"
}, Zr = ["title"], Qr = { "data-label": "结果摘要" }, $r = { key: 0 }, ei = { class: "tm-mono" }, ti = { "data-label": "时间" }, ni = { class: "tm-cell-stack" }, ri = { class: "tm-cell-sub" }, ii = { class: "tm-cell-sub" }, ai = { "data-label": "操作" }, oi = { class: "tm-row-actions" }, si = ["disabled", "onClick"], ci = ["disabled", "onClick"], li = ["onClick"], ui = {
	key: 3,
	class: "tm-cell-sub"
}, di = /* @__PURE__ */ t({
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
		let u = e, S = s, C = [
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
		], k = Object.entries(ce).map(([e, t]) => ({
			value: e,
			label: t
		})), A = Object.entries(fe).map(([e, t]) => ({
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
		}), M = h(""), N = h(null), ne = h(!1), P = h(!1), H = h(""), U = h([]), W = h(0), G = h({}), K = h(u.joinRequestId || ""), ie = h(!!u.joinRequestId), q = h(/* @__PURE__ */ new Set()), ae = h(/* @__PURE__ */ new Set()), J = h(/* @__PURE__ */ new Set()), { widths: oe, total: se, resize: X, resizeWithKeyboard: Z } = F({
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
		}), de, $ = null, me = 0, he = 0;
		function ge() {
			let e = u.teamId, t = he;
			return {
				teamId: e,
				current: () => t === he && e === u.teamId
			};
		}
		function xe(e) {
			return `tm-badge--${e}`;
		}
		function Se(e, t) {
			let n = G.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let Ce = x(() => U.value.length > 0 && U.value.every((e) => q.value.has(e.id))), we = x(() => !Ce.value && U.value.some((e) => q.value.has(e.id))), Te = x(() => q.value.size ? ae.value.size === 0 : U.value.some((e) => !ve(e))), Ee = x(() => {
			let e = q.value.size, t = ae.value.size;
			return e && t ? t === e ? "批量重试发送" : "批量重试处理" : !e && U.value.length && U.value.every(ve) ? "批量重试发送" : "批量重跑";
		});
		function De(e) {
			let t = new Set(q.value), n = new Set(ae.value);
			for (let r of U.value) e ? (t.add(r.id), ve(r) && n.add(r.id)) : (t.delete(r.id), n.delete(r.id));
			q.value = t, ae.value = n;
		}
		function Oe(e, t) {
			let n = new Set(q.value), r = new Set(ae.value);
			t ? (n.add(e.id), ve(e) && r.add(e.id)) : (n.delete(e.id), r.delete(e.id)), q.value = n, ae.value = r;
		}
		function ke() {
			q.value = /* @__PURE__ */ new Set(), ae.value = /* @__PURE__ */ new Set();
		}
		let Ae = x(() => {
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
				label: `邀请状态：${Q(j.invitation_state)}`,
				removeLabel: "清除邀请状态筛选"
			}), j.membership_state && e.push({
				key: "membership_state",
				label: `成员状态：${Y(j.membership_state)}`,
				removeLabel: "清除成员状态筛选"
			}), j.execution_status && e.push({
				key: "execution_status",
				label: `执行状态：${ue(j.execution_status)}`,
				removeLabel: "清除执行状态筛选"
			}), j.stage && e.push({
				key: "stage",
				label: `阶段：${pe(j.stage)}`,
				removeLabel: "清除阶段筛选"
			}), e;
		}), je = x(() => Ae.value.length > 0);
		function Me(e) {
			e === "q" ? (clearTimeout(de), M.value = "", j.q = "") : e === "join_request_id" ? (j.join_request_id = "", S("clear-join-request")) : e === "invitation_state" ? j.invitation_state = "" : e === "membership_state" ? j.membership_state = "" : e === "execution_status" ? j.execution_status = "" : e === "stage" && (j.stage = ""), j.page = 1, ze();
		}
		function Ne() {
			clearTimeout(de), M.value = "", j.q = "", j.invitation_state = "", j.membership_state = "", j.execution_status = "", j.stage = "", j.join_request_id && (j.join_request_id = "", S("clear-join-request")), j.page = 1, ze();
		}
		function Pe() {
			clearTimeout(de), M.value = "", j.q !== "" && (j.q = "", j.page = 1, ze());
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
			$?.abort();
			let t = new AbortController();
			$ = t;
			let n = ++me, r = u.teamId;
			e.silent || (ne.value = !0), H.value = "";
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
				if (t.signal.aborted || n !== me || u.teamId !== r) return;
				if (U.value = e.items, W.value = e.total, K.value) {
					let e = await u.api.getJoinRequest(r, K.value, {
						page: 1,
						page_size: 1
					}, t.signal);
					if (t.signal.aborted || n !== me) return;
					ie.value = ["preparing", ...le].includes(e.request.status);
				}
				e.facets && Object.keys(e.facets).length > 0 && (G.value = e.facets);
			} catch (r) {
				if (t.signal.aborted || n !== me) return;
				let i = r instanceof Error ? r.message : "加载邀请与入组记录失败";
				e.silent || (H.value = i);
			} finally {
				$ === t && ($ = null), n === me && (ne.value = !1);
			}
		}
		async function Be(e) {
			if (ve(e)) return;
			let t = ge(), n = new Set(J.value);
			n.add(e.id), J.value = n;
			try {
				let n = await u.api.continueInvitation(t.teamId, e.id);
				if (!t.current()) return;
				K.value = n.id, ie.value = !0, u.callbacks.notify(n.reused ? `已复用当前进行中的入组执行（${e.email_snapshot}）` : `已受理继续加入（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && S("refresh-team");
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
			let t = ge(), n = new Set(J.value);
			n.add(e.id), J.value = n;
			try {
				let n = await u.api.retryInvitation(t.teamId, e.id);
				if (!t.current()) return;
				K.value = n.id, ie.value = !0, u.callbacks.notify(n.reused ? `已复用当前活跃执行（${e.email_snapshot}）` : ve(e) ? `已受理重新发送邀请（${e.email_snapshot}），由对方自行接受` : `已创建重跑任务（${e.email_snapshot}）`), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && S("refresh-team");
			} catch (n) {
				if (!t.current()) return;
				u.callbacks.notify(n instanceof Error ? n.message : ve(e) ? "重试发送提交失败" : "重跑提交失败");
			} finally {
				if (t.current()) {
					let t = new Set(J.value);
					t.delete(e.id), J.value = t;
				}
			}
		}
		async function He() {
			let e = [...q.value];
			if (!e.length || P.value || ae.value.size) return;
			let t = ge();
			P.value = !0;
			try {
				let n = await u.api.continueInvitationsBulk(t.teamId, e);
				if (!t.current()) return;
				K.value = n.id, ie.value = !0, u.callbacks.notify(`批量继续加入已持久受理 ${n.counts.unique_count} 项，等待后台逐项处理`), ke(), await ze({
					silent: !0,
					includeFacets: 0
				}), t.current() && S("refresh-team");
			} catch (e) {
				if (!t.current()) return;
				u.callbacks.notify(e instanceof Error ? e.message : "批量继续加入失败");
			} finally {
				t.current() && (P.value = !1);
			}
		}
		async function Ue() {
			let e = [...q.value];
			if (!e.length || P.value) return;
			let t = Ee.value, n = ae.value.size === e.length, r = ge();
			P.value = !0;
			try {
				let i = await u.api.retryInvitationsBulk(r.teamId, e);
				if (!r.current()) return;
				K.value = i.id, ie.value = !0, u.callbacks.notify(`${t}已持久受理 ${i.counts.unique_count} 项，${n ? "由对方自行接受邀请" : "等待后台逐项处理"}`), ke(), await ze({
					silent: !0,
					includeFacets: 0
				}), r.current() && S("refresh-team");
			} catch (e) {
				if (!r.current()) return;
				u.callbacks.notify(e instanceof Error ? e.message : `${t}失败`);
			} finally {
				r.current() && (P.value = !1);
			}
		}
		return er({
			visible: () => u.visible,
			shouldPoll: () => ie.value || U.value.some((e) => le.has(e.latest_execution.status)),
			onPoll: async () => {
				await ze({
					silent: !0,
					includeFacets: 0
				}), S("refresh-team");
			},
			intervalMs: 3e3
		}), i(M, (e) => {
			clearTimeout(de);
			let t = e.trim();
			t !== j.q && (de = setTimeout(() => {
				j.q = t, j.page = 1, ze();
			}, 250));
		}), i(() => u.joinRequestId, (e) => {
			let t = e || "";
			t !== j.join_request_id && (j.join_request_id = t, K.value = t, ie.value = !!t, j.page = 1, ze());
		}), i(() => u.teamId, () => {
			he += 1, J.value = /* @__PURE__ */ new Set(), P.value = !1, j.page = 1, ke(), K.value = u.joinRequestId || "", ie.value = !!K.value, U.value = [], W.value = 0, G.value = {}, ze();
		}, { immediate: !0 }), i(() => u.visible, (e) => {
			e ? ze() : ($?.abort(), $ = null, me += 1, ne.value = !1);
		}), ee(() => {
			he += 1, clearTimeout(de), $?.abort();
		}), t({ refresh: () => ze() }), (t, i) => (n(), E("section", tr, [
			l(B, { filtered: je.value }, {
				actions: r(() => [
					Te.value ? (n(), E("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--soft",
						disabled: !q.value.size || P.value,
						onClick: i[2] ||= (e) => void He()
					}, g(P.value ? "处理中…" : "批量继续加入"), 9, ar)) : d("", !0),
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !q.value.size || P.value,
						onClick: i[3] ||= (e) => void Ue()
					}, g(Ee.value), 9, or),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: ne.value,
						onClick: i[4] ||= (e) => void ze()
					}, g(ne.value ? "刷新中…" : "刷新"), 9, sr)
				]),
				default: r(() => [
					v("span", nr, [D(" 共 " + g(W.value.toLocaleString()) + " 条邀请记录 ", 1), q.value.size ? (n(), E("small", rr, "已选 " + g(q.value.size) + " 项", 1)) : d("", !0)]),
					v("div", ir, [
						i[27] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						a(v("input", {
							"onUpdate:modelValue": i[0] ||= (e) => M.value = e,
							type: "search",
							"aria-label": "搜索邀请记录",
							placeholder: "搜索邮箱 / 本地账号 ID",
							onKeydown: i[1] ||= f(y((e) => {
								j.q = M.value.trim(), j.page = 1, ze();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, M.value]]),
						M.value ? (n(), E("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: Pe
						}, " × ")) : d("", !0)
					]),
					l(R, {
						items: Ae.value,
						onRemove: Me
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			q.value.size ? (n(), E("div", cr, [v("span", lr, "已跨页选中 " + g(q.value.size) + " 条邀请记录", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: ke
			}, " 清空选择 ")])) : d("", !0),
			v("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "邀请与入组表格，可横向滚动",
				"aria-busy": ne.value
			}, [v("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: m({ "--ui-table-width": `${T(se)}px` })
			}, [
				i[43] ||= v("caption", { class: "ui-sr-only" }, "工作区邀请记录与入组状态（严格六列）", -1),
				v("colgroup", null, [(n(!0), E(p, null, o(T(oe), (e, t) => (n(), E("col", {
					key: t,
					style: m({ width: `${e}px` })
				}, null, 4))), 128))]),
				v("thead", null, [v("tr", null, [
					v("th", dr, [v("span", fr, [v("input", {
						type: "checkbox",
						"aria-label": "全选当前页邀请记录",
						checked: Ce.value,
						indeterminate: we.value,
						disabled: !U.value.length,
						onChange: i[5] ||= (e) => De(e.target.checked)
					}, null, 40, pr), i[28] ||= v("span", null, "目标账号", -1)]), l(I, {
						label: "目标账号",
						onStart: i[6] ||= (e) => T(X)(0, e),
						onNudge: i[7] ||= (e) => T(Z)(0, e)
					})]),
					v("th", mr, [l(L, {
						label: "业务事实",
						active: !!(j.invitation_state || j.membership_state),
						summary: [j.invitation_state ? T(Q)(j.invitation_state) : "", j.membership_state ? T(Y)(j.membership_state) : ""].filter(Boolean).join(" · "),
						open: e.visible && N.value === "business",
						"onUpdate:open": i[12] ||= (e) => N.value = e ? "business" : null
					}, {
						default: r(() => [v("div", hr, [
							v("label", gr, [i[30] ||= v("span", { class: "tm-field__label" }, "邀请状态", -1), v("select", {
								value: j.invitation_state,
								"aria-label": "筛选邀请状态",
								onChange: i[8] ||= (e) => Fe("invitation_state", e.target.value)
							}, [i[29] ||= v("option", { value: "" }, "全部邀请状态", -1), (n(), E(p, null, o(C, (e) => v("option", {
								key: e.value,
								value: e.value
							}, g(e.label) + g(Se("invitation_state", e.value) === null ? "" : ` (${Se("invitation_state", e.value)})`), 9, vr)), 64))], 40, _r)]),
							v("label", yr, [i[32] ||= v("span", { class: "tm-field__label" }, "成员状态", -1), v("select", {
								value: j.membership_state,
								"aria-label": "筛选成员状态",
								onChange: i[9] ||= (e) => Fe("membership_state", e.target.value)
							}, [i[31] ||= v("option", { value: "" }, "全部成员状态", -1), (n(), E(p, null, o(w, (e) => v("option", {
								key: e.value,
								value: e.value
							}, g(e.label) + g(Se("membership_state", e.value) === null ? "" : ` (${Se("membership_state", e.value)})`), 9, xr)), 64))], 40, br)]),
							v("div", Sr, [v("button", {
								type: "button",
								onClick: i[10] ||= (e) => {
									j.invitation_state = "", j.membership_state = "", j.page = 1, N.value = null, ze();
								}
							}, " 清除 "), v("button", {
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
					]), l(I, {
						label: "业务事实",
						onStart: i[13] ||= (e) => T(X)(1, e),
						onNudge: i[14] ||= (e) => T(Z)(1, e)
					})]),
					v("th", Cr, [l(L, {
						label: "执行与阶段",
						active: !!(j.execution_status || j.stage),
						summary: [j.execution_status ? T(ue)(j.execution_status) : "", j.stage ? T(pe)(j.stage) : ""].filter(Boolean).join(" · "),
						open: e.visible && N.value === "execution",
						"onUpdate:open": i[19] ||= (e) => N.value = e ? "execution" : null
					}, {
						default: r(() => [v("div", wr, [
							v("label", Tr, [i[34] ||= v("span", { class: "tm-field__label" }, "执行状态", -1), v("select", {
								value: j.execution_status,
								"aria-label": "筛选执行状态",
								onChange: i[15] ||= (e) => Ie("execution_status", e.target.value)
							}, [i[33] ||= v("option", { value: "" }, "全部执行状态", -1), (n(!0), E(p, null, o(T(k), (e) => (n(), E("option", {
								key: e.value,
								value: e.value
							}, g(e.label) + g(Se("execution_status", e.value) === null ? "" : ` (${Se("execution_status", e.value)})`), 9, Dr))), 128))], 40, Er)]),
							v("label", Or, [i[36] ||= v("span", { class: "tm-field__label" }, "当前阶段", -1), v("select", {
								value: j.stage,
								"aria-label": "筛选当前阶段",
								onChange: i[16] ||= (e) => Ie("stage", e.target.value)
							}, [i[35] ||= v("option", { value: "" }, "全部阶段", -1), (n(!0), E(p, null, o(T(A), (e) => (n(), E("option", {
								key: e.value,
								value: e.value
							}, g(e.label) + g(Se("stage", e.value) === null ? "" : ` (${Se("stage", e.value)})`), 9, Ar))), 128))], 40, kr)]),
							v("div", jr, [v("button", {
								type: "button",
								onClick: i[17] ||= (e) => {
									j.execution_status = "", j.stage = "", j.page = 1, N.value = null, ze();
								}
							}, " 清除 "), v("button", {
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
					]), l(I, {
						label: "执行与阶段",
						onStart: i[20] ||= (e) => T(X)(2, e),
						onNudge: i[21] ||= (e) => T(Z)(2, e)
					})]),
					v("th", Mr, [i[37] ||= D(" 结果摘要 ", -1), l(I, {
						label: "结果摘要",
						onStart: i[22] ||= (e) => T(X)(3, e),
						onNudge: i[23] ||= (e) => T(Z)(3, e)
					})]),
					v("th", Nr, [i[38] ||= D(" 时间 ", -1), l(I, {
						label: "时间",
						onStart: i[24] ||= (e) => T(X)(4, e),
						onNudge: i[25] ||= (e) => T(Z)(4, e)
					})]),
					i[39] ||= v("th", { scope: "col" }, "操作", -1)
				])]),
				v("tbody", null, [(n(!0), E(p, null, o(U.value, (t) => (n(), E("tr", {
					key: t.id,
					class: b({ "is-selected": q.value.has(t.id) })
				}, [
					v("td", Pr, [v("div", Fr, [v("input", {
						type: "checkbox",
						style: { "margin-top": "3px" },
						"aria-label": `选择邀请记录 ${t.email_snapshot}`,
						checked: q.value.has(t.id),
						onChange: (e) => Oe(t, e.target.checked)
					}, null, 40, Ir), v("div", Lr, [v("div", Rr, [v("span", { title: t.email_snapshot || void 0 }, g(t.email_snapshot || t.account?.email || "未返回"), 9, zr)]), v("div", Br, [t.account?.id ? (n(), E("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
					}, " #" + g(t.account?.id), 9, Vr)) : (n(), E(p, { key: 1 }, [i[40] ||= v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), i[41] ||= v("span", null, "非本系统管理", -1)], 64)), t.account?.archived ? (n(), E("span", Hr, "已归档")) : d("", !0)])])])]),
					v("td", Ur, [v("div", Wr, [v("div", Gr, [v("span", { class: b(["tm-badge", xe(T(_e)(t).tone)]) }, g(T(_e)(t).primary), 3)]), v("div", Kr, g(T(_e)(t).secondary), 1)])]),
					v("td", qr, [v("div", Jr, [v("div", Yr, [v("span", { class: b(["tm-badge", xe(T(ye)(t).tone)]) }, [T(le).has(t.latest_execution.status) ? (n(), E("span", Xr)) : d("", !0), D(" " + g(T(ye)(t).primary), 1)], 2)]), v("div", {
						class: "tm-cell-sub",
						title: T(ye)(t).secondary
					}, g(T(ye)(t).secondary), 9, Zr)])]),
					v("td", Qr, [l(re, {
						label: T(be)(t).label,
						secondary: T(be)(t).secondary,
						tone: T(be)(t).tone,
						title: T(be)(t).detail || T(be)(t).label
					}, O({ _: 2 }, [T(be)(t).detail ? {
						name: "details",
						fn: r(() => [t.latest_execution.error_info?.code ? (n(), E("p", $r, [i[42] ||= D(" 原因码：", -1), v("span", ei, g(t.latest_execution.error_info?.code), 1)])) : d("", !0), v("p", null, g(T(be)(t).detail), 1)]),
						key: "0"
					} : void 0]), 1032, [
						"label",
						"secondary",
						"tone",
						"title"
					])]),
					v("td", ti, [v("div", ni, [v("div", ri, " 核验于：" + g(t.last_verified_at ? e.callbacks.formatDateTime(t.last_verified_at) : "—"), 1), v("div", ii, " 更新于：" + g(e.callbacks.formatDateTime(t.updated_at)), 1)])]),
					v("td", ai, [v("div", oi, [
						t.actions.continue.enabled && !T(ve)(t) ? (n(), E("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--soft",
							disabled: J.value.has(t.id),
							onClick: (e) => void Be(t)
						}, " 继续加入 ", 8, si)) : d("", !0),
						t.actions.retry.enabled ? (n(), E("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: J.value.has(t.id),
							onClick: (e) => void Ve(t)
						}, g(T(ve)(t) ? "重试发送" : "重跑"), 9, ci)) : d("", !0),
						t.actions.view_task.enabled && t.latest_execution.task_id ? (n(), E("button", {
							key: 2,
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--ghost",
							onClick: (n) => e.callbacks.openTask(t.latest_execution.task_id, t.latest_execution.run_id)
						}, " 查看任务 ", 8, li)) : d("", !0),
						(!t.actions.continue.enabled || T(ve)(t)) && !t.actions.retry.enabled && !(t.actions.view_task.enabled && t.latest_execution.task_id) ? (n(), E("span", ui, " — ")) : d("", !0)
					])])
				], 2))), 128)), U.value.length ? d("", !0) : (n(), _(V, {
					key: 0,
					colspan: 6,
					loading: ne.value,
					error: H.value,
					"loading-title": "正在加载邀请与入组记录",
					"loading-text": "同步当前工作区的远端邀请与入组进度",
					"error-title": "加载邀请记录失败",
					title: je.value ? "没有匹配的邀请记录" : "暂无邀请与入组记录",
					text: je.value ? "可调整搜索或筛选条件后重试。" : "可通过「加入账号」或「邀请外部账号」发起邀请，也可同步工作区读取已有邀请。",
					"retry-label": "重试",
					onRetry: i[26] ||= (e) => void ze()
				}, {
					default: r(() => [!ne.value && !H.value && je.value ? (n(), E("button", {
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
			], 4)], 8, ur),
			l(z, {
				page: j.page,
				size: j.page_size,
				total: W.value,
				busy: ne.value,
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
}), fi = {
	class: "ui-list",
	"aria-label": "工作区成员列表"
}, pi = { class: "ui-list-count" }, mi = { class: "tm-search-box" }, hi = ["disabled"], gi = ["aria-busy"], _i = { scope: "col" }, vi = { scope: "col" }, yi = { class: "list-filter-options" }, bi = [
	"value",
	"checked",
	"onChange"
], xi = { key: 0 }, Si = { class: "list-filter-actions" }, Ci = { scope: "col" }, wi = { class: "list-filter-options" }, Ti = { class: "list-filter-option" }, Ei = ["checked"], Di = [
	"value",
	"checked",
	"onChange"
], Oi = { key: 0 }, ki = { class: "list-filter-actions" }, Ai = { scope: "col" }, ji = { class: "list-filter-options" }, Mi = [
	"value",
	"checked",
	"onChange"
], Ni = { key: 0 }, Pi = { class: "list-filter-actions" }, Fi = { scope: "col" }, Ii = { scope: "col" }, Li = { "data-label": "成员" }, Ri = { class: "tm-cell-stack" }, zi = { class: "tm-cell-primary" }, Bi = ["title"], Vi = { class: "tm-cell-sub" }, Hi = { "data-label": "本地账号" }, Ui = {
	key: 0,
	class: "tm-cell-stack"
}, Wi = { class: "tm-cell-primary" }, Gi = ["onClick"], Ki = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, qi = {
	key: 0,
	class: "tm-cell-sub"
}, Ji = {
	key: 1,
	class: "tm-cell-stack"
}, Yi = { "data-label": "角色" }, Xi = { "data-label": "成员状态" }, Zi = { class: "tm-cell-stack" }, Qi = { class: "tm-cell-primary" }, $i = { class: "tm-cell-sub" }, ea = { "data-label": "加入时间" }, ta = { class: "ui-time" }, na = { "data-label": "最近任务" }, ra = ["onClick"], ia = {
	key: 1,
	class: "tm-cell-sub"
}, aa = { "data-label": "操作" }, oa = { class: "tm-row-actions" }, sa = ["onClick"], ca = ["onClick"], la = {
	key: 2,
	class: "tm-cell-sub"
}, ua = /* @__PURE__ */ t({
	__name: "TeamMembersTab",
	props: {
		api: {},
		teamId: {},
		visible: { type: Boolean },
		callbacks: {}
	},
	setup(e, { expose: t }) {
		let s = e, u = [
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
		], S = [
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
		], C = [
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
		], w = c({
			page: 1,
			page_size: 20,
			q: "",
			role: "",
			membership_state: "joined",
			linked: "all"
		}), O = h(""), k = h(null), A = h(!1), j = h(""), M = h([]), N = h(0), ne = h({}), { widths: P, total: re, resize: H, resizeWithKeyboard: U } = F({
			defaults: [
				210,
				140,
				88,
				96,
				156,
				126,
				194
			],
			storageKey: "turb_team_members_column_widths_v2",
			min: 80,
			max: 640
		}), W, G = null, K = 0;
		function ae(e) {
			return `tm-badge--${e}`;
		}
		function J(e, t) {
			let n = ne.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let oe = x(() => {
			let e = [];
			if (w.q && e.push({
				key: "q",
				label: `关键词：${w.q}`,
				removeLabel: "清除关键词筛选"
			}), w.linked !== "all") {
				let t = C.find((e) => e.value === w.linked)?.label ?? w.linked;
				e.push({
					key: "linked",
					label: `本地账号：${t}`,
					removeLabel: "清除本地账号筛选"
				});
			}
			if (w.role && e.push({
				key: "role",
				label: `角色：${ie(w.role)}`,
				removeLabel: "清除角色筛选"
			}), w.membership_state !== "joined") {
				let t = S.find((e) => e.value === w.membership_state)?.label ?? Y(w.membership_state);
				e.push({
					key: "membership_state",
					label: `成员状态：${t}`,
					removeLabel: "恢复默认仅查看已加入"
				});
			}
			return e;
		}), se = x(() => oe.value.length > 0);
		function Z(e) {
			e === "q" ? (clearTimeout(W), O.value = "", w.q = "") : e === "linked" ? w.linked = "all" : e === "role" ? w.role = "" : e === "membership_state" && (w.membership_state = "joined"), w.page = 1, $();
		}
		function Q() {
			clearTimeout(W), O.value = "", w.q = "", w.role = "", w.membership_state = "joined", w.linked = "all", w.page = 1, $();
		}
		function ce(e) {
			w.linked = e, w.page = 1, k.value = null, $();
		}
		function le(e) {
			w.role = e, w.page = 1, k.value = null, $();
		}
		function ue(e) {
			w.membership_state = e, w.page = 1, k.value = null, $();
		}
		function de() {
			clearTimeout(W), O.value = "", w.q !== "" && (w.q = "", w.page = 1, $());
		}
		function fe(e) {
			w.page = e, $();
		}
		function pe(e) {
			w.page_size = e, w.page = 1, $();
		}
		async function $(e = {}) {
			if (!s.visible || !s.teamId) return;
			G?.abort();
			let t = new AbortController();
			G = t;
			let n = ++K;
			e.silent || (A.value = !0), j.value = "";
			let r = {
				page: w.page,
				page_size: w.page_size,
				include_facets: String(e.includeFacets ?? 1),
				...w.q ? { q: w.q } : {},
				...w.role ? { role: w.role } : {},
				membership_state: w.membership_state || "joined",
				linked: w.linked
			};
			try {
				let e = await s.api.listMembers(s.teamId, r, t.signal);
				if (n !== K) return;
				M.value = e.items, N.value = e.total, e.facets && Object.keys(e.facets).length > 0 && (ne.value = e.facets);
			} catch (r) {
				if (t.signal.aborted || n !== K) return;
				let i = r instanceof Error ? r.message : "加载工作区成员失败";
				e.silent || (j.value = i);
			} finally {
				G === t && (G = null), n === K && (A.value = !1);
			}
		}
		return i(O, (e) => {
			clearTimeout(W);
			let t = e.trim();
			t !== w.q && (W = setTimeout(() => {
				w.q = t, w.page = 1, $();
			}, 250));
		}), i(() => s.teamId, () => {
			w.page = 1, M.value = [], N.value = 0, ne.value = {}, $();
		}, { immediate: !0 }), i(() => s.visible, (e) => {
			e ? $() : (G?.abort(), G = null, K += 1, A.value = !1);
		}), ee(() => {
			clearTimeout(W), G?.abort();
		}), t({ refresh: () => $() }), (t, i) => (n(), E("section", fi, [
			l(B, { filtered: se.value }, {
				actions: r(() => [v("button", {
					type: "button",
					class: "tm-btn ui-refresh-button",
					disabled: A.value,
					onClick: i[2] ||= (e) => void $()
				}, g(A.value ? "刷新中…" : "刷新"), 9, hi)]),
				default: r(() => [
					v("span", pi, "共 " + g(N.value.toLocaleString()) + " 名成员", 1),
					v("div", mi, [
						i[26] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						a(v("input", {
							"onUpdate:modelValue": i[0] ||= (e) => O.value = e,
							type: "search",
							"aria-label": "搜索工作区成员",
							placeholder: "搜索邮箱 / 显示名 / 本地 ID",
							onKeydown: i[1] ||= f(y((e) => {
								w.q = O.value.trim(), w.page = 1, $();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, O.value]]),
						O.value ? (n(), E("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: de
						}, " × ")) : d("", !0)
					]),
					l(R, {
						items: oe.value,
						onRemove: Z
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			v("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "成员表格，可横向滚动",
				"aria-busy": A.value
			}, [v("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: m({ "--ui-table-width": `${T(re)}px` })
			}, [
				i[36] ||= v("caption", { class: "ui-sr-only" }, "工作区已同步成员列表", -1),
				v("colgroup", null, [(n(!0), E(p, null, o(T(P), (e, t) => (n(), E("col", {
					key: t,
					style: m({ width: `${e}px` })
				}, null, 4))), 128))]),
				v("thead", null, [v("tr", null, [
					v("th", _i, [i[27] ||= D(" 成员 ", -1), l(I, {
						label: "成员",
						onStart: i[3] ||= (e) => T(H)(0, e),
						onNudge: i[4] ||= (e) => T(U)(0, e)
					})]),
					v("th", vi, [l(L, {
						label: "本地账号",
						active: w.linked !== "all",
						summary: C.find((e) => e.value === w.linked)?.label,
						open: e.visible && k.value === "linked",
						"onUpdate:open": i[7] ||= (e) => k.value = e ? "linked" : null
					}, {
						default: r(() => [v("fieldset", yi, [i[28] ||= v("legend", { class: "ui-sr-only" }, "本地账号关联筛选", -1), (n(), E(p, null, o(C, (e) => v("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							v("input", {
								type: "radio",
								name: "member-linked",
								value: e.value,
								checked: w.linked === e.value,
								onChange: (t) => ce(e.value)
							}, null, 40, bi),
							v("span", null, g(e.label), 1),
							J("linked", e.value) === null ? d("", !0) : (n(), E("small", xi, g(J("linked", e.value)), 1))
						])), 64))]), v("div", Si, [v("button", {
							type: "button",
							onClick: i[5] ||= (e) => ce("all")
						}, "重置"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[6] ||= (e) => k.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(I, {
						label: "本地账号",
						onStart: i[8] ||= (e) => T(H)(1, e),
						onNudge: i[9] ||= (e) => T(U)(1, e)
					})]),
					v("th", Ci, [l(L, {
						label: "角色",
						active: !!w.role,
						summary: w.role ? T(ie)(w.role) : "",
						open: e.visible && k.value === "role",
						"onUpdate:open": i[13] ||= (e) => k.value = e ? "role" : null
					}, {
						default: r(() => [v("fieldset", wi, [
							i[30] ||= v("legend", { class: "ui-sr-only" }, "成员角色筛选", -1),
							v("label", Ti, [v("input", {
								type: "radio",
								name: "member-role",
								value: "",
								checked: !w.role,
								onChange: i[10] ||= (e) => le("")
							}, null, 40, Ei), i[29] ||= v("span", null, "全部角色", -1)]),
							(n(), E(p, null, o(u, (e) => v("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								v("input", {
									type: "radio",
									name: "member-role",
									value: e.value,
									checked: w.role === e.value,
									onChange: (t) => le(e.value)
								}, null, 40, Di),
								v("span", null, g(e.label), 1),
								J("role", e.value) === null ? d("", !0) : (n(), E("small", Oi, g(J("role", e.value)), 1))
							])), 64))
						]), v("div", ki, [v("button", {
							type: "button",
							onClick: i[11] ||= (e) => le("")
						}, "清除"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[12] ||= (e) => k.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(I, {
						label: "角色",
						onStart: i[14] ||= (e) => T(H)(2, e),
						onNudge: i[15] ||= (e) => T(U)(2, e)
					})]),
					v("th", Ai, [l(L, {
						label: "成员状态",
						active: w.membership_state !== "joined",
						summary: S.find((e) => e.value === w.membership_state)?.label,
						open: e.visible && k.value === "membership_state",
						"onUpdate:open": i[18] ||= (e) => k.value = e ? "membership_state" : null
					}, {
						default: r(() => [v("fieldset", ji, [i[31] ||= v("legend", { class: "ui-sr-only" }, "成员状态筛选", -1), (n(), E(p, null, o(S, (e) => v("label", {
							key: e.value,
							class: "list-filter-option"
						}, [
							v("input", {
								type: "radio",
								name: "member-state",
								value: e.value,
								checked: w.membership_state === e.value,
								onChange: (t) => ue(e.value)
							}, null, 40, Mi),
							v("span", null, g(e.label), 1),
							J("membership_state", e.value) === null ? d("", !0) : (n(), E("small", Ni, g(J("membership_state", e.value)), 1))
						])), 64))]), v("div", Pi, [v("button", {
							type: "button",
							onClick: i[16] ||= (e) => ue("joined")
						}, "恢复已加入"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[17] ||= (e) => k.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(I, {
						label: "成员状态",
						onStart: i[19] ||= (e) => T(H)(3, e),
						onNudge: i[20] ||= (e) => T(U)(3, e)
					})]),
					v("th", Fi, [i[32] ||= D(" 加入时间 ", -1), l(I, {
						label: "加入时间",
						onStart: i[21] ||= (e) => T(H)(4, e),
						onNudge: i[22] ||= (e) => T(U)(4, e)
					})]),
					v("th", Ii, [i[33] ||= D(" 最近任务 ", -1), l(I, {
						label: "最近任务",
						onStart: i[23] ||= (e) => T(H)(5, e),
						onNudge: i[24] ||= (e) => T(U)(5, e)
					})]),
					i[34] ||= v("th", { scope: "col" }, "操作", -1)
				])]),
				v("tbody", null, [(n(!0), E(p, null, o(M.value, (t) => (n(), E("tr", { key: t.id }, [
					v("td", Li, [v("div", Ri, [v("div", zi, [v("span", { title: t.email || void 0 }, g(t.email || "未返回"), 9, Bi)]), v("div", Vi, g(t.remote_user_id ? `远端 ID：${t.remote_user_id}` : "—"), 1)])]),
					v("td", Hi, [t.account ? (n(), E("div", Ui, [v("div", Wi, [v("button", {
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
					}, " #" + g(t.account.id), 9, Gi), t.account.archived ? (n(), E("span", Ki, "已归档")) : d("", !0)]), t.account.email && t.account.email !== t.email ? (n(), E("div", qi, g(t.account.email), 1)) : d("", !0)])) : (n(), E("div", Ji, [...i[35] ||= [v("span", { class: "tm-badge tm-badge--neutral" }, "外部账号", -1), v("span", { class: "tm-cell-sub" }, "非本系统管理", -1)]]))]),
					v("td", Yi, [v("span", { class: b(["tm-badge", ae(T(q)(t.role))]) }, g(T(ie)(t.role)), 3)]),
					v("td", Xi, [v("div", Zi, [v("div", Qi, [v("span", { class: b(["tm-badge", ae(T(X)(t.membership_state))]) }, g(T(Y)(t.membership_state)), 3)]), v("div", $i, g(t.last_verified_at ? `核验 ${e.callbacks.formatDateTime(t.last_verified_at)}` : "待核验"), 1)])]),
					v("td", ea, [v("span", ta, g(t.joined_at ? e.callbacks.formatDateTime(t.joined_at) : "未返回"), 1)]),
					v("td", na, [t.latest_task?.task_id ? (n(), E("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn tm-tabular",
						onClick: (n) => e.callbacks.openTask(t.latest_task.task_id, t.latest_task?.run_id)
					}, " 任务 #" + g(t.latest_task?.task_id), 9, ra)) : (n(), E("span", ia, "—"))]),
					v("td", aa, [v("div", oa, [
						t.account ? (n(), E("button", {
							key: 0,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => e.callbacks.openAccountDetail(t.account.id)
						}, " 查看本地账号 ", 8, sa)) : d("", !0),
						t.latest_task?.task_id ? (n(), E("button", {
							key: 1,
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (n) => e.callbacks.openTask(t.latest_task.task_id, t.latest_task?.run_id)
						}, " 查看任务 ", 8, ca)) : d("", !0),
						!t.account && !t.latest_task?.task_id ? (n(), E("span", la, "—")) : d("", !0)
					])])
				]))), 128)), M.value.length ? d("", !0) : (n(), _(V, {
					key: 0,
					colspan: 7,
					loading: A.value,
					error: j.value,
					"loading-title": "正在加载工作区成员",
					"loading-text": "读取已同步的工作区成员与本地账号关联关系",
					"error-title": "加载工作区成员失败",
					title: se.value ? "没有匹配的成员记录" : "暂无已同步成员",
					text: se.value ? "可调整搜索词或筛选条件后重新查询。" : "点击上方「同步」从工作区拉取最新成员名单。",
					"retry-label": "重试",
					onRetry: i[25] ||= (e) => void $()
				}, {
					default: r(() => [!A.value && !j.value && se.value ? (n(), E("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: Q
					}, " 清除筛选条件 ")) : d("", !0)]),
					_: 1
				}, 8, [
					"loading",
					"error",
					"title",
					"text"
				]))])
			], 4)], 8, gi),
			l(z, {
				page: w.page,
				size: w.page_size,
				total: N.value,
				busy: A.value,
				label: "成员列表分页",
				"onUpdate:page": fe,
				"onUpdate:size": pe
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy"
			])
		]));
	}
}), da = {
	class: "tm-detail-nav",
	"aria-label": "Team 详情导航"
}, fa = ["disabled"], pa = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, ma = { class: "tm-banner__copy" }, ha = { class: "tm-row-actions" }, ga = {
	key: 1,
	class: "tm-banner tm-banner--warning",
	role: "alert"
}, _a = { class: "tm-banner__copy" }, va = { class: "tm-row-actions" }, ya = ["disabled"], ba = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, xa = { class: "tm-banner__copy" }, Sa = { class: "tm-row-actions" }, Ca = ["disabled"], wa = {
	key: 3,
	class: "tm-hero-card",
	"aria-label": "工作区详情摘要"
}, Ta = { class: "tm-hero-top" }, Ea = { class: "tm-hero-title-group" }, Da = { class: "tm-hero-heading" }, Oa = { class: "tm-hero-name-row" }, ka = {
	key: 0,
	class: "tm-cell-sub"
}, Aa = { class: "tm-hero-meta-row" }, ja = { class: "tm-mono" }, Ma = { key: 1 }, Na = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, Pa = { class: "tm-hero-actions" }, Fa = ["disabled", "title"], Ia = ["disabled", "title"], La = ["disabled"], Ra = { class: "tm-inline-menu" }, za = { class: "tm-inline-menu__panel" }, Ba = ["disabled"], Va = { class: "tm-facts-grid" }, Ha = { class: "tm-fact-tile" }, Ua = { class: "tm-fact-tile" }, Wa = { class: "tm-fact-tile" }, Ga = { class: "tm-fact-tile__value" }, Ka = { class: "tm-fact-tile" }, qa = { class: "tm-fact-tile__value" }, Ja = {
	key: 0,
	class: "tm-badge__dot"
}, Ya = { class: "tm-fact-tile__sub" }, Xa = { class: "tm-seat-meter" }, Za = { class: "tm-seat-meter__head" }, Qa = { class: "tm-seat-meter__foot" }, $a = { class: "tm-seat-meter__foot" }, eo = {
	key: 4,
	class: "tm-hero-card",
	"aria-busy": "true"
}, to = {
	class: "tm-tabs-bar",
	role: "tablist",
	"aria-label": "工作区详情页签"
}, no = { class: "tm-tabs" }, ro = ["aria-selected"], io = { class: "tm-tab-count" }, ao = ["aria-selected"], oo = { class: "tm-tab-count" }, so = /* @__PURE__ */ t({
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
		let a = e, o = r, c = C(null), l = h(!1), u = h(""), f = h(!1), y = h(!1), S = h(null), te = h(null), w = h(null), O = null, k = 0, A = x(() => c.value?.team ?? null), j = x(() => c.value?.actions ?? null), M = x(() => c.value?.permission_verified_at ?? null);
		function N(e) {
			return `tm-badge--${e}`;
		}
		let ne = x(() => {
			if (!A.value || !j.value) return !1;
			let e = j.value.join.reason_code;
			return e === "team_permission_denied" || e === "team_auth_required";
		}), P = x(() => j.value?.join.reason_code ? U(j.value.join.reason_code) : "当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。"), F = x(() => {
			let e = j.value?.join;
			return !e || !e.enabled && e.reason_code !== "team_limit_required";
		}), I = x(() => {
			let e = j.value?.join;
			return e ? e.enabled ? "从现有账号选择成员并自动邀请入组" : e.reason_code === "team_limit_required" ? "当前未返回已购席位，点击可先配置本地上限或选人并设置上限" : U(e.reason_code) : "正在读取工作区操作状态";
		}), L = x(() => j.value?.invite_external), R = x(() => {
			let e = L.value;
			return e ? e.enabled ? "向外部邮箱发送工作区邀请，由对方自行接受" : U(e.reason_code) : "正在读取外部邀请操作状态";
		}), z = x(() => f.value || !A.value || A.value.last_sync_status === "queued" || A.value.last_sync_status === "running" ? !0 : j.value ? !j.value.sync.enabled : !1), re = x(() => A.value ? ge(A.value) : null);
		function B() {
			let e = S.value;
			e && e.querySelectorAll("details.tm-inline-menu[open]").forEach((e) => {
				e.open = !1;
			});
		}
		function V(e) {
			(e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") || B();
		}
		async function H(e = {}) {
			if (!a.visible || !a.teamId) return;
			O?.abort();
			let t = new AbortController();
			O = t;
			let n = ++k;
			e.silent || (l.value = !0), u.value = "";
			try {
				let e = await a.api.detail(a.teamId, t.signal);
				if (n !== k) return;
				c.value = e, o("team-loaded", e.team);
			} catch (r) {
				if (t.signal.aborted || n !== k) return;
				let i = r instanceof Error ? r.message : "加载工作区详情失败";
				e.silent && c.value || (u.value = i);
			} finally {
				O === t && (O = null), n === k && (l.value = !1);
			}
		}
		async function K() {
			if (A.value && !z.value) {
				f.value = !0;
				try {
					let e = await a.api.syncTeam(A.value.id);
					a.callbacks.notify(e.reused ? "当前已有进行中的同步任务，正在追踪进度" : "已启动工作区同步任务"), await H({ silent: !0 });
				} catch (e) {
					a.callbacks.notify(e instanceof Error ? e.message : "同步任务提交失败");
				} finally {
					f.value = !1;
				}
			}
		}
		async function ae() {
			if (A.value && !y.value) {
				B(), y.value = !0;
				try {
					let e = await a.api.reverifyTeam(A.value.id);
					a.callbacks.notify("已提交管理权限重新核验任务"), e.task_id && await H({ silent: !0 });
				} catch (e) {
					a.callbacks.notify(e instanceof Error ? e.message : "重新核验权限提交失败");
				} finally {
					y.value = !1;
				}
			}
		}
		function se() {
			A.value && (B(), a.callbacks.openTasksForTeam(A.value.id, W(A.value)));
		}
		function Y() {
			A.value && (B(), o("open-edit", A.value));
		}
		function X() {
			A.value && (B(), o("open-change-manager", A.value));
		}
		function Z() {
			H({ silent: !1 }), a.section === "members" ? te.value?.refresh() : w.value?.refresh();
		}
		return er({
			visible: () => a.visible,
			shouldPoll: () => Ce(A.value),
			onPoll: async () => {
				await H({ silent: !0 }), a.section === "members" && await te.value?.refresh();
			},
			intervalMs: 3e3
		}), i(() => a.teamId, () => {
			c.value = null, u.value = "", H();
		}, { immediate: !0 }), s(() => {
			document.addEventListener("click", V);
		}), i(() => a.visible, (e) => {
			e ? H() : (O?.abort(), O = null, k += 1, l.value = !1);
		}), ee(() => {
			O?.abort(), document.removeEventListener("click", V);
		}), t({
			refresh: (e) => H(e),
			refreshAll: Z,
			updateTeamSnapshot: (e) => {
				c.value && c.value.team.id === e.id && (c.value = {
					...c.value,
					team: e
				}), H({ silent: !0 });
			}
		}), (t, r) => (n(), E("div", {
			ref_key: "rootRef",
			ref: S,
			class: "tm-root"
		}, [
			v("nav", da, [v("button", {
				type: "button",
				class: "tm-back-btn",
				onClick: r[0] ||= (e) => o("back")
			}, " ← 返回工作区列表 "), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				disabled: l.value,
				onClick: Z
			}, g(l.value ? "刷新中…" : "刷新详情"), 9, fa)]),
			u.value && !A.value ? (n(), E("div", pa, [v("div", ma, [r[13] ||= v("strong", null, "加载工作区详情失败：", -1), v("span", null, g(u.value), 1)]), v("div", ha, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				onClick: r[1] ||= (e) => void H()
			}, "重试")])])) : d("", !0),
			A.value && A.value.last_sync_status === "failed" ? (n(), E("div", ga, [v("div", _a, [r[14] ||= v("strong", null, "最近一次同步失败：", -1), v("span", null, " 同步详情请查看相关任务。 以下展示上次成功同步快照（" + g(A.value.last_synced_at ? e.callbacks.formatDateTime(A.value.last_synced_at) : "暂无成功快照") + "）。 ", 1)]), v("div", va, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: z.value,
				onClick: r[2] ||= (e) => void K()
			}, " 立即重新同步 ", 8, ya)])])) : d("", !0),
			A.value && ne.value ? (n(), E("div", ba, [v("div", xa, [r[15] ||= v("strong", null, "管理权限异常：", -1), v("span", null, g(P.value), 1)]), v("div", Sa, [v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm",
				disabled: y.value || (j.value ? !j.value.reverify.enabled : !1),
				onClick: r[3] ||= (e) => void ae()
			}, g(y.value ? "核验提交中…" : "重新核验权限"), 9, Ca), v("button", {
				type: "button",
				class: "tm-btn tm-btn--sm tm-btn--danger",
				onClick: X
			}, " 更换管理母号 ")])])) : d("", !0),
			A.value ? (n(), E("section", wa, [v("div", Ta, [v("div", Ea, [v("div", {
				class: "tm-workspace-avatar tm-workspace-avatar--lg",
				style: m({ "--tm-hue": String(T(xe)(A.value.workspace_id)) }),
				"aria-hidden": "true"
			}, g(T(Se)(T(W)(A.value))), 5), v("div", Da, [v("div", Oa, [
				v("h2", null, g(T(W)(A.value)), 1),
				A.value.display_name && A.value.name && A.value.display_name !== A.value.name ? (n(), E("span", ka, " 原名：" + g(A.value.name), 1)) : d("", !0),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--ghost tm-btn--sm",
					title: "编辑工作区备注别名与本地人数上限",
					onClick: Y
				}, " 编辑别名与上限 ")
			]), v("div", Aa, [
				v("span", ja, g(A.value.workspace_id), 1),
				r[17] ||= v("span", null, "·", -1),
				v("span", null, [r[16] ||= D(" 管理母号： ", -1), A.value.manager_account.id ? (n(), E("button", {
					key: 0,
					type: "button",
					class: "tm-link-btn",
					onClick: r[4] ||= (t) => e.callbacks.openAccountDetail(A.value.manager_account.id)
				}, g(A.value.manager_account.email || `#${A.value.manager_account.id}`), 1)) : (n(), E("span", Ma, g(A.value.manager_account.email || "—"), 1))]),
				v("span", { class: b(["tm-badge", N(T(q)(A.value.role))]) }, g(T(ie)(A.value.role)), 3),
				A.value.manager_account.archived ? (n(), E("span", Na, "已归档")) : d("", !0),
				r[18] ||= v("span", null, "·", -1),
				v("span", null, " 权限核验：" + g(M.value ? e.callbacks.formatDateTime(M.value) : "待核验"), 1)
			])])]), v("div", Pa, [
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--primary",
					disabled: F.value,
					title: I.value,
					onClick: r[5] ||= (e) => o("open-join", A.value)
				}, " 加入账号 ", 8, Fa),
				v("button", {
					type: "button",
					class: "tm-btn",
					disabled: !L.value?.enabled,
					title: R.value,
					onClick: r[6] ||= (e) => o("open-external-invite", A.value)
				}, " 邀请外部账号 ", 8, Ia),
				v("button", {
					type: "button",
					class: "tm-btn",
					disabled: z.value,
					title: "同步工作区成员、邀请与席位",
					onClick: r[7] ||= (e) => void K()
				}, g(f.value || A.value.last_sync_status === "queued" || A.value.last_sync_status === "running" ? "同步中…" : "同步"), 9, La),
				v("details", Ra, [r[19] ||= v("summary", { "aria-label": "工作区更多操作" }, "···", -1), v("div", za, [
					v("button", {
						type: "button",
						onClick: se
					}, "查看相关任务"),
					v("button", {
						type: "button",
						onClick: Y
					}, "设置别名与人数上限"),
					v("button", {
						type: "button",
						onClick: X
					}, "更换管理母号"),
					v("button", {
						type: "button",
						disabled: y.value || (j.value ? !j.value.reverify.enabled : !1),
						onClick: r[8] ||= (e) => void ae()
					}, g(y.value ? "权限核验提交中…" : "重新核验权限"), 9, Ba)
				])])
			])]), v("div", Va, [
				v("div", Ha, [
					r[20] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "已确认成员")], -1),
					v("div", { class: b(["tm-fact-tile__value", { "is-null": A.value.confirmed_member_count === null }]) }, g(T(he)(A.value.confirmed_member_count, "待同步")), 3),
					r[21] ||= v("div", { class: "tm-fact-tile__sub" }, "远端已确认（含母号）", -1)
				]),
				v("div", Ua, [
					r[22] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "待接受邀请")], -1),
					v("div", { class: b(["tm-fact-tile__value", { "is-null": A.value.pending_invite_count === null }]) }, g(T(he)(A.value.pending_invite_count, "待同步")), 3),
					r[23] ||= v("div", { class: "tm-fact-tile__sub" }, "远端有效待接受", -1)
				]),
				v("div", Wa, [
					r[24] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "本系统处理中")], -1),
					v("div", Ga, g(T(he)(A.value.processing_count, "—")), 1),
					r[25] ||= v("div", { class: "tm-fact-tile__sub" }, "独立计数，勿直接相加", -1)
				]),
				v("div", Ka, [
					r[26] ||= v("div", { class: "tm-fact-tile__label" }, [v("span", null, "同步状态")], -1),
					v("div", qa, [v("span", { class: b(["tm-badge", N(T(oe)(A.value.last_sync_status))]) }, [A.value.last_sync_status === "queued" || A.value.last_sync_status === "running" ? (n(), E("span", Ja)) : d("", !0), D(" " + g(T(J)(A.value.last_sync_status)), 1)], 2)]),
					v("div", Ya, g(A.value.last_synced_at ? e.callbacks.formatDateTime(A.value.last_synced_at) : "待同步"), 1)
				]),
				v("div", Xa, [
					v("div", Za, [r[27] ||= v("span", { class: "tm-seat-meter__title" }, "席位与本地上限", -1), re.value ? (n(), E("span", {
						key: 0,
						class: b(["tm-badge", N(re.value.tone)])
					}, " 加入前核算容量 ", 2)) : d("", !0)]),
					v("div", Qa, [v("span", null, " 已占待预检 / 有效上限 " + g(T(he)(T(G)(A.value), "未设置")), 1), r[28] ||= v("span", null, " 可用余量待预检 ", -1)]),
					v("div", $a, [v("span", null, "已购 " + g(T(he)(A.value.purchased_seats, "未返回", " 席")), 1), v("span", null, "本地上限 " + g(T(he)(A.value.planned_member_limit, "未设置", " 人")), 1)])
				])
			])])) : l.value ? (n(), E("section", eo, [...r[29] ||= [v("div", {
				class: "ui-table-state",
				style: { "min-height": "120px" }
			}, [v("span", {
				class: "ui-spinner",
				"aria-hidden": "true"
			}), v("strong", null, "正在加载工作区详情…")], -1)]])) : d("", !0),
			v("div", to, [v("div", no, [v("button", {
				type: "button",
				role: "tab",
				class: b(["tm-tab-btn", { "is-active": e.section === "members" }]),
				"aria-selected": e.section === "members",
				onClick: r[9] ||= (e) => o("update:section", "members")
			}, [r[30] ||= v("span", null, "成员", -1), v("span", io, g(A.value ? T(he)(A.value.confirmed_member_count, "待同步") : "—"), 1)], 10, ro), v("button", {
				type: "button",
				role: "tab",
				class: b(["tm-tab-btn", { "is-active": e.section === "invitations" }]),
				"aria-selected": e.section === "invitations",
				onClick: r[10] ||= (e) => o("update:section", "invitations")
			}, [r[31] ||= v("span", null, "邀请", -1), v("span", oo, [A.value ? (n(), E(p, { key: 0 }, [D(g((A.value.processing_count ?? 0) > 0 ? `${T(he)(A.value.pending_invite_count, "待同步")} · 处理中 ${A.value.processing_count}` : T(he)(A.value.pending_invite_count, "待同步")), 1)], 64)) : (n(), E(p, { key: 1 }, [D("—")], 64))])], 10, ao)])]),
			e.section === "members" ? (n(), _(ua, {
				key: 5,
				ref_key: "membersTabRef",
				ref: te,
				api: e.api,
				"team-id": e.teamId,
				visible: e.visible && e.section === "members",
				callbacks: e.callbacks
			}, null, 8, [
				"api",
				"team-id",
				"visible",
				"callbacks"
			])) : (n(), _(di, {
				key: 6,
				ref_key: "invitationsTabRef",
				ref: w,
				api: e.api,
				"team-id": e.teamId,
				visible: e.visible && e.section === "invitations",
				callbacks: e.callbacks,
				"join-request-id": e.joinRequestId,
				onRefreshTeam: r[11] ||= (e) => void H({ silent: !0 }),
				onClearJoinRequest: r[12] ||= (e) => o("clear-join-request")
			}, null, 8, [
				"api",
				"team-id",
				"visible",
				"callbacks",
				"join-request-id"
			]))
		], 512));
	}
}), co = ["aria-busy"], lo = { class: "tm-dialog__head" }, uo = { class: "tm-dialog__desc" }, fo = { class: "tm-mono" }, po = ["disabled"], mo = { class: "tm-banner tm-banner--info" }, ho = { class: "tm-banner__copy" }, go = { class: "tm-field" }, _o = ["placeholder", "disabled"], vo = { class: "tm-field__hint" }, yo = { class: "tm-field" }, bo = ["disabled"], xo = {
	key: 0,
	class: "tm-banner tm-banner--warning"
}, So = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Co = { class: "tm-banner__copy" }, wo = {
	class: "tm-dialog__foot",
	style: { margin: "4px -22px -18px" }
}, To = { class: "tm-field__hint" }, Eo = { class: "tm-dialog__foot-right" }, Do = ["disabled"], Oo = ["disabled"], ko = /* @__PURE__ */ t({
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
		let r = e, o = t, s = x(() => r.open && r.visible), c = h();
		ne(c, () => s.value, () => r.visible);
		let l = h(""), u = h(""), f = h(!1), m = h(""), _ = h(!1), b = 0;
		i([() => r.open, () => r.team?.id], () => {
			++b, f.value = !1, m.value = "", _.value = !1;
		}, { flush: "sync" }), ee(() => {
			++b;
		});
		let S = x(() => {
			let e = r.team?.purchased_seats;
			return e == null || !Number.isFinite(e) ? "未返回" : `已购 ${e} 席`;
		});
		function C() {
			l.value = r.team?.display_name ?? "", u.value = r.team?.planned_member_limit !== null && r.team?.planned_member_limit !== void 0 ? String(r.team.planned_member_limit) : "", m.value = "", _.value = !1;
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
			m.value = "", _.value = !1;
			let t = l.value.trim();
			if (t.length > 120) {
				m.value = "工作区别名不能超过 120 个字符";
				return;
			}
			let n = w();
			if (!n.ok) {
				m.value = n.message;
				return;
			}
			let i = b, a = () => i === b && r.open && r.team?.id === e.id;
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
				if (e instanceof N) {
					if (e.code === "team_revision_conflict" || e.code === "revision_conflict" || e.status === 409) {
						_.value = !0, m.value = "工作区状态已变更（版本冲突），请关闭后刷新最新信息再重新编辑", o("conflict");
						return;
					}
					m.value = e.message || U(e.code);
				} else m.value = e instanceof Error ? e.message : "保存工作区设置失败";
			} finally {
				a() && (f.value = !1);
			}
		}
		function O() {
			f.value || o("close");
		}
		function k(e) {
			let t = c.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && O();
		}
		return (t, r) => (n(), E("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog",
			"aria-labelledby": "teamEditDialogTitle",
			"aria-busy": f.value,
			onCancel: y(O, ["prevent"]),
			onClick: k
		}, [v("div", lo, [v("div", null, [
			r[3] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM SETTINGS", -1),
			r[4] ||= v("h3", {
				id: "teamEditDialogTitle",
				class: "tm-dialog__title"
			}, "编辑工作区设置", -1),
			v("p", uo, [e.team ? (n(), E(p, { key: 0 }, [
				r[2] ||= D(" 工作区：", -1),
				v("strong", fo, g(e.team.workspace_id), 1),
				D(" · 远端名称「" + g(e.team.name || "未返回") + "」 ", 1)
			], 64)) : d("", !0)])
		]), v("button", {
			type: "button",
			class: "tm-dialog__close",
			"aria-label": "关闭编辑弹窗",
			disabled: f.value,
			onClick: O
		}, " × ", 8, po)]), v("form", {
			class: "tm-dialog__body",
			novalidate: "",
			onSubmit: y(T, ["prevent"])
		}, [
			v("div", mo, [v("div", ho, [
				v("span", null, [r[5] ||= D(" 当前远端已购席位：", -1), v("strong", null, g(S.value), 1)]),
				r[6] ||= v("span", null, "·", -1),
				r[7] ||= v("span", null, "仅使用已购剩余席位，与已购席位共同取较小值。", -1)
			])]),
			v("label", go, [
				r[8] ||= v("span", { class: "tm-field__label" }, "工作区本地显示别名（display_name）", -1),
				a(v("input", {
					"onUpdate:modelValue": r[0] ||= (e) => l.value = e,
					type: "text",
					maxlength: "120",
					placeholder: e.team?.name || "留空将恢复远端工作区名称",
					disabled: f.value
				}, null, 8, _o), [[te, l.value]]),
				v("span", vo, " 留空将清除自定义别名，恢复展示远端工作区名称「" + g(e.team?.name || "未返回") + "」。 ", 1)
			]),
			v("label", yo, [
				r[9] ||= v("span", { class: "tm-field__label" }, "本地计划人数上限（planned_member_limit）", -1),
				a(v("input", {
					"onUpdate:modelValue": r[1] ||= (e) => u.value = e,
					type: "text",
					inputmode: "numeric",
					placeholder: "输入正整数（含管理母号），或留空清除上限",
					disabled: f.value
				}, null, 8, bo), [[te, u.value]]),
				r[10] ||= v("span", { class: "tm-field__hint" }, " 仅接受正整数（含管理母号）或留空清除上限。下调上限不会移除现有成员或撤回邀请，仅拦截后续新增占位。 ", -1)
			]),
			e.team && (e.team.purchased_seats === null || e.team.purchased_seats === void 0) ? (n(), E("div", xo, [...r[11] ||= [v("div", { class: "tm-banner__copy" }, " 当前远端未返回已购席位；若清除本地计划人数上限，后续批量加入新成员将被拦截，直到补充上限或同步出已购席位。 ", -1)]])) : d("", !0),
			m.value ? (n(), E("div", So, [v("div", Co, g(m.value), 1)])) : d("", !0),
			v("div", wo, [v("span", To, [e.team ? (n(), E(p, { key: 0 }, [D("当前修订版本 v" + g(e.team.revision), 1)], 64)) : d("", !0)]), v("div", Eo, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: f.value,
				onClick: O
			}, g(_.value ? "关闭并刷新" : "取消"), 9, Do), v("button", {
				type: "submit",
				class: "tm-btn tm-btn--primary",
				disabled: f.value || !e.team
			}, g(f.value ? "保存中…" : "保存修改"), 9, Oo)])])
		], 32)], 40, co));
	}
}), Ao = ["aria-busy"], jo = { class: "tm-dialog__head" }, Mo = { class: "tm-dialog__desc" }, No = { class: "tm-field" }, Po = [
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Fo = {
	key: 0,
	id: "teamExternalInviteError",
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Io = { class: "tm-banner__copy" }, Lo = { class: "tm-dialog__foot" }, Ro = { class: "tm-dialog__foot-right" }, zo = ["disabled"], Bo = /* @__PURE__ */ t({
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
		let r = e, o = t, s = h(), c = x(() => r.open && r.visible);
		ne(s, () => c.value, () => r.visible);
		let l = h(""), u = h(!1), f = h(""), m = h(!1), _ = 0, b = null;
		function S() {
			++_, b?.abort(), b = null, u.value = !1, f.value = "", m.value = !1;
		}
		i([
			() => r.open,
			() => r.team?.id,
			() => r.visible
		], ([e, t], n) => {
			S(), e && (n?.[0] !== e || n?.[1] !== t) && (l.value = "");
		}, { flush: "sync" }), ee(S);
		async function C() {
			let e = r.team;
			if (!c.value || !e || u.value) return;
			let t = l.value.trim();
			if (f.value = "", m.value = !1, t.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(t)) {
				f.value = "请输入有效的邮箱地址", m.value = !0;
				return;
			}
			let n = _, i = new AbortController();
			b = i;
			let a = () => n === _ && c.value && r.team?.id === e.id && !i.signal.aborted;
			u.value = !0;
			try {
				let n = await r.api.inviteExternal(e.id, { email: t }, i.signal);
				if (!a()) return;
				let { occupied_count: s, effective_limit: c, additional_required: l } = n.capacity, u = "外部邀请请求已受理，可在邀请列表查看发送进度";
				s === null || c === null || l === null ? u = "外部邀请请求已受理，等待同步核对工作区人数与可用名额" : l > 0 && s + l > c && (u = `外部邀请请求已受理，当前占用 ${s} 人，上限 ${c} 人，名额不足，等待可用名额`), o("notify", u), o("submitted", n, e.id), o("close");
			} catch (e) {
				if (!a()) return;
				f.value = e instanceof Error ? e.message : "外部邀请请求提交失败，请重试", m.value = e instanceof N && e.field === "email";
			} finally {
				a() && (u.value = !1), b === i && (b = null);
			}
		}
		function w() {
			S(), o("close");
		}
		function O(e) {
			let t = s.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(n.width === 0 && n.height === 0 || e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && w();
		}
		return (t, r) => (n(), E("dialog", {
			ref_key: "dialogRef",
			ref: s,
			class: "tm-dialog",
			"aria-labelledby": "teamExternalInviteDialogTitle",
			"aria-busy": u.value,
			onCancel: y(w, ["prevent"]),
			onClick: O
		}, [
			v("div", jo, [v("div", null, [
				r[1] ||= v("p", { class: "tm-dialog__kicker" }, "TEAM INVITATION", -1),
				r[2] ||= v("h3", {
					id: "teamExternalInviteDialogTitle",
					class: "tm-dialog__title"
				}, "邀请外部账号", -1),
				v("p", Mo, [e.team ? (n(), E(p, { key: 0 }, [D("邀请加入「" + g(T(W)(e.team)) + "」", 1)], 64)) : d("", !0)])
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
				r[5] ||= v("div", { class: "tm-banner tm-banner--info" }, [v("div", { class: "tm-banner__copy" }, " 此邮箱将标记为外部账号，非本系统管理。邀请由对方自行接受。 ")], -1),
				v("label", No, [
					r[3] ||= v("span", { class: "tm-field__label" }, "朋友的邮箱", -1),
					a(v("input", {
						"onUpdate:modelValue": r[0] ||= (e) => l.value = e,
						type: "email",
						name: "external-invite-email",
						autocomplete: "email",
						maxlength: "254",
						placeholder: "friend@example.com",
						disabled: u.value,
						"aria-invalid": m.value ? "true" : void 0,
						"aria-describedby": f.value ? "teamExternalInviteError" : "teamExternalInviteHint"
					}, null, 8, Po), [[te, l.value]]),
					r[4] ||= v("span", {
						id: "teamExternalInviteHint",
						class: "tm-field__hint"
					}, "对方无需先录入本系统；发送后可在邀请列表查看进度。", -1)
				]),
				f.value ? (n(), E("div", Fo, [v("div", Io, g(f.value), 1)])) : d("", !0)
			], 32),
			v("div", Lo, [r[6] ||= v("span", { class: "tm-field__hint" }, "使用工作区现有席位", -1), v("div", Ro, [v("button", {
				type: "button",
				class: "tm-btn",
				onClick: w
			}, "取消"), v("button", {
				type: "submit",
				form: "teamExternalInviteForm",
				class: "tm-btn tm-btn--primary",
				disabled: u.value || !e.team
			}, g(u.value ? "提交中…" : "发送邀请"), 9, zo)])])
		], 40, Ao));
	}
}), Vo = ["aria-busy"], Ho = { class: "tm-dialog__head" }, Uo = { class: "tm-dialog__kicker" }, Wo = {
	id: "teamJoinDialogTitle",
	class: "tm-dialog__title"
}, Go = { class: "tm-dialog__desc" }, Ko = { class: "tm-mono" }, qo = ["disabled"], Jo = {
	key: 0,
	class: "tm-dialog__body"
}, Yo = {
	key: 0,
	class: "tm-field"
}, Xo = ["value", "disabled"], Zo = { value: "" }, Qo = ["value"], $o = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, es = { class: "tm-banner__copy" }, ts = {
	key: 1,
	class: "tm-banner tm-banner--info",
	role: "status"
}, ns = {
	key: 2,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, rs = { class: "tm-banner__copy" }, is = { class: "tm-field" }, as = { style: {
	display: "flex",
	"align-items": "center",
	"justify-content": "space-between",
	gap: "8px",
	"flex-wrap": "wrap"
} }, os = { class: "tm-field__label" }, ss = { class: "tm-field__hint" }, cs = { class: "tm-preview-grid" }, ls = { class: "tm-preview-stat is-highlight" }, us = { class: "tm-preview-stat" }, ds = { class: "tm-preview-stat" }, fs = { class: "tm-preview-stat" }, ps = { class: "tm-preview-stat" }, ms = { class: "tm-preview-stat" }, hs = { class: "tm-preview-stat" }, gs = { class: "tm-seat-meter__head" }, _s = { class: "tm-badge tm-badge--neutral" }, vs = {
	class: "tm-seat-meter__track",
	"aria-hidden": "true"
}, ys = {
	class: "tm-seat-meter__foot",
	style: { "flex-wrap": "wrap" }
}, bs = {
	key: 0,
	class: "tm-banner tm-banner--warning",
	style: {
		"flex-direction": "column",
		"align-items": "stretch"
	},
	role: "alert"
}, xs = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	"flex-wrap": "wrap"
} }, Ss = ["disabled"], Cs = ["disabled"], ws = {
	key: 0,
	style: {
		color: "var(--ui-color-danger, #b91c1c)",
		"font-size": "12px"
	}
}, Ts = {
	key: 1,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Es = { class: "tm-banner__copy" }, Ds = {
	key: 2,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, Os = {
	key: 3,
	class: "tm-banner tm-banner--info"
}, ks = {
	key: 4,
	class: "tm-banner tm-banner--warning",
	role: "status"
}, As = { class: "tm-banner__copy" }, js = {
	key: 5,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Ms = { class: "tm-banner__copy" }, Ns = {
	key: 1,
	class: "tm-dialog__body"
}, Ps = {
	class: "tm-banner tm-banner--info",
	role: "status"
}, Fs = { class: "tm-banner__copy" }, Is = { class: "tm-mono" }, Ls = { class: "tm-preview-grid" }, Rs = { class: "tm-preview-stat" }, zs = { class: "tm-preview-stat is-highlight" }, Bs = { class: "tm-preview-stat" }, Vs = { class: "tm-preview-stat" }, Hs = { class: "tm-preview-stat" }, Us = ["disabled"], Ws = {
	key: 0,
	class: "tm-banner tm-banner--danger",
	role: "alert"
}, Gs = { class: "tm-banner__copy" }, Ks = ["aria-busy"], qs = {
	key: 0,
	style: {
		padding: "18px",
		"text-align": "center",
		color: "var(--ui-color-text-secondary)"
	}
}, Js = {
	class: "tm-cell-stack",
	style: {
		"min-width": "0",
		flex: "1"
	}
}, Ys = { class: "tm-cell-primary" }, Xs = {
	class: "tm-mono",
	style: { color: "var(--ui-color-text-muted)" }
}, Zs = { class: "tm-cell-sub" }, Qs = { style: {
	display: "flex",
	"align-items": "center",
	gap: "8px",
	flex: "none"
} }, $s = ["onClick"], ec = {
	key: 1,
	style: {
		display: "flex",
		"align-items": "center",
		"justify-content": "flex-end",
		gap: "8px"
	}
}, tc = ["disabled"], nc = { class: "tm-field__hint tm-tabular" }, rc = ["disabled"], ic = { class: "tm-dialog__foot" }, ac = { class: "tm-dialog__foot-right" }, oc = ["disabled"], sc = ["disabled"], cc = { class: "tm-field__hint" }, lc = { class: "tm-dialog__foot-right" }, uc = /* @__PURE__ */ t({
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
		let r = e, s = t, c = h();
		ne(c, () => r.open && r.visible, () => r.visible);
		let l = h("preview"), u = h([]), f = h(!1), _ = h(""), S = h(""), C = h(null), w = h(null), O = h(!1), k = h(""), A = h(""), j = h(!1), M = h(""), P = h(!1), F = h(""), I = h(""), L = h(null), R = h(null), z = h(!1), re = h(""), B = null, V = null, H = null, W = null, G = 0, K = x(() => r.open && r.visible), ie = x(() => !r.initialTeam), q = x(() => C.value?.id || S.value || r.target?.targetTeamId || ""), ae = x(() => w.value?.counts.eligible_count ?? 0), J = x(() => P.value || j.value || O.value || !C.value || !w.value ? !1 : w.value.capacity.can_submit && ae.value > 0), oe = x(() => {
			let e = w.value?.capacity;
			return !e || e.effective_limit === null || e.effective_limit <= 0 || e.occupied_count === null ? 0 : Math.min(100, Math.max(0, Math.round(e.occupied_count / e.effective_limit * 100)));
		}), se = x(() => {
			let e = w.value?.capacity;
			if (!e || e.effective_limit === null || e.effective_limit <= 0) return 0;
			let t = Math.round((e.additional_required ?? 0) / e.effective_limit * 100);
			return Math.min(Math.max(0, 100 - oe.value), Math.max(0, t));
		}), Y = x(() => {
			let e = w.value?.capacity;
			return !e || e.available_count === null || e.additional_required === null ? null : Math.max(0, e.available_count - e.additional_required);
		}), X = x(() => {
			let e = w.value?.capacity, t = e?.occupied_count, n = e?.effective_limit, r = e?.additional_required;
			return typeof t == "number" && Number.isFinite(t) && typeof n == "number" && Number.isFinite(n) && typeof r == "number" && Number.isFinite(r) && r > 0 && t + r > n;
		}), Z = x(() => {
			let e = w.value?.capacity;
			return e && (e.blocking_reason_code === "team_limit_required" || e.available_count !== null && e.available_count <= 1) ? "is-warn" : "";
		}), Q = x(() => R.value?.page ?? 1), ce = x(() => Math.max(1, Math.ceil((R.value?.total ?? L.value?.counts.unique_count ?? 0) / (R.value?.page_size ?? 20))));
		function le(e) {
			return e instanceof DOMException && e.name === "AbortError";
		}
		function fe() {
			B && (B.abort(), B = null, f.value = !1), V && (V.abort(), V = null, O.value = !1), H && (H.abort(), H = null, z.value = !1), W && (W.abort(), W = null, j.value = !1);
		}
		function pe() {
			G++, fe(), l.value = "preview", u.value = [], f.value = !1, _.value = "", S.value = "", C.value = null, w.value = null, O.value = !1, k.value = "", A.value = "", j.value = !1, M.value = "", P.value = !1, F.value = "", I.value = "", L.value = null, R.value = null, z.value = !1, re.value = "";
		}
		function $() {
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
		async function ge(e) {
			let t = $();
			if (!K.value || !e || !t) return;
			V && V.abort();
			let n = new AbortController();
			V = n, O.value = !0, k.value = "";
			try {
				let i = await r.api.previewJoin(e, t, n.signal);
				if (n.signal.aborted || !K.value) return;
				w.value = i;
			} catch (e) {
				if (le(e) || n.signal.aborted) return;
				w.value = null, k.value = e instanceof N || e instanceof Error ? e.message : "生成加入预览失败";
			} finally {
				V === n && (V = null, O.value = !1);
			}
		}
		async function _e(e) {
			if (!e) return;
			S.value = e;
			let t = u.value.find((t) => t.id === e);
			if (t) {
				C.value = t, await ge(e);
				return;
			}
			B && B.abort();
			let n = new AbortController();
			B = n, f.value = !0, _.value = "";
			try {
				let t = await r.api.detail(e, n.signal);
				if (n.signal.aborted || !K.value) return;
				C.value = t.team, await ge(t.team.id);
			} catch (e) {
				if (le(e) || n.signal.aborted) return;
				_.value = e instanceof N || e instanceof Error ? e.message : "获取目标 Team 信息失败";
			} finally {
				B === n && (B = null, f.value = !1);
			}
		}
		async function ve() {
			if (!K.value) return;
			B && B.abort();
			let e = new AbortController();
			B = e, f.value = !0, _.value = "";
			try {
				let t = await r.api.list({
					page: 1,
					page_size: 50,
					include_facets: "0"
				}, e.signal);
				if (e.signal.aborted || !K.value) return;
				u.value = t.items, t.items.length === 1 && (S.value = t.items[0].id, C.value = t.items[0], await ge(t.items[0].id));
			} catch (t) {
				if (le(t) || e.signal.aborted) return;
				_.value = t instanceof N || t instanceof Error ? t.message : "加载可选 Team 列表失败";
			} finally {
				B === e && (B = null, f.value = !1);
			}
		}
		async function ye() {
			pe(), K.value && r.target && (r.initialTeam ? (C.value = r.initialTeam, S.value = r.initialTeam.id, await ge(r.initialTeam.id)) : r.target.targetTeamId ? await _e(r.target.targetTeamId) : await ve());
		}
		function be(e) {
			if (j.value || P.value) return;
			let t = e.target.value;
			w.value = null, k.value = "", F.value = "", I.value = "", t ? _e(t) : (S.value = "", C.value = null);
		}
		async function xe() {
			if (!K.value || !C.value || j.value) return;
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
			let c = () => !o.signal.aborted && a === G && K.value && C.value?.id === n && S.value === n;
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
				a >= 0 && u.value.splice(a, 1, e.team), s("teamUpdated", e.team), s("notify", "本地计划人数上限已更新，正在重新核算席位"), await ge(n);
			} catch (e) {
				if (le(e) || !c()) return;
				M.value = e instanceof N || e instanceof Error ? e.message : "设置本地计划人数上限失败";
			} finally {
				W === o && (W = null, j.value = !1);
			}
		}
		async function Se() {
			if (!J.value || !C.value || !w.value) return;
			let e = $();
			if (!e) return;
			let t = C.value.id, n = G;
			P.value = !0, F.value = "", I.value = "";
			try {
				let i = await r.api.submitJoin(t, e);
				if (s("submitted", i, t), n !== G) return;
				L.value = i, l.value = "receipt", s("notify", "批量加入请求已持久受理，逐项结果见回执"), await Ce(1);
			} catch (e) {
				if (n !== G) return;
				if (e instanceof N) {
					if (e.status === 409 && (e.code === "team_revision_conflict" || e.code === "revision_conflict")) {
						I.value = "工作区状态已变更，已自动重新核算最新席位与名单，请二次确认后提交。", await _e(t);
						return;
					}
					if (e.status === 409 && e.code === "team_limit_required") {
						I.value = "需要先配置本地计划人数上限，已重新加载席位核算。", await ge(t);
						return;
					}
					F.value = e.message || U(e.code);
				} else F.value = e instanceof Error ? e.message : "发起加入请求失败";
			} finally {
				n === G && (P.value = !1);
			}
		}
		async function Ce(e) {
			if (!K.value || !L.value || z.value || e < 1 || R.value && e > ce.value) return;
			let t = L.value.team_id, n = L.value.id;
			H && H.abort();
			let i = new AbortController();
			H = i, z.value = !0, re.value = "";
			try {
				let a = await r.api.getJoinRequest(t, n, {
					page: e,
					page_size: R.value?.page_size ?? 20
				}, i.signal);
				if (i.signal.aborted || !K.value || L.value?.id !== n) return;
				L.value = a.request, R.value = a;
			} catch (e) {
				if (le(e) || i.signal.aborted) return;
				re.value = e instanceof Error ? e.message : "加载回执明细失败";
			} finally {
				H === i && (H = null, z.value = !1);
			}
		}
		er({
			visible: () => K.value && l.value === "receipt",
			shouldPoll: () => !!(L.value && [
				"preparing",
				"queued",
				"running",
				"waiting"
			].includes(L.value.status)),
			onPoll: () => Ce(Q.value)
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
			return e === "preparing" ? "正在准备" : ue(e);
		}
		function Ee() {
			P.value || j.value || (fe(), s("close"));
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
			r.open ? (pe(), r.visible && ye()) : (G++, fe(), P.value = !1);
		}, { immediate: !0 }), i(() => r.visible, (e) => {
			e ? r.open && (l.value === "receipt" && L.value || (C.value ? w.value || ge(C.value.id) : ye())) : fe();
		}), ee(() => {
			G++, fe();
		}), (t, r) => (n(), E("dialog", {
			ref_key: "dialogRef",
			ref: c,
			class: "tm-dialog tm-dialog--lg",
			"aria-labelledby": "teamJoinDialogTitle",
			"aria-busy": P.value || j.value || O.value || z.value,
			onCancel: y(Ee, ["prevent"]),
			onClick: De
		}, [
			v("div", Ho, [v("div", null, [
				v("p", Uo, g(l.value === "receipt" ? "JOIN REQUEST RECEIPT" : "TEAM JOIN PREVIEW"), 1),
				v("h3", Wo, g(l.value === "receipt" ? "加入请求受理回执" : "加入 Team 预览与席位确认"), 1),
				v("p", Go, [C.value ? (n(), E(p, { key: 0 }, [
					r[7] ||= D(" 目标工作区：", -1),
					v("strong", null, g(C.value.display_name || C.value.name || C.value.workspace_id), 1),
					r[8] ||= D(" （", -1),
					v("span", Ko, g(C.value.workspace_id), 1),
					r[9] ||= D("） ", -1)
				], 64)) : (n(), E(p, { key: 1 }, [D(" 请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。 ")], 64))])
			]), v("button", {
				type: "button",
				class: "tm-dialog__close",
				"aria-label": "关闭加入确认弹窗",
				disabled: P.value || j.value,
				onClick: Ee
			}, " × ", 8, qo)]),
			l.value === "preview" ? (n(), E("div", Jo, [
				ie.value ? (n(), E("div", Yo, [
					r[10] ||= v("span", { class: "tm-field__label" }, "目标 Team 工作区", -1),
					v("select", {
						value: S.value,
						disabled: f.value || P.value || j.value,
						"aria-label": "选择目标 Team",
						onChange: be
					}, [v("option", Zo, g(f.value ? "正在加载可用 Team…" : "请选择一个已绑定的 Team"), 1), (n(!0), E(p, null, o(u.value, (e) => (n(), E("option", {
						key: e.id,
						value: e.id
					}, g(e.display_name || e.name || e.workspace_id) + "（" + g(e.workspace_id) + " · 成员 " + g(T(he)(e.confirmed_member_count, "待同步")) + "） ", 9, Qo))), 128))], 40, Xo),
					_.value ? (n(), E("div", $o, [v("div", es, g(_.value), 1), v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: r[0] ||= (t) => e.target?.targetTeamId ? _e(e.target.targetTeamId) : ve()
					}, " 重试 ")])) : d("", !0)
				])) : d("", !0),
				O.value ? (n(), E("div", ts, [...r[11] ||= [v("div", { class: "tm-banner__copy" }, "正在执行本地名单分类与席位容量核算…", -1)]])) : d("", !0),
				k.value ? (n(), E("div", ns, [v("div", rs, g(k.value), 1), q.value ? (n(), E("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--sm",
					onClick: r[1] ||= (e) => ge(q.value)
				}, " 重新核算 ")) : d("", !0)])) : d("", !0),
				w.value ? (n(), E(p, { key: 3 }, [
					v("section", is, [v("div", as, [v("span", os, " 本次选定名单拆解（去重共 " + g(w.value.counts.unique_count) + " 个） ", 1), v("span", ss, " 最近同步：" + g(w.value.team_last_synced_at ? e.formatDateTime(w.value.team_last_synced_at) : "尚未同步"), 1)]), v("div", cs, [
						v("div", ls, [r[12] ||= v("span", null, "新加入目标", -1), v("strong", null, g(w.value.counts.new_count), 1)]),
						v("div", us, [r[13] ||= v("span", null, "已有邀请直接续接", -1), v("strong", null, g(w.value.counts.resume_invite_count), 1)]),
						v("div", ds, [r[14] ||= v("span", null, "已是成员跳过", -1), v("strong", null, g(w.value.counts.already_member_count), 1)]),
						v("div", fs, [r[15] ||= v("span", null, "同 Team 执行可复用", -1), v("strong", null, g(w.value.counts.same_team_active_count), 1)]),
						v("div", ps, [r[16] ||= v("span", null, "已属其他Team跳过", -1), v("strong", null, g(w.value.counts.another_team_count), 1)]),
						v("div", ms, [r[17] ||= v("span", null, "缺认证材料跳过", -1), v("strong", null, g(w.value.counts.missing_auth_count), 1)]),
						v("div", hs, [r[18] ||= v("span", null, "账号不可用或身份变化", -1), v("strong", null, g(w.value.counts.unavailable_count), 1)])
					])]),
					v("section", { class: b(["tm-seat-meter", Z.value]) }, [
						v("div", gs, [r[19] ||= v("span", { class: "tm-seat-meter__title" }, " 席位与人数上限核对 ", -1), v("span", _s, " 依据：" + g(T(me)(w.value.capacity.basis)), 1)]),
						v("div", vs, [v("div", {
							class: "tm-seat-meter__fill",
							style: m({ width: `${oe.value}%` })
						}, null, 4), v("div", {
							class: "tm-seat-meter__fill--added",
							style: m({ width: `${se.value}%` })
						}, null, 4)]),
						v("div", ys, [v("span", null, [
							r[20] ||= D(" 已购席位：", -1),
							v("strong", null, g(T(he)(w.value.capacity.purchased_seats, "未返回", " 席")), 1),
							r[21] ||= D(" · 本地计划上限：", -1),
							v("strong", null, g(w.value.capacity.planned_member_limit !== null && w.value.capacity.planned_member_limit !== void 0 ? `${w.value.capacity.planned_member_limit} 人` : "未设置"), 1)
						]), v("span", null, [
							r[22] ||= D(" 当前占用：", -1),
							v("strong", null, g(T(he)(w.value.capacity.occupied_count, "待同步", " 席")), 1),
							r[23] ||= D(" · 本次新增占席：", -1),
							v("strong", null, g(T(he)(w.value.capacity.additional_required, "待同步", " 席")), 1),
							r[24] ||= D(" · 提交后剩余：", -1),
							v("strong", null, g(T(he)(Y.value, "待同步", " 席")), 1)
						])])
					], 2),
					w.value.capacity.blocking_reason_code === "team_limit_required" ? (n(), E("div", bs, [
						r[25] ||= v("div", { class: "tm-banner__copy" }, [v("strong", null, "需先设置本地计划人数上限："), v("span", null, "远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。")], -1),
						v("div", xs, [a(v("input", {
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
						}, null, 8, Ss), [[te, A.value]]), v("button", {
							type: "button",
							class: "tm-btn tm-btn--primary tm-btn--sm",
							disabled: j.value,
							onClick: xe
						}, g(j.value ? "保存核算中…" : "设置本地计划人数上限并重新核算"), 9, Cs)]),
						M.value ? (n(), E("span", ws, g(M.value), 1)) : d("", !0)
					])) : !w.value.capacity.can_submit && w.value.capacity.blocking_reason_code ? (n(), E("div", Ts, [v("div", Es, g(T(U)(w.value.capacity.blocking_reason_code)), 1)])) : d("", !0),
					X.value ? (n(), E("div", Ds, [...r[26] ||= [v("div", { class: "tm-banner__copy" }, " 请求受理后将等待可用席位，不会超额增购。 ", -1)]])) : d("", !0),
					w.value.requires_sync ? (n(), E("div", Os, [...r[27] ||= [v("div", { class: "tm-banner__copy" }, " 将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。 ", -1)]])) : d("", !0)
				], 64)) : d("", !0),
				I.value ? (n(), E("div", ks, [v("div", As, g(I.value), 1)])) : d("", !0),
				F.value ? (n(), E("div", js, [v("div", Ms, g(F.value), 1)])) : d("", !0)
			])) : L.value ? (n(), E("div", Ns, [
				v("div", Ps, [v("div", Fs, [
					r[28] ||= D(" 加入请求（", -1),
					v("span", Is, "#" + g(L.value.id), 1),
					r[29] ||= D("）：请求已持久受理，逐项结果见下方。实际入组结果请在邀请列表或任务中心追踪。 ", -1),
					v("span", { class: b(["tm-badge", `tm-badge--${T(de)(L.value.status)}`]) }, g(Te(L.value.status)), 3)
				])]),
				v("div", Ls, [
					v("div", Rs, [r[30] ||= v("span", null, "待处理", -1), v("strong", null, g(L.value.counts.pending_count), 1)]),
					v("div", zs, [r[31] ||= v("span", null, "已受理（含复用）", -1), v("strong", null, g(L.value.counts.accepted_count), 1)]),
					v("div", Bs, [r[32] ||= v("span", null, "复用进行中", -1), v("strong", null, g(L.value.counts.reused_count), 1)]),
					v("div", Vs, [r[33] ||= v("span", null, "跳过", -1), v("strong", null, g(L.value.counts.skipped_count), 1)]),
					v("div", Hs, [r[34] ||= v("span", null, "受理失败", -1), v("strong", null, g(L.value.counts.failed_count), 1)])
				]),
				v("button", {
					type: "button",
					class: "tm-btn tm-btn--sm",
					disabled: z.value,
					onClick: r[3] ||= (e) => Ce(Q.value)
				}, g(z.value ? "正在刷新回执…" : "刷新回执"), 9, Us),
				re.value ? (n(), E("div", Ws, [v("div", Gs, g(re.value), 1)])) : d("", !0),
				v("div", {
					class: "tm-candidate-list",
					style: { "max-height": "280px" },
					"aria-busy": z.value
				}, [R.value?.items.length ? d("", !0) : (n(), E("div", qs, " 当前页暂无明细条目。 ")), (n(!0), E(p, null, o(R.value?.items ?? [], (e) => (n(), E("div", {
					key: e.ordinal,
					class: "tm-candidate-row"
				}, [v("div", Js, [v("div", Ys, [r[35] ||= v("span", null, "目标账号", -1), v("span", Xs, g(e.account_id ? `#${e.account_id}` : `目标 ${e.ordinal + 1}`), 1)]), v("div", Zs, g(e.message || (e.reason_code ? T(U)(e.reason_code) : "等待后台处理")), 1)]), v("div", Qs, [v("span", { class: b(["tm-badge", `tm-badge--${we(e.acceptance_status).tone}`]) }, g(we(e.acceptance_status).label), 3), e.task_id ? (n(), E("button", {
					key: 0,
					type: "button",
					class: "tm-btn tm-btn--soft tm-btn--sm",
					onClick: (t) => s("openTask", e.task_id, e.run_id)
				}, " 查看任务 ", 8, $s)) : d("", !0)])]))), 128))], 8, Ks),
				ce.value > 1 ? (n(), E("div", ec, [
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Q.value <= 1 || z.value,
						onClick: r[4] ||= (e) => Ce(Q.value - 1)
					}, " 上一页 ", 8, tc),
					v("span", nc, " 第 " + g(Q.value) + " / " + g(ce.value) + " 页（共 " + g(R.value?.total ?? L.value.counts.unique_count) + " 条） ", 1),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--sm",
						disabled: Q.value >= ce.value || z.value,
						onClick: r[5] ||= (e) => Ce(Q.value + 1)
					}, " 下一页 ", 8, rc)
				])) : d("", !0)
			])) : d("", !0),
			v("div", ic, [l.value === "preview" ? (n(), E(p, { key: 0 }, [r[36] ||= v("span", { class: "tm-field__hint" }, " 默认普通成员角色，自动接受指定工作区邀请并保留原个人空间 ", -1), v("div", ac, [v("button", {
				type: "button",
				class: "tm-btn",
				disabled: P.value || j.value,
				onClick: Ee
			}, " 取消 ", 8, oc), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				disabled: !J.value,
				onClick: Se
			}, g(P.value ? "正在受理…" : "确认发起加入"), 9, sc)])], 64)) : (n(), E(p, { key: 1 }, [v("span", cc, " 共请求 " + g(L.value?.counts.requested_count ?? 0) + " 个目标账号 ", 1), v("div", lc, [q.value ? (n(), E("button", {
				key: 0,
				type: "button",
				class: "tm-btn tm-btn--soft",
				onClick: r[6] ||= (e) => s("openTeamDetail", q.value)
			}, " 进入 Team 邀请列表追踪 ")) : d("", !0), v("button", {
				type: "button",
				class: "tm-btn tm-btn--primary",
				onClick: Ee
			}, " 完成并关闭 ")])], 64))])
		], 40, Vo));
	}
}), dc = {
	class: "ui-list",
	"aria-label": "Team 工作区列表"
}, fc = { class: "ui-list-count" }, pc = { key: 0 }, mc = { class: "tm-search-box" }, hc = ["disabled"], gc = ["disabled"], _c = {
	key: 0,
	class: "ui-list-bulkbar"
}, vc = { class: "ui-list-bulkbar__count" }, yc = ["aria-busy"], bc = {
	scope: "col",
	class: "ui-col-check"
}, xc = [
	"checked",
	"indeterminate",
	"disabled"
], Sc = { scope: "col" }, Cc = { scope: "col" }, wc = { class: "list-filter-options" }, Tc = { class: "list-filter-option" }, Ec = ["checked"], Dc = [
	"value",
	"checked",
	"onChange"
], Oc = { key: 0 }, kc = { class: "list-filter-actions" }, Ac = {
	scope: "col",
	title: "远端已确认加入的成员数"
}, jc = {
	scope: "col",
	title: "远端待接受的邀请数"
}, Mc = { scope: "col" }, Nc = { scope: "col" }, Pc = { scope: "col" }, Fc = { class: "list-filter-options" }, Ic = { class: "list-filter-option" }, Lc = ["checked"], Rc = [
	"value",
	"checked",
	"onChange"
], zc = { key: 0 }, Bc = { class: "list-filter-actions" }, Vc = { class: "ui-col-check" }, Hc = [
	"aria-label",
	"checked",
	"onChange"
], Uc = { "data-label": "工作区" }, Wc = { class: "tm-workspace-identity" }, Gc = { class: "tm-workspace-copy" }, Kc = { class: "tm-workspace-title-row" }, qc = ["title", "onClick"], Jc = { class: "tm-workspace-sub" }, Yc = ["title"], Xc = { "data-label": "管理母号" }, Zc = { class: "tm-cell-stack" }, Qc = { class: "tm-cell-primary" }, $c = ["title", "onClick"], el = { key: 1 }, tl = {
	class: "tm-cell-sub",
	style: {
		display: "flex",
		"align-items": "center",
		gap: "5px",
		"flex-wrap": "wrap"
	}
}, nl = {
	key: 0,
	class: "tm-badge tm-badge--neutral"
}, rl = { "data-label": "已确认成员" }, il = { class: "tm-metric-cell" }, al = { "data-label": "待接受邀请" }, ol = { class: "tm-metric-cell" }, sl = { "data-label": "处理中" }, cl = { class: "tm-metric-cell" }, ll = { "data-label": "席位 / 上限" }, ul = { class: "tm-cell-stack" }, dl = { class: "tm-cell-primary" }, fl = { class: "tm-cell-sub" }, pl = { "data-label": "最近同步" }, ml = { class: "tm-cell-stack" }, hl = { class: "tm-cell-primary" }, gl = {
	key: 0,
	class: "tm-badge__dot"
}, _l = {
	key: 0,
	class: "tm-cell-sub is-danger",
	title: "最近同步失败，可查看相关任务"
}, vl = {
	key: 1,
	class: "tm-cell-sub tm-tabular"
}, yl = { "data-label": "操作" }, bl = { class: "tm-row-actions" }, xl = ["onClick"], Sl = ["onClick"], Cl = ["disabled", "onClick"], wl = { class: "tm-inline-menu__panel" }, Tl = ["onClick"], El = ["onClick"], Dl = ["onClick"], Ol = /* @__PURE__ */ t({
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
		let S = e, C = u, w = [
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
		], O = [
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
		}), A = h(""), j = h(null), M = h(!1), N = h(!1), ne = h(""), P = h([]), re = h(0), H = h({}), U = h(/* @__PURE__ */ new Set()), G = h(/* @__PURE__ */ new Set()), K = h(null), { widths: ae, total: se, resize: Y, resizeWithKeyboard: X } = F({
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
		}), Z, Q = null, ce = 0;
		function le(e) {
			return `tm-badge--${e}`;
		}
		function ue(e, t) {
			let n = H.value[e];
			if (!n) return null;
			let r = n.find((e) => e.value === t);
			return r ? r.count : null;
		}
		let de = x(() => P.value.length > 0 && P.value.every((e) => U.value.has(e.id))), fe = x(() => !de.value && P.value.some((e) => U.value.has(e.id)));
		function pe(e) {
			let t = new Set(U.value);
			for (let n of P.value) e ? t.add(n.id) : t.delete(n.id);
			U.value = t;
		}
		function $(e, t) {
			let n = new Set(U.value);
			t ? n.add(e) : n.delete(e), U.value = n;
		}
		function me() {
			U.value = /* @__PURE__ */ new Set();
		}
		let _e = x(() => {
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
				label: `同步状态：${J(k.last_sync_status)}`,
				removeLabel: "清除同步状态筛选"
			}), e;
		}), ve = x(() => _e.value.length > 0);
		function ye(e) {
			e === "q" ? (clearTimeout(Z), A.value = "", k.q = "") : e === "role" ? k.role = "" : e === "last_sync_status" && (k.last_sync_status = ""), k.page = 1, Me();
		}
		function be() {
			clearTimeout(Z), A.value = "", k.q = "", k.role = "", k.last_sync_status = "", k.page = 1, Me();
		}
		function we() {
			clearTimeout(Z), A.value = "", k.q !== "" && (k.q = "", k.page = 1, Me());
		}
		function Te(e) {
			k.role = e, k.page = 1, j.value = null, Me();
		}
		function Ee(e) {
			k.last_sync_status = e, k.page = 1, j.value = null, Me();
		}
		function De(e) {
			k.page = e, Me();
		}
		function Oe(e) {
			k.page_size = e, k.page = 1, Me();
		}
		function ke(e) {
			let t = K.value;
			t && t.querySelectorAll("details.tm-inline-menu[open]").forEach((t) => {
				e && t === e || (t.open = !1);
			});
		}
		function Ae(e) {
			let t = e.currentTarget;
			t?.open && ke(t);
		}
		function je(e) {
			ke((e.target instanceof Element ? e.target : null)?.closest("details.tm-inline-menu") ?? null);
		}
		async function Me(e = {}) {
			if (!S.visible) return;
			Q?.abort();
			let t = new AbortController();
			Q = t;
			let n = ++ce;
			e.silent || (M.value = !0), ne.value = "";
			let r = {
				page: k.page,
				page_size: k.page_size,
				include_facets: String(e.includeFacets ?? 1),
				...k.q ? { q: k.q } : {},
				...k.role ? { role: k.role } : {},
				...k.last_sync_status ? { last_sync_status: k.last_sync_status } : {}
			};
			try {
				let e = await S.api.list(r, t.signal);
				if (n !== ce) return;
				P.value = e.items, re.value = e.total, e.facets && Object.keys(e.facets).length > 0 && (H.value = e.facets);
			} catch (r) {
				if (t.signal.aborted || n !== ce) return;
				let i = r instanceof Error ? r.message : "加载 Team 工作区列表失败";
				e.silent || (ne.value = i);
			} finally {
				Q === t && (Q = null), n === ce && (M.value = !1);
			}
		}
		async function Ne(e) {
			if (G.value.has(e.id)) return;
			let t = new Set(G.value);
			t.add(e.id), G.value = t;
			try {
				let t = await S.api.syncTeam(e.id);
				S.callbacks.notify(t.reused ? `工作区「${W(e)}」已有进行中的同步任务` : `已启动工作区「${W(e)}」同步`), await Me({
					silent: !0,
					includeFacets: 0
				});
			} catch (e) {
				S.callbacks.notify(e instanceof Error ? e.message : "同步工作区提交失败");
			} finally {
				let t = new Set(G.value);
				t.delete(e.id), G.value = t;
			}
		}
		async function Pe() {
			let e = [...U.value];
			if (e.length && !N.value) {
				N.value = !0;
				try {
					let t = await S.api.syncTeamsBulk(e);
					S.callbacks.notify(`批量同步已受理：排队 ${t.accepted_count - t.reused_count}，复用 ${t.reused_count}，跳过 ${t.skipped_count}`), me(), await Me({
						silent: !0,
						includeFacets: 0
					});
				} catch (e) {
					S.callbacks.notify(e instanceof Error ? e.message : "批量同步提交失败");
				} finally {
					N.value = !1;
				}
			}
		}
		function Fe(e, t) {
			let n = e.currentTarget?.closest("details");
			n && (n.open = !1), S.callbacks.openTasksForTeam(t.id, W(t));
		}
		function Ie(e, t) {
			let n = e.currentTarget?.closest("details");
			n && (n.open = !1), C("open-edit", t);
		}
		function Le(e, t) {
			let n = e.currentTarget?.closest("details");
			n && (n.open = !1), C("open-change-manager", t);
		}
		return er({
			visible: () => S.visible,
			shouldPoll: () => P.value.some(Ce),
			onPoll: () => Me({
				silent: !0,
				includeFacets: 0
			}),
			intervalMs: 3e3
		}), i(A, (e) => {
			clearTimeout(Z);
			let t = e.trim();
			t !== k.q && (Z = setTimeout(() => {
				k.q = t, k.page = 1, Me();
			}, 250));
		}), s(() => {
			document.addEventListener("click", je), Me();
		}), i(() => S.visible, (e) => {
			e ? Me() : (Q?.abort(), Q = null, ce += 1, M.value = !1);
		}), ee(() => {
			clearTimeout(Z), Q?.abort(), document.removeEventListener("click", je);
		}), t({ refresh: (e) => Me({
			silent: e?.silent,
			includeFacets: +!e?.silent
		}) }), (t, i) => (n(), E("div", {
			ref_key: "listRootRef",
			ref: K,
			class: "tm-root"
		}, [v("section", dc, [
			l(B, { filtered: ve.value }, {
				actions: r(() => [
					v("button", {
						type: "button",
						class: "tm-btn",
						disabled: !U.value.size || N.value,
						onClick: i[2] ||= (e) => void Pe()
					}, g(N.value ? "同步提交中…" : "同步选中"), 9, hc),
					v("button", {
						type: "button",
						class: "tm-btn ui-refresh-button",
						disabled: M.value,
						onClick: i[3] ||= (e) => void Me()
					}, g(M.value ? "刷新中…" : "刷新"), 9, gc),
					v("button", {
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: i[4] ||= (e) => C("open-bind")
					}, " 绑定已有 Team ")
				]),
				default: r(() => [
					v("span", fc, [D(" 共 " + g(re.value.toLocaleString()) + " 个工作区 ", 1), U.value.size ? (n(), E("small", pc, "已选 " + g(U.value.size) + " 项", 1)) : d("", !0)]),
					v("div", mc, [
						i[30] ||= v("svg", {
							class: "tm-search-box__icon",
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [v("circle", {
							cx: "7",
							cy: "7",
							r: "4.5"
						}), v("path", { d: "m10.5 10.5 3 3" })], -1),
						a(v("input", {
							"onUpdate:modelValue": i[0] ||= (e) => A.value = e,
							type: "search",
							"aria-label": "搜索工作区",
							placeholder: "搜索名称 / workspace_id / 母号邮箱",
							onKeydown: i[1] ||= f(y((e) => {
								k.q = A.value.trim(), k.page = 1, Me();
							}, ["prevent"]), ["enter"])
						}, null, 544), [[te, A.value]]),
						A.value ? (n(), E("button", {
							key: 0,
							type: "button",
							class: "tm-search-box__clear",
							"aria-label": "清空搜索",
							onClick: we
						}, " × ")) : d("", !0)
					]),
					l(R, {
						items: _e.value,
						onRemove: ye
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			U.value.size ? (n(), E("div", _c, [v("span", vc, "已跨页选中 " + g(U.value.size) + " 个工作区", 1), v("button", {
				type: "button",
				class: "tm-btn tm-btn--ghost tm-btn--sm",
				onClick: me
			}, " 清空选择 ")])) : d("", !0),
			v("div", {
				class: "ui-table-wrap ui-table-scroll",
				tabindex: "0",
				"aria-label": "Team 工作区表格，可横向滚动",
				"aria-busy": M.value
			}, [v("table", {
				class: "ui-table ui-table--sticky-end ui-table--cards",
				style: m({ "--ui-table-width": `${T(se)}px` })
			}, [
				i[42] ||= v("caption", { class: "ui-sr-only" }, "已绑定的 ChatGPT Team 工作区列表", -1),
				v("colgroup", null, [(n(!0), E(p, null, o(T(ae), (e, t) => (n(), E("col", {
					key: t,
					style: m({ width: `${e}px` })
				}, null, 4))), 128))]),
				v("thead", null, [v("tr", null, [
					v("th", bc, [v("input", {
						type: "checkbox",
						"aria-label": "全选当前页工作区",
						checked: de.value,
						indeterminate: fe.value,
						disabled: !P.value.length,
						onChange: i[5] ||= (e) => pe(e.target.checked)
					}, null, 40, xc)]),
					v("th", Sc, [i[31] ||= D(" 工作区 ", -1), l(I, {
						label: "工作区",
						onStart: i[6] ||= (e) => T(Y)(1, e),
						onNudge: i[7] ||= (e) => T(X)(1, e)
					})]),
					v("th", Cc, [l(L, {
						label: "管理母号",
						active: !!k.role,
						summary: k.role ? T(ie)(k.role) : "",
						open: e.visible && j.value === "role",
						"onUpdate:open": i[11] ||= (e) => j.value = e ? "role" : null
					}, {
						default: r(() => [v("fieldset", wc, [
							i[33] ||= v("legend", { class: "ui-sr-only" }, "按母号角色筛选", -1),
							v("label", Tc, [v("input", {
								type: "radio",
								name: "team-role",
								value: "",
								checked: !k.role,
								onChange: i[8] ||= (e) => Te("")
							}, null, 40, Ec), i[32] ||= v("span", null, "全部角色", -1)]),
							(n(), E(p, null, o(w, (e) => v("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								v("input", {
									type: "radio",
									name: "team-role",
									value: e.value,
									checked: k.role === e.value,
									onChange: (t) => Te(e.value)
								}, null, 40, Dc),
								v("span", null, g(e.label), 1),
								ue("role", e.value) === null ? d("", !0) : (n(), E("small", Oc, g(ue("role", e.value)), 1))
							])), 64))
						]), v("div", kc, [v("button", {
							type: "button",
							onClick: i[9] ||= (e) => Te("")
						}, "清除"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[10] ||= (e) => j.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(I, {
						label: "管理母号",
						onStart: i[12] ||= (e) => T(Y)(2, e),
						onNudge: i[13] ||= (e) => T(X)(2, e)
					})]),
					v("th", Ac, [i[34] ||= D(" 已确认 ", -1), l(I, {
						label: "已确认成员",
						onStart: i[14] ||= (e) => T(Y)(3, e),
						onNudge: i[15] ||= (e) => T(X)(3, e)
					})]),
					v("th", jc, [i[35] ||= D(" 待接受 ", -1), l(I, {
						label: "待接受邀请",
						onStart: i[16] ||= (e) => T(Y)(4, e),
						onNudge: i[17] ||= (e) => T(X)(4, e)
					})]),
					v("th", Mc, [i[36] ||= D(" 处理中 ", -1), l(I, {
						label: "处理中",
						onStart: i[18] ||= (e) => T(Y)(5, e),
						onNudge: i[19] ||= (e) => T(X)(5, e)
					})]),
					v("th", Nc, [i[37] ||= D(" 席位 / 上限 ", -1), l(I, {
						label: "席位 / 上限",
						onStart: i[20] ||= (e) => T(Y)(6, e),
						onNudge: i[21] ||= (e) => T(X)(6, e)
					})]),
					v("th", Pc, [l(L, {
						label: "最近同步",
						active: !!k.last_sync_status,
						summary: k.last_sync_status ? T(J)(k.last_sync_status) : "",
						open: e.visible && j.value === "last_sync_status",
						"onUpdate:open": i[25] ||= (e) => j.value = e ? "last_sync_status" : null
					}, {
						default: r(() => [v("fieldset", Fc, [
							i[39] ||= v("legend", { class: "ui-sr-only" }, "按同步状态筛选", -1),
							v("label", Ic, [v("input", {
								type: "radio",
								name: "team-sync",
								value: "",
								checked: !k.last_sync_status,
								onChange: i[22] ||= (e) => Ee("")
							}, null, 40, Lc), i[38] ||= v("span", null, "全部同步状态", -1)]),
							(n(), E(p, null, o(O, (e) => v("label", {
								key: e.value,
								class: "list-filter-option"
							}, [
								v("input", {
									type: "radio",
									name: "team-sync",
									value: e.value,
									checked: k.last_sync_status === e.value,
									onChange: (t) => Ee(e.value)
								}, null, 40, Rc),
								v("span", null, g(e.label), 1),
								ue("last_sync_status", e.value) === null ? d("", !0) : (n(), E("small", zc, g(ue("last_sync_status", e.value)), 1))
							])), 64))
						]), v("div", Bc, [v("button", {
							type: "button",
							onClick: i[23] ||= (e) => Ee("")
						}, "清除"), v("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: i[24] ||= (e) => j.value = null
						}, "完成")])]),
						_: 1
					}, 8, [
						"active",
						"summary",
						"open"
					]), l(I, {
						label: "最近同步",
						onStart: i[26] ||= (e) => T(Y)(7, e),
						onNudge: i[27] ||= (e) => T(X)(7, e)
					})]),
					i[40] ||= v("th", { scope: "col" }, "操作", -1)
				])]),
				v("tbody", null, [(n(!0), E(p, null, o(P.value, (t) => (n(), E("tr", {
					key: t.id,
					class: b({ "is-selected": U.value.has(t.id) })
				}, [
					v("td", Vc, [v("input", {
						type: "checkbox",
						"aria-label": `选择工作区 ${T(W)(t)}`,
						checked: U.value.has(t.id),
						onChange: (e) => $(t.id, e.target.checked)
					}, null, 40, Hc)]),
					v("td", Uc, [v("div", Wc, [v("div", {
						class: "tm-workspace-avatar",
						style: m({ "--tm-hue": String(T(xe)(t.workspace_id)) }),
						"aria-hidden": "true"
					}, g(T(Se)(T(W)(t))), 5), v("div", Gc, [v("div", Kc, [v("button", {
						type: "button",
						class: "tm-workspace-name-btn",
						title: T(W)(t),
						onClick: (e) => C("open-detail", t.id, "members")
					}, g(T(W)(t)), 9, qc)]), v("div", Jc, [v("span", {
						class: "tm-mono",
						title: t.workspace_id
					}, g(t.workspace_id), 9, Yc)])])])]),
					v("td", Xc, [v("div", Zc, [v("div", Qc, [t.manager_account.id ? (n(), E("button", {
						key: 0,
						type: "button",
						class: "tm-link-btn",
						title: t.manager_account.email || void 0,
						onClick: (n) => e.callbacks.openAccountDetail(t.manager_account.id)
					}, g(t.manager_account.email || `#${t.manager_account.id}`), 9, $c)) : (n(), E("span", el, g(t.manager_account.email || "—"), 1))]), v("div", tl, [v("span", { class: b(["tm-badge", le(T(q)(t.role))]) }, g(T(ie)(t.role)), 3), t.manager_account.archived ? (n(), E("span", nl, "已归档")) : d("", !0)])])]),
					v("td", rl, [v("div", il, [v("span", { class: b(["tm-metric-val", { "is-null": t.confirmed_member_count === null }]) }, g(T(he)(t.confirmed_member_count, "待同步")), 3)])]),
					v("td", al, [v("div", ol, [v("span", { class: b(["tm-metric-val", { "is-null": t.pending_invite_count === null }]) }, g(T(he)(t.pending_invite_count, "待同步")), 3)])]),
					v("td", sl, [v("div", cl, [v("span", { class: b(["tm-metric-val", { "is-processing": (t.processing_count ?? 0) > 0 }]) }, g(T(he)(t.processing_count, "—")), 3)])]),
					v("td", ll, [v("div", ul, [v("div", dl, [v("span", null, g(T(ge)(t).primary), 1)]), v("div", fl, [v("span", { class: b(["tm-badge", le(T(ge)(t).tone)]) }, g(T(ge)(t).secondary), 3)])])]),
					v("td", pl, [v("div", ml, [v("div", hl, [v("span", { class: b(["tm-badge", le(T(oe)(t.last_sync_status))]) }, [t.last_sync_status === "queued" || t.last_sync_status === "running" ? (n(), E("span", gl)) : d("", !0), D(" " + g(T(J)(t.last_sync_status)), 1)], 2)]), t.last_sync_status === "failed" ? (n(), E("div", _l, " 同步失败 ")) : (n(), E("div", vl, g(t.last_synced_at ? e.callbacks.formatDateTime(t.last_synced_at) : "待同步"), 1))])]),
					v("td", yl, [v("div", bl, [
						v("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							onClick: (e) => C("open-detail", t.id, "members")
						}, " 查看 ", 8, xl),
						v("button", {
							type: "button",
							class: "tm-btn tm-btn--sm tm-btn--soft",
							title: "选择账号批量邀请并自动加入",
							onClick: (e) => C("open-join", t)
						}, " 拉人 ", 8, Sl),
						v("button", {
							type: "button",
							class: "tm-btn tm-btn--sm",
							disabled: G.value.has(t.id) || t.last_sync_status === "queued" || t.last_sync_status === "running",
							onClick: (e) => void Ne(t)
						}, g(G.value.has(t.id) ? "同步中" : "同步"), 9, Cl),
						v("details", {
							class: "tm-inline-menu",
							onToggle: Ae
						}, [i[41] ||= v("summary", { "aria-label": "更多操作" }, "···", -1), v("div", wl, [
							v("button", {
								type: "button",
								onClick: (e) => Fe(e, t)
							}, " 查看相关任务 ", 8, Tl),
							v("button", {
								type: "button",
								onClick: (e) => Ie(e, t)
							}, " 设置别名与上限 ", 8, El),
							v("button", {
								type: "button",
								onClick: (e) => Le(e, t)
							}, " 更换管理母号 ", 8, Dl)
						])], 32)
					])])
				], 2))), 128)), P.value.length ? d("", !0) : (n(), _(V, {
					key: 0,
					colspan: 9,
					loading: M.value,
					error: ne.value,
					"loading-title": "正在加载 Team 工作区",
					"loading-text": "获取已绑定的工作区、成员快照与同步状态",
					"error-title": "加载工作区列表失败",
					title: ve.value ? "没有匹配的工作区" : "还没有绑定的 Team 工作区",
					text: ve.value ? "可调整搜索关键词或清除筛选条件后再试。" : "选择一个已有 ChatGPT Team 管理权的主账号完成探测与绑定，即可统一管理成员、席位并自动批量拉人。",
					"retry-label": "重试",
					onRetry: i[29] ||= (e) => void Me()
				}, {
					default: r(() => [!M.value && !ne.value && !ve.value ? (n(), E("button", {
						key: 0,
						type: "button",
						class: "tm-btn tm-btn--primary",
						onClick: i[28] ||= (e) => C("open-bind")
					}, " 绑定已有 Team ")) : !M.value && !ne.value && ve.value ? (n(), E("button", {
						key: 1,
						type: "button",
						class: "tm-btn tm-btn--sm",
						onClick: be
					}, " 清除筛选条件 ")) : d("", !0)]),
					_: 1
				}, 8, [
					"loading",
					"error",
					"title",
					"text"
				]))])
			], 4)], 8, yc),
			l(z, {
				page: k.page,
				size: k.page_size,
				total: re.value,
				busy: M.value,
				label: "Team 工作区列表分页",
				"onUpdate:page": De,
				"onUpdate:size": Oe
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy"
			])
		])], 512));
	}
}), kl = { class: "tm-page-shell" }, Al = /* @__PURE__ */ t({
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
				team_id: M(e.team_id, "Team ID"),
				section: e.section === "invitations" ? "invitations" : "members"
			} : {
				tab: "teams",
				view: "list"
			};
		}
		let s = o(i.initialNavigation), c = h(i.initialVisible), u = h(s.view), f = h(s.team_id ?? null), p = h(s.section ?? "members"), m = h({}), g = x(() => f.value && m.value[f.value] || ""), v = h(0), ee = C(null), y = h(null), b = h(null), S = h(!1), te = h("bind"), T = C(null), D = h(!1), O = C(null), k = h(!1), A = C(null), j = h(!1), N = C(null), ne = C(null), P = h(!1), F = C(null);
		function I(e = f.value) {
			if (!e) return;
			let t = { ...m.value };
			delete t[e], m.value = t;
		}
		function L() {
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
		function R(t, n = "push", r = {}) {
			let a = o(t), s = u.value === "list";
			(a.view !== "detail" || a.team_id !== F.value?.id) && (P.value = !1), a.view === "detail" && a.team_id ? (s && typeof window < "u" && (v.value = window.scrollY || 0), u.value = "detail", f.value = a.team_id, p.value = a.section ?? "members", typeof window < "u" && s && e(() => window.scrollTo({ top: 0 }))) : (u.value = "list", f.value = null, p.value = "members", m.value = {}, ee.value = null, e(() => {
				typeof window < "u" && window.scrollTo({ top: v.value }), y.value?.refresh({ silent: !0 });
			})), r.emit !== !1 && i.callbacks.onNavigation(L(), n);
		}
		function z(e, t = "members") {
			I(e), R({
				view: "detail",
				team_id: e,
				section: t
			}, "push");
		}
		function re() {
			R({ view: "list" }, "push");
		}
		function B(e) {
			p.value !== e && (p.value = e, i.callbacks.onNavigation(L(), "replace"));
		}
		function V() {
			te.value = "bind", T.value = null, S.value = !0;
		}
		function H(e) {
			te.value = "change_manager", T.value = e, S.value = !0;
		}
		function U(e) {
			O.value = e, D.value = !0;
		}
		function W(e) {
			A.value = e, k.value = !0;
		}
		function G(e) {
			F.value = e, P.value = !0;
		}
		function K(e) {
			N.value = e.targetTeamId && ee.value?.id === e.targetTeamId ? ee.value : null, ne.value = e, j.value = !0;
		}
		function ie(e) {
			let t = A.value;
			k.value = !1, t && (N.value = t, ne.value = {
				mode: "explicit",
				accountIds: e.accountIds,
				expectedEmails: e.expectedEmails,
				targetTeamId: t.id
			}, j.value = !0);
		}
		function q(e) {
			S.value = !1, y.value?.refresh({ silent: !0 }), R({
				view: "detail",
				team_id: e.id,
				section: "members"
			}, "push");
		}
		function ae(e) {
			S.value = !1, oe(e);
		}
		function J(e) {
			S.value = !1, R({
				view: "detail",
				team_id: e,
				section: "members"
			}, "push");
		}
		function oe(e) {
			D.value = !1, O.value?.id === e.id && (O.value = e), ee.value?.id === e.id && (ee.value = e), N.value?.id === e.id && (N.value = e), A.value?.id === e.id && (A.value = e), F.value?.id === e.id && (F.value = e), u.value === "detail" && f.value === e.id && b.value?.updateTeamSnapshot(e), y.value?.refresh({ silent: !0 });
		}
		function se() {
			u.value === "detail" && f.value && b.value?.refresh({ silent: !0 }), y.value?.refresh({ silent: !0 });
		}
		function Y(e, t) {
			m.value = {
				...m.value,
				[t]: e.id
			}, u.value === "detail" && f.value === t && b.value?.refreshAll(), y.value?.refresh({ silent: !0 });
		}
		function X(t, n) {
			u.value === "detail" && f.value === n && (P.value = !1, m.value = {
				...m.value,
				[n]: t.id
			}, R({
				view: "detail",
				team_id: n,
				section: "invitations"
			}, "replace"), e(() => b.value?.refreshAll()), y.value?.refresh({ silent: !0 }));
		}
		function Z() {
			S.value = !1, D.value = !1, k.value = !1, j.value = !1, P.value = !1;
		}
		function Q(e) {
			c.value = e;
		}
		async function ce() {
			u.value === "detail" && f.value ? b.value?.refreshAll() : await y.value?.refresh();
		}
		return r({
			setVisible: Q,
			navigate: R,
			navigationState: L,
			openJoinFromAccounts: K,
			openBindModal: V,
			closeDialogs: Z,
			refresh: ce
		}), (e, r) => (n(), E("div", kl, [
			a(l(Ol, {
				ref_key: "listRef",
				ref: y,
				api: t.api,
				visible: c.value && u.value === "list",
				callbacks: t.callbacks,
				onOpenDetail: z,
				onOpenBind: V,
				onOpenEdit: U,
				onOpenChangeManager: H,
				onOpenJoin: W
			}, null, 8, [
				"api",
				"visible",
				"callbacks"
			]), [[w, u.value === "list"]]),
			u.value === "detail" && f.value ? (n(), _(so, {
				key: 0,
				ref_key: "detailRef",
				ref: b,
				api: t.api,
				"team-id": f.value,
				section: p.value,
				visible: c.value && u.value === "detail",
				callbacks: t.callbacks,
				"join-request-id": g.value,
				onBack: re,
				"onUpdate:section": B,
				onOpenEdit: U,
				onOpenChangeManager: H,
				onOpenJoin: W,
				onOpenExternalInvite: G,
				onTeamLoaded: r[0] ||= (e) => ee.value = e,
				onClearJoinRequest: r[1] ||= (e) => I()
			}, null, 8, [
				"api",
				"team-id",
				"section",
				"visible",
				"callbacks",
				"join-request-id"
			])) : d("", !0),
			l(Vt, {
				open: S.value,
				api: t.api,
				mode: te.value,
				team: T.value,
				visible: c.value,
				onClose: r[2] ||= (e) => S.value = !1,
				onBound: q,
				onManagerUpdated: ae,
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
			l(ko, {
				open: D.value,
				api: t.api,
				team: O.value,
				visible: c.value,
				onClose: r[3] ||= (e) => D.value = !1,
				onUpdated: oe,
				onConflict: se,
				onNotify: t.callbacks.notify
			}, null, 8, [
				"open",
				"api",
				"team",
				"visible",
				"onNotify"
			]),
			l(Qn, {
				open: k.value,
				api: t.api,
				team: A.value,
				visible: c.value,
				onClose: r[4] ||= (e) => k.value = !1,
				onConfirmCandidates: ie,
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
			l(uc, {
				open: j.value,
				api: t.api,
				"initial-team": N.value,
				target: ne.value,
				visible: c.value,
				"format-date-time": t.callbacks.formatDateTime,
				onClose: r[6] ||= (e) => j.value = !1,
				onSubmitted: Y,
				onOpenTask: r[7] ||= (e, n) => t.callbacks.openTask(e, n),
				onOpenTeamDetail: r[8] ||= (e) => {
					j.value = !1, R({
						view: "detail",
						team_id: e,
						section: "invitations"
					}, "push");
				},
				onTeamUpdated: oe,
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
			l(Bo, {
				open: P.value,
				api: t.api,
				team: F.value,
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
function jl(e, t) {
	let n = t.api ?? j(), r = S(Al, {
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
export { jl as mountTeams };
