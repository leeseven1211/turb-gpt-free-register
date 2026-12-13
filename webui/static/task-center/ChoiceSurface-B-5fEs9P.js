import { $ as e, A as t, B as n, C as r, D as i, E as a, F as o, G as s, I as c, J as l, K as u, M as d, N as f, O as p, P as m, Q as h, R as g, S as _, T as v, U as y, V as b, W as x, X as S, Y as C, Z as w, _ as T, at as E, c as D, ct as O, d as k, dt as A, et as j, f as ee, g as M, gt as te, h as ne, ht as re, it as ie, j as ae, k as N, l as oe, lt as se, m as P, mt as ce, nt as F, ot as le, p as ue, pt as de, st as fe, t as pe, tt as me, u as he, ut as I, v as ge, w as _e } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { t as ve } from "./useNativeDialog-dX46RJjf.js";
// node_modules/reka-ui/dist/shared/createContext.js
function ye(e, t) {
	let n = typeof e == "string" && !t ? `${e}Context` : t, r = Symbol(n);
	return [(t) => {
		let n = i(r, t);
		if (n || n === null) return n;
		throw Error(`Injection \`${r.toString()}\` not found. Component must be used within ${Array.isArray(e) ? `one of the following components: ${e.join(", ")}` : `\`${e}\``}`);
	}, (e) => (c(r, e), e)];
}
// node_modules/reka-ui/dist/shared/getActiveElement.js
function L() {
	let e = document.activeElement;
	if (e == null) return null;
	for (; e != null && e.shadowRoot != null && e.shadowRoot.activeElement != null;) e = e.shadowRoot.activeElement;
	return e;
}
// node_modules/reka-ui/dist/shared/handleAndDispatchCustomEvent.js
function be(e, t, n) {
	let r = n.originalEvent.target, i = new CustomEvent(e, {
		bubbles: !1,
		cancelable: !0,
		detail: n
	});
	t && r.addEventListener(e, t, { once: !0 }), r.dispatchEvent(i);
}
// node_modules/@vueuse/shared/dist/index.js
function xe(t, n) {
	return w() ? (e(t, n), !0) : !1;
}
function Se() {
	let e = /* @__PURE__ */ new Set(), t = (t) => {
		e.delete(t);
	};
	return {
		on: (n) => {
			e.add(n);
			let r = () => t(n);
			return xe(r), { off: r };
		},
		off: t,
		trigger: (...t) => Promise.all(Array.from(e).map((e) => e(...t))),
		clear: () => {
			e.clear();
		}
	};
}
function Ce(e) {
	let t = !1, n, r = S(!0);
	return ((...i) => (t ||= (n = r.run(() => e(...i)), !0), n));
}
var R = typeof window < "u" && typeof document < "u";
typeof WorkerGlobalScope < "u" && globalThis instanceof WorkerGlobalScope;
var we = (e) => e !== void 0, Te = Object.prototype.toString, Ee = (e) => Te.call(e) === "[object Object]", De = () => {}, Oe = /* #__PURE__ */ ke();
function ke() {
	var e, t;
	return R && !!((e = window) != null && (e = e.navigator) != null && e.userAgent) && (/iP(?:ad|hone|od)/.test(window.navigator.userAgent) || ((t = window) == null || (t = t.navigator) == null ? void 0 : t.maxTouchPoints) > 2 && /iPad|Macintosh/.test(window?.navigator.userAgent));
}
function Ae(...e) {
	if (e.length !== 1) return le(...e);
	let t = e[0];
	return typeof t == "function" ? me(C(() => ({
		get: t,
		set: De
	}))) : F(t);
}
function je(e, t) {
	function n(...n) {
		return new Promise((r, i) => {
			Promise.resolve(e(() => t.apply(this, n), {
				fn: t,
				thisArg: this,
				args: n
			})).then(r).catch(i);
		});
	}
	return "cancel" in e && Object.assign(n, {
		cancel: e.cancel,
		flush: e.flush,
		isPending: e.isPending
	}), n;
}
var Me = (e) => e();
function Ne(e = Me, t = {}) {
	let { initialState: n = "active" } = t, r = Ae(n === "active");
	function i() {
		r.value = !1;
	}
	function a() {
		r.value = !0;
	}
	return {
		isActive: ie(r),
		pause: i,
		resume: a,
		eventFilter: (...t) => {
			r.value && e(...t);
		}
	};
}
function Pe(e) {
	return Array.isArray(e) ? e : [e];
}
function Fe(e) {
	return e || _e();
}
function Ie(e) {
	if (!R) return e;
	let t = 0, n, r, i = () => {
		--t, r && t <= 0 && (r.stop(), n = void 0, r = void 0);
	};
	return ((...a) => (t += 1, r || (r = S(!0), n = r.run(() => e(...a))), xe(i), n));
}
function Le(e) {
	return h(e) ? j(new Proxy({}, {
		get(t, n, r) {
			return I(Reflect.get(e.value, n, r));
		},
		set(t, n, r) {
			return h(e.value[n]) && !h(r) ? e.value[n].value = r : e.value[n] = r, !0;
		},
		deleteProperty(t, n) {
			return Reflect.deleteProperty(e.value, n);
		},
		has(t, n) {
			return Reflect.has(e.value, n);
		},
		ownKeys() {
			return Object.keys(e.value);
		},
		getOwnPropertyDescriptor() {
			return {
				enumerable: !0,
				configurable: !0
			};
		}
	})) : j(e);
}
function Re(e) {
	return Le(P(e));
}
function ze(e, ...t) {
	let n = t.flat(), r = n[0];
	return Re(() => Object.fromEntries(typeof r == "function" ? Object.entries(fe(e)).filter(([e, t]) => !r(O(t), e)) : Object.entries(fe(e)).filter((e) => !n.includes(e[0]))));
}
function Be(e, t = 1e4) {
	return C((n, r) => {
		let i = O(e), a, o = () => setTimeout(() => {
			i = O(e), r();
		}, O(t));
		return xe(() => {
			clearTimeout(a);
		}), {
			get() {
				return n(), i;
			},
			set(e) {
				i = e, r(), clearTimeout(a), a = o();
			}
		};
	});
}
function Ve(e, t, n = {}) {
	let { eventFilter: r = Me, ...i } = n;
	return y(e, je(r, t), i);
}
function He(e, t, n = {}) {
	let { eventFilter: r, initialState: i = "active", ...a } = n, { eventFilter: o, pause: s, resume: c, isActive: l } = Ne(r, { initialState: i });
	return {
		stop: Ve(e, t, {
			...a,
			eventFilter: o
		}),
		pause: s,
		resume: c,
		isActive: l
	};
}
function Ue(e, t, ...[n]) {
	let { flush: r = "sync", deep: i = !1, immediate: a = !0, direction: o = "both", transform: s = {} } = n || {}, c = [], l = "ltr" in s && s.ltr || ((e) => e), u = "rtl" in s && s.rtl || ((e) => e);
	return (o === "both" || o === "ltr") && c.push(He(e, (e) => {
		c.forEach((e) => e.pause()), t.value = l(e), c.forEach((e) => e.resume());
	}, {
		flush: r,
		deep: i,
		immediate: a
	})), (o === "both" || o === "rtl") && c.push(He(t, (t) => {
		c.forEach((e) => e.pause()), e.value = u(t), c.forEach((e) => e.resume());
	}, {
		flush: r,
		deep: i,
		immediate: a
	})), () => {
		c.forEach((e) => e.stop());
	};
}
function We(e, t) {
	Fe(t) && ae(e, t);
}
function Ge(e, t, n) {
	return y(e, t, {
		...n,
		immediate: !0
	});
}
// node_modules/@vueuse/core/dist/index.js
var Ke = R ? window : void 0;
R && window.document, R && window.navigator, R && window.location;
function qe(e) {
	let t = O(e);
	return t?.$el ?? t;
}
function Je(...e) {
	let t = (e, t, n, r) => (e.addEventListener(t, n, r), () => e.removeEventListener(t, n, r)), n = P(() => {
		let t = Pe(O(e[0])).filter((e) => e != null);
		return t.every((e) => typeof e != "string") ? t : void 0;
	});
	return Ge(() => [
		n.value?.map((e) => qe(e)) ?? [Ke].filter((e) => e != null),
		Pe(O(n.value ? e[1] : e[0])),
		Pe(I(n.value ? e[2] : e[1])),
		O(n.value ? e[3] : e[2])
	], ([e, n, r, i], a, o) => {
		if (!e?.length || !n?.length || !r?.length) return;
		let s = Ee(i) ? { ...i } : i, c = e.flatMap((e) => n.flatMap((n) => r.map((r) => t(e, n, r, s))));
		o(() => {
			c.forEach((e) => e());
		});
	}, { flush: "post" });
}
function Ye() {
	let e = E(!1), t = _e();
	return t && d(() => {
		e.value = !0;
	}, t), e;
}
function Xe(e) {
	return typeof e == "function" ? e : typeof e == "string" ? (t) => t.key === e : Array.isArray(e) ? (t) => e.includes(t.key) : () => !0;
}
function Ze(...e) {
	let t, n, r = {};
	e.length === 3 ? (t = e[0], n = e[1], r = e[2]) : e.length === 2 ? typeof e[1] == "object" ? (t = !0, n = e[0], r = e[1]) : (t = e[0], n = e[1]) : (t = !0, n = e[0]);
	let { target: i = Ke, eventName: a = "keydown", passive: o = !1, dedupe: s = !1 } = r, c = Xe(t);
	return Je(i, a, (e) => {
		e.repeat && O(s) || c(e) && n(e);
	}, o);
}
function Qe(e) {
	return JSON.parse(JSON.stringify(e));
}
function $e(e, n, r, i = {}) {
	var a, o;
	let { clone: s = !1, passive: c = !1, eventName: l, deep: u = !1, defaultValue: d, shouldEmit: f } = i, p = _e(), m = r || p?.emit || (p == null || (a = p.$emit) == null ? void 0 : a.bind(p)) || (p == null || (o = p.proxy) == null || (o = o.$emit) == null ? void 0 : o.bind(p?.proxy)), h = l;
	n ||= "modelValue", h ||= `update:${n.toString()}`;
	let g = (e) => s ? typeof s == "function" ? s(e) : Qe(e) : e, _ = () => we(e[n]) ? g(e[n]) : d, v = (e) => {
		f ? f(e) && m(h, e) : m(h, e);
	};
	if (c) {
		let r = F(_()), i = !1;
		return y(() => e[n], (e) => {
			i || (i = !0, r.value = g(e), t(() => i = !1));
		}), y(r, (t) => {
			!i && (t !== e[n] || u) && v(t);
		}, { deep: u }), r;
	}
	return P({
		get() {
			return _();
		},
		set(e) {
			v(e);
		}
	});
}
// node_modules/reka-ui/dist/shared/renderSlotFragments.js
function et(e) {
	return e ? e.flatMap((e) => e.type === k ? et(e.children) : [e]) : [];
}
// node_modules/reka-ui/dist/ConfigProvider/ConfigProvider.js
var [tt, nt] = /*#__PURE__*/ ye("ConfigProvider"), rt = /* @__PURE__ */ new WeakMap();
function it(e, t) {
	let n = rt.get(e);
	n || (n = {
		owners: /* @__PURE__ */ new Set(),
		original: e.body.style.pointerEvents
	}, rt.set(e, n)), n.owners.add(t), e.body.style.pointerEvents = "none";
}
function at(e, t) {
	let n = rt.get(e);
	n?.owners.delete(t) && n.owners.size === 0 && (rt.delete(e), e.body.style.pointerEvents = n.original);
}
// node_modules/defu/dist/defu.mjs
function ot(e) {
	if (typeof e != "object" || !e) return !1;
	let t = Object.getPrototypeOf(e);
	return t !== null && t !== Object.prototype && Object.getPrototypeOf(t) !== null || Symbol.iterator in e ? !1 : Symbol.toStringTag in e ? Object.prototype.toString.call(e) === "[object Module]" : !0;
}
function st(e, t, n = ".", r) {
	if (!ot(t)) return st(e, {}, n, r);
	let i = { ...t };
	for (let t of Object.keys(e)) {
		if (t === "__proto__" || t === "constructor") continue;
		let a = e[t];
		a != null && (r && r(i, t, a, n) || (i[t] = Array.isArray(a) && Array.isArray(i[t]) ? [...a, ...i[t]] : ot(a) && ot(i[t]) ? st(a, i[t], (n ? `${n}.` : "") + t.toString(), r) : a));
	}
	return i;
}
function ct(e) {
	return (...t) => t.reduce((t, n) => st(t, n, "", e), {});
}
var lt = ct(), ut = Symbol("useBodyScrollLock"), dt = Ie(() => {
	let e = F(/* @__PURE__ */ new Map()), n = F(), r = P(() => {
		for (let t of e.value.values()) if (t) return !0;
		return !1;
	}), i = tt({ scrollBody: F(!0) }), a = null, o = () => {
		document.body.style.paddingRight = "", document.body.style.marginRight = "", at(document, ut), document.documentElement.style.removeProperty("--scrollbar-width"), document.body.style.overflow = n.value ?? "", Oe && a?.(), n.value = void 0;
	};
	return y(r, (e, s) => {
		if (!R) return;
		if (!e) {
			s && o();
			return;
		}
		n.value === void 0 && (n.value = document.body.style.overflow);
		let c = window.innerWidth - document.documentElement.clientWidth, l = {
			padding: c,
			margin: 0
		}, u = i.scrollBody?.value ? typeof i.scrollBody.value == "object" ? lt({
			padding: i.scrollBody.value.padding === !0 ? c : i.scrollBody.value.padding,
			margin: i.scrollBody.value.margin === !0 ? c : i.scrollBody.value.margin
		}, l) : l : {
			padding: 0,
			margin: 0
		};
		c > 0 && (document.body.style.paddingRight = typeof u.padding == "number" ? `${u.padding}px` : String(u.padding), document.body.style.marginRight = typeof u.margin == "number" ? `${u.margin}px` : String(u.margin), document.documentElement.style.setProperty("--scrollbar-width", `${c}px`), document.body.style.overflow = "hidden"), Oe && (a = Je(document, "touchmove", (e) => mt(e), { passive: !1 })), t(() => {
			r.value && (it(document, ut), document.body.style.overflow = "hidden");
		});
	}, {
		immediate: !0,
		flush: "sync"
	}), e;
});
function ft(e) {
	let t = Math.random().toString(36).substring(2, 7), n = dt();
	n.value.set(t, e ?? !1);
	let r = P({
		get: () => n.value.get(t) ?? !1,
		set: (e) => n.value.set(t, e)
	});
	return We(() => {
		n.value.delete(t);
	}), r;
}
function pt(e) {
	let t = window.getComputedStyle(e);
	if (t.overflowX === "scroll" || t.overflowY === "scroll" || t.overflowX === "auto" && e.clientWidth < e.scrollWidth || t.overflowY === "auto" && e.clientHeight < e.scrollHeight) return !0;
	{
		let t = e.parentNode;
		return !(t instanceof Element) || t.tagName === "BODY" ? !1 : pt(t);
	}
}
function mt(e) {
	let t = e || window.event, n = t.target;
	return n instanceof Element && pt(n) ? !1 : t.touches.length > 1 || (t.preventDefault && t.cancelable && t.preventDefault(), !1);
}
// node_modules/reka-ui/dist/shared/useDirection.js
function ht(e) {
	let t = tt({ dir: F("ltr") });
	return P(() => e?.value || t.dir?.value || "ltr");
}
// node_modules/reka-ui/dist/shared/useEmitAsProps.js
function gt(e) {
	let t = _e(), n = t?.type.emits, r = {};
	return n?.length || console.warn(`No emitted event found. Please check component: ${t?.type.__name}`), n?.forEach((t) => {
		r[te(A(t))] = (...n) => e(t, ...n);
	}), r;
}
// node_modules/reka-ui/dist/shared/useFocusGuards.js
var _t = 0;
function vt() {
	x((e) => {
		if (!R) return;
		let t = document.querySelectorAll("[data-reka-focus-guard]");
		document.body.insertAdjacentElement("afterbegin", t[0] ?? yt()), document.body.insertAdjacentElement("beforeend", t[1] ?? yt()), _t++, e(() => {
			_t === 1 && document.querySelectorAll("[data-reka-focus-guard]").forEach((e) => e.remove()), _t--;
		});
	});
}
function yt() {
	let e = document.createElement("span");
	return e.setAttribute("data-reka-focus-guard", ""), e.tabIndex = 0, e.style.outline = "none", e.style.opacity = "0", e.style.position = "fixed", e.style.pointerEvents = "none", e;
}
// node_modules/reka-ui/dist/shared/useForwardExpose.js
function z() {
	let e = _e(), t = F(), n = P(() => r());
	m(() => {
		n.value !== r() && se(t);
	});
	function r() {
		return t.value && "$el" in t.value && ["#text", "#comment"].includes(t.value.$el.nodeName) ? t.value.$el.nextElementSibling : qe(t);
	}
	let i = Object.assign({}, e.exposed), a = {};
	for (let t in e.props) Object.defineProperty(a, t, {
		enumerable: !0,
		configurable: !0,
		get: () => e.props[t]
	});
	if (Object.keys(i).length > 0) for (let e in i) Object.defineProperty(a, e, {
		enumerable: !0,
		configurable: !0,
		get: () => i[e]
	});
	Object.defineProperty(a, "$el", {
		enumerable: !0,
		configurable: !0,
		get: () => e.vnode.el
	}), e.exposed = a;
	function o(n) {
		if (t.value = n, n && (Object.defineProperty(a, "$el", {
			enumerable: !0,
			configurable: !0,
			get: () => n instanceof Element ? n : n.$el
		}), !(n instanceof Element) && !Object.hasOwn(n, "$el"))) {
			let t = n.$.exposed, r = Object.assign({}, a);
			for (let e in t) Object.defineProperty(r, e, {
				enumerable: !0,
				configurable: !0,
				get: () => t[e]
			});
			e.exposed = r;
		}
	}
	return {
		forwardRef: o,
		currentRef: t,
		currentElement: n
	};
}
// node_modules/reka-ui/dist/shared/useForwardProps.js
function bt(e) {
	let t = _e(), n = Object.keys(t?.type.props ?? {}).reduce((e, n) => {
		let r = (t?.type.props[n]).default;
		return r !== void 0 && (e[n] = r), e;
	}, {}), r = le(e);
	return P(() => {
		let e = {}, i = t?.vnode.props ?? {};
		return Object.keys(i).forEach((t) => {
			e[A(t)] = i[t];
		}), Object.keys({
			...n,
			...e
		}).reduce((e, t) => (r.value[t] !== void 0 && (e[t] = r.value[t]), e), {});
	});
}
// node_modules/reka-ui/dist/shared/useForwardPropsEmits.js
function xt(e, t) {
	let n = bt(e), r = t ? gt(t) : {};
	return P(() => ({
		...n.value,
		...r
	}));
}
// node_modules/aria-hidden/dist/es2015/index.js
var St = function(e) {
	return typeof document > "u" ? null : (Array.isArray(e) ? e[0] : e).ownerDocument.body;
}, Ct = /* @__PURE__ */ new WeakMap(), wt = /* @__PURE__ */ new WeakMap(), Tt = {}, Et = 0, Dt = function(e) {
	return e && (e.host || Dt(e.parentNode));
}, Ot = function(e, t) {
	return t.map(function(t) {
		if (e.contains(t)) return t;
		var n = Dt(t);
		return n && e.contains(n) ? n : (console.error("aria-hidden", t, "in not contained inside", e, ". Doing nothing"), null);
	}).filter(function(e) {
		return !!e;
	});
}, kt = function(e, t, n, r) {
	var i = Ot(t, Array.isArray(e) ? e : [e]);
	Tt[n] || (Tt[n] = /* @__PURE__ */ new WeakMap());
	var a = Tt[n], o = [], s = /* @__PURE__ */ new Set(), c = new Set(i), l = function(e) {
		e && !s.has(e) && (s.add(e), l(e.parentNode));
	};
	i.forEach(l);
	var u = function(e) {
		e && !c.has(e) && Array.prototype.forEach.call(e.children, function(e) {
			if (s.has(e)) u(e);
			else try {
				var t = e.getAttribute(r), i = t !== null && t !== "false", c = (Ct.get(e) || 0) + 1, l = (a.get(e) || 0) + 1;
				Ct.set(e, c), a.set(e, l), o.push(e), c === 1 && i && wt.set(e, !0), l === 1 && e.setAttribute(n, "true"), i || e.setAttribute(r, "true");
			} catch (t) {
				console.error("aria-hidden: cannot operate on ", e, t);
			}
		});
	};
	return u(t), s.clear(), Et++, function() {
		o.forEach(function(e) {
			var t = Ct.get(e) - 1, i = a.get(e) - 1;
			Ct.set(e, t), a.set(e, i), t || (wt.has(e) || e.removeAttribute(r), wt.delete(e)), i || e.removeAttribute(n);
		}), Et--, Et || (Ct = /* @__PURE__ */ new WeakMap(), Ct = /* @__PURE__ */ new WeakMap(), wt = /* @__PURE__ */ new WeakMap(), Tt = {});
	};
}, At = function(e, t, n) {
	n === void 0 && (n = "data-aria-hidden");
	var r = Array.from(Array.isArray(e) ? e : [e]), i = t || St(e);
	return i ? (r.push.apply(r, Array.from(i.querySelectorAll("[aria-live], script"))), kt(r, i, n, "aria-hidden")) : function() {
		return null;
	};
};
// node_modules/reka-ui/dist/shared/useHideOthers.js
function jt(e) {
	let t;
	y(() => qe(e), (e) => {
		let n = !1;
		try {
			n = !!e?.closest("[popover]:not(:popover-open)");
		} catch {}
		e && !n ? t = At(e) : t && t();
	}), f(() => {
		t && t();
	});
}
function Mt(e, t = "reka") {
	if (e) return e;
	let n, r = tt({ useId: void 0 });
	return n = r.useId ? r.useId() : b?.(), t ? `${t}-${n}` : n;
}
// node_modules/reka-ui/dist/shared/useSize.js
function Nt(e) {
	let t = F(), n = P(() => t.value?.width ?? 0), r = P(() => t.value?.height ?? 0), i;
	return d(() => {
		let n = qe(e);
		n ? (t.value = {
			width: n.offsetWidth,
			height: n.offsetHeight
		}, i = new ResizeObserver((e) => {
			if (!Array.isArray(e) || !e.length) return;
			let r = e[0], i, a;
			if ("borderBoxSize" in r) {
				let e = r.borderBoxSize, t = Array.isArray(e) ? e[0] : e;
				i = t.inlineSize, a = t.blockSize;
			} else i = n.offsetWidth, a = n.offsetHeight;
			t.value = {
				width: i,
				height: a
			};
		}), i.observe(n, { box: "border-box" })) : t.value = void 0;
	}), f(() => {
		i?.disconnect(), i = void 0;
	}), {
		width: n,
		height: r
	};
}
// node_modules/reka-ui/dist/shared/useStateMachine.js
function Pt(e, t) {
	let n = F(e);
	function r(e) {
		return t[n.value][e] ?? n.value;
	}
	return {
		state: n,
		dispatch: (e) => {
			n.value = r(e);
		}
	};
}
// node_modules/reka-ui/dist/Presence/usePresence.js
function Ft(e, n) {
	let r = F({}), i = F("none"), a = F(e), o = e.value ? "mounted" : "unmounted", s, c = n.value?.ownerDocument.defaultView ?? Ke, { state: l, dispatch: u } = Pt(o, {
		mounted: {
			UNMOUNT: "unmounted",
			ANIMATION_OUT: "unmountSuspended"
		},
		unmountSuspended: {
			MOUNT: "mounted",
			ANIMATION_END: "unmounted"
		},
		unmounted: { MOUNT: "mounted" }
	}), d = (e) => {
		if (R) {
			let t = new CustomEvent(e, {
				bubbles: !1,
				cancelable: !1
			});
			n.value?.dispatchEvent(t);
		}
	};
	y(e, async (e, a) => {
		let o = a !== e;
		if (await t(), o) {
			let t = i.value, o = It(n.value);
			e ? (u("MOUNT"), d("enter"), o === "none" && d("after-enter")) : o === "none" || o === "undefined" || r.value?.display === "none" ? (u("UNMOUNT"), d("leave"), d("after-leave")) : a && t !== o ? (u("ANIMATION_OUT"), d("leave")) : (u("UNMOUNT"), d("after-leave"));
		}
	}, { immediate: !0 });
	let p = (e) => {
		if (e.target !== n.value) return;
		let t = It(n.value), r = t.includes(CSS.escape(e.animationName)), i = l.value === "mounted" ? "enter" : "leave";
		if (r && (d(`after-${i}`), u("ANIMATION_END"), !a.value)) {
			let e = n.value.style.animationFillMode;
			n.value.style.animationFillMode = "forwards", s = c?.setTimeout(() => {
				n.value?.style.animationFillMode === "forwards" && (n.value.style.animationFillMode = e);
			});
		}
		t === "none" && u("ANIMATION_END");
	}, m = (e) => {
		e.target === n.value && (i.value = It(n.value));
	}, h = y(n, (e, t) => {
		e ? (r.value = getComputedStyle(e), e.addEventListener("animationstart", m), e.addEventListener("animationcancel", p), e.addEventListener("animationend", p)) : (u("ANIMATION_END"), s !== void 0 && c?.clearTimeout(s), t?.removeEventListener("animationstart", m), t?.removeEventListener("animationcancel", p), t?.removeEventListener("animationend", p));
	}, { immediate: !0 }), g = y(l, () => {
		let e = It(n.value);
		i.value = l.value === "mounted" ? e : "none";
	});
	return f(() => {
		h(), g(), n.value && (n.value.removeEventListener("animationstart", m), n.value.removeEventListener("animationcancel", p), n.value.removeEventListener("animationend", p)), s !== void 0 && c?.clearTimeout(s);
	}), { isPresent: P(() => ["mounted", "unmountSuspended"].includes(l.value)) };
}
function It(e) {
	return e && getComputedStyle(e).animationName || "none";
}
// node_modules/reka-ui/dist/Presence/Presence.js
var Lt = /*#__PURE__*/ r({
	name: "Presence",
	props: {
		present: {
			type: Boolean,
			required: !0
		},
		forceMount: { type: Boolean }
	},
	slots: {},
	setup(e, { slots: t, expose: n }) {
		let { present: r, forceMount: i } = fe(e), o = F(), { isPresent: s } = Ft(r, o);
		n({ present: s });
		let c = t.default({ present: s.value });
		c = et(c || []);
		let l = _e();
		if (c && c?.length > 1) {
			let e = l?.parent?.type.name ? `<${l.parent.type.name} />` : "component";
			throw Error([
				`Detected an invalid children for \`${e}\` for  \`Presence\` component.`,
				"",
				"Note: Presence works similarly to `v-if` directly, but it waits for animation/transition to finished before unmounting. So it expect only one direct child of valid VNode type.",
				"You can apply a few solutions:",
				["Provide a single child element so that `presence` directive attach correctly.", "Ensure the first child is an actual element instead of a raw text node or comment node."].map((e) => `  - ${e}`).join("\n")
			].join("\n"));
		}
		return () => i.value || r.value || s.value ? a(t.default({ present: s.value })[0], { ref: (e) => {
			let t = qe(e);
			return t?.hasAttribute === void 0 || (t?.hasAttribute("data-reka-popper-content-wrapper") ? o.value = t.firstElementChild : o.value = t), t;
		} }) : null;
	}
}), Rt = /*#__PURE__*/ r({
	name: "PrimitiveSlot",
	inheritAttrs: !1,
	setup(e, { attrs: t, slots: n }) {
		return () => {
			if (!n.default) return null;
			let e = et(n.default()), r = e.findIndex((e) => e.type !== he);
			if (r === -1) return e;
			let i = e[r];
			delete i.props?.ref;
			let a = i.props ? N(t, i.props) : t, o = ue({
				...i,
				props: {}
			}, a);
			return e.length === 1 ? o : (e[r] = o, e);
		};
	}
}), zt = [
	"area",
	"img",
	"input"
], B = /*#__PURE__*/ r({
	name: "Primitive",
	inheritAttrs: !1,
	props: {
		asChild: {
			type: Boolean,
			default: !1
		},
		as: {
			type: [String, Object],
			default: "div"
		}
	},
	setup(e, { attrs: t, slots: n }) {
		let r = e.asChild ? "template" : e.as;
		return typeof r == "string" && zt.includes(r) ? () => a(r, t) : r === "template" ? () => a(Rt, t, { default: n.default }) : () => a(e.as, t, { default: n.default });
	}
}), Bt = "dismissableLayer.pointerDownOutside", Vt = "dismissableLayer.focusOutside";
function Ht(e) {
	if (typeof e != "object" || !e) return !1;
	let t = e.ownerDocument?.defaultView;
	return typeof Element < "u" && e instanceof Element || !!t && e instanceof t.Element;
}
function Ut(e, t) {
	if (!Ht(t)) return !1;
	if (e.contains(t)) return !0;
	let n = t.closest("[data-dismissable-layer]"), r = e.dataset.dismissableLayer === "" ? e : e.querySelector("[data-dismissable-layer]"), i = Array.from(e.ownerDocument.querySelectorAll("[data-dismissable-layer]"));
	return !!(n && (r === n || i.indexOf(r) < i.indexOf(n)));
}
function Wt(e, t, n = !0) {
	let r = F(!1), i = F(() => {});
	return x((a) => {
		if (!R || !O(n)) return;
		let o = t?.value?.ownerDocument ?? globalThis.document, s = async (n) => {
			let a = n.target;
			if (t?.value && a) {
				if (Ut(t.value, a)) o.removeEventListener("click", i.value), r.value = !1;
				else {
					if (n.target && !r.value) {
						let t = { originalEvent: n };
						function r() {
							be(Bt, e, t);
						}
						n.pointerType === "touch" ? (o.removeEventListener("click", i.value), i.value = r, o.addEventListener("click", i.value, { once: !0 })) : r();
					} else o.removeEventListener("click", i.value);
					r.value = !1;
				}
			}
		}, c = window.setTimeout(() => {
			o.addEventListener("pointerdown", s);
		}, 0);
		a(() => {
			window.clearTimeout(c), o.removeEventListener("pointerdown", s), o.removeEventListener("click", i.value);
		});
	}), { onPointerDownCapture: () => {
		O(n) && (r.value = !0);
	} };
}
function Gt(e, n, r = !0) {
	let i = F(!1);
	return x((a) => {
		if (!R || !O(r)) return;
		let o = n?.value?.ownerDocument ?? globalThis.document, s = async (r) => {
			if (!n?.value) return;
			await t(), await t();
			let a = r.target;
			n.value && a && !Ut(n.value, a) && r.target && !i.value && be(Vt, e, { originalEvent: r });
		};
		o.addEventListener("focusin", s), a(() => o.removeEventListener("focusin", s));
	}), {
		onFocusCapture: () => {
			O(r) && (i.value = !0);
		},
		onBlurCapture: () => {
			O(r) && (i.value = !1);
		}
	};
}
// node_modules/reka-ui/dist/DismissableLayer/context.js
var V = /*#__PURE__*/ j({
	layersRoot: /* @__PURE__ */ new Set(),
	layersWithOutsidePointerEventsDisabled: /* @__PURE__ */ new Set(),
	branches: /* @__PURE__ */ new Set()
}), Kt = /* @__PURE__ */ r({
	__name: "DismissableLayer",
	props: {
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1,
			default: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		present: {
			type: Boolean,
			required: !1,
			default: !0
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"dismiss"
	],
	setup(e, { emit: n }) {
		let r = e, i = n, { forwardRef: a, currentElement: s } = z(), c = P(() => s.value?.ownerDocument ?? globalThis.document), l = P(() => V.layersRoot), d = P(() => s.value ? Array.from(l.value).indexOf(s.value) : -1), f = P(() => V.layersWithOutsidePointerEventsDisabled.size > 0), p = P(() => {
			let e = Array.from(l.value), [t] = [...V.layersWithOutsidePointerEventsDisabled].slice(-1), n = e.indexOf(t);
			return d.value >= n;
		}), m = Wt(async (e) => {
			let n = [...V.branches].some((t) => t?.contains(e.target));
			r.present && p.value && !n && (i("pointerDownOutside", e), i("interactOutside", e), await t(), e.defaultPrevented || i("dismiss"));
		}, s, () => r.present), h = Gt((e) => {
			let t = [...V.branches].some((t) => t?.contains(e.target));
			r.present && !t && (i("focusOutside", e), i("interactOutside", e), e.defaultPrevented || i("dismiss"));
		}, s);
		return Ze("Escape", (e) => {
			r.present && d.value === l.value.size - 1 && (i("escapeKeyDown", e), e.defaultPrevented || i("dismiss"));
		}, { target: () => c.value?.defaultView ?? globalThis.window }), y([
			s,
			() => r.disableOutsidePointerEvents,
			() => r.present
		], ([e, t, n], r, i) => {
			if (e && n && t) {
				let t = e.ownerDocument;
				it(t, e), V.layersWithOutsidePointerEventsDisabled.add(e), i(() => {
					V.layersWithOutsidePointerEventsDisabled.delete(e), at(t, e);
				});
			}
		}, { immediate: !0 }), y([s, () => r.present], ([e, t], n, r) => {
			e && t && (l.value.add(e), r(() => {
				l.value.delete(e);
			}));
		}, { immediate: !0 }), x((e) => {
			e(() => {
				s.value && (l.value.delete(s.value), V.layersWithOutsidePointerEventsDisabled.delete(s.value));
			});
		}), (t, n) => (o(), M(I(B), {
			ref: I(a),
			"as-child": e.asChild,
			as: e.as,
			"data-dismissable-layer": "",
			style: ce({ pointerEvents: f.value ? p.value ? "auto" : "none" : void 0 }),
			onFocusCapture: I(h).onFocusCapture,
			onBlurCapture: I(h).onBlurCapture,
			onPointerdownCapture: I(m).onPointerDownCapture
		}, {
			default: u(() => [g(t.$slots, "default")]),
			_: 3
		}, 8, [
			"as-child",
			"as",
			"style",
			"onFocusCapture",
			"onBlurCapture",
			"onPointerdownCapture"
		]));
	}
}), qt = Ce(() => F([]));
function Jt() {
	let e = qt();
	return {
		add(t) {
			let n = e.value[0];
			t !== n && n?.pause(), e.value = Yt(e.value, t), e.value.unshift(t);
		},
		remove(t) {
			e.value = Yt(e.value, t), e.value[0]?.resume();
		}
	};
}
function Yt(e, t) {
	let n = [...e], r = n.indexOf(t);
	return r !== -1 && n.splice(r, 1), n;
}
// node_modules/reka-ui/dist/FocusScope/utils.js
var Xt = "focusScope.autoFocusOnMount", Zt = "focusScope.autoFocusOnUnmount", Qt = {
	bubbles: !1,
	cancelable: !0
};
function $t(e, t) {
	let n = t;
	for (; n;) {
		if (e.contains(n)) return !0;
		n = n.getRootNode().host ?? null;
	}
	return !1;
}
function en(e, { select: t = !1 } = {}) {
	let n = L();
	for (let r of e) if (H(r, { select: t }), L() !== n) return !0;
}
function tn(e) {
	let t = nn(e);
	return [rn(t, e), rn(t.reverse(), e)];
}
function nn(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => {
		let t = e.tagName === "INPUT" && e.type === "hidden";
		return e.disabled || e.hidden || t ? NodeFilter.FILTER_SKIP : e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
	} });
	for (; n.nextNode();) t.push(n.currentNode);
	return t.sort((e, t) => e.tabIndex === t.tabIndex ? 0 : e.tabIndex === 0 ? 1 : t.tabIndex === 0 ? -1 : e.tabIndex - t.tabIndex);
}
function rn(e, t) {
	for (let n of e) if (!an(n, { upTo: t })) return n;
}
function an(e, { upTo: t }) {
	if (getComputedStyle(e).visibility === "hidden") return !0;
	for (; e;) {
		if (t !== void 0 && e === t) return !1;
		if (getComputedStyle(e).display === "none") return !0;
		e = e.parentElement;
	}
	return !1;
}
function on(e) {
	return e instanceof HTMLInputElement && "select" in e;
}
function H(e, { select: t = !1 } = {}) {
	if (e && e.focus) {
		let n = L();
		e.focus({ preventScroll: !0 }), e !== n && on(e) && t && e.select();
	}
}
// node_modules/reka-ui/dist/FocusScope/FocusScope.js
var sn = /* @__PURE__ */ r({
	__name: "FocusScope",
	props: {
		loop: {
			type: Boolean,
			required: !1,
			default: !1
		},
		trapped: {
			type: Boolean,
			required: !1,
			default: !1
		},
		present: {
			type: Boolean,
			required: !1,
			default: !0
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		}
	},
	emits: ["mountAutoFocus", "unmountAutoFocus"],
	setup(e, { emit: n }) {
		let r = e, i = n, { currentRef: a, currentElement: s } = z(), c = F(null), l = Jt(), d = /*#__PURE__*/ j({
			paused: !1,
			pause() {
				this.paused = !0;
			},
			resume() {
				this.paused = !1;
			}
		});
		x((e) => {
			if (!R) return;
			let t = s.value;
			if (!r.trapped) return;
			let n = t?.ownerDocument ?? document, i = t ? t.getRootNode() : n;
			function a(e) {
				if (d.paused || !t) return;
				let n = e.target;
				t.contains(n) ? c.value = n : H(c.value, { select: !0 });
			}
			function o(e) {
				if (d.paused || !t) return;
				let n = e.relatedTarget;
				n !== null && (t.contains(n) || H(c.value, { select: !0 }));
			}
			function l(e) {
				let n = c.value;
				if (n === null || !e.some((e) => e.removedNodes.length > 0)) return;
				let r = L();
				r && t.contains(r) || t.contains(n) || H(t);
			}
			function u(e) {
				if (d.paused || !t) return;
				let n = e.composedPath()[0];
				$t(t, n) || H(c.value, { select: !0 });
			}
			i.addEventListener("focusin", a), i.addEventListener("focusout", o), i !== n && n.addEventListener("focusin", u);
			let f = new MutationObserver(l);
			t && f.observe(t, {
				childList: !0,
				subtree: !0
			}), e(() => {
				i.removeEventListener("focusin", a), i.removeEventListener("focusout", o), i !== n && n.removeEventListener("focusin", u), f.disconnect();
			});
		});
		function f(e, t) {
			let n = new CustomEvent(Xt, Qt), r = (e) => i("mountAutoFocus", e);
			e.addEventListener(Xt, r), e.dispatchEvent(n), e.removeEventListener(Xt, r), n.defaultPrevented || (en(nn(e), { select: !0 }), L() === t && H(e));
		}
		x(async (e) => {
			let n = s.value;
			if (await t(), !n) return;
			r.present !== !1 && l.add(d);
			let a = L();
			!n.contains(a) && r.present !== !1 && f(n, a), e(() => {
				let e = new CustomEvent(Zt, Qt), t = (e) => {
					i("unmountAutoFocus", e);
				};
				n.addEventListener(Zt, t), n.dispatchEvent(e), n.setAttribute("data-focus-scope-unmounting", ""), setTimeout(() => {
					e.defaultPrevented || H(a ?? document.body, { select: !0 }), n.removeEventListener(Zt, t), l.remove(d), n.removeAttribute("data-focus-scope-unmounting");
				}, 0);
			});
		}), y(() => r.present, async (e, n) => {
			if (!R) return;
			if (e === !1 && n === !0) {
				l.remove(d);
				return;
			}
			if (e !== !0 || n !== !1) return;
			l.add(d), await t();
			let r = s.value;
			if (!r) return;
			let i = L();
			r.contains(i) || f(r, i);
		});
		function p(e) {
			if (!r.loop && !r.trapped || d.paused) return;
			let t = e.key === "Tab" && !e.altKey && !e.ctrlKey && !e.metaKey, n = L();
			if (t && n) {
				let t = e.currentTarget, [i, a] = tn(t);
				i && a ? !e.shiftKey && n === a ? (e.preventDefault(), r.loop && H(i, { select: !0 })) : e.shiftKey && n === i && (e.preventDefault(), r.loop && H(a, { select: !0 })) : n === t && e.preventDefault();
			}
		}
		return (t, n) => (o(), M(I(B), {
			ref_key: "currentRef",
			ref: a,
			tabindex: "-1",
			"as-child": e.asChild,
			as: e.as,
			onKeydown: p
		}, {
			default: u(() => [g(t.$slots, "default")]),
			_: 3
		}, 8, ["as-child", "as"]));
	}
}), cn = /* @__PURE__ */ r({
	__name: "Teleport",
	props: {
		to: {
			type: null,
			required: !1
		},
		disabled: {
			type: Boolean,
			required: !1
		},
		defer: {
			type: Boolean,
			required: !1
		},
		forceMount: {
			type: Boolean,
			required: !1
		}
	},
	setup(e) {
		let t = e, n = tt({}), r = P(() => t.to ?? n.teleportTo?.value ?? "body"), i = Ye();
		return (t, n) => I(i) || e.forceMount ? (o(), M(ee, {
			key: 0,
			to: r.value,
			disabled: e.disabled,
			defer: e.defer
		}, [g(t.$slots, "default")], 8, [
			"to",
			"disabled",
			"defer"
		])) : T("v-if", !0);
	}
}), [ln, un] = /*#__PURE__*/ ye("PopperRoot"), dn = /* @__PURE__ */ r({
	inheritAttrs: !1,
	__name: "PopperRoot",
	setup(e) {
		let t = F();
		return un({
			anchor: t,
			onAnchorChange: (e) => t.value = e
		}), (e, t) => g(e.$slots, "default");
	}
}), fn = /* @__PURE__ */ r({
	__name: "PopperAnchor",
	props: {
		reference: {
			type: null,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		}
	},
	setup(e) {
		let t = e, { forwardRef: n, currentElement: r } = z(), i = ln();
		return s(() => {
			i.onAnchorChange(t.reference ?? r.value);
		}), (t, r) => (o(), M(I(B), {
			ref: I(n),
			as: e.as,
			"as-child": e.asChild
		}, {
			default: u(() => [g(t.$slots, "default")]),
			_: 3
		}, 8, ["as", "as-child"]));
	}
});
// node_modules/reka-ui/dist/Popper/utils.js
function pn(e) {
	return e !== null;
}
function mn(e) {
	return {
		name: "transformOrigin",
		options: e,
		fn(t) {
			let { placement: n, rects: r, middlewareData: i } = t, a = i.arrow?.centerOffset !== 0, o = a ? 0 : e.arrowWidth, s = a ? 0 : e.arrowHeight, [c, l] = hn(n), u = {
				start: e.dir === "rtl" ? "100%" : "0%",
				center: "50%",
				end: e.dir === "rtl" ? "0%" : "100%"
			}[l], d = {
				start: "0%",
				center: "50%",
				end: "100%"
			}[l], f = (i.arrow?.x ?? 0) + o / 2, p = (i.arrow?.y ?? 0) + s / 2, m = "", h = "";
			return c === "bottom" ? (m = a ? u : `${f}px`, h = `${-s}px`) : c === "top" ? (m = a ? u : `${f}px`, h = `${r.floating.height + s}px`) : c === "right" ? (m = `${-s}px`, h = a ? d : `${p}px`) : c === "left" && (m = `${r.floating.width + s}px`, h = a ? d : `${p}px`), { data: {
				x: m,
				y: h
			} };
		}
	};
}
function hn(e) {
	let [t, n = "center"] = e.split("-");
	return [t, n];
}
// node_modules/@floating-ui/utils/dist/floating-ui.utils.mjs
var gn = [
	"top",
	"right",
	"bottom",
	"left"
], U = Math.min, W = Math.max, _n = Math.round, vn = Math.floor, G = (e) => ({
	x: e,
	y: e
}), yn = {
	left: "right",
	right: "left",
	bottom: "top",
	top: "bottom"
};
function bn(e, t, n) {
	return W(e, U(t, n));
}
function K(e, t) {
	return typeof e == "function" ? e(t) : e;
}
function q(e) {
	return e.split("-")[0];
}
function xn(e) {
	return e.split("-")[1];
}
function Sn(e) {
	return e === "x" ? "y" : "x";
}
function Cn(e) {
	return e === "y" ? "height" : "width";
}
function J(e) {
	let t = e[0];
	return t === "t" || t === "b" ? "y" : "x";
}
function wn(e) {
	return Sn(J(e));
}
function Tn(e, t, n) {
	n === void 0 && (n = !1);
	let r = xn(e), i = wn(e), a = Cn(i), o = i === "x" ? r === (n ? "end" : "start") ? "right" : "left" : r === "start" ? "bottom" : "top";
	return t.reference[a] > t.floating[a] && (o = Pn(o)), [o, Pn(o)];
}
function En(e) {
	let t = Pn(e);
	return [
		Dn(e),
		t,
		Dn(t)
	];
}
function Dn(e) {
	return e.includes("start") ? e.replace("start", "end") : e.replace("end", "start");
}
var On = ["left", "right"], kn = ["right", "left"], An = ["top", "bottom"], jn = ["bottom", "top"];
function Mn(e, t, n) {
	switch (e) {
		case "top":
		case "bottom": return n ? t ? kn : On : t ? On : kn;
		case "left":
		case "right": return t ? An : jn;
		default: return [];
	}
}
function Nn(e, t, n, r) {
	let i = xn(e), a = Mn(q(e), n === "start", r);
	return i && (a = a.map((e) => e + "-" + i), t && (a = a.concat(a.map(Dn)))), a;
}
function Pn(e) {
	let t = q(e);
	return yn[t] + e.slice(t.length);
}
function Fn(e) {
	return {
		top: e.top ?? 0,
		right: e.right ?? 0,
		bottom: e.bottom ?? 0,
		left: e.left ?? 0
	};
}
function In(e) {
	return typeof e == "number" ? {
		top: e,
		right: e,
		bottom: e,
		left: e
	} : Fn(e);
}
function Ln(e) {
	let { x: t, y: n, width: r, height: i } = e;
	return {
		width: r,
		height: i,
		top: n,
		left: t,
		right: t + r,
		bottom: n + i,
		x: t,
		y: n
	};
}
// node_modules/@floating-ui/core/dist/floating-ui.core.mjs
function Rn(e, t, n) {
	let { reference: r, floating: i } = e, a = J(t), o = wn(t), s = Cn(o), c = q(t), l = a === "y", u = r.x + r.width / 2 - i.width / 2, d = r.y + r.height / 2 - i.height / 2, f = r[s] / 2 - i[s] / 2, p;
	switch (c) {
		case "top":
			p = {
				x: u,
				y: r.y - i.height
			};
			break;
		case "bottom":
			p = {
				x: u,
				y: r.y + r.height
			};
			break;
		case "right":
			p = {
				x: r.x + r.width,
				y: d
			};
			break;
		case "left":
			p = {
				x: r.x - i.width,
				y: d
			};
			break;
		default: p = {
			x: r.x,
			y: r.y
		};
	}
	let m = xn(t);
	return m && (p[o] += f * (m === "end" ? 1 : -1) * (n && l ? -1 : 1)), p;
}
async function zn(e, t) {
	t === void 0 && (t = {});
	let { x: n, y: r, platform: i, rects: a, elements: o, strategy: s } = e, { boundary: c = "clippingAncestors", rootBoundary: l = "viewport", elementContext: u = "floating", altBoundary: d = !1, padding: f = 0 } = K(t, e), p = In(f), m = o[d ? u === "floating" ? "reference" : "floating" : u], h = Ln(await i.getClippingRect({
		element: await (i.isElement == null ? void 0 : i.isElement(m)) ?? !0 ? m : m.contextElement || await (i.getDocumentElement == null ? void 0 : i.getDocumentElement(o.floating)),
		boundary: c,
		rootBoundary: l,
		strategy: s
	})), g = u === "floating" ? {
		x: n,
		y: r,
		width: a.floating.width,
		height: a.floating.height
	} : a.reference, _ = await (i.getOffsetParent == null ? void 0 : i.getOffsetParent(o.floating)), v = await (i.isElement == null ? void 0 : i.isElement(_)) && await (i.getScale == null ? void 0 : i.getScale(_)) || {
		x: 1,
		y: 1
	}, y = Ln(i.convertOffsetParentRelativeRectToViewportRelativeRect ? await i.convertOffsetParentRelativeRectToViewportRelativeRect({
		elements: o,
		rect: g,
		offsetParent: _,
		strategy: s
	}) : g);
	return {
		top: (h.top - y.top + p.top) / v.y,
		bottom: (y.bottom - h.bottom + p.bottom) / v.y,
		left: (h.left - y.left + p.left) / v.x,
		right: (y.right - h.right + p.right) / v.x
	};
}
var Bn = 50, Vn = async (e, t, n) => {
	let { placement: r = "bottom", strategy: i = "absolute", middleware: a = [], platform: o } = n, s = o.detectOverflow ? o : {
		...o,
		detectOverflow: zn
	}, c = await (o.isRTL == null ? void 0 : o.isRTL(t)), l = await o.getElementRects({
		reference: e,
		floating: t,
		strategy: i
	}), { x: u, y: d } = Rn(l, r, c), f = r, p = 0, m = {};
	for (let n = 0; n < a.length; n++) {
		let h = a[n];
		if (!h) continue;
		let { name: g, fn: _ } = h, { x: v, y, data: b, reset: x } = await _({
			x: u,
			y: d,
			initialPlacement: r,
			placement: f,
			strategy: i,
			middlewareData: m,
			rects: l,
			platform: s,
			elements: {
				reference: e,
				floating: t
			}
		});
		u = v ?? u, d = y ?? d, m[g] = {
			...m[g],
			...b
		}, x && p < Bn && (p++, typeof x == "object" && (x.placement && (f = x.placement), x.rects && (l = x.rects === !0 ? await o.getElementRects({
			reference: e,
			floating: t,
			strategy: i
		}) : x.rects), {x: u, y: d} = Rn(l, f, c)), n = -1);
	}
	return {
		x: u,
		y: d,
		placement: f,
		strategy: i,
		middlewareData: m
	};
}, Hn = (e) => ({
	name: "arrow",
	options: e,
	async fn(t) {
		let { x: n, y: r, placement: i, rects: a, platform: o, elements: s, middlewareData: c } = t, { element: l, padding: u = 0 } = K(e, t) || {};
		if (l == null) return {};
		let d = In(u), f = {
			x: n,
			y: r
		}, p = wn(i), m = Cn(p), h = await o.getDimensions(l), g = p === "y", _ = g ? "top" : "left", v = g ? "bottom" : "right", y = g ? "clientHeight" : "clientWidth", b = a.reference[m] + a.reference[p] - f[p] - a.floating[m], x = f[p] - a.reference[p], S = await (o.getOffsetParent == null ? void 0 : o.getOffsetParent(l)), C = S ? S[y] : 0;
		C && await (o.isElement == null ? void 0 : o.isElement(S)) || (C = s.floating[y] || a.floating[m]);
		let w = b / 2 - x / 2, T = C / 2 - h[m] / 2 - 1, E = U(d[_], T), D = U(d[v], T), O = C - h[m] - D, k = C / 2 - h[m] / 2 + w, A = bn(E, k, O), j = !c.arrow && xn(i) != null && k !== A && a.reference[m] / 2 - (k < E ? E : D) - h[m] / 2 < 0, ee = j ? k < E ? k - E : k - O : 0;
		return {
			[p]: f[p] + ee,
			data: {
				[p]: A,
				centerOffset: k - A - ee,
				...j && { alignmentOffset: ee }
			},
			reset: j
		};
	}
}), Un = function(e) {
	return e === void 0 && (e = {}), {
		name: "flip",
		options: e,
		async fn(t) {
			var n;
			let { placement: r, middlewareData: i, rects: a, initialPlacement: o, platform: s, elements: c } = t, { mainAxis: l = !0, crossAxis: u = !0, fallbackPlacements: d, fallbackStrategy: f = "bestFit", fallbackAxisSideDirection: p = "none", flipAlignment: m = !0, ...h } = K(e, t);
			if ((n = i.arrow) != null && n.alignmentOffset) return {};
			let g = q(r), _ = J(o), v = q(o) === o, y = await (s.isRTL == null ? void 0 : s.isRTL(c.floating)), b = d || (v || !m ? [Pn(o)] : En(o)), x = p !== "none";
			!d && x && b.push(...Nn(o, m, p, y));
			let S = [o, ...b], C = await s.detectOverflow(t, h), w = [], T = i.flip?.overflows || [];
			if (l && w.push(C[g]), u) {
				let e = Tn(r, a, y);
				w.push(C[e[0]], C[e[1]]);
			}
			if (T = [...T, {
				placement: r,
				overflows: w
			}], !w.every((e) => e <= 0)) {
				let e = (i.flip?.index || 0) + 1, t = S[e];
				if (t && (u !== "alignment" || _ === J(t) || T.every((e) => J(e.placement) !== _ || e.overflows[0] > 0))) return {
					data: {
						index: e,
						overflows: T
					},
					reset: { placement: t }
				};
				let n = T.filter((e) => e.overflows[0] <= 0).sort((e, t) => e.overflows[1] - t.overflows[1])[0]?.placement;
				if (!n) switch (f) {
					case "bestFit": {
						let e = T.filter((e) => {
							if (x) {
								let t = J(e.placement);
								return t === _ || t === "y";
							}
							return !0;
						}).map((e) => [e.placement, e.overflows.filter((e) => e > 0).reduce((e, t) => e + t, 0)]).sort((e, t) => e[1] - t[1])[0]?.[0];
						e && (n = e);
						break;
					}
					case "initialPlacement": n = o;
				}
				if (r !== n) return { reset: { placement: n } };
			}
			return {};
		}
	};
};
function Wn(e, t) {
	return {
		top: e.top - t.height,
		right: e.right - t.width,
		bottom: e.bottom - t.height,
		left: e.left - t.width
	};
}
function Gn(e) {
	return gn.some((t) => e[t] >= 0);
}
var Kn = function(e) {
	return e === void 0 && (e = {}), {
		name: "hide",
		options: e,
		async fn(t) {
			let { rects: n, platform: r } = t, { strategy: i = "referenceHidden", ...a } = K(e, t);
			switch (i) {
				case "referenceHidden": {
					let e = Wn(await r.detectOverflow(t, {
						...a,
						elementContext: "reference"
					}), n.reference);
					return { data: {
						referenceHiddenOffsets: e,
						referenceHidden: Gn(e)
					} };
				}
				case "escaped": {
					let e = Wn(await r.detectOverflow(t, {
						...a,
						altBoundary: !0
					}), n.floating);
					return { data: {
						escapedOffsets: e,
						escaped: Gn(e)
					} };
				}
				default: return {};
			}
		}
	};
}, qn = /*#__PURE__*/ new Set(["left", "top"]);
async function Jn(e, t) {
	let { placement: n, platform: r, elements: i } = e, a = await (r.isRTL == null ? void 0 : r.isRTL(i.floating)), o = q(n), s = xn(n), c = J(n) === "y", l = qn.has(o) ? -1 : 1, u = a && c ? -1 : 1, d = K(t, e), { mainAxis: f, crossAxis: p, alignmentAxis: m } = typeof d == "number" ? {
		mainAxis: d,
		crossAxis: 0,
		alignmentAxis: null
	} : {
		mainAxis: d.mainAxis || 0,
		crossAxis: d.crossAxis || 0,
		alignmentAxis: d.alignmentAxis
	};
	return s && typeof m == "number" && (p = s === "end" ? m * -1 : m), c ? {
		x: p * u,
		y: f * l
	} : {
		x: f * l,
		y: p * u
	};
}
var Yn = function(e) {
	return e === void 0 && (e = 0), {
		name: "offset",
		options: e,
		async fn(t) {
			var n;
			let { x: r, y: i, placement: a, middlewareData: o } = t, s = await Jn(t, e);
			return a === o.offset?.placement && (n = o.arrow) != null && n.alignmentOffset ? {} : {
				x: r + s.x,
				y: i + s.y,
				data: {
					...s,
					placement: a
				}
			};
		}
	};
}, Xn = function(e) {
	return e === void 0 && (e = {}), {
		name: "shift",
		options: e,
		async fn(t) {
			let { x: n, y: r, placement: i, platform: a } = t, { mainAxis: o = !0, crossAxis: s = !1, limiter: c = { fn: (e) => {
				let { x: t, y: n } = e;
				return {
					x: t,
					y: n
				};
			} }, ...l } = K(e, t), u = {
				x: n,
				y: r
			}, d = await a.detectOverflow(t, l), f = J(i), p = Sn(f), m = u[p], h = u[f], g = (e, t) => bn(t + d[e === "y" ? "top" : "left"], t, t - d[e === "y" ? "bottom" : "right"]);
			o && (m = g(p, m)), s && (h = g(f, h));
			let _ = c.fn({
				...t,
				[p]: m,
				[f]: h
			});
			return {
				..._,
				data: {
					x: _.x - n,
					y: _.y - r,
					enabled: {
						[p]: o,
						[f]: s
					}
				}
			};
		}
	};
}, Zn = function(e) {
	return e === void 0 && (e = {}), {
		options: e,
		fn(t) {
			let { x: n, y: r, placement: i, rects: a, middlewareData: o } = t, { offset: s = 0, mainAxis: c = !0, crossAxis: l = !0 } = K(e, t), u = {
				x: n,
				y: r
			}, d = J(i), f = Sn(d), p = u[f], m = u[d], h = K(s, t), g = typeof h == "number" ? {
				mainAxis: h,
				crossAxis: 0
			} : {
				mainAxis: h.mainAxis ?? 0,
				crossAxis: h.crossAxis ?? 0
			};
			if (c) {
				let e = f === "y" ? "height" : "width", t = a.reference[f] - a.floating[e] + g.mainAxis, n = a.reference[f] + a.reference[e] - g.mainAxis;
				p < t ? p = t : p > n && (p = n);
			}
			if (l) {
				let e = f === "y" ? "width" : "height", t = qn.has(q(i)), n = a.reference[d] - a.floating[e] + (t && o.offset?.[d] || 0) + (t ? 0 : g.crossAxis), r = a.reference[d] + a.reference[e] + (t ? 0 : o.offset?.[d] || 0) - (t ? g.crossAxis : 0);
				m < n ? m = n : m > r && (m = r);
			}
			return {
				[f]: p,
				[d]: m
			};
		}
	};
}, Qn = function(e) {
	return e === void 0 && (e = {}), {
		name: "size",
		options: e,
		async fn(t) {
			let { placement: n, rects: r, platform: i, elements: a } = t, { apply: o = () => {}, ...s } = K(e, t), c = await i.detectOverflow(t, s), l = q(n), u = xn(n), d = J(n) === "y", { width: f, height: p } = r.floating, m, h;
			l === "top" || l === "bottom" ? (m = l, h = u === (await (i.isRTL == null ? void 0 : i.isRTL(a.floating)) ? "start" : "end") ? "left" : "right") : (h = l, m = u === "end" ? "top" : "bottom");
			let g = p - c.top - c.bottom, _ = f - c.left - c.right, v = U(p - c[m], g), y = U(f - c[h], _), b = t.middlewareData.shift, x = !b, S = v, C = y;
			b != null && b.enabled.x && (C = _), b != null && b.enabled.y && (S = g), x && !u && (d ? C = f - 2 * W(c.left, c.right) : S = p - 2 * W(c.top, c.bottom)), await o({
				...t,
				availableWidth: C,
				availableHeight: S
			});
			let w = await i.getDimensions(a.floating);
			return f !== w.width || p !== w.height ? { reset: { rects: !0 } } : {};
		}
	};
};
// node_modules/@floating-ui/utils/dist/floating-ui.utils.dom.mjs
function $n() {
	return typeof window < "u";
}
function er(e) {
	return tr(e) ? (e.nodeName || "").toLowerCase() : "#document";
}
function Y(e) {
	var t;
	return (e == null || (t = e.ownerDocument) == null ? void 0 : t.defaultView) || window;
}
function X(e) {
	return ((tr(e) ? e.ownerDocument : e.document) || window.document)?.documentElement;
}
function tr(e) {
	return $n() ? e instanceof Node || e instanceof Y(e).Node : !1;
}
function Z(e) {
	return $n() ? e instanceof Element || e instanceof Y(e).Element : !1;
}
function Q(e) {
	return $n() ? e instanceof HTMLElement || e instanceof Y(e).HTMLElement : !1;
}
function nr(e) {
	return !$n() || typeof ShadowRoot > "u" ? !1 : e instanceof ShadowRoot || e instanceof Y(e).ShadowRoot;
}
function rr(e) {
	let { overflow: t, overflowX: n, overflowY: r, display: i } = $(e);
	return /auto|scroll|overlay|hidden|clip/.test(t + r + n) && i !== "inline" && i !== "contents";
}
function ir(e) {
	return /^(table|td|th)$/.test(er(e));
}
function ar(e) {
	try {
		if (e.matches(":popover-open")) return !0;
	} catch {}
	try {
		return e.matches(":modal");
	} catch {
		return !1;
	}
}
var or = /transform|translate|scale|rotate|perspective|filter/, sr = /paint|layout|strict|content/, cr = (e) => !!e && e !== "none", lr;
function ur(e) {
	let t = Z(e) ? $(e) : e;
	return cr(t.transform) || cr(t.translate) || cr(t.scale) || cr(t.rotate) || cr(t.perspective) || !fr() && (cr(t.backdropFilter) || cr(t.filter)) || or.test(t.willChange || "") || sr.test(t.contain || "");
}
function dr(e) {
	let t = hr(e);
	for (; Q(t) && !pr(t);) {
		if (ur(t)) return t;
		if (ar(t)) return null;
		t = hr(t);
	}
	return null;
}
function fr() {
	return lr ??= typeof CSS < "u" && CSS.supports && CSS.supports("-webkit-backdrop-filter", "none"), lr;
}
function pr(e) {
	return /^(html|body|#document)$/.test(er(e));
}
function $(e) {
	return Y(e).getComputedStyle(e);
}
function mr(e) {
	return Z(e) ? {
		scrollLeft: e.scrollLeft,
		scrollTop: e.scrollTop
	} : {
		scrollLeft: e.scrollX,
		scrollTop: e.scrollY
	};
}
function hr(e) {
	if (er(e) === "html") return e;
	let t = e.assignedSlot || e.parentNode || nr(e) && e.host || X(e);
	return nr(t) ? t.host : t;
}
function gr(e) {
	let t = hr(e);
	return pr(t) ? (e.ownerDocument || e).body : Q(t) && rr(t) ? t : gr(t);
}
function _r(e, t, n) {
	t === void 0 && (t = []), n === void 0 && (n = !0);
	let r = gr(e), i = r === e.ownerDocument?.body, a = Y(r);
	if (i) {
		let e = vr(a);
		return t.concat(a, a.visualViewport || [], rr(r) ? r : [], e && n ? _r(e) : []);
	}
	return t.concat(r, _r(r, [], n));
}
function vr(e) {
	return e.parent && Object.getPrototypeOf(e.parent) ? e.frameElement : null;
}
// node_modules/@floating-ui/dom/dist/floating-ui.dom.mjs
function yr(e) {
	let t = $(e), n = parseFloat(t.width) || 0, r = parseFloat(t.height) || 0, i = Q(e), a = i ? e.offsetWidth : n, o = i ? e.offsetHeight : r, s = _n(n) !== a || _n(r) !== o;
	return s && (n = a, r = o), {
		width: n,
		height: r,
		$: s
	};
}
function br(e) {
	return Z(e) ? e : e.contextElement;
}
function xr(e) {
	let t = br(e);
	if (!Q(t)) return G(1);
	let n = t.getBoundingClientRect(), { width: r, height: i, $: a } = yr(t), o = (a ? _n(n.width) : n.width) / r, s = (a ? _n(n.height) : n.height) / i;
	return o && Number.isFinite(o) || (o = 1), s && Number.isFinite(s) || (s = 1), {
		x: o,
		y: s
	};
}
var Sr = /*#__PURE__*/ G(0);
function Cr(e) {
	let t = Y(e);
	return !fr() || !t.visualViewport ? Sr : {
		x: t.visualViewport.offsetLeft,
		y: t.visualViewport.offsetTop
	};
}
function wr(e, t, n) {
	return t === void 0 && (t = !1), !!n && t && n === Y(e);
}
function Tr(e, t, n, r) {
	t === void 0 && (t = !1), n === void 0 && (n = !1);
	let i = e.getBoundingClientRect(), a = br(e), o = G(1);
	t && (r ? Z(r) && (o = xr(r)) : o = xr(e));
	let s = wr(a, n, r) ? Cr(a) : G(0), c = (i.left + s.x) / o.x, l = (i.top + s.y) / o.y, u = i.width / o.x, d = i.height / o.y;
	if (a && r) {
		let e = Y(a), t = Z(r) ? Y(r) : r, n = e, i = vr(n);
		for (; i && t !== n;) {
			let e = xr(i), t = i.getBoundingClientRect(), r = $(i), a = t.left + (i.clientLeft + parseFloat(r.paddingLeft)) * e.x, o = t.top + (i.clientTop + parseFloat(r.paddingTop)) * e.y;
			c *= e.x, l *= e.y, u *= e.x, d *= e.y, c += a, l += o, n = Y(i), i = vr(n);
		}
	}
	return Ln({
		width: u,
		height: d,
		x: c,
		y: l
	});
}
function Er(e, t) {
	let n = mr(e).scrollLeft;
	return t ? t.left + n : Tr(X(e)).left + n;
}
function Dr(e, t) {
	let n = e.getBoundingClientRect();
	return {
		x: n.left + t.scrollLeft - Er(e, n),
		y: n.top + t.scrollTop
	};
}
function Or(e) {
	let { elements: t, rect: n, offsetParent: r, strategy: i } = e, a = i === "fixed", o = X(r), s = t ? ar(t.floating) : !1;
	if (r === o || s && a) return n;
	let c = {
		scrollLeft: 0,
		scrollTop: 0
	}, l = G(1), u = G(0), d = Q(r);
	if ((d || !a) && ((er(r) !== "body" || rr(o)) && (c = mr(r)), d)) {
		let e = Tr(r);
		l = xr(r), u.x = e.x + r.clientLeft, u.y = e.y + r.clientTop;
	}
	let f = o && !d && !a ? Dr(o, c) : G(0);
	return {
		width: n.width * l.x,
		height: n.height * l.y,
		x: n.x * l.x - c.scrollLeft * l.x + u.x + f.x,
		y: n.y * l.y - c.scrollTop * l.y + u.y + f.y
	};
}
function kr(e) {
	return e.getClientRects ? Array.from(e.getClientRects()) : [];
}
function Ar(e) {
	let t = mr(e), n = e.ownerDocument.body, r = W(e.scrollWidth, e.clientWidth, n.scrollWidth, n.clientWidth), i = W(e.scrollHeight, e.clientHeight, n.scrollHeight, n.clientHeight), a = -t.scrollLeft + Er(e), o = -t.scrollTop;
	return $(n).direction === "rtl" && (a += W(e.clientWidth, n.clientWidth) - r), {
		width: r,
		height: i,
		x: a,
		y: o
	};
}
var jr = 25;
function Mr(e, t, n) {
	n === void 0 && (n = "viewport");
	let r = n === "layoutViewport", i = Y(e), a = X(e), o = i.visualViewport, s = a.clientWidth, c = a.clientHeight, l = 0, u = 0;
	if (o) {
		let e = !fr() || t === "fixed";
		r ? e || (l = -o.offsetLeft, u = -o.offsetTop) : (s = o.width, c = o.height, e && (l = o.offsetLeft, u = o.offsetTop));
	}
	if (Er(a) <= 0) {
		let e = a.ownerDocument, t = e.body, n = getComputedStyle(t), r = e.compatMode === "CSS1Compat" && parseFloat(n.marginLeft) + parseFloat(n.marginRight) || 0, i = Math.abs(a.clientWidth - t.clientWidth - r), o = getComputedStyle(a).scrollbarGutter === "stable both-edges" ? i / 2 : i;
		o <= jr && (s -= o);
	}
	return {
		width: s,
		height: c,
		x: l,
		y: u
	};
}
function Nr(e, t) {
	let n = Tr(e, !0, t === "fixed"), r = n.top + e.clientTop, i = n.left + e.clientLeft, a = xr(e);
	return {
		width: e.clientWidth * a.x,
		height: e.clientHeight * a.y,
		x: i * a.x,
		y: r * a.y
	};
}
function Pr(e, t, n) {
	let r;
	if (t === "viewport" || t === "layoutViewport") r = Mr(e, n, t);
	else if (t === "document") r = Ar(X(e));
	else if (Z(t)) r = Nr(t, n);
	else {
		let n = Cr(e);
		r = {
			x: t.x - n.x,
			y: t.y - n.y,
			width: t.width,
			height: t.height
		};
	}
	return Ln(r);
}
function Fr(e, t) {
	let n = t.get(e);
	if (n) return n;
	let r = _r(e, [], !1).filter((e) => Z(e) && er(e) !== "body"), i = null, a = $(e).position === "fixed", o = a ? hr(e) : e;
	for (; Z(o) && !pr(o);) {
		let e = $(o), t = ur(o), n = i ? i.position : a ? "fixed" : "";
		!t && (n === "fixed" || n === "absolute" && e.position === "static") ? r = r.filter((e) => e !== o) : i = e, o = hr(o);
	}
	return t.set(e, r), r;
}
function Ir(e) {
	let { element: t, boundary: n, rootBoundary: r, strategy: i } = e, a = [...n === "clippingAncestors" ? ar(t) ? [] : Fr(t, this._c) : [].concat(n), r], o = Pr(t, a[0], i), s = o.top, c = o.right, l = o.bottom, u = o.left;
	for (let e = 1; e < a.length; e++) {
		let n = Pr(t, a[e], i);
		s = W(n.top, s), c = U(n.right, c), l = U(n.bottom, l), u = W(n.left, u);
	}
	return {
		width: c - u,
		height: l - s,
		x: u,
		y: s
	};
}
function Lr(e) {
	let { width: t, height: n } = yr(e);
	return {
		width: t,
		height: n
	};
}
function Rr(e, t, n) {
	let r = Q(t), i = X(t), a = n === "fixed", o = Tr(e, !0, a, t), s = {
		scrollLeft: 0,
		scrollTop: 0
	}, c = G(0);
	if ((r || !a) && ((er(t) !== "body" || rr(i)) && (s = mr(t)), r)) {
		let e = Tr(t, !0, a, t);
		c.x = e.x + t.clientLeft, c.y = e.y + t.clientTop;
	}
	!r && i && (c.x = Er(i));
	let l = i && !r && !a ? Dr(i, s) : G(0);
	return {
		x: o.left + s.scrollLeft - c.x - l.x,
		y: o.top + s.scrollTop - c.y - l.y,
		width: o.width,
		height: o.height
	};
}
function zr(e) {
	return $(e).position === "static";
}
function Br(e, t) {
	if (!Q(e) || $(e).position === "fixed") return null;
	if (t) return t(e);
	let n = e.offsetParent;
	return X(e) === n && (n = n.ownerDocument.body), n;
}
function Vr(e, t) {
	let n = Y(e);
	if (ar(e)) return n;
	if (!Q(e)) {
		let t = hr(e);
		for (; t && !pr(t);) {
			if (Z(t) && !zr(t)) return t;
			t = hr(t);
		}
		return n;
	}
	let r = Br(e, t);
	for (; r && ir(r) && zr(r);) r = Br(r, t);
	return r && pr(r) && zr(r) && !ur(r) ? n : r || dr(e) || n;
}
var Hr = async function(e) {
	let t = this.getOffsetParent || Vr, n = this.getDimensions, r = await n(e.floating);
	return {
		reference: Rr(e.reference, await t(e.floating), e.strategy),
		floating: {
			x: 0,
			y: 0,
			width: r.width,
			height: r.height
		}
	};
};
function Ur(e) {
	return $(e).direction === "rtl";
}
var Wr = {
	convertOffsetParentRelativeRectToViewportRelativeRect: Or,
	getDocumentElement: X,
	getClippingRect: Ir,
	getOffsetParent: Vr,
	getElementRects: Hr,
	getClientRects: kr,
	getDimensions: Lr,
	getScale: xr,
	isElement: Z,
	isRTL: Ur
};
function Gr(e, t) {
	return e.x === t.x && e.y === t.y && e.width === t.width && e.height === t.height;
}
function Kr(e, t, n) {
	let r = null, i, a = X(e);
	function o() {
		var e;
		clearTimeout(i), (e = r) == null || e.disconnect(), r = null;
	}
	function s(n, c) {
		n === void 0 && (n = !1), c === void 0 && (c = 1), o();
		let l = e.getBoundingClientRect(), { left: u, top: d, width: f, height: p } = l;
		if (n || t(), !f || !p) return;
		let m = vn(d), h = vn(a.clientWidth - (u + f)), g = vn(a.clientHeight - (d + p)), _ = vn(u), v = {
			rootMargin: -m + "px " + -h + "px " + -g + "px " + -_ + "px",
			threshold: W(0, U(1, c)) || 1
		}, y = !0;
		function b(t) {
			let n = t[0].intersectionRatio;
			if (!Gr(l, e.getBoundingClientRect())) return s();
			if (n !== c) {
				if (!y) return s();
				n ? s(!1, n) : i = setTimeout(() => {
					s(!1, 1e-7);
				}, 1e3);
			}
			y = !1;
		}
		try {
			r = new IntersectionObserver(b, {
				...v,
				root: a.ownerDocument
			});
		} catch {
			r = new IntersectionObserver(b, v);
		}
		r.observe(e);
	}
	let c = Y(e), l = () => s(n);
	return c.addEventListener("resize", l), s(!0), () => {
		c.removeEventListener("resize", l), o();
	};
}
function qr(e, t, n, r) {
	r === void 0 && (r = {});
	let { ancestorScroll: i = !0, ancestorResize: a = !0, elementResize: o = typeof ResizeObserver == "function", layoutShift: s = typeof IntersectionObserver == "function", animationFrame: c = !1 } = r, l = br(e), u = i || a ? [...l ? _r(l) : [], ...t ? _r(t) : []] : [];
	u.forEach((e) => {
		i && e.addEventListener("scroll", n), a && e.addEventListener("resize", n);
	});
	let d = l && s ? Kr(l, n, a) : null, f = -1, p = null;
	o && (p = new ResizeObserver((e) => {
		let [r] = e;
		r && r.target === l && p && t && (p.unobserve(t), cancelAnimationFrame(f), f = requestAnimationFrame(() => {
			var e;
			(e = p) == null || e.observe(t);
		})), n();
	}), l && !c && p.observe(l), t && p.observe(t));
	let m, h = c ? Tr(e) : null;
	c && g();
	function g() {
		let t = Tr(e);
		h && !Gr(h, t) && n(), h = t, m = requestAnimationFrame(g);
	}
	return n(), () => {
		var e;
		u.forEach((e) => {
			i && e.removeEventListener("scroll", n), a && e.removeEventListener("resize", n);
		}), d?.(), (e = p) == null || e.disconnect(), p = null, c && cancelAnimationFrame(m);
	};
}
var Jr = Yn, Yr = Xn, Xr = Un, Zr = Qn, Qr = Kn, $r = Hn, ei = Zn, ti = (e, t, n) => {
	let r = /* @__PURE__ */ new Map(), i = n ?? {}, a = {
		...Wr,
		...i.platform,
		_c: r
	};
	return Vn(e, t, {
		...i,
		platform: a
	});
};
// node_modules/@floating-ui/vue/dist/floating-ui.vue.mjs
function ni(e) {
	return typeof e == "object" && !!e && "$el" in e;
}
function ri(e) {
	if (ni(e)) {
		let t = e.$el;
		return tr(t) && er(t) === "#comment" ? null : t;
	}
	return e;
}
function ii(e) {
	return {
		name: "arrow",
		options: e,
		fn(t) {
			let n = ri(O(e.element));
			return n == null ? {} : $r({
				element: n,
				padding: e.padding
			}).fn(t);
		}
	};
}
function ai(e) {
	return typeof window > "u" ? 1 : (e.ownerDocument.defaultView || window).devicePixelRatio || 1;
}
function oi(e, t) {
	let n = ai(e);
	return Math.round(t * n) / n;
}
function si(t, n, r) {
	r === void 0 && (r = {});
	let i = r.whileElementsMounted, a = P(() => O(r.open) ?? !0), o = P(() => O(r.middleware)), s = P(() => O(r.placement) ?? "bottom"), c = P(() => O(r.strategy) ?? "absolute"), l = P(() => O(r.transform) ?? !0), u = P(() => ri(t.value)), d = P(() => ri(n.value)), f = F(0), p = F(0), m = F(c.value), h = F(s.value), g = E({}), _ = F(!1), v = P(() => {
		let e = {
			position: m.value,
			left: "0",
			top: "0"
		};
		if (!d.value) return e;
		let t = oi(d.value, f.value), n = oi(d.value, p.value);
		return l.value ? {
			...e,
			transform: "translate(" + t + "px, " + n + "px)",
			...ai(d.value) >= 1.5 && { willChange: "transform" }
		} : {
			position: m.value,
			left: t + "px",
			top: n + "px"
		};
	}), b;
	function x() {
		if (u.value == null || d.value == null) return;
		let e = a.value;
		ti(u.value, d.value, {
			middleware: o.value,
			placement: s.value,
			strategy: c.value
		}).then((t) => {
			f.value = t.x, p.value = t.y, m.value = t.strategy, h.value = t.placement, g.value = t.middlewareData, _.value = e !== !1;
		});
	}
	function S() {
		typeof b == "function" && (b(), b = void 0);
	}
	function C() {
		S(), i === void 0 ? x() : u.value != null && d.value != null && (b = i(u.value, d.value, x));
	}
	function T() {
		a.value || (_.value = !1);
	}
	return y([
		o,
		s,
		c,
		a
	], x, { flush: "sync" }), y([u, d], C, { flush: "sync" }), y(a, T, { flush: "sync" }), w() && e(S), {
		x: ie(f),
		y: ie(p),
		strategy: ie(m),
		placement: ie(h),
		middlewareData: ie(g),
		isPositioned: ie(_),
		floatingStyles: v,
		update: x
	};
}
// node_modules/reka-ui/dist/Popper/PopperContent.js
var ci = ["dir"], li = {
	side: "bottom",
	sideOffset: 0,
	sideFlip: !0,
	align: "center",
	alignOffset: 0,
	alignFlip: !0,
	arrowPadding: 0,
	hideShiftedArrow: !0,
	avoidCollisions: !0,
	collisionBoundary: () => [],
	collisionPadding: 0,
	sticky: "partial",
	hideWhenDetached: !1,
	positionStrategy: "fixed",
	updatePositionStrategy: "optimized",
	prioritizePosition: !1
}, [ui, di] = /*#__PURE__*/ ye("PopperContent"), fi = /* @__PURE__ */ r({
	inheritAttrs: !1,
	__name: "PopperContent",
	props: /* @__PURE__ */ p({
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		}
	}, { ...li }),
	emits: ["placed"],
	setup(e, { emit: t }) {
		let n = e, r = t, i = ln(), { forwardRef: a, currentElement: c } = z(), d = ht(P(() => n.dir)), f = F(), p = F(), { width: m, height: h } = Nt(p), _ = P(() => n.side + (n.align === "center" ? "" : `-${n.align}`)), v = P(() => typeof n.collisionPadding == "number" ? n.collisionPadding : {
			top: 0,
			right: 0,
			bottom: 0,
			left: 0,
			...n.collisionPadding
		}), y = P(() => Array.isArray(n.collisionBoundary) ? n.collisionBoundary : [n.collisionBoundary]), b = P(() => ({
			padding: v.value,
			boundary: y.value.filter(pn),
			altBoundary: y.value.length > 0
		})), S = P(() => ({
			mainAxis: n.sideFlip,
			crossAxis: n.alignFlip
		})), C = P(() => [
			Jr({
				mainAxis: n.sideOffset + h.value,
				alignmentAxis: n.alignOffset
			}),
			n.prioritizePosition && n.avoidCollisions && Xr({
				...b.value,
				...S.value
			}),
			n.avoidCollisions && Yr({
				mainAxis: !0,
				crossAxis: !!n.prioritizePosition,
				limiter: n.sticky === "partial" ? ei() : void 0,
				...b.value
			}),
			!n.prioritizePosition && n.avoidCollisions && Xr({
				...b.value,
				...S.value
			}),
			Zr({
				...b.value,
				apply: ({ elements: e, rects: t, availableWidth: n, availableHeight: r }) => {
					let { width: i, height: a } = t.reference, o = e.floating.style;
					o.setProperty("--reka-popper-available-width", `${n}px`), o.setProperty("--reka-popper-available-height", `${r}px`), o.setProperty("--reka-popper-anchor-width", `${i}px`), o.setProperty("--reka-popper-anchor-height", `${a}px`);
				}
			}),
			p.value && ii({
				element: p.value,
				padding: n.arrowPadding
			}),
			mn({
				arrowWidth: m.value,
				arrowHeight: h.value,
				dir: d.value
			}),
			n.hideWhenDetached && Qr({
				strategy: "referenceHidden",
				...b.value
			})
		]), { floatingStyles: w, placement: T, isPositioned: E, middlewareData: D, update: O } = si(P(() => n.reference ?? i.anchor.value), f, {
			strategy: n.positionStrategy,
			placement: _,
			whileElementsMounted: (...e) => qr(...e, {
				layoutShift: !n.disableUpdateOnLayoutShift,
				animationFrame: n.updatePositionStrategy === "always"
			}),
			middleware: C
		}), k = P(() => hn(T.value)[0]), A = P(() => hn(T.value)[1]);
		s(() => {
			E.value && r("placed");
		});
		let j = P(() => {
			let e = D.value.arrow?.centerOffset !== 0;
			return n.hideShiftedArrow && e;
		}), ee = F("");
		return x(() => {
			c.value && (ee.value = window.getComputedStyle(c.value).zIndex);
		}), di({
			placedSide: k,
			onArrowChange: (e) => p.value = e,
			arrowX: P(() => D.value.arrow?.x ?? 0),
			arrowY: P(() => D.value.arrow?.y ?? 0),
			shouldHideArrow: j
		}), (e, t) => (o(), ge("div", {
			ref_key: "floatingRef",
			ref: f,
			"data-reka-popper-content-wrapper": "",
			dir: I(d),
			style: ce({
				...I(w),
				transform: I(E) ? I(w).transform : "translate(0, -200%)",
				minWidth: "max-content",
				zIndex: ee.value,
				"--reka-popper-transform-origin": [I(D).transformOrigin?.x, I(D).transformOrigin?.y].join(" "),
				...I(D).hide?.referenceHidden && {
					visibility: "hidden",
					pointerEvents: "none"
				}
			})
		}, [n.memoDependencies ? l([
			n.asChild,
			n.as,
			k.value,
			A.value,
			I(E),
			...Object.values(e.$attrs),
			...n.memoDependencies
		], () => (o(), M(I(B), N({
			key: 0,
			ref: I(a)
		}, e.$attrs, {
			"as-child": n.asChild,
			as: n.as,
			"data-side": k.value,
			"data-align": A.value,
			style: { animation: I(E) ? void 0 : "none" }
		}), {
			default: u(() => [g(e.$slots, "default")]),
			_: 3
		}, 16, [
			"as-child",
			"as",
			"data-side",
			"data-align",
			"style"
		])), t, 0) : (o(), M(I(B), N({
			key: 1,
			ref: I(a)
		}, e.$attrs, {
			"as-child": n.asChild,
			as: n.as,
			"data-side": k.value,
			"data-align": A.value,
			dir: I(d),
			style: { animation: I(E) ? void 0 : "none" }
		}), {
			default: u(() => [g(e.$slots, "default")]),
			_: 3
		}, 16, [
			"as-child",
			"as",
			"data-side",
			"data-align",
			"dir",
			"style"
		]))], 12, ci));
	}
}), [pi, mi] = /*#__PURE__*/ ye("PopoverRoot"), hi = /* @__PURE__ */ r({
	__name: "PopoverRoot",
	props: {
		defaultOpen: {
			type: Boolean,
			required: !1,
			default: !1
		},
		open: {
			type: Boolean,
			required: !1,
			default: void 0
		},
		modal: {
			type: Boolean,
			required: !1,
			default: !1
		}
	},
	emits: ["update:open"],
	setup(e, { emit: t }) {
		let n = e, r = t, { modal: i } = fe(n), a = $e(n, "open", r, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		});
		return mi({
			contentId: "",
			triggerId: "",
			modal: i,
			open: a,
			onOpenChange: (e) => {
				a.value = e;
			},
			onOpenToggle: () => {
				a.value = !a.value;
			},
			triggerElement: F(),
			hasCustomAnchor: F(!1)
		}), (e, t) => (o(), M(I(dn), null, {
			default: u(() => [g(e.$slots, "default", {
				open: I(a),
				close: () => a.value = !1
			})]),
			_: 3
		}));
	}
}), gi = /* @__PURE__ */ r({
	__name: "PopoverContentImpl",
	props: {
		trapFocus: {
			type: Boolean,
			required: !1
		},
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, i = bt(ze(n, "trapFocus", "disableOutsidePointerEvents")), { forwardRef: a } = z(), s = pi();
		return vt(), (t, n) => (o(), M(I(sn), {
			"as-child": "",
			loop: "",
			trapped: e.trapFocus,
			onMountAutoFocus: n[5] ||= (e) => r("openAutoFocus", e),
			onUnmountAutoFocus: n[6] ||= (e) => r("closeAutoFocus", e)
		}, {
			default: u(() => [_(I(Kt), {
				"as-child": "",
				"disable-outside-pointer-events": e.disableOutsidePointerEvents,
				onPointerDownOutside: n[0] ||= (e) => r("pointerDownOutside", e),
				onInteractOutside: n[1] ||= (e) => r("interactOutside", e),
				onEscapeKeyDown: n[2] ||= (e) => r("escapeKeyDown", e),
				onFocusOutside: n[3] ||= (e) => r("focusOutside", e),
				onDismiss: n[4] ||= (e) => I(s).onOpenChange(!1)
			}, {
				default: u(() => [_(I(fi), N(I(i), {
					id: I(s).contentId,
					ref: I(a),
					"data-state": I(s).open.value ? "open" : "closed",
					"aria-labelledby": I(s).triggerId,
					style: {
						"--reka-popover-content-transform-origin": "var(--reka-popper-transform-origin)",
						"--reka-popover-content-available-width": "var(--reka-popper-available-width)",
						"--reka-popover-content-available-height": "var(--reka-popper-available-height)",
						"--reka-popover-trigger-width": "var(--reka-popper-anchor-width)",
						"--reka-popover-trigger-height": "var(--reka-popper-anchor-height)"
					},
					role: "dialog"
				}), {
					default: u(() => [g(t.$slots, "default")]),
					_: 3
				}, 16, [
					"id",
					"data-state",
					"aria-labelledby"
				])]),
				_: 3
			}, 8, ["disable-outside-pointer-events"])]),
			_: 3
		}, 8, ["trapped"]));
	}
}), _i = /* @__PURE__ */ r({
	__name: "PopoverContentModal",
	props: {
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, i = pi(), a = F(!1);
		ft(!0);
		let s = xt(n, r), { forwardRef: c, currentElement: l } = z();
		return jt(l), (e, t) => (o(), M(gi, N(I(s), {
			ref: I(c),
			"trap-focus": I(i).open.value,
			"disable-outside-pointer-events": "",
			onCloseAutoFocus: t[0] ||= oe((e) => {
				r("closeAutoFocus", e), a.value || I(i).triggerElement.value?.focus();
			}, ["prevent"]),
			onPointerDownOutside: t[1] ||= (e) => {
				r("pointerDownOutside", e);
				let t = e.detail.originalEvent, n = t.button === 0 && t.ctrlKey === !0, i = t.button === 2 || n;
				a.value = i;
			},
			onFocusOutside: t[2] ||= oe(() => {}, ["prevent"])
		}), {
			default: u(() => [g(e.$slots, "default")]),
			_: 3
		}, 16, ["trap-focus"]));
	}
}), vi = /* @__PURE__ */ r({
	__name: "PopoverContentNonModal",
	props: {
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, i = pi(), a = F(!1), s = F(!1), c = xt(n, r);
		return (e, t) => (o(), M(gi, N(I(c), {
			"trap-focus": !1,
			"disable-outside-pointer-events": !1,
			onCloseAutoFocus: t[0] ||= (e) => {
				r("closeAutoFocus", e), e.defaultPrevented || (a.value || I(i).triggerElement.value?.focus(), e.preventDefault()), a.value = !1, s.value = !1;
			},
			onInteractOutside: t[1] ||= async (e) => {
				r("interactOutside", e), e.defaultPrevented || (a.value = !0, e.detail.originalEvent.type === "pointerdown" && (s.value = !0));
				let t = e.target;
				I(i).triggerElement.value?.contains(t) && e.preventDefault(), e.detail.originalEvent.type === "focusin" && s.value && e.preventDefault();
			}
		}), {
			default: u(() => [g(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), yi = /* @__PURE__ */ r({
	__name: "PopoverContent",
	props: {
		forceMount: {
			type: Boolean,
			required: !1
		},
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, i = pi(), a = xt(n, r), { forwardRef: s } = z();
		return i.contentId ||= Mt(void 0, "reka-popover-content"), (t, n) => (o(), M(I(Lt), { present: e.forceMount || I(i).open.value }, {
			default: u(() => [I(i).modal.value ? (o(), M(_i, N({ key: 0 }, I(a), { ref: I(s) }), {
				default: u(() => [g(t.$slots, "default")]),
				_: 3
			}, 16)) : (o(), M(vi, N({ key: 1 }, I(a), { ref: I(s) }), {
				default: u(() => [g(t.$slots, "default")]),
				_: 3
			}, 16))]),
			_: 3
		}, 8, ["present"]));
	}
}), bi = /* @__PURE__ */ r({
	__name: "PopoverPortal",
	props: {
		to: {
			type: null,
			required: !1
		},
		disabled: {
			type: Boolean,
			required: !1
		},
		defer: {
			type: Boolean,
			required: !1
		},
		forceMount: {
			type: Boolean,
			required: !1
		}
	},
	setup(e) {
		let t = e;
		return (e, n) => (o(), M(I(cn), de(v(t)), {
			default: u(() => [g(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), xi = /* @__PURE__ */ r({
	__name: "PopoverTrigger",
	props: {
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1,
			default: "button"
		}
	},
	setup(e) {
		let t = e, r = pi(), { forwardRef: i, currentElement: a } = z();
		return r.triggerId ||= Mt(void 0, "reka-popover-trigger"), r.contentId ||= Mt(void 0, "reka-popover-content"), d(() => {
			r.triggerElement.value = a.value;
		}), (a, s) => (o(), M(n(I(r).hasCustomAnchor.value ? I(B) : I(fn)), { "as-child": "" }, {
			default: u(() => [_(I(B), {
				id: I(r).triggerId,
				ref: I(i),
				type: e.as === "button" ? "button" : void 0,
				"aria-haspopup": "dialog",
				"aria-expanded": I(r).open.value,
				"aria-controls": I(r).open.value ? I(r).contentId : void 0,
				"data-state": I(r).open.value ? "open" : "closed",
				as: e.as,
				"as-child": t.asChild,
				onClick: I(r).onOpenToggle
			}, {
				default: u(() => [g(a.$slots, "default")]),
				_: 3
			}, 8, [
				"id",
				"type",
				"aria-expanded",
				"aria-controls",
				"data-state",
				"as",
				"as-child",
				"onClick"
			])]),
			_: 3
		}));
	}
}), Si = ["aria-label"], Ci = { class: "choice-sheet__card" }, wi = { class: "choice-sheet__head" }, Ti = ["aria-label"], Ei = /*#__PURE__*/ pe(/* @__PURE__ */ r({
	__name: "ChoiceSurface",
	props: {
		open: { type: Boolean },
		label: {},
		sheet: { type: Boolean },
		keepInput: { type: Boolean },
		closeLabel: {}
	},
	emits: [
		"update:open",
		"openAutoFocus",
		"closeAutoFocus",
		"escapeKeyDown"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, i = `choice-${b()}`, a = F(), s = window.visualViewport, c = n.sheet && typeof HTMLDialogElement < "u" && typeof HTMLDialogElement.prototype.showModal == "function" ? window.matchMedia?.("(max-width: 760px), (pointer: coarse)") : void 0, l = F(!!c?.matches);
		function d() {
			n.open || (l.value = !!c?.matches);
		}
		c?.addEventListener?.("change", d), ae(() => c?.removeEventListener?.("change", d));
		let { present: f } = ve(a, () => l.value && n.open);
		y(() => n.open, d, { flush: "post" });
		function p() {
			s && a.value && (a.value.style.setProperty("--choice-top", `${s.offsetTop}px`), a.value.style.setProperty("--choice-height", `${s.height}px`));
		}
		x((e) => {
			l.value && n.open && s && (p(), window.addEventListener("resize", p), s.addEventListener("resize", p), s.addEventListener("scroll", p), e(() => {
				window.removeEventListener("resize", p), s.removeEventListener("resize", p), s.removeEventListener("scroll", p);
			}));
		});
		function m(e) {
			if (n.open || e.defaultPrevented) return;
			let t = e.currentTarget;
			r("update:open", !0), p(), f(t), n.keepInput && r("openAutoFocus", new Event("openAutoFocus", { cancelable: !0 }));
		}
		function h() {
			r("update:open", !1);
		}
		function v(e) {
			e.isComposing ? e.preventDefault() : r("escapeKeyDown", e);
		}
		return (t, n) => l.value ? (o(), ge(k, { key: 0 }, [_(I(B), {
			"as-child": "",
			"aria-haspopup": "dialog",
			"aria-controls": i,
			"aria-expanded": e.open,
			"data-state": e.open ? "open" : "closed",
			onClick: m
		}, {
			default: u(() => [g(t.$slots, "trigger")]),
			_: 3
		}, 8, ["aria-expanded", "data-state"]), (o(), M(ee, { to: "body" }, [ne("dialog", {
			id: i,
			ref_key: "dialog",
			ref: a,
			class: "choice-sheet",
			"aria-label": e.label,
			onCancel: oe(h, ["prevent"]),
			onClick: oe(h, ["self"]),
			onKeydown: D(v, ["esc"])
		}, [ne("section", Ci, [ne("div", wi, [ne("strong", null, re(e.label), 1), ne("button", {
			type: "button",
			"aria-label": `${e.closeLabel || "完成"}${e.label}`,
			onClick: h
		}, re(e.closeLabel || "完成"), 9, Ti)]), e.open || e.keepInput ? g(t.$slots, "default", { mobile: !0 }, void 0, void 0, 0) : T("", !0)])], 40, Si)]))], 64)) : (o(), M(I(hi), {
			key: 1,
			open: e.open,
			modal: !1,
			"onUpdate:open": n[2] ||= (e) => r("update:open", e)
		}, {
			default: u(() => [_(I(xi), { "as-child": "" }, {
				default: u(() => [g(t.$slots, "trigger")]),
				_: 3
			}), _(I(bi), null, {
				default: u(() => [_(I(yi), {
					"as-child": "",
					side: "bottom",
					align: "start",
					"side-offset": 6,
					"collision-padding": 10,
					"hide-when-detached": "",
					onOpenAutoFocus: n[0] ||= (e) => r("openAutoFocus", e),
					onCloseAutoFocus: n[1] ||= (e) => r("closeAutoFocus", e),
					onEscapeKeyDown: v
				}, {
					default: u(() => [g(t.$slots, "default", { mobile: !1 })]),
					_: 3
				})]),
				_: 3
			})]),
			_: 3
		}, 8, ["open"]));
	}
}), [["__scopeId", "data-v-794757bb"]]);
export { Se as C, L as D, xe as E, ye as O, $e as S, Ue as T, bt as _, hi as a, ft as b, dn as c, Kt as d, B as f, xt as g, jt as h, yi as i, cn as l, Mt as m, xi as n, fi as o, Lt as p, bi as r, fn as s, Ei as t, sn as u, z as v, Be as w, Je as x, gt as y };
