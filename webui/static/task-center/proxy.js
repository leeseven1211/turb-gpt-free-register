import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, Q as c, S as l, Z as u, _ as d, a as f, c as p, d as m, dt as h, g, h as _, it as v, j as y, k as b, l as x, lt as S, m as C, mt as w, n as T, pt as E, s as D, t as O, tt as k, v as A, x as j, y as M } from "./_plugin-vue_export-helper-PNBfOiF6.js";
import { n as N, r as P, t as ee } from "./ListFilterSummary-BtR7cY40.js";
import { t as F } from "./ListPagination-DOgERT3m.js";
import { t as I } from "./TableState-CvomNGls.js";
import { t as L } from "./ListResult-BaaoJ6Xw.js";
import { n as R, t as z } from "./time-DOD6oyhP.js";
import { n as B } from "./pagination-Zv8HJD-5.js";
import { n as te, t as ne } from "./ColumnResizer-DEmdA7xP.js";
import { n as V, r as H } from "./client-B5R_MNgP.js";
import { r as U } from "./taskIds-BlchWwUp.js";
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
var re = {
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
	let t = W(e, ""), n = re[t];
	return n ? {
		...n,
		evidence: `${n.evidence}（${t}）`
	} : {
		label: t ? "库存异常" : "—",
		evidence: t
	};
}
function ie(e, t) {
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
function ae(e, t = !1) {
	return [
		["任务", e.operation_task_id],
		["运行", e.operation_run_id],
		...t ? [["注册 job", e.registration_job_id]] : []
	].filter(([, e]) => e != null && e !== "").map(([e, t]) => `${e} #${W(t)}`).join(" · ") || "—";
}
function oe(e, t) {
	return {
		text: ie(e, t),
		secondary: ae(e, e.operation_task_id == null || e.operation_task_id === ""),
		title: [ie(e, t), ae(e, !0)].join(" · ")
	};
}
function se(e) {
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
function ce(e) {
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
function le(e, t, n) {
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
		["状态族", ce(t.status_families)],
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
		["任务类型", ie(t, n)],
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
function ue(e) {
	let t = C(e), n = k(1), r = k(20), i = C(() => B(t.value.length, r.value)), o = C(() => (n.value - 1) * r.value), s = C(() => t.value.slice(o.value, o.value + r.value));
	return a(i, (e) => {
		n.value > e && (n.value = e);
	}), {
		inventory: t,
		page: n,
		pageSize: r,
		pageStart: o,
		visibleInventory: s
	};
}
// src/features/proxy/ProxyPool.vue?vue&type=script&setup=true&lang.ts
var de = {
	class: "pt-workspace",
	"data-proxy-module-panel": "pool"
}, fe = {
	class: "pt-summary",
	"aria-label": "代理池库存摘要"
}, pe = { "data-proxy-summary": "poolCapacity" }, me = ["data-proxy-summary"], he = {
	class: "ui-list pt-panel",
	"aria-label": "独立代理池库存"
}, ge = { class: "ui-list-toolbar pt-pool-header" }, _e = { class: "ui-list-toolbar__main" }, ve = {
	key: 0,
	role: "status"
}, ye = {
	key: 1,
	role: "status"
}, be = { class: "ui-list-toolbar__actions" }, xe = ["disabled"], Se = {
	key: 0,
	class: "pt-country-summary",
	"aria-label": "分国家代理池统计"
}, Ce = { class: "pt-country-cards" }, we = { class: "pt-country-metrics" }, Te = { key: 1 }, Ee = {
	class: "ui-table pt-table pt-pool-table",
	"data-proxy-table": "pool"
}, De = /*#__PURE__*/ O(/* @__PURE__ */ n({
	__name: "ProxyPool",
	props: {
		pool: {},
		loading: { type: Boolean }
	},
	emits: ["refresh"],
	setup(e, { emit: t }) {
		let n = e, o = t, c = C(() => n.pool?.counts ?? {}), f = C(() => n.pool?.country_pools ?? []), { inventory: p, page: v, pageSize: y, pageStart: b, visibleInventory: x } = ue(() => n.pool?.items ?? []), T = k(null);
		a([v, y], () => {
			T.value && (T.value.scrollTop = 0);
		});
		let E = C(() => `${[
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
		], O = [
			["ready", "可领取"],
			["fetching", "补货中"],
			["checking", "复检中"],
			["leased", "独占使用"],
			["shared", "共享使用"],
			["rotation_wait", "等待轮换"],
			["quarantine", "故障隔离"]
		], P = (e) => q(e) ?? "—";
		return (t, n) => (r(), A("div", de, [_("div", fe, [_("div", null, [n[3] ||= _("span", null, "代理池容量", -1), _("strong", pe, w(e.pool ? E.value : "—"), 1)]), (r(), A(m, null, s(D, ([t, n, r]) => _("div", { key: t }, [_("span", null, w(r), 1), _("strong", { "data-proxy-summary": t }, w(e.pool ? c.value[n] || 0 : "—"), 9, me)])), 64))]), _("section", he, [
			_("header", ge, [_("div", _e, [n[4] ||= _("h3", null, "代理池库存", -1), e.pool ? (r(), A("span", ve, [
				j("快照包含最近 " + w(S(p).length) + " 条库存 · 最小可用 " + w(e.pool.policy.min_ready || 0) + " · 本进程等待 " + w(e.pool.waiting_local || 0) + " / 维护线程 " + w(e.pool.workers_local || 0), 1),
				f.value.length ? (r(), A(m, { key: 0 }, [j(" · 分国家 " + w(f.value.length) + " 组", 1)], 64)) : d("", !0),
				e.pool.capacity_warning ? (r(), A(m, { key: 1 }, [j(" · " + w(e.pool.capacity_warning), 1)], 64)) : d("", !0)
			])) : (r(), A("span", ye, w(e.loading ? "正在加载代理池库存" : "代理池快照暂不可用"), 1))]), _("div", be, [_("button", {
				type: "button",
				class: "ui-button ui-refresh-button",
				disabled: e.loading,
				onClick: n[0] ||= (e) => o("refresh")
			}, w(e.loading ? "刷新中…" : "刷新"), 9, xe)])]),
			f.value.length ? (r(), A("div", Se, [n[5] ||= _("strong", null, "分国家库存", -1), _("div", Ce, [(r(!0), A(m, null, s(f.value, (e, t) => (r(), A("div", {
				key: String(e.provider) + ":" + String(e.region) + ":" + t,
				class: "pt-country-card"
			}, [
				l(N, {
					text: S(W)(e.region || e.country, "未标注"),
					secondary: S(W)(e.provider, "未标注")
				}, null, 8, ["text", "secondary"]),
				_("div", we, [(r(), A(m, null, s(O, ([t, n]) => _("span", {
					key: t,
					class: h(["pt-country-metric", {
						"is-nonzero": Number(S(G)(e.counts)[t]) > 0,
						"is-warn": t === "quarantine" && Number(S(G)(e.counts)[t]) > 0
					}])
				}, w(n) + " " + w(P(S(G)(e.counts)[t])), 3)), 64))]),
				_("small", null, "等待 " + w(P(e.waiting_local)) + " · 目标 " + w(P(e.target_ready)), 1),
				e.last_supply_error ? (r(), g(L, {
					key: 0,
					label: S(Z)(e.last_supply_error).label,
					title: S(Z)(e.last_supply_error).evidence,
					tone: "warning"
				}, {
					details: i(() => [j(w(S(Z)(e.last_supply_error).evidence), 1)]),
					_: 2
				}, 1032, ["label", "title"])) : d("", !0),
				e.last_supply_error && Number(e.retry_after_seconds) ? (r(), A("small", Te, w(e.retry_after_seconds) + " 秒后补货", 1)) : d("", !0)
			]))), 128))])])) : d("", !0),
			_("div", {
				ref_key: "tableScroll",
				ref: T,
				class: "ui-table-scroll pt-table-scroll",
				tabindex: "0",
				"aria-label": "代理池库存，可横向滚动"
			}, [_("table", Ee, [_("thead", null, [_("tr", null, [(r(), A(m, null, s([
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
			}, w(e), 1)), 64))])]), _("tbody", null, [(r(!0), A(m, null, s(S(x), (e, t) => (r(), A("tr", { key: String(e.resource_id || S(b) + t) }, [
				_("td", null, [l(N, { text: S(W)(e.resource_id) }, null, 8, ["text"])]),
				_("td", null, [l(L, {
					label: S(X)(e.state).label,
					title: S(X)(e.state).title,
					tone: S(X)(e.state).tone
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				_("td", null, [l(N, {
					text: S(W)(e.provider),
					secondary: S(W)(e.region)
				}, null, 8, ["text", "secondary"])]),
				_("td", null, [l(N, { text: S(W)(e.endpoint) }, null, 8, ["text"])]),
				_("td", null, [l(N, { text: S(W)(e.exit_ip) }, null, 8, ["text"])]),
				_("td", null, [l(N, {
					text: `校验 ${S(R)(e.checked_at)}`,
					secondary: `到期 ${S(R)(e.expires_at)}`
				}, null, 8, ["text", "secondary"])]),
				_("td", null, [l(L, {
					label: S(Z)(e.last_error_code).label,
					title: S(Z)(e.last_error_code).evidence,
					tone: e.last_error_code ? "warning" : "neutral"
				}, M({ _: 2 }, [e.last_error_code ? {
					name: "details",
					fn: i(() => [j(w(S(Z)(e.last_error_code).evidence), 1)]),
					key: "0"
				} : void 0]), 1032, [
					"label",
					"title",
					"tone"
				])])
			]))), 128)), S(p).length ? d("", !0) : (r(), g(I, {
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
			e.pool ? (r(), g(F, {
				key: 1,
				page: S(v),
				"onUpdate:page": n[1] ||= (e) => u(v) ? v.value = e : null,
				size: S(y),
				"onUpdate:size": n[2] ||= (e) => u(y) ? y.value = e : null,
				total: S(p).length,
				class: "pt-pool-pagination",
				label: "代理池库存分页"
			}, null, 8, [
				"page",
				"size",
				"total"
			])) : d("", !0)
		])]));
	}
}), [["__scopeId", "data-v-ab133a4d"]]), Q = {
	search: "搜索",
	state: "状态",
	purpose: "用途",
	window: "时间"
}, Oe = [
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
], ke = [
	"pending",
	"leased",
	"shared_pending",
	"shared_leased",
	"pool_leased"
];
function Ae(e, t, n, r) {
	if (e === "window") return Oe;
	let i = e === "purpose" ? n?.purposes ?? [] : t === "traffic" ? ["available"] : (n?.lease_states ?? []).filter((e) => t === "current" ? ke.includes(e) : !ke.includes(e)), a = [...new Set(i.filter((e) => typeof e == "string" && e !== "all"))];
	return r && r !== "all" && !a.includes(r) && a.push(r), [{
		value: "all",
		label: e === "state" ? "全部状态" : "全部用途"
	}, ...a.map((t) => ({
		value: t,
		label: e === "state" ? X(t).label : t
	}))];
}
function je(e, t) {
	let n = [], r = (e, t, r) => n.push({
		key: e,
		label: `${t}：${r}`,
		title: `${t}：${r}`,
		removeLabel: `清除${t}筛选`
	});
	e.search && r("search", "搜索", e.search), e.window !== "all" && r("window", "时间", Oe.find((t) => t.value === e.window)?.label || e.window), e.purpose !== "all" && r("purpose", "用途", e.purpose);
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
var Me = { class: "pt-filter-fields" }, Ne = {
	key: 0,
	class: "pt-filter-field"
}, Pe = ["value"], Fe = {
	key: 1,
	class: "pt-filter-field"
}, Ie = ["value", "placeholder"], Le = ["aria-label"], Re = [
	"data-proxy-filter-option",
	"aria-pressed",
	"onClick"
], ze = { class: "list-filter-actions" }, Be = ["disabled"], Ve = /* @__PURE__ */ n({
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
		let n = e, a = t, c = k("search"), l = C(() => [
			"search",
			"state",
			...n.view === "traffic" ? [] : ["purpose"],
			"window"
		]), u = C(() => n.column ?? (l.value.includes(c.value) ? c.value : "search")), h = C(() => u.value === "state" ? n.state : n.filters[u.value]), v = C(() => n.column ? h.value !== (u.value === "search" ? "" : "all") : l.value.some((e) => (e === "state" ? n.state : n.filters[e]) !== (e === "search" ? "" : "all")));
		function y(e) {
			a("change", u.value, e), u.value !== "search" && a("update:open", !1);
		}
		function b() {
			a("change", u.value, u.value === "search" ? "" : "all"), a("update:open", !1);
		}
		return (t, n) => (r(), g(P, {
			label: e.column ? S(Q)[e.column] : "代理记录",
			"trigger-label": e.triggerLabel || (e.column ? S(Q)[e.column] : "筛选"),
			active: v.value,
			summary: h.value,
			open: e.open,
			"onUpdate:open": n[4] ||= (e) => a("update:open", e)
		}, {
			default: i(() => [_("div", Me, [
				e.column ? d("", !0) : (r(), A("label", Ne, [n[5] ||= j("筛选列", -1), o(_("select", {
					"onUpdate:modelValue": n[0] ||= (e) => c.value = e,
					"aria-label": "选择代理记录筛选列"
				}, [(r(!0), A(m, null, s(l.value, (e) => (r(), A("option", {
					key: e,
					value: e
				}, w(S(Q)[e]), 9, Pe))), 128))], 512), [[f, c.value]])])),
				u.value === "search" ? (r(), A("label", Fe, [n[6] ||= j("搜索", -1), _("input", {
					value: h.value,
					type: "search",
					placeholder: e.view === "traffic" ? "来源、方法或关联 ID" : "账号、任务、租约或 IP",
					"aria-label": "搜索代理记录",
					autocomplete: "off",
					onInput: n[1] ||= (e) => y(e.target.value),
					onKeydown: n[2] ||= p(x((e) => a("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, Ie)])) : (r(), A("div", {
					key: 2,
					class: "pt-filter-options",
					role: "group",
					"aria-label": S(Q)[u.value]
				}, [(r(!0), A(m, null, s(S(Ae)(u.value, e.view, e.summary, h.value), (e) => (r(), A("button", {
					key: e.value,
					type: "button",
					"data-proxy-filter-option": e.value,
					"aria-pressed": e.value === h.value,
					onClick: (t) => y(e.value)
				}, w(e.label), 9, Re))), 128))], 8, Le)),
				_("div", ze, [_("button", {
					type: "button",
					disabled: h.value === (u.value === "search" ? "" : "all"),
					onClick: b
				}, " 清除此列", 8, Be), _("button", {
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
}), He = ["aria-label", "aria-busy"], Ue = ["data-proxy-table"], We = { class: "ui-sr-only" }, Ge = { key: 1 }, Ke = ["onClick"], qe = { key: 1 }, Je = ["onClick"], Ye = { key: 1 }, Xe = /* @__PURE__ */ n({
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
		let o = e, c = i, u = {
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
		}[o.view], p = te({
			defaults: u[o.view],
			storageKey: "gpt_console_table_widths_" + f,
			totalStorageKey: "gpt_console_table_total_" + f,
			min: 28,
			max: 2e3
		}), h = k(), v = o.scrollRevision;
		a(() => [o.items, o.scrollRevision], async () => {
			o.scrollRevision !== v && (v = o.scrollRevision, await t(), h.value && (h.value.scrollTop = 0));
		});
		let y = C(() => o.view === "traffic" ? [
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
		]), x = C(() => ({
			current: "当前租约",
			history: "线路历史",
			traffic: "请求流量"
		})[o.view]);
		function T(e) {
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
		return n({ resetColumns: p.resetColumns }), (t, n) => (r(), A("div", {
			ref_key: "scroll",
			ref: h,
			class: "ui-table-scroll pt-table-scroll",
			tabindex: "0",
			"aria-label": `${x.value}列表，可横向滚动`,
			"aria-busy": e.loading
		}, [_("table", {
			class: "ui-table ui-table--sticky-end pt-table pt-records-table",
			"data-proxy-table": e.view,
			style: E({ "--ui-table-width": `${S(p).total.value}px` })
		}, [
			_("caption", We, w(x.value), 1),
			_("colgroup", null, [(r(!0), A(m, null, s(S(p).widths.value, (e, t) => (r(), A("col", {
				key: t,
				style: E({ width: `${e}px` })
			}, null, 4))), 128))]),
			_("thead", null, [_("tr", null, [(r(!0), A(m, null, s(y.value, (t, i) => (r(), A("th", {
				key: t.label,
				scope: "col"
			}, [t.filter ? (r(), g(Ve, {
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
			])) : (r(), A("span", Ge, w(t.label), 1)), i < y.value.length - 1 ? (r(), g(ne, {
				key: 2,
				label: t.label,
				onStart: (e) => S(p).resize(i, e),
				onNudge: (e) => S(p).resizeWithKeyboard(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : d("", !0)]))), 128))])]),
			_("tbody", null, [(r(!0), A(m, null, s(e.items, (t, n) => (r(), A("tr", { key: `${e.view}:${t.id ?? n}` }, [e.view === "traffic" ? (r(), A(m, { key: 0 }, [
				_("td", null, [l(N, { text: S(W)(t.source) }, null, 8, ["text"])]),
				_("td", null, [l(N, { text: S(W)(t.method) }, null, 8, ["text"])]),
				_("td", null, [l(L, {
					label: S(se)(t).text === "未采集" ? "未采集" : "可观测",
					title: S(W)(t.availability),
					tone: S(se)(t).text === "未采集" ? "neutral" : "success"
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				_("td", null, [l(N, b({ ref_for: !0 }, S(se)(t)), null, 16)]),
				_("td", null, [l(N, {
					text: [
						t.request_count,
						t.failed_count,
						t.unfinished_count,
						t.unknown_count
					].map((e) => S(q)(e) ?? "—").join(" / "),
					title: "请求 / 失败 / 未完成 / 未知"
				}, null, 8, ["text"])]),
				_("td", null, [l(N, b({ ref_for: !0 }, S(oe)(t, e.facetLabel)), null, 16)]),
				_("td", null, [l(N, b({ ref_for: !0 }, S(z)(t.started_at), { title: S(R)(t.started_at) }), null, 16, ["title"])]),
				_("td", null, [t.id == null ? (r(), A("span", qe, "—")) : (r(), A("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					"data-proxy-detail": "traffic",
					"aria-label": "查看请求流量详情",
					onClick: (e) => D(t, e)
				}, " 详情", 8, Ke))])
			], 64)) : (r(), A(m, { key: 1 }, [
				_("td", null, [l(N, {
					text: S(W)(t.lease_id, "未提供租约 ID"),
					secondary: S(W)(t.provider)
				}, null, 8, ["text", "secondary"])]),
				_("td", null, [l(N, { text: S(W)(t.exit_ip) }, null, 8, ["text"])]),
				_("td", null, [l(L, {
					label: S(X)(t.state).label,
					title: S(X)(t.state).title,
					tone: S(X)(t.state).tone
				}, null, 8, [
					"label",
					"title",
					"tone"
				])]),
				_("td", null, [l(N, { text: S(W)(t.account_id) }, null, 8, ["text"])]),
				_("td", null, [l(N, { text: S(W)(t.purpose) }, null, 8, ["text"])]),
				_("td", null, [l(N, { text: S(ae)(t, e.view === "history") }, null, 8, ["text"])]),
				e.view === "current" ? (r(), A(m, { key: 0 }, [_("td", null, [l(N, { text: S(W)(t.route_attempt_no) }, null, 8, ["text"])]), _("td", null, [l(N, b({ ref_for: !0 }, T(t)), null, 16)])], 64)) : (r(), A(m, { key: 1 }, [_("td", null, [l(N, b({ ref_for: !0 }, T(t)), null, 16)]), _("td", null, [t.id == null ? (r(), A("span", Ye, "—")) : (r(), A("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					"data-proxy-detail": "history",
					"aria-label": "查看线路历史详情",
					onClick: (e) => D(t, e)
				}, " 详情", 8, Je))])], 64))
			], 64))]))), 128)), e.items.length ? d("", !0) : (r(), g(I, {
				key: 0,
				colspan: 8,
				loading: e.loading,
				error: e.error,
				"loading-title": `正在加载${x.value}`,
				"loading-text": "正在同步代理与流量 API",
				"error-title": "代理与流量数据暂不可用",
				title: `暂无${x.value}`,
				text: "当前没有可显示的持久化记录。",
				"retry-label": "重新加载",
				onRetry: n[1] ||= (e) => c("retry")
			}, null, 8, [
				"loading",
				"error",
				"loading-title",
				"title"
			]))])
		], 12, Ue)], 8, He));
	}
}), Ze = { class: "pt-detail-head" }, Qe = { id: "proxyTrafficDetailTitle" }, $e = { class: "pt-detail-fields" }, et = /* @__PURE__ */ n({
	__name: "ProxyDetail",
	props: {
		snapshot: {},
		facetLabel: { type: Function }
	},
	emits: ["close"],
	setup(e, { emit: n }) {
		let i = e, o = n, c = k(), l = k(), u = C(() => i.snapshot ? le(i.snapshot.view, i.snapshot.row, i.facetLabel) : []), d = null, f = !1;
		function p() {
			d !== null && (document.body.style.overflow = d, d = null);
		}
		return a(() => i.snapshot, async (e) => {
			await t(), f || (e ? c.value?.open || (d = document.body.style.overflow, document.body.style.overflow = "hidden", c.value?.showModal(), c.value?.scrollTo?.({ top: 0 }), l.value?.focus({ preventScroll: !0 })) : (c.value?.close(), p()));
		}, { immediate: !0 }), y(() => {
			f = !0, c.value?.close(), p();
		}), (t, n) => (r(), A("dialog", {
			ref_key: "dialog",
			ref: c,
			class: "pt-detail-dialog",
			"aria-labelledby": "proxyTrafficDetailTitle",
			onCancel: n[1] ||= x((e) => o("close"), ["prevent"]),
			onClick: n[2] ||= x((e) => o("close"), ["self"]),
			onClose: n[3] ||= (t) => e.snapshot && o("close")
		}, [_("div", Ze, [_("h3", Qe, w(e.snapshot?.view === "history" ? "线路历史详情" : "请求流量详情"), 1), _("button", {
			ref_key: "closeButton",
			ref: l,
			type: "button",
			class: "pt-button",
			"data-proxy-close-detail": "",
			"aria-label": "关闭详情",
			onClick: n[0] ||= (e) => o("close")
		}, " 关闭 ", 512)]), _("dl", $e, [(r(!0), A(m, null, s(u.value, (e, t) => (r(), A("div", { key: `${t}:${e.label}` }, [_("dt", null, w(e.label), 1), _("dd", null, w(e.value), 1)]))), 128))])], 544));
	}
}), tt = {
	current: "/api/proxy-traffic/current",
	history: "/api/proxy-traffic/history",
	traffic: "/api/proxy-traffic/traffic"
};
function nt(e, t) {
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
function rt() {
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
			return nt(e, await H(tt[e] + "?" + r, { signal: n }, U));
		},
		async summary(e) {
			let t = await H("/api/proxy-traffic/summary", { signal: e });
			if (t?.ok !== !0 || !Number.isFinite(Number(t.total_bytes)) || !Number.isFinite(Number(t.today_bytes))) throw Error("流量统计接口响应无效");
			return t;
		},
		async pool(e) {
			try {
				let t = await H("/api/proxy-pool", { signal: e });
				return t?.ok === !0 && t.policy && t.counts && typeof t.counts == "object" ? {
					...t,
					items: Array.isArray(t.items) ? t.items : [],
					country_pools: Array.isArray(t.country_pools) ? t.country_pools : []
				} : null;
			} catch (e) {
				if (V(e)) throw e;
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
], it = () => ({
	page: 1,
	size: 20,
	total: 0,
	state: "all",
	items: [],
	aggregate: void 0
});
function at(n = {}) {
	let r = n.api ?? rt(), i = k(!1), a = k(n.view ?? "pool"), o = k("current"), s = e({
		window: "all",
		purpose: "all",
		search: ""
	}), l = e({
		current: it(),
		history: it(),
		traffic: it()
	}), u = v(null), d = v(null), f = v(null), p = k(!1), m = k(""), h = k(null), g = e({
		current: 0,
		history: 0,
		traffic: 0
	}), _ = k(!document.hidden), y = C(() => i.value && _.value), b = 0, x = 0, S = !1, w = null, T, E, D = null, O = !1, A = /* @__PURE__ */ new Set(), j = () => !S && i.value && !document.hidden;
	function M() {
		b++, x++, w?.abort(), w = null, clearTimeout(T), clearTimeout(E), T = E = void 0, D = null, p.value = !1;
	}
	function N() {
		clearTimeout(E), j() && (E = setTimeout(() => {
			E = void 0, R(null, !0);
		}, 3e4));
	}
	function P(e = null, n = 0, r = !1) {
		e || (O = !0), M();
		let i = x;
		if (!j()) return;
		let a = () => {
			T = void 0, i === x && j() && R(e, r);
		};
		n ? T = setTimeout(a, n) : t(a);
	}
	function ee(e) {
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
	async function F(e, t, n) {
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
	function I(e, t) {
		Object.assign(l[e], {
			items: t.result.items,
			total: t.result.total,
			page: t.page,
			aggregate: t.result.aggregate
		});
	}
	let L = k(!1);
	async function R(e = null, t = !1) {
		if (!j()) return;
		let i = !e || !u.value || O, a = i || d.value === null, o = i ? $ : $.filter((t) => t === e || A.has(t)), s = Object.fromEntries(o.map((e) => [e, ee(e)])), c = JSON.stringify([i, s]), f = t && L.value;
		if (D?.key === c) return f || (p.value = !0), D.promise;
		M(), i && (O = !0);
		let h = b, _ = new AbortController();
		w = _, f || (p.value = !0);
		let v = (async () => {
			try {
				let e = a ? r.pool(_.signal).catch((e) => {
					if (V(e)) throw e;
					return null;
				}) : null, [t, c, l] = await Promise.all([
					Promise.all(o.map(async (e) => ({
						name: e,
						...await F(e, s[e], _.signal)
					}))),
					i ? r.summary(_.signal) : null,
					e
				]);
				if (h !== b || !j()) return;
				t.forEach((e) => {
					I(e.name, e), A.delete(e.name) && g[e.name]++;
				}), i && (c && (u.value = c), O = !1), a && (d.value = l), m.value = "", L.value = !0, n.onReady?.();
			} catch (e) {
				if (h !== b || !j() || V(e)) return;
				f || (o.forEach((e) => {
					l[e].items = [], l[e].total = 0;
				}), i && (u.value = null, d.value = null), L.value = !1), m.value = e instanceof Error ? e.message : String(e);
			} finally {
				h === b && (p.value = !1, w = null, D = null, N());
			}
		})();
		return D = {
			key: c,
			promise: v
		}, v;
	}
	function z(e = {}) {
		let n = f.value?.opener;
		f.value = null, e.restoreFocus !== !1 && n?.isConnected && t(() => n.focus({ preventScroll: !0 }));
	}
	function B(e) {
		S || i.value === e || (i.value = e, e ? P(null, 0, !0) : (M(), h.value = null, z({ restoreFocus: !1 })));
	}
	function te(e) {
		!S && ["pool", "records"].includes(e) && a.value !== e && (a.value = e, h.value = null, z({ restoreFocus: !1 }));
	}
	function ne(e) {
		!S && $.includes(e) && o.value !== e && (o.value = e, h.value = null, z({ restoreFocus: !1 }));
	}
	function H(e) {
		let t = Object.keys(e).filter((t) => e[t] !== void 0 && e[t] !== s[t]);
		t.length && !S && (t.forEach((t) => {
			s[t] = e[t];
		}), L.value = !1, $.forEach((e) => {
			l[e].page = 1, A.add(e);
		}), P(null, t.every((e) => e === "search") ? 260 : 0));
	}
	function U(e, t) {
		S || l[e].state === t || (L.value = !1, l[e].state = t, l[e].page = 1, A.add(e), P(e));
	}
	function W(e, t) {
		if (S || !Number.isFinite(t)) return;
		let n = l[e], r = Math.min(Math.max(1, Math.ceil(n.total / n.size)), Math.max(1, Math.floor(t)));
		r !== n.page && (L.value = !1, n.page = r, A.add(e), P(e));
	}
	function G(e, t) {
		!S && [
			20,
			50,
			100
		].includes(t) && l[e].size !== t && (L.value = !1, l[e].size = t, l[e].page = 1, A.add(e), P(e));
	}
	function K() {
		L.value = !1, Object.assign(s, {
			window: "all",
			purpose: "all",
			search: ""
		}), $.forEach((e) => {
			l[e].state = "all", l[e].page = 1, A.add(e);
		}), P();
	}
	function q(e) {
		e.startsWith("state:") ? U(e.slice(6), "all") : e === "search" ? H({ search: "" }) : (e === "window" || e === "purpose") && H({ [e]: "all" });
	}
	function J(e, t, n = null) {
		!S && j() && (f.value = {
			view: e,
			row: JSON.parse(JSON.stringify(t)),
			opener: n
		});
	}
	function Y() {
		_.value = !document.hidden, document.hidden ? (M(), h.value = null, z({ restoreFocus: !1 })) : i.value && P(null, 0, !0);
	}
	document.addEventListener("visibilitychange", Y);
	function X() {
		S || (S = !0, M(), z({ restoreFocus: !1 }), document.removeEventListener("visibilitychange", Y));
	}
	return c(X), n.visible && B(!0), {
		visible: i,
		active: y,
		documentVisible: _,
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
		load: R,
		setVisible: B,
		setView: te,
		setRecordView: ne,
		updateFilters: H,
		setState: U,
		setPage: W,
		setSize: G,
		resetFilters: K,
		removeFilter: q,
		openDetail: J,
		closeDetail: z,
		dispose: X
	};
}
// src/features/proxy/ProxyTrafficPage.vue?vue&type=script&setup=true&lang.ts
var ot = {
	class: "pt-root",
	"data-proxy-vue": ""
}, st = {
	class: "pt-workspace",
	"data-proxy-module-panel": "records"
}, ct = {
	class: "pt-summary",
	"aria-label": "租约与流量摘要"
}, lt = { "data-proxy-summary": "totalBytes" }, ut = { "data-proxy-summary": "todayBytes" }, dt = { "data-proxy-summary": "todayRequestCount" }, ft = { "data-proxy-summary": "todayRouteCount" }, pt = { class: "ui-list pt-records-sheet" }, mt = { class: "ui-list-toolbar pt-toolbar" }, ht = [
	"data-proxy-view",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], gt = { class: "ui-list-toolbar__main pt-toolbar-main" }, _t = {
	class: "ui-list-count pt-count",
	role: "status"
}, vt = { class: "ui-list-toolbar__actions pt-toolbar-actions" }, yt = { class: "pt-mobile-filter" }, bt = ["disabled"], xt = [
	"id",
	"aria-label",
	"aria-hidden",
	"data-proxy-panel"
], St = /* @__PURE__ */ n({
	__name: "ProxyTrafficPage",
	props: { deps: {} },
	setup(e, { expose: t }) {
		let n = e, i = at(n.deps), { view: a, recordView: c, filters: u, pages: f, summary: p, pool: g, detail: v, loading: y, error: b, active: x, openFilter: T } = i, E = k({}), O = [
			"current",
			"history",
			"traffic"
		], M = {
			current: "当前租约",
			history: "线路历史",
			traffic: "请求流量"
		}, N = C(() => je(u, {
			current: f.current.state,
			history: f.history.state,
			traffic: f.traffic.state
		})), P = C(() => f[c.value]);
		function I(e, t, n) {
			t === "state" ? i.setState(e, n) : i.updateFilters({ [t]: n });
		}
		function L() {
			E.value[c.value]?.resetColumns(), n.deps.notify?.("已恢复默认列宽");
		}
		function R(e) {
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
		}), (t, n) => (r(), A("div", ot, [
			o(l(De, {
				pool: S(g),
				loading: S(y),
				onRefresh: n[0] ||= (e) => S(i).load()
			}, null, 8, ["pool", "loading"]), [[D, S(a) === "pool"]]),
			o(_("div", st, [_("div", ct, [
				_("div", null, [n[8] ||= _("span", null, "累计可观测流量", -1), _("strong", lt, w(S(p) ? S(J)(S(p).total_bytes) : "—"), 1)]),
				_("div", null, [n[9] ||= _("span", null, "今日可观测流量", -1), _("strong", ut, w(S(p) ? S(J)(S(p).today_bytes) : "—"), 1)]),
				_("div", null, [n[10] ||= _("span", null, "今日请求记录", -1), _("strong", dt, w(S(p) ? S(p).today_request_count ?? S(p).today_browser_count ?? "—" : "—"), 1)]),
				_("div", null, [n[11] ||= _("span", null, "今日新建线路", -1), _("strong", ft, w(S(p)?.today_route_count ?? "—"), 1)])
			]), _("div", pt, [_("div", mt, [
				_("div", {
					class: "pt-view-tabs",
					role: "tablist",
					"aria-label": "代理与流量视图",
					onKeydown: R
				}, [(r(), A(m, null, s(O, (e) => _("button", {
					key: e,
					type: "button",
					role: "tab",
					"data-proxy-view": e,
					"aria-selected": S(c) === e,
					"aria-controls": `proxy-panel-${e}`,
					tabindex: S(c) === e ? 0 : -1,
					class: h({ "is-active": S(c) === e }),
					onClick: (t) => S(i).setRecordView(e)
				}, [j(w(M[e]) + " ", 1), _("span", null, w(S(b) ? "—" : S(f)[e].total), 1)], 10, ht)), 64))], 32),
				_("div", gt, [_("span", _t, w(S(b) ? "数据暂不可用" : `${P.value.total.toLocaleString()} 条记录`), 1), l(ee, {
					items: N.value,
					onRemove: S(i).removeFilter
				}, null, 8, ["items", "onRemove"])]),
				_("div", vt, [
					_("span", yt, [l(Ve, {
						view: S(c),
						filters: S(u),
						state: P.value.state,
						summary: S(p),
						open: S(x) && S(T) === "all",
						onChange: n[1] ||= (e, t) => I(S(c), e, t),
						"onUpdate:open": n[2] ||= (e) => T.value = e ? "all" : null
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
						onClick: n[3] ||= (...e) => S(i).resetFilters && S(i).resetFilters(...e)
					}, "清除筛选")) : d("", !0),
					_("button", {
						type: "button",
						class: "ui-link",
						"aria-label": "恢复当前列表列宽",
						onClick: L
					}, "恢复列宽"),
					_("button", {
						type: "button",
						class: "ui-button pt-refresh-btn ui-refresh-button",
						disabled: S(y),
						onClick: n[4] ||= (e) => S(i).load()
					}, w(S(y) ? "刷新中…" : "刷新"), 9, bt)
				])
			]), (r(), A(m, null, s(O, (t) => o(_("section", {
				id: `proxy-panel-${t}`,
				key: t,
				role: "tabpanel",
				"aria-label": M[t],
				"aria-hidden": S(c) !== t,
				"data-proxy-panel": t,
				class: "pt-panel"
			}, [l(Xe, {
				ref_for: !0,
				ref: (e) => {
					e && (E.value[t] = e);
				},
				view: t,
				items: S(f)[t].items,
				filters: S(u),
				state: S(f)[t].state,
				summary: S(p),
				loading: S(y),
				error: S(b),
				visible: S(x) && S(a) === "records" && S(c) === t,
				"open-filter": S(T),
				"scroll-revision": S(i).scrollRevision[t],
				"facet-label": e.deps.facetLabel,
				onFilter: (e, n) => I(t, e, n),
				"onUpdate:openFilter": n[5] ||= (e) => T.value = e,
				onDetail: S(i).openDetail,
				onRetry: n[6] ||= (e) => S(i).load()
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
				page: S(f)[t].page,
				size: S(f)[t].size,
				total: S(f)[t].total,
				busy: S(y),
				"page-sizes": [
					20,
					50,
					100
				],
				label: `${M[t]}分页`,
				"onUpdate:page": (e) => S(i).setPage(t, e),
				"onUpdate:size": (e) => S(i).setSize(t, e)
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"label",
				"onUpdate:page",
				"onUpdate:size"
			])], 8, xt), [[D, S(c) === t]])), 64))])], 512), [[D, S(a) === "records"]]),
			l(et, {
				snapshot: S(v),
				"facet-label": e.deps.facetLabel,
				onClose: n[7] ||= (e) => S(i).closeDetail()
			}, null, 8, ["snapshot", "facet-label"])
		]));
	}
});
// src/proxy.ts
function Ct(e, t = {}) {
	let n = T(St, { deps: t }), r = n.mount(e);
	return {
		load: r.load,
		setVisible: r.setVisible,
		setView: r.setView,
		closeDetail: r.closeDetail,
		destroy: () => n.unmount()
	};
}
export { Ct as mountProxyTraffic };
