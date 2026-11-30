import { $ as e, A as t, C as n, D as r, F as i, G as a, H as o, K as s, L as c, M as l, N as u, P as d, R as f, S as p, X as m, Z as h, _ as g, a as _, c as v, d as y, dt as b, et as x, f as S, ft as C, g as w, h as T, j as E, k as D, l as O, lt as k, m as A, n as j, nt as M, o as N, s as P, st as F, t as I, tt as L, v as R, x as z } from "./_plugin-vue_export-helper-CBsH_ZoE.js";
import { r as B } from "./teams-VDDS7DlO.js";
import { a as V, i as H, n as U, o as W, r as G, s as K, t as q } from "./ListFilterSummary-DwGug9cc.js";
import { t as ee } from "./ListPagination-CSFkV2Gz.js";
import { a as J, i as Y, n as te, o as ne, r as re, s as ie, t as ae } from "./queryAdapter-DOc4xJ_Q.js";
import { n as oe, t as se } from "./ColumnResizer-XOclQup1.js";
import { t as ce } from "./TableState-CxHYH8ID.js";
import { t as le } from "./errorLabels-DD_9Zgl1.js";
import { n as ue, r as X, t as de } from "./client-B5R_MNgP.js";
import { a as fe, n as pe } from "./taskIds-BlchWwUp.js";
import { a as me, i as he, t as ge } from "./bulkMutations-3wwPI3-H.js";
// src/features/accounts/accountToolbar.ts
var _e = Object.freeze([
	"查询",
	"处理",
	"运维",
	"服务",
	"账号"
]), ve = Object.freeze([
	Object.freeze({
		id: "btnCheckSelectedPlansV2",
		label: "查套餐",
		section: "查询",
		action: "checkSelectedPlans",
		className: "jobs-tb-btn",
		title: "查询选中账号当前套餐，并检查 free 账号可用的 Plus 免费试用或折扣优惠",
		selection: !0,
		feature: "plan_check"
	}),
	Object.freeze({
		id: "btnAccountInspectionHistory",
		label: "巡检历史",
		section: "查询",
		action: "openAccountInspectionHistory",
		className: "jobs-tb-btn",
		title: "打开账号巡检历史，查看当前账号范围的巡检记录",
		selection: !1
	}),
	Object.freeze({
		id: "btnCheckSelectedLiveV2",
		label: "查活",
		section: "查询",
		action: "checkSelectedLive",
		className: "jobs-tb-btn",
		title: "只在线验证选中账号现有 Token，不发送邮箱验证码或刷新 AT",
		selection: !0,
		feature: "live_check"
	}),
	Object.freeze({
		id: "btnCheckSelectedDeactivationMailV2",
		label: "封号邮件",
		section: "查询",
		action: "checkSelectedDeactivationMail",
		className: "jobs-tb-btn",
		title: "扫描选中账号关联邮箱中的 OpenAI 封号通知，不刷新 AT",
		selection: !0,
		feature: "deactivation_mail"
	}),
	Object.freeze({
		id: "btnRefreshSelectedTokenV2",
		label: "刷新AT",
		section: "处理",
		action: "refreshSelectedToken",
		className: "jobs-tb-btn",
		title: "按已保存的刷新驱动为选中账号获取最新 AT",
		selection: !0,
		feature: "token_refresh"
	}),
	Object.freeze({
		id: "btnRetrySelectedCodexV2",
		label: "补Codex",
		section: "处理",
		action: "retrySelectedCodex",
		className: "jobs-tb-btn",
		title: "给选中的账号批量补跑 Codex 授权",
		selection: !0,
		feature: "codex_retry"
	}),
	Object.freeze({
		id: "btnRetrySelectedRegistrationV2",
		label: "重跑注册",
		section: "处理",
		action: "retryAccountRegistration",
		className: "jobs-tb-btn",
		title: "找到选中账号的原注册任务，按当前进度继续注册或补跑缺失步骤",
		selection: !0
	}),
	Object.freeze({
		id: "btnAddPasswordSelectedAccountsV2",
		label: "补密码",
		section: "处理",
		action: "addPasswordSelectedAccounts",
		className: "jobs-tb-btn",
		title: "只给选中账号补充登录密码",
		selection: !0,
		feature: "password_setup"
	}),
	Object.freeze({
		id: "btnCompleteSelectedAccountsV2",
		label: "补全账号",
		section: "处理",
		action: "completeSelectedAccounts",
		className: "jobs-tb-btn",
		title: "按配置补全选中账号的密码、套餐、2FA 和 Codex，刷新 AT 是否包含由配置决定",
		selection: !0
	}),
	Object.freeze({
		id: "btnAddTwofaSelectedAccountsV2",
		label: "补2FA",
		section: "处理",
		action: "addTwofaSelectedAccounts",
		className: "jobs-tb-btn",
		title: "只给选中账号补充 Authenticator 2FA",
		selection: !0
	}),
	Object.freeze({
		id: "btnEmailChangeSelectedV2",
		label: "换绑邮箱",
		section: "处理",
		action: "openBulkEmailChangeForSelectedAccounts",
		className: "jobs-tb-btn",
		title: "为选中账号批量领取新邮箱并执行协议换绑",
		selection: !0
	}),
	Object.freeze({
		id: "btnChangePasswordSelectedAccountsV2",
		label: "修改密码",
		section: "处理",
		action: "changePasswordSelectedAccounts",
		className: "jobs-tb-btn",
		title: "强制通过忘记密码流程修改选中账号密码",
		selection: !0,
		feature: "password_setup"
	}),
	Object.freeze({
		id: "btnChangeTwofaSelectedAccountsV2",
		label: "改2FA",
		section: "处理",
		action: "changeTwofaSelectedAccounts",
		className: "jobs-tb-btn",
		title: "先关闭选中账号旧 Authenticator，再启用并确认新的 2FA",
		selection: !0,
		feature: "twofa_change"
	}),
	Object.freeze({
		id: "btnExtractSelectedLinksV2",
		label: "提链",
		section: "处理",
		action: "extractSelectedLinks",
		className: "jobs-tb-btn",
		title: "仅给已确认 Plus 免费试用资格的 free 账号批量提链，折扣优惠会跳过",
		selection: !0,
		feature: "extract_link"
	}),
	Object.freeze({
		id: "btnAccountInspection",
		label: "启动巡检",
		section: "运维",
		action: "openAccountInspectionStart",
		className: "jobs-tb-btn",
		title: "按当前账号范围启动批量巡检任务",
		selection: !1
	}),
	Object.freeze({
		id: "btnBulkFromAccountFilters",
		label: "筛选建批",
		section: "运维",
		action: "bulk-from-account-filters",
		className: "jobs-tb-btn",
		title: "按当前账号筛选条件创建批次，不改变当前列表筛选",
		selection: !1
	}),
	Object.freeze({
		id: "btnBulkFromSelectedAccounts",
		label: "已选建批",
		section: "运维",
		action: "bulk-from-selected-accounts",
		className: "jobs-tb-btn",
		title: "按当前已选账号创建批次，使用跨页选择结果",
		selection: !1
	}),
	Object.freeze({
		id: "btnStopSelectedCodexV2",
		label: "停Codex",
		section: "运维",
		action: "stopSelectedCodex",
		className: "jobs-tb-btn jobs-tb-btn--danger",
		title: "停止选中账号中正在补跑的 Codex 授权",
		selection: !0
	}),
	Object.freeze({
		id: "btnReimportSelectedC2aV2",
		label: "同步C2A",
		section: "服务",
		action: "reimportSelectedC2a",
		className: "jobs-tb-btn",
		title: "批量同步选中账号的本地当前 AT 到 C2A，唯一同邮箱时覆盖，未找到时新建账号",
		selection: !0,
		feature: "c2a_sync"
	}),
	Object.freeze({
		id: "btnUploadSelectedCodexSub2V2",
		label: "传sub2",
		section: "服务",
		action: "uploadSelectedCodexSub2",
		className: "jobs-tb-btn",
		title: "把选中账号已通过的 Codex OAuth 凭证上传到 sub2api",
		selection: !0,
		feature: "sub2_upload"
	}),
	Object.freeze({
		id: "btnDownloadSelectedCpaV2",
		label: "导CPA",
		section: "服务",
		action: "downloadSelectedCpa",
		className: "jobs-tb-btn",
		title: "从 CPA auth-files 下载选中账号的 Codex JSON，并打包为 ZIP",
		selection: !0,
		feature: "cpa_download"
	}),
	Object.freeze({
		id: "btnJoinTeamSelectedV2",
		label: "加入Team",
		section: "服务",
		action: "joinSelectedAccountsToTeam",
		className: "jobs-tb-btn",
		title: "将选中的账号批量加入指定 Team 工作区（进入预览与席位确认）",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedTokensV2",
		label: "复制AT",
		section: "账号",
		action: "copySelectedAccountTokens",
		className: "jobs-tb-btn",
		title: "复制选中账号的 AT，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedLinesV2",
		label: "复制整行",
		section: "账号",
		action: "copySelectedAccountLines",
		className: "jobs-tb-btn",
		title: "复制选中账号的账号、密码和 2FA，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnArchiveSelectedAccountsV2",
		label: "归档选中",
		section: "账号",
		action: "archiveSelectedAccounts",
		className: "jobs-tb-btn",
		title: "归档选中的账号，默认账号列表将不再查询或显示这些账号",
		selection: !0
	}),
	Object.freeze({
		id: "btnDeleteSelectedAccountsV2",
		label: "删除选中",
		section: "账号",
		action: "deleteSelectedAccounts",
		className: "jobs-tb-btn jobs-tb-btn--danger",
		title: "删除选中的本地账号和 Token 记录",
		selection: !0
	}),
	Object.freeze({
		id: "btnDownloadSelectedTxtV2",
		label: "下载TXT",
		section: "账号",
		action: "downloadSelectedAccountTxt",
		className: "jobs-tb-btn",
		title: "把选中账号的完整整行保存为 TXT 文件，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedEmailsV2",
		label: "复制邮箱",
		section: "账号",
		action: "copySelectedAccountEmails",
		className: "jobs-tb-btn",
		title: "复制选中账号的邮箱，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnDeleteDeactivatedAccounts",
		label: "清理已废",
		section: "账号",
		action: "deleteDeactivatedAccounts",
		className: "jobs-tb-btn jobs-tb-btn--danger",
		title: "清理当前归档范围内的已废账号，不受勾选、搜索或分页限制",
		selection: !1
	}),
	Object.freeze({
		id: "btnCopySelectedPasswordsV2",
		label: "复制密码",
		section: "账号",
		action: "copySelectedAccountPasswords",
		className: "jobs-tb-btn",
		title: "复制选中账号中本地已保存的账号密码，格式为 邮箱----密码",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedTotpsV2",
		label: "复制密钥",
		section: "账号",
		action: "copySelectedAccountTotpSecrets",
		className: "jobs-tb-btn",
		title: "复制选中账号的 2FA 密钥（Authenticator 密钥），不是 6 位验证码，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedExtractLinksV2",
		label: "复制提链",
		section: "账号",
		action: "copySelectedAccountExtractLinks",
		className: "jobs-tb-btn",
		title: "复制选中账号已成功生成的提炼地址，每个地址一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnDownloadSelectedSessionsV2",
		label: "下载会话",
		section: "账号",
		action: "downloadSelectedAccountSessions",
		className: "jobs-tb-btn",
		title: "把选中账号已保存的 Session 按每个账号一个 JSON 打包为 ZIP，缺失账号列入结果清单",
		selection: !0
	}),
	Object.freeze({
		id: "btnMarkSelectedEmailInvalidV2",
		label: "标记失效",
		section: "账号",
		action: "setAccountsEmailInvalid:1",
		className: "jobs-tb-btn",
		title: "为选中账号标记邮箱失效，不修改 OpenAI 账号状态",
		selection: !0
	}),
	Object.freeze({
		id: "btnClearSelectedEmailInvalidV2",
		label: "解除失效",
		section: "账号",
		action: "setAccountsEmailInvalid:0",
		className: "jobs-tb-btn",
		title: "仅清除选中账号的本地邮箱失效标记，邮箱可用性仍需确认",
		selection: !0
	}),
	Object.freeze({
		id: "btnAddSelectedAccountsToSales",
		label: "加入贩卖区",
		section: "账号",
		action: "addSelectedAccountsToSales",
		className: "jobs-tb-btn",
		title: "把选中的账号加入贩卖区待售列表，不改变账号当前归档状态",
		selection: !0
	})
]), ye = Object.freeze([
	"btnCopySelectedTokensV2",
	"btnRefreshSelectedTokenV2",
	"btnCopySelectedLinesV2",
	"btnRetrySelectedCodexV2",
	"btnArchiveSelectedAccountsV2"
]), be = {
	class: "accounts-command-deck",
	id: "accountsCommandDeck"
}, xe = {
	class: "list-selection-hint",
	id: "accountsSelectedHintV2"
}, Se = { class: "toolbar-overflow-menu" }, Ce = { class: "toolbar-overflow-section-title" }, we = ["id", "onClick"], Te = {
	class: "acc-v2-btn-group account-quick-actions",
	id: "accountsQuickActionsV2",
	role: "group",
	"aria-label": "常用账号操作",
	title: "固定显示五项常用账号操作"
}, Ee = ["data-account-shortcut", "onClick"], De = /* @__PURE__ */ n({
	__name: "AccountsToolbar",
	props: {
		state: {},
		capabilities: {},
		getContext: { type: Function },
		invoke: { type: Function },
		notify: { type: Function }
	},
	setup(e, { expose: t }) {
		let n = e, r = x(), a = x(), o = x(), s = _e.map((e) => ({
			title: e,
			items: ve.filter((t) => t.section === e)
		})), u = new Map(ve.map((e) => [e.id, e])), d = M(/* @__PURE__ */ new Set()), f = ye.map((e) => u.get(e)), p = (e) => e.feature ? n.capabilities[e.feature] : void 0, m = (e) => p(e)?.enabled === !1, h = (e) => e.selection && n.state.selectedCount === 0 || d.value.has(e.action) || !!n.state.pending?.[e.action], g = (e) => n.state.labels?.[e.action] || (e.id === "btnArchiveSelectedAccountsV2" && n.state.archived ? "恢复选中" : e.label), _ = (e) => e.id === "btnArchiveSelectedAccountsV2" && n.state.archived ? "把选中的归档账号恢复到默认账号列表" : e.title;
		function b(e) {
			let t = p(e), n = t?.enabled === !1;
			return {
				class: [e.className, { "feature-unavailable": n }],
				disabled: h(e),
				title: n ? `不可用：${t.reason || "缺少必要配置"}` : _(e),
				"data-feature": t ? e.feature : void 0,
				"data-feature-base-title": t ? _(e) : void 0,
				"aria-disabled": t ? n : void 0
			};
		}
		function S(e) {
			a.value?.open && (e.preventDefault(), e.stopPropagation(), a.value.open = !1, o.value?.focus({ preventScroll: !0 }));
		}
		function w() {
			let e = a.value, t = e?.ownerDocument.defaultView, n = r.value?.closest(".ac-toolbar");
			if (!e?.open || !t || !n) return;
			let i = n.getBoundingClientRect().bottom;
			e.style.setProperty("--ac-batch-menu-height", `${Math.max(0, t.innerHeight - i - 12)}px`);
		}
		function O() {
			w();
		}
		async function A(e, t) {
			let r = t.currentTarget;
			if (!(h(e) || m(e) || r.disabled || r.getAttribute("aria-disabled") === "true")) {
				d.value = /* @__PURE__ */ new Set([...d.value, e.action]);
				try {
					await n.invoke(e.action, n.getContext(), r);
				} catch (e) {
					n.notify?.(e instanceof Error ? e.message : "账号操作失败，请稍后重试。");
				} finally {
					let t = new Set(d.value);
					t.delete(e.action), d.value = t;
				}
			}
		}
		let j;
		return l(() => {
			j = r.value?.ownerDocument;
			let e = j?.defaultView;
			e?.addEventListener("resize", w), e?.addEventListener("scroll", w, { passive: !0 });
		}), E(() => {
			let e = j?.defaultView;
			e?.removeEventListener("resize", w), e?.removeEventListener("scroll", w);
		}), t({ refreshQuickActions: () => {} }), (t, n) => (i(), R("div", be, [T("div", {
			ref_key: "toolbar",
			ref: r,
			class: k(["jobs-toolbar-v2 list-action-toolbar", { "has-selection": e.state.selectedCount > 0 }]),
			id: "accountsToolbarV2"
		}, [
			T("span", xe, C(e.state.selectedCount ? `已选 ${e.state.selectedCount} 个账号` : "选择账号后批量操作"), 1),
			T("details", {
				ref_key: "more",
				ref: a,
				class: "toolbar-overflow",
				id: "accountsMoreActionsV2",
				onToggle: O,
				onKeydown: v(S, ["esc"])
			}, [T("summary", {
				ref_key: "summary",
				ref: o
			}, "批量操作", 512), T("div", Se, [(i(!0), R(y, null, c(F(s), (e) => (i(), R("div", {
				key: e.title,
				class: "toolbar-overflow-section toolbar-overflow-section--wide"
			}, [T("span", Ce, C(e.title), 1), (i(!0), R(y, null, c(e.items, (e) => (i(), R("button", D({
				key: e.id,
				id: e.id,
				type: "button"
			}, { ref_for: !0 }, b(e), { onClick: (t) => A(e, t) }), C(g(e)), 17, we))), 128))]))), 128))])], 544),
			T("div", Te, [(i(!0), R(y, null, c(F(f), (e) => (i(), R("button", D({
				key: e.id,
				"data-account-shortcut": e.id,
				type: "button"
			}, { ref_for: !0 }, b(e), { onClick: (t) => A(e, t) }), C(g(e)), 17, Ee))), 128))])
		], 2)]));
	}
}), Oe = { class: "ac-filter-fields" }, ke = {
	key: 0,
	class: "ac-filter-field"
}, Ae = ["value"], je = {
	key: 1,
	class: "list-filter-options"
}, Me = { class: "ac-sr-only" }, Ne = { class: "list-filter-option" }, Pe = ["checked"], Fe = {
	key: 0,
	class: "ac-filter-group-title"
}, Ie = [
	"value",
	"checked",
	"onChange"
], Le = { key: 0 }, Re = [
	"type",
	"inputmode",
	"value",
	"placeholder",
	"onInput"
], ze = { class: "list-filter-actions" }, Be = /* @__PURE__ */ n({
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
		let n = e, r = t, o = x("id"), l = A(() => n.column || te.find((e) => e.key === o.value) || te[0]), u = A(() => n.column ? re(n.query, n.column) : te.some((e) => re(n.query, e))), d = A(() => J(n.query, n.label, n.facets).find((e) => e.key === l.value.key)?.label || ""), f = A(() => Y(n.query, n.facets, l.value, n.label)), p = A(() => ne(n.query, l.value.key)), m = A(() => l.value.kind === "date-range" ? ["date_from", "date_to"] : [l.value.key]);
		function h(e, t) {
			let n = new Set(p.value);
			t ? n.add(e) : n.delete(e), r("change", l.value.key, [...n]);
		}
		function b() {
			r("clear", l.value.key), r("update:open", !1);
		}
		return (t, n) => (i(), w(G, {
			label: e.column?.label || "账号",
			"trigger-label": e.column ? void 0 : "筛选",
			active: u.value,
			summary: d.value,
			open: e.open,
			"onUpdate:open": n[4] ||= (e) => r("update:open", e)
		}, {
			default: a(() => [T("div", Oe, [
				e.column ? g("", !0) : (i(), R("label", ke, [n[5] ||= z("筛选列", -1), s(T("select", {
					"onUpdate:modelValue": n[0] ||= (e) => o.value = e,
					"aria-label": "选择账号筛选列"
				}, [(i(!0), R(y, null, c(F(te), (e) => (i(), R("option", {
					key: e.key,
					value: e.key
				}, C(e.label), 9, Ae))), 128))], 512), [[_, o.value]])])),
				l.value.kind === "enum" ? (i(), R("fieldset", je, [
					T("legend", Me, C(l.value.label) + "，可多选", 1),
					T("label", Ne, [T("input", {
						type: "checkbox",
						checked: !p.value.length,
						onChange: n[1] ||= (e) => r("change", l.value.key, [])
					}, null, 40, Pe), n[6] ||= T("span", null, "全部", -1)]),
					(i(!0), R(y, null, c(f.value, (e) => (i(), R("div", {
						key: e.key,
						class: "ac-filter-group"
					}, [e.label ? (i(), R("p", Fe, C(e.label), 1)) : g("", !0), (i(!0), R(y, null, c(e.options, (e) => (i(), R("label", {
						class: "list-filter-option",
						key: e.value
					}, [
						T("input", {
							type: "checkbox",
							value: e.value,
							checked: p.value.includes(e.value),
							onChange: (t) => h(e.value, t.target.checked)
						}, null, 40, Ie),
						T("span", null, C(e.label), 1),
						e.count !== null && e.count !== void 0 ? (i(), R("small", Le, C(e.count), 1)) : g("", !0)
					]))), 128))]))), 128))
				])) : (i(!0), R(y, { key: 2 }, c(m.value, (t, a) => (i(), R("label", {
					key: t,
					class: "ac-filter-field"
				}, [z(C(l.value.kind === "date-range" ? a ? "截止日期" : "开始日期" : l.value.label), 1), T("input", {
					type: l.value.kind === "date-range" ? "date" : "text",
					inputmode: l.value.key === "id" ? "numeric" : void 0,
					value: F(ie)(e.query, t),
					placeholder: l.value.placeholder,
					autocomplete: "off",
					onInput: (e) => r("change", t, e.target.value),
					onKeydown: n[2] ||= v(O((e) => r("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, Re)]))), 128)),
				T("div", ze, [T("button", {
					type: "button",
					onClick: b
				}, "清除此列"), T("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[3] ||= (e) => r("update:open", !1)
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
}), Ve = ["disabled"], He = Symbol("copyAccountEmail"), Ue = /*#__PURE__*/ I(/* @__PURE__ */ n({
	__name: "AccountEmailCopyButton",
	props: {
		email: {},
		disabled: { type: Boolean }
	},
	setup(e) {
		let t = r(He, void 0);
		return (n, r) => e.email?.trim() ? (i(), R("button", {
			key: 0,
			type: "button",
			class: "account-email-copy",
			disabled: e.disabled || !F(t),
			"aria-label": "复制邮箱",
			title: "复制邮箱",
			onClick: r[0] ||= O((n) => F(t)?.(e.email.trim()), ["stop"])
		}, [...r[1] ||= [T("svg", {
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
		}, [T("rect", {
			x: "8",
			y: "8",
			width: "12",
			height: "13",
			rx: "2"
		}), T("path", { d: "M15 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3" })], -1)]], 8, Ve)) : g("", !0);
	}
}), [["__scopeId", "data-v-7218830a"]]), We = [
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
], Ge = [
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
], Ke = Ge.map((e) => e / Ge.reduce((e, t) => e + t, 0) * 1500);
function qe(e) {
	let t = (e, t = "") => `<div class="account-cell-lines"><div class="account-cell-line">${e}</div>${t ? `<div class="account-cell-line account-cell-line--sub">${t}</div>` : ""}</div>`, n = (e) => Array.from(e).length <= 10 ? e : le();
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
var Je = [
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
function Ye(e) {
	if (!(e instanceof Element)) return;
	let t = e.closest("button,[data-copy-id]");
	if (!t || t.hasAttribute("disabled") || t.getAttribute("aria-disabled") === "true" || t.classList.contains("feature-unavailable")) return;
	let n = Je.find((e) => t.hasAttribute(`data-${e}`));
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
var Xe = ["aria-busy"], Ze = ["data-stale"], Qe = [
	"checked",
	"indeterminate",
	"disabled"
], $e = { id: "accountsBodyV2" }, et = ["data-account-row", "onClick"], tt = { class: "col-check" }, nt = [
	"data-account-id",
	"aria-label",
	"checked",
	"disabled",
	"onChange"
], rt = { class: "col-id" }, it = { class: "col-email" }, at = { class: "account-email-line" }, ot = ["disabled", "data-account-detail-id"], st = { class: "acc-v2-email" }, ct = {
	key: 0,
	class: "pill status-used",
	title: "该账号已归档"
}, lt = { class: "acc-v2-sub account-cell-line account-cell-line--sub account-email-meta" }, ut = {
	key: 0,
	class: "account-email-name"
}, dt = ["innerHTML"], ft = {
	key: 1,
	class: "acc-team-membership-badges"
}, pt = {
	key: 0,
	class: "acc-team-pill acc-team-pill--conflict",
	title: "该账号在本地同时关联了多个 Team 工作区"
}, mt = ["title"], ht = { class: "acc-mobile-meta" }, gt = { class: "col-source" }, _t = { class: "col-registration-driver" }, vt = ["data-label"], yt = ["innerHTML"], bt = { class: "col-actions" }, xt = { class: "account-cell-lines acc-v2-actions" }, St = ["disabled", "data-account-detail-id"], Ct = ["disabled"], wt = ["onClick", "innerHTML"], Tt = /* @__PURE__ */ n({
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
		let r = e, s = n, { widths: u, total: f, resize: m, resizeWithKeyboard: h, resetColumns: _ } = oe({
			defaults: Ke,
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
		}), v = x(), S = x(null);
		function D(e) {
			if (!r.stale) return e;
			let t = document.createElement("template");
			return t.innerHTML = e, t.content.querySelectorAll("button,input,select,textarea").forEach((e) => e.setAttribute("disabled", "")), t.content.querySelectorAll("a,[role=\"button\"],[data-copy-id]").forEach((e) => {
				e.setAttribute("aria-disabled", "true"), e.setAttribute("tabindex", "-1");
			}), t.innerHTML;
		}
		let j = A(() => (r.stale && r.loading ? [] : r.items).map((e) => ({
			row: e,
			id: String(e.id),
			cells: Object.fromEntries(We.filter((e) => e.cell).map((t) => [t.cell, D(r.presentation.cell(t.cell, e))])),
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
		function I(e) {
			return `${e.display_name || e.name || e.workspace_id || `#${e.team_id}`} · 角色：${M[String(e.role || "").toLowerCase()] || e.role || "待核验"} · 状态：${{
				joined: "已加入",
				unconfirmed: "待确认",
				left: "已退出"
			}[String(e.membership_state || "").toLowerCase()] || e.membership_state || "未知"} · Team #${e.team_id}`;
		}
		let L = (e) => te.find((t) => t.key === e);
		function B(e, t) {
			if (r.stale || !r.visible) {
				e.preventDefault(), e.stopPropagation();
				return;
			}
			let n = e.target instanceof Element ? e.target : null, i = n?.closest("[data-account-detail-id]");
			if (i) {
				e.preventDefault(), e.stopPropagation(), s("detail", String(t.id), i);
				return;
			}
			let a = Ye(e.target);
			a ? (e.preventDefault(), e.stopPropagation(), S.value = null, s("action", a.action, String(t.id), a.trigger)) : window.matchMedia("(max-width:860px)").matches && !n?.closest("button,a,input,label,[role=\"dialog\"]") && s("detail", String(t.id), null);
		}
		function G() {
			S.value = null;
		}
		function q(e) {
			e.target instanceof Element && e.target.closest(".ac-row-menu") || G();
		}
		return o(() => r.visible, (e) => {
			e || G();
		}), o(() => r.stale, (e) => {
			e && G();
		}), o(() => r.items, (e) => {
			S.value && !e.some((e) => String(e.id) === S.value) && G();
		}), l(() => {
			window.addEventListener("resize", G), window.addEventListener("scroll", q, !0), v.value && s("rendered", v.value);
		}), d(() => {
			v.value && s("rendered", v.value);
		}), E(() => {
			window.removeEventListener("resize", G), window.removeEventListener("scroll", q, !0);
		}), t({
			resetColumns: _,
			closeMenu: G
		}), (t, n) => (i(), R("div", {
			ref_key: "root",
			ref: v,
			class: "accounts-table-v2-wrap ac-table-scroll",
			tabindex: "0",
			"aria-label": "账号列表，可横向滚动",
			"aria-busy": e.loading,
			onScroll: G
		}, [T("table", {
			class: "accounts-table-v2 ac-table",
			style: b({ width: `${F(f)}px` }),
			"data-stale": e.stale || void 0
		}, [
			n[5] ||= T("caption", { class: "ac-sr-only" }, "账号资产，支持跨页选择", -1),
			T("colgroup", null, [(i(!0), R(y, null, c(F(u), (e, t) => (i(), R("col", {
				key: t,
				style: b({ width: `${e}px` })
			}, null, 4))), 128))]),
			T("thead", null, [T("tr", null, [(i(!0), R(y, null, c(F(We), (t, r) => (i(), R("th", {
				key: t.key,
				scope: "col",
				class: k(t.className)
			}, [t.key === "selection" ? (i(), R("input", {
				key: 0,
				id: "accountsSelectAllV2",
				type: "checkbox",
				"aria-label": "全选当前页账号",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.stale || !e.items.length,
				onChange: n[0] ||= (e) => s("selectPage", e.target.checked)
			}, null, 40, Qe)) : t.filter ? (i(), w(Be, {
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
			])) : (i(), R(y, { key: 2 }, [z(C(t.label), 1)], 64)), r ? (i(), w(se, {
				key: 3,
				label: t.label,
				onStart: (e) => F(m)(r, e),
				onNudge: (e) => F(h)(r, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : g("", !0)], 2))), 128))])]),
			T("tbody", $e, [(i(!0), R(y, null, c(j.value, (t) => (i(), R("tr", {
				key: t.id,
				"data-account-row": t.id,
				class: k({ "ac-row-selected": e.selected.has(t.id) }),
				onClick: (e) => B(e, t.row)
			}, [
				T("td", tt, [T("input", {
					type: "checkbox",
					class: "account-row-check",
					"data-account-id": t.id,
					"aria-label": `选择账号 ${t.row.email || t.id}`,
					checked: e.selected.has(t.id),
					disabled: e.stale,
					onChange: (e) => s("select", t.id, e.target.checked)
				}, null, 40, nt)]),
				T("td", rt, [p(U, { text: `#${t.id}` }, null, 8, ["text"])]),
				T("td", it, [
					T("div", at, [
						T("button", {
							type: "button",
							class: "acc-v2-email-link",
							disabled: e.stale,
							"data-account-detail-id": t.id,
							title: "查看账号详情"
						}, [T("span", {
							class: k(["acc-mobile-dot", `is-${t.tone}`]),
							"aria-hidden": "true"
						}, null, 2), T("span", st, C(t.row.email), 1)], 8, ot),
						p(Ue, {
							email: t.row.email,
							disabled: e.stale || !e.visible
						}, null, 8, ["email", "disabled"]),
						t.row.archived ? (i(), R("span", ct, "归档")) : g("", !0)
					]),
					T("div", lt, [
						t.row.team_memberships?.length ? g("", !0) : (i(), R("span", ut, C(t.row.user_name || "-"), 1)),
						T("span", { innerHTML: e.presentation.emailInvalidBadge(t.row) }, null, 8, dt),
						t.row.team_memberships?.length ? (i(), R("span", ft, [t.row.team_memberships.length > 1 ? (i(), R("span", pt, "归属冲突")) : g("", !0), (i(!0), R(y, null, c(t.row.team_memberships, (e) => (i(), R("span", {
							key: String(e.team_id),
							class: "acc-team-pill",
							title: I(e)
						}, C(P(e)), 9, mt))), 128))])) : g("", !0)
					]),
					T("div", ht, C(t.mobile), 1)
				]),
				T("td", gt, [p(U, { text: t.row.email_source || "-" }, null, 8, ["text"])]),
				T("td", _t, [p(U, { text: e.presentation.registrationDriverLabel(t.row.registration_driver) }, null, 8, ["text"])]),
				(i(!0), R(y, null, c(F(We).filter((e) => e.cell), (e) => (i(), R("td", {
					key: e.key,
					class: k(e.className),
					"data-label": e.label
				}, [T("div", {
					class: "ac-legacy-cell",
					innerHTML: t.cells[e.cell]
				}, null, 8, yt)], 10, vt))), 128)),
				T("td", bt, [T("div", xt, [T("button", {
					type: "button",
					class: "acc-v2-detail",
					disabled: e.stale,
					"data-account-detail-id": t.id
				}, "详情", 8, St), p(F(K), {
					open: e.visible && !e.stale && S.value === t.id,
					modal: !1,
					"onUpdate:open": (e) => S.value = e ? t.id : null
				}, {
					default: a(() => [p(F(H), { "as-child": "" }, {
						default: a(() => [T("button", {
							type: "button",
							class: "acc-v2-more-btn",
							disabled: e.stale,
							"aria-label": "更多账号操作"
						}, "更多", 8, Ct)]),
						_: 1
					}), p(F(V), null, {
						default: a(() => [p(F(W), {
							class: "ac-row-menu accounts-table-v2",
							"data-account-menu": t.id,
							side: "bottom",
							align: "end",
							"side-offset": 4,
							"collision-padding": 8,
							onOpenAutoFocus: n[3] ||= O(() => {}, ["prevent"])
						}, {
							default: a(() => [T("div", {
								class: "acc-v2-more-menu ac-menu-content",
								onClick: (e) => B(e, t.row),
								innerHTML: t.menu
							}, null, 8, wt)]),
							_: 2
						}, 1032, ["data-account-menu"])]),
						_: 2
					}, 1024)]),
					_: 2
				}, 1032, ["open", "onUpdate:open"])])])
			], 10, et))), 128)), j.value.length ? g("", !0) : (i(), w(ce, {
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
		], 12, Ze)], 40, Xe));
	}
}), Et = 3e4, Dt = [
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
function Z(e) {
	return Array.isArray(e) ? e.map(Z) : e && typeof e == "object" ? Object.fromEntries(Object.entries(e).map(([e, t]) => [e, Z(t)])) : e;
}
function Ot(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(Ot), Object.freeze(e)), e;
}
function kt(e) {
	return Ot(Z(e));
}
function At(e) {
	let t = String(e);
	if (!/^[1-9]\d*$/.test(t) || !Number.isSafeInteger(Number(t))) throw Error("账号 ID 无效");
	return t;
}
function jt() {
	throw new DOMException("读取已失效", "AbortError");
}
function Mt(e) {
	return Z({
		account_promotions: e.account_promotions ?? null,
		promotion_query_snapshot: e.promotion_query_snapshot ?? null,
		plan_check_country_results: e.plan_check_country_results ?? []
	});
}
function Nt(n, r) {
	let i = M(n.normalize()), a = M([]), o = M({}), s = M([]), c = M(null), l = x(0), u = x(1), d = x(20), f = x(!1), p = x(!1), m = x(!1), g = x(""), _ = x(!1), v = x(""), y = M(/* @__PURE__ */ new Set()), b = M({}), S = x(""), C = A(() => Math.max(1, Math.ceil(l.value / d.value))), w = A(() => n.toLegacy(i.value, {
		paged: "1",
		page: u.value,
		page_size: d.value
	}).toString()), T = A(() => S.value !== w.value), E = A(() => a.value.length > 0 && a.value.every((e) => y.value.has(String(e.id)))), D = A(() => !E.value && a.value.some((e) => y.value.has(String(e.id)))), O = 0, k = 0, j = 0, N = 0, P = !1, F = !1, I, L, R, z, B, V = "", H, U, W = /* @__PURE__ */ new Map(), G = /* @__PURE__ */ new Map(), K = () => typeof document > "u" || !document.hidden, q = () => !P && m.value && K(), ee = (e, t) => e === O && t === w.value && q();
	function J(e) {
		return [...G.values()].some((t) => t === e);
	}
	function Y() {
		let e = /* @__PURE__ */ new Set([...a.value.map((e) => String(e.id)), ...G.values()]);
		for (let [t, n] of W) e.has(t) || (n.request?.controller.abort(), W.delete(t));
	}
	function te() {
		for (let e of W.values()) e.request?.controller.abort(), e.request = void 0, ++e.version;
	}
	function ne() {
		++O, ++k, I?.abort(), L?.abort(), I = L = void 0, clearTimeout(R), clearTimeout(B), R = B = void 0, f.value = p.value = !1;
	}
	function re() {
		clearTimeout(R), R = void 0, q() && H !== i.value.q && (R = setTimeout(() => {
			le();
		}, 5e3));
	}
	function ie(e) {
		let t = Z(e);
		for (let e of Dt) {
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
	function ae(e) {
		a.value = Z(e);
		for (let e of a.value) {
			let t = String(e.id), n = W.get(t);
			n?.request?.controller.abort(), W.set(t, {
				revision: "",
				version: (n?.version ?? 0) + 1,
				details: Mt(e)
			});
		}
		Y();
	}
	async function oe(e) {
		if (ne(), !q()) return;
		let t = O, c = new AbortController(), p = n.toLegacy(i.value).toString(), m = !e || U?.filter !== p || Date.now() - U.readAt >= Et;
		m && (U = void 0), I = c, f.value = !0;
		try {
			for (let e = 0; e < 2; e++) {
				let n = w.value, a = Z(i.value), f = u.value, h = d.value, v = m && !U, y = await r.list(a, f, h, c.signal, { includeFacets: v });
				if (!ee(t, n)) return;
				v && (o.value = ie(y.facets), U = {
					filter: p,
					readAt: Date.now()
				});
				let b = Math.max(1, Math.ceil(y.total / h));
				if (f > b) {
					if (u.value = b, !e) continue;
					g.value = "列表范围已变化，请刷新后重试";
					return;
				}
				ae(y.items), l.value = y.total, s.value = Z(y.search_terms), S.value = n, V = "", g.value = "", _.value = !1, H = void 0;
				return;
			}
		} catch (e) {
			if (t !== O || !q() || ue(e)) return;
			g.value = e instanceof Error ? e.message : "加载账号失败", e instanceof de && e.code === "account_search_invalid" && (H = i.value.q, _.value = !0, U = void 0, a.value = [], l.value = 0, s.value = [], o.value = {}, Y());
		} finally {
			t === O && (f.value = !1, I = void 0, re());
		}
	}
	function se() {
		return oe(!1);
	}
	function ce(e, t, n) {
		let r = Z(e);
		for (let e of n) delete r[e];
		Object.assign(r, Z(t));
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
	async function le() {
		if (clearTimeout(R), R = void 0, !q() || f.value || p.value || T.value || H === i.value.q) {
			re();
			return;
		}
		let e = O, t = w.value, n = new AbortController();
		L = n, p.value = !0;
		try {
			let o = await r.statuses(Z(i.value), u.value, d.value, n.signal);
			if (!ee(e, t)) return;
			let s = new Map(a.value.map((e) => [String(e.id), e]));
			if (o.total !== l.value || o.items.length !== a.value.length || o.items.some((e, t) => String(e.id) !== String(a.value[t]?.id)) || new Set(o.items.map((e) => e.id)).size !== o.items.length) {
				await se();
				return;
			}
			if (c.value = Z(o.queue), V === o.revision) return;
			let f = (e) => e === "queued" || e === "running", p = !1;
			a.value = o.items.map((e) => {
				let t = s.get(String(e.id));
				return (f(t.plan_check_status) && !f(e.plan_check_status) || f(t.extract_link_status) && !f(e.extract_link_status)) && (p = !0), ce(t, e, o.status_fields);
			}), V = o.revision, p && await se();
		} catch (n) {
			ee(e, t) && n instanceof de && n.code === "account_search_invalid" && (H = i.value.q, _.value = !0, g.value = n instanceof Error ? n.message : "筛选语法无效", U = void 0, a.value = [], l.value = 0, o.value = {}, s.value = [], Y());
		} finally {
			e === O && (p.value = !1, L = void 0, re());
		}
	}
	function X(e = 0, n = !1) {
		if (ne(), !q()) return;
		let r = k, i = () => {
			r === k && q() && oe(n);
		};
		e ? B = setTimeout(i, e) : t(i);
	}
	function fe() {
		y.value = /* @__PURE__ */ new Set(), b.value = {}, ++j;
	}
	function pe(e, t = 0) {
		if (P) return;
		let r = n.normalize(e);
		clearTimeout(z), z = void 0, n.toLegacy(r).toString() === n.toLegacy(i.value).toString() && r.limit === i.value.limit ? v.value = r.q : (i.value = Z(r), v.value = r.q, u.value = 1, fe(), _.value = !1, g.value = "", H = void 0, X(t));
	}
	function me(e, t = 0) {
		pe({
			...Z(i.value),
			...Z(e)
		}, t);
	}
	function he(e, t = 0) {
		me({ filters: {
			...Z(i.value.filters),
			...Z(e)
		} }, t);
	}
	function ge(e) {
		me({ archived: e ? "only" : "0" });
	}
	function _e(e) {
		me(e === "team" ? {
			team_scope: "team",
			archived: "all"
		} : e === "archived" ? {
			team_scope: "all",
			archived: "only"
		} : {
			team_scope: "non_team",
			archived: "0"
		});
	}
	function ve() {
		pe(n.normalize({
			archived: i.value.archived,
			team_scope: i.value.team_scope
		}));
	}
	function ye(e) {
		if (P || !Number.isFinite(e)) return;
		let t = Math.min(C.value, Math.max(1, Math.floor(e)));
		t !== u.value && (u.value = t, X(0, !0));
	}
	function be(e) {
		if (P || !Number.isFinite(e) || e < 1) return;
		let t = Math.min(500, Math.floor(e));
		t !== d.value && (d.value = t, u.value = 1, X(0, !0));
	}
	function xe(e) {
		v.value = e, clearTimeout(z), z = void 0, !F && !P && (z = setTimeout(() => {
			me({ q: v.value });
		}, 250));
	}
	function Se() {
		F = !0, clearTimeout(z), z = void 0;
	}
	function Ce(e) {
		F = !1, xe(e);
	}
	function we() {
		F || (clearTimeout(z), me({ q: v.value }));
	}
	function Te() {
		F = !1, clearTimeout(z), me({ q: "" });
	}
	function Ee(e) {
		me({ q: e.query_without });
	}
	function De(e, t) {
		if (P) return;
		if (t && (T.value || _.value)) throw Error("当前筛选结果尚未加载");
		let n = At(e), r = a.value.find((e) => String(e.id) === n);
		if (t && !r) throw Error("账号不在当前页");
		let i = new Set(y.value), o = { ...b.value };
		t ? (i.add(n), r?.email?.trim() ? o[n] = r.email : delete o[n]) : (i.delete(n), delete o[n]), y.value = i, b.value = o, ++j;
	}
	function Oe(e) {
		for (let t of a.value) De(String(t.id), e);
	}
	function ke(e) {
		for (let t of e) De(t, !1);
	}
	function Ae(e = {}) {
		let t = [...new Set((e.ids ?? [...y.value]).map(At))], n = {}, r = new Map(a.value.map((e) => [String(e.id), e]));
		for (let e of t) {
			let t = r.has(e) ? r.get(e)?.email : b.value[e];
			t && (n[e] = t);
		}
		if (e.requireEmails && (t.length > 500 || t.some((e) => !n[e]?.trim()))) throw Error(t.length > 500 ? "一次最多处理 500 个账号" : "账号邮箱快照不完整，请刷新后重新选择");
		return kt({
			query: i.value,
			ids: t,
			expectedEmails: n,
			created_at: (/* @__PURE__ */ new Date()).toISOString(),
			source: "accounts",
			generation: j
		});
	}
	function je(e = {}) {
		let t = Ae(e), n = new Set(t.ids);
		return kt({
			accountIds: t.ids,
			expectedEmails: t.expectedEmails,
			querySnapshot: t.query,
			archived: t.query.archived,
			rowHints: a.value.filter((e) => n.has(String(e.id)))
		});
	}
	function Me(e) {
		let t = a.value.find((t) => String(t.id) === e);
		return t ? kt(t) : void 0;
	}
	async function Ne(e) {
		q() && J(e) || jt();
		let t = W.get(e);
		if (t || jt(), t.details) return kt({
			accountId: e,
			revision: t.revision,
			item: t.details
		});
		if (t.request) return t.request.promise;
		let n = new AbortController(), i = t.version, o = r.planDetails(e, n.signal).then(async (n) => {
			q() && J(e) || jt();
			let r = W.get(e);
			return r || jt(), r !== t || r.version !== i ? Ne(e) : (r.details = Z(n.item), a.value = a.value.map((t) => String(t.id) === e ? {
				...t,
				...Z(n.item)
			} : t), kt({
				accountId: e,
				revision: r.revision,
				item: r.details
			}));
		}, (n) => {
			q() && J(e) || jt();
			let r = W.get(e);
			if (r && (r !== t || r.version !== i)) return Ne(e);
			throw n;
		}).finally(() => {
			t.request?.promise === o && (t.request = void 0), Y();
		});
		return t.request = {
			version: i,
			controller: n,
			promise: o
		}, o;
	}
	async function Pe(e, t) {
		let n = At(e);
		for (;;) {
			G.get(t) === n && q() || jt();
			let e = W.get(n), r = e?.version, i;
			try {
				i = await Ne(n);
			} catch (e) {
				throw G.get(t) === n && q() || jt(), e;
			}
			if (G.get(t) === n && q() || jt(), W.get(n) === e && e?.version === r) return i;
		}
	}
	function Fe(e) {
		let t = At(e), n = ++N;
		if (!W.has(t)) throw Error("账号详情已失效，请刷新列表");
		return G.set(n, t), {
			openGeneration: n,
			loadPlanDetails: Pe,
			release() {
				if (G.delete(n)) {
					if (!J(t)) {
						let e = W.get(t);
						e?.request && (e.request.controller.abort(), e.request = void 0, ++e.version);
					}
					Y();
				}
			}
		};
	}
	function Ie(e) {
		P || e === m.value || (m.value = e, e ? X() : (ne(), te(), G.clear(), Y()));
	}
	function Le() {
		K() ? m.value && X() : (ne(), te());
	}
	return typeof document < "u" && document.addEventListener("visibilitychange", Le), h(() => {
		P = !0, ne(), clearTimeout(z), te(), G.clear(), W.clear(), typeof document < "u" && document.removeEventListener("visibilitychange", Le);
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
		error: e(g),
		invalidSearch: e(_),
		draftSearch: e(v),
		renderedSignature: e(S),
		signature: w,
		stale: T,
		pageSelected: E,
		pageIndeterminate: D,
		refresh: se,
		pollStatuses: le,
		setVisible: Ie,
		setPage: ye,
		setSize: be,
		setArchived: ge,
		setViewScope: _e,
		commitQuery: pe,
		updateQuery: me,
		updateFilters: he,
		resetFilters: ve,
		setSearchDraft: xe,
		compositionStart: Se,
		compositionEnd: Ce,
		submitSearch: we,
		clearSearch: Te,
		removeSearchTerm: Ee,
		toggle: De,
		togglePage: Oe,
		clearSelection: fe,
		removeAcknowledgedSelection: ke,
		getAccountSelectionSnapshot: Ae,
		getActionContext: je,
		getRowSnapshot: Me,
		openPlanDetailsConsumer: Fe,
		loadPlanDetails: Pe
	};
}
// src/features/accounts/AccountsList.vue?vue&type=script&setup=true&lang.ts
var Pt = {
	class: "ac-root",
	"aria-label": "账号列表"
}, Ft = { class: "ac-toolbar" }, It = {
	key: 0,
	class: "ac-toolbar-main"
}, Lt = { class: "ac-toolbar-utilities" }, Rt = { class: "ac-mobile-filters" }, zt = ["disabled"], Bt = { class: "ac-toolbar-filters" }, Vt = [
	"value",
	"aria-invalid",
	"onKeydown"
], Ht = {
	key: 0,
	id: "accountAdvancedSearchErrorV2",
	class: "ac-feedback",
	role: "alert"
}, Ut = {
	key: 1,
	class: "ac-feedback",
	role: "alert"
}, Wt = /* @__PURE__ */ n({
	__name: "AccountsList",
	props: {
		adapter: {},
		api: {},
		presentation: {},
		callbacks: {}
	},
	setup(e, { expose: t }) {
		let n = e, r = Nt(n.adapter, n.api), { query: a, items: c, facets: l, searchTerms: u, total: d, page: m, size: h, pages: _, selected: y, loading: b, error: S, visible: w, invalidSearch: D, draftSearch: k, stale: j, pageSelected: M, pageIndeterminate: N } = r, I = x(), L = x(), z = x(null), B = x(typeof document > "u" || !document.hidden), V = x(""), H = /* @__PURE__ */ new Set(), U = te.find((e) => e.key === "email_status"), W = A(() => [...J(a.value, n.presentation.facetLabel, l.value), ...u.value.map((e, t) => ({
			key: `search:${t}`,
			label: `${e.label}：${e.display_value}`,
			title: `高级搜索 · 同时满足：${e.label}：${e.display_value}`,
			removeLabel: `移除${e.label}：${e.display_value}`
		}))]);
		function G(e, t) {
			e === "plan" ? r.updateQuery({ plan: [...t] }) : e === "date_from" || e === "date_to" ? r.updateQuery({ [e]: String(t) }) : e === "id" || e === "email" ? r.updateFilters({ [e]: String(t) }, 250) : r.updateFilters({ [e]: [...t] });
		}
		function K(e) {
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
			let t = te.find((t) => t.key === e);
			t && G(t.key, t.kind === "text" ? "" : []);
		}
		function Y(e) {
			V.value = e instanceof Error ? e.message : "账号操作暂不可用", n.callbacks.notify?.(V.value);
		}
		async function ne(e, t, i) {
			if (j.value || !w.value || !B.value) return;
			let a = JSON.stringify([t, e]);
			if (!H.has(a)) {
				H.add(a), V.value = "";
				try {
					let a = r.getActionContext({
						ids: [t],
						requireEmails: e.startsWith("account-email-invalid:")
					});
					await n.callbacks.invoke(e, a, i);
				} catch (e) {
					Y(e);
				} finally {
					H.delete(a);
				}
			}
		}
		function re(e, t) {
			if (j.value || !w.value || !B.value) return;
			V.value = "";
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
		function ie(e) {
			e || (z.value = null, n.callbacks.closeConsumers?.(!1)), r.setVisible(e);
		}
		function ae(e) {
			z.value = null, r.setArchived(e);
		}
		function oe(e) {
			z.value = null, r.setViewScope(e);
		}
		function se() {
			r.clearSearch(), L.value?.focus();
		}
		function ce() {
			I.value?.resetColumns();
		}
		o([
			r.selected,
			r.selectedEmails,
			d,
			m,
			h,
			a,
			b,
			w
		], () => n.callbacks.onStateChange?.(Object.freeze({
			selectedIds: Object.freeze([...y.value]),
			selectedEmails: Object.freeze({ ...r.selectedEmails.value }),
			total: d.value,
			page: m.value,
			size: h.value,
			archived: a.value.archived,
			loading: b.value,
			visible: w.value
		})), {
			immediate: !0,
			flush: "post"
		});
		let le = () => {
			B.value = !document.hidden, document.hidden && (z.value = null, n.callbacks.closeConsumers?.());
		};
		return typeof document < "u" && document.addEventListener("visibilitychange", le), E(() => {
			typeof document < "u" && document.removeEventListener("visibilitychange", le), n.callbacks.closeConsumers?.();
		}), t({
			refresh: r.refresh,
			pollStatuses: r.pollStatuses,
			setVisible: ie,
			setArchived: ae,
			setViewScope: oe,
			openDetail: re,
			setPage: r.setPage,
			setSize: r.setSize,
			closeMoreMenus: () => I.value?.closeMenu(),
			updateQuery: r.updateQuery,
			updateFilters: r.updateFilters,
			resetFilters: r.resetFilters,
			resetColumns: ce,
			getAccountSelectionSnapshot: r.getAccountSelectionSnapshot,
			getActionContext: r.getActionContext,
			getRowSnapshot: r.getRowSnapshot,
			openPlanDetailsConsumer: r.openPlanDetailsConsumer,
			removeAcknowledgedSelection: r.removeAcknowledgedSelection,
			clearSelection: r.clearSelection
		}), (t, n) => s((i(), R("section", Pt, [
			f(t.$slots, "banner"),
			T("div", Ft, [
				W.value.length ? (i(), R("div", It, [p(q, {
					items: W.value,
					onRemove: K
				}, null, 8, ["items"])])) : g("", !0),
				f(t.$slots, "actions"),
				T("div", Lt, [
					T("div", Rt, [p(Be, {
						query: F(a),
						facets: F(l),
						label: e.presentation.facetLabel,
						open: B.value && z.value === "all",
						"onUpdate:open": n[0] ||= (e) => z.value = e ? "all" : null,
						onChange: G,
						onClear: K
					}, null, 8, [
						"query",
						"facets",
						"label",
						"open"
					])]),
					T("button", {
						id: "btnResetAccountFiltersV2",
						type: "button",
						class: "ac-link",
						title: "清除全部列筛选",
						onClick: n[1] ||= (...e) => F(r).resetFilters && F(r).resetFilters(...e)
					}, "清筛"),
					T("button", {
						id: "btnResetAccountsColumnsV2",
						type: "button",
						class: "ac-link",
						title: "恢复账号列表默认列宽",
						onClick: ce
					}, "恢复列宽"),
					T("button", {
						id: "btnRefreshAccountsV2",
						type: "button",
						class: "ac-button ui-refresh-button",
						disabled: F(b),
						onClick: n[2] ||= (...e) => F(r).refresh && F(r).refresh(...e)
					}, C(F(b) ? "刷新中…" : "刷新"), 9, zt),
					T("div", Bt, [
						T("form", {
							class: "ac-search",
							role: "search",
							onSubmit: n[6] ||= O((...e) => F(r).submitSearch && F(r).submitSearch(...e), ["prevent"])
						}, [
							n[11] ||= T("label", { for: "accountAdvancedSearchV2" }, "高级搜索", -1),
							T("input", {
								id: "accountAdvancedSearchV2",
								ref_key: "search",
								ref: L,
								type: "search",
								value: F(k),
								placeholder: "空格或 / 组合，如：协议 jp",
								autocomplete: "off",
								"aria-describedby": "accountAdvancedSearchHintV2 accountAdvancedSearchErrorV2",
								"aria-invalid": F(D) || void 0,
								onKeydown: v(O(se, ["prevent"]), ["esc"]),
								onInput: n[3] ||= (e) => F(r).setSearchDraft(e.target.value),
								onCompositionstart: n[4] ||= (...e) => F(r).compositionStart && F(r).compositionStart(...e),
								onCompositionend: n[5] ||= (e) => F(r).compositionEnd(e.target.value)
							}, null, 40, Vt),
							F(k) ? (i(), R("button", {
								key: 0,
								type: "button",
								"aria-label": "清空高级搜索",
								title: "清空高级搜索",
								onClick: se
							}, "×")) : g("", !0)
						], 32),
						n[12] ||= T("span", {
							id: "accountAdvancedSearchHintV2",
							class: "ac-sr-only"
						}, "空格或 / 表示同时满足；支持方式、地区、邮箱、姓名、来源、备注、ID。完整文字加双引号。", -1),
						p(Be, {
							column: F(U),
							query: F(a),
							facets: F(l),
							label: e.presentation.facetLabel,
							open: B.value && z.value === "email_status",
							"onUpdate:open": n[7] ||= (e) => z.value = e ? "email_status" : null,
							onChange: G,
							onClear: K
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
			f(t.$slots, "feedback"),
			F(D) ? (i(), R("p", Ht, C(F(S)), 1)) : V.value || F(S) && F(c).length ? (i(), R("div", Ut, [T("span", null, C(V.value || F(S)), 1), F(S) ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "ac-link",
				onClick: n[8] ||= (...e) => F(r).refresh && F(r).refresh(...e)
			}, "重试")) : g("", !0)])) : g("", !0),
			p(Tt, {
				ref_key: "table",
				ref: I,
				items: F(c),
				selected: F(y),
				query: F(a),
				facets: F(l),
				presentation: e.presentation,
				loading: F(b),
				error: F(S),
				"invalid-search": F(D),
				stale: F(j),
				visible: F(w) && B.value,
				"page-selected": F(M),
				"page-indeterminate": F(N),
				"open-filter": z.value,
				"onUpdate:openFilter": n[9] ||= (e) => z.value = e,
				onFilter: G,
				onClearFilter: K,
				onSelect: F(r).toggle,
				onSelectPage: F(r).togglePage,
				onAction: ne,
				onDetail: re,
				onRetry: F(r).refresh,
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
			p(ee, {
				compact: "",
				page: F(m),
				size: F(h),
				pages: F(_),
				total: F(d),
				busy: F(b),
				"page-sizes": [
					10,
					20,
					30,
					50,
					100
				],
				label: "账号列表分页",
				"onUpdate:page": F(r).setPage,
				"onUpdate:size": F(r).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 512)), [[P, F(w)]]);
	}
});
// src/features/accounts/useAccountDetail.ts
function Gt(e) {
	return JSON.parse(JSON.stringify(e));
}
function Kt(e, t) {
	if (!e || typeof e != "object" || !("accountId" in e) || String(e.accountId) !== t || !("item" in e) || !e.item || typeof e.item != "object" || Array.isArray(e.item) || "id" in e.item && e.item.id != null && String(e.item.id) !== t) throw Error("账号详情响应不匹配");
	return Gt(e.item);
}
function qt(e, t) {
	let n = M(null), r = M(0), i = A(() => n.value !== null), a = A(() => n.value ? String(n.value.id) : ""), o = null, s = (e) => o === e && r.value === e.generation;
	function c(e) {
		n.value = { ...e.account };
	}
	async function l(n) {
		try {
			let e = await n.lease.loadPlanDetails(n.id, n.lease.openGeneration);
			if (!s(n)) return;
			Object.assign(n.account, Kt(e, n.id)), c(n);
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
		let s = Gt(n);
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
		account: L(n),
		generation: L(r),
		isOpen: i,
		accountId: a,
		open: d,
		close: u
	};
}
// src/features/accounts/AccountDetail.vue?vue&type=script&setup=true&lang.ts
var Jt = ["aria-hidden"], Yt = ["data-account-id"], Xt = { class: "account-detail-head" }, Zt = { class: "account-detail-heading" }, Qt = { class: "account-detail-email" }, $t = { id: "accountDetailTitle" }, en = { id: "accountDetailSubtitle" }, tn = ["innerHTML"], nn = /* @__PURE__ */ n({
	__name: "AccountDetail",
	props: {
		api: {},
		presentation: {},
		callbacks: {}
	},
	setup(e, { expose: n }) {
		let r = e, a = x(), o = x(), s = !1, c = null;
		function l() {
			let e = c;
			c = null, e?.isConnected && e.focus({ preventScroll: !0 });
		}
		let d = qt(r.api, {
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
		}), { account: f, accountId: m, isOpen: h } = d, g = A(() => f.value ? f.value.email || `账号 #${f.value.id}` : "账号详情"), _ = A(() => f.value ? `账号 #${f.value.id} · ${r.presentation.sourceLabel(f.value.email_source) || "未知来源"}` : ""), y = A(() => f.value ? r.presentation.renderBody(f.value) : "");
		function b(e, t, n, r) {
			let i = typeof document < "u" && document.activeElement instanceof HTMLElement ? document.activeElement : null;
			return d.open(e, t, n, r || i);
		}
		function D(e = !0) {
			d.close(e);
		}
		function j(e) {
			let t = e.currentTarget.querySelector("button:not(:disabled)");
			e.shiftKey && document.activeElement === t ? (e.preventDefault(), o.value?.focus()) : !e.shiftKey && document.activeElement === o.value && (e.preventDefault(), t?.focus());
		}
		return E(() => {
			s = !0, d.close();
		}), u(() => {
			r.callbacks.syncModalScrollLock(), l();
		}), n({
			open: b,
			close: D
		}), (e, t) => (i(), w(S, { to: "#accountDetailHost" }, [T("div", {
			id: "accountDetailBackdrop",
			class: k(["account-detail-backdrop", { hidden: !F(h) }]),
			"aria-hidden": !F(h),
			onClick: t[2] ||= O((e) => D(), ["self"])
		}, [T("section", {
			id: "accountDetailDrawer",
			class: k(["account-detail-dialog", { hidden: !F(h) }]),
			"data-account-id": F(h) ? F(m) : void 0,
			role: "dialog",
			"aria-modal": "true",
			"aria-labelledby": "accountDetailTitle",
			onKeydown: [t[1] ||= v(O((e) => D(), ["stop", "prevent"]), ["esc"]), v(j, ["tab"])]
		}, [T("header", Xt, [T("div", Zt, [
			t[3] ||= T("div", { class: "data-panel-kicker" }, "账号详情", -1),
			T("div", Qt, [T("h2", $t, C(g.value), 1), p(Ue, { email: F(f)?.email }, null, 8, ["email"])]),
			T("p", en, C(_.value), 1)
		]), T("button", {
			id: "btnCloseAccountDetail",
			ref_key: "closeButton",
			ref: a,
			type: "button",
			class: "account-detail-close",
			"aria-label": "关闭账号详情",
			onClick: t[0] ||= (e) => D()
		}, "×", 512)]), T("div", {
			id: "accountDetailBody",
			ref_key: "detailBody",
			ref: o,
			class: "account-detail-body",
			tabindex: "0",
			role: "region",
			"aria-label": "账号详细信息",
			innerHTML: y.value
		}, null, 8, tn)], 42, Yt)], 10, Jt)]));
	}
}), rn = (e) => e === "only" ? "已归档账号" : e === "all" ? "全部账号" : "未归档账号", an = (e) => ({
	running: "进行中",
	completed: "已完成",
	interrupted: "已中断"
})[String(e)] || String(e ?? ""), on = (e) => ({
	deactivated_skipped: "已废跳过",
	rejected: "未能入队",
	failed: "查活失败",
	error: "执行异常",
	attention_required: "执行失败",
	interrupted: "执行中断"
})[String(e)] || String(e ?? ""), sn = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : String(e);
function cn(e) {
	return e && typeof e == "object" ? e : {};
}
function ln(e) {
	return Object.freeze((Array.isArray(e) ? e : []).map((e) => Object.freeze({ ...cn(e) })));
}
function un(e) {
	let n = x(!1), r = x(!1), i = x(!1), a = x("0"), s = x(3), c = x(!1), l = x(""), u = x(1), d = x(1), f = x(null), p = M([]), m = M([]), g = x(0), _ = x(0), v = x(!1), y = x(!1), b = x(""), S = x(!1), C = x(!1), w = x(!1), T = null, E = 0, D = 0, O = !1, k, j, N, P = () => typeof document > "u" || !document.hidden, F = A(() => v.value ? `共 ${g.value} 条 · 第 ${u.value} 页` : ""), I = A(() => y.value ? `共 ${_.value} 条 · 第 ${d.value} 页` : "");
	async function L(t, n = {}, r = new AbortController()) {
		let i = setTimeout(() => r.abort(), 3e4);
		try {
			return cn(await e.request(t, {
				...n,
				signal: r.signal
			}));
		} finally {
			clearTimeout(i);
		}
	}
	function R() {
		for (let t of [e.refreshAccounts, e.refreshSummary]) try {
			Promise.resolve(t()).catch(() => {});
		} catch {}
	}
	function z(t) {
		O || (a.value = t.archived, s.value = Math.min(16, e.operationWorkers()), l.value = "", n.value = !0);
	}
	async function B() {
		let r = Number(s.value);
		if (!(O || c.value || !Number.isInteger(r) || r < 1 || r > 16)) {
			c.value = !0;
			try {
				T ||= e.randomUUID();
				let i = await L("/api/accounts/inspections", {
					method: "POST",
					headers: { "Content-Type": "application/json" },
					body: JSON.stringify({
						workers: r,
						archived: a.value,
						idempotency_key: T
					})
				});
				if (T = null, w.value = !0, O || (n.value = !1, e.notify(i.created ? "巡检已加入统一任务队列" : "已有本次巡检记录，已打开任务中心"), await t(), O)) return;
				try {
					await e.openTasks({ filters: {
						type: "account_inspection_batch",
						target: ""
					} });
				} catch (t) {
					O || e.notify(`巡检请求已处理，打开任务失败：${sn(t)}`);
				}
			} catch (e) {
				O || (l.value = `巡检启动请求失败：${sn(e)}。可查看巡检历史，或使用当前提交再次确认。`);
			} finally {
				c.value = !1;
			}
		}
	}
	function V() {
		O || (u.value = 1, ++E, r.value = !0, U());
	}
	function H(e) {
		S.value || (u.value = Math.max(1, u.value + e), ++E, U());
	}
	async function U() {
		if (O || S.value || !r.value || !P()) return;
		S.value = !0;
		let t = u.value, n = E, i = new AbortController();
		k = i;
		try {
			let e = await L(`/api/accounts/inspections?page=${t}`, {}, i);
			if (O || i.signal.aborted || !r.value || t !== u.value || n !== E) return;
			let a = w.value;
			w.value = !!e.active, a && !w.value && R(), p.value = ln(e.items), g.value = Number(e.total), v.value = !0;
		} catch (t) {
			!O && r.value && P() && n === E && e.notify(`读取巡检历史失败：${sn(t)}`);
		} finally {
			S.value = !1, k === i && (k = void 0), n !== E && !O && r.value && P() && U();
		}
	}
	function W(e) {
		O || (f.value = Number(e), d.value = 1, ++D, y.value = !1, b.value = "", m.value = [], i.value = !0, K());
	}
	function G(e) {
		C.value || (d.value = Math.max(1, d.value + e), ++D, K());
	}
	async function K() {
		if (O || C.value || !f.value || !i.value || !P()) return;
		C.value = !0;
		let e = f.value, t = d.value, n = D, r = new AbortController();
		j = r;
		try {
			let a = await L(`/api/accounts/inspections/${e}/failures?page=${t}`, {}, r);
			if (O || r.signal.aborted || !i.value || e !== f.value || t !== d.value || n !== D) return;
			m.value = ln(a.items), _.value = Number(a.total), y.value = !0, b.value = "";
		} catch (e) {
			!O && i.value && P() && n === D && (b.value = `读取失败：${sn(e)}，可点击刷新重试。`);
		} finally {
			C.value = !1, j === r && (j = void 0), n !== D && !O && i.value && P() && K();
		}
	}
	async function q(t) {
		if (!O) try {
			if (await L(`/api/accounts/inspections/${Number(t)}/cancel`, { method: "POST" }), O) return;
			e.notify("已请求停止，将在安全检查点结束"), U();
		} catch (t) {
			O || e.notify(`停止巡检失败：${sn(t)}`);
		}
	}
	function ee(e) {
		e && e !== "start" || (n.value = !1), e && e !== "history" || (r.value = !1, ++E, k?.abort()), e && e !== "failures" || (i.value = !1, ++D, j?.abort());
	}
	function J() {
		N !== void 0 && (clearInterval(N), N = void 0), !O && P() && (r.value || i.value) && (N = setInterval(() => {
			r.value && U(), i.value && K();
		}, 5e3));
	}
	function Y() {
		P() || (++E, ++D, k?.abort(), j?.abort()), J();
	}
	return o([r, i], J, { flush: "sync" }), typeof document < "u" && document.addEventListener("visibilitychange", Y), h(() => {
		O = !0, ee(), J(), typeof document < "u" && document.removeEventListener("visibilitychange", Y);
	}), {
		startOpen: n,
		historyOpen: r,
		failuresOpen: i,
		archived: a,
		workers: s,
		starting: c,
		startError: l,
		historyPage: u,
		failurePage: d,
		failureId: f,
		historyRows: p,
		failureRows: m,
		historyTotal: g,
		failureTotal: _,
		historyReady: v,
		failureReady: y,
		failureError: b,
		historyLoading: S,
		failureLoading: C,
		historyLabel: F,
		failureLabel: I,
		openStart: z,
		submit: B,
		openHistory: V,
		openFailures: W,
		close: ee,
		changeHistoryPage: H,
		changeFailuresPage: G,
		refreshHistory: U,
		refreshFailures: K,
		stop: q
	};
}
// src/features/accounts/Inspection.vue?vue&type=script&setup=true&lang.ts
var dn = ["data-archived"], fn = { class: "modal-header" }, pn = { id: "accountInspectionScope" }, mn = {
	id: "accountInspectionStartError",
	role: "status"
}, hn = ["disabled"], gn = { class: "modal-header" }, _n = {
	key: 0,
	"data-inspection-scroll": "",
	tabindex: "0",
	role: "region",
	"aria-label": "可左右滚动查看巡检记录"
}, vn = { class: "data-table" }, yn = ["data-inspection-task", "onClick"], bn = { class: "sub-cell" }, xn = { class: "sub-cell" }, Sn = { key: 0 }, Cn = ["onClick"], wn = ["onClick"], Tn = { key: 1 }, En = { class: "jobs-v2-pager" }, Dn = ["disabled"], On = { id: "accountInspectionPageLabel" }, kn = ["disabled"], An = { class: "modal-header" }, jn = { id: "accountInspectionFailuresTitle" }, Mn = { key: 0 }, Nn = {
	key: 1,
	"data-inspection-scroll": "",
	tabindex: "0",
	role: "region",
	"aria-label": "可左右滚动查看巡检记录"
}, Pn = { class: "data-table" }, Fn = { class: "inspection-error-reason" }, In = { key: 2 }, Ln = { class: "jobs-v2-pager" }, Rn = ["disabled"], zn = { id: "accountInspectionFailuresPageLabel" }, Bn = ["disabled"], Vn = /*#__PURE__*/ I(/* @__PURE__ */ n({
	__name: "Inspection",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = un(r.deps), { startOpen: l, historyOpen: u, failuresOpen: d, archived: f, workers: p, starting: h, startError: _, historyPage: v, failurePage: b, failureId: S, historyRows: w, failureRows: D, historyTotal: k, failureTotal: A, historyReady: j, failureReady: M, failureError: P, historyLabel: I, failureLabel: L } = a, B = x(), V = x(), H = x(), U = x(), W = x(), G = /* @__PURE__ */ new Map(), K = {
			start: 0,
			history: 0,
			failures: 0
		}, q = {
			start: B,
			history: V,
			failures: H
		}, ee = {
			start: l,
			history: u,
			failures: d
		}, J = !1;
		function Y(e, t) {
			ee[e].value || G.set(e, t ?? (document.activeElement instanceof HTMLElement ? document.activeElement : null));
		}
		function te(e, t) {
			Y("start", t), a.openStart(e), ce("start");
		}
		function ne(e) {
			Y("history", e), a.openHistory(), ce("history");
		}
		function re(e, t) {
			Y("failures", t), a.openFailures(e), ce("failures");
		}
		function ie(e) {
			a.close(e);
			let t = G.get(e);
			if (G.delete(e), J) return;
			let n = V.value?.open ? V.value.querySelector("button:not([disabled])") : r.deps.fallbackFocus?.();
			(t?.isConnected ? t : n)?.focus({ preventScroll: !0 });
		}
		function ae(e) {
			K[e] ? --K[e] : q[e].value?.open || ie(e);
		}
		function oe(e) {
			let t = q[e].value;
			t?.open && (++K[e], t.close(), ie(e));
		}
		function se(e) {
			a.close(e);
			for (let t of [
				"failures",
				"history",
				"start"
			]) e && e !== t || oe(t);
		}
		async function ce(e) {
			await t();
			let n = q[e].value, r = ee[e].value;
			n && !J && (r && !n.open ? (G.has(e) || G.set(e, document.activeElement instanceof HTMLElement ? document.activeElement : null), n.showModal()) : !r && n.open && oe(e));
		}
		for (let e of [
			"start",
			"history",
			"failures"
		]) o(ee[e], () => ce(e), { flush: "post" });
		o(v, () => {
			if (U.value) {
				U.value.scrollTop = 0;
				let e = U.value.querySelector("[data-inspection-scroll]");
				e && (e.scrollLeft = 0);
			}
		}), o([b, S], () => {
			if (W.value) {
				W.value.scrollTop = 0;
				let e = W.value.querySelector("[data-inspection-scroll]");
				e && (e.scrollLeft = 0);
			}
		});
		function le(e) {
			se("history"), r.deps.openTask(Number(e.task_id));
		}
		function ue(e) {
			return Number(e.live_failed_count || 0) + Number(e.deactivated_skipped_count || 0);
		}
		return E(() => {
			J = !0;
			for (let e of Object.values(q)) e.value?.open && e.value.close();
			G.clear();
		}), n({
			openStart: te,
			openHistory: ne,
			openFailures: re,
			close: se,
			refreshHistory: a.refreshHistory,
			refreshFailures: a.refreshFailures,
			changeHistoryPage: a.changeHistoryPage,
			changeFailuresPage: a.changeFailuresPage,
			stop: a.stop
		}), (t, n) => (i(), R(y, null, [
			T("dialog", {
				ref_key: "start",
				ref: B,
				class: "proxy-traffic-detail-dialog ac-inspection",
				id: "accountInspectionStart",
				"aria-labelledby": "accountInspectionStartTitle",
				"data-archived": F(f),
				onClose: n[3] ||= (e) => ae("start")
			}, [T("div", fn, [n[14] ||= T("h2", { id: "accountInspectionStartTitle" }, "启动账号巡检", -1), T("button", {
				type: "button",
				class: "jobs-tb-btn",
				"aria-label": "关闭启动巡检",
				onClick: n[0] ||= (e) => se("start")
			}, "关闭")]), T("form", { onSubmit: n[2] ||= O((...e) => F(a).submit && F(a).submit(...e), ["prevent"]) }, [
				T("p", pn, "本次范围：" + C(F(rn)(F(f))), 1),
				n[15] ||= T("p", null, "该归档范围内全部账号，不限当前页，不受勾选、搜索或其他筛选条件影响。", -1),
				n[16] ||= T("p", null, "已废账号跳过；AT 本地有效则结束；失效时自动刷新，再复用登录会话查套餐。", -1),
				n[17] ||= T("label", { for: "accountInspectionWorkers" }, "并发账号数", -1),
				s(T("input", {
					id: "accountInspectionWorkers",
					"onUpdate:modelValue": n[1] ||= (e) => m(p) ? p.value = e : null,
					type: "number",
					min: "1",
					max: "16",
					step: "1",
					required: ""
				}, null, 512), [[N, F(p)]]),
				n[18] ||= T("p", null, "支持 1–16；实际并发同时受共享账号操作预算限制。", -1),
				T("p", mn, C(F(_)), 1),
				T("button", {
					type: "submit",
					class: "jobs-tb-btn jobs-tb-btn--primary",
					id: "btnConfirmAccountInspection",
					disabled: F(h)
				}, "开始巡检", 8, hn)
			], 32)], 40, dn),
			T("dialog", {
				ref_key: "history",
				ref: V,
				class: "proxy-traffic-detail-dialog ac-inspection",
				id: "accountInspectionHistory",
				"aria-labelledby": "accountInspectionHistoryTitle",
				onClose: n[8] ||= (e) => ae("history")
			}, [
				T("div", gn, [
					n[19] ||= T("h2", { id: "accountInspectionHistoryTitle" }, "账号巡检历史", -1),
					T("button", {
						type: "button",
						class: "jobs-tb-btn",
						onClick: n[4] ||= (...e) => F(a).refreshHistory && F(a).refreshHistory(...e)
					}, "刷新"),
					T("button", {
						type: "button",
						class: "jobs-tb-btn",
						onClick: n[5] ||= (e) => se("history")
					}, "关闭")
				]),
				n[20] ||= T("p", null, "每 5 秒刷新。进度包含跳过；完成表示本轮处理结束，查活和套餐结果分别统计。", -1),
				T("div", {
					ref_key: "historyContent",
					ref: U,
					id: "accountInspectionHistoryContent",
					"aria-live": "polite"
				}, [F(w).length ? (i(), R("div", _n, [T("table", vn, [T("thead", null, [T("tr", null, [(i(), R(y, null, c([
					"任务",
					"范围",
					"状态 / 时间",
					"并发",
					"进度",
					"AT失效",
					"查活 成功/失败",
					"套餐 成功/失败",
					"操作"
				], (e) => T("th", {
					key: e,
					scope: "col"
				}, C(e), 1)), 64))])]), T("tbody", null, [(i(!0), R(y, null, c(F(w), (t, n) => (i(), R("tr", { key: String(t.id ?? n) }, [
					T("td", null, [T("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-inspection-task": Number(t.id),
						onClick: (e) => le(t)
					}, "#" + C(Number(t.id)), 9, yn)]),
					T("td", null, C(F(rn)(String(t.archived))), 1),
					T("td", null, [z(C(F(an)(t.status)), 1), T("div", bn, C(e.deps.formatDateTime(t.created_at)), 1)]),
					T("td", null, C(Number(t.workers)), 1),
					T("td", null, [z(C(Number(t.checked_count) + Number(t.skipped_count)) + " / " + C(Number(t.total_count)), 1), T("div", xn, "跳过 " + C(Number(t.skipped_count)) + "（已废 " + C(Number(t.deactivated_skipped_count)) + "）", 1)]),
					T("td", null, C(Number(t.invalid_count)), 1),
					T("td", null, [z(C(Number(t.live_success_count)) + " / " + C(Number(t.live_failed_count)), 1), ue(t) ? (i(), R("div", Sn, [T("button", {
						type: "button",
						class: "jobs-tb-btn",
						onClick: (e) => re(Number(t.id), e.currentTarget)
					}, "失败详情 " + C(ue(t)), 9, Cn)])) : g("", !0)]),
					T("td", null, C(Number(t.plan_success_count)) + " / " + C(Number(t.plan_failed_count)), 1),
					T("td", null, [t.status === "running" ? (i(), R("button", {
						key: 0,
						type: "button",
						class: "jobs-tb-btn",
						onClick: (e) => F(a).stop(Number(t.id))
					}, "停止", 8, wn)) : g("", !0)])
				]))), 128))])])])) : (i(), R("p", Tn, C(F(j) ? "暂无巡检记录。" : "正在读取巡检历史…"), 1))], 512),
				T("div", En, [
					T("button", {
						type: "button",
						class: "jobs-tb-btn",
						id: "accountInspectionPrev",
						disabled: F(v) <= 1,
						onClick: n[6] ||= (e) => F(a).changeHistoryPage(-1)
					}, "上一页", 8, Dn),
					T("span", On, C(F(I)), 1),
					T("button", {
						type: "button",
						class: "jobs-tb-btn",
						id: "accountInspectionNext",
						disabled: F(v) * 20 >= F(k),
						onClick: n[7] ||= (e) => F(a).changeHistoryPage(1)
					}, "下一页", 8, kn)
				])
			], 544),
			T("dialog", {
				ref_key: "failures",
				ref: H,
				class: "proxy-traffic-detail-dialog ac-inspection",
				id: "accountInspectionFailures",
				"aria-labelledby": "accountInspectionFailuresTitle",
				onClose: n[13] ||= (e) => ae("failures")
			}, [
				T("div", An, [
					T("h2", jn, C(F(S) ? `巡检 #${F(S)} · 失败详情` : "巡检失败详情"), 1),
					T("button", {
						type: "button",
						class: "jobs-tb-btn",
						onClick: n[9] ||= (...e) => F(a).refreshFailures && F(a).refreshFailures(...e)
					}, "刷新"),
					T("button", {
						type: "button",
						class: "jobs-tb-btn",
						onClick: n[10] ||= (e) => se("failures")
					}, "关闭")
				]),
				n[21] ||= T("p", null, "保留本轮原始执行快照，后续重跑或删除账号不会改写；含已废跳过，套餐单独失败不计为查活失败。", -1),
				T("div", {
					ref_key: "failureContent",
					ref: W,
					id: "accountInspectionFailuresContent",
					"aria-live": "polite"
				}, [F(P) ? (i(), R("p", Mn, C(F(P)), 1)) : F(D).length ? (i(), R("div", Nn, [T("table", Pn, [T("thead", null, [T("tr", null, [(i(), R(y, null, c([
					"账号",
					"邮箱",
					"类型",
					"时间",
					"原因"
				], (e) => T("th", {
					key: e,
					scope: "col"
				}, C(e), 1)), 64))])]), T("tbody", null, [(i(!0), R(y, null, c(F(D), (t, n) => (i(), R("tr", { key: String(t.account_id ?? n) }, [
					T("td", null, "#" + C(Number(t.account_id)), 1),
					T("td", null, C(t.email), 1),
					T("td", null, C(F(on)(t.status)), 1),
					T("td", null, C(e.deps.formatDateTime(t.failed_at)), 1),
					T("td", Fn, C(t.error), 1)
				]))), 128))])])])) : (i(), R("p", In, C(F(M) ? "本轮暂无查活失败或已废跳过。" : "正在读取本次失败记录…"), 1))], 512),
				T("div", Ln, [
					T("button", {
						type: "button",
						class: "jobs-tb-btn",
						id: "accountInspectionFailuresPrev",
						disabled: !F(M) || F(b) <= 1,
						onClick: n[11] ||= (e) => F(a).changeFailuresPage(-1)
					}, "上一页", 8, Rn),
					T("span", zn, C(F(L)), 1),
					T("button", {
						type: "button",
						class: "jobs-tb-btn",
						id: "accountInspectionFailuresNext",
						disabled: !F(M) || F(b) * 20 >= F(A),
						onClick: n[12] ||= (e) => F(a).changeFailuresPage(1)
					}, "下一页", 8, Bn)
				])
			], 544)
		], 64));
	}
}), [["__scopeId", "data-v-88e51d48"]]);
// src/features/accounts/taskNavigation.ts
function Hn(e) {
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
			taskId: fe(n),
			runId: pe(t.operation_run_id || t.run_id)
		};
	}
	return null;
}
async function Un(e, t) {
	let n = t.single ? Hn(t.result) : null;
	n && e.openTask ? await e.openTask(n.taskId, n.runId) : await e.openTasks({
		filters: {
			type: t.type,
			target: t.single && t.target || ""
		},
		...n || {}
	});
}
// src/features/accounts/useC2aReimport.ts
function Wn(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function Gn(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(Gn), Object.freeze(e)), e;
}
function Kn(e) {
	return Gn(JSON.parse(JSON.stringify(e)));
}
var qn = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败";
function Jn(e) {
	let t = /* @__PURE__ */ new Map();
	for (let n of [e.skipped, e.failed]) for (let e of Array.isArray(n) ? n : []) {
		let n = e && typeof e == "object" ? e : {}, r = String(n.reason || n.error || n.error_code || "服务端未返回原因，请重试");
		t.set(r, (t.get(r) || 0) + 1);
	}
	return t.size ? `；未入队原因：${[...t].slice(0, 3).map(([e, t]) => `${e}${t > 1 ? `（${t} 个）` : ""}`).join("；")}${t.size > 3 ? `；另有 ${t.size - 3} 类原因` : ""}` : "；未入队原因：服务端未返回原因，请重试";
}
function Yn(e) {
	return [
		"queued",
		"skipped",
		"failed"
	].flatMap((t, n) => (Array.isArray(e[t]) ? e[t] : []).map((e) => ({
		item: Wn(e),
		state: [
			"已入队",
			"未入队",
			"入队失败"
		][n]
	})));
}
function Xn(e, t = {}) {
	let n = x(!1), r = x(!1), i = x(""), a = M([]), o = M(null), s = null, c = null, l = !1, u = A(() => o.value ? Yn(o.value) : []), d = A(() => u.value.filter((e) => Number(e.item.task_id) > 0)), f = A(() => {
		let e = o.value;
		return e ? `C2A 重新导入：已入队 ${Number(e.queued_count ?? (Array.isArray(e.queued) ? e.queued.length : 0))} 个，未入队 ${Number(e.skipped_count ?? (Array.isArray(e.skipped) ? e.skipped.length : 0)) + Number(e.failed_count ?? (Array.isArray(e.failed) ? e.failed.length : 0))} 个` : "";
	});
	function p(t, o = null) {
		if (l) return !1;
		if (n.value) return e.notify("C2A 同步确认窗口不可用，请刷新页面后重试"), !1;
		let u = t.accountIds.map((e) => {
			if (!/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
			return Number(e);
		});
		return u.length ? (s = Kn(t), a.value = Object.freeze([...u]), c = o, r.value = !1, i.value = "", n.value = !0, !0) : (e.notify("请先选择账号"), !1);
	}
	function m(e = "cancel", i = !1) {
		if (!n.value || r.value && !i) return !1;
		let o = c;
		return n.value = !1, a.value = [], s = null, c = null, t.closed?.(o, e), !0;
	}
	async function g(t, n) {
		try {
			await t();
		} catch (t) {
			e.notify(n + qn(t));
		}
	}
	function _(e) {
		o.value = Kn(Wn(e));
	}
	function v(t = d.value.map((e) => e.item)) {
		let n = t.length === 1 ? t[0] : null, r = n ? Hn(n) : null;
		return g(() => e.openTasks({
			filters: {
				type: "c2a_session_reimport",
				target: ""
			},
			taskId: r?.taskId,
			runId: r?.runId ?? null
		}), "C2A 请求已处理，打开任务失败: ");
	}
	async function y() {
		if (l || !n.value || !s || !a.value.length || r.value) return;
		let t = [...a.value], o = s, u = c;
		r.value = !0, i.value = "正在创建 C2A 同步任务…";
		let d = e.beginBusy?.(u, "提交导入…"), f;
		try {
			f = Wn(await e.request("/api/accounts/c2a/sync-bulk", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({ account_ids: t })
			}));
		} catch (t) {
			e.notify("重新导入 C2A 失败: " + qn(t)), l || (i.value = `提交失败：${qn(t)}。请检查后再次提交。`), r.value = !1, d?.(), e.selectionChanged?.(o);
			return;
		}
		let p = !1;
		try {
			let t = Number(f.skipped_count ?? (Array.isArray(f.skipped) ? f.skipped.length : 0)) + Number(f.failed_count ?? (Array.isArray(f.failed) ? f.failed.length : 0)), n = t ? Jn(f) : "";
			f.accepted ? (p = Number(f.queued_count ?? (Array.isArray(f.queued) ? f.queued.length : 0)) > 0, e.notify(`C2A 重新导入已入队 ${f.queued_count ?? (Array.isArray(f.queued) ? f.queued.length : 0)} 个，未入队 ${t} 个，请在任务中心查看结果${n}`)) : (e.notify(t ? `C2A 已重新导入 ${f.updated_count || 0} 个，跳过/失败 ${t} 个${n}` : `C2A 已重新导入 ${f.updated_count || 0} 个`), await g(() => e.refreshAccounts(o), "C2A 请求已处理，页面更新失败: "));
		} catch (t) {
			e.notify("C2A 请求已处理，回执更新失败: " + qn(t));
		} finally {
			r.value = !1;
			try {
				d?.();
			} finally {
				l || m(p ? "submitted" : "cancel", !0);
			}
		}
		p && !l && await g(() => Un({
			openTasks: e.openTasks,
			openTask: e.openTask
		}, {
			single: !1,
			type: "c2a_session_reimport",
			target: "",
			result: f
		}), "C2A 请求已处理，打开任务失败: ");
	}
	return h(() => {
		l = !0, m("cancel", !0);
	}), {
		isOpen: n,
		submitting: r,
		status: i,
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
function Zn(e) {
	return JSON.parse(JSON.stringify(e));
}
function Qn(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(Qn), Object.freeze(e)), e;
}
function $n(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function er(e) {
	return e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败，请稍后重试";
}
function tr(e) {
	return [...new Set((Array.isArray(e?.accountIds) ? e.accountIds : []).map(Number).filter((e) => Number.isSafeInteger(e) && e > 0).map(String))];
}
function nr(e, t) {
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
function rr(e) {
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
function ir(e, t = {}) {
	let n = x(!1), r = x(0), i = x("single"), a = M(null), o = M(null), s = M([]), c = M([]), l = x(""), u = x("idle"), d = x(""), f = x(!1), p = A(() => u.value !== "ready" || !c.value.some((e) => e.enabled)), m = null, g = !1, _ = (e) => !g && m === e && r.value === e.generation && n.value;
	function v({ restoreFocus: e = !0 } = {}) {
		let i = m;
		i && (m = null, ++r.value, i.controller.abort(), n.value = !1, a.value = null, o.value = null, s.value = [], c.value = [], l.value = "", u.value = "idle", d.value = "", f.value = !1, t.closed?.(e, i.trigger, r.value));
	}
	async function y(n, r) {
		try {
			let t = $n(await e.request("/api/email-sources", { signal: n.controller.signal }));
			if (!_(n)) return;
			c.value = Qn((Array.isArray(t.sources) ? t.sources : []).map((e) => {
				let t = $n(e);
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
			u.value = "failed", c.value = [], l.value = "", d.value = `邮箱来源读取失败：${er(e)}`;
		}
		_(n) && t.sourcesReady?.(n.generation);
	}
	function b(e, p, h, _, b) {
		if (g) return !1;
		let x = Qn(Zn({
			..._,
			accountIds: p
		}));
		v({ restoreFocus: !1 });
		let S = {
			generation: ++r.value,
			mode: e,
			account: h,
			accountIds: Qn([...p]),
			context: x,
			trigger: b,
			controller: new AbortController(),
			submitting: !1
		};
		return m = S, i.value = e, a.value = h, s.value = S.accountIds, o.value = x, n.value = !0, u.value = "loading", l.value = "", d.value = "", c.value = [], f.value = !1, t.opened?.(S.generation), y(S, String(h?.email_source || "").trim().toLowerCase()), !0;
	}
	function S(t, n, r = null) {
		let i = Number(t), a = String(i), o = n?.rowHints?.find((e) => String(e.id) === a);
		return !Number.isSafeInteger(i) || i <= 0 || !tr(n).includes(a) || !o ? (e.notify("账号详情暂不可用，请先刷新列表"), !1) : b("single", [a], Qn({
			id: i,
			email: String(o.email || ""),
			email_source: String(o.email_source || "")
		}), n, r);
	}
	function C(t, n = null) {
		let r = tr(t);
		return r.length ? r.length > 500 ? (e.notify("单次最多换绑 500 个账号"), !1) : b("bulk", r, null, t, n) : (e.notify("请先选择账号"), !1);
	}
	function w(t, n) {
		try {
			Promise.resolve(t()).catch((t) => e.notify(n + er(t)));
		} catch (t) {
			e.notify(n + er(t));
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
			r = $n(await e.request(t.mode === "bulk" ? "/api/accounts/email-change-bulk" : `/api/accounts/${t.account.id}/email-change`, {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify(t.mode === "bulk" ? {
					account_ids: t.accountIds.map(Number),
					email_source: n
				} : { email_source: n })
			}));
		} catch (n) {
			_(t) && (d.value = `提交失败：${er(n)}`), e.notify("换绑邮箱失败: " + er(n));
			return;
		} finally {
			t.submitting = !1, _(t) && (f.value = !1);
		}
		let i = _(t);
		if (t.mode === "bulk") {
			let t = Number(r.started_count ?? (Array.isArray(r.started) ? r.started.length : 0)), n = Number(r.skipped_count ?? (Array.isArray(r.skipped) ? r.skipped.length : 0)) + Number(r.failed_count ?? (Array.isArray(r.failed) ? r.failed.length : 0)), i = n && rr(r) ? Jn(r) : "";
			e.notify(`批量换绑已入队 ${t} 个${n ? `，跳过 ${n} 个${i}` : ""}`);
		} else e.notify(String(r.message || `邮箱换绑已入队 · 任务 #${r.task_id || "-"}`));
		i && v({ restoreFocus: !1 }), w(() => e.refreshAccounts(t.context), "换绑已受理，刷新账号失败："), i && !g && !m && nr(r, t.mode) && w(() => Un({
			openTasks: e.openTasks,
			openTask: e.openTask
		}, {
			single: t.mode === "single",
			type: "email_change",
			target: t.mode === "single" ? t.account.email || String(t.account.id) : "",
			result: r
		}), "换绑已受理，打开任务失败：");
	}
	return h(() => {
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
		sourceDisabled: p,
		error: d,
		submitting: f,
		openSingle: S,
		openBulk: C,
		close: v,
		submit: T
	};
}
// src/features/accounts/EmailChange.vue?vue&type=script&setup=true&lang.ts
var ar = [
	"aria-hidden",
	"data-account-id",
	"data-account-ids"
], or = {
	class: "email-change-dialog",
	role: "document"
}, sr = { class: "email-change-head" }, cr = { id: "emailChangeTitle" }, lr = { id: "emailChangeAccountLabel" }, ur = {
	class: "email-change-field",
	for: "emailChangeSource"
}, dr = ["disabled"], fr = { value: "" }, pr = [
	"value",
	"disabled",
	"title",
	"data-reason"
], mr = ["hidden"], hr = { class: "email-change-foot" }, gr = ["disabled"], _r = /* @__PURE__ */ n({
	__name: "EmailChange",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = x(), o = x(), l = x(), d = !1, f = null;
		function p() {
			let e = f;
			f = null, e?.isConnected && e.focus({ preventScroll: !0 });
		}
		let h = ir(r.deps, {
			opened(e) {
				f = null, t(() => {
					!d && h.generation.value === e && h.isOpen.value && (o.value?.setCustomValidity(""), r.deps.syncModalScrollLock(), l.value?.focus({ preventScroll: !0 }));
				});
			},
			sourcesReady(e) {
				t(() => {
					!d && h.generation.value === e && h.isOpen.value && o.value?.focus({ preventScroll: !0 });
				});
			},
			closed(e, n, i) {
				f = e ? n : null, t(() => {
					d || h.generation.value !== i || h.isOpen.value || (r.deps.syncModalScrollLock(), p());
				});
			}
		}), { isOpen: g, account: v, accountIds: b, mode: D, sources: j, source: M, sourceStatus: N, sourceDisabled: P, error: I, submitting: L } = h, z = A(() => g.value && D.value === "bulk" ? "批量换绑邮箱" : "换绑邮箱"), B = A(() => g.value ? D.value === "bulk" ? `已选 ${b.value.length} 个账号 · 将按账号分别领取新邮箱` : `账号 #${v.value?.id} · 当前邮箱 ${v.value?.email || "-"}` : ""), V = A(() => N.value === "loading" ? "正在读取邮箱来源…" : N.value === "failed" ? "邮箱来源读取失败" : N.value === "ready" ? "请选择邮箱来源" : "打开弹窗后读取可用来源");
		function H(e) {
			return e || (document.activeElement instanceof HTMLElement ? document.activeElement : null);
		}
		function U(e, t, n = null) {
			return h.openSingle(e, t, H(n));
		}
		function W(e, t = null) {
			return h.openBulk(e, H(t));
		}
		function G(e = {}) {
			h.close(e);
		}
		async function K() {
			o.value?.setCustomValidity(""), !o.value?.checkValidity() || !M.value || P.value ? (o.value?.setCustomValidity("请选择新邮箱来源"), h.error.value = "请选择新邮箱来源", o.value?.reportValidity(), o.value?.focus()) : await h.submit();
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
		return document.addEventListener("keydown", q), E(() => {
			d = !0, document.removeEventListener("keydown", q), h.close();
		}), u(() => {
			r.deps.syncModalScrollLock(), p();
		}), n({
			openSingle: U,
			openBulk: W,
			close: G
		}), (e, t) => (i(), w(S, { to: "#accountEmailChangeHost" }, [T("div", {
			ref_key: "modal",
			ref: a,
			id: "emailChangeModal",
			class: k(["email-change-modal", { hidden: !F(g) }]),
			role: "dialog",
			"aria-modal": "true",
			"aria-hidden": !F(g),
			"aria-labelledby": "emailChangeTitle",
			"aria-describedby": "emailChangeNote",
			"data-account-id": F(g) && F(D) === "single" ? String(F(v)?.id) : "",
			"data-account-ids": F(g) && F(D) === "bulk" ? JSON.stringify(F(b).map(Number)) : "",
			onClick: t[3] ||= O((e) => G(), ["self"])
		}, [T("div", or, [T("div", sr, [T("div", null, [
			t[4] ||= T("div", { class: "data-panel-kicker" }, "PROTOCOL OPERATION", -1),
			T("h2", cr, C(z.value), 1),
			T("p", lr, C(B.value), 1)
		]), T("button", {
			ref_key: "closeButton",
			ref: l,
			id: "btnCloseEmailChange",
			type: "button",
			class: "account-detail-close",
			"aria-label": "关闭换绑邮箱",
			onClick: t[0] ||= (e) => G()
		}, "×", 512)]), T("form", {
			id: "emailChangeForm",
			class: "email-change-form",
			novalidate: "",
			onSubmit: O(K, ["prevent"])
		}, [
			T("label", ur, [
				t[5] ||= T("span", null, "新邮箱来源", -1),
				s(T("select", {
					ref_key: "select",
					ref: o,
					id: "emailChangeSource",
					"onUpdate:modelValue": t[1] ||= (e) => m(M) ? M.value = e : null,
					name: "email_source",
					required: "",
					disabled: F(P),
					"aria-describedby": "emailChangeSourceHelp emailChangeSourceError"
				}, [T("option", fr, C(V.value), 1), (i(!0), R(y, null, c(F(j), (e, t) => (i(), R("option", {
					key: `${e.value}:${t}`,
					value: e.value,
					disabled: !e.enabled,
					title: e.reason,
					"data-reason": e.reason
				}, C(e.label) + C(e.enabled ? "" : "（不可用）"), 9, pr))), 128))], 8, dr), [[_, F(M)]]),
				t[6] ||= T("small", { id: "emailChangeSourceHelp" }, "系统会从所选邮箱池自动领取新地址，并读取新邮箱验证码。", -1),
				T("small", {
					id: "emailChangeSourceError",
					class: "email-change-error",
					role: "alert",
					hidden: !F(I)
				}, C(F(I)), 9, mr)
			]),
			t[7] ||= T("div", {
				id: "emailChangeNote",
				class: "email-change-note"
			}, "换绑、Recent Login 和验证码校验全部走协议任务，不会启动浏览器。成功写回后会自动创建一次协议查活任务刷新 AT。", -1),
			T("div", hr, [T("button", {
				id: "btnCancelEmailChange",
				type: "button",
				class: "jobs-tb-btn",
				onClick: t[2] ||= (e) => G()
			}, "取消"), T("button", {
				id: "btnSubmitEmailChange",
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				disabled: F(L)
			}, C(F(L) ? "提交中…" : "开始换绑"), 9, gr)])
		], 32)])], 10, ar)]));
	}
}), vr = { class: "c2a-reimport-confirm-head" }, yr = ["disabled"], br = { class: "c2a-reimport-confirm-body" }, xr = { class: "c2a-reimport-confirm-scope" }, Sr = { id: "c2aReimportConfirmCountV2" }, Cr = ["hidden"], wr = { class: "c2a-reimport-confirm-foot" }, Tr = ["disabled"], Er = ["disabled"], Dr = /* @__PURE__ */ n({
	__name: "C2aReimport",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = x(), o = !1, s = 0, c = 0, l;
		function u(e, t) {
			!o && e?.isConnected && typeof e.focus == "function" && (e.focus({ preventScroll: !0 }), l = requestAnimationFrame(() => {
				if (l = void 0, o || c !== t || d.isOpen.value) return;
				let n = e.closest("#accountsMoreActionsV2"), r = n?.open === !1 ? n.querySelector("summary") : e;
				r?.isConnected && r.focus({ preventScroll: !0 });
			}));
		}
		let d = Xn({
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
		} }), { isOpen: f, submitting: p, status: m, accountIds: h } = d;
		function g(e, n = null) {
			return !a.value || typeof a.value.showModal != "function" ? (r.deps.notify("C2A 同步确认窗口不可用，请刷新页面后重试"), !1) : d.open(e, n) ? (++c, l !== void 0 && (cancelAnimationFrame(l), l = void 0), t(() => {
				!o && f.value && !a.value?.open && a.value?.showModal();
			}), !0) : !1;
		}
		function _(e = "cancel", t = {}) {
			return d.close(e, t.force);
		}
		function v() {
			s ? --s : a.value?.open || d.close(a.value?.returnValue || "cancel", !0);
		}
		function y(e) {
			p.value && e.preventDefault();
		}
		return E(() => {
			o = !0, ++c, l !== void 0 && cancelAnimationFrame(l), d.close("cancel", !0);
		}), n({
			open: g,
			close: _,
			submit: d.submit,
			showResult: d.showResult,
			openTasks: d.openTasks,
			isSubmitting: p
		}), (e, t) => (i(), w(S, { to: "#accountC2aConfirmHost" }, [T("dialog", {
			ref_key: "dialog",
			ref: a,
			onClose: v,
			onCancel: y,
			id: "c2aReimportConfirmModal",
			"aria-labelledby": "c2aReimportConfirmTitle",
			"aria-describedby": "c2aReimportConfirmDescription"
		}, [
			T("div", vr, [t[3] ||= T("div", null, [
				T("p", { class: "c2a-reimport-confirm-kicker" }, "本地 AT · 远端账号同步"),
				T("h3", { id: "c2aReimportConfirmTitle" }, "批量同步到 C2A"),
				T("p", { id: "c2aReimportConfirmDescription" }, "查到唯一的同邮箱 C2A 账号时覆盖 AT；未找到时新建账号。")
			], -1), T("button", {
				type: "button",
				class: "c2a-reimport-confirm-close",
				id: "btnCloseC2aReimportV2",
				disabled: F(p),
				onClick: t[0] ||= (e) => _(),
				"aria-label": "关闭 C2A 同步确认窗口"
			}, "×", 8, yr)]),
			T("div", br, [
				T("p", xr, [
					t[4] ||= z("将为 ", -1),
					T("strong", Sr, C(F(h).length), 1),
					t[5] ||= z(" 个已选账号创建同步任务。", -1)
				]),
				t[6] ||= T("section", {
					class: "c2a-reimport-confirm-note",
					"aria-labelledby": "c2aReimportConfirmScopeTitle"
				}, [T("h4", { id: "c2aReimportConfirmScopeTitle" }, "更新范围"), T("ul", null, [T("li", null, "任务执行时读取本地保存的当前 AT；不会刷新本地 AT，也不会重新登录。"), T("li", null, "按完整邮箱匹配 C2A 账号：唯一匹配时覆盖 AT，未找到时新建；同邮箱存在多条账号时不执行覆盖。")])], -1),
				t[7] ||= T("section", {
					class: "c2a-reimport-confirm-note",
					"aria-labelledby": "c2aReimportConfirmSafetyTitle"
				}, [T("h4", { id: "c2aReimportConfirmSafetyTitle" }, "提交安全条件"), T("p", null, "任务写入前会确认 C2A 的“自动移除异常账号”和“自动移除限流账号”都已关闭；无法确认或任一开关开启时，不会发送更新。执行期间请保持两个开关关闭。")], -1),
				t[8] ||= T("section", {
					class: "c2a-reimport-confirm-note c2a-reimport-confirm-note--warning",
					"aria-labelledby": "c2aReimportConfirmSideEffectTitle"
				}, [T("h4", { id: "c2aReimportConfirmSideEffectTitle" }, "C2A 端状态可能变化"), T("p", null, "当前 C2A 通用更新接口会按自身规则清除凭据错误。AT 更新确认后，异常账号可能恢复正常；最终以 C2A 状态和任务回执为准。")], -1),
				T("p", {
					class: "c2a-reimport-confirm-status",
					id: "c2aReimportConfirmStatusV2",
					role: "status",
					"aria-live": "polite",
					"aria-atomic": "true",
					hidden: !F(m)
				}, C(F(m)), 9, Cr)
			]),
			T("div", wr, [T("button", {
				type: "button",
				class: "jobs-tb-btn",
				id: "btnCancelC2aReimportV2",
				disabled: F(p),
				onClick: t[1] ||= (e) => _()
			}, "取消", 8, Tr), T("button", {
				type: "button",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				id: "btnConfirmC2aReimportV2",
				disabled: F(p),
				onClick: t[2] ||= (...e) => F(d).submit && F(d).submit(...e)
			}, C(F(p) ? "正在提交…" : "提交并入队"), 9, Er)])
		], 544)]));
	}
}), Or = ["hidden"], kr = { class: "column-filter-summary-label" }, Ar = [
	"data-registration-retry-result",
	"data-registration-retry-task-id",
	"data-registration-retry-run-id",
	"onClick"
], jr = /* @__PURE__ */ n({
	__name: "RegistrationRetryReceipt",
	props: { notify: { type: Function } },
	setup(e, { expose: t }) {
		let n = e, r = M(null), a = x(0), o = !1;
		function s(e) {
			return Array.isArray(e) ? Object.freeze(e.map(s)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, s(t)]))) : e;
		}
		let l = A(() => Array.isArray(r.value?.result.started) ? r.value.result.started : []), u = A(() => Array.isArray(r.value?.result.reused) ? r.value.result.reused : []), d = A(() => Array.isArray(r.value?.result.skipped) ? r.value.result.skipped : []), f = A(() => [...l.value, ...u.value]), p = A(() => {
			let e = r.value?.result;
			return `注册重跑：已创建 ${Number(e?.started_count ?? l.value.length)} 个，进行中 ${Number(e?.reused_count ?? u.value.length)} 个，跳过 ${Number(e?.skipped_count ?? d.value.length)} 个`;
		}), m = (e) => e.operation_task_id || e.task_id, h = (e) => m(e) ? e.operation_run_id || e.run_id : void 0, _ = (e) => m(e) || e.job_id;
		function v(e, t, n) {
			o || (r.value = {
				result: s(e),
				context: s(t),
				open: n
			}, ++a.value);
		}
		async function b(e = f.value) {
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
			showResult: v,
			openTasks: b
		}), (e, t) => (i(), w(S, { to: "#accountRegistrationReceiptHost" }, [T("div", {
			id: "accountRegistrationRetryResultV2",
			class: "column-filter-summary account-search-summary",
			role: "status",
			"aria-live": "polite",
			hidden: !r.value
		}, [
			T("span", kr, C(r.value ? p.value : ""), 1),
			f.value.length ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "jobs-tb-btn",
				"data-registration-retry-tasks": "",
				onClick: t[0] ||= (e) => b()
			}, "打开任务中心")) : g("", !0),
			f.value.length || d.value.length ? (i(), R("details", { key: a.value }, [T("summary", null, "查看" + C(d.value.length ? "任务及跳过原因" : "任务"), 1), T("ul", null, [(i(!0), R(y, null, c(f.value, (e, t) => (i(), R("li", { key: `task-${t}` }, [z("账号 #" + C(e.account_id) + " · " + C(t < l.value.length ? "已创建" : "进行中") + " ", 1), T("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-registration-retry-result": t,
				"data-registration-retry-task-id": m(e) || void 0,
				"data-registration-retry-run-id": h(e) || void 0,
				onClick: (t) => b([e])
			}, "查看任务" + C(_(e) ? ` #${_(e)}` : ""), 9, Ar)]))), 128)), (i(!0), R(y, null, c(d.value, (e, t) => (i(), R("li", { key: `skipped-${t}` }, "账号 #" + C(e.account_id) + " · " + C(e.reason || e.error || "当前不可重跑"), 1))), 128))])])) : g("", !0)
		], 8, Or)]));
	}
}), Mr = {
	key: 0,
	class: "ac-operation-receipts",
	open: ""
}, Nr = { class: "ac-operation-receipt-list" }, Pr = { class: "ac-operation-receipt-row" }, Fr = { role: "status" }, Ir = ["disabled", "onClick"], Lr = ["onClick"], Rr = {
	key: 0,
	class: "ac-operation-receipt-row"
}, zr = ["onClick"], Br = /*#__PURE__*/ I(/* @__PURE__ */ n({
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
		return (t, a) => n.value.length ? (i(), R("details", Mr, [T("summary", null, C(n.value.length) + " 次提交需核对回执", 1), T("ul", Nr, [(i(!0), R(y, null, c(n.value, (t) => (i(), R("li", { key: t.key }, [T("div", Pr, [
			T("strong", null, C(t.label) + " · " + C(t.count) + " 个账号 · " + C(F(r).format(t.submittedAt)), 1),
			T("span", Fr, C(t.message), 1),
			T("button", {
				class: "ac-button",
				type: "button",
				disabled: t.loading,
				onClick: (n) => e.receipts.lookup(t.key)
			}, C(t.loading ? "查询中…" : "查询回执"), 9, Ir),
			T("button", {
				class: "ac-link",
				type: "button",
				onClick: (n) => e.receipts.dismiss(t.key)
			}, "移除此提示", 8, Lr)
		]), t.items.length ? (i(), R("div", Rr, [(i(!0), R(y, null, c(t.items, (t) => (i(), R("button", {
			key: `${t.task_id}:${t.run_id}`,
			class: "ac-link",
			type: "button",
			onClick: (n) => e.receipts.open(t)
		}, [z(" 任务 #" + C(t.task_id), 1), t.run_id ? (i(), R(y, { key: 0 }, [z(" · 执行 #" + C(t.run_id), 1)], 64)) : g("", !0)], 8, zr))), 128))])) : g("", !0)]))), 128))])])) : g("", !0);
	}
}), [["__scopeId", "data-v-216648e7"]]), Vr = {
	key: 0,
	class: "ac-team-target-banner",
	role: "region",
	"aria-label": "Team 候选选人"
}, Hr = { class: "ac-team-target-banner__info" }, Ur = { class: "ac-team-target-banner__actions" }, Wr = ["disabled"], Gr = ["disabled"], Kr = /* @__PURE__ */ n({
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
		let n = e, r = x(), o = x(), s = x(), c = x(), l = x(), u = x(), d = x(), f = M(), m = M(n.initialCapabilities), h = x(0), _ = M({}), v = x(null), b = x(!1), S = !1, D = 0, O;
		function k() {
			++D, O?.abort(), O = void 0, b.value = !1;
		}
		function j() {
			k(), v.value = null;
		}
		function N() {
			if (!r.value) throw Error("账号列表正在加载，请稍后重试");
			return r.value;
		}
		async function P() {
			if (!v.value || b.value) return;
			let e = N().getActionContext();
			if (!e.accountIds.length) {
				n.callbacks.notify?.("请先选择账号");
				return;
			}
			let t = v.value.team_id, r = window.TeamsPage;
			r?.openJoinFromAccounts ? (j(), await r.openJoinFromAccounts({
				mode: "explicit",
				accountIds: [...e.accountIds],
				expectedEmails: { ...e.expectedEmails },
				targetTeamId: t
			})) : n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
		}
		async function F() {
			if (!S || !v.value || (f.value?.total || 0) < 1 || b.value) return;
			let e = window.TeamsPage;
			if (!e?.openJoinFromAccounts) {
				n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
				return;
			}
			let t = v.value.team_id, r = ++D, i = new AbortController();
			O = i, b.value = !0;
			let a = () => r === D && O === i && S && !i.signal.aborted;
			try {
				let n = N().getActionContext(), r = await B.freezeAccountSelection(t, n.querySnapshot, i.signal);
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
				r === D && (O = void 0, b.value = !1);
			}
		}
		function I() {
			let e = v.value?.team_id;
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
			let t = v.value?.team_id || null;
			t && j();
			let r = window.TeamsPage;
			r?.openJoinFromAccounts ? r.openJoinFromAccounts({
				mode: "explicit",
				accountIds: [...e.accountIds],
				expectedEmails: { ...e.expectedEmails },
				targetTeamId: t
			}) : n.callbacks.notify?.("Team 管理模块尚未就绪，请稍后重试");
		}
		let V = A(() => {
			h.value;
			let e = r.value?.getActionContext(), t = e ? Object.fromEntries(ve.map((t) => [t.action, n.actions.isPending(t.action, e)])) : {};
			return t.reimportSelectedC2a = l.value?.isSubmitting === !0, {
				selectedCount: f.value?.selectedIds.length || 0,
				archived: f.value?.archived === "only",
				pending: t,
				labels: _.value
			};
		});
		async function H(e, t, r = null) {
			let i = n.actions.isSupported(e) ? n.actions.invoke(e, t, r) : n.callbacks.invoke(e, t, r);
			++h.value;
			try {
				await i;
			} finally {
				++h.value;
			}
		}
		let U = {
			...n.callbacks,
			invoke: H,
			onStateChange: (e) => {
				f.value = e, n.callbacks.onStateChange?.(e);
			},
			openDetail: (e, t, n, r) => {
				o.value ? o.value.open(e, t, n, r) : n.release();
			},
			closeConsumers: (e = !0) => {
				o.value?.close(e), n.callbacks.closeConsumers?.(e);
			}
		}, W = {
			notify: (e) => n.callbacks.notify?.(e),
			syncModalScrollLock: () => n.syncModalScrollLock()
		};
		return E(() => {
			S = !1, k(), n.actions.dispose();
		}), t({
			setVisible: (e) => {
				S = e, e || k(), n.actions.setVisible(e), N().setVisible(e);
			},
			setArchived: (e) => N().setArchived(e),
			setAccountView: (e) => N().setViewScope(e),
			enterTeamCandidateMode: (e) => {
				k(), v.value = {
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
			invokeAction: H,
			syncToolbarPending: () => {
				++h.value;
			},
			setToolbarBusyLabel: (e, t) => {
				let n = { ..._.value };
				t ? n[e] = t : delete n[e], _.value = n;
			},
			closeMoreMenus: () => N().closeMoreMenus(),
			setCapabilities: (e) => {
				m.value = e;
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
		}), (t, n) => (i(), R(y, null, [
			p(Wt, {
				ref_key: "list",
				ref: r,
				adapter: e.adapter,
				api: e.api,
				presentation: e.presentation,
				callbacks: U
			}, {
				banner: a(() => [v.value && f.value?.visible ? (i(), R("div", Vr, [T("div", Hr, [T("span", null, [
					n[0] ||= z("正在为工作区【", -1),
					T("strong", null, C(v.value.effective_name || `#${v.value.team_id}`), 1),
					n[1] ||= z("】挑选候选账号 · 当前已勾选 ", -1),
					T("strong", null, C(V.value.selectedCount), 1),
					n[2] ||= z(" 个", -1)
				])]), T("div", Ur, [
					T("button", {
						type: "button",
						class: "ac-button",
						disabled: V.value.selectedCount < 1 || b.value,
						onClick: P
					}, " 已选账号下一步 (" + C(V.value.selectedCount) + ") ", 9, Wr),
					T("button", {
						type: "button",
						class: "ac-button",
						disabled: (f.value?.total || 0) < 1 || b.value,
						onClick: F
					}, C(b.value ? "正在固定名单…" : `按当前筛选结果全量加入 (${f.value?.total || 0})`), 9, Gr),
					T("button", {
						type: "button",
						class: "ac-link",
						onClick: I
					}, " 退出选人并返回 Team ")
				])])) : g("", !0)]),
				actions: a(() => [p(De, {
					ref_key: "toolbar",
					ref: u,
					state: V.value,
					capabilities: m.value,
					"get-context": () => N().getActionContext(),
					invoke: H,
					notify: U.notify
				}, null, 8, [
					"state",
					"capabilities",
					"get-context",
					"notify"
				])]),
				feedback: a(() => [e.actions.receipts ? (i(), w(Br, {
					key: 0,
					receipts: e.actions.receipts
				}, null, 8, ["receipts"])) : g("", !0)]),
				_: 1
			}, 8, [
				"adapter",
				"api",
				"presentation"
			]),
			p(nn, {
				ref_key: "drawer",
				ref: o,
				api: e.detailApi,
				presentation: e.detailPresentation,
				callbacks: W
			}, null, 8, ["api", "presentation"]),
			p(Vn, {
				ref_key: "inspection",
				ref: s,
				deps: e.inspectionDependencies
			}, null, 8, ["deps"]),
			p(_r, {
				ref_key: "emailChange",
				ref: c,
				deps: e.emailChangeDependencies
			}, null, 8, ["deps"]),
			p(Dr, {
				ref_key: "c2a",
				ref: l,
				deps: e.c2aDependencies
			}, null, 8, ["deps"]),
			p(jr, {
				ref_key: "registrationReceipt",
				ref: d,
				notify: U.notify
			}, null, 8, ["notify"])
		], 64));
	}
});
// src/api/accounts.ts
function qr(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function Jr(e, t) {
	return typeof e == "number" && Number.isSafeInteger(e) && e >= t;
}
function Yr(e) {
	return qr(e) && e.ok === !0 && Array.isArray(e.items) && Jr(e.total, 0) && Jr(e.page, 1) && Jr(e.page_size, 1) && Jr(e.offset, 0) && Jr(e.limit, 1) && typeof e.revision == "string";
}
function Xr() {
	throw new de("账号查询返回了无效的响应，请刷新后重试。", 200, "account_response_invalid");
}
function Zr(e) {
	return {
		async list(t, n, r, i, a) {
			let o = e.toLegacy(t, {
				paged: "1",
				page: n,
				page_size: r
			});
			a?.includeFacets === !1 && o.set("include_facets", "0");
			let s = await X(`/api/accounts?${o}`, { signal: i });
			return Yr(s) && s.compact === !0 && qr(s.facets) && Array.isArray(s.search_terms) || Xr(), s;
		},
		async statuses(t, n, r, i) {
			let a = e.toLegacy(t, {
				paged: "1",
				page: n,
				page_size: r
			});
			a.set("compact", "1");
			let o = await X(`/api/accounts/plan-check-status?${a}`, { signal: i });
			return Yr(o) && qr(o.queue) && Array.isArray(o.status_fields) && o.status_fields.every((e) => typeof e == "string") || Xr(), o;
		},
		async planDetails(e, t) {
			if (!/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
			let n = await X(`/api/accounts/${encodeURIComponent(e)}/plan-details`, { signal: t });
			return qr(n) && n.ok === !0 && qr(n.item) && Object.hasOwn(n.item, "account_promotions") && Object.hasOwn(n.item, "promotion_query_snapshot") && Array.isArray(n.item.plan_check_country_results) || Xr(), n;
		}
	};
}
// src/api/accountDetail.ts
function Qr() {
	return { async roxyProfile(e, t) {
		if (!/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
		let n = await X(`/api/accounts/${encodeURIComponent(e)}/roxy-profile`, { signal: t });
		if (!n || typeof n != "object" || Array.isArray(n) || !("ok" in n) || n.ok !== !0 || !("profile_id" in n) || n.profile_id !== null && typeof n.profile_id != "string" || !("window_name" in n) || n.window_name !== null && typeof n.window_name != "string") throw new de("账号详情返回了无效的响应，请重新打开详情重试。", 200, "account_response_invalid");
		return {
			ok: !0,
			profile_id: n.profile_id,
			window_name: n.window_name
		};
	} };
}
// src/features/accounts/operationReceipts.ts
var $r = "X-Account-Request-Key", ei = "turb_account_operation_receipts", ti = /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})$/, ni = 1e4;
function ri() {
	try {
		let e = JSON.parse(sessionStorage.getItem(ei) || "[]");
		return Array.isArray(e) ? e.filter((e) => e && typeof e == "object" && typeof e.key == "string" && ti.test(e.key) && typeof e.label == "string" && Number.isSafeInteger(e.count) && e.count > 0 && Number.isSafeInteger(e.submittedAt) && e.submittedAt > 0) : [];
	} catch {
		return [];
	}
}
function ii(e) {
	try {
		sessionStorage.setItem(ei, JSON.stringify(e));
	} catch {}
}
function ai(e) {
	return {
		...e,
		items: [],
		message: "受理结果未确认，可能已入队。",
		loading: !1
	};
}
function oi(t, n) {
	let r = M(ri().map(ai)), i = (e, t) => {
		r.value = r.value.map((n) => n.key === e ? {
			...n,
			...t
		} : n);
	};
	function a(e) {
		r.value = r.value.filter((t) => t.key !== e), ii(ri().filter((t) => t.key !== e));
	}
	async function o(e, n, i) {
		let o = crypto.randomUUID?.() ?? Array.from(crypto.getRandomValues(/* @__PURE__ */ new Uint8Array(16)), (e) => e.toString(16).padStart(2, "0")).join(""), s = {
			key: o,
			label: e,
			count: n,
			submittedAt: t.now().getTime()
		};
		ii([s, ...ri()]);
		let c;
		try {
			let e = new Promise((e, t) => {
				c = setTimeout(() => t(/* @__PURE__ */ Error("等待受理超时")), ni);
			}), t = await Promise.race([i(o), e]);
			return a(o), t;
		} catch (n) {
			if (n instanceof de && (n.unavailableFeature || n.status >= 400 && n.status < 500 && n.status !== 408)) throw a(o), n;
			r.value = [ai(s), ...r.value];
			let i = n instanceof de ? `。${n.message}` : "";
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
					headers: { [$r]: e }
				});
				if (n?.ok !== !0 || typeof n.found != "boolean" || !Array.isArray(n.items) || n.found !== n.items.length > 0) throw Error("回执格式无效");
				let r = n.items.map((e) => ({
					task_id: fe(e.task_id),
					run_id: pe(e.run_id)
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
var si = {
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
}, ci = {
	plan: "plan_check",
	live: "live_check",
	token: "token_refresh",
	mail: "deactivation_mail",
	extract: "extract_link"
}, li = {
	plan: "查套餐",
	live: "查活",
	token: "刷新 AT",
	mail: "封号邮件扫描"
}, ui = (e) => Object.prototype.hasOwnProperty.call(si, e), di = (e) => e instanceof Error ? e.message : "请求失败，请稍后重试。";
function fi(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function pi(e) {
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
function mi(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return [...new Set(e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
		return Number(e);
	}))];
}
function hi(e) {
	return Array.isArray(e) ? Object.freeze(e.map(hi)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, hi(t)]))) : e;
}
function gi(e, t) {
	return hi({
		accountIds: t.map(String),
		expectedEmails: { ...e.expectedEmails },
		querySnapshot: e.querySnapshot,
		archived: e.archived,
		rowHints: []
	});
}
function _i(e) {
	let t = [...pi(e.skipped), ...pi(e.failed)].map((e) => String(e.reason || e.error || "").replace(/\s+/g, " ").trim()).filter(Boolean);
	return t.length ? `；${t.slice(0, 3).map((e) => e.length > 80 ? `${e.slice(0, 80)}…` : e).join("；")}${t.length > 3 ? `；另有 ${t.length - 3} 条原因` : ""}` : "";
}
function vi(e, t) {
	let n = e.rowHints.find((e) => String(e.id) === String(t));
	return String(n?.email || e.expectedEmails[String(t)] || "").trim() || String(t);
}
function yi(e) {
	return Array.isArray(e) ? e.length : 0;
}
function bi(e, t) {
	let n = yi(e.started) + yi(e.queued) + yi(e.reused), r = Q(e.started_count) + Q(e.queued_count) + Q(e.reused_count);
	return n > 0 || r > 0 || t && (e.accepted === !0 || e.started === !0);
}
function xi(e) {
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
function Si(e) {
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
function Ci(e, t) {
	let n = /* @__PURE__ */ new Set(), r = /* @__PURE__ */ new Set(), i = oi(e, t.openReceiptTask ?? t.openAccountTaskLog), a, o = !0, s = !1, c = 0, l = (e, t) => si[e]?.single ? JSON.stringify([e, ...t.map(String)]) : e, u = (e) => !s && o && e === c && t.isOwnerActive();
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
			n() && e.notify(`请求已处理，但页面更新失败: ${di(t)}`);
		}
	}
	async function h(r, a, d = null) {
		if (!ui(r)) throw Error(`未支持的账号动作：${r}`);
		if (s || !o || e.canInvoke?.(r, d) === !1) return;
		let f = si[r], h, g, _ = c, v = () => u(_);
		try {
			let o = mi(a);
			if (!o.length) {
				e.notify("请先选择账号");
				return;
			}
			if (f.single && o.length !== 1) throw Error("此操作只能选择一个账号");
			let s = o.length === 1 ? vi(a, o[0]) : "";
			if (h = l(r, o), n.has(h)) {
				h = void 0;
				return;
			}
			n.add(h);
			let c = gi(a, o), u = (t) => {
				g = e.beginBusy?.(r, d, t) || void 0;
			}, y = async (t, n, r) => {
				let i = {}, a = { method: "POST" };
				r && (i[$r] = r), n !== void 0 && (i["Content-Type"] = "application/json", a.body = JSON.stringify(n)), (r || n !== void 0) && (a.headers = i);
				let o = fi(await e.request(t, a));
				if (r && o.ok !== !0) throw Error("服务端响应格式无效");
				return o;
			}, b = (e, t, n) => i.submit(li[e], o.length, (e) => y(t, n, e));
			if (f.kind === "plan") {
				u("查询中…");
				let n;
				try {
					n = await b("plan", f.single ? "/api/accounts/check-plan" : "/api/accounts/check-plan-bulk", f.single ? { account_id: o[0] } : { account_ids: o });
				} catch (n) {
					e.notify(f.error + di(n)), f.single && v() && t.pollStatuses(c).catch((t) => {
						v() && e.notify(`套餐状态读取失败: ${di(t)}`);
					});
					return;
				}
				if (!n) return;
				e.notify(f.single ? String(n.message || "套餐查询已加入后台队列") : `已入队 ${Q(n.started_count)} 个，查询中跳过 ${Q(n.busy_count)} 个，入队失败 ${Q(n.failed_count)} 个${pi(n.skipped).length ? `，跳过 ${pi(n.skipped).length} 个` : ""}${_i(n)}`), bi(n, f.single) && m(() => Un({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: ci[f.kind],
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
				let a = pi(i.skipped).length;
				e.notify(`查活已入队 ${Q(i.started_count)} 个，忙碌 ${Q(i.busy_count)} 个，失败 ${Q(i.failed_count)}${a ? `，跳过 ${a}` : ""}（配置驱动：${t.configuredLiveCheckDriver() || "默认"}，实际驱动：${i.live_check_driver || "未知"}）${_i(i)}`), bi(i, f.single) && m(() => Un({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: ci[f.kind],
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
				let l = xi(i), p = o.length === 1 ? "这个账号" : `选中的 ${o.length} 个账号`;
				if (!await e.confirm(`确定刷新${p}的 AT 吗？\n\n${l.description}${l.debugDescription ? `\n\n${l.debugDescription}` : ""}${o.length > 1 ? `\n\n并发线程数：${n}` : ""}`)) return;
				t.updateBusyLabel?.(r, d, "刷新中…");
				let h = await b("token", "/api/accounts/refresh-token-bulk", { account_ids: o });
				if (!h) return;
				let g = pi(h.skipped).length;
				e.notify(`刷新AT已入队 ${Q(h.started_count)} 个，忙碌 ${Q(h.busy_count)} 个，失败 ${Q(h.failed_count)}${g ? `，跳过 ${g}` : ""}${_i(h)}`), bi(h, f.single) && m(() => Un({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: ci[f.kind],
					target: s || void 0,
					result: h
				}), v), m(() => t.refresh(c), v), m(() => t.refreshSummary(), v);
			} else if (f.kind === "mail") {
				u("扫描中…");
				let n = await b("mail", f.single ? `/api/accounts/${o[0]}/check-deactivation-mail` : "/api/accounts/check-deactivation-mail-bulk", f.single ? void 0 : { account_ids: o });
				if (!n) return;
				e.notify(f.single ? "封号邮件扫描已入队；不会刷新 AT" : `已入队 ${Q(n.started_count)} 个，跳过 ${Q(n.skipped_count)} 个；不会刷新 AT${_i(n)}`), bi(n, f.single) && m(() => Un({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: ci[f.kind],
					target: s || void 0,
					result: n
				}), v), m(() => p(f.single || Q(n.started_count) > 0 ? o : [], c, _), v);
			} else if (f.kind === "extract") {
				if (f.single) {
					let t = a.rowHints.find((e) => String(e.id) === String(o[0]));
					if (!t) {
						e.notify("账号不存在");
						return;
					}
					if (String(t.current_plan_type || t.plan_type || "").toLowerCase() !== "free" || Si(t) !== "free_trial") {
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
					let t = Q(n.skipped_count) + Q(n.busy_count) + Q(n.failed_count), r = pi(n.started).filter((e) => e.fallback_from).length;
					e.notify(`已入队 ${Q(n.started_count)} 个${t ? `，跳过/失败 ${t} 个` : ""}${r ? `，其中 ${r} 个已自动跳过失败类型` : ""}${_i(n)}`);
				}
				bi(n, f.single) && m(() => Un({
					openTasks: t.openTasks,
					openTask: t.openAccountTaskLog
				}, {
					single: f.single,
					type: ci[f.kind],
					target: s || void 0,
					result: n
				}), v), await m(async () => {
					await t.reloadTasks(), await t.pollStatuses(c);
				});
			}
		} catch (t) {
			e.notify(f.error + di(t));
		} finally {
			h && n.delete(h), g?.();
		}
	}
	return {
		isSupported: ui,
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
var wi = {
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
	twofa_change: {
		label: "修改 2FA",
		type: "twofa_change"
	},
	complete: {
		label: "补全账号",
		type: "account_completion"
	}
}, Ti = {
	addPasswordSelectedAccounts: "password",
	addTwofaSelectedAccounts: "twofa",
	changePasswordSelectedAccounts: "password_change",
	changeTwofaSelectedAccounts: "twofa_change",
	completeSelectedAccounts: "complete"
}, Ei = /* @__PURE__ */ new Set([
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
]), Di = (e, t) => Object.prototype.hasOwnProperty.call(e, t);
function Oi(e) {
	let t = e.indexOf(":");
	return t < 0 ? {
		name: e,
		value: ""
	} : {
		name: e.slice(0, t),
		value: e.slice(t + 1)
	};
}
function ki(e) {
	let { name: t, value: n } = Oi(e);
	return t === "account-action" ? Di(wi, n) : t === "account-registration-task" ? /^[1-9]\d*$/.test(n) : !e.includes(":") && (Ei.has(t) || Di(Ti, t));
}
function Ai(e, t = !1) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let n = e;
	if (t && n.ok === !1) throw Error(typeof n.error == "string" ? n.error : "请求失败");
	return n;
}
function ji(e) {
	if (e == null) return [];
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	return e.map((e) => Ai(e));
}
function $(e) {
	let t = Number(e || 0);
	if (!Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function Mi(e) {
	return Array.isArray(e) ? Object.freeze(e.map(Mi)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, Mi(t)]))) : e;
}
function Ni(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return Mi({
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
function Pi(e) {
	let t = ji(e.started), n = ji(e.reused), r = ji(e.skipped);
	return Mi({
		started: t,
		reused: n,
		skipped: r,
		started_count: $(e.started_count ?? t.length),
		reused_count: $(e.reused_count ?? n.length),
		skipped_count: $(e.skipped_count ?? r.length)
	});
}
function Fi(e) {
	return `注册重跑：已创建 ${e.started_count} 个，进行中 ${e.reused_count} 个，跳过 ${e.skipped_count} 个`;
}
var Ii = {
	registration: "registration",
	registration_resume: "registration_resume",
	codex: "codex_retry",
	twofa: "account_setup_retry",
	plan_check: "plan_check"
};
function Li(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : null;
}
function Ri(e) {
	return ["skipped", "failed"].some((t) => Array.isArray(e[t]) && e[t].length > 0 || Number(e[`${t}_count`] || 0) > 0) ? Jn(e) : "";
}
function zi(e, t = [
	"started",
	"queued",
	"reused"
], n = !1) {
	let r = Li(e);
	return r ? Hn(e) ? !0 : t.some((e) => Array.isArray(r[e]) && r[e].length > 0) || t.some((e) => Number(r[`${e}_count`] || 0) > 0) || r.accepted === !0 && n : !1;
}
function Bi(e) {
	let t = Li(e);
	if (!t) return [];
	let n = [t.retry_action, ...["started", "reused"].flatMap((e) => Array.isArray(t[e]) ? t[e].map((e) => Li(e)?.retry_action) : [])];
	return [...new Set(n.filter((e) => typeof e == "string" && e in Ii).map((e) => Ii[e]))];
}
function Vi(e, t, n) {
	let r = Li(e);
	if (!n) return r?.registration_resume ? "registration_resume" : t;
	let i = Array.isArray(r?.started) ? r.started : [], a = /* @__PURE__ */ new Set();
	return i.length ? (i.some((e) => Li(e)?.registration_resume) && a.add("registration_resume"), i.some((e) => !Li(e)?.registration_resume) && a.add(t)) : Number(r?.started_count || 0) > 0 && a.add(t), [...a].join(",");
}
var Hi = (e) => e instanceof Error ? e.message : "请求失败，请稍后重试。", Ui = (e) => e === "account-registration-retry" || e === "retryAccountRegistration", Wi = (e) => e.startsWith("account-") || e.startsWith("codex-");
function Gi(e, t) {
	let n = /* @__PURE__ */ new Set(), r = /* @__PURE__ */ new Set(), i = (e, t) => Wi(Oi(e).name) ? JSON.stringify([e, ...t]) : e;
	async function a(e, n) {
		let r = e.length === 1 ? e[0] : void 0, i = r && n.rowHints.find((e) => String(e.id) === String(r.account_id)), a = Hn(r);
		await t.openTasks({
			filters: { target: r?.email || i?.email || (r ? n.expectedEmails[String(r.account_id)] || String(r.account_id ?? "") : "") || "" },
			taskId: a?.taskId,
			runId: a?.runId ?? null
		}), !a && r?.job_id && await t.openLog(fe(r.job_id));
	}
	async function o(t) {
		try {
			await t();
		} catch (t) {
			e.notify(`请求已处理，但页面更新失败: ${Hi(t)}`);
		}
	}
	function s(e, n) {
		n && zi(n.result, n.type === "sub2api_manual_upload" ? ["queued"] : void 0, n.single) && o(() => Un(t, n)), o(() => t.refresh(e));
	}
	async function c(c, l, u = null) {
		if (!ki(c)) throw Error(`未支持的账号动作：${Oi(c).name}`);
		if (e.canInvoke?.(c, u) === !1) return;
		let { name: d, value: f } = Oi(c), p = d === "account-action" ? f : Di(Ti, d) ? Ti[d] : void 0, m = p ? wi[p] : void 0, h, g, _ = [], v = !1, y = m ? `${m.label}失败: ` : d.includes("setup") || d === "setupSelectedAccounts" ? "补齐账号配置失败: " : d === "codex-stop" ? "停止失败: " : d === "codex-reset-retrying" ? "重置失败: " : d === "codex-retry" ? "触发补跑失败: " : d === "stopSelectedCodex" ? "停止选中补跑失败: " : d === "retrySelectedCodex" ? "批量补跑失败: " : d === "uploadSelectedCodexSub2" ? "批量上传 sub2 失败: " : "注册重跑提交失败: ";
		try {
			let y = Ni(l), b = y.accountIds.map(Number), x = b[0];
			if (!b.length) {
				e.notify("请先选择账号");
				return;
			}
			if (Wi(d) && b.length !== 1) throw Error("此操作只能选择一个账号");
			let S = y.rowHints.find((e) => String(e.id) === String(x)), C = y.expectedEmails[String(x)] || S?.email || "", w = S?.email || C || `账号 #${x}`;
			if (d === "account-registration-task") {
				await a([{
					account_id: x,
					email: C,
					job_id: fe(f)
				}], y);
				return;
			}
			if (Ui(d) && y.accountIds.some((e) => r.has(e))) {
				e.notify("所选账号的注册重跑正在提交，请稍后查看结果");
				return;
			}
			if (h = i(c, y.accountIds), n.has(h)) {
				h = void 0;
				return;
			}
			if (n.add(h), Ui(d) && (_ = y.accountIds, _.forEach((e) => r.add(e))), p && !Wi(d) && ["password_change", "twofa_change"].includes(p) && b.length > 20) {
				e.notify("修改密码或修改 2FA 单次最多操作 20 个账号");
				return;
			}
			let T;
			if (T = d === "account-setup" ? `补齐账号配置？\n\n${w}\n\n只执行账号密码、套餐查询和 Authenticator 2FA，不执行 Codex 授权。` : d === "setupSelectedAccounts" ? `确定补齐选中的 ${b.length} 个账号配置吗？\n\n只执行：账号密码、套餐查询、Authenticator 2FA。\n不会执行 Codex 授权。` : m ? Wi(d) ? `${m.label}？\n\n${w}` : `确定${m.label}选中的 ${b.length} 个账号吗？` : d === "codex-stop" ? `确定停止该账号的 Codex 补跑吗？\n\n${C}\n\n会发送停止信号并将状态标记为“已停止”。` : d === "codex-reset-retrying" ? `确定重置该账号的 Codex「补跑中」状态吗？\n\n${C}\n\n重置后状态会变为“失败”，可再次点击“补跑 Codex”。` : d === "codex-retry" ? `重新跑 Codex 授权？\n\n${C}\n\n按实际验证要求使用邮箱 OTP（自动收）。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑会在后台进行，完成后状态自动更新。` : d === "stopSelectedCodex" ? `确定停止选中的 ${b.length} 个账号的 Codex 补跑吗？\n\n会向正在补跑的任务发送停止信号，并将状态标记为“已停止”；未在补跑的账号会自动跳过。` : d === "retrySelectedCodex" ? `批量补跑选中的 ${b.length} 个账号 Codex 授权？\n\n并发线程数：${t.operationWorkers()}\n\n按实际验证要求使用邮箱 OTP。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑中和已废号账号会自动跳过。` : d === "uploadSelectedCodexSub2" ? `确定上传选中的 ${b.length} 个账号的 Codex OAuth 凭证到 sub2api 吗？\n\n未完成 Codex OAuth 的账号会自动跳过。` : `确定为${b.length === 1 ? `账号 #${x}` : `选中的 ${b.length} 个账号`}${b.length === 1 && S?.registration_retry?.label || "重跑原注册任务"}吗？\n\n复用原注册记录，按当前进度重跑或补齐缺失步骤。正在执行、已完成或没有原任务的账号会显示对应结果。`, !await e.confirm(T)) return;
			g = e.beginBusy?.(c, u, Ui(d) ? "提交中…" : d === "uploadSelectedCodexSub2" ? "提交上传…" : void 0) || void 0;
			let E = async (t, n) => {
				let r = Ai(await e.request(t, {
					method: "POST",
					headers: { "Content-Type": "application/json" },
					body: JSON.stringify(n)
				}), !0);
				return v = !0, r;
			};
			if (d === "account-setup" || d === "setupSelectedAccounts") {
				let t = d === "account-setup", n = await E(t ? `/api/accounts/${x}/setup` : "/api/accounts/setup-bulk", t ? {} : { account_ids: b }), r = ji(n.skipped).length;
				e.notify(t ? String(n.message || "已开始补齐账号配置") : (r ? `已开始补齐 ${$(n.started_count)} 个，跳过 ${r} 个` : `已开始补齐 ${$(n.started_count)} 个账号配置`) + Ri(n)), s(y, {
					single: t,
					target: t ? w : "",
					type: "account_setup_retry",
					result: n
				});
			} else if (p && m) {
				let t = d === "account-action", n = await E(t ? `/api/accounts/${x}/action` : "/api/accounts/action-bulk", t ? { action: p } : {
					account_ids: b,
					action: p
				}), r = ji(n.skipped).length;
				e.notify(t ? String(n.message || `${m.label}已入队`) : (r ? `已开始 ${$(n.started_count)} 个，跳过 ${r} 个` : String(n.message || `${m.label}已入队`)) + Ri(n));
				let i = Vi(n, m.type, !t);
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
				let t = d === "stopSelectedCodex", n = await E(`/api/codex/${t ? "stop" : "retry"}-bulk`, { account_ids: b }), r = ji(n.skipped).length;
				e.notify(t ? `已停止 ${$(n.stopped_count)} 个${r ? `，跳过 ${r} 个` : ""}` : (r ? `已开始 ${$(n.started_count)} 个，跳过 ${r} 个` : String(n.message || "已开始批量补跑")) + Ri(n)), s(y, t ? void 0 : {
					single: !1,
					target: "",
					type: "codex_retry",
					result: n
				});
			} else if (d === "uploadSelectedCodexSub2") {
				let n = await E("/api/accounts/codex/upload-sub2-bulk", { account_ids: b }), r = $(n.skipped_count ?? ji(n.skipped).length) + $(n.failed_count ?? ji(n.failed).length), i = r ? Jn(n) : "";
				n.accepted ? (e.notify(`手动上传已入队 ${$(n.queued_count ?? ji(n.queued).length)} 个，未入队 ${r} 个，请在任务中心查看结果${i}`), s(y, {
					single: !1,
					type: "sub2api_manual_upload",
					result: n
				})) : (e.notify(`已上传 ${$(n.uploaded_count)} 个${r ? `，跳过/失败 ${r} 个${i}` : ""}`), await o(() => t.pollStatuses(y)));
			} else if (Ui(d)) {
				let n = await E(b.length === 1 ? `/api/accounts/${x}/registration-retry` : "/api/accounts/registration-retry-bulk", b.length === 1 ? {} : { account_ids: b }), r = Pi(n), i = Wi(d);
				if (e.notify(Fi(r) + (i ? "" : Ri(n))), i && t.showRegistrationResult(r, y, (e) => a(e, y)), i) {
					if ((r.started[0] || r.reused[0]) && zi(r)) {
						let e = Bi(n)[0] || "registration";
						await o(() => Un(t, {
							single: !0,
							target: C,
							type: e,
							result: n
						}));
					}
				} else {
					let e = Bi(n);
					e.length && zi(r) ? await o(() => Un(t, {
						single: !1,
						type: e.join(","),
						result: n
					})) : zi(r) && await o(() => Un(t, {
						single: !1,
						type: "registration",
						result: n
					}));
				}
				await t.refresh(y);
			}
		} catch (t) {
			v && (y = Ui(d) ? "注册重跑请求已处理，页面更新失败: " : "请求已处理，但页面更新失败: "), e.notify(y + Hi(t));
		} finally {
			h && n.delete(h), _.forEach((e) => r.delete(e)), g?.();
		}
	}
	return {
		isSupported: ki,
		invoke: c,
		isPending: (e, t) => Ui(Oi(e).name) ? t.accountIds.some((e) => r.has(e)) : n.has(i(e, t.accountIds))
	};
}
// src/features/accounts/localMutations.ts
var Ki = (e) => e === "only" ? "已归档账号" : e === "all" ? "全部账号" : "未归档账号", qi = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败，请稍后重试。";
function Ji(e) {
	let t = e.indexOf(":");
	return {
		name: t < 0 ? e : e.slice(0, t),
		value: t < 0 ? void 0 : e.slice(t + 1)
	};
}
function Yi(e) {
	let { name: t, value: n } = Ji(e);
	return ["account-archive", "account-email-invalid"].includes(t) ? n === "0" || n === "1" : t === "setAccountsEmailInvalid" ? n === void 0 || n === "0" || n === "1" : n === void 0 && [
		"account-delete",
		"account-restore",
		"archiveSelectedAccounts",
		"deleteSelectedAccounts",
		"deleteDeactivatedAccounts"
	].includes(t);
}
function Xi(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function Zi(e) {
	let t = Number(e);
	if (e == null || e === "" || typeof e == "boolean" || !Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function Qi(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return [...new Set(e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
		return Number.isSafeInteger(Number(e)) ? Number(e) : e;
	}))];
}
function $i(e, t) {
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	let n = new Set(t.map(String));
	return [...new Set(e.map((e) => Xi(e).id).filter((e) => (typeof e == "number" && Number.isSafeInteger(e) || typeof e == "string") && n.has(String(e))).map(String))];
}
function ea(e) {
	let t = /* @__PURE__ */ new Set(), n = (e, t) => e.startsWith("account-") ? JSON.stringify([e, ...t.accountIds]) : Ji(e).name;
	async function r(t, n, r = !1) {
		if ([
			"/api/accounts/archive-bulk",
			"/api/accounts/delete-bulk",
			"/api/accounts/note-bulk",
			"/api/accounts/email-invalid-bulk"
		].includes(t)) {
			let r = await me(e.request, t, n, { onAccepted: (t) => e.notify(`批量命令已受理，正在执行（命令 ${t.command_id}）`) });
			return Xi(he(r, "accounts", t.endsWith("/delete-bulk") ? "delete" : "update"));
		}
		let i = r ? new AbortController() : void 0, a = i ? setTimeout(() => i.abort(), 3e4) : void 0;
		try {
			return Xi(await e.request(t, {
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
		i && e.notify(`${r ? "操作已处理，" : ""}页面刷新失败: ${qi(i.reason)}`);
	}
	async function a(a, o, s = null) {
		if (!Yi(a)) throw Error(`未支持的账号动作：${Ji(a).name}`);
		if (e.canInvoke?.(a, s) === !1) return;
		let { name: c, value: l } = Ji(a), u = c === "deleteDeactivatedAccounts", d = c === "account-email-invalid" || c === "setAccountsEmailInvalid", f, p, m = !1, h = !1, g = !1, _ = u ? "删除请求失败，请刷新核实：" : d ? "更新邮箱失效标记失败: " : c === "account-restore" ? "恢复账号失败: " : c === "deleteSelectedAccounts" ? "批量删除失败: " : "删除失败: ";
		try {
			let i = u ? [] : Qi(o), v = o.archived;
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
				}), d = Zi(u.updated_count), f = Array.isArray(u.skipped) ? u.skipped.length : 0;
				if (h = !0, Array.isArray(u.items)) {
					let t = $i(u.updated, i);
					t.length && e.removeAcknowledgedSelection(t, o);
				}
				e.notify(`${n ? "已标记邮箱失效" : "已清除本地邮箱失效标记"} ${d} 个${f ? `，跳过 ${f} 个（邮箱可能已变更）` : ""}`);
			} else if (u) {
				if (![
					"0",
					"only",
					"all"
				].includes(v)) throw Error("归档范围无效");
				if (!await e.confirm(`确定删除「${Ki(v)}」范围内全部已废账号？\n\n不限当前页，不受勾选、搜索或其他筛选影响。仅删除本地账号记录，保留邮箱池和巡检历史。此操作不可撤销。`)) return;
				p = e.beginBusy?.(a, s) || void 0, m = !0, g = !0;
				let t = Zi((await r("/api/accounts/delete-deactivated", { archived: v }, !0)).deleted_count);
				h = !0, e.clearSelection(o), e.notify(`已删除 ${t} 个已废账号`);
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
				let t = c === "account-archive" || c === "archiveSelectedAccounts", n = !c.startsWith("account-"), u = n ? v !== "only" : l === "1", d = t ? u ? "归档" : "恢复" : "删除";
				_ = `${n ? "批量" : ""}${d}失败: `;
				let f = t ? u ? n ? "归档后默认账号列表不会查询/显示这些账号，可勾选“查看归档”单独查看。" : "归档后默认账号列表不会查询/显示它，可勾选“查看归档”单独查看。" : n ? "恢复后这些账号会回到默认账号列表。" : "恢复后会回到默认账号列表。" : "会从本地账号列表、注册成功邮箱和 token 文件中移除。";
				if (!await e.confirm(n ? `确定${d}选中的 ${i.length} 个账号吗？\n\n${f}` : `确定${d}账号 #${y}？\n\n${x}\n\n${f}`)) return;
				p = e.beginBusy?.(a, s, t ? `${d}中…` : void 0) || void 0, m = !0;
				let b = await r(n ? `/api/accounts/${t ? "archive" : "delete"}-bulk` : `/api/accounts/${y}/${t ? "archive" : "delete"}`, n ? {
					account_ids: i,
					...t ? { archived: u } : {}
				} : t ? { archived: u } : {}), S, C;
				if (n) {
					S = $i(b[t ? "updated" : "deleted"], i);
					let e = Zi(b[t ? "updated_count" : "deleted_count"]), n = Array.isArray(b.skipped) ? b.skipped.length : 0;
					C = `已${d} ${e} 个${n ? `，跳过 ${n} 个` : ""}`;
				} else {
					if (b[t ? "updated" : "deleted"] !== !0 || (t || b.id !== void 0) && String(b.id) !== String(y)) throw Error("服务端未确认账号操作结果");
					S = [String(y)], C = t ? u ? "账号已归档" : "账号已恢复" : "账号已删除";
				}
				h = !0, g = !0, S.length && e.removeAcknowledgedSelection(S, o), e.notify(C);
			}
		} catch (t) {
			e.notify(t instanceof ge ? t.message : `${h ? "操作已处理，页面更新失败: " : _}${qi(t)}`);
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
		isSupported: Yi,
		invoke: a,
		isPending: (e, r) => t.has(n(e, r))
	};
}
// src/features/accounts/actions.ts
var ta = {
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
}, na = {
	copy_line: "账号整行已复制",
	chatgpt_session: "ChatGPT session 已复制",
	account_password: "账号密码已复制",
	totp_secret: "TOTP 密钥已复制",
	access_token: "Token 已复制"
}, ra = {
	downloadSelectedAccountTxt: "生成 TXT 失败: ",
	downloadSelectedAccountSessions: "下载 Session 失败: ",
	downloadSelectedCpa: "下载 CPA 失败: "
}, ia = (e, t) => Object.prototype.hasOwnProperty.call(e, t);
function aa(e) {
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
function oa(e) {
	let { name: t, value: n, hasValue: r } = aa(e);
	return t === "account-copy-secret" ? r && ia(na, n) : !r && (t === "account-totp-copy" || ia(ta, t) || ia(ra, t));
}
function sa(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function ca(e) {
	if (!e) return "";
	if (typeof e != "string") throw Error("服务端响应格式无效");
	return e;
}
function la(e) {
	let t = Number(e || 0);
	if (!Number.isFinite(t) || !Number.isInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function ua(e) {
	if (e.download_url == null || e.download_url === "") throw Error("服务端未返回下载地址");
	if (typeof e.download_url != "string" || e.filename != null && typeof e.filename != "string") throw Error("服务端响应格式无效");
	if (!e.download_url.trim()) throw Error("服务端未返回下载地址");
	return {
		url: e.download_url,
		filename: e.filename || ""
	};
}
function da(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	let t = e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
		return Number(e);
	});
	return Object.freeze([...new Set(t)]);
}
function fa(e) {
	return e instanceof Error ? e.message : "请求失败，请稍后重试。";
}
function pa(e) {
	let t = e.queued ? Ci(e, e.queued) : void 0, n = e.setup ? Gi(e, e.setup) : void 0, r = e.local ? ea({
		...e.local,
		request: e.request,
		notify: e.notify,
		confirm: e.confirm,
		canInvoke: e.canInvoke,
		beginBusy: e.beginBusy
	}) : void 0, i = /* @__PURE__ */ new Set(), a = (e, t) => e.startsWith("account-") ? JSON.stringify([e, ...t.map(String)]) : e, o = async (t, n) => sa(await e.request(t, {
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
		return n.values.map((e) => ca(sa(e).value)).filter(Boolean);
	}
	async function c(c, l, u = null) {
		if (t?.isSupported(c)) return t.invoke(c, l, u);
		if (n?.isSupported(c)) return n.invoke(c, l, u);
		if (r?.isSupported(c)) return r.invoke(c, l, u);
		if (!oa(c)) throw Error(`未支持的账号动作：${aa(c).name}`);
		if (e.canInvoke?.(c, u) === !1) return;
		let { name: d, value: f } = aa(c), p = ia(ta, d) ? ta[d] : void 0, m = p?.error ?? ra[d] ?? (d === "account-totp-copy" ? "复制验证码失败: " : "复制失败: "), h, g, _ = !1, v = () => {
			h && i.delete(h);
			let e = g;
			g = void 0, e?.();
		};
		try {
			let t = da(l);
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
				let n = ca(sa(await e.request(`/api/accounts/${t[0]}/secret?field=${encodeURIComponent(f)}`)).value);
				if (!n) {
					e.notify("可复制内容为空");
					return;
				}
				await e.clipboard(n), e.notify(na[f]);
			} else if (d === "account-totp-copy") {
				let n = sa(await e.request(`/api/accounts/${t[0]}/totp-code`)), r = ca(n.code);
				if (!r) throw Error("验证码为空");
				let i = la(n.remaining_seconds), a = await e.clipboard(r, !1);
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
				}), { url: r, filename: i } = ua(n), a = la(n.added_count), s = la(n.skipped_count);
				await e.downloadUrl(r, i), e.notify(a === 0 ? `没有可下载的 Session，已生成结果清单，跳过 ${s} 个；开始下载，分类原因见 ZIP 内 manifest.json；Session 缺失或无效的账号请先刷新 AT，读取失败的账号请重试` : `已打包 ${a} 个账号 Session，跳过 ${s} 个；开始下载，结果见 ZIP 内 manifest.json`);
			} else if (d === "downloadSelectedCpa") {
				let n = await o("/api/accounts/download-cpa-bulk", {
					account_ids: t,
					prepare: !0
				}), { url: r, filename: i } = ua(n), a = la(n.error_count);
				await e.downloadUrl(r, i), e.notify(`已生成 ZIP，开始下载${a ? `（${a} 个失败见 manifest）` : ""}`), e.schedule(() => {
					Promise.resolve().then(() => e.reloadCodex()).catch((t) => e.notify(`下载已开始，但 Codex 列表刷新失败: ${fa(t)}`));
				}, 1200);
			}
		} catch (t) {
			e.notify(m + fa(t));
		} finally {
			_ ? e.schedule(v, 1200) : v();
		}
	}
	return {
		isSupported: (e) => oa(e) || t?.isSupported(e) === !0 || n?.isSupported(e) === !0 || r?.isSupported(e) === !0,
		invoke: c,
		isPending: (e, o) => i.has(a(e, o.accountIds)) || t?.isPending(e, o) === !0 || n?.isPending(e, o) === !0 || r?.isPending(e, o) === !0,
		receipts: t?.receipts,
		setVisible: (e) => t?.setVisible(e),
		dispose: () => t?.dispose()
	};
}
// src/features/accounts/browserDownloads.ts
function ma(e) {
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
function ha(e, t) {
	let n = ae(t.query), r = ma({
		document,
		origin: window.location.origin,
		urls: URL,
		schedule: (e, t) => setTimeout(e, t)
	}), i = pa({
		...t.actionDependencies,
		request: X,
		...r,
		now: () => /* @__PURE__ */ new Date(),
		schedule: (e, t) => setTimeout(e, t)
	});
	return j(Kr, {
		adapter: n,
		api: Zr(n),
		presentation: qe(t.presentation),
		callbacks: t.callbacks,
		detailApi: Qr(),
		detailPresentation: t.detailPresentation,
		syncModalScrollLock: t.syncModalScrollLock,
		actions: i,
		inspectionDependencies: {
			...t.inspectionDependencies,
			request: X
		},
		emailChangeDependencies: {
			...t.emailChangeDependencies,
			request: X
		},
		c2aDependencies: {
			...t.c2aDependencies,
			request: X
		},
		initialCapabilities: t.capabilities
	}).provide(He, t.actionDependencies.clipboard).mount(e);
}
export { ha as mountAccounts };
