import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, Q as c, S as l, _ as u, a as d, c as f, d as p, dt as m, g as h, h as g, it as _, j as v, k as y, l as b, lt as x, m as S, mt as C, n as w, pt as T, s as E, t as D, tt as O, v as k, x as A, y as j } from "./_plugin-vue_export-helper-PNBfOiF6.js";
import { n as M, r as N, t as P } from "./ListFilterSummary-BtR7cY40.js";
import { t as F } from "./ListPagination-DOgERT3m.js";
import { t as I } from "./TableState-CvomNGls.js";
import { t as L } from "./ListResult-BaaoJ6Xw.js";
import { n as R, t as z } from "./time-DOD6oyhP.js";
import { n as B, t as V } from "./ColumnResizer-DEmdA7xP.js";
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
}, we = /*#__PURE__*/ D(/* @__PURE__ */ n({
	__name: "ProxyPool",
	props: {
		pool: {},
		loading: { type: Boolean }
	},
	emits: ["refresh"],
	setup(e, { emit: t }) {
		let n = e, o = t, c = S(() => n.pool?.counts ?? {}), d = S(() => n.pool?.country_pools ?? []), f = S(() => n.pool?.items ?? []), _ = O(1), v = O(20), y = O(null), b = S(() => Math.max(1, Math.ceil(f.value.length / v.value))), w = S(() => (_.value - 1) * v.value), T = S(() => f.value.slice(w.value, w.value + v.value));
		a(b, (e) => {
			_.value > e && (_.value = e);
		}), a([_, v], () => {
			y.value && (y.value.scrollTop = 0);
		});
		let E = S(() => `${[
			"fetching",
			"checking",
			"ready",
			"leased",
			"shared",
			"rotation_wait"
		].reduce((e, t) => e + (q(c.value[t]) ?? 0), 0)} / ${n.pool?.policy.max_size || "—"}`), D = [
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
		return (t, n) => (r(), k("div", ce, [g("div", le, [g("div", null, [n[3] ||= g("span", null, "代理池容量", -1), g("strong", ue, C(e.pool ? E.value : "—"), 1)]), (r(), k(p, null, s(D, ([t, n, r]) => g("div", { key: t }, [g("span", null, C(r), 1), g("strong", { "data-proxy-summary": t }, C(e.pool ? c.value[n] || 0 : "—"), 9, de)])), 64))]), g("section", fe, [
			g("header", pe, [g("div", me, [n[4] ||= g("h3", null, "代理池库存", -1), e.pool ? (r(), k("span", he, [
				A("快照包含最近 " + C(f.value.length) + " 条库存 · 最小可用 " + C(e.pool.policy.min_ready || 0) + " · 本进程等待 " + C(e.pool.waiting_local || 0) + " / 维护线程 " + C(e.pool.workers_local || 0), 1),
				d.value.length ? (r(), k(p, { key: 0 }, [A(" · 分国家 " + C(d.value.length) + " 组", 1)], 64)) : u("", !0),
				e.pool.capacity_warning ? (r(), k(p, { key: 1 }, [A(" · " + C(e.pool.capacity_warning), 1)], 64)) : u("", !0)
			])) : (r(), k("span", ge, C(e.loading ? "正在加载代理池库存" : "代理池快照暂不可用"), 1))]), g("div", _e, [g("button", {
				type: "button",
				class: "ui-button ui-refresh-button",
				disabled: e.loading,
				onClick: n[0] ||= (e) => o("refresh")
			}, C(e.loading ? "刷新中…" : "刷新"), 9, ve)])]),
			d.value.length ? (r(), k("div", ye, [n[5] ||= g("strong", null, "分国家库存", -1), g("div", be, [(r(!0), k(p, null, s(d.value, (e, t) => (r(), k("div", {
				key: String(e.provider) + ":" + String(e.region) + ":" + t,
				class: "pt-country-card"
			}, [
				l(M, {
					text: x(W)(e.region || e.country, "未标注"),
					secondary: x(W)(e.provider, "未标注")
				}, null, 8, ["text", "secondary"]),
				g("div", xe, [(r(), k(p, null, s(N, ([t, n]) => g("span", {
					key: t,
					class: m(["pt-country-metric", {
						"is-nonzero": Number(x(G)(e.counts)[t]) > 0,
						"is-warn": t === "quarantine" && Number(x(G)(e.counts)[t]) > 0
					}])
				}, C(n) + " " + C(P(x(G)(e.counts)[t])), 3)), 64))]),
				g("small", null, "等待 " + C(P(e.waiting_local)) + " · 目标 " + C(P(e.target_ready)), 1),
				e.last_supply_error ? (r(), h(L, {
					key: 0,
					label: x(Z)(e.last_supply_error).label,
					title: x(Z)(e.last_supply_error).evidence,
					tone: "warning"
				}, {
					details: i(() => [A(C(x(Z)(e.last_supply_error).evidence), 1)]),
					_: 2
				}, 1032, ["label", "title"])) : u("", !0),
				e.last_supply_error && Number(e.retry_after_seconds) ? (r(), k("small", Se, C(e.retry_after_seconds) + " 秒后补货", 1)) : u("", !0)
			]))), 128))])])) : u("", !0),
			g("div", {
				ref_key: "tableScroll",
				ref: y,
				class: "ui-table-scroll pt-table-scroll",
				tabindex: "0",
				"aria-label": "代理池库存，可横向滚动"
			}, [g("table", Ce, [g("thead", null, [g("tr", null, [(r(), k(p, null, s([
				"资源",
				"状态",
				"来源 / 国家",
				"脱敏端点",
				"脱敏出口",
				"校验 / 到期",
				"最近错误"
			], (e) => g("th", {
				key: e,
				scope: "col"
			}, C(e), 1)), 64))])]), g("tbody", null, [(r(!0), k(p, null, s(T.value, (e, t) => (r(), k("tr", { key: String(e.resource_id || w.value + t) }, [
				g("td", null, [l(M, { text: x(W)(e.resource_id) }, null, 8, ["text"])]),
				g("td", null, [l(L, {
					label: x(X)(e.state).label,
					title: x(X)(e.state).title,
					tone: x(X)(e.state).tone
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				g("td", null, [l(M, {
					text: x(W)(e.provider),
					secondary: x(W)(e.region)
				}, null, 8, ["text", "secondary"])]),
				g("td", null, [l(M, { text: x(W)(e.endpoint) }, null, 8, ["text"])]),
				g("td", null, [l(M, { text: x(W)(e.exit_ip) }, null, 8, ["text"])]),
				g("td", null, [l(M, {
					text: `校验 ${x(R)(e.checked_at)}`,
					secondary: `到期 ${x(R)(e.expires_at)}`
				}, null, 8, ["text", "secondary"])]),
				g("td", null, [l(L, {
					label: x(Z)(e.last_error_code).label,
					title: x(Z)(e.last_error_code).evidence,
					tone: e.last_error_code ? "warning" : "neutral"
				}, j({ _: 2 }, [e.last_error_code ? {
					name: "details",
					fn: i(() => [A(C(x(Z)(e.last_error_code).evidence), 1)]),
					key: "0"
				} : void 0]), 1032, [
					"label",
					"title",
					"tone"
				])])
			]))), 128)), f.value.length ? u("", !0) : (r(), h(I, {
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
			e.pool ? (r(), h(F, {
				key: 1,
				page: _.value,
				"onUpdate:page": n[1] ||= (e) => _.value = e,
				size: v.value,
				"onUpdate:size": n[2] ||= (e) => v.value = e,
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
], Ie = { class: "list-filter-actions" }, Le = ["disabled"], Re = /* @__PURE__ */ n({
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
		let n = e, a = t, c = O("search"), l = S(() => [
			"search",
			"state",
			...n.view === "traffic" ? [] : ["purpose"],
			"window"
		]), m = S(() => n.column ?? (l.value.includes(c.value) ? c.value : "search")), _ = S(() => m.value === "state" ? n.state : n.filters[m.value]), v = S(() => n.column ? _.value !== (m.value === "search" ? "" : "all") : l.value.some((e) => (e === "state" ? n.state : n.filters[e]) !== (e === "search" ? "" : "all")));
		function y(e) {
			a("change", m.value, e), m.value !== "search" && a("update:open", !1);
		}
		function w() {
			a("change", m.value, m.value === "search" ? "" : "all"), a("update:open", !1);
		}
		return (t, n) => (r(), h(N, {
			label: e.column ? x(Q)[e.column] : "代理记录",
			"trigger-label": e.triggerLabel || (e.column ? x(Q)[e.column] : "筛选"),
			active: v.value,
			summary: _.value,
			open: e.open,
			"onUpdate:open": n[4] ||= (e) => a("update:open", e)
		}, {
			default: i(() => [g("div", ke, [
				e.column ? u("", !0) : (r(), k("label", Ae, [n[5] ||= A("筛选列", -1), o(g("select", {
					"onUpdate:modelValue": n[0] ||= (e) => c.value = e,
					"aria-label": "选择代理记录筛选列"
				}, [(r(!0), k(p, null, s(l.value, (e) => (r(), k("option", {
					key: e,
					value: e
				}, C(x(Q)[e]), 9, je))), 128))], 512), [[d, c.value]])])),
				m.value === "search" ? (r(), k("label", Me, [n[6] ||= A("搜索", -1), g("input", {
					value: _.value,
					type: "search",
					placeholder: e.view === "traffic" ? "来源、方法或关联 ID" : "账号、任务、租约或 IP",
					"aria-label": "搜索代理记录",
					autocomplete: "off",
					onInput: n[1] ||= (e) => y(e.target.value),
					onKeydown: n[2] ||= f(b((e) => a("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, Ne)])) : (r(), k("div", {
					key: 2,
					class: "pt-filter-options",
					role: "group",
					"aria-label": x(Q)[m.value]
				}, [(r(!0), k(p, null, s(x(De)(m.value, e.view, e.summary, _.value), (e) => (r(), k("button", {
					key: e.value,
					type: "button",
					"data-proxy-filter-option": e.value,
					"aria-pressed": e.value === _.value,
					onClick: (t) => y(e.value)
				}, C(e.label), 9, Fe))), 128))], 8, Pe)),
				g("div", Ie, [g("button", {
					type: "button",
					disabled: _.value === (m.value === "search" ? "" : "all"),
					onClick: w
				}, " 清除此列", 8, Le), g("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[3] ||= (e) => a("update:open", !1)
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
}), ze = ["aria-label", "aria-busy"], Be = ["data-proxy-table"], Ve = { class: "ui-sr-only" }, He = { key: 1 }, Ue = ["onClick"], We = { key: 1 }, Ge = ["onClick"], Ke = { key: 1 }, qe = /* @__PURE__ */ n({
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
		let o = e, c = i, d = {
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
		}[o.view], m = B({
			defaults: d[o.view],
			storageKey: "gpt_console_table_widths_" + f,
			totalStorageKey: "gpt_console_table_total_" + f,
			min: 28,
			max: 2e3
		}), _ = O(), v = o.scrollRevision;
		a(() => [o.items, o.scrollRevision], async () => {
			o.scrollRevision !== v && (v = o.scrollRevision, await t(), _.value && (_.value.scrollTop = 0));
		});
		let b = S(() => o.view === "traffic" ? [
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
			let t = R(e.acquired_at), n = e[o.view === "history" ? "released_at" : "expires_at"];
			return {
				text: t,
				secondary: n ? `至 ${R(n)}` : "进行中",
				title: `${t} · ${n ? R(n) : "进行中"}`
			};
		}
		function D(e, t) {
			o.view !== "current" && c("detail", o.view, e, t.currentTarget);
		}
		return n({ resetColumns: m.resetColumns }), (t, n) => (r(), k("div", {
			ref_key: "scroll",
			ref: _,
			class: "ui-table-scroll pt-table-scroll",
			tabindex: "0",
			"aria-label": `${w.value}列表，可横向滚动`,
			"aria-busy": e.loading
		}, [g("table", {
			class: "ui-table ui-table--sticky-end pt-table pt-records-table",
			"data-proxy-table": e.view,
			style: T({ "--ui-table-width": `${x(m).total.value}px` })
		}, [
			g("caption", Ve, C(w.value), 1),
			g("colgroup", null, [(r(!0), k(p, null, s(x(m).widths.value, (e, t) => (r(), k("col", {
				key: t,
				style: T({ width: `${e}px` })
			}, null, 4))), 128))]),
			g("thead", null, [g("tr", null, [(r(!0), k(p, null, s(b.value, (t, i) => (r(), k("th", {
				key: t.label,
				scope: "col"
			}, [t.filter ? (r(), h(Re, {
				key: 0,
				column: t.filter,
				"trigger-label": t.label,
				view: e.view,
				filters: e.filters,
				state: e.state,
				summary: e.summary,
				open: e.visible && e.openFilter === `${e.view}:${t.filter}`,
				onChange: n[0] ||= (e, t) => c("filter", e, t),
				"onUpdate:open": (n) => c("update:openFilter", n ? `${e.view}:${t.filter}` : null)
			}, null, 8, [
				"column",
				"trigger-label",
				"view",
				"filters",
				"state",
				"summary",
				"open",
				"onUpdate:open"
			])) : (r(), k("span", He, C(t.label), 1)), i < b.value.length - 1 ? (r(), h(V, {
				key: 2,
				label: t.label,
				onStart: (e) => x(m).resize(i, e),
				onNudge: (e) => x(m).resizeWithKeyboard(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : u("", !0)]))), 128))])]),
			g("tbody", null, [(r(!0), k(p, null, s(e.items, (t, n) => (r(), k("tr", { key: `${e.view}:${t.id ?? n}` }, [e.view === "traffic" ? (r(), k(p, { key: 0 }, [
				g("td", null, [l(M, { text: x(W)(t.source) }, null, 8, ["text"])]),
				g("td", null, [l(M, { text: x(W)(t.method) }, null, 8, ["text"])]),
				g("td", null, [l(L, {
					label: x(ae)(t).text === "未采集" ? "未采集" : "可观测",
					title: x(W)(t.availability),
					tone: x(ae)(t).text === "未采集" ? "neutral" : "success"
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				g("td", null, [l(M, y({ ref_for: !0 }, x(ae)(t)), null, 16)]),
				g("td", null, [l(M, {
					text: [
						t.request_count,
						t.failed_count,
						t.unfinished_count,
						t.unknown_count
					].map((e) => x(q)(e) ?? "—").join(" / "),
					title: "请求 / 失败 / 未完成 / 未知"
				}, null, 8, ["text"])]),
				g("td", null, [l(M, y({ ref_for: !0 }, x(ie)(t, e.facetLabel)), null, 16)]),
				g("td", null, [l(M, y({ ref_for: !0 }, x(z)(t.started_at), { title: x(R)(t.started_at) }), null, 16, ["title"])]),
				g("td", null, [t.id == null ? (r(), k("span", We, "—")) : (r(), k("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					"data-proxy-detail": "traffic",
					"aria-label": "查看请求流量详情",
					onClick: (e) => D(t, e)
				}, " 详情", 8, Ue))])
			], 64)) : (r(), k(p, { key: 1 }, [
				g("td", null, [l(M, {
					text: x(W)(t.lease_id, "未提供租约 ID"),
					secondary: x(W)(t.provider)
				}, null, 8, ["text", "secondary"])]),
				g("td", null, [l(M, { text: x(W)(t.exit_ip) }, null, 8, ["text"])]),
				g("td", null, [l(L, {
					label: x(X)(t.state).label,
					title: x(X)(t.state).title,
					tone: x(X)(t.state).tone
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				g("td", null, [l(M, { text: x(W)(t.account_id) }, null, 8, ["text"])]),
				g("td", null, [l(M, { text: x(W)(t.purpose) }, null, 8, ["text"])]),
				g("td", null, [l(M, { text: x(re)(t, e.view === "history") }, null, 8, ["text"])]),
				e.view === "current" ? (r(), k(p, { key: 0 }, [g("td", null, [l(M, { text: x(W)(t.route_attempt_no) }, null, 8, ["text"])]), g("td", null, [l(M, y({ ref_for: !0 }, E(t)), null, 16)])], 64)) : (r(), k(p, { key: 1 }, [g("td", null, [l(M, y({ ref_for: !0 }, E(t)), null, 16)]), g("td", null, [t.id == null ? (r(), k("span", Ke, "—")) : (r(), k("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					"data-proxy-detail": "history",
					"aria-label": "查看线路历史详情",
					onClick: (e) => D(t, e)
				}, " 详情", 8, Ge))])], 64))
			], 64))]))), 128)), e.items.length ? u("", !0) : (r(), h(I, {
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
				onRetry: n[1] ||= (e) => c("retry")
			}, null, 8, [
				"loading",
				"error",
				"loading-title",
				"title"
			]))])
		], 12, Be)], 8, ze));
	}
}), Je = { class: "pt-detail-head" }, Ye = { id: "proxyTrafficDetailTitle" }, Xe = { class: "pt-detail-fields" }, Ze = /* @__PURE__ */ n({
	__name: "ProxyDetail",
	props: {
		snapshot: {},
		facetLabel: { type: Function }
	},
	emits: ["close"],
	setup(e, { emit: n }) {
		let i = e, o = n, c = O(), l = O(), u = S(() => i.snapshot ? se(i.snapshot.view, i.snapshot.row, i.facetLabel) : []), d = null, f = !1;
		function m() {
			d !== null && (document.body.style.overflow = d, d = null);
		}
		return a(() => i.snapshot, async (e) => {
			await t(), f || (e ? c.value?.open || (d = document.body.style.overflow, document.body.style.overflow = "hidden", c.value?.showModal(), c.value?.scrollTo?.({ top: 0 }), l.value?.focus({ preventScroll: !0 })) : (c.value?.close(), m()));
		}, { immediate: !0 }), v(() => {
			f = !0, c.value?.close(), m();
		}), (t, n) => (r(), k("dialog", {
			ref_key: "dialog",
			ref: c,
			class: "pt-detail-dialog",
			"aria-labelledby": "proxyTrafficDetailTitle",
			onCancel: n[1] ||= b((e) => o("close"), ["prevent"]),
			onClick: n[2] ||= b((e) => o("close"), ["self"]),
			onClose: n[3] ||= (t) => e.snapshot && o("close")
		}, [g("div", Je, [g("h3", Ye, C(e.snapshot?.view === "history" ? "线路历史详情" : "请求流量详情"), 1), g("button", {
			ref_key: "closeButton",
			ref: l,
			type: "button",
			class: "pt-button",
			"data-proxy-close-detail": "",
			"aria-label": "关闭详情",
			onClick: n[0] ||= (e) => o("close")
		}, " 关闭 ", 512)]), g("dl", Xe, [(r(!0), k(p, null, s(u.value, (e, t) => (r(), k("div", { key: `${t}:${e.label}` }, [g("dt", null, C(e.label), 1), g("dd", null, C(e.value), 1)]))), 128))])], 544));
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
function nt(n = {}) {
	let r = n.api ?? et(), i = O(!1), a = O(n.view ?? "pool"), o = O("current"), s = e({
		window: "all",
		purpose: "all",
		search: ""
	}), l = e({
		current: tt(),
		history: tt(),
		traffic: tt()
	}), u = _(null), d = _(null), f = _(null), p = O(!1), m = O(""), h = O(null), g = e({
		current: 0,
		history: 0,
		traffic: 0
	}), v = O(!document.hidden), y = S(() => i.value && v.value), b = 0, x = 0, C = !1, w = null, T, E, D = null, k = !1, A = /* @__PURE__ */ new Set(), j = () => !C && i.value && !document.hidden;
	function M() {
		b++, x++, w?.abort(), w = null, clearTimeout(T), clearTimeout(E), T = E = void 0, D = null, p.value = !1;
	}
	function N() {
		clearTimeout(E), j() && (E = setTimeout(() => {
			E = void 0, z(null, !0);
		}, 3e4));
	}
	function P(e = null, n = 0, r = !1) {
		e || (k = !0), M();
		let i = x;
		if (!j()) return;
		let a = () => {
			T = void 0, i === x && j() && z(e, r);
		};
		n ? T = setTimeout(a, n) : t(a);
	}
	function F(e) {
		let t = l[e];
		return {
			page: t.page,
			size: t.size,
			window: s.window,
			purpose: e === "traffic" ? "all" : s.purpose,
			state: t.state,
			search: s.search
		};
	}
	async function I(e, t, n) {
		let i = await r.page(e, t, n), a = t.page;
		if (n.aborted) throw new DOMException("Aborted", "AbortError");
		return i.total === 0 ? {
			result: i,
			page: 1
		} : (i.offset >= i.total && (a = Math.max(1, Math.ceil(i.total / t.size)), i = await r.page(e, {
			...t,
			page: a
		}, n), i.total === 0 && (a = 1)), {
			result: i,
			page: a
		});
	}
	function L(e, t) {
		Object.assign(l[e], {
			items: t.result.items,
			total: t.result.total,
			page: t.page,
			aggregate: t.result.aggregate
		});
	}
	let R = O(!1);
	async function z(e = null, t = !1) {
		if (!j()) return;
		let i = !e || !u.value || k, a = i || d.value === null, o = i ? $ : $.filter((t) => t === e || A.has(t)), s = Object.fromEntries(o.map((e) => [e, F(e)])), c = JSON.stringify([i, s]), f = t && R.value;
		if (D?.key === c) return f || (p.value = !0), D.promise;
		M(), i && (k = !0);
		let h = b, _ = new AbortController();
		w = _, f || (p.value = !0);
		let v = (async () => {
			try {
				let e = a ? r.pool(_.signal).catch((e) => {
					if (H(e)) throw e;
					return null;
				}) : null, [t, c, l] = await Promise.all([
					Promise.all(o.map(async (e) => ({
						name: e,
						...await I(e, s[e], _.signal)
					}))),
					i ? r.summary(_.signal) : null,
					e
				]);
				if (h !== b || !j()) return;
				t.forEach((e) => {
					L(e.name, e), A.delete(e.name) && g[e.name]++;
				}), i && (c && (u.value = c), k = !1), a && (d.value = l), m.value = "", R.value = !0, n.onReady?.();
			} catch (e) {
				if (h !== b || !j() || H(e)) return;
				f || (o.forEach((e) => {
					l[e].items = [], l[e].total = 0;
				}), i && (u.value = null, d.value = null), R.value = !1), m.value = e instanceof Error ? e.message : String(e);
			} finally {
				h === b && (p.value = !1, w = null, D = null, N());
			}
		})();
		return D = {
			key: c,
			promise: v
		}, v;
	}
	function B(e = {}) {
		let n = f.value?.opener;
		f.value = null, e.restoreFocus !== !1 && n?.isConnected && t(() => n.focus({ preventScroll: !0 }));
	}
	function V(e) {
		C || i.value === e || (i.value = e, e ? P(null, 0, !0) : (M(), h.value = null, B({ restoreFocus: !1 })));
	}
	function U(e) {
		!C && ["pool", "records"].includes(e) && a.value !== e && (a.value = e, h.value = null, B({ restoreFocus: !1 }));
	}
	function ee(e) {
		!C && $.includes(e) && o.value !== e && (o.value = e, h.value = null, B({ restoreFocus: !1 }));
	}
	function W(e) {
		let t = Object.keys(e).filter((t) => e[t] !== void 0 && e[t] !== s[t]);
		t.length && !C && (t.forEach((t) => {
			s[t] = e[t];
		}), R.value = !1, $.forEach((e) => {
			l[e].page = 1, A.add(e);
		}), P(null, t.every((e) => e === "search") ? 260 : 0));
	}
	function G(e, t) {
		C || l[e].state === t || (R.value = !1, l[e].state = t, l[e].page = 1, A.add(e), P(e));
	}
	function K(e, t) {
		if (C || !Number.isFinite(t)) return;
		let n = l[e], r = Math.min(Math.max(1, Math.ceil(n.total / n.size)), Math.max(1, Math.floor(t)));
		r !== n.page && (R.value = !1, n.page = r, A.add(e), P(e));
	}
	function q(e, t) {
		!C && [
			20,
			50,
			100
		].includes(t) && l[e].size !== t && (R.value = !1, l[e].size = t, l[e].page = 1, A.add(e), P(e));
	}
	function J() {
		R.value = !1, Object.assign(s, {
			window: "all",
			purpose: "all",
			search: ""
		}), $.forEach((e) => {
			l[e].state = "all", l[e].page = 1, A.add(e);
		}), P();
	}
	function Y(e) {
		e.startsWith("state:") ? G(e.slice(6), "all") : e === "search" ? W({ search: "" }) : (e === "window" || e === "purpose") && W({ [e]: "all" });
	}
	function X(e, t, n = null) {
		!C && j() && (f.value = {
			view: e,
			row: JSON.parse(JSON.stringify(t)),
			opener: n
		});
	}
	function te() {
		v.value = !document.hidden, document.hidden ? (M(), h.value = null, B({ restoreFocus: !1 })) : i.value && P(null, 0, !0);
	}
	document.addEventListener("visibilitychange", te);
	function Z() {
		C || (C = !0, M(), B({ restoreFocus: !1 }), document.removeEventListener("visibilitychange", te));
	}
	return c(Z), n.visible && V(!0), {
		visible: i,
		active: y,
		documentVisible: v,
		view: a,
		recordView: o,
		filters: s,
		pages: l,
		summary: u,
		pool: d,
		detail: f,
		loading: p,
		error: m,
		openFilter: h,
		scrollRevision: g,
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
], yt = /* @__PURE__ */ n({
	__name: "ProxyTrafficPage",
	props: { deps: {} },
	setup(e, { expose: t }) {
		let n = e, i = nt(n.deps), { view: a, recordView: c, filters: d, pages: f, summary: h, pool: _, detail: v, loading: y, error: b, active: w, openFilter: T } = i, D = O({}), j = [
			"current",
			"history",
			"traffic"
		], M = {
			current: "当前租约",
			history: "线路历史",
			traffic: "请求流量"
		}, N = S(() => Oe(d, {
			current: f.current.state,
			history: f.history.state,
			traffic: f.traffic.state
		})), I = S(() => f[c.value]);
		function L(e, t, n) {
			t === "state" ? i.setState(e, n) : i.updateFilters({ [t]: n });
		}
		function R() {
			D.value[c.value]?.resetColumns(), n.deps.notify?.("已恢复默认列宽");
		}
		function z(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			e.preventDefault();
			let t = j.indexOf(c.value), n = e.key === "Home" ? 0 : e.key === "End" ? j.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + j.length) % j.length;
			i.setRecordView(j[n]), e.currentTarget.querySelector(`[data-proxy-view="${j[n]}"]`)?.focus({ preventScroll: !0 });
		}
		return t({
			load: i.load,
			setVisible: i.setVisible,
			setView: i.setView,
			closeDetail: i.closeDetail
		}), (t, n) => (r(), k("div", rt, [
			o(l(we, {
				pool: x(_),
				loading: x(y),
				onRefresh: n[0] ||= (e) => x(i).load()
			}, null, 8, ["pool", "loading"]), [[E, x(a) === "pool"]]),
			o(g("div", it, [g("div", at, [
				g("div", null, [n[8] ||= g("span", null, "累计可观测流量", -1), g("strong", ot, C(x(h) ? x(J)(x(h).total_bytes) : "—"), 1)]),
				g("div", null, [n[9] ||= g("span", null, "今日可观测流量", -1), g("strong", st, C(x(h) ? x(J)(x(h).today_bytes) : "—"), 1)]),
				g("div", null, [n[10] ||= g("span", null, "今日请求记录", -1), g("strong", ct, C(x(h) ? x(h).today_request_count ?? x(h).today_browser_count ?? "—" : "—"), 1)]),
				g("div", null, [n[11] ||= g("span", null, "今日新建线路", -1), g("strong", lt, C(x(h)?.today_route_count ?? "—"), 1)])
			]), g("div", ut, [g("div", dt, [
				g("div", {
					class: "pt-view-tabs",
					role: "tablist",
					"aria-label": "代理与流量视图",
					onKeydown: z
				}, [(r(), k(p, null, s(j, (e) => g("button", {
					key: e,
					type: "button",
					role: "tab",
					"data-proxy-view": e,
					"aria-selected": x(c) === e,
					"aria-controls": `proxy-panel-${e}`,
					tabindex: x(c) === e ? 0 : -1,
					class: m({ "is-active": x(c) === e }),
					onClick: (t) => x(i).setRecordView(e)
				}, [A(C(M[e]) + " ", 1), g("span", null, C(x(b) ? "—" : x(f)[e].total), 1)], 10, ft)), 64))], 32),
				g("div", pt, [g("span", mt, C(x(b) ? "数据暂不可用" : `${I.value.total.toLocaleString()} 条记录`), 1), l(P, {
					items: N.value,
					onRemove: x(i).removeFilter
				}, null, 8, ["items", "onRemove"])]),
				g("div", ht, [
					g("span", gt, [l(Re, {
						view: x(c),
						filters: x(d),
						state: I.value.state,
						summary: x(h),
						open: x(w) && x(T) === "all",
						onChange: n[1] ||= (e, t) => L(x(c), e, t),
						"onUpdate:open": n[2] ||= (e) => T.value = e ? "all" : null
					}, null, 8, [
						"view",
						"filters",
						"state",
						"summary",
						"open"
					])]),
					N.value.length ? (r(), k("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: n[3] ||= (...e) => x(i).resetFilters && x(i).resetFilters(...e)
					}, "清除筛选")) : u("", !0),
					g("button", {
						type: "button",
						class: "ui-link",
						"aria-label": "恢复当前列表列宽",
						onClick: R
					}, "恢复列宽"),
					g("button", {
						type: "button",
						class: "ui-button pt-refresh-btn ui-refresh-button",
						disabled: x(y),
						onClick: n[4] ||= (e) => x(i).load()
					}, C(x(y) ? "刷新中…" : "刷新"), 9, _t)
				])
			]), (r(), k(p, null, s(j, (t) => o(g("section", {
				id: `proxy-panel-${t}`,
				key: t,
				role: "tabpanel",
				"aria-label": M[t],
				"aria-hidden": x(c) !== t,
				"data-proxy-panel": t,
				class: "pt-panel"
			}, [l(qe, {
				ref_for: !0,
				ref: (e) => {
					e && (D.value[t] = e);
				},
				view: t,
				items: x(f)[t].items,
				filters: x(d),
				state: x(f)[t].state,
				summary: x(h),
				loading: x(y),
				error: x(b),
				visible: x(w) && x(a) === "records" && x(c) === t,
				"open-filter": x(T),
				"scroll-revision": x(i).scrollRevision[t],
				"facet-label": e.deps.facetLabel,
				onFilter: (e, n) => L(t, e, n),
				"onUpdate:openFilter": n[5] ||= (e) => T.value = e,
				onDetail: x(i).openDetail,
				onRetry: n[6] ||= (e) => x(i).load()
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
			]), l(F, {
				page: x(f)[t].page,
				size: x(f)[t].size,
				total: x(f)[t].total,
				busy: x(y),
				"page-sizes": [
					20,
					50,
					100
				],
				label: `${M[t]}分页`,
				"onUpdate:page": (e) => x(i).setPage(t, e),
				"onUpdate:size": (e) => x(i).setSize(t, e)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"label",
				"onUpdate:page",
				"onUpdate:size"
			])], 8, vt), [[E, x(c) === t]])), 64))])], 512), [[E, x(a) === "records"]]),
			l(Ze, {
				snapshot: x(v),
				"facet-label": e.deps.facetLabel,
				onClose: n[7] ||= (e) => x(i).closeDetail()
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
