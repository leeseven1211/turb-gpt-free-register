import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, Q as s, S as c, Z as l, _ as u, a as d, c as f, d as p, dt as m, et as h, ft as g, g as _, h as v, j as y, k as b, l as x, lt as S, m as C, n as w, nt as T, s as E, st as D, t as O, v as k, x as A, y as j } from "./_plugin-vue_export-helper-CXUAgC44.js";
import { n as M, r as N, t as P } from "./ListFilterSummary-B426B2H-.js";
import { t as F } from "./ListPagination-B7lawqfH.js";
import { t as I } from "./TableState-BUxNA1sS.js";
import { t as L } from "./ListResult-CVo7dUoj.js";
import { n as R, t as z } from "./time-DOD6oyhP.js";
import { n as B, t as V } from "./ColumnResizer-BunlyHKJ.js";
import { n as H, r as U } from "./client-B5R_MNgP.js";
import { r as ee } from "./taskIds-BlchWwUp.js";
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
var Y = {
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
function X(e) {
	let t = W(e, "");
	return {
		label: Y[t] || "未知状态",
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
var te = {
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
function Z(e) {
	let t = W(e, ""), n = te[t];
	return n ? {
		...n,
		evidence: `${n.evidence}（${t}）`
	} : {
		label: t ? "库存异常" : "—",
		evidence: t
	};
}
function ne(e, t) {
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
function re(e, t = !1) {
	return [
		["任务", e.operation_task_id],
		["运行", e.operation_run_id],
		...t ? [["注册 job", e.registration_job_id]] : []
	].filter(([, e]) => e != null && e !== "").map(([e, t]) => `${e} #${W(t)}`).join(" · ") || "—";
}
function ie(e, t) {
	return {
		text: ne(e, t),
		secondary: re(e, e.operation_task_id == null || e.operation_task_id === ""),
		title: [ne(e, t), re(e, !0)].join(" · ")
	};
}
function ae(e) {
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
function oe(e) {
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
function se(e, t, n) {
	let r = [], i = (e, t) => {
		t != null && t !== "" && r.push({
			label: e,
			value: W(t)
		});
	}, a = (e) => e ? R(e) : null;
	if (e === "history") return [
		["租约 ID", t.lease_id],
		["线路来源", t.provider],
		["出口 IP", t.exit_ip],
		["状态", Y[W(t.state)] || t.state],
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
		["状态族", oe(t.status_families)],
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
		["任务类型", ne(t, n)],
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
// src/features/proxy/ProxyPool.vue?vue&type=script&setup=true&lang.ts
var ce = {
	class: "pt-workspace",
	"data-proxy-module-panel": "pool"
}, le = {
	class: "pt-summary",
	"aria-label": "代理池库存摘要"
}, ue = { "data-proxy-summary": "poolCapacity" }, de = ["data-proxy-summary"], fe = {
	class: "ui-list pt-panel",
	"aria-label": "独立代理池库存"
}, pe = { class: "ui-list-toolbar pt-pool-header" }, me = { class: "ui-list-toolbar__main" }, he = {
	key: 0,
	role: "status"
}, ge = {
	key: 1,
	role: "status"
}, _e = { class: "ui-list-toolbar__actions" }, ve = ["disabled"], ye = {
	key: 0,
	class: "pt-country-summary",
	"aria-label": "分国家代理池统计"
}, be = { class: "pt-country-cards" }, xe = { class: "pt-country-metrics" }, Se = { key: 1 }, Ce = {
	class: "ui-table pt-table pt-pool-table",
	"data-proxy-table": "pool"
}, we = /*#__PURE__*/ O(/* @__PURE__ */ t({
	__name: "ProxyPool",
	props: {
		pool: {},
		loading: { type: Boolean }
	},
	emits: ["refresh"],
	setup(e, { emit: t }) {
		let a = e, s = t, l = C(() => a.pool?.counts ?? {}), d = C(() => a.pool?.country_pools ?? []), f = C(() => a.pool?.items ?? []), m = h(1), y = h(20), b = h(null), x = C(() => Math.max(1, Math.ceil(f.value.length / y.value))), w = C(() => (m.value - 1) * y.value), T = C(() => f.value.slice(w.value, w.value + y.value));
		i(x, (e) => {
			m.value > e && (m.value = e);
		}), i([m, y], () => {
			b.value && (b.value.scrollTop = 0);
		});
		let E = C(() => `${[
			"fetching",
			"checking",
			"ready",
			"leased",
			"shared",
			"rotation_wait"
		].reduce((e, t) => e + (q(l.value[t]) ?? 0), 0)} / ${a.pool?.policy.max_size || "—"}`), O = [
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
		], N = [
			["ready", "可领取"],
			["fetching", "补货中"],
			["checking", "复检中"],
			["leased", "独占使用"],
			["shared", "共享使用"],
			["rotation_wait", "等待轮换"],
			["quarantine", "故障隔离"]
		], P = (e) => q(e) ?? "—";
		return (t, i) => (n(), k("div", ce, [v("div", le, [v("div", null, [i[3] ||= v("span", null, "代理池容量", -1), v("strong", ue, g(e.pool ? E.value : "—"), 1)]), (n(), k(p, null, o(O, ([t, n, r]) => v("div", { key: t }, [v("span", null, g(r), 1), v("strong", { "data-proxy-summary": t }, g(e.pool ? l.value[n] || 0 : "—"), 9, de)])), 64))]), v("section", fe, [
			v("header", pe, [v("div", me, [i[4] ||= v("h3", null, "代理池库存", -1), e.pool ? (n(), k("span", he, [
				A("快照包含最近 " + g(f.value.length) + " 条库存 · 最小可用 " + g(e.pool.policy.min_ready || 0) + " · 本进程等待 " + g(e.pool.waiting_local || 0) + " / 维护线程 " + g(e.pool.workers_local || 0), 1),
				d.value.length ? (n(), k(p, { key: 0 }, [A(" · 分国家 " + g(d.value.length) + " 组", 1)], 64)) : u("", !0),
				e.pool.capacity_warning ? (n(), k(p, { key: 1 }, [A(" · " + g(e.pool.capacity_warning), 1)], 64)) : u("", !0)
			])) : (n(), k("span", ge, g(e.loading ? "正在加载代理池库存" : "代理池快照暂不可用"), 1))]), v("div", _e, [v("button", {
				type: "button",
				class: "ui-button ui-refresh-button",
				disabled: e.loading,
				onClick: i[0] ||= (e) => s("refresh")
			}, g(e.loading ? "刷新中…" : "刷新"), 9, ve)])]),
			d.value.length ? (n(), k("div", ye, [i[5] ||= v("strong", null, "分国家库存", -1), v("div", be, [(n(!0), k(p, null, o(d.value, (e, t) => (n(), k("div", {
				key: String(e.provider) + ":" + String(e.region) + ":" + t,
				class: "pt-country-card"
			}, [
				c(M, {
					text: D(W)(e.region || e.country, "未标注"),
					secondary: D(W)(e.provider, "未标注")
				}, null, 8, ["text", "secondary"]),
				v("div", xe, [(n(), k(p, null, o(N, ([t, n]) => v("span", {
					key: t,
					class: S(["pt-country-metric", {
						"is-nonzero": Number(D(G)(e.counts)[t]) > 0,
						"is-warn": t === "quarantine" && Number(D(G)(e.counts)[t]) > 0
					}])
				}, g(n) + " " + g(P(D(G)(e.counts)[t])), 3)), 64))]),
				v("small", null, "等待 " + g(P(e.waiting_local)) + " · 目标 " + g(P(e.target_ready)), 1),
				e.last_supply_error ? (n(), _(L, {
					key: 0,
					label: D(Z)(e.last_supply_error).label,
					title: D(Z)(e.last_supply_error).evidence,
					tone: "warning"
				}, {
					details: r(() => [A(g(D(Z)(e.last_supply_error).evidence), 1)]),
					_: 2
				}, 1032, ["label", "title"])) : u("", !0),
				e.last_supply_error && Number(e.retry_after_seconds) ? (n(), k("small", Se, g(e.retry_after_seconds) + " 秒后补货", 1)) : u("", !0)
			]))), 128))])])) : u("", !0),
			v("div", {
				ref_key: "tableScroll",
				ref: b,
				class: "ui-table-scroll pt-table-scroll",
				tabindex: "0",
				"aria-label": "代理池库存，可横向滚动"
			}, [v("table", Ce, [v("thead", null, [v("tr", null, [(n(), k(p, null, o([
				"资源",
				"状态",
				"来源 / 国家",
				"脱敏端点",
				"脱敏出口",
				"校验 / 到期",
				"最近错误"
			], (e) => v("th", {
				key: e,
				scope: "col"
			}, g(e), 1)), 64))])]), v("tbody", null, [(n(!0), k(p, null, o(T.value, (e, t) => (n(), k("tr", { key: String(e.resource_id || w.value + t) }, [
				v("td", null, [c(M, { text: D(W)(e.resource_id) }, null, 8, ["text"])]),
				v("td", null, [c(L, {
					label: D(X)(e.state).label,
					title: D(X)(e.state).title,
					tone: D(X)(e.state).tone
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				v("td", null, [c(M, {
					text: D(W)(e.provider),
					secondary: D(W)(e.region)
				}, null, 8, ["text", "secondary"])]),
				v("td", null, [c(M, { text: D(W)(e.endpoint) }, null, 8, ["text"])]),
				v("td", null, [c(M, { text: D(W)(e.exit_ip) }, null, 8, ["text"])]),
				v("td", null, [c(M, {
					text: `校验 ${D(R)(e.checked_at)}`,
					secondary: `到期 ${D(R)(e.expires_at)}`
				}, null, 8, ["text", "secondary"])]),
				v("td", null, [c(L, {
					label: D(Z)(e.last_error_code).label,
					title: D(Z)(e.last_error_code).evidence,
					tone: e.last_error_code ? "warning" : "neutral"
				}, j({ _: 2 }, [e.last_error_code ? {
					name: "details",
					fn: r(() => [A(g(D(Z)(e.last_error_code).evidence), 1)]),
					key: "0"
				} : void 0]), 1032, [
					"label",
					"title",
					"tone"
				])])
			]))), 128)), f.value.length ? u("", !0) : (n(), _(I, {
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
			e.pool ? (n(), _(F, {
				key: 1,
				page: m.value,
				"onUpdate:page": i[1] ||= (e) => m.value = e,
				size: y.value,
				"onUpdate:size": i[2] ||= (e) => y.value = e,
				total: f.value.length,
				class: "pt-pool-pagination",
				label: "代理池库存分页"
			}, null, 8, [
				"page",
				"size",
				"total"
			])) : u("", !0)
		])]));
	}
}), [["__scopeId", "data-v-0741bbd6"]]), Q = {
	search: "搜索",
	state: "状态",
	purpose: "用途",
	window: "时间"
}, Te = [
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
], Ee = [
	"pending",
	"leased",
	"shared_pending",
	"shared_leased",
	"pool_leased"
];
function De(e, t, n, r) {
	if (e === "window") return Te;
	let i = e === "purpose" ? n?.purposes ?? [] : t === "traffic" ? ["available"] : (n?.lease_states ?? []).filter((e) => t === "current" ? Ee.includes(e) : !Ee.includes(e)), a = [...new Set(i.filter((e) => typeof e == "string" && e !== "all"))];
	return r && r !== "all" && !a.includes(r) && a.push(r), [{
		value: "all",
		label: e === "state" ? "全部状态" : "全部用途"
	}, ...a.map((t) => ({
		value: t,
		label: e === "state" ? X(t).label : t
	}))];
}
function Oe(e, t) {
	let n = [], r = (e, t, r) => n.push({
		key: e,
		label: `${t}：${r}`,
		title: `${t}：${r}`,
		removeLabel: `清除${t}筛选`
	});
	e.search && r("search", "搜索", e.search), e.window !== "all" && r("window", "时间", Te.find((t) => t.value === e.window)?.label || e.window), e.purpose !== "all" && r("purpose", "用途", e.purpose);
	for (let e of [
		"current",
		"history",
		"traffic"
	]) t[e] !== "all" && r("state:" + e, {
		current: "当前状态",
		history: "历史状态",
		traffic: "采集状态"
	}[e], X(t[e]).label);
	return n;
}
// src/features/proxy/ProxyFilters.vue?vue&type=script&setup=true&lang.ts
var ke = { class: "pt-filter-fields" }, Ae = {
	key: 0,
	class: "pt-filter-field"
}, je = ["value"], Me = {
	key: 1,
	class: "pt-filter-field"
}, Ne = ["value", "placeholder"], Pe = ["aria-label"], Fe = [
	"data-proxy-filter-option",
	"aria-pressed",
	"onClick"
], Ie = { class: "list-filter-actions" }, Le = ["disabled"], Re = /* @__PURE__ */ t({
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
		let i = e, s = t, c = h("search"), l = C(() => [
			"search",
			"state",
			...i.view === "traffic" ? [] : ["purpose"],
			"window"
		]), m = C(() => i.column ?? (l.value.includes(c.value) ? c.value : "search")), y = C(() => m.value === "state" ? i.state : i.filters[m.value]), b = C(() => i.column ? y.value !== (m.value === "search" ? "" : "all") : l.value.some((e) => (e === "state" ? i.state : i.filters[e]) !== (e === "search" ? "" : "all")));
		function S(e) {
			s("change", m.value, e), m.value !== "search" && s("update:open", !1);
		}
		function w() {
			s("change", m.value, m.value === "search" ? "" : "all"), s("update:open", !1);
		}
		return (t, i) => (n(), _(N, {
			label: e.column ? D(Q)[e.column] : "代理记录",
			"trigger-label": e.triggerLabel || (e.column ? D(Q)[e.column] : "筛选"),
			active: b.value,
			summary: y.value,
			open: e.open,
			"onUpdate:open": i[4] ||= (e) => s("update:open", e)
		}, {
			default: r(() => [v("div", ke, [
				e.column ? u("", !0) : (n(), k("label", Ae, [i[5] ||= A("筛选列", -1), a(v("select", {
					"onUpdate:modelValue": i[0] ||= (e) => c.value = e,
					"aria-label": "选择代理记录筛选列"
				}, [(n(!0), k(p, null, o(l.value, (e) => (n(), k("option", {
					key: e,
					value: e
				}, g(D(Q)[e]), 9, je))), 128))], 512), [[d, c.value]])])),
				m.value === "search" ? (n(), k("label", Me, [i[6] ||= A("搜索", -1), v("input", {
					value: y.value,
					type: "search",
					placeholder: e.view === "traffic" ? "来源、方法或关联 ID" : "账号、任务、租约或 IP",
					"aria-label": "搜索代理记录",
					autocomplete: "off",
					onInput: i[1] ||= (e) => S(e.target.value),
					onKeydown: i[2] ||= f(x((e) => s("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, Ne)])) : (n(), k("div", {
					key: 2,
					class: "pt-filter-options",
					role: "group",
					"aria-label": D(Q)[m.value]
				}, [(n(!0), k(p, null, o(D(De)(m.value, e.view, e.summary, y.value), (e) => (n(), k("button", {
					key: e.value,
					type: "button",
					"data-proxy-filter-option": e.value,
					"aria-pressed": e.value === y.value,
					onClick: (t) => S(e.value)
				}, g(e.label), 9, Fe))), 128))], 8, Pe)),
				v("div", Ie, [v("button", {
					type: "button",
					disabled: y.value === (m.value === "search" ? "" : "all"),
					onClick: w
				}, " 清除此列", 8, Le), v("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: i[3] ||= (e) => s("update:open", !1)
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
}), ze = ["aria-label", "aria-busy"], Be = ["data-proxy-table"], Ve = { class: "ui-sr-only" }, He = { key: 1 }, Ue = ["onClick"], We = { key: 1 }, Ge = ["onClick"], Ke = { key: 1 }, qe = /* @__PURE__ */ t({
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
	setup(t, { expose: r, emit: a }) {
		let s = t, l = a, d = {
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
		}[s.view], y = B({
			defaults: d[s.view],
			storageKey: "gpt_console_table_widths_" + f,
			totalStorageKey: "gpt_console_table_total_" + f,
			min: 28,
			max: 2e3
		}), x = h(), S = s.scrollRevision;
		i(() => [s.items, s.scrollRevision], async () => {
			s.scrollRevision !== S && (S = s.scrollRevision, await e(), x.value && (x.value.scrollTop = 0));
		});
		let w = C(() => s.view === "traffic" ? [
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
			{ label: s.view === "history" ? "任务 / 运行 / 注册 job" : "任务 / 运行" },
			...s.view === "history" ? [{
				label: "租约时间",
				filter: "window"
			}, { label: "详情" }] : [{ label: "重试序号" }, {
				label: "时间",
				filter: "window"
			}]
		]), T = C(() => ({
			current: "当前租约",
			history: "线路历史",
			traffic: "请求流量"
		})[s.view]);
		function E(e) {
			let t = R(e.acquired_at), n = e[s.view === "history" ? "released_at" : "expires_at"];
			return {
				text: t,
				secondary: n ? `至 ${R(n)}` : "进行中",
				title: `${t} · ${n ? R(n) : "进行中"}`
			};
		}
		function O(e, t) {
			s.view !== "current" && l("detail", s.view, e, t.currentTarget);
		}
		return r({ resetColumns: y.resetColumns }), (e, r) => (n(), k("div", {
			ref_key: "scroll",
			ref: x,
			class: "ui-table-scroll pt-table-scroll",
			tabindex: "0",
			"aria-label": `${T.value}列表，可横向滚动`,
			"aria-busy": t.loading
		}, [v("table", {
			class: "ui-table ui-table--sticky-end pt-table pt-records-table",
			"data-proxy-table": t.view,
			style: m({ "--ui-table-width": `${D(y).total.value}px` })
		}, [
			v("caption", Ve, g(T.value), 1),
			v("colgroup", null, [(n(!0), k(p, null, o(D(y).widths.value, (e, t) => (n(), k("col", {
				key: t,
				style: m({ width: `${e}px` })
			}, null, 4))), 128))]),
			v("thead", null, [v("tr", null, [(n(!0), k(p, null, o(w.value, (e, i) => (n(), k("th", {
				key: e.label,
				scope: "col"
			}, [e.filter ? (n(), _(Re, {
				key: 0,
				column: e.filter,
				"trigger-label": e.label,
				view: t.view,
				filters: t.filters,
				state: t.state,
				summary: t.summary,
				open: t.visible && t.openFilter === `${t.view}:${e.filter}`,
				onChange: r[0] ||= (e, t) => l("filter", e, t),
				"onUpdate:open": (n) => l("update:openFilter", n ? `${t.view}:${e.filter}` : null)
			}, null, 8, [
				"column",
				"trigger-label",
				"view",
				"filters",
				"state",
				"summary",
				"open",
				"onUpdate:open"
			])) : (n(), k("span", He, g(e.label), 1)), i < w.value.length - 1 ? (n(), _(V, {
				key: 2,
				label: e.label,
				onStart: (e) => D(y).resize(i, e),
				onNudge: (e) => D(y).resizeWithKeyboard(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : u("", !0)]))), 128))])]),
			v("tbody", null, [(n(!0), k(p, null, o(t.items, (e, r) => (n(), k("tr", { key: `${t.view}:${e.id ?? r}` }, [t.view === "traffic" ? (n(), k(p, { key: 0 }, [
				v("td", null, [c(M, { text: D(W)(e.source) }, null, 8, ["text"])]),
				v("td", null, [c(M, { text: D(W)(e.method) }, null, 8, ["text"])]),
				v("td", null, [c(L, {
					label: D(ae)(e).text === "未采集" ? "未采集" : "可观测",
					title: D(W)(e.availability),
					tone: D(ae)(e).text === "未采集" ? "neutral" : "success"
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				v("td", null, [c(M, b({ ref_for: !0 }, D(ae)(e)), null, 16)]),
				v("td", null, [c(M, {
					text: [
						e.request_count,
						e.failed_count,
						e.unfinished_count,
						e.unknown_count
					].map((e) => D(q)(e) ?? "—").join(" / "),
					title: "请求 / 失败 / 未完成 / 未知"
				}, null, 8, ["text"])]),
				v("td", null, [c(M, b({ ref_for: !0 }, D(ie)(e, t.facetLabel)), null, 16)]),
				v("td", null, [c(M, b({ ref_for: !0 }, D(z)(e.started_at), { title: D(R)(e.started_at) }), null, 16, ["title"])]),
				v("td", null, [e.id == null ? (n(), k("span", We, "—")) : (n(), k("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					"data-proxy-detail": "traffic",
					"aria-label": "查看请求流量详情",
					onClick: (t) => O(e, t)
				}, " 详情", 8, Ue))])
			], 64)) : (n(), k(p, { key: 1 }, [
				v("td", null, [c(M, {
					text: D(W)(e.lease_id, "未提供租约 ID"),
					secondary: D(W)(e.provider)
				}, null, 8, ["text", "secondary"])]),
				v("td", null, [c(M, { text: D(W)(e.exit_ip) }, null, 8, ["text"])]),
				v("td", null, [c(L, {
					label: D(X)(e.state).label,
					title: D(X)(e.state).title,
					tone: D(X)(e.state).tone
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				v("td", null, [c(M, { text: D(W)(e.account_id) }, null, 8, ["text"])]),
				v("td", null, [c(M, { text: D(W)(e.purpose) }, null, 8, ["text"])]),
				v("td", null, [c(M, { text: D(re)(e, t.view === "history") }, null, 8, ["text"])]),
				t.view === "current" ? (n(), k(p, { key: 0 }, [v("td", null, [c(M, { text: D(W)(e.route_attempt_no) }, null, 8, ["text"])]), v("td", null, [c(M, b({ ref_for: !0 }, E(e)), null, 16)])], 64)) : (n(), k(p, { key: 1 }, [v("td", null, [c(M, b({ ref_for: !0 }, E(e)), null, 16)]), v("td", null, [e.id == null ? (n(), k("span", Ke, "—")) : (n(), k("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					"data-proxy-detail": "history",
					"aria-label": "查看线路历史详情",
					onClick: (t) => O(e, t)
				}, " 详情", 8, Ge))])], 64))
			], 64))]))), 128)), t.items.length ? u("", !0) : (n(), _(I, {
				key: 0,
				colspan: 8,
				loading: t.loading,
				error: t.error,
				"loading-title": `正在加载${T.value}`,
				"loading-text": "正在同步代理与流量 API",
				"error-title": "代理与流量数据暂不可用",
				title: `暂无${T.value}`,
				text: "当前没有可显示的持久化记录。",
				"retry-label": "重新加载",
				onRetry: r[1] ||= (e) => l("retry")
			}, null, 8, [
				"loading",
				"error",
				"loading-title",
				"title"
			]))])
		], 12, Be)], 8, ze));
	}
}), Je = { class: "pt-detail-head" }, Ye = { id: "proxyTrafficDetailTitle" }, Xe = { class: "pt-detail-fields" }, Ze = /* @__PURE__ */ t({
	__name: "ProxyDetail",
	props: {
		snapshot: {},
		facetLabel: { type: Function }
	},
	emits: ["close"],
	setup(t, { emit: r }) {
		let a = t, s = r, c = h(), l = h(), u = C(() => a.snapshot ? se(a.snapshot.view, a.snapshot.row, a.facetLabel) : []), d = null, f = !1;
		function m() {
			d !== null && (document.body.style.overflow = d, d = null);
		}
		return i(() => a.snapshot, async (t) => {
			await e(), f || (t ? c.value?.open || (d = document.body.style.overflow, document.body.style.overflow = "hidden", c.value?.showModal(), c.value?.scrollTo?.({ top: 0 }), l.value?.focus({ preventScroll: !0 })) : (c.value?.close(), m()));
		}, { immediate: !0 }), y(() => {
			f = !0, c.value?.close(), m();
		}), (e, r) => (n(), k("dialog", {
			ref_key: "dialog",
			ref: c,
			class: "pt-detail-dialog",
			"aria-labelledby": "proxyTrafficDetailTitle",
			onCancel: r[1] ||= x((e) => s("close"), ["prevent"]),
			onClick: r[2] ||= x((e) => s("close"), ["self"]),
			onClose: r[3] ||= (e) => t.snapshot && s("close")
		}, [v("div", Je, [v("h3", Ye, g(t.snapshot?.view === "history" ? "线路历史详情" : "请求流量详情"), 1), v("button", {
			ref_key: "closeButton",
			ref: l,
			type: "button",
			class: "pt-button",
			"data-proxy-close-detail": "",
			"aria-label": "关闭详情",
			onClick: r[0] ||= (e) => s("close")
		}, " 关闭 ", 512)]), v("dl", Xe, [(n(!0), k(p, null, o(u.value, (e, t) => (n(), k("div", { key: `${t}:${e.label}` }, [v("dt", null, g(e.label), 1), v("dd", null, g(e.value), 1)]))), 128))])], 544));
	}
}), Qe = {
	current: "/api/proxy-traffic/current",
	history: "/api/proxy-traffic/history",
	traffic: "/api/proxy-traffic/traffic"
};
function $e(e, t) {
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
function et() {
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
			return $e(e, await U(Qe[e] + "?" + r, { signal: n }, ee));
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
// src/features/proxy/useProxyTraffic.ts
var $ = [
	"current",
	"history",
	"traffic"
], tt = () => ({
	page: 1,
	size: 20,
	total: 0,
	state: "all",
	items: [],
	aggregate: void 0
});
function nt(t = {}) {
	let n = t.api ?? et(), r = h(!1), i = h(t.view ?? "pool"), a = h("current"), o = s({
		window: "all",
		purpose: "all",
		search: ""
	}), c = s({
		current: tt(),
		history: tt(),
		traffic: tt()
	}), u = T(null), d = T(null), f = T(null), p = h(!1), m = h(""), g = h(null), _ = s({
		current: 0,
		history: 0,
		traffic: 0
	}), v = h(!document.hidden), y = C(() => r.value && v.value), b = 0, x = 0, S = !1, w = null, E, D, O = null, k = !1, A = /* @__PURE__ */ new Set(), j = () => !S && r.value && !document.hidden;
	function M() {
		b++, x++, w?.abort(), w = null, clearTimeout(E), clearTimeout(D), E = D = void 0, O = null, p.value = !1;
	}
	function N() {
		clearTimeout(D), j() && (D = setTimeout(() => {
			D = void 0, z(null, !0);
		}, 3e4));
	}
	function P(t = null, n = 0, r = !1) {
		t || (k = !0), M();
		let i = x;
		if (!j()) return;
		let a = () => {
			E = void 0, i === x && j() && z(t, r);
		};
		n ? E = setTimeout(a, n) : e(a);
	}
	function F(e) {
		let t = c[e];
		return {
			page: t.page,
			size: t.size,
			window: o.window,
			purpose: e === "traffic" ? "all" : o.purpose,
			state: t.state,
			search: o.search
		};
	}
	async function I(e, t, r) {
		let i = await n.page(e, t, r), a = t.page;
		if (r.aborted) throw new DOMException("Aborted", "AbortError");
		return i.total === 0 ? {
			result: i,
			page: 1
		} : (i.offset >= i.total && (a = Math.max(1, Math.ceil(i.total / t.size)), i = await n.page(e, {
			...t,
			page: a
		}, r), i.total === 0 && (a = 1)), {
			result: i,
			page: a
		});
	}
	function L(e, t) {
		Object.assign(c[e], {
			items: t.result.items,
			total: t.result.total,
			page: t.page,
			aggregate: t.result.aggregate
		});
	}
	let R = h(!1);
	async function z(e = null, r = !1) {
		if (!j()) return;
		let i = !e || !u.value || k, a = i || d.value === null, o = i ? $ : $.filter((t) => t === e || A.has(t)), s = Object.fromEntries(o.map((e) => [e, F(e)])), l = JSON.stringify([i, s]), f = r && R.value;
		if (O?.key === l) return f || (p.value = !0), O.promise;
		M(), i && (k = !0);
		let h = b, g = new AbortController();
		w = g, f || (p.value = !0);
		let v = (async () => {
			try {
				let e = a ? n.pool(g.signal).catch((e) => {
					if (H(e)) throw e;
					return null;
				}) : null, [r, c, l] = await Promise.all([
					Promise.all(o.map(async (e) => ({
						name: e,
						...await I(e, s[e], g.signal)
					}))),
					i ? n.summary(g.signal) : null,
					e
				]);
				if (h !== b || !j()) return;
				r.forEach((e) => {
					L(e.name, e), A.delete(e.name) && _[e.name]++;
				}), i && (c && (u.value = c), k = !1), a && (d.value = l), m.value = "", R.value = !0, t.onReady?.();
			} catch (e) {
				if (h !== b || !j() || H(e)) return;
				f || (o.forEach((e) => {
					c[e].items = [], c[e].total = 0;
				}), i && (u.value = null, d.value = null), R.value = !1), m.value = e instanceof Error ? e.message : String(e);
			} finally {
				h === b && (p.value = !1, w = null, O = null, N());
			}
		})();
		return O = {
			key: l,
			promise: v
		}, v;
	}
	function B(t = {}) {
		let n = f.value?.opener;
		f.value = null, t.restoreFocus !== !1 && n?.isConnected && e(() => n.focus({ preventScroll: !0 }));
	}
	function V(e) {
		S || r.value === e || (r.value = e, e ? P(null, 0, !0) : (M(), g.value = null, B({ restoreFocus: !1 })));
	}
	function U(e) {
		!S && ["pool", "records"].includes(e) && i.value !== e && (i.value = e, g.value = null, B({ restoreFocus: !1 }));
	}
	function ee(e) {
		!S && $.includes(e) && a.value !== e && (a.value = e, g.value = null, B({ restoreFocus: !1 }));
	}
	function W(e) {
		let t = Object.keys(e).filter((t) => e[t] !== void 0 && e[t] !== o[t]);
		t.length && !S && (t.forEach((t) => {
			o[t] = e[t];
		}), R.value = !1, $.forEach((e) => {
			c[e].page = 1, A.add(e);
		}), P(null, t.every((e) => e === "search") ? 260 : 0));
	}
	function G(e, t) {
		S || c[e].state === t || (R.value = !1, c[e].state = t, c[e].page = 1, A.add(e), P(e));
	}
	function K(e, t) {
		if (S || !Number.isFinite(t)) return;
		let n = c[e], r = Math.min(Math.max(1, Math.ceil(n.total / n.size)), Math.max(1, Math.floor(t)));
		r !== n.page && (R.value = !1, n.page = r, A.add(e), P(e));
	}
	function q(e, t) {
		!S && [
			20,
			50,
			100
		].includes(t) && c[e].size !== t && (R.value = !1, c[e].size = t, c[e].page = 1, A.add(e), P(e));
	}
	function J() {
		R.value = !1, Object.assign(o, {
			window: "all",
			purpose: "all",
			search: ""
		}), $.forEach((e) => {
			c[e].state = "all", c[e].page = 1, A.add(e);
		}), P();
	}
	function Y(e) {
		e.startsWith("state:") ? G(e.slice(6), "all") : e === "search" ? W({ search: "" }) : (e === "window" || e === "purpose") && W({ [e]: "all" });
	}
	function X(e, t, n = null) {
		!S && j() && (f.value = {
			view: e,
			row: JSON.parse(JSON.stringify(t)),
			opener: n
		});
	}
	function te() {
		v.value = !document.hidden, document.hidden ? (M(), g.value = null, B({ restoreFocus: !1 })) : r.value && P(null, 0, !0);
	}
	document.addEventListener("visibilitychange", te);
	function Z() {
		S || (S = !0, M(), B({ restoreFocus: !1 }), document.removeEventListener("visibilitychange", te));
	}
	return l(Z), t.visible && V(!0), {
		visible: r,
		active: y,
		documentVisible: v,
		view: i,
		recordView: a,
		filters: o,
		pages: c,
		summary: u,
		pool: d,
		detail: f,
		loading: p,
		error: m,
		openFilter: g,
		scrollRevision: _,
		load: z,
		setVisible: V,
		setView: U,
		setRecordView: ee,
		updateFilters: W,
		setState: G,
		setPage: K,
		setSize: q,
		resetFilters: J,
		removeFilter: Y,
		openDetail: X,
		closeDetail: B,
		dispose: Z
	};
}
// src/features/proxy/ProxyTrafficPage.vue?vue&type=script&setup=true&lang.ts
var rt = {
	class: "pt-root",
	"data-proxy-vue": ""
}, it = {
	class: "pt-workspace",
	"data-proxy-module-panel": "records"
}, at = {
	class: "pt-summary",
	"aria-label": "租约与流量摘要"
}, ot = { "data-proxy-summary": "totalBytes" }, st = { "data-proxy-summary": "todayBytes" }, ct = { "data-proxy-summary": "todayRequestCount" }, lt = { "data-proxy-summary": "todayRouteCount" }, ut = { class: "ui-list pt-records-sheet" }, dt = { class: "ui-list-toolbar pt-toolbar" }, ft = [
	"data-proxy-view",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], pt = { class: "ui-list-toolbar__main pt-toolbar-main" }, mt = {
	class: "ui-list-count pt-count",
	role: "status"
}, ht = { class: "ui-list-toolbar__actions pt-toolbar-actions" }, gt = { class: "pt-mobile-filter" }, _t = ["disabled"], vt = [
	"id",
	"aria-label",
	"aria-hidden",
	"data-proxy-panel"
], yt = /* @__PURE__ */ t({
	__name: "ProxyTrafficPage",
	props: { deps: {} },
	setup(e, { expose: t }) {
		let r = e, i = nt(r.deps), { view: s, recordView: l, filters: d, pages: f, summary: m, pool: _, detail: y, loading: b, error: x, active: w, openFilter: T } = i, O = h({}), j = [
			"current",
			"history",
			"traffic"
		], M = {
			current: "当前租约",
			history: "线路历史",
			traffic: "请求流量"
		}, N = C(() => Oe(d, {
			current: f.current.state,
			history: f.history.state,
			traffic: f.traffic.state
		})), I = C(() => f[l.value]);
		function L(e, t, n) {
			t === "state" ? i.setState(e, n) : i.updateFilters({ [t]: n });
		}
		function R() {
			O.value[l.value]?.resetColumns(), r.deps.notify?.("已恢复默认列宽");
		}
		function z(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			e.preventDefault();
			let t = j.indexOf(l.value), n = e.key === "Home" ? 0 : e.key === "End" ? j.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + j.length) % j.length;
			i.setRecordView(j[n]), e.currentTarget.querySelector(`[data-proxy-view="${j[n]}"]`)?.focus({ preventScroll: !0 });
		}
		return t({
			load: i.load,
			setVisible: i.setVisible,
			setView: i.setView,
			closeDetail: i.closeDetail
		}), (t, r) => (n(), k("div", rt, [
			a(c(we, {
				pool: D(_),
				loading: D(b),
				onRefresh: r[0] ||= (e) => D(i).load()
			}, null, 8, ["pool", "loading"]), [[E, D(s) === "pool"]]),
			a(v("div", it, [v("div", at, [
				v("div", null, [r[8] ||= v("span", null, "累计可观测流量", -1), v("strong", ot, g(D(m) ? D(J)(D(m).total_bytes) : "—"), 1)]),
				v("div", null, [r[9] ||= v("span", null, "今日可观测流量", -1), v("strong", st, g(D(m) ? D(J)(D(m).today_bytes) : "—"), 1)]),
				v("div", null, [r[10] ||= v("span", null, "今日请求记录", -1), v("strong", ct, g(D(m) ? D(m).today_request_count ?? D(m).today_browser_count ?? "—" : "—"), 1)]),
				v("div", null, [r[11] ||= v("span", null, "今日新建线路", -1), v("strong", lt, g(D(m)?.today_route_count ?? "—"), 1)])
			]), v("div", ut, [v("div", dt, [
				v("div", {
					class: "pt-view-tabs",
					role: "tablist",
					"aria-label": "代理与流量视图",
					onKeydown: z
				}, [(n(), k(p, null, o(j, (e) => v("button", {
					key: e,
					type: "button",
					role: "tab",
					"data-proxy-view": e,
					"aria-selected": D(l) === e,
					"aria-controls": `proxy-panel-${e}`,
					tabindex: D(l) === e ? 0 : -1,
					class: S({ "is-active": D(l) === e }),
					onClick: (t) => D(i).setRecordView(e)
				}, [A(g(M[e]) + " ", 1), v("span", null, g(D(x) ? "—" : D(f)[e].total), 1)], 10, ft)), 64))], 32),
				v("div", pt, [v("span", mt, g(D(x) ? "数据暂不可用" : `${I.value.total.toLocaleString()} 条记录`), 1), c(P, {
					items: N.value,
					onRemove: D(i).removeFilter
				}, null, 8, ["items", "onRemove"])]),
				v("div", ht, [
					v("span", gt, [c(Re, {
						view: D(l),
						filters: D(d),
						state: I.value.state,
						summary: D(m),
						open: D(w) && D(T) === "all",
						onChange: r[1] ||= (e, t) => L(D(l), e, t),
						"onUpdate:open": r[2] ||= (e) => T.value = e ? "all" : null
					}, null, 8, [
						"view",
						"filters",
						"state",
						"summary",
						"open"
					])]),
					N.value.length ? (n(), k("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: r[3] ||= (...e) => D(i).resetFilters && D(i).resetFilters(...e)
					}, "清除筛选")) : u("", !0),
					v("button", {
						type: "button",
						class: "ui-link",
						"aria-label": "恢复当前列表列宽",
						onClick: R
					}, "恢复列宽"),
					v("button", {
						type: "button",
						class: "ui-button pt-refresh-btn ui-refresh-button",
						disabled: D(b),
						onClick: r[4] ||= (e) => D(i).load()
					}, g(D(b) ? "刷新中…" : "刷新"), 9, _t)
				])
			]), (n(), k(p, null, o(j, (t) => a(v("section", {
				id: `proxy-panel-${t}`,
				key: t,
				role: "tabpanel",
				"aria-label": M[t],
				"aria-hidden": D(l) !== t,
				"data-proxy-panel": t,
				class: "pt-panel"
			}, [c(qe, {
				ref_for: !0,
				ref: (e) => {
					e && (O.value[t] = e);
				},
				view: t,
				items: D(f)[t].items,
				filters: D(d),
				state: D(f)[t].state,
				summary: D(m),
				loading: D(b),
				error: D(x),
				visible: D(w) && D(s) === "records" && D(l) === t,
				"open-filter": D(T),
				"scroll-revision": D(i).scrollRevision[t],
				"facet-label": e.deps.facetLabel,
				onFilter: (e, n) => L(t, e, n),
				"onUpdate:openFilter": r[5] ||= (e) => T.value = e,
				onDetail: D(i).openDetail,
				onRetry: r[6] ||= (e) => D(i).load()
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
			]), c(F, {
				page: D(f)[t].page,
				size: D(f)[t].size,
				total: D(f)[t].total,
				busy: D(b),
				"page-sizes": [
					20,
					50,
					100
				],
				label: `${M[t]}分页`,
				"onUpdate:page": (e) => D(i).setPage(t, e),
				"onUpdate:size": (e) => D(i).setSize(t, e)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"label",
				"onUpdate:page",
				"onUpdate:size"
			])], 8, vt), [[E, D(l) === t]])), 64))])], 512), [[E, D(s) === "records"]]),
			c(Ze, {
				snapshot: D(y),
				"facet-label": e.deps.facetLabel,
				onClose: r[7] ||= (e) => D(i).closeDetail()
			}, null, 8, ["snapshot", "facet-label"])
		]));
	}
});
// src/proxy.ts
function bt(e, t = {}) {
	let n = w(yt, { deps: t }), r = n.mount(e);
	return {
		load: r.load,
		setVisible: r.setVisible,
		setView: r.setView,
		closeDetail: r.closeDetail,
		destroy: () => n.unmount()
	};
}
export { bt as mountProxyTraffic };
