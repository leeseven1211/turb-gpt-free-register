import { $ as e, B as t, C as n, F as r, G as i, H as a, K as o, L as s, S as c, Z as l, _ as u, c as d, d as f, dt as p, g as m, h, j as g, k as _, l as v, lt as y, m as b, mt as x, n as S, pt as C, s as w, tt as T, v as E, x as D } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { n as O, r as k, t as A } from "./client-B5R_MNgP.js";
import { n as j, t as M } from "./pagination-Zv8HJD-5.js";
import { a as N, i as P, r as F, t as I } from "./bulkMutations-3wwPI3-H.js";
import { n as L, r as R, t as ee } from "./ListFilterSummary-DYPOWdLS.js";
import { t as z } from "./ListResult-V97G8jWC.js";
import { t as te } from "./ListPagination-JnIXFJcm.js";
import { n as B, t as V } from "./time-DOD6oyhP.js";
import { n as ne, t as H } from "./ColumnResizer-a0P1Gypo.js";
import { t as re } from "./TableState-0Tih13KL.js";
import { t as ie } from "./ListToolbar-BhIFtclu.js";
import { i as ae, n as oe, r as se, t as ce } from "./PopoverTrigger-CyZVnFyy.js";
import { t as U } from "./useNativeDialog-DfoB6vAx.js";
import { r as le } from "./taskIds-BlchWwUp.js";
// src/features/email/presentation.ts
var W = {
	all: "全部邮箱池",
	outlook: "Outlook",
	generic_api: "通用 API",
	cloudflare_domain: "域名邮箱",
	icloud_hide: "iCloud 隐藏邮箱",
	email_butler: "Butler 本地邮箱"
}, G = {
	available: "可用",
	used: "已用",
	pending_sync: "导入处理中",
	tombstone: "本地已删除",
	replaced: "换绑后邮箱",
	failed: "失败",
	disabled: "已停用"
}, K = {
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
}, q = (e) => ({
	source: e.source,
	email: e.email
}), J = (e) => `${e.source}|${e.email}`, Y = (e) => e instanceof Error ? e.message : String(e);
function ue(e, t = 10) {
	let n = Array.from(e);
	return n.length > t ? n.slice(0, t - 1).join("") + "…" : e;
}
function X(e) {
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
function de(e) {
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
function Z(e, t) {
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
			o() && !O(t) && (e.error = Y(t));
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
function fe(t, n) {
	let r = e({
		items: [],
		total: 0,
		page: 1,
		size: 20,
		filters: {
			source: "all",
			q: "",
			status: "",
			used_date: "",
			usage: ""
		},
		facets: {},
		selected: /* @__PURE__ */ new Map(),
		loading: !1,
		error: "",
		busy: !1,
		pendingCommandId: ""
	}), i, a = Z(r, async (e, n) => {
		for (let i = 0; i < 2; i++) {
			let a = await t.inventory({
				page: r.page,
				size: r.size,
				...r.filters
			}, e);
			if (!n()) return;
			r.total = Math.max(0, Number(a.total) || 0);
			let o = j(r.total, r.size);
			if (r.page > o) {
				if (r.page = o, !i) continue;
				throw Error("列表范围已变化，请刷新后重试");
			}
			r.items = a.items || [], r.facets = a.facets || {};
			break;
		}
	});
	function o(e) {
		let t = Object.keys(e).filter((t) => e[t] !== r.filters[t]);
		t.length && (Object.assign(r.filters, e), r.page = 1, t.some((e) => e !== "q") && r.selected.clear(), a.schedule(t.every((e) => e === "q") ? 250 : 0));
	}
	function s(e, t) {
		t ? r.selected.set(J(e), q(e)) : r.selected.delete(J(e));
	}
	function c(e) {
		for (let t of r.items) s(t, e);
	}
	async function l() {
		try {
			await n.onInventoryChanged();
		} catch (e) {
			n.notify(`显示刷新失败：${Y(e)}`, { tone: "warning" });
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
				e instanceof I ? n.notify(e.message, { tone: "warning" }) : n.notify(`操作失败：${Y(e)}`, { tone: "error" });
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
		let e = Array.from(r.selected.values(), q), i = r.filters.source;
		e.length && !r.busy && await u(async () => {
			if (!await n.confirm(`确定从本地邮箱池移除选中的 ${e.length} 个邮箱吗？\n\n仅本地移除，不抹历史；存在本地址账号或换绑账号时会跳过；已用、未知或有成功历史的地址保留租约；母子地址分别判断，保留必要收码资料。`)) return;
			let a = await t.bulkDelete({
				items: e,
				source: i
			}, d);
			r.pendingCommandId = "";
			let o = Array.isArray(a.deleted) ? a.deleted : [], s = new Set(e.map(J)), c = new Set(o.map(J).filter((e) => s.has(e)));
			for (let e of c) r.selected.delete(e);
			c.size && (r.items = r.items.filter((e) => !c.has(J(e))), r.total = Math.max(0, r.total - c.size));
			let u = a.lease_retained_count ?? o.filter((e) => e.sync?.lease_retained).length;
			f(`已删除 ${a.deleted_count ?? c.size} 个`, a.skipped, u), await l();
		});
	}
	async function m(e) {
		let i = Array.from(r.selected.values(), q), a = r.filters.source;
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
			for (let e of c) i.some((t) => J(t) === J(e)) && r.selected.delete(J(e));
			f(`已更新 ${s.updated_count ?? c.length} 个`, s.skipped), await l();
		});
	}
	async function h(e, i) {
		let a = q(e);
		await u(async () => {
			if (i === "delete") {
				if (!await n.confirm(`确定从本地邮箱池移除 ${a.email}？\n\n仅本地移除，不抹历史；存在本地址账号或换绑账号时会跳过；已用、未知或有成功历史的地址保留租约；母子地址分别判断，保留必要收码资料。`)) return;
				let e = await t.delete(a);
				e.deleted ? (r.selected.delete(J(a)), r.items = r.items.filter((e) => J(e) !== J(a)), r.total = Math.max(0, r.total - 1), n.notify(e.sync?.message || "本地已移除，保留使用历史", { tone: "success" }), await l()) : n.notify(e.reason ? `未能移除：${e.reason}` : "邮箱未能移除", { tone: "warning" });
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
		let r = q(e);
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
		let e = r.items.map(q);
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
			Object.assign(r.filters, {
				source: "all",
				q: "",
				status: "",
				used_date: "",
				usage: ""
			}), r.selected.clear(), r.page = 1, a.schedule();
		},
		setPage(e) {
			Number.isSafeInteger(e) && (r.page = M(e, r.total, r.size), a.schedule());
		},
		setSize(e) {
			!Number.isSafeInteger(e) || e < 1 || e > 500 || (r.size = e, r.page = 1, a.schedule());
		}
	};
}
// src/features/email/useLocalImport.ts
var Q = {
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
function pe(t, n) {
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
			return d === o && !O(e) && (r.error = Y(e)), null;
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
					details: Y(e)
				});
			}
		} catch (e) {
			let t = e instanceof A && e.status >= 400 && e.status < 500;
			n.notify(t ? "导入被拒绝" : "导入结果未确认", {
				tone: "error",
				details: `${Y(e)}。${t ? "已保留原素材。" : "已保留原素材，请先核对库存。系统不会自动重复提交。"}`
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
			r.open = !0, Q[e] && r.source !== e && d({ source: e });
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
var me = [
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
}, ve = "turb.butler-import.v1", ye = (e) => [
	"completed",
	"succeeded",
	"done"
].includes(e || ""), be = (e) => [
	"pending",
	"queued",
	"running",
	"processing"
].includes(e || ""), xe = (e) => JSON.stringify([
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
function Se(t, n, r) {
	let i = e({
		open: !1,
		filters: {
			provider: "icloud_hme",
			count: 10
		},
		providers: [...me],
		preview: null,
		request: null,
		batch: null,
		busy: !1,
		polling: !1,
		previewing: !1,
		error: "",
		storageError: !1,
		resumePending: null
	}), a = !1, o = !1, s = 0, c = 0, l, u, d, f, p, m = null, h = -1, g = 0, _ = null, v = r.now || Date.now, y = () => a && !document.hidden && !o;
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
		i.request && r.storage.setItem(ve, JSON.stringify({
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
	let w = b(() => be(i.batch?.status)), T = b(() => i.batch?.status === "cancelled" || !!i.batch && !i.batch.can_retry && !Number(i.batch.unknown || i.batch.internal_unknown_count || 0) && [
		"completed",
		"succeeded",
		"done",
		"partial",
		"partial_success",
		"failed",
		"rejected"
	].includes(i.batch.status)), E = b(() => !!i.request && !i.busy && !i.polling && i.batch?.status !== "cancelled" && !w.value && !i.resumePending && (!i.batch || i.batch.can_retry === !0)), D = b(() => !!i.batch && i.batch.can_cancel !== !1 && i.batch.status !== "cancelled" && !ye(i.batch.status)), k = b(() => {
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
	}), j = b(() => {
		let e = i.batch;
		if (!e) return "可以关闭窗口，已保存原请求；重新打开后可恢复结果。";
		let t = [e.status === "cancelled" ? "已停止后续导入。已导入邮箱、原租约和失败记录均保留；已发出的请求仍会保存结果。" : w.value || i.resumePending ? "可以关闭窗口，导入会在后台继续；刷新页面也能恢复。" : e.can_retry ? "可继续原批次处理剩余邮箱，已导入的邮箱会保留。" : "已导入的邮箱已加入本地库存，可以关闭窗口或新建导入。"];
		for (let n of e.blocked_by || []) t.push(ge[n] || `等待准入（${n}）`);
		e.error_code && t.push(`${_e[e.error_code] || "批次异常"}（${e.error_code}）`);
		for (let [n, r] of Object.entries(e.error_counts || {})) t.push(`${_e[n] || "处理异常"}（${n}）：${r} 个`);
		return e.internal_unknown_count && t.push(`原请求仍有 ${e.internal_unknown_count} 个待核实回执，保留原批次恢复；内部状态：${e.internal_status || "未记录"}。`), t.join("\n");
	}), M = b(() => {
		let e = i.preview;
		if (!e) return "";
		let t = Object.entries(he).filter(([t]) => Number.isSafeInteger(e.availability_buckets?.[t]) && Number(e.availability_buckets?.[t]) > 0).map(([t, n]) => `${n} ${e.availability_buckets[t]} 个`);
		return `当前可用 ${Number(e.available || 0)} 个 · 本次可导入 ${Number(e.selected || 0)} 个。${t.length ? `${Number.isSafeInteger(e.resource_total) ? `当前查询范围 ${e.resource_total} 个` : "当前查询范围"}：${t.join(" · ")}。` : ""}Butler“未租用”不等于可用于 OpenAI。查询不占用库存；确认后由 Butler 分配地址，导入时再核对本地占用。`;
	});
	function N() {
		clearTimeout(p), y() && i.batch && i.batch.status !== "cancelled" && (w.value || i.resumePending) && (p = setTimeout(() => void B(), 2e3));
	}
	function P() {
		let e = Number(i.batch?.imported || 0);
		!e || e === h || _ || w.value && h >= 0 && v() - g < 15e3 || (_ = Promise.resolve().then(() => n.onInventoryChanged()).then(() => {
			h = e;
		}, (e) => {
			i.error = `邮箱已导入，但显示未完全刷新：${Y(e)}`;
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
		i.resumePending && (be(n.status) || xe(n) !== i.resumePending) && (i.resumePending = null), i.batch = n, n.status === "cancelled" && (i.resumePending = null, c++, u?.abort(), i.polling = !1, clearTimeout(p));
		try {
			x();
		} catch {
			i.error = "原请求已保存，批次编号暂未写入浏览器；重开后将恢复原请求。";
		}
		P();
	}
	async function I() {
		if (!y() || !i.open || i.request || i.busy) return;
		let e = { ...i.filters };
		if (S(), i.error = "", !me.some((t) => t.value === e.provider)) {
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
			if (n !== s || !y() || !i.open || JSON.stringify(e) !== JSON.stringify(i.filters)) return;
			if (!r.preview_token) throw Error("可用数量查询未返回有效结果，请刷新数量");
			i.preview = {
				...r,
				filters: e
			}, r.selected || (i.error = "当前没有可用于 OpenAI 的邮箱，请在 Butler 按目标服务核对来源状态、历史占用和冷却限制后刷新数量。");
		} catch (e) {
			n === s && !O(e) && (i.error = `查询可用数量失败：${Y(e)}`);
		} finally {
			n === s && (i.previewing = !1);
		}
	}
	function L(e) {
		i.request || (Object.assign(i.filters, e), S(), i.error = "", y() && i.open && (f = setTimeout(() => void I(), 400)));
	}
	async function R() {
		if (i.open = !0, i.storageError) return;
		if (i.batch) {
			await B();
			return;
		}
		if (i.request) {
			i.error = "上次导入未收到响应，请重试原请求恢复结果。";
			return;
		}
		if (!y()) return;
		d = new AbortController();
		let e = s;
		try {
			let n = await t.options(d.signal);
			if (e !== s || !y() || !i.open) return;
			n.providers?.length && (i.providers = n.providers);
		} catch (t) {
			e === s && !O(t) && (i.error = `读取导入选项失败：${Y(t)}`);
		}
		e === s && await I();
	}
	function ee() {
		i.open = !1, S();
	}
	async function z() {
		if (i.busy || i.polling || !i.request || i.batch?.status === "cancelled" || i.batch && !i.batch.can_retry) return;
		let e = {
			request_id: i.request.request_id,
			preview_token: i.request.preview_token
		}, n = i.batch;
		i.busy = !0, i.error = "";
		try {
			let r = await (n ? t.retryBatch(n.batch_id, e) : t.createBatch(e));
			n && (i.resumePending = xe(n)), F(r);
		} catch (e) {
			if (!i.batch && e instanceof A && [
				"import_preview_not_found",
				"import_preview_expired",
				"import_preview_empty",
				"import_snapshot_conflict"
			].includes(e.code)) try {
				r.storage.removeItem(ve), i.request = null, S(), i.error = `导入尚未开始：${Y(e)}。请重新预览。`;
			} catch {
				i.error = "导入尚未开始，但原记录暂未清除；请恢复浏览器存储后重试原请求。";
			}
			else i.error = `导入请求失败：${Y(e)}。请${i.batch ? "继续原批次" : "重试原请求"}恢复，已保留原编号。`;
		} finally {
			i.busy = !1, N();
		}
	}
	async function te() {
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
				await z();
			}
		}
	}
	async function B() {
		if (m) return m;
		if (!y() || !i.batch || i.busy) return;
		clearTimeout(p);
		let e = ++c, n = i.batch.batch_id;
		u = new AbortController(), i.polling = !0;
		let r = (async () => {
			try {
				let r = await t.batch(n, u.signal);
				if (e !== c || !y() || i.batch?.batch_id !== n) return;
				i.error = "", F(r);
			} catch (t) {
				e === c && !O(t) && (i.error = `暂时无法读取原批次：${Y(t)}。请重开此窗口恢复查看。`);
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
			if (F(n), n.batch.status !== "cancelled" && !ye(n.batch.status)) throw Error("服务端未返回终止回执");
			c++, u?.abort(), m = null, i.polling = !1;
		} catch (e) {
			i.error = `终止请求失败：${Y(e)}。已保留原批次，请重试终止或查看原批次状态。`;
		} finally {
			i.busy = !1, N();
		}
	}
	async function ne() {
		if (!(!T.value || i.busy || i.polling)) {
			try {
				r.storage.removeItem(ve);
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
		open: R,
		close: ee,
		preview: I,
		changeFilters: L,
		apply: te,
		retry: z,
		poll: B,
		cancel: V,
		reset: ne,
		setActive(e) {
			o || e === a || (a = e, e ? i.batch ? B() : i.open && !i.request && R() : C());
		},
		dispose() {
			o = !0, C(), window.removeEventListener("storage", H);
		}
	};
}
// src/features/email/EmailOverview.vue?vue&type=script&setup=true&lang.ts
var Ce = ["aria-busy"], we = { class: "em-heading" }, Te = { class: "em-actions" }, Ee = ["aria-expanded"], De = ["disabled"], Oe = {
	key: 0,
	class: "em-error",
	role: "alert"
}, ke = { class: "em-source-cards" }, Ae = { class: "em-source-title" }, je = { class: "em-source-number" }, Me = { key: 0 }, Ne = {
	key: 1,
	role: "status"
}, Pe = { class: "em-import-prompt" }, Fe = { class: "em-actions" }, Ie = /* @__PURE__ */ n({
	__name: "EmailOverview",
	props: {
		sources: {},
		expanded: { type: Boolean },
		loading: { type: Boolean },
		error: {},
		butlerLabel: {}
	},
	emits: [
		"refresh",
		"expand",
		"source",
		"localImport",
		"butlerImport"
	],
	setup(e, { emit: n }) {
		let a = e, o = n, c = (e) => e === !0 || e === "true", l = (e) => e.kind === "local_pool" || (e.default_visible === void 0 ? c(e.enabled) || c(e.dependency) : c(e.default_visible)), d = b(() => a.sources.filter((e) => !l(e)).length), g = b(() => a.expanded ? a.sources : a.sources.filter(l)), _ = (e) => e.kind !== "on_demand" && !!W[e.source] && e.source !== "all";
		function v(e) {
			return e.kind === "local_pool" ? "本地库存" : c(e.enabled) ? "已启用" : c(e.dependency) ? "收码依赖" : c(e.history_available) || Number(e.total) > 0 ? "历史/已停用" : "未启用";
		}
		return (n, a) => (r(), E("section", {
			class: "em-overview",
			"aria-label": "邮箱资源平台",
			"aria-busy": e.loading
		}, [
			h("div", we, [a[5] ||= h("p", { class: "em-heading-note" }, "仅从本地库存领取邮箱，用完后请从 Butler 或其他来源手动导入。", -1), h("div", Te, [d.value ? (r(), E("button", {
				key: 0,
				class: "em-button",
				"aria-expanded": e.expanded,
				onClick: a[0] ||= (e) => o("expand")
			}, x(e.expanded ? "隐藏未启用" : `显示未启用（${d.value}）`), 9, Ee)) : u("", !0), h("button", {
				class: "em-button ui-refresh-button",
				disabled: e.loading,
				onClick: a[1] ||= (e) => o("refresh")
			}, x(e.loading ? "刷新中…" : "刷新资源"), 9, De)])]),
			e.error ? (r(), E("p", Oe, [D(x(e.error) + " ", 1), h("button", {
				class: "em-button",
				onClick: a[2] ||= (e) => o("refresh")
			}, "重试")])) : u("", !0),
			h("div", ke, [(r(!0), E(f, null, s(g.value, (e) => (r(), m(t(_(e) ? "button" : "article"), {
				key: e.source,
				type: _(e) ? "button" : void 0,
				class: p(["em-source-card", { "is-clickable": _(e) }]),
				onClick: (t) => _(e) && o("source", e.source)
			}, {
				default: i(() => [
					h("div", Ae, [h("strong", null, x(e.label || y(W)[e.source] || e.source), 1), h("span", null, x(v(e)), 1)]),
					h("strong", je, x(e.kind === "on_demand" ? "按需" : e.available ?? 0), 1),
					h("p", null, x(e.kind === "on_demand" ? "运行时领取 / 创建" : `总数 ${e.total || 0} · 已用 ${e.used || 0} · 失败 ${e.failed || 0} · 停用 ${e.disabled || 0}`), 1),
					e.dependency_reason ? (r(), E("small", Me, x(e.dependency_reason), 1)) : u("", !0)
				]),
				_: 2
			}, 1032, [
				"type",
				"class",
				"onClick"
			]))), 128))]),
			g.value.length ? u("", !0) : (r(), E("p", Ne, x(e.loading ? "正在加载邮箱资源…" : "暂无已启用邮箱服务，可显示未启用的服务。"), 1)),
			h("section", Pe, [a[6] ||= h("div", null, [
				h("span", null, "Email Butler"),
				h("h3", null, "手动补充本地库存"),
				h("p", null, "从 Butler 选择 iCloud HME 母邮箱或子邮箱导入，也可粘贴已有完整地址。注册任务仅领取本地库存。")
			], -1), h("div", Fe, [h("button", {
				class: "em-button em-primary",
				"data-butler-opener": "",
				onClick: a[3] ||= (e) => o("butlerImport")
			}, x(e.butlerLabel), 1), h("button", {
				class: "em-button",
				onClick: a[4] ||= (e) => o("localImport")
			}, "粘贴导入")])])
		], 8, Ce));
	}
}), Le = {
	key: 0,
	class: "em-filter-field"
}, Re = ["aria-label"], ze = ["data-filter-value"], Be = [
	"name",
	"value",
	"checked"
], Ve = ["data-filter-value"], He = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], Ue = { key: 0 }, We = {
	key: 1,
	class: "em-filter-field"
}, Ge = [
	"aria-label",
	"type",
	"value"
], Ke = { class: "list-filter-actions" }, qe = ["disabled"], $ = /* @__PURE__ */ n({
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
		let n = e, o = t, c = T(!1);
		a(() => n.active, (e) => {
			e || (c.value = !1);
		});
		let p = b(() => n.value !== (n.emptyValue || "")), g = b(() => (n.options || []).filter((e) => e.count === void 0 || e.count > 0 || e.value === n.value)), _ = !1;
		function y(e) {
			_ = !1, o("change", e.target.value);
		}
		function S(e) {
			_ || o("change", e.target.value);
		}
		function C(e, t) {
			t.detail <= 0 || (o("change", e), c.value = !1);
		}
		function w() {
			o("change", n.emptyValue || ""), c.value = !1;
		}
		return (t, n) => (r(), m(R, {
			label: e.label,
			active: p.value,
			summary: e.value,
			open: c.value,
			"onUpdate:open": n[5] ||= (e) => c.value = e
		}, {
			default: i(() => [e.options ? (r(), E("div", Le, [D(x(e.label) + " ", 1), h("div", {
				class: "list-filter-options",
				role: "radiogroup",
				"aria-label": e.label
			}, [h("label", {
				class: "list-filter-option",
				"data-filter-value": e.emptyValue || ""
			}, [h("input", {
				type: "radio",
				name: `filter-${e.label}`,
				value: e.emptyValue || "",
				checked: !e.value || e.value === (e.emptyValue || ""),
				onChange: n[0] ||= (t) => o("change", e.emptyValue || ""),
				onClick: n[1] ||= (t) => C(e.emptyValue || "", t)
			}, null, 40, Be), n[6] ||= h("span", null, "全部", -1)], 8, ze), (r(!0), E(f, null, s(g.value, (t) => (r(), E("label", {
				key: t.value,
				class: "list-filter-option",
				"data-filter-value": t.value
			}, [
				h("input", {
					type: "radio",
					name: `filter-${e.label}`,
					value: t.value,
					checked: e.value === t.value,
					onChange: (e) => o("change", t.value),
					onClick: (e) => C(t.value, e)
				}, null, 40, He),
				h("span", null, x(t.label), 1),
				t.count === void 0 ? u("", !0) : (r(), E("small", Ue, x(t.count), 1))
			], 8, Ve))), 128))], 8, Re)])) : (r(), E("label", We, [D(x(e.label) + " ", 1), h("input", {
				"aria-label": e.label,
				type: e.type === "date" ? "date" : "search",
				multiple: !1,
				value: e.value,
				onCompositionstart: n[2] ||= (e) => l(_) ? _.value = !0 : _ = !0,
				onCompositionend: y,
				onInput: S,
				onKeydown: n[3] ||= d(v((e) => c.value = !1, ["prevent"]), ["enter"])
			}, null, 40, Ge)])), h("div", Ke, [h("button", {
				type: "button",
				disabled: !p.value,
				onClick: w
			}, "清除此列", 8, qe), h("button", {
				type: "button",
				class: "list-filter-primary",
				onClick: n[4] ||= (e) => c.value = !1
			}, "完成")])]),
			_: 1
		}, 8, [
			"label",
			"active",
			"summary",
			"open"
		]));
	}
}), Je = ["aria-busy"], Ye = {
	key: 0,
	class: "ui-list-count"
}, Xe = {
	key: 1,
	class: "ui-list-count",
	role: "status"
}, Ze = {
	key: 2,
	class: "em-bulk-actions",
	role: "group",
	"aria-label": "选中邮箱批量操作"
}, Qe = ["disabled"], $e = ["disabled"], et = ["disabled"], tt = ["disabled"], nt = ["disabled"], rt = ["disabled"], it = {
	key: 0,
	class: "ui-list-feedback is-error",
	role: "alert"
}, at = { class: "ui-col-check" }, ot = [
	"checked",
	"indeterminate",
	"disabled"
], st = { class: "ui-col-check" }, ct = [
	"aria-label",
	"checked",
	"onChange"
], lt = { class: "em-source" }, ut = { class: "ui-row-actions em-row-actions" }, dt = ["disabled", "onClick"], ft = ["disabled", "onClick"], pt = ["disabled", "aria-label"], mt = ["disabled", "onClick"], ht = /* @__PURE__ */ n({
	__name: "EmailInventory",
	props: {
		owner: {},
		active: { type: Boolean },
		butlerLabel: {}
	},
	emits: ["localImport", "butlerImport"],
	setup(e, { emit: t }) {
		let n = e, o = t, l = n.owner.state, d = T(), g = T(null);
		a(() => n.active, (e) => {
			e || (g.value = null);
		});
		let S = !1;
		a([
			() => l.page,
			() => l.size,
			() => Object.values(l.filters)
		], () => {
			S = !0;
		}), a(() => l.items, () => {
			S && d.value && (d.value.scrollTop = 0, S = !1);
		}, { flush: "post" });
		let w = ne({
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
		}), O = b(() => l.items.filter((e) => l.selected.has(J(e))).length), k = b(() => Object.entries(l.filters).filter(([e, t]) => t && (e !== "source" || t !== "all")).map(([e, t]) => ({
			key: e,
			label: `${{
				q: "邮箱",
				source: "类型",
				status: "状态",
				used_date: "最近使用日期",
				usage: "使用情况"
			}[e]}：${e === "source" ? W[t] || t : e === "status" ? G[t] || t : e === "usage" && K[t] || t}`,
			removeLabel: `移除${e}筛选`
		}))), A = b(() => Object.entries(W).filter(([e]) => e !== "all").map(([e, t]) => ({
			value: e,
			label: t,
			count: l.facets.source ? l.facets.source.find((t) => t.value === e)?.count ?? 0 : void 0
		}))), j = b(() => [.../* @__PURE__ */ new Set([
			...Object.keys(G),
			...(l.facets.status || []).map((e) => e.value),
			l.filters.status
		])].filter(Boolean).map((e) => ({
			value: e,
			label: G[e] || e,
			count: l.facets.status ? l.facets.status.find((t) => t.value === e)?.count ?? 0 : void 0
		}))), M = [
			{
				value: "bound",
				label: K.bound
			},
			{
				value: "replaced",
				label: K.replaced
			},
			{
				value: "used_unbound",
				label: K.used_unbound
			},
			{
				value: "account_deleted",
				label: K.account_deleted
			},
			{
				value: "registered_unbound",
				label: K.registered_unbound
			}
		], N = (e) => e.service_sync_error || e.note || e.disabled_reason || "", P = {
			available: "恢复可用",
			disabled: "停用",
			failed: "标失败"
		};
		function F(e) {
			return {
				available: "success",
				used: "active",
				pending_sync: "warning",
				replaced: "warning",
				failed: "danger"
			}[e || ""] || "neutral";
		}
		function I(e) {
			return {
				available: "success",
				used_unbound: "active",
				bound: "active",
				pending_sync: "warning",
				replaced: "warning",
				failed: "danger"
			}[e || ""] || "neutral";
		}
		function R(e) {
			let t = X(e).text;
			return t.includes("缺少") ? "danger" : t.includes("已配置") ? "success" : "neutral";
		}
		function U(e) {
			return e.registered_account_id == null || !["bound", "replaced"].includes(e.usage_state || "") ? "" : e.usage_state === "replaced" ? `旧址关联 · 账号 #${e.registered_account_id}` : `账号 #${e.registered_account_id}`;
		}
		function le(e) {
			return {
				outlook: "#377dff",
				generic_api: "#7c5cf0",
				cloudflare_domain: "#e08a1e",
				icloud_hide: "#0e9aa7",
				email_butler: "#1f9d75"
			}[e] || "#98a2b3";
		}
		function q(e) {
			return Object.entries(P).filter(([t]) => t !== e.status);
		}
		function Y(e, t) {
			g.value = null, n.owner.rowAction(e, t);
		}
		function ue(e) {
			n.owner.updateFilters({ [e]: e === "source" ? "all" : "" });
		}
		function Z(e) {
			return e.last_activity_at || e.used_at || e.updated_at || e.created_at;
		}
		function fe(e) {
			return `${e.used_at ? "最近使用" : e.last_activity_at ? "最近更新" : "导入时间"}：${B(Z(e))}${e.synced_at ? `\n同步：${B(e.synced_at)}` : ""}`;
		}
		return (t, n) => (r(), E("section", {
			class: "ui-list em-list em-inventory",
			"aria-label": "邮箱池",
			"aria-busy": y(l).loading
		}, [
			c(ie, {
				class: "em-toolbar",
				filtered: k.value.length > 0
			}, {
				actions: i(() => [
					k.value.length ? (r(), E("button", {
						key: 0,
						class: "ui-link",
						onClick: n[4] ||= (t) => e.owner.resetFilters()
					}, "清除筛选")) : u("", !0),
					h("button", {
						class: "ui-button",
						disabled: y(l).busy || !y(l).items.length,
						onClick: n[5] ||= (t) => e.owner.copyPage()
					}, "复制当前页", 8, nt),
					h("button", {
						class: "ui-button",
						"data-butler-opener": "",
						onClick: n[6] ||= (e) => o("butlerImport")
					}, x(e.butlerLabel), 1),
					h("button", {
						class: "ui-button ui-button--primary",
						onClick: n[7] ||= (e) => o("localImport")
					}, "导入邮箱"),
					h("button", {
						class: "ui-link",
						onClick: n[8] ||= (...e) => y(w).resetColumns && y(w).resetColumns(...e)
					}, "恢复列宽"),
					h("button", {
						class: "ui-button ui-refresh-button",
						disabled: y(l).loading,
						onClick: n[9] ||= (t) => e.owner.refresh()
					}, x(y(l).loading ? "刷新中…" : "刷新"), 9, rt)
				]),
				default: i(() => [
					y(l).selected.size ? (r(), E("span", Ye, "已选 " + x(y(l).selected.size) + " 个邮箱", 1)) : u("", !0),
					y(l).pendingCommandId ? (r(), E("span", Xe, "正在执行批量命令（命令 " + x(y(l).pendingCommandId) + "）", 1)) : u("", !0),
					y(l).selected.size ? (r(), E("div", Ze, [
						h("button", {
							class: "ui-button",
							disabled: y(l).busy,
							onClick: n[0] ||= (t) => e.owner.bulkStatus("available")
						}, "标记未使用", 8, Qe),
						h("button", {
							class: "ui-button",
							disabled: y(l).busy,
							onClick: n[1] ||= (t) => e.owner.bulkStatus("disabled")
						}, "停用选中", 8, $e),
						h("button", {
							class: "ui-button",
							disabled: y(l).busy,
							onClick: n[2] ||= (t) => e.owner.bulkStatus("failed")
						}, "标失败", 8, et),
						h("button", {
							class: "ui-button ui-button--danger",
							disabled: y(l).busy,
							onClick: n[3] ||= (t) => e.owner.bulkDelete()
						}, "删除选中", 8, tt)
					])) : u("", !0),
					c(ee, {
						items: k.value,
						onRemove: ue
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			y(l).error ? (r(), E("div", it, [D(x(y(l).error) + " ", 1), h("button", {
				class: "ui-link",
				onClick: n[10] ||= (t) => e.owner.refresh()
			}, "重试")])) : u("", !0),
			h("div", {
				ref_key: "tableViewport",
				ref: d,
				class: "ui-table-scroll em-table-wrap",
				role: "region",
				tabindex: "0",
				"aria-label": "邮箱列表，可滚动",
				onScroll: n[36] ||= (e) => g.value = null
			}, [h("table", {
				class: "ui-table ui-table--sticky-end em-table",
				style: C({ "--ui-table-width": `${y(w).total.value}px` })
			}, [
				h("colgroup", null, [(r(!0), E(f, null, s(y(w).widths.value, (e, t) => (r(), E("col", {
					key: t,
					style: C({ width: `${e}px` })
				}, null, 4))), 128))]),
				h("thead", null, [h("tr", null, [
					h("th", at, [h("input", {
						type: "checkbox",
						"aria-label": "全选当前页邮箱资源",
						checked: !!y(l).items.length && O.value === y(l).items.length,
						indeterminate: O.value > 0 && O.value < y(l).items.length,
						disabled: !y(l).items.length,
						onChange: n[11] ||= (t) => e.owner.togglePage(t.target.checked)
					}, null, 40, ot), c(H, {
						label: "选择",
						onStart: n[12] ||= (e) => y(w).resize(0, e),
						onNudge: n[13] ||= (e) => y(w).resizeWithKeyboard(0, e)
					})]),
					h("th", null, [c($, {
						label: "邮箱",
						value: y(l).filters.q,
						active: e.active,
						onChange: n[14] ||= (t) => e.owner.updateFilters({ q: t })
					}, null, 8, ["value", "active"]), c(H, {
						label: "邮箱",
						onStart: n[15] ||= (e) => y(w).resize(1, e),
						onNudge: n[16] ||= (e) => y(w).resizeWithKeyboard(1, e)
					})]),
					h("th", null, [c($, {
						label: "类型",
						value: y(l).filters.source,
						"empty-value": "all",
						options: A.value,
						active: e.active,
						onChange: n[17] ||= (t) => e.owner.updateFilters({ source: t })
					}, null, 8, [
						"value",
						"options",
						"active"
					]), c(H, {
						label: "类型",
						onStart: n[18] ||= (e) => y(w).resize(2, e),
						onNudge: n[19] ||= (e) => y(w).resizeWithKeyboard(2, e)
					})]),
					h("th", null, [c($, {
						label: "状态",
						value: y(l).filters.status,
						options: j.value,
						active: e.active,
						onChange: n[20] ||= (t) => e.owner.updateFilters({ status: t })
					}, null, 8, [
						"value",
						"options",
						"active"
					]), c(H, {
						label: "状态",
						onStart: n[21] ||= (e) => y(w).resize(3, e),
						onNudge: n[22] ||= (e) => y(w).resizeWithKeyboard(3, e)
					})]),
					h("th", null, [c($, {
						label: "使用情况",
						value: y(l).filters.usage,
						options: M,
						active: e.active,
						onChange: n[23] ||= (t) => e.owner.updateFilters({ usage: t })
					}, null, 8, ["value", "active"]), c(H, {
						label: "使用情况",
						onStart: n[24] ||= (e) => y(w).resize(4, e),
						onNudge: n[25] ||= (e) => y(w).resizeWithKeyboard(4, e)
					})]),
					h("th", null, [n[37] ||= D("凭证配置", -1), c(H, {
						label: "凭证配置",
						onStart: n[26] ||= (e) => y(w).resize(5, e),
						onNudge: n[27] ||= (e) => y(w).resizeWithKeyboard(5, e)
					})]),
					h("th", null, [c($, {
						label: "最近活动",
						type: "date",
						value: y(l).filters.used_date,
						active: e.active,
						onChange: n[28] ||= (t) => e.owner.updateFilters({ used_date: t })
					}, null, 8, ["value", "active"]), c(H, {
						label: "最近活动",
						onStart: n[29] ||= (e) => y(w).resize(6, e),
						onNudge: n[30] ||= (e) => y(w).resizeWithKeyboard(6, e)
					})]),
					h("th", null, [n[38] ||= D("备注 / 原因", -1), c(H, {
						label: "备注 / 原因",
						onStart: n[31] ||= (e) => y(w).resize(7, e),
						onNudge: n[32] ||= (e) => y(w).resizeWithKeyboard(7, e)
					})]),
					h("th", null, [n[39] ||= D("操作", -1), c(H, {
						label: "操作",
						onStart: n[33] ||= (e) => y(w).resize(8, e),
						onNudge: n[34] ||= (e) => y(w).resizeWithKeyboard(8, e)
					})])
				])]),
				h("tbody", null, [(r(!0), E(f, null, s(y(l).items, (t) => (r(), E("tr", {
					key: y(J)(t),
					class: p({ "is-selected": y(l).selected.has(y(J)(t)) })
				}, [
					h("td", st, [h("input", {
						type: "checkbox",
						"aria-label": `选择邮箱 ${t.email}`,
						checked: y(l).selected.has(y(J)(t)),
						onChange: (n) => e.owner.toggle(t, n.target.checked)
					}, null, 40, ct)]),
					h("td", null, [c(L, {
						text: t.email,
						secondary: t.remote_label || void 0
					}, null, 8, ["text", "secondary"])]),
					h("td", null, [c(L, { text: y(W)[t.source] || t.source }, {
						default: i(() => [h("span", lt, [h("i", {
							style: C({ background: le(t.source) }),
							"aria-hidden": "true"
						}, null, 4), D(x(y(W)[t.source] || t.source), 1)])]),
						_: 2
					}, 1032, ["text"])]),
					h("td", null, [c(L, { text: y(G)[t.status || ""] || t.status || "状态记录缺失" }, {
						default: i(() => [h("span", { class: p(["em-tone", `is-${F(t.status)}`]) }, [n[40] ||= h("i", { "aria-hidden": "true" }, null, -1), D(x(y(G)[t.status || ""] || t.status || "状态记录缺失"), 1)], 2)]),
						_: 2
					}, 1032, ["text"])]),
					h("td", null, [t.usage_detail ? (r(), m(z, {
						key: 0,
						"data-email-usage-detail": t.usage_state,
						label: y(K)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失",
						secondary: U(t),
						title: t.usage_detail,
						tone: I(t.usage_state || t.status)
					}, {
						details: i(() => [D(x(t.usage_detail), 1)]),
						_: 2
					}, 1032, [
						"data-email-usage-detail",
						"label",
						"secondary",
						"title",
						"tone"
					])) : (r(), m(L, {
						key: 1,
						text: y(K)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失",
						secondary: U(t)
					}, {
						default: i(() => [h("span", { class: p(["em-tone", `is-${I(t.usage_state || t.status)}`]) }, [n[41] ||= h("i", { "aria-hidden": "true" }, null, -1), D(x(y(K)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失"), 1)], 2)]),
						_: 2
					}, 1032, ["text", "secondary"]))]),
					h("td", null, [c(z, {
						label: y(X)(t).text,
						title: y(X)(t).detail,
						tone: R(t)
					}, {
						details: i(() => [D(x(y(X)(t).detail), 1)]),
						_: 2
					}, 1032, [
						"label",
						"title",
						"tone"
					])]),
					h("td", null, [c(z, _({ ref_for: !0 }, {
						label: y(V)(Z(t)).text,
						secondary: y(V)(Z(t)).secondary
					}, { title: fe(t) }), {
						details: i(() => [D(x(fe(t)), 1)]),
						_: 2
					}, 1040, ["title"])]),
					h("td", null, [N(t) ? (r(), m(z, {
						key: 0,
						"data-email-note": "",
						label: y(de)(t),
						title: N(t),
						tone: t.service_sync_error ? "danger" : "neutral"
					}, {
						details: i(() => [D(x(N(t)), 1)]),
						_: 2
					}, 1032, [
						"label",
						"title",
						"tone"
					])) : (r(), m(L, {
						key: 1,
						text: "—"
					}))]),
					h("td", null, [h("div", ut, [
						h("button", {
							class: "ui-link",
							disabled: y(l).busy,
							onClick: (n) => e.owner.copyRow(t)
						}, "复制素材", 8, dt),
						h("button", {
							class: "ui-link ui-link--danger",
							disabled: y(l).busy,
							onClick: (n) => e.owner.rowAction(t, "delete")
						}, "删除", 8, ft),
						["replaced", "pending_sync"].includes(t.status || "") ? u("", !0) : (r(), m(y(ae), {
							key: 0,
							open: g.value === y(J)(t),
							modal: !1,
							"onUpdate:open": (e) => g.value = e ? y(J)(t) : null
						}, {
							default: i(() => [c(y(ce), { "as-child": "" }, {
								default: i(() => [h("button", {
									type: "button",
									class: "ui-link",
									disabled: y(l).busy,
									"aria-label": `更多邮箱操作 ${t.email}`
								}, "更多", 8, pt)]),
								_: 2
							}, 1024), c(y(oe), null, {
								default: i(() => [c(y(se), {
									class: "em-row-menu",
									"aria-label": `${t.email} 的更多操作`,
									side: "bottom",
									align: "end",
									"side-offset": 6,
									"collision-padding": 10,
									"hide-when-detached": "",
									onOpenAutoFocus: n[35] ||= v(() => {}, ["prevent"])
								}, {
									default: i(() => [(r(!0), E(f, null, s(q(t), ([e, n]) => (r(), E("button", {
										key: e,
										type: "button",
										class: p({ "is-danger": e === "failed" }),
										disabled: y(l).busy,
										onClick: (n) => Y(t, e)
									}, x(n), 11, mt))), 128))]),
									_: 2
								}, 1032, ["aria-label"])]),
								_: 2
							}, 1024)]),
							_: 2
						}, 1032, ["open", "onUpdate:open"]))
					])])
				], 2))), 128)), y(l).items.length ? u("", !0) : (r(), m(re, {
					key: 0,
					colspan: 9,
					loading: y(l).loading,
					error: y(l).error ? " " : "",
					"loading-title": "正在加载邮箱资源…",
					"error-title": "邮箱资源加载失败",
					title: "暂无邮箱资源",
					text: "调整筛选条件或导入新的邮箱资源。"
				}, null, 8, ["loading", "error"]))])
			], 4)], 544),
			c(te, {
				compact: "",
				page: y(l).page,
				size: y(l).size,
				total: y(l).total,
				busy: y(l).loading,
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
		], 8, Je));
	}
}), gt = ["aria-busy"], _t = { class: "em-dialog-head" }, vt = { class: "em-dialog-body" }, yt = {
	key: 0,
	class: "em-error",
	role: "alert"
}, bt = { class: "em-field" }, xt = ["value", "disabled"], St = ["value"], Ct = { class: "em-field" }, wt = [
	"value",
	"placeholder",
	"disabled"
], Tt = { class: "em-help" }, Et = {
	key: 1,
	class: "em-field"
}, Dt = ["value", "disabled"], Ot = {
	key: 2,
	class: "em-preview",
	"aria-label": "导入前检查"
}, kt = { class: "em-stats" }, At = { key: 0 }, jt = { key: 1 }, Mt = { class: "em-dialog-foot" }, Nt = ["disabled"], Pt = ["disabled"], Ft = /* @__PURE__ */ n({
	__name: "EmailLocalImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, n = t.owner.state, i = T();
		return U(i, () => n.open, () => t.active), (t, a) => (r(), E("dialog", {
			ref_key: "dialog",
			ref: i,
			class: "em-dialog",
			"data-email-local-import": "",
			"aria-labelledby": "emailLocalImportTitle",
			"aria-busy": y(n).busy || y(n).loading,
			onCancel: a[7] ||= v((t) => e.owner.close(), ["prevent"]),
			onClick: a[8] ||= (t) => t.target === i.value && e.owner.close()
		}, [
			h("div", _t, [a[9] ||= h("div", null, [h("h3", { id: "emailLocalImportTitle" }, "导入邮箱资源"), h("p", null, "手动补充本地库存；Outlook 和通用 API 保留原格式，Butler 类型每行粘贴一个完整 iCloud HME 地址。")], -1), h("button", {
				class: "em-button",
				"aria-label": "关闭邮箱导入",
				onClick: a[0] ||= (t) => e.owner.close()
			}, "关闭")]),
			h("div", vt, [
				y(n).error ? (r(), E("p", yt, x(y(n).error), 1)) : u("", !0),
				h("label", bt, [a[10] ||= D("导入类型", -1), h("select", {
					"aria-label": "导入类型",
					value: y(n).source,
					disabled: y(n).busy,
					onChange: a[1] ||= (t) => e.owner.update({ source: t.target.value })
				}, [(r(!0), E(f, null, s(y(Q), (e, t) => (r(), E("option", {
					key: t,
					value: t
				}, x(e.label), 9, St))), 128))], 40, xt)]),
				a[16] ||= h("p", { class: "em-help" }, "注册任务只领取本地可用库存；Butler 导入会交接原地址，不自动生成邮箱。", -1),
				h("label", Ct, [a[11] ||= D("邮箱资源", -1), h("textarea", {
					"aria-label": "邮箱资源",
					value: y(n).text,
					placeholder: y(Q)[y(n).source].placeholder,
					disabled: y(n).busy,
					onInput: a[2] ||= (t) => e.owner.update({ text: t.target.value })
				}, null, 40, wt)]),
				h("p", Tt, x(y(Q)[y(n).source].hint), 1),
				y(n).source === "generic_api" ? (r(), E("label", Et, [
					a[12] ||= D("批次有效期（可选）", -1),
					h("input", {
						"aria-label": "批次有效期",
						type: "text",
						value: y(n).expiresAt,
						disabled: y(n).busy,
						placeholder: "2026-12-01T12:00:00+08:00",
						onInput: a[3] ||= (t) => e.owner.update({ expiresAt: t.target.value })
					}, null, 40, Dt),
					a[13] ||= h("small", null, "只补充未在第三字段填写有效期的通用 API 邮箱；留空保留旧两段格式，不会推算有效期。", -1)
				])) : u("", !0),
				y(n).preview ? (r(), E("section", Ot, [
					a[15] ||= h("strong", null, "导入前检查", -1),
					h("div", kt, [(r(!0), E(f, null, s([
						["输入行数", y(n).preview.total_lines],
						["可解析", y(n).preview.valid],
						["可新增", y(n).preview.new],
						["已存在", y(n).preview.existing],
						["输入重复", y(n).preview.duplicate_in_input],
						["无效行", y(n).preview.invalid]
					], (e) => (r(), E("div", { key: String(e[0]) }, [h("strong", null, x(e[1] || 0), 1), h("span", null, x(e[0]), 1)]))), 128))]),
					y(n).preview.extra_fields ? (r(), E("p", At, "检测到 " + x(y(n).preview.extra_fields) + " 个多余字段，导入时会忽略。", 1)) : u("", !0),
					y(n).preview.invalid_rows?.length ? (r(), E("details", jt, [a[14] ||= h("summary", null, "无效行详情", -1), (r(!0), E(f, null, s(y(n).preview.invalid_rows, (e) => (r(), E("p", { key: e.line }, "第 " + x(e.line) + " 行：" + x(e.reason), 1))), 128))])) : u("", !0)
				])) : u("", !0)
			]),
			h("div", Mt, [
				h("button", {
					class: "em-button",
					onClick: a[4] ||= (t) => e.owner.close()
				}, "取消"),
				h("button", {
					class: "em-button",
					disabled: y(n).loading || y(n).busy,
					onClick: a[5] ||= (t) => e.owner.preview()
				}, x(y(n).loading ? "解析中…" : "解析预览"), 9, Nt),
				h("button", {
					class: "em-button em-primary",
					"data-local-submit": "",
					disabled: y(n).busy || y(n).loading || !y(n).text.trim() || !!y(n).preview && !y(n).preview.new,
					onClick: a[6] ||= (t) => e.owner.submit()
				}, x(y(n).busy ? "正在导入…" : "导入到邮箱池"), 9, Pt)
			])
		], 40, gt));
	}
}), It = ["aria-busy"], Lt = { class: "em-dialog-head" }, Rt = { id: "emailButlerImportDescription" }, zt = { class: "em-dialog-body" }, Bt = {
	key: 0,
	class: "em-dialog-fields"
}, Vt = { class: "em-field" }, Ht = ["value", "disabled"], Ut = ["value"], Wt = { class: "em-field" }, Gt = ["value", "disabled"], Kt = {
	key: 1,
	class: "em-error",
	role: "alert"
}, qt = {
	key: 2,
	role: "status",
	"aria-live": "polite"
}, Jt = {
	key: 3,
	class: "em-preview",
	"aria-label": "Butler 导入结果"
}, Yt = ["max", "value"], Xt = { class: "em-stats" }, Zt = {
	role: "status",
	"aria-live": "polite"
}, Qt = { class: "em-help em-preserve-lines" }, $t = { key: 1 }, en = { key: 2 }, tn = { key: 3 }, nn = { class: "em-dialog-foot" }, rn = ["disabled"], an = ["disabled"], on = ["disabled"], sn = ["disabled"], cn = /* @__PURE__ */ n({
	__name: "EmailButlerImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, n = t.owner.state, a = T();
		U(a, () => n.open, () => t.active);
		let o = b(() => Number(n.batch?.imported || 0) + Number(n.batch?.skipped || 0) + Number(n.batch?.failed || 0) + Number(n.batch?.unknown || 0)), l = b(() => t.active && !!n.request && !n.open && ![
			"completed",
			"succeeded",
			"done",
			"cancelled"
		].includes(n.batch?.status || ""));
		return (t, d) => (r(), E(f, null, [l.value ? (r(), E("button", {
			key: 0,
			class: "em-recovery em-button",
			"aria-label": "查看 Butler 导入进度",
			onClick: d[0] ||= (t) => e.owner.open()
		}, x(y(n).batch ? `Butler 导入${e.owner.isRunning.value ? "中" : "结果"} · 已导入 ${y(n).batch.imported || 0} / ${y(n).batch.total || 0} · 查看进度` : "Butler 导入请求响应缺失 · 查看进度"), 1)) : u("", !0), h("dialog", {
			ref_key: "dialog",
			ref: a,
			class: "em-dialog",
			"data-email-butler-import": "",
			"aria-labelledby": "emailButlerImportTitle",
			"aria-describedby": "emailButlerImportDescription",
			"aria-busy": y(n).busy || y(n).polling,
			onCancel: d[10] ||= v((t) => e.owner.close(), ["prevent"]),
			onClick: d[11] ||= (t) => t.target === a.value && e.owner.close()
		}, [
			h("div", Lt, [h("div", null, [d[12] ||= h("h3", { id: "emailButlerImportTitle" }, "从 Butler 导入邮箱", -1), h("p", Rt, x(y(n).request ? "导入进度会自动保存，可随时关闭窗口。" : "从 Butler 分配长期租用的邮箱，加入本地库存后使用。"), 1)]), h("button", {
				class: "em-button",
				"aria-label": "关闭 Butler 导入窗口",
				onClick: d[1] ||= (t) => e.owner.close()
			}, "关闭")]),
			h("div", zt, [
				y(n).request ? u("", !0) : (r(), E("div", Bt, [
					h("label", Vt, [d[13] ||= D("邮箱类型", -1), h("select", {
						"aria-label": "Butler 邮箱类型",
						value: y(n).filters.provider,
						disabled: y(n).storageError || y(n).busy,
						onChange: d[2] ||= (t) => e.owner.changeFilters({ provider: t.target.value })
					}, [(r(!0), E(f, null, s(y(n).providers, (e) => (r(), E("option", {
						key: e.value,
						value: e.value
					}, x(e.label), 9, Ut))), 128))], 40, Ht)]),
					h("label", Wt, [d[14] ||= D("导入数量", -1), h("input", {
						"aria-label": "Butler 导入数量",
						type: "number",
						min: "1",
						step: "1",
						inputmode: "numeric",
						value: y(n).filters.count,
						disabled: y(n).storageError || y(n).busy,
						onInput: d[3] ||= (t) => e.owner.changeFilters({ count: Number(t.target.value) })
					}, null, 40, Gt)]),
					d[15] ||= h("p", { class: "em-help" }, "不足时按预览可用数量导入，确认后由 Butler 分配完整地址。", -1)
				])),
				y(n).error ? (r(), E("p", Kt, x(y(n).error), 1)) : u("", !0),
				y(n).request ? u("", !0) : (r(), E("p", qt, x(y(n).previewing ? "正在查询当前可用数量…" : e.owner.availability.value), 1)),
				y(n).request ? (r(), E("section", Jt, [
					h("h4", null, x(e.owner.batchTitle.value), 1),
					y(n).batch ? (r(), E(f, { key: 0 }, [
						h("progress", {
							max: Math.max(Number(y(n).batch.total || 0), 1),
							value: Math.min(o.value, Number(y(n).batch.total || 0)),
							"aria-label": "邮箱导入进度"
						}, null, 8, Yt),
						h("div", Xt, [(r(!0), E(f, null, s([
							["已导入", y(n).batch.imported],
							["待处理", y(n).batch.pending],
							["租用中", y(n).batch.submitting],
							["已跳过", y(n).batch.skipped],
							["失败", Number(y(n).batch.failed || 0) + Number(y(n).batch.unknown || 0)]
						], (e) => (r(), E("div", { key: String(e[0]) }, [h("strong", null, x(e[1] || 0), 1), h("span", null, x(e[0]), 1)]))), 128))]),
						h("p", Zt, "已处理 " + x(o.value) + " / " + x(y(n).batch.total || 0) + " 个，本次请求 " + x(y(n).batch.requested || 0) + " 个。", 1)
					], 64)) : u("", !0),
					c(z, {
						label: y(ue)(e.owner.batchTitle.value),
						title: e.owner.batchDetails.value,
						tone: y(n).batch?.status === "cancelled" ? "neutral" : y(n).batch?.failed ? "warning" : "active"
					}, {
						details: i(() => [D(x(e.owner.batchDetails.value), 1)]),
						_: 1
					}, 8, [
						"label",
						"title",
						"tone"
					]),
					h("p", Qt, x(y(n).batch?.status === "cancelled" ? "已停止后续导入，原结果与租约保留。" : e.owner.isRunning.value || y(n).resumePending ? "可以关闭窗口，导入会在后台继续。" : y(n).batch?.can_retry ? "可继续原批次处理剩余邮箱，已导入的邮箱会保留。" : "已保存原导入记录。"), 1),
					y(n).request.filters ? (r(), E("small", $t, "来源：" + x(y(me).find((e) => e.value === y(n).request?.filters?.provider)?.label || y(n).request.filters.provider) + " · 原请求数量 " + x(y(n).request.filters.count), 1)) : u("", !0),
					y(n).batch ? (r(), E("small", en, "批次：" + x(y(n).batch.batch_id), 1)) : u("", !0),
					y(n).request ? (r(), E("small", tn, "原请求：" + x(y(n).request.request_id), 1)) : u("", !0)
				])) : u("", !0)
			]),
			h("div", nn, [
				h("button", {
					class: "em-button",
					onClick: d[4] ||= (t) => e.owner.close()
				}, x(e.owner.isRunning.value || y(n).resumePending ? "关闭，后台继续" : "关闭"), 1),
				e.owner.canCancel.value ? (r(), E("button", {
					key: 0,
					class: "em-button em-danger",
					disabled: y(n).busy,
					onClick: d[5] ||= (t) => e.owner.cancel()
				}, x(y(n).busy ? "正在终止…" : "终止批次"), 9, rn)) : u("", !0),
				e.owner.canReset.value ? (r(), E("button", {
					key: 1,
					class: "em-button",
					disabled: y(n).busy || y(n).polling,
					onClick: d[6] ||= (t) => e.owner.reset()
				}, "新建导入", 8, an)) : u("", !0),
				y(n).request ? e.owner.canRetry.value ? (r(), E("button", {
					key: 3,
					class: "em-button em-primary",
					onClick: d[9] ||= (t) => e.owner.retry()
				}, x(y(n).batch ? "继续原批次" : "重试原请求"), 1)) : u("", !0) : (r(), E(f, { key: 2 }, [h("button", {
					class: "em-button",
					disabled: y(n).busy || y(n).previewing || y(n).storageError,
					onClick: d[7] ||= (t) => e.owner.preview()
				}, "刷新可用数量", 8, on), h("button", {
					class: "em-button em-primary",
					disabled: y(n).busy || y(n).previewing || y(n).storageError || !y(n).preview?.selected,
					onClick: d[8] ||= (t) => e.owner.apply()
				}, x(y(n).preview?.selected ? `开始导入 ${y(n).preview.selected} 个` : "开始导入"), 9, sn)], 64))
			])
		], 40, It)], 64));
	}
}), ln = { class: "em-page" }, un = /* @__PURE__ */ n({
	__name: "EmailPageShell",
	props: {
		api: {},
		deps: {},
		initialView: {},
		initialVisible: { type: Boolean }
	},
	setup(t, { expose: n }) {
		let i = t;
		function a(e) {
			return e === "list" ? "list" : "overview";
		}
		let s = T(a(i.initialView)), l = T(i.initialVisible || !1), u = T(!document.hidden), d = e({
			sources: [],
			expanded: !1,
			loading: !1,
			error: ""
		}), f = Z(d, async (e, t) => {
			let n = await i.api.overview(e);
			t() && (d.sources = n.email?.supply?.sources || n.email?.sources || []);
		}), p = fe(i.api, i.deps), m = {
			...i.deps,
			async onInventoryChanged() {
				p.refresh(), f.refresh(), await i.deps.onInventoryChanged();
			}
		}, h = pe(i.api, m), _ = Se(i.api, m, { storage: {
			getItem: (e) => localStorage.getItem(e),
			setItem: (e, t) => localStorage.setItem(e, t),
			removeItem: (e) => localStorage.removeItem(e)
		} }), v = b(() => _.state.request ? _.isRunning.value ? `Butler 导入中 · ${_.state.batch?.imported || 0}/${_.state.batch?.total || 0}` : "查看 Butler 导入" : "从 Butler 导入");
		function x() {
			let e = l.value && u.value;
			f.setActive(e && s.value === "overview"), p.setActive(e && s.value === "list"), h.setActive(e), _.setActive(e);
		}
		function S() {
			h.close(), _.close();
		}
		function C(e) {
			let t = a(e);
			s.value !== t && (s.value = t, S(), x());
		}
		function D(e) {
			l.value !== e && (l.value = e, e || S(), x());
		}
		function O(e) {
			p.updateFilters({ source: e }), i.deps.onNavigate("list");
		}
		async function k(e) {
			h.open(e || ([
				"outlook",
				"generic_api",
				"email_butler"
			].includes(p.state.filters.source) ? p.state.filters.source : "outlook"));
		}
		async function A() {
			await _.open();
		}
		function j() {
			u.value = !document.hidden, x();
		}
		return document.addEventListener("visibilitychange", j), x(), g(() => {
			document.removeEventListener("visibilitychange", j), f.dispose(), p.dispose(), h.dispose(), _.dispose();
		}), n({
			setView: C,
			setVisible: D,
			refreshOverview: f.refresh,
			refreshInventory: p.refresh,
			openImport: k,
			openButlerImport: A,
			closeDialogs: S
		}), (e, t) => (r(), E("div", ln, [
			o(c(Ie, {
				sources: d.sources,
				expanded: d.expanded,
				loading: d.loading,
				error: d.error,
				"butler-label": v.value,
				onRefresh: t[0] ||= (e) => y(f).refresh(),
				onExpand: t[1] ||= (e) => d.expanded = !d.expanded,
				onSource: O,
				onLocalImport: t[2] ||= (e) => k("email_butler"),
				onButlerImport: A
			}, null, 8, [
				"sources",
				"expanded",
				"loading",
				"error",
				"butler-label"
			]), [[w, s.value === "overview"]]),
			o(c(ht, {
				owner: y(p),
				active: l.value && u.value && s.value === "list",
				"butler-label": v.value,
				onLocalImport: t[3] ||= (e) => k(),
				onButlerImport: A
			}, null, 8, [
				"owner",
				"active",
				"butler-label"
			]), [[w, s.value === "list"]]),
			c(Ft, {
				owner: y(h),
				active: l.value && u.value
			}, null, 8, ["owner", "active"]),
			c(cn, {
				owner: y(_),
				active: l.value && u.value
			}, null, 8, ["owner", "active"])
		]));
	}
});
// src/api/email.ts
function dn(e = (e, t) => k(e, t, e.startsWith("/api/bulk-mutations/") || e === "/api/outlook/status-bulk" || e === "/api/outlook/delete-bulk" ? F : le)) {
	let t = (t, n) => e(t, { signal: n }), n = (t, n, r) => e(t, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(n),
		...r ? { signal: r } : {}
	});
	return {
		overview: (e) => t("/api/dashboard", e),
		inventory: (e, n) => {
			let { size: r, ...i } = e;
			return t(`/api/outlook?${new URLSearchParams({
				paged: "1",
				page: String(i.page),
				page_size: String(r),
				source: i.source,
				q: i.q,
				status: i.status,
				used_date: i.used_date,
				usage: String(i.usage || "")
			})}`, n);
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
		bulkStatus: async (t, n) => P(await N(e, "/api/outlook/status-bulk", t, n), "email", "update"),
		delete: (e) => n("/api/outlook/delete", e),
		bulkDelete: async (t, n) => P(await N(e, "/api/outlook/delete-bulk", t, n), "email", "delete"),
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
function fn(e, t) {
	let n = S(un, {
		api: dn(),
		deps: t,
		initialView: t.view || "overview",
		initialVisible: t.visible || !1
	}), r = n.mount(e);
	return {
		setView: r.setView,
		setVisible: r.setVisible,
		refreshOverview: r.refreshOverview,
		refreshInventory: r.refreshInventory,
		openImport: r.openImport,
		openButlerImport: r.openButlerImport,
		closeDialogs: r.closeDialogs,
		destroy: () => n.unmount()
	};
}
export { fn as mountEmail };
