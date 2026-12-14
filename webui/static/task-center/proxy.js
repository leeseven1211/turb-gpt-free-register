import { $ as e, A as t, C as n, F as r, K as i, L as a, Q as o, S as s, U as c, _ as l, a as u, at as d, c as f, d as p, et as m, ft as h, g, h as _, ht as v, j as y, k as b, l as x, m as S, mt as C, n as w, nt as T, q as E, s as D, t as O, ut as k, v as A, x as j, y as M } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { n as N, r as P, t as F } from "./ListFilterSummary-8Ot7gR5M.js";
import { t as I } from "./ListPagination-BPrxmoJH.js";
import { n as L } from "./usePageScroll-LtKp46lw.js";
import { t as R } from "./ListResult-CKrP-yPD.js";
import { n as z, t as B } from "./time-DOD6oyhP.js";
import { n as ee, t as te } from "./pagination-Zv8HJD-5.js";
import { n as V, t as ne } from "./ColumnResizer-CQJ5BWt2.js";
import { n as H, r as U } from "./client-B5R_MNgP.js";
import { r as re } from "./taskIds-BlchWwUp.js";
// src/features/proxy/presentation.ts
function W(e, t = "—") {
	return e == null || e === "" ? t : typeof e == "string" || typeof e == "number" ? String(e) : t;
}
function G(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : {};
}
function K(e) {
	return Array.isArray(e) ? e.filter((e) => e && typeof e == "object" && !Array.isArray(e)) : [];
}
function q(e) {
	if (e == null || e === "") return null;
	let t = Number(e);
	return Number.isFinite(t) && t >= 0 ? t : null;
}
function J(e) {
	let t = q(e);
	if (t == null) return "—";
	if (t < 1024) return `${t} B`;
	let n = [
		"KB",
		"MB",
		"GB",
		"TB"
	], r = t, i = -1;
	for (; r >= 1024 && i < n.length - 1;) r /= 1024, i++;
	return `${r >= 100 ? r.toFixed(0) : r >= 10 ? r.toFixed(1) : r.toFixed(2)} ${n[i]}`;
}
var ie = {
	pending: "待验证",
	fetching: "提取中",
	checking: "复检中",
	ready: "可领取",
	shared: "共享库存",
	shared_pending: "共享线路检测中",
	shared_leased: "共享查询中",
	pool_leased: "任务独占中",
	cooldown: "冷却中",
	quarantine: "故障隔离",
	rotation_wait: "等待轮换",
	retired: "已退役",
	leased: "租约中",
	recent: "最近释放",
	released: "已释放",
	expired: "已过期",
	failed: "失败",
	unavailable: "未采集",
	observed: "可观测",
	complete: "已完成",
	running: "运行中",
	available: "可观测"
};
function Y(e) {
	let t = W(e, "");
	return {
		label: ie[t] || "未知状态",
		title: t || "未提供状态",
		tone: ["failed", "quarantine"].includes(t) ? "danger" : [
			"leased",
			"shared_leased",
			"pool_leased",
			"running"
		].includes(t) ? "active" : [
			"ready",
			"available",
			"observed",
			"released"
		].includes(t) ? "success" : "neutral"
	};
}
var ae = {
	supply_unavailable: {
		label: "补货暂不可用",
		evidence: "补货暂不可用"
	},
	supply_candidates_duplicate: {
		label: "候选已占用",
		evidence: "供应商返回的候选均已占用或处于冷却期"
	},
	transport_failure: {
		label: "线路连接失败",
		evidence: "线路连接失败"
	},
	check_interrupted: {
		label: "复检中断",
		evidence: "复检中断"
	},
	health_check_failed: {
		label: "健康检查失败",
		evidence: "健康检查失败"
	}
};
function X(e) {
	let t = W(e, ""), n = ae[t];
	return n ? {
		...n,
		evidence: `${n.evidence}（${t}）`
	} : {
		label: t ? "库存异常" : "—",
		evidence: t
	};
}
function Z(e, t) {
	let n = e.registration_job_id != null && e.registration_job_id !== "";
	if ((e.operation_task_id == null || e.operation_task_id === "") && !n) return "未关联任务";
	let r = W(e.operation_task_type, n ? "registration" : "");
	return r ? t?.("task_type", r) || {
		registration: "注册",
		plan_check: "查套餐",
		token_refresh: "刷新 Token",
		live_check: "查活"
	}[r] || r : "未关联任务";
}
function oe(e, t = !1) {
	return [
		["任务", e.operation_task_id],
		["运行", e.operation_run_id],
		...t ? [["注册 job", e.registration_job_id]] : []
	].filter(([, e]) => e != null && e !== "").map(([e, t]) => `${e} #${W(t)}`).join(" · ") || "—";
}
function se(e, t) {
	return {
		text: Z(e, t),
		secondary: oe(e, e.operation_task_id == null || e.operation_task_id === ""),
		title: [Z(e, t), oe(e, !0)].join(" · ")
	};
}
function ce(e) {
	if (e.availability !== "available" || q(e.total_bytes) == null) return {
		text: "未采集",
		title: "未采集"
	};
	let t = `${J(e.upload_bytes)} / ${J(e.download_bytes)} / ${J(e.total_bytes)}`, n = e.source === "protocol_http" && (q(e.byte_unknown_count) || 0) > 0;
	return {
		text: t,
		secondary: n ? "部分字节未知" : void 0,
		title: t + (n ? "（部分字节未知）" : "")
	};
}
function le(e) {
	let t = G(e);
	return [
		"1xx",
		"2xx",
		"3xx",
		"4xx",
		"5xx",
		"unknown"
	].flatMap((e) => {
		let n = t[e];
		return typeof n == "number" && Number.isSafeInteger(n) && n >= 0 ? [`${e}: ${n}`] : [];
	}).join(" / ");
}
function ue(e, t, n) {
	let r = [], i = (e, t) => {
		t != null && t !== "" && r.push({
			label: e,
			value: W(t)
		});
	}, a = (e) => e ? z(e) : null;
	if (e === "history") return [
		["租约 ID", t.lease_id],
		["线路来源", t.provider],
		["出口 IP", t.exit_ip],
		["状态", ie[W(t.state)] || t.state],
		["账号", t.account_id],
		["用途", t.purpose],
		["任务", t.operation_task_id],
		["运行", t.operation_run_id],
		["注册 job", t.registration_job_id],
		["重试序号", t.route_attempt_no],
		["获取时间", a(t.acquired_at)],
		["到期时间", a(t.expires_at)],
		["释放时间", a(t.released_at)]
	].forEach(([e, t]) => i(String(e), t)), r;
	[
		["来源", t.source],
		["字节口径", t.source === "protocol_http" ? "HTTP 传输正文；不含请求/响应头、TLS、隧道或代理商账单" : "浏览器可观测字节；不等同代理商账单"],
		["总请求耗时", t.duration_ms == null ? null : `${W(t.duration_ms)} 毫秒`],
		["状态族", le(t.status_families)],
		["重定向次数", t.redirect_count],
		["解压后响应正文", t.decoded_response_bytes == null ? null : J(t.decoded_response_bytes)],
		["字节未知请求数", t.byte_unknown_count],
		["注册 Attempt", t.registration_attempt_id],
		["注册 Run", t.registration_run_id],
		["方法", t.method],
		["上传流量", J(t.upload_bytes)],
		["下载流量", J(t.download_bytes)],
		["总流量", J(t.total_bytes)],
		["请求数", t.request_count],
		["失败数", t.failed_count],
		["未完成数", t.unfinished_count],
		["未知数", t.unknown_count],
		["线路租约", t.proxy_lease_id],
		["账号", t.account_id],
		["任务类型", Z(t, n)],
		["注册 job", t.registration_job_id],
		["任务", t.operation_task_id],
		["运行", t.operation_run_id],
		["开始时间", a(t.started_at)],
		["完成时间", a(t.ended_at)]
	].forEach(([e, t]) => i(String(e), t));
	let o = G(t.proxy_transport);
	if (o.available) {
		i("代理隧道传输", J(o.total_bytes)), i("隧道口径", "含 TLS、启动和后台请求；与页面字节重叠，不相加；不含 TCP/IP 开销、缓存匿名填充和代理商账单"), i("连接前已拦截", `${q(o.blocked_connection_count) ?? 0} 次；没有估算节省字节`);
		for (let e of K(o.destinations).slice(0, 50)) i(`目标 ${W(e.host)}:${W(e.port)}`, `${J(e.total_bytes)} · 连接 ${W(e.connection_count)} · 失败 ${W(e.failed_connection_count)} · 拦截 ${W(e.blocked_connection_count)} · 重试 ${W(e.connect_retry_count)} · 恢复 ${W(e.recovered_connection_count)}`);
	}
	let s = K(t.resource_details);
	if (s.length) {
		i("资源明细", `页面可观测口径；以下显示前 ${Math.min(50, s.length)} 项，完整有界明细见任务日志`);
		for (let e of s.slice(0, 50)) i(W(e.url), `${W(e.resource_type)} · ${J(e.total_bytes)}`);
	}
	let c = G(t.js_coverage);
	if (c.enabled) {
		i("JS 覆盖率", `target ${W(c.target_count)} · 已采集 ${W(c.collected_target_count)} · 不支持/失败 ${W(c.unsupported_target_count)}；未观察到执行不能证明资源可安全拦截`);
		for (let e of K(c.scripts).slice(0, 50)) i(W(e.url), `函数 ${W(e.function_count)} · 观察到执行 ${W(e.executed_function_count)}`);
	}
	return r;
}
// src/features/proxy/useProxyPoolPagination.ts
function de(e) {
	let t = S(e), n = T(1), r = T(20), i = S(() => ee(t.value.length, r.value)), a = S(() => (n.value - 1) * r.value), o = S(() => t.value.slice(a.value, a.value + r.value));
	return c(i, (e) => {
		n.value > e && (n.value = e);
	}), {
		inventory: t,
		page: n,
		pageSize: r,
		pageStart: a,
		visibleInventory: o
	};
}
// src/features/proxy/ProxyPool.vue?vue&type=script&setup=true&lang.ts
var fe = {
	class: "pt-workspace",
	"data-proxy-module-panel": "pool"
}, pe = {
	class: "pt-summary",
	"aria-label": "代理池库存摘要"
}, me = { "data-proxy-summary": "poolCapacity" }, he = ["data-proxy-summary"], ge = {
	class: "ui-list pt-panel",
	"aria-label": "独立代理池库存"
}, _e = { class: "ui-list-toolbar pt-pool-header" }, ve = { class: "ui-list-toolbar__main" }, ye = {
	key: 0,
	role: "status"
}, be = {
	key: 1,
	role: "status"
}, xe = { class: "ui-list-toolbar__actions" }, Se = ["disabled"], Ce = {
	key: 0,
	class: "pt-country-summary",
	"aria-label": "分国家代理池统计"
}, we = { class: "pt-country-cards" }, Te = { class: "pt-country-metrics" }, Ee = { key: 1 }, De = {
	class: "ui-table pt-table pt-pool-table",
	"data-proxy-table": "pool"
}, Oe = /*#__PURE__*/ O(/* @__PURE__ */ n({
	__name: "ProxyPool",
	props: {
		pool: {},
		loading: { type: Boolean }
	},
	emits: ["refresh"],
	setup(e, { emit: t }) {
		let n = e, u = t, d = S(() => n.pool?.counts ?? {}), f = S(() => n.pool?.country_pools ?? []), { inventory: m, page: y, pageSize: b, pageStart: x, visibleInventory: C } = de(() => n.pool?.items ?? []), w = T(null);
		c([y, b], () => {
			w.value && (w.value.scrollTop = 0);
		});
		let E = S(() => `${[
			"fetching",
			"checking",
			"ready",
			"leased",
			"shared",
			"rotation_wait"
		].reduce((e, t) => e + (q(d.value[t]) ?? 0), 0)} / ${n.pool?.policy.max_size || "—"}`), D = [
			[
				"poolReady",
				"ready",
				"可领取"
			],
			[
				"poolFetching",
				"fetching",
				"补货中"
			],
			[
				"poolChecking",
				"checking",
				"复检中"
			],
			[
				"poolLeased",
				"leased",
				"独占使用"
			],
			[
				"poolShared",
				"shared",
				"共享使用"
			]
		], O = [
			["ready", "可领取"],
			["fetching", "补货中"],
			["checking", "复检中"],
			["leased", "独占使用"],
			["shared", "共享使用"],
			["rotation_wait", "等待轮换"],
			["quarantine", "故障隔离"]
		], P = (e) => q(e) ?? "—";
		return (t, n) => (r(), A("div", fe, [_("div", pe, [_("div", null, [n[3] ||= _("span", null, "代理池容量", -1), _("strong", me, v(e.pool ? E.value : "—"), 1)]), (r(), A(p, null, a(D, ([t, n, r]) => _("div", { key: t }, [_("span", null, v(r), 1), _("strong", { "data-proxy-summary": t }, v(e.pool ? d.value[n] || 0 : "—"), 9, he)])), 64))]), _("section", ge, [
			_("header", _e, [_("div", ve, [n[4] ||= _("h3", null, "代理池库存", -1), e.pool ? (r(), A("span", ye, [
				j("快照包含最近 " + v(k(m).length) + " 条库存 · 最小可用 " + v(e.pool.policy.min_ready || 0) + " · 本进程等待 " + v(e.pool.waiting_local || 0) + " / 维护线程 " + v(e.pool.workers_local || 0), 1),
				f.value.length ? (r(), A(p, { key: 0 }, [j(" · 分国家 " + v(f.value.length) + " 组", 1)], 64)) : l("", !0),
				e.pool.capacity_warning ? (r(), A(p, { key: 1 }, [j(" · " + v(e.pool.capacity_warning), 1)], 64)) : l("", !0)
			])) : (r(), A("span", be, v(e.loading ? "正在加载代理池库存" : "代理池快照暂不可用"), 1))]), _("div", xe, [_("button", {
				type: "button",
				class: "ui-button ui-refresh-button",
				disabled: e.loading,
				onClick: n[0] ||= (e) => u("refresh")
			}, v(e.loading ? "刷新中…" : "刷新"), 9, Se)])]),
			f.value.length ? (r(), A("div", Ce, [n[5] ||= _("strong", null, "分国家库存", -1), _("div", we, [(r(!0), A(p, null, a(f.value, (e, t) => (r(), A("div", {
				key: String(e.provider) + ":" + String(e.region) + ":" + t,
				class: "pt-country-card"
			}, [
				s(N, {
					text: k(W)(e.region || e.country, "未标注"),
					secondary: k(W)(e.provider, "未标注")
				}, null, 8, ["text", "secondary"]),
				_("div", Te, [(r(), A(p, null, a(O, ([t, n]) => _("span", {
					key: t,
					class: h(["pt-country-metric", {
						"is-nonzero": Number(k(G)(e.counts)[t]) > 0,
						"is-warn": t === "quarantine" && Number(k(G)(e.counts)[t]) > 0
					}])
				}, v(n) + " " + v(P(k(G)(e.counts)[t])), 3)), 64))]),
				_("small", null, "等待 " + v(P(e.waiting_local)) + " · 目标 " + v(P(e.target_ready)), 1),
				e.last_supply_error ? (r(), g(R, {
					key: 0,
					label: k(X)(e.last_supply_error).label,
					title: k(X)(e.last_supply_error).evidence,
					tone: "warning"
				}, {
					details: i(() => [j(v(k(X)(e.last_supply_error).evidence), 1)]),
					_: 2
				}, 1032, ["label", "title"])) : l("", !0),
				e.last_supply_error && Number(e.retry_after_seconds) ? (r(), A("small", Ee, v(e.retry_after_seconds) + " 秒后补货", 1)) : l("", !0)
			]))), 128))])])) : l("", !0),
			_("div", {
				ref_key: "tableScroll",
				ref: w,
				class: "ui-table-scroll pt-table-scroll",
				tabindex: "0",
				"aria-label": "代理池库存，可横向滚动"
			}, [_("table", De, [_("thead", null, [_("tr", null, [(r(), A(p, null, a([
				"资源",
				"状态",
				"来源 / 国家",
				"脱敏端点",
				"脱敏出口",
				"校验 / 到期",
				"最近错误"
			], (e) => _("th", {
				key: e,
				scope: "col"
			}, v(e), 1)), 64))])]), _("tbody", null, [(r(!0), A(p, null, a(k(C), (e, t) => (r(), A("tr", { key: String(e.resource_id || k(x) + t) }, [
				_("td", null, [s(N, { text: k(W)(e.resource_id) }, null, 8, ["text"])]),
				_("td", null, [s(R, {
					label: k(Y)(e.state).label,
					title: k(Y)(e.state).title,
					tone: k(Y)(e.state).tone
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				_("td", null, [s(N, {
					text: k(W)(e.provider),
					secondary: k(W)(e.region)
				}, null, 8, ["text", "secondary"])]),
				_("td", null, [s(N, { text: k(W)(e.endpoint) }, null, 8, ["text"])]),
				_("td", null, [s(N, { text: k(W)(e.exit_ip) }, null, 8, ["text"])]),
				_("td", null, [s(N, {
					text: `校验 ${k(z)(e.checked_at)}`,
					secondary: `到期 ${k(z)(e.expires_at)}`
				}, null, 8, ["text", "secondary"])]),
				_("td", null, [s(R, {
					label: k(X)(e.last_error_code).label,
					title: k(X)(e.last_error_code).evidence,
					tone: e.last_error_code ? "warning" : "neutral"
				}, M({ _: 2 }, [e.last_error_code ? {
					name: "details",
					fn: i(() => [j(v(k(X)(e.last_error_code).evidence), 1)]),
					key: "0"
				} : void 0]), 1032, [
					"label",
					"title",
					"tone"
				])])
			]))), 128)), k(m).length ? l("", !0) : (r(), g(L, {
				key: 0,
				colspan: 7,
				loading: e.loading && !e.pool,
				"loading-title": "正在加载代理池库存",
				title: e.pool ? "暂无脱敏库存" : "暂时没有代理池快照",
				text: e.pool ? "等待后台补货或复检" : "代理池服务或旧版本接口暂未返回脱敏库存"
			}, null, 8, [
				"loading",
				"title",
				"text"
			]))])])], 512),
			e.pool ? (r(), g(I, {
				key: 1,
				page: k(y),
				"onUpdate:page": n[1] ||= (e) => o(y) ? y.value = e : null,
				size: k(b),
				"onUpdate:size": n[2] ||= (e) => o(b) ? b.value = e : null,
				total: k(m).length,
				class: "pt-pool-pagination",
				label: "代理池库存分页"
			}, null, 8, [
				"page",
				"size",
				"total"
			])) : l("", !0)
		])]));
	}
}), [["__scopeId", "data-v-ab133a4d"]]), Q = {
	search: "搜索",
	state: "状态",
	purpose: "用途",
	window: "时间"
}, ke = [
	{
		value: "all",
		label: "全部时间"
	},
	{
		value: "1h",
		label: "最近 1 小时"
	},
	{
		value: "24h",
		label: "最近 24 小时"
	},
	{
		value: "7d",
		label: "最近 7 天"
	}
], Ae = [
	"pending",
	"leased",
	"shared_pending",
	"shared_leased",
	"pool_leased"
];
function je(e, t, n, r) {
	if (e === "window") return ke;
	let i = e === "purpose" ? n?.purposes ?? [] : t === "traffic" ? ["available"] : (n?.lease_states ?? []).filter((e) => t === "current" ? Ae.includes(e) : !Ae.includes(e)), a = [...new Set(i.filter((e) => typeof e == "string" && e !== "all"))];
	return r && r !== "all" && !a.includes(r) && a.push(r), [{
		value: "all",
		label: e === "state" ? "全部状态" : "全部用途"
	}, ...a.map((t) => ({
		value: t,
		label: e === "state" ? Y(t).label : t
	}))];
}
function Me(e, t) {
	let n = [], r = (e, t, r) => n.push({
		key: e,
		label: `${t}：${r}`,
		title: `${t}：${r}`,
		removeLabel: `清除${t}筛选`
	});
	e.search && r("search", "搜索", e.search), e.window !== "all" && r("window", "时间", ke.find((t) => t.value === e.window)?.label || e.window), e.purpose !== "all" && r("purpose", "用途", e.purpose);
	for (let e of [
		"current",
		"history",
		"traffic"
	]) t[e] !== "all" && r("state:" + e, {
		current: "当前状态",
		history: "历史状态",
		traffic: "采集状态"
	}[e], Y(t[e]).label);
	return n;
}
// src/features/proxy/ProxyFilters.vue?vue&type=script&setup=true&lang.ts
var Ne = { class: "pt-filter-fields" }, Pe = {
	key: 0,
	class: "pt-filter-field"
}, Fe = ["value"], Ie = {
	key: 1,
	class: "pt-filter-field"
}, Le = ["value", "placeholder"], Re = ["aria-label"], ze = [
	"data-proxy-filter-option",
	"aria-pressed",
	"onClick"
], Be = { class: "list-filter-actions" }, Ve = ["disabled"], He = /* @__PURE__ */ n({
	__name: "ProxyFilters",
	props: {
		column: {},
		triggerLabel: {},
		view: {},
		filters: {},
		state: {},
		summary: {},
		open: { type: Boolean }
	},
	emits: ["update:open", "change"],
	setup(e, { emit: t }) {
		let n = e, o = t, s = T("search"), c = S(() => [
			"search",
			"state",
			...n.view === "traffic" ? [] : ["purpose"],
			"window"
		]), d = S(() => n.column ?? (c.value.includes(s.value) ? s.value : "search")), m = S(() => d.value === "state" ? n.state : n.filters[d.value]), h = S(() => n.column ? m.value !== (d.value === "search" ? "" : "all") : c.value.some((e) => (e === "state" ? n.state : n.filters[e]) !== (e === "search" ? "" : "all")));
		function y(e) {
			o("change", d.value, e), d.value !== "search" && o("update:open", !1);
		}
		function b() {
			o("change", d.value, d.value === "search" ? "" : "all"), o("update:open", !1);
		}
		return (t, n) => (r(), g(P, {
			label: e.column ? k(Q)[e.column] : "代理记录",
			"trigger-label": e.triggerLabel || (e.column ? k(Q)[e.column] : "筛选"),
			active: h.value,
			summary: m.value,
			open: e.open,
			"onUpdate:open": n[4] ||= (e) => o("update:open", e)
		}, {
			default: i(() => [_("div", Ne, [
				e.column ? l("", !0) : (r(), A("label", Pe, [n[5] ||= j("筛选列", -1), E(_("select", {
					"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
					"aria-label": "选择代理记录筛选列"
				}, [(r(!0), A(p, null, a(c.value, (e) => (r(), A("option", {
					key: e,
					value: e
				}, v(k(Q)[e]), 9, Fe))), 128))], 512), [[u, s.value]])])),
				d.value === "search" ? (r(), A("label", Ie, [n[6] ||= j("搜索", -1), _("input", {
					value: m.value,
					type: "search",
					placeholder: e.view === "traffic" ? "来源、方法或关联 ID" : "账号、任务、租约或 IP",
					"aria-label": "搜索代理记录",
					autocomplete: "off",
					onInput: n[1] ||= (e) => y(e.target.value),
					onKeydown: n[2] ||= f(x((e) => o("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, Le)])) : (r(), A("div", {
					key: 2,
					class: "pt-filter-options",
					role: "group",
					"aria-label": k(Q)[d.value]
				}, [(r(!0), A(p, null, a(k(je)(d.value, e.view, e.summary, m.value), (e) => (r(), A("button", {
					key: e.value,
					type: "button",
					"data-proxy-filter-option": e.value,
					"aria-pressed": e.value === m.value,
					onClick: (t) => y(e.value)
				}, v(e.label), 9, ze))), 128))], 8, Re)),
				_("div", Be, [_("button", {
					type: "button",
					disabled: m.value === (d.value === "search" ? "" : "all"),
					onClick: b
				}, " 清除此列", 8, Ve), _("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[3] ||= (e) => o("update:open", !1)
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
}), Ue = ["aria-label", "aria-busy"], We = ["data-proxy-table"], Ge = { class: "ui-sr-only" }, Ke = { key: 1 }, qe = ["onClick"], Je = { key: 1 }, Ye = ["onClick"], Xe = { key: 1 }, Ze = /* @__PURE__ */ n({
	__name: "ProxyRecordsTable",
	props: {
		view: {},
		items: {},
		filters: {},
		state: {},
		summary: {},
		loading: { type: Boolean },
		error: {},
		visible: { type: Boolean },
		openFilter: {},
		scrollRevision: {},
		facetLabel: { type: Function }
	},
	emits: [
		"filter",
		"update:openFilter",
		"detail",
		"retry"
	],
	setup(e, { expose: n, emit: i }) {
		let o = e, u = i, d = {
			current: [
				145,
				144,
				108,
				156,
				126,
				220,
				88,
				188
			],
			history: [
				145,
				144,
				108,
				156,
				126,
				220,
				188,
				92
			],
			traffic: [
				132,
				92,
				108,
				170,
				188,
				220,
				188,
				92
			]
		}, f = {
			current: "proxyCurrent",
			history: "proxyHistory",
			traffic: "proxyTraffic"
		}[o.view], m = V({
			defaults: d[o.view],
			storageKey: "gpt_console_table_widths_" + f,
			totalStorageKey: "gpt_console_table_total_" + f,
			min: 28,
			max: 2e3
		}), h = T(), y = o.scrollRevision;
		c(() => [o.items, o.scrollRevision], async () => {
			o.scrollRevision !== y && (y = o.scrollRevision, await t(), h.value && (h.value.scrollTop = 0));
		});
		let x = S(() => o.view === "traffic" ? [
			{
				label: "来源",
				filter: "search"
			},
			{ label: "方法" },
			{
				label: "采集状态",
				filter: "state"
			},
			{ label: "上传 / 下载 / 总计" },
			{ label: "请求 / 失败 / 未完成 / 未知" },
			{ label: "任务" },
			{
				label: "采集时间",
				filter: "window"
			},
			{ label: "详情" }
		] : [
			{
				label: "租约",
				filter: "search"
			},
			{ label: "出口 IP" },
			{
				label: "状态",
				filter: "state"
			},
			{ label: "账号" },
			{
				label: "用途",
				filter: "purpose"
			},
			{ label: o.view === "history" ? "任务 / 运行 / 注册 job" : "任务 / 运行" },
			...o.view === "history" ? [{
				label: "租约时间",
				filter: "window"
			}, { label: "详情" }] : [{ label: "重试序号" }, {
				label: "时间",
				filter: "window"
			}]
		]), w = S(() => ({
			current: "当前租约",
			history: "线路历史",
			traffic: "请求流量"
		})[o.view]);
		function E(e) {
			let t = z(e.acquired_at), n = e[o.view === "history" ? "released_at" : "expires_at"];
			return {
				text: t,
				secondary: n ? `至 ${z(n)}` : "进行中",
				title: `${t} · ${n ? z(n) : "进行中"}`
			};
		}
		function D(e, t) {
			o.view !== "current" && u("detail", o.view, e, t.currentTarget);
		}
		return n({ resetColumns: m.resetColumns }), (t, n) => (r(), A("div", {
			ref_key: "scroll",
			ref: h,
			class: "ui-table-scroll pt-table-scroll",
			tabindex: "0",
			"aria-label": `${w.value}列表，可横向滚动`,
			"aria-busy": e.loading
		}, [_("table", {
			class: "ui-table ui-table--sticky-end pt-table pt-records-table",
			"data-proxy-table": e.view,
			style: C({ "--ui-table-width": `${k(m).total.value}px` })
		}, [
			_("caption", Ge, v(w.value), 1),
			_("colgroup", null, [(r(!0), A(p, null, a(k(m).widths.value, (e, t) => (r(), A("col", {
				key: t,
				style: C({ width: `${e}px` })
			}, null, 4))), 128))]),
			_("thead", null, [_("tr", null, [(r(!0), A(p, null, a(x.value, (t, i) => (r(), A("th", {
				key: t.label,
				scope: "col"
			}, [t.filter ? (r(), g(He, {
				key: 0,
				column: t.filter,
				"trigger-label": t.label,
				view: e.view,
				filters: e.filters,
				state: e.state,
				summary: e.summary,
				open: e.visible && e.openFilter === `${e.view}:${t.filter}`,
				onChange: n[0] ||= (e, t) => u("filter", e, t),
				"onUpdate:open": (n) => u("update:openFilter", n ? `${e.view}:${t.filter}` : null)
			}, null, 8, [
				"column",
				"trigger-label",
				"view",
				"filters",
				"state",
				"summary",
				"open",
				"onUpdate:open"
			])) : (r(), A("span", Ke, v(t.label), 1)), i < x.value.length - 1 ? (r(), g(ne, {
				key: 2,
				label: t.label,
				onStart: (e) => k(m).resize(i, e),
				onNudge: (e) => k(m).resizeWithKeyboard(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : l("", !0)]))), 128))])]),
			_("tbody", null, [(r(!0), A(p, null, a(e.items, (t, n) => (r(), A("tr", { key: `${e.view}:${t.id ?? n}` }, [e.view === "traffic" ? (r(), A(p, { key: 0 }, [
				_("td", null, [s(N, { text: k(W)(t.source) }, null, 8, ["text"])]),
				_("td", null, [s(N, { text: k(W)(t.method) }, null, 8, ["text"])]),
				_("td", null, [s(R, {
					label: k(ce)(t).text === "未采集" ? "未采集" : "可观测",
					title: k(W)(t.availability),
					tone: k(ce)(t).text === "未采集" ? "neutral" : "success"
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				_("td", null, [s(N, b({ ref_for: !0 }, k(ce)(t)), null, 16)]),
				_("td", null, [s(N, {
					text: [
						t.request_count,
						t.failed_count,
						t.unfinished_count,
						t.unknown_count
					].map((e) => k(q)(e) ?? "—").join(" / "),
					title: "请求 / 失败 / 未完成 / 未知"
				}, null, 8, ["text"])]),
				_("td", null, [s(N, b({ ref_for: !0 }, k(se)(t, e.facetLabel)), null, 16)]),
				_("td", null, [s(N, b({ ref_for: !0 }, k(B)(t.started_at), { title: k(z)(t.started_at) }), null, 16, ["title"])]),
				_("td", null, [t.id == null ? (r(), A("span", Je, "—")) : (r(), A("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					"data-proxy-detail": "traffic",
					"aria-label": "查看请求流量详情",
					onClick: (e) => D(t, e)
				}, " 详情", 8, qe))])
			], 64)) : (r(), A(p, { key: 1 }, [
				_("td", null, [s(N, {
					text: k(W)(t.lease_id, "未提供租约 ID"),
					secondary: k(W)(t.provider)
				}, null, 8, ["text", "secondary"])]),
				_("td", null, [s(N, { text: k(W)(t.exit_ip) }, null, 8, ["text"])]),
				_("td", null, [s(R, {
					label: k(Y)(t.state).label,
					title: k(Y)(t.state).title,
					tone: k(Y)(t.state).tone
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				_("td", null, [s(N, { text: k(W)(t.account_id) }, null, 8, ["text"])]),
				_("td", null, [s(N, { text: k(W)(t.purpose) }, null, 8, ["text"])]),
				_("td", null, [s(N, { text: k(oe)(t, e.view === "history") }, null, 8, ["text"])]),
				e.view === "current" ? (r(), A(p, { key: 0 }, [_("td", null, [s(N, { text: k(W)(t.route_attempt_no) }, null, 8, ["text"])]), _("td", null, [s(N, b({ ref_for: !0 }, E(t)), null, 16)])], 64)) : (r(), A(p, { key: 1 }, [_("td", null, [s(N, b({ ref_for: !0 }, E(t)), null, 16)]), _("td", null, [t.id == null ? (r(), A("span", Xe, "—")) : (r(), A("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					"data-proxy-detail": "history",
					"aria-label": "查看线路历史详情",
					onClick: (e) => D(t, e)
				}, " 详情", 8, Ye))])], 64))
			], 64))]))), 128)), e.items.length ? l("", !0) : (r(), g(L, {
				key: 0,
				colspan: 8,
				loading: e.loading,
				error: e.error,
				"loading-title": `正在加载${w.value}`,
				"loading-text": "正在同步代理与流量 API",
				"error-title": "代理与流量数据暂不可用",
				title: `暂无${w.value}`,
				text: "当前没有可显示的持久化记录。",
				"retry-label": "重新加载",
				onRetry: n[1] ||= (e) => u("retry")
			}, null, 8, [
				"loading",
				"error",
				"loading-title",
				"title"
			]))])
		], 12, We)], 8, Ue));
	}
}), Qe = { class: "pt-detail-head" }, $e = { id: "proxyTrafficDetailTitle" }, et = { class: "pt-detail-fields" }, tt = /* @__PURE__ */ n({
	__name: "ProxyDetail",
	props: {
		snapshot: {},
		facetLabel: { type: Function }
	},
	emits: ["close"],
	setup(e, { emit: n }) {
		let i = e, o = n, s = T(), l = T(), u = S(() => i.snapshot ? ue(i.snapshot.view, i.snapshot.row, i.facetLabel) : []), d = null, f = !1;
		function m() {
			d !== null && (document.body.style.overflow = d, d = null);
		}
		return c(() => i.snapshot, async (e) => {
			await t(), f || (e ? s.value?.open || (d = document.body.style.overflow, document.body.style.overflow = "hidden", s.value?.showModal(), s.value?.scrollTo?.({ top: 0 }), l.value?.focus({ preventScroll: !0 })) : (s.value?.close(), m()));
		}, { immediate: !0 }), y(() => {
			f = !0, s.value?.close(), m();
		}), (t, n) => (r(), A("dialog", {
			ref_key: "dialog",
			ref: s,
			class: "pt-detail-dialog",
			"aria-labelledby": "proxyTrafficDetailTitle",
			onCancel: n[1] ||= x((e) => o("close"), ["prevent"]),
			onClick: n[2] ||= x((e) => o("close"), ["self"]),
			onClose: n[3] ||= (t) => e.snapshot && o("close")
		}, [_("div", Qe, [_("h3", $e, v(e.snapshot?.view === "history" ? "线路历史详情" : "请求流量详情"), 1), _("button", {
			ref_key: "closeButton",
			ref: l,
			type: "button",
			class: "pt-button",
			"data-proxy-close-detail": "",
			"aria-label": "关闭详情",
			onClick: n[0] ||= (e) => o("close")
		}, " 关闭 ", 512)]), _("dl", et, [(r(!0), A(p, null, a(u.value, (e, t) => (r(), A("div", { key: `${t}:${e.label}` }, [_("dt", null, v(e.label), 1), _("dd", null, v(e.value), 1)]))), 128))])], 544));
	}
}), nt = {
	current: "/api/proxy-traffic/current",
	history: "/api/proxy-traffic/history",
	traffic: "/api/proxy-traffic/traffic"
};
function rt(e, t) {
	let n = t;
	if (!n || typeof n != "object" || n.ok !== !0) throw Error("代理列表接口响应无效");
	if (n.view != null && n.view !== e) throw Error("代理列表接口视图不匹配");
	if (!Array.isArray(n.items)) throw Error("代理列表接口缺少 items");
	let r = Number(n.count), i = Number(n.total), a = Number(n.limit), o = Number(n.offset);
	if (!Number.isInteger(r) || r < 0 || r !== n.items.length || !Number.isInteger(i) || i < r || !Number.isInteger(a) || a < 1 || !Number.isInteger(o) || o < 0) throw Error("代理列表分页字段无效");
	return {
		items: n.items,
		count: r,
		total: i,
		limit: a,
		offset: o,
		has_more: typeof n.has_more == "boolean" ? n.has_more : o + r < i,
		aggregate: n.aggregate
	};
}
function it(e) {
	return e.offset >= e.total;
}
function at() {
	return {
		async page(e, t, n) {
			let r = new URLSearchParams({
				limit: String(t.size),
				offset: String((t.page - 1) * t.size),
				window: t.window,
				purpose: e === "traffic" ? "all" : t.purpose,
				state: t.state,
				search: t.search.trim()
			});
			return rt(e, await U(nt[e] + "?" + r, { signal: n }, re));
		},
		async summary(e) {
			let t = await U("/api/proxy-traffic/summary", { signal: e });
			if (t?.ok !== !0 || !Number.isFinite(Number(t.total_bytes)) || !Number.isFinite(Number(t.today_bytes))) throw Error("流量统计接口响应无效");
			return t;
		},
		async pool(e) {
			try {
				let t = await U("/api/proxy-pool", { signal: e });
				return t?.ok === !0 && t.policy && t.counts && typeof t.counts == "object" ? {
					...t,
					items: Array.isArray(t.items) ? t.items : [],
					country_pools: Array.isArray(t.country_pools) ? t.country_pools : []
				} : null;
			} catch (e) {
				if (H(e)) throw e;
				return null;
			}
		}
	};
}
// src/features/proxy/useProxyRecordPages.ts
var $ = [
	"current",
	"history",
	"traffic"
], ot = () => ({
	page: 1,
	size: 20,
	total: 0,
	state: "all",
	items: [],
	aggregate: void 0
});
function st(e) {
	let t = m({
		current: ot(),
		history: ot(),
		traffic: ot()
	}), n = m({
		current: 0,
		history: 0,
		traffic: 0
	}), r = /* @__PURE__ */ new Set();
	function i(n) {
		let r = t[n];
		return {
			page: r.page,
			size: r.size,
			window: e.window,
			purpose: n === "traffic" ? "all" : e.purpose,
			state: r.state,
			search: e.search
		};
	}
	function a(e, n) {
		let r = t[e];
		return te(Math.floor(n), r.total, r.size);
	}
	function o(e, n) {
		t[e].page = n, r.add(e);
	}
	function s(e, n) {
		t[e].state = n, o(e, 1);
	}
	function c(e, n) {
		t[e].size = n, o(e, 1);
	}
	function l(e = !1) {
		$.forEach((n) => {
			e && (t[n].state = "all"), o(n, 1);
		});
	}
	function u(e, i) {
		Object.assign(t[e], {
			items: i.result.items,
			total: i.result.total,
			page: i.page,
			aggregate: i.result.aggregate
		}), r.delete(e) && n[e]++;
	}
	return {
		pages: t,
		scrollRevision: n,
		pendingScroll: r,
		query: i,
		resolvePage: a,
		setPage: o,
		setState: s,
		setSize: c,
		reset: l,
		apply: u
	};
}
// src/features/proxy/useProxyTraffic.ts
function ct(n = {}) {
	let r = n.api ?? at(), i = T(!1), a = T(n.view ?? "pool"), o = T("current"), s = m({
		window: "all",
		purpose: "all",
		search: ""
	}), c = st(s), { pages: l, scrollRevision: u, pendingScroll: f } = c, p = d(null), h = d(null), g = d(null), _ = T(!1), v = T(""), y = T(null), b = T(!document.hidden), x = S(() => i.value && b.value), C = 0, w = 0, E = !1, D = null, O, k, A = null, j = !1, M = () => !E && i.value && !document.hidden;
	function N() {
		C++, w++, D?.abort(), D = null, clearTimeout(O), clearTimeout(k), O = k = void 0, A = null, _.value = !1;
	}
	function P() {
		clearTimeout(k), M() && (k = setTimeout(() => {
			k = void 0, R(null, !0);
		}, 3e4));
	}
	function F(e = null, n = 0, r = !1) {
		e || (j = !0), N();
		let i = w;
		if (!M()) return;
		let a = () => {
			O = void 0, i === w && M() && R(e, r);
		};
		n ? O = setTimeout(a, n) : t(a);
	}
	async function I(e, t, n) {
		let i = await r.page(e, t, n), a = t.page;
		if (n.aborted) throw new DOMException("Aborted", "AbortError");
		return i.total === 0 ? {
			result: i,
			page: 1
		} : (it(i) && (a = Math.max(1, Math.ceil(i.total / t.size)), i = await r.page(e, {
			...t,
			page: a
		}, n), i.total === 0 && (a = 1)), {
			result: i,
			page: a
		});
	}
	let L = T(!1);
	async function R(e = null, t = !1) {
		if (!M()) return;
		let i = !e || !p.value || j, a = i || h.value === null, o = i ? $ : $.filter((t) => t === e || f.has(t)), s = Object.fromEntries(o.map((e) => [e, c.query(e)])), u = JSON.stringify([i, s]), d = t && L.value;
		if (A?.key === u) return d || (_.value = !0), A.promise;
		N(), i && (j = !0);
		let m = C, g = new AbortController();
		D = g, d || (_.value = !0);
		let y = (async () => {
			try {
				let e = a ? r.pool(g.signal).catch((e) => {
					if (H(e)) throw e;
					return null;
				}) : null, [t, l, u] = await Promise.all([
					Promise.all(o.map(async (e) => ({
						name: e,
						...await I(e, s[e], g.signal)
					}))),
					i ? r.summary(g.signal) : null,
					e
				]);
				if (m !== C || !M()) return;
				t.forEach((e) => c.apply(e.name, e)), i && (l && (p.value = l), j = !1), a && (h.value = u), v.value = "", L.value = !0, n.onReady?.();
			} catch (e) {
				if (m !== C || !M() || H(e)) return;
				d || (o.forEach((e) => {
					l[e].items = [], l[e].total = 0;
				}), i && (p.value = null, h.value = null), L.value = !1), v.value = e instanceof Error ? e.message : String(e);
			} finally {
				m === C && (_.value = !1, D = null, A = null, P());
			}
		})();
		return A = {
			key: u,
			promise: y
		}, y;
	}
	function z(e = {}) {
		let n = g.value?.opener;
		g.value = null, e.restoreFocus !== !1 && n?.isConnected && t(() => n.focus({ preventScroll: !0 }));
	}
	function B(e) {
		E || i.value === e || (i.value = e, e ? F(null, 0, !0) : (N(), y.value = null, z({ restoreFocus: !1 })));
	}
	function ee(e) {
		!E && ["pool", "records"].includes(e) && a.value !== e && (a.value = e, y.value = null, z({ restoreFocus: !1 }));
	}
	function te(e) {
		!E && $.includes(e) && o.value !== e && (o.value = e, y.value = null, z({ restoreFocus: !1 }));
	}
	function V(e) {
		let t = Object.keys(e).filter((t) => e[t] !== void 0 && e[t] !== s[t]);
		t.length && !E && (t.forEach((t) => {
			s[t] = e[t];
		}), L.value = !1, c.reset(), F(null, t.every((e) => e === "search") ? 260 : 0));
	}
	function ne(e, t) {
		E || l[e].state === t || (L.value = !1, c.setState(e, t), F(e));
	}
	function U(e, t) {
		if (E || !Number.isFinite(t)) return;
		let n = c.resolvePage(e, t);
		n !== l[e].page && (L.value = !1, c.setPage(e, n), F(e));
	}
	function re(e, t) {
		!E && [
			20,
			50,
			100
		].includes(t) && l[e].size !== t && (L.value = !1, c.setSize(e, t), F(e));
	}
	function W() {
		L.value = !1, Object.assign(s, {
			window: "all",
			purpose: "all",
			search: ""
		}), c.reset(!0), F();
	}
	function G(e) {
		e.startsWith("state:") ? ne(e.slice(6), "all") : e === "search" ? V({ search: "" }) : (e === "window" || e === "purpose") && V({ [e]: "all" });
	}
	function K(e, t, n = null) {
		!E && M() && (g.value = {
			view: e,
			row: JSON.parse(JSON.stringify(t)),
			opener: n
		});
	}
	function q() {
		b.value = !document.hidden, document.hidden ? (N(), y.value = null, z({ restoreFocus: !1 })) : i.value && F(null, 0, !0);
	}
	document.addEventListener("visibilitychange", q);
	function J() {
		E || (E = !0, N(), z({ restoreFocus: !1 }), document.removeEventListener("visibilitychange", q));
	}
	return e(J), n.visible && B(!0), {
		visible: i,
		active: x,
		documentVisible: b,
		view: a,
		recordView: o,
		filters: s,
		pages: l,
		summary: p,
		pool: h,
		detail: g,
		loading: _,
		error: v,
		openFilter: y,
		scrollRevision: u,
		load: R,
		setVisible: B,
		setView: ee,
		setRecordView: te,
		updateFilters: V,
		setState: ne,
		setPage: U,
		setSize: re,
		resetFilters: W,
		removeFilter: G,
		openDetail: K,
		closeDetail: z,
		dispose: J
	};
}
// src/features/proxy/ProxyTrafficPage.vue?vue&type=script&setup=true&lang.ts
var lt = {
	class: "pt-root",
	"data-proxy-vue": ""
}, ut = {
	class: "pt-workspace",
	"data-proxy-module-panel": "records"
}, dt = {
	class: "pt-summary",
	"aria-label": "租约与流量摘要"
}, ft = { "data-proxy-summary": "totalBytes" }, pt = { "data-proxy-summary": "todayBytes" }, mt = { "data-proxy-summary": "todayRequestCount" }, ht = { "data-proxy-summary": "todayRouteCount" }, gt = { class: "ui-list pt-records-sheet" }, _t = { class: "ui-list-toolbar pt-toolbar" }, vt = [
	"data-proxy-view",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], yt = { class: "ui-list-toolbar__main pt-toolbar-main" }, bt = {
	class: "ui-list-count pt-count",
	role: "status"
}, xt = { class: "ui-list-toolbar__actions pt-toolbar-actions" }, St = { class: "pt-mobile-filter" }, Ct = ["disabled"], wt = [
	"id",
	"aria-label",
	"aria-hidden",
	"data-proxy-panel"
], Tt = /* @__PURE__ */ n({
	__name: "ProxyTrafficPage",
	props: { deps: {} },
	setup(e, { expose: t }) {
		let n = e, i = ct(n.deps), { view: o, recordView: c, filters: u, pages: d, summary: f, pool: m, detail: g, loading: y, error: b, active: x, openFilter: C } = i, w = T({}), O = [
			"current",
			"history",
			"traffic"
		], M = {
			current: "当前租约",
			history: "线路历史",
			traffic: "请求流量"
		}, N = S(() => Me(u, {
			current: d.current.state,
			history: d.history.state,
			traffic: d.traffic.state
		})), P = S(() => d[c.value]);
		function L(e, t, n) {
			t === "state" ? i.setState(e, n) : i.updateFilters({ [t]: n });
		}
		function R() {
			w.value[c.value]?.resetColumns(), n.deps.notify?.("已恢复默认列宽");
		}
		function z(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			e.preventDefault();
			let t = O.indexOf(c.value), n = e.key === "Home" ? 0 : e.key === "End" ? O.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + O.length) % O.length;
			i.setRecordView(O[n]), e.currentTarget.querySelector(`[data-proxy-view="${O[n]}"]`)?.focus({ preventScroll: !0 });
		}
		return t({
			load: i.load,
			setVisible: i.setVisible,
			setView: i.setView,
			closeDetail: i.closeDetail
		}), (t, n) => (r(), A("div", lt, [
			E(s(Oe, {
				pool: k(m),
				loading: k(y),
				onRefresh: n[0] ||= (e) => k(i).load()
			}, null, 8, ["pool", "loading"]), [[D, k(o) === "pool"]]),
			E(_("div", ut, [_("div", dt, [
				_("div", null, [n[8] ||= _("span", null, "累计可观测流量", -1), _("strong", ft, v(k(f) ? k(J)(k(f).total_bytes) : "—"), 1)]),
				_("div", null, [n[9] ||= _("span", null, "今日可观测流量", -1), _("strong", pt, v(k(f) ? k(J)(k(f).today_bytes) : "—"), 1)]),
				_("div", null, [n[10] ||= _("span", null, "今日请求记录", -1), _("strong", mt, v(k(f) ? k(f).today_request_count ?? k(f).today_browser_count ?? "—" : "—"), 1)]),
				_("div", null, [n[11] ||= _("span", null, "今日新建线路", -1), _("strong", ht, v(k(f)?.today_route_count ?? "—"), 1)])
			]), _("div", gt, [_("div", _t, [
				_("div", {
					class: "pt-view-tabs",
					role: "tablist",
					"aria-label": "代理与流量视图",
					onKeydown: z
				}, [(r(), A(p, null, a(O, (e) => _("button", {
					key: e,
					type: "button",
					role: "tab",
					"data-proxy-view": e,
					"aria-selected": k(c) === e,
					"aria-controls": `proxy-panel-${e}`,
					tabindex: k(c) === e ? 0 : -1,
					class: h({ "is-active": k(c) === e }),
					onClick: (t) => k(i).setRecordView(e)
				}, [j(v(M[e]) + " ", 1), _("span", null, v(k(b) ? "—" : k(d)[e].total), 1)], 10, vt)), 64))], 32),
				_("div", yt, [_("span", bt, v(k(b) ? "数据暂不可用" : `${P.value.total.toLocaleString()} 条记录`), 1), s(F, {
					items: N.value,
					onRemove: k(i).removeFilter
				}, null, 8, ["items", "onRemove"])]),
				_("div", xt, [
					_("span", St, [s(He, {
						view: k(c),
						filters: k(u),
						state: P.value.state,
						summary: k(f),
						open: k(x) && k(C) === "all",
						onChange: n[1] ||= (e, t) => L(k(c), e, t),
						"onUpdate:open": n[2] ||= (e) => C.value = e ? "all" : null
					}, null, 8, [
						"view",
						"filters",
						"state",
						"summary",
						"open"
					])]),
					N.value.length ? (r(), A("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: n[3] ||= (...e) => k(i).resetFilters && k(i).resetFilters(...e)
					}, "清除筛选")) : l("", !0),
					_("button", {
						type: "button",
						class: "ui-link",
						"aria-label": "恢复当前列表列宽",
						onClick: R
					}, "恢复列宽"),
					_("button", {
						type: "button",
						class: "ui-button pt-refresh-btn ui-refresh-button",
						disabled: k(y),
						onClick: n[4] ||= (e) => k(i).load()
					}, v(k(y) ? "刷新中…" : "刷新"), 9, Ct)
				])
			]), (r(), A(p, null, a(O, (t) => E(_("section", {
				id: `proxy-panel-${t}`,
				key: t,
				role: "tabpanel",
				"aria-label": M[t],
				"aria-hidden": k(c) !== t,
				"data-proxy-panel": t,
				class: "pt-panel"
			}, [s(Ze, {
				ref_for: !0,
				ref: (e) => {
					e && (w.value[t] = e);
				},
				view: t,
				items: k(d)[t].items,
				filters: k(u),
				state: k(d)[t].state,
				summary: k(f),
				loading: k(y),
				error: k(b),
				visible: k(x) && k(o) === "records" && k(c) === t,
				"open-filter": k(C),
				"scroll-revision": k(i).scrollRevision[t],
				"facet-label": e.deps.facetLabel,
				onFilter: (e, n) => L(t, e, n),
				"onUpdate:openFilter": n[5] ||= (e) => C.value = e,
				onDetail: k(i).openDetail,
				onRetry: n[6] ||= (e) => k(i).load()
			}, null, 8, [
				"view",
				"items",
				"filters",
				"state",
				"summary",
				"loading",
				"error",
				"visible",
				"open-filter",
				"scroll-revision",
				"facet-label",
				"onFilter",
				"onDetail"
			]), s(I, {
				page: k(d)[t].page,
				size: k(d)[t].size,
				total: k(d)[t].total,
				busy: k(y),
				"page-sizes": [
					20,
					50,
					100
				],
				label: `${M[t]}分页`,
				"onUpdate:page": (e) => k(i).setPage(t, e),
				"onUpdate:size": (e) => k(i).setSize(t, e)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"label",
				"onUpdate:page",
				"onUpdate:size"
			])], 8, wt), [[D, k(c) === t]])), 64))])], 512), [[D, k(o) === "records"]]),
			s(tt, {
				snapshot: k(g),
				"facet-label": e.deps.facetLabel,
				onClose: n[7] ||= (e) => k(i).closeDetail()
			}, null, 8, ["snapshot", "facet-label"])
		]));
	}
});
// src/proxy.ts
function Et(e, t = {}) {
	let n = w(Tt, { deps: t }), r = n.mount(e);
	return {
		load: r.load,
		setVisible: r.setVisible,
		setView: r.setView,
		closeDetail: r.closeDetail,
		destroy: () => n.unmount()
	};
}
export { Et as mountProxyTraffic };
