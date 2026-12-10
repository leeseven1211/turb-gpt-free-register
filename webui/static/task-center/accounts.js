import { $ as e, A as t, C as n, D as r, F as i, G as a, H as o, K as s, L as c, M as l, N as u, P as d, Q as f, R as p, S as m, Z as h, _ as g, a as _, c as v, d as y, dt as b, et as x, f as S, g as C, h as w, it as T, j as E, k as D, l as O, lt as k, m as A, mt as j, n as M, nt as N, o as P, pt as F, rt as I, s as L, t as R, tt as z, v as B, x as V } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { r as H } from "./teams-BNl7iKm1.js";
import { n as U, r as W, t as G } from "./ListFilterSummary-DYPOWdLS.js";
import { t as ee } from "./ListPagination-JnIXFJcm.js";
import { a as K, c as te, i as q, l as J, n as ne, o as re, r as ie, s as ae, t as oe } from "./queryAdapter-BgV5cgZC.js";
import { i as se, n as ce, r as le, t as ue } from "./PopoverTrigger-CyZVnFyy.js";
import { n as de, t as fe } from "./ColumnResizer-a0P1Gypo.js";
import { t as pe } from "./TableState-0Tih13KL.js";
import { t as me } from "./errorLabels-BBfo7YJe.js";
import { n as he, r as ge, t as _e } from "./client-B5R_MNgP.js";
import { a as ve, n as ye } from "./taskIds-BlchWwUp.js";
import { t as be } from "./useNativeDialog-DfoB6vAx.js";
import { a as xe, i as Se, t as Ce } from "./bulkMutations-3wwPI3-H.js";
// src/features/accounts/accountToolbar.ts
var we = Object.freeze([
	"状态检测",
	"修复与补全",
	"密码与安全",
	"同步与流转",
	"复制与导出",
	"标记与高危"
]), Te = Object.freeze(["批次创建", "全局清理"]), Ee = Object.freeze([
	Object.freeze({
		id: "btnCheckSelectedLiveV2",
		label: "查活",
		section: "状态检测",
		scope: "batch",
		action: "checkSelectedLive",
		className: "jobs-tb-btn",
		title: "只在线验证选中账号现有 Token，不发送邮箱验证码或刷新 AT",
		selection: !0,
		feature: "live_check"
	}),
	Object.freeze({
		id: "btnCheckSelectedPlansV2",
		label: "查套餐",
		section: "状态检测",
		scope: "batch",
		action: "checkSelectedPlans",
		className: "jobs-tb-btn",
		title: "查询选中账号当前套餐，并检查 free 账号可用的 Plus 免费试用或折扣优惠",
		selection: !0,
		feature: "plan_check"
	}),
	Object.freeze({
		id: "btnCheckSelectedDeactivationMailV2",
		label: "封号邮件",
		section: "状态检测",
		scope: "batch",
		action: "checkSelectedDeactivationMail",
		className: "jobs-tb-btn",
		title: "扫描选中账号关联邮箱中的 OpenAI 封号通知，不刷新 AT",
		selection: !0,
		feature: "deactivation_mail"
	}),
	Object.freeze({
		id: "btnRefreshSelectedTokenV2",
		label: "刷新AT",
		section: "修复与补全",
		scope: "batch",
		action: "refreshSelectedToken",
		className: "jobs-tb-btn",
		title: "按已保存的刷新驱动为选中账号获取最新 AT",
		selection: !0,
		feature: "token_refresh"
	}),
	Object.freeze({
		id: "btnCompleteSelectedAccountsV2",
		label: "补全账号",
		section: "修复与补全",
		scope: "batch",
		action: "completeSelectedAccounts",
		className: "jobs-tb-btn",
		title: "按配置补全选中账号的密码、套餐、2FA 和 Codex，刷新 AT 是否包含由配置决定",
		selection: !0
	}),
	Object.freeze({
		id: "btnRetrySelectedRegistrationV2",
		label: "重跑注册",
		section: "修复与补全",
		scope: "batch",
		action: "retryAccountRegistration",
		className: "jobs-tb-btn",
		title: "找到选中账号的原注册任务，按当前进度继续注册或补跑缺失步骤",
		selection: !0
	}),
	Object.freeze({
		id: "btnRetrySelectedCodexV2",
		label: "补Codex",
		section: "修复与补全",
		scope: "batch",
		action: "retrySelectedCodex",
		className: "jobs-tb-btn",
		title: "给选中的账号批量补跑 Codex 授权",
		selection: !0,
		feature: "codex_retry"
	}),
	Object.freeze({
		id: "btnAddPasswordSelectedAccountsV2",
		label: "补密码",
		section: "密码与安全",
		scope: "batch",
		action: "addPasswordSelectedAccounts",
		className: "jobs-tb-btn",
		title: "只给选中账号补充登录密码",
		selection: !0,
		feature: "password_setup"
	}),
	Object.freeze({
		id: "btnChangePasswordSelectedAccountsV2",
		label: "修改密码",
		section: "密码与安全",
		scope: "batch",
		action: "changePasswordSelectedAccounts",
		className: "jobs-tb-btn",
		title: "强制通过忘记密码流程修改选中账号密码",
		selection: !0,
		feature: "password_setup"
	}),
	Object.freeze({
		id: "btnResetPasswordSelectedAccountsV2",
		label: "重置密码",
		section: "密码与安全",
		scope: "batch",
		action: "resetPasswordSelectedAccounts",
		className: "jobs-tb-btn",
		title: "登录后按 OpenAI 强制改密流程重置选中账号密码",
		selection: !0,
		feature: "password_setup"
	}),
	Object.freeze({
		id: "btnAddTwofaSelectedAccountsV2",
		label: "补2FA",
		section: "密码与安全",
		scope: "batch",
		action: "addTwofaSelectedAccounts",
		className: "jobs-tb-btn",
		title: "只给选中账号补充 Authenticator 2FA",
		selection: !0
	}),
	Object.freeze({
		id: "btnChangeTwofaSelectedAccountsV2",
		label: "改2FA",
		section: "密码与安全",
		scope: "batch",
		action: "changeTwofaSelectedAccounts",
		className: "jobs-tb-btn",
		title: "先关闭选中账号旧 Authenticator，再启用并确认新的 2FA",
		selection: !0,
		feature: "twofa_change"
	}),
	Object.freeze({
		id: "btnEmailChangeSelectedV2",
		label: "换绑邮箱",
		section: "密码与安全",
		scope: "batch",
		action: "openBulkEmailChangeForSelectedAccounts",
		className: "jobs-tb-btn",
		title: "为选中账号批量领取新邮箱并执行协议换绑",
		selection: !0
	}),
	Object.freeze({
		id: "btnReimportSelectedC2aV2",
		label: "同步C2A",
		section: "同步与流转",
		scope: "batch",
		action: "reimportSelectedC2a",
		className: "jobs-tb-btn",
		title: "批量同步选中账号的本地当前 AT 到 C2A，唯一同邮箱时覆盖，未找到时新建账号",
		selection: !0,
		feature: "c2a_sync"
	}),
	Object.freeze({
		id: "btnUploadSelectedCodexSub2V2",
		label: "传sub2",
		section: "同步与流转",
		scope: "batch",
		action: "uploadSelectedCodexSub2",
		className: "jobs-tb-btn",
		title: "把选中账号已通过的 Codex OAuth 凭证上传到 sub2api",
		selection: !0,
		feature: "sub2_upload"
	}),
	Object.freeze({
		id: "btnDownloadSelectedCpaV2",
		label: "导CPA",
		section: "同步与流转",
		scope: "batch",
		action: "downloadSelectedCpa",
		className: "jobs-tb-btn",
		title: "从 CPA auth-files 下载选中账号的 Codex JSON，并打包为 ZIP",
		selection: !0,
		feature: "cpa_download"
	}),
	Object.freeze({
		id: "btnJoinTeamSelectedV2",
		label: "加入Team",
		section: "同步与流转",
		scope: "batch",
		action: "joinSelectedAccountsToTeam",
		className: "jobs-tb-btn",
		title: "将选中的账号批量加入指定 Team 工作区（进入预览与席位确认）",
		selection: !0
	}),
	Object.freeze({
		id: "btnAddSelectedAccountsToSales",
		label: "加入贩卖区",
		section: "同步与流转",
		scope: "batch",
		action: "addSelectedAccountsToSales",
		className: "jobs-tb-btn",
		title: "把选中的账号加入贩卖区待售列表，不改变账号当前归档状态",
		selection: !0
	}),
	Object.freeze({
		id: "btnBulkFromSelectedAccounts",
		label: "已选建批",
		section: "同步与流转",
		scope: "batch",
		action: "bulk-from-selected-accounts",
		className: "jobs-tb-btn",
		title: "按当前已选账号创建批次，使用跨页选择结果",
		selection: !1
	}),
	Object.freeze({
		id: "btnCopySelectedEmailsV2",
		label: "复制邮箱",
		section: "复制与导出",
		scope: "batch",
		action: "copySelectedAccountEmails",
		className: "jobs-tb-btn",
		title: "复制选中账号的邮箱，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedPasswordsV2",
		label: "复制密码",
		section: "复制与导出",
		scope: "batch",
		action: "copySelectedAccountPasswords",
		className: "jobs-tb-btn",
		title: "复制选中账号中本地已保存的账号密码，格式为 邮箱----密码",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedTotpsV2",
		label: "复制密钥",
		section: "复制与导出",
		scope: "batch",
		action: "copySelectedAccountTotpSecrets",
		className: "jobs-tb-btn",
		title: "复制选中账号的 2FA 密钥（Authenticator 密钥），不是 6 位验证码，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedTokensV2",
		label: "复制AT",
		section: "复制与导出",
		scope: "batch",
		action: "copySelectedAccountTokens",
		className: "jobs-tb-btn",
		title: "复制选中账号的 AT，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedLinesV2",
		label: "复制整行",
		section: "复制与导出",
		scope: "batch",
		action: "copySelectedAccountLines",
		className: "jobs-tb-btn",
		title: "复制选中账号的账号、密码和 2FA，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnDownloadSelectedTxtV2",
		label: "下载TXT",
		section: "复制与导出",
		scope: "batch",
		action: "downloadSelectedAccountTxt",
		className: "jobs-tb-btn",
		title: "把选中账号的完整整行保存为 TXT 文件，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnDownloadSelectedSessionsV2",
		label: "下载会话",
		section: "复制与导出",
		scope: "batch",
		action: "downloadSelectedAccountSessions",
		className: "jobs-tb-btn",
		title: "把选中账号已保存的 Session 按每个账号一个 JSON 打包为 ZIP，缺失账号列入结果清单",
		selection: !0
	}),
	Object.freeze({
		id: "btnArchiveSelectedAccountsV2",
		label: "归档选中",
		section: "标记与高危",
		scope: "batch",
		action: "archiveSelectedAccounts",
		className: "jobs-tb-btn",
		title: "给选中的账号加上归档标记",
		selection: !0
	}),
	Object.freeze({
		id: "btnMarkSelectedEmailInvalidV2",
		label: "标记失效",
		section: "标记与高危",
		scope: "batch",
		action: "setAccountsEmailInvalid:1",
		className: "jobs-tb-btn",
		title: "为选中账号标记邮箱失效，不修改 OpenAI 账号状态",
		selection: !0
	}),
	Object.freeze({
		id: "btnClearSelectedEmailInvalidV2",
		label: "解除失效",
		section: "标记与高危",
		scope: "batch",
		action: "setAccountsEmailInvalid:0",
		className: "jobs-tb-btn",
		title: "仅清除选中账号的本地邮箱失效标记，邮箱可用性仍需确认",
		selection: !0
	}),
	Object.freeze({
		id: "btnStopSelectedCodexV2",
		label: "停Codex",
		section: "标记与高危",
		scope: "batch",
		action: "stopSelectedCodex",
		className: "jobs-tb-btn jobs-tb-btn--danger",
		title: "停止选中账号中正在补跑的 Codex 授权",
		selection: !0
	}),
	Object.freeze({
		id: "btnDeleteSelectedAccountsV2",
		label: "删除选中",
		section: "标记与高危",
		scope: "batch",
		action: "deleteSelectedAccounts",
		className: "jobs-tb-btn jobs-tb-btn--danger",
		title: "删除选中的本地账号和 Token 记录",
		selection: !0
	}),
	Object.freeze({
		id: "btnBulkFromAccountFilters",
		label: "筛选建批",
		section: "批次创建",
		scope: "global",
		action: "bulk-from-account-filters",
		className: "jobs-tb-btn",
		title: "按当前账号筛选条件创建批次，不改变当前列表筛选",
		selection: !1
	}),
	Object.freeze({
		id: "btnDeleteDeactivatedAccounts",
		label: "清理已废",
		section: "全局清理",
		scope: "global",
		action: "deleteDeactivatedAccounts",
		className: "jobs-tb-btn jobs-tb-btn--danger",
		title: "清理确认范围内的全部已废账号，不受勾选、搜索或分页限制",
		selection: !1
	})
]), De = {
	id: "btnRestoreSelectedAccountsV2",
	label: "解除选中归档",
	section: "标记与高危",
	scope: "batch",
	action: "restoreSelectedAccounts",
	className: "jobs-tb-btn",
	title: "解除选中账号的归档标记",
	selection: !0
}, Oe = Ee.flatMap((e) => e.action === "archiveSelectedAccounts" ? [e, De] : [e]);
function ke(e = !1) {
	return e ? Oe : Ee;
}
// src/features/accounts/useAccountQuickActions.ts
var Ae = Object.freeze([
	"btnCopySelectedTokensV2",
	"btnRefreshSelectedTokenV2",
	"btnCopySelectedLinesV2",
	"btnRetrySelectedCodexV2",
	"btnArchiveSelectedAccountsV2"
]), je = {
	class: "accounts-command-deck",
	id: "accountsCommandDeck"
}, Me = {
	class: "list-selection-hint",
	id: "accountsSelectedHintV2"
}, Ne = { class: "toolbar-overflow-menu" }, Pe = { class: "toolbar-overflow-section-title" }, Fe = ["id", "onClick"], Ie = {
	class: "acc-v2-btn-group account-quick-actions",
	id: "accountsQuickActionsV2",
	role: "group",
	"aria-label": "常用账号操作",
	title: "固定显示五项常用账号操作"
}, Le = ["data-account-shortcut", "onClick"], Re = { class: "toolbar-overflow-menu toolbar-overflow-menu--tools" }, ze = { class: "toolbar-overflow-section-title" }, Be = ["id", "onClick"], Ve = /* @__PURE__ */ n({
	__name: "AccountsToolbar",
	props: {
		state: {},
		capabilities: {},
		getContext: { type: Function },
		invoke: { type: Function },
		notify: { type: Function },
		onClearSelection: { type: Function }
	},
	setup(e, { expose: t }) {
		let n = e, r = z(), a = z(), o = z(), s = z(), u = z(), d = A(() => we.map((e) => ({
			title: e,
			items: ke(n.state.mixedArchive).filter((t) => t.scope === "batch" && t.section === e)
		}))), f = A(() => Te.map((e) => ({
			title: e,
			items: Ee.filter((t) => t.scope === "global" && t.section === e)
		}))), p = new Map(Ee.map((e) => [e.id, e])), m = T(/* @__PURE__ */ new Set()), h = Ae.map((e) => p.get(e)), _ = (e) => e.feature ? n.capabilities[e.feature] : void 0, x = (e) => _(e)?.enabled === !1, S = (e) => e.selection && n.state.selectedCount === 0 || m.value.has(e.action) || !!n.state.pending?.[e.action], C = (e) => n.state.labels?.[e.action] || (e.id === "btnArchiveSelectedAccountsV2" && n.state.archived ? "恢复选中" : e.label), O = (e) => e.id === "btnArchiveSelectedAccountsV2" && n.state.archived ? "解除选中账号的归档标记" : e.title;
		function M(e) {
			let t = _(e), n = t?.enabled === !1;
			return {
				class: [e.className, { "feature-unavailable": n }],
				disabled: S(e),
				title: n ? `不可用：${t.reason || "缺少必要配置"}` : O(e),
				"data-feature": t ? e.feature : void 0,
				"data-feature-base-title": t ? O(e) : void 0,
				"aria-disabled": t ? n : void 0
			};
		}
		function N(e, t) {
			let n = e === "more" ? a.value : s.value, r = e === "more" ? o.value : u.value;
			n?.open && (t.preventDefault(), t.stopPropagation(), n.open = !1, r?.focus({ preventScroll: !0 }));
		}
		function P(e) {
			let t = r.value?.closest(".ac-toolbar"), n = t?.ownerDocument.defaultView;
			if (!n || !t) return;
			let i = t.getBoundingClientRect().bottom, o = `${Math.max(0, n.innerHeight - i - 12)}px`;
			for (let t of e ? [e] : [a.value, s.value]) t?.open && t.style.setProperty("--ac-batch-menu-height", o);
		}
		function F(e) {
			e === "more" && a.value?.open && s.value?.open && (s.value.open = !1), e === "tools" && s.value?.open && a.value?.open && (a.value.open = !1), P(e === "more" ? a.value : s.value);
		}
		function I(e) {
			let t = e.target;
			a.value?.open && !a.value.contains(t) && (a.value.open = !1), s.value?.open && !s.value.contains(t) && (s.value.open = !1);
		}
		let L = () => P();
		async function R(e, t) {
			let r = t.currentTarget;
			if (!(S(e) || x(e) || r.disabled || r.getAttribute("aria-disabled") === "true")) {
				m.value = /* @__PURE__ */ new Set([...m.value, e.action]);
				try {
					await n.invoke(e.action, n.getContext(), r);
				} catch (e) {
					n.notify?.(e instanceof Error ? e.message : "账号操作失败，请稍后重试。");
				} finally {
					let t = new Set(m.value);
					t.delete(e.action), m.value = t;
				}
			}
		}
		let V;
		return l(() => {
			V = r.value?.ownerDocument;
			let e = V?.defaultView;
			e?.addEventListener("resize", L), e?.addEventListener("scroll", L, { passive: !0 }), V?.addEventListener("click", I);
		}), E(() => {
			let e = V?.defaultView;
			e?.removeEventListener("resize", L), e?.removeEventListener("scroll", L), V?.removeEventListener("click", I);
		}), t({ refreshQuickActions: () => {} }), (t, n) => (i(), B("div", je, [w("div", {
			ref_key: "toolbar",
			ref: r,
			class: b(["jobs-toolbar-v2 list-action-toolbar", { "has-selection": e.state.selectedCount > 0 }]),
			id: "accountsToolbarV2"
		}, [
			w("span", Me, j(e.state.selectedCount ? `已选 ${e.state.selectedCount} 个` : "选择账号后批量操作"), 1),
			e.state.selectedCount > 0 && e.onClearSelection ? (i(), B("button", {
				key: 0,
				type: "button",
				class: "ac-link ac-clear-selection",
				onClick: n[0] ||= (...t) => e.onClearSelection && e.onClearSelection(...t)
			}, "清空")) : g("", !0),
			w("details", {
				ref_key: "more",
				ref: a,
				class: "toolbar-overflow",
				id: "accountsMoreActionsV2",
				onToggle: n[1] ||= (e) => F("more"),
				onKeydown: n[2] ||= v((e) => N("more", e), ["esc"])
			}, [w("summary", {
				ref_key: "summary",
				ref: o
			}, "批量操作", 512), w("div", Ne, [(i(!0), B(y, null, c(d.value, (e) => (i(), B("div", {
				key: e.title,
				class: b(["toolbar-overflow-section toolbar-overflow-section--wide", { "toolbar-overflow-section--danger": e.title === "标记与高危" }])
			}, [w("span", Pe, j(e.title), 1), (i(!0), B(y, null, c(e.items, (e) => (i(), B("button", D({
				key: e.id,
				id: e.id,
				type: "button"
			}, { ref_for: !0 }, M(e), { onClick: (t) => R(e, t) }), j(C(e)), 17, Fe))), 128))], 2))), 128))])], 544),
			w("div", Ie, [(i(!0), B(y, null, c(k(h), (e) => (i(), B("button", D({
				key: e.id,
				"data-account-shortcut": e.id,
				type: "button"
			}, { ref_for: !0 }, M(e), { onClick: (t) => R(e, t) }), j(C(e)), 17, Le))), 128))]),
			w("details", {
				ref_key: "tools",
				ref: s,
				class: "toolbar-overflow toolbar-overflow--tools",
				id: "accountsGlobalToolsV2",
				onToggle: n[3] ||= (e) => F("tools"),
				onKeydown: n[4] ||= v((e) => N("tools", e), ["esc"])
			}, [w("summary", {
				ref_key: "toolsSummary",
				ref: u
			}, "更多工具", 512), w("div", Re, [(i(!0), B(y, null, c(f.value, (e) => (i(), B("div", {
				key: e.title,
				class: b(["toolbar-overflow-section", { "toolbar-overflow-section--danger": e.title === "全局清理" }])
			}, [w("span", ze, j(e.title), 1), (i(!0), B(y, null, c(e.items, (e) => (i(), B("button", D({
				key: e.id,
				id: e.id,
				type: "button"
			}, { ref_for: !0 }, M(e), { onClick: (t) => R(e, t) }), j(C(e)), 17, Be))), 128))], 2))), 128))])], 544)
		], 2)]));
	}
}), He = { class: "ac-filter-fields" }, Ue = {
	key: 0,
	class: "ac-filter-field"
}, We = ["value"], Ge = ["aria-label"], Ke = { class: "list-filter-options" }, qe = { class: "ac-sr-only" }, Je = {
	key: 0,
	class: "list-filter-option"
}, Ye = ["checked"], Xe = {
	key: 0,
	class: "ac-filter-group-title"
}, Ze = [
	"value",
	"checked",
	"onChange"
], Qe = { key: 0 }, $e = {
	key: 1,
	class: "ac-filter-empty"
}, et = [
	"type",
	"inputmode",
	"value",
	"placeholder",
	"onInput"
], tt = { class: "list-filter-actions" }, nt = ["disabled"], rt = /* @__PURE__ */ n({
	__name: "AccountFilters",
	props: {
		query: {},
		facets: {},
		label: { type: Function },
		open: { type: Boolean },
		column: {}
	},
	emits: [
		"update:open",
		"change",
		"clear"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, l = z("id"), u = z(""), d = A(() => n.column || q.find((e) => e.key === l.value) || q[0]);
		o(() => d.value.key, () => {
			u.value = "";
		});
		let f = A(() => n.column ? K(n.query, n.column) : q.some((e) => K(n.query, e))), p = A(() => ae(n.query, n.label, n.facets).find((e) => e.key === d.value.key)?.label || ""), m = A(() => re(n.query, n.facets, d.value, n.label)), h = A(() => m.value.reduce((e, t) => e + t.options.length, 0)), b = A(() => {
			let e = u.value.trim().toLowerCase();
			return e ? m.value.map((t) => ({
				...t,
				options: t.options.filter((t) => `${t.label || ""} ${t.value}`.toLowerCase().includes(e))
			})).filter((e) => e.options.length > 0) : m.value;
		}), x = A(() => te(n.query, d.value.key)), S = A(() => d.value.kind === "date-range" ? ["date_from", "date_to"] : [d.value.key]);
		function T(e, t) {
			let n = new Set(x.value);
			t ? n.add(e) : n.delete(e), r("change", d.value.key, [...n]);
		}
		function E() {
			r("clear", d.value.key), r("update:open", !1);
		}
		return (t, n) => (i(), C(W, {
			label: e.column?.label || "账号",
			"trigger-label": e.column ? void 0 : "筛选",
			active: f.value,
			summary: p.value,
			open: e.open,
			"onUpdate:open": n[5] ||= (e) => r("update:open", e)
		}, {
			default: a(() => [w("div", He, [
				e.column ? g("", !0) : (i(), B("label", Ue, [n[6] ||= V("筛选列", -1), s(w("select", {
					"onUpdate:modelValue": n[0] ||= (e) => l.value = e,
					"aria-label": "选择账号筛选列"
				}, [(i(!0), B(y, null, c(k(q), (e) => (i(), B("option", {
					key: e.key,
					value: e.key
				}, j(e.label), 9, We))), 128))], 512), [[_, l.value]])])),
				d.value.kind === "enum" ? (i(), B(y, { key: 1 }, [h.value > 8 ? s((i(), B("input", {
					key: 0,
					"onUpdate:modelValue": n[1] ||= (e) => u.value = e,
					type: "search",
					class: "list-filter-search",
					"aria-label": `搜索${d.value.label}选项`,
					placeholder: "筛选选项...",
					autocomplete: "off"
				}, null, 8, Ge)), [[P, u.value]]) : g("", !0), w("fieldset", Ke, [
					w("legend", qe, j(d.value.label) + "，可多选", 1),
					u.value.trim() ? g("", !0) : (i(), B("label", Je, [w("input", {
						type: "checkbox",
						checked: !x.value.length,
						onChange: n[2] ||= (e) => r("change", d.value.key, [])
					}, null, 40, Ye), n[7] ||= w("span", null, "全部", -1)])),
					(i(!0), B(y, null, c(b.value, (e) => (i(), B("div", {
						key: e.key,
						class: "ac-filter-group"
					}, [e.label ? (i(), B("p", Xe, j(e.label), 1)) : g("", !0), (i(!0), B(y, null, c(e.options, (e) => (i(), B("label", {
						class: "list-filter-option",
						key: e.value
					}, [
						w("input", {
							type: "checkbox",
							value: e.value,
							checked: x.value.includes(e.value),
							onChange: (t) => T(e.value, t.target.checked)
						}, null, 40, Ze),
						w("span", null, j(e.label), 1),
						e.count !== null && e.count !== void 0 ? (i(), B("small", Qe, j(e.count), 1)) : g("", !0)
					]))), 128))]))), 128)),
					b.value.length ? g("", !0) : (i(), B("p", $e, "没有匹配的选项"))
				])], 64)) : (i(!0), B(y, { key: 2 }, c(S.value, (t, a) => (i(), B("label", {
					key: t,
					class: "ac-filter-field"
				}, [V(j(d.value.kind === "date-range" ? a ? "截止日期" : "开始日期" : d.value.label), 1), w("input", {
					type: d.value.kind === "date-range" ? "date" : "text",
					inputmode: d.value.key === "id" ? "numeric" : void 0,
					value: k(J)(e.query, t),
					placeholder: d.value.placeholder,
					autocomplete: "off",
					onInput: (e) => r("change", t, e.target.value),
					onKeydown: n[3] ||= v(O((e) => r("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, et)]))), 128)),
				w("div", tt, [w("button", {
					type: "button",
					disabled: !f.value,
					onClick: E
				}, "清除此列", 8, nt), w("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[4] ||= (e) => r("update:open", !1)
				}, "完成")])
			])]),
			_: 1
		}, 8, [
			"label",
			"trigger-label",
			"active",
			"summary",
			"open"
		]));
	}
}), it = ["disabled"], at = Symbol("copyAccountEmail"), ot = /*#__PURE__*/ R(/* @__PURE__ */ n({
	__name: "AccountEmailCopyButton",
	props: {
		email: {},
		disabled: { type: Boolean }
	},
	setup(e) {
		let t = r(at, void 0);
		return (n, r) => e.email?.trim() ? (i(), B("button", {
			key: 0,
			type: "button",
			class: "account-email-copy",
			disabled: e.disabled || !k(t),
			"aria-label": "复制邮箱",
			title: "复制邮箱",
			onClick: r[0] ||= O((n) => k(t)?.(e.email.trim()), ["stop"])
		}, [...r[1] ||= [w("svg", {
			width: "15",
			height: "15",
			viewBox: "0 0 24 24",
			fill: "none",
			stroke: "currentColor",
			"stroke-width": "1.8",
			"stroke-linecap": "round",
			"stroke-linejoin": "round",
			"aria-hidden": "true",
			focusable: "false"
		}, [w("rect", {
			x: "8",
			y: "8",
			width: "12",
			height: "13",
			rx: "2"
		}), w("path", { d: "M15 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3" })], -1)]], 8, it)) : g("", !0);
	}
}), [["__scopeId", "data-v-7218830a"]]), st = { class: "ac-password-cell" }, ct = { class: "account-cell-lines" }, lt = { class: "account-cell-line" }, ut = [
	"data-account-id",
	"title",
	"disabled"
], dt = {
	key: 1,
	class: "acc-v2-muted"
}, ft = {
	key: 0,
	class: "account-cell-line account-cell-line--sub"
}, pt = { class: "account-cell-line account-cell-line--sub" }, mt = ["title"], ht = /* @__PURE__ */ n({
	__name: "AccountPasswordCell",
	props: {
		row: {},
		remote: {},
		disabled: { type: Boolean }
	},
	setup(e) {
		let t = e, n = A(() => String(t.row.email_source || "").trim().toLowerCase() === "manual_import"), r = A(() => n.value ? "手动导入资料已保存；点击复制账号密码。本地材料不代表远端已验证。" : "本地已保存；点击复制账号密码。本地保存不代表远端已接受。"), a = A(() => `最近远端密码结果：${t.remote.label}；最近一次有记录的认证结果，不代表当前密码或登录态仍有效。`);
		return (t, o) => (i(), B("div", st, [w("div", ct, [
			w("div", lt, [e.row.has_account_password ? (i(), B("button", {
				key: 0,
				type: "button",
				class: "acc-v2-token-copy",
				"data-account-copy-secret": "account_password",
				"data-account-id": e.row.id,
				title: r.value,
				disabled: e.disabled
			}, "复制", 8, ut)) : (i(), B("span", dt, j(n.value ? "已导入密码" : "本地未保存"), 1))]),
			n.value && e.row.has_account_password ? (i(), B("div", ft, "已导入密码")) : g("", !0),
			w("div", pt, [w("span", { title: a.value }, j(e.remote.cellLabel), 9, mt)])
		])]));
	}
}), gt = [
	{
		key: "selection",
		label: "选择",
		className: "col-check"
	},
	{
		key: "id",
		label: "ID",
		className: "col-id",
		filter: "id"
	},
	{
		key: "email",
		label: "邮箱 / 姓名",
		className: "col-email",
		filter: "email"
	},
	{
		key: "source",
		label: "来源",
		className: "col-source",
		filter: "source"
	},
	{
		key: "registration_driver",
		label: "注册驱动",
		className: "col-registration-driver",
		filter: "registration_driver"
	},
	{
		key: "token",
		label: "Token",
		className: "col-token",
		filter: "token",
		cell: "token"
	},
	{
		key: "account_status",
		label: "账号状态",
		className: "col-account-status",
		filter: "account_status",
		cell: "account_status"
	},
	{
		key: "password",
		label: "账号密码",
		className: "col-small col-password",
		filter: "password",
		cell: "password"
	},
	{
		key: "plan",
		label: "套餐",
		className: "col-plan",
		filter: "plan",
		cell: "plan"
	},
	{
		key: "quota",
		label: "额度",
		className: "col-quota",
		filter: "quota",
		cell: "quota"
	},
	{
		key: "promotion",
		label: "套餐优惠",
		className: "col-trial",
		filter: "promotion",
		cell: "promotion"
	},
	{
		key: "totp",
		label: "2FA",
		className: "col-small col-2fa",
		filter: "totp",
		cell: "totp"
	},
	{
		key: "risk",
		label: "封号邮件",
		className: "col-risk-mail",
		filter: "risk",
		cell: "risk"
	},
	{
		key: "codex",
		label: "Codex",
		className: "col-status",
		filter: "codex",
		cell: "codex"
	},
	{
		key: "time",
		label: "创建 / 更新",
		className: "col-time",
		filter: "date",
		cell: "time"
	},
	{
		key: "actions",
		label: "操作",
		className: "col-actions"
	}
], _t = [
	36,
	72,
	160,
	80,
	104,
	84,
	88,
	72,
	88,
	88,
	192,
	72,
	88,
	72,
	96,
	108
], vt = _t.map((e) => e / _t.reduce((e, t) => e + t, 0) * 1500);
function yt(e) {
	let t = (e, t = "") => `<div class="account-cell-lines"><div class="account-cell-line">${e}</div>${t ? `<div class="account-cell-line account-cell-line--sub">${t}</div>` : ""}</div>`, n = (e) => Array.from(e).length <= 10 ? e : me();
	function r(t) {
		let r = document.createElement("template");
		r.innerHTML = e.cells.account_status(t);
		let i = [
			"account_status",
			"codex_status",
			"codex_credential_state"
		].some((e) => String(t[e] || "").toLowerCase() === "deactivated");
		if (i || t.live_check_status === "failed") {
			let e = r.content.querySelector(".account-cell-line--sub");
			if (e) {
				let r = e.title || String(i ? t.account_status_reason || e.textContent || "" : t.live_check_error || e.textContent || "");
				e.title = r, e.textContent = n(r);
			}
			let a = r.content.querySelector(".account-cell-line > .is-fail");
			a && Array.from(a.textContent || "").length > 10 && (a.title = [a.title, a.textContent].filter(Boolean).join("；"), a.textContent = "Token 异常");
		}
		return r.innerHTML;
	}
	function i(t) {
		let n = document.createElement("template");
		n.innerHTML = e.menu(t);
		for (let e of n.content.querySelectorAll("[onclick]")) {
			let n = e.getAttribute("onclick") || "";
			if (/^checkSelectedLive\(\[Number\('/.test(n)) e.dataset.accountLiveCheck = String(t.id);
			else if (/^refreshSelectedToken\(\[Number\('/.test(n)) e.dataset.accountRefreshToken = String(t.id), e.dataset.accountTokenRefresh = String(t.id);
			else throw Error("账号动作仍含未迁移的内联处理器");
			e.removeAttribute("onclick");
		}
		return n.innerHTML;
	}
	return {
		cell(i, a) {
			if (i === "plan") return t(e.plan(a));
			if (i === "account_status") return e.healthDisplay && e.statusLines ? e.statusLines(e.healthDisplay(a), "acc-v2-account-status") : r(a);
			if (i === "codex") {
				if (e.codexDisplay && e.statusLines) return e.statusLines(e.codexDisplay(a), "acc-v2-codex");
				let r = String(a.codex_error || ([
					"queued",
					"running",
					"cancelling"
				].includes(String(a.codex_execution_status)) ? "授权处理中" : ""));
				return t(e.codex(a), r ? `<span title="${e.escape(r)}">${e.escape(n(r))}</span>` : "");
			}
			if (i === "risk") {
				let t = document.createElement("template");
				return t.innerHTML = e.cells.risk(a), t.content.querySelectorAll("[data-deactivation-mail-check]").forEach((e) => {
					e.dataset.accountDeactivationMail = e.dataset.deactivationMailCheck;
				}), t.innerHTML;
			}
			return e.cells[i](a);
		},
		passwordAuthDisplay: e.passwordAuthDisplay,
		menu: i,
		emailInvalidBadge: e.emailInvalidBadge,
		registrationDriverLabel: e.registrationDriverLabel,
		facetLabel: e.facetLabel,
		mobileSummary(t) {
			return [
				t.email_source,
				e.htmlText(e.plan(t)),
				t.totp_enabled ? "2FA 已验证" : "2FA 未验证",
				(() => {
					let n = e.htmlText(e.codex(t));
					return n && n !== "-" ? `Codex ${n}` : "";
				})()
			].filter((e) => e && e !== "-").join(" · ");
		},
		rowTone(t) {
			if (e.healthDisplay) {
				let n = e.healthDisplay(t).style;
				return n === "fail" ? "bad" : ["mute", "run"].includes(n) ? "warn" : "ok";
			}
			let n = e.cells.account_status(t);
			return /status-(failed|error|invalid|rejected)/.test(n) ? "bad" : /status-(warning|pending|unknown|used)/.test(n) ? "warn" : "ok";
		}
	};
}
var bt = [
	"account-registration-retry",
	"account-registration-task",
	"account-email-change",
	"account-join-team",
	"account-totp-copy",
	"account-copy-secret",
	"account-setup",
	"account-action",
	"plan-check",
	"deactivation-mail-check",
	"account-live-check",
	"account-refresh-token",
	"account-task-history",
	"account-delete",
	"account-archive",
	"account-restore",
	"account-email-invalid",
	"codex-stop",
	"codex-reset-retrying",
	"codex-retry",
	"copy-id"
];
function xt(e) {
	if (!(e instanceof Element)) return;
	let t = e.closest("button,[data-copy-id]");
	if (!t || t.hasAttribute("disabled") || t.getAttribute("aria-disabled") === "true" || t.classList.contains("feature-unavailable")) return;
	let n = bt.find((e) => t.hasAttribute(`data-${e}`));
	if (!n) return;
	let r = [
		"account-registration-task",
		"account-copy-secret",
		"account-action",
		"copy-id"
	].includes(n), i = n === "account-email-invalid" ? t.dataset.invalid : n === "account-archive" ? t.dataset.archived : r ? t.getAttribute(`data-${n}`) : void 0;
	return {
		action: i == null ? n : `${n}:${i}`,
		trigger: t
	};
}
// src/features/accounts/AccountsTable.vue?vue&type=script&setup=true&lang.ts
var St = ["aria-busy"], Ct = ["data-stale"], wt = [
	"checked",
	"indeterminate",
	"disabled"
], Tt = { id: "accountsBodyV2" }, Et = ["data-account-row", "onClick"], Dt = { class: "col-check" }, Ot = [
	"data-account-id",
	"aria-label",
	"checked",
	"disabled",
	"onChange"
], kt = { class: "col-id" }, At = { class: "col-email" }, jt = { class: "account-email-line" }, Mt = ["disabled", "data-account-detail-id"], Nt = { class: "acc-v2-email" }, Pt = {
	key: 0,
	class: "pill status-used",
	title: "该账号已归档"
}, Ft = { class: "acc-v2-sub account-cell-line account-cell-line--sub account-email-meta" }, It = {
	key: 0,
	class: "account-email-name"
}, Lt = ["innerHTML"], Rt = {
	key: 1,
	class: "acc-team-membership-badges"
}, zt = {
	key: 0,
	class: "acc-team-pill acc-team-pill--conflict",
	title: "该账号在本地同时关联了多个 Team 工作区"
}, Bt = ["title"], Vt = { class: "acc-mobile-meta" }, Ht = { class: "col-source" }, Ut = { class: "col-registration-driver" }, Wt = ["data-label"], Gt = ["innerHTML"], Kt = { class: "col-actions" }, qt = { class: "account-cell-lines acc-v2-actions" }, Jt = ["disabled", "data-account-detail-id"], Yt = ["disabled"], Xt = ["onClick", "innerHTML"], Zt = /* @__PURE__ */ n({
	__name: "AccountsTable",
	props: {
		items: {},
		selected: {},
		query: {},
		facets: {},
		presentation: {},
		isRowActionPending: { type: Function },
		loading: { type: Boolean },
		error: {},
		invalidSearch: { type: Boolean },
		stale: { type: Boolean },
		visible: { type: Boolean },
		pageSelected: { type: Boolean },
		pageIndeterminate: { type: Boolean },
		openFilter: {}
	},
	emits: [
		"select",
		"selectPage",
		"action",
		"detail",
		"retry",
		"filter",
		"clearFilter",
		"update:openFilter",
		"rendered"
	],
	setup(e, { expose: t, emit: n }) {
		let r = e, s = n, { widths: u, total: f, resize: p, resizeWithKeyboard: h, resetColumns: _ } = de({
			defaults: vt,
			storageKey: "gpt_console_table_widths_accounts",
			totalStorageKey: "gpt_console_table_total_accounts",
			min: 28,
			max: 2e4,
			ratioPrecision: 8,
			totalPrecision: 4,
			onPersist() {
				try {
					localStorage.setItem("gpt_console_accounts_columns_v2", "2");
				} catch {}
			},
			onReset() {
				try {
					localStorage.removeItem("gpt_console_accounts_columns_v2");
				} catch {}
			}
		}), v = z(), x = z(null), S = gt.filter((e) => e.cell), T = S.flatMap(({ cell: e }) => e && e !== "password" ? [e] : []);
		function D(e) {
			if (!r.stale) return e;
			let t = document.createElement("template");
			return t.innerHTML = e, t.content.querySelectorAll("button,input,select,textarea").forEach((e) => e.setAttribute("disabled", "")), t.content.querySelectorAll("a,[role=\"button\"],[data-copy-id]").forEach((e) => {
				e.setAttribute("aria-disabled", "true"), e.setAttribute("tabindex", "-1");
			}), t.innerHTML;
		}
		let M = A(() => (r.stale && r.loading ? [] : r.items).map((e) => ({
			row: e,
			id: String(e.id),
			cells: Object.fromEntries(T.map((t) => [t, D(r.presentation.cell(t, e))])),
			menu: r.presentation.menu(e),
			mobile: r.presentation.mobileSummary(e),
			tone: r.presentation.rowTone(e)
		}))), N = {
			owner: "所有者",
			admin: "管理员",
			member: "成员"
		}, P = {
			unconfirmed: "待确认",
			left: "已退出"
		};
		function I(e) {
			let t = e.display_name || e.name || e.workspace_id || `#${e.team_id}`, n = [N[String(e.role || "").toLowerCase()] || "", P[String(e.membership_state || "").toLowerCase()] || ""].filter(Boolean).join("·");
			return n ? `${t} · ${n}` : t;
		}
		function L(e) {
			return `${e.display_name || e.name || e.workspace_id || `#${e.team_id}`} · 角色：${N[String(e.role || "").toLowerCase()] || e.role || "待核验"} · 状态：${{
				joined: "已加入",
				unconfirmed: "待确认",
				left: "已退出"
			}[String(e.membership_state || "").toLowerCase()] || e.membership_state || "未知"} · Team #${e.team_id}`;
		}
		let R = (e) => q.find((t) => t.key === e);
		function H(e, t) {
			if (r.stale || !r.visible) {
				e.preventDefault(), e.stopPropagation();
				return;
			}
			let n = e.target instanceof Element ? e.target : null, i = n?.closest("[data-account-detail-id]");
			if (i) {
				e.preventDefault(), e.stopPropagation(), s("detail", String(t.id), i);
				return;
			}
			let a = xt(e.target);
			a ? (e.preventDefault(), e.stopPropagation(), x.value = null, s("action", a.action, String(t.id), a.trigger)) : window.matchMedia("(max-width:860px)").matches && !n?.closest("button,a,input,label,[role=\"dialog\"]") && s("detail", String(t.id), null);
		}
		function W() {
			x.value = null;
		}
		function G(e) {
			e.target instanceof Element && e.target.closest(".ac-row-menu") || W();
		}
		return o(() => r.visible, (e) => {
			e || W();
		}), o(() => r.stale, (e) => {
			e && W();
		}), o(() => r.items, (e) => {
			x.value && !e.some((e) => String(e.id) === x.value) && W();
		}), l(() => {
			window.addEventListener("resize", W), window.addEventListener("scroll", G, !0), v.value && s("rendered", v.value);
		}), d(() => {
			v.value && s("rendered", v.value);
		}), E(() => {
			window.removeEventListener("resize", W), window.removeEventListener("scroll", G, !0);
		}), t({
			resetColumns: _,
			closeMenu: W
		}), (t, n) => (i(), B("div", {
			ref_key: "root",
			ref: v,
			class: "accounts-table-v2-wrap ac-table-scroll",
			tabindex: "0",
			"aria-label": "账号列表，可横向滚动",
			"aria-busy": e.loading,
			onScroll: W
		}, [w("table", {
			class: "accounts-table-v2 ac-table",
			style: F({ width: `${k(f)}px` }),
			"data-stale": e.stale || void 0
		}, [
			n[5] ||= w("caption", { class: "ac-sr-only" }, "账号资产，支持跨页选择", -1),
			w("colgroup", null, [(i(!0), B(y, null, c(k(u), (e, t) => (i(), B("col", {
				key: t,
				style: F({ width: `${e}px` })
			}, null, 4))), 128))]),
			w("thead", null, [w("tr", null, [(i(!0), B(y, null, c(k(gt), (t, r) => (i(), B("th", {
				key: t.key,
				scope: "col",
				class: b(t.className)
			}, [t.key === "selection" ? (i(), B("input", {
				key: 0,
				id: "accountsSelectAllV2",
				type: "checkbox",
				"aria-label": "全选当前页账号",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.stale || !e.items.length,
				onChange: n[0] ||= (e) => s("selectPage", e.target.checked)
			}, null, 40, wt)) : t.filter ? (i(), C(rt, {
				key: 1,
				column: R(t.filter),
				query: e.query,
				facets: e.facets,
				label: e.presentation.facetLabel,
				open: e.visible && e.openFilter === t.filter,
				"onUpdate:open": (e) => s("update:openFilter", e ? t.filter : null),
				onChange: n[1] ||= (e, t) => s("filter", e, t),
				onClear: n[2] ||= (e) => s("clearFilter", e)
			}, null, 8, [
				"column",
				"query",
				"facets",
				"label",
				"open",
				"onUpdate:open"
			])) : (i(), B(y, { key: 2 }, [V(j(t.label), 1)], 64)), r ? (i(), C(fe, {
				key: 3,
				label: t.label,
				onStart: (e) => k(p)(r, e),
				onNudge: (e) => k(h)(r, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : g("", !0)], 2))), 128))])]),
			w("tbody", Tt, [(i(!0), B(y, null, c(M.value, (t) => (i(), B("tr", {
				key: t.id,
				"data-account-row": t.id,
				class: b({ "ac-row-selected": e.selected.has(t.id) }),
				onClick: (e) => H(e, t.row)
			}, [
				w("td", Dt, [w("input", {
					type: "checkbox",
					class: "account-row-check",
					"data-account-id": t.id,
					"aria-label": `选择账号 ${t.row.email || t.id}`,
					checked: e.selected.has(t.id),
					disabled: e.stale,
					onChange: (e) => s("select", t.id, e.target.checked)
				}, null, 40, Ot)]),
				w("td", kt, [m(U, { text: `#${t.id}` }, null, 8, ["text"])]),
				w("td", At, [
					w("div", jt, [
						w("button", {
							type: "button",
							class: "acc-v2-email-link",
							disabled: e.stale,
							"data-account-detail-id": t.id,
							title: "查看账号详情"
						}, [w("span", {
							class: b(["acc-mobile-dot", `is-${t.tone}`]),
							"aria-hidden": "true"
						}, null, 2), w("span", Nt, j(t.row.email), 1)], 8, Mt),
						m(ot, {
							email: t.row.email,
							disabled: e.stale || !e.visible
						}, null, 8, ["email", "disabled"]),
						t.row.archived ? (i(), B("span", Pt, "归档")) : g("", !0)
					]),
					w("div", Ft, [
						t.row.team_memberships?.length ? g("", !0) : (i(), B("span", It, j(t.row.user_name || "-"), 1)),
						w("span", { innerHTML: e.presentation.emailInvalidBadge(t.row) }, null, 8, Lt),
						t.row.team_memberships?.length ? (i(), B("span", Rt, [t.row.team_memberships.length > 1 ? (i(), B("span", zt, "归属冲突")) : g("", !0), (i(!0), B(y, null, c(t.row.team_memberships, (e) => (i(), B("span", {
							key: String(e.team_id),
							class: "acc-team-pill",
							title: L(e)
						}, j(I(e)), 9, Bt))), 128))])) : g("", !0)
					]),
					w("div", Vt, j(t.mobile), 1)
				]),
				w("td", Ht, [m(U, { text: t.row.email_source === "manual_import" ? e.presentation.facetLabel("source", "manual_import") : t.row.email_source || "-" }, null, 8, ["text"])]),
				w("td", Ut, [m(U, { text: e.presentation.registrationDriverLabel(t.row.registration_driver) }, null, 8, ["text"])]),
				(i(!0), B(y, null, c(k(S), (n) => (i(), B("td", {
					key: n.key,
					class: b(n.className),
					"data-label": n.label
				}, [n.cell === "password" ? (i(), C(ht, {
					key: 0,
					row: t.row,
					remote: e.presentation.passwordAuthDisplay(t.row),
					disabled: e.stale || !e.visible || e.isRowActionPending?.("account-copy-secret:account_password", t.id) === !0
				}, null, 8, [
					"row",
					"remote",
					"disabled"
				])) : n.cell ? (i(), B("div", {
					key: 1,
					class: "ac-legacy-cell",
					innerHTML: t.cells[n.cell]
				}, null, 8, Gt)) : g("", !0)], 10, Wt))), 128)),
				w("td", Kt, [w("div", qt, [w("button", {
					type: "button",
					class: "acc-v2-detail",
					disabled: e.stale,
					"data-account-detail-id": t.id
				}, "详情", 8, Jt), m(k(se), {
					open: e.visible && !e.stale && x.value === t.id,
					modal: !1,
					"onUpdate:open": (e) => x.value = e ? t.id : null
				}, {
					default: a(() => [m(k(ue), { "as-child": "" }, {
						default: a(() => [w("button", {
							type: "button",
							class: "acc-v2-more-btn",
							disabled: e.stale,
							"aria-label": "更多账号操作"
						}, "更多", 8, Yt)]),
						_: 1
					}), m(k(ce), null, {
						default: a(() => [m(k(le), {
							class: "ac-row-menu accounts-table-v2",
							"data-account-menu": t.id,
							side: "bottom",
							align: "end",
							"side-offset": 4,
							"collision-padding": 8,
							onOpenAutoFocus: n[3] ||= O(() => {}, ["prevent"])
						}, {
							default: a(() => [w("div", {
								class: "acc-v2-more-menu ac-menu-content",
								onClick: (e) => H(e, t.row),
								innerHTML: t.menu
							}, null, 8, Xt)]),
							_: 2
						}, 1032, ["data-account-menu"])]),
						_: 2
					}, 1024)]),
					_: 2
				}, 1032, ["open", "onUpdate:open"])])])
			], 10, Et))), 128)), M.value.length ? g("", !0) : (i(), C(pe, {
				key: 0,
				class: "ac-empty",
				colspan: 16,
				loading: e.loading,
				error: e.invalidSearch ? "" : e.error,
				"loading-title": "正在加载账号",
				"loading-text": "正在同步账号状态和授权信息",
				"error-title": "账号加载失败",
				title: e.invalidSearch ? "搜索条件有误" : "暂无匹配账号",
				text: e.invalidSearch ? "请按输入框旁的提示修改，或清空高级搜索。" : "可移除部分搜索条件，或切换活跃与归档账号视图。",
				"retry-label": "重试",
				onRetry: n[4] ||= (e) => s("retry")
			}, null, 8, [
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 12, Ct)], 40, St));
	}
}), Qt = 3e4, $t = [
	"source",
	"registration_driver",
	"token",
	"password",
	"plan",
	"quota",
	"promotion",
	"totp",
	"risk",
	"codex",
	"account_status",
	"email_status"
];
function Y(e) {
	return Array.isArray(e) ? e.map(Y) : e && typeof e == "object" ? Object.fromEntries(Object.entries(e).map(([e, t]) => [e, Y(t)])) : e;
}
function en(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(en), Object.freeze(e)), e;
}
function tn(e) {
	return en(Y(e));
}
function nn(e) {
	let t = String(e);
	if (!/^[1-9]\d*$/.test(t) || !Number.isSafeInteger(Number(t))) throw Error("账号 ID 无效");
	return t;
}
function rn() {
	throw new DOMException("读取已失效", "AbortError");
}
function an(e) {
	return Y({
		account_promotions: e.account_promotions ?? null,
		promotion_query_snapshot: e.promotion_query_snapshot ?? null,
		plan_check_country_results: e.plan_check_country_results ?? []
	});
}
function on(e) {
	return [
		"true",
		"1",
		"yes"
	].includes(String(e.deactivation_mail_detected).toLowerCase()) ? "detected" : e.deactivation_mail_scan_status === "success" ? "clear" : "pending";
}
function sn(e, n) {
	let r = T(e.normalize()), i = T([]), a = T({}), o = T([]), s = T(null), c = z(0), l = z(1), u = z(20), d = z(!1), p = z(!1), m = z(!1), h = z(""), g = z(!1), _ = z(""), v = T(/* @__PURE__ */ new Set()), y = T({}), b = z(""), S = A(() => Math.max(1, Math.ceil(c.value / u.value))), C = A(() => e.toLegacy(r.value, {
		paged: "1",
		page: l.value,
		page_size: u.value
	}).toString()), w = A(() => b.value !== C.value), E = A(() => i.value.length > 0 && i.value.every((e) => v.value.has(String(e.id)))), D = A(() => !E.value && i.value.some((e) => v.value.has(String(e.id)))), O = 0, k = 0, j = 0, M = 0, N = !1, P = !1, F, I, L, R, B, V = "", H, U, W = /* @__PURE__ */ new Map(), G = /* @__PURE__ */ new Map(), ee = () => typeof document > "u" || !document.hidden, K = () => !N && m.value && ee(), te = (e, t) => e === O && t === C.value && K();
	function q(e) {
		return [...G.values()].some((t) => t === e);
	}
	function J() {
		let e = /* @__PURE__ */ new Set([...i.value.map((e) => String(e.id)), ...G.values()]);
		for (let [t, n] of W) e.has(t) || (n.request?.controller.abort(), W.delete(t));
	}
	function ne() {
		for (let e of W.values()) e.request?.controller.abort(), e.request = void 0, ++e.version;
	}
	function re() {
		++O, ++k, F?.abort(), I?.abort(), F = I = void 0, clearTimeout(L), clearTimeout(B), L = B = void 0, d.value = p.value = !1;
	}
	function ie() {
		clearTimeout(L), L = void 0, K() && H !== r.value.q && (L = setTimeout(() => {
			ue();
		}, 5e3));
	}
	function ae(e) {
		let t = Y(e);
		for (let e of $t) {
			let n = e === "plan" ? r.value.plan : r.value.filters[e] || [];
			if (!n.length) continue;
			let i = t[e] ?? [];
			t[e] = [...i, ...n.filter((e) => !i.some((t) => t.value === e)).map((e) => ({
				value: e,
				count: 0
			}))];
		}
		return t;
	}
	function oe(e) {
		i.value = Y(e);
		for (let e of i.value) {
			let t = String(e.id), n = W.get(t);
			U && !U.mailRiskById.has(t) && U.mailRiskById.set(t, on(e)), n?.request?.controller.abort(), W.set(t, {
				revision: "",
				version: (n?.version ?? 0) + 1,
				details: an(e)
			});
		}
		J();
	}
	async function se(t) {
		if (re(), !K()) return;
		let s = O, f = new AbortController(), p = e.toLegacy(r.value).toString(), m = !t || U?.filter !== p || U.mailRiskDirty || Date.now() - U.readAt >= Qt, _;
		F = f, d.value = !0;
		try {
			for (let e = 0; e < 2; e++) {
				let t = C.value, i = Y(r.value), d = l.value, v = u.value, y = m && !_, x = await n.list(i, d, v, f.signal, { includeFacets: y });
				if (!te(s, t)) return;
				y && (_ = {
					values: x.facets,
					readAt: Date.now()
				});
				let S = Math.max(1, Math.ceil(x.total / v));
				if (d > S) {
					if (l.value = S, !e) continue;
					h.value = "列表范围已变化，请刷新后重试";
					return;
				}
				_ && (a.value = ae(_.values), U = {
					filter: p,
					readAt: _.readAt,
					mailRiskById: /* @__PURE__ */ new Map(),
					mailRiskDirty: !1
				}), oe(x.items), c.value = x.total, o.value = Y(x.search_terms), b.value = t, V = "", h.value = "", g.value = !1, H = void 0;
				return;
			}
		} catch (e) {
			if (s !== O || !K() || he(e)) return;
			h.value = e instanceof Error ? e.message : "加载账号失败", e instanceof _e && e.code === "account_search_invalid" && (H = r.value.q, g.value = !0, U = void 0, i.value = [], c.value = 0, o.value = [], a.value = {}, J());
		} finally {
			s === O && (d.value = !1, F = void 0, ie());
		}
	}
	function ce() {
		return se(!1);
	}
	function le(e, t, n) {
		let r = Y(e);
		for (let e of n) delete r[e];
		Object.assign(r, Y(t));
		let i = String(e.id), a = W.get(i);
		if (!a || a.revision !== t.plan_details_revision) {
			a?.request?.controller.abort(), W.set(i, {
				revision: t.plan_details_revision,
				version: (a?.version ?? 0) + 1
			});
			let e = (e) => e?.map((e) => {
				let t = e.plan;
				return {
					...e,
					plan: typeof t == "string" && t.trim() ? t : "plus"
				};
			}) ?? null;
			r.account_promotions = e(t.plan_summary.promotions), r.plan_check_country_results = t.plan_summary.countries.map((t) => {
				let { promotions: n, ...r } = t;
				return {
					...r,
					...Array.isArray(n) ? { result: { account_promotions: e(n) } } : {}
				};
			}), delete r.promotion_query_snapshot;
		}
		return r;
	}
	async function ue() {
		if (clearTimeout(L), L = void 0, !K() || d.value || p.value || w.value || H === r.value.q) return ie(), !1;
		let e = O, t = C.value, f = new AbortController();
		I = f, p.value = !0;
		try {
			let a = await n.statuses(Y(r.value), l.value, u.value, f.signal);
			if (!te(e, t)) return !1;
			let o = new Map(i.value.map((e) => [String(e.id), e]));
			if (a.total !== c.value || a.items.length !== i.value.length || a.items.some((e, t) => String(e.id) !== String(i.value[t]?.id)) || new Set(a.items.map((e) => e.id)).size !== a.items.length) return await ce(), !1;
			s.value = Y(a.queue);
			let d = (e) => e === "queued" || e === "running", p = !1;
			if (V !== a.revision && (i.value = a.items.map((e) => {
				let t = o.get(String(e.id));
				return d(t.plan_check_status) && !d(e.plan_check_status) && (p = !0), le(t, e, a.status_fields);
			}), V = a.revision), !te(e, t)) return !1;
			let m = U;
			return m && a.status_fields.includes("deactivation_mail_scan_status") && a.status_fields.includes("deactivation_mail_detected") && a.items.some((e) => !d(e.deactivation_mail_scan_status) && m.mailRiskById.get(String(e.id)) !== on(e)) && (m.mailRiskDirty = !0), p ? (await ce(), !1) : (m?.mailRiskDirty && ce(), !0);
		} catch (n) {
			return te(e, t) && n instanceof _e && n.code === "account_search_invalid" && (H = r.value.q, g.value = !0, h.value = n instanceof Error ? n.message : "筛选语法无效", U = void 0, i.value = [], c.value = 0, a.value = {}, o.value = [], J()), !1;
		} finally {
			e === O && (p.value = !1, I = void 0, ie());
		}
	}
	function de(e = 0, n = !1) {
		if (re(), !K()) return;
		let r = k, i = () => {
			r === k && K() && se(n);
		};
		e ? B = setTimeout(i, e) : t(i);
	}
	function fe() {
		v.value = /* @__PURE__ */ new Set(), y.value = {}, ++j;
	}
	function pe(t, n = 0) {
		if (N) return;
		let i = e.normalize(t);
		clearTimeout(R), R = void 0, e.toLegacy(i).toString() === e.toLegacy(r.value).toString() && i.limit === r.value.limit ? _.value = i.q : (r.value = Y(i), _.value = i.q, l.value = 1, fe(), g.value = !1, h.value = "", H = void 0, de(n));
	}
	function me(e, t = 0) {
		pe({
			...Y(r.value),
			...Y(e)
		}, t);
	}
	function ge(e, t = 0) {
		me({ filters: {
			...Y(r.value.filters),
			...Y(e)
		} }, t);
	}
	function ve(e) {
		ye(e ? "archived" : "active");
	}
	function ye(t) {
		let n = e.viewScope(t);
		me(n.plus_scope === "plus" == (r.value.plus_scope === "plus") ? n : {
			...n,
			plan: []
		});
	}
	function be() {
		let { archived: t, team_scope: n, plus_scope: i } = r.value;
		pe(e.normalize({
			archived: t,
			team_scope: n,
			plus_scope: i
		}));
	}
	function xe(e) {
		if (N || !Number.isFinite(e)) return;
		let t = Math.min(S.value, Math.max(1, Math.floor(e)));
		t !== l.value && (l.value = t, de(0, !0));
	}
	function Se(e) {
		if (N || !Number.isFinite(e) || e < 1) return;
		let t = Math.min(500, Math.floor(e));
		t !== u.value && (u.value = t, l.value = 1, de(0, !0));
	}
	function Ce(e) {
		_.value = e, clearTimeout(R), R = void 0, !P && !N && (R = setTimeout(() => {
			me({ q: _.value });
		}, 250));
	}
	function we() {
		P = !0, clearTimeout(R), R = void 0;
	}
	function Te(e) {
		P = !1, Ce(e);
	}
	function Ee() {
		P || (clearTimeout(R), me({ q: _.value }));
	}
	function De() {
		P = !1, clearTimeout(R), me({ q: "" });
	}
	function Oe(e) {
		me({ q: e.query_without });
	}
	function ke(e, t) {
		if (N) return;
		if (t && (w.value || g.value)) throw Error("当前筛选结果尚未加载");
		let n = nn(e), r = i.value.find((e) => String(e.id) === n);
		if (t && !r) throw Error("账号不在当前页");
		let a = new Set(v.value), o = { ...y.value };
		t ? (a.add(n), r?.email?.trim() ? o[n] = r.email : delete o[n]) : (a.delete(n), delete o[n]), v.value = a, y.value = o, ++j;
	}
	function Ae(e) {
		for (let t of i.value) ke(String(t.id), e);
	}
	function je(e) {
		for (let t of e) ke(t, !1);
	}
	function Me(e = {}) {
		let t = [...new Set((e.ids ?? [...v.value]).map(nn))], n = {}, a = new Map(i.value.map((e) => [String(e.id), e]));
		for (let e of t) {
			let t = a.has(e) ? a.get(e)?.email : y.value[e];
			t && (n[e] = t);
		}
		if (e.requireEmails && (t.length > 500 || t.some((e) => !n[e]?.trim()))) throw Error(t.length > 500 ? "一次最多处理 500 个账号" : "账号邮箱快照不完整，请刷新后重新选择");
		return tn({
			query: r.value,
			ids: t,
			expectedEmails: n,
			created_at: (/* @__PURE__ */ new Date()).toISOString(),
			source: "accounts",
			generation: j
		});
	}
	function Ne(e = {}) {
		let t = Me(e), n = new Set(t.ids);
		return tn({
			accountIds: t.ids,
			expectedEmails: t.expectedEmails,
			querySnapshot: t.query,
			archived: t.query.archived,
			rowHints: i.value.filter((e) => n.has(String(e.id)))
		});
	}
	function Pe(e) {
		let t = i.value.find((t) => String(t.id) === e);
		return t ? tn(t) : void 0;
	}
	async function Fe(e) {
		K() && q(e) || rn();
		let t = W.get(e);
		if (t || rn(), t.details) return tn({
			accountId: e,
			revision: t.revision,
			item: t.details
		});
		if (t.request) return t.request.promise;
		let r = new AbortController(), a = t.version, o = n.planDetails(e, r.signal).then(async (n) => {
			K() && q(e) || rn();
			let r = W.get(e);
			return r || rn(), r !== t || r.version !== a ? Fe(e) : (r.details = Y(n.item), i.value = i.value.map((t) => String(t.id) === e ? {
				...t,
				...Y(n.item)
			} : t), tn({
				accountId: e,
				revision: r.revision,
				item: r.details
			}));
		}, (n) => {
			K() && q(e) || rn();
			let r = W.get(e);
			if (r && (r !== t || r.version !== a)) return Fe(e);
			throw n;
		}).finally(() => {
			t.request?.promise === o && (t.request = void 0), J();
		});
		return t.request = {
			version: a,
			controller: r,
			promise: o
		}, o;
	}
	async function Ie(e, t) {
		let n = nn(e);
		for (;;) {
			G.get(t) === n && K() || rn();
			let e = W.get(n), r = e?.version, i;
			try {
				i = await Fe(n);
			} catch (e) {
				throw G.get(t) === n && K() || rn(), e;
			}
			if (G.get(t) === n && K() || rn(), W.get(n) === e && e?.version === r) return i;
		}
	}
	function Le(e) {
		let t = nn(e), n = ++M;
		if (!W.has(t)) throw Error("账号详情已失效，请刷新列表");
		return G.set(n, t), {
			openGeneration: n,
			loadPlanDetails: Ie,
			release() {
				if (G.delete(n)) {
					if (!q(t)) {
						let e = W.get(t);
						e?.request && (e.request.controller.abort(), e.request = void 0, ++e.version);
					}
					J();
				}
			}
		};
	}
	function Re(e) {
		N || e === m.value || (m.value = e, e ? de() : (re(), ne(), G.clear(), J()));
	}
	function ze() {
		ee() ? m.value && de() : (re(), ne());
	}
	return typeof document < "u" && document.addEventListener("visibilitychange", ze), f(() => {
		N = !0, re(), clearTimeout(R), ne(), G.clear(), W.clear(), typeof document < "u" && document.removeEventListener("visibilitychange", ze);
	}), {
		query: x(r),
		items: x(i),
		facets: x(a),
		searchTerms: x(o),
		queue: x(s),
		total: x(c),
		page: x(l),
		size: x(u),
		pages: S,
		selected: x(v),
		selectedEmails: x(y),
		loading: x(d),
		polling: x(p),
		visible: x(m),
		error: x(h),
		invalidSearch: x(g),
		draftSearch: x(_),
		renderedSignature: x(b),
		signature: C,
		stale: w,
		pageSelected: E,
		pageIndeterminate: D,
		refresh: ce,
		pollStatuses: ue,
		setVisible: Re,
		setPage: xe,
		setSize: Se,
		setArchived: ve,
		setViewScope: ye,
		commitQuery: pe,
		updateQuery: me,
		updateFilters: ge,
		resetFilters: be,
		setSearchDraft: Ce,
		compositionStart: we,
		compositionEnd: Te,
		submitSearch: Ee,
		clearSearch: De,
		removeSearchTerm: Oe,
		toggle: ke,
		togglePage: Ae,
		clearSelection: fe,
		removeAcknowledgedSelection: je,
		getAccountSelectionSnapshot: Me,
		getActionContext: Ne,
		getRowSnapshot: Pe,
		openPlanDetailsConsumer: Le,
		loadPlanDetails: Ie
	};
}
// src/features/accounts/AccountsList.vue?vue&type=script&setup=true&lang.ts
var cn = {
	class: "ac-root",
	"aria-label": "账号列表"
}, ln = { class: "ac-toolbar" }, un = {
	key: 0,
	class: "ac-toolbar-main"
}, dn = { class: "ac-toolbar-utilities" }, fn = { class: "ac-mobile-filters" }, pn = ["disabled"], mn = { class: "ac-toolbar-filters" }, hn = [
	"value",
	"aria-invalid",
	"onKeydown"
], gn = {
	key: 0,
	id: "accountAdvancedSearchErrorV2",
	class: "ac-feedback",
	role: "alert"
}, _n = {
	key: 1,
	class: "ac-feedback",
	role: "alert"
}, vn = /* @__PURE__ */ n({
	__name: "AccountsList",
	props: {
		adapter: {},
		api: {},
		presentation: {},
		callbacks: {}
	},
	setup(e, { expose: t }) {
		let n = e, r = sn(n.adapter, n.api), { query: a, items: c, facets: l, searchTerms: u, total: d, page: f, size: h, pages: _, selected: y, loading: b, error: x, visible: S, invalidSearch: C, draftSearch: T, stale: D, pageSelected: M, pageIndeterminate: P } = r, F = z(), I = z(), R = z(null), V = z(typeof document > "u" || !document.hidden), H = N(/* @__PURE__ */ new Set()), U = (e, t) => JSON.stringify([t, e]), W = (e, t) => H.has(U(e, t)), K = q.find((e) => e.key === "email_status"), te = A(() => [...ae(a.value, n.presentation.facetLabel, l.value), ...u.value.map((e, t) => ({
			key: `search:${t}`,
			label: `${e.label}：${e.display_value}`,
			title: `高级搜索 · 同时满足：${e.label}：${e.display_value}`,
			removeLabel: `移除${e.label}：${e.display_value}`
		}))]);
		function J(e, t) {
			e === "plan" ? r.updateQuery({ plan: [...t] }) : e === "date_from" || e === "date_to" ? r.updateQuery({ [e]: String(t) }) : e === "id" || e === "email" ? r.updateFilters({ [e]: String(t) }, 250) : r.updateFilters({ [e]: [...t] });
		}
		function ne(e) {
			if (e.startsWith("search:")) {
				let t = u.value[Number(e.slice(7))];
				t && r.removeSearchTerm({ ...t }), I.value?.focus();
				return;
			}
			if (e === "date") {
				r.updateQuery({
					date_from: "",
					date_to: ""
				});
				return;
			}
			let t = q.find((t) => t.key === e);
			t && J(t.key, t.kind === "text" ? "" : []);
		}
		function re(e) {
			n.callbacks.notify?.(e instanceof Error ? e.message : "账号操作暂不可用");
		}
		async function ie(e, t, i) {
			if (D.value || !S.value || !V.value) return;
			let a = U(e, t);
			if (!H.has(a)) {
				H.add(a);
				try {
					let a = r.getActionContext({
						ids: [t],
						requireEmails: e.startsWith("account-email-invalid:")
					});
					await n.callbacks.invoke(e, a, i);
				} catch (e) {
					re(e);
				} finally {
					H.delete(a);
				}
			}
		}
		function oe(e, t) {
			if (D.value || !S.value || !V.value) return;
			let i = r.getRowSnapshot(e);
			if (!i) {
				re(/* @__PURE__ */ Error("账号详情暂不可用，请先刷新列表"));
				return;
			}
			let a;
			try {
				a = r.openPlanDetailsConsumer(e), n.callbacks.openDetail(e, i, a, t);
			} catch (e) {
				a?.release(), re(e);
			}
		}
		function se(e) {
			e || (R.value = null, n.callbacks.closeConsumers?.(!1)), r.setVisible(e);
		}
		function ce(e) {
			R.value = null, r.setArchived(e);
		}
		function le(e) {
			R.value = null, r.setViewScope(e);
		}
		function ue() {
			r.clearSearch(), I.value?.focus();
		}
		function de() {
			F.value?.resetColumns();
		}
		async function fe() {
			return await r.refresh(), !x.value;
		}
		o([
			r.selected,
			r.selectedEmails,
			d,
			f,
			h,
			a,
			b,
			S
		], () => n.callbacks.onStateChange?.(Object.freeze({
			selectedIds: Object.freeze([...y.value]),
			selectedEmails: Object.freeze({ ...r.selectedEmails.value }),
			total: d.value,
			page: f.value,
			size: h.value,
			archived: a.value.archived,
			loading: b.value,
			visible: S.value
		})), {
			immediate: !0,
			flush: "post"
		});
		let pe = () => {
			V.value = !document.hidden, document.hidden && (R.value = null, n.callbacks.closeConsumers?.());
		};
		return typeof document < "u" && document.addEventListener("visibilitychange", pe), E(() => {
			typeof document < "u" && document.removeEventListener("visibilitychange", pe), n.callbacks.closeConsumers?.();
		}), t({
			refresh: r.refresh,
			refreshForImport: fe,
			pollStatuses: r.pollStatuses,
			setVisible: se,
			setArchived: ce,
			setViewScope: le,
			openDetail: oe,
			setPage: r.setPage,
			setSize: r.setSize,
			closeMoreMenus: () => F.value?.closeMenu(),
			updateQuery: r.updateQuery,
			updateFilters: r.updateFilters,
			resetFilters: r.resetFilters,
			resetColumns: de,
			getAccountSelectionSnapshot: r.getAccountSelectionSnapshot,
			getActionContext: r.getActionContext,
			getRowSnapshot: r.getRowSnapshot,
			openPlanDetailsConsumer: r.openPlanDetailsConsumer,
			removeAcknowledgedSelection: r.removeAcknowledgedSelection,
			clearSelection: r.clearSelection
		}), (t, n) => s((i(), B("section", cn, [
			p(t.$slots, "banner"),
			w("div", ln, [
				te.value.length ? (i(), B("div", un, [m(G, {
					items: te.value,
					onRemove: ne
				}, null, 8, ["items"])])) : g("", !0),
				p(t.$slots, "actions"),
				w("div", dn, [
					w("div", fn, [m(rt, {
						query: k(a),
						facets: k(l),
						label: e.presentation.facetLabel,
						open: V.value && R.value === "all",
						"onUpdate:open": n[0] ||= (e) => R.value = e ? "all" : null,
						onChange: J,
						onClear: ne
					}, null, 8, [
						"query",
						"facets",
						"label",
						"open"
					])]),
					s(w("button", {
						id: "btnResetAccountFiltersV2",
						type: "button",
						class: "ac-link",
						title: "清除全部列筛选",
						onClick: n[1] ||= (...e) => k(r).resetFilters && k(r).resetFilters(...e)
					}, "清除筛选", 512), [[L, te.value.length]]),
					w("button", {
						id: "btnResetAccountsColumnsV2",
						type: "button",
						class: "ac-link",
						title: "恢复账号列表默认列宽",
						onClick: de
					}, "恢复列宽"),
					w("button", {
						id: "btnRefreshAccountsV2",
						type: "button",
						class: "ac-button ui-refresh-button",
						disabled: k(b),
						onClick: n[2] ||= (...e) => k(r).refresh && k(r).refresh(...e)
					}, j(k(b) ? "刷新中…" : "刷新"), 9, pn),
					w("div", mn, [
						w("form", {
							class: "ac-search",
							role: "search",
							onSubmit: n[6] ||= O((...e) => k(r).submitSearch && k(r).submitSearch(...e), ["prevent"])
						}, [
							n[11] ||= w("label", { for: "accountAdvancedSearchV2" }, "高级搜索", -1),
							w("input", {
								id: "accountAdvancedSearchV2",
								ref_key: "search",
								ref: I,
								type: "search",
								value: k(T),
								placeholder: "空格或 / 组合，如：协议 jp",
								autocomplete: "off",
								"aria-describedby": "accountAdvancedSearchHintV2 accountAdvancedSearchErrorV2",
								"aria-invalid": k(C) || void 0,
								onKeydown: v(O(ue, ["prevent"]), ["esc"]),
								onInput: n[3] ||= (e) => k(r).setSearchDraft(e.target.value),
								onCompositionstart: n[4] ||= (...e) => k(r).compositionStart && k(r).compositionStart(...e),
								onCompositionend: n[5] ||= (e) => k(r).compositionEnd(e.target.value)
							}, null, 40, hn),
							k(T) ? (i(), B("button", {
								key: 0,
								type: "button",
								"aria-label": "清空高级搜索",
								title: "清空高级搜索",
								onClick: ue
							}, "×")) : g("", !0)
						], 32),
						n[12] ||= w("span", {
							id: "accountAdvancedSearchHintV2",
							class: "ac-sr-only"
						}, "空格或 / 表示同时满足；支持方式、地区、邮箱、姓名、来源、备注、ID。完整文字加双引号。", -1),
						m(rt, {
							column: k(K),
							query: k(a),
							facets: k(l),
							label: e.presentation.facetLabel,
							open: V.value && R.value === "email_status",
							"onUpdate:open": n[7] ||= (e) => R.value = e ? "email_status" : null,
							onChange: J,
							onClear: ne
						}, null, 8, [
							"column",
							"query",
							"facets",
							"label",
							"open"
						])
					])
				])
			]),
			p(t.$slots, "feedback"),
			k(C) ? (i(), B("p", gn, j(k(x)), 1)) : k(x) && k(c).length ? (i(), B("div", _n, [w("span", null, j(k(x)), 1), w("button", {
				type: "button",
				class: "ac-link",
				onClick: n[8] ||= (...e) => k(r).refresh && k(r).refresh(...e)
			}, "重试")])) : g("", !0),
			m(Zt, {
				ref_key: "table",
				ref: F,
				items: k(c),
				selected: k(y),
				query: k(a),
				facets: k(l),
				presentation: e.presentation,
				"is-row-action-pending": W,
				loading: k(b),
				error: k(x),
				"invalid-search": k(C),
				stale: k(D),
				visible: k(S) && V.value,
				"page-selected": k(M),
				"page-indeterminate": k(P),
				"open-filter": R.value,
				"onUpdate:openFilter": n[9] ||= (e) => R.value = e,
				onFilter: J,
				onClearFilter: ne,
				onSelect: k(r).toggle,
				onSelectPage: k(r).togglePage,
				onAction: ie,
				onDetail: oe,
				onRetry: k(r).refresh,
				onRendered: n[10] ||= (t) => e.callbacks.afterRender?.(t)
			}, null, 8, [
				"items",
				"selected",
				"query",
				"facets",
				"presentation",
				"loading",
				"error",
				"invalid-search",
				"stale",
				"visible",
				"page-selected",
				"page-indeterminate",
				"open-filter",
				"onSelect",
				"onSelectPage",
				"onRetry"
			]),
			m(ee, {
				compact: "",
				page: k(f),
				size: k(h),
				pages: k(_),
				total: k(d),
				busy: k(b),
				"page-sizes": [
					10,
					20,
					30,
					50,
					100
				],
				label: "账号列表分页",
				"onUpdate:page": k(r).setPage,
				"onUpdate:size": k(r).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 512)), [[L, k(S)]]);
	}
});
// src/features/accounts/useAccountDetail.ts
function yn(e) {
	return JSON.parse(JSON.stringify(e));
}
function bn(e, t) {
	if (!e || typeof e != "object" || !("accountId" in e) || String(e.accountId) !== t || !("item" in e) || !e.item || typeof e.item != "object" || Array.isArray(e.item) || "id" in e.item && e.item.id != null && String(e.item.id) !== t) throw Error("账号详情响应不匹配");
	return yn(e.item);
}
function xn(e, t) {
	let n = T(null), r = T(0), i = A(() => n.value !== null), a = A(() => n.value ? String(n.value.id) : ""), o = null, s = (e) => o === e && r.value === e.generation;
	function c(e) {
		n.value = { ...e.account };
	}
	async function l(n) {
		try {
			let e = await n.lease.loadPlanDetails(n.id, n.lease.openGeneration);
			if (!s(n)) return;
			Object.assign(n.account, bn(e, n.id)), c(n);
		} catch (e) {
			let r = e && typeof e == "object" && "name" in e && e.name === "AbortError";
			s(n) && !r && t.notify("优惠详情加载失败，请重新打开详情重试");
			return;
		}
		let r = "", i = "";
		try {
			let t = await e.roxyProfile(n.id, n.roxyAbort.signal);
			r = String(t.profile_id || "").trim(), i = String(t.window_name || "").trim();
		} catch {}
		s(n) && (n.account.roxy_profile_id = r, n.account.roxy_profile_name = i, c(n));
	}
	function u(e = !0) {
		let i = o;
		if (!i) return;
		o = null;
		let a = ++r.value;
		n.value = null, i.roxyAbort.abort(), i.lease.release(), t.closed?.(e, i.trigger, a);
	}
	function d(e, n, i, a) {
		if (!/^[1-9]\d*$/.test(e) || !n || String(n.id) !== e || !i || typeof i.loadPlanDetails != "function" || typeof i.release != "function") return i?.release?.(), t.notify("账号详情暂不可用，请先刷新列表"), !1;
		let s = yn(n);
		u(!1);
		let d = {
			id: e,
			generation: ++r.value,
			trigger: a,
			lease: i,
			roxyAbort: new AbortController(),
			account: {
				...s,
				roxy_profile_id: "",
				roxy_profile_name: ""
			}
		};
		return o = d, c(d), t.opened?.(d.generation), l(d), !0;
	}
	return {
		account: I(n),
		generation: I(r),
		isOpen: i,
		accountId: a,
		open: d,
		close: u
	};
}
// src/features/accounts/AccountDetail.vue?vue&type=script&setup=true&lang.ts
var Sn = ["aria-hidden"], Cn = ["data-account-id"], wn = { class: "account-detail-head" }, Tn = { class: "account-detail-heading" }, En = { class: "account-detail-email" }, Dn = { id: "accountDetailTitle" }, On = { id: "accountDetailSubtitle" }, kn = ["innerHTML"], An = /* @__PURE__ */ n({
	__name: "AccountDetail",
	props: {
		api: {},
		presentation: {},
		callbacks: {}
	},
	setup(e, { expose: n }) {
		let r = e, a = z(), o = z(), s = !1, c = null;
		function l() {
			let e = c;
			c = null, e?.isConnected && e.focus({ preventScroll: !0 });
		}
		let d = xn(r.api, {
			notify: (e) => r.callbacks.notify(e),
			opened(e) {
				c = null, t(() => {
					!s && d.generation.value === e && d.isOpen.value && (r.callbacks.syncModalScrollLock(), o.value && (o.value.scrollTop = 0), a.value?.focus({ preventScroll: !0 }));
				});
			},
			closed(e, n, i) {
				c = e ? n : null, t(() => {
					s || d.generation.value !== i || d.isOpen.value || (r.callbacks.syncModalScrollLock(), l());
				});
			}
		}), { account: f, accountId: p, isOpen: h } = d, g = A(() => f.value ? f.value.email || `账号 #${f.value.id}` : "账号详情"), _ = A(() => f.value ? `账号 #${f.value.id} · ${r.presentation.sourceLabel(f.value.email_source) || "未知来源"}` : ""), y = A(() => f.value ? r.presentation.renderBody(f.value) : "");
		function x(e, t, n, r) {
			let i = typeof document < "u" && document.activeElement instanceof HTMLElement ? document.activeElement : null;
			return d.open(e, t, n, r || i);
		}
		function T(e = !0) {
			d.close(e);
		}
		function D(e) {
			let t = e.currentTarget.querySelector("button:not(:disabled)");
			e.shiftKey && document.activeElement === t ? (e.preventDefault(), o.value?.focus()) : !e.shiftKey && document.activeElement === o.value && (e.preventDefault(), t?.focus());
		}
		return E(() => {
			s = !0, d.close();
		}), u(() => {
			r.callbacks.syncModalScrollLock(), l();
		}), n({
			open: x,
			close: T
		}), (e, t) => (i(), C(S, { to: "#accountDetailHost" }, [w("div", {
			id: "accountDetailBackdrop",
			class: b(["account-detail-backdrop", { hidden: !k(h) }]),
			"aria-hidden": !k(h),
			onClick: t[2] ||= O((e) => T(), ["self"])
		}, [w("section", {
			id: "accountDetailDrawer",
			class: b(["account-detail-dialog", { hidden: !k(h) }]),
			"data-account-id": k(h) ? k(p) : void 0,
			role: "dialog",
			"aria-modal": "true",
			"aria-labelledby": "accountDetailTitle",
			onKeydown: [t[1] ||= v(O((e) => T(), ["stop", "prevent"]), ["esc"]), v(D, ["tab"])]
		}, [w("header", wn, [w("div", Tn, [
			t[3] ||= w("div", { class: "data-panel-kicker" }, "账号详情", -1),
			w("div", En, [w("h2", Dn, j(g.value), 1), m(ot, { email: k(f)?.email }, null, 8, ["email"])]),
			w("p", On, j(_.value), 1)
		]), w("button", {
			id: "btnCloseAccountDetail",
			ref_key: "closeButton",
			ref: a,
			type: "button",
			class: "account-detail-close",
			"aria-label": "关闭账号详情",
			onClick: t[0] ||= (e) => T()
		}, "×", 512)]), w("div", {
			id: "accountDetailBody",
			ref_key: "detailBody",
			ref: o,
			class: "account-detail-body",
			tabindex: "0",
			role: "region",
			"aria-label": "账号详细信息",
			innerHTML: y.value
		}, null, 8, kn)], 42, Cn)], 10, Sn)]));
	}
});
// src/features/accounts/taskNavigation.ts
function jn(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) return null;
	let t = e, n = [t, ...[
		"started",
		"queued",
		"reused"
	].flatMap((e) => Array.isArray(t[e]) ? t[e] : [])];
	for (let e of n) {
		if (!e || typeof e != "object" || Array.isArray(e)) continue;
		let t = e, n = t.operation_task_id || t.task_id;
		if (n) return {
			taskId: ve(n),
			runId: ye(t.operation_run_id || t.run_id)
		};
	}
	return null;
}
async function X(e, t) {
	let n = t.single ? jn(t.result) : null;
	n && e.openTask ? await e.openTask(n.taskId, n.runId) : await e.openTasks({
		filters: {
			type: t.type,
			target: t.single && t.target || ""
		},
		...n || {}
	});
}
// src/features/accounts/useC2aReimport.ts
function Mn(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function Nn(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(Nn), Object.freeze(e)), e;
}
function Pn(e) {
	return Nn(JSON.parse(JSON.stringify(e)));
}
var Fn = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败";
function In(e) {
	let t = /* @__PURE__ */ new Map();
	for (let n of [e.skipped, e.failed]) for (let e of Array.isArray(n) ? n : []) {
		let n = e && typeof e == "object" ? e : {}, r = String(n.reason || n.error || n.error_code || "服务端未返回原因，请重试");
		t.set(r, (t.get(r) || 0) + 1);
	}
	return t.size ? `；未入队原因：${[...t].slice(0, 3).map(([e, t]) => `${e}${t > 1 ? `（${t} 个）` : ""}`).join("；")}${t.size > 3 ? `；另有 ${t.size - 3} 类原因` : ""}` : "；未入队原因：服务端未返回原因，请重试";
}
function Ln(e) {
	return [
		"queued",
		"skipped",
		"failed"
	].flatMap((t, n) => (Array.isArray(e[t]) ? e[t] : []).map((e) => ({
		item: Mn(e),
		state: [
			"已入队",
			"未入队",
			"入队失败"
		][n]
	})));
}
function Rn(e, t = {}) {
	let n = z(!1), r = z(!1), i = T([]), a = T(null), o = null, s = null, c = !1, l = A(() => a.value ? Ln(a.value) : []), u = A(() => l.value.filter((e) => Number(e.item.task_id) > 0)), d = A(() => {
		let e = a.value;
		return e ? `C2A 重新导入：已入队 ${Number(e.queued_count ?? (Array.isArray(e.queued) ? e.queued.length : 0))} 个，未入队 ${Number(e.skipped_count ?? (Array.isArray(e.skipped) ? e.skipped.length : 0)) + Number(e.failed_count ?? (Array.isArray(e.failed) ? e.failed.length : 0))} 个` : "";
	});
	function p(t, a = null) {
		if (c) return !1;
		if (n.value) return e.notify("C2A 同步确认窗口不可用，请刷新页面后重试"), !1;
		let l = t.accountIds.map((e) => {
			if (!/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
			return Number(e);
		});
		return l.length ? (o = Pn(t), i.value = Object.freeze([...l]), s = a, r.value = !1, n.value = !0, !0) : (e.notify("请先选择账号"), !1);
	}
	function m(e = "cancel", a = !1) {
		if (!n.value || r.value && !a) return !1;
		let c = s;
		return n.value = !1, i.value = [], o = null, s = null, t.closed?.(c, e), !0;
	}
	async function h(t, n) {
		try {
			await t();
		} catch (t) {
			e.notify(n + Fn(t));
		}
	}
	function g(e) {
		a.value = Pn(Mn(e));
	}
	function _(t = u.value.map((e) => e.item)) {
		let n = t.length === 1 ? t[0] : null, r = n ? jn(n) : null;
		return h(() => e.openTasks({
			filters: {
				type: "c2a_session_reimport",
				target: ""
			},
			taskId: r?.taskId,
			runId: r?.runId ?? null
		}), "C2A 请求已处理，打开任务失败: ");
	}
	async function v() {
		if (c || !n.value || !o || !i.value.length || r.value) return;
		let t = [...i.value], a = o, l = s;
		r.value = !0;
		let u = e.beginBusy?.(l, "提交导入…"), d;
		try {
			d = Mn(await e.request("/api/accounts/c2a/sync-bulk", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({ account_ids: t })
			}));
		} catch (t) {
			e.notify(`重新导入 C2A 失败：${Fn(t)}。请检查后再次提交。`), r.value = !1, u?.(), e.selectionChanged?.(a);
			return;
		}
		let f = !1;
		try {
			let t = Number(d.skipped_count ?? (Array.isArray(d.skipped) ? d.skipped.length : 0)) + Number(d.failed_count ?? (Array.isArray(d.failed) ? d.failed.length : 0)), n = t ? In(d) : "";
			d.accepted ? (f = Number(d.queued_count ?? (Array.isArray(d.queued) ? d.queued.length : 0)) > 0, e.notify(`C2A 重新导入已入队 ${d.queued_count ?? (Array.isArray(d.queued) ? d.queued.length : 0)} 个，未入队 ${t} 个，请在任务中心查看结果${n}`)) : (e.notify(t ? `C2A 已重新导入 ${d.updated_count || 0} 个，跳过/失败 ${t} 个${n}` : `C2A 已重新导入 ${d.updated_count || 0} 个`), await h(() => e.refreshAccounts(a), "C2A 请求已处理，页面更新失败: "));
		} catch (t) {
			e.notify("C2A 请求已处理，回执更新失败: " + Fn(t));
		} finally {
			r.value = !1;
			try {
				u?.();
			} finally {
				c || m(f ? "submitted" : "cancel", !0);
			}
		}
		f && !c && await h(() => X({
			openTasks: e.openTasks,
			openTask: e.openTask
		}, {
			single: !1,
			type: "c2a_session_reimport",
			target: "",
			result: d
		}), "C2A 请求已处理，打开任务失败: ");
	}
	return f(() => {
		c = !0, m("cancel", !0);
	}), {
		isOpen: n,
		submitting: r,
		accountIds: i,
		result: a,
		receiptEntries: l,
		taskEntries: u,
		summary: d,
		open: p,
		close: m,
		submit: v,
		showResult: g,
		openTasks: _
	};
}
// src/features/accounts/useAccountEmailChange.ts
function zn(e) {
	return JSON.parse(JSON.stringify(e));
}
function Bn(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(Bn), Object.freeze(e)), e;
}
function Vn(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function Hn(e) {
	return e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败，请稍后重试";
}
function Un(e) {
	return [...new Set((Array.isArray(e?.accountIds) ? e.accountIds : []).map(Number).filter((e) => Number.isSafeInteger(e) && e > 0).map(String))];
}
function Wn(e, t) {
	if (t === "single") return !0;
	let n = [
		"started",
		"queued",
		"reused"
	].filter((t) => Object.prototype.hasOwnProperty.call(e, t)).map((t) => e[t]);
	if (n.length) return n.some((e) => Array.isArray(e) && e.length > 0);
	let r = [
		"started_count",
		"queued_count",
		"reused_count"
	].filter((t) => Object.prototype.hasOwnProperty.call(e, t)).map((t) => Number(e[t]));
	return r.length ? r.some((e) => Number.isFinite(e) && e > 0) : e.accepted !== !1;
}
function Gn(e) {
	for (let t of ["skipped", "failed"]) for (let n of Array.isArray(e[t]) ? e[t] : []) {
		if (!n || typeof n != "object" || Array.isArray(n)) continue;
		let e = n;
		if ([
			"reason",
			"error",
			"error_code"
		].some((t) => String(e[t] || "").trim())) return !0;
	}
	return !1;
}
function Kn(e, t = {}) {
	let n = z(!1), r = z(0), i = z("single"), a = T(null), o = T(null), s = T([]), c = T([]), l = z(""), u = z("idle"), d = z(""), p = z(!1), m = A(() => u.value !== "ready" || !c.value.some((e) => e.enabled)), h = null, g = !1, _ = (e) => !g && h === e && r.value === e.generation && n.value;
	function v({ restoreFocus: e = !0 } = {}) {
		let i = h;
		i && (h = null, ++r.value, i.controller.abort(), n.value = !1, a.value = null, o.value = null, s.value = [], c.value = [], l.value = "", u.value = "idle", d.value = "", p.value = !1, t.closed?.(e, i.trigger, r.value));
	}
	async function y(n, r) {
		try {
			let t = Vn(await e.request("/api/email-sources", { signal: n.controller.signal }));
			if (!_(n)) return;
			c.value = Bn((Array.isArray(t.sources) ? t.sources : []).map((e) => {
				let t = Vn(e);
				return {
					value: String(t.value || ""),
					label: String(t.label || t.value || ""),
					enabled: !!t.enabled,
					reason: String(t.reason || "")
				};
			}));
			let i = c.value.filter((e) => e.enabled);
			l.value = (i.find((e) => e.value === r) || i[0])?.value || "", u.value = "ready", d.value = i.length ? "" : "没有已配置且可用的新邮箱来源";
		} catch (e) {
			if (!_(n)) return;
			u.value = "failed", c.value = [], l.value = "", d.value = `邮箱来源读取失败：${Hn(e)}`;
		}
		_(n) && t.sourcesReady?.(n.generation);
	}
	function b(e, f, m, _, b) {
		if (g) return !1;
		let x = Bn(zn({
			..._,
			accountIds: f
		}));
		v({ restoreFocus: !1 });
		let S = {
			generation: ++r.value,
			mode: e,
			account: m,
			accountIds: Bn([...f]),
			context: x,
			trigger: b,
			controller: new AbortController(),
			submitting: !1
		};
		return h = S, i.value = e, a.value = m, s.value = S.accountIds, o.value = x, n.value = !0, u.value = "loading", l.value = "", d.value = "", c.value = [], p.value = !1, t.opened?.(S.generation), y(S, String(m?.email_source || "").trim().toLowerCase()), !0;
	}
	function x(t, n, r = null) {
		let i = Number(t), a = String(i), o = n?.rowHints?.find((e) => String(e.id) === a);
		return !Number.isSafeInteger(i) || i <= 0 || !Un(n).includes(a) || !o ? (e.notify("账号详情暂不可用，请先刷新列表"), !1) : b("single", [a], Bn({
			id: i,
			email: String(o.email || ""),
			email_source: String(o.email_source || "")
		}), n, r);
	}
	function S(t, n = null) {
		let r = Un(t);
		return r.length ? r.length > 500 ? (e.notify("单次最多换绑 500 个账号"), !1) : b("bulk", r, null, t, n) : (e.notify("请先选择账号"), !1);
	}
	function C(t, n) {
		try {
			Promise.resolve(t()).catch((t) => e.notify(n + Hn(t)));
		} catch (t) {
			e.notify(n + Hn(t));
		}
	}
	async function w() {
		let t = h;
		if (!t || !_(t) || t.submitting) return;
		let n = l.value;
		if (u.value !== "ready" || !n || !c.value.some((e) => e.value === n && e.enabled)) {
			d.value = "请选择新邮箱来源";
			return;
		}
		d.value = "", p.value = !0, t.submitting = !0;
		let r;
		try {
			r = Vn(await e.request(t.mode === "bulk" ? "/api/accounts/email-change-bulk" : `/api/accounts/${t.account.id}/email-change`, {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify(t.mode === "bulk" ? {
					account_ids: t.accountIds.map(Number),
					email_source: n
				} : { email_source: n })
			}));
		} catch (t) {
			e.notify("换绑邮箱失败: " + Hn(t));
			return;
		} finally {
			t.submitting = !1, _(t) && (p.value = !1);
		}
		let i = _(t);
		if (t.mode === "bulk") {
			let t = Number(r.started_count ?? (Array.isArray(r.started) ? r.started.length : 0)), n = Number(r.skipped_count ?? (Array.isArray(r.skipped) ? r.skipped.length : 0)) + Number(r.failed_count ?? (Array.isArray(r.failed) ? r.failed.length : 0)), i = n && Gn(r) ? In(r) : "";
			e.notify(`批量换绑已入队 ${t} 个${n ? `，跳过 ${n} 个${i}` : ""}`);
		} else e.notify(String(r.message || `邮箱换绑已入队 · 任务 #${r.task_id || "-"}`));
		i && v({ restoreFocus: !1 }), C(() => e.refreshAccounts(t.context), "换绑已受理，刷新账号失败："), i && !g && !h && Wn(r, t.mode) && C(() => X({
			openTasks: e.openTasks,
			openTask: e.openTask
		}, {
			single: t.mode === "single",
			type: "email_change",
			target: t.mode === "single" ? t.account.email || String(t.account.id) : "",
			result: r
		}), "换绑已受理，打开任务失败：");
	}
	return f(() => {
		g = !0, v();
	}), {
		isOpen: n,
		generation: r,
		mode: i,
		account: a,
		context: o,
		accountIds: s,
		sources: c,
		source: l,
		sourceStatus: u,
		sourceDisabled: m,
		error: d,
		submitting: p,
		openSingle: x,
		openBulk: S,
		close: v,
		submit: w
	};
}
// src/features/accounts/EmailChange.vue?vue&type=script&setup=true&lang.ts
var qn = [
	"aria-hidden",
	"data-account-id",
	"data-account-ids"
], Jn = {
	class: "email-change-dialog",
	role: "document"
}, Yn = { class: "email-change-head" }, Xn = { id: "emailChangeTitle" }, Zn = { id: "emailChangeAccountLabel" }, Qn = {
	class: "email-change-field",
	for: "emailChangeSource"
}, $n = ["disabled"], er = { value: "" }, tr = [
	"value",
	"disabled",
	"title",
	"data-reason"
], nr = ["hidden"], rr = { class: "email-change-foot" }, ir = ["disabled"], ar = /* @__PURE__ */ n({
	__name: "EmailChange",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = z(), o = z(), l = z(), d = !1, f = null;
		function p() {
			let e = f;
			f = null, e?.isConnected && e.focus({ preventScroll: !0 });
		}
		let m = Kn(r.deps, {
			opened(e) {
				f = null, t(() => {
					!d && m.generation.value === e && m.isOpen.value && (o.value?.setCustomValidity(""), r.deps.syncModalScrollLock(), l.value?.focus({ preventScroll: !0 }));
				});
			},
			sourcesReady(e) {
				t(() => {
					!d && m.generation.value === e && m.isOpen.value && o.value?.focus({ preventScroll: !0 });
				});
			},
			closed(e, n, i) {
				f = e ? n : null, t(() => {
					d || m.generation.value !== i || m.isOpen.value || (r.deps.syncModalScrollLock(), p());
				});
			}
		}), { isOpen: g, account: v, accountIds: x, mode: T, sources: D, source: M, sourceStatus: N, sourceDisabled: P, error: F, submitting: I } = m, L = A(() => g.value && T.value === "bulk" ? "批量换绑邮箱" : "换绑邮箱"), R = A(() => g.value ? T.value === "bulk" ? `已选 ${x.value.length} 个账号 · 将按账号分别领取新邮箱` : `账号 #${v.value?.id} · 当前邮箱 ${v.value?.email || "-"}` : ""), V = A(() => N.value === "loading" ? "正在读取邮箱来源…" : N.value === "failed" ? "邮箱来源读取失败" : N.value === "ready" ? "请选择邮箱来源" : "打开弹窗后读取可用来源");
		function H(e) {
			return e || (document.activeElement instanceof HTMLElement ? document.activeElement : null);
		}
		function U(e, t, n = null) {
			return m.openSingle(e, t, H(n));
		}
		function W(e, t = null) {
			return m.openBulk(e, H(t));
		}
		function G(e = {}) {
			m.close(e);
		}
		async function ee() {
			o.value?.setCustomValidity(""), !o.value?.checkValidity() || !M.value || P.value ? (o.value?.setCustomValidity("请选择新邮箱来源"), m.error.value = "请选择新邮箱来源", o.value?.reportValidity(), o.value?.focus()) : await m.submit();
		}
		function K(e) {
			if (!g.value) return;
			if (e.key === "Escape") {
				e.preventDefault(), G();
				return;
			}
			if (e.key !== "Tab") return;
			let t = Array.from(a.value?.querySelectorAll("button, select, [href], [tabindex]:not([tabindex=\"-1\"])") || []).filter((e) => !("disabled" in e && e.disabled) && !e.hidden), n = t[0], r = t.at(-1);
			e.shiftKey && document.activeElement === n ? (e.preventDefault(), r?.focus()) : !e.shiftKey && document.activeElement === r && (e.preventDefault(), n?.focus());
		}
		return document.addEventListener("keydown", K), E(() => {
			d = !0, document.removeEventListener("keydown", K), m.close();
		}), u(() => {
			r.deps.syncModalScrollLock(), p();
		}), n({
			openSingle: U,
			openBulk: W,
			close: G
		}), (e, t) => (i(), C(S, { to: "#accountEmailChangeHost" }, [w("div", {
			ref_key: "modal",
			ref: a,
			id: "emailChangeModal",
			class: b(["email-change-modal", { hidden: !k(g) }]),
			role: "dialog",
			"aria-modal": "true",
			"aria-hidden": !k(g),
			"aria-labelledby": "emailChangeTitle",
			"aria-describedby": "emailChangeNote",
			"data-account-id": k(g) && k(T) === "single" ? String(k(v)?.id) : "",
			"data-account-ids": k(g) && k(T) === "bulk" ? JSON.stringify(k(x).map(Number)) : "",
			onClick: t[3] ||= O((e) => G(), ["self"])
		}, [w("div", Jn, [w("div", Yn, [w("div", null, [
			t[4] ||= w("div", { class: "data-panel-kicker" }, "PROTOCOL OPERATION", -1),
			w("h2", Xn, j(L.value), 1),
			w("p", Zn, j(R.value), 1)
		]), w("button", {
			ref_key: "closeButton",
			ref: l,
			id: "btnCloseEmailChange",
			type: "button",
			class: "account-detail-close",
			"aria-label": "关闭换绑邮箱",
			onClick: t[0] ||= (e) => G()
		}, "×", 512)]), w("form", {
			id: "emailChangeForm",
			class: "email-change-form",
			novalidate: "",
			onSubmit: O(ee, ["prevent"])
		}, [
			w("label", Qn, [
				t[5] ||= w("span", null, "新邮箱来源", -1),
				s(w("select", {
					ref_key: "select",
					ref: o,
					id: "emailChangeSource",
					"onUpdate:modelValue": t[1] ||= (e) => h(M) ? M.value = e : null,
					name: "email_source",
					required: "",
					disabled: k(P),
					"aria-describedby": "emailChangeSourceHelp emailChangeSourceError"
				}, [w("option", er, j(V.value), 1), (i(!0), B(y, null, c(k(D), (e, t) => (i(), B("option", {
					key: `${e.value}:${t}`,
					value: e.value,
					disabled: !e.enabled,
					title: e.reason,
					"data-reason": e.reason
				}, j(e.label) + j(e.enabled ? "" : "（不可用）"), 9, tr))), 128))], 8, $n), [[_, k(M)]]),
				t[6] ||= w("small", { id: "emailChangeSourceHelp" }, "系统会从所选邮箱池自动领取新地址，并读取新邮箱验证码。", -1),
				w("small", {
					id: "emailChangeSourceError",
					class: "email-change-error",
					role: "alert",
					hidden: !k(F)
				}, j(k(F)), 9, nr)
			]),
			t[7] ||= w("div", {
				id: "emailChangeNote",
				class: "email-change-note"
			}, "换绑、Recent Login 和验证码校验全部走协议任务，不会启动浏览器。成功写回后会自动创建一次协议查活任务刷新 AT。", -1),
			w("div", rr, [w("button", {
				id: "btnCancelEmailChange",
				type: "button",
				class: "jobs-tb-btn",
				onClick: t[2] ||= (e) => G()
			}, "取消"), w("button", {
				id: "btnSubmitEmailChange",
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				disabled: k(I)
			}, j(k(I) ? "提交中…" : "开始换绑"), 9, ir)])
		], 32)])], 10, qn)]));
	}
}), or = { class: "c2a-reimport-confirm-head" }, sr = ["disabled"], cr = { class: "c2a-reimport-confirm-body" }, lr = { class: "c2a-reimport-confirm-scope" }, ur = { id: "c2aReimportConfirmCountV2" }, dr = ["hidden"], fr = { class: "c2a-reimport-confirm-foot" }, pr = ["disabled"], mr = ["disabled"], hr = /* @__PURE__ */ n({
	__name: "C2aReimport",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = z(), o = !1, s = 0, c = 0, l;
		function u(e, t) {
			!o && e?.isConnected && typeof e.focus == "function" && (e.focus({ preventScroll: !0 }), l = requestAnimationFrame(() => {
				if (l = void 0, o || c !== t || d.isOpen.value) return;
				let n = e.closest("#accountsMoreActionsV2"), r = n?.open === !1 ? n.querySelector("summary") : e;
				r?.isConnected && r.focus({ preventScroll: !0 });
			}));
		}
		let d = Rn({
			...r.deps,
			beginBusy: (e, t) => {
				if (r.deps.beginBusy) return r.deps.beginBusy(e, t);
				let n = e instanceof HTMLButtonElement ? e : null, i = n?.textContent || "";
				return n && (n.disabled = !0, n.textContent = t), () => {
					n && (n.textContent = i, n.disabled = !1);
				};
			}
		}, { closed: (e, t) => {
			a.value?.open && (++s, a.value.close(t)), t !== "submitted" && u(e, c);
		} }), { isOpen: f, submitting: p, accountIds: m } = d;
		function h(e, n = null) {
			return !a.value || typeof a.value.showModal != "function" ? (r.deps.notify("C2A 同步确认窗口不可用，请刷新页面后重试"), !1) : d.open(e, n) ? (++c, l !== void 0 && (cancelAnimationFrame(l), l = void 0), t(() => {
				!o && f.value && !a.value?.open && a.value?.showModal();
			}), !0) : !1;
		}
		function g(e = "cancel", t = {}) {
			return d.close(e, t.force);
		}
		function _() {
			s ? --s : a.value?.open || d.close(a.value?.returnValue || "cancel", !0);
		}
		function v(e) {
			p.value && e.preventDefault();
		}
		return E(() => {
			o = !0, ++c, l !== void 0 && cancelAnimationFrame(l), d.close("cancel", !0);
		}), n({
			open: h,
			close: g,
			submit: d.submit,
			showResult: d.showResult,
			openTasks: d.openTasks,
			isSubmitting: p
		}), (e, t) => (i(), C(S, { to: "#accountC2aConfirmHost" }, [w("dialog", {
			ref_key: "dialog",
			ref: a,
			onClose: _,
			onCancel: v,
			id: "c2aReimportConfirmModal",
			"aria-labelledby": "c2aReimportConfirmTitle",
			"aria-describedby": "c2aReimportConfirmDescription"
		}, [
			w("div", or, [t[3] ||= w("div", null, [
				w("p", { class: "c2a-reimport-confirm-kicker" }, "本地 AT · 远端账号同步"),
				w("h3", { id: "c2aReimportConfirmTitle" }, "批量同步到 C2A"),
				w("p", { id: "c2aReimportConfirmDescription" }, "查到唯一的同邮箱 C2A 账号时覆盖 AT；未找到时新建账号。")
			], -1), w("button", {
				type: "button",
				class: "c2a-reimport-confirm-close",
				id: "btnCloseC2aReimportV2",
				disabled: k(p),
				onClick: t[0] ||= (e) => g(),
				"aria-label": "关闭 C2A 同步确认窗口"
			}, "×", 8, sr)]),
			w("div", cr, [
				w("p", lr, [
					t[4] ||= V("将为 ", -1),
					w("strong", ur, j(k(m).length), 1),
					t[5] ||= V(" 个已选账号创建同步任务。", -1)
				]),
				t[6] ||= w("section", {
					class: "c2a-reimport-confirm-note",
					"aria-labelledby": "c2aReimportConfirmScopeTitle"
				}, [w("h4", { id: "c2aReimportConfirmScopeTitle" }, "更新范围"), w("ul", null, [w("li", null, "任务执行时读取本地保存的当前 AT；不会刷新本地 AT，也不会重新登录。"), w("li", null, "按完整邮箱匹配 C2A 账号：唯一匹配时覆盖 AT，未找到时新建；同邮箱存在多条账号时不执行覆盖。")])], -1),
				t[7] ||= w("section", {
					class: "c2a-reimport-confirm-note",
					"aria-labelledby": "c2aReimportConfirmSafetyTitle"
				}, [w("h4", { id: "c2aReimportConfirmSafetyTitle" }, "提交安全条件"), w("p", null, "任务写入前会确认 C2A 的“自动移除异常账号”和“自动移除限流账号”都已关闭；无法确认或任一开关开启时，不会发送更新。执行期间请保持两个开关关闭。")], -1),
				t[8] ||= w("section", {
					class: "c2a-reimport-confirm-note c2a-reimport-confirm-note--warning",
					"aria-labelledby": "c2aReimportConfirmSideEffectTitle"
				}, [w("h4", { id: "c2aReimportConfirmSideEffectTitle" }, "C2A 端状态可能变化"), w("p", null, "当前 C2A 通用更新接口会按自身规则清除凭据错误。AT 更新确认后，异常账号可能恢复正常；最终以 C2A 状态和任务回执为准。")], -1),
				w("p", {
					class: "c2a-reimport-confirm-status",
					id: "c2aReimportConfirmStatusV2",
					role: "status",
					"aria-live": "polite",
					"aria-atomic": "true",
					hidden: !k(p)
				}, j(k(p) ? "正在创建 C2A 同步任务…" : ""), 9, dr)
			]),
			w("div", fr, [w("button", {
				type: "button",
				class: "jobs-tb-btn",
				id: "btnCancelC2aReimportV2",
				disabled: k(p),
				onClick: t[1] ||= (e) => g()
			}, "取消", 8, pr), w("button", {
				type: "button",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				id: "btnConfirmC2aReimportV2",
				disabled: k(p),
				onClick: t[2] ||= (...e) => k(d).submit && k(d).submit(...e)
			}, j(k(p) ? "正在提交…" : "提交并入队"), 9, mr)])
		], 544)]));
	}
}), gr = ["hidden"], _r = [
	"data-registration-retry-result",
	"data-registration-retry-task-id",
	"data-registration-retry-run-id",
	"onClick"
], vr = /* @__PURE__ */ n({
	__name: "RegistrationRetryReceipt",
	props: { notify: { type: Function } },
	setup(e, { expose: t }) {
		let n = e, r = T(null), a = z(0), o = !1;
		function s(e) {
			return Array.isArray(e) ? Object.freeze(e.map(s)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, s(t)]))) : e;
		}
		let l = A(() => Array.isArray(r.value?.result.started) ? r.value.result.started : []), u = A(() => Array.isArray(r.value?.result.reused) ? r.value.result.reused : []), d = A(() => Array.isArray(r.value?.result.skipped) ? r.value.result.skipped : []), f = A(() => [...l.value, ...u.value]), p = (e) => e.operation_task_id || e.task_id, m = (e) => p(e) ? e.operation_run_id || e.run_id : void 0, h = (e) => p(e) || e.job_id;
		function _(e, t, n) {
			o || (r.value = {
				result: s(e),
				context: s(t),
				open: n
			}, ++a.value);
		}
		async function v(e = f.value) {
			if (o || !r.value) return;
			let t = r.value.open;
			try {
				await t(s(e));
			} catch (e) {
				o || n.notify?.("注册重跑请求已处理，打开任务失败: " + (e instanceof Error ? e.message : "请求失败"));
			}
		}
		return E(() => {
			o = !0, r.value = null;
		}), t({
			showResult: _,
			openTasks: v
		}), (e, t) => (i(), C(S, { to: "#accountRegistrationReceiptHost" }, [w("div", {
			id: "accountRegistrationRetryResultV2",
			class: "column-filter-summary account-search-summary",
			hidden: !f.value.length && !d.value.length
		}, [f.value.length ? (i(), B("button", {
			key: 0,
			type: "button",
			class: "jobs-tb-btn",
			"data-registration-retry-tasks": "",
			onClick: t[0] ||= (e) => v()
		}, "打开任务中心")) : g("", !0), f.value.length || d.value.length ? (i(), B("details", { key: a.value }, [w("summary", null, "查看注册重跑" + j(d.value.length ? "任务及跳过原因" : "任务"), 1), w("ul", null, [(i(!0), B(y, null, c(f.value, (e, t) => (i(), B("li", { key: `task-${t}` }, [V("账号 #" + j(e.account_id) + " · " + j(t < l.value.length ? "已创建" : "进行中") + " ", 1), w("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-registration-retry-result": t,
			"data-registration-retry-task-id": p(e) || void 0,
			"data-registration-retry-run-id": m(e) || void 0,
			onClick: (t) => v([e])
		}, "查看任务" + j(h(e) ? ` #${h(e)}` : ""), 9, _r)]))), 128)), (i(!0), B(y, null, c(d.value, (e, t) => (i(), B("li", { key: `skipped-${t}` }, "账号 #" + j(e.account_id) + " · " + j(e.reason || e.error || "当前不可重跑"), 1))), 128))])])) : g("", !0)], 8, gr)]));
	}
}), yr = {
	key: 0,
	class: "ac-operation-receipts",
	open: ""
}, br = { class: "ac-operation-receipt-list" }, xr = { class: "ac-operation-receipt-row" }, Sr = { role: "status" }, Cr = ["disabled", "onClick"], wr = ["onClick"], Tr = {
	key: 0,
	class: "ac-operation-receipt-row"
}, Er = ["onClick"], Dr = /*#__PURE__*/ R(/* @__PURE__ */ n({
	__name: "AccountOperationReceipts",
	props: { receipts: {} },
	setup(e) {
		let t = e, n = A(() => t.receipts.entries.value), r = new Intl.DateTimeFormat("zh-CN", {
			month: "numeric",
			day: "numeric",
			hour: "2-digit",
			minute: "2-digit",
			second: "2-digit"
		});
		return (t, a) => n.value.length ? (i(), B("details", yr, [w("summary", null, j(n.value.length) + " 次提交需核对回执", 1), w("ul", br, [(i(!0), B(y, null, c(n.value, (t) => (i(), B("li", { key: t.key }, [w("div", xr, [
			w("strong", null, j(t.label) + " · " + j(t.count) + " 个账号 · " + j(k(r).format(t.submittedAt)), 1),
			w("span", Sr, j(t.message), 1),
			w("button", {
				class: "ac-button",
				type: "button",
				disabled: t.loading,
				onClick: (n) => e.receipts.lookup(t.key)
			}, j(t.loading ? "查询中…" : "查询回执"), 9, Cr),
			w("button", {
				class: "ac-link",
				type: "button",
				onClick: (n) => e.receipts.dismiss(t.key)
			}, "移除此提示", 8, wr)
		]), t.items.length ? (i(), B("div", Tr, [(i(!0), B(y, null, c(t.items, (t) => (i(), B("button", {
			key: `${t.task_id}:${t.run_id}`,
			class: "ac-link",
			type: "button",
			onClick: (n) => e.receipts.open(t)
		}, [V(" 任务 #" + j(t.task_id), 1), t.run_id ? (i(), B(y, { key: 0 }, [V(" · 执行 #" + j(t.run_id), 1)], 64)) : g("", !0)], 8, Er))), 128))])) : g("", !0)]))), 128))])])) : g("", !0);
	}
}), [["__scopeId", "data-v-216648e7"]]), Or = ["aria-busy"], kr = { class: "ac-import-dialog__head" }, Ar = ["disabled"], jr = { class: "ac-import-dialog__body" }, Mr = {
	key: 0,
	class: "ac-import-dialog__error",
	role: "alert"
}, Nr = { class: "ac-import-dialog__field" }, Pr = ["value", "disabled"], Fr = {
	key: 1,
	class: "ac-import-dialog__result",
	"aria-label": "逐行导入结果"
}, Ir = { class: "ac-import-dialog__rows" }, Lr = {
	key: 0,
	class: "ac-import-dialog__reason"
}, Rr = { class: "ac-import-dialog__foot" }, zr = ["disabled"], Br = ["disabled"], Vr = /* @__PURE__ */ n({
	__name: "AccountManualImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, n = z();
		be(n, () => t.owner.state.open, () => t.active);
		let r = {
			imported: "已导入",
			duplicate: "已跳过",
			invalid: "无效"
		}, a = (e) => `is-${e}`, o = (e) => r[e.status] || e.status;
		function s() {
			t.owner.state.busy || t.owner.close();
		}
		return (t, r) => (i(), B(y, null, [w("button", {
			id: "btnOpenAccountImport",
			type: "button",
			class: "ac-button ac-button--primary ac-import-entry",
			onClick: r[0] ||= (...t) => e.owner.open && e.owner.open(...t)
		}, "批量导入账号"), w("dialog", {
			ref_key: "dialog",
			ref: n,
			class: "ac-import-dialog",
			"aria-labelledby": "accountManualImportTitle",
			"aria-describedby": "accountManualImportDescription",
			"aria-busy": e.owner.state.busy,
			onCancel: O(s, ["prevent"]),
			onClick: r[5] ||= (e) => e.target === n.value && s()
		}, [
			w("div", kr, [r[6] ||= w("div", null, [w("h2", { id: "accountManualImportTitle" }, "批量导入账号"), w("p", { id: "accountManualImportDescription" }, "每行一条：邮箱----密码----2FA密钥[----邮箱取码链接]")], -1), w("button", {
				id: "btnCloseAccountImport",
				type: "button",
				class: "ac-button",
				disabled: e.owner.state.busy,
				onClick: r[1] ||= (...t) => e.owner.close && e.owner.close(...t)
			}, "关闭", 8, Ar)]),
			w("div", jr, [
				r[8] ||= w("p", { class: "ac-import-dialog__hint" }, "前三项必填；缺少邮箱取码链接的行会标记为邮箱失效。已有账号和批内重复会跳过。", -1),
				e.owner.state.error ? (i(), B("p", Mr, j(e.owner.state.error), 1)) : g("", !0),
				w("label", Nr, [r[7] ||= w("span", null, "账号内容", -1), w("textarea", {
					"aria-label": "账号内容",
					value: e.owner.state.text,
					disabled: e.owner.state.busy,
					placeholder: "邮箱----密码----2FA密钥----邮箱取码链接",
					autocomplete: "off",
					spellcheck: "false",
					onInput: r[2] ||= (t) => e.owner.update(t.target.value)
				}, null, 40, Pr)]),
				e.owner.state.result?.rows.length ? (i(), B("section", Fr, [w("ul", Ir, [(i(!0), B(y, null, c(e.owner.state.result.rows, (e) => (i(), B("li", { key: `${e.line}-${e.status}` }, [
					w("span", { class: b(["ac-import-dialog__status", a(e.status)]) }, j(o(e)), 3),
					w("span", null, "第 " + j(e.line) + " 行", 1),
					e.reason ? (i(), B("span", Lr, j(e.reason), 1)) : g("", !0)
				]))), 128))])])) : g("", !0)
			]),
			w("div", Rr, [w("button", {
				type: "button",
				class: "ac-button",
				disabled: e.owner.state.busy,
				onClick: r[3] ||= (...t) => e.owner.close && e.owner.close(...t)
			}, "取消", 8, zr), w("button", {
				id: "btnSubmitAccountImport",
				type: "button",
				class: "ac-button ac-button--primary",
				disabled: e.owner.state.busy || !e.owner.state.text.trim(),
				onClick: r[4] ||= (...t) => e.owner.submit && e.owner.submit(...t)
			}, j(e.owner.state.busy ? "导入中…" : "导入账号"), 9, Br)])
		], 40, Or)], 64));
	}
});
// src/features/accounts/useAccountManualImport.ts
function Hr(t, n) {
	let r = e({
		open: !1,
		text: "",
		busy: !1,
		error: "",
		result: null
	}), i = !1, a = !1, o = 0;
	function s() {
		++o, r.text = "", r.error = "", r.result = null;
	}
	function c(e) {
		++o, r.text = e, r.error = "", r.result = null;
	}
	async function l() {
		if (a || r.busy) return;
		let e = r.text;
		if (!e.trim()) {
			r.error = "请粘贴要导入的账号";
			return;
		}
		if (!i || document.hidden || !r.open) return;
		r.busy = !0, r.error = "";
		let s = o;
		try {
			let i = await t.importAccounts(e);
			if (a || s !== o) return;
			r.result = i, r.text = "";
			let c = `账号导入完成：新增 ${i.imported_count} 个，跳过 ${i.duplicate_count} 个，无效 ${i.invalid_count} 行`, l = "";
			try {
				await n.refresh() === !1 && (l = "账号列表刷新失败");
			} catch (e) {
				l = `账号列表刷新失败：${e instanceof Error ? e.message : "未知原因"}`;
			}
			let u = !!l || i.duplicate_count > 0 || i.invalid_count > 0;
			n.notify?.(l ? `${c}；${l}` : c, { tone: u ? "warning" : "success" });
		} catch (e) {
			if (a) return;
			r.error = e instanceof Error ? e.message : "账号导入失败，请稍后重试";
		} finally {
			r.busy = !1;
		}
	}
	function u() {
		a || (s(), r.open = !0);
	}
	function d() {
		r.open = !1, s();
	}
	function f(e) {
		i = e, e || d();
	}
	function p() {
		a = !0, d();
	}
	return {
		state: r,
		update: c,
		submit: l,
		open: u,
		close: d,
		setActive: f,
		dispose: p
	};
}
// src/features/accounts/AccountsPageShell.vue?vue&type=script&setup=true&lang.ts
var Ur = {
	key: 0,
	class: "ac-team-target-banner",
	role: "region",
	"aria-label": "Team 候选选人"
}, Wr = { class: "ac-team-target-banner__info" }, Gr = { class: "ac-team-target-banner__actions" }, Kr = ["disabled"], qr = ["disabled"], Jr = { class: "ac-actions-row" }, Yr = /* @__PURE__ */ n({
	__name: "AccountsPageShell",
	props: {
		adapter: {},
		api: {},
		presentation: {},
		callbacks: {},
		detailApi: {},
		detailPresentation: {},
		syncModalScrollLock: { type: Function },
		actions: {},
		emailChangeDependencies: {},
		c2aDependencies: {},
		initialCapabilities: {}
	},
	setup(e, { expose: t }) {
		let n = e, r = z(), o = z(), s = z(), c = z(), l = z(), u = z(), d = T(), f = T(n.initialCapabilities), p = z(0), h = T({}), _ = z(null), v = z(!1), b = Hr({ importAccounts: async (e) => {
			if (!n.api.importAccounts) throw Error("账号导入接口尚未就绪，请刷新页面后重试");
			return n.api.importAccounts(e);
		} }, {
			refresh: () => N().refreshForImport(),
			notify: (e, t) => n.callbacks.notify?.(e, t)
		}), x = !1, S = 0, D;
		function O() {
			++S, D?.abort(), D = void 0, v.value = !1;
		}
		function M() {
			O(), _.value = null;
		}
		function N() {
			if (!r.value) throw Error("账号列表正在加载，请稍后重试");
			return r.value;
		}
		async function P() {
			if (!_.value || v.value) return;
			let e = N().getActionContext();
			if (!e.accountIds.length) {
				n.callbacks.notify?.("请先选择账号");
				return;
			}
			let t = _.value.team_id, r = window.TeamsPage;
			r?.openJoinFromAccounts ? (M(), await r.openJoinFromAccounts({
				mode: "explicit",
				accountIds: [...e.accountIds],
				expectedEmails: { ...e.expectedEmails },
				targetTeamId: t
			})) : n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
		}
		async function F() {
			if (!x || !_.value || (d.value?.total || 0) < 1 || v.value) return;
			let e = window.TeamsPage;
			if (!e?.openJoinFromAccounts) {
				n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
				return;
			}
			let t = _.value.team_id, r = ++S, i = new AbortController();
			D = i, v.value = !0;
			let a = () => r === S && D === i && x && !i.signal.aborted;
			try {
				let n = N().getActionContext(), r = await H.freezeAccountSelection(t, n.querySnapshot, i.signal);
				if (!a() || _.value?.team_id !== t) return;
				_.value = null, await e.openJoinFromAccounts({
					mode: "selection",
					selectionId: r.selection_id,
					selectionRevision: r.selection_revision,
					selectedCount: r.matched_count,
					targetTeamId: t
				});
			} catch (e) {
				if (!a()) return;
				n.callbacks.notify?.(e instanceof Error ? e.message : "固定筛选名单失败，请稍后重试");
			} finally {
				r === S && (D = void 0, v.value = !1);
			}
		}
		function I() {
			let e = _.value?.team_id;
			M(), e && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: e,
				section: "members"
			});
		}
		function L(e) {
			if (!e.accountIds.length) {
				n.callbacks.notify?.("请先选择账号");
				return;
			}
			let t = _.value?.team_id || null;
			t && M();
			let r = window.TeamsPage;
			r?.openJoinFromAccounts ? r.openJoinFromAccounts({
				mode: "explicit",
				accountIds: [...e.accountIds],
				expectedEmails: { ...e.expectedEmails },
				targetTeamId: t
			}) : n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
		}
		let R = A(() => {
			p.value;
			let e = r.value?.getActionContext(), t = e?.archived === "all", i = e ? Object.fromEntries(ke(t).map((t) => [t.action, n.actions.isPending(t.action, e)])) : {};
			return i.reimportSelectedC2a = c.value?.isSubmitting === !0, {
				selectedCount: d.value?.selectedIds.length || 0,
				archived: d.value?.archived === "only",
				mixedArchive: t,
				pending: i,
				labels: h.value
			};
		});
		async function U(e, t, r = null) {
			let i = n.actions.isSupported(e) ? n.actions.invoke(e, t, r) : n.callbacks.invoke(e, t, r);
			++p.value;
			try {
				await i;
			} finally {
				++p.value;
			}
		}
		let W = {
			...n.callbacks,
			invoke: U,
			onStateChange: (e) => {
				d.value = e, n.callbacks.onStateChange?.(e);
			},
			openDetail: (e, t, n, r) => {
				o.value ? o.value.open(e, t, n, r) : n.release();
			},
			closeConsumers: (e = !0) => {
				o.value?.close(e), n.callbacks.closeConsumers?.(e);
			}
		}, G = {
			notify: (e) => n.callbacks.notify?.(e),
			syncModalScrollLock: () => n.syncModalScrollLock()
		};
		return E(() => {
			x = !1, O(), b.dispose(), n.actions.dispose();
		}), t({
			setVisible: (e) => {
				x = e, e || O(), b.setActive(e), n.actions.setVisible(e), N().setVisible(e);
			},
			setArchived: (e) => N().setArchived(e),
			setAccountView: (e) => N().setViewScope(e),
			enterTeamCandidateMode: (e) => {
				O(), _.value = {
					team_id: String(e.team_id),
					effective_name: String(e.effective_name || "")
				};
			},
			clearTeamCandidateMode: M,
			openTeamJoin: L,
			refresh: () => N().refresh(),
			pollStatuses: () => N().pollStatuses(),
			getAccountSelectionSnapshot: (...e) => N().getAccountSelectionSnapshot(...e),
			getActionContext: (...e) => N().getActionContext(...e),
			getRowSnapshot: (e) => N().getRowSnapshot(e),
			openPlanDetailsConsumer: (e) => N().openPlanDetailsConsumer(e),
			removeAcknowledgedSelection: (e) => N().removeAcknowledgedSelection(e),
			clearSelection: () => N().clearSelection(),
			setPage: (e) => N().setPage(e),
			setSize: (e) => N().setSize(e),
			updateQuery: (...e) => N().updateQuery(...e),
			updateFilters: (...e) => N().updateFilters(...e),
			resetFilters: () => N().resetFilters(),
			resetColumns: () => N().resetColumns(),
			openDetail: (e, t = null) => N().openDetail(e, t),
			closeDetail: (e = !0) => o.value?.close(e),
			isActionSupported: (e) => n.actions.isSupported(e),
			isActionPending: (e) => n.actions.isPending(e, N().getActionContext()),
			invokeAction: U,
			syncToolbarPending: () => {
				++p.value;
			},
			setToolbarBusyLabel: (e, t) => {
				let n = { ...h.value };
				t ? n[e] = t : delete n[e], h.value = n;
			},
			closeMoreMenus: () => N().closeMoreMenus(),
			setCapabilities: (e) => {
				f.value = e;
			},
			refreshQuickActions: () => l.value?.refreshQuickActions(),
			showRegistrationResult: (e, t, n) => u.value?.showResult(e, t, n),
			openEmailChange: (e, t, n = null) => s.value?.openSingle(e, t, n),
			openBulkEmailChange: (e, t = null) => s.value?.openBulk(e, t),
			closeEmailChange: (e = {}) => s.value?.close(e),
			openC2a: (e, t = null) => c.value?.open(e, t),
			closeC2a: (e = "cancel", t = {}) => c.value?.close(e, t),
			submitC2a: () => c.value?.submit(),
			showC2aResult: (e) => c.value?.showResult(e),
			openC2aTasks: (e) => c.value?.openTasks(e)
		}), (t, n) => (i(), B(y, null, [
			m(vn, {
				ref_key: "list",
				ref: r,
				adapter: e.adapter,
				api: e.api,
				presentation: e.presentation,
				callbacks: W
			}, {
				banner: a(() => [_.value && d.value?.visible ? (i(), B("div", Ur, [w("div", Wr, [w("span", null, [
					n[0] ||= V("正在为工作区【", -1),
					w("strong", null, j(_.value.effective_name || `#${_.value.team_id}`), 1),
					n[1] ||= V("】挑选候选账号 · 当前已勾选 ", -1),
					w("strong", null, j(R.value.selectedCount), 1),
					n[2] ||= V(" 个", -1)
				])]), w("div", Gr, [
					w("button", {
						type: "button",
						class: "ac-button",
						disabled: R.value.selectedCount < 1 || v.value,
						onClick: P
					}, " 已选账号下一步 (" + j(R.value.selectedCount) + ") ", 9, Kr),
					w("button", {
						type: "button",
						class: "ac-button",
						disabled: (d.value?.total || 0) < 1 || v.value,
						onClick: F
					}, j(v.value ? "正在固定名单…" : `按当前筛选结果全量加入 (${d.value?.total || 0})`), 9, qr),
					w("button", {
						type: "button",
						class: "ac-link",
						onClick: I
					}, " 退出选人并返回 Team ")
				])])) : g("", !0)]),
				actions: a(() => [w("div", Jr, [m(Ve, {
					ref_key: "toolbar",
					ref: l,
					state: R.value,
					capabilities: f.value,
					"get-context": () => N().getActionContext(),
					invoke: U,
					notify: W.notify,
					"on-clear-selection": () => N().clearSelection()
				}, null, 8, [
					"state",
					"capabilities",
					"get-context",
					"notify",
					"on-clear-selection"
				]), m(Vr, {
					owner: k(b),
					active: k(x)
				}, null, 8, ["owner", "active"])])]),
				feedback: a(() => [e.actions.receipts ? (i(), C(Dr, {
					key: 0,
					receipts: e.actions.receipts
				}, null, 8, ["receipts"])) : g("", !0)]),
				_: 1
			}, 8, [
				"adapter",
				"api",
				"presentation"
			]),
			m(An, {
				ref_key: "drawer",
				ref: o,
				api: e.detailApi,
				presentation: e.detailPresentation,
				callbacks: G
			}, null, 8, ["api", "presentation"]),
			m(ar, {
				ref_key: "emailChange",
				ref: s,
				deps: e.emailChangeDependencies
			}, null, 8, ["deps"]),
			m(hr, {
				ref_key: "c2a",
				ref: c,
				deps: e.c2aDependencies
			}, null, 8, ["deps"]),
			m(vr, {
				ref_key: "registrationReceipt",
				ref: u,
				notify: W.notify
			}, null, 8, ["notify"])
		], 64));
	}
});
// src/api/accounts.ts
function Xr(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function Z(e, t) {
	return typeof e == "number" && Number.isSafeInteger(e) && e >= t;
}
function Zr(e) {
	return Xr(e) && e.ok === !0 && Array.isArray(e.items) && Z(e.total, 0) && Z(e.page, 1) && Z(e.page_size, 1) && Z(e.offset, 0) && Z(e.limit, 1) && typeof e.revision == "string";
}
function Qr() {
	throw new _e("账号查询返回了无效的响应，请刷新后重试。", 200, "account_response_invalid");
}
function $r(e) {
	return Xr(e) && e.ok === !0 && Z(e.imported_count, 0) && Z(e.duplicate_count, 0) && Z(e.invalid_count, 0) && Array.isArray(e.rows) && e.rows.every((e) => Xr(e) && Z(e.line, 1) && (e.status === "imported" || e.status === "duplicate" || e.status === "invalid") && typeof e.reason == "string");
}
function ei() {
	throw new _e("账号导入返回了无效的响应，请重试。", 200, "account_import_response_invalid");
}
function ti(e) {
	return {
		async list(t, n, r, i, a) {
			let o = e.toLegacy(t, {
				paged: "1",
				page: n,
				page_size: r
			});
			a?.includeFacets === !1 && o.set("include_facets", "0");
			let s = await ge(`/api/accounts?${o}`, { signal: i });
			return Zr(s) && s.compact === !0 && Xr(s.facets) && Array.isArray(s.search_terms) || Qr(), s;
		},
		async statuses(t, n, r, i) {
			let a = e.toLegacy(t, {
				paged: "1",
				page: n,
				page_size: r
			});
			a.set("compact", "1");
			let o = await ge(`/api/accounts/plan-check-status?${a}`, { signal: i });
			return Zr(o) && Xr(o.queue) && Array.isArray(o.status_fields) && o.status_fields.every((e) => typeof e == "string") || Qr(), o;
		},
		async planDetails(e, t) {
			if (!/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
			let n = await ge(`/api/accounts/${encodeURIComponent(e)}/plan-details`, { signal: t });
			return Xr(n) && n.ok === !0 && Xr(n.item) && Object.hasOwn(n.item, "account_promotions") && Object.hasOwn(n.item, "promotion_query_snapshot") && Array.isArray(n.item.plan_check_country_results) || Qr(), n;
		},
		async importAccounts(e) {
			let t = await ge("/api/accounts/import", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({ text: e })
			});
			return $r(t) || ei(), t;
		}
	};
}
// src/api/accountDetail.ts
function ni() {
	return { async roxyProfile(e, t) {
		if (!/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
		let n = await ge(`/api/accounts/${encodeURIComponent(e)}/roxy-profile`, { signal: t });
		if (!n || typeof n != "object" || Array.isArray(n) || !("ok" in n) || n.ok !== !0 || !("profile_id" in n) || n.profile_id !== null && typeof n.profile_id != "string" || !("window_name" in n) || n.window_name !== null && typeof n.window_name != "string") throw new _e("账号详情返回了无效的响应，请重新打开详情重试。", 200, "account_response_invalid");
		return {
			ok: !0,
			profile_id: n.profile_id,
			window_name: n.window_name
		};
	} };
}
// src/features/accounts/operationReceipts.ts
var ri = "X-Account-Request-Key", ii = "turb_account_operation_receipts", ai = /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})$/, oi = 1e4;
function si() {
	try {
		let e = JSON.parse(sessionStorage.getItem(ii) || "[]");
		return Array.isArray(e) ? e.filter((e) => e && typeof e == "object" && typeof e.key == "string" && ai.test(e.key) && typeof e.label == "string" && Number.isSafeInteger(e.count) && e.count > 0 && Number.isSafeInteger(e.submittedAt) && e.submittedAt > 0) : [];
	} catch {
		return [];
	}
}
function ci(e) {
	try {
		sessionStorage.setItem(ii, JSON.stringify(e));
	} catch {}
}
function li(e) {
	return {
		...e,
		items: [],
		message: "受理结果未确认，可能已入队。",
		loading: !1
	};
}
function ui(e, t) {
	let n = T(si().map(li)), r = (e, t) => {
		n.value = n.value.map((n) => n.key === e ? {
			...n,
			...t
		} : n);
	};
	function i(e) {
		n.value = n.value.filter((t) => t.key !== e), ci(si().filter((t) => t.key !== e));
	}
	async function a(t, r, a) {
		let o = crypto.randomUUID?.() ?? Array.from(crypto.getRandomValues(/* @__PURE__ */ new Uint8Array(16)), (e) => e.toString(16).padStart(2, "0")).join(""), s = {
			key: o,
			label: t,
			count: r,
			submittedAt: e.now().getTime()
		};
		ci([s, ...si()]);
		let c;
		try {
			let e = new Promise((e, t) => {
				c = setTimeout(() => t(/* @__PURE__ */ Error("等待受理超时")), oi);
			}), t = await Promise.race([a(o), e]);
			return i(o), t;
		} catch (r) {
			if (r instanceof _e && (r.unavailableFeature || r.status >= 400 && r.status < 500 && r.status !== 408)) throw i(o), r;
			n.value = [li(s), ...n.value];
			let a = r instanceof _e ? `。${r.message}` : "";
			e.notify(`${t}受理结果未确认，可在账号页查询回执${a}`);
			return;
		} finally {
			clearTimeout(c);
		}
	}
	async function o(t) {
		let i = n.value.find((e) => e.key === t);
		if (i && !i.loading) {
			r(t, { loading: !0 });
			try {
				let n = await e.request("/api/accounts/operation-receipt", {
					method: "GET",
					cache: "no-store",
					headers: { [ri]: t }
				});
				if (n?.ok !== !0 || typeof n.found != "boolean" || !Array.isArray(n.items) || n.found !== n.items.length > 0) throw Error("回执格式无效");
				let i = n.items.map((e) => ({
					task_id: ve(e.task_id),
					run_id: ye(e.run_id)
				}));
				r(t, {
					items: i,
					message: i.length ? `当前查到 ${i.length} 条任务回执` : "暂未查到任务回执，原请求可能仍在处理中。"
				});
			} catch (e) {
				r(t, { message: `回执查询失败：${e instanceof Error ? e.message : "请稍后再查"}` });
			} finally {
				r(t, { loading: !1 });
			}
		}
	}
	async function s(n) {
		try {
			await t(n.task_id, n.run_id);
		} catch (t) {
			e.notify(`打开任务失败：${t instanceof Error ? t.message : "请稍后重试"}`);
		}
	}
	return {
		submit: a,
		view: {
			entries: x(n),
			lookup: o,
			open: s,
			dismiss: i
		}
	};
}
// src/features/accounts/queuedActions.ts
var di = {
	"plan-check": {
		kind: "plan",
		single: !0,
		error: ""
	},
	checkSelectedPlans: {
		kind: "plan",
		single: !1,
		error: "批量查询失败: "
	},
	"account-live-check": {
		kind: "live",
		single: !0,
		error: "查活失败: "
	},
	checkSelectedLive: {
		kind: "live",
		single: !1,
		error: "查活失败: "
	},
	"account-refresh-token": {
		kind: "token",
		single: !0,
		error: "刷新AT失败: "
	},
	refreshSelectedToken: {
		kind: "token",
		single: !1,
		error: "刷新AT失败: "
	},
	"deactivation-mail-check": {
		kind: "mail",
		single: !0,
		error: "扫描失败: "
	},
	checkSelectedDeactivationMail: {
		kind: "mail",
		single: !1,
		error: "批量扫描失败: "
	}
}, fi = {
	plan: "plan_check",
	live: "live_check",
	token: "token_refresh",
	mail: "deactivation_mail"
}, pi = {
	plan: "查套餐",
	live: "查活",
	token: "刷新 AT",
	mail: "封号邮件扫描"
}, mi = 30, hi = 10, gi = (e) => Object.prototype.hasOwnProperty.call(di, e), _i = (e) => e instanceof Error ? e.message : "请求失败，请稍后重试。";
function vi(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function yi(e) {
	if (e == null) return [];
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	return e.map((e) => {
		if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
		return e;
	});
}
function Q(e) {
	let t = Number(e || 0);
	if (!Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function bi(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return [...new Set(e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
		return Number(e);
	}))];
}
function xi(e) {
	return Array.isArray(e) ? Object.freeze(e.map(xi)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, xi(t)]))) : e;
}
function Si(e, t) {
	return xi({
		accountIds: t.map(String),
		expectedEmails: { ...e.expectedEmails },
		querySnapshot: e.querySnapshot,
		archived: e.archived,
		rowHints: []
	});
}
function Ci(e) {
	let t = [...yi(e.skipped), ...yi(e.failed)].map((e) => String(e.reason || e.error || "").replace(/\s+/g, " ").trim()).filter(Boolean);
	return t.length ? `；${t.slice(0, 3).map((e) => e.length > 80 ? `${e.slice(0, 80)}…` : e).join("；")}${t.length > 3 ? `；另有 ${t.length - 3} 条原因` : ""}` : "";
}
function wi(e, t) {
	let n = e.rowHints.find((e) => String(e.id) === String(t));
	return String(n?.email || e.expectedEmails[String(t)] || "").trim() || String(t);
}
function Ti(e) {
	return Array.isArray(e) ? e.length : 0;
}
function Ei(e, t) {
	let n = Ti(e.started) + Ti(e.queued) + Ti(e.reused), r = Q(e.started_count) + Q(e.queued_count) + Q(e.reused_count);
	return n > 0 || r > 0 || t && (e.accepted === !0 || e.started === !0);
}
function Di(e) {
	let t = Array.isArray(e) ? e.filter((e) => e && typeof e == "object") : [], n = (e) => t.find((t) => t.key === e), r = n("ACCOUNT_AT_REFRESH_DRIVER"), i = String(r?.value || "protocol").trim().toLowerCase(), a = i === "browser_roxy" ? "browser_roxy" : [
		"rust",
		"sentinel_rs",
		"sentinel-rs"
	].includes(i) ? "rust" : "protocol", o = n("ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED")?.value, s = o === !0 || String(o).trim().toLowerCase() === "true", c = String(n("OPENAI_PROTOCOL_VERSION")?.value || "v1").trim().toLowerCase(), l = ["v2", "v3"].includes(c) ? c : "v1", u = r ? a === "browser_roxy" ? "Roxy 指纹浏览器" : a === "rust" ? "Rust sentinel-rs" : `协议刷新（${l}）` : "已保存的刷新驱动";
	return {
		description: a === "protocol" && l === "v3" || a === "rust" ? `使用${u}先复用该账号有效的登录会话；会话失效或尚未保存时，按实际挑战完成密码、2FA 或邮箱验证，核对账号身份并保存最新 accessToken。` : `使用${u}重新登录，按实际挑战完成密码、2FA 或邮箱验证，并保存最新 accessToken。`,
		debugDescription: s ? "Roxy 刷新调试已开启：实际使用 Roxy 时将显示浏览器并全程抓包；失败保留窗口，可从任务日志查看现场并下载 HAR。" : ""
	};
}
function Oi(e, t) {
	let n = /* @__PURE__ */ new Set(), r = /* @__PURE__ */ new Set(), i = ui(e, t.openReceiptTask ?? t.openAccountTaskLog), a, o = !0, s = !1, c = 0, l = (e, t) => di[e]?.single ? JSON.stringify([e, ...t.map(String)]) : e, u = (e) => !s && o && e === c && t.isOwnerActive();
	function d() {
		++c;
		for (let e of [...r]) e();
	}
	function f(n) {
		return u(n) ? new Promise((i) => {
			let a, o = () => {
				t.clearScheduled(a), r.delete(o), i(!1);
			};
			r.add(o), a = e.schedule(() => {
				r.delete(o), i(u(n));
			}, 1500);
		}) : Promise.resolve(!1);
	}
	async function p(e, n, r) {
		let i = {
			ids: e,
			attempts: 0
		};
		if (a?.generation === r) {
			e.length && a.targets.add(i);
			return;
		}
		let o = {
			generation: r,
			targets: new Set(e.length ? [i] : [])
		};
		a = o;
		let s = 0, c = 0;
		try {
			for (await t.pollStatuses(n); o.targets.size && await f(r);) {
				let e = [...o.targets], i = await t.pollStatuses(n);
				if (!u(r)) return;
				++s;
				let a = !1;
				for (let n of e) {
					let e = i ? n.ids.map((e) => t.getRowSnapshot(String(e))).filter((e) => e != null) : [];
					i && !e.length && (a = !0);
					let r = e.length > 0 && e.every((e) => {
						let t = e.deactivation_mail_scan_status;
						return typeof t == "string" && t !== "" && t !== "queued" && t !== "running";
					});
					(++n.attempts >= mi || r) && o.targets.delete(n);
				}
				a && (s - c >= hi || !o.targets.size) && (c = s, await m(() => t.refresh(n), () => u(r)));
			}
		} finally {
			a === o && (a = void 0);
		}
	}
	async function m(t, n = () => !0) {
		try {
			n() && await t();
		} catch (t) {
			n() && e.notify(`请求已处理，但页面更新失败: ${_i(t)}`);
		}
	}
	async function h(r, a, d = null) {
		if (!gi(r)) throw Error(`未支持的账号动作：${r}`);
		if (s || !o || e.canInvoke?.(r, d) === !1) return;
		let f = di[r], h, g, _ = c, v = () => u(_);
		try {
			let o = bi(a);
			if (!o.length) {
				e.notify("请先选择账号");
				return;
			}
			if (f.single && o.length !== 1) throw Error("此操作只能选择一个账号");
			let s = o.length === 1 ? wi(a, o[0]) : "";
			if (h = l(r, o), n.has(h)) {
				h = void 0;
				return;
			}
			n.add(h);
			let c = Si(a, o), u = (t) => {
				g = e.beginBusy?.(r, d, t) || void 0;
			}, y = async (t, n, r) => {
				let i = {}, a = { method: "POST" };
				r && (i[ri] = r), n !== void 0 && (i["Content-Type"] = "application/json", a.body = JSON.stringify(n)), (r || n !== void 0) && (a.headers = i);
				let o = vi(await e.request(t, a));
				if (r && o.ok !== !0) throw Error("服务端响应格式无效");
				return o;
			}, b = (e, t, n) => i.submit(pi[e], o.length, (e) => y(t, n, e));
			if (f.kind === "plan") {
				u("查询中…");
				let n;
				try {
					n = await b("plan", f.single ? "/api/accounts/check-plan" : "/api/accounts/check-plan-bulk", f.single ? { account_id: o[0] } : { account_ids: o });
				} catch (n) {
					e.notify(f.error + _i(n)), f.single && v() && t.pollStatuses(c).catch((t) => {
						v() && e.notify(`套餐状态读取失败: ${_i(t)}`);
					});
					return;
				}
				if (!n) return;
				let r = Q(n.failed_count);
				e.notify(f.single ? String(n.message || "套餐查询已加入后台队列") : `已入队 ${Q(n.started_count)} 个，查询中跳过 ${Q(n.busy_count)} 个${r ? `，入队失败 ${r} 个` : ""}${yi(n.skipped).length ? `，跳过 ${yi(n.skipped).length} 个` : ""}${Ci(n)}`), Ei(n, f.single) && m(() => X({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: fi[f.kind],
					target: s || void 0,
					result: n
				}), v), m(() => t.pollStatuses(c), v);
			} else if (f.kind === "live") {
				let n = t.operationWorkers(), r = f.single ? "确定查活这个账号吗？\n\n只在线验证现有 accessToken，不会发送邮箱验证码，也不会刷新 AT。" : `确定查活选中的 ${o.length} 个账号吗？\n\n只在线验证现有 accessToken，不会发送邮箱验证码，也不会刷新 AT。\n\n并发线程数：${n}`;
				if (!await e.confirm(r)) return;
				u("查活中…");
				let i = await b("live", "/api/accounts/check-live-bulk", {
					account_ids: o,
					driver: t.configuredLiveCheckDriver()
				});
				if (!i) return;
				let a = yi(i.skipped).length, l = Q(i.failed_count);
				e.notify(`查活已入队 ${Q(i.started_count)} 个，忙碌 ${Q(i.busy_count)} 个${l ? `，失败 ${l}` : ""}${a ? `，跳过 ${a}` : ""}（配置驱动：${t.configuredLiveCheckDriver() || "默认"}，实际驱动：${i.live_check_driver || "未知"}）${Ci(i)}`), Ei(i, f.single) && m(() => X({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: fi[f.kind],
					target: s || void 0,
					result: i
				}), v), m(() => t.refresh(c), v), m(() => t.refreshSummary(), v);
			} else if (f.kind === "token") {
				let n = t.operationWorkers(), i = t.fallbackConfig(), a = Array.isArray(i) && i.some((e) => e?.key === "ACCOUNT_AT_REFRESH_DRIVER");
				if (u(a ? "刷新 AT…" : "读取配置…"), !a) try {
					i = await t.readConfig();
				} catch {
					i = t.fallbackConfig();
				}
				let l = Di(i), p = o.length === 1 ? "这个账号" : `选中的 ${o.length} 个账号`;
				if (!await e.confirm(`确定刷新${p}的 AT 吗？\n\n${l.description}${l.debugDescription ? `\n\n${l.debugDescription}` : ""}${o.length > 1 ? `\n\n并发线程数：${n}` : ""}`)) return;
				t.updateBusyLabel?.(r, d, "刷新中…");
				let h = await b("token", "/api/accounts/refresh-token-bulk", { account_ids: o });
				if (!h) return;
				let g = yi(h.skipped).length, _ = Q(h.failed_count);
				e.notify(`刷新AT已入队 ${Q(h.started_count)} 个，忙碌 ${Q(h.busy_count)} 个${_ ? `，失败 ${_}` : ""}${g ? `，跳过 ${g}` : ""}${Ci(h)}`), Ei(h, f.single) && m(() => X({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: fi[f.kind],
					target: s || void 0,
					result: h
				}), v), m(() => t.refresh(c), v), m(() => t.refreshSummary(), v);
			} else if (f.kind === "mail") {
				u("扫描中…");
				let n = await b("mail", f.single ? `/api/accounts/${o[0]}/check-deactivation-mail` : "/api/accounts/check-deactivation-mail-bulk", f.single ? void 0 : { account_ids: o });
				if (!n) return;
				let r = Q(n.started_count);
				e.notify(f.single ? "封号邮件扫描已入队；不会刷新 AT" : `已入队 ${r} 个，跳过 ${Q(n.skipped_count)} 个；不会刷新 AT${Ci(n)}`), Ei(n, f.single) && m(() => X({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: fi[f.kind],
					target: s || void 0,
					result: n
				}), v);
				let i = new Set(r ? yi(n.started).map((e) => String(e.id ?? e.account_id)) : []), a = f.single ? o : o.filter((e) => i.has(String(e)));
				m(() => p(a, c, _), v);
			}
		} catch (t) {
			e.notify(f.error + _i(t));
		} finally {
			h && n.delete(h), g?.();
		}
	}
	return {
		isSupported: gi,
		invoke: h,
		receipts: i.view,
		isPending: (e, t) => n.has(l(e, t.accountIds)),
		setVisible(e) {
			o = e, e || d();
		},
		dispose() {
			s = !0, d();
		}
	};
}
// src/features/accounts/setupActions.ts
var ki = {
	password: {
		label: "补密码",
		type: "password_setup"
	},
	twofa: {
		label: "补 2FA",
		type: "twofa_setup"
	},
	password_change: {
		label: "修改密码",
		type: "password_change"
	},
	password_reset: {
		label: "重置密码",
		type: "password_reset_required"
	},
	twofa_change: {
		label: "修改 2FA",
		type: "twofa_change"
	},
	complete: {
		label: "补全账号",
		type: "account_completion"
	}
}, Ai = {
	addPasswordSelectedAccounts: "password",
	addTwofaSelectedAccounts: "twofa",
	changePasswordSelectedAccounts: "password_change",
	resetPasswordSelectedAccounts: "password_reset",
	changeTwofaSelectedAccounts: "twofa_change",
	completeSelectedAccounts: "complete"
}, ji = /* @__PURE__ */ new Set([
	"account-setup",
	"setupSelectedAccounts",
	"codex-stop",
	"codex-reset-retrying",
	"codex-retry",
	"stopSelectedCodex",
	"retrySelectedCodex",
	"uploadSelectedCodexSub2",
	"account-registration-retry",
	"retryAccountRegistration"
]), Mi = (e, t) => Object.prototype.hasOwnProperty.call(e, t);
function Ni(e) {
	let t = e.indexOf(":");
	return t < 0 ? {
		name: e,
		value: ""
	} : {
		name: e.slice(0, t),
		value: e.slice(t + 1)
	};
}
function Pi(e) {
	let { name: t, value: n } = Ni(e);
	return t === "account-action" ? Mi(ki, n) : t === "account-registration-task" ? /^[1-9]\d*$/.test(n) : !e.includes(":") && (ji.has(t) || Mi(Ai, t));
}
function Fi(e, t = !1) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let n = e;
	if (t && n.ok === !1) throw Error(typeof n.error == "string" ? n.error : "请求失败");
	return n;
}
function Ii(e) {
	if (e == null) return [];
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	return e.map((e) => Fi(e));
}
function $(e) {
	let t = Number(e || 0);
	if (!Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function Li(e) {
	return Array.isArray(e) ? Object.freeze(e.map(Li)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, Li(t)]))) : e;
}
function Ri(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return Li({
		accountIds: [...new Set(e.accountIds.map((e) => {
			if (typeof e != "string" || !/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
			return e;
		}))],
		expectedEmails: e.expectedEmails,
		querySnapshot: e.querySnapshot,
		archived: e.archived,
		rowHints: e.rowHints
	});
}
function zi(e) {
	let t = Ii(e.started), n = Ii(e.reused), r = Ii(e.skipped);
	return Li({
		started: t,
		reused: n,
		skipped: r,
		started_count: $(e.started_count ?? t.length),
		reused_count: $(e.reused_count ?? n.length),
		skipped_count: $(e.skipped_count ?? r.length)
	});
}
function Bi(e) {
	return `注册重跑：已创建 ${e.started_count} 个，进行中 ${e.reused_count} 个，跳过 ${e.skipped_count} 个`;
}
var Vi = {
	registration: "registration",
	registration_resume: "registration_resume",
	codex: "codex_retry",
	twofa: "account_setup_retry",
	plan_check: "plan_check"
};
function Hi(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : null;
}
function Ui(e) {
	return ["skipped", "failed"].some((t) => Array.isArray(e[t]) && e[t].length > 0 || Number(e[`${t}_count`] || 0) > 0) ? In(e) : "";
}
function Wi(e, t = [
	"started",
	"queued",
	"reused"
], n = !1) {
	let r = Hi(e);
	return r ? jn(e) ? !0 : t.some((e) => Array.isArray(r[e]) && r[e].length > 0) || t.some((e) => Number(r[`${e}_count`] || 0) > 0) || r.accepted === !0 && n : !1;
}
function Gi(e) {
	let t = Hi(e);
	if (!t) return [];
	let n = [t.retry_action, ...["started", "reused"].flatMap((e) => Array.isArray(t[e]) ? t[e].map((e) => Hi(e)?.retry_action) : [])];
	return [...new Set(n.filter((e) => typeof e == "string" && e in Vi).map((e) => Vi[e]))];
}
function Ki(e, t, n) {
	let r = Hi(e);
	if (!n) return r?.registration_resume ? "registration_resume" : t;
	let i = Array.isArray(r?.started) ? r.started : [], a = /* @__PURE__ */ new Set();
	return i.length ? (i.some((e) => Hi(e)?.registration_resume) && a.add("registration_resume"), i.some((e) => !Hi(e)?.registration_resume) && a.add(t)) : Number(r?.started_count || 0) > 0 && a.add(t), [...a].join(",");
}
var qi = (e) => e instanceof Error ? e.message : "请求失败，请稍后重试。", Ji = (e) => e === "account-registration-retry" || e === "retryAccountRegistration", Yi = (e) => e.startsWith("account-") || e.startsWith("codex-");
function Xi(e, t) {
	let n = /* @__PURE__ */ new Set(), r = /* @__PURE__ */ new Set(), i = (e, t) => Yi(Ni(e).name) ? JSON.stringify([e, ...t]) : e;
	async function a(e, n) {
		let r = e.length === 1 ? e[0] : void 0, i = r && n.rowHints.find((e) => String(e.id) === String(r.account_id)), a = jn(r);
		await t.openTasks({
			filters: { target: r?.email || i?.email || (r ? n.expectedEmails[String(r.account_id)] || String(r.account_id ?? "") : "") || "" },
			taskId: a?.taskId,
			runId: a?.runId ?? null
		}), !a && r?.job_id && await t.openLog(ve(r.job_id));
	}
	async function o(t) {
		try {
			await t();
		} catch (t) {
			e.notify(`请求已处理，但页面更新失败: ${qi(t)}`);
		}
	}
	function s(e, n) {
		n && Wi(n.result, n.type === "sub2api_manual_upload" ? ["queued"] : void 0, n.single) && o(() => X(t, n)), o(() => t.refresh(e));
	}
	async function c(c, l, u = null) {
		if (!Pi(c)) throw Error(`未支持的账号动作：${Ni(c).name}`);
		if (e.canInvoke?.(c, u) === !1) return;
		let { name: d, value: f } = Ni(c), p = d === "account-action" ? f : Mi(Ai, d) ? Ai[d] : void 0, m = p ? ki[p] : void 0, h, g, _ = [], v = !1, y = m ? `${m.label}失败: ` : d.includes("setup") || d === "setupSelectedAccounts" ? "补齐账号配置失败: " : d === "codex-stop" ? "停止失败: " : d === "codex-reset-retrying" ? "重置失败: " : d === "codex-retry" ? "触发补跑失败: " : d === "stopSelectedCodex" ? "停止选中补跑失败: " : d === "retrySelectedCodex" ? "批量补跑失败: " : d === "uploadSelectedCodexSub2" ? "批量上传 sub2 失败: " : "注册重跑提交失败: ";
		try {
			let y = Ri(l), b = y.accountIds.map(Number), x = b[0];
			if (!b.length) {
				e.notify("请先选择账号");
				return;
			}
			if (Yi(d) && b.length !== 1) throw Error("此操作只能选择一个账号");
			let S = y.rowHints.find((e) => String(e.id) === String(x)), C = y.expectedEmails[String(x)] || S?.email || "", w = S?.email || C || `账号 #${x}`;
			if (d === "account-registration-task") {
				await a([{
					account_id: x,
					email: C,
					job_id: ve(f)
				}], y);
				return;
			}
			if (Ji(d) && y.accountIds.some((e) => r.has(e))) {
				e.notify("所选账号的注册重跑正在提交，请稍后查看结果");
				return;
			}
			if (h = i(c, y.accountIds), n.has(h)) {
				h = void 0;
				return;
			}
			n.add(h), Ji(d) && (_ = y.accountIds, _.forEach((e) => r.add(e)));
			let T;
			if (T = d === "account-setup" ? `补齐账号配置？\n\n${w}\n\n只执行账号密码、套餐查询和 Authenticator 2FA，不执行 Codex 授权。` : d === "setupSelectedAccounts" ? `确定补齐选中的 ${b.length} 个账号配置吗？\n\n只执行：账号密码、套餐查询、Authenticator 2FA。\n不会执行 Codex 授权。` : m ? Yi(d) ? `${m.label}？\n\n${w}` : `确定${m.label}选中的 ${b.length} 个账号吗？` : d === "codex-stop" ? `确定停止该账号的 Codex 补跑吗？\n\n${C}\n\n会发送停止信号并将状态标记为“已停止”。` : d === "codex-reset-retrying" ? `确定重置该账号的 Codex「补跑中」状态吗？\n\n${C}\n\n重置后状态会变为“失败”，可再次点击“补跑 Codex”。` : d === "codex-retry" ? `重新跑 Codex 授权？\n\n${C}\n\n按实际验证要求使用邮箱 OTP（自动收）。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑会在后台进行，完成后状态自动更新。` : d === "stopSelectedCodex" ? `确定停止选中的 ${b.length} 个账号的 Codex 补跑吗？\n\n会向正在补跑的任务发送停止信号，并将状态标记为“已停止”；未在补跑的账号会自动跳过。` : d === "retrySelectedCodex" ? `批量补跑选中的 ${b.length} 个账号 Codex 授权？\n\n并发线程数：${t.operationWorkers()}\n\n按实际验证要求使用邮箱 OTP。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑中和已废号账号会自动跳过。` : d === "uploadSelectedCodexSub2" ? `确定上传选中的 ${b.length} 个账号的 Codex OAuth 凭证到 sub2api 吗？\n\n未完成 Codex OAuth 的账号会自动跳过。` : `确定为${b.length === 1 ? `账号 #${x}` : `选中的 ${b.length} 个账号`}${b.length === 1 && S?.registration_retry?.label || "重跑原注册任务"}吗？\n\n复用原注册记录，按当前进度重跑或补齐缺失步骤。正在执行、已完成或没有原任务的账号会显示对应结果。`, !await e.confirm(T)) return;
			g = e.beginBusy?.(c, u, Ji(d) ? "提交中…" : d === "uploadSelectedCodexSub2" ? "提交上传…" : void 0) || void 0;
			let E = async (t, n) => {
				let r = Fi(await e.request(t, {
					method: "POST",
					headers: { "Content-Type": "application/json" },
					body: JSON.stringify(n)
				}), !0);
				return v = !0, r;
			};
			if (d === "account-setup" || d === "setupSelectedAccounts") {
				let t = d === "account-setup", n = await E(t ? `/api/accounts/${x}/setup` : "/api/accounts/setup-bulk", t ? {} : { account_ids: b }), r = Ii(n.skipped).length;
				e.notify(t ? String(n.message || "已开始补齐账号配置") : (r ? `已开始补齐 ${$(n.started_count)} 个，跳过 ${r} 个` : `已开始补齐 ${$(n.started_count)} 个账号配置`) + Ui(n)), s(y, {
					single: t,
					target: t ? w : "",
					type: "account_setup_retry",
					result: n
				});
			} else if (p && m) {
				let t = d === "account-action", n = await E(t ? `/api/accounts/${x}/action` : "/api/accounts/action-bulk", t ? { action: p } : {
					account_ids: b,
					action: p
				}), r = Ii(n.skipped).length;
				e.notify(t ? String(n.message || `${m.label}已入队`) : (r ? `已开始 ${$(n.started_count)} 个，跳过 ${r} 个` : String(n.message || `${m.label}已入队`)) + Ui(n));
				let i = Ki(n, m.type, !t);
				s(y, i ? {
					single: t,
					target: t ? w : "",
					type: i,
					result: n
				} : void 0);
			} else if (d.startsWith("codex-")) {
				let t = await E(`/api/codex/${d === "codex-stop" ? "stop" : d === "codex-reset-retrying" ? "reset-retrying" : "retry"}`, d === "codex-reset-retrying" ? {
					email: C,
					status: "failed"
				} : { email: C });
				e.notify(String(t.message || (d === "codex-stop" ? "已发送停止信号" : d === "codex-reset-retrying" ? "已重置补跑状态" : "已开始补跑"))), s(y, d === "codex-retry" ? {
					single: !0,
					target: C,
					type: "codex_retry",
					result: t
				} : void 0);
			} else if (d === "stopSelectedCodex" || d === "retrySelectedCodex") {
				let t = d === "stopSelectedCodex", n = await E(`/api/codex/${t ? "stop" : "retry"}-bulk`, { account_ids: b }), r = Ii(n.skipped).length;
				e.notify(t ? `已停止 ${$(n.stopped_count)} 个${r ? `，跳过 ${r} 个` : ""}` : (r ? `已开始 ${$(n.started_count)} 个，跳过 ${r} 个` : String(n.message || "已开始批量补跑")) + Ui(n)), s(y, t ? void 0 : {
					single: !1,
					target: "",
					type: "codex_retry",
					result: n
				});
			} else if (d === "uploadSelectedCodexSub2") {
				let n = await E("/api/accounts/codex/upload-sub2-bulk", { account_ids: b }), r = $(n.skipped_count ?? Ii(n.skipped).length) + $(n.failed_count ?? Ii(n.failed).length), i = r ? In(n) : "";
				n.accepted ? (e.notify(`手动上传已入队 ${$(n.queued_count ?? Ii(n.queued).length)} 个，未入队 ${r} 个，请在任务中心查看结果${i}`), s(y, {
					single: !1,
					type: "sub2api_manual_upload",
					result: n
				})) : (e.notify(`已上传 ${$(n.uploaded_count)} 个${r ? `，跳过/失败 ${r} 个${i}` : ""}`), await o(() => t.pollStatuses(y)));
			} else if (Ji(d)) {
				let n = await E(b.length === 1 ? `/api/accounts/${x}/registration-retry` : "/api/accounts/registration-retry-bulk", b.length === 1 ? {} : { account_ids: b }), r = zi(n), i = Yi(d);
				if (e.notify(Bi(r) + (i ? "" : Ui(n))), i && t.showRegistrationResult(r, y, (e) => a(e, y)), i) {
					if ((r.started[0] || r.reused[0]) && Wi(r)) {
						let e = Gi(n)[0] || "registration";
						await o(() => X(t, {
							single: !0,
							target: C,
							type: e,
							result: n
						}));
					}
				} else {
					let e = Gi(n);
					e.length && Wi(r) ? await o(() => X(t, {
						single: !1,
						type: e.join(","),
						result: n
					})) : Wi(r) && await o(() => X(t, {
						single: !1,
						type: "registration",
						result: n
					}));
				}
				await t.refresh(y);
			}
		} catch (t) {
			v && (y = Ji(d) ? "注册重跑请求已处理，页面更新失败: " : "请求已处理，但页面更新失败: "), e.notify(y + qi(t));
		} finally {
			h && n.delete(h), _.forEach((e) => r.delete(e)), g?.();
		}
	}
	return {
		isSupported: Pi,
		invoke: c,
		isPending: (e, t) => Ji(Ni(e).name) ? t.accountIds.some((e) => r.has(e)) : n.has(i(e, t.accountIds))
	};
}
// src/features/accounts/localMutations.ts
var Zi = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败，请稍后重试。";
function Qi(e) {
	let t = e.indexOf(":");
	return {
		name: t < 0 ? e : e.slice(0, t),
		value: t < 0 ? void 0 : e.slice(t + 1)
	};
}
function $i(e) {
	let { name: t, value: n } = Qi(e);
	return ["account-archive", "account-email-invalid"].includes(t) ? n === "0" || n === "1" : t === "setAccountsEmailInvalid" ? n === void 0 || n === "0" || n === "1" : n === void 0 && [
		"account-delete",
		"account-restore",
		"archiveSelectedAccounts",
		"restoreSelectedAccounts",
		"deleteSelectedAccounts",
		"deleteDeactivatedAccounts"
	].includes(t);
}
function ea(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function ta(e) {
	let t = Number(e);
	if (e == null || e === "" || typeof e == "boolean" || !Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function na(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return [...new Set(e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
		return Number.isSafeInteger(Number(e)) ? Number(e) : e;
	}))];
}
function ra(e, t) {
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	let n = new Set(t.map(String));
	return [...new Set(e.map((e) => ea(e).id).filter((e) => (typeof e == "number" && Number.isSafeInteger(e) || typeof e == "string") && n.has(String(e))).map(String))];
}
function ia(e) {
	let t = /* @__PURE__ */ new Set();
	function n(e, t) {
		return e.startsWith("account-") ? JSON.stringify([e, ...t.accountIds]) : e === "restoreSelectedAccounts" ? "archiveSelectedAccounts" : Qi(e).name;
	}
	async function r(t, n, r = !1) {
		if ([
			"/api/accounts/archive-bulk",
			"/api/accounts/delete-bulk",
			"/api/accounts/note-bulk",
			"/api/accounts/email-invalid-bulk"
		].includes(t)) {
			let r = await xe(e.request, t, n, { onAccepted: (t) => e.notify(`批量命令已受理，正在执行（命令 ${t.command_id}）`) });
			return ea(Se(r, "accounts", t.endsWith("/delete-bulk") ? "delete" : "update"));
		}
		let i = r ? new AbortController() : void 0, a = i ? setTimeout(() => i.abort(), 3e4) : void 0;
		try {
			return ea(await e.request(t, {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify(n),
				...i ? { signal: i.signal } : {}
			}));
		} finally {
			a !== void 0 && clearTimeout(a);
		}
	}
	async function i(t, n, r) {
		let i = (await Promise.allSettled([Promise.resolve().then(() => e.refresh(t)), ...n ? [Promise.resolve().then(() => e.refreshSummary())] : []])).find((e) => e.status === "rejected");
		i && e.notify(`${r ? "操作已处理，" : ""}页面刷新失败: ${Zi(i.reason)}`);
	}
	async function a(a, o, s = null) {
		if (!$i(a)) throw Error(`未支持的账号动作：${Qi(a).name}`);
		if (e.canInvoke?.(a, s) === !1) return;
		let { name: c, value: l } = Qi(a), u = c === "deleteDeactivatedAccounts", d = c === "account-email-invalid" || c === "setAccountsEmailInvalid", f, p, m = !1, h = !1, g = !1, _ = u ? "删除请求失败，请刷新核实：" : d ? "更新邮箱失效标记失败: " : c === "account-restore" ? "恢复账号失败: " : c === "deleteSelectedAccounts" ? "批量删除失败: " : "删除失败: ";
		try {
			let i = u ? [] : na(o), v = o.archived;
			if (!u && !i.length) {
				e.notify("请先选择账号");
				return;
			}
			if (c.startsWith("account-") && i.length !== 1) throw Error("此操作只能选择一个账号");
			if (f = n(a, o), t.has(f)) {
				f = void 0;
				return;
			}
			t.add(f);
			let y = i[0], b = u ? void 0 : o.rowHints.find((e) => String(e.id) === String(y)), x = u ? "" : o.expectedEmails[String(y)] || b?.email || "";
			if (d) {
				if (i.length > 500) {
					e.notify("单次最多操作 500 个账号");
					return;
				}
				let t = {};
				for (let n of i) {
					let r = o.expectedEmails[String(n)];
					if (!r) {
						e.notify("部分账号缺少邮箱快照，请重新勾选后操作");
						return;
					}
					t[String(n)] = r;
				}
				let n = l !== "0", c = "";
				if (n) {
					let t = await e.prompt(`为 ${i.length} 个账号标记邮箱失效，请填写原因（最多 300 字）`, "用户确认邮箱失效");
					if (t === null) return;
					if (c = t.trim() || "用户确认邮箱失效", c.length > 300) {
						e.notify("邮箱失效原因最多 300 字");
						return;
					}
				} else if (!await e.confirm(`确定解除 ${i.length} 个账号的邮箱失效标记？\n\n仅清除本地标记，邮箱可用性仍需确认。`)) return;
				p = e.beginBusy?.(a, s, "更新中…") || void 0, m = !0;
				let u = await r("/api/accounts/email-invalid-bulk", {
					account_ids: i,
					invalid: n,
					reason: c,
					expected_emails: t
				}), d = ta(u.updated_count), f = Array.isArray(u.skipped) ? u.skipped.length : 0;
				if (h = !0, Array.isArray(u.items)) {
					let t = ra(u.updated, i);
					t.length && e.removeAcknowledgedSelection(t, o);
				}
				e.notify(`${n ? "已标记邮箱失效" : "已清除本地邮箱失效标记"} ${d} 个${f ? `，跳过 ${f} 个（邮箱可能已变更）` : ""}`);
			} else if (u) {
				if (![
					"0",
					"only",
					"all"
				].includes(v)) throw Error("归档范围无效");
				let { plus_scope: t, team_scope: n } = o.querySnapshot, i = ne(v, t, n);
				if (!await e.confirm(`确定删除「${oe(v, t, n)}」范围内全部已废账号？\n\n不限当前页，不受勾选、搜索或其他筛选影响。仅删除本地账号记录，保留邮箱池和操作历史。此操作不可撤销。`)) return;
				p = e.beginBusy?.(a, s) || void 0, m = !0, g = !0;
				let c = ta((await r("/api/accounts/delete-deactivated", i, !0)).deleted_count);
				h = !0, e.clearSelection(o), e.notify(`已删除 ${c} 个已废账号`);
			} else if (c === "account-restore") {
				if (![
					"account_status",
					"codex_status",
					"codex_credential_state"
				].some((e) => String(b?.[e] || "").toLowerCase() === "deactivated")) {
					e.notify("当前账号没有本地停用标记，无需恢复");
					return;
				}
				if (!await e.confirm(`确定恢复账号 #${y}？\n\n已确认 OpenAI 恢复访问权限后，解除本地停用标记；历史封禁记录保留，AT 和 Codex 凭证需要重新验证。`)) return;
				p = e.beginBusy?.(a, s, "恢复中…") || void 0, m = !0;
				let t = await r(`/api/accounts/${y}/restore`, { reason: "已收到 OpenAI 恢复访问通知" });
				if (String(t.id) !== String(y)) throw Error("服务端未确认账号恢复结果");
				h = !0, g = !0, e.notify(typeof t.message == "string" && t.message ? t.message : "已解除本地停用标记，请刷新 AT 重新验证");
			} else {
				let t = !c.startsWith("account-"), n = [
					"account-archive",
					"archiveSelectedAccounts",
					"restoreSelectedAccounts"
				].includes(c), u = t ? c === "archiveSelectedAccounts" && v !== "only" : l === "1", d = n ? u ? "归档" : "恢复" : "删除";
				_ = `${t ? "批量" : ""}${d}失败: `;
				let f = "会从本地账号列表、注册成功邮箱和 token 文件中移除。";
				if (n && (f = u ? "归档后可在「归档账号」查看。" : "恢复后会按当前套餐和 Team 归属显示。"), !await e.confirm(t ? `确定${d}选中的 ${i.length} 个账号吗？\n\n${f}` : `确定${d}账号 #${y}？\n\n${x}\n\n${f}`)) return;
				p = e.beginBusy?.(a, s, n ? `${d}中…` : void 0) || void 0, m = !0;
				let b = await r(t ? `/api/accounts/${n ? "archive" : "delete"}-bulk` : `/api/accounts/${y}/${n ? "archive" : "delete"}`, t ? {
					account_ids: i,
					...n ? { archived: u } : {}
				} : n ? { archived: u } : {}), S, C;
				if (t) {
					S = ra(b[n ? "updated" : "deleted"], i);
					let e = ta(b[n ? "updated_count" : "deleted_count"]), t = Array.isArray(b.skipped) ? b.skipped.length : 0;
					C = `已${d} ${e} 个${t ? `，跳过 ${t} 个` : ""}`;
				} else {
					if (b[n ? "updated" : "deleted"] !== !0 || (n || b.id !== void 0) && String(b.id) !== String(y)) throw Error("服务端未确认账号操作结果");
					S = [String(y)], C = n ? u ? "账号已归档" : "账号已恢复" : "账号已删除";
				}
				h = !0, g = !0, S.length && e.removeAcknowledgedSelection(S, o), e.notify(C);
			}
		} catch (t) {
			e.notify(t instanceof Ce ? t.message : `${h ? "操作已处理，页面更新失败: " : _}${Zi(t)}`);
		} finally {
			(h || u && m) && await i(o, g || u, h);
			try {
				m && e.selectionChanged?.(o);
			} finally {
				try {
					p?.();
				} finally {
					f && t.delete(f);
				}
			}
		}
	}
	return {
		isSupported: $i,
		invoke: a,
		isPending: (e, r) => t.has(n(e, r))
	};
}
// src/features/accounts/actions.ts
var aa = {
	copySelectedAccountTokens: {
		field: "access_token",
		empty: "选中账号没有可复制 Token",
		success: (e) => `已复制 ${e} 个 Token`,
		error: "复制失败: "
	},
	copySelectedAccountLines: {
		field: "account_credentials_line",
		empty: "选中账号没有可复制整行",
		success: (e) => `已复制 ${e} 行`,
		error: "复制失败: "
	},
	copySelectedAccountEmails: {
		field: "email",
		empty: "选中账号没有可复制的邮箱",
		success: (e) => `已复制 ${e} 个邮箱`,
		error: "复制邮箱失败: ",
		feedback: !1,
		copyFailed: "复制邮箱失败"
	},
	copySelectedAccountPasswords: {
		field: "account_password_line",
		empty: "选中账号均未在本地保存密码",
		success: (e) => `已复制 ${e} 个账号密码；本地未保存密码的账号已跳过`,
		error: "复制密码失败: "
	},
	copySelectedAccountTotpSecrets: {
		field: "totp_secret",
		empty: "选中账号没有已设置的 2FA 密钥",
		success: (e) => `已复制 ${e} 个 2FA 密钥；未设置 2FA 的账号已跳过`,
		error: "复制 2FA 失败: "
	}
}, oa = {
	copy_line: "账号整行已复制",
	chatgpt_session: "ChatGPT session 已复制",
	account_password: "账号密码已复制",
	totp_secret: "TOTP 密钥已复制",
	access_token: "Token 已复制",
	manual_import_line: "手动导入资料已复制"
}, sa = {
	downloadSelectedAccountTxt: "生成 TXT 失败: ",
	downloadSelectedAccountSessions: "下载 Session 失败: ",
	downloadSelectedCpa: "下载 CPA 失败: "
}, ca = (e, t) => Object.prototype.hasOwnProperty.call(e, t);
function la(e) {
	let t = e.indexOf(":");
	return t < 0 ? {
		name: e,
		value: "",
		hasValue: !1
	} : {
		name: e.slice(0, t),
		value: e.slice(t + 1),
		hasValue: !0
	};
}
function ua(e) {
	let { name: t, value: n, hasValue: r } = la(e);
	return t === "account-copy-secret" ? r && ca(oa, n) : !r && (t === "account-totp-copy" || ca(aa, t) || ca(sa, t));
}
function da(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function fa(e) {
	if (!e) return "";
	if (typeof e != "string") throw Error("服务端响应格式无效");
	return e;
}
function pa(e) {
	let t = Number(e || 0);
	if (!Number.isFinite(t) || !Number.isInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function ma(e) {
	if (e.download_url == null || e.download_url === "") throw Error("服务端未返回下载地址");
	if (typeof e.download_url != "string" || e.filename != null && typeof e.filename != "string") throw Error("服务端响应格式无效");
	if (!e.download_url.trim()) throw Error("服务端未返回下载地址");
	return {
		url: e.download_url,
		filename: e.filename || ""
	};
}
function ha(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	let t = e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
		return Number(e);
	});
	return Object.freeze([...new Set(t)]);
}
function ga(e) {
	return e instanceof Error ? e.message : "请求失败，请稍后重试。";
}
function _a(e) {
	let t = e.queued ? Oi(e, e.queued) : void 0, n = e.setup ? Xi(e, e.setup) : void 0, r = e.local ? ia({
		...e.local,
		request: e.request,
		notify: e.notify,
		confirm: e.confirm,
		canInvoke: e.canInvoke,
		beginBusy: e.beginBusy
	}) : void 0, i = /* @__PURE__ */ new Set(), a = (e, t) => e.startsWith("account-") ? JSON.stringify([e, ...t.map(String)]) : e, o = async (t, n) => da(await e.request(t, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(n)
	}));
	async function s(e, t) {
		let n = await o("/api/accounts/secret-bulk", {
			account_ids: e,
			field: t
		});
		if (!Array.isArray(n.values)) throw Error("服务端响应格式无效");
		return n.values.map((e) => fa(da(e).value)).filter(Boolean);
	}
	async function c(c, l, u = null) {
		if (t?.isSupported(c)) return t.invoke(c, l, u);
		if (n?.isSupported(c)) return n.invoke(c, l, u);
		if (r?.isSupported(c)) return r.invoke(c, l, u);
		if (!ua(c)) throw Error(`未支持的账号动作：${la(c).name}`);
		if (e.canInvoke?.(c, u) === !1) return;
		let { name: d, value: f } = la(c), p = ca(aa, d) ? aa[d] : void 0, m = p?.error ?? sa[d] ?? (d === "account-totp-copy" ? "复制验证码失败: " : "复制失败: "), h, g, _ = !1, v = () => {
			h && i.delete(h);
			let e = g;
			g = void 0, e?.();
		};
		try {
			let t = ha(l);
			if (!t.length) {
				e.notify("请先选择账号");
				return;
			}
			if (d.startsWith("account-") && t.length !== 1) throw Error("此操作只能选择一个账号");
			if (h = a(c, t), i.has(h)) {
				h = void 0;
				return;
			}
			if (i.add(h), d === "downloadSelectedCpa" && !await e.confirm(`确定从 CPA 下载选中的 ${t.length} 个账号的 CPA/Codex JSON 吗？\n\n会按账号邮箱匹配 CPA auth-files，成功的文件会打包成 ZIP，缺失文件会写入 manifest 错误清单。`)) return;
			let n = d === "account-totp-copy" ? "查询中…" : d === "downloadSelectedAccountSessions" ? "打包中…" : d === "downloadSelectedCpa" ? "下载中…" : void 0;
			if (g = e.beginBusy?.(c, u, n) || void 0, _ = d === "downloadSelectedCpa", p) {
				let n = await s(t, p.field);
				if (!n.length) {
					e.notify(p.empty);
					return;
				}
				let r = p.feedback === !1 ? await e.clipboard(n.join("\n"), !1) : await e.clipboard(n.join("\n"));
				e.notify(p.copyFailed && !r ? p.copyFailed : p.success(n.length));
			} else if (d === "account-copy-secret") {
				let n = fa(da(await e.request(`/api/accounts/${t[0]}/secret?field=${encodeURIComponent(f)}`)).value);
				if (!n) {
					e.notify("可复制内容为空");
					return;
				}
				let r = await e.clipboard(n, !1);
				e.notify(r ? oa[f] : "复制失败");
			} else if (d === "account-totp-copy") {
				let n = da(await e.request(`/api/accounts/${t[0]}/totp-code`)), r = fa(n.code);
				if (!r) throw Error("验证码为空");
				let i = pa(n.remaining_seconds), a = await e.clipboard(r, !1);
				e.notify(a ? `验证码已复制，剩余 ${i} 秒` : "验证码已查询，但复制失败");
			} else if (d === "downloadSelectedAccountTxt") {
				let n = await s(t, "copy_line");
				if (!n.length) {
					e.notify("选中账号没有可下载整行");
					return;
				}
				let r = e.now(), i = (e) => String(e).padStart(2, "0"), a = `accounts-selected-${r.getFullYear()}${i(r.getMonth() + 1)}${i(r.getDate())}-${i(r.getHours())}${i(r.getMinutes())}${i(r.getSeconds())}.txt`;
				await e.downloadBlob(new Blob(["﻿" + n.join("\n") + "\n"], { type: "text/plain;charset=utf-8" }), a), e.notify(`已下载 ${n.length} 个账号 TXT`);
			} else if (d === "downloadSelectedAccountSessions") {
				let n = await o("/api/accounts/download-session-bulk", {
					account_ids: t,
					prepare: !0
				}), { url: r, filename: i } = ma(n), a = pa(n.added_count), s = pa(n.skipped_count);
				await e.downloadUrl(r, i), e.notify(a === 0 ? `没有可下载的 Session，已生成结果清单，跳过 ${s} 个；开始下载，分类原因见 ZIP 内 manifest.json；Session 缺失或无效的账号请先刷新 AT，读取失败的账号请重试` : `已打包 ${a} 个账号 Session，跳过 ${s} 个；开始下载，结果见 ZIP 内 manifest.json`);
			} else if (d === "downloadSelectedCpa") {
				let n = await o("/api/accounts/download-cpa-bulk", {
					account_ids: t,
					prepare: !0
				}), { url: r, filename: i } = ma(n), a = pa(n.error_count);
				await e.downloadUrl(r, i), e.notify(`已生成 ZIP，开始下载${a ? `（${a} 个失败见 manifest）` : ""}`), e.schedule(() => {
					Promise.resolve().then(() => e.reloadCodex()).catch((t) => e.notify(`下载已开始，但 Codex 列表刷新失败: ${ga(t)}`));
				}, 1200);
			}
		} catch (t) {
			e.notify(m + ga(t));
		} finally {
			_ ? e.schedule(v, 1200) : v();
		}
	}
	return {
		isSupported: (e) => ua(e) || t?.isSupported(e) === !0 || n?.isSupported(e) === !0 || r?.isSupported(e) === !0,
		invoke: c,
		isPending: (e, o) => i.has(a(e, o.accountIds)) || t?.isPending(e, o) === !0 || n?.isPending(e, o) === !0 || r?.isPending(e, o) === !0,
		receipts: t?.receipts,
		setVisible: (e) => t?.setVisible(e),
		dispose: () => t?.dispose()
	};
}
// src/features/accounts/browserDownloads.ts
function va(e) {
	function t(t, n, r, i) {
		let a, o = () => {
			try {
				i?.();
			} finally {
				a?.remove();
			}
		};
		try {
			a = e.document.createElement("a"), a.href = t, a.download = n, i || (a.rel = "noopener"), e.document.body.appendChild(a), a.click(), e.schedule(o, r);
		} catch (e) {
			throw o(), e;
		}
	}
	return {
		downloadBlob(n, r) {
			let i = e.urls.createObjectURL(n);
			t(i, r, 800, () => e.urls.revokeObjectURL(i));
		},
		downloadUrl(n, r) {
			let i;
			try {
				i = new URL(n, e.origin);
			} catch {
				throw Error("下载地址必须为同源 HTTP 地址");
			}
			if (!["http:", "https:"].includes(i.protocol) || i.origin !== new URL(e.origin).origin || i.username || i.password) throw Error("下载地址必须为同源 HTTP 地址");
			t(n, r, 1e3);
		}
	};
}
// src/accounts.ts
function ya(e, t) {
	let n = ie(t.query), r = va({
		document,
		origin: window.location.origin,
		urls: URL,
		schedule: (e, t) => setTimeout(e, t)
	}), i = _a({
		...t.actionDependencies,
		request: ge,
		...r,
		now: () => /* @__PURE__ */ new Date(),
		schedule: (e, t) => setTimeout(e, t)
	});
	return M(Yr, {
		adapter: n,
		api: ti(n),
		presentation: yt(t.presentation),
		callbacks: t.callbacks,
		detailApi: ni(),
		detailPresentation: t.detailPresentation,
		syncModalScrollLock: t.syncModalScrollLock,
		actions: i,
		emailChangeDependencies: {
			...t.emailChangeDependencies,
			request: ge
		},
		c2aDependencies: {
			...t.c2aDependencies,
			request: ge
		},
		initialCapabilities: t.capabilities
	}).provide(at, t.actionDependencies.clipboard).mount(e);
}
export { ya as mountAccounts };
