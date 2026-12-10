import { $ as e, A as t, B as n, C as r, D as i, E as a, F as o, G as s, H as c, I as l, J as u, M as d, N as f, O as p, P as m, Q as h, R as g, S as _, T as v, U as y, V as b, W as x, X as S, Y as C, Z as w, _ as T, at as E, ct as ee, d as D, et as O, f as te, ft as ne, g as k, ht as re, it as ie, j as ae, k as A, l as oe, lt as j, m as M, ot as se, p as ce, pt as le, q as ue, rt as N, st as P, tt as F, u as de, ut as fe, v as pe, w as I } from "./_plugin-vue_export-helper-DEroNXrJ.js";
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/createContext.js
function me(e, t) {
	let n = typeof e == "string" && !t ? `${e}Context` : t, r = Symbol(n);
	return [(t) => {
		let n = i(r, t);
		if (n || n === null) return n;
		throw Error(`Injection \`${r.toString()}\` not found. Component must be used within ${Array.isArray(e) ? `one of the following components: ${e.join(", ")}` : `\`${e}\``}`);
	}, (e) => (l(r, e), e)];
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/getActiveElement.js
function L() {
	let e = document.activeElement;
	if (e == null) return null;
	for (; e != null && e.shadowRoot != null && e.shadowRoot.activeElement != null;) e = e.shadowRoot.activeElement;
	return e;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/handleAndDispatchCustomEvent.js
function he(e, t, n) {
	let r = n.originalEvent.target, i = new CustomEvent(e, {
		bubbles: !1,
		cancelable: !0,
		detail: n
	});
	t && r.addEventListener(e, t, { once: !0 }), r.dispatchEvent(i);
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@vueuse/shared/dist/index.js
function ge(e, t) {
	return S() ? (h(e, t), !0) : !1;
}
function _e() {
	let e = /* @__PURE__ */ new Set(), t = (t) => {
		e.delete(t);
	};
	return {
		on: (n) => {
			e.add(n);
			let r = () => t(n);
			return ge(r), { off: r };
		},
		off: t,
		trigger: (...t) => Promise.all(Array.from(e).map((e) => e(...t))),
		clear: () => {
			e.clear();
		}
	};
}
function ve(e) {
	let t = !1, n, r = C(!0);
	return ((...i) => (t ||= (n = r.run(() => e(...i)), !0), n));
}
var R = typeof window < "u" && typeof document < "u";
typeof WorkerGlobalScope < "u" && globalThis instanceof WorkerGlobalScope;
var ye = (e) => e !== void 0, be = Object.prototype.toString, xe = (e) => be.call(e) === "[object Object]", Se = () => {}, Ce = /* #__PURE__ */ we();
function we() {
	var e, t;
	return R && !!((e = window) != null && (e = e.navigator) != null && e.userAgent) && (/iP(?:ad|hone|od)/.test(window.navigator.userAgent) || ((t = window) == null || (t = t.navigator) == null ? void 0 : t.maxTouchPoints) > 2 && /iPad|Macintosh/.test(window?.navigator.userAgent));
}
function Te(...e) {
	if (e.length !== 1) return E(...e);
	let t = e[0];
	return typeof t == "function" ? O(u(() => ({
		get: t,
		set: Se
	}))) : F(t);
}
function Ee(e, t) {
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
var De = (e) => e();
function Oe(e = De, t = {}) {
	let { initialState: n = "active" } = t, r = Te(n === "active");
	function i() {
		r.value = !1;
	}
	function a() {
		r.value = !0;
	}
	return {
		isActive: N(r),
		pause: i,
		resume: a,
		eventFilter: (...t) => {
			r.value && e(...t);
		}
	};
}
function ke(e) {
	return Array.isArray(e) ? e : [e];
}
function Ae(e) {
	return e || I();
}
function je(e) {
	if (!R) return e;
	let t = 0, n, r, i = () => {
		--t, r && t <= 0 && (r.stop(), n = void 0, r = void 0);
	};
	return ((...a) => (t += 1, r || (r = C(!0), n = r.run(() => e(...a))), ge(i), n));
}
function Me(t) {
	return w(t) ? e(new Proxy({}, {
		get(e, n, r) {
			return j(Reflect.get(t.value, n, r));
		},
		set(e, n, r) {
			return w(t.value[n]) && !w(r) ? t.value[n].value = r : t.value[n] = r, !0;
		},
		deleteProperty(e, n) {
			return Reflect.deleteProperty(t.value, n);
		},
		has(e, n) {
			return Reflect.has(t.value, n);
		},
		ownKeys() {
			return Object.keys(t.value);
		},
		getOwnPropertyDescriptor() {
			return {
				enumerable: !0,
				configurable: !0
			};
		}
	})) : e(t);
}
function Ne(e) {
	return Me(M(e));
}
function Pe(e, ...t) {
	let n = t.flat(), r = n[0];
	return Ne(() => Object.fromEntries(typeof r == "function" ? Object.entries(se(e)).filter(([e, t]) => !r(P(t), e)) : Object.entries(se(e)).filter((e) => !n.includes(e[0]))));
}
function Fe(e, t = 1e4) {
	return u((n, r) => {
		let i = P(e), a, o = () => setTimeout(() => {
			i = P(e), r();
		}, P(t));
		return ge(() => {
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
function Ie(e, t, n = {}) {
	let { eventFilter: r = De, ...i } = n;
	return c(e, Ee(r, t), i);
}
function Le(e, t, n = {}) {
	let { eventFilter: r, initialState: i = "active", ...a } = n, { eventFilter: o, pause: s, resume: c, isActive: l } = Oe(r, { initialState: i });
	return {
		stop: Ie(e, t, {
			...a,
			eventFilter: o
		}),
		pause: s,
		resume: c,
		isActive: l
	};
}
function Re(e, t, ...[n]) {
	let { flush: r = "sync", deep: i = !1, immediate: a = !0, direction: o = "both", transform: s = {} } = n || {}, c = [], l = "ltr" in s && s.ltr || ((e) => e), u = "rtl" in s && s.rtl || ((e) => e);
	return (o === "both" || o === "ltr") && c.push(Le(e, (e) => {
		c.forEach((e) => e.pause()), t.value = l(e), c.forEach((e) => e.resume());
	}, {
		flush: r,
		deep: i,
		immediate: a
	})), (o === "both" || o === "rtl") && c.push(Le(t, (t) => {
		c.forEach((e) => e.pause()), e.value = u(t), c.forEach((e) => e.resume());
	}, {
		flush: r,
		deep: i,
		immediate: a
	})), () => {
		c.forEach((e) => e.stop());
	};
}
function ze(e, t) {
	Ae(t) && ae(e, t);
}
function Be(e, t, n) {
	return c(e, t, {
		...n,
		immediate: !0
	});
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@vueuse/core/dist/index.js
var Ve = R ? window : void 0;
R && window.document, R && window.navigator, R && window.location;
function He(e) {
	let t = P(e);
	return t?.$el ?? t;
}
function Ue(...e) {
	let t = (e, t, n, r) => (e.addEventListener(t, n, r), () => e.removeEventListener(t, n, r)), n = M(() => {
		let t = ke(P(e[0])).filter((e) => e != null);
		return t.every((e) => typeof e != "string") ? t : void 0;
	});
	return Be(() => [
		n.value?.map((e) => He(e)) ?? [Ve].filter((e) => e != null),
		ke(P(n.value ? e[1] : e[0])),
		ke(j(n.value ? e[2] : e[1])),
		P(n.value ? e[3] : e[2])
	], ([e, n, r, i], a, o) => {
		if (!e?.length || !n?.length || !r?.length) return;
		let s = xe(i) ? { ...i } : i, c = e.flatMap((e) => n.flatMap((n) => r.map((r) => t(e, n, r, s))));
		o(() => {
			c.forEach((e) => e());
		});
	}, { flush: "post" });
}
function We() {
	let e = ie(!1), t = I();
	return t && d(() => {
		e.value = !0;
	}, t), e;
}
function Ge(e) {
	return typeof e == "function" ? e : typeof e == "string" ? (t) => t.key === e : Array.isArray(e) ? (t) => e.includes(t.key) : () => !0;
}
function Ke(...e) {
	let t, n, r = {};
	e.length === 3 ? (t = e[0], n = e[1], r = e[2]) : e.length === 2 ? typeof e[1] == "object" ? (t = !0, n = e[0], r = e[1]) : (t = e[0], n = e[1]) : (t = !0, n = e[0]);
	let { target: i = Ve, eventName: a = "keydown", passive: o = !1, dedupe: s = !1 } = r, c = Ge(t);
	return Ue(i, a, (e) => {
		e.repeat && P(s) || c(e) && n(e);
	}, o);
}
function qe(e) {
	return JSON.parse(JSON.stringify(e));
}
function Je(e, n, r, i = {}) {
	var a, o;
	let { clone: s = !1, passive: l = !1, eventName: u, deep: d = !1, defaultValue: f, shouldEmit: p } = i, m = I(), h = r || m?.emit || (m == null || (a = m.$emit) == null ? void 0 : a.bind(m)) || (m == null || (o = m.proxy) == null || (o = o.$emit) == null ? void 0 : o.bind(m?.proxy)), g = u;
	n ||= "modelValue", g ||= `update:${n.toString()}`;
	let _ = (e) => s ? typeof s == "function" ? s(e) : qe(e) : e, v = () => ye(e[n]) ? _(e[n]) : f, y = (e) => {
		p ? p(e) && h(g, e) : h(g, e);
	};
	if (l) {
		let r = F(v()), i = !1;
		return c(() => e[n], (e) => {
			i || (i = !0, r.value = _(e), t(() => i = !1));
		}), c(r, (t) => {
			!i && (t !== e[n] || d) && y(t);
		}, { deep: d }), r;
	}
	return M({
		get() {
			return v();
		},
		set(e) {
			y(e);
		}
	});
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/renderSlotFragments.js
function Ye(e) {
	return e ? e.flatMap((e) => e.type === D ? Ye(e.children) : [e]) : [];
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/ConfigProvider/ConfigProvider.js
var [Xe, Ze] = /*#__PURE__*/ me("ConfigProvider"), Qe = /* @__PURE__ */ new WeakMap();
function $e(e, t) {
	let n = Qe.get(e);
	n || (n = {
		owners: /* @__PURE__ */ new Set(),
		original: e.body.style.pointerEvents
	}, Qe.set(e, n)), n.owners.add(t), e.body.style.pointerEvents = "none";
}
function et(e, t) {
	let n = Qe.get(e);
	n?.owners.delete(t) && n.owners.size === 0 && (Qe.delete(e), e.body.style.pointerEvents = n.original);
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/defu/dist/defu.mjs
function tt(e) {
	if (typeof e != "object" || !e) return !1;
	let t = Object.getPrototypeOf(e);
	return t !== null && t !== Object.prototype && Object.getPrototypeOf(t) !== null || Symbol.iterator in e ? !1 : Symbol.toStringTag in e ? Object.prototype.toString.call(e) === "[object Module]" : !0;
}
function nt(e, t, n = ".", r) {
	if (!tt(t)) return nt(e, {}, n, r);
	let i = { ...t };
	for (let t of Object.keys(e)) {
		if (t === "__proto__" || t === "constructor") continue;
		let a = e[t];
		a != null && (r && r(i, t, a, n) || (i[t] = Array.isArray(a) && Array.isArray(i[t]) ? [...a, ...i[t]] : tt(a) && tt(i[t]) ? nt(a, i[t], (n ? `${n}.` : "") + t.toString(), r) : a));
	}
	return i;
}
function rt(e) {
	return (...t) => t.reduce((t, n) => nt(t, n, "", e), {});
}
var it = rt(), at = Symbol("useBodyScrollLock"), ot = je(() => {
	let e = F(/* @__PURE__ */ new Map()), n = F(), r = M(() => {
		for (let t of e.value.values()) if (t) return !0;
		return !1;
	}), i = Xe({ scrollBody: F(!0) }), a = null, o = () => {
		document.body.style.paddingRight = "", document.body.style.marginRight = "", et(document, at), document.documentElement.style.removeProperty("--scrollbar-width"), document.body.style.overflow = n.value ?? "", Ce && a?.(), n.value = void 0;
	};
	return c(r, (e, s) => {
		if (!R) return;
		if (!e) {
			s && o();
			return;
		}
		n.value === void 0 && (n.value = document.body.style.overflow);
		let c = window.innerWidth - document.documentElement.clientWidth, l = {
			padding: c,
			margin: 0
		}, u = i.scrollBody?.value ? typeof i.scrollBody.value == "object" ? it({
			padding: i.scrollBody.value.padding === !0 ? c : i.scrollBody.value.padding,
			margin: i.scrollBody.value.margin === !0 ? c : i.scrollBody.value.margin
		}, l) : l : {
			padding: 0,
			margin: 0
		};
		c > 0 && (document.body.style.paddingRight = typeof u.padding == "number" ? `${u.padding}px` : String(u.padding), document.body.style.marginRight = typeof u.margin == "number" ? `${u.margin}px` : String(u.margin), document.documentElement.style.setProperty("--scrollbar-width", `${c}px`), document.body.style.overflow = "hidden"), Ce && (a = Ue(document, "touchmove", (e) => lt(e), { passive: !1 })), t(() => {
			r.value && ($e(document, at), document.body.style.overflow = "hidden");
		});
	}, {
		immediate: !0,
		flush: "sync"
	}), e;
});
function st(e) {
	let t = Math.random().toString(36).substring(2, 7), n = ot();
	n.value.set(t, e ?? !1);
	let r = M({
		get: () => n.value.get(t) ?? !1,
		set: (e) => n.value.set(t, e)
	});
	return ze(() => {
		n.value.delete(t);
	}), r;
}
function ct(e) {
	let t = window.getComputedStyle(e);
	if (t.overflowX === "scroll" || t.overflowY === "scroll" || t.overflowX === "auto" && e.clientWidth < e.scrollWidth || t.overflowY === "auto" && e.clientHeight < e.scrollHeight) return !0;
	{
		let t = e.parentNode;
		return !(t instanceof Element) || t.tagName === "BODY" ? !1 : ct(t);
	}
}
function lt(e) {
	let t = e || window.event, n = t.target;
	return n instanceof Element && ct(n) ? !1 : t.touches.length > 1 || (t.preventDefault && t.cancelable && t.preventDefault(), !1);
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useDirection.js
function ut(e) {
	let t = Xe({ dir: F("ltr") });
	return M(() => e?.value || t.dir?.value || "ltr");
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useEmitAsProps.js
function dt(e) {
	let t = I(), n = t?.type.emits, r = {};
	return n?.length || console.warn(`No emitted event found. Please check component: ${t?.type.__name}`), n?.forEach((t) => {
		r[re(fe(t))] = (...n) => e(t, ...n);
	}), r;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useFocusGuards.js
var ft = 0;
function pt() {
	y((e) => {
		if (!R) return;
		let t = document.querySelectorAll("[data-reka-focus-guard]");
		document.body.insertAdjacentElement("afterbegin", t[0] ?? mt()), document.body.insertAdjacentElement("beforeend", t[1] ?? mt()), ft++, e(() => {
			ft === 1 && document.querySelectorAll("[data-reka-focus-guard]").forEach((e) => e.remove()), ft--;
		});
	});
}
function mt() {
	let e = document.createElement("span");
	return e.setAttribute("data-reka-focus-guard", ""), e.tabIndex = 0, e.style.outline = "none", e.style.opacity = "0", e.style.position = "fixed", e.style.pointerEvents = "none", e;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useForwardExpose.js
function z() {
	let e = I(), t = F(), n = M(() => r());
	m(() => {
		n.value !== r() && ee(t);
	});
	function r() {
		return t.value && "$el" in t.value && ["#text", "#comment"].includes(t.value.$el.nodeName) ? t.value.$el.nextElementSibling : He(t);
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
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useForwardProps.js
function ht(e) {
	let t = I(), n = Object.keys(t?.type.props ?? {}).reduce((e, n) => {
		let r = (t?.type.props[n]).default;
		return r !== void 0 && (e[n] = r), e;
	}, {}), r = E(e);
	return M(() => {
		let e = {}, i = t?.vnode.props ?? {};
		return Object.keys(i).forEach((t) => {
			e[fe(t)] = i[t];
		}), Object.keys({
			...n,
			...e
		}).reduce((e, t) => (r.value[t] !== void 0 && (e[t] = r.value[t]), e), {});
	});
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useForwardPropsEmits.js
function gt(e, t) {
	let n = ht(e), r = t ? dt(t) : {};
	return M(() => ({
		...n.value,
		...r
	}));
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/aria-hidden/dist/es2015/index.js
var _t = function(e) {
	return typeof document > "u" ? null : (Array.isArray(e) ? e[0] : e).ownerDocument.body;
}, vt = /* @__PURE__ */ new WeakMap(), yt = /* @__PURE__ */ new WeakMap(), bt = {}, xt = 0, St = function(e) {
	return e && (e.host || St(e.parentNode));
}, Ct = function(e, t) {
	return t.map(function(t) {
		if (e.contains(t)) return t;
		var n = St(t);
		return n && e.contains(n) ? n : (console.error("aria-hidden", t, "in not contained inside", e, ". Doing nothing"), null);
	}).filter(function(e) {
		return !!e;
	});
}, wt = function(e, t, n, r) {
	var i = Ct(t, Array.isArray(e) ? e : [e]);
	bt[n] || (bt[n] = /* @__PURE__ */ new WeakMap());
	var a = bt[n], o = [], s = /* @__PURE__ */ new Set(), c = new Set(i), l = function(e) {
		e && !s.has(e) && (s.add(e), l(e.parentNode));
	};
	i.forEach(l);
	var u = function(e) {
		e && !c.has(e) && Array.prototype.forEach.call(e.children, function(e) {
			if (s.has(e)) u(e);
			else try {
				var t = e.getAttribute(r), i = t !== null && t !== "false", c = (vt.get(e) || 0) + 1, l = (a.get(e) || 0) + 1;
				vt.set(e, c), a.set(e, l), o.push(e), c === 1 && i && yt.set(e, !0), l === 1 && e.setAttribute(n, "true"), i || e.setAttribute(r, "true");
			} catch (t) {
				console.error("aria-hidden: cannot operate on ", e, t);
			}
		});
	};
	return u(t), s.clear(), xt++, function() {
		o.forEach(function(e) {
			var t = vt.get(e) - 1, i = a.get(e) - 1;
			vt.set(e, t), a.set(e, i), t || (yt.has(e) || e.removeAttribute(r), yt.delete(e)), i || e.removeAttribute(n);
		}), xt--, xt || (vt = /* @__PURE__ */ new WeakMap(), vt = /* @__PURE__ */ new WeakMap(), yt = /* @__PURE__ */ new WeakMap(), bt = {});
	};
}, Tt = function(e, t, n) {
	n === void 0 && (n = "data-aria-hidden");
	var r = Array.from(Array.isArray(e) ? e : [e]), i = t || _t(e);
	return i ? (r.push.apply(r, Array.from(i.querySelectorAll("[aria-live], script"))), wt(r, i, n, "aria-hidden")) : function() {
		return null;
	};
};
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useHideOthers.js
function Et(e) {
	let t;
	c(() => He(e), (e) => {
		let n = !1;
		try {
			n = !!e?.closest("[popover]:not(:popover-open)");
		} catch {}
		e && !n ? t = Tt(e) : t && t();
	}), f(() => {
		t && t();
	});
}
function Dt(e, t = "reka") {
	if (e) return e;
	let n, r = Xe({ useId: void 0 });
	return n = r.useId ? r.useId() : b?.(), t ? `${t}-${n}` : n;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useSize.js
function Ot(e) {
	let t = F(), n = M(() => t.value?.width ?? 0), r = M(() => t.value?.height ?? 0), i;
	return d(() => {
		let n = He(e);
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
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useStateMachine.js
function kt(e, t) {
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
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Presence/usePresence.js
function At(e, n) {
	let r = F({}), i = F("none"), a = F(e), o = e.value ? "mounted" : "unmounted", s, l = n.value?.ownerDocument.defaultView ?? Ve, { state: u, dispatch: d } = kt(o, {
		mounted: {
			UNMOUNT: "unmounted",
			ANIMATION_OUT: "unmountSuspended"
		},
		unmountSuspended: {
			MOUNT: "mounted",
			ANIMATION_END: "unmounted"
		},
		unmounted: { MOUNT: "mounted" }
	}), p = (e) => {
		if (R) {
			let t = new CustomEvent(e, {
				bubbles: !1,
				cancelable: !1
			});
			n.value?.dispatchEvent(t);
		}
	};
	c(e, async (e, a) => {
		let o = a !== e;
		if (await t(), o) {
			let t = i.value, o = jt(n.value);
			e ? (d("MOUNT"), p("enter"), o === "none" && p("after-enter")) : o === "none" || o === "undefined" || r.value?.display === "none" ? (d("UNMOUNT"), p("leave"), p("after-leave")) : a && t !== o ? (d("ANIMATION_OUT"), p("leave")) : (d("UNMOUNT"), p("after-leave"));
		}
	}, { immediate: !0 });
	let m = (e) => {
		if (e.target !== n.value) return;
		let t = jt(n.value), r = t.includes(CSS.escape(e.animationName)), i = u.value === "mounted" ? "enter" : "leave";
		if (r && (p(`after-${i}`), d("ANIMATION_END"), !a.value)) {
			let e = n.value.style.animationFillMode;
			n.value.style.animationFillMode = "forwards", s = l?.setTimeout(() => {
				n.value?.style.animationFillMode === "forwards" && (n.value.style.animationFillMode = e);
			});
		}
		t === "none" && d("ANIMATION_END");
	}, h = (e) => {
		e.target === n.value && (i.value = jt(n.value));
	}, g = c(n, (e, t) => {
		e ? (r.value = getComputedStyle(e), e.addEventListener("animationstart", h), e.addEventListener("animationcancel", m), e.addEventListener("animationend", m)) : (d("ANIMATION_END"), s !== void 0 && l?.clearTimeout(s), t?.removeEventListener("animationstart", h), t?.removeEventListener("animationcancel", m), t?.removeEventListener("animationend", m));
	}, { immediate: !0 }), _ = c(u, () => {
		let e = jt(n.value);
		i.value = u.value === "mounted" ? e : "none";
	});
	return f(() => {
		g(), _(), n.value && (n.value.removeEventListener("animationstart", h), n.value.removeEventListener("animationcancel", m), n.value.removeEventListener("animationend", m)), s !== void 0 && l?.clearTimeout(s);
	}), { isPresent: M(() => ["mounted", "unmountSuspended"].includes(u.value)) };
}
function jt(e) {
	return e && getComputedStyle(e).animationName || "none";
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Presence/Presence.js
var Mt = /*#__PURE__*/ r({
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
		let { present: r, forceMount: i } = se(e), o = F(), { isPresent: s } = At(r, o);
		n({ present: s });
		let c = t.default({ present: s.value });
		c = Ye(c || []);
		let l = I();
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
			let t = He(e);
			return t?.hasAttribute === void 0 || (t?.hasAttribute("data-reka-popper-content-wrapper") ? o.value = t.firstElementChild : o.value = t), t;
		} }) : null;
	}
}), Nt = /*#__PURE__*/ r({
	name: "PrimitiveSlot",
	inheritAttrs: !1,
	setup(e, { attrs: t, slots: n }) {
		return () => {
			if (!n.default) return null;
			let e = Ye(n.default()), r = e.findIndex((e) => e.type !== de);
			if (r === -1) return e;
			let i = e[r];
			delete i.props?.ref;
			let a = i.props ? A(t, i.props) : t, o = ce({
				...i,
				props: {}
			}, a);
			return e.length === 1 ? o : (e[r] = o, e);
		};
	}
}), Pt = [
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
		return typeof r == "string" && Pt.includes(r) ? () => a(r, t) : r === "template" ? () => a(Nt, t, { default: n.default }) : () => a(e.as, t, { default: n.default });
	}
}), Ft = "dismissableLayer.pointerDownOutside", It = "dismissableLayer.focusOutside";
function Lt(e) {
	if (typeof e != "object" || !e) return !1;
	let t = e.ownerDocument?.defaultView;
	return typeof Element < "u" && e instanceof Element || !!t && e instanceof t.Element;
}
function Rt(e, t) {
	if (!Lt(t)) return !1;
	if (e.contains(t)) return !0;
	let n = t.closest("[data-dismissable-layer]"), r = e.dataset.dismissableLayer === "" ? e : e.querySelector("[data-dismissable-layer]"), i = Array.from(e.ownerDocument.querySelectorAll("[data-dismissable-layer]"));
	return !!(n && (r === n || i.indexOf(r) < i.indexOf(n)));
}
function zt(e, t, n = !0) {
	let r = F(!1), i = F(() => {});
	return y((a) => {
		if (!R || !P(n)) return;
		let o = t?.value?.ownerDocument ?? globalThis.document, s = async (n) => {
			let a = n.target;
			if (t?.value && a) {
				if (Rt(t.value, a)) o.removeEventListener("click", i.value), r.value = !1;
				else {
					if (n.target && !r.value) {
						let t = { originalEvent: n };
						function r() {
							he(Ft, e, t);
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
		P(n) && (r.value = !0);
	} };
}
function Bt(e, n, r = !0) {
	let i = F(!1);
	return y((a) => {
		if (!R || !P(r)) return;
		let o = n?.value?.ownerDocument ?? globalThis.document, s = async (r) => {
			if (!n?.value) return;
			await t(), await t();
			let a = r.target;
			n.value && a && !Rt(n.value, a) && r.target && !i.value && he(It, e, { originalEvent: r });
		};
		o.addEventListener("focusin", s), a(() => o.removeEventListener("focusin", s));
	}), {
		onFocusCapture: () => {
			P(r) && (i.value = !0);
		},
		onBlurCapture: () => {
			P(r) && (i.value = !1);
		}
	};
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/DismissableLayer/context.js
var V = /*#__PURE__*/ e({
	layersRoot: /* @__PURE__ */ new Set(),
	layersWithOutsidePointerEventsDisabled: /* @__PURE__ */ new Set(),
	branches: /* @__PURE__ */ new Set()
}), Vt = /* @__PURE__ */ r({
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
		let r = e, i = n, { forwardRef: a, currentElement: l } = z(), u = M(() => l.value?.ownerDocument ?? globalThis.document), d = M(() => V.layersRoot), f = M(() => l.value ? Array.from(d.value).indexOf(l.value) : -1), p = M(() => V.layersWithOutsidePointerEventsDisabled.size > 0), m = M(() => {
			let e = Array.from(d.value), [t] = [...V.layersWithOutsidePointerEventsDisabled].slice(-1), n = e.indexOf(t);
			return f.value >= n;
		}), h = zt(async (e) => {
			let n = [...V.branches].some((t) => t?.contains(e.target));
			r.present && m.value && !n && (i("pointerDownOutside", e), i("interactOutside", e), await t(), e.defaultPrevented || i("dismiss"));
		}, l, () => r.present), _ = Bt((e) => {
			let t = [...V.branches].some((t) => t?.contains(e.target));
			r.present && !t && (i("focusOutside", e), i("interactOutside", e), e.defaultPrevented || i("dismiss"));
		}, l);
		return Ke("Escape", (e) => {
			r.present && f.value === d.value.size - 1 && (i("escapeKeyDown", e), e.defaultPrevented || i("dismiss"));
		}, { target: () => u.value?.defaultView ?? globalThis.window }), c([
			l,
			() => r.disableOutsidePointerEvents,
			() => r.present
		], ([e, t, n], r, i) => {
			if (e && n && t) {
				let t = e.ownerDocument;
				$e(t, e), V.layersWithOutsidePointerEventsDisabled.add(e), i(() => {
					V.layersWithOutsidePointerEventsDisabled.delete(e), et(t, e);
				});
			}
		}, { immediate: !0 }), c([l, () => r.present], ([e, t], n, r) => {
			e && t && (d.value.add(e), r(() => {
				d.value.delete(e);
			}));
		}, { immediate: !0 }), y((e) => {
			e(() => {
				l.value && (d.value.delete(l.value), V.layersWithOutsidePointerEventsDisabled.delete(l.value));
			});
		}), (t, n) => (o(), k(j(B), {
			ref: j(a),
			"as-child": e.asChild,
			as: e.as,
			"data-dismissable-layer": "",
			style: le({ pointerEvents: p.value ? m.value ? "auto" : "none" : void 0 }),
			onFocusCapture: j(_).onFocusCapture,
			onBlurCapture: j(_).onBlurCapture,
			onPointerdownCapture: j(h).onPointerDownCapture
		}, {
			default: s(() => [g(t.$slots, "default")]),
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
}), Ht = ve(() => F([]));
function Ut() {
	let e = Ht();
	return {
		add(t) {
			let n = e.value[0];
			t !== n && n?.pause(), e.value = Wt(e.value, t), e.value.unshift(t);
		},
		remove(t) {
			e.value = Wt(e.value, t), e.value[0]?.resume();
		}
	};
}
function Wt(e, t) {
	let n = [...e], r = n.indexOf(t);
	return r !== -1 && n.splice(r, 1), n;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/FocusScope/utils.js
var Gt = "focusScope.autoFocusOnMount", Kt = "focusScope.autoFocusOnUnmount", qt = {
	bubbles: !1,
	cancelable: !0
};
function Jt(e, t) {
	let n = t;
	for (; n;) {
		if (e.contains(n)) return !0;
		n = n.getRootNode().host ?? null;
	}
	return !1;
}
function Yt(e, { select: t = !1 } = {}) {
	let n = L();
	for (let r of e) if (H(r, { select: t }), L() !== n) return !0;
}
function Xt(e) {
	let t = Zt(e);
	return [Qt(t, e), Qt(t.reverse(), e)];
}
function Zt(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => {
		let t = e.tagName === "INPUT" && e.type === "hidden";
		return e.disabled || e.hidden || t ? NodeFilter.FILTER_SKIP : e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
	} });
	for (; n.nextNode();) t.push(n.currentNode);
	return t.sort((e, t) => e.tabIndex === t.tabIndex ? 0 : e.tabIndex === 0 ? 1 : t.tabIndex === 0 ? -1 : e.tabIndex - t.tabIndex);
}
function Qt(e, t) {
	for (let n of e) if (!$t(n, { upTo: t })) return n;
}
function $t(e, { upTo: t }) {
	if (getComputedStyle(e).visibility === "hidden") return !0;
	for (; e;) {
		if (t !== void 0 && e === t) return !1;
		if (getComputedStyle(e).display === "none") return !0;
		e = e.parentElement;
	}
	return !1;
}
function en(e) {
	return e instanceof HTMLInputElement && "select" in e;
}
function H(e, { select: t = !1 } = {}) {
	if (e && e.focus) {
		let n = L();
		e.focus({ preventScroll: !0 }), e !== n && en(e) && t && e.select();
	}
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/FocusScope/FocusScope.js
var tn = /* @__PURE__ */ r({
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
	setup(n, { emit: r }) {
		let i = n, a = r, { currentRef: l, currentElement: u } = z(), d = F(null), f = Ut(), p = /*#__PURE__*/ e({
			paused: !1,
			pause() {
				this.paused = !0;
			},
			resume() {
				this.paused = !1;
			}
		});
		y((e) => {
			if (!R) return;
			let t = u.value;
			if (!i.trapped) return;
			let n = t?.ownerDocument ?? document, r = t ? t.getRootNode() : n;
			function a(e) {
				if (p.paused || !t) return;
				let n = e.target;
				t.contains(n) ? d.value = n : H(d.value, { select: !0 });
			}
			function o(e) {
				if (p.paused || !t) return;
				let n = e.relatedTarget;
				n !== null && (t.contains(n) || H(d.value, { select: !0 }));
			}
			function s(e) {
				let n = d.value;
				if (n === null || !e.some((e) => e.removedNodes.length > 0)) return;
				let r = L();
				r && t.contains(r) || t.contains(n) || H(t);
			}
			function c(e) {
				if (p.paused || !t) return;
				let n = e.composedPath()[0];
				Jt(t, n) || H(d.value, { select: !0 });
			}
			r.addEventListener("focusin", a), r.addEventListener("focusout", o), r !== n && n.addEventListener("focusin", c);
			let l = new MutationObserver(s);
			t && l.observe(t, {
				childList: !0,
				subtree: !0
			}), e(() => {
				r.removeEventListener("focusin", a), r.removeEventListener("focusout", o), r !== n && n.removeEventListener("focusin", c), l.disconnect();
			});
		});
		function m(e, t) {
			let n = new CustomEvent(Gt, qt), r = (e) => a("mountAutoFocus", e);
			e.addEventListener(Gt, r), e.dispatchEvent(n), e.removeEventListener(Gt, r), n.defaultPrevented || (Yt(Zt(e), { select: !0 }), L() === t && H(e));
		}
		y(async (e) => {
			let n = u.value;
			if (await t(), !n) return;
			i.present !== !1 && f.add(p);
			let r = L();
			!n.contains(r) && i.present !== !1 && m(n, r), e(() => {
				let e = new CustomEvent(Kt, qt), t = (e) => {
					a("unmountAutoFocus", e);
				};
				n.addEventListener(Kt, t), n.dispatchEvent(e), n.setAttribute("data-focus-scope-unmounting", ""), setTimeout(() => {
					e.defaultPrevented || H(r ?? document.body, { select: !0 }), n.removeEventListener(Kt, t), f.remove(p), n.removeAttribute("data-focus-scope-unmounting");
				}, 0);
			});
		}), c(() => i.present, async (e, n) => {
			if (!R) return;
			if (e === !1 && n === !0) {
				f.remove(p);
				return;
			}
			if (e !== !0 || n !== !1) return;
			f.add(p), await t();
			let r = u.value;
			if (!r) return;
			let i = L();
			r.contains(i) || m(r, i);
		});
		function h(e) {
			if (!i.loop && !i.trapped || p.paused) return;
			let t = e.key === "Tab" && !e.altKey && !e.ctrlKey && !e.metaKey, n = L();
			if (t && n) {
				let t = e.currentTarget, [r, a] = Xt(t);
				r && a ? !e.shiftKey && n === a ? (e.preventDefault(), i.loop && H(r, { select: !0 })) : e.shiftKey && n === r && (e.preventDefault(), i.loop && H(a, { select: !0 })) : n === t && e.preventDefault();
			}
		}
		return (e, t) => (o(), k(j(B), {
			ref_key: "currentRef",
			ref: l,
			tabindex: "-1",
			"as-child": n.asChild,
			as: n.as,
			onKeydown: h
		}, {
			default: s(() => [g(e.$slots, "default")]),
			_: 3
		}, 8, ["as-child", "as"]));
	}
}), nn = /* @__PURE__ */ r({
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
		let t = e, n = Xe({}), r = M(() => t.to ?? n.teleportTo?.value ?? "body"), i = We();
		return (t, n) => j(i) || e.forceMount ? (o(), k(te, {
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
}), [rn, an] = /*#__PURE__*/ me("PopperRoot"), on = /* @__PURE__ */ r({
	inheritAttrs: !1,
	__name: "PopperRoot",
	setup(e) {
		let t = F();
		return an({
			anchor: t,
			onAnchorChange: (e) => t.value = e
		}), (e, t) => g(e.$slots, "default");
	}
}), sn = /* @__PURE__ */ r({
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
		let t = e, { forwardRef: n, currentElement: r } = z(), i = rn();
		return x(() => {
			i.onAnchorChange(t.reference ?? r.value);
		}), (t, r) => (o(), k(j(B), {
			ref: j(n),
			as: e.as,
			"as-child": e.asChild
		}, {
			default: s(() => [g(t.$slots, "default")]),
			_: 3
		}, 8, ["as", "as-child"]));
	}
});
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Popper/utils.js
function cn(e) {
	return e !== null;
}
function ln(e) {
	return {
		name: "transformOrigin",
		options: e,
		fn(t) {
			let { placement: n, rects: r, middlewareData: i } = t, a = i.arrow?.centerOffset !== 0, o = a ? 0 : e.arrowWidth, s = a ? 0 : e.arrowHeight, [c, l] = un(n), u = {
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
function un(e) {
	let [t, n = "center"] = e.split("-");
	return [t, n];
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@floating-ui/utils/dist/floating-ui.utils.mjs
var dn = [
	"top",
	"right",
	"bottom",
	"left"
], U = Math.min, W = Math.max, fn = Math.round, pn = Math.floor, G = (e) => ({
	x: e,
	y: e
}), mn = {
	left: "right",
	right: "left",
	bottom: "top",
	top: "bottom"
};
function hn(e, t, n) {
	return W(e, U(t, n));
}
function K(e, t) {
	return typeof e == "function" ? e(t) : e;
}
function q(e) {
	return e.split("-")[0];
}
function gn(e) {
	return e.split("-")[1];
}
function _n(e) {
	return e === "x" ? "y" : "x";
}
function vn(e) {
	return e === "y" ? "height" : "width";
}
function J(e) {
	let t = e[0];
	return t === "t" || t === "b" ? "y" : "x";
}
function yn(e) {
	return _n(J(e));
}
function bn(e, t, n) {
	n === void 0 && (n = !1);
	let r = gn(e), i = yn(e), a = vn(i), o = i === "x" ? r === (n ? "end" : "start") ? "right" : "left" : r === "start" ? "bottom" : "top";
	return t.reference[a] > t.floating[a] && (o = kn(o)), [o, kn(o)];
}
function xn(e) {
	let t = kn(e);
	return [
		Sn(e),
		t,
		Sn(t)
	];
}
function Sn(e) {
	return e.includes("start") ? e.replace("start", "end") : e.replace("end", "start");
}
var Cn = ["left", "right"], wn = ["right", "left"], Tn = ["top", "bottom"], En = ["bottom", "top"];
function Dn(e, t, n) {
	switch (e) {
		case "top":
		case "bottom": return n ? t ? wn : Cn : t ? Cn : wn;
		case "left":
		case "right": return t ? Tn : En;
		default: return [];
	}
}
function On(e, t, n, r) {
	let i = gn(e), a = Dn(q(e), n === "start", r);
	return i && (a = a.map((e) => e + "-" + i), t && (a = a.concat(a.map(Sn)))), a;
}
function kn(e) {
	let t = q(e);
	return mn[t] + e.slice(t.length);
}
function An(e) {
	return {
		top: e.top ?? 0,
		right: e.right ?? 0,
		bottom: e.bottom ?? 0,
		left: e.left ?? 0
	};
}
function jn(e) {
	return typeof e == "number" ? {
		top: e,
		right: e,
		bottom: e,
		left: e
	} : An(e);
}
function Mn(e) {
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
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@floating-ui/core/dist/floating-ui.core.mjs
function Nn(e, t, n) {
	let { reference: r, floating: i } = e, a = J(t), o = yn(t), s = vn(o), c = q(t), l = a === "y", u = r.x + r.width / 2 - i.width / 2, d = r.y + r.height / 2 - i.height / 2, f = r[s] / 2 - i[s] / 2, p;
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
	let m = gn(t);
	return m && (p[o] += f * (m === "end" ? 1 : -1) * (n && l ? -1 : 1)), p;
}
async function Pn(e, t) {
	t === void 0 && (t = {});
	let { x: n, y: r, platform: i, rects: a, elements: o, strategy: s } = e, { boundary: c = "clippingAncestors", rootBoundary: l = "viewport", elementContext: u = "floating", altBoundary: d = !1, padding: f = 0 } = K(t, e), p = jn(f), m = o[d ? u === "floating" ? "reference" : "floating" : u], h = Mn(await i.getClippingRect({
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
	}, y = Mn(i.convertOffsetParentRelativeRectToViewportRelativeRect ? await i.convertOffsetParentRelativeRectToViewportRelativeRect({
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
var Fn = 50, In = async (e, t, n) => {
	let { placement: r = "bottom", strategy: i = "absolute", middleware: a = [], platform: o } = n, s = o.detectOverflow ? o : {
		...o,
		detectOverflow: Pn
	}, c = await (o.isRTL == null ? void 0 : o.isRTL(t)), l = await o.getElementRects({
		reference: e,
		floating: t,
		strategy: i
	}), { x: u, y: d } = Nn(l, r, c), f = r, p = 0, m = {};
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
		}, x && p < Fn && (p++, typeof x == "object" && (x.placement && (f = x.placement), x.rects && (l = x.rects === !0 ? await o.getElementRects({
			reference: e,
			floating: t,
			strategy: i
		}) : x.rects), {x: u, y: d} = Nn(l, f, c)), n = -1);
	}
	return {
		x: u,
		y: d,
		placement: f,
		strategy: i,
		middlewareData: m
	};
}, Ln = (e) => ({
	name: "arrow",
	options: e,
	async fn(t) {
		let { x: n, y: r, placement: i, rects: a, platform: o, elements: s, middlewareData: c } = t, { element: l, padding: u = 0 } = K(e, t) || {};
		if (l == null) return {};
		let d = jn(u), f = {
			x: n,
			y: r
		}, p = yn(i), m = vn(p), h = await o.getDimensions(l), g = p === "y", _ = g ? "top" : "left", v = g ? "bottom" : "right", y = g ? "clientHeight" : "clientWidth", b = a.reference[m] + a.reference[p] - f[p] - a.floating[m], x = f[p] - a.reference[p], S = await (o.getOffsetParent == null ? void 0 : o.getOffsetParent(l)), C = S ? S[y] : 0;
		C && await (o.isElement == null ? void 0 : o.isElement(S)) || (C = s.floating[y] || a.floating[m]);
		let w = b / 2 - x / 2, T = C / 2 - h[m] / 2 - 1, E = U(d[_], T), ee = U(d[v], T), D = C - h[m] - ee, O = C / 2 - h[m] / 2 + w, te = hn(E, O, D), ne = !c.arrow && gn(i) != null && O !== te && a.reference[m] / 2 - (O < E ? E : ee) - h[m] / 2 < 0, k = ne ? O < E ? O - E : O - D : 0;
		return {
			[p]: f[p] + k,
			data: {
				[p]: te,
				centerOffset: O - te - k,
				...ne && { alignmentOffset: k }
			},
			reset: ne
		};
	}
}), Rn = function(e) {
	return e === void 0 && (e = {}), {
		name: "flip",
		options: e,
		async fn(t) {
			var n;
			let { placement: r, middlewareData: i, rects: a, initialPlacement: o, platform: s, elements: c } = t, { mainAxis: l = !0, crossAxis: u = !0, fallbackPlacements: d, fallbackStrategy: f = "bestFit", fallbackAxisSideDirection: p = "none", flipAlignment: m = !0, ...h } = K(e, t);
			if ((n = i.arrow) != null && n.alignmentOffset) return {};
			let g = q(r), _ = J(o), v = q(o) === o, y = await (s.isRTL == null ? void 0 : s.isRTL(c.floating)), b = d || (v || !m ? [kn(o)] : xn(o)), x = p !== "none";
			!d && x && b.push(...On(o, m, p, y));
			let S = [o, ...b], C = await s.detectOverflow(t, h), w = [], T = i.flip?.overflows || [];
			if (l && w.push(C[g]), u) {
				let e = bn(r, a, y);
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
function zn(e, t) {
	return {
		top: e.top - t.height,
		right: e.right - t.width,
		bottom: e.bottom - t.height,
		left: e.left - t.width
	};
}
function Bn(e) {
	return dn.some((t) => e[t] >= 0);
}
var Vn = function(e) {
	return e === void 0 && (e = {}), {
		name: "hide",
		options: e,
		async fn(t) {
			let { rects: n, platform: r } = t, { strategy: i = "referenceHidden", ...a } = K(e, t);
			switch (i) {
				case "referenceHidden": {
					let e = zn(await r.detectOverflow(t, {
						...a,
						elementContext: "reference"
					}), n.reference);
					return { data: {
						referenceHiddenOffsets: e,
						referenceHidden: Bn(e)
					} };
				}
				case "escaped": {
					let e = zn(await r.detectOverflow(t, {
						...a,
						altBoundary: !0
					}), n.floating);
					return { data: {
						escapedOffsets: e,
						escaped: Bn(e)
					} };
				}
				default: return {};
			}
		}
	};
}, Hn = /*#__PURE__*/ new Set(["left", "top"]);
async function Un(e, t) {
	let { placement: n, platform: r, elements: i } = e, a = await (r.isRTL == null ? void 0 : r.isRTL(i.floating)), o = q(n), s = gn(n), c = J(n) === "y", l = Hn.has(o) ? -1 : 1, u = a && c ? -1 : 1, d = K(t, e), { mainAxis: f, crossAxis: p, alignmentAxis: m } = typeof d == "number" ? {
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
var Wn = function(e) {
	return e === void 0 && (e = 0), {
		name: "offset",
		options: e,
		async fn(t) {
			var n;
			let { x: r, y: i, placement: a, middlewareData: o } = t, s = await Un(t, e);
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
}, Gn = function(e) {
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
			}, d = await a.detectOverflow(t, l), f = J(i), p = _n(f), m = u[p], h = u[f], g = (e, t) => hn(t + d[e === "y" ? "top" : "left"], t, t - d[e === "y" ? "bottom" : "right"]);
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
}, Kn = function(e) {
	return e === void 0 && (e = {}), {
		options: e,
		fn(t) {
			let { x: n, y: r, placement: i, rects: a, middlewareData: o } = t, { offset: s = 0, mainAxis: c = !0, crossAxis: l = !0 } = K(e, t), u = {
				x: n,
				y: r
			}, d = J(i), f = _n(d), p = u[f], m = u[d], h = K(s, t), g = typeof h == "number" ? {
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
				let e = f === "y" ? "width" : "height", t = Hn.has(q(i)), n = a.reference[d] - a.floating[e] + (t && o.offset?.[d] || 0) + (t ? 0 : g.crossAxis), r = a.reference[d] + a.reference[e] + (t ? 0 : o.offset?.[d] || 0) - (t ? g.crossAxis : 0);
				m < n ? m = n : m > r && (m = r);
			}
			return {
				[f]: p,
				[d]: m
			};
		}
	};
}, qn = function(e) {
	return e === void 0 && (e = {}), {
		name: "size",
		options: e,
		async fn(t) {
			let { placement: n, rects: r, platform: i, elements: a } = t, { apply: o = () => {}, ...s } = K(e, t), c = await i.detectOverflow(t, s), l = q(n), u = gn(n), d = J(n) === "y", { width: f, height: p } = r.floating, m, h;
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
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@floating-ui/utils/dist/floating-ui.utils.dom.mjs
function Jn() {
	return typeof window < "u";
}
function Yn(e) {
	return Xn(e) ? (e.nodeName || "").toLowerCase() : "#document";
}
function Y(e) {
	var t;
	return (e == null || (t = e.ownerDocument) == null ? void 0 : t.defaultView) || window;
}
function X(e) {
	return ((Xn(e) ? e.ownerDocument : e.document) || window.document)?.documentElement;
}
function Xn(e) {
	return Jn() ? e instanceof Node || e instanceof Y(e).Node : !1;
}
function Z(e) {
	return Jn() ? e instanceof Element || e instanceof Y(e).Element : !1;
}
function Q(e) {
	return Jn() ? e instanceof HTMLElement || e instanceof Y(e).HTMLElement : !1;
}
function Zn(e) {
	return !Jn() || typeof ShadowRoot > "u" ? !1 : e instanceof ShadowRoot || e instanceof Y(e).ShadowRoot;
}
function Qn(e) {
	let { overflow: t, overflowX: n, overflowY: r, display: i } = $(e);
	return /auto|scroll|overlay|hidden|clip/.test(t + r + n) && i !== "inline" && i !== "contents";
}
function $n(e) {
	return /^(table|td|th)$/.test(Yn(e));
}
function er(e) {
	try {
		if (e.matches(":popover-open")) return !0;
	} catch {}
	try {
		return e.matches(":modal");
	} catch {
		return !1;
	}
}
var tr = /transform|translate|scale|rotate|perspective|filter/, nr = /paint|layout|strict|content/, rr = (e) => !!e && e !== "none", ir;
function ar(e) {
	let t = Z(e) ? $(e) : e;
	return rr(t.transform) || rr(t.translate) || rr(t.scale) || rr(t.rotate) || rr(t.perspective) || !sr() && (rr(t.backdropFilter) || rr(t.filter)) || tr.test(t.willChange || "") || nr.test(t.contain || "");
}
function or(e) {
	let t = ur(e);
	for (; Q(t) && !cr(t);) {
		if (ar(t)) return t;
		if (er(t)) return null;
		t = ur(t);
	}
	return null;
}
function sr() {
	return ir ??= typeof CSS < "u" && CSS.supports && CSS.supports("-webkit-backdrop-filter", "none"), ir;
}
function cr(e) {
	return /^(html|body|#document)$/.test(Yn(e));
}
function $(e) {
	return Y(e).getComputedStyle(e);
}
function lr(e) {
	return Z(e) ? {
		scrollLeft: e.scrollLeft,
		scrollTop: e.scrollTop
	} : {
		scrollLeft: e.scrollX,
		scrollTop: e.scrollY
	};
}
function ur(e) {
	if (Yn(e) === "html") return e;
	let t = e.assignedSlot || e.parentNode || Zn(e) && e.host || X(e);
	return Zn(t) ? t.host : t;
}
function dr(e) {
	let t = ur(e);
	return cr(t) ? (e.ownerDocument || e).body : Q(t) && Qn(t) ? t : dr(t);
}
function fr(e, t, n) {
	t === void 0 && (t = []), n === void 0 && (n = !0);
	let r = dr(e), i = r === e.ownerDocument?.body, a = Y(r);
	if (i) {
		let e = pr(a);
		return t.concat(a, a.visualViewport || [], Qn(r) ? r : [], e && n ? fr(e) : []);
	}
	return t.concat(r, fr(r, [], n));
}
function pr(e) {
	return e.parent && Object.getPrototypeOf(e.parent) ? e.frameElement : null;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@floating-ui/dom/dist/floating-ui.dom.mjs
function mr(e) {
	let t = $(e), n = parseFloat(t.width) || 0, r = parseFloat(t.height) || 0, i = Q(e), a = i ? e.offsetWidth : n, o = i ? e.offsetHeight : r, s = fn(n) !== a || fn(r) !== o;
	return s && (n = a, r = o), {
		width: n,
		height: r,
		$: s
	};
}
function hr(e) {
	return Z(e) ? e : e.contextElement;
}
function gr(e) {
	let t = hr(e);
	if (!Q(t)) return G(1);
	let n = t.getBoundingClientRect(), { width: r, height: i, $: a } = mr(t), o = (a ? fn(n.width) : n.width) / r, s = (a ? fn(n.height) : n.height) / i;
	return o && Number.isFinite(o) || (o = 1), s && Number.isFinite(s) || (s = 1), {
		x: o,
		y: s
	};
}
var _r = /*#__PURE__*/ G(0);
function vr(e) {
	let t = Y(e);
	return !sr() || !t.visualViewport ? _r : {
		x: t.visualViewport.offsetLeft,
		y: t.visualViewport.offsetTop
	};
}
function yr(e, t, n) {
	return t === void 0 && (t = !1), !!n && t && n === Y(e);
}
function br(e, t, n, r) {
	t === void 0 && (t = !1), n === void 0 && (n = !1);
	let i = e.getBoundingClientRect(), a = hr(e), o = G(1);
	t && (r ? Z(r) && (o = gr(r)) : o = gr(e));
	let s = yr(a, n, r) ? vr(a) : G(0), c = (i.left + s.x) / o.x, l = (i.top + s.y) / o.y, u = i.width / o.x, d = i.height / o.y;
	if (a && r) {
		let e = Y(a), t = Z(r) ? Y(r) : r, n = e, i = pr(n);
		for (; i && t !== n;) {
			let e = gr(i), t = i.getBoundingClientRect(), r = $(i), a = t.left + (i.clientLeft + parseFloat(r.paddingLeft)) * e.x, o = t.top + (i.clientTop + parseFloat(r.paddingTop)) * e.y;
			c *= e.x, l *= e.y, u *= e.x, d *= e.y, c += a, l += o, n = Y(i), i = pr(n);
		}
	}
	return Mn({
		width: u,
		height: d,
		x: c,
		y: l
	});
}
function xr(e, t) {
	let n = lr(e).scrollLeft;
	return t ? t.left + n : br(X(e)).left + n;
}
function Sr(e, t) {
	let n = e.getBoundingClientRect();
	return {
		x: n.left + t.scrollLeft - xr(e, n),
		y: n.top + t.scrollTop
	};
}
function Cr(e) {
	let { elements: t, rect: n, offsetParent: r, strategy: i } = e, a = i === "fixed", o = X(r), s = t ? er(t.floating) : !1;
	if (r === o || s && a) return n;
	let c = {
		scrollLeft: 0,
		scrollTop: 0
	}, l = G(1), u = G(0), d = Q(r);
	if ((d || !a) && ((Yn(r) !== "body" || Qn(o)) && (c = lr(r)), d)) {
		let e = br(r);
		l = gr(r), u.x = e.x + r.clientLeft, u.y = e.y + r.clientTop;
	}
	let f = o && !d && !a ? Sr(o, c) : G(0);
	return {
		width: n.width * l.x,
		height: n.height * l.y,
		x: n.x * l.x - c.scrollLeft * l.x + u.x + f.x,
		y: n.y * l.y - c.scrollTop * l.y + u.y + f.y
	};
}
function wr(e) {
	return e.getClientRects ? Array.from(e.getClientRects()) : [];
}
function Tr(e) {
	let t = lr(e), n = e.ownerDocument.body, r = W(e.scrollWidth, e.clientWidth, n.scrollWidth, n.clientWidth), i = W(e.scrollHeight, e.clientHeight, n.scrollHeight, n.clientHeight), a = -t.scrollLeft + xr(e), o = -t.scrollTop;
	return $(n).direction === "rtl" && (a += W(e.clientWidth, n.clientWidth) - r), {
		width: r,
		height: i,
		x: a,
		y: o
	};
}
var Er = 25;
function Dr(e, t, n) {
	n === void 0 && (n = "viewport");
	let r = n === "layoutViewport", i = Y(e), a = X(e), o = i.visualViewport, s = a.clientWidth, c = a.clientHeight, l = 0, u = 0;
	if (o) {
		let e = !sr() || t === "fixed";
		r ? e || (l = -o.offsetLeft, u = -o.offsetTop) : (s = o.width, c = o.height, e && (l = o.offsetLeft, u = o.offsetTop));
	}
	if (xr(a) <= 0) {
		let e = a.ownerDocument, t = e.body, n = getComputedStyle(t), r = e.compatMode === "CSS1Compat" && parseFloat(n.marginLeft) + parseFloat(n.marginRight) || 0, i = Math.abs(a.clientWidth - t.clientWidth - r), o = getComputedStyle(a).scrollbarGutter === "stable both-edges" ? i / 2 : i;
		o <= Er && (s -= o);
	}
	return {
		width: s,
		height: c,
		x: l,
		y: u
	};
}
function Or(e, t) {
	let n = br(e, !0, t === "fixed"), r = n.top + e.clientTop, i = n.left + e.clientLeft, a = gr(e);
	return {
		width: e.clientWidth * a.x,
		height: e.clientHeight * a.y,
		x: i * a.x,
		y: r * a.y
	};
}
function kr(e, t, n) {
	let r;
	if (t === "viewport" || t === "layoutViewport") r = Dr(e, n, t);
	else if (t === "document") r = Tr(X(e));
	else if (Z(t)) r = Or(t, n);
	else {
		let n = vr(e);
		r = {
			x: t.x - n.x,
			y: t.y - n.y,
			width: t.width,
			height: t.height
		};
	}
	return Mn(r);
}
function Ar(e, t) {
	let n = t.get(e);
	if (n) return n;
	let r = fr(e, [], !1).filter((e) => Z(e) && Yn(e) !== "body"), i = null, a = $(e).position === "fixed", o = a ? ur(e) : e;
	for (; Z(o) && !cr(o);) {
		let e = $(o), t = ar(o), n = i ? i.position : a ? "fixed" : "";
		!t && (n === "fixed" || n === "absolute" && e.position === "static") ? r = r.filter((e) => e !== o) : i = e, o = ur(o);
	}
	return t.set(e, r), r;
}
function jr(e) {
	let { element: t, boundary: n, rootBoundary: r, strategy: i } = e, a = [...n === "clippingAncestors" ? er(t) ? [] : Ar(t, this._c) : [].concat(n), r], o = kr(t, a[0], i), s = o.top, c = o.right, l = o.bottom, u = o.left;
	for (let e = 1; e < a.length; e++) {
		let n = kr(t, a[e], i);
		s = W(n.top, s), c = U(n.right, c), l = U(n.bottom, l), u = W(n.left, u);
	}
	return {
		width: c - u,
		height: l - s,
		x: u,
		y: s
	};
}
function Mr(e) {
	let { width: t, height: n } = mr(e);
	return {
		width: t,
		height: n
	};
}
function Nr(e, t, n) {
	let r = Q(t), i = X(t), a = n === "fixed", o = br(e, !0, a, t), s = {
		scrollLeft: 0,
		scrollTop: 0
	}, c = G(0);
	if ((r || !a) && ((Yn(t) !== "body" || Qn(i)) && (s = lr(t)), r)) {
		let e = br(t, !0, a, t);
		c.x = e.x + t.clientLeft, c.y = e.y + t.clientTop;
	}
	!r && i && (c.x = xr(i));
	let l = i && !r && !a ? Sr(i, s) : G(0);
	return {
		x: o.left + s.scrollLeft - c.x - l.x,
		y: o.top + s.scrollTop - c.y - l.y,
		width: o.width,
		height: o.height
	};
}
function Pr(e) {
	return $(e).position === "static";
}
function Fr(e, t) {
	if (!Q(e) || $(e).position === "fixed") return null;
	if (t) return t(e);
	let n = e.offsetParent;
	return X(e) === n && (n = n.ownerDocument.body), n;
}
function Ir(e, t) {
	let n = Y(e);
	if (er(e)) return n;
	if (!Q(e)) {
		let t = ur(e);
		for (; t && !cr(t);) {
			if (Z(t) && !Pr(t)) return t;
			t = ur(t);
		}
		return n;
	}
	let r = Fr(e, t);
	for (; r && $n(r) && Pr(r);) r = Fr(r, t);
	return r && cr(r) && Pr(r) && !ar(r) ? n : r || or(e) || n;
}
var Lr = async function(e) {
	let t = this.getOffsetParent || Ir, n = this.getDimensions, r = await n(e.floating);
	return {
		reference: Nr(e.reference, await t(e.floating), e.strategy),
		floating: {
			x: 0,
			y: 0,
			width: r.width,
			height: r.height
		}
	};
};
function Rr(e) {
	return $(e).direction === "rtl";
}
var zr = {
	convertOffsetParentRelativeRectToViewportRelativeRect: Cr,
	getDocumentElement: X,
	getClippingRect: jr,
	getOffsetParent: Ir,
	getElementRects: Lr,
	getClientRects: wr,
	getDimensions: Mr,
	getScale: gr,
	isElement: Z,
	isRTL: Rr
};
function Br(e, t) {
	return e.x === t.x && e.y === t.y && e.width === t.width && e.height === t.height;
}
function Vr(e, t, n) {
	let r = null, i, a = X(e);
	function o() {
		var e;
		clearTimeout(i), (e = r) == null || e.disconnect(), r = null;
	}
	function s(n, c) {
		n === void 0 && (n = !1), c === void 0 && (c = 1), o();
		let l = e.getBoundingClientRect(), { left: u, top: d, width: f, height: p } = l;
		if (n || t(), !f || !p) return;
		let m = pn(d), h = pn(a.clientWidth - (u + f)), g = pn(a.clientHeight - (d + p)), _ = pn(u), v = {
			rootMargin: -m + "px " + -h + "px " + -g + "px " + -_ + "px",
			threshold: W(0, U(1, c)) || 1
		}, y = !0;
		function b(t) {
			let n = t[0].intersectionRatio;
			if (!Br(l, e.getBoundingClientRect())) return s();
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
function Hr(e, t, n, r) {
	r === void 0 && (r = {});
	let { ancestorScroll: i = !0, ancestorResize: a = !0, elementResize: o = typeof ResizeObserver == "function", layoutShift: s = typeof IntersectionObserver == "function", animationFrame: c = !1 } = r, l = hr(e), u = i || a ? [...l ? fr(l) : [], ...t ? fr(t) : []] : [];
	u.forEach((e) => {
		i && e.addEventListener("scroll", n), a && e.addEventListener("resize", n);
	});
	let d = l && s ? Vr(l, n, a) : null, f = -1, p = null;
	o && (p = new ResizeObserver((e) => {
		let [r] = e;
		r && r.target === l && p && t && (p.unobserve(t), cancelAnimationFrame(f), f = requestAnimationFrame(() => {
			var e;
			(e = p) == null || e.observe(t);
		})), n();
	}), l && !c && p.observe(l), t && p.observe(t));
	let m, h = c ? br(e) : null;
	c && g();
	function g() {
		let t = br(e);
		h && !Br(h, t) && n(), h = t, m = requestAnimationFrame(g);
	}
	return n(), () => {
		var e;
		u.forEach((e) => {
			i && e.removeEventListener("scroll", n), a && e.removeEventListener("resize", n);
		}), d?.(), (e = p) == null || e.disconnect(), p = null, c && cancelAnimationFrame(m);
	};
}
var Ur = Wn, Wr = Gn, Gr = Rn, Kr = qn, qr = Vn, Jr = Ln, Yr = Kn, Xr = (e, t, n) => {
	let r = /* @__PURE__ */ new Map(), i = n ?? {}, a = {
		...zr,
		...i.platform,
		_c: r
	};
	return In(e, t, {
		...i,
		platform: a
	});
};
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@floating-ui/vue/dist/floating-ui.vue.mjs
function Zr(e) {
	return typeof e == "object" && !!e && "$el" in e;
}
function Qr(e) {
	if (Zr(e)) {
		let t = e.$el;
		return Xn(t) && Yn(t) === "#comment" ? null : t;
	}
	return e;
}
function $r(e) {
	return {
		name: "arrow",
		options: e,
		fn(t) {
			let n = Qr(P(e.element));
			return n == null ? {} : Jr({
				element: n,
				padding: e.padding
			}).fn(t);
		}
	};
}
function ei(e) {
	return typeof window > "u" ? 1 : (e.ownerDocument.defaultView || window).devicePixelRatio || 1;
}
function ti(e, t) {
	let n = ei(e);
	return Math.round(t * n) / n;
}
function ni(e, t, n) {
	n === void 0 && (n = {});
	let r = n.whileElementsMounted, i = M(() => P(n.open) ?? !0), a = M(() => P(n.middleware)), o = M(() => P(n.placement) ?? "bottom"), s = M(() => P(n.strategy) ?? "absolute"), l = M(() => P(n.transform) ?? !0), u = M(() => Qr(e.value)), d = M(() => Qr(t.value)), f = F(0), p = F(0), m = F(s.value), g = F(o.value), _ = ie({}), v = F(!1), y = M(() => {
		let e = {
			position: m.value,
			left: "0",
			top: "0"
		};
		if (!d.value) return e;
		let t = ti(d.value, f.value), n = ti(d.value, p.value);
		return l.value ? {
			...e,
			transform: "translate(" + t + "px, " + n + "px)",
			...ei(d.value) >= 1.5 && { willChange: "transform" }
		} : {
			position: m.value,
			left: t + "px",
			top: n + "px"
		};
	}), b;
	function x() {
		if (u.value == null || d.value == null) return;
		let e = i.value;
		Xr(u.value, d.value, {
			middleware: a.value,
			placement: o.value,
			strategy: s.value
		}).then((t) => {
			f.value = t.x, p.value = t.y, m.value = t.strategy, g.value = t.placement, _.value = t.middlewareData, v.value = e !== !1;
		});
	}
	function C() {
		typeof b == "function" && (b(), b = void 0);
	}
	function w() {
		C(), r === void 0 ? x() : u.value != null && d.value != null && (b = r(u.value, d.value, x));
	}
	function T() {
		i.value || (v.value = !1);
	}
	return c([
		a,
		o,
		s,
		i
	], x, { flush: "sync" }), c([u, d], w, { flush: "sync" }), c(i, T, { flush: "sync" }), S() && h(C), {
		x: N(f),
		y: N(p),
		strategy: N(m),
		placement: N(g),
		middlewareData: N(_),
		isPositioned: N(v),
		floatingStyles: y,
		update: x
	};
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Popper/PopperContent.js
var ri = ["dir"], ii = {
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
}, [ai, oi] = /*#__PURE__*/ me("PopperContent"), si = /* @__PURE__ */ r({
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
	}, { ...ii }),
	emits: ["placed"],
	setup(e, { emit: t }) {
		let n = e, r = t, i = rn(), { forwardRef: a, currentElement: c } = z(), l = ut(M(() => n.dir)), u = F(), d = F(), { width: f, height: p } = Ot(d), m = M(() => n.side + (n.align === "center" ? "" : `-${n.align}`)), h = M(() => typeof n.collisionPadding == "number" ? n.collisionPadding : {
			top: 0,
			right: 0,
			bottom: 0,
			left: 0,
			...n.collisionPadding
		}), _ = M(() => Array.isArray(n.collisionBoundary) ? n.collisionBoundary : [n.collisionBoundary]), v = M(() => ({
			padding: h.value,
			boundary: _.value.filter(cn),
			altBoundary: _.value.length > 0
		})), b = M(() => ({
			mainAxis: n.sideFlip,
			crossAxis: n.alignFlip
		})), S = M(() => [
			Ur({
				mainAxis: n.sideOffset + p.value,
				alignmentAxis: n.alignOffset
			}),
			n.prioritizePosition && n.avoidCollisions && Gr({
				...v.value,
				...b.value
			}),
			n.avoidCollisions && Wr({
				mainAxis: !0,
				crossAxis: !!n.prioritizePosition,
				limiter: n.sticky === "partial" ? Yr() : void 0,
				...v.value
			}),
			!n.prioritizePosition && n.avoidCollisions && Gr({
				...v.value,
				...b.value
			}),
			Kr({
				...v.value,
				apply: ({ elements: e, rects: t, availableWidth: n, availableHeight: r }) => {
					let { width: i, height: a } = t.reference, o = e.floating.style;
					o.setProperty("--reka-popper-available-width", `${n}px`), o.setProperty("--reka-popper-available-height", `${r}px`), o.setProperty("--reka-popper-anchor-width", `${i}px`), o.setProperty("--reka-popper-anchor-height", `${a}px`);
				}
			}),
			d.value && $r({
				element: d.value,
				padding: n.arrowPadding
			}),
			ln({
				arrowWidth: f.value,
				arrowHeight: p.value,
				dir: l.value
			}),
			n.hideWhenDetached && qr({
				strategy: "referenceHidden",
				...v.value
			})
		]), { floatingStyles: C, placement: w, isPositioned: T, middlewareData: E, update: ee } = ni(M(() => n.reference ?? i.anchor.value), u, {
			strategy: n.positionStrategy,
			placement: m,
			whileElementsMounted: (...e) => Hr(...e, {
				layoutShift: !n.disableUpdateOnLayoutShift,
				animationFrame: n.updatePositionStrategy === "always"
			}),
			middleware: S
		}), D = M(() => un(w.value)[0]), O = M(() => un(w.value)[1]);
		x(() => {
			T.value && r("placed");
		});
		let te = M(() => {
			let e = E.value.arrow?.centerOffset !== 0;
			return n.hideShiftedArrow && e;
		}), ne = F("");
		return y(() => {
			c.value && (ne.value = window.getComputedStyle(c.value).zIndex);
		}), oi({
			placedSide: D,
			onArrowChange: (e) => d.value = e,
			arrowX: M(() => E.value.arrow?.x ?? 0),
			arrowY: M(() => E.value.arrow?.y ?? 0),
			shouldHideArrow: te
		}), (e, t) => (o(), pe("div", {
			ref_key: "floatingRef",
			ref: u,
			"data-reka-popper-content-wrapper": "",
			dir: j(l),
			style: le({
				...j(C),
				transform: j(T) ? j(C).transform : "translate(0, -200%)",
				minWidth: "max-content",
				zIndex: ne.value,
				"--reka-popper-transform-origin": [j(E).transformOrigin?.x, j(E).transformOrigin?.y].join(" "),
				...j(E).hide?.referenceHidden && {
					visibility: "hidden",
					pointerEvents: "none"
				}
			})
		}, [n.memoDependencies ? ue([
			n.asChild,
			n.as,
			D.value,
			O.value,
			j(T),
			...Object.values(e.$attrs),
			...n.memoDependencies
		], () => (o(), k(j(B), A({
			key: 0,
			ref: j(a)
		}, e.$attrs, {
			"as-child": n.asChild,
			as: n.as,
			"data-side": D.value,
			"data-align": O.value,
			style: { animation: j(T) ? void 0 : "none" }
		}), {
			default: s(() => [g(e.$slots, "default")]),
			_: 3
		}, 16, [
			"as-child",
			"as",
			"data-side",
			"data-align",
			"style"
		])), t, 0) : (o(), k(j(B), A({
			key: 1,
			ref: j(a)
		}, e.$attrs, {
			"as-child": n.asChild,
			as: n.as,
			"data-side": D.value,
			"data-align": O.value,
			dir: j(l),
			style: { animation: j(T) ? void 0 : "none" }
		}), {
			default: s(() => [g(e.$slots, "default")]),
			_: 3
		}, 16, [
			"as-child",
			"as",
			"data-side",
			"data-align",
			"dir",
			"style"
		]))], 12, ri));
	}
}), [ci, li] = /*#__PURE__*/ me("PopoverRoot"), ui = /* @__PURE__ */ r({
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
		let n = e, r = t, { modal: i } = se(n), a = Je(n, "open", r, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		});
		return li({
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
		}), (e, t) => (o(), k(j(on), null, {
			default: s(() => [g(e.$slots, "default", {
				open: j(a),
				close: () => a.value = !1
			})]),
			_: 3
		}));
	}
}), di = /* @__PURE__ */ r({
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
		let n = e, r = t, i = ht(Pe(n, "trapFocus", "disableOutsidePointerEvents")), { forwardRef: a } = z(), c = ci();
		return pt(), (t, n) => (o(), k(j(tn), {
			"as-child": "",
			loop: "",
			trapped: e.trapFocus,
			onMountAutoFocus: n[5] ||= (e) => r("openAutoFocus", e),
			onUnmountAutoFocus: n[6] ||= (e) => r("closeAutoFocus", e)
		}, {
			default: s(() => [_(j(Vt), {
				"as-child": "",
				"disable-outside-pointer-events": e.disableOutsidePointerEvents,
				onPointerDownOutside: n[0] ||= (e) => r("pointerDownOutside", e),
				onInteractOutside: n[1] ||= (e) => r("interactOutside", e),
				onEscapeKeyDown: n[2] ||= (e) => r("escapeKeyDown", e),
				onFocusOutside: n[3] ||= (e) => r("focusOutside", e),
				onDismiss: n[4] ||= (e) => j(c).onOpenChange(!1)
			}, {
				default: s(() => [_(j(si), A(j(i), {
					id: j(c).contentId,
					ref: j(a),
					"data-state": j(c).open.value ? "open" : "closed",
					"aria-labelledby": j(c).triggerId,
					style: {
						"--reka-popover-content-transform-origin": "var(--reka-popper-transform-origin)",
						"--reka-popover-content-available-width": "var(--reka-popper-available-width)",
						"--reka-popover-content-available-height": "var(--reka-popper-available-height)",
						"--reka-popover-trigger-width": "var(--reka-popper-anchor-width)",
						"--reka-popover-trigger-height": "var(--reka-popper-anchor-height)"
					},
					role: "dialog"
				}), {
					default: s(() => [g(t.$slots, "default")]),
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
}), fi = /* @__PURE__ */ r({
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
		let n = e, r = t, i = ci(), a = F(!1);
		st(!0);
		let c = gt(n, r), { forwardRef: l, currentElement: u } = z();
		return Et(u), (e, t) => (o(), k(di, A(j(c), {
			ref: j(l),
			"trap-focus": j(i).open.value,
			"disable-outside-pointer-events": "",
			onCloseAutoFocus: t[0] ||= oe((e) => {
				r("closeAutoFocus", e), a.value || j(i).triggerElement.value?.focus();
			}, ["prevent"]),
			onPointerDownOutside: t[1] ||= (e) => {
				r("pointerDownOutside", e);
				let t = e.detail.originalEvent, n = t.button === 0 && t.ctrlKey === !0, i = t.button === 2 || n;
				a.value = i;
			},
			onFocusOutside: t[2] ||= oe(() => {}, ["prevent"])
		}), {
			default: s(() => [g(e.$slots, "default")]),
			_: 3
		}, 16, ["trap-focus"]));
	}
}), pi = /* @__PURE__ */ r({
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
		let n = e, r = t, i = ci(), a = F(!1), c = F(!1), l = gt(n, r);
		return (e, t) => (o(), k(di, A(j(l), {
			"trap-focus": !1,
			"disable-outside-pointer-events": !1,
			onCloseAutoFocus: t[0] ||= (e) => {
				r("closeAutoFocus", e), e.defaultPrevented || (a.value || j(i).triggerElement.value?.focus(), e.preventDefault()), a.value = !1, c.value = !1;
			},
			onInteractOutside: t[1] ||= async (e) => {
				r("interactOutside", e), e.defaultPrevented || (a.value = !0, e.detail.originalEvent.type === "pointerdown" && (c.value = !0));
				let t = e.target;
				j(i).triggerElement.value?.contains(t) && e.preventDefault(), e.detail.originalEvent.type === "focusin" && c.value && e.preventDefault();
			}
		}), {
			default: s(() => [g(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), mi = /* @__PURE__ */ r({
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
		let n = e, r = t, i = ci(), a = gt(n, r), { forwardRef: c } = z();
		return i.contentId ||= Dt(void 0, "reka-popover-content"), (t, n) => (o(), k(j(Mt), { present: e.forceMount || j(i).open.value }, {
			default: s(() => [j(i).modal.value ? (o(), k(fi, A({ key: 0 }, j(a), { ref: j(c) }), {
				default: s(() => [g(t.$slots, "default")]),
				_: 3
			}, 16)) : (o(), k(pi, A({ key: 1 }, j(a), { ref: j(c) }), {
				default: s(() => [g(t.$slots, "default")]),
				_: 3
			}, 16))]),
			_: 3
		}, 8, ["present"]));
	}
}), hi = /* @__PURE__ */ r({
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
		return (e, n) => (o(), k(j(nn), ne(v(t)), {
			default: s(() => [g(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), gi = /* @__PURE__ */ r({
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
		let t = e, r = ci(), { forwardRef: i, currentElement: a } = z();
		return r.triggerId ||= Dt(void 0, "reka-popover-trigger"), r.contentId ||= Dt(void 0, "reka-popover-content"), d(() => {
			r.triggerElement.value = a.value;
		}), (a, c) => (o(), k(n(j(r).hasCustomAnchor.value ? j(B) : j(sn)), { "as-child": "" }, {
			default: s(() => [_(j(B), {
				id: j(r).triggerId,
				ref: j(i),
				type: e.as === "button" ? "button" : void 0,
				"aria-haspopup": "dialog",
				"aria-expanded": j(r).open.value,
				"aria-controls": j(r).open.value ? j(r).contentId : void 0,
				"data-state": j(r).open.value ? "open" : "closed",
				as: e.as,
				"as-child": t.asChild,
				onClick: j(r).onOpenToggle
			}, {
				default: s(() => [g(a.$slots, "default")]),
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
});
export { _e as C, L as D, ge as E, me as O, Je as S, Re as T, ht as _, ci as a, st as b, on as c, Vt as d, B as f, gt as g, Et as h, ui as i, nn as l, Dt as m, hi as n, si as o, Mt as p, mi as r, sn as s, gi as t, tn as u, z as v, Fe as w, Ue as x, dt as y };
