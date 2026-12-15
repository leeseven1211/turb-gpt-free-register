import { $ as e, A as t, C as n, D as r, F as i, K as a, L as o, M as s, N as c, P as l, Q as u, R as d, S as f, U as p, _ as m, a as h, at as g, c as _, d as v, et as y, f as b, ft as x, g as S, h as C, ht as w, it as T, j as E, k as D, l as O, m as k, mt as A, n as j, nt as M, o as N, q as P, rt as F, s as I, t as L, tt as R, ut as z, v as B, x as V } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { n as H } from "./teams-BMq_f65f.js";
import { n as ee, r as U, t as W } from "./ListFilterSummary-8Ot7gR5M.js";
import { t as te } from "./ListPagination-BPrxmoJH.js";
import { a as ne, c as re, i as G, l as ie, n as ae, o as oe, r as se, s as ce, t as le, u as ue } from "./queryAdapter-CzGfRIh3.js";
import { a as de, i as fe, n as pe, r as me } from "./ChoiceSurface-B-5fEs9P.js";
import { t as he } from "./MobileListTools-BoCZQrpr.js";
import { n as ge, t as _e } from "./ColumnResizer-CQJ5BWt2.js";
import { n as ve } from "./usePageScroll-LtKp46lw.js";
import { t as ye } from "./errorLabels-Bhdqzgv8.js";
import { n as be, r as K, t as xe } from "./client-B5R_MNgP.js";
import { a as q, n as Se } from "./taskIds-BlchWwUp.js";
import { t as Ce } from "./useNativeDialog-dX46RJjf.js";
import { a as we, i as Te, t as Ee } from "./bulkMutations-3wwPI3-H.js";
// src/features/accounts/accountToolbar.ts
var De = Object.freeze([
	"状态检测",
	"修复与补全",
	"密码与安全",
	"同步与流转",
	"复制与导出",
	"标记与高危"
]), Oe = Object.freeze(["批次创建", "全局清理"]), ke = Object.freeze([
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
]), Ae = {
	id: "btnRestoreSelectedAccountsV2",
	label: "解除选中归档",
	section: "标记与高危",
	scope: "batch",
	action: "restoreSelectedAccounts",
	className: "jobs-tb-btn",
	title: "解除选中账号的归档标记",
	selection: !0
}, je = ke.flatMap((e) => e.action === "archiveSelectedAccounts" ? [e, Ae] : [e]);
function Me(e = !1) {
	return e ? je : ke;
}
// src/features/accounts/useAccountQuickActions.ts
var Ne = Object.freeze([
	"btnCopySelectedTokensV2",
	"btnRefreshSelectedTokenV2",
	"btnCopySelectedLinesV2",
	"btnRetrySelectedCodexV2",
	"btnArchiveSelectedAccountsV2"
]), Pe = {
	class: "accounts-command-deck",
	id: "accountsCommandDeck"
}, Fe = {
	class: "list-selection-hint",
	id: "accountsSelectedHintV2"
}, Ie = { class: "toolbar-overflow-menu" }, Le = { class: "toolbar-overflow-section-title" }, Re = ["id", "onClick"], ze = {
	class: "acc-v2-btn-group account-quick-actions",
	id: "accountsQuickActionsV2",
	role: "group",
	"aria-label": "常用账号操作",
	title: "固定显示五项常用账号操作"
}, Be = ["data-account-shortcut", "onClick"], Ve = { class: "toolbar-overflow-menu toolbar-overflow-menu--tools" }, He = { class: "toolbar-overflow-section-title" }, Ue = ["id", "onClick"], We = /* @__PURE__ */ n({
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
		let n = e, r = M(), a = M(), c = M(), l = M(), u = M(), d = k(() => De.map((e) => ({
			title: e,
			items: Me(n.state.mixedArchive).filter((t) => t.scope === "batch" && t.section === e)
		}))), f = k(() => Oe.map((e) => ({
			title: e,
			items: ke.filter((t) => t.scope === "global" && t.section === e)
		}))), p = new Map(ke.map((e) => [e.id, e])), h = g(/* @__PURE__ */ new Set()), y = Ne.map((e) => p.get(e)), b = (e) => e.feature ? n.capabilities[e.feature] : void 0, S = (e) => b(e)?.enabled === !1, T = (e) => e.selection && n.state.selectedCount === 0 || h.value.has(e.action) || !!n.state.pending?.[e.action], O = (e) => n.state.labels?.[e.action] || (e.id === "btnArchiveSelectedAccountsV2" && n.state.archived ? "恢复选中" : e.label), A = (e) => e.id === "btnArchiveSelectedAccountsV2" && n.state.archived ? "解除选中账号的归档标记" : e.title;
		function j(e) {
			let t = b(e), n = t?.enabled === !1;
			return {
				class: [e.className, { "feature-unavailable": n }],
				disabled: T(e),
				title: n ? `不可用：${t.reason || "缺少必要配置"}` : A(e),
				"data-feature": t ? e.feature : void 0,
				"data-feature-base-title": t ? A(e) : void 0,
				"aria-disabled": t ? n : void 0
			};
		}
		function N(e, t) {
			let n = e === "more" ? a.value : l.value, r = e === "more" ? c.value : u.value;
			n?.open && (t.preventDefault(), t.stopPropagation(), n.open = !1, r?.focus({ preventScroll: !0 }));
		}
		function P(e) {
			let t = r.value?.closest(".ac-toolbar"), n = t?.ownerDocument.defaultView;
			if (!n || !t) return;
			let i = t.getBoundingClientRect().bottom, o = `${Math.max(0, n.innerHeight - i - 12)}px`;
			for (let t of e ? [e] : [a.value, l.value]) t?.open && t.style.setProperty("--ac-batch-menu-height", o);
		}
		function F(e) {
			e === "more" && a.value?.open && l.value?.open && (l.value.open = !1), e === "tools" && l.value?.open && a.value?.open && (a.value.open = !1), P(e === "more" ? a.value : l.value);
		}
		function I(e) {
			let t = e.target, n = t instanceof Element && t.closest(".toolbar-overflow-menu button");
			for (let e of [a.value, l.value]) e?.open && (n || !e.contains(t)) && (e.open = !1);
		}
		let L = () => P();
		async function R(e, t) {
			let r = t.currentTarget;
			if (!(T(e) || S(e) || r.disabled || r.getAttribute("aria-disabled") === "true")) {
				h.value = /* @__PURE__ */ new Set([...h.value, e.action]);
				try {
					await n.invoke(e.action, n.getContext(), r);
				} catch (e) {
					n.notify?.(e instanceof Error ? e.message : "账号操作失败，请稍后重试。");
				} finally {
					let t = new Set(h.value);
					t.delete(e.action), h.value = t;
				}
			}
		}
		let V;
		return s(() => {
			V = r.value?.ownerDocument;
			let e = V?.defaultView;
			e?.addEventListener("resize", L), e?.addEventListener("scroll", L, { passive: !0 }), V?.addEventListener("click", I);
		}), E(() => {
			let e = V?.defaultView;
			e?.removeEventListener("resize", L), e?.removeEventListener("scroll", L), V?.removeEventListener("click", I);
		}), t({ refreshQuickActions: () => {} }), (t, n) => (i(), B("div", Pe, [C("div", {
			ref_key: "toolbar",
			ref: r,
			class: x(["jobs-toolbar-v2 list-action-toolbar", { "has-selection": e.state.selectedCount > 0 }]),
			id: "accountsToolbarV2"
		}, [
			C("span", Fe, w(e.state.selectedCount ? `已选 ${e.state.selectedCount} 个` : "选择账号后批量操作"), 1),
			e.state.selectedCount > 0 && e.onClearSelection ? (i(), B("button", {
				key: 0,
				type: "button",
				class: "ac-link ac-clear-selection",
				onClick: n[0] ||= (...t) => e.onClearSelection && e.onClearSelection(...t)
			}, "清空")) : m("", !0),
			C("details", {
				ref_key: "more",
				ref: a,
				class: "toolbar-overflow",
				id: "accountsMoreActionsV2",
				onToggle: n[1] ||= (e) => F("more"),
				onKeydown: n[2] ||= _((e) => N("more", e), ["esc"])
			}, [C("summary", {
				ref_key: "summary",
				ref: c
			}, "批量操作", 512), C("div", Ie, [(i(!0), B(v, null, o(d.value, (e) => (i(), B("div", {
				key: e.title,
				class: x(["toolbar-overflow-section toolbar-overflow-section--wide", { "toolbar-overflow-section--danger": e.title === "标记与高危" }])
			}, [C("span", Le, w(e.title), 1), (i(!0), B(v, null, o(e.items, (e) => (i(), B("button", D({
				key: e.id,
				id: e.id,
				type: "button"
			}, { ref_for: !0 }, j(e), { onClick: (t) => R(e, t) }), w(O(e)), 17, Re))), 128))], 2))), 128))])], 544),
			C("div", ze, [(i(!0), B(v, null, o(z(y), (e) => (i(), B("button", D({
				key: e.id,
				"data-account-shortcut": e.id,
				type: "button"
			}, { ref_for: !0 }, j(e), { onClick: (t) => R(e, t) }), w(O(e)), 17, Be))), 128))]),
			C("details", {
				ref_key: "tools",
				ref: l,
				class: "toolbar-overflow toolbar-overflow--tools",
				id: "accountsGlobalToolsV2",
				onToggle: n[3] ||= (e) => F("tools"),
				onKeydown: n[4] ||= _((e) => N("tools", e), ["esc"])
			}, [C("summary", {
				ref_key: "toolsSummary",
				ref: u
			}, "更多工具", 512), C("div", Ve, [(i(!0), B(v, null, o(f.value, (e) => (i(), B("div", {
				key: e.title,
				class: x(["toolbar-overflow-section", { "toolbar-overflow-section--danger": e.title === "全局清理" }])
			}, [C("span", He, w(e.title), 1), (i(!0), B(v, null, o(e.items, (e) => (i(), B("button", D({
				key: e.id,
				id: e.id,
				type: "button"
			}, { ref_for: !0 }, j(e), { onClick: (t) => R(e, t) }), w(O(e)), 17, Ue))), 128))], 2))), 128))])], 544)
		], 2)]));
	}
}), Ge = { class: "ac-filter-fields" }, Ke = {
	key: 0,
	class: "ac-filter-field"
}, qe = ["value"], Je = ["aria-label"], Ye = { class: "list-filter-options" }, Xe = { class: "ac-sr-only" }, Ze = {
	key: 0,
	class: "list-filter-option"
}, Qe = ["checked"], $e = {
	key: 0,
	class: "ac-filter-group-title"
}, et = {
	key: 1,
	class: "ac-filter-empty"
}, tt = [
	"type",
	"inputmode",
	"value",
	"placeholder",
	"onInput"
], nt = { class: "list-filter-actions" }, rt = ["disabled"], it = /* @__PURE__ */ n({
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
		let n = e, r = t, s = M("id"), c = M(""), l = k(() => n.column || G.find((e) => e.key === s.value) || G[0]);
		p(() => l.value.key, () => {
			c.value = "";
		});
		let u = k(() => n.column ? ne(n.query, n.column) : G.some((e) => ne(n.query, e))), d = k(() => ce(n.query, n.label, n.facets).find((e) => e.key === l.value.key)?.label || ""), f = k(() => oe(n.query, n.facets, l.value, n.label)), g = k(() => f.value.reduce((e, t) => e + t.options.length, 0)), y = k(() => {
			let e = c.value.trim().toLowerCase();
			return e ? f.value.map((t) => ({
				...t,
				options: t.options.filter((t) => `${t.label || ""} ${t.value}`.toLowerCase().includes(e))
			})).filter((e) => e.options.length > 0) : f.value;
		}), b = k(() => re(n.query, l.value.key)), x = k(() => l.value.kind === "date-range" ? ["date_from", "date_to"] : [l.value.key]);
		function T(e, t) {
			let n = new Set(b.value);
			t ? n.add(e) : n.delete(e), r("change", l.value.key, [...n]);
		}
		function E() {
			r("clear", l.value.key), r("update:open", !1);
		}
		return (t, n) => (i(), S(U, {
			label: e.column?.label || "账号",
			"trigger-label": e.column ? void 0 : "筛选",
			active: u.value,
			summary: d.value,
			open: e.open,
			"onUpdate:open": n[5] ||= (e) => r("update:open", e)
		}, {
			default: a(() => [C("div", Ge, [
				e.column ? m("", !0) : (i(), B("label", Ke, [n[6] ||= V("筛选列", -1), P(C("select", {
					"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
					"aria-label": "选择账号筛选列"
				}, [(i(!0), B(v, null, o(z(G), (e) => (i(), B("option", {
					key: e.key,
					value: e.key
				}, w(e.label), 9, qe))), 128))], 512), [[h, s.value]])])),
				l.value.kind === "enum" ? (i(), B(v, { key: 1 }, [g.value > 8 ? P((i(), B("input", {
					key: 0,
					"onUpdate:modelValue": n[1] ||= (e) => c.value = e,
					type: "search",
					class: "list-filter-search",
					"aria-label": `搜索${l.value.label}选项`,
					placeholder: "筛选选项...",
					autocomplete: "off"
				}, null, 8, Je)), [[N, c.value]]) : m("", !0), C("fieldset", Ye, [
					C("legend", Xe, w(l.value.label) + "，可多选", 1),
					c.value.trim() ? m("", !0) : (i(), B("label", Ze, [C("input", {
						type: "checkbox",
						checked: !b.value.length,
						onChange: n[2] ||= (e) => r("change", l.value.key, [])
					}, null, 40, Qe), n[7] ||= C("span", null, "全部", -1)])),
					(i(!0), B(v, null, o(y.value, (e) => (i(), B("div", {
						key: e.key,
						class: "ac-filter-group"
					}, [e.label ? (i(), B("p", $e, w(e.label), 1)) : m("", !0), (i(!0), B(v, null, o(e.options, (e) => (i(), S(ue, {
						key: e.value,
						value: e.value,
						checked: b.value.includes(e.value),
						label: e.label || e.value,
						count: e.count,
						onChange: (t) => T(e.value, t)
					}, null, 8, [
						"value",
						"checked",
						"label",
						"count",
						"onChange"
					]))), 128))]))), 128)),
					y.value.length ? m("", !0) : (i(), B("p", et, "没有匹配的选项"))
				])], 64)) : (i(!0), B(v, { key: 2 }, o(x.value, (t, a) => (i(), B("label", {
					key: t,
					class: "ac-filter-field"
				}, [V(w(l.value.kind === "date-range" ? a ? "截止日期" : "开始日期" : l.value.label), 1), C("input", {
					type: l.value.kind === "date-range" ? "date" : "text",
					inputmode: l.value.key === "id" ? "numeric" : void 0,
					value: z(ie)(e.query, t),
					placeholder: l.value.placeholder,
					autocomplete: "off",
					onInput: (e) => r("change", t, e.target.value),
					onKeydown: n[3] ||= _(O((e) => r("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, tt)]))), 128)),
				C("div", nt, [C("button", {
					type: "button",
					disabled: !u.value,
					onClick: E
				}, "清除此列", 8, rt), C("button", {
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
}), at = [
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
], ot = [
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
], st = ot.map((e) => e / ot.reduce((e, t) => e + t, 0) * 1500);
function ct(e) {
	let t = (e, t = "") => `<div class="account-cell-lines"><div class="account-cell-line">${e}</div>${t ? `<div class="account-cell-line account-cell-line--sub">${t}</div>` : ""}</div>`, n = (e) => Array.from(e).length <= 10 ? e : ye();
	function r(t) {
		let r = document.createElement("template");
		r.innerHTML = e.cells.account_status(t);
		let i = [
			"account_status",
			"codex_status",
			"codex_credential_state"
		].some((e) => String(t[e] || "").toLowerCase() === "deactivated");
		if (i || String(t.token_state || "").startsWith("invalid_")) {
			let e = r.content.querySelector(".account-cell-line--sub");
			if (e) {
				let r = e.title || String(i ? t.account_status_reason || e.textContent || "" : t.token_verification_cause_code || e.textContent || "");
				e.title = r, e.textContent = n(r);
			}
			let a = r.content.querySelector(".account-cell-line > .is-fail");
			a && Array.from(a.textContent || "").length > 10 && (a.title = [a.title, a.textContent].filter(Boolean).join("；"), a.textContent = "Token 异常");
		}
		return r.innerHTML;
	}
	function i(t) {
		let n = document.createElement("template");
		if (n.innerHTML = e.menu(t), n.content.querySelector("[onclick]")) throw Error("账号动作仍含未迁移的内联处理器");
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
var lt = [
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
function ut(e) {
	if (!(e instanceof Element)) return;
	let t = e.closest("button,[data-copy-id]");
	if (!t || t.hasAttribute("disabled") || t.getAttribute("aria-disabled") === "true" || t.classList.contains("feature-unavailable")) return;
	let n = lt.find((e) => t.hasAttribute(`data-${e}`));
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
// src/features/accounts/useAccountColumnWidths.ts
var dt = "gpt_console_table_widths_accounts", ft = "gpt_console_table_total_accounts", pt = "gpt_console_accounts_columns_v2", mt = "2";
function ht() {
	let e = JSON.parse(localStorage.getItem(dt) || "null");
	if (!Array.isArray(e) || ![15, 16].includes(e.length)) return;
	let t = localStorage.getItem(pt), n = e.length === 15;
	if (!n && t === mt) return;
	let r = Number(localStorage.getItem(ft)), i = Number.isFinite(r) && r > 0 ? r : n ? 1396 : 1500, a = e.map((e) => Math.max(0, Number(e) || 0)), o = a.reduce((e, t) => e + t, 0), s = a.map((e) => o > 0 ? e / o * i : 0), c = s.length - 1, l = s[c], u = ot.at(-1), d = t === "1" && l > u, f = l > u * 2 && l > i * .2, p = t !== mt && (d || f);
	if (p && (s[c] = u), n && s.splice(4, 0, ot[4]), p || n) {
		let e = Number(s.reduce((e, t) => e + t, 0).toFixed(4)), t = s.map((t) => Number((t / e).toFixed(8)));
		localStorage.setItem(dt, JSON.stringify(t)), localStorage.setItem(ft, String(e));
	}
	localStorage.setItem(pt, mt);
}
function gt() {
	try {
		ht();
	} catch {}
	return ge({
		defaults: st,
		storageKey: dt,
		totalStorageKey: ft,
		min: 28,
		max: 2e4,
		ratioPrecision: 8,
		totalPrecision: 4,
		onPersist: () => localStorage.setItem(pt, mt),
		onReset: () => localStorage.removeItem(pt)
	});
}
// src/features/accounts/AccountEmailCopyButton.vue?vue&type=script&setup=true&lang.ts
var _t = ["disabled"], vt = Symbol("copyAccountEmail"), yt = /*#__PURE__*/ L(/* @__PURE__ */ n({
	__name: "AccountEmailCopyButton",
	props: {
		email: {},
		disabled: { type: Boolean }
	},
	setup(e) {
		let t = r(vt, void 0);
		return (n, r) => e.email?.trim() ? (i(), B("button", {
			key: 0,
			type: "button",
			class: "account-email-copy",
			disabled: e.disabled || !z(t),
			"aria-label": "复制邮箱",
			title: "复制邮箱",
			onClick: r[0] ||= O((n) => z(t)?.(e.email.trim()), ["stop"])
		}, [...r[1] ||= [C("svg", {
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
		}, [C("rect", {
			x: "8",
			y: "8",
			width: "12",
			height: "13",
			rx: "2"
		}), C("path", { d: "M15 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3" })], -1)]], 8, _t)) : m("", !0);
	}
}), [["__scopeId", "data-v-7218830a"]]), bt = { class: "ac-password-cell" }, xt = { class: "account-cell-lines" }, St = { class: "account-cell-line" }, Ct = [
	"data-account-id",
	"title",
	"disabled"
], wt = {
	key: 1,
	class: "acc-v2-muted"
}, Tt = {
	key: 0,
	class: "account-cell-line account-cell-line--sub"
}, Et = { class: "account-cell-line account-cell-line--sub" }, Dt = ["title"], Ot = /* @__PURE__ */ n({
	__name: "AccountPasswordCell",
	props: {
		row: {},
		remote: {},
		disabled: { type: Boolean }
	},
	setup(e) {
		let t = e, n = k(() => String(t.row.email_source || "").trim().toLowerCase() === "manual_import"), r = k(() => n.value ? "手动导入资料已保存；点击复制账号密码。本地材料不代表远端已验证。" : "本地已保存；点击复制账号密码。本地保存不代表远端已接受。"), a = k(() => `最近远端密码结果：${t.remote.label}；最近一次有记录的认证结果，不代表当前密码或登录态仍有效。`);
		return (t, o) => (i(), B("div", bt, [C("div", xt, [
			C("div", St, [e.row.has_account_password ? (i(), B("button", {
				key: 0,
				type: "button",
				class: "acc-v2-token-copy",
				"data-account-copy-secret": "account_password",
				"data-account-id": e.row.id,
				title: r.value,
				disabled: e.disabled
			}, "复制", 8, Ct)) : (i(), B("span", wt, w(n.value ? "已导入密码" : "本地未保存"), 1))]),
			n.value && e.row.has_account_password ? (i(), B("div", Tt, "已导入密码")) : m("", !0),
			C("div", Et, [C("span", { title: a.value }, w(e.remote.cellLabel), 9, Dt)])
		])]));
	}
}), kt = ["aria-busy"], At = ["data-stale"], jt = [
	"checked",
	"indeterminate",
	"disabled"
], Mt = { id: "accountsBodyV2" }, Nt = ["data-account-row", "onClick"], Pt = { class: "col-check" }, Ft = [
	"data-account-id",
	"aria-label",
	"checked",
	"disabled",
	"onChange"
], It = { class: "col-id" }, Lt = { class: "col-email" }, Rt = { class: "account-email-line" }, zt = ["disabled", "data-account-detail-id"], Bt = { class: "acc-v2-email" }, Vt = {
	key: 0,
	class: "pill status-used",
	title: "该账号已归档"
}, Ht = { class: "acc-v2-sub account-cell-line account-cell-line--sub account-email-meta" }, Ut = {
	key: 0,
	class: "account-email-name"
}, Wt = ["innerHTML"], Gt = {
	key: 1,
	class: "acc-team-membership-badges"
}, Kt = {
	key: 0,
	class: "acc-team-pill acc-team-pill--conflict",
	title: "该账号在本地同时关联了多个 Team 工作区"
}, qt = ["title"], Jt = { class: "acc-mobile-meta" }, Yt = { class: "col-source" }, Xt = { class: "col-registration-driver" }, Zt = ["data-label"], Qt = ["innerHTML"], $t = { class: "col-actions" }, en = { class: "account-cell-lines acc-v2-actions" }, tn = ["disabled", "data-account-detail-id"], nn = ["disabled"], rn = ["onClick", "innerHTML"], an = /* @__PURE__ */ n({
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
		let r = e, c = n, { widths: u, total: d, resize: h, resizeWithKeyboard: g, resetColumns: _ } = gt(), y = M(), b = M(null), T = at.filter((e) => e.cell), D = T.flatMap(({ cell: e }) => e && e !== "password" ? [e] : []);
		function j(e) {
			if (!r.stale) return e;
			let t = document.createElement("template");
			return t.innerHTML = e, t.content.querySelectorAll("button,input,select,textarea").forEach((e) => e.setAttribute("disabled", "")), t.content.querySelectorAll("a,[role=\"button\"],[data-copy-id]").forEach((e) => {
				e.setAttribute("aria-disabled", "true"), e.setAttribute("tabindex", "-1");
			}), t.innerHTML;
		}
		let N = k(() => (r.stale && r.loading ? [] : r.items).map((e) => ({
			row: e,
			id: String(e.id),
			cells: Object.fromEntries(D.map((t) => [t, j(r.presentation.cell(t, e))])),
			menu: r.presentation.menu(e),
			mobile: r.presentation.mobileSummary(e),
			tone: r.presentation.rowTone(e)
		}))), P = {
			owner: "所有者",
			admin: "管理员",
			member: "成员"
		}, F = {
			unconfirmed: "待确认",
			left: "已退出"
		};
		function I(e) {
			let t = e.display_name || e.name || e.workspace_id || `#${e.team_id}`, n = [P[String(e.role || "").toLowerCase()] || "", F[String(e.membership_state || "").toLowerCase()] || ""].filter(Boolean).join("·");
			return n ? `${t} · ${n}` : t;
		}
		function L(e) {
			return `${e.display_name || e.name || e.workspace_id || `#${e.team_id}`} · 角色：${P[String(e.role || "").toLowerCase()] || e.role || "待核验"} · 状态：${{
				joined: "已加入",
				unconfirmed: "待确认",
				left: "已退出"
			}[String(e.membership_state || "").toLowerCase()] || e.membership_state || "未知"} · Team #${e.team_id}`;
		}
		let R = (e) => G.find((t) => t.key === e);
		function H(e, t) {
			if (r.stale || !r.visible) {
				e.preventDefault(), e.stopPropagation();
				return;
			}
			let n = e.target instanceof Element ? e.target : null, i = n?.closest("[data-account-detail-id]");
			if (i) {
				e.preventDefault(), e.stopPropagation(), c("detail", String(t.id), i);
				return;
			}
			let a = ut(e.target);
			a ? (e.preventDefault(), e.stopPropagation(), b.value = null, c("action", a.action, String(t.id), a.trigger)) : window.matchMedia("(max-width:860px)").matches && !n?.closest("button,a,input,label,[role=\"dialog\"]") && c("detail", String(t.id), null);
		}
		function U() {
			b.value = null;
		}
		function W(e) {
			e.target instanceof Element && e.target.closest(".ac-row-menu") || U();
		}
		return p(() => r.visible, (e) => {
			e || U();
		}), p(() => r.stale, (e) => {
			e && U();
		}), p(() => r.items, (e) => {
			b.value && !e.some((e) => String(e.id) === b.value) && U();
		}), s(() => {
			window.addEventListener("resize", U), window.addEventListener("scroll", W, !0), y.value && c("rendered", y.value);
		}), l(() => {
			y.value && c("rendered", y.value);
		}), E(() => {
			window.removeEventListener("resize", U), window.removeEventListener("scroll", W, !0);
		}), t({
			resetColumns: _,
			closeMenu: U
		}), (t, n) => (i(), B(v, null, [f(he, {
			label: "全选当前页账号",
			checked: e.pageSelected,
			indeterminate: e.pageIndeterminate,
			disabled: e.stale || !e.items.length,
			onChange: n[0] ||= (e) => c("selectPage", e)
		}, null, 8, [
			"checked",
			"indeterminate",
			"disabled"
		]), C("div", {
			"data-list-scroll": "",
			ref_key: "root",
			ref: y,
			class: "accounts-table-v2-wrap ac-table-scroll",
			tabindex: "0",
			"aria-label": "账号列表，可横向滚动",
			"aria-busy": e.loading,
			onScroll: U
		}, [C("table", {
			class: "accounts-table-v2 ac-table",
			style: A({ width: `${z(d)}px` }),
			"data-stale": e.stale || void 0
		}, [
			n[6] ||= C("caption", { class: "ac-sr-only" }, "账号资产，支持跨页选择", -1),
			C("colgroup", null, [(i(!0), B(v, null, o(z(u), (e, t) => (i(), B("col", {
				key: t,
				style: A({ width: `${e}px` })
			}, null, 4))), 128))]),
			C("thead", null, [C("tr", null, [(i(!0), B(v, null, o(z(at), (t, r) => (i(), B("th", {
				key: t.key,
				scope: "col",
				class: x(t.className)
			}, [t.key === "selection" ? (i(), B("input", {
				key: 0,
				id: "accountsSelectAllV2",
				type: "checkbox",
				"aria-label": "全选当前页账号",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.stale || !e.items.length,
				onChange: n[1] ||= (e) => c("selectPage", e.target.checked)
			}, null, 40, jt)) : t.filter ? (i(), S(it, {
				key: 1,
				column: R(t.filter),
				query: e.query,
				facets: e.facets,
				label: e.presentation.facetLabel,
				open: e.visible && e.openFilter === t.filter,
				"onUpdate:open": (e) => c("update:openFilter", e ? t.filter : null),
				onChange: n[2] ||= (e, t) => c("filter", e, t),
				onClear: n[3] ||= (e) => c("clearFilter", e)
			}, null, 8, [
				"column",
				"query",
				"facets",
				"label",
				"open",
				"onUpdate:open"
			])) : (i(), B(v, { key: 2 }, [V(w(t.label), 1)], 64)), r ? (i(), S(_e, {
				key: 3,
				label: t.label,
				onStart: (e) => z(h)(r, e),
				onNudge: (e) => z(g)(r, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : m("", !0)], 2))), 128))])]),
			C("tbody", Mt, [(i(!0), B(v, null, o(N.value, (t) => (i(), B("tr", {
				key: t.id,
				"data-account-row": t.id,
				class: x({ "ac-row-selected": e.selected.has(t.id) }),
				onClick: (e) => H(e, t.row)
			}, [
				C("td", Pt, [C("input", {
					type: "checkbox",
					class: "account-row-check",
					"data-account-id": t.id,
					"aria-label": `选择账号 ${t.row.email || t.id}`,
					checked: e.selected.has(t.id),
					disabled: e.stale,
					onChange: (e) => c("select", t.id, e.target.checked)
				}, null, 40, Ft)]),
				C("td", It, [f(ee, { text: `#${t.id}` }, null, 8, ["text"])]),
				C("td", Lt, [
					C("div", Rt, [
						C("button", {
							type: "button",
							class: "acc-v2-email-link",
							disabled: e.stale,
							"data-account-detail-id": t.id,
							title: "查看账号详情"
						}, [C("span", {
							class: x(["acc-mobile-dot", `is-${t.tone}`]),
							"aria-hidden": "true"
						}, null, 2), C("span", Bt, w(t.row.email), 1)], 8, zt),
						f(yt, {
							email: t.row.email,
							disabled: e.stale || !e.visible
						}, null, 8, ["email", "disabled"]),
						t.row.archived ? (i(), B("span", Vt, "归档")) : m("", !0)
					]),
					C("div", Ht, [
						t.row.team_memberships?.length ? m("", !0) : (i(), B("span", Ut, w(t.row.user_name || "-"), 1)),
						C("span", { innerHTML: e.presentation.emailInvalidBadge(t.row) }, null, 8, Wt),
						t.row.team_memberships?.length ? (i(), B("span", Gt, [t.row.team_memberships.length > 1 ? (i(), B("span", Kt, "归属冲突")) : m("", !0), (i(!0), B(v, null, o(t.row.team_memberships, (e) => (i(), B("span", {
							key: String(e.team_id),
							class: "acc-team-pill",
							title: L(e)
						}, w(I(e)), 9, qt))), 128))])) : m("", !0)
					]),
					C("div", Jt, w(t.mobile), 1)
				]),
				C("td", Yt, [f(ee, { text: t.row.email_source === "manual_import" ? e.presentation.facetLabel("source", "manual_import") : t.row.email_source || "-" }, null, 8, ["text"])]),
				C("td", Xt, [f(ee, { text: e.presentation.registrationDriverLabel(t.row.registration_driver) }, null, 8, ["text"])]),
				(i(!0), B(v, null, o(z(T), (n) => (i(), B("td", {
					key: n.key,
					class: x(n.className),
					"data-label": n.label
				}, [n.cell === "password" ? (i(), S(Ot, {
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
				}, null, 8, Qt)) : m("", !0)], 10, Zt))), 128)),
				C("td", $t, [C("div", en, [C("button", {
					type: "button",
					class: "acc-v2-detail",
					disabled: e.stale,
					"data-account-detail-id": t.id
				}, "详情", 8, tn), f(z(de), {
					open: e.visible && !e.stale && b.value === t.id,
					modal: !1,
					"onUpdate:open": (e) => b.value = e ? t.id : null
				}, {
					default: a(() => [f(z(pe), { "as-child": "" }, {
						default: a(() => [C("button", {
							type: "button",
							class: "acc-v2-more-btn",
							disabled: e.stale,
							"aria-label": "更多账号操作"
						}, "更多", 8, nn)]),
						_: 1
					}), f(z(me), null, {
						default: a(() => [f(z(fe), {
							class: "ac-row-menu accounts-table-v2",
							"data-account-menu": t.id,
							side: "bottom",
							align: "end",
							"side-offset": 4,
							"collision-padding": 8,
							onOpenAutoFocus: n[4] ||= O(() => {}, ["prevent"])
						}, {
							default: a(() => [C("div", {
								class: "acc-v2-more-menu ac-menu-content",
								onClick: (e) => H(e, t.row),
								innerHTML: t.menu
							}, null, 8, rn)]),
							_: 2
						}, 1032, ["data-account-menu"])]),
						_: 2
					}, 1024)]),
					_: 2
				}, 1032, ["open", "onUpdate:open"])])])
			], 10, Nt))), 128)), N.value.length ? m("", !0) : (i(), S(ve, {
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
				onRetry: n[5] ||= (e) => c("retry")
			}, null, 8, [
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 12, At)], 40, kt)], 64));
	}
});
// src/api/accounts/query.ts
function on(e, t, n) {
	return n ? e.toLegacy(t, {
		paged: "1",
		page: n.page,
		page_size: n.pageSize
	}).toString() : e.toLegacy(t).toString();
}
// src/features/accounts/accountListModel.ts
function J(e) {
	return Array.isArray(e) ? e.map(J) : e && typeof e == "object" ? Object.fromEntries(Object.entries(e).map(([e, t]) => [e, J(t)])) : e;
}
function sn(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(sn), Object.freeze(e)), e;
}
function cn(e) {
	return sn(J(e));
}
function ln(e) {
	let t = String(e);
	if (!/^[1-9]\d*$/.test(t) || !Number.isSafeInteger(Number(t))) throw Error("账号 ID 无效");
	return t;
}
// src/features/accounts/useAccountSelection.ts
function un(e) {
	let { query: t, items: n, stale: r, invalidSearch: i, isDisposed: a } = e, o = g(/* @__PURE__ */ new Set()), s = g({}), c = 0, l = k(() => n.value.length > 0 && n.value.every((e) => o.value.has(String(e.id)))), u = k(() => !l.value && n.value.some((e) => o.value.has(String(e.id))));
	function d() {
		o.value = /* @__PURE__ */ new Set(), s.value = {}, ++c;
	}
	function f(e, t) {
		if (a()) return;
		if (t && (r.value || i.value)) throw Error("当前筛选结果尚未加载");
		let l = ln(e), u = n.value.find((e) => String(e.id) === l);
		if (t && !u) throw Error("账号不在当前页");
		let d = new Set(o.value), f = { ...s.value };
		t ? (d.add(l), u?.email?.trim() ? f[l] = u.email : delete f[l]) : (d.delete(l), delete f[l]), o.value = d, s.value = f, ++c;
	}
	function p(e) {
		for (let t of n.value) f(String(t.id), e);
	}
	function m(e) {
		for (let t of e) f(t, !1);
	}
	function h(e = {}) {
		let r = [...new Set((e.ids ?? [...o.value]).map(ln))], i = {}, a = new Map(n.value.map((e) => [String(e.id), e]));
		for (let e of r) {
			let t = a.has(e) ? a.get(e)?.email : s.value[e];
			t && (i[e] = t);
		}
		if (e.requireEmails && (r.length > 500 || r.some((e) => !i[e]?.trim()))) throw Error(r.length > 500 ? "一次最多处理 500 个账号" : "账号邮箱快照不完整，请刷新后重新选择");
		return cn({
			query: t.value,
			ids: r,
			expectedEmails: i,
			created_at: (/* @__PURE__ */ new Date()).toISOString(),
			source: "accounts",
			generation: c
		});
	}
	function _(e = {}) {
		let t = h(e), r = new Set(t.ids);
		return cn({
			accountIds: t.ids,
			expectedEmails: t.expectedEmails,
			querySnapshot: t.query,
			archived: t.query.archived,
			rowHints: n.value.filter((e) => r.has(String(e.id)))
		});
	}
	function v(e) {
		let t = n.value.find((t) => String(t.id) === e);
		return t ? cn(t) : void 0;
	}
	return {
		selected: o,
		selectedEmails: s,
		pageSelected: l,
		pageIndeterminate: u,
		clearSelection: d,
		toggle: f,
		togglePage: p,
		removeAcknowledgedSelection: m,
		getAccountSelectionSnapshot: h,
		getActionContext: _,
		getRowSnapshot: v
	};
}
// src/features/accounts/useAccountPlanDetails.ts
function dn() {
	throw new DOMException("读取已失效", "AbortError");
}
function fn(e) {
	return J({
		account_promotions: e.account_promotions ?? null,
		promotion_query_snapshot: e.promotion_query_snapshot ?? null,
		plan_check_country_results: e.plan_check_country_results ?? []
	});
}
function pn(e, t, n) {
	let r = /* @__PURE__ */ new Map(), i = /* @__PURE__ */ new Map(), a = 0;
	function o(e) {
		return [...i.values()].some((t) => t === e);
	}
	function s() {
		let e = /* @__PURE__ */ new Set([...t.value.map((e) => String(e.id)), ...i.values()]);
		for (let [t, n] of r) e.has(t) || (n.request?.controller.abort(), r.delete(t));
	}
	function c() {
		for (let e of r.values()) e.request?.controller.abort(), e.request = void 0, ++e.version;
	}
	function l(e) {
		let t = String(e.id), n = r.get(t);
		n?.request?.controller.abort(), r.set(t, {
			revision: "",
			version: (n?.version ?? 0) + 1,
			details: fn(e)
		});
	}
	function u() {
		c(), i.clear(), s();
	}
	function d() {
		c(), i.clear(), r.clear();
	}
	function f(e, t, n) {
		let i = J(e);
		for (let e of n) delete i[e];
		Object.assign(i, J(t));
		let a = String(e.id), o = r.get(a);
		if (!o || o.revision !== t.plan_details_revision) {
			o?.request?.controller.abort(), r.set(a, {
				revision: t.plan_details_revision,
				version: (o?.version ?? 0) + 1
			});
			let e = (e) => e?.map((e) => {
				let t = e.plan;
				return {
					...e,
					plan: typeof t == "string" && t.trim() ? t : "plus"
				};
			}) ?? null;
			i.account_promotions = e(t.plan_summary.promotions), i.plan_check_country_results = t.plan_summary.countries.map((t) => {
				let { promotions: n, ...r } = t;
				return {
					...r,
					...Array.isArray(n) ? { result: { account_promotions: e(n) } } : {}
				};
			}), delete i.promotion_query_snapshot;
		}
		return i;
	}
	async function p(i) {
		n() && o(i) || dn();
		let a = r.get(i);
		if (a || dn(), a.details) return cn({
			accountId: i,
			revision: a.revision,
			item: a.details
		});
		if (a.request) return a.request.promise;
		let c = new AbortController(), l = a.version, u = e.planDetails(i, c.signal).then(async (e) => {
			n() && o(i) || dn();
			let s = r.get(i);
			return s || dn(), s !== a || s.version !== l ? p(i) : (s.details = J(e.item), t.value = t.value.map((t) => String(t.id) === i ? {
				...t,
				...J(e.item)
			} : t), cn({
				accountId: i,
				revision: s.revision,
				item: s.details
			}));
		}, (e) => {
			n() && o(i) || dn();
			let t = r.get(i);
			if (t && (t !== a || t.version !== l)) return p(i);
			throw e;
		}).finally(() => {
			a.request?.promise === u && (a.request = void 0), s();
		});
		return a.request = {
			version: l,
			controller: c,
			promise: u
		}, u;
	}
	async function m(e, t) {
		let a = ln(e);
		for (;;) {
			i.get(t) === a && n() || dn();
			let e = r.get(a), o = e?.version, s;
			try {
				s = await p(a);
			} catch (e) {
				throw i.get(t) === a && n() || dn(), e;
			}
			if (i.get(t) === a && n() || dn(), r.get(a) === e && e?.version === o) return s;
		}
	}
	function h(e) {
		let t = ln(e), n = ++a;
		if (!r.has(t)) throw Error("账号详情已失效，请刷新列表");
		return i.set(n, t), {
			openGeneration: n,
			loadPlanDetails: m,
			release() {
				if (i.delete(n)) {
					if (!o(t)) {
						let e = r.get(t);
						e?.request && (e.request.controller.abort(), e.request = void 0, ++e.version);
					}
					s();
				}
			}
		};
	}
	return {
		pruneDetails: s,
		cancelDetails: c,
		acceptFullRow: l,
		applyStatus: f,
		hideConsumers: u,
		disposeDetails: d,
		openPlanDetailsConsumer: h,
		loadPlanDetails: m
	};
}
// src/features/accounts/useAccounts.ts
var mn = 3e4, hn = [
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
function gn(e) {
	return [
		"true",
		"1",
		"yes"
	].includes(String(e.deactivation_mail_detected).toLowerCase()) ? "detected" : e.deactivation_mail_scan_status === "success" ? "clear" : "pending";
}
function _n(n, r) {
	let i = g(n.normalize()), a = g([]), o = g({}), s = g([]), c = g(null), l = M(0), u = M(1), d = M(20), f = M(!1), p = M(!1), m = M(!1), h = M(""), _ = M(!1), v = M(""), y = M(""), b = k(() => Math.max(1, Math.ceil(l.value / d.value))), x = k(() => on(n, i.value, {
		page: u.value,
		pageSize: d.value
	})), S = k(() => y.value !== x.value), C = 0, w = 0, T = !1, E = !1, D, O, A, j, N, P = "", F, I, L = () => typeof document > "u" || !document.hidden, z = () => !T && m.value && L(), B = (e, t) => e === C && t === x.value && z(), { selected: V, selectedEmails: H, pageSelected: ee, pageIndeterminate: U, clearSelection: W, toggle: te, togglePage: ne, removeAcknowledgedSelection: re, getAccountSelectionSnapshot: G, getActionContext: ie, getRowSnapshot: ae } = un({
		query: i,
		items: a,
		stale: S,
		invalidSearch: _,
		isDisposed: () => T
	}), { pruneDetails: oe, cancelDetails: se, acceptFullRow: ce, applyStatus: le, hideConsumers: ue, disposeDetails: de, openPlanDetailsConsumer: fe, loadPlanDetails: pe } = pn(r, a, z);
	function me() {
		++C, ++w, D?.abort(), O?.abort(), D = O = void 0, clearTimeout(A), clearTimeout(N), A = N = void 0, f.value = p.value = !1;
	}
	function he() {
		clearTimeout(A), A = void 0, z() && F !== i.value.q && (A = setTimeout(() => {
			K();
		}, 5e3));
	}
	function ge(e) {
		let t = J(e);
		for (let e of hn) {
			let n = e === "plan" ? i.value.plan : i.value.filters[e] || [];
			if (!n.length) continue;
			let r = t[e] ?? [];
			t[e] = [...r, ...n.filter((e) => !r.some((t) => t.value === e)).map((e) => ({
				value: e,
				count: 0
			}))];
		}
		return t;
	}
	function _e(e) {
		a.value = J(e);
		for (let e of a.value) {
			let t = String(e.id);
			I && !I.mailRiskById.has(t) && I.mailRiskById.set(t, gn(e)), ce(e);
		}
		oe();
	}
	async function ve(e) {
		if (me(), !z()) return;
		let t = C, c = new AbortController(), p = on(n, i.value), m = !e || I?.filter !== p || I.mailRiskDirty || Date.now() - I.readAt >= mn, g;
		D = c, f.value = !0;
		try {
			for (let e = 0; e < 2; e++) {
				let n = x.value, a = J(i.value), f = u.value, v = d.value, b = m && !g, S = await r.list(a, f, v, c.signal, { includeFacets: b });
				if (!B(t, n)) return;
				b && (g = {
					values: S.facets,
					readAt: Date.now()
				});
				let C = Math.max(1, Math.ceil(S.total / v));
				if (f > C) {
					if (u.value = C, !e) continue;
					h.value = "列表范围已变化，请刷新后重试";
					return;
				}
				g && (o.value = ge(g.values), I = {
					filter: p,
					readAt: g.readAt,
					mailRiskById: /* @__PURE__ */ new Map(),
					mailRiskDirty: !1
				}), _e(S.items), l.value = S.total, s.value = J(S.search_terms), y.value = n, P = "", h.value = "", _.value = !1, F = void 0;
				return;
			}
		} catch (e) {
			if (t !== C || !z() || be(e)) return;
			h.value = e instanceof Error ? e.message : "加载账号失败", e instanceof xe && e.code === "account_search_invalid" && (F = i.value.q, _.value = !0, I = void 0, a.value = [], l.value = 0, s.value = [], o.value = {}, oe());
		} finally {
			t === C && (f.value = !1, D = void 0, he());
		}
	}
	function ye() {
		return ve(!1);
	}
	async function K() {
		if (clearTimeout(A), A = void 0, !z() || f.value || p.value || S.value || F === i.value.q) return he(), !1;
		let e = C, t = x.value, n = new AbortController();
		O = n, p.value = !0;
		try {
			let o = await r.statuses(J(i.value), u.value, d.value, n.signal);
			if (!B(e, t)) return !1;
			let s = new Map(a.value.map((e) => [String(e.id), e]));
			if (o.total !== l.value || o.items.length !== a.value.length || o.items.some((e, t) => String(e.id) !== String(a.value[t]?.id)) || new Set(o.items.map((e) => e.id)).size !== o.items.length) return await ye(), !1;
			c.value = J(o.queue);
			let f = (e) => e === "queued" || e === "running", p = !1;
			if (P !== o.revision && (a.value = o.items.map((e) => {
				let t = s.get(String(e.id));
				return f(t.plan_check_status) && !f(e.plan_check_status) && (p = !0), le(t, e, o.status_fields);
			}), P = o.revision), !B(e, t)) return !1;
			let m = I;
			return m && o.status_fields.includes("deactivation_mail_scan_status") && o.status_fields.includes("deactivation_mail_detected") && o.items.some((e) => !f(e.deactivation_mail_scan_status) && m.mailRiskById.get(String(e.id)) !== gn(e)) && (m.mailRiskDirty = !0), p ? (await ye(), !1) : (m?.mailRiskDirty && ye(), !0);
		} catch (n) {
			return B(e, t) && n instanceof xe && n.code === "account_search_invalid" && (F = i.value.q, _.value = !0, h.value = n instanceof Error ? n.message : "筛选语法无效", I = void 0, a.value = [], l.value = 0, o.value = {}, s.value = [], oe()), !1;
		} finally {
			e === C && (p.value = !1, O = void 0, he());
		}
	}
	function q(e = 0, n = !1) {
		if (me(), !z()) return;
		let r = w, i = () => {
			r === w && z() && ve(n);
		};
		e ? N = setTimeout(i, e) : t(i);
	}
	function Se(e, t = 0) {
		if (T) return;
		let r = n.normalize(e);
		clearTimeout(j), j = void 0, on(n, r) === on(n, i.value) && r.limit === i.value.limit ? v.value = r.q : (i.value = J(r), v.value = r.q, u.value = 1, W(), _.value = !1, h.value = "", F = void 0, q(t));
	}
	function Ce(e, t = 0) {
		Se({
			...J(i.value),
			...J(e)
		}, t);
	}
	function we(e, t = 0) {
		Ce({ filters: {
			...J(i.value.filters),
			...J(e)
		} }, t);
	}
	function Te(e) {
		Ee(e ? "archived" : "active");
	}
	function Ee(e) {
		let t = n.viewScope(e);
		Ce(t.plus_scope === "plus" == (i.value.plus_scope === "plus") ? t : {
			...t,
			plan: []
		});
	}
	function De() {
		let { archived: e, team_scope: t, plus_scope: r } = i.value;
		Se(n.normalize({
			archived: e,
			team_scope: t,
			plus_scope: r
		}));
	}
	function Oe(e) {
		if (T || !Number.isFinite(e)) return;
		let t = Math.min(b.value, Math.max(1, Math.floor(e)));
		t !== u.value && (u.value = t, q(0, !0));
	}
	function ke(e) {
		if (T || !Number.isFinite(e) || e < 1) return;
		let t = Math.min(500, Math.floor(e));
		t !== d.value && (d.value = t, u.value = 1, q(0, !0));
	}
	function Ae(e) {
		v.value = e, clearTimeout(j), j = void 0, !E && !T && (j = setTimeout(() => {
			Ce({ q: v.value });
		}, 250));
	}
	function je() {
		E = !0, clearTimeout(j), j = void 0;
	}
	function Me(e) {
		E = !1, Ae(e);
	}
	function Ne() {
		E || (clearTimeout(j), Ce({ q: v.value }));
	}
	function Pe() {
		E = !1, clearTimeout(j), Ce({ q: "" });
	}
	function Fe(e) {
		Ce({ q: e.query_without });
	}
	function Ie(e) {
		T || e === m.value || (m.value = e, e ? q() : (me(), ue()));
	}
	function Le() {
		L() ? m.value && q() : (me(), se());
	}
	return typeof document < "u" && document.addEventListener("visibilitychange", Le), e(() => {
		T = !0, me(), clearTimeout(j), de(), typeof document < "u" && document.removeEventListener("visibilitychange", Le);
	}), {
		query: R(i),
		items: R(a),
		facets: R(o),
		searchTerms: R(s),
		queue: R(c),
		total: R(l),
		page: R(u),
		size: R(d),
		pages: b,
		selected: R(V),
		selectedEmails: R(H),
		loading: R(f),
		polling: R(p),
		visible: R(m),
		error: R(h),
		invalidSearch: R(_),
		draftSearch: R(v),
		renderedSignature: R(y),
		signature: x,
		stale: S,
		pageSelected: ee,
		pageIndeterminate: U,
		refresh: ye,
		pollStatuses: K,
		setVisible: Ie,
		setPage: Oe,
		setSize: ke,
		setArchived: Te,
		setViewScope: Ee,
		commitQuery: Se,
		updateQuery: Ce,
		updateFilters: we,
		resetFilters: De,
		setSearchDraft: Ae,
		compositionStart: je,
		compositionEnd: Me,
		submitSearch: Ne,
		clearSearch: Pe,
		removeSearchTerm: Fe,
		toggle: te,
		togglePage: ne,
		clearSelection: W,
		removeAcknowledgedSelection: re,
		getAccountSelectionSnapshot: G,
		getActionContext: ie,
		getRowSnapshot: ae,
		openPlanDetailsConsumer: fe,
		loadPlanDetails: pe
	};
}
// src/features/accounts/AccountsList.vue?vue&type=script&setup=true&lang.ts
var vn = {
	class: "ac-root",
	"aria-label": "账号列表"
}, yn = { class: "ac-toolbar" }, bn = {
	key: 0,
	class: "ac-toolbar-main"
}, xn = { class: "ac-toolbar-utilities" }, Sn = { class: "ac-mobile-filters" }, Cn = ["disabled"], wn = { class: "ac-toolbar-filters" }, Tn = [
	"value",
	"aria-invalid",
	"onKeydown"
], En = {
	key: 0,
	id: "accountAdvancedSearchErrorV2",
	class: "ac-feedback",
	role: "alert"
}, Dn = {
	key: 1,
	class: "ac-feedback",
	role: "alert"
}, On = /* @__PURE__ */ n({
	__name: "AccountsList",
	props: {
		adapter: {},
		api: {},
		presentation: {},
		callbacks: {}
	},
	setup(e, { expose: t }) {
		let n = e, r = _n(n.adapter, n.api), { query: a, items: o, facets: s, searchTerms: c, total: l, page: u, size: h, pages: g, selected: v, loading: y, error: b, visible: x, invalidSearch: S, draftSearch: T, stale: D, pageSelected: A, pageIndeterminate: j } = r, N = M(), L = M(), R = M(null), V = M(typeof document > "u" || !document.hidden), H = F(/* @__PURE__ */ new Set()), ee = (e, t) => JSON.stringify([t, e]), U = (e, t) => H.has(ee(e, t)), ne = G.find((e) => e.key === "email_status"), re = k(() => [...ce(a.value, n.presentation.facetLabel, s.value), ...c.value.map((e, t) => ({
			key: `search:${t}`,
			label: `${e.label}：${e.display_value}`,
			title: `高级搜索 · 同时满足：${e.label}：${e.display_value}`,
			removeLabel: `移除${e.label}：${e.display_value}`
		}))]);
		function ie(e, t) {
			e === "plan" ? r.updateQuery({ plan: [...t] }) : e === "date_from" || e === "date_to" ? r.updateQuery({ [e]: String(t) }) : e === "id" || e === "email" ? r.updateFilters({ [e]: String(t) }, 250) : r.updateFilters({ [e]: [...t] });
		}
		function ae(e) {
			if (e.startsWith("search:")) {
				let t = c.value[Number(e.slice(7))];
				t && r.removeSearchTerm({ ...t }), L.value?.focus();
				return;
			}
			if (e === "date") {
				r.updateQuery({
					date_from: "",
					date_to: ""
				});
				return;
			}
			let t = G.find((t) => t.key === e);
			t && ie(t.key, t.kind === "text" ? "" : []);
		}
		function oe(e) {
			n.callbacks.notify?.(e instanceof Error ? e.message : "账号操作暂不可用");
		}
		async function se(e, t, i) {
			if (D.value || !x.value || !V.value) return;
			let a = ee(e, t);
			if (!H.has(a)) {
				H.add(a);
				try {
					let a = r.getActionContext({
						ids: [t],
						requireEmails: e.startsWith("account-email-invalid:")
					});
					await n.callbacks.invoke(e, a, i);
				} catch (e) {
					oe(e);
				} finally {
					H.delete(a);
				}
			}
		}
		function le(e, t) {
			if (D.value || !x.value || !V.value) return;
			let i = r.getRowSnapshot(e);
			if (!i) {
				oe(/* @__PURE__ */ Error("账号详情暂不可用，请先刷新列表"));
				return;
			}
			let a;
			try {
				a = r.openPlanDetailsConsumer(e), n.callbacks.openDetail(e, i, a, t);
			} catch (e) {
				a?.release(), oe(e);
			}
		}
		function ue(e) {
			e || (R.value = null, n.callbacks.closeConsumers?.(!1)), r.setVisible(e);
		}
		function de(e) {
			R.value = null, r.setArchived(e);
		}
		function fe(e) {
			R.value = null, r.setViewScope(e);
		}
		function pe() {
			r.clearSearch(), L.value?.focus();
		}
		function me() {
			N.value?.resetColumns();
		}
		async function he() {
			return await r.refresh(), !b.value;
		}
		p([
			r.selected,
			r.selectedEmails,
			l,
			u,
			h,
			a,
			y,
			x
		], () => n.callbacks.onStateChange?.(Object.freeze({
			selectedIds: Object.freeze([...v.value]),
			selectedEmails: Object.freeze({ ...r.selectedEmails.value }),
			total: l.value,
			page: u.value,
			size: h.value,
			archived: a.value.archived,
			loading: y.value,
			visible: x.value
		})), {
			immediate: !0,
			flush: "post"
		});
		let ge = () => {
			V.value = !document.hidden, document.hidden && (R.value = null, n.callbacks.closeConsumers?.());
		};
		return typeof document < "u" && document.addEventListener("visibilitychange", ge), E(() => {
			typeof document < "u" && document.removeEventListener("visibilitychange", ge), n.callbacks.closeConsumers?.();
		}), t({
			refresh: r.refresh,
			refreshForImport: he,
			pollStatuses: r.pollStatuses,
			setVisible: ue,
			setArchived: de,
			setViewScope: fe,
			openDetail: le,
			setPage: r.setPage,
			setSize: r.setSize,
			closeMoreMenus: () => N.value?.closeMenu(),
			updateQuery: r.updateQuery,
			updateFilters: r.updateFilters,
			resetFilters: r.resetFilters,
			resetColumns: me,
			getAccountSelectionSnapshot: r.getAccountSelectionSnapshot,
			getActionContext: r.getActionContext,
			getRowSnapshot: r.getRowSnapshot,
			openPlanDetailsConsumer: r.openPlanDetailsConsumer,
			removeAcknowledgedSelection: r.removeAcknowledgedSelection,
			clearSelection: r.clearSelection
		}), (t, n) => P((i(), B("section", vn, [
			d(t.$slots, "banner"),
			C("div", yn, [
				re.value.length ? (i(), B("div", bn, [f(W, {
					items: re.value,
					onRemove: ae
				}, null, 8, ["items"])])) : m("", !0),
				d(t.$slots, "actions"),
				C("div", xn, [
					C("div", Sn, [f(it, {
						query: z(a),
						facets: z(s),
						label: e.presentation.facetLabel,
						open: V.value && R.value === "all",
						"onUpdate:open": n[0] ||= (e) => R.value = e ? "all" : null,
						onChange: ie,
						onClear: ae
					}, null, 8, [
						"query",
						"facets",
						"label",
						"open"
					])]),
					P(C("button", {
						id: "btnResetAccountFiltersV2",
						type: "button",
						class: "ac-link",
						title: "清除全部列筛选",
						onClick: n[1] ||= (...e) => z(r).resetFilters && z(r).resetFilters(...e)
					}, "清除筛选", 512), [[I, re.value.length]]),
					C("button", {
						id: "btnResetAccountsColumnsV2",
						type: "button",
						class: "ac-link",
						title: "恢复账号列表默认列宽",
						onClick: me
					}, "恢复列宽"),
					C("button", {
						id: "btnRefreshAccountsV2",
						type: "button",
						class: "ac-button ui-refresh-button",
						disabled: z(y),
						onClick: n[2] ||= (...e) => z(r).refresh && z(r).refresh(...e)
					}, w(z(y) ? "刷新中…" : "刷新"), 9, Cn),
					C("div", wn, [
						C("form", {
							class: "ac-search",
							role: "search",
							onSubmit: n[6] ||= O((...e) => z(r).submitSearch && z(r).submitSearch(...e), ["prevent"])
						}, [
							n[11] ||= C("label", { for: "accountAdvancedSearchV2" }, "高级搜索", -1),
							C("input", {
								id: "accountAdvancedSearchV2",
								ref_key: "search",
								ref: L,
								type: "search",
								value: z(T),
								placeholder: "空格或 / 组合，如：协议 jp",
								autocomplete: "off",
								"aria-describedby": "accountAdvancedSearchHintV2 accountAdvancedSearchErrorV2",
								"aria-invalid": z(S) || void 0,
								onKeydown: _(O(pe, ["prevent"]), ["esc"]),
								onInput: n[3] ||= (e) => z(r).setSearchDraft(e.target.value),
								onCompositionstart: n[4] ||= (...e) => z(r).compositionStart && z(r).compositionStart(...e),
								onCompositionend: n[5] ||= (e) => z(r).compositionEnd(e.target.value)
							}, null, 40, Tn),
							z(T) ? (i(), B("button", {
								key: 0,
								type: "button",
								"aria-label": "清空高级搜索",
								title: "清空高级搜索",
								onClick: pe
							}, "×")) : m("", !0)
						], 32),
						n[12] ||= C("span", {
							id: "accountAdvancedSearchHintV2",
							class: "ac-sr-only"
						}, "空格或 / 表示同时满足；支持方式、地区、邮箱、姓名、来源、备注、ID。完整文字加双引号。", -1),
						f(it, {
							column: z(ne),
							query: z(a),
							facets: z(s),
							label: e.presentation.facetLabel,
							open: V.value && R.value === "email_status",
							"onUpdate:open": n[7] ||= (e) => R.value = e ? "email_status" : null,
							onChange: ie,
							onClear: ae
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
			d(t.$slots, "feedback"),
			z(S) ? (i(), B("p", En, w(z(b)), 1)) : z(b) && z(o).length ? (i(), B("div", Dn, [C("span", null, w(z(b)), 1), C("button", {
				type: "button",
				class: "ac-link",
				onClick: n[8] ||= (...e) => z(r).refresh && z(r).refresh(...e)
			}, "重试")])) : m("", !0),
			f(an, {
				ref_key: "table",
				ref: N,
				items: z(o),
				selected: z(v),
				query: z(a),
				facets: z(s),
				presentation: e.presentation,
				"is-row-action-pending": U,
				loading: z(y),
				error: z(b),
				"invalid-search": z(S),
				stale: z(D),
				visible: z(x) && V.value,
				"page-selected": z(A),
				"page-indeterminate": z(j),
				"open-filter": R.value,
				"onUpdate:openFilter": n[9] ||= (e) => R.value = e,
				onFilter: ie,
				onClearFilter: ae,
				onSelect: z(r).toggle,
				onSelectPage: z(r).togglePage,
				onAction: se,
				onDetail: le,
				onRetry: z(r).refresh,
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
			f(te, {
				compact: "",
				page: z(u),
				size: z(h),
				pages: z(g),
				total: z(l),
				busy: z(y),
				"page-sizes": [
					10,
					20,
					30,
					50,
					100
				],
				label: "账号列表分页",
				"onUpdate:page": z(r).setPage,
				"onUpdate:size": z(r).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 512)), [[I, z(x)]]);
	}
});
// src/features/accounts/useAccountDetail.ts
function kn(e) {
	return JSON.parse(JSON.stringify(e));
}
function An(e, t) {
	if (!e || typeof e != "object" || !("accountId" in e) || String(e.accountId) !== t || !("item" in e) || !e.item || typeof e.item != "object" || Array.isArray(e.item) || "id" in e.item && e.item.id != null && String(e.item.id) !== t) throw Error("账号详情响应不匹配");
	return kn(e.item);
}
function jn(e, t) {
	let n = g(null), r = g(0), i = k(() => n.value !== null), a = k(() => n.value ? String(n.value.id) : ""), o = null, s = (e) => o === e && r.value === e.generation;
	function c(e) {
		n.value = { ...e.account };
	}
	async function l(n) {
		try {
			let e = await n.lease.loadPlanDetails(n.id, n.lease.openGeneration);
			if (!s(n)) return;
			Object.assign(n.account, An(e, n.id)), c(n);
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
		let s = kn(n);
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
		account: T(n),
		generation: T(r),
		isOpen: i,
		accountId: a,
		open: d,
		close: u
	};
}
// src/features/accounts/AccountDetail.vue?vue&type=script&setup=true&lang.ts
var Mn = ["aria-hidden"], Nn = ["data-account-id"], Pn = { class: "account-detail-head" }, Fn = { class: "account-detail-heading" }, In = { class: "account-detail-email" }, Ln = { id: "accountDetailTitle" }, Rn = { id: "accountDetailSubtitle" }, zn = ["innerHTML"], Bn = /* @__PURE__ */ n({
	__name: "AccountDetail",
	props: {
		api: {},
		presentation: {},
		callbacks: {}
	},
	emits: ["copyImport"],
	setup(e, { expose: n, emit: r }) {
		let a = e, o = r, s = M(), l = M(), u = !1, d = null;
		function p() {
			let e = d;
			d = null, e?.isConnected && e.focus({ preventScroll: !0 });
		}
		let m = jn(a.api, {
			notify: (e) => a.callbacks.notify(e),
			opened(e) {
				d = null, t(() => {
					!u && m.generation.value === e && m.isOpen.value && (a.callbacks.syncModalScrollLock(), l.value && (l.value.scrollTop = 0), s.value?.focus({ preventScroll: !0 }));
				});
			},
			closed(e, n, r) {
				d = e ? n : null, t(() => {
					u || m.generation.value !== r || m.isOpen.value || (a.callbacks.syncModalScrollLock(), p());
				});
			}
		}), { account: h, accountId: g, isOpen: v } = m, y = k(() => h.value ? h.value.email || `账号 #${h.value.id}` : "账号详情"), T = k(() => h.value ? `账号 #${h.value.id} · ${a.presentation.sourceLabel(h.value.email_source) || "未知来源"}` : ""), D = k(() => h.value ? a.presentation.renderBody(h.value) : "");
		function A(e, t, n, r) {
			let i = typeof document < "u" && document.activeElement instanceof HTMLElement ? document.activeElement : null;
			return m.open(e, t, n, r || i);
		}
		function j(e = !0) {
			m.close(e);
		}
		function N(e) {
			let t = ut(e.target);
			v.value && t?.action === "account-copy-secret:manual_import_line" && o("copyImport", g.value, t.trigger);
		}
		function P(e) {
			let t = e.currentTarget.querySelector("button:not(:disabled)");
			e.shiftKey && document.activeElement === t ? (e.preventDefault(), l.value?.focus()) : !e.shiftKey && document.activeElement === l.value && (e.preventDefault(), t?.focus());
		}
		return E(() => {
			u = !0, m.close();
		}), c(() => {
			a.callbacks.syncModalScrollLock(), p();
		}), n({
			open: A,
			close: j
		}), (e, t) => (i(), S(b, { to: "#accountDetailHost" }, [C("div", {
			id: "accountDetailBackdrop",
			class: x(["account-detail-backdrop", { hidden: !z(v) }]),
			"aria-hidden": !z(v),
			onClick: t[2] ||= O((e) => j(), ["self"])
		}, [C("section", {
			id: "accountDetailDrawer",
			class: x(["account-detail-dialog", { hidden: !z(v) }]),
			"data-account-id": z(v) ? z(g) : void 0,
			role: "dialog",
			"aria-modal": "true",
			"aria-labelledby": "accountDetailTitle",
			onKeydown: [t[1] ||= _(O((e) => j(), ["stop", "prevent"]), ["esc"]), _(P, ["tab"])]
		}, [C("header", Pn, [C("div", Fn, [
			t[3] ||= C("div", { class: "data-panel-kicker" }, "账号详情", -1),
			C("div", In, [C("h2", Ln, w(y.value), 1), f(yt, { email: z(h)?.email }, null, 8, ["email"])]),
			C("p", Rn, w(T.value), 1)
		]), C("button", {
			id: "btnCloseAccountDetail",
			ref_key: "closeButton",
			ref: s,
			type: "button",
			class: "account-detail-close",
			"aria-label": "关闭账号详情",
			onClick: t[0] ||= (e) => j()
		}, "×", 512)]), C("div", {
			id: "accountDetailBody",
			ref_key: "detailBody",
			ref: l,
			class: "account-detail-body",
			tabindex: "0",
			role: "region",
			"aria-label": "账号详细信息",
			onClick: N,
			innerHTML: D.value
		}, null, 8, zn)], 42, Nn)], 10, Mn)]));
	}
});
// src/features/accounts/taskNavigation.ts
function Vn(e) {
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
			taskId: q(n),
			runId: Se(t.operation_run_id || t.run_id)
		};
	}
	return null;
}
async function Y(e, t) {
	let n = t.single ? Vn(t.result) : null;
	n && e.openTask ? await e.openTask(n.taskId, n.runId) : await e.openTasks({
		filters: {
			type: t.type,
			target: t.single && t.target || ""
		},
		...n || {}
	});
}
// src/features/accounts/useC2aReimport.ts
function Hn(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function Un(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(Un), Object.freeze(e)), e;
}
function Wn(e) {
	return Un(JSON.parse(JSON.stringify(e)));
}
var Gn = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败";
function Kn(e) {
	let t = /* @__PURE__ */ new Map();
	for (let n of [e.skipped, e.failed]) for (let e of Array.isArray(n) ? n : []) {
		let n = e && typeof e == "object" ? e : {}, r = String(n.reason || n.error || n.error_code || "服务端未返回原因，请重试");
		t.set(r, (t.get(r) || 0) + 1);
	}
	return t.size ? `；未入队原因：${[...t].slice(0, 3).map(([e, t]) => `${e}${t > 1 ? `（${t} 个）` : ""}`).join("；")}${t.size > 3 ? `；另有 ${t.size - 3} 类原因` : ""}` : "；未入队原因：服务端未返回原因，请重试";
}
function qn(e) {
	return [
		"queued",
		"skipped",
		"failed"
	].flatMap((t, n) => (Array.isArray(e[t]) ? e[t] : []).map((e) => ({
		item: Hn(e),
		state: [
			"已入队",
			"未入队",
			"入队失败"
		][n]
	})));
}
function Jn(t, n = {}) {
	let r = M(!1), i = M(!1), a = g([]), o = g(null), s = null, c = null, l = !1, u = k(() => o.value ? qn(o.value) : []), d = k(() => u.value.filter((e) => Number(e.item.task_id) > 0)), f = k(() => {
		let e = o.value;
		return e ? `C2A 重新导入：已入队 ${Number(e.queued_count ?? (Array.isArray(e.queued) ? e.queued.length : 0))} 个，未入队 ${Number(e.skipped_count ?? (Array.isArray(e.skipped) ? e.skipped.length : 0)) + Number(e.failed_count ?? (Array.isArray(e.failed) ? e.failed.length : 0))} 个` : "";
	});
	function p(e, n = null) {
		if (l) return !1;
		if (r.value) return t.notify("C2A 同步确认窗口不可用，请刷新页面后重试"), !1;
		let o = e.accountIds.map((e) => {
			if (!/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
			return Number(e);
		});
		return o.length ? (s = Wn(e), a.value = Object.freeze([...o]), c = n, i.value = !1, r.value = !0, !0) : (t.notify("请先选择账号"), !1);
	}
	function m(e = "cancel", t = !1) {
		if (!r.value || i.value && !t) return !1;
		let o = c;
		return r.value = !1, a.value = [], s = null, c = null, n.closed?.(o, e), !0;
	}
	async function h(e, n) {
		try {
			await e();
		} catch (e) {
			t.notify(n + Gn(e));
		}
	}
	function _(e) {
		o.value = Wn(Hn(e));
	}
	function v(e = d.value.map((e) => e.item)) {
		let n = e.length === 1 ? e[0] : null, r = n ? Vn(n) : null;
		return h(() => t.openTasks({
			filters: {
				type: "c2a_session_reimport",
				target: ""
			},
			taskId: r?.taskId,
			runId: r?.runId ?? null
		}), "C2A 请求已处理，打开任务失败: ");
	}
	async function y() {
		if (l || !r.value || !s || !a.value.length || i.value) return;
		let e = [...a.value], n = s, o = c;
		i.value = !0;
		let u = t.beginBusy?.(o, "提交导入…"), d;
		try {
			d = Hn(await t.request("/api/accounts/c2a/sync-bulk", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({ account_ids: e })
			}));
		} catch (e) {
			t.notify(`重新导入 C2A 失败：${Gn(e)}。请检查后再次提交。`), i.value = !1, u?.(), t.selectionChanged?.(n);
			return;
		}
		let f = !1;
		try {
			let e = Number(d.skipped_count ?? (Array.isArray(d.skipped) ? d.skipped.length : 0)) + Number(d.failed_count ?? (Array.isArray(d.failed) ? d.failed.length : 0)), r = e ? Kn(d) : "";
			d.accepted ? (f = Number(d.queued_count ?? (Array.isArray(d.queued) ? d.queued.length : 0)) > 0, t.notify(`C2A 重新导入已入队 ${d.queued_count ?? (Array.isArray(d.queued) ? d.queued.length : 0)} 个，未入队 ${e} 个，请在任务中心查看结果${r}`)) : (t.notify(e ? `C2A 已重新导入 ${d.updated_count || 0} 个，跳过/失败 ${e} 个${r}` : `C2A 已重新导入 ${d.updated_count || 0} 个`), await h(() => t.refreshAccounts(n), "C2A 请求已处理，页面更新失败: "));
		} catch (e) {
			t.notify("C2A 请求已处理，回执更新失败: " + Gn(e));
		} finally {
			i.value = !1;
			try {
				u?.();
			} finally {
				l || m(f ? "submitted" : "cancel", !0);
			}
		}
		f && !l && await h(() => Y({
			openTasks: t.openTasks,
			openTask: t.openTask
		}, {
			single: !1,
			type: "c2a_session_reimport",
			target: "",
			result: d
		}), "C2A 请求已处理，打开任务失败: ");
	}
	return e(() => {
		l = !0, m("cancel", !0);
	}), {
		isOpen: r,
		submitting: i,
		accountIds: a,
		result: o,
		receiptEntries: u,
		taskEntries: d,
		summary: f,
		open: p,
		close: m,
		submit: y,
		showResult: _,
		openTasks: v
	};
}
// src/features/accounts/useAccountEmailChange.ts
function Yn(e) {
	return JSON.parse(JSON.stringify(e));
}
function Xn(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(Xn), Object.freeze(e)), e;
}
function Zn(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function Qn(e) {
	return e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败，请稍后重试";
}
function $n(e) {
	return [...new Set((Array.isArray(e?.accountIds) ? e.accountIds : []).map(Number).filter((e) => Number.isSafeInteger(e) && e > 0).map(String))];
}
function er(e, t) {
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
function tr(e) {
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
function nr(t, n = {}) {
	let r = M(!1), i = M(0), a = M("single"), o = g(null), s = g(null), c = g([]), l = g([]), u = M(""), d = M("idle"), f = M(""), p = M(!1), m = k(() => d.value !== "ready" || !l.value.some((e) => e.enabled)), h = null, _ = !1, v = (e) => !_ && h === e && i.value === e.generation && r.value;
	function y({ restoreFocus: e = !0 } = {}) {
		let t = h;
		t && (h = null, ++i.value, t.controller.abort(), r.value = !1, o.value = null, s.value = null, c.value = [], l.value = [], u.value = "", d.value = "idle", f.value = "", p.value = !1, n.closed?.(e, t.trigger, i.value));
	}
	async function b(e, r) {
		try {
			let n = Zn(await t.request("/api/email-sources", { signal: e.controller.signal }));
			if (!v(e)) return;
			l.value = Xn((Array.isArray(n.sources) ? n.sources : []).map((e) => {
				let t = Zn(e);
				return {
					value: String(t.value || ""),
					label: String(t.label || t.value || ""),
					enabled: !!t.enabled,
					reason: String(t.reason || "")
				};
			}));
			let i = l.value.filter((e) => e.enabled);
			u.value = (i.find((e) => e.value === r) || i[0])?.value || "", d.value = "ready", f.value = i.length ? "" : "没有已配置且可用的新邮箱来源";
		} catch (t) {
			if (!v(e)) return;
			d.value = "failed", l.value = [], u.value = "", f.value = `邮箱来源读取失败：${Qn(t)}`;
		}
		v(e) && n.sourcesReady?.(e.generation);
	}
	function x(e, t, m, g, v) {
		if (_) return !1;
		let x = Xn(Yn({
			...g,
			accountIds: t
		}));
		y({ restoreFocus: !1 });
		let S = {
			generation: ++i.value,
			mode: e,
			account: m,
			accountIds: Xn([...t]),
			context: x,
			trigger: v,
			controller: new AbortController(),
			submitting: !1
		};
		return h = S, a.value = e, o.value = m, c.value = S.accountIds, s.value = x, r.value = !0, d.value = "loading", u.value = "", f.value = "", l.value = [], p.value = !1, n.opened?.(S.generation), b(S, String(m?.email_source || "").trim().toLowerCase()), !0;
	}
	function S(e, n, r = null) {
		let i = Number(e), a = String(i), o = n?.rowHints?.find((e) => String(e.id) === a);
		return !Number.isSafeInteger(i) || i <= 0 || !$n(n).includes(a) || !o ? (t.notify("账号详情暂不可用，请先刷新列表"), !1) : x("single", [a], Xn({
			id: i,
			email: String(o.email || ""),
			email_source: String(o.email_source || "")
		}), n, r);
	}
	function C(e, n = null) {
		let r = $n(e);
		return r.length ? r.length > 500 ? (t.notify("单次最多换绑 500 个账号"), !1) : x("bulk", r, null, e, n) : (t.notify("请先选择账号"), !1);
	}
	function w(e, n) {
		try {
			Promise.resolve(e()).catch((e) => t.notify(n + Qn(e)));
		} catch (e) {
			t.notify(n + Qn(e));
		}
	}
	async function T() {
		let e = h;
		if (!e || !v(e) || e.submitting) return;
		let n = u.value;
		if (d.value !== "ready" || !n || !l.value.some((e) => e.value === n && e.enabled)) {
			f.value = "请选择新邮箱来源";
			return;
		}
		f.value = "", p.value = !0, e.submitting = !0;
		let r;
		try {
			r = Zn(await t.request(e.mode === "bulk" ? "/api/accounts/email-change-bulk" : `/api/accounts/${e.account.id}/email-change`, {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify(e.mode === "bulk" ? {
					account_ids: e.accountIds.map(Number),
					email_source: n
				} : { email_source: n })
			}));
		} catch (e) {
			t.notify("换绑邮箱失败: " + Qn(e));
			return;
		} finally {
			e.submitting = !1, v(e) && (p.value = !1);
		}
		let i = v(e);
		if (e.mode === "bulk") {
			let e = Number(r.started_count ?? (Array.isArray(r.started) ? r.started.length : 0)), n = Number(r.skipped_count ?? (Array.isArray(r.skipped) ? r.skipped.length : 0)) + Number(r.failed_count ?? (Array.isArray(r.failed) ? r.failed.length : 0)), i = n && tr(r) ? Kn(r) : "";
			t.notify(`批量换绑已入队 ${e} 个${n ? `，跳过 ${n} 个${i}` : ""}`);
		} else t.notify(String(r.message || `邮箱换绑已入队 · 任务 #${r.task_id || "-"}`));
		i && y({ restoreFocus: !1 }), w(() => t.refreshAccounts(e.context), "换绑已受理，刷新账号失败："), i && !_ && !h && er(r, e.mode) && w(() => Y({
			openTasks: t.openTasks,
			openTask: t.openTask
		}, {
			single: e.mode === "single",
			type: "email_change",
			target: e.mode === "single" ? e.account.email || String(e.account.id) : "",
			result: r
		}), "换绑已受理，打开任务失败：");
	}
	return e(() => {
		_ = !0, y();
	}), {
		isOpen: r,
		generation: i,
		mode: a,
		account: o,
		context: s,
		accountIds: c,
		sources: l,
		source: u,
		sourceStatus: d,
		sourceDisabled: m,
		error: f,
		submitting: p,
		openSingle: S,
		openBulk: C,
		close: y,
		submit: T
	};
}
// src/features/accounts/EmailChange.vue?vue&type=script&setup=true&lang.ts
var rr = [
	"aria-hidden",
	"data-account-id",
	"data-account-ids"
], ir = {
	class: "email-change-dialog",
	role: "document"
}, ar = { class: "email-change-head" }, or = { id: "emailChangeTitle" }, sr = { id: "emailChangeAccountLabel" }, cr = {
	class: "email-change-field",
	for: "emailChangeSource"
}, lr = ["disabled"], ur = { value: "" }, dr = [
	"value",
	"disabled",
	"title",
	"data-reason"
], fr = ["hidden"], pr = { class: "email-change-foot" }, mr = ["disabled"], hr = /* @__PURE__ */ n({
	__name: "EmailChange",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = M(), s = M(), l = M(), d = !1, f = null;
		function p() {
			let e = f;
			f = null, e?.isConnected && e.focus({ preventScroll: !0 });
		}
		let m = nr(r.deps, {
			opened(e) {
				f = null, t(() => {
					!d && m.generation.value === e && m.isOpen.value && (s.value?.setCustomValidity(""), r.deps.syncModalScrollLock(), l.value?.focus({ preventScroll: !0 }));
				});
			},
			sourcesReady(e) {
				t(() => {
					!d && m.generation.value === e && m.isOpen.value && s.value?.focus({ preventScroll: !0 });
				});
			},
			closed(e, n, i) {
				f = e ? n : null, t(() => {
					d || m.generation.value !== i || m.isOpen.value || (r.deps.syncModalScrollLock(), p());
				});
			}
		}), { isOpen: g, account: _, accountIds: y, mode: T, sources: D, source: A, sourceStatus: j, sourceDisabled: N, error: F, submitting: I } = m, L = k(() => g.value && T.value === "bulk" ? "批量换绑邮箱" : "换绑邮箱"), R = k(() => g.value ? T.value === "bulk" ? `已选 ${y.value.length} 个账号 · 将按账号分别领取新邮箱` : `账号 #${_.value?.id} · 当前邮箱 ${_.value?.email || "-"}` : ""), V = k(() => j.value === "loading" ? "正在读取邮箱来源…" : j.value === "failed" ? "邮箱来源读取失败" : j.value === "ready" ? "请选择邮箱来源" : "打开弹窗后读取可用来源");
		function H(e) {
			return e || (document.activeElement instanceof HTMLElement ? document.activeElement : null);
		}
		function ee(e, t, n = null) {
			return m.openSingle(e, t, H(n));
		}
		function U(e, t = null) {
			return m.openBulk(e, H(t));
		}
		function W(e = {}) {
			m.close(e);
		}
		async function te() {
			s.value?.setCustomValidity(""), !s.value?.checkValidity() || !A.value || N.value ? (s.value?.setCustomValidity("请选择新邮箱来源"), m.error.value = "请选择新邮箱来源", s.value?.reportValidity(), s.value?.focus()) : await m.submit();
		}
		function ne(e) {
			if (!g.value) return;
			if (e.key === "Escape") {
				e.preventDefault(), W();
				return;
			}
			if (e.key !== "Tab") return;
			let t = Array.from(a.value?.querySelectorAll("button, select, [href], [tabindex]:not([tabindex=\"-1\"])") || []).filter((e) => !("disabled" in e && e.disabled) && !e.hidden), n = t[0], r = t.at(-1);
			e.shiftKey && document.activeElement === n ? (e.preventDefault(), r?.focus()) : !e.shiftKey && document.activeElement === r && (e.preventDefault(), n?.focus());
		}
		return document.addEventListener("keydown", ne), E(() => {
			d = !0, document.removeEventListener("keydown", ne), m.close();
		}), c(() => {
			r.deps.syncModalScrollLock(), p();
		}), n({
			openSingle: ee,
			openBulk: U,
			close: W
		}), (e, t) => (i(), S(b, { to: "#accountEmailChangeHost" }, [C("div", {
			ref_key: "modal",
			ref: a,
			id: "emailChangeModal",
			class: x(["email-change-modal", { hidden: !z(g) }]),
			role: "dialog",
			"aria-modal": "true",
			"aria-hidden": !z(g),
			"aria-labelledby": "emailChangeTitle",
			"aria-describedby": "emailChangeNote",
			"data-account-id": z(g) && z(T) === "single" ? String(z(_)?.id) : "",
			"data-account-ids": z(g) && z(T) === "bulk" ? JSON.stringify(z(y).map(Number)) : "",
			onClick: t[3] ||= O((e) => W(), ["self"])
		}, [C("div", ir, [C("div", ar, [C("div", null, [
			t[4] ||= C("div", { class: "data-panel-kicker" }, "PROTOCOL OPERATION", -1),
			C("h2", or, w(L.value), 1),
			C("p", sr, w(R.value), 1)
		]), C("button", {
			ref_key: "closeButton",
			ref: l,
			id: "btnCloseEmailChange",
			type: "button",
			class: "account-detail-close",
			"aria-label": "关闭换绑邮箱",
			onClick: t[0] ||= (e) => W()
		}, "×", 512)]), C("form", {
			id: "emailChangeForm",
			class: "email-change-form",
			novalidate: "",
			onSubmit: O(te, ["prevent"])
		}, [
			C("label", cr, [
				t[5] ||= C("span", null, "新邮箱来源", -1),
				P(C("select", {
					ref_key: "select",
					ref: s,
					id: "emailChangeSource",
					"onUpdate:modelValue": t[1] ||= (e) => u(A) ? A.value = e : null,
					name: "email_source",
					required: "",
					disabled: z(N),
					"aria-describedby": "emailChangeSourceHelp emailChangeSourceError"
				}, [C("option", ur, w(V.value), 1), (i(!0), B(v, null, o(z(D), (e, t) => (i(), B("option", {
					key: `${e.value}:${t}`,
					value: e.value,
					disabled: !e.enabled,
					title: e.reason,
					"data-reason": e.reason
				}, w(e.label) + w(e.enabled ? "" : "（不可用）"), 9, dr))), 128))], 8, lr), [[h, z(A)]]),
				t[6] ||= C("small", { id: "emailChangeSourceHelp" }, "系统会从所选邮箱池自动领取新地址，并读取新邮箱验证码。", -1),
				C("small", {
					id: "emailChangeSourceError",
					class: "email-change-error",
					role: "alert",
					hidden: !z(F)
				}, w(z(F)), 9, fr)
			]),
			t[7] ||= C("div", {
				id: "emailChangeNote",
				class: "email-change-note"
			}, "换绑、Recent Login 和验证码校验全部走协议任务，不会启动浏览器。成功写回后会自动创建一次协议查活任务刷新 AT。", -1),
			C("div", pr, [C("button", {
				id: "btnCancelEmailChange",
				type: "button",
				class: "jobs-tb-btn",
				onClick: t[2] ||= (e) => W()
			}, "取消"), C("button", {
				id: "btnSubmitEmailChange",
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				disabled: z(I)
			}, w(z(I) ? "提交中…" : "开始换绑"), 9, mr)])
		], 32)])], 10, rr)]));
	}
}), gr = { class: "c2a-reimport-confirm-head" }, _r = ["disabled"], vr = { class: "c2a-reimport-confirm-body" }, yr = { class: "c2a-reimport-confirm-scope" }, br = { id: "c2aReimportConfirmCountV2" }, xr = ["hidden"], Sr = { class: "c2a-reimport-confirm-foot" }, Cr = ["disabled"], wr = ["disabled"], Tr = /* @__PURE__ */ n({
	__name: "C2aReimport",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = M(), o = !1, s = 0, c = 0, l;
		function u(e, t) {
			!o && e?.isConnected && typeof e.focus == "function" && (e.focus({ preventScroll: !0 }), l = requestAnimationFrame(() => {
				if (l = void 0, o || c !== t || d.isOpen.value) return;
				let n = e.closest("#accountsMoreActionsV2"), r = n?.open === !1 ? n.querySelector("summary") : e;
				r?.isConnected && r.focus({ preventScroll: !0 });
			}));
		}
		let d = Jn({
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
		}), (e, t) => (i(), S(b, { to: "#accountC2aConfirmHost" }, [C("dialog", {
			ref_key: "dialog",
			ref: a,
			onClose: _,
			onCancel: v,
			id: "c2aReimportConfirmModal",
			"aria-labelledby": "c2aReimportConfirmTitle",
			"aria-describedby": "c2aReimportConfirmDescription"
		}, [
			C("div", gr, [t[3] ||= C("div", null, [
				C("p", { class: "c2a-reimport-confirm-kicker" }, "本地 AT · 远端账号同步"),
				C("h3", { id: "c2aReimportConfirmTitle" }, "批量同步到 C2A"),
				C("p", { id: "c2aReimportConfirmDescription" }, "查到唯一的同邮箱 C2A 账号时覆盖 AT；未找到时新建账号。")
			], -1), C("button", {
				type: "button",
				class: "c2a-reimport-confirm-close",
				id: "btnCloseC2aReimportV2",
				disabled: z(p),
				onClick: t[0] ||= (e) => g(),
				"aria-label": "关闭 C2A 同步确认窗口"
			}, "×", 8, _r)]),
			C("div", vr, [
				C("p", yr, [
					t[4] ||= V("将为 ", -1),
					C("strong", br, w(z(m).length), 1),
					t[5] ||= V(" 个已选账号创建同步任务。", -1)
				]),
				t[6] ||= C("section", {
					class: "c2a-reimport-confirm-note",
					"aria-labelledby": "c2aReimportConfirmScopeTitle"
				}, [C("h4", { id: "c2aReimportConfirmScopeTitle" }, "更新范围"), C("ul", null, [C("li", null, "任务执行时读取本地保存的当前 AT；不会刷新本地 AT，也不会重新登录。"), C("li", null, "按完整邮箱匹配 C2A 账号：唯一匹配时覆盖 AT，未找到时新建；同邮箱存在多条账号时不执行覆盖。")])], -1),
				t[7] ||= C("section", {
					class: "c2a-reimport-confirm-note",
					"aria-labelledby": "c2aReimportConfirmSafetyTitle"
				}, [C("h4", { id: "c2aReimportConfirmSafetyTitle" }, "提交安全条件"), C("p", null, "任务写入前会确认 C2A 的“自动移除异常账号”和“自动移除限流账号”都已关闭；无法确认或任一开关开启时，不会发送更新。执行期间请保持两个开关关闭。")], -1),
				t[8] ||= C("section", {
					class: "c2a-reimport-confirm-note c2a-reimport-confirm-note--warning",
					"aria-labelledby": "c2aReimportConfirmSideEffectTitle"
				}, [C("h4", { id: "c2aReimportConfirmSideEffectTitle" }, "C2A 端状态可能变化"), C("p", null, "当前 C2A 通用更新接口会按自身规则清除凭据错误。AT 更新确认后，异常账号可能恢复正常；最终以 C2A 状态和任务回执为准。")], -1),
				C("p", {
					class: "c2a-reimport-confirm-status",
					id: "c2aReimportConfirmStatusV2",
					role: "status",
					"aria-live": "polite",
					"aria-atomic": "true",
					hidden: !z(p)
				}, w(z(p) ? "正在创建 C2A 同步任务…" : ""), 9, xr)
			]),
			C("div", Sr, [C("button", {
				type: "button",
				class: "jobs-tb-btn",
				id: "btnCancelC2aReimportV2",
				disabled: z(p),
				onClick: t[1] ||= (e) => g()
			}, "取消", 8, Cr), C("button", {
				type: "button",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				id: "btnConfirmC2aReimportV2",
				disabled: z(p),
				onClick: t[2] ||= (...e) => z(d).submit && z(d).submit(...e)
			}, w(z(p) ? "正在提交…" : "提交并入队"), 9, wr)])
		], 544)]));
	}
}), Er = ["hidden"], Dr = [
	"data-registration-retry-result",
	"data-registration-retry-task-id",
	"data-registration-retry-run-id",
	"onClick"
], Or = /* @__PURE__ */ n({
	__name: "RegistrationRetryReceipt",
	props: { notify: { type: Function } },
	setup(e, { expose: t }) {
		let n = e, r = g(null), a = M(0), s = !1;
		function c(e) {
			return Array.isArray(e) ? Object.freeze(e.map(c)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, c(t)]))) : e;
		}
		let l = k(() => Array.isArray(r.value?.result.started) ? r.value.result.started : []), u = k(() => Array.isArray(r.value?.result.reused) ? r.value.result.reused : []), d = k(() => Array.isArray(r.value?.result.skipped) ? r.value.result.skipped : []), f = k(() => [...l.value, ...u.value]), p = (e) => e.operation_task_id || e.task_id, h = (e) => p(e) ? e.operation_run_id || e.run_id : void 0, _ = (e) => p(e) || e.job_id;
		function y(e, t, n) {
			s || (r.value = {
				result: c(e),
				context: c(t),
				open: n
			}, ++a.value);
		}
		async function x(e = f.value) {
			if (s || !r.value) return;
			let t = r.value.open;
			try {
				await t(c(e));
			} catch (e) {
				s || n.notify?.("注册重跑请求已处理，打开任务失败: " + (e instanceof Error ? e.message : "请求失败"));
			}
		}
		return E(() => {
			s = !0, r.value = null;
		}), t({
			showResult: y,
			openTasks: x
		}), (e, t) => (i(), S(b, { to: "#accountRegistrationReceiptHost" }, [C("div", {
			id: "accountRegistrationRetryResultV2",
			class: "column-filter-summary account-search-summary",
			hidden: !f.value.length && !d.value.length
		}, [f.value.length ? (i(), B("button", {
			key: 0,
			type: "button",
			class: "jobs-tb-btn",
			"data-registration-retry-tasks": "",
			onClick: t[0] ||= (e) => x()
		}, "打开任务中心")) : m("", !0), f.value.length || d.value.length ? (i(), B("details", { key: a.value }, [C("summary", null, "查看注册重跑" + w(d.value.length ? "任务及跳过原因" : "任务"), 1), C("ul", null, [(i(!0), B(v, null, o(f.value, (e, t) => (i(), B("li", { key: `task-${t}` }, [V("账号 #" + w(e.account_id) + " · " + w(t < l.value.length ? "已创建" : "进行中") + " ", 1), C("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-registration-retry-result": t,
			"data-registration-retry-task-id": p(e) || void 0,
			"data-registration-retry-run-id": h(e) || void 0,
			onClick: (t) => x([e])
		}, "查看任务" + w(_(e) ? ` #${_(e)}` : ""), 9, Dr)]))), 128)), (i(!0), B(v, null, o(d.value, (e, t) => (i(), B("li", { key: `skipped-${t}` }, "账号 #" + w(e.account_id) + " · " + w(e.reason || e.error || "当前不可重跑"), 1))), 128))])])) : m("", !0)], 8, Er)]));
	}
}), kr = {
	key: 0,
	class: "ac-operation-receipts",
	open: ""
}, Ar = { class: "ac-operation-receipt-list" }, jr = { class: "ac-operation-receipt-row" }, Mr = { role: "status" }, Nr = ["disabled", "onClick"], Pr = ["onClick"], Fr = {
	key: 0,
	class: "ac-operation-receipt-row"
}, Ir = ["onClick"], Lr = /*#__PURE__*/ L(/* @__PURE__ */ n({
	__name: "AccountOperationReceipts",
	props: { receipts: {} },
	setup(e) {
		let t = e, n = k(() => t.receipts.entries.value), r = new Intl.DateTimeFormat("zh-CN", {
			month: "numeric",
			day: "numeric",
			hour: "2-digit",
			minute: "2-digit",
			second: "2-digit"
		});
		return (t, a) => n.value.length ? (i(), B("details", kr, [C("summary", null, w(n.value.length) + " 次提交需核对回执", 1), C("ul", Ar, [(i(!0), B(v, null, o(n.value, (t) => (i(), B("li", { key: t.key }, [C("div", jr, [
			C("strong", null, w(t.label) + " · " + w(t.count) + " 个账号 · " + w(z(r).format(t.submittedAt)), 1),
			C("span", Mr, w(t.message), 1),
			C("button", {
				class: "ac-button",
				type: "button",
				disabled: t.loading,
				onClick: (n) => e.receipts.lookup(t.key)
			}, w(t.loading ? "查询中…" : "查询回执"), 9, Nr),
			C("button", {
				class: "ac-link",
				type: "button",
				onClick: (n) => e.receipts.dismiss(t.key)
			}, "移除此提示", 8, Pr)
		]), t.items.length ? (i(), B("div", Fr, [(i(!0), B(v, null, o(t.items, (t) => (i(), B("button", {
			key: `${t.task_id}:${t.run_id}`,
			class: "ac-link",
			type: "button",
			onClick: (n) => e.receipts.open(t)
		}, [V(" 任务 #" + w(t.task_id), 1), t.run_id ? (i(), B(v, { key: 0 }, [V(" · 执行 #" + w(t.run_id), 1)], 64)) : m("", !0)], 8, Ir))), 128))])) : m("", !0)]))), 128))])])) : m("", !0);
	}
}), [["__scopeId", "data-v-216648e7"]]), Rr = ["aria-busy"], zr = { class: "ac-import-dialog__head" }, Br = ["disabled"], Vr = { class: "ac-import-dialog__body" }, Hr = {
	key: 0,
	class: "ac-import-dialog__error",
	role: "alert"
}, Ur = { class: "ac-import-dialog__field" }, Wr = ["value", "disabled"], Gr = {
	key: 1,
	class: "ac-import-dialog__result",
	"aria-label": "逐行导入结果"
}, Kr = { class: "ac-import-dialog__rows" }, qr = {
	key: 0,
	class: "ac-import-dialog__reason"
}, Jr = { class: "ac-import-dialog__foot" }, Yr = ["disabled"], Xr = ["disabled"], Zr = /* @__PURE__ */ n({
	__name: "AccountManualImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, n = M();
		Ce(n, () => t.owner.state.open, () => t.active);
		let r = {
			imported: "已导入",
			duplicate: "已跳过",
			invalid: "无效"
		}, a = (e) => `is-${e}`, s = (e) => r[e.status] || e.status;
		function c() {
			t.owner.state.busy || t.owner.close();
		}
		return (t, r) => (i(), B(v, null, [C("button", {
			id: "btnOpenAccountImport",
			type: "button",
			class: "ac-button ac-button--primary ac-import-entry",
			onClick: r[0] ||= (...t) => e.owner.open && e.owner.open(...t)
		}, "批量导入账号"), C("dialog", {
			ref_key: "dialog",
			ref: n,
			class: "ac-import-dialog",
			"aria-labelledby": "accountManualImportTitle",
			"aria-describedby": "accountManualImportDescription",
			"aria-busy": e.owner.state.busy,
			onCancel: O(c, ["prevent"]),
			onClick: r[5] ||= (e) => e.target === n.value && c()
		}, [
			C("div", zr, [r[6] ||= C("div", null, [C("h2", { id: "accountManualImportTitle" }, "批量导入账号"), C("p", { id: "accountManualImportDescription" }, "每行一条：邮箱----密码----2FA密钥[----邮箱取码链接]")], -1), C("button", {
				id: "btnCloseAccountImport",
				type: "button",
				class: "ac-button",
				disabled: e.owner.state.busy,
				onClick: r[1] ||= (...t) => e.owner.close && e.owner.close(...t)
			}, "关闭", 8, Br)]),
			C("div", Vr, [
				r[8] ||= C("p", { class: "ac-import-dialog__hint" }, "前三项必填；缺少邮箱取码链接的行会标记为邮箱失效。已有账号和批内重复会跳过。", -1),
				e.owner.state.error ? (i(), B("p", Hr, w(e.owner.state.error), 1)) : m("", !0),
				C("label", Ur, [r[7] ||= C("span", null, "账号内容", -1), C("textarea", {
					"aria-label": "账号内容",
					value: e.owner.state.text,
					disabled: e.owner.state.busy,
					placeholder: "邮箱----密码----2FA密钥----邮箱取码链接",
					autocomplete: "off",
					spellcheck: "false",
					onInput: r[2] ||= (t) => e.owner.update(t.target.value)
				}, null, 40, Wr)]),
				e.owner.state.result?.rows.length ? (i(), B("section", Gr, [C("ul", Kr, [(i(!0), B(v, null, o(e.owner.state.result.rows, (e) => (i(), B("li", { key: `${e.line}-${e.status}` }, [
					C("span", { class: x(["ac-import-dialog__status", a(e.status)]) }, w(s(e)), 3),
					C("span", null, "第 " + w(e.line) + " 行", 1),
					e.reason ? (i(), B("span", qr, w(e.reason), 1)) : m("", !0)
				]))), 128))])])) : m("", !0)
			]),
			C("div", Jr, [C("button", {
				type: "button",
				class: "ac-button",
				disabled: e.owner.state.busy,
				onClick: r[3] ||= (...t) => e.owner.close && e.owner.close(...t)
			}, "取消", 8, Yr), C("button", {
				id: "btnSubmitAccountImport",
				type: "button",
				class: "ac-button ac-button--primary",
				disabled: e.owner.state.busy || !e.owner.state.text.trim(),
				onClick: r[4] ||= (...t) => e.owner.submit && e.owner.submit(...t)
			}, w(e.owner.state.busy ? "导入中…" : "导入账号"), 9, Xr)])
		], 40, Rr)], 64));
	}
});
// src/features/accounts/useAccountManualImport.ts
function Qr(e, t) {
	let n = y({
		open: !1,
		text: "",
		busy: !1,
		error: "",
		result: null
	}), r = !1, i = !1, a = 0;
	function o() {
		++a, n.text = "", n.error = "", n.result = null;
	}
	function s(e) {
		++a, n.text = e, n.error = "", n.result = null;
	}
	async function c() {
		if (i || n.busy) return;
		let o = n.text;
		if (!o.trim()) {
			n.error = "请粘贴要导入的账号";
			return;
		}
		if (!r || document.hidden || !n.open) return;
		n.busy = !0, n.error = "";
		let s = a;
		try {
			let r = await e.importAccounts(o);
			if (i || s !== a) return;
			n.result = r, n.text = "";
			let c = `账号导入完成：新增 ${r.imported_count} 个，跳过 ${r.duplicate_count} 个，无效 ${r.invalid_count} 行`, l = "";
			try {
				await t.refresh() === !1 && (l = "账号列表刷新失败");
			} catch (e) {
				l = `账号列表刷新失败：${e instanceof Error ? e.message : "未知原因"}`;
			}
			let u = !!l || r.duplicate_count > 0 || r.invalid_count > 0;
			t.notify?.(l ? `${c}；${l}` : c, { tone: u ? "warning" : "success" });
		} catch (e) {
			if (i) return;
			n.error = e instanceof Error ? e.message : "账号导入失败，请稍后重试";
		} finally {
			n.busy = !1;
		}
	}
	function l() {
		i || (o(), n.open = !0);
	}
	function u() {
		n.open = !1, o();
	}
	function d(e) {
		r = e, e || u();
	}
	function f() {
		i = !0, u();
	}
	return {
		state: n,
		update: s,
		submit: c,
		open: l,
		close: u,
		setActive: d,
		dispose: f
	};
}
// src/features/accounts/AccountsPageShell.vue?vue&type=script&setup=true&lang.ts
var $r = {
	key: 0,
	class: "ac-team-target-banner",
	role: "region",
	"aria-label": "Team 候选选人"
}, ei = { class: "ac-team-target-banner__info" }, ti = { class: "ac-team-target-banner__actions" }, ni = ["disabled"], ri = ["disabled"], ii = { class: "ac-actions-row" }, ai = /* @__PURE__ */ n({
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
		let n = e, r = M(), o = M(), s = M(), c = M(), l = M(), u = M(), d = g(), p = g(n.initialCapabilities), h = M(0), _ = g({}), y = M(null), b = M(!1), x = Qr({ importAccounts: async (e) => {
			if (!n.api.importAccounts) throw Error("账号导入接口尚未就绪，请刷新页面后重试");
			return n.api.importAccounts(e);
		} }, {
			refresh: () => N().refreshForImport(),
			notify: (e, t) => n.callbacks.notify?.(e, t)
		}), T = !1, D = 0, O;
		function A() {
			++D, O?.abort(), O = void 0, b.value = !1;
		}
		function j() {
			A(), y.value = null;
		}
		function N() {
			if (!r.value) throw Error("账号列表正在加载，请稍后重试");
			return r.value;
		}
		async function P() {
			if (!y.value || b.value) return;
			let e = N().getActionContext();
			if (!e.accountIds.length) {
				n.callbacks.notify?.("请先选择账号");
				return;
			}
			let t = y.value.team_id, r = window.TeamsPage;
			r?.openJoinFromAccounts ? (j(), await r.openJoinFromAccounts({
				mode: "explicit",
				accountIds: [...e.accountIds],
				expectedEmails: { ...e.expectedEmails },
				targetTeamId: t
			})) : n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
		}
		async function F() {
			if (!T || !y.value || (d.value?.total || 0) < 1 || b.value) return;
			let e = window.TeamsPage;
			if (!e?.openJoinFromAccounts) {
				n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
				return;
			}
			let t = y.value.team_id, r = ++D, i = new AbortController();
			O = i, b.value = !0;
			let a = () => r === D && O === i && T && !i.signal.aborted;
			try {
				let n = N().getActionContext(), r = await H.freezeAccountSelection(t, n.querySnapshot, i.signal);
				if (!a() || y.value?.team_id !== t) return;
				y.value = null, await e.openJoinFromAccounts({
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
				r === D && (O = void 0, b.value = !1);
			}
		}
		function I() {
			let e = y.value?.team_id;
			j(), e && window.TeamsPage?.navigate?.({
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
			let t = y.value?.team_id || null;
			t && j();
			let r = window.TeamsPage;
			r?.openJoinFromAccounts ? r.openJoinFromAccounts({
				mode: "explicit",
				accountIds: [...e.accountIds],
				expectedEmails: { ...e.expectedEmails },
				targetTeamId: t
			}) : n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
		}
		let R = k(() => {
			h.value;
			let e = r.value?.getActionContext(), t = e?.archived === "all", i = e ? Object.fromEntries(Me(t).map((t) => [t.action, n.actions.isPending(t.action, e)])) : {};
			return i.reimportSelectedC2a = c.value?.isSubmitting === !0, {
				selectedCount: d.value?.selectedIds.length || 0,
				archived: d.value?.archived === "only",
				mixedArchive: t,
				pending: i,
				labels: _.value
			};
		});
		function ee(e, t, r) {
			if (n.actions.isSupported(e)) return n.actions.invoke(e, t, r);
			switch (e) {
				case "account-join-team":
				case "joinSelectedAccountsToTeam": return L(t);
				case "reimportSelectedC2a": return c.value?.open(t, r);
				case "openBulkEmailChangeForSelectedAccounts": return s.value?.openBulk(t, r);
				case "account-email-change": {
					let e = t.accountIds[0];
					if (!e) {
						n.callbacks.notify?.("请先选择账号");
						return;
					}
					return s.value?.openSingle(e, t, r);
				}
				default: return n.callbacks.invoke(e, t, r);
			}
		}
		async function U(e, t, n = null) {
			let r = ee(e, t, n);
			++h.value;
			try {
				await r;
			} finally {
				++h.value;
			}
		}
		function W(e, t) {
			return U("account-copy-secret:manual_import_line", N().getActionContext({ ids: [e] }), t);
		}
		let te = {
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
		}, ne = {
			notify: (e) => n.callbacks.notify?.(e),
			syncModalScrollLock: () => n.syncModalScrollLock()
		};
		return E(() => {
			T = !1, A(), x.dispose(), n.actions.dispose();
		}), t({
			setVisible: (e) => {
				T = e, e || A(), x.setActive(e), n.actions.setVisible(e), N().setVisible(e);
			},
			setArchived: (e) => N().setArchived(e),
			setAccountView: (e) => N().setViewScope(e),
			enterTeamCandidateMode: (e) => {
				A(), y.value = {
					team_id: String(e.team_id),
					effective_name: String(e.effective_name || "")
				};
			},
			clearTeamCandidateMode: j,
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
				++h.value;
			},
			setToolbarBusyLabel: (e, t) => {
				let n = { ..._.value };
				t ? n[e] = t : delete n[e], _.value = n;
			},
			closeMoreMenus: () => N().closeMoreMenus(),
			setCapabilities: (e) => {
				p.value = e;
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
		}), (t, n) => (i(), B(v, null, [
			f(On, {
				ref_key: "list",
				ref: r,
				adapter: e.adapter,
				api: e.api,
				presentation: e.presentation,
				callbacks: te
			}, {
				banner: a(() => [y.value && d.value?.visible ? (i(), B("div", $r, [C("div", ei, [C("span", null, [
					n[0] ||= V("正在为工作区【", -1),
					C("strong", null, w(y.value.effective_name || `#${y.value.team_id}`), 1),
					n[1] ||= V("】挑选候选账号 · 当前已勾选 ", -1),
					C("strong", null, w(R.value.selectedCount), 1),
					n[2] ||= V(" 个", -1)
				])]), C("div", ti, [
					C("button", {
						type: "button",
						class: "ac-button",
						disabled: R.value.selectedCount < 1 || b.value,
						onClick: P
					}, " 已选账号下一步 (" + w(R.value.selectedCount) + ") ", 9, ni),
					C("button", {
						type: "button",
						class: "ac-button",
						disabled: (d.value?.total || 0) < 1 || b.value,
						onClick: F
					}, w(b.value ? "正在固定名单…" : `按当前筛选结果全量加入 (${d.value?.total || 0})`), 9, ri),
					C("button", {
						type: "button",
						class: "ac-link",
						onClick: I
					}, " 退出选人并返回 Team ")
				])])) : m("", !0)]),
				actions: a(() => [C("div", ii, [f(We, {
					ref_key: "toolbar",
					ref: l,
					state: R.value,
					capabilities: p.value,
					"get-context": () => N().getActionContext(),
					invoke: U,
					notify: te.notify,
					"on-clear-selection": () => N().clearSelection()
				}, null, 8, [
					"state",
					"capabilities",
					"get-context",
					"notify",
					"on-clear-selection"
				]), f(Zr, {
					owner: z(x),
					active: z(T)
				}, null, 8, ["owner", "active"])])]),
				feedback: a(() => [e.actions.receipts ? (i(), S(Lr, {
					key: 0,
					receipts: e.actions.receipts
				}, null, 8, ["receipts"])) : m("", !0)]),
				_: 1
			}, 8, [
				"adapter",
				"api",
				"presentation"
			]),
			f(Bn, {
				ref_key: "drawer",
				ref: o,
				api: e.detailApi,
				presentation: e.detailPresentation,
				callbacks: ne,
				onCopyImport: W
			}, null, 8, ["api", "presentation"]),
			f(hr, {
				ref_key: "emailChange",
				ref: s,
				deps: e.emailChangeDependencies
			}, null, 8, ["deps"]),
			f(Tr, {
				ref_key: "c2a",
				ref: c,
				deps: e.c2aDependencies
			}, null, 8, ["deps"]),
			f(Or, {
				ref_key: "registrationReceipt",
				ref: u,
				notify: te.notify
			}, null, 8, ["notify"])
		], 64));
	}
});
// src/api/accounts.ts
function oi(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function X(e, t) {
	return typeof e == "number" && Number.isSafeInteger(e) && e >= t;
}
function si(e) {
	return oi(e) && e.ok === !0 && Array.isArray(e.items) && X(e.total, 0) && X(e.page, 1) && X(e.page_size, 1) && X(e.offset, 0) && X(e.limit, 1) && typeof e.revision == "string";
}
function ci() {
	throw new xe("账号查询返回了无效的响应，请刷新后重试。", 200, "account_response_invalid");
}
function li(e) {
	return oi(e) && e.ok === !0 && X(e.imported_count, 0) && X(e.duplicate_count, 0) && X(e.invalid_count, 0) && Array.isArray(e.rows) && e.rows.every((e) => oi(e) && X(e.line, 1) && (e.status === "imported" || e.status === "duplicate" || e.status === "invalid") && typeof e.reason == "string");
}
function ui() {
	throw new xe("账号导入返回了无效的响应，请重试。", 200, "account_import_response_invalid");
}
var di = "X-Account-Request-Key";
async function fi(e, t = K) {
	let n = await t("/api/accounts/operation-receipt", {
		method: "GET",
		cache: "no-store",
		headers: { [di]: e }
	});
	if (n?.ok !== !0 || typeof n.found != "boolean" || !Array.isArray(n.items) || n.found !== n.items.length > 0) throw Error("回执格式无效");
	return n.items.map((e) => ({
		task_id: q(e.task_id),
		run_id: Se(e.run_id)
	}));
}
function pi(e) {
	return {
		async list(t, n, r, i, a) {
			let o = e.toLegacy(t, {
				paged: "1",
				page: n,
				page_size: r
			});
			a?.includeFacets === !1 && o.set("include_facets", "0");
			let s = await K(`/api/accounts?${o}`, { signal: i });
			return si(s) && s.compact === !0 && oi(s.facets) && Array.isArray(s.search_terms) || ci(), s;
		},
		async statuses(t, n, r, i) {
			let a = e.toLegacy(t, {
				paged: "1",
				page: n,
				page_size: r
			});
			a.set("compact", "1");
			let o = await K(`/api/accounts/plan-check-status?${a}`, { signal: i });
			return si(o) && oi(o.queue) && Array.isArray(o.status_fields) && o.status_fields.every((e) => typeof e == "string") || ci(), o;
		},
		async planDetails(e, t) {
			if (!/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
			let n = await K(`/api/accounts/${encodeURIComponent(e)}/plan-details`, { signal: t });
			return oi(n) && n.ok === !0 && oi(n.item) && Object.hasOwn(n.item, "account_promotions") && Object.hasOwn(n.item, "promotion_query_snapshot") && Array.isArray(n.item.plan_check_country_results) || ci(), n;
		},
		async importAccounts(e) {
			let t = await K("/api/accounts/import", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({ text: e })
			});
			return li(t) || ui(), t;
		}
	};
}
// src/api/accountDetail.ts
function mi() {
	return { async roxyProfile(e, t) {
		if (!/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
		let n = await K(`/api/accounts/${encodeURIComponent(e)}/roxy-profile`, { signal: t });
		if (!n || typeof n != "object" || Array.isArray(n) || !("ok" in n) || n.ok !== !0 || !("profile_id" in n) || n.profile_id !== null && typeof n.profile_id != "string" || !("window_name" in n) || n.window_name !== null && typeof n.window_name != "string") throw new xe("账号详情返回了无效的响应，请重新打开详情重试。", 200, "account_response_invalid");
		return {
			ok: !0,
			profile_id: n.profile_id,
			window_name: n.window_name
		};
	} };
}
// src/features/accounts/operationReceipts.ts
var hi = "turb_account_operation_receipts", gi = /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})$/, _i = 1e4;
function vi() {
	try {
		let e = JSON.parse(sessionStorage.getItem(hi) || "[]");
		return Array.isArray(e) ? e.filter((e) => e && typeof e == "object" && typeof e.key == "string" && gi.test(e.key) && typeof e.label == "string" && Number.isSafeInteger(e.count) && e.count > 0 && Number.isSafeInteger(e.submittedAt) && e.submittedAt > 0) : [];
	} catch {
		return [];
	}
}
function yi(e) {
	try {
		sessionStorage.setItem(hi, JSON.stringify(e));
	} catch {}
}
function bi(e) {
	return {
		...e,
		items: [],
		message: "受理结果未确认，可能已入队。",
		loading: !1
	};
}
function xi(e, t) {
	let n = g(vi().map(bi)), r = (e, t) => {
		n.value = n.value.map((n) => n.key === e ? {
			...n,
			...t
		} : n);
	};
	function i(e) {
		n.value = n.value.filter((t) => t.key !== e), yi(vi().filter((t) => t.key !== e));
	}
	async function a(t, r, a) {
		let o = crypto.randomUUID?.() ?? Array.from(crypto.getRandomValues(/* @__PURE__ */ new Uint8Array(16)), (e) => e.toString(16).padStart(2, "0")).join(""), s = {
			key: o,
			label: t,
			count: r,
			submittedAt: e.now().getTime()
		};
		yi([s, ...vi()]);
		let c;
		try {
			let e = new Promise((e, t) => {
				c = setTimeout(() => t(/* @__PURE__ */ Error("等待受理超时")), _i);
			}), t = await Promise.race([a(o), e]);
			return i(o), t;
		} catch (r) {
			if (r instanceof xe && (r.unavailableFeature || r.status >= 400 && r.status < 500 && r.status !== 408)) throw i(o), r;
			n.value = [bi(s), ...n.value];
			let a = r instanceof xe ? `。${r.message}` : "";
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
				let n = await fi(t, (t, n) => e.request(t, n));
				r(t, {
					items: n,
					message: n.length ? `当前查到 ${n.length} 条任务回执` : "暂未查到任务回执，原请求可能仍在处理中。"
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
			entries: R(n),
			lookup: o,
			open: s,
			dismiss: i
		}
	};
}
// src/features/accounts/queuedMailPolling.ts
var Si = 30, Ci = 10;
function wi(e, t, n, r) {
	let i = /* @__PURE__ */ new Set(), a;
	function o() {
		for (let e of [...i]) e();
	}
	function s(r) {
		return n(r) ? new Promise((a) => {
			let o, s = () => {
				t.clearScheduled(o), i.delete(s), a(!1);
			};
			i.add(s), o = e.schedule(() => {
				i.delete(s), a(n(r));
			}, 1500);
		}) : Promise.resolve(!1);
	}
	async function c(e, i, o) {
		let c = {
			ids: e,
			attempts: 0
		};
		if (a?.generation === o) {
			e.length && a.targets.add(c);
			return;
		}
		let l = {
			generation: o,
			targets: new Set(e.length ? [c] : [])
		};
		a = l;
		let u = 0, d = 0;
		try {
			for (await t.pollStatuses(i); l.targets.size && await s(o);) {
				let e = [...l.targets], a = await t.pollStatuses(i);
				if (!n(o)) return;
				++u;
				let s = !1;
				for (let n of e) {
					let e = a ? n.ids.map((e) => t.getRowSnapshot(String(e))).filter((e) => e != null) : [];
					a && !e.length && (s = !0);
					let r = e.length > 0 && e.every((e) => {
						let t = e.deactivation_mail_scan_status;
						return typeof t == "string" && t !== "" && t !== "queued" && t !== "running";
					});
					(++n.attempts >= Si || r) && l.targets.delete(n);
				}
				s && (u - d >= Ci || !l.targets.size) && (d = u, await r(() => t.refresh(i), () => n(o)));
			}
		} finally {
			a === l && (a = void 0);
		}
	}
	return {
		readResults: c,
		stopWaiting: o
	};
}
// src/features/accounts/queuedActions.ts
var Ti = {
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
}, Ei = {
	plan: "plan_check",
	live: "live_check",
	token: "token_refresh",
	mail: "deactivation_mail"
}, Di = {
	plan: "查套餐",
	live: "查活",
	token: "刷新 AT",
	mail: "封号邮件扫描"
}, Oi = (e) => Object.prototype.hasOwnProperty.call(Ti, e), ki = (e) => e instanceof Error ? e.message : "请求失败，请稍后重试。";
function Ai(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function ji(e) {
	if (e == null) return [];
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	return e.map((e) => {
		if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
		return e;
	});
}
function Z(e) {
	let t = Number(e || 0);
	if (!Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function Mi(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return [...new Set(e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
		return Number(e);
	}))];
}
function Ni(e) {
	return Array.isArray(e) ? Object.freeze(e.map(Ni)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, Ni(t)]))) : e;
}
function Pi(e, t) {
	return Ni({
		accountIds: t.map(String),
		expectedEmails: { ...e.expectedEmails },
		querySnapshot: e.querySnapshot,
		archived: e.archived,
		rowHints: []
	});
}
function Fi(e) {
	let t = [...ji(e.skipped), ...ji(e.failed)].map((e) => String(e.reason || e.error || "").replace(/\s+/g, " ").trim()).filter(Boolean);
	return t.length ? `；${t.slice(0, 3).map((e) => e.length > 80 ? `${e.slice(0, 80)}…` : e).join("；")}${t.length > 3 ? `；另有 ${t.length - 3} 条原因` : ""}` : "";
}
function Ii(e, t) {
	let n = e.rowHints.find((e) => String(e.id) === String(t));
	return String(n?.email || e.expectedEmails[String(t)] || "").trim() || String(t);
}
function Li(e) {
	return Array.isArray(e) ? e.length : 0;
}
function Ri(e, t) {
	let n = Li(e.started) + Li(e.queued) + Li(e.reused), r = Z(e.started_count) + Z(e.queued_count) + Z(e.reused_count);
	return n > 0 || r > 0 || t && (e.accepted === !0 || e.started === !0);
}
function zi(e) {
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
function Bi(e, t) {
	let n = /* @__PURE__ */ new Set(), r = xi(e, t.openReceiptTask ?? t.openAccountTaskLog), i = !0, a = !1, o = 0, s = (e, t) => Ti[e]?.single ? JSON.stringify([e, ...t.map(String)]) : e, c = (e) => !a && i && e === o && t.isOwnerActive(), l = wi(e, t, c, d);
	function u() {
		++o, l.stopWaiting();
	}
	async function d(t, n = () => !0) {
		try {
			n() && await t();
		} catch (t) {
			n() && e.notify(`请求已处理，但页面更新失败: ${ki(t)}`);
		}
	}
	async function f(u, f, p = null) {
		if (!Oi(u)) throw Error(`未支持的账号动作：${u}`);
		if (a || !i || e.canInvoke?.(u, p) === !1) return;
		let m = Ti[u], h, g, _ = o, v = () => c(_);
		try {
			let i = Mi(f);
			if (!i.length) {
				e.notify("请先选择账号");
				return;
			}
			if (m.single && i.length !== 1) throw Error("此操作只能选择一个账号");
			let a = i.length === 1 ? Ii(f, i[0]) : "";
			if (h = s(u, i), n.has(h)) {
				h = void 0;
				return;
			}
			n.add(h);
			let o = Pi(f, i), c = (t) => {
				g = e.beginBusy?.(u, p, t) || void 0;
			}, y = async (t, n, r) => {
				let i = {}, a = { method: "POST" };
				r && (i[di] = r), n !== void 0 && (i["Content-Type"] = "application/json", a.body = JSON.stringify(n)), (r || n !== void 0) && (a.headers = i);
				let o = Ai(await e.request(t, a));
				if (r && o.ok !== !0) throw Error("服务端响应格式无效");
				return o;
			}, b = (e, t, n) => r.submit(Di[e], i.length, (e) => y(t, n, e));
			if (m.kind === "plan") {
				c("查询中…");
				let n;
				try {
					n = await b("plan", m.single ? "/api/accounts/check-plan" : "/api/accounts/check-plan-bulk", m.single ? { account_id: i[0] } : { account_ids: i });
				} catch (n) {
					e.notify(m.error + ki(n)), m.single && v() && t.pollStatuses(o).catch((t) => {
						v() && e.notify(`套餐状态读取失败: ${ki(t)}`);
					});
					return;
				}
				if (!n) return;
				let r = Z(n.failed_count);
				e.notify(m.single ? String(n.message || "套餐查询已加入后台队列") : `已入队 ${Z(n.started_count)} 个，查询中跳过 ${Z(n.busy_count)} 个${r ? `，入队失败 ${r} 个` : ""}${ji(n.skipped).length ? `，跳过 ${ji(n.skipped).length} 个` : ""}${Fi(n)}`), Ri(n, m.single) && d(() => Y({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: m.single,
					type: Ei[m.kind],
					target: a || void 0,
					result: n
				}), v), d(() => t.pollStatuses(o), v);
			} else if (m.kind === "live") {
				let n = t.operationWorkers(), r = m.single ? "确定查活这个账号吗？\n\n只在线验证现有 accessToken，不会发送邮箱验证码，也不会刷新 AT。" : `确定查活选中的 ${i.length} 个账号吗？\n\n只在线验证现有 accessToken，不会发送邮箱验证码，也不会刷新 AT。\n\n并发线程数：${n}`;
				if (!await e.confirm(r)) return;
				c("查活中…");
				let s = await b("live", "/api/accounts/check-live-bulk", {
					account_ids: i,
					driver: t.configuredLiveCheckDriver()
				});
				if (!s) return;
				let l = ji(s.skipped).length, u = Z(s.failed_count);
				e.notify(`查活已入队 ${Z(s.started_count)} 个，忙碌 ${Z(s.busy_count)} 个${u ? `，失败 ${u}` : ""}${l ? `，跳过 ${l}` : ""}（配置驱动：${t.configuredLiveCheckDriver() || "默认"}，实际驱动：${s.live_check_driver || "未知"}）${Fi(s)}`), Ri(s, m.single) && d(() => Y({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: m.single,
					type: Ei[m.kind],
					target: a || void 0,
					result: s
				}), v), d(() => t.refresh(o), v), d(() => t.refreshSummary(), v);
			} else if (m.kind === "token") {
				let n = t.operationWorkers(), r = t.fallbackConfig(), s = Array.isArray(r) && r.some((e) => e?.key === "ACCOUNT_AT_REFRESH_DRIVER");
				if (c(s ? "刷新 AT…" : "读取配置…"), !s) try {
					r = await t.readConfig();
				} catch {
					r = t.fallbackConfig();
				}
				let l = zi(r), f = i.length === 1 ? "这个账号" : `选中的 ${i.length} 个账号`;
				if (!await e.confirm(`确定刷新${f}的 AT 吗？\n\n${l.description}${l.debugDescription ? `\n\n${l.debugDescription}` : ""}${i.length > 1 ? `\n\n并发线程数：${n}` : ""}`)) return;
				t.updateBusyLabel?.(u, p, "刷新中…");
				let h = await b("token", "/api/accounts/refresh-token-bulk", { account_ids: i });
				if (!h) return;
				let g = ji(h.skipped).length, _ = Z(h.failed_count);
				e.notify(`刷新AT已入队 ${Z(h.started_count)} 个，忙碌 ${Z(h.busy_count)} 个${_ ? `，失败 ${_}` : ""}${g ? `，跳过 ${g}` : ""}${Fi(h)}`), Ri(h, m.single) && d(() => Y({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: m.single,
					type: Ei[m.kind],
					target: a || void 0,
					result: h
				}), v), d(() => t.refresh(o), v), d(() => t.refreshSummary(), v);
			} else if (m.kind === "mail") {
				c("扫描中…");
				let n = await b("mail", m.single ? `/api/accounts/${i[0]}/check-deactivation-mail` : "/api/accounts/check-deactivation-mail-bulk", m.single ? void 0 : { account_ids: i });
				if (!n) return;
				let r = Z(n.started_count);
				e.notify(m.single ? "封号邮件扫描已入队；不会刷新 AT" : `已入队 ${r} 个，跳过 ${Z(n.skipped_count)} 个；不会刷新 AT${Fi(n)}`), Ri(n, m.single) && d(() => Y({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: m.single,
					type: Ei[m.kind],
					target: a || void 0,
					result: n
				}), v);
				let s = new Set(r ? ji(n.started).map((e) => String(e.id ?? e.account_id)) : []), u = m.single ? i : i.filter((e) => s.has(String(e)));
				d(() => l.readResults(u, o, _), v);
			}
		} catch (t) {
			e.notify(m.error + ki(t));
		} finally {
			h && n.delete(h), g?.();
		}
	}
	return {
		isSupported: Oi,
		invoke: f,
		receipts: r.view,
		isPending: (e, t) => n.has(s(e, t.accountIds)),
		setVisible(e) {
			i = e, e || u();
		},
		dispose() {
			a = !0, u();
		}
	};
}
// src/features/accounts/setupActions.ts
var Vi = {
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
}, Hi = {
	addPasswordSelectedAccounts: "password",
	addTwofaSelectedAccounts: "twofa",
	changePasswordSelectedAccounts: "password_change",
	resetPasswordSelectedAccounts: "password_reset",
	changeTwofaSelectedAccounts: "twofa_change",
	completeSelectedAccounts: "complete"
}, Ui = /* @__PURE__ */ new Set([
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
]), Wi = (e, t) => Object.prototype.hasOwnProperty.call(e, t);
function Gi(e) {
	let t = e.indexOf(":");
	return t < 0 ? {
		name: e,
		value: ""
	} : {
		name: e.slice(0, t),
		value: e.slice(t + 1)
	};
}
function Ki(e) {
	let { name: t, value: n } = Gi(e);
	return t === "account-action" ? Wi(Vi, n) : t === "account-registration-task" ? /^[1-9]\d*$/.test(n) : !e.includes(":") && (Ui.has(t) || Wi(Hi, t));
}
function qi(e, t = !1) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let n = e;
	if (t && n.ok === !1) throw Error(typeof n.error == "string" ? n.error : "请求失败");
	return n;
}
function Q(e) {
	if (e == null) return [];
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	return e.map((e) => qi(e));
}
function $(e) {
	let t = Number(e || 0);
	if (!Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function Ji(e) {
	return Array.isArray(e) ? Object.freeze(e.map(Ji)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, Ji(t)]))) : e;
}
function Yi(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return Ji({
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
function Xi(e) {
	let t = Q(e.started), n = Q(e.reused), r = Q(e.skipped);
	return Ji({
		started: t,
		reused: n,
		skipped: r,
		started_count: $(e.started_count ?? t.length),
		reused_count: $(e.reused_count ?? n.length),
		skipped_count: $(e.skipped_count ?? r.length)
	});
}
function Zi(e) {
	return `注册重跑：已创建 ${e.started_count} 个，进行中 ${e.reused_count} 个，跳过 ${e.skipped_count} 个`;
}
var Qi = {
	registration: "registration",
	registration_resume: "registration_resume",
	codex: "codex_retry",
	twofa: "account_setup_retry",
	plan_check: "plan_check"
};
function $i(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : null;
}
function ea(e) {
	return ["skipped", "failed"].some((t) => Array.isArray(e[t]) && e[t].length > 0 || Number(e[`${t}_count`] || 0) > 0) ? Kn(e) : "";
}
function ta(e, t = [
	"started",
	"queued",
	"reused"
], n = !1) {
	let r = $i(e);
	return r ? Vn(e) ? !0 : t.some((e) => Array.isArray(r[e]) && r[e].length > 0) || t.some((e) => Number(r[`${e}_count`] || 0) > 0) || r.accepted === !0 && n : !1;
}
function na(e) {
	let t = $i(e);
	if (!t) return [];
	let n = [t.retry_action, ...["started", "reused"].flatMap((e) => Array.isArray(t[e]) ? t[e].map((e) => $i(e)?.retry_action) : [])];
	return [...new Set(n.filter((e) => typeof e == "string" && e in Qi).map((e) => Qi[e]))];
}
function ra(e, t, n) {
	let r = $i(e);
	if (!n) return r?.registration_resume ? "registration_resume" : t;
	let i = Array.isArray(r?.started) ? r.started : [], a = /* @__PURE__ */ new Set();
	return i.length ? (i.some((e) => $i(e)?.registration_resume) && a.add("registration_resume"), i.some((e) => !$i(e)?.registration_resume) && a.add(t)) : Number(r?.started_count || 0) > 0 && a.add(t), [...a].join(",");
}
var ia = (e) => e instanceof Error ? e.message : "请求失败，请稍后重试。", aa = (e) => e === "account-registration-retry" || e === "retryAccountRegistration", oa = (e) => e.startsWith("account-") || e.startsWith("codex-");
function sa(e, t) {
	let n = /* @__PURE__ */ new Set(), r = /* @__PURE__ */ new Set(), i = (e, t) => oa(Gi(e).name) ? JSON.stringify([e, ...t]) : e;
	async function a(e, n) {
		let r = e.length === 1 ? e[0] : void 0, i = r && n.rowHints.find((e) => String(e.id) === String(r.account_id)), a = Vn(r);
		await t.openTasks({
			filters: { target: r?.email || i?.email || (r ? n.expectedEmails[String(r.account_id)] || String(r.account_id ?? "") : "") || "" },
			taskId: a?.taskId,
			runId: a?.runId ?? null
		}), !a && r?.job_id && await t.openLog(q(r.job_id));
	}
	async function o(t) {
		try {
			await t();
		} catch (t) {
			e.notify(`请求已处理，但页面更新失败: ${ia(t)}`);
		}
	}
	function s(e, n) {
		n && ta(n.result, n.type === "sub2api_manual_upload" ? ["queued"] : void 0, n.single) && o(() => Y(t, n)), o(() => t.refresh(e));
	}
	async function c(c, l, u = null) {
		if (!Ki(c)) throw Error(`未支持的账号动作：${Gi(c).name}`);
		if (e.canInvoke?.(c, u) === !1) return;
		let { name: d, value: f } = Gi(c), p = d === "account-action" ? f : Wi(Hi, d) ? Hi[d] : void 0, m = p ? Vi[p] : void 0, h, g, _ = [], v = !1, y = m ? `${m.label}失败: ` : d.includes("setup") || d === "setupSelectedAccounts" ? "补齐账号配置失败: " : d === "codex-stop" ? "停止失败: " : d === "codex-reset-retrying" ? "重置失败: " : d === "codex-retry" ? "触发补跑失败: " : d === "stopSelectedCodex" ? "停止选中补跑失败: " : d === "retrySelectedCodex" ? "批量补跑失败: " : d === "uploadSelectedCodexSub2" ? "批量上传 sub2 失败: " : "注册重跑提交失败: ";
		try {
			let y = Yi(l), b = y.accountIds.map(Number), x = b[0];
			if (!b.length) {
				e.notify("请先选择账号");
				return;
			}
			if (oa(d) && b.length !== 1) throw Error("此操作只能选择一个账号");
			let S = y.rowHints.find((e) => String(e.id) === String(x)), C = y.expectedEmails[String(x)] || S?.email || "", w = S?.email || C || `账号 #${x}`;
			if (d === "account-registration-task") {
				await a([{
					account_id: x,
					email: C,
					job_id: q(f)
				}], y);
				return;
			}
			if (aa(d) && y.accountIds.some((e) => r.has(e))) {
				e.notify("所选账号的注册重跑正在提交，请稍后查看结果");
				return;
			}
			if (h = i(c, y.accountIds), n.has(h)) {
				h = void 0;
				return;
			}
			n.add(h), aa(d) && (_ = y.accountIds, _.forEach((e) => r.add(e)));
			let T;
			if (T = d === "account-setup" ? `补齐账号配置？\n\n${w}\n\n只执行账号密码、套餐查询和 Authenticator 2FA，不执行 Codex 授权。` : d === "setupSelectedAccounts" ? `确定补齐选中的 ${b.length} 个账号配置吗？\n\n只执行：账号密码、套餐查询、Authenticator 2FA。\n不会执行 Codex 授权。` : m ? oa(d) ? `${m.label}？\n\n${w}` : `确定${m.label}选中的 ${b.length} 个账号吗？` : d === "codex-stop" ? `确定停止该账号的 Codex 补跑吗？\n\n${C}\n\n会发送停止信号并将状态标记为“已停止”。` : d === "codex-reset-retrying" ? `确定重置该账号的 Codex「补跑中」状态吗？\n\n${C}\n\n重置后状态会变为“失败”，可再次点击“补跑 Codex”。` : d === "codex-retry" ? `重新跑 Codex 授权？\n\n${C}\n\n按实际验证要求使用邮箱 OTP（自动收）。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑会在后台进行，完成后状态自动更新。` : d === "stopSelectedCodex" ? `确定停止选中的 ${b.length} 个账号的 Codex 补跑吗？\n\n会向正在补跑的任务发送停止信号，并将状态标记为“已停止”；未在补跑的账号会自动跳过。` : d === "retrySelectedCodex" ? `批量补跑选中的 ${b.length} 个账号 Codex 授权？\n\n并发线程数：${t.operationWorkers()}\n\n按实际验证要求使用邮箱 OTP。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑中和已废号账号会自动跳过。` : d === "uploadSelectedCodexSub2" ? `确定上传选中的 ${b.length} 个账号的 Codex OAuth 凭证到 sub2api 吗？\n\n未完成 Codex OAuth 的账号会自动跳过。` : `确定为${b.length === 1 ? `账号 #${x}` : `选中的 ${b.length} 个账号`}${b.length === 1 && S?.registration_retry?.label || "重跑原注册任务"}吗？\n\n复用原注册记录，按当前进度重跑或补齐缺失步骤。正在执行、已完成或没有原任务的账号会显示对应结果。`, !await e.confirm(T)) return;
			g = e.beginBusy?.(c, u, aa(d) ? "提交中…" : d === "uploadSelectedCodexSub2" ? "提交上传…" : void 0) || void 0;
			let E = async (t, n) => {
				let r = qi(await e.request(t, {
					method: "POST",
					headers: { "Content-Type": "application/json" },
					body: JSON.stringify(n)
				}), !0);
				return v = !0, r;
			};
			if (d === "account-setup" || d === "setupSelectedAccounts") {
				let t = d === "account-setup", n = await E(t ? `/api/accounts/${x}/setup` : "/api/accounts/setup-bulk", t ? {} : { account_ids: b }), r = Q(n.skipped).length;
				e.notify(t ? String(n.message || "已开始补齐账号配置") : (r ? `已开始补齐 ${$(n.started_count)} 个，跳过 ${r} 个` : `已开始补齐 ${$(n.started_count)} 个账号配置`) + ea(n)), s(y, {
					single: t,
					target: t ? w : "",
					type: "account_setup_retry",
					result: n
				});
			} else if (p && m) {
				let t = d === "account-action", n = await E(t ? `/api/accounts/${x}/action` : "/api/accounts/action-bulk", t ? { action: p } : {
					account_ids: b,
					action: p
				}), r = Q(n.skipped).length;
				e.notify(t ? String(n.message || `${m.label}已入队`) : (r ? `已开始 ${$(n.started_count)} 个，跳过 ${r} 个` : String(n.message || `${m.label}已入队`)) + ea(n));
				let i = ra(n, m.type, !t);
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
				let t = d === "stopSelectedCodex", n = await E(`/api/codex/${t ? "stop" : "retry"}-bulk`, { account_ids: b }), r = Q(n.skipped).length;
				e.notify(t ? `已停止 ${$(n.stopped_count)} 个${r ? `，跳过 ${r} 个` : ""}` : (r ? `已开始 ${$(n.started_count)} 个，跳过 ${r} 个` : String(n.message || "已开始批量补跑")) + ea(n)), s(y, t ? void 0 : {
					single: !1,
					target: "",
					type: "codex_retry",
					result: n
				});
			} else if (d === "uploadSelectedCodexSub2") {
				let n = await E("/api/accounts/codex/upload-sub2-bulk", { account_ids: b }), r = $(n.skipped_count ?? Q(n.skipped).length) + $(n.failed_count ?? Q(n.failed).length), i = r ? Kn(n) : "";
				n.accepted ? (e.notify(`手动上传已入队 ${$(n.queued_count ?? Q(n.queued).length)} 个，未入队 ${r} 个，请在任务中心查看结果${i}`), s(y, {
					single: !1,
					type: "sub2api_manual_upload",
					result: n
				})) : (e.notify(`已上传 ${$(n.uploaded_count)} 个${r ? `，跳过/失败 ${r} 个${i}` : ""}`), await o(() => t.pollStatuses(y)));
			} else if (aa(d)) {
				let n = await E(b.length === 1 ? `/api/accounts/${x}/registration-retry` : "/api/accounts/registration-retry-bulk", b.length === 1 ? {} : { account_ids: b }), r = Xi(n), i = oa(d);
				if (e.notify(Zi(r) + (i ? "" : ea(n))), i && t.showRegistrationResult(r, y, (e) => a(e, y)), i) {
					if ((r.started[0] || r.reused[0]) && ta(r)) {
						let e = na(n)[0] || "registration";
						await o(() => Y(t, {
							single: !0,
							target: C,
							type: e,
							result: n
						}));
					}
				} else {
					let e = na(n);
					e.length && ta(r) ? await o(() => Y(t, {
						single: !1,
						type: e.join(","),
						result: n
					})) : ta(r) && await o(() => Y(t, {
						single: !1,
						type: "registration",
						result: n
					}));
				}
				await t.refresh(y);
			}
		} catch (t) {
			v && (y = aa(d) ? "注册重跑请求已处理，页面更新失败: " : "请求已处理，但页面更新失败: "), e.notify(y + ia(t));
		} finally {
			h && n.delete(h), _.forEach((e) => r.delete(e)), g?.();
		}
	}
	return {
		isSupported: Ki,
		invoke: c,
		isPending: (e, t) => aa(Gi(e).name) ? t.accountIds.some((e) => r.has(e)) : n.has(i(e, t.accountIds))
	};
}
// src/features/accounts/localMutations.ts
var ca = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败，请稍后重试。";
function la(e) {
	let t = e.indexOf(":");
	return {
		name: t < 0 ? e : e.slice(0, t),
		value: t < 0 ? void 0 : e.slice(t + 1)
	};
}
function ua(e) {
	let { name: t, value: n } = la(e);
	return ["account-archive", "account-email-invalid"].includes(t) ? n === "0" || n === "1" : t === "setAccountsEmailInvalid" ? n === void 0 || n === "0" || n === "1" : n === void 0 && [
		"account-delete",
		"account-restore",
		"archiveSelectedAccounts",
		"restoreSelectedAccounts",
		"deleteSelectedAccounts",
		"deleteDeactivatedAccounts"
	].includes(t);
}
function da(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function fa(e) {
	let t = Number(e);
	if (e == null || e === "" || typeof e == "boolean" || !Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function pa(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return [...new Set(e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
		return Number.isSafeInteger(Number(e)) ? Number(e) : e;
	}))];
}
function ma(e, t) {
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	let n = new Set(t.map(String));
	return [...new Set(e.map((e) => da(e).id).filter((e) => (typeof e == "number" && Number.isSafeInteger(e) || typeof e == "string") && n.has(String(e))).map(String))];
}
function ha(e) {
	let t = /* @__PURE__ */ new Set();
	function n(e, t) {
		return e.startsWith("account-") ? JSON.stringify([e, ...t.accountIds]) : e === "restoreSelectedAccounts" ? "archiveSelectedAccounts" : la(e).name;
	}
	async function r(t, n, r = !1) {
		if ([
			"/api/accounts/archive-bulk",
			"/api/accounts/delete-bulk",
			"/api/accounts/note-bulk",
			"/api/accounts/email-invalid-bulk"
		].includes(t)) {
			let r = await we(e.request, t, n, { onAccepted: (t) => e.notify(`批量命令已受理，正在执行（命令 ${t.command_id}）`) });
			return da(Te(r, "accounts", t.endsWith("/delete-bulk") ? "delete" : "update"));
		}
		let i = r ? new AbortController() : void 0, a = i ? setTimeout(() => i.abort(), 3e4) : void 0;
		try {
			return da(await e.request(t, {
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
		i && e.notify(`${r ? "操作已处理，" : ""}页面刷新失败: ${ca(i.reason)}`);
	}
	async function a(a, o, s = null) {
		if (!ua(a)) throw Error(`未支持的账号动作：${la(a).name}`);
		if (e.canInvoke?.(a, s) === !1) return;
		let { name: c, value: l } = la(a), u = c === "deleteDeactivatedAccounts", d = c === "account-email-invalid" || c === "setAccountsEmailInvalid", f, p, m = !1, h = !1, g = !1, _ = u ? "删除请求失败，请刷新核实：" : d ? "更新邮箱失效标记失败: " : c === "account-restore" ? "恢复账号失败: " : c === "deleteSelectedAccounts" ? "批量删除失败: " : "删除失败: ";
		try {
			let i = u ? [] : pa(o), v = o.archived;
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
				}), d = fa(u.updated_count), f = Array.isArray(u.skipped) ? u.skipped.length : 0;
				if (h = !0, Array.isArray(u.items)) {
					let t = ma(u.updated, i);
					t.length && e.removeAcknowledgedSelection(t, o);
				}
				e.notify(`${n ? "已标记邮箱失效" : "已清除本地邮箱失效标记"} ${d} 个${f ? `，跳过 ${f} 个（邮箱可能已变更）` : ""}`);
			} else if (u) {
				if (![
					"0",
					"only",
					"all"
				].includes(v)) throw Error("归档范围无效");
				let { plus_scope: t, team_scope: n } = o.querySnapshot, i = ae(v, t, n);
				if (!await e.confirm(`确定删除「${le(v, t, n)}」范围内全部已废账号？\n\n不限当前页，不受勾选、搜索或其他筛选影响。仅删除本地账号记录，保留邮箱池和操作历史。此操作不可撤销。`)) return;
				p = e.beginBusy?.(a, s) || void 0, m = !0, g = !0;
				let c = fa((await r("/api/accounts/delete-deactivated", i, !0)).deleted_count);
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
					S = ma(b[n ? "updated" : "deleted"], i);
					let e = fa(b[n ? "updated_count" : "deleted_count"]), t = Array.isArray(b.skipped) ? b.skipped.length : 0;
					C = `已${d} ${e} 个${t ? `，跳过 ${t} 个` : ""}`;
				} else {
					if (b[n ? "updated" : "deleted"] !== !0 || (n || b.id !== void 0) && String(b.id) !== String(y)) throw Error("服务端未确认账号操作结果");
					S = [String(y)], C = n ? u ? "账号已归档" : "账号已恢复" : "账号已删除";
				}
				h = !0, g = !0, S.length && e.removeAcknowledgedSelection(S, o), e.notify(C);
			}
		} catch (t) {
			e.notify(t instanceof Ee ? t.message : `${h ? "操作已处理，页面更新失败: " : _}${ca(t)}`);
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
		isSupported: ua,
		invoke: a,
		isPending: (e, r) => t.has(n(e, r))
	};
}
// src/features/accounts/actions.ts
var ga = {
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
}, _a = {
	copy_line: "账号整行已复制",
	chatgpt_session: "ChatGPT session 已复制",
	account_password: "账号密码已复制",
	totp_secret: "TOTP 密钥已复制",
	access_token: "Token 已复制",
	manual_import_line: "手动导入资料已复制"
}, va = {
	downloadSelectedAccountTxt: "生成 TXT 失败: ",
	downloadSelectedAccountSessions: "下载 Session 失败: ",
	downloadSelectedCpa: "下载 CPA 失败: "
}, ya = (e, t) => Object.prototype.hasOwnProperty.call(e, t);
function ba(e) {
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
function xa(e) {
	let { name: t, value: n, hasValue: r } = ba(e);
	return t === "account-copy-secret" ? r && ya(_a, n) : !r && (t === "account-totp-copy" || ya(ga, t) || ya(va, t));
}
function Sa(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function Ca(e) {
	if (!e) return "";
	if (typeof e != "string") throw Error("服务端响应格式无效");
	return e;
}
function wa(e) {
	let t = Number(e || 0);
	if (!Number.isFinite(t) || !Number.isInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function Ta(e) {
	if (e.download_url == null || e.download_url === "") throw Error("服务端未返回下载地址");
	if (typeof e.download_url != "string" || e.filename != null && typeof e.filename != "string") throw Error("服务端响应格式无效");
	if (!e.download_url.trim()) throw Error("服务端未返回下载地址");
	return {
		url: e.download_url,
		filename: e.filename || ""
	};
}
function Ea(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	let t = e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
		return Number(e);
	});
	return Object.freeze([...new Set(t)]);
}
function Da(e) {
	return e instanceof Error ? e.message : "请求失败，请稍后重试。";
}
function Oa(e) {
	let t = e.queued ? Bi(e, e.queued) : void 0, n = e.setup ? sa(e, e.setup) : void 0, r = e.local ? ha({
		...e.local,
		request: e.request,
		notify: e.notify,
		confirm: e.confirm,
		canInvoke: e.canInvoke,
		beginBusy: e.beginBusy
	}) : void 0, i = /* @__PURE__ */ new Set(), a = (e, t) => e.startsWith("account-") ? JSON.stringify([e, ...t.map(String)]) : e, o = async (t, n) => Sa(await e.request(t, {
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
		return n.values.map((e) => Ca(Sa(e).value)).filter(Boolean);
	}
	async function c(c, l, u = null) {
		if (t?.isSupported(c)) return t.invoke(c, l, u);
		if (n?.isSupported(c)) return n.invoke(c, l, u);
		if (r?.isSupported(c)) return r.invoke(c, l, u);
		if (!xa(c)) throw Error(`未支持的账号动作：${ba(c).name}`);
		if (e.canInvoke?.(c, u) === !1) return;
		let { name: d, value: f } = ba(c), p = ya(ga, d) ? ga[d] : void 0, m = p?.error ?? va[d] ?? (d === "account-totp-copy" ? "复制验证码失败: " : "复制失败: "), h, g, _ = !1, v = () => {
			h && i.delete(h);
			let e = g;
			g = void 0, e?.();
		};
		try {
			let t = Ea(l);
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
				let n = Ca(Sa(await e.request(`/api/accounts/${t[0]}/secret?field=${encodeURIComponent(f)}`)).value);
				if (!n) {
					e.notify("可复制内容为空");
					return;
				}
				let r = await e.clipboard(n, !1);
				e.notify(r ? _a[f] : "复制失败");
			} else if (d === "account-totp-copy") {
				let n = Sa(await e.request(`/api/accounts/${t[0]}/totp-code`)), r = Ca(n.code);
				if (!r) throw Error("验证码为空");
				let i = wa(n.remaining_seconds), a = await e.clipboard(r, !1);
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
				}), { url: r, filename: i } = Ta(n), a = wa(n.added_count), s = wa(n.skipped_count);
				await e.downloadUrl(r, i), e.notify(a === 0 ? `没有可下载的 Session，已生成结果清单，跳过 ${s} 个；开始下载，分类原因见 ZIP 内 manifest.json；Session 缺失或无效的账号请先刷新 AT，读取失败的账号请重试` : `已打包 ${a} 个账号 Session，跳过 ${s} 个；开始下载，结果见 ZIP 内 manifest.json`);
			} else if (d === "downloadSelectedCpa") {
				let n = await o("/api/accounts/download-cpa-bulk", {
					account_ids: t,
					prepare: !0
				}), { url: r, filename: i } = Ta(n), a = wa(n.error_count);
				await e.downloadUrl(r, i), e.notify(`已生成 ZIP，开始下载${a ? `（${a} 个失败见 manifest）` : ""}`), e.schedule(() => {
					Promise.resolve().then(() => e.reloadCodex()).catch((t) => e.notify(`下载已开始，但 Codex 列表刷新失败: ${Da(t)}`));
				}, 1200);
			}
		} catch (t) {
			e.notify(m + Da(t));
		} finally {
			_ ? e.schedule(v, 1200) : v();
		}
	}
	return {
		isSupported: (e) => xa(e) || t?.isSupported(e) === !0 || n?.isSupported(e) === !0 || r?.isSupported(e) === !0,
		invoke: c,
		isPending: (e, o) => i.has(a(e, o.accountIds)) || t?.isPending(e, o) === !0 || n?.isPending(e, o) === !0 || r?.isPending(e, o) === !0,
		receipts: t?.receipts,
		setVisible: (e) => t?.setVisible(e),
		dispose: () => t?.dispose()
	};
}
// src/features/accounts/browserDownloads.ts
function ka(e) {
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
function Aa(e, t) {
	let n = se(t.query), r = ka({
		document,
		origin: window.location.origin,
		urls: URL,
		schedule: (e, t) => setTimeout(e, t)
	}), i = Oa({
		...t.actionDependencies,
		request: K,
		...r,
		now: () => /* @__PURE__ */ new Date(),
		schedule: (e, t) => setTimeout(e, t)
	});
	return j(ai, {
		adapter: n,
		api: pi(n),
		presentation: ct(t.presentation),
		callbacks: t.callbacks,
		detailApi: mi(),
		detailPresentation: t.detailPresentation,
		syncModalScrollLock: t.syncModalScrollLock,
		actions: i,
		emailChangeDependencies: {
			...t.emailChangeDependencies,
			request: K
		},
		c2aDependencies: {
			...t.c2aDependencies,
			request: K
		},
		initialCapabilities: t.capabilities
	}).provide(vt, t.actionDependencies.clipboard).mount(e);
}
export { Aa as mountAccounts };
