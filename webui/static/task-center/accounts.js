import { $ as e, A as t, C as n, D as r, F as i, G as a, H as o, K as s, L as c, M as l, N as u, P as d, Q as f, R as p, S as m, X as h, Z as g, _, a as v, c as y, d as b, dt as x, et as S, f as C, ft as w, g as T, h as E, j as D, k as O, l as k, lt as A, m as j, n as M, nt as N, o as P, s as F, st as I, t as L, tt as R, v as z, x as B } from "./_plugin-vue_export-helper-CXUAgC44.js";
import { r as V } from "./teams-BNl7iKm1.js";
import { n as H, r as U, t as W } from "./ListFilterSummary-B426B2H-.js";
import { t as G } from "./ListPagination-B7lawqfH.js";
import { a as K, c as q, i as J, l as Y, n as ee, o as te, r as X, s as ne, t as re } from "./queryAdapter-CmYvpGYq.js";
import { i as ie, n as ae, r as oe, t as se } from "./PopoverTrigger-BlXmshuY.js";
import { n as ce, t as le } from "./ColumnResizer-BunlyHKJ.js";
import { t as ue } from "./TableState-BUxNA1sS.js";
import { t as de } from "./errorLabels-BxyuvYOF.js";
import { n as fe, r as Z, t as pe } from "./client-B5R_MNgP.js";
import { a as me, n as he } from "./taskIds-BlchWwUp.js";
import { t as ge } from "./useNativeDialog-CdQpH_-z.js";
import { a as _e, i as ve, t as ye } from "./bulkMutations-3wwPI3-H.js";
// src/features/accounts/accountToolbar.ts
var be = Object.freeze([
	"状态检测",
	"修复与补全",
	"密码与安全",
	"同步与流转",
	"复制与导出",
	"标记与高危"
]), xe = Object.freeze(["巡检与建批", "全局清理"]), Se = Object.freeze([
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
		id: "btnExtractSelectedLinksV2",
		label: "提链",
		section: "修复与补全",
		scope: "batch",
		action: "extractSelectedLinks",
		className: "jobs-tb-btn",
		title: "仅给已确认 Plus 免费试用资格的 free 账号批量提链，折扣优惠会跳过",
		selection: !0,
		feature: "extract_link"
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
		id: "btnCopySelectedExtractLinksV2",
		label: "复制提链",
		section: "复制与导出",
		scope: "batch",
		action: "copySelectedAccountExtractLinks",
		className: "jobs-tb-btn",
		title: "复制选中账号已成功生成的提炼地址，每个地址一行",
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
		id: "btnAccountInspection",
		label: "启动巡检",
		section: "巡检与建批",
		scope: "global",
		action: "openAccountInspectionStart",
		className: "jobs-tb-btn",
		title: "按当前账号范围启动批量巡检任务",
		selection: !1
	}),
	Object.freeze({
		id: "btnAccountInspectionHistory",
		label: "巡检历史",
		section: "巡检与建批",
		scope: "global",
		action: "openAccountInspectionHistory",
		className: "jobs-tb-btn",
		title: "打开账号巡检历史，查看当前账号范围的巡检记录",
		selection: !1
	}),
	Object.freeze({
		id: "btnBulkFromAccountFilters",
		label: "筛选建批",
		section: "巡检与建批",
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
]), Ce = {
	id: "btnRestoreSelectedAccountsV2",
	label: "解除选中归档",
	section: "标记与高危",
	scope: "batch",
	action: "restoreSelectedAccounts",
	className: "jobs-tb-btn",
	title: "解除选中账号的归档标记",
	selection: !0
}, we = Se.flatMap((e) => e.action === "archiveSelectedAccounts" ? [e, Ce] : [e]);
function Te(e = !1) {
	return e ? we : Se;
}
// src/features/accounts/useAccountQuickActions.ts
var Ee = Object.freeze([
	"btnCopySelectedTokensV2",
	"btnRefreshSelectedTokenV2",
	"btnCopySelectedLinesV2",
	"btnRetrySelectedCodexV2",
	"btnArchiveSelectedAccountsV2"
]), De = {
	class: "accounts-command-deck",
	id: "accountsCommandDeck"
}, Oe = {
	class: "list-selection-hint",
	id: "accountsSelectedHintV2"
}, ke = { class: "toolbar-overflow-menu" }, Ae = { class: "toolbar-overflow-section-title" }, je = ["id", "onClick"], Me = {
	class: "acc-v2-btn-group account-quick-actions",
	id: "accountsQuickActionsV2",
	role: "group",
	"aria-label": "常用账号操作",
	title: "固定显示五项常用账号操作"
}, Ne = ["data-account-shortcut", "onClick"], Pe = { class: "toolbar-overflow-menu toolbar-overflow-menu--tools" }, Fe = { class: "toolbar-overflow-section-title" }, Ie = ["id", "onClick"], Le = /* @__PURE__ */ n({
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
		let n = e, r = S(), a = S(), o = S(), s = S(), u = S(), d = j(() => be.map((e) => ({
			title: e,
			items: Te(n.state.mixedArchive).filter((t) => t.scope === "batch" && t.section === e)
		}))), f = j(() => xe.map((e) => ({
			title: e,
			items: Se.filter((t) => t.scope === "global" && t.section === e)
		}))), p = new Map(Se.map((e) => [e.id, e])), m = N(/* @__PURE__ */ new Set()), h = Ee.map((e) => p.get(e)), g = (e) => e.feature ? n.capabilities[e.feature] : void 0, v = (e) => g(e)?.enabled === !1, x = (e) => e.selection && n.state.selectedCount === 0 || m.value.has(e.action) || !!n.state.pending?.[e.action], C = (e) => n.state.labels?.[e.action] || (e.id === "btnArchiveSelectedAccountsV2" && n.state.archived ? "恢复选中" : e.label), T = (e) => e.id === "btnArchiveSelectedAccountsV2" && n.state.archived ? "解除选中账号的归档标记" : e.title;
		function k(e) {
			let t = g(e), n = t?.enabled === !1;
			return {
				class: [e.className, { "feature-unavailable": n }],
				disabled: x(e),
				title: n ? `不可用：${t.reason || "缺少必要配置"}` : T(e),
				"data-feature": t ? e.feature : void 0,
				"data-feature-base-title": t ? T(e) : void 0,
				"aria-disabled": t ? n : void 0
			};
		}
		function M(e, t) {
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
		function L(e) {
			let t = e.target;
			a.value?.open && !a.value.contains(t) && (a.value.open = !1), s.value?.open && !s.value.contains(t) && (s.value.open = !1);
		}
		let R = () => P();
		async function B(e, t) {
			let r = t.currentTarget;
			if (!(x(e) || v(e) || r.disabled || r.getAttribute("aria-disabled") === "true")) {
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
			e?.addEventListener("resize", R), e?.addEventListener("scroll", R, { passive: !0 }), V?.addEventListener("click", L);
		}), D(() => {
			let e = V?.defaultView;
			e?.removeEventListener("resize", R), e?.removeEventListener("scroll", R), V?.removeEventListener("click", L);
		}), t({ refreshQuickActions: () => {} }), (t, n) => (i(), z("div", De, [E("div", {
			ref_key: "toolbar",
			ref: r,
			class: A(["jobs-toolbar-v2 list-action-toolbar", { "has-selection": e.state.selectedCount > 0 }]),
			id: "accountsToolbarV2"
		}, [
			E("span", Oe, w(e.state.selectedCount ? `已选 ${e.state.selectedCount} 个` : "选择账号后批量操作"), 1),
			e.state.selectedCount > 0 && e.onClearSelection ? (i(), z("button", {
				key: 0,
				type: "button",
				class: "ac-link ac-clear-selection",
				onClick: n[0] ||= (...t) => e.onClearSelection && e.onClearSelection(...t)
			}, "清空")) : _("", !0),
			E("details", {
				ref_key: "more",
				ref: a,
				class: "toolbar-overflow",
				id: "accountsMoreActionsV2",
				onToggle: n[1] ||= (e) => F("more"),
				onKeydown: n[2] ||= y((e) => M("more", e), ["esc"])
			}, [E("summary", {
				ref_key: "summary",
				ref: o
			}, "批量操作", 512), E("div", ke, [(i(!0), z(b, null, c(d.value, (e) => (i(), z("div", {
				key: e.title,
				class: A(["toolbar-overflow-section toolbar-overflow-section--wide", { "toolbar-overflow-section--danger": e.title === "标记与高危" }])
			}, [E("span", Ae, w(e.title), 1), (i(!0), z(b, null, c(e.items, (e) => (i(), z("button", O({
				key: e.id,
				id: e.id,
				type: "button"
			}, { ref_for: !0 }, k(e), { onClick: (t) => B(e, t) }), w(C(e)), 17, je))), 128))], 2))), 128))])], 544),
			E("div", Me, [(i(!0), z(b, null, c(I(h), (e) => (i(), z("button", O({
				key: e.id,
				"data-account-shortcut": e.id,
				type: "button"
			}, { ref_for: !0 }, k(e), { onClick: (t) => B(e, t) }), w(C(e)), 17, Ne))), 128))]),
			E("details", {
				ref_key: "tools",
				ref: s,
				class: "toolbar-overflow toolbar-overflow--tools",
				id: "accountsGlobalToolsV2",
				onToggle: n[3] ||= (e) => F("tools"),
				onKeydown: n[4] ||= y((e) => M("tools", e), ["esc"])
			}, [E("summary", {
				ref_key: "toolsSummary",
				ref: u
			}, "更多工具", 512), E("div", Pe, [(i(!0), z(b, null, c(f.value, (e) => (i(), z("div", {
				key: e.title,
				class: A(["toolbar-overflow-section", { "toolbar-overflow-section--danger": e.title === "全局清理" }])
			}, [E("span", Fe, w(e.title), 1), (i(!0), z(b, null, c(e.items, (e) => (i(), z("button", O({
				key: e.id,
				id: e.id,
				type: "button"
			}, { ref_for: !0 }, k(e), { onClick: (t) => B(e, t) }), w(C(e)), 17, Ie))), 128))], 2))), 128))])], 544)
		], 2)]));
	}
}), Re = { class: "ac-filter-fields" }, ze = {
	key: 0,
	class: "ac-filter-field"
}, Be = ["value"], Ve = ["aria-label"], He = { class: "list-filter-options" }, Ue = { class: "ac-sr-only" }, We = {
	key: 0,
	class: "list-filter-option"
}, Ge = ["checked"], Ke = {
	key: 0,
	class: "ac-filter-group-title"
}, qe = [
	"value",
	"checked",
	"onChange"
], Je = { key: 0 }, Ye = {
	key: 1,
	class: "ac-filter-empty"
}, Xe = [
	"type",
	"inputmode",
	"value",
	"placeholder",
	"onInput"
], Ze = { class: "list-filter-actions" }, Qe = ["disabled"], $e = /* @__PURE__ */ n({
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
		let n = e, r = t, l = S("id"), u = S(""), d = j(() => n.column || J.find((e) => e.key === l.value) || J[0]);
		o(() => d.value.key, () => {
			u.value = "";
		});
		let f = j(() => n.column ? K(n.query, n.column) : J.some((e) => K(n.query, e))), p = j(() => ne(n.query, n.label, n.facets).find((e) => e.key === d.value.key)?.label || ""), m = j(() => te(n.query, n.facets, d.value, n.label)), h = j(() => m.value.reduce((e, t) => e + t.options.length, 0)), g = j(() => {
			let e = u.value.trim().toLowerCase();
			return e ? m.value.map((t) => ({
				...t,
				options: t.options.filter((t) => `${t.label || ""} ${t.value}`.toLowerCase().includes(e))
			})).filter((e) => e.options.length > 0) : m.value;
		}), x = j(() => q(n.query, d.value.key)), C = j(() => d.value.kind === "date-range" ? ["date_from", "date_to"] : [d.value.key]);
		function D(e, t) {
			let n = new Set(x.value);
			t ? n.add(e) : n.delete(e), r("change", d.value.key, [...n]);
		}
		function O() {
			r("clear", d.value.key), r("update:open", !1);
		}
		return (t, n) => (i(), T(U, {
			label: e.column?.label || "账号",
			"trigger-label": e.column ? void 0 : "筛选",
			active: f.value,
			summary: p.value,
			open: e.open,
			"onUpdate:open": n[5] ||= (e) => r("update:open", e)
		}, {
			default: a(() => [E("div", Re, [
				e.column ? _("", !0) : (i(), z("label", ze, [n[6] ||= B("筛选列", -1), s(E("select", {
					"onUpdate:modelValue": n[0] ||= (e) => l.value = e,
					"aria-label": "选择账号筛选列"
				}, [(i(!0), z(b, null, c(I(J), (e) => (i(), z("option", {
					key: e.key,
					value: e.key
				}, w(e.label), 9, Be))), 128))], 512), [[v, l.value]])])),
				d.value.kind === "enum" ? (i(), z(b, { key: 1 }, [h.value > 8 ? s((i(), z("input", {
					key: 0,
					"onUpdate:modelValue": n[1] ||= (e) => u.value = e,
					type: "search",
					class: "list-filter-search",
					"aria-label": `搜索${d.value.label}选项`,
					placeholder: "筛选选项...",
					autocomplete: "off"
				}, null, 8, Ve)), [[P, u.value]]) : _("", !0), E("fieldset", He, [
					E("legend", Ue, w(d.value.label) + "，可多选", 1),
					u.value.trim() ? _("", !0) : (i(), z("label", We, [E("input", {
						type: "checkbox",
						checked: !x.value.length,
						onChange: n[2] ||= (e) => r("change", d.value.key, [])
					}, null, 40, Ge), n[7] ||= E("span", null, "全部", -1)])),
					(i(!0), z(b, null, c(g.value, (e) => (i(), z("div", {
						key: e.key,
						class: "ac-filter-group"
					}, [e.label ? (i(), z("p", Ke, w(e.label), 1)) : _("", !0), (i(!0), z(b, null, c(e.options, (e) => (i(), z("label", {
						class: "list-filter-option",
						key: e.value
					}, [
						E("input", {
							type: "checkbox",
							value: e.value,
							checked: x.value.includes(e.value),
							onChange: (t) => D(e.value, t.target.checked)
						}, null, 40, qe),
						E("span", null, w(e.label), 1),
						e.count !== null && e.count !== void 0 ? (i(), z("small", Je, w(e.count), 1)) : _("", !0)
					]))), 128))]))), 128)),
					g.value.length ? _("", !0) : (i(), z("p", Ye, "没有匹配的选项"))
				])], 64)) : (i(!0), z(b, { key: 2 }, c(C.value, (t, a) => (i(), z("label", {
					key: t,
					class: "ac-filter-field"
				}, [B(w(d.value.kind === "date-range" ? a ? "截止日期" : "开始日期" : d.value.label), 1), E("input", {
					type: d.value.kind === "date-range" ? "date" : "text",
					inputmode: d.value.key === "id" ? "numeric" : void 0,
					value: I(Y)(e.query, t),
					placeholder: d.value.placeholder,
					autocomplete: "off",
					onInput: (e) => r("change", t, e.target.value),
					onKeydown: n[3] ||= y(k((e) => r("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, Xe)]))), 128)),
				E("div", Ze, [E("button", {
					type: "button",
					disabled: !f.value,
					onClick: O
				}, "清除此列", 8, Qe), E("button", {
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
}), et = ["disabled"], tt = Symbol("copyAccountEmail"), nt = /*#__PURE__*/ L(/* @__PURE__ */ n({
	__name: "AccountEmailCopyButton",
	props: {
		email: {},
		disabled: { type: Boolean }
	},
	setup(e) {
		let t = r(tt, void 0);
		return (n, r) => e.email?.trim() ? (i(), z("button", {
			key: 0,
			type: "button",
			class: "account-email-copy",
			disabled: e.disabled || !I(t),
			"aria-label": "复制邮箱",
			title: "复制邮箱",
			onClick: r[0] ||= k((n) => I(t)?.(e.email.trim()), ["stop"])
		}, [...r[1] ||= [E("svg", {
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
		}, [E("rect", {
			x: "8",
			y: "8",
			width: "12",
			height: "13",
			rx: "2"
		}), E("path", { d: "M15 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3" })], -1)]], 8, et)) : _("", !0);
	}
}), [["__scopeId", "data-v-7218830a"]]), rt = [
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
], it = [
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
], at = it.map((e) => e / it.reduce((e, t) => e + t, 0) * 1500);
function ot(e) {
	let t = (e, t = "") => `<div class="account-cell-lines"><div class="account-cell-line">${e}</div>${t ? `<div class="account-cell-line account-cell-line--sub">${t}</div>` : ""}</div>`, n = (e) => Array.from(e).length <= 10 ? e : de();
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
		n.innerHTML = e.extractLink(t);
		for (let e of n.content.querySelectorAll(".pill")) {
			let n = e.textContent || "";
			Array.from(n).length > 10 && (e.title = [e.title, n].filter(Boolean).join("；"), e.textContent = t.extract_link_status === "running" ? "提链中" : Array.from(n).slice(0, 9).join("") + "…");
		}
		return n.innerHTML;
	}
	function a(t) {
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
		cell(a, o) {
			if (a === "plan") return t(e.plan(o), i(o));
			if (a === "account_status") return e.healthDisplay && e.statusLines ? e.statusLines(e.healthDisplay(o), "acc-v2-account-status") : r(o);
			if (a === "codex") {
				if (e.codexDisplay && e.statusLines) return e.statusLines(e.codexDisplay(o), "acc-v2-codex");
				let r = String(o.codex_error || ([
					"queued",
					"running",
					"cancelling"
				].includes(String(o.codex_execution_status)) ? "授权处理中" : ""));
				return t(e.codex(o), r ? `<span title="${e.escape(r)}">${e.escape(n(r))}</span>` : "");
			}
			if (a === "risk") {
				let t = document.createElement("template");
				return t.innerHTML = e.cells.risk(o), t.content.querySelectorAll("[data-deactivation-mail-check]").forEach((e) => {
					e.dataset.accountDeactivationMail = e.dataset.deactivationMailCheck;
				}), t.innerHTML;
			}
			return e.cells[a](o);
		},
		menu: a,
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
var st = [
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
	"extract-link",
	"qr-url",
	"codex-stop",
	"codex-reset-retrying",
	"codex-retry",
	"copy-id"
];
function ct(e) {
	if (!(e instanceof Element)) return;
	let t = e.closest("button,[data-copy-id]");
	if (!t || t.hasAttribute("disabled") || t.getAttribute("aria-disabled") === "true" || t.classList.contains("feature-unavailable")) return;
	let n = st.find((e) => t.hasAttribute(`data-${e}`));
	if (!n) return;
	let r = [
		"account-registration-task",
		"account-copy-secret",
		"account-action",
		"qr-url",
		"copy-id"
	].includes(n), i = n === "account-email-invalid" ? t.dataset.invalid : n === "account-archive" ? t.dataset.archived : r ? t.getAttribute(`data-${n}`) : void 0;
	return {
		action: i == null ? n : `${n}:${i}`,
		trigger: t
	};
}
// src/features/accounts/AccountsTable.vue?vue&type=script&setup=true&lang.ts
var lt = ["aria-busy"], ut = ["data-stale"], dt = [
	"checked",
	"indeterminate",
	"disabled"
], ft = { id: "accountsBodyV2" }, pt = ["data-account-row", "onClick"], mt = { class: "col-check" }, ht = [
	"data-account-id",
	"aria-label",
	"checked",
	"disabled",
	"onChange"
], gt = { class: "col-id" }, _t = { class: "col-email" }, vt = { class: "account-email-line" }, yt = ["disabled", "data-account-detail-id"], bt = { class: "acc-v2-email" }, xt = {
	key: 0,
	class: "pill status-used",
	title: "该账号已归档"
}, St = { class: "acc-v2-sub account-cell-line account-cell-line--sub account-email-meta" }, Ct = {
	key: 0,
	class: "account-email-name"
}, wt = ["innerHTML"], Tt = {
	key: 1,
	class: "acc-team-membership-badges"
}, Et = {
	key: 0,
	class: "acc-team-pill acc-team-pill--conflict",
	title: "该账号在本地同时关联了多个 Team 工作区"
}, Dt = ["title"], Ot = { class: "acc-mobile-meta" }, kt = { class: "col-source" }, At = { class: "col-registration-driver" }, jt = ["data-label"], Mt = ["innerHTML"], Nt = { class: "col-actions" }, Pt = { class: "account-cell-lines acc-v2-actions" }, Ft = ["disabled", "data-account-detail-id"], It = ["disabled"], Lt = ["onClick", "innerHTML"], Rt = /* @__PURE__ */ n({
	__name: "AccountsTable",
	props: {
		items: {},
		selected: {},
		query: {},
		facets: {},
		presentation: {},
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
		let r = e, s = n, { widths: u, total: f, resize: p, resizeWithKeyboard: h, resetColumns: g } = ce({
			defaults: at,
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
		}), v = S(), y = S(null);
		function C(e) {
			if (!r.stale) return e;
			let t = document.createElement("template");
			return t.innerHTML = e, t.content.querySelectorAll("button,input,select,textarea").forEach((e) => e.setAttribute("disabled", "")), t.content.querySelectorAll("a,[role=\"button\"],[data-copy-id]").forEach((e) => {
				e.setAttribute("aria-disabled", "true"), e.setAttribute("tabindex", "-1");
			}), t.innerHTML;
		}
		let O = j(() => (r.stale && r.loading ? [] : r.items).map((e) => ({
			row: e,
			id: String(e.id),
			cells: Object.fromEntries(rt.filter((e) => e.cell).map((t) => [t.cell, C(r.presentation.cell(t.cell, e))])),
			menu: r.presentation.menu(e),
			mobile: r.presentation.mobileSummary(e),
			tone: r.presentation.rowTone(e)
		}))), M = {
			owner: "所有者",
			admin: "管理员",
			member: "成员"
		}, N = {
			unconfirmed: "待确认",
			left: "已退出"
		};
		function P(e) {
			let t = e.display_name || e.name || e.workspace_id || `#${e.team_id}`, n = [M[String(e.role || "").toLowerCase()] || "", N[String(e.membership_state || "").toLowerCase()] || ""].filter(Boolean).join("·");
			return n ? `${t} · ${n}` : t;
		}
		function F(e) {
			return `${e.display_name || e.name || e.workspace_id || `#${e.team_id}`} · 角色：${M[String(e.role || "").toLowerCase()] || e.role || "待核验"} · 状态：${{
				joined: "已加入",
				unconfirmed: "待确认",
				left: "已退出"
			}[String(e.membership_state || "").toLowerCase()] || e.membership_state || "未知"} · Team #${e.team_id}`;
		}
		let L = (e) => J.find((t) => t.key === e);
		function R(e, t) {
			if (r.stale || !r.visible) {
				e.preventDefault(), e.stopPropagation();
				return;
			}
			let n = e.target instanceof Element ? e.target : null, i = n?.closest("[data-account-detail-id]");
			if (i) {
				e.preventDefault(), e.stopPropagation(), s("detail", String(t.id), i);
				return;
			}
			let a = ct(e.target);
			a ? (e.preventDefault(), e.stopPropagation(), y.value = null, s("action", a.action, String(t.id), a.trigger)) : window.matchMedia("(max-width:860px)").matches && !n?.closest("button,a,input,label,[role=\"dialog\"]") && s("detail", String(t.id), null);
		}
		function V() {
			y.value = null;
		}
		function U(e) {
			e.target instanceof Element && e.target.closest(".ac-row-menu") || V();
		}
		return o(() => r.visible, (e) => {
			e || V();
		}), o(() => r.stale, (e) => {
			e && V();
		}), o(() => r.items, (e) => {
			y.value && !e.some((e) => String(e.id) === y.value) && V();
		}), l(() => {
			window.addEventListener("resize", V), window.addEventListener("scroll", U, !0), v.value && s("rendered", v.value);
		}), d(() => {
			v.value && s("rendered", v.value);
		}), D(() => {
			window.removeEventListener("resize", V), window.removeEventListener("scroll", U, !0);
		}), t({
			resetColumns: g,
			closeMenu: V
		}), (t, n) => (i(), z("div", {
			ref_key: "root",
			ref: v,
			class: "accounts-table-v2-wrap ac-table-scroll",
			tabindex: "0",
			"aria-label": "账号列表，可横向滚动",
			"aria-busy": e.loading,
			onScroll: V
		}, [E("table", {
			class: "accounts-table-v2 ac-table",
			style: x({ width: `${I(f)}px` }),
			"data-stale": e.stale || void 0
		}, [
			n[5] ||= E("caption", { class: "ac-sr-only" }, "账号资产，支持跨页选择", -1),
			E("colgroup", null, [(i(!0), z(b, null, c(I(u), (e, t) => (i(), z("col", {
				key: t,
				style: x({ width: `${e}px` })
			}, null, 4))), 128))]),
			E("thead", null, [E("tr", null, [(i(!0), z(b, null, c(I(rt), (t, r) => (i(), z("th", {
				key: t.key,
				scope: "col",
				class: A(t.className)
			}, [t.key === "selection" ? (i(), z("input", {
				key: 0,
				id: "accountsSelectAllV2",
				type: "checkbox",
				"aria-label": "全选当前页账号",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.stale || !e.items.length,
				onChange: n[0] ||= (e) => s("selectPage", e.target.checked)
			}, null, 40, dt)) : t.filter ? (i(), T($e, {
				key: 1,
				column: L(t.filter),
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
			])) : (i(), z(b, { key: 2 }, [B(w(t.label), 1)], 64)), r ? (i(), T(le, {
				key: 3,
				label: t.label,
				onStart: (e) => I(p)(r, e),
				onNudge: (e) => I(h)(r, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : _("", !0)], 2))), 128))])]),
			E("tbody", ft, [(i(!0), z(b, null, c(O.value, (t) => (i(), z("tr", {
				key: t.id,
				"data-account-row": t.id,
				class: A({ "ac-row-selected": e.selected.has(t.id) }),
				onClick: (e) => R(e, t.row)
			}, [
				E("td", mt, [E("input", {
					type: "checkbox",
					class: "account-row-check",
					"data-account-id": t.id,
					"aria-label": `选择账号 ${t.row.email || t.id}`,
					checked: e.selected.has(t.id),
					disabled: e.stale,
					onChange: (e) => s("select", t.id, e.target.checked)
				}, null, 40, ht)]),
				E("td", gt, [m(H, { text: `#${t.id}` }, null, 8, ["text"])]),
				E("td", _t, [
					E("div", vt, [
						E("button", {
							type: "button",
							class: "acc-v2-email-link",
							disabled: e.stale,
							"data-account-detail-id": t.id,
							title: "查看账号详情"
						}, [E("span", {
							class: A(["acc-mobile-dot", `is-${t.tone}`]),
							"aria-hidden": "true"
						}, null, 2), E("span", bt, w(t.row.email), 1)], 8, yt),
						m(nt, {
							email: t.row.email,
							disabled: e.stale || !e.visible
						}, null, 8, ["email", "disabled"]),
						t.row.archived ? (i(), z("span", xt, "归档")) : _("", !0)
					]),
					E("div", St, [
						t.row.team_memberships?.length ? _("", !0) : (i(), z("span", Ct, w(t.row.user_name || "-"), 1)),
						E("span", { innerHTML: e.presentation.emailInvalidBadge(t.row) }, null, 8, wt),
						t.row.team_memberships?.length ? (i(), z("span", Tt, [t.row.team_memberships.length > 1 ? (i(), z("span", Et, "归属冲突")) : _("", !0), (i(!0), z(b, null, c(t.row.team_memberships, (e) => (i(), z("span", {
							key: String(e.team_id),
							class: "acc-team-pill",
							title: F(e)
						}, w(P(e)), 9, Dt))), 128))])) : _("", !0)
					]),
					E("div", Ot, w(t.mobile), 1)
				]),
				E("td", kt, [m(H, { text: t.row.email_source === "manual_import" ? e.presentation.facetLabel("source", "manual_import") : t.row.email_source || "-" }, null, 8, ["text"])]),
				E("td", At, [m(H, { text: e.presentation.registrationDriverLabel(t.row.registration_driver) }, null, 8, ["text"])]),
				(i(!0), z(b, null, c(I(rt).filter((e) => e.cell), (e) => (i(), z("td", {
					key: e.key,
					class: A(e.className),
					"data-label": e.label
				}, [E("div", {
					class: "ac-legacy-cell",
					innerHTML: t.cells[e.cell]
				}, null, 8, Mt)], 10, jt))), 128)),
				E("td", Nt, [E("div", Pt, [E("button", {
					type: "button",
					class: "acc-v2-detail",
					disabled: e.stale,
					"data-account-detail-id": t.id
				}, "详情", 8, Ft), m(I(ie), {
					open: e.visible && !e.stale && y.value === t.id,
					modal: !1,
					"onUpdate:open": (e) => y.value = e ? t.id : null
				}, {
					default: a(() => [m(I(se), { "as-child": "" }, {
						default: a(() => [E("button", {
							type: "button",
							class: "acc-v2-more-btn",
							disabled: e.stale,
							"aria-label": "更多账号操作"
						}, "更多", 8, It)]),
						_: 1
					}), m(I(ae), null, {
						default: a(() => [m(I(oe), {
							class: "ac-row-menu accounts-table-v2",
							"data-account-menu": t.id,
							side: "bottom",
							align: "end",
							"side-offset": 4,
							"collision-padding": 8,
							onOpenAutoFocus: n[3] ||= k(() => {}, ["prevent"])
						}, {
							default: a(() => [E("div", {
								class: "acc-v2-more-menu ac-menu-content",
								onClick: (e) => R(e, t.row),
								innerHTML: t.menu
							}, null, 8, Lt)]),
							_: 2
						}, 1032, ["data-account-menu"])]),
						_: 2
					}, 1024)]),
					_: 2
				}, 1032, ["open", "onUpdate:open"])])])
			], 10, pt))), 128)), O.value.length ? _("", !0) : (i(), T(ue, {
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
		], 12, ut)], 40, lt));
	}
}), zt = 3e4, Bt = [
	"source",
	"registration_driver",
	"token",
	"password",
	"plan",
	"promotion",
	"totp",
	"risk",
	"codex",
	"account_status",
	"email_status"
];
function Q(e) {
	return Array.isArray(e) ? e.map(Q) : e && typeof e == "object" ? Object.fromEntries(Object.entries(e).map(([e, t]) => [e, Q(t)])) : e;
}
function Vt(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(Vt), Object.freeze(e)), e;
}
function Ht(e) {
	return Vt(Q(e));
}
function Ut(e) {
	let t = String(e);
	if (!/^[1-9]\d*$/.test(t) || !Number.isSafeInteger(Number(t))) throw Error("账号 ID 无效");
	return t;
}
function Wt() {
	throw new DOMException("读取已失效", "AbortError");
}
function Gt(e) {
	return Q({
		account_promotions: e.account_promotions ?? null,
		promotion_query_snapshot: e.promotion_query_snapshot ?? null,
		plan_check_country_results: e.plan_check_country_results ?? []
	});
}
function Kt(n, r) {
	let i = N(n.normalize()), a = N([]), o = N({}), s = N([]), c = N(null), l = S(0), u = S(1), d = S(20), f = S(!1), p = S(!1), m = S(!1), h = S(""), _ = S(!1), v = S(""), y = N(/* @__PURE__ */ new Set()), b = N({}), x = S(""), C = j(() => Math.max(1, Math.ceil(l.value / d.value))), w = j(() => n.toLegacy(i.value, {
		paged: "1",
		page: u.value,
		page_size: d.value
	}).toString()), T = j(() => x.value !== w.value), E = j(() => a.value.length > 0 && a.value.every((e) => y.value.has(String(e.id)))), D = j(() => !E.value && a.value.some((e) => y.value.has(String(e.id)))), O = 0, k = 0, A = 0, M = 0, P = !1, F = !1, I, L, R, z, B, V = "", H, U, W = /* @__PURE__ */ new Map(), G = /* @__PURE__ */ new Map(), K = () => typeof document > "u" || !document.hidden, q = () => !P && m.value && K(), J = (e, t) => e === O && t === w.value && q();
	function Y(e) {
		return [...G.values()].some((t) => t === e);
	}
	function ee() {
		let e = /* @__PURE__ */ new Set([...a.value.map((e) => String(e.id)), ...G.values()]);
		for (let [t, n] of W) e.has(t) || (n.request?.controller.abort(), W.delete(t));
	}
	function te() {
		for (let e of W.values()) e.request?.controller.abort(), e.request = void 0, ++e.version;
	}
	function X() {
		++O, ++k, I?.abort(), L?.abort(), I = L = void 0, clearTimeout(R), clearTimeout(B), R = B = void 0, f.value = p.value = !1;
	}
	function ne() {
		clearTimeout(R), R = void 0, q() && H !== i.value.q && (R = setTimeout(() => {
			ce();
		}, 5e3));
	}
	function re(e) {
		let t = Q(e);
		for (let e of Bt) {
			let n = e === "plan" ? i.value.plan : i.value.filters[e];
			if (!n.length) continue;
			let r = t[e] ?? [];
			t[e] = [...r, ...n.filter((e) => !r.some((t) => t.value === e)).map((e) => ({
				value: e,
				count: 0
			}))];
		}
		return t;
	}
	function ie(e) {
		a.value = Q(e);
		for (let e of a.value) {
			let t = String(e.id), n = W.get(t);
			n?.request?.controller.abort(), W.set(t, {
				revision: "",
				version: (n?.version ?? 0) + 1,
				details: Gt(e)
			});
		}
		ee();
	}
	async function ae(e) {
		if (X(), !q()) return;
		let t = O, c = new AbortController(), p = n.toLegacy(i.value).toString(), m = !e || U?.filter !== p || Date.now() - U.readAt >= zt;
		m && (U = void 0), I = c, f.value = !0;
		try {
			for (let e = 0; e < 2; e++) {
				let n = w.value, a = Q(i.value), f = u.value, g = d.value, v = m && !U, y = await r.list(a, f, g, c.signal, { includeFacets: v });
				if (!J(t, n)) return;
				v && (o.value = re(y.facets), U = {
					filter: p,
					readAt: Date.now()
				});
				let b = Math.max(1, Math.ceil(y.total / g));
				if (f > b) {
					if (u.value = b, !e) continue;
					h.value = "列表范围已变化，请刷新后重试";
					return;
				}
				ie(y.items), l.value = y.total, s.value = Q(y.search_terms), x.value = n, V = "", h.value = "", _.value = !1, H = void 0;
				return;
			}
		} catch (e) {
			if (t !== O || !q() || fe(e)) return;
			h.value = e instanceof Error ? e.message : "加载账号失败", e instanceof pe && e.code === "account_search_invalid" && (H = i.value.q, _.value = !0, U = void 0, a.value = [], l.value = 0, s.value = [], o.value = {}, ee());
		} finally {
			t === O && (f.value = !1, I = void 0, ne());
		}
	}
	function oe() {
		return ae(!1);
	}
	function se(e, t, n) {
		let r = Q(e);
		for (let e of n) delete r[e];
		Object.assign(r, Q(t));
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
	async function ce() {
		if (clearTimeout(R), R = void 0, !q() || f.value || p.value || T.value || H === i.value.q) {
			ne();
			return;
		}
		let e = O, t = w.value, n = new AbortController();
		L = n, p.value = !0;
		try {
			let o = await r.statuses(Q(i.value), u.value, d.value, n.signal);
			if (!J(e, t)) return;
			let s = new Map(a.value.map((e) => [String(e.id), e]));
			if (o.total !== l.value || o.items.length !== a.value.length || o.items.some((e, t) => String(e.id) !== String(a.value[t]?.id)) || new Set(o.items.map((e) => e.id)).size !== o.items.length) {
				await oe();
				return;
			}
			if (c.value = Q(o.queue), V === o.revision) return;
			let f = (e) => e === "queued" || e === "running", p = !1;
			a.value = o.items.map((e) => {
				let t = s.get(String(e.id));
				return (f(t.plan_check_status) && !f(e.plan_check_status) || f(t.extract_link_status) && !f(e.extract_link_status)) && (p = !0), se(t, e, o.status_fields);
			}), V = o.revision, p && await oe();
		} catch (n) {
			J(e, t) && n instanceof pe && n.code === "account_search_invalid" && (H = i.value.q, _.value = !0, h.value = n instanceof Error ? n.message : "筛选语法无效", U = void 0, a.value = [], l.value = 0, o.value = {}, s.value = [], ee());
		} finally {
			e === O && (p.value = !1, L = void 0, ne());
		}
	}
	function le(e = 0, n = !1) {
		if (X(), !q()) return;
		let r = k, i = () => {
			r === k && q() && ae(n);
		};
		e ? B = setTimeout(i, e) : t(i);
	}
	function ue() {
		y.value = /* @__PURE__ */ new Set(), b.value = {}, ++A;
	}
	function de(e, t = 0) {
		if (P) return;
		let r = n.normalize(e);
		clearTimeout(z), z = void 0, n.toLegacy(r).toString() === n.toLegacy(i.value).toString() && r.limit === i.value.limit ? v.value = r.q : (i.value = Q(r), v.value = r.q, u.value = 1, ue(), _.value = !1, h.value = "", H = void 0, le(t));
	}
	function Z(e, t = 0) {
		de({
			...Q(i.value),
			...Q(e)
		}, t);
	}
	function me(e, t = 0) {
		Z({ filters: {
			...Q(i.value.filters),
			...Q(e)
		} }, t);
	}
	function he(e) {
		ge(e ? "archived" : "active");
	}
	function ge(e) {
		let t = n.viewScope(e);
		Z(t.plus_scope === "plus" == (i.value.plus_scope === "plus") ? t : {
			...t,
			plan: []
		});
	}
	function _e() {
		let { archived: e, team_scope: t, plus_scope: r } = i.value;
		de(n.normalize({
			archived: e,
			team_scope: t,
			plus_scope: r
		}));
	}
	function ve(e) {
		if (P || !Number.isFinite(e)) return;
		let t = Math.min(C.value, Math.max(1, Math.floor(e)));
		t !== u.value && (u.value = t, le(0, !0));
	}
	function ye(e) {
		if (P || !Number.isFinite(e) || e < 1) return;
		let t = Math.min(500, Math.floor(e));
		t !== d.value && (d.value = t, u.value = 1, le(0, !0));
	}
	function be(e) {
		v.value = e, clearTimeout(z), z = void 0, !F && !P && (z = setTimeout(() => {
			Z({ q: v.value });
		}, 250));
	}
	function xe() {
		F = !0, clearTimeout(z), z = void 0;
	}
	function Se(e) {
		F = !1, be(e);
	}
	function Ce() {
		F || (clearTimeout(z), Z({ q: v.value }));
	}
	function we() {
		F = !1, clearTimeout(z), Z({ q: "" });
	}
	function Te(e) {
		Z({ q: e.query_without });
	}
	function Ee(e, t) {
		if (P) return;
		if (t && (T.value || _.value)) throw Error("当前筛选结果尚未加载");
		let n = Ut(e), r = a.value.find((e) => String(e.id) === n);
		if (t && !r) throw Error("账号不在当前页");
		let i = new Set(y.value), o = { ...b.value };
		t ? (i.add(n), r?.email?.trim() ? o[n] = r.email : delete o[n]) : (i.delete(n), delete o[n]), y.value = i, b.value = o, ++A;
	}
	function De(e) {
		for (let t of a.value) Ee(String(t.id), e);
	}
	function Oe(e) {
		for (let t of e) Ee(t, !1);
	}
	function ke(e = {}) {
		let t = [...new Set((e.ids ?? [...y.value]).map(Ut))], n = {}, r = new Map(a.value.map((e) => [String(e.id), e]));
		for (let e of t) {
			let t = r.has(e) ? r.get(e)?.email : b.value[e];
			t && (n[e] = t);
		}
		if (e.requireEmails && (t.length > 500 || t.some((e) => !n[e]?.trim()))) throw Error(t.length > 500 ? "一次最多处理 500 个账号" : "账号邮箱快照不完整，请刷新后重新选择");
		return Ht({
			query: i.value,
			ids: t,
			expectedEmails: n,
			created_at: (/* @__PURE__ */ new Date()).toISOString(),
			source: "accounts",
			generation: A
		});
	}
	function Ae(e = {}) {
		let t = ke(e), n = new Set(t.ids);
		return Ht({
			accountIds: t.ids,
			expectedEmails: t.expectedEmails,
			querySnapshot: t.query,
			archived: t.query.archived,
			rowHints: a.value.filter((e) => n.has(String(e.id)))
		});
	}
	function je(e) {
		let t = a.value.find((t) => String(t.id) === e);
		return t ? Ht(t) : void 0;
	}
	async function Me(e) {
		q() && Y(e) || Wt();
		let t = W.get(e);
		if (t || Wt(), t.details) return Ht({
			accountId: e,
			revision: t.revision,
			item: t.details
		});
		if (t.request) return t.request.promise;
		let n = new AbortController(), i = t.version, o = r.planDetails(e, n.signal).then(async (n) => {
			q() && Y(e) || Wt();
			let r = W.get(e);
			return r || Wt(), r !== t || r.version !== i ? Me(e) : (r.details = Q(n.item), a.value = a.value.map((t) => String(t.id) === e ? {
				...t,
				...Q(n.item)
			} : t), Ht({
				accountId: e,
				revision: r.revision,
				item: r.details
			}));
		}, (n) => {
			q() && Y(e) || Wt();
			let r = W.get(e);
			if (r && (r !== t || r.version !== i)) return Me(e);
			throw n;
		}).finally(() => {
			t.request?.promise === o && (t.request = void 0), ee();
		});
		return t.request = {
			version: i,
			controller: n,
			promise: o
		}, o;
	}
	async function Ne(e, t) {
		let n = Ut(e);
		for (;;) {
			G.get(t) === n && q() || Wt();
			let e = W.get(n), r = e?.version, i;
			try {
				i = await Me(n);
			} catch (e) {
				throw G.get(t) === n && q() || Wt(), e;
			}
			if (G.get(t) === n && q() || Wt(), W.get(n) === e && e?.version === r) return i;
		}
	}
	function Pe(e) {
		let t = Ut(e), n = ++M;
		if (!W.has(t)) throw Error("账号详情已失效，请刷新列表");
		return G.set(n, t), {
			openGeneration: n,
			loadPlanDetails: Ne,
			release() {
				if (G.delete(n)) {
					if (!Y(t)) {
						let e = W.get(t);
						e?.request && (e.request.controller.abort(), e.request = void 0, ++e.version);
					}
					ee();
				}
			}
		};
	}
	function Fe(e) {
		P || e === m.value || (m.value = e, e ? le() : (X(), te(), G.clear(), ee()));
	}
	function Ie() {
		K() ? m.value && le() : (X(), te());
	}
	return typeof document < "u" && document.addEventListener("visibilitychange", Ie), g(() => {
		P = !0, X(), clearTimeout(z), te(), G.clear(), W.clear(), typeof document < "u" && document.removeEventListener("visibilitychange", Ie);
	}), {
		query: e(i),
		items: e(a),
		facets: e(o),
		searchTerms: e(s),
		queue: e(c),
		total: e(l),
		page: e(u),
		size: e(d),
		pages: C,
		selected: e(y),
		selectedEmails: e(b),
		loading: e(f),
		polling: e(p),
		visible: e(m),
		error: e(h),
		invalidSearch: e(_),
		draftSearch: e(v),
		renderedSignature: e(x),
		signature: w,
		stale: T,
		pageSelected: E,
		pageIndeterminate: D,
		refresh: oe,
		pollStatuses: ce,
		setVisible: Fe,
		setPage: ve,
		setSize: ye,
		setArchived: he,
		setViewScope: ge,
		commitQuery: de,
		updateQuery: Z,
		updateFilters: me,
		resetFilters: _e,
		setSearchDraft: be,
		compositionStart: xe,
		compositionEnd: Se,
		submitSearch: Ce,
		clearSearch: we,
		removeSearchTerm: Te,
		toggle: Ee,
		togglePage: De,
		clearSelection: ue,
		removeAcknowledgedSelection: Oe,
		getAccountSelectionSnapshot: ke,
		getActionContext: Ae,
		getRowSnapshot: je,
		openPlanDetailsConsumer: Pe,
		loadPlanDetails: Ne
	};
}
// src/features/accounts/AccountsList.vue?vue&type=script&setup=true&lang.ts
var qt = {
	class: "ac-root",
	"aria-label": "账号列表"
}, Jt = { class: "ac-toolbar" }, Yt = {
	key: 0,
	class: "ac-toolbar-main"
}, Xt = { class: "ac-toolbar-utilities" }, Zt = { class: "ac-mobile-filters" }, Qt = ["disabled"], $t = { class: "ac-toolbar-filters" }, en = [
	"value",
	"aria-invalid",
	"onKeydown"
], tn = {
	key: 0,
	id: "accountAdvancedSearchErrorV2",
	class: "ac-feedback",
	role: "alert"
}, nn = {
	key: 1,
	class: "ac-feedback",
	role: "alert"
}, rn = /* @__PURE__ */ n({
	__name: "AccountsList",
	props: {
		adapter: {},
		api: {},
		presentation: {},
		callbacks: {}
	},
	setup(e, { expose: t }) {
		let n = e, r = Kt(n.adapter, n.api), { query: a, items: c, facets: l, searchTerms: u, total: d, page: f, size: h, pages: g, selected: v, loading: b, error: x, visible: C, invalidSearch: T, draftSearch: O, stale: A, pageSelected: M, pageIndeterminate: N } = r, P = S(), L = S(), R = S(null), B = S(typeof document > "u" || !document.hidden), V = /* @__PURE__ */ new Set(), H = J.find((e) => e.key === "email_status"), U = j(() => [...ne(a.value, n.presentation.facetLabel, l.value), ...u.value.map((e, t) => ({
			key: `search:${t}`,
			label: `${e.label}：${e.display_value}`,
			title: `高级搜索 · 同时满足：${e.label}：${e.display_value}`,
			removeLabel: `移除${e.label}：${e.display_value}`
		}))]);
		function K(e, t) {
			e === "plan" ? r.updateQuery({ plan: [...t] }) : e === "date_from" || e === "date_to" ? r.updateQuery({ [e]: String(t) }) : e === "id" || e === "email" ? r.updateFilters({ [e]: String(t) }, 250) : r.updateFilters({ [e]: [...t] });
		}
		function q(e) {
			if (e.startsWith("search:")) {
				let t = u.value[Number(e.slice(7))];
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
			let t = J.find((t) => t.key === e);
			t && K(t.key, t.kind === "text" ? "" : []);
		}
		function Y(e) {
			n.callbacks.notify?.(e instanceof Error ? e.message : "账号操作暂不可用");
		}
		async function ee(e, t, i) {
			if (A.value || !C.value || !B.value) return;
			let a = JSON.stringify([t, e]);
			if (!V.has(a)) {
				V.add(a);
				try {
					let a = r.getActionContext({
						ids: [t],
						requireEmails: e.startsWith("account-email-invalid:")
					});
					await n.callbacks.invoke(e, a, i);
				} catch (e) {
					Y(e);
				} finally {
					V.delete(a);
				}
			}
		}
		function te(e, t) {
			if (A.value || !C.value || !B.value) return;
			let i = r.getRowSnapshot(e);
			if (!i) {
				Y(/* @__PURE__ */ Error("账号详情暂不可用，请先刷新列表"));
				return;
			}
			let a;
			try {
				a = r.openPlanDetailsConsumer(e), n.callbacks.openDetail(e, i, a, t);
			} catch (e) {
				a?.release(), Y(e);
			}
		}
		function X(e) {
			e || (R.value = null, n.callbacks.closeConsumers?.(!1)), r.setVisible(e);
		}
		function re(e) {
			R.value = null, r.setArchived(e);
		}
		function ie(e) {
			R.value = null, r.setViewScope(e);
		}
		function ae() {
			r.clearSearch(), L.value?.focus();
		}
		function oe() {
			P.value?.resetColumns();
		}
		async function se() {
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
			C
		], () => n.callbacks.onStateChange?.(Object.freeze({
			selectedIds: Object.freeze([...v.value]),
			selectedEmails: Object.freeze({ ...r.selectedEmails.value }),
			total: d.value,
			page: f.value,
			size: h.value,
			archived: a.value.archived,
			loading: b.value,
			visible: C.value
		})), {
			immediate: !0,
			flush: "post"
		});
		let ce = () => {
			B.value = !document.hidden, document.hidden && (R.value = null, n.callbacks.closeConsumers?.());
		};
		return typeof document < "u" && document.addEventListener("visibilitychange", ce), D(() => {
			typeof document < "u" && document.removeEventListener("visibilitychange", ce), n.callbacks.closeConsumers?.();
		}), t({
			refresh: r.refresh,
			refreshForImport: se,
			pollStatuses: r.pollStatuses,
			setVisible: X,
			setArchived: re,
			setViewScope: ie,
			openDetail: te,
			setPage: r.setPage,
			setSize: r.setSize,
			closeMoreMenus: () => P.value?.closeMenu(),
			updateQuery: r.updateQuery,
			updateFilters: r.updateFilters,
			resetFilters: r.resetFilters,
			resetColumns: oe,
			getAccountSelectionSnapshot: r.getAccountSelectionSnapshot,
			getActionContext: r.getActionContext,
			getRowSnapshot: r.getRowSnapshot,
			openPlanDetailsConsumer: r.openPlanDetailsConsumer,
			removeAcknowledgedSelection: r.removeAcknowledgedSelection,
			clearSelection: r.clearSelection
		}), (t, n) => s((i(), z("section", qt, [
			p(t.$slots, "banner"),
			E("div", Jt, [
				U.value.length ? (i(), z("div", Yt, [m(W, {
					items: U.value,
					onRemove: q
				}, null, 8, ["items"])])) : _("", !0),
				p(t.$slots, "actions"),
				E("div", Xt, [
					E("div", Zt, [m($e, {
						query: I(a),
						facets: I(l),
						label: e.presentation.facetLabel,
						open: B.value && R.value === "all",
						"onUpdate:open": n[0] ||= (e) => R.value = e ? "all" : null,
						onChange: K,
						onClear: q
					}, null, 8, [
						"query",
						"facets",
						"label",
						"open"
					])]),
					s(E("button", {
						id: "btnResetAccountFiltersV2",
						type: "button",
						class: "ac-link",
						title: "清除全部列筛选",
						onClick: n[1] ||= (...e) => I(r).resetFilters && I(r).resetFilters(...e)
					}, "清除筛选", 512), [[F, U.value.length]]),
					E("button", {
						id: "btnResetAccountsColumnsV2",
						type: "button",
						class: "ac-link",
						title: "恢复账号列表默认列宽",
						onClick: oe
					}, "恢复列宽"),
					E("button", {
						id: "btnRefreshAccountsV2",
						type: "button",
						class: "ac-button ui-refresh-button",
						disabled: I(b),
						onClick: n[2] ||= (...e) => I(r).refresh && I(r).refresh(...e)
					}, w(I(b) ? "刷新中…" : "刷新"), 9, Qt),
					E("div", $t, [
						E("form", {
							class: "ac-search",
							role: "search",
							onSubmit: n[6] ||= k((...e) => I(r).submitSearch && I(r).submitSearch(...e), ["prevent"])
						}, [
							n[11] ||= E("label", { for: "accountAdvancedSearchV2" }, "高级搜索", -1),
							E("input", {
								id: "accountAdvancedSearchV2",
								ref_key: "search",
								ref: L,
								type: "search",
								value: I(O),
								placeholder: "空格或 / 组合，如：协议 jp",
								autocomplete: "off",
								"aria-describedby": "accountAdvancedSearchHintV2 accountAdvancedSearchErrorV2",
								"aria-invalid": I(T) || void 0,
								onKeydown: y(k(ae, ["prevent"]), ["esc"]),
								onInput: n[3] ||= (e) => I(r).setSearchDraft(e.target.value),
								onCompositionstart: n[4] ||= (...e) => I(r).compositionStart && I(r).compositionStart(...e),
								onCompositionend: n[5] ||= (e) => I(r).compositionEnd(e.target.value)
							}, null, 40, en),
							I(O) ? (i(), z("button", {
								key: 0,
								type: "button",
								"aria-label": "清空高级搜索",
								title: "清空高级搜索",
								onClick: ae
							}, "×")) : _("", !0)
						], 32),
						n[12] ||= E("span", {
							id: "accountAdvancedSearchHintV2",
							class: "ac-sr-only"
						}, "空格或 / 表示同时满足；支持方式、地区、邮箱、姓名、来源、备注、ID。完整文字加双引号。", -1),
						m($e, {
							column: I(H),
							query: I(a),
							facets: I(l),
							label: e.presentation.facetLabel,
							open: B.value && R.value === "email_status",
							"onUpdate:open": n[7] ||= (e) => R.value = e ? "email_status" : null,
							onChange: K,
							onClear: q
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
			I(T) ? (i(), z("p", tn, w(I(x)), 1)) : I(x) && I(c).length ? (i(), z("div", nn, [E("span", null, w(I(x)), 1), E("button", {
				type: "button",
				class: "ac-link",
				onClick: n[8] ||= (...e) => I(r).refresh && I(r).refresh(...e)
			}, "重试")])) : _("", !0),
			m(Rt, {
				ref_key: "table",
				ref: P,
				items: I(c),
				selected: I(v),
				query: I(a),
				facets: I(l),
				presentation: e.presentation,
				loading: I(b),
				error: I(x),
				"invalid-search": I(T),
				stale: I(A),
				visible: I(C) && B.value,
				"page-selected": I(M),
				"page-indeterminate": I(N),
				"open-filter": R.value,
				"onUpdate:openFilter": n[9] ||= (e) => R.value = e,
				onFilter: K,
				onClearFilter: q,
				onSelect: I(r).toggle,
				onSelectPage: I(r).togglePage,
				onAction: ee,
				onDetail: te,
				onRetry: I(r).refresh,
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
			m(G, {
				compact: "",
				page: I(f),
				size: I(h),
				pages: I(g),
				total: I(d),
				busy: I(b),
				"page-sizes": [
					10,
					20,
					30,
					50,
					100
				],
				label: "账号列表分页",
				"onUpdate:page": I(r).setPage,
				"onUpdate:size": I(r).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 512)), [[F, I(C)]]);
	}
});
// src/features/accounts/useAccountDetail.ts
function an(e) {
	return JSON.parse(JSON.stringify(e));
}
function on(e, t) {
	if (!e || typeof e != "object" || !("accountId" in e) || String(e.accountId) !== t || !("item" in e) || !e.item || typeof e.item != "object" || Array.isArray(e.item) || "id" in e.item && e.item.id != null && String(e.item.id) !== t) throw Error("账号详情响应不匹配");
	return an(e.item);
}
function sn(e, t) {
	let n = N(null), r = N(0), i = j(() => n.value !== null), a = j(() => n.value ? String(n.value.id) : ""), o = null, s = (e) => o === e && r.value === e.generation;
	function c(e) {
		n.value = { ...e.account };
	}
	async function l(n) {
		try {
			let e = await n.lease.loadPlanDetails(n.id, n.lease.openGeneration);
			if (!s(n)) return;
			Object.assign(n.account, on(e, n.id)), c(n);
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
		let s = an(n);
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
		account: R(n),
		generation: R(r),
		isOpen: i,
		accountId: a,
		open: d,
		close: u
	};
}
// src/features/accounts/AccountDetail.vue?vue&type=script&setup=true&lang.ts
var cn = ["aria-hidden"], ln = ["data-account-id"], un = { class: "account-detail-head" }, dn = { class: "account-detail-heading" }, fn = { class: "account-detail-email" }, pn = { id: "accountDetailTitle" }, mn = { id: "accountDetailSubtitle" }, hn = ["innerHTML"], gn = /* @__PURE__ */ n({
	__name: "AccountDetail",
	props: {
		api: {},
		presentation: {},
		callbacks: {}
	},
	setup(e, { expose: n }) {
		let r = e, a = S(), o = S(), s = !1, c = null;
		function l() {
			let e = c;
			c = null, e?.isConnected && e.focus({ preventScroll: !0 });
		}
		let d = sn(r.api, {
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
		}), { account: f, accountId: p, isOpen: h } = d, g = j(() => f.value ? f.value.email || `账号 #${f.value.id}` : "账号详情"), _ = j(() => f.value ? `账号 #${f.value.id} · ${r.presentation.sourceLabel(f.value.email_source) || "未知来源"}` : ""), v = j(() => f.value ? r.presentation.renderBody(f.value) : "");
		function b(e, t, n, r) {
			let i = typeof document < "u" && document.activeElement instanceof HTMLElement ? document.activeElement : null;
			return d.open(e, t, n, r || i);
		}
		function x(e = !0) {
			d.close(e);
		}
		function O(e) {
			let t = e.currentTarget.querySelector("button:not(:disabled)");
			e.shiftKey && document.activeElement === t ? (e.preventDefault(), o.value?.focus()) : !e.shiftKey && document.activeElement === o.value && (e.preventDefault(), t?.focus());
		}
		return D(() => {
			s = !0, d.close();
		}), u(() => {
			r.callbacks.syncModalScrollLock(), l();
		}), n({
			open: b,
			close: x
		}), (e, t) => (i(), T(C, { to: "#accountDetailHost" }, [E("div", {
			id: "accountDetailBackdrop",
			class: A(["account-detail-backdrop", { hidden: !I(h) }]),
			"aria-hidden": !I(h),
			onClick: t[2] ||= k((e) => x(), ["self"])
		}, [E("section", {
			id: "accountDetailDrawer",
			class: A(["account-detail-dialog", { hidden: !I(h) }]),
			"data-account-id": I(h) ? I(p) : void 0,
			role: "dialog",
			"aria-modal": "true",
			"aria-labelledby": "accountDetailTitle",
			onKeydown: [t[1] ||= y(k((e) => x(), ["stop", "prevent"]), ["esc"]), y(O, ["tab"])]
		}, [E("header", un, [E("div", dn, [
			t[3] ||= E("div", { class: "data-panel-kicker" }, "账号详情", -1),
			E("div", fn, [E("h2", pn, w(g.value), 1), m(nt, { email: I(f)?.email }, null, 8, ["email"])]),
			E("p", mn, w(_.value), 1)
		]), E("button", {
			id: "btnCloseAccountDetail",
			ref_key: "closeButton",
			ref: a,
			type: "button",
			class: "account-detail-close",
			"aria-label": "关闭账号详情",
			onClick: t[0] ||= (e) => x()
		}, "×", 512)]), E("div", {
			id: "accountDetailBody",
			ref_key: "detailBody",
			ref: o,
			class: "account-detail-body",
			tabindex: "0",
			role: "region",
			"aria-label": "账号详细信息",
			innerHTML: v.value
		}, null, 8, hn)], 42, ln)], 10, cn)]));
	}
}), _n = (e) => ({
	running: "进行中",
	completed: "已完成",
	interrupted: "已中断"
})[String(e)] || String(e ?? ""), vn = (e) => ({
	deactivated_skipped: "已废跳过",
	rejected: "未能入队",
	failed: "查活失败",
	error: "执行异常",
	attention_required: "执行失败",
	interrupted: "执行中断"
})[String(e)] || String(e ?? ""), yn = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : String(e);
function bn(e) {
	return e && typeof e == "object" ? e : {};
}
function xn(e) {
	return Object.freeze((Array.isArray(e) ? e : []).map((e) => Object.freeze({ ...bn(e) })));
}
function Sn(e) {
	let n = S(!1), r = S(!1), i = S(!1), a = S("0"), s = S("all"), c = S("all"), l = S(3), u = S(!1), d = S(""), f = S(1), p = S(1), m = S(null), h = N([]), _ = N([]), v = S(0), y = S(0), b = S(!1), x = S(!1), C = S(""), w = S(!1), T = S(!1), E = S(!1), D = null, O = 0, k = 0, A = !1, M, P, F, I = () => typeof document > "u" || !document.hidden, L = j(() => b.value ? `共 ${v.value} 条 · 第 ${f.value} 页` : ""), R = j(() => x.value ? `共 ${y.value} 条 · 第 ${p.value} 页` : "");
	async function z(t, n = {}, r = new AbortController()) {
		let i = setTimeout(() => r.abort(), 3e4);
		try {
			return bn(await e.request(t, {
				...n,
				signal: r.signal
			}));
		} finally {
			clearTimeout(i);
		}
	}
	function B() {
		for (let t of [e.refreshAccounts, e.refreshSummary]) try {
			Promise.resolve(t()).catch(() => {});
		} catch {}
	}
	function V(t) {
		if (A) return;
		let { plus_scope: r = "all", team_scope: i = "all" } = t.querySnapshot;
		(a.value !== t.archived || s.value !== r || c.value !== i) && (D = null), a.value = t.archived, s.value = r, c.value = i, l.value = Math.min(16, e.operationWorkers()), d.value = "", n.value = !0;
	}
	async function H() {
		let r = Number(l.value);
		if (!(A || u.value || !Number.isInteger(r) || r < 1 || r > 16)) {
			u.value = !0;
			try {
				D ||= e.randomUUID();
				let i = await z("/api/accounts/inspections", {
					method: "POST",
					headers: { "Content-Type": "application/json" },
					body: JSON.stringify({
						workers: r,
						idempotency_key: D,
						...ee(a.value, s.value, c.value)
					})
				});
				if (D = null, E.value = !0, A || (n.value = !1, e.notify(i.created ? "巡检已加入统一任务队列" : "已有本次巡检记录，已打开任务中心"), await t(), A)) return;
				try {
					await e.openTasks({ filters: {
						type: "account_inspection_batch",
						target: ""
					} });
				} catch (t) {
					A || e.notify(`巡检请求已处理，打开任务失败：${yn(t)}`);
				}
			} catch (e) {
				A || (d.value = `巡检启动请求失败：${yn(e)}。可查看巡检历史，或使用当前提交再次确认。`);
			} finally {
				u.value = !1;
			}
		}
	}
	function U() {
		A || (f.value = 1, ++O, r.value = !0, G());
	}
	function W(e) {
		w.value || (f.value = Math.max(1, f.value + e), ++O, G());
	}
	async function G() {
		if (A || w.value || !r.value || !I()) return;
		w.value = !0;
		let t = f.value, n = O, i = new AbortController();
		M = i;
		try {
			let e = await z(`/api/accounts/inspections?page=${t}`, {}, i);
			if (A || i.signal.aborted || !r.value || t !== f.value || n !== O) return;
			let a = E.value;
			E.value = !!e.active, a && !E.value && B(), h.value = xn(e.items), v.value = Number(e.total), b.value = !0;
		} catch (t) {
			!A && r.value && I() && n === O && e.notify(`读取巡检历史失败：${yn(t)}`);
		} finally {
			w.value = !1, M === i && (M = void 0), n !== O && !A && r.value && I() && G();
		}
	}
	function K(e) {
		A || (m.value = Number(e), p.value = 1, ++k, x.value = !1, C.value = "", _.value = [], i.value = !0, J());
	}
	function q(e) {
		T.value || (p.value = Math.max(1, p.value + e), ++k, J());
	}
	async function J() {
		if (A || T.value || !m.value || !i.value || !I()) return;
		T.value = !0;
		let e = m.value, t = p.value, n = k, r = new AbortController();
		P = r;
		try {
			let a = await z(`/api/accounts/inspections/${e}/failures?page=${t}`, {}, r);
			if (A || r.signal.aborted || !i.value || e !== m.value || t !== p.value || n !== k) return;
			_.value = xn(a.items), y.value = Number(a.total), x.value = !0, C.value = "";
		} catch (e) {
			!A && i.value && I() && n === k && (C.value = `读取失败：${yn(e)}，可点击刷新重试。`);
		} finally {
			T.value = !1, P === r && (P = void 0), n !== k && !A && i.value && I() && J();
		}
	}
	async function Y(t) {
		if (!A) try {
			if (await z(`/api/accounts/inspections/${Number(t)}/cancel`, { method: "POST" }), A) return;
			e.notify("已请求停止，将在安全检查点结束"), G();
		} catch (t) {
			A || e.notify(`停止巡检失败：${yn(t)}`);
		}
	}
	function te(e) {
		e && e !== "start" || (n.value = !1), e && e !== "history" || (r.value = !1, ++O, M?.abort()), e && e !== "failures" || (i.value = !1, ++k, P?.abort());
	}
	function X() {
		F !== void 0 && (clearInterval(F), F = void 0), !A && I() && (r.value || i.value) && (F = setInterval(() => {
			r.value && G(), i.value && J();
		}, 5e3));
	}
	function ne() {
		I() || (++O, ++k, M?.abort(), P?.abort()), X();
	}
	return o([r, i], X, { flush: "sync" }), typeof document < "u" && document.addEventListener("visibilitychange", ne), g(() => {
		A = !0, te(), X(), typeof document < "u" && document.removeEventListener("visibilitychange", ne);
	}), {
		startOpen: n,
		historyOpen: r,
		failuresOpen: i,
		archived: a,
		plusScope: s,
		teamScope: c,
		workers: l,
		starting: u,
		startError: d,
		historyPage: f,
		failurePage: p,
		failureId: m,
		historyRows: h,
		failureRows: _,
		historyTotal: v,
		failureTotal: y,
		historyReady: b,
		failureReady: x,
		failureError: C,
		historyLoading: w,
		failureLoading: T,
		historyLabel: L,
		failureLabel: R,
		openStart: V,
		submit: H,
		openHistory: U,
		openFailures: K,
		close: te,
		changeHistoryPage: W,
		changeFailuresPage: q,
		refreshHistory: G,
		refreshFailures: J,
		stop: Y
	};
}
// src/features/accounts/Inspection.vue?vue&type=script&setup=true&lang.ts
var Cn = ["data-archived"], wn = { class: "modal-header" }, Tn = { id: "accountInspectionScope" }, En = {
	id: "accountInspectionStartError",
	role: "status"
}, Dn = ["disabled"], On = { class: "modal-header" }, kn = {
	key: 0,
	"data-inspection-scroll": "",
	tabindex: "0",
	role: "region",
	"aria-label": "可左右滚动查看巡检记录"
}, An = { class: "data-table" }, jn = ["data-inspection-task", "onClick"], Mn = { class: "sub-cell" }, Nn = { class: "sub-cell" }, Pn = { key: 0 }, Fn = ["onClick"], In = ["onClick"], Ln = { key: 1 }, Rn = { class: "jobs-v2-pager" }, zn = ["disabled"], Bn = { id: "accountInspectionPageLabel" }, Vn = ["disabled"], Hn = { class: "modal-header" }, Un = { id: "accountInspectionFailuresTitle" }, Wn = { key: 0 }, Gn = {
	key: 1,
	"data-inspection-scroll": "",
	tabindex: "0",
	role: "region",
	"aria-label": "可左右滚动查看巡检记录"
}, Kn = { class: "data-table" }, qn = { class: "inspection-error-reason" }, Jn = { key: 2 }, Yn = { class: "jobs-v2-pager" }, Xn = ["disabled"], Zn = { id: "accountInspectionFailuresPageLabel" }, Qn = ["disabled"], $n = /*#__PURE__*/ L(/* @__PURE__ */ n({
	__name: "Inspection",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = Sn(r.deps), { startOpen: l, historyOpen: u, failuresOpen: d, archived: f, plusScope: p, teamScope: m, workers: g, starting: v, startError: y, historyPage: x, failurePage: C, failureId: T, historyRows: O, failureRows: A, historyTotal: j, failureTotal: M, historyReady: N, failureReady: F, failureError: L, historyLabel: R, failureLabel: V } = a, H = S(), U = S(), W = S(), G = S(), K = S(), q = /* @__PURE__ */ new Map(), J = {
			start: 0,
			history: 0,
			failures: 0
		}, Y = {
			start: H,
			history: U,
			failures: W
		}, ee = {
			start: l,
			history: u,
			failures: d
		}, te = !1;
		function X(e, t) {
			ee[e].value || q.set(e, t ?? (document.activeElement instanceof HTMLElement ? document.activeElement : null));
		}
		function ne(e, t) {
			X("start", t), a.openStart(e), ue("start");
		}
		function ie(e) {
			X("history", e), a.openHistory(), ue("history");
		}
		function ae(e, t) {
			X("failures", t), a.openFailures(e), ue("failures");
		}
		function oe(e) {
			a.close(e);
			let t = q.get(e);
			if (q.delete(e), te) return;
			let n = U.value?.open ? U.value.querySelector("button:not([disabled])") : r.deps.fallbackFocus?.();
			(t?.isConnected ? t : n)?.focus({ preventScroll: !0 });
		}
		function se(e) {
			J[e] ? --J[e] : Y[e].value?.open || oe(e);
		}
		function ce(e) {
			let t = Y[e].value;
			t?.open && (++J[e], t.close(), oe(e));
		}
		function le(e) {
			a.close(e);
			for (let t of [
				"failures",
				"history",
				"start"
			]) e && e !== t || ce(t);
		}
		async function ue(e) {
			await t();
			let n = Y[e].value, r = ee[e].value;
			n && !te && (r && !n.open ? (q.has(e) || q.set(e, document.activeElement instanceof HTMLElement ? document.activeElement : null), n.showModal()) : !r && n.open && ce(e));
		}
		for (let e of [
			"start",
			"history",
			"failures"
		]) o(ee[e], () => ue(e), { flush: "post" });
		o(x, () => {
			if (G.value) {
				G.value.scrollTop = 0;
				let e = G.value.querySelector("[data-inspection-scroll]");
				e && (e.scrollLeft = 0);
			}
		}), o([C, T], () => {
			if (K.value) {
				K.value.scrollTop = 0;
				let e = K.value.querySelector("[data-inspection-scroll]");
				e && (e.scrollLeft = 0);
			}
		});
		function de(e) {
			le("history"), r.deps.openTask(Number(e.task_id));
		}
		function fe(e) {
			return Number(e.live_failed_count || 0) + Number(e.deactivated_skipped_count || 0);
		}
		return D(() => {
			te = !0;
			for (let e of Object.values(Y)) e.value?.open && e.value.close();
			q.clear();
		}), n({
			openStart: ne,
			openHistory: ie,
			openFailures: ae,
			close: le,
			refreshHistory: a.refreshHistory,
			refreshFailures: a.refreshFailures,
			changeHistoryPage: a.changeHistoryPage,
			changeFailuresPage: a.changeFailuresPage,
			stop: a.stop
		}), (t, n) => (i(), z(b, null, [
			E("dialog", {
				ref_key: "start",
				ref: H,
				class: "proxy-traffic-detail-dialog ac-inspection",
				id: "accountInspectionStart",
				"aria-labelledby": "accountInspectionStartTitle",
				"data-archived": I(f),
				onClose: n[3] ||= (e) => se("start")
			}, [E("div", wn, [n[14] ||= E("h2", { id: "accountInspectionStartTitle" }, "启动账号巡检", -1), E("button", {
				type: "button",
				class: "jobs-tb-btn",
				"aria-label": "关闭启动巡检",
				onClick: n[0] ||= (e) => le("start")
			}, "关闭")]), E("form", { onSubmit: n[2] ||= k((...e) => I(a).submit && I(a).submit(...e), ["prevent"]) }, [
				E("p", Tn, "本次范围：" + w(I(re)(I(f), I(p), I(m))), 1),
				n[15] ||= E("p", null, "该范围内的全部账号，不限当前页，不受勾选、搜索或其他筛选条件影响。", -1),
				n[16] ||= E("p", null, "已废账号跳过；AT 本地有效则结束；失效时自动刷新，再复用登录会话查套餐。", -1),
				n[17] ||= E("label", { for: "accountInspectionWorkers" }, "并发账号数", -1),
				s(E("input", {
					id: "accountInspectionWorkers",
					"onUpdate:modelValue": n[1] ||= (e) => h(g) ? g.value = e : null,
					type: "number",
					min: "1",
					max: "16",
					step: "1",
					required: ""
				}, null, 512), [[P, I(g)]]),
				n[18] ||= E("p", null, "支持 1–16；实际并发同时受共享账号操作预算限制。", -1),
				E("p", En, w(I(y)), 1),
				E("button", {
					type: "submit",
					class: "jobs-tb-btn jobs-tb-btn--primary",
					id: "btnConfirmAccountInspection",
					disabled: I(v)
				}, "开始巡检", 8, Dn)
			], 32)], 40, Cn),
			E("dialog", {
				ref_key: "history",
				ref: U,
				class: "proxy-traffic-detail-dialog ac-inspection",
				id: "accountInspectionHistory",
				"aria-labelledby": "accountInspectionHistoryTitle",
				onClose: n[8] ||= (e) => se("history")
			}, [
				E("div", On, [
					n[19] ||= E("h2", { id: "accountInspectionHistoryTitle" }, "账号巡检历史", -1),
					E("button", {
						type: "button",
						class: "jobs-tb-btn",
						onClick: n[4] ||= (...e) => I(a).refreshHistory && I(a).refreshHistory(...e)
					}, "刷新"),
					E("button", {
						type: "button",
						class: "jobs-tb-btn",
						onClick: n[5] ||= (e) => le("history")
					}, "关闭")
				]),
				n[20] ||= E("p", null, "每 5 秒刷新。进度包含跳过；完成表示本轮处理结束，查活和套餐结果分别统计。", -1),
				E("div", {
					ref_key: "historyContent",
					ref: G,
					id: "accountInspectionHistoryContent",
					"aria-live": "polite"
				}, [I(O).length ? (i(), z("div", kn, [E("table", An, [E("thead", null, [E("tr", null, [(i(), z(b, null, c([
					"任务",
					"范围",
					"状态 / 时间",
					"并发",
					"进度",
					"AT失效",
					"查活 成功/失败",
					"套餐 成功/失败",
					"操作"
				], (e) => E("th", {
					key: e,
					scope: "col"
				}, w(e), 1)), 64))])]), E("tbody", null, [(i(!0), z(b, null, c(I(O), (t, n) => (i(), z("tr", { key: String(t.id ?? n) }, [
					E("td", null, [E("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-inspection-task": Number(t.id),
						onClick: (e) => de(t)
					}, "#" + w(Number(t.id)), 9, jn)]),
					E("td", null, w(I(re)(String(t.archived), String(t.plus_scope || "all"), String(t.team_scope || "all"))), 1),
					E("td", null, [B(w(I(_n)(t.status)), 1), E("div", Mn, w(e.deps.formatDateTime(t.created_at)), 1)]),
					E("td", null, w(Number(t.workers)), 1),
					E("td", null, [B(w(Number(t.checked_count) + Number(t.skipped_count)) + " / " + w(Number(t.total_count)), 1), E("div", Nn, "跳过 " + w(Number(t.skipped_count)) + "（已废 " + w(Number(t.deactivated_skipped_count)) + "）", 1)]),
					E("td", null, w(Number(t.invalid_count)), 1),
					E("td", null, [B(w(Number(t.live_success_count)) + " / " + w(Number(t.live_failed_count)), 1), fe(t) ? (i(), z("div", Pn, [E("button", {
						type: "button",
						class: "jobs-tb-btn",
						onClick: (e) => ae(Number(t.id), e.currentTarget)
					}, "失败详情 " + w(fe(t)), 9, Fn)])) : _("", !0)]),
					E("td", null, w(Number(t.plan_success_count)) + " / " + w(Number(t.plan_failed_count)), 1),
					E("td", null, [t.status === "running" ? (i(), z("button", {
						key: 0,
						type: "button",
						class: "jobs-tb-btn",
						onClick: (e) => I(a).stop(Number(t.id))
					}, "停止", 8, In)) : _("", !0)])
				]))), 128))])])])) : (i(), z("p", Ln, w(I(N) ? "暂无巡检记录。" : "正在读取巡检历史…"), 1))], 512),
				E("div", Rn, [
					E("button", {
						type: "button",
						class: "jobs-tb-btn",
						id: "accountInspectionPrev",
						disabled: I(x) <= 1,
						onClick: n[6] ||= (e) => I(a).changeHistoryPage(-1)
					}, "上一页", 8, zn),
					E("span", Bn, w(I(R)), 1),
					E("button", {
						type: "button",
						class: "jobs-tb-btn",
						id: "accountInspectionNext",
						disabled: I(x) * 20 >= I(j),
						onClick: n[7] ||= (e) => I(a).changeHistoryPage(1)
					}, "下一页", 8, Vn)
				])
			], 544),
			E("dialog", {
				ref_key: "failures",
				ref: W,
				class: "proxy-traffic-detail-dialog ac-inspection",
				id: "accountInspectionFailures",
				"aria-labelledby": "accountInspectionFailuresTitle",
				onClose: n[13] ||= (e) => se("failures")
			}, [
				E("div", Hn, [
					E("h2", Un, w(I(T) ? `巡检 #${I(T)} · 失败详情` : "巡检失败详情"), 1),
					E("button", {
						type: "button",
						class: "jobs-tb-btn",
						onClick: n[9] ||= (...e) => I(a).refreshFailures && I(a).refreshFailures(...e)
					}, "刷新"),
					E("button", {
						type: "button",
						class: "jobs-tb-btn",
						onClick: n[10] ||= (e) => le("failures")
					}, "关闭")
				]),
				n[21] ||= E("p", null, "保留本轮原始执行快照，后续重跑或删除账号不会改写；含已废跳过，套餐单独失败不计为查活失败。", -1),
				E("div", {
					ref_key: "failureContent",
					ref: K,
					id: "accountInspectionFailuresContent",
					"aria-live": "polite"
				}, [I(L) ? (i(), z("p", Wn, w(I(L)), 1)) : I(A).length ? (i(), z("div", Gn, [E("table", Kn, [E("thead", null, [E("tr", null, [(i(), z(b, null, c([
					"账号",
					"邮箱",
					"类型",
					"时间",
					"原因"
				], (e) => E("th", {
					key: e,
					scope: "col"
				}, w(e), 1)), 64))])]), E("tbody", null, [(i(!0), z(b, null, c(I(A), (t, n) => (i(), z("tr", { key: String(t.account_id ?? n) }, [
					E("td", null, "#" + w(Number(t.account_id)), 1),
					E("td", null, w(t.email), 1),
					E("td", null, w(I(vn)(t.status)), 1),
					E("td", null, w(e.deps.formatDateTime(t.failed_at)), 1),
					E("td", qn, w(t.error), 1)
				]))), 128))])])])) : (i(), z("p", Jn, w(I(F) ? "本轮暂无查活失败或已废跳过。" : "正在读取本次失败记录…"), 1))], 512),
				E("div", Yn, [
					E("button", {
						type: "button",
						class: "jobs-tb-btn",
						id: "accountInspectionFailuresPrev",
						disabled: !I(F) || I(C) <= 1,
						onClick: n[11] ||= (e) => I(a).changeFailuresPage(-1)
					}, "上一页", 8, Xn),
					E("span", Zn, w(I(V)), 1),
					E("button", {
						type: "button",
						class: "jobs-tb-btn",
						id: "accountInspectionFailuresNext",
						disabled: !I(F) || I(C) * 20 >= I(M),
						onClick: n[12] ||= (e) => I(a).changeFailuresPage(1)
					}, "下一页", 8, Qn)
				])
			], 544)
		], 64));
	}
}), [["__scopeId", "data-v-077b96ed"]]);
// src/features/accounts/taskNavigation.ts
function er(e) {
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
			taskId: me(n),
			runId: he(t.operation_run_id || t.run_id)
		};
	}
	return null;
}
async function tr(e, t) {
	let n = t.single ? er(t.result) : null;
	n && e.openTask ? await e.openTask(n.taskId, n.runId) : await e.openTasks({
		filters: {
			type: t.type,
			target: t.single && t.target || ""
		},
		...n || {}
	});
}
// src/features/accounts/useC2aReimport.ts
function nr(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function rr(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(rr), Object.freeze(e)), e;
}
function ir(e) {
	return rr(JSON.parse(JSON.stringify(e)));
}
var ar = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败";
function or(e) {
	let t = /* @__PURE__ */ new Map();
	for (let n of [e.skipped, e.failed]) for (let e of Array.isArray(n) ? n : []) {
		let n = e && typeof e == "object" ? e : {}, r = String(n.reason || n.error || n.error_code || "服务端未返回原因，请重试");
		t.set(r, (t.get(r) || 0) + 1);
	}
	return t.size ? `；未入队原因：${[...t].slice(0, 3).map(([e, t]) => `${e}${t > 1 ? `（${t} 个）` : ""}`).join("；")}${t.size > 3 ? `；另有 ${t.size - 3} 类原因` : ""}` : "；未入队原因：服务端未返回原因，请重试";
}
function sr(e) {
	return [
		"queued",
		"skipped",
		"failed"
	].flatMap((t, n) => (Array.isArray(e[t]) ? e[t] : []).map((e) => ({
		item: nr(e),
		state: [
			"已入队",
			"未入队",
			"入队失败"
		][n]
	})));
}
function cr(e, t = {}) {
	let n = S(!1), r = S(!1), i = N([]), a = N(null), o = null, s = null, c = !1, l = j(() => a.value ? sr(a.value) : []), u = j(() => l.value.filter((e) => Number(e.item.task_id) > 0)), d = j(() => {
		let e = a.value;
		return e ? `C2A 重新导入：已入队 ${Number(e.queued_count ?? (Array.isArray(e.queued) ? e.queued.length : 0))} 个，未入队 ${Number(e.skipped_count ?? (Array.isArray(e.skipped) ? e.skipped.length : 0)) + Number(e.failed_count ?? (Array.isArray(e.failed) ? e.failed.length : 0))} 个` : "";
	});
	function f(t, a = null) {
		if (c) return !1;
		if (n.value) return e.notify("C2A 同步确认窗口不可用，请刷新页面后重试"), !1;
		let l = t.accountIds.map((e) => {
			if (!/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
			return Number(e);
		});
		return l.length ? (o = ir(t), i.value = Object.freeze([...l]), s = a, r.value = !1, n.value = !0, !0) : (e.notify("请先选择账号"), !1);
	}
	function p(e = "cancel", a = !1) {
		if (!n.value || r.value && !a) return !1;
		let c = s;
		return n.value = !1, i.value = [], o = null, s = null, t.closed?.(c, e), !0;
	}
	async function m(t, n) {
		try {
			await t();
		} catch (t) {
			e.notify(n + ar(t));
		}
	}
	function h(e) {
		a.value = ir(nr(e));
	}
	function _(t = u.value.map((e) => e.item)) {
		let n = t.length === 1 ? t[0] : null, r = n ? er(n) : null;
		return m(() => e.openTasks({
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
			d = nr(await e.request("/api/accounts/c2a/sync-bulk", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({ account_ids: t })
			}));
		} catch (t) {
			e.notify(`重新导入 C2A 失败：${ar(t)}。请检查后再次提交。`), r.value = !1, u?.(), e.selectionChanged?.(a);
			return;
		}
		let f = !1;
		try {
			let t = Number(d.skipped_count ?? (Array.isArray(d.skipped) ? d.skipped.length : 0)) + Number(d.failed_count ?? (Array.isArray(d.failed) ? d.failed.length : 0)), n = t ? or(d) : "";
			d.accepted ? (f = Number(d.queued_count ?? (Array.isArray(d.queued) ? d.queued.length : 0)) > 0, e.notify(`C2A 重新导入已入队 ${d.queued_count ?? (Array.isArray(d.queued) ? d.queued.length : 0)} 个，未入队 ${t} 个，请在任务中心查看结果${n}`)) : (e.notify(t ? `C2A 已重新导入 ${d.updated_count || 0} 个，跳过/失败 ${t} 个${n}` : `C2A 已重新导入 ${d.updated_count || 0} 个`), await m(() => e.refreshAccounts(a), "C2A 请求已处理，页面更新失败: "));
		} catch (t) {
			e.notify("C2A 请求已处理，回执更新失败: " + ar(t));
		} finally {
			r.value = !1;
			try {
				u?.();
			} finally {
				c || p(f ? "submitted" : "cancel", !0);
			}
		}
		f && !c && await m(() => tr({
			openTasks: e.openTasks,
			openTask: e.openTask
		}, {
			single: !1,
			type: "c2a_session_reimport",
			target: "",
			result: d
		}), "C2A 请求已处理，打开任务失败: ");
	}
	return g(() => {
		c = !0, p("cancel", !0);
	}), {
		isOpen: n,
		submitting: r,
		accountIds: i,
		result: a,
		receiptEntries: l,
		taskEntries: u,
		summary: d,
		open: f,
		close: p,
		submit: v,
		showResult: h,
		openTasks: _
	};
}
// src/features/accounts/useAccountEmailChange.ts
function lr(e) {
	return JSON.parse(JSON.stringify(e));
}
function ur(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(ur), Object.freeze(e)), e;
}
function dr(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function fr(e) {
	return e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败，请稍后重试";
}
function pr(e) {
	return [...new Set((Array.isArray(e?.accountIds) ? e.accountIds : []).map(Number).filter((e) => Number.isSafeInteger(e) && e > 0).map(String))];
}
function mr(e, t) {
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
function hr(e) {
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
function gr(e, t = {}) {
	let n = S(!1), r = S(0), i = S("single"), a = N(null), o = N(null), s = N([]), c = N([]), l = S(""), u = S("idle"), d = S(""), f = S(!1), p = j(() => u.value !== "ready" || !c.value.some((e) => e.enabled)), m = null, h = !1, _ = (e) => !h && m === e && r.value === e.generation && n.value;
	function v({ restoreFocus: e = !0 } = {}) {
		let i = m;
		i && (m = null, ++r.value, i.controller.abort(), n.value = !1, a.value = null, o.value = null, s.value = [], c.value = [], l.value = "", u.value = "idle", d.value = "", f.value = !1, t.closed?.(e, i.trigger, r.value));
	}
	async function y(n, r) {
		try {
			let t = dr(await e.request("/api/email-sources", { signal: n.controller.signal }));
			if (!_(n)) return;
			c.value = ur((Array.isArray(t.sources) ? t.sources : []).map((e) => {
				let t = dr(e);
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
			u.value = "failed", c.value = [], l.value = "", d.value = `邮箱来源读取失败：${fr(e)}`;
		}
		_(n) && t.sourcesReady?.(n.generation);
	}
	function b(e, p, g, _, b) {
		if (h) return !1;
		let x = ur(lr({
			..._,
			accountIds: p
		}));
		v({ restoreFocus: !1 });
		let S = {
			generation: ++r.value,
			mode: e,
			account: g,
			accountIds: ur([...p]),
			context: x,
			trigger: b,
			controller: new AbortController(),
			submitting: !1
		};
		return m = S, i.value = e, a.value = g, s.value = S.accountIds, o.value = x, n.value = !0, u.value = "loading", l.value = "", d.value = "", c.value = [], f.value = !1, t.opened?.(S.generation), y(S, String(g?.email_source || "").trim().toLowerCase()), !0;
	}
	function x(t, n, r = null) {
		let i = Number(t), a = String(i), o = n?.rowHints?.find((e) => String(e.id) === a);
		return !Number.isSafeInteger(i) || i <= 0 || !pr(n).includes(a) || !o ? (e.notify("账号详情暂不可用，请先刷新列表"), !1) : b("single", [a], ur({
			id: i,
			email: String(o.email || ""),
			email_source: String(o.email_source || "")
		}), n, r);
	}
	function C(t, n = null) {
		let r = pr(t);
		return r.length ? r.length > 500 ? (e.notify("单次最多换绑 500 个账号"), !1) : b("bulk", r, null, t, n) : (e.notify("请先选择账号"), !1);
	}
	function w(t, n) {
		try {
			Promise.resolve(t()).catch((t) => e.notify(n + fr(t)));
		} catch (t) {
			e.notify(n + fr(t));
		}
	}
	async function T() {
		let t = m;
		if (!t || !_(t) || t.submitting) return;
		let n = l.value;
		if (u.value !== "ready" || !n || !c.value.some((e) => e.value === n && e.enabled)) {
			d.value = "请选择新邮箱来源";
			return;
		}
		d.value = "", f.value = !0, t.submitting = !0;
		let r;
		try {
			r = dr(await e.request(t.mode === "bulk" ? "/api/accounts/email-change-bulk" : `/api/accounts/${t.account.id}/email-change`, {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify(t.mode === "bulk" ? {
					account_ids: t.accountIds.map(Number),
					email_source: n
				} : { email_source: n })
			}));
		} catch (t) {
			e.notify("换绑邮箱失败: " + fr(t));
			return;
		} finally {
			t.submitting = !1, _(t) && (f.value = !1);
		}
		let i = _(t);
		if (t.mode === "bulk") {
			let t = Number(r.started_count ?? (Array.isArray(r.started) ? r.started.length : 0)), n = Number(r.skipped_count ?? (Array.isArray(r.skipped) ? r.skipped.length : 0)) + Number(r.failed_count ?? (Array.isArray(r.failed) ? r.failed.length : 0)), i = n && hr(r) ? or(r) : "";
			e.notify(`批量换绑已入队 ${t} 个${n ? `，跳过 ${n} 个${i}` : ""}`);
		} else e.notify(String(r.message || `邮箱换绑已入队 · 任务 #${r.task_id || "-"}`));
		i && v({ restoreFocus: !1 }), w(() => e.refreshAccounts(t.context), "换绑已受理，刷新账号失败："), i && !h && !m && mr(r, t.mode) && w(() => tr({
			openTasks: e.openTasks,
			openTask: e.openTask
		}, {
			single: t.mode === "single",
			type: "email_change",
			target: t.mode === "single" ? t.account.email || String(t.account.id) : "",
			result: r
		}), "换绑已受理，打开任务失败：");
	}
	return g(() => {
		h = !0, v();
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
		sourceDisabled: p,
		error: d,
		submitting: f,
		openSingle: x,
		openBulk: C,
		close: v,
		submit: T
	};
}
// src/features/accounts/EmailChange.vue?vue&type=script&setup=true&lang.ts
var _r = [
	"aria-hidden",
	"data-account-id",
	"data-account-ids"
], vr = {
	class: "email-change-dialog",
	role: "document"
}, yr = { class: "email-change-head" }, br = { id: "emailChangeTitle" }, xr = { id: "emailChangeAccountLabel" }, Sr = {
	class: "email-change-field",
	for: "emailChangeSource"
}, Cr = ["disabled"], wr = { value: "" }, Tr = [
	"value",
	"disabled",
	"title",
	"data-reason"
], Er = ["hidden"], Dr = { class: "email-change-foot" }, Or = ["disabled"], kr = /* @__PURE__ */ n({
	__name: "EmailChange",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = S(), o = S(), l = S(), d = !1, f = null;
		function p() {
			let e = f;
			f = null, e?.isConnected && e.focus({ preventScroll: !0 });
		}
		let m = gr(r.deps, {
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
		}), { isOpen: g, account: _, accountIds: y, mode: x, sources: O, source: M, sourceStatus: N, sourceDisabled: P, error: F, submitting: L } = m, R = j(() => g.value && x.value === "bulk" ? "批量换绑邮箱" : "换绑邮箱"), B = j(() => g.value ? x.value === "bulk" ? `已选 ${y.value.length} 个账号 · 将按账号分别领取新邮箱` : `账号 #${_.value?.id} · 当前邮箱 ${_.value?.email || "-"}` : ""), V = j(() => N.value === "loading" ? "正在读取邮箱来源…" : N.value === "failed" ? "邮箱来源读取失败" : N.value === "ready" ? "请选择邮箱来源" : "打开弹窗后读取可用来源");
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
		async function K() {
			o.value?.setCustomValidity(""), !o.value?.checkValidity() || !M.value || P.value ? (o.value?.setCustomValidity("请选择新邮箱来源"), m.error.value = "请选择新邮箱来源", o.value?.reportValidity(), o.value?.focus()) : await m.submit();
		}
		function q(e) {
			if (!g.value) return;
			if (e.key === "Escape") {
				e.preventDefault(), G();
				return;
			}
			if (e.key !== "Tab") return;
			let t = Array.from(a.value?.querySelectorAll("button, select, [href], [tabindex]:not([tabindex=\"-1\"])") || []).filter((e) => !("disabled" in e && e.disabled) && !e.hidden), n = t[0], r = t.at(-1);
			e.shiftKey && document.activeElement === n ? (e.preventDefault(), r?.focus()) : !e.shiftKey && document.activeElement === r && (e.preventDefault(), n?.focus());
		}
		return document.addEventListener("keydown", q), D(() => {
			d = !0, document.removeEventListener("keydown", q), m.close();
		}), u(() => {
			r.deps.syncModalScrollLock(), p();
		}), n({
			openSingle: U,
			openBulk: W,
			close: G
		}), (e, t) => (i(), T(C, { to: "#accountEmailChangeHost" }, [E("div", {
			ref_key: "modal",
			ref: a,
			id: "emailChangeModal",
			class: A(["email-change-modal", { hidden: !I(g) }]),
			role: "dialog",
			"aria-modal": "true",
			"aria-hidden": !I(g),
			"aria-labelledby": "emailChangeTitle",
			"aria-describedby": "emailChangeNote",
			"data-account-id": I(g) && I(x) === "single" ? String(I(_)?.id) : "",
			"data-account-ids": I(g) && I(x) === "bulk" ? JSON.stringify(I(y).map(Number)) : "",
			onClick: t[3] ||= k((e) => G(), ["self"])
		}, [E("div", vr, [E("div", yr, [E("div", null, [
			t[4] ||= E("div", { class: "data-panel-kicker" }, "PROTOCOL OPERATION", -1),
			E("h2", br, w(R.value), 1),
			E("p", xr, w(B.value), 1)
		]), E("button", {
			ref_key: "closeButton",
			ref: l,
			id: "btnCloseEmailChange",
			type: "button",
			class: "account-detail-close",
			"aria-label": "关闭换绑邮箱",
			onClick: t[0] ||= (e) => G()
		}, "×", 512)]), E("form", {
			id: "emailChangeForm",
			class: "email-change-form",
			novalidate: "",
			onSubmit: k(K, ["prevent"])
		}, [
			E("label", Sr, [
				t[5] ||= E("span", null, "新邮箱来源", -1),
				s(E("select", {
					ref_key: "select",
					ref: o,
					id: "emailChangeSource",
					"onUpdate:modelValue": t[1] ||= (e) => h(M) ? M.value = e : null,
					name: "email_source",
					required: "",
					disabled: I(P),
					"aria-describedby": "emailChangeSourceHelp emailChangeSourceError"
				}, [E("option", wr, w(V.value), 1), (i(!0), z(b, null, c(I(O), (e, t) => (i(), z("option", {
					key: `${e.value}:${t}`,
					value: e.value,
					disabled: !e.enabled,
					title: e.reason,
					"data-reason": e.reason
				}, w(e.label) + w(e.enabled ? "" : "（不可用）"), 9, Tr))), 128))], 8, Cr), [[v, I(M)]]),
				t[6] ||= E("small", { id: "emailChangeSourceHelp" }, "系统会从所选邮箱池自动领取新地址，并读取新邮箱验证码。", -1),
				E("small", {
					id: "emailChangeSourceError",
					class: "email-change-error",
					role: "alert",
					hidden: !I(F)
				}, w(I(F)), 9, Er)
			]),
			t[7] ||= E("div", {
				id: "emailChangeNote",
				class: "email-change-note"
			}, "换绑、Recent Login 和验证码校验全部走协议任务，不会启动浏览器。成功写回后会自动创建一次协议查活任务刷新 AT。", -1),
			E("div", Dr, [E("button", {
				id: "btnCancelEmailChange",
				type: "button",
				class: "jobs-tb-btn",
				onClick: t[2] ||= (e) => G()
			}, "取消"), E("button", {
				id: "btnSubmitEmailChange",
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				disabled: I(L)
			}, w(I(L) ? "提交中…" : "开始换绑"), 9, Or)])
		], 32)])], 10, _r)]));
	}
}), Ar = { class: "c2a-reimport-confirm-head" }, jr = ["disabled"], Mr = { class: "c2a-reimport-confirm-body" }, Nr = { class: "c2a-reimport-confirm-scope" }, Pr = { id: "c2aReimportConfirmCountV2" }, Fr = ["hidden"], Ir = { class: "c2a-reimport-confirm-foot" }, Lr = ["disabled"], Rr = ["disabled"], zr = /* @__PURE__ */ n({
	__name: "C2aReimport",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = S(), o = !1, s = 0, c = 0, l;
		function u(e, t) {
			!o && e?.isConnected && typeof e.focus == "function" && (e.focus({ preventScroll: !0 }), l = requestAnimationFrame(() => {
				if (l = void 0, o || c !== t || d.isOpen.value) return;
				let n = e.closest("#accountsMoreActionsV2"), r = n?.open === !1 ? n.querySelector("summary") : e;
				r?.isConnected && r.focus({ preventScroll: !0 });
			}));
		}
		let d = cr({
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
		return D(() => {
			o = !0, ++c, l !== void 0 && cancelAnimationFrame(l), d.close("cancel", !0);
		}), n({
			open: h,
			close: g,
			submit: d.submit,
			showResult: d.showResult,
			openTasks: d.openTasks,
			isSubmitting: p
		}), (e, t) => (i(), T(C, { to: "#accountC2aConfirmHost" }, [E("dialog", {
			ref_key: "dialog",
			ref: a,
			onClose: _,
			onCancel: v,
			id: "c2aReimportConfirmModal",
			"aria-labelledby": "c2aReimportConfirmTitle",
			"aria-describedby": "c2aReimportConfirmDescription"
		}, [
			E("div", Ar, [t[3] ||= E("div", null, [
				E("p", { class: "c2a-reimport-confirm-kicker" }, "本地 AT · 远端账号同步"),
				E("h3", { id: "c2aReimportConfirmTitle" }, "批量同步到 C2A"),
				E("p", { id: "c2aReimportConfirmDescription" }, "查到唯一的同邮箱 C2A 账号时覆盖 AT；未找到时新建账号。")
			], -1), E("button", {
				type: "button",
				class: "c2a-reimport-confirm-close",
				id: "btnCloseC2aReimportV2",
				disabled: I(p),
				onClick: t[0] ||= (e) => g(),
				"aria-label": "关闭 C2A 同步确认窗口"
			}, "×", 8, jr)]),
			E("div", Mr, [
				E("p", Nr, [
					t[4] ||= B("将为 ", -1),
					E("strong", Pr, w(I(m).length), 1),
					t[5] ||= B(" 个已选账号创建同步任务。", -1)
				]),
				t[6] ||= E("section", {
					class: "c2a-reimport-confirm-note",
					"aria-labelledby": "c2aReimportConfirmScopeTitle"
				}, [E("h4", { id: "c2aReimportConfirmScopeTitle" }, "更新范围"), E("ul", null, [E("li", null, "任务执行时读取本地保存的当前 AT；不会刷新本地 AT，也不会重新登录。"), E("li", null, "按完整邮箱匹配 C2A 账号：唯一匹配时覆盖 AT，未找到时新建；同邮箱存在多条账号时不执行覆盖。")])], -1),
				t[7] ||= E("section", {
					class: "c2a-reimport-confirm-note",
					"aria-labelledby": "c2aReimportConfirmSafetyTitle"
				}, [E("h4", { id: "c2aReimportConfirmSafetyTitle" }, "提交安全条件"), E("p", null, "任务写入前会确认 C2A 的“自动移除异常账号”和“自动移除限流账号”都已关闭；无法确认或任一开关开启时，不会发送更新。执行期间请保持两个开关关闭。")], -1),
				t[8] ||= E("section", {
					class: "c2a-reimport-confirm-note c2a-reimport-confirm-note--warning",
					"aria-labelledby": "c2aReimportConfirmSideEffectTitle"
				}, [E("h4", { id: "c2aReimportConfirmSideEffectTitle" }, "C2A 端状态可能变化"), E("p", null, "当前 C2A 通用更新接口会按自身规则清除凭据错误。AT 更新确认后，异常账号可能恢复正常；最终以 C2A 状态和任务回执为准。")], -1),
				E("p", {
					class: "c2a-reimport-confirm-status",
					id: "c2aReimportConfirmStatusV2",
					role: "status",
					"aria-live": "polite",
					"aria-atomic": "true",
					hidden: !I(p)
				}, w(I(p) ? "正在创建 C2A 同步任务…" : ""), 9, Fr)
			]),
			E("div", Ir, [E("button", {
				type: "button",
				class: "jobs-tb-btn",
				id: "btnCancelC2aReimportV2",
				disabled: I(p),
				onClick: t[1] ||= (e) => g()
			}, "取消", 8, Lr), E("button", {
				type: "button",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				id: "btnConfirmC2aReimportV2",
				disabled: I(p),
				onClick: t[2] ||= (...e) => I(d).submit && I(d).submit(...e)
			}, w(I(p) ? "正在提交…" : "提交并入队"), 9, Rr)])
		], 544)]));
	}
}), Br = ["hidden"], Vr = [
	"data-registration-retry-result",
	"data-registration-retry-task-id",
	"data-registration-retry-run-id",
	"onClick"
], Hr = /* @__PURE__ */ n({
	__name: "RegistrationRetryReceipt",
	props: { notify: { type: Function } },
	setup(e, { expose: t }) {
		let n = e, r = N(null), a = S(0), o = !1;
		function s(e) {
			return Array.isArray(e) ? Object.freeze(e.map(s)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, s(t)]))) : e;
		}
		let l = j(() => Array.isArray(r.value?.result.started) ? r.value.result.started : []), u = j(() => Array.isArray(r.value?.result.reused) ? r.value.result.reused : []), d = j(() => Array.isArray(r.value?.result.skipped) ? r.value.result.skipped : []), f = j(() => [...l.value, ...u.value]), p = (e) => e.operation_task_id || e.task_id, m = (e) => p(e) ? e.operation_run_id || e.run_id : void 0, h = (e) => p(e) || e.job_id;
		function g(e, t, n) {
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
		return D(() => {
			o = !0, r.value = null;
		}), t({
			showResult: g,
			openTasks: v
		}), (e, t) => (i(), T(C, { to: "#accountRegistrationReceiptHost" }, [E("div", {
			id: "accountRegistrationRetryResultV2",
			class: "column-filter-summary account-search-summary",
			hidden: !f.value.length && !d.value.length
		}, [f.value.length ? (i(), z("button", {
			key: 0,
			type: "button",
			class: "jobs-tb-btn",
			"data-registration-retry-tasks": "",
			onClick: t[0] ||= (e) => v()
		}, "打开任务中心")) : _("", !0), f.value.length || d.value.length ? (i(), z("details", { key: a.value }, [E("summary", null, "查看注册重跑" + w(d.value.length ? "任务及跳过原因" : "任务"), 1), E("ul", null, [(i(!0), z(b, null, c(f.value, (e, t) => (i(), z("li", { key: `task-${t}` }, [B("账号 #" + w(e.account_id) + " · " + w(t < l.value.length ? "已创建" : "进行中") + " ", 1), E("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-registration-retry-result": t,
			"data-registration-retry-task-id": p(e) || void 0,
			"data-registration-retry-run-id": m(e) || void 0,
			onClick: (t) => v([e])
		}, "查看任务" + w(h(e) ? ` #${h(e)}` : ""), 9, Vr)]))), 128)), (i(!0), z(b, null, c(d.value, (e, t) => (i(), z("li", { key: `skipped-${t}` }, "账号 #" + w(e.account_id) + " · " + w(e.reason || e.error || "当前不可重跑"), 1))), 128))])])) : _("", !0)], 8, Br)]));
	}
}), Ur = {
	key: 0,
	class: "ac-operation-receipts",
	open: ""
}, Wr = { class: "ac-operation-receipt-list" }, Gr = { class: "ac-operation-receipt-row" }, Kr = { role: "status" }, qr = ["disabled", "onClick"], Jr = ["onClick"], Yr = {
	key: 0,
	class: "ac-operation-receipt-row"
}, Xr = ["onClick"], Zr = /*#__PURE__*/ L(/* @__PURE__ */ n({
	__name: "AccountOperationReceipts",
	props: { receipts: {} },
	setup(e) {
		let t = e, n = j(() => t.receipts.entries.value), r = new Intl.DateTimeFormat("zh-CN", {
			month: "numeric",
			day: "numeric",
			hour: "2-digit",
			minute: "2-digit",
			second: "2-digit"
		});
		return (t, a) => n.value.length ? (i(), z("details", Ur, [E("summary", null, w(n.value.length) + " 次提交需核对回执", 1), E("ul", Wr, [(i(!0), z(b, null, c(n.value, (t) => (i(), z("li", { key: t.key }, [E("div", Gr, [
			E("strong", null, w(t.label) + " · " + w(t.count) + " 个账号 · " + w(I(r).format(t.submittedAt)), 1),
			E("span", Kr, w(t.message), 1),
			E("button", {
				class: "ac-button",
				type: "button",
				disabled: t.loading,
				onClick: (n) => e.receipts.lookup(t.key)
			}, w(t.loading ? "查询中…" : "查询回执"), 9, qr),
			E("button", {
				class: "ac-link",
				type: "button",
				onClick: (n) => e.receipts.dismiss(t.key)
			}, "移除此提示", 8, Jr)
		]), t.items.length ? (i(), z("div", Yr, [(i(!0), z(b, null, c(t.items, (t) => (i(), z("button", {
			key: `${t.task_id}:${t.run_id}`,
			class: "ac-link",
			type: "button",
			onClick: (n) => e.receipts.open(t)
		}, [B(" 任务 #" + w(t.task_id), 1), t.run_id ? (i(), z(b, { key: 0 }, [B(" · 执行 #" + w(t.run_id), 1)], 64)) : _("", !0)], 8, Xr))), 128))])) : _("", !0)]))), 128))])])) : _("", !0);
	}
}), [["__scopeId", "data-v-216648e7"]]), Qr = ["aria-busy"], $r = { class: "ac-import-dialog__head" }, ei = ["disabled"], ti = { class: "ac-import-dialog__body" }, ni = {
	key: 0,
	class: "ac-import-dialog__error",
	role: "alert"
}, ri = { class: "ac-import-dialog__field" }, ii = ["value", "disabled"], ai = {
	key: 1,
	class: "ac-import-dialog__result",
	"aria-label": "逐行导入结果"
}, oi = { class: "ac-import-dialog__rows" }, si = {
	key: 0,
	class: "ac-import-dialog__reason"
}, ci = { class: "ac-import-dialog__foot" }, li = ["disabled"], ui = ["disabled"], di = /* @__PURE__ */ n({
	__name: "AccountManualImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, n = S();
		ge(n, () => t.owner.state.open, () => t.active);
		let r = {
			imported: "已导入",
			duplicate: "已跳过",
			invalid: "无效"
		}, a = (e) => `is-${e}`, o = (e) => r[e.status] || e.status;
		function s() {
			t.owner.state.busy || t.owner.close();
		}
		return (t, r) => (i(), z(b, null, [E("button", {
			id: "btnOpenAccountImport",
			type: "button",
			class: "ac-button ac-button--primary ac-import-entry",
			onClick: r[0] ||= (...t) => e.owner.open && e.owner.open(...t)
		}, "批量导入账号"), E("dialog", {
			ref_key: "dialog",
			ref: n,
			class: "ac-import-dialog",
			"aria-labelledby": "accountManualImportTitle",
			"aria-describedby": "accountManualImportDescription",
			"aria-busy": e.owner.state.busy,
			onCancel: k(s, ["prevent"]),
			onClick: r[5] ||= (e) => e.target === n.value && s()
		}, [
			E("div", $r, [r[6] ||= E("div", null, [E("h2", { id: "accountManualImportTitle" }, "批量导入账号"), E("p", { id: "accountManualImportDescription" }, "每行一条：邮箱----密码----2FA密钥[----邮箱取码链接]")], -1), E("button", {
				id: "btnCloseAccountImport",
				type: "button",
				class: "ac-button",
				disabled: e.owner.state.busy,
				onClick: r[1] ||= (...t) => e.owner.close && e.owner.close(...t)
			}, "关闭", 8, ei)]),
			E("div", ti, [
				r[8] ||= E("p", { class: "ac-import-dialog__hint" }, "前三项必填；缺少邮箱取码链接的行会标记为邮箱失效。已有账号和批内重复会跳过。", -1),
				e.owner.state.error ? (i(), z("p", ni, w(e.owner.state.error), 1)) : _("", !0),
				E("label", ri, [r[7] ||= E("span", null, "账号内容", -1), E("textarea", {
					"aria-label": "账号内容",
					value: e.owner.state.text,
					disabled: e.owner.state.busy,
					placeholder: "邮箱----密码----2FA密钥----邮箱取码链接",
					autocomplete: "off",
					spellcheck: "false",
					onInput: r[2] ||= (t) => e.owner.update(t.target.value)
				}, null, 40, ii)]),
				e.owner.state.result?.rows.length ? (i(), z("section", ai, [E("ul", oi, [(i(!0), z(b, null, c(e.owner.state.result.rows, (e) => (i(), z("li", { key: `${e.line}-${e.status}` }, [
					E("span", { class: A(["ac-import-dialog__status", a(e.status)]) }, w(o(e)), 3),
					E("span", null, "第 " + w(e.line) + " 行", 1),
					e.reason ? (i(), z("span", si, w(e.reason), 1)) : _("", !0)
				]))), 128))])])) : _("", !0)
			]),
			E("div", ci, [E("button", {
				type: "button",
				class: "ac-button",
				disabled: e.owner.state.busy,
				onClick: r[3] ||= (...t) => e.owner.close && e.owner.close(...t)
			}, "取消", 8, li), E("button", {
				id: "btnSubmitAccountImport",
				type: "button",
				class: "ac-button ac-button--primary",
				disabled: e.owner.state.busy || !e.owner.state.text.trim(),
				onClick: r[4] ||= (...t) => e.owner.submit && e.owner.submit(...t)
			}, w(e.owner.state.busy ? "导入中…" : "导入账号"), 9, ui)])
		], 40, Qr)], 64));
	}
});
// src/features/accounts/useAccountManualImport.ts
function fi(e, t) {
	let n = f({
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
	function p() {
		i = !0, u();
	}
	return {
		state: n,
		update: s,
		submit: c,
		open: l,
		close: u,
		setActive: d,
		dispose: p
	};
}
// src/features/accounts/AccountsPageShell.vue?vue&type=script&setup=true&lang.ts
var pi = {
	key: 0,
	class: "ac-team-target-banner",
	role: "region",
	"aria-label": "Team 候选选人"
}, mi = { class: "ac-team-target-banner__info" }, hi = { class: "ac-team-target-banner__actions" }, gi = ["disabled"], _i = ["disabled"], vi = { class: "ac-actions-row" }, yi = /* @__PURE__ */ n({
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
		inspectionDependencies: {},
		emailChangeDependencies: {},
		c2aDependencies: {},
		initialCapabilities: {}
	},
	setup(e, { expose: t }) {
		let n = e, r = S(), o = S(), s = S(), c = S(), l = S(), u = S(), d = S(), f = N(), p = N(n.initialCapabilities), h = S(0), g = N({}), v = S(null), y = S(!1), x = fi({ importAccounts: async (e) => {
			if (!n.api.importAccounts) throw Error("账号导入接口尚未就绪，请刷新页面后重试");
			return n.api.importAccounts(e);
		} }, {
			refresh: () => P().refreshForImport(),
			notify: (e, t) => n.callbacks.notify?.(e, t)
		}), C = !1, O = 0, k;
		function A() {
			++O, k?.abort(), k = void 0, y.value = !1;
		}
		function M() {
			A(), v.value = null;
		}
		function P() {
			if (!r.value) throw Error("账号列表正在加载，请稍后重试");
			return r.value;
		}
		async function F() {
			if (!v.value || y.value) return;
			let e = P().getActionContext();
			if (!e.accountIds.length) {
				n.callbacks.notify?.("请先选择账号");
				return;
			}
			let t = v.value.team_id, r = window.TeamsPage;
			r?.openJoinFromAccounts ? (M(), await r.openJoinFromAccounts({
				mode: "explicit",
				accountIds: [...e.accountIds],
				expectedEmails: { ...e.expectedEmails },
				targetTeamId: t
			})) : n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
		}
		async function L() {
			if (!C || !v.value || (f.value?.total || 0) < 1 || y.value) return;
			let e = window.TeamsPage;
			if (!e?.openJoinFromAccounts) {
				n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
				return;
			}
			let t = v.value.team_id, r = ++O, i = new AbortController();
			k = i, y.value = !0;
			let a = () => r === O && k === i && C && !i.signal.aborted;
			try {
				let n = P().getActionContext(), r = await V.freezeAccountSelection(t, n.querySnapshot, i.signal);
				if (!a() || v.value?.team_id !== t) return;
				v.value = null, await e.openJoinFromAccounts({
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
				r === O && (k = void 0, y.value = !1);
			}
		}
		function R() {
			let e = v.value?.team_id;
			M(), e && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: e,
				section: "members"
			});
		}
		function H(e) {
			if (!e.accountIds.length) {
				n.callbacks.notify?.("请先选择账号");
				return;
			}
			let t = v.value?.team_id || null;
			t && M();
			let r = window.TeamsPage;
			r?.openJoinFromAccounts ? r.openJoinFromAccounts({
				mode: "explicit",
				accountIds: [...e.accountIds],
				expectedEmails: { ...e.expectedEmails },
				targetTeamId: t
			}) : n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
		}
		let U = j(() => {
			h.value;
			let e = r.value?.getActionContext(), t = e?.archived === "all", i = e ? Object.fromEntries(Te(t).map((t) => [t.action, n.actions.isPending(t.action, e)])) : {};
			return i.reimportSelectedC2a = l.value?.isSubmitting === !0, {
				selectedCount: f.value?.selectedIds.length || 0,
				archived: f.value?.archived === "only",
				mixedArchive: t,
				pending: i,
				labels: g.value
			};
		});
		async function W(e, t, r = null) {
			let i = n.actions.isSupported(e) ? n.actions.invoke(e, t, r) : n.callbacks.invoke(e, t, r);
			++h.value;
			try {
				await i;
			} finally {
				++h.value;
			}
		}
		let G = {
			...n.callbacks,
			invoke: W,
			onStateChange: (e) => {
				f.value = e, n.callbacks.onStateChange?.(e);
			},
			openDetail: (e, t, n, r) => {
				o.value ? o.value.open(e, t, n, r) : n.release();
			},
			closeConsumers: (e = !0) => {
				o.value?.close(e), n.callbacks.closeConsumers?.(e);
			}
		}, K = {
			notify: (e) => n.callbacks.notify?.(e),
			syncModalScrollLock: () => n.syncModalScrollLock()
		};
		return D(() => {
			C = !1, A(), x.dispose(), n.actions.dispose();
		}), t({
			setVisible: (e) => {
				C = e, e || A(), x.setActive(e), n.actions.setVisible(e), P().setVisible(e);
			},
			setArchived: (e) => P().setArchived(e),
			setAccountView: (e) => P().setViewScope(e),
			enterTeamCandidateMode: (e) => {
				A(), v.value = {
					team_id: String(e.team_id),
					effective_name: String(e.effective_name || "")
				};
			},
			clearTeamCandidateMode: M,
			openTeamJoin: H,
			refresh: () => P().refresh(),
			pollStatuses: () => P().pollStatuses(),
			getAccountSelectionSnapshot: (...e) => P().getAccountSelectionSnapshot(...e),
			getActionContext: (...e) => P().getActionContext(...e),
			getRowSnapshot: (e) => P().getRowSnapshot(e),
			openPlanDetailsConsumer: (e) => P().openPlanDetailsConsumer(e),
			removeAcknowledgedSelection: (e) => P().removeAcknowledgedSelection(e),
			clearSelection: () => P().clearSelection(),
			setPage: (e) => P().setPage(e),
			setSize: (e) => P().setSize(e),
			updateQuery: (...e) => P().updateQuery(...e),
			updateFilters: (...e) => P().updateFilters(...e),
			resetFilters: () => P().resetFilters(),
			resetColumns: () => P().resetColumns(),
			openDetail: (e, t = null) => P().openDetail(e, t),
			closeDetail: (e = !0) => o.value?.close(e),
			isActionSupported: (e) => n.actions.isSupported(e),
			isActionPending: (e) => n.actions.isPending(e, P().getActionContext()),
			invokeAction: W,
			syncToolbarPending: () => {
				++h.value;
			},
			setToolbarBusyLabel: (e, t) => {
				let n = { ...g.value };
				t ? n[e] = t : delete n[e], g.value = n;
			},
			closeMoreMenus: () => P().closeMoreMenus(),
			setCapabilities: (e) => {
				p.value = e;
			},
			refreshQuickActions: () => u.value?.refreshQuickActions(),
			showRegistrationResult: (e, t, n) => d.value?.showResult(e, t, n),
			openInspectionStart: (e, t = null) => s.value?.openStart(e, t),
			openInspectionHistory: (e = null) => s.value?.openHistory(e),
			openInspectionFailures: (e, t = null) => s.value?.openFailures(e, t),
			closeInspection: (e) => s.value?.close(e),
			refreshInspectionHistory: () => s.value?.refreshHistory(),
			refreshInspectionFailures: () => s.value?.refreshFailures(),
			changeInspectionPage: (e) => s.value?.changeHistoryPage(e),
			changeInspectionFailuresPage: (e) => s.value?.changeFailuresPage(e),
			stopInspection: (e) => s.value?.stop(e),
			openEmailChange: (e, t, n = null) => c.value?.openSingle(e, t, n),
			openBulkEmailChange: (e, t = null) => c.value?.openBulk(e, t),
			closeEmailChange: (e = {}) => c.value?.close(e),
			openC2a: (e, t = null) => l.value?.open(e, t),
			closeC2a: (e = "cancel", t = {}) => l.value?.close(e, t),
			submitC2a: () => l.value?.submit(),
			showC2aResult: (e) => l.value?.showResult(e),
			openC2aTasks: (e) => l.value?.openTasks(e)
		}), (t, n) => (i(), z(b, null, [
			m(rn, {
				ref_key: "list",
				ref: r,
				adapter: e.adapter,
				api: e.api,
				presentation: e.presentation,
				callbacks: G
			}, {
				banner: a(() => [v.value && f.value?.visible ? (i(), z("div", pi, [E("div", mi, [E("span", null, [
					n[0] ||= B("正在为工作区【", -1),
					E("strong", null, w(v.value.effective_name || `#${v.value.team_id}`), 1),
					n[1] ||= B("】挑选候选账号 · 当前已勾选 ", -1),
					E("strong", null, w(U.value.selectedCount), 1),
					n[2] ||= B(" 个", -1)
				])]), E("div", hi, [
					E("button", {
						type: "button",
						class: "ac-button",
						disabled: U.value.selectedCount < 1 || y.value,
						onClick: F
					}, " 已选账号下一步 (" + w(U.value.selectedCount) + ") ", 9, gi),
					E("button", {
						type: "button",
						class: "ac-button",
						disabled: (f.value?.total || 0) < 1 || y.value,
						onClick: L
					}, w(y.value ? "正在固定名单…" : `按当前筛选结果全量加入 (${f.value?.total || 0})`), 9, _i),
					E("button", {
						type: "button",
						class: "ac-link",
						onClick: R
					}, " 退出选人并返回 Team ")
				])])) : _("", !0)]),
				actions: a(() => [E("div", vi, [m(Le, {
					ref_key: "toolbar",
					ref: u,
					state: U.value,
					capabilities: p.value,
					"get-context": () => P().getActionContext(),
					invoke: W,
					notify: G.notify,
					"on-clear-selection": () => P().clearSelection()
				}, null, 8, [
					"state",
					"capabilities",
					"get-context",
					"notify",
					"on-clear-selection"
				]), m(di, {
					owner: I(x),
					active: I(C)
				}, null, 8, ["owner", "active"])])]),
				feedback: a(() => [e.actions.receipts ? (i(), T(Zr, {
					key: 0,
					receipts: e.actions.receipts
				}, null, 8, ["receipts"])) : _("", !0)]),
				_: 1
			}, 8, [
				"adapter",
				"api",
				"presentation"
			]),
			m(gn, {
				ref_key: "drawer",
				ref: o,
				api: e.detailApi,
				presentation: e.detailPresentation,
				callbacks: K
			}, null, 8, ["api", "presentation"]),
			m($n, {
				ref_key: "inspection",
				ref: s,
				deps: e.inspectionDependencies
			}, null, 8, ["deps"]),
			m(kr, {
				ref_key: "emailChange",
				ref: c,
				deps: e.emailChangeDependencies
			}, null, 8, ["deps"]),
			m(zr, {
				ref_key: "c2a",
				ref: l,
				deps: e.c2aDependencies
			}, null, 8, ["deps"]),
			m(Hr, {
				ref_key: "registrationReceipt",
				ref: d,
				notify: G.notify
			}, null, 8, ["notify"])
		], 64));
	}
});
// src/api/accounts.ts
function bi(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function xi(e, t) {
	return typeof e == "number" && Number.isSafeInteger(e) && e >= t;
}
function Si(e) {
	return bi(e) && e.ok === !0 && Array.isArray(e.items) && xi(e.total, 0) && xi(e.page, 1) && xi(e.page_size, 1) && xi(e.offset, 0) && xi(e.limit, 1) && typeof e.revision == "string";
}
function Ci() {
	throw new pe("账号查询返回了无效的响应，请刷新后重试。", 200, "account_response_invalid");
}
function wi(e) {
	return bi(e) && e.ok === !0 && xi(e.imported_count, 0) && xi(e.duplicate_count, 0) && xi(e.invalid_count, 0) && Array.isArray(e.rows) && e.rows.every((e) => bi(e) && xi(e.line, 1) && (e.status === "imported" || e.status === "duplicate" || e.status === "invalid") && typeof e.reason == "string");
}
function Ti() {
	throw new pe("账号导入返回了无效的响应，请重试。", 200, "account_import_response_invalid");
}
function Ei(e) {
	return {
		async list(t, n, r, i, a) {
			let o = e.toLegacy(t, {
				paged: "1",
				page: n,
				page_size: r
			});
			a?.includeFacets === !1 && o.set("include_facets", "0");
			let s = await Z(`/api/accounts?${o}`, { signal: i });
			return Si(s) && s.compact === !0 && bi(s.facets) && Array.isArray(s.search_terms) || Ci(), s;
		},
		async statuses(t, n, r, i) {
			let a = e.toLegacy(t, {
				paged: "1",
				page: n,
				page_size: r
			});
			a.set("compact", "1");
			let o = await Z(`/api/accounts/plan-check-status?${a}`, { signal: i });
			return Si(o) && bi(o.queue) && Array.isArray(o.status_fields) && o.status_fields.every((e) => typeof e == "string") || Ci(), o;
		},
		async planDetails(e, t) {
			if (!/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
			let n = await Z(`/api/accounts/${encodeURIComponent(e)}/plan-details`, { signal: t });
			return bi(n) && n.ok === !0 && bi(n.item) && Object.hasOwn(n.item, "account_promotions") && Object.hasOwn(n.item, "promotion_query_snapshot") && Array.isArray(n.item.plan_check_country_results) || Ci(), n;
		},
		async importAccounts(e) {
			let t = await Z("/api/accounts/import", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({ text: e })
			});
			return wi(t) || Ti(), t;
		}
	};
}
// src/api/accountDetail.ts
function Di() {
	return { async roxyProfile(e, t) {
		if (!/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
		let n = await Z(`/api/accounts/${encodeURIComponent(e)}/roxy-profile`, { signal: t });
		if (!n || typeof n != "object" || Array.isArray(n) || !("ok" in n) || n.ok !== !0 || !("profile_id" in n) || n.profile_id !== null && typeof n.profile_id != "string" || !("window_name" in n) || n.window_name !== null && typeof n.window_name != "string") throw new pe("账号详情返回了无效的响应，请重新打开详情重试。", 200, "account_response_invalid");
		return {
			ok: !0,
			profile_id: n.profile_id,
			window_name: n.window_name
		};
	} };
}
// src/features/accounts/operationReceipts.ts
var Oi = "X-Account-Request-Key", ki = "turb_account_operation_receipts", Ai = /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})$/, ji = 1e4;
function Mi() {
	try {
		let e = JSON.parse(sessionStorage.getItem(ki) || "[]");
		return Array.isArray(e) ? e.filter((e) => e && typeof e == "object" && typeof e.key == "string" && Ai.test(e.key) && typeof e.label == "string" && Number.isSafeInteger(e.count) && e.count > 0 && Number.isSafeInteger(e.submittedAt) && e.submittedAt > 0) : [];
	} catch {
		return [];
	}
}
function Ni(e) {
	try {
		sessionStorage.setItem(ki, JSON.stringify(e));
	} catch {}
}
function Pi(e) {
	return {
		...e,
		items: [],
		message: "受理结果未确认，可能已入队。",
		loading: !1
	};
}
function Fi(t, n) {
	let r = N(Mi().map(Pi)), i = (e, t) => {
		r.value = r.value.map((n) => n.key === e ? {
			...n,
			...t
		} : n);
	};
	function a(e) {
		r.value = r.value.filter((t) => t.key !== e), Ni(Mi().filter((t) => t.key !== e));
	}
	async function o(e, n, i) {
		let o = crypto.randomUUID?.() ?? Array.from(crypto.getRandomValues(/* @__PURE__ */ new Uint8Array(16)), (e) => e.toString(16).padStart(2, "0")).join(""), s = {
			key: o,
			label: e,
			count: n,
			submittedAt: t.now().getTime()
		};
		Ni([s, ...Mi()]);
		let c;
		try {
			let e = new Promise((e, t) => {
				c = setTimeout(() => t(/* @__PURE__ */ Error("等待受理超时")), ji);
			}), t = await Promise.race([i(o), e]);
			return a(o), t;
		} catch (n) {
			if (n instanceof pe && (n.unavailableFeature || n.status >= 400 && n.status < 500 && n.status !== 408)) throw a(o), n;
			r.value = [Pi(s), ...r.value];
			let i = n instanceof pe ? `。${n.message}` : "";
			t.notify(`${e}受理结果未确认，可在账号页查询回执${i}`);
			return;
		} finally {
			clearTimeout(c);
		}
	}
	async function s(e) {
		let n = r.value.find((t) => t.key === e);
		if (n && !n.loading) {
			i(e, { loading: !0 });
			try {
				let n = await t.request("/api/accounts/operation-receipt", {
					method: "GET",
					cache: "no-store",
					headers: { [Oi]: e }
				});
				if (n?.ok !== !0 || typeof n.found != "boolean" || !Array.isArray(n.items) || n.found !== n.items.length > 0) throw Error("回执格式无效");
				let r = n.items.map((e) => ({
					task_id: me(e.task_id),
					run_id: he(e.run_id)
				}));
				i(e, {
					items: r,
					message: r.length ? `当前查到 ${r.length} 条任务回执` : "暂未查到任务回执，原请求可能仍在处理中。"
				});
			} catch (t) {
				i(e, { message: `回执查询失败：${t instanceof Error ? t.message : "请稍后再查"}` });
			} finally {
				i(e, { loading: !1 });
			}
		}
	}
	async function c(e) {
		try {
			await n(e.task_id, e.run_id);
		} catch (e) {
			t.notify(`打开任务失败：${e instanceof Error ? e.message : "请稍后重试"}`);
		}
	}
	return {
		submit: o,
		view: {
			entries: e(r),
			lookup: s,
			open: c,
			dismiss: a
		}
	};
}
// src/features/accounts/queuedActions.ts
var Ii = {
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
	},
	"extract-link": {
		kind: "extract",
		single: !0,
		error: "提链失败: "
	},
	extractSelectedLinks: {
		kind: "extract",
		single: !1,
		error: "批量提链失败: "
	}
}, Li = {
	plan: "plan_check",
	live: "live_check",
	token: "token_refresh",
	mail: "deactivation_mail",
	extract: "extract_link"
}, Ri = {
	plan: "查套餐",
	live: "查活",
	token: "刷新 AT",
	mail: "封号邮件扫描"
}, zi = (e) => Object.prototype.hasOwnProperty.call(Ii, e), Bi = (e) => e instanceof Error ? e.message : "请求失败，请稍后重试。";
function Vi(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function Hi(e) {
	if (e == null) return [];
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	return e.map((e) => {
		if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
		return e;
	});
}
function $(e) {
	let t = Number(e || 0);
	if (!Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function Ui(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return [...new Set(e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
		return Number(e);
	}))];
}
function Wi(e) {
	return Array.isArray(e) ? Object.freeze(e.map(Wi)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, Wi(t)]))) : e;
}
function Gi(e, t) {
	return Wi({
		accountIds: t.map(String),
		expectedEmails: { ...e.expectedEmails },
		querySnapshot: e.querySnapshot,
		archived: e.archived,
		rowHints: []
	});
}
function Ki(e) {
	let t = [...Hi(e.skipped), ...Hi(e.failed)].map((e) => String(e.reason || e.error || "").replace(/\s+/g, " ").trim()).filter(Boolean);
	return t.length ? `；${t.slice(0, 3).map((e) => e.length > 80 ? `${e.slice(0, 80)}…` : e).join("；")}${t.length > 3 ? `；另有 ${t.length - 3} 条原因` : ""}` : "";
}
function qi(e, t) {
	let n = e.rowHints.find((e) => String(e.id) === String(t));
	return String(n?.email || e.expectedEmails[String(t)] || "").trim() || String(t);
}
function Ji(e) {
	return Array.isArray(e) ? e.length : 0;
}
function Yi(e, t) {
	let n = Ji(e.started) + Ji(e.queued) + Ji(e.reused), r = $(e.started_count) + $(e.queued_count) + $(e.reused_count);
	return n > 0 || r > 0 || t && (e.accepted === !0 || e.started === !0);
}
function Xi(e) {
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
function Zi(e) {
	let t = String(e.plus_promo_kind || "").trim().toLowerCase();
	if ([
		"free_trial",
		"discount",
		"other_promo",
		"none",
		"unknown"
	].includes(t)) return t;
	let n = e.plus_promo_discount_percentage ?? e.plus_trial_discount_percentage, r = n == null || n === "" ? NaN : Number(n), i = String(e.plus_promo_campaign_id || e.plus_trial_campaign_id || "").trim().toLowerCase(), a = [
		i,
		e.plus_promo_title || e.plus_trial_title,
		e.plus_promo_promotion_type,
		e.plus_promo_promotion_type_label || e.plus_trial_promotion_type_label
	].join(" ").toLowerCase();
	return r === 100 ? "free_trial" : Number.isFinite(r) && r > 0 && r < 100 || a.includes("pct-off") || a.includes("discount") || a.includes("% off") ? "discount" : a.includes("free trial") || i.includes("-free") || i.includes("trial") ? "free_trial" : a.trim() ? "other_promo" : e.plus_discount_eligible === !0 ? "discount" : e.plus_promo_eligible === !0 || e.plus_trial_eligible === !0 ? "unknown" : "none";
}
function Qi(e, t) {
	let n = /* @__PURE__ */ new Set(), r = /* @__PURE__ */ new Set(), i = Fi(e, t.openReceiptTask ?? t.openAccountTaskLog), a, o = !0, s = !1, c = 0, l = (e, t) => Ii[e]?.single ? JSON.stringify([e, ...t.map(String)]) : e, u = (e) => !s && o && e === c && t.isOwnerActive();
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
		try {
			for (await t.refresh(n); o.targets.size && await f(r);) {
				let e = [...o.targets];
				if (await t.refresh(n), !u(r)) return;
				for (let n of e) {
					let e = n.ids.map((e) => t.getRowSnapshot(String(e))).filter((e) => e != null), r = e.length > 0 && e.every((e) => !["queued", "running"].includes(String(e.deactivation_mail_scan_status || "")));
					(++n.attempts >= 30 || r) && o.targets.delete(n);
				}
			}
		} finally {
			a === o && (a = void 0);
		}
	}
	async function m(t, n = () => !0) {
		try {
			n() && await t();
		} catch (t) {
			n() && e.notify(`请求已处理，但页面更新失败: ${Bi(t)}`);
		}
	}
	async function h(r, a, d = null) {
		if (!zi(r)) throw Error(`未支持的账号动作：${r}`);
		if (s || !o || e.canInvoke?.(r, d) === !1) return;
		let f = Ii[r], h, g, _ = c, v = () => u(_);
		try {
			let o = Ui(a);
			if (!o.length) {
				e.notify("请先选择账号");
				return;
			}
			if (f.single && o.length !== 1) throw Error("此操作只能选择一个账号");
			let s = o.length === 1 ? qi(a, o[0]) : "";
			if (h = l(r, o), n.has(h)) {
				h = void 0;
				return;
			}
			n.add(h);
			let c = Gi(a, o), u = (t) => {
				g = e.beginBusy?.(r, d, t) || void 0;
			}, y = async (t, n, r) => {
				let i = {}, a = { method: "POST" };
				r && (i[Oi] = r), n !== void 0 && (i["Content-Type"] = "application/json", a.body = JSON.stringify(n)), (r || n !== void 0) && (a.headers = i);
				let o = Vi(await e.request(t, a));
				if (r && o.ok !== !0) throw Error("服务端响应格式无效");
				return o;
			}, b = (e, t, n) => i.submit(Ri[e], o.length, (e) => y(t, n, e));
			if (f.kind === "plan") {
				u("查询中…");
				let n;
				try {
					n = await b("plan", f.single ? "/api/accounts/check-plan" : "/api/accounts/check-plan-bulk", f.single ? { account_id: o[0] } : { account_ids: o });
				} catch (n) {
					e.notify(f.error + Bi(n)), f.single && v() && t.pollStatuses(c).catch((t) => {
						v() && e.notify(`套餐状态读取失败: ${Bi(t)}`);
					});
					return;
				}
				if (!n) return;
				let r = $(n.failed_count);
				e.notify(f.single ? String(n.message || "套餐查询已加入后台队列") : `已入队 ${$(n.started_count)} 个，查询中跳过 ${$(n.busy_count)} 个${r ? `，入队失败 ${r} 个` : ""}${Hi(n.skipped).length ? `，跳过 ${Hi(n.skipped).length} 个` : ""}${Ki(n)}`), Yi(n, f.single) && m(() => tr({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: Li[f.kind],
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
				let a = Hi(i.skipped).length, l = $(i.failed_count);
				e.notify(`查活已入队 ${$(i.started_count)} 个，忙碌 ${$(i.busy_count)} 个${l ? `，失败 ${l}` : ""}${a ? `，跳过 ${a}` : ""}（配置驱动：${t.configuredLiveCheckDriver() || "默认"}，实际驱动：${i.live_check_driver || "未知"}）${Ki(i)}`), Yi(i, f.single) && m(() => tr({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: Li[f.kind],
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
				let l = Xi(i), p = o.length === 1 ? "这个账号" : `选中的 ${o.length} 个账号`;
				if (!await e.confirm(`确定刷新${p}的 AT 吗？\n\n${l.description}${l.debugDescription ? `\n\n${l.debugDescription}` : ""}${o.length > 1 ? `\n\n并发线程数：${n}` : ""}`)) return;
				t.updateBusyLabel?.(r, d, "刷新中…");
				let h = await b("token", "/api/accounts/refresh-token-bulk", { account_ids: o });
				if (!h) return;
				let g = Hi(h.skipped).length, _ = $(h.failed_count);
				e.notify(`刷新AT已入队 ${$(h.started_count)} 个，忙碌 ${$(h.busy_count)} 个${_ ? `，失败 ${_}` : ""}${g ? `，跳过 ${g}` : ""}${Ki(h)}`), Yi(h, f.single) && m(() => tr({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: Li[f.kind],
					target: s || void 0,
					result: h
				}), v), m(() => t.refresh(c), v), m(() => t.refreshSummary(), v);
			} else if (f.kind === "mail") {
				u("扫描中…");
				let n = await b("mail", f.single ? `/api/accounts/${o[0]}/check-deactivation-mail` : "/api/accounts/check-deactivation-mail-bulk", f.single ? void 0 : { account_ids: o });
				if (!n) return;
				e.notify(f.single ? "封号邮件扫描已入队；不会刷新 AT" : `已入队 ${$(n.started_count)} 个，跳过 ${$(n.skipped_count)} 个；不会刷新 AT${Ki(n)}`), Yi(n, f.single) && m(() => tr({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: Li[f.kind],
					target: s || void 0,
					result: n
				}), v), m(() => p(f.single || $(n.started_count) > 0 ? o : [], c, _), v);
			} else if (f.kind === "extract") {
				if (f.single) {
					let t = a.rowHints.find((e) => String(e.id) === String(o[0]));
					if (!t) {
						e.notify("账号不存在");
						return;
					}
					if (String(t.current_plan_type || t.plan_type || "").toLowerCase() !== "free" || Zi(t) !== "free_trial") {
						e.notify("仅支持已确认 Plus 免费试用资格的 free 账号提链；折扣优惠不支持");
						return;
					}
					if (!await e.confirm(`确定为该账号提链吗？\n\n${t.email || "#" + o[0]}\n\n提链类型按配置使用，成功会消耗 1 次 CDK。`)) return;
				} else if (!await e.confirm(`确定为选中的 ${o.length} 个账号批量提链吗？\n\n仅处理已确认的 Plus 免费试用账号，折扣优惠和历史待复查账号会自动跳过。成功会按账号消耗 CDK 次数。`)) return;
				u("提链中…");
				let n = await y(f.single ? "/api/accounts/extract-link" : "/api/accounts/extract-link-bulk", f.single ? { account_id: o[0] } : { account_ids: o });
				if (f.single) {
					let t = n.fallback_from && n.link_type ? `；${String(n.fallback_from).toUpperCase()} 已失败，改用 ${String(n.link_type).toUpperCase()}` : "";
					e.notify(`提炼任务已入队${n.task_id ? ` · 任务 #${n.task_id}` : ""}${t}，可在任务中心查看日志`);
				} else {
					let t = $(n.skipped_count) + $(n.busy_count) + $(n.failed_count), r = Hi(n.started).filter((e) => e.fallback_from).length;
					e.notify(`已入队 ${$(n.started_count)} 个${t ? `，跳过/失败 ${t} 个` : ""}${r ? `，其中 ${r} 个已自动跳过失败类型` : ""}${Ki(n)}`);
				}
				Yi(n, f.single) && m(() => tr({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: Li[f.kind],
					target: s || void 0,
					result: n
				}), v), await m(async () => {
					await t.reloadTasks(), await t.pollStatuses(c);
				});
			}
		} catch (t) {
			e.notify(f.error + Bi(t));
		} finally {
			h && n.delete(h), g?.();
		}
	}
	return {
		isSupported: zi,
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
var $i = {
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
}, ea = {
	addPasswordSelectedAccounts: "password",
	addTwofaSelectedAccounts: "twofa",
	changePasswordSelectedAccounts: "password_change",
	resetPasswordSelectedAccounts: "password_reset",
	changeTwofaSelectedAccounts: "twofa_change",
	completeSelectedAccounts: "complete"
}, ta = /* @__PURE__ */ new Set([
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
]), na = (e, t) => Object.prototype.hasOwnProperty.call(e, t);
function ra(e) {
	let t = e.indexOf(":");
	return t < 0 ? {
		name: e,
		value: ""
	} : {
		name: e.slice(0, t),
		value: e.slice(t + 1)
	};
}
function ia(e) {
	let { name: t, value: n } = ra(e);
	return t === "account-action" ? na($i, n) : t === "account-registration-task" ? /^[1-9]\d*$/.test(n) : !e.includes(":") && (ta.has(t) || na(ea, t));
}
function aa(e, t = !1) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let n = e;
	if (t && n.ok === !1) throw Error(typeof n.error == "string" ? n.error : "请求失败");
	return n;
}
function oa(e) {
	if (e == null) return [];
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	return e.map((e) => aa(e));
}
function sa(e) {
	let t = Number(e || 0);
	if (!Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function ca(e) {
	return Array.isArray(e) ? Object.freeze(e.map(ca)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, ca(t)]))) : e;
}
function la(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return ca({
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
function ua(e) {
	let t = oa(e.started), n = oa(e.reused), r = oa(e.skipped);
	return ca({
		started: t,
		reused: n,
		skipped: r,
		started_count: sa(e.started_count ?? t.length),
		reused_count: sa(e.reused_count ?? n.length),
		skipped_count: sa(e.skipped_count ?? r.length)
	});
}
function da(e) {
	return `注册重跑：已创建 ${e.started_count} 个，进行中 ${e.reused_count} 个，跳过 ${e.skipped_count} 个`;
}
var fa = {
	registration: "registration",
	registration_resume: "registration_resume",
	codex: "codex_retry",
	twofa: "account_setup_retry",
	plan_check: "plan_check"
};
function pa(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : null;
}
function ma(e) {
	return ["skipped", "failed"].some((t) => Array.isArray(e[t]) && e[t].length > 0 || Number(e[`${t}_count`] || 0) > 0) ? or(e) : "";
}
function ha(e, t = [
	"started",
	"queued",
	"reused"
], n = !1) {
	let r = pa(e);
	return r ? er(e) ? !0 : t.some((e) => Array.isArray(r[e]) && r[e].length > 0) || t.some((e) => Number(r[`${e}_count`] || 0) > 0) || r.accepted === !0 && n : !1;
}
function ga(e) {
	let t = pa(e);
	if (!t) return [];
	let n = [t.retry_action, ...["started", "reused"].flatMap((e) => Array.isArray(t[e]) ? t[e].map((e) => pa(e)?.retry_action) : [])];
	return [...new Set(n.filter((e) => typeof e == "string" && e in fa).map((e) => fa[e]))];
}
function _a(e, t, n) {
	let r = pa(e);
	if (!n) return r?.registration_resume ? "registration_resume" : t;
	let i = Array.isArray(r?.started) ? r.started : [], a = /* @__PURE__ */ new Set();
	return i.length ? (i.some((e) => pa(e)?.registration_resume) && a.add("registration_resume"), i.some((e) => !pa(e)?.registration_resume) && a.add(t)) : Number(r?.started_count || 0) > 0 && a.add(t), [...a].join(",");
}
var va = (e) => e instanceof Error ? e.message : "请求失败，请稍后重试。", ya = (e) => e === "account-registration-retry" || e === "retryAccountRegistration", ba = (e) => e.startsWith("account-") || e.startsWith("codex-");
function xa(e, t) {
	let n = /* @__PURE__ */ new Set(), r = /* @__PURE__ */ new Set(), i = (e, t) => ba(ra(e).name) ? JSON.stringify([e, ...t]) : e;
	async function a(e, n) {
		let r = e.length === 1 ? e[0] : void 0, i = r && n.rowHints.find((e) => String(e.id) === String(r.account_id)), a = er(r);
		await t.openTasks({
			filters: { target: r?.email || i?.email || (r ? n.expectedEmails[String(r.account_id)] || String(r.account_id ?? "") : "") || "" },
			taskId: a?.taskId,
			runId: a?.runId ?? null
		}), !a && r?.job_id && await t.openLog(me(r.job_id));
	}
	async function o(t) {
		try {
			await t();
		} catch (t) {
			e.notify(`请求已处理，但页面更新失败: ${va(t)}`);
		}
	}
	function s(e, n) {
		n && ha(n.result, n.type === "sub2api_manual_upload" ? ["queued"] : void 0, n.single) && o(() => tr(t, n)), o(() => t.refresh(e));
	}
	async function c(c, l, u = null) {
		if (!ia(c)) throw Error(`未支持的账号动作：${ra(c).name}`);
		if (e.canInvoke?.(c, u) === !1) return;
		let { name: d, value: f } = ra(c), p = d === "account-action" ? f : na(ea, d) ? ea[d] : void 0, m = p ? $i[p] : void 0, h, g, _ = [], v = !1, y = m ? `${m.label}失败: ` : d.includes("setup") || d === "setupSelectedAccounts" ? "补齐账号配置失败: " : d === "codex-stop" ? "停止失败: " : d === "codex-reset-retrying" ? "重置失败: " : d === "codex-retry" ? "触发补跑失败: " : d === "stopSelectedCodex" ? "停止选中补跑失败: " : d === "retrySelectedCodex" ? "批量补跑失败: " : d === "uploadSelectedCodexSub2" ? "批量上传 sub2 失败: " : "注册重跑提交失败: ";
		try {
			let y = la(l), b = y.accountIds.map(Number), x = b[0];
			if (!b.length) {
				e.notify("请先选择账号");
				return;
			}
			if (ba(d) && b.length !== 1) throw Error("此操作只能选择一个账号");
			let S = y.rowHints.find((e) => String(e.id) === String(x)), C = y.expectedEmails[String(x)] || S?.email || "", w = S?.email || C || `账号 #${x}`;
			if (d === "account-registration-task") {
				await a([{
					account_id: x,
					email: C,
					job_id: me(f)
				}], y);
				return;
			}
			if (ya(d) && y.accountIds.some((e) => r.has(e))) {
				e.notify("所选账号的注册重跑正在提交，请稍后查看结果");
				return;
			}
			if (h = i(c, y.accountIds), n.has(h)) {
				h = void 0;
				return;
			}
			if (n.add(h), ya(d) && (_ = y.accountIds, _.forEach((e) => r.add(e))), p && !ba(d) && [
				"password_change",
				"password_reset",
				"twofa_change"
			].includes(p) && b.length > 20) {
				e.notify("修改密码、重置密码或修改 2FA 单次最多操作 20 个账号");
				return;
			}
			let T;
			if (T = d === "account-setup" ? `补齐账号配置？\n\n${w}\n\n只执行账号密码、套餐查询和 Authenticator 2FA，不执行 Codex 授权。` : d === "setupSelectedAccounts" ? `确定补齐选中的 ${b.length} 个账号配置吗？\n\n只执行：账号密码、套餐查询、Authenticator 2FA。\n不会执行 Codex 授权。` : m ? ba(d) ? `${m.label}？\n\n${w}` : `确定${m.label}选中的 ${b.length} 个账号吗？` : d === "codex-stop" ? `确定停止该账号的 Codex 补跑吗？\n\n${C}\n\n会发送停止信号并将状态标记为“已停止”。` : d === "codex-reset-retrying" ? `确定重置该账号的 Codex「补跑中」状态吗？\n\n${C}\n\n重置后状态会变为“失败”，可再次点击“补跑 Codex”。` : d === "codex-retry" ? `重新跑 Codex 授权？\n\n${C}\n\n按实际验证要求使用邮箱 OTP（自动收）。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑会在后台进行，完成后状态自动更新。` : d === "stopSelectedCodex" ? `确定停止选中的 ${b.length} 个账号的 Codex 补跑吗？\n\n会向正在补跑的任务发送停止信号，并将状态标记为“已停止”；未在补跑的账号会自动跳过。` : d === "retrySelectedCodex" ? `批量补跑选中的 ${b.length} 个账号 Codex 授权？\n\n并发线程数：${t.operationWorkers()}\n\n按实际验证要求使用邮箱 OTP。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑中和已废号账号会自动跳过。` : d === "uploadSelectedCodexSub2" ? `确定上传选中的 ${b.length} 个账号的 Codex OAuth 凭证到 sub2api 吗？\n\n未完成 Codex OAuth 的账号会自动跳过。` : `确定为${b.length === 1 ? `账号 #${x}` : `选中的 ${b.length} 个账号`}${b.length === 1 && S?.registration_retry?.label || "重跑原注册任务"}吗？\n\n复用原注册记录，按当前进度重跑或补齐缺失步骤。正在执行、已完成或没有原任务的账号会显示对应结果。`, !await e.confirm(T)) return;
			g = e.beginBusy?.(c, u, ya(d) ? "提交中…" : d === "uploadSelectedCodexSub2" ? "提交上传…" : void 0) || void 0;
			let E = async (t, n) => {
				let r = aa(await e.request(t, {
					method: "POST",
					headers: { "Content-Type": "application/json" },
					body: JSON.stringify(n)
				}), !0);
				return v = !0, r;
			};
			if (d === "account-setup" || d === "setupSelectedAccounts") {
				let t = d === "account-setup", n = await E(t ? `/api/accounts/${x}/setup` : "/api/accounts/setup-bulk", t ? {} : { account_ids: b }), r = oa(n.skipped).length;
				e.notify(t ? String(n.message || "已开始补齐账号配置") : (r ? `已开始补齐 ${sa(n.started_count)} 个，跳过 ${r} 个` : `已开始补齐 ${sa(n.started_count)} 个账号配置`) + ma(n)), s(y, {
					single: t,
					target: t ? w : "",
					type: "account_setup_retry",
					result: n
				});
			} else if (p && m) {
				let t = d === "account-action", n = await E(t ? `/api/accounts/${x}/action` : "/api/accounts/action-bulk", t ? { action: p } : {
					account_ids: b,
					action: p
				}), r = oa(n.skipped).length;
				e.notify(t ? String(n.message || `${m.label}已入队`) : (r ? `已开始 ${sa(n.started_count)} 个，跳过 ${r} 个` : String(n.message || `${m.label}已入队`)) + ma(n));
				let i = _a(n, m.type, !t);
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
				let t = d === "stopSelectedCodex", n = await E(`/api/codex/${t ? "stop" : "retry"}-bulk`, { account_ids: b }), r = oa(n.skipped).length;
				e.notify(t ? `已停止 ${sa(n.stopped_count)} 个${r ? `，跳过 ${r} 个` : ""}` : (r ? `已开始 ${sa(n.started_count)} 个，跳过 ${r} 个` : String(n.message || "已开始批量补跑")) + ma(n)), s(y, t ? void 0 : {
					single: !1,
					target: "",
					type: "codex_retry",
					result: n
				});
			} else if (d === "uploadSelectedCodexSub2") {
				let n = await E("/api/accounts/codex/upload-sub2-bulk", { account_ids: b }), r = sa(n.skipped_count ?? oa(n.skipped).length) + sa(n.failed_count ?? oa(n.failed).length), i = r ? or(n) : "";
				n.accepted ? (e.notify(`手动上传已入队 ${sa(n.queued_count ?? oa(n.queued).length)} 个，未入队 ${r} 个，请在任务中心查看结果${i}`), s(y, {
					single: !1,
					type: "sub2api_manual_upload",
					result: n
				})) : (e.notify(`已上传 ${sa(n.uploaded_count)} 个${r ? `，跳过/失败 ${r} 个${i}` : ""}`), await o(() => t.pollStatuses(y)));
			} else if (ya(d)) {
				let n = await E(b.length === 1 ? `/api/accounts/${x}/registration-retry` : "/api/accounts/registration-retry-bulk", b.length === 1 ? {} : { account_ids: b }), r = ua(n), i = ba(d);
				if (e.notify(da(r) + (i ? "" : ma(n))), i && t.showRegistrationResult(r, y, (e) => a(e, y)), i) {
					if ((r.started[0] || r.reused[0]) && ha(r)) {
						let e = ga(n)[0] || "registration";
						await o(() => tr(t, {
							single: !0,
							target: C,
							type: e,
							result: n
						}));
					}
				} else {
					let e = ga(n);
					e.length && ha(r) ? await o(() => tr(t, {
						single: !1,
						type: e.join(","),
						result: n
					})) : ha(r) && await o(() => tr(t, {
						single: !1,
						type: "registration",
						result: n
					}));
				}
				await t.refresh(y);
			}
		} catch (t) {
			v && (y = ya(d) ? "注册重跑请求已处理，页面更新失败: " : "请求已处理，但页面更新失败: "), e.notify(y + va(t));
		} finally {
			h && n.delete(h), _.forEach((e) => r.delete(e)), g?.();
		}
	}
	return {
		isSupported: ia,
		invoke: c,
		isPending: (e, t) => ya(ra(e).name) ? t.accountIds.some((e) => r.has(e)) : n.has(i(e, t.accountIds))
	};
}
// src/features/accounts/localMutations.ts
var Sa = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败，请稍后重试。";
function Ca(e) {
	let t = e.indexOf(":");
	return {
		name: t < 0 ? e : e.slice(0, t),
		value: t < 0 ? void 0 : e.slice(t + 1)
	};
}
function wa(e) {
	let { name: t, value: n } = Ca(e);
	return ["account-archive", "account-email-invalid"].includes(t) ? n === "0" || n === "1" : t === "setAccountsEmailInvalid" ? n === void 0 || n === "0" || n === "1" : n === void 0 && [
		"account-delete",
		"account-restore",
		"archiveSelectedAccounts",
		"restoreSelectedAccounts",
		"deleteSelectedAccounts",
		"deleteDeactivatedAccounts"
	].includes(t);
}
function Ta(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function Ea(e) {
	let t = Number(e);
	if (e == null || e === "" || typeof e == "boolean" || !Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function Da(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return [...new Set(e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
		return Number.isSafeInteger(Number(e)) ? Number(e) : e;
	}))];
}
function Oa(e, t) {
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	let n = new Set(t.map(String));
	return [...new Set(e.map((e) => Ta(e).id).filter((e) => (typeof e == "number" && Number.isSafeInteger(e) || typeof e == "string") && n.has(String(e))).map(String))];
}
function ka(e) {
	let t = /* @__PURE__ */ new Set();
	function n(e, t) {
		return e.startsWith("account-") ? JSON.stringify([e, ...t.accountIds]) : e === "restoreSelectedAccounts" ? "archiveSelectedAccounts" : Ca(e).name;
	}
	async function r(t, n, r = !1) {
		if ([
			"/api/accounts/archive-bulk",
			"/api/accounts/delete-bulk",
			"/api/accounts/note-bulk",
			"/api/accounts/email-invalid-bulk"
		].includes(t)) {
			let r = await _e(e.request, t, n, { onAccepted: (t) => e.notify(`批量命令已受理，正在执行（命令 ${t.command_id}）`) });
			return Ta(ve(r, "accounts", t.endsWith("/delete-bulk") ? "delete" : "update"));
		}
		let i = r ? new AbortController() : void 0, a = i ? setTimeout(() => i.abort(), 3e4) : void 0;
		try {
			return Ta(await e.request(t, {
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
		i && e.notify(`${r ? "操作已处理，" : ""}页面刷新失败: ${Sa(i.reason)}`);
	}
	async function a(a, o, s = null) {
		if (!wa(a)) throw Error(`未支持的账号动作：${Ca(a).name}`);
		if (e.canInvoke?.(a, s) === !1) return;
		let { name: c, value: l } = Ca(a), u = c === "deleteDeactivatedAccounts", d = c === "account-email-invalid" || c === "setAccountsEmailInvalid", f, p, m = !1, h = !1, g = !1, _ = u ? "删除请求失败，请刷新核实：" : d ? "更新邮箱失效标记失败: " : c === "account-restore" ? "恢复账号失败: " : c === "deleteSelectedAccounts" ? "批量删除失败: " : "删除失败: ";
		try {
			let i = u ? [] : Da(o), v = o.archived;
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
				}), d = Ea(u.updated_count), f = Array.isArray(u.skipped) ? u.skipped.length : 0;
				if (h = !0, Array.isArray(u.items)) {
					let t = Oa(u.updated, i);
					t.length && e.removeAcknowledgedSelection(t, o);
				}
				e.notify(`${n ? "已标记邮箱失效" : "已清除本地邮箱失效标记"} ${d} 个${f ? `，跳过 ${f} 个（邮箱可能已变更）` : ""}`);
			} else if (u) {
				if (![
					"0",
					"only",
					"all"
				].includes(v)) throw Error("归档范围无效");
				let { plus_scope: t, team_scope: n } = o.querySnapshot, i = ee(v, t, n);
				if (!await e.confirm(`确定删除「${re(v, t, n)}」范围内全部已废账号？\n\n不限当前页，不受勾选、搜索或其他筛选影响。仅删除本地账号记录，保留邮箱池和巡检历史。此操作不可撤销。`)) return;
				p = e.beginBusy?.(a, s) || void 0, m = !0, g = !0;
				let c = Ea((await r("/api/accounts/delete-deactivated", i, !0)).deleted_count);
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
					S = Oa(b[n ? "updated" : "deleted"], i);
					let e = Ea(b[n ? "updated_count" : "deleted_count"]), t = Array.isArray(b.skipped) ? b.skipped.length : 0;
					C = `已${d} ${e} 个${t ? `，跳过 ${t} 个` : ""}`;
				} else {
					if (b[n ? "updated" : "deleted"] !== !0 || (n || b.id !== void 0) && String(b.id) !== String(y)) throw Error("服务端未确认账号操作结果");
					S = [String(y)], C = n ? u ? "账号已归档" : "账号已恢复" : "账号已删除";
				}
				h = !0, g = !0, S.length && e.removeAcknowledgedSelection(S, o), e.notify(C);
			}
		} catch (t) {
			e.notify(t instanceof ye ? t.message : `${h ? "操作已处理，页面更新失败: " : _}${Sa(t)}`);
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
		isSupported: wa,
		invoke: a,
		isPending: (e, r) => t.has(n(e, r))
	};
}
// src/features/accounts/actions.ts
var Aa = {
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
	copySelectedAccountExtractLinks: {
		field: "extract_link",
		empty: "选中账号没有成功提炼地址",
		success: (e) => `已复制 ${e} 个提炼地址`,
		error: "复制提炼地址失败: ",
		feedback: !1,
		copyFailed: "复制提炼地址失败"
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
}, ja = {
	copy_line: "账号整行已复制",
	chatgpt_session: "ChatGPT session 已复制",
	account_password: "账号密码已复制",
	totp_secret: "TOTP 密钥已复制",
	access_token: "Token 已复制",
	manual_import_line: "手动导入资料已复制"
}, Ma = {
	downloadSelectedAccountTxt: "生成 TXT 失败: ",
	downloadSelectedAccountSessions: "下载 Session 失败: ",
	downloadSelectedCpa: "下载 CPA 失败: "
}, Na = (e, t) => Object.prototype.hasOwnProperty.call(e, t);
function Pa(e) {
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
function Fa(e) {
	let { name: t, value: n, hasValue: r } = Pa(e);
	return t === "account-copy-secret" ? r && Na(ja, n) : !r && (t === "account-totp-copy" || Na(Aa, t) || Na(Ma, t));
}
function Ia(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function La(e) {
	if (!e) return "";
	if (typeof e != "string") throw Error("服务端响应格式无效");
	return e;
}
function Ra(e) {
	let t = Number(e || 0);
	if (!Number.isFinite(t) || !Number.isInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function za(e) {
	if (e.download_url == null || e.download_url === "") throw Error("服务端未返回下载地址");
	if (typeof e.download_url != "string" || e.filename != null && typeof e.filename != "string") throw Error("服务端响应格式无效");
	if (!e.download_url.trim()) throw Error("服务端未返回下载地址");
	return {
		url: e.download_url,
		filename: e.filename || ""
	};
}
function Ba(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	let t = e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
		return Number(e);
	});
	return Object.freeze([...new Set(t)]);
}
function Va(e) {
	return e instanceof Error ? e.message : "请求失败，请稍后重试。";
}
function Ha(e) {
	let t = e.queued ? Qi(e, e.queued) : void 0, n = e.setup ? xa(e, e.setup) : void 0, r = e.local ? ka({
		...e.local,
		request: e.request,
		notify: e.notify,
		confirm: e.confirm,
		canInvoke: e.canInvoke,
		beginBusy: e.beginBusy
	}) : void 0, i = /* @__PURE__ */ new Set(), a = (e, t) => e.startsWith("account-") ? JSON.stringify([e, ...t.map(String)]) : e, o = async (t, n) => Ia(await e.request(t, {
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
		return n.values.map((e) => La(Ia(e).value)).filter(Boolean);
	}
	async function c(c, l, u = null) {
		if (t?.isSupported(c)) return t.invoke(c, l, u);
		if (n?.isSupported(c)) return n.invoke(c, l, u);
		if (r?.isSupported(c)) return r.invoke(c, l, u);
		if (!Fa(c)) throw Error(`未支持的账号动作：${Pa(c).name}`);
		if (e.canInvoke?.(c, u) === !1) return;
		let { name: d, value: f } = Pa(c), p = Na(Aa, d) ? Aa[d] : void 0, m = p?.error ?? Ma[d] ?? (d === "account-totp-copy" ? "复制验证码失败: " : "复制失败: "), h, g, _ = !1, v = () => {
			h && i.delete(h);
			let e = g;
			g = void 0, e?.();
		};
		try {
			let t = Ba(l);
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
				let n = La(Ia(await e.request(`/api/accounts/${t[0]}/secret?field=${encodeURIComponent(f)}`)).value);
				if (!n) {
					e.notify("可复制内容为空");
					return;
				}
				let r = await e.clipboard(n, !1);
				e.notify(r ? ja[f] : "复制失败");
			} else if (d === "account-totp-copy") {
				let n = Ia(await e.request(`/api/accounts/${t[0]}/totp-code`)), r = La(n.code);
				if (!r) throw Error("验证码为空");
				let i = Ra(n.remaining_seconds), a = await e.clipboard(r, !1);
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
				}), { url: r, filename: i } = za(n), a = Ra(n.added_count), s = Ra(n.skipped_count);
				await e.downloadUrl(r, i), e.notify(a === 0 ? `没有可下载的 Session，已生成结果清单，跳过 ${s} 个；开始下载，分类原因见 ZIP 内 manifest.json；Session 缺失或无效的账号请先刷新 AT，读取失败的账号请重试` : `已打包 ${a} 个账号 Session，跳过 ${s} 个；开始下载，结果见 ZIP 内 manifest.json`);
			} else if (d === "downloadSelectedCpa") {
				let n = await o("/api/accounts/download-cpa-bulk", {
					account_ids: t,
					prepare: !0
				}), { url: r, filename: i } = za(n), a = Ra(n.error_count);
				await e.downloadUrl(r, i), e.notify(`已生成 ZIP，开始下载${a ? `（${a} 个失败见 manifest）` : ""}`), e.schedule(() => {
					Promise.resolve().then(() => e.reloadCodex()).catch((t) => e.notify(`下载已开始，但 Codex 列表刷新失败: ${Va(t)}`));
				}, 1200);
			}
		} catch (t) {
			e.notify(m + Va(t));
		} finally {
			_ ? e.schedule(v, 1200) : v();
		}
	}
	return {
		isSupported: (e) => Fa(e) || t?.isSupported(e) === !0 || n?.isSupported(e) === !0 || r?.isSupported(e) === !0,
		invoke: c,
		isPending: (e, o) => i.has(a(e, o.accountIds)) || t?.isPending(e, o) === !0 || n?.isPending(e, o) === !0 || r?.isPending(e, o) === !0,
		receipts: t?.receipts,
		setVisible: (e) => t?.setVisible(e),
		dispose: () => t?.dispose()
	};
}
// src/features/accounts/browserDownloads.ts
function Ua(e) {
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
function Wa(e, t) {
	let n = X(t.query), r = Ua({
		document,
		origin: window.location.origin,
		urls: URL,
		schedule: (e, t) => setTimeout(e, t)
	}), i = Ha({
		...t.actionDependencies,
		request: Z,
		...r,
		now: () => /* @__PURE__ */ new Date(),
		schedule: (e, t) => setTimeout(e, t)
	});
	return M(yi, {
		adapter: n,
		api: Ei(n),
		presentation: ot(t.presentation),
		callbacks: t.callbacks,
		detailApi: Di(),
		detailPresentation: t.detailPresentation,
		syncModalScrollLock: t.syncModalScrollLock,
		actions: i,
		inspectionDependencies: {
			...t.inspectionDependencies,
			request: Z
		},
		emailChangeDependencies: {
			...t.emailChangeDependencies,
			request: Z
		},
		c2aDependencies: {
			...t.c2aDependencies,
			request: Z
		},
		initialCapabilities: t.capabilities
	}).provide(tt, t.actionDependencies.clipboard).mount(e);
}
export { Wa as mountAccounts };
