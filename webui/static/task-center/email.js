import { $ as e, C as t, F as n, G as r, H as i, L as a, R as o, S as s, Z as c, _ as l, c as u, d, dt as f, g as p, h as m, j as h, k as g, l as _, lt as v, m as y, mt as b, n as x, pt as S, tt as C, v as w, x as T } from "./_plugin-vue_export-helper-PNBfOiF6.js";
import { n as E, t as D } from "./pagination-Zv8HJD-5.js";
import { n as O, r as k, t as A } from "./client-B5R_MNgP.js";
import { a as j, i as M, r as N, t as P } from "./bulkMutations-3wwPI3-H.js";
import { t as F } from "./ListPagination-DOgERT3m.js";
import { n as I, r as ee, t as L } from "./ListFilterSummary-BtR7cY40.js";
import { n as te, t as R } from "./ColumnResizer-DEmdA7xP.js";
import { t as z } from "./ListToolbar-ls-JFm5z.js";
import { t as B } from "./ListResult-BaaoJ6Xw.js";
import { t as V } from "./TableState-CvomNGls.js";
import { i as ne, n as H, r as re, t as ie } from "./PopoverTrigger-BpiHNojf.js";
import { n as ae, t as oe } from "./time-DOD6oyhP.js";
import { t as se } from "./useNativeDialog-B9Yd_dZw.js";
import { r as ce } from "./taskIds-BlchWwUp.js";
// src/features/email/presentation.ts
var U = {
	all: "全部邮箱池",
	outlook: "Outlook",
	generic_api: "通用 API",
	cloudflare_domain: "域名邮箱",
	icloud_hide: "iCloud 隐藏邮箱",
	email_butler: "Butler 本地邮箱"
}, W = {
	available: "可用",
	used: "已用",
	pending_sync: "导入处理中",
	tombstone: "本地已删除",
	replaced: "换绑后邮箱",
	failed: "失败",
	disabled: "已停用"
}, G = {
	available: "待领取",
	pending_sync: "导入处理中",
	tombstone: "本地已删除",
	used_unbound: "已领取未确认",
	bound: "已绑定账号",
	replaced: "已换绑旧邮箱",
	account_deleted: "历史账号已删除",
	registered_unbound: "历史注册无本地账号",
	failed: "失败",
	disabled: "已停用"
}, K = (e) => ({
	source: e.source,
	email: e.email
}), q = (e) => `${e.source}|${e.email}`, J = (e) => e instanceof Error ? e.message : String(e);
function le(e, t = 10) {
	let n = Array.from(e);
	return n.length > t ? n.slice(0, t - 1).join("") + "…" : e;
}
function Y(e) {
	let t = e.resource_meta || {};
	if (e.source === "outlook") {
		let e = [
			["password", "密码"],
			["client_id", "Client ID"],
			["refresh_token", "Refresh Token"]
		];
		return {
			text: `${e.filter(([e]) => t[e]).length}/3 已配置`,
			detail: e.map(([e, n]) => `${n}：${t[e] ? "已配置" : "缺少"}`).join("；")
		};
	}
	return e.source === "generic_api" ? {
		text: t.code_url ? "取码地址已配置" : "缺少取码地址",
		detail: "地址仅在按需复制时读取"
	} : e.source === "icloud_hide" ? {
		text: "Apple 别名",
		detail: e.remote_active === !0 ? "远程已激活" : e.remote_active === !1 ? "远程未激活" : "远程状态未知"
	} : e.source === "email_butler" ? {
		text: "Butler 收码连接",
		detail: "使用导入时保存的收码设置"
	} : {
		text: "运行时配置",
		detail: "由来源服务管理"
	};
}
function ue(e) {
	return {
		service_fact_sync_pending: "导入处理中",
		registration_confirmed: "注册成功保护",
		registration_result_unverified: "注册结果未确认",
		local_email_conflict: "邮箱占用冲突",
		lease_expired: "租约已到期",
		lease_released: "租约已退还",
		lease_revoked: "租约已收回",
		lease_not_found: "原租约缺失",
		request_unknown: "回执未确认",
		request_timeout: "请求超时",
		transport_error: "连接异常"
	}[e.error_code || e.reason_code || e.disabled_reason_code || ""] || (e.service_sync_error ? "处理异常" : e.note ? "备注记录" : e.disabled_reason ? "停用原因" : "—");
}
// src/features/email/readScope.ts
function de(e, t) {
	let n = !1, r = !1, i = 0, a, o, s = () => n && !document.hidden && !r;
	function c() {
		i++, a?.abort(), a = void 0, clearTimeout(o), o = void 0, e.loading = !1;
	}
	async function l() {
		if (c(), !s()) return;
		let n = i;
		a = new AbortController();
		let r = a.signal, o = () => n === i && s();
		e.loading = !0;
		try {
			await t(r, o), o() && (e.error = "");
		} catch (t) {
			o() && !O(t) && (e.error = J(t));
		} finally {
			o() && (e.loading = !1, a = void 0);
		}
	}
	function u(e = 0) {
		if (c(), !s()) return;
		let t = i, n = () => {
			t === i && s() && l();
		};
		e ? o = setTimeout(n, e) : queueMicrotask(n);
	}
	return {
		refresh: l,
		schedule: u,
		invalidate: c,
		setActive(e) {
			e === n || r || (n = e, e ? l() : c());
		},
		dispose() {
			r = !0, c();
		}
	};
}
// src/features/email/useEmailInventory.ts
var fe = {
	source: "all",
	q: "",
	status: "",
	usedDate: "",
	usage: ""
};
function pe(t, n) {
	let r = e({
		items: [],
		total: 0,
		page: 1,
		pageSize: 20,
		filters: { ...fe },
		facets: {},
		selected: /* @__PURE__ */ new Map(),
		loading: !1,
		error: "",
		busy: !1,
		pendingCommandId: ""
	}), i, a = de(r, async (e, n) => {
		for (let i = 0; i < 2; i++) {
			let a = await t.inventory({
				page: r.page,
				pageSize: r.pageSize,
				filters: r.filters
			}, e);
			if (!n()) return;
			r.total = a.total;
			let o = E(r.total, r.pageSize);
			if (r.page > o) {
				if (r.page = o, !i) continue;
				throw Error("列表范围已变化，请刷新后重试");
			}
			r.items = a.items, r.facets = a.facets;
			break;
		}
	});
	function o(e) {
		let t = Object.keys(e).filter((t) => e[t] !== r.filters[t]);
		t.length && (Object.assign(r.filters, e), r.page = 1, t.some((e) => e !== "q") && r.selected.clear(), a.schedule(t.every((e) => e === "q") ? 250 : 0));
	}
	function s(e, t) {
		t ? r.selected.set(q(e), K(e)) : r.selected.delete(q(e));
	}
	function c(e) {
		for (let t of r.items) s(t, e);
	}
	async function l() {
		try {
			await n.onInventoryChanged();
		} catch (e) {
			n.notify(`显示刷新失败：${J(e)}`, { tone: "warning" });
		}
		await a.refresh();
	}
	async function u(e) {
		if (!r.busy) {
			r.busy = !0;
			try {
				await e();
			} catch (e) {
				if (e instanceof Error && e.name === "AbortError") return;
				e instanceof P ? n.notify(e.message, { tone: "warning" }) : n.notify(`操作失败：${J(e)}`, { tone: "error" });
			} finally {
				r.busy = !1, r.pendingCommandId = "";
			}
		}
	}
	let d = { onAccepted: (e) => {
		r.pendingCommandId = String(e.command_id);
	} };
	function f(e, t = [], r = 0) {
		let i = t.map((e) => `${e.email}：${e.reason || "未返回具体原因"}`);
		r && i.unshift(`其中 ${r} 个已保留原租约`), n.notify(`${e}${t.length ? `，跳过 ${t.length} 个` : ""}`, {
			tone: t.length ? "warning" : "success",
			details: i.join("\n")
		});
	}
	async function p() {
		let e = Array.from(r.selected.values(), K), i = r.filters.source;
		e.length && !r.busy && await u(async () => {
			if (!await n.confirm(`确定从本地邮箱池移除选中的 ${e.length} 个邮箱吗？\n\n仅本地移除，不抹历史；存在本地址账号或换绑账号时会跳过；已用、未知或有成功历史的地址保留租约；母子地址分别判断，保留必要收码资料。`)) return;
			let a = await t.bulkDelete({
				items: e,
				source: i
			}, d);
			r.pendingCommandId = "";
			let o = Array.isArray(a.deleted) ? a.deleted : [], s = new Set(e.map(q)), c = new Set(o.map(q).filter((e) => s.has(e)));
			for (let e of c) r.selected.delete(e);
			c.size && (r.items = r.items.filter((e) => !c.has(q(e))), r.total = Math.max(0, r.total - c.size));
			let u = a.lease_retained_count ?? o.filter((e) => e.sync?.lease_retained).length;
			f(`已删除 ${a.deleted_count ?? c.size} 个`, a.skipped, u), await l();
		});
	}
	async function m(e) {
		let i = Array.from(r.selected.values(), K), a = r.filters.source;
		if (!i.length || r.busy) return;
		let o = {
			available: "未使用/可用",
			disabled: "停用",
			failed: "失败"
		}[e] || e;
		await u(async () => {
			if (!await n.confirm(`确定把选中的 ${i.length} 个邮箱标记为${o}吗？`)) return;
			let s = await t.bulkStatus({
				items: i,
				status: e,
				source: a,
				note: `批量标记${o}`
			}, d);
			r.pendingCommandId = "";
			let c = Array.isArray(s.updated) ? s.updated : [];
			for (let e of c) i.some((t) => q(t) === q(e)) && r.selected.delete(q(e));
			f(`已更新 ${s.updated_count ?? c.length} 个`, s.skipped), await l();
		});
	}
	async function h(e, i) {
		let a = K(e);
		await u(async () => {
			if (i === "delete") {
				if (!await n.confirm(`确定从本地邮箱池移除 ${a.email}？\n\n仅本地移除，不抹历史；存在本地址账号或换绑账号时会跳过；已用、未知或有成功历史的地址保留租约；母子地址分别判断，保留必要收码资料。`)) return;
				let e = await t.delete(a);
				e.deleted ? (r.selected.delete(q(a)), r.items = r.items.filter((e) => q(e) !== q(a)), r.total = Math.max(0, r.total - 1), n.notify(e.sync?.message || "本地已移除，保留使用历史", { tone: "success" }), await l()) : n.notify(e.reason ? `未能移除：${e.reason}` : "邮箱未能移除", { tone: "warning" });
			} else {
				if (["replaced", "pending_sync"].includes(e.status || "")) return;
				let r = {
					available: "手动恢复可用",
					disabled: "手动停用",
					failed: "手动标记失败"
				};
				if (!r[i]) return;
				await t.status({
					...a,
					status: i,
					note: r[i]
				}), n.notify(`状态已更新：${a.email}`, {
					tone: "success",
					details: r[i]
				}), await l();
			}
		});
	}
	async function g(e) {
		let r = K(e);
		await u(async () => {
			i = new AbortController();
			let e = i.signal, a = await t.secret(r, e);
			if (!e.aborted) {
				if (!a.value) throw Error("对应内容为空");
				await n.clipboard(a.value), n.notify("已复制");
			}
		});
	}
	async function _() {
		let e = r.items.map(K);
		e.length && await u(async () => {
			i = new AbortController();
			let r = i.signal, a = await t.secrets(e, r);
			if (r.aborted) return;
			let o = (a.values || []).map((e) => e.value).filter(Boolean);
			if (!o.length) throw Error("当前页没有可复制内容");
			await n.clipboard(o.join("\n")), f(`已复制 ${o.length} 个邮箱素材`, a.skipped);
		});
	}
	return {
		state: r,
		refresh: a.refresh,
		setActive(e) {
			e || i?.abort(), a.setActive(e);
		},
		dispose() {
			i?.abort(), a.dispose();
		},
		updateFilters: o,
		toggle: s,
		togglePage: c,
		bulkDelete: p,
		bulkStatus: m,
		rowAction: h,
		copyRow: g,
		copyPage: _,
		resetFilters() {
			Object.assign(r.filters, fe), r.selected.clear(), r.page = 1, a.schedule();
		},
		setPage(e) {
			Number.isSafeInteger(e) && (r.page = D(e, r.total, r.pageSize), a.schedule());
		},
		setSize(e) {
			!Number.isSafeInteger(e) || e < 1 || e > 500 || (r.pageSize = e, r.page = 1, a.schedule());
		}
	};
}
// src/features/email/useLocalImport.ts
var X = {
	outlook: {
		label: "Outlook 邮箱池",
		placeholder: "email----password----clientId----refreshToken",
		hint: "每行一条，支持 ---- 和 ==== 分隔符；多余字段不会写入邮箱池。"
	},
	generic_api: {
		label: "通用 API 取码邮箱",
		placeholder: "email----取码地址----2026-12-01T12:00:00+08:00",
		hint: "第三字段可填写带时区的 ISO8601 有效期，每行有效期优先于批次值；旧两段格式仍支持。"
	},
	email_butler: {
		label: "Butler 已租用邮箱",
		placeholder: "owned@icloud.com\nowned@outlook.com",
		hint: "每行一个已在 Butler 长期租用的完整邮箱地址；手动导入仅恢复本人原租约。需要补充新邮箱时使用“从 Butler 导入”。"
	}
};
function me(t, n) {
	let r = e({
		open: !1,
		source: "outlook",
		text: "",
		expiresAt: "",
		preview: null,
		loading: !1,
		busy: !1,
		error: ""
	}), i = !1, a = !1, o = 0, s, c = "";
	function l() {
		return {
			source: r.source,
			text: r.text,
			...r.source === "generic_api" && r.expiresAt.trim() ? { expires_at: r.expiresAt.trim() } : {}
		};
	}
	function u() {
		o++, s?.abort(), s = void 0, r.loading = !1, r.preview = null, c = "";
	}
	function d(e) {
		Object.assign(r, e), u(), r.error = "";
	}
	async function f() {
		let e = l(), n = JSON.stringify(e);
		if (u(), !i || document.hidden || !r.open || a) return null;
		if (!e.text.trim()) return r.error = "请粘贴邮箱资源", null;
		let d = o;
		s = new AbortController(), r.loading = !0, r.error = "";
		try {
			let a = await t.localPreview(e, s.signal);
			return d !== o || !i || document.hidden || !r.open || n !== JSON.stringify(l()) ? null : (r.preview = a, c = n, a);
		} catch (e) {
			return d === o && !O(e) && (r.error = J(e)), null;
		} finally {
			d === o && (r.loading = !1);
		}
	}
	async function p() {
		if (r.busy || !r.text.trim()) return;
		let e = l(), i = JSON.stringify(e);
		r.busy = !0, r.error = "";
		try {
			let a = r.preview && c === i ? r.preview : await f();
			if (!a || i !== JSON.stringify(l())) return;
			if (!Number(a.new || 0)) {
				r.error = "没有可新增的邮箱资源，请修改内容后重新预览。";
				return;
			}
			let o = await t.localImport(e);
			JSON.stringify(l()) === i && (r.text = "", u());
			let s = o.skipped || 0, d = `邮箱导入：已接收 ${o.accepted_count ?? o.inserted ?? 0} 个，跳过 ${s} 个`, p = [`解析 ${o.parsed || 0} 行，导入处理中 ${o.pending_sync_count || 0} 个，无效 ${o.invalid || 0} 行，忽略多余字段 ${o.extra_fields || 0} 个`, ...(o.invalid_rows || []).map((e) => `第 ${e.line} 行：${e.reason}`)], m = !!(s || o.invalid || o.extra_fields);
			n.notify(d, {
				tone: m ? "warning" : "success",
				details: p.join("\n")
			});
			try {
				await n.onInventoryChanged();
			} catch (e) {
				n.notify("邮箱库存显示刷新失败", {
					tone: "warning",
					details: J(e)
				});
			}
		} catch (e) {
			let t = e instanceof A && e.status >= 400 && e.status < 500;
			n.notify(t ? "导入被拒绝" : "导入结果未确认", {
				tone: "error",
				details: `${J(e)}。${t ? "已保留原素材。" : "已保留原素材，请先核对库存。系统不会自动重复提交。"}`
			});
		} finally {
			r.busy = !1;
		}
	}
	return {
		state: r,
		update: d,
		preview: f,
		submit: p,
		open(e = "outlook") {
			r.open = !0, X[e] && r.source !== e && d({ source: e });
		},
		close() {
			r.open = !1, u();
		},
		setActive(e) {
			i = e, e || u();
		},
		dispose() {
			a = !0, u();
		}
	};
}
// src/features/email/butlerLabels.ts
var Z = [
	{
		value: "icloud_hme",
		label: "iCloud 隐藏邮箱"
	},
	{
		value: "outlook_graph",
		label: "Outlook / Hotmail"
	},
	{
		value: "cloudflare",
		label: "Cloudflare"
	},
	{
		value: "mailcom",
		label: "mail.com"
	},
	{
		value: "auto",
		label: "全部来源"
	}
], he = {
	source_unavailable: "来源不可用",
	active_same_service: "OpenAI 已租用",
	other_service_exclusive: "其他服务占用",
	history_blocked: "历史占用限制",
	cooldown: "冷却中"
}, ge = {
	global_capacity: "等待全局业务空位",
	type_capacity: "等待邮箱导入空位",
	batch_capacity: "等待当前导入批次空位",
	fairness_turn: "等待其他类型或批次轮转",
	scheduler_store_unavailable: "等待数据库恢复后继续准入",
	concurrency_policy_migration_required: "等待保存部署并发策略",
	concurrency_policy_invalid: "等待修正并发策略",
	concurrency_policy_missing: "等待补齐邮箱导入并发策略"
}, _e = {
	local_email_conflict: "本地已有或被其他任务占用",
	handoff_rejected: "Butler 拒绝交接",
	handoff_unconfirmed: "Butler 交接请求未收到回执，可继续原批次恢复",
	import_interrupted: "服务重启导致中断，可继续原批次",
	original_route_unavailable: "原 Butler 连接或收件配置不可用",
	fixed_route_unavailable: "原固定收件配置不可用",
	butler_remote_unavailable: "无法连接 Butler，稍后可继续原批次",
	handoff_contract_unsupported: "Butler 消费身份或交接能力不匹配",
	import_storage_unavailable: "本地数据库暂时不可用，可继续原批次",
	import_internal_error: "本地导入处理异常，可继续原批次",
	handoff_timeout: "Butler 响应超时，可继续原批次核实",
	permission_denied: "当前 Key 缺少操作权限，请检查 Butler 授权",
	service_not_allowed: "当前 Key 无权使用 OpenAI 服务",
	no_inventory: "Butler 当前没有符合条件的可租邮箱",
	lease_expired: "原租约已到期，请核对原租约",
	lease_released: "原租约已退租，不能重新随机分配替代地址",
	lease_revoked: "原租约已被收回，请核对 Butler 租约记录",
	lease_not_found: "未找到本人原租约，请检查迁移映射",
	idempotency_conflict: "原请求编号与内容冲突，已保留原意图",
	idempotency_result_expired: "原请求回执已过期，须核对原租约后恢复",
	request_unknown: "Butler 请求未收到回执，继续原批次恢复同一请求",
	request_timeout: "Butler 请求超时，继续原批次恢复同一请求",
	transport_error: "Butler 连接异常，继续原批次恢复同一请求",
	butler_availability_invalid: "Butler 可用数量响应无效",
	butler_filter_unsupported: "当前 API 仅支持邮箱来源和数量",
	handoff_rate_limited: "Butler 请求受限，稍后可继续原批次",
	handoff_remote_unavailable: "Butler 服务暂时不可用，可继续原批次",
	handoff_identity_mismatch: "Butler 回执与原邮箱身份不一致，可继续原批次核实",
	handoff_response_invalid: "Butler 回执缺失、重复或格式无效，可继续原批次核实",
	inventory_batch_invalid: "Butler 批量请求格式无效",
	inventory_import_item_invalid: "Butler 原邮箱交接参数无效",
	inventory_policy_forbidden: "Butler 消费策略不允许交接此邮箱",
	inventory_client_required: "Butler 未返回有效的消费客户端身份",
	icloud_identity_not_found: "Butler 未找到原完整邮箱身份",
	inventory_candidate_unavailable: "Butler 原邮箱库存当前不可交接",
	acquisition_owner_mismatch: "Butler 原交接归属不一致",
	acquisition_identity_mismatch: "Butler 原交接对应的邮箱身份不一致",
	icloud_identity_unavailable: "Butler 原邮箱身份当前不可用",
	inventory_storage_unavailable: "Butler 数据库暂时不可用，可继续原批次"
}, Q = "turb.butler-import.v1", ve = (e) => [
	"completed",
	"succeeded",
	"done"
].includes(e || ""), ye = (e) => [
	"pending",
	"queued",
	"running",
	"processing"
].includes(e || ""), be = (e) => JSON.stringify([
	e.updated_at,
	e.status,
	e.imported,
	e.pending,
	e.submitting,
	e.unknown,
	e.failed,
	e.error_code,
	e.blocked_by
]);
function xe(t, n, r) {
	let i = e({
		open: !1,
		filters: {
			provider: "icloud_hme",
			count: 10
		},
		providers: [...Z],
		preview: null,
		request: null,
		batch: null,
		busy: !1,
		polling: !1,
		previewing: !1,
		error: "",
		storageError: !1,
		resumePending: null
	}), a = !1, o = !1, s = 0, c = 0, l, u, d, f, p, m = null, h = -1, g = 0, _ = null, v = r.now || Date.now, b = () => a && !document.hidden && !o;
	try {
		let e = JSON.parse(r.storage.getItem("turb.butler-import.v1") || "null");
		e && typeof e.request_id == "string" && typeof e.preview_token == "string" && (i.request = {
			request_id: e.request_id,
			preview_token: e.preview_token,
			filters: e.filters
		}, e.filters && typeof e.filters.provider == "string" && Number.isSafeInteger(e.filters.count) && (i.filters = {
			provider: e.filters.provider,
			count: e.filters.count
		}), typeof e.batch_id == "string" && e.batch_id && (i.batch = {
			batch_id: e.batch_id,
			status: typeof e.batch_status == "string" ? e.batch_status : "running"
		}, e.batch_status !== "cancelled" && typeof e.resume_revision == "string" && (i.resumePending = e.resume_revision)));
	} catch {
		i.storageError = !0, i.error = "无法读取浏览器中的导入记录；请先恢复浏览器存储后再导入。";
	}
	function x() {
		i.request && r.storage.setItem(Q, JSON.stringify({
			...i.request,
			...i.batch ? {
				batch_id: i.batch.batch_id,
				batch_status: i.batch.status
			} : {},
			...i.resumePending ? { resume_revision: i.resumePending } : {}
		}));
	}
	function S() {
		s++, l?.abort(), d?.abort(), clearTimeout(f), i.preview = null, i.previewing = !1;
	}
	function C() {
		S(), c++, u?.abort(), u = void 0, m = null, i.polling = !1, clearTimeout(p);
	}
	let w = y(() => ye(i.batch?.status)), T = y(() => i.batch?.status === "cancelled" || !!i.batch && !i.batch.can_retry && !Number(i.batch.unknown || i.batch.internal_unknown_count || 0) && [
		"completed",
		"succeeded",
		"done",
		"partial",
		"partial_success",
		"failed",
		"rejected"
	].includes(i.batch.status)), E = y(() => !!i.request && !i.busy && !i.polling && i.batch?.status !== "cancelled" && !w.value && !i.resumePending && (!i.batch || i.batch.can_retry === !0)), D = y(() => !!i.batch && i.batch.can_cancel !== !1 && i.batch.status !== "cancelled" && !ve(i.batch.status)), k = y(() => {
		if (i.resumePending) return "正在恢复原批次";
		let e = i.batch;
		return e ? {
			pending: "等待导入",
			queued: "等待导入",
			running: "正在导入",
			processing: "正在导入",
			partial: e.can_retry ? "部分完成，可继续原批次" : "本批次已结束（部分失败）",
			partial_success: e.can_retry ? "部分成功，可继续原批次" : "本批次已结束（部分成功）",
			completed: "导入完成",
			succeeded: "导入完成",
			done: "导入完成",
			failed: "导入失败",
			rejected: "导入未开始",
			unknown: "导入失败",
			cancelled: "本批次已终止"
		}[e.status] || "状态记录缺失" : i.busy ? "正在提交导入" : "导入请求响应缺失";
	}), j = y(() => {
		let e = i.batch;
		if (!e) return "可以关闭窗口，已保存原请求；重新打开后可恢复结果。";
		let t = [e.status === "cancelled" ? "已停止后续导入。已导入邮箱、原租约和失败记录均保留；已发出的请求仍会保存结果。" : w.value || i.resumePending ? "可以关闭窗口，导入会在后台继续；刷新页面也能恢复。" : e.can_retry ? "可继续原批次处理剩余邮箱，已导入的邮箱会保留。" : "已导入的邮箱已加入本地库存，可以关闭窗口或新建导入。"];
		for (let n of e.blocked_by || []) t.push(ge[n] || `等待准入（${n}）`);
		e.error_code && t.push(`${_e[e.error_code] || "批次异常"}（${e.error_code}）`);
		for (let [n, r] of Object.entries(e.error_counts || {})) t.push(`${_e[n] || "处理异常"}（${n}）：${r} 个`);
		return e.internal_unknown_count && t.push(`原请求仍有 ${e.internal_unknown_count} 个待核实回执，保留原批次恢复；内部状态：${e.internal_status || "未记录"}。`), t.join("\n");
	}), M = y(() => {
		let e = i.preview;
		if (!e) return "";
		let t = Object.entries(he).filter(([t]) => Number.isSafeInteger(e.availability_buckets?.[t]) && Number(e.availability_buckets?.[t]) > 0).map(([t, n]) => `${n} ${e.availability_buckets[t]} 个`);
		return `当前可用 ${Number(e.available || 0)} 个 · 本次可导入 ${Number(e.selected || 0)} 个。${t.length ? `${Number.isSafeInteger(e.resource_total) ? `当前查询范围 ${e.resource_total} 个` : "当前查询范围"}：${t.join(" · ")}。` : ""}Butler“未租用”不等于可用于 OpenAI。查询不占用库存；确认后由 Butler 分配地址，导入时再核对本地占用。`;
	});
	function N() {
		clearTimeout(p), b() && i.batch && i.batch.status !== "cancelled" && (w.value || i.resumePending) && (p = setTimeout(() => void B(), 2e3));
	}
	function P() {
		let e = Number(i.batch?.imported || 0);
		!e || e === h || _ || w.value && h >= 0 && v() - g < 15e3 || (_ = Promise.resolve().then(() => n.onInventoryChanged()).then(() => {
			h = e;
		}, (e) => {
			i.error = `邮箱已导入，但显示未完全刷新：${J(e)}`;
		}).finally(() => {
			_ = null, g = v(), !w.value && Number(i.batch?.imported || 0) !== e && P();
		}));
	}
	function F(e) {
		if (!e.batch?.batch_id) throw Error("服务端未返回导入批次");
		if (i.batch && i.batch.batch_id !== e.batch.batch_id) throw Error("服务端返回了不同批次，保留原批次恢复原请求");
		let t = i.batch?.status === "cancelled";
		try {
			let n = JSON.parse(r.storage.getItem("turb.butler-import.v1") || "null");
			t ||= n?.batch_id === e.batch.batch_id && n.batch_status === "cancelled";
		} catch {}
		let n = t ? {
			...e.batch,
			status: "cancelled",
			can_retry: !1,
			can_cancel: !1
		} : e.batch;
		i.resumePending && (ye(n.status) || be(n) !== i.resumePending) && (i.resumePending = null), i.batch = n, n.status === "cancelled" && (i.resumePending = null, c++, u?.abort(), i.polling = !1, clearTimeout(p));
		try {
			x();
		} catch {
			i.error = "原请求已保存，批次编号暂未写入浏览器；重开后将恢复原请求。";
		}
		P();
	}
	async function I() {
		if (!b() || !i.open || i.request || i.busy) return;
		let e = { ...i.filters };
		if (S(), i.error = "", !Z.some((t) => t.value === e.provider)) {
			i.error = "请选择支持的邮箱来源";
			return;
		}
		if (!Number.isSafeInteger(e.count) || e.count < 1) {
			i.error = "数量须为大于0的整数";
			return;
		}
		let n = s;
		l = new AbortController(), i.previewing = !0;
		try {
			let r = await t.butlerPreview(e, l.signal);
			if (n !== s || !b() || !i.open || JSON.stringify(e) !== JSON.stringify(i.filters)) return;
			if (!r.preview_token) throw Error("可用数量查询未返回有效结果，请刷新数量");
			i.preview = {
				...r,
				filters: e
			}, r.selected || (i.error = "当前没有可用于 OpenAI 的邮箱，请在 Butler 按目标服务核对来源状态、历史占用和冷却限制后刷新数量。");
		} catch (e) {
			n === s && !O(e) && (i.error = `查询可用数量失败：${J(e)}`);
		} finally {
			n === s && (i.previewing = !1);
		}
	}
	function ee(e) {
		i.request || (Object.assign(i.filters, e), S(), i.error = "", b() && i.open && (f = setTimeout(() => void I(), 400)));
	}
	async function L() {
		if (i.open = !0, i.storageError) return;
		if (i.batch) {
			await B();
			return;
		}
		if (i.request) {
			i.error = "上次导入未收到响应，请重试原请求恢复结果。";
			return;
		}
		if (!b()) return;
		d = new AbortController();
		let e = s;
		try {
			let n = await t.options(d.signal);
			if (e !== s || !b() || !i.open) return;
			n.providers?.length && (i.providers = n.providers);
		} catch (t) {
			e === s && !O(t) && (i.error = `读取导入选项失败：${J(t)}`);
		}
		e === s && await I();
	}
	function te() {
		i.open = !1, S();
	}
	async function R() {
		if (i.busy || i.polling || !i.request || i.batch?.status === "cancelled" || i.batch && !i.batch.can_retry) return;
		let e = {
			request_id: i.request.request_id,
			preview_token: i.request.preview_token
		}, n = i.batch;
		i.busy = !0, i.error = "";
		try {
			let r = await (n ? t.retryBatch(n.batch_id, e) : t.createBatch(e));
			n && (i.resumePending = be(n)), F(r);
		} catch (e) {
			if (!i.batch && e instanceof A && [
				"import_preview_not_found",
				"import_preview_expired",
				"import_preview_empty",
				"import_snapshot_conflict"
			].includes(e.code)) try {
				r.storage.removeItem(Q), i.request = null, S(), i.error = `导入尚未开始：${J(e)}。请重新预览。`;
			} catch {
				i.error = "导入尚未开始，但原记录暂未清除；请恢复浏览器存储后重试原请求。";
			}
			else i.error = `导入请求失败：${J(e)}。请${i.batch ? "继续原批次" : "重试原请求"}恢复，已保留原编号。`;
		} finally {
			i.busy = !1, N();
		}
	}
	async function z() {
		if (!(i.busy || i.request || !i.preview || i.preview.selected < 1)) {
			if (JSON.stringify(i.filters) !== JSON.stringify(i.preview.filters)) S(), i.error = "筛选已变化，请刷新可用数量。";
			else {
				try {
					if (i.storageError) throw Error("storage");
					i.request = {
						request_id: (r.uuid || (() => crypto.randomUUID()))(),
						preview_token: i.preview.preview_token,
						filters: { ...i.filters }
					}, x();
				} catch {
					i.request = null, i.error = "无法保存导入请求，请启用浏览器本地存储后重试。";
					return;
				}
				await R();
			}
		}
	}
	async function B() {
		if (m) return m;
		if (!b() || !i.batch || i.busy) return;
		clearTimeout(p);
		let e = ++c, n = i.batch.batch_id;
		u = new AbortController(), i.polling = !0;
		let r = (async () => {
			try {
				let r = await t.batch(n, u.signal);
				if (e !== c || !b() || i.batch?.batch_id !== n) return;
				i.error = "", F(r);
			} catch (t) {
				e === c && !O(t) && (i.error = `暂时无法读取原批次：${J(t)}。请重开此窗口恢复查看。`);
			} finally {
				e === c && (i.polling = !1, m = null, N());
			}
		})();
		m = r, await r;
	}
	async function V() {
		if (i.busy || !D.value || !i.batch) return;
		let e = i.batch.batch_id;
		i.busy = !0, i.error = "";
		try {
			let n = await t.cancelBatch(e);
			if (F(n), n.batch.status !== "cancelled" && !ve(n.batch.status)) throw Error("服务端未返回终止回执");
			c++, u?.abort(), m = null, i.polling = !1;
		} catch (e) {
			i.error = `终止请求失败：${J(e)}。已保留原批次，请重试终止或查看原批次状态。`;
		} finally {
			i.busy = !1, N();
		}
	}
	async function ne() {
		if (!(!T.value || i.busy || i.polling)) {
			try {
				r.storage.removeItem(Q);
			} catch {
				i.error = "无法清除上次导入记录，请恢复浏览器存储后重试。";
				return;
			}
			C(), i.request = null, i.batch = null, i.resumePending = null, i.error = "", h = -1, g = 0, await I();
		}
	}
	function H(e) {
		if (e.key === "turb.butler-import.v1" && e.newValue && i.batch) try {
			let t = JSON.parse(e.newValue);
			if (t.batch_id !== i.batch.batch_id || t.batch_status !== "cancelled") return;
			c++, u?.abort(), m = null, clearTimeout(p), i.polling = !1, i.resumePending = null, i.batch = {
				...i.batch,
				status: "cancelled",
				can_retry: !1,
				can_cancel: !1
			};
		} catch {}
	}
	return window.addEventListener("storage", H), {
		state: i,
		isRunning: w,
		canReset: T,
		canRetry: E,
		canCancel: D,
		batchTitle: k,
		batchDetails: j,
		availability: M,
		open: L,
		close: te,
		preview: I,
		changeFilters: ee,
		apply: z,
		retry: R,
		poll: B,
		cancel: V,
		reset: ne,
		setActive(e) {
			o || e === a || (a = e, e ? i.batch ? B() : i.open && !i.request && L() : C());
		},
		dispose() {
			o = !0, C(), window.removeEventListener("storage", H);
		}
	};
}
// src/features/email/EmailColumnFilter.vue?vue&type=script&setup=true&lang.ts
var Se = {
	key: 0,
	class: "em-filter-field"
}, Ce = ["aria-label"], we = ["data-filter-value"], Te = [
	"name",
	"value",
	"checked"
], Ee = ["data-filter-value"], De = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], Oe = { key: 0 }, ke = {
	key: 1,
	class: "em-filter-field"
}, Ae = [
	"aria-label",
	"type",
	"value"
], je = { class: "list-filter-actions" }, Me = ["disabled"], $ = /* @__PURE__ */ t({
	__name: "EmailColumnFilter",
	props: {
		label: {},
		value: {},
		active: { type: Boolean },
		type: {},
		emptyValue: {},
		options: {}
	},
	emits: ["change"],
	setup(e, { emit: t }) {
		let o = e, s = t, f = C(!1);
		i(() => o.active, (e) => {
			e || (f.value = !1);
		});
		let h = y(() => o.value !== (o.emptyValue || "")), g = y(() => (o.options || []).filter((e) => e.count === void 0 || e.count > 0 || e.value === o.value)), v = !1;
		function x(e) {
			v = !1, s("change", e.target.value);
		}
		function S(e) {
			v || s("change", e.target.value);
		}
		function E(e, t) {
			t.detail <= 0 || (s("change", e), f.value = !1);
		}
		function D() {
			s("change", o.emptyValue || ""), f.value = !1;
		}
		return (t, i) => (n(), p(ee, {
			label: e.label,
			active: h.value,
			summary: e.value,
			open: f.value,
			"onUpdate:open": i[5] ||= (e) => f.value = e
		}, {
			default: r(() => [e.options ? (n(), w("div", Se, [T(b(e.label) + " ", 1), m("div", {
				class: "list-filter-options",
				role: "radiogroup",
				"aria-label": e.label
			}, [m("label", {
				class: "list-filter-option",
				"data-filter-value": e.emptyValue || ""
			}, [m("input", {
				type: "radio",
				name: `filter-${e.label}`,
				value: e.emptyValue || "",
				checked: !e.value || e.value === (e.emptyValue || ""),
				onChange: i[0] ||= (t) => s("change", e.emptyValue || ""),
				onClick: i[1] ||= (t) => E(e.emptyValue || "", t)
			}, null, 40, Te), i[6] ||= m("span", null, "全部", -1)], 8, we), (n(!0), w(d, null, a(g.value, (t) => (n(), w("label", {
				key: t.value,
				class: "list-filter-option",
				"data-filter-value": t.value
			}, [
				m("input", {
					type: "radio",
					name: `filter-${e.label}`,
					value: t.value,
					checked: e.value === t.value,
					onChange: (e) => s("change", t.value),
					onClick: (e) => E(t.value, e)
				}, null, 40, De),
				m("span", null, b(t.label), 1),
				t.count === void 0 ? l("", !0) : (n(), w("small", Oe, b(t.count), 1))
			], 8, Ee))), 128))], 8, Ce)])) : (n(), w("label", ke, [T(b(e.label) + " ", 1), m("input", {
				"aria-label": e.label,
				type: e.type === "date" ? "date" : "search",
				multiple: !1,
				value: e.value,
				onCompositionstart: i[2] ||= (e) => c(v) ? v.value = !0 : v = !0,
				onCompositionend: x,
				onInput: S,
				onKeydown: i[3] ||= u(_((e) => f.value = !1, ["prevent"]), ["enter"])
			}, null, 40, Ae)])), m("div", je, [m("button", {
				type: "button",
				disabled: !h.value,
				onClick: D
			}, "清除此列", 8, Me), m("button", {
				type: "button",
				class: "list-filter-primary",
				onClick: i[4] ||= (e) => f.value = !1
			}, "完成")])]),
			_: 1
		}, 8, [
			"label",
			"active",
			"summary",
			"open"
		]));
	}
}), Ne = { class: "ui-col-check" }, Pe = [
	"aria-label",
	"checked",
	"onChange"
], Fe = { class: "em-source" }, Ie = { class: "ui-row-actions em-row-actions" }, Le = ["disabled", "onClick"], Re = ["disabled", "onClick"], ze = ["disabled", "aria-label"], Be = ["disabled", "onClick"], Ve = /* @__PURE__ */ t({
	__name: "EmailInventoryTable",
	props: {
		items: {},
		selected: {},
		columnWidths: {},
		tableWidth: {},
		busy: { type: Boolean },
		loading: { type: Boolean },
		error: {},
		openAction: {}
	},
	emits: [
		"toggle",
		"copy",
		"action",
		"update:openAction"
	],
	setup(e, { emit: t }) {
		let i = t, c = (e) => e.service_sync_error || e.note || e.disabled_reason || "", u = {
			available: "恢复可用",
			disabled: "停用",
			failed: "标失败"
		};
		function h(e) {
			return {
				available: "success",
				used: "active",
				pending_sync: "warning",
				replaced: "warning",
				failed: "danger"
			}[e || ""] || "neutral";
		}
		function y(e) {
			return {
				available: "success",
				used_unbound: "active",
				bound: "active",
				pending_sync: "warning",
				replaced: "warning",
				failed: "danger"
			}[e || ""] || "neutral";
		}
		function x(e) {
			let t = Y(e).text;
			return t.includes("缺少") ? "danger" : t.includes("已配置") ? "success" : "neutral";
		}
		function C(e) {
			return e.registered_account_id == null || !["bound", "replaced"].includes(e.usage_state || "") ? "" : e.usage_state === "replaced" ? `旧址关联 · 账号 #${e.registered_account_id}` : `账号 #${e.registered_account_id}`;
		}
		function E(e) {
			return {
				outlook: "#377dff",
				generic_api: "#7c5cf0",
				cloudflare_domain: "#e08a1e",
				icloud_hide: "#0e9aa7",
				email_butler: "#1f9d75"
			}[e] || "#98a2b3";
		}
		function D(e) {
			return Object.entries(u).filter(([t]) => t !== e.status);
		}
		function O(e, t) {
			i("update:openAction", null), i("action", e, t);
		}
		function k(e) {
			return e.last_activity_at || e.used_at || e.updated_at || e.created_at;
		}
		function A(e) {
			return `${e.used_at ? "最近使用" : e.last_activity_at ? "最近更新" : "导入时间"}：${ae(k(e))}${e.synced_at ? `\n同步：${ae(e.synced_at)}` : ""}`;
		}
		return (t, u) => (n(), w("table", {
			class: "ui-table ui-table--sticky-end em-table",
			style: S({ "--ui-table-width": `${e.tableWidth}px` })
		}, [
			m("colgroup", null, [(n(!0), w(d, null, a(e.columnWidths, (e, t) => (n(), w("col", {
				key: t,
				style: S({ width: `${e}px` })
			}, null, 4))), 128))]),
			o(t.$slots, "head"),
			m("tbody", null, [(n(!0), w(d, null, a(e.items, (t) => (n(), w("tr", {
				key: v(q)(t),
				class: f({ "is-selected": e.selected.has(v(q)(t)) })
			}, [
				m("td", Ne, [m("input", {
					type: "checkbox",
					"aria-label": `选择邮箱 ${t.email}`,
					checked: e.selected.has(v(q)(t)),
					onChange: (e) => i("toggle", t, e.target.checked)
				}, null, 40, Pe)]),
				m("td", null, [s(I, {
					text: t.email,
					secondary: t.remote_label || void 0
				}, null, 8, ["text", "secondary"])]),
				m("td", null, [s(I, { text: v(U)[t.source] || t.source }, {
					default: r(() => [m("span", Fe, [m("i", {
						style: S({ background: E(t.source) }),
						"aria-hidden": "true"
					}, null, 4), T(b(v(U)[t.source] || t.source), 1)])]),
					_: 2
				}, 1032, ["text"])]),
				m("td", null, [s(I, { text: v(W)[t.status || ""] || t.status || "状态记录缺失" }, {
					default: r(() => [m("span", { class: f(["em-tone", `is-${h(t.status)}`]) }, [u[1] ||= m("i", { "aria-hidden": "true" }, null, -1), T(b(v(W)[t.status || ""] || t.status || "状态记录缺失"), 1)], 2)]),
					_: 2
				}, 1032, ["text"])]),
				m("td", null, [t.usage_detail ? (n(), p(B, {
					key: 0,
					"data-email-usage-detail": t.usage_state,
					label: v(G)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失",
					secondary: C(t),
					title: t.usage_detail,
					tone: y(t.usage_state || t.status)
				}, {
					details: r(() => [T(b(t.usage_detail), 1)]),
					_: 2
				}, 1032, [
					"data-email-usage-detail",
					"label",
					"secondary",
					"title",
					"tone"
				])) : (n(), p(I, {
					key: 1,
					text: v(G)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失",
					secondary: C(t)
				}, {
					default: r(() => [m("span", { class: f(["em-tone", `is-${y(t.usage_state || t.status)}`]) }, [u[2] ||= m("i", { "aria-hidden": "true" }, null, -1), T(b(v(G)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失"), 1)], 2)]),
					_: 2
				}, 1032, ["text", "secondary"]))]),
				m("td", null, [s(B, {
					label: v(Y)(t).text,
					title: v(Y)(t).detail,
					tone: x(t)
				}, {
					details: r(() => [T(b(v(Y)(t).detail), 1)]),
					_: 2
				}, 1032, [
					"label",
					"title",
					"tone"
				])]),
				m("td", null, [s(B, g({ ref_for: !0 }, {
					label: v(oe)(k(t)).text,
					secondary: v(oe)(k(t)).secondary
				}, { title: A(t) }), {
					details: r(() => [T(b(A(t)), 1)]),
					_: 2
				}, 1040, ["title"])]),
				m("td", null, [c(t) ? (n(), p(B, {
					key: 0,
					"data-email-note": "",
					label: v(ue)(t),
					title: c(t),
					tone: t.service_sync_error ? "danger" : "neutral"
				}, {
					details: r(() => [T(b(c(t)), 1)]),
					_: 2
				}, 1032, [
					"label",
					"title",
					"tone"
				])) : (n(), p(I, {
					key: 1,
					text: "—"
				}))]),
				m("td", null, [m("div", Ie, [
					m("button", {
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => i("copy", t)
					}, "复制素材", 8, Le),
					m("button", {
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => i("action", t, "delete")
					}, "删除", 8, Re),
					["replaced", "pending_sync"].includes(t.status || "") ? l("", !0) : (n(), p(v(ne), {
						key: 0,
						open: e.openAction === v(q)(t),
						modal: !1,
						"onUpdate:open": (e) => i("update:openAction", e ? v(q)(t) : null)
					}, {
						default: r(() => [s(v(ie), { "as-child": "" }, {
							default: r(() => [m("button", {
								type: "button",
								class: "ui-link",
								disabled: e.busy,
								"aria-label": `更多邮箱操作 ${t.email}`
							}, "更多", 8, ze)]),
							_: 2
						}, 1024), s(v(H), null, {
							default: r(() => [s(v(re), {
								class: "em-row-menu",
								"aria-label": `${t.email} 的更多操作`,
								side: "bottom",
								align: "end",
								"side-offset": 6,
								"collision-padding": 10,
								"hide-when-detached": "",
								onOpenAutoFocus: u[0] ||= _(() => {}, ["prevent"])
							}, {
								default: r(() => [(n(!0), w(d, null, a(D(t), ([r, i]) => (n(), w("button", {
									key: r,
									type: "button",
									class: f({ "is-danger": r === "failed" }),
									disabled: e.busy,
									onClick: (e) => O(t, r)
								}, b(i), 11, Be))), 128))]),
								_: 2
							}, 1032, ["aria-label"])]),
							_: 2
						}, 1024)]),
						_: 2
					}, 1032, ["open", "onUpdate:open"]))
				])])
			], 2))), 128)), e.items.length ? l("", !0) : (n(), p(V, {
				key: 0,
				colspan: 9,
				loading: e.loading,
				error: e.error ? " " : "",
				"loading-title": "正在加载邮箱资源…",
				"error-title": "邮箱资源加载失败",
				title: "暂无邮箱资源",
				text: "调整筛选条件或导入新的邮箱资源。"
			}, null, 8, ["loading", "error"]))])
		], 4));
	}
}), He = ["aria-busy"], Ue = {
	key: 0,
	class: "ui-list-count"
}, We = {
	key: 1,
	class: "ui-list-count",
	role: "status"
}, Ge = {
	key: 2,
	class: "em-bulk-actions",
	role: "group",
	"aria-label": "选中邮箱批量操作"
}, Ke = ["disabled"], qe = ["disabled"], Je = ["disabled"], Ye = ["disabled"], Xe = ["disabled"], Ze = ["disabled"], Qe = {
	key: 0,
	class: "ui-list-feedback is-error",
	role: "alert"
}, $e = { class: "ui-col-check" }, et = [
	"checked",
	"indeterminate",
	"disabled"
], tt = /* @__PURE__ */ t({
	__name: "EmailInventory",
	props: {
		owner: {},
		active: { type: Boolean },
		butlerLabel: {}
	},
	emits: ["localImport", "butlerImport"],
	setup(e, { emit: t }) {
		let a = e, o = t, c = a.owner.state, u = C(), d = C(null);
		i(() => a.active, (e) => {
			e || (d.value = null);
		});
		let f = !1;
		i([
			() => c.page,
			() => c.pageSize,
			() => Object.values(c.filters)
		], () => {
			f = !0;
		}), i(() => c.items, () => {
			f && u.value && (u.value.scrollTop = 0, f = !1);
		}, { flush: "post" });
		let p = te({
			defaults: [
				40,
				228,
				112,
				104,
				120,
				160,
				140,
				164,
				228
			],
			storageKey: "gpt_console_table_widths_outlook",
			totalStorageKey: "gpt_console_table_total_outlook",
			min: 28,
			max: 2e4
		}), h = y(() => c.items.filter((e) => c.selected.has(q(e))).length), g = y(() => Object.entries(c.filters).filter(([e, t]) => t && (e !== "source" || t !== "all")).map(([e, t]) => ({
			key: e,
			label: `${{
				q: "邮箱",
				source: "类型",
				status: "状态",
				usedDate: "最近使用日期",
				usage: "使用情况"
			}[e]}：${e === "source" ? U[t] || t : e === "status" ? W[t] || t : e === "usage" && G[t] || t}`,
			removeLabel: e === "usedDate" ? "移除used_date筛选" : `移除${e}筛选`
		}))), _ = y(() => Object.entries(U).filter(([e]) => e !== "all").map(([e, t]) => ({
			value: e,
			label: t,
			count: c.facets.source ? c.facets.source.find((t) => t.value === e)?.count ?? 0 : void 0
		}))), x = y(() => [.../* @__PURE__ */ new Set([
			...Object.keys(W),
			...(c.facets.status || []).map((e) => e.value),
			c.filters.status
		])].filter(Boolean).map((e) => ({
			value: e,
			label: W[e] || e,
			count: c.facets.status ? c.facets.status.find((t) => t.value === e)?.count ?? 0 : void 0
		}))), S = [
			{
				value: "bound",
				label: G.bound
			},
			{
				value: "replaced",
				label: G.replaced
			},
			{
				value: "used_unbound",
				label: G.used_unbound
			},
			{
				value: "account_deleted",
				label: G.account_deleted
			},
			{
				value: "registered_unbound",
				label: G.registered_unbound
			}
		];
		function E(e) {
			a.owner.updateFilters({ [e]: e === "source" ? "all" : "" });
		}
		return (t, i) => (n(), w("section", {
			class: "ui-list em-list em-inventory",
			"aria-label": "邮箱池",
			"aria-busy": v(c).loading
		}, [
			s(z, {
				class: "em-toolbar",
				filtered: g.value.length > 0
			}, {
				actions: r(() => [
					g.value.length ? (n(), w("button", {
						key: 0,
						class: "ui-link",
						onClick: i[4] ||= (t) => e.owner.resetFilters()
					}, "清除筛选")) : l("", !0),
					m("button", {
						class: "ui-button",
						disabled: v(c).busy || !v(c).items.length,
						onClick: i[5] ||= (t) => e.owner.copyPage()
					}, "复制当前页", 8, Xe),
					m("button", {
						class: "ui-button",
						"data-butler-opener": "",
						onClick: i[6] ||= (e) => o("butlerImport")
					}, b(e.butlerLabel), 1),
					m("button", {
						class: "ui-button ui-button--primary",
						onClick: i[7] ||= (e) => o("localImport")
					}, "导入邮箱"),
					m("button", {
						class: "ui-link",
						onClick: i[8] ||= (...e) => v(p).resetColumns && v(p).resetColumns(...e)
					}, "恢复列宽"),
					m("button", {
						class: "ui-button ui-refresh-button",
						disabled: v(c).loading,
						onClick: i[9] ||= (t) => e.owner.refresh()
					}, b(v(c).loading ? "刷新中…" : "刷新"), 9, Ze)
				]),
				default: r(() => [
					v(c).selected.size ? (n(), w("span", Ue, "已选 " + b(v(c).selected.size) + " 个邮箱", 1)) : l("", !0),
					v(c).pendingCommandId ? (n(), w("span", We, "正在执行批量命令（命令 " + b(v(c).pendingCommandId) + "）", 1)) : l("", !0),
					v(c).selected.size ? (n(), w("div", Ge, [
						m("button", {
							class: "ui-button",
							disabled: v(c).busy,
							onClick: i[0] ||= (t) => e.owner.bulkStatus("available")
						}, "标记未使用", 8, Ke),
						m("button", {
							class: "ui-button",
							disabled: v(c).busy,
							onClick: i[1] ||= (t) => e.owner.bulkStatus("disabled")
						}, "停用选中", 8, qe),
						m("button", {
							class: "ui-button",
							disabled: v(c).busy,
							onClick: i[2] ||= (t) => e.owner.bulkStatus("failed")
						}, "标失败", 8, Je),
						m("button", {
							class: "ui-button ui-button--danger",
							disabled: v(c).busy,
							onClick: i[3] ||= (t) => e.owner.bulkDelete()
						}, "删除选中", 8, Ye)
					])) : l("", !0),
					s(L, {
						items: g.value,
						onRemove: E
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			v(c).error ? (n(), w("div", Qe, [T(b(v(c).error) + " ", 1), m("button", {
				class: "ui-link",
				onClick: i[10] ||= (t) => e.owner.refresh()
			}, "重试")])) : l("", !0),
			m("div", {
				ref_key: "tableViewport",
				ref: u,
				class: "ui-table-scroll em-table-wrap",
				role: "region",
				tabindex: "0",
				"aria-label": "邮箱列表，可滚动",
				onScroll: i[36] ||= (e) => d.value = null
			}, [s(Ve, {
				items: v(c).items,
				selected: v(c).selected,
				"column-widths": v(p).widths.value,
				"table-width": v(p).total.value,
				busy: v(c).busy,
				loading: v(c).loading,
				error: v(c).error,
				"open-action": d.value,
				"onUpdate:openAction": i[35] ||= (e) => d.value = e,
				onToggle: e.owner.toggle,
				onCopy: e.owner.copyRow,
				onAction: e.owner.rowAction
			}, {
				head: r(() => [m("thead", null, [m("tr", null, [
					m("th", $e, [m("input", {
						type: "checkbox",
						"aria-label": "全选当前页邮箱资源",
						checked: !!v(c).items.length && h.value === v(c).items.length,
						indeterminate: h.value > 0 && h.value < v(c).items.length,
						disabled: !v(c).items.length,
						onChange: i[11] ||= (t) => e.owner.togglePage(t.target.checked)
					}, null, 40, et), s(R, {
						label: "选择",
						onStart: i[12] ||= (e) => v(p).resize(0, e),
						onNudge: i[13] ||= (e) => v(p).resizeWithKeyboard(0, e)
					})]),
					m("th", null, [s($, {
						label: "邮箱",
						value: v(c).filters.q,
						active: e.active,
						onChange: i[14] ||= (t) => e.owner.updateFilters({ q: t })
					}, null, 8, ["value", "active"]), s(R, {
						label: "邮箱",
						onStart: i[15] ||= (e) => v(p).resize(1, e),
						onNudge: i[16] ||= (e) => v(p).resizeWithKeyboard(1, e)
					})]),
					m("th", null, [s($, {
						label: "类型",
						value: v(c).filters.source,
						"empty-value": "all",
						options: _.value,
						active: e.active,
						onChange: i[17] ||= (t) => e.owner.updateFilters({ source: t })
					}, null, 8, [
						"value",
						"options",
						"active"
					]), s(R, {
						label: "类型",
						onStart: i[18] ||= (e) => v(p).resize(2, e),
						onNudge: i[19] ||= (e) => v(p).resizeWithKeyboard(2, e)
					})]),
					m("th", null, [s($, {
						label: "状态",
						value: v(c).filters.status,
						options: x.value,
						active: e.active,
						onChange: i[20] ||= (t) => e.owner.updateFilters({ status: t })
					}, null, 8, [
						"value",
						"options",
						"active"
					]), s(R, {
						label: "状态",
						onStart: i[21] ||= (e) => v(p).resize(3, e),
						onNudge: i[22] ||= (e) => v(p).resizeWithKeyboard(3, e)
					})]),
					m("th", null, [s($, {
						label: "使用情况",
						value: v(c).filters.usage,
						options: S,
						active: e.active,
						onChange: i[23] ||= (t) => e.owner.updateFilters({ usage: t })
					}, null, 8, ["value", "active"]), s(R, {
						label: "使用情况",
						onStart: i[24] ||= (e) => v(p).resize(4, e),
						onNudge: i[25] ||= (e) => v(p).resizeWithKeyboard(4, e)
					})]),
					m("th", null, [i[37] ||= T("凭证配置", -1), s(R, {
						label: "凭证配置",
						onStart: i[26] ||= (e) => v(p).resize(5, e),
						onNudge: i[27] ||= (e) => v(p).resizeWithKeyboard(5, e)
					})]),
					m("th", null, [s($, {
						label: "最近活动",
						type: "date",
						value: v(c).filters.usedDate,
						active: e.active,
						onChange: i[28] ||= (t) => e.owner.updateFilters({ usedDate: t })
					}, null, 8, ["value", "active"]), s(R, {
						label: "最近活动",
						onStart: i[29] ||= (e) => v(p).resize(6, e),
						onNudge: i[30] ||= (e) => v(p).resizeWithKeyboard(6, e)
					})]),
					m("th", null, [i[38] ||= T("备注 / 原因", -1), s(R, {
						label: "备注 / 原因",
						onStart: i[31] ||= (e) => v(p).resize(7, e),
						onNudge: i[32] ||= (e) => v(p).resizeWithKeyboard(7, e)
					})]),
					m("th", null, [i[39] ||= T("操作", -1), s(R, {
						label: "操作",
						onStart: i[33] ||= (e) => v(p).resize(8, e),
						onNudge: i[34] ||= (e) => v(p).resizeWithKeyboard(8, e)
					})])
				])])]),
				_: 1
			}, 8, [
				"items",
				"selected",
				"column-widths",
				"table-width",
				"busy",
				"loading",
				"error",
				"open-action",
				"onToggle",
				"onCopy",
				"onAction"
			])], 544),
			s(F, {
				compact: "",
				page: v(c).page,
				size: v(c).pageSize,
				total: v(c).total,
				busy: v(c).loading,
				"page-sizes": [
					10,
					20,
					30,
					50,
					100
				],
				label: "邮箱资源分页",
				"onUpdate:page": e.owner.setPage,
				"onUpdate:size": e.owner.setSize
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 8, He));
	}
}), nt = ["aria-busy"], rt = { class: "em-dialog-head" }, it = { class: "em-dialog-body" }, at = {
	key: 0,
	class: "em-error",
	role: "alert"
}, ot = { class: "em-field" }, st = ["value", "disabled"], ct = ["value"], lt = { class: "em-field" }, ut = [
	"value",
	"placeholder",
	"disabled"
], dt = { class: "em-help" }, ft = {
	key: 1,
	class: "em-field"
}, pt = ["value", "disabled"], mt = {
	key: 2,
	class: "em-preview",
	"aria-label": "导入前检查"
}, ht = { class: "em-stats" }, gt = { key: 0 }, _t = { key: 1 }, vt = { class: "em-dialog-foot" }, yt = ["disabled"], bt = ["disabled"], xt = /* @__PURE__ */ t({
	__name: "EmailLocalImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, r = t.owner.state, i = C();
		return se(i, () => r.open, () => t.active), (t, o) => (n(), w("dialog", {
			ref_key: "dialog",
			ref: i,
			class: "em-dialog",
			"data-email-local-import": "",
			"aria-labelledby": "emailLocalImportTitle",
			"aria-busy": v(r).busy || v(r).loading,
			onCancel: o[7] ||= _((t) => e.owner.close(), ["prevent"]),
			onClick: o[8] ||= (t) => t.target === i.value && e.owner.close()
		}, [
			m("div", rt, [o[9] ||= m("div", null, [m("h3", { id: "emailLocalImportTitle" }, "导入邮箱资源"), m("p", null, "手动补充本地库存；Outlook 和通用 API 保留原格式，Butler 类型每行粘贴一个完整 iCloud HME 地址。")], -1), m("button", {
				class: "em-button",
				"aria-label": "关闭邮箱导入",
				onClick: o[0] ||= (t) => e.owner.close()
			}, "关闭")]),
			m("div", it, [
				v(r).error ? (n(), w("p", at, b(v(r).error), 1)) : l("", !0),
				m("label", ot, [o[10] ||= T("导入类型", -1), m("select", {
					"aria-label": "导入类型",
					value: v(r).source,
					disabled: v(r).busy,
					onChange: o[1] ||= (t) => e.owner.update({ source: t.target.value })
				}, [(n(!0), w(d, null, a(v(X), (e, t) => (n(), w("option", {
					key: t,
					value: t
				}, b(e.label), 9, ct))), 128))], 40, st)]),
				o[16] ||= m("p", { class: "em-help" }, "注册任务只领取本地可用库存；Butler 导入会交接原地址，不自动生成邮箱。", -1),
				m("label", lt, [o[11] ||= T("邮箱资源", -1), m("textarea", {
					"aria-label": "邮箱资源",
					value: v(r).text,
					placeholder: v(X)[v(r).source].placeholder,
					disabled: v(r).busy,
					onInput: o[2] ||= (t) => e.owner.update({ text: t.target.value })
				}, null, 40, ut)]),
				m("p", dt, b(v(X)[v(r).source].hint), 1),
				v(r).source === "generic_api" ? (n(), w("label", ft, [
					o[12] ||= T("批次有效期（可选）", -1),
					m("input", {
						"aria-label": "批次有效期",
						type: "text",
						value: v(r).expiresAt,
						disabled: v(r).busy,
						placeholder: "2026-12-01T12:00:00+08:00",
						onInput: o[3] ||= (t) => e.owner.update({ expiresAt: t.target.value })
					}, null, 40, pt),
					o[13] ||= m("small", null, "只补充未在第三字段填写有效期的通用 API 邮箱；留空保留旧两段格式，不会推算有效期。", -1)
				])) : l("", !0),
				v(r).preview ? (n(), w("section", mt, [
					o[15] ||= m("strong", null, "导入前检查", -1),
					m("div", ht, [(n(!0), w(d, null, a([
						["输入行数", v(r).preview.total_lines],
						["可解析", v(r).preview.valid],
						["可新增", v(r).preview.new],
						["已存在", v(r).preview.existing],
						["输入重复", v(r).preview.duplicate_in_input],
						["无效行", v(r).preview.invalid]
					], (e) => (n(), w("div", { key: String(e[0]) }, [m("strong", null, b(e[1] || 0), 1), m("span", null, b(e[0]), 1)]))), 128))]),
					v(r).preview.extra_fields ? (n(), w("p", gt, "检测到 " + b(v(r).preview.extra_fields) + " 个多余字段，导入时会忽略。", 1)) : l("", !0),
					v(r).preview.invalid_rows?.length ? (n(), w("details", _t, [o[14] ||= m("summary", null, "无效行详情", -1), (n(!0), w(d, null, a(v(r).preview.invalid_rows, (e) => (n(), w("p", { key: e.line }, "第 " + b(e.line) + " 行：" + b(e.reason), 1))), 128))])) : l("", !0)
				])) : l("", !0)
			]),
			m("div", vt, [
				m("button", {
					class: "em-button",
					onClick: o[4] ||= (t) => e.owner.close()
				}, "取消"),
				m("button", {
					class: "em-button",
					disabled: v(r).loading || v(r).busy,
					onClick: o[5] ||= (t) => e.owner.preview()
				}, b(v(r).loading ? "解析中…" : "解析预览"), 9, yt),
				m("button", {
					class: "em-button em-primary",
					"data-local-submit": "",
					disabled: v(r).busy || v(r).loading || !v(r).text.trim() || !!v(r).preview && !v(r).preview.new,
					onClick: o[6] ||= (t) => e.owner.submit()
				}, b(v(r).busy ? "正在导入…" : "导入到邮箱池"), 9, bt)
			])
		], 40, nt));
	}
}), St = ["aria-busy"], Ct = { class: "em-dialog-head" }, wt = { id: "emailButlerImportDescription" }, Tt = { class: "em-dialog-body" }, Et = {
	key: 0,
	class: "em-dialog-fields"
}, Dt = { class: "em-field" }, Ot = ["value", "disabled"], kt = ["value"], At = { class: "em-field" }, jt = ["value", "disabled"], Mt = {
	key: 1,
	class: "em-error",
	role: "alert"
}, Nt = {
	key: 2,
	role: "status",
	"aria-live": "polite"
}, Pt = {
	key: 3,
	class: "em-preview",
	"aria-label": "Butler 导入结果"
}, Ft = ["max", "value"], It = { class: "em-stats" }, Lt = {
	role: "status",
	"aria-live": "polite"
}, Rt = { class: "em-help em-preserve-lines" }, zt = { key: 1 }, Bt = { key: 2 }, Vt = { key: 3 }, Ht = { class: "em-dialog-foot" }, Ut = ["disabled"], Wt = ["disabled"], Gt = ["disabled"], Kt = ["disabled"], qt = /* @__PURE__ */ t({
	__name: "EmailButlerImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, i = t.owner.state, o = C();
		se(o, () => i.open, () => t.active);
		let c = y(() => Number(i.batch?.imported || 0) + Number(i.batch?.skipped || 0) + Number(i.batch?.failed || 0) + Number(i.batch?.unknown || 0)), u = y(() => t.active && !!i.request && !i.open && ![
			"completed",
			"succeeded",
			"done",
			"cancelled"
		].includes(i.batch?.status || ""));
		return (t, f) => (n(), w(d, null, [u.value ? (n(), w("button", {
			key: 0,
			class: "em-recovery em-button",
			"aria-label": "查看 Butler 导入进度",
			onClick: f[0] ||= (t) => e.owner.open()
		}, b(v(i).batch ? `Butler 导入${e.owner.isRunning.value ? "中" : "结果"} · 已导入 ${v(i).batch.imported || 0} / ${v(i).batch.total || 0} · 查看进度` : "Butler 导入请求响应缺失 · 查看进度"), 1)) : l("", !0), m("dialog", {
			ref_key: "dialog",
			ref: o,
			class: "em-dialog",
			"data-email-butler-import": "",
			"aria-labelledby": "emailButlerImportTitle",
			"aria-describedby": "emailButlerImportDescription",
			"aria-busy": v(i).busy || v(i).polling,
			onCancel: f[10] ||= _((t) => e.owner.close(), ["prevent"]),
			onClick: f[11] ||= (t) => t.target === o.value && e.owner.close()
		}, [
			m("div", Ct, [m("div", null, [f[12] ||= m("h3", { id: "emailButlerImportTitle" }, "从 Butler 导入邮箱", -1), m("p", wt, b(v(i).request ? "导入进度会自动保存，可随时关闭窗口。" : "从 Butler 分配长期租用的邮箱，加入本地库存后使用。"), 1)]), m("button", {
				class: "em-button",
				"aria-label": "关闭 Butler 导入窗口",
				onClick: f[1] ||= (t) => e.owner.close()
			}, "关闭")]),
			m("div", Tt, [
				v(i).request ? l("", !0) : (n(), w("div", Et, [
					m("label", Dt, [f[13] ||= T("邮箱类型", -1), m("select", {
						"aria-label": "Butler 邮箱类型",
						value: v(i).filters.provider,
						disabled: v(i).storageError || v(i).busy,
						onChange: f[2] ||= (t) => e.owner.changeFilters({ provider: t.target.value })
					}, [(n(!0), w(d, null, a(v(i).providers, (e) => (n(), w("option", {
						key: e.value,
						value: e.value
					}, b(e.label), 9, kt))), 128))], 40, Ot)]),
					m("label", At, [f[14] ||= T("导入数量", -1), m("input", {
						"aria-label": "Butler 导入数量",
						type: "number",
						min: "1",
						step: "1",
						inputmode: "numeric",
						value: v(i).filters.count,
						disabled: v(i).storageError || v(i).busy,
						onInput: f[3] ||= (t) => e.owner.changeFilters({ count: Number(t.target.value) })
					}, null, 40, jt)]),
					f[15] ||= m("p", { class: "em-help" }, "不足时按预览可用数量导入，确认后由 Butler 分配完整地址。", -1)
				])),
				v(i).error ? (n(), w("p", Mt, b(v(i).error), 1)) : l("", !0),
				v(i).request ? l("", !0) : (n(), w("p", Nt, b(v(i).previewing ? "正在查询当前可用数量…" : e.owner.availability.value), 1)),
				v(i).request ? (n(), w("section", Pt, [
					m("h4", null, b(e.owner.batchTitle.value), 1),
					v(i).batch ? (n(), w(d, { key: 0 }, [
						m("progress", {
							max: Math.max(Number(v(i).batch.total || 0), 1),
							value: Math.min(c.value, Number(v(i).batch.total || 0)),
							"aria-label": "邮箱导入进度"
						}, null, 8, Ft),
						m("div", It, [(n(!0), w(d, null, a([
							["已导入", v(i).batch.imported],
							["待处理", v(i).batch.pending],
							["租用中", v(i).batch.submitting],
							["已跳过", v(i).batch.skipped],
							["失败", Number(v(i).batch.failed || 0) + Number(v(i).batch.unknown || 0)]
						], (e) => (n(), w("div", { key: String(e[0]) }, [m("strong", null, b(e[1] || 0), 1), m("span", null, b(e[0]), 1)]))), 128))]),
						m("p", Lt, "已处理 " + b(c.value) + " / " + b(v(i).batch.total || 0) + " 个，本次请求 " + b(v(i).batch.requested || 0) + " 个。", 1)
					], 64)) : l("", !0),
					s(B, {
						label: v(le)(e.owner.batchTitle.value),
						title: e.owner.batchDetails.value,
						tone: v(i).batch?.status === "cancelled" ? "neutral" : v(i).batch?.failed ? "warning" : "active"
					}, {
						details: r(() => [T(b(e.owner.batchDetails.value), 1)]),
						_: 1
					}, 8, [
						"label",
						"title",
						"tone"
					]),
					m("p", Rt, b(v(i).batch?.status === "cancelled" ? "已停止后续导入，原结果与租约保留。" : e.owner.isRunning.value || v(i).resumePending ? "可以关闭窗口，导入会在后台继续。" : v(i).batch?.can_retry ? "可继续原批次处理剩余邮箱，已导入的邮箱会保留。" : "已保存原导入记录。"), 1),
					v(i).request.filters ? (n(), w("small", zt, "来源：" + b(v(Z).find((e) => e.value === v(i).request?.filters?.provider)?.label || v(i).request.filters.provider) + " · 原请求数量 " + b(v(i).request.filters.count), 1)) : l("", !0),
					v(i).batch ? (n(), w("small", Bt, "批次：" + b(v(i).batch.batch_id), 1)) : l("", !0),
					v(i).request ? (n(), w("small", Vt, "原请求：" + b(v(i).request.request_id), 1)) : l("", !0)
				])) : l("", !0)
			]),
			m("div", Ht, [
				m("button", {
					class: "em-button",
					onClick: f[4] ||= (t) => e.owner.close()
				}, b(e.owner.isRunning.value || v(i).resumePending ? "关闭，后台继续" : "关闭"), 1),
				e.owner.canCancel.value ? (n(), w("button", {
					key: 0,
					class: "em-button em-danger",
					disabled: v(i).busy,
					onClick: f[5] ||= (t) => e.owner.cancel()
				}, b(v(i).busy ? "正在终止…" : "终止批次"), 9, Ut)) : l("", !0),
				e.owner.canReset.value ? (n(), w("button", {
					key: 1,
					class: "em-button",
					disabled: v(i).busy || v(i).polling,
					onClick: f[6] ||= (t) => e.owner.reset()
				}, "新建导入", 8, Wt)) : l("", !0),
				v(i).request ? e.owner.canRetry.value ? (n(), w("button", {
					key: 3,
					class: "em-button em-primary",
					onClick: f[9] ||= (t) => e.owner.retry()
				}, b(v(i).batch ? "继续原批次" : "重试原请求"), 1)) : l("", !0) : (n(), w(d, { key: 2 }, [m("button", {
					class: "em-button",
					disabled: v(i).busy || v(i).previewing || v(i).storageError,
					onClick: f[7] ||= (t) => e.owner.preview()
				}, "刷新可用数量", 8, Gt), m("button", {
					class: "em-button em-primary",
					disabled: v(i).busy || v(i).previewing || v(i).storageError || !v(i).preview?.selected,
					onClick: f[8] ||= (t) => e.owner.apply()
				}, b(v(i).preview?.selected ? `开始导入 ${v(i).preview.selected} 个` : "开始导入"), 9, Kt)], 64))
			])
		], 40, St)], 64));
	}
}), Jt = { class: "em-page" }, Yt = /* @__PURE__ */ t({
	__name: "EmailPageShell",
	props: {
		api: {},
		deps: {},
		initialView: {},
		initialVisible: { type: Boolean }
	},
	setup(e, { expose: t }) {
		let r = e, i = C(r.initialVisible || !1), a = C(!document.hidden), o = pe(r.api, r.deps), c = {
			...r.deps,
			async onInventoryChanged() {
				o.refresh(), await r.deps.onInventoryChanged();
			}
		}, l = me(r.api, c), u = xe(r.api, c, { storage: {
			getItem: (e) => localStorage.getItem(e),
			setItem: (e, t) => localStorage.setItem(e, t),
			removeItem: (e) => localStorage.removeItem(e)
		} }), d = y(() => u.state.request ? u.isRunning.value ? `Butler 导入中 · ${u.state.batch?.imported || 0}/${u.state.batch?.total || 0}` : "查看 Butler 导入" : "从 Butler 导入");
		function f() {
			let e = i.value && a.value;
			o.setActive(e), l.setActive(e), u.setActive(e);
		}
		function p() {
			l.close(), u.close();
		}
		function m(e) {}
		function g(e) {
			i.value !== e && (i.value = e, e || p(), f());
		}
		async function _(e) {
			l.open(e || ([
				"outlook",
				"generic_api",
				"email_butler"
			].includes(o.state.filters.source) ? o.state.filters.source : "outlook"));
		}
		async function b() {
			await u.open();
		}
		function x() {
			a.value = !document.hidden, f();
		}
		return document.addEventListener("visibilitychange", x), f(), h(() => {
			document.removeEventListener("visibilitychange", x), o.dispose(), l.dispose(), u.dispose();
		}), t({
			setView: m,
			setVisible: g,
			refreshInventory: o.refresh,
			openImport: _,
			openButlerImport: b,
			closeDialogs: p
		}), (e, t) => (n(), w("div", Jt, [
			s(tt, {
				owner: v(o),
				active: i.value && a.value,
				"butler-label": d.value,
				onLocalImport: t[0] ||= (e) => _(),
				onButlerImport: b
			}, null, 8, [
				"owner",
				"active",
				"butler-label"
			]),
			s(xt, {
				owner: v(l),
				active: i.value && a.value
			}, null, 8, ["owner", "active"]),
			s(qt, {
				owner: v(u),
				active: i.value && a.value
			}, null, 8, ["owner", "active"])
		]));
	}
});
// src/api/email.ts
function Xt(e = (e, t) => k(e, t, e.startsWith("/api/bulk-mutations/") || e === "/api/outlook/status-bulk" || e === "/api/outlook/delete-bulk" ? N : ce)) {
	let t = (t, n) => e(t, { signal: n }), n = (t, n, r) => e(t, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(n),
		...r ? { signal: r } : {}
	});
	return {
		async inventory({ page: e, pageSize: n, filters: r }, i) {
			let { source: a, q: o, status: s, usedDate: c, usage: l } = r, u = new URLSearchParams({
				paged: "1",
				page: String(e),
				page_size: String(n),
				source: a,
				q: o,
				status: s,
				used_date: c,
				usage: String(l || "")
			}), d = await t(`/api/outlook?${u}`, i);
			return {
				items: d.items || [],
				total: Math.max(0, Number(d.total) || 0),
				facets: d.facets || {}
			};
		},
		secret: (e, n) => t(`/api/outlook/secret?${new URLSearchParams({
			...e,
			field: "copy_line"
		})}`, n),
		secrets: (e, t) => n("/api/outlook/secret-bulk", {
			items: e,
			field: "copy_line"
		}, t),
		status: (e) => n("/api/outlook/status", e),
		bulkStatus: async (t, n) => M(await j(e, "/api/outlook/status-bulk", t, n), "email", "update"),
		delete: (e) => n("/api/outlook/delete", e),
		bulkDelete: async (t, n) => M(await j(e, "/api/outlook/delete-bulk", t, n), "email", "delete"),
		localPreview: (e, t) => n("/api/outlook/import-preview", e, t),
		localImport: (e) => n("/api/outlook/import", e),
		options: (e) => t("/api/email-butler/import-options", e),
		butlerPreview: (e, t) => n("/api/email-butler/import-preview", e, t),
		createBatch: (e) => n("/api/email-butler/imports", e),
		batch: (e, n) => t(`/api/email-butler/imports/${encodeURIComponent(e)}`, n),
		retryBatch: (e, t) => n(`/api/email-butler/imports/${encodeURIComponent(e)}/retry`, t),
		cancelBatch: (t) => e(`/api/email-butler/imports/${encodeURIComponent(t)}/cancel`, { method: "POST" })
	};
}
// src/email.ts
function Zt(e, t) {
	let n = x(Yt, {
		api: Xt(),
		deps: t,
		initialVisible: t.visible || !1
	}), r = n.mount(e);
	return {
		setView: r.setView,
		setVisible: r.setVisible,
		refreshInventory: r.refreshInventory,
		openImport: r.openImport,
		openButlerImport: r.openButlerImport,
		closeDialogs: r.closeDialogs,
		destroy: () => n.unmount()
	};
}
export { Zt as mountEmail };
