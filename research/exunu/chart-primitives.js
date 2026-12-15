(self.webpackChunk_N_E = self.webpackChunk_N_E || []).push([
  [1895],
  {
    7759: (e, t, r) => {
      "use strict";
      r.d(t, {
        $E: () => m,
        Ru: () => u,
        U8: () => o,
        Uq: () => a,
        YG: () => p,
        h$: () => s,
        ir: () => g,
        ny: () => f,
        pp: () => i,
        rE: () => l,
        yb: () => w,
      });
      let n = {
          shape: "edge",
          opacity: 0.3,
          border: !1,
          width: 1,
          dashed: !1,
          radius: 0,
          fade: "right",
          fadeSize: 1,
          labelSize: 10,
          labelPos: "center",
        },
        a = ["edge", "box"],
        i = { edge: "Edge line", box: "Box" },
        l = ["off", "up", "down", "left", "right"],
        o = {
          off: "Off",
          up: "Up",
          down: "Down",
          left: "Left",
          right: "Right",
        },
        s = ["center", "above", "below", "hidden"],
        u = {
          center: "Centre",
          above: "Above",
          below: "Below",
          hidden: "Hidden",
        },
        c = (e, t, r) => (Number.isFinite(e) ? Math.min(r, Math.max(t, e)) : t),
        d = /^#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?([0-9a-fA-F]{2})?$/,
        h = (e) => ("string" == typeof e && d.test(e) ? e : void 0),
        f = { ob: "#ffcc00", fvg: "#38bdf8" },
        p = (e, t) => {
          var r;
          return null != (r = "fvg" === t ? e.colorFvg : e.colorOb) ? r : f[t];
        };
      function m(e) {
        let t = e.slice(1),
          r = parseInt(
            3 === t.length
              ? t
                  .split("")
                  .map((e) => e + e)
                  .join("")
              : t.slice(0, 6),
            16,
          );
        return ""
          .concat((r >> 16) & 255, ",")
          .concat((r >> 8) & 255, ",")
          .concat(255 & r);
      }
      function g(e) {
        return {
          shape: a.includes(null == e ? void 0 : e.shape) ? e.shape : n.shape,
          opacity:
            (null == e ? void 0 : e.opacity) != null
              ? c(e.opacity, 0, 1)
              : n.opacity,
          border:
            "boolean" == typeof (null == e ? void 0 : e.border)
              ? e.border
              : n.border,
          width:
            (null == e ? void 0 : e.width) != null
              ? c(Math.round(2 * e.width) / 2, 0.5, 6)
              : n.width,
          dashed:
            "boolean" == typeof (null == e ? void 0 : e.dashed)
              ? e.dashed
              : n.dashed,
          radius:
            (null == e ? void 0 : e.radius) != null
              ? c(Math.round(e.radius), 0, 24)
              : n.radius,
          fade: l.includes(null == e ? void 0 : e.fade) ? e.fade : n.fade,
          fadeSize:
            (null == e ? void 0 : e.fadeSize) != null
              ? c(e.fadeSize, 0.1, 1)
              : n.fadeSize,
          labelSize:
            (null == e ? void 0 : e.labelSize) != null
              ? c(Math.round(e.labelSize), 7, 18)
              : n.labelSize,
          labelPos: s.includes(null == e ? void 0 : e.labelPos)
            ? e.labelPos
            : n.labelPos,
          colorOb: h(null == e ? void 0 : e.colorOb),
          colorFvg: h(null == e ? void 0 : e.colorFvg),
          labelColor: h(null == e ? void 0 : e.labelColor),
        };
      }
      let w = 3;
    },
    13358: (e, t, r) => {
      "use strict";
      var n;
      r.d(t, { LS: () => s, NN: () => o, bZ: () => l });
      let a = window,
        i = a
          ? null != (n = a.__exunuLiveStream)
            ? n
            : (a.__exunuLiveStream = {
                fns: new Map(),
                es: null,
                key: "",
                carried: new Set(),
                lastAt: new Map(),
                gap: new Map(),
                syncTimer: null,
                retryTimer: null,
                hideTimer: null,
                backoff: 0,
                wired: !1,
              })
          : null;
      function l(e, t) {
        var r;
        if (!i || "undefined" == typeof EventSource) return () => {};
        let n = null != (r = i.fns.get(e)) ? r : new Set();
        return (
          n.add(t),
          i.fns.set(e, n),
          i &&
            !i.wired &&
            ((i.wired = !0),
            document.addEventListener("visibilitychange", () => {
              "hidden" === document.visibilityState
                ? i.hideTimer ||
                  (i.hideTimer = setTimeout(() => {
                    ((i.hideTimer = null),
                      "hidden" === document.visibilityState && c());
                  }, 3e4))
                : (i.hideTimer && clearTimeout(i.hideTimer),
                  (i.hideTimer = null),
                  u());
            }),
            window.addEventListener("pagehide", c),
            window.addEventListener("pageshow", () => u())),
          u(),
          () => {
            (n.delete(t), n.size || i.fns.delete(e), u());
          }
        );
      }
      function o(e) {
        let t =
            arguments.length > 1 && void 0 !== arguments[1]
              ? arguments[1]
              : 3e3,
          r =
            arguments.length > 2 && void 0 !== arguments[2]
              ? arguments[2]
              : Date.now(),
          n = null == i ? void 0 : i.lastAt.get(e);
        return null != n && r - n < t;
      }
      function s(e) {
        var t;
        return null != (t = null == i ? void 0 : i.gap.get(e)) ? t : null;
      }
      function u() {
        i &&
          !i.syncTimer &&
          (i.syncTimer = setTimeout(() => {
            ((i.syncTimer = null),
              (function e() {
                if (!i) return;
                let t = [...i.fns.keys()].sort().join(",");
                if (!t) return c();
                "hidden" !== document.visibilityState &&
                  ((i.es &&
                    i.key === t &&
                    i.es.readyState !== EventSource.CLOSED) ||
                    (c(),
                    (function (t) {
                      if (!i) return;
                      let r = new EventSource(
                        "/api/market/stream?symbols=".concat(
                          encodeURIComponent(t),
                        ),
                      );
                      ((i.es = r),
                        (i.key = t),
                        r.addEventListener("hello", (e) => {
                          try {
                            let t = JSON.parse(e.data);
                            ((i.carried = new Set(
                              Array.isArray(t.pairs) ? t.pairs : [],
                            )),
                              (i.backoff = 0));
                          } catch (e) {}
                        }),
                        (r.onmessage = (e) => {
                          try {
                            let t = JSON.parse(e.data);
                            "string" == typeof t.s &&
                              "number" == typeof t.p &&
                              "number" == typeof t.t &&
                              (function (e, t, r) {
                                var n;
                                let a =
                                  arguments.length > 3 &&
                                  void 0 !== arguments[3]
                                    ? arguments[3]
                                    : Date.now();
                                if (
                                  !i ||
                                  !Number.isFinite(t) ||
                                  t <= 0 ||
                                  !Number.isFinite(r)
                                )
                                  return;
                                let l = i.lastAt.get(e);
                                if (null != l) {
                                  let t = Math.min(2e3, Math.max(40, a - l)),
                                    r = i.gap.get(e);
                                  i.gap.set(
                                    e,
                                    null == r ? t : 0.7 * r + 0.3 * t,
                                  );
                                }
                                for (let l of (i.lastAt.set(e, a),
                                null != (n = i.fns.get(e)) ? n : []))
                                  try {
                                    l(t, r);
                                  } catch (e) {}
                              })(t.s, t.p, t.t);
                          } catch (e) {}
                        }),
                        (r.onerror = () => {
                          r.readyState === EventSource.CLOSED &&
                            i.es === r &&
                            ((i.es = null),
                            (i.key = ""),
                            i &&
                              !i.retryTimer &&
                              ((i.backoff = Math.min(
                                6e4,
                                i.backoff ? 2 * i.backoff : 2e3,
                              )),
                              (i.retryTimer = setTimeout(() => {
                                ((i.retryTimer = null), e());
                              }, i.backoff))));
                        }));
                    })(t)));
              })());
          }, 60));
      }
      function c() {
        var e;
        i &&
          (null == (e = i.es) || e.close(),
          (i.es = null),
          (i.key = ""),
          (i.carried = new Set()));
      }
    },
    29711: (e, t, r) => {
      "use strict";
      r.d(t, {
        P3: () => o,
        T7: () => n,
        VA: () => a,
        i6: () => i,
        in: () => l,
        qe: () => s,
      });
      let n = 0.05;
      function a(e, t, r) {
        let { direction: a, entry: i, stopLoss: l } = e;
        if (
          ("BUY" !== a && "SELL" !== a) ||
          !Number.isFinite(t) ||
          !Number.isFinite(i) ||
          !(r > 0)
        )
          return null;
        let o = ((t - i) / r) * ("BUY" === a ? 1 : -1),
          s = Math.abs(i - l) / r;
        return {
          pips: o,
          r: s > 0 ? o / s : 0,
          tone: o > n ? "up" : o < -n ? "down" : "flat",
        };
      }
      function i(e, t, r) {
        let n = t - e;
        if (!Number.isFinite(r) || !Number.isFinite(n) || 0 === n) return null;
        let a = (r - e) / n;
        return a < 0 ? 0 : a > 1 ? 1 : a;
      }
      function l(e, t, r) {
        return (
          !(Number.isFinite(e) && Number.isFinite(t)) ||
          Math.abs(e - t) < Math.pow(10, -r) / 2
        );
      }
      function o(e, t) {
        let { direction: r, stopLoss: n, takeProfit1: a, takeProfit2: i } = e;
        if (("BUY" !== r && "SELL" !== r) || !Number.isFinite(t)) return null;
        let l = "BUY" === r ? 1 : -1,
          o = (e) => (t - e) * l >= 0;
        return (t - n) * l <= 0
          ? "stopped"
          : o(i)
            ? "tp2"
            : o(a)
              ? "tp1"
              : "running";
      }
      function s(e, t, r) {
        return Number.isFinite(t)
          ? Number.isFinite(r)
            ? "SELL" === e
              ? Math.min(t, r)
              : Math.max(t, r)
            : t
          : r;
      }
    },
    33044: (e, t, r) => {
      "use strict";
      r.d(t, { mU: () => a, zz: () => l });
      var n = r(26549);
      function a(e, t) {
        return (0, n.rE)(e).minutes >= (0, n.rE)(t).minutes;
      }
      let i = { exec: "15m" };
      function l(e, t) {
        let r =
          arguments.length > 2 && void 0 !== arguments[2]
            ? arguments[2]
            : i.exec;
        return t && (0, n.rE)(t).minutes > (0, n.rE)(r).minutes
          ? "".concat(t, " ").concat(e)
          : e;
      }
    },
    81895: (e, t, r) => {
      "use strict";
      r.d(t, { C: () => eO });
      var n = r(95155),
        a = r(12115),
        i = r(44266),
        l = r(7759),
        o = r(64269),
        s = r(20955),
        u = r(81724);
      function c(e) {
        let t = Math.max(0, Math.min(1, e));
        return t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
      }
      function d(e, t, r) {
        return r ? e.high >= t : e.low <= t;
      }
      var h = r(58760),
        f = r(27330);
      function p(e) {
        let t = e.match(/rgba?\(([^)]+)\)/);
        if (!t) return "255,255,255";
        let [r, n, a] = t[1].split(",").map((e) => e.trim());
        return "".concat(r, ",").concat(n, ",").concat(a);
      }
      function m(e) {
        let t = e.match(/rgba?\(([^)]+)\)/);
        if (!t) return "rgba(0,0,0,0)";
        let [r, n, a] = t[1].split(",").map((e) => e.trim());
        return "rgba(".concat(r, ",").concat(n, ",").concat(a, ",0)");
      }
      class g {
        draw(e) {
          let t = this.p.series,
            r = this.p.chart;
          t &&
            r &&
            e.useBitmapCoordinateSpace((e) => {
              var n, a, i, o, u, c, d, g, w, v, b, y, x;
              let T = e.context,
                k = e.horizontalPixelRatio,
                S = e.verticalPixelRatio,
                M = e.bitmapSize.width,
                E = M / k,
                L = s.t3 * (0, s.tT)(E),
                A = t.data(),
                N = A.length ? A[A.length - 1] : null,
                P = N ? (0, f.v0)(r, t, Number(N.time)) : null,
                R = null != (n = r.timeScale().options().barSpacing) ? n : 6,
                C = null == P ? M : Math.min(M, (P + l.yb * R) * k);
              for (let e of this.p.zones) {
                let n = t.priceToCoordinate(e.top),
                  A = t.priceToCoordinate(e.bottom);
                if (null == n || null == A) continue;
                let N = (0, f.v0)(r, t, Number(e.time));
                if (null == N) continue;
                let P = N * k,
                  R = P < 0,
                  U = R ? Math.max(1, Math.min(34 * k, C / 3)) : 0,
                  D = R ? U : P,
                  z = Math.min(n, A) * S,
                  I = Math.abs(A - n) * S,
                  F = C - D;
                if (F <= 0 || I <= 0) continue;
                let O = (e, t, r, n, a, i) => {
                    let l = e + r,
                      o = t + n,
                      s = Math.max(0, Math.min(a, r / 2, n / 2)),
                      u = R ? 0 : s;
                    (T.beginPath(),
                      T.moveTo(e + u, t),
                      s > 0
                        ? (T.lineTo(l - s, t),
                          T.arcTo(l, t, l, o, s),
                          T.lineTo(l, o - s),
                          T.arcTo(l, o, e, o, s))
                        : (T.lineTo(l, t), T.lineTo(l, o)),
                      T.lineTo(e + u, o),
                      (i && R) ||
                        (u > 0
                          ? (T.arcTo(e, o, e, t, u),
                            T.lineTo(e, t + u),
                            T.arcTo(e, t, l, t, u))
                          : (T.lineTo(e, o), T.lineTo(e, t)),
                        T.closePath()));
                  },
                  V = (e) => {
                    let t = T.createLinearGradient(0, z, U, z);
                    return (t.addColorStop(0, m(e)), t.addColorStop(1, e), t);
                  },
                  B = function (e) {
                    let t =
                      arguments.length > 1 && void 0 !== arguments[1]
                        ? arguments[1]
                        : 0;
                    R &&
                      ((T.fillStyle = V(e)),
                      T.fillRect(0, z + t, U, I - 2 * t));
                  },
                  q = function (e, t) {
                    let r =
                        arguments.length > 2 && void 0 !== arguments[2]
                          ? arguments[2]
                          : 0,
                      n = arguments.length > 3 ? arguments[3] : void 0;
                    R &&
                      (T.save(),
                      (T.strokeStyle = V(e)),
                      (T.lineWidth = t),
                      n && T.setLineDash(n),
                      T.beginPath(),
                      T.moveTo(0, z + r),
                      T.lineTo(U, z + r),
                      T.moveTo(0, z + I - r),
                      T.lineTo(U, z + I - r),
                      T.stroke(),
                      T.restore());
                  };
                if (e.edge) {
                  let t =
                      ("top" === e.edge ? Math.min(n, A) : Math.max(n, A)) * S,
                    r = e.border,
                    a = 6 * k,
                    l = L * S,
                    o = C,
                    u = 0;
                  if (
                    (e.label &&
                      ((T.font = "700 ".concat(l, "px ").concat((0, s.Js)())),
                      (u = T.measureText(e.label).width),
                      (o = Math.min(C, M - h.Ss * k - u - a) - a)),
                    o > D)
                  ) {
                    let e = 2.6 * S,
                      n = 0.6 * S,
                      a = T.createLinearGradient(D, t, o, t);
                    (a.addColorStop(0, r),
                      a.addColorStop(1, "rgba(".concat(p(r), ",0.38)")),
                      T.save(),
                      (T.fillStyle = a),
                      T.beginPath(),
                      T.moveTo(D, t - e / 2),
                      T.lineTo(o, t - n / 2),
                      T.lineTo(o, t + n / 2),
                      T.lineTo(D, t + e / 2),
                      T.closePath(),
                      T.fill(),
                      R &&
                        ((T.fillStyle = V(r)), T.fillRect(0, t - e / 2, U, e)),
                      T.restore());
                  }
                  e.label &&
                    ((T.font = "700 ".concat(l, "px ").concat((0, s.Js)())),
                    (T.textAlign = "left"),
                    (T.textBaseline = "bottom"),
                    (T.fillStyle = null != (i = e.labelColor) ? i : r),
                    T.fillText(e.label, Math.max(D, o) + a, t - 3 * S),
                    (T.textBaseline = "alphabetic"));
                  continue;
                }
                if (e.glow) {
                  if (
                    ((T.fillStyle = e.fill),
                    T.fillRect(D, z, F, I),
                    B(e.fill),
                    T.save(),
                    (T.shadowColor = e.border),
                    (T.shadowBlur = 12 * S),
                    (T.strokeStyle = e.border),
                    (T.lineWidth = Math.max(1, 1.25 * k)),
                    O(D + 0.5 * k, z + 0.5 * S, F - k, I - S, 0, !0),
                    T.stroke(),
                    (T.shadowBlur = 5 * S),
                    T.stroke(),
                    T.restore(),
                    q(e.border, Math.max(1, 1.25 * k), 0.5 * S),
                    e.label)
                  ) {
                    let t = L * S;
                    ((T.font = "700 ".concat(t, "px ").concat((0, s.Js)())),
                      (T.textAlign = "right"),
                      (T.textBaseline = "middle"),
                      (T.fillStyle = null != (o = e.labelColor) ? o : e.border),
                      T.fillText(e.label, D + F - 8 * k, z + I / 2),
                      (T.textAlign = "left"),
                      (T.textBaseline = "alphabetic"));
                  }
                  continue;
                }
                if (e.clean) {
                  let t = (0, l.ir)(e.style),
                    r = p(
                      null !=
                        (c = null == (u = e.fillGradient) ? void 0 : u.left)
                        ? c
                        : e.fill,
                    ),
                    n = (e, r) => {
                      if ("off" === t.fade) return null;
                      let n = "left" === t.fade || "right" === t.fade,
                        a = "left" === t.fade || "up" === t.fade,
                        i = n && a ? D + F : D,
                        l = n ? (a ? D : D + F) : D,
                        o = n ? z : a ? z + I : z,
                        s = n || a ? z : z + I,
                        u = T.createLinearGradient(i, o, l, s);
                      return (
                        u.addColorStop(0, e),
                        u.addColorStop(Math.max(0, 1 - t.fadeSize), e),
                        u.addColorStop(1, r),
                        u
                      );
                    },
                    a = (e) => O(D, z, F, I, t.radius * k, e);
                  if (t.opacity > 0) {
                    let e = "rgba(".concat(r, ",").concat(t.opacity, ")");
                    ((T.fillStyle =
                      null != (d = n(e, "rgba(".concat(r, ",0)"))) ? d : e),
                      a(!1),
                      T.fill(),
                      B(e));
                  }
                  if (t.border) {
                    let r = e.border,
                      i = Math.max(1, t.width * k),
                      l = t.dashed ? [4 * k, 3 * k] : void 0;
                    (T.save(),
                      (T.strokeStyle = null != (g = n(r, m(r))) ? g : r),
                      (T.lineWidth = i),
                      T.setLineDash(null != l ? l : []),
                      a(!0),
                      T.stroke(),
                      T.restore(),
                      q(r, i, 0, l));
                  }
                  if (e.label && "hidden" !== t.labelPos) {
                    ((T.font = (0, s.Cl)(S, 700, E)),
                      (T.fillStyle =
                        null != (w = e.labelColor) ? w : e.border));
                    let r = D + F / 2;
                    ("center" === t.labelPos
                      ? ((T.textAlign = "center"),
                        (T.textBaseline = "middle"),
                        T.fillText(e.label, r, z + I / 2))
                      : ((T.textAlign = "center"),
                        (T.textBaseline =
                          "above" === t.labelPos ? "bottom" : "top"),
                        T.fillText(
                          e.label,
                          r,
                          "above" === t.labelPos ? z - 3 * S : z + I + 3 * S,
                        )),
                      (T.textAlign = "left"),
                      (T.textBaseline = "alphabetic"));
                  }
                  continue;
                }
                if (e.fillGradient) {
                  let t = T.createLinearGradient(D, z, C, z);
                  (t.addColorStop(0, e.fillGradient.left),
                    t.addColorStop(1, e.fillGradient.right),
                    (T.fillStyle = t));
                } else if (e.fade) {
                  let t = T.createLinearGradient(D, z, C, z);
                  (t.addColorStop(0, e.fill),
                    t.addColorStop(1, m(e.fill)),
                    (T.fillStyle = t));
                } else T.fillStyle = e.fill;
                if (
                  (T.fillRect(D, z, F, I),
                  B(
                    null != (v = null == (a = e.fillGradient) ? void 0 : a.left)
                      ? v
                      : e.fill,
                  ),
                  T.save(),
                  e.fade)
                ) {
                  let t = T.createLinearGradient(D, z, C, z);
                  (t.addColorStop(0, e.border),
                    t.addColorStop(1, m(e.border)),
                    (T.strokeStyle = t),
                    T.setLineDash([4 * k, 4 * k]));
                } else T.strokeStyle = e.border;
                if (
                  ((T.lineWidth = Math.max(1, k)),
                  T.beginPath(),
                  T.moveTo(D, z),
                  T.lineTo(C, z),
                  T.moveTo(D, z + I),
                  T.lineTo(C, z + I),
                  T.stroke(),
                  T.restore(),
                  q(
                    e.border,
                    Math.max(1, k),
                    0,
                    e.fade ? [4 * k, 4 * k] : void 0,
                  ),
                  null != e.midline)
                ) {
                  let r = t.priceToCoordinate(e.midline);
                  if (null != r) {
                    let t = r * S,
                      n = null != (b = e.labelColor) ? b : e.border;
                    if (
                      (T.save(),
                      (T.lineWidth = Math.max(1, k)),
                      T.setLineDash([4 * k, 4 * k]),
                      e.fade)
                    ) {
                      let e = T.createLinearGradient(D, t, C, t);
                      (e.addColorStop(0, n),
                        e.addColorStop(1, m(n)),
                        (T.strokeStyle = e));
                    } else T.strokeStyle = n;
                    (T.beginPath(),
                      T.moveTo(D, t),
                      T.lineTo(C, t),
                      T.stroke(),
                      R &&
                        ((T.strokeStyle = V(n)),
                        T.beginPath(),
                        T.moveTo(0, t),
                        T.lineTo(U, t),
                        T.stroke()),
                      T.restore(),
                      e.midlineLabel &&
                        ((T.font = (0, s.Cl)(S, 600, E)),
                        (T.textBaseline = "bottom"),
                        (T.fillStyle =
                          null != (y = e.labelColor) ? y : e.border),
                        T.fillText(e.midlineLabel, D + 4 * k, t - 2 * S)));
                  }
                }
                if (e.label) {
                  let t = L * S;
                  ((T.font = "700 ".concat(t, "px ").concat((0, s.Js)())),
                    (T.textBaseline = "top"),
                    (T.fillStyle = null != (x = e.labelColor) ? x : e.border),
                    T.fillText(e.label, D + 4 * k, z + 3 * S));
                }
              }
            });
        }
        constructor(e) {
          this.p = e;
        }
      }
      class w {
        zOrder() {
          return "bottom";
        }
        renderer() {
          return this._renderer;
        }
        constructor(e) {
          this._renderer = new g(e);
        }
      }
      class v {
        attached(e) {
          ((this.series = e.series), (this.chart = e.chart));
        }
        detached() {
          ((this.series = null), (this.chart = null));
        }
        updateAllViews() {}
        paneViews() {
          return [this.view];
        }
        constructor(e) {
          ((this.zones = e),
            (this.series = null),
            (this.chart = null),
            (this.view = new w(this)));
        }
      }
      var b = r(11959);
      function y(e, t, r, n, a, i, l) {
        if (!i.length) return l();
        for (let l of (e.save(), e.beginPath(), e.rect(0, 0, t, r), i)) {
          let t = l.x0 * n,
            r = l.y0 * a,
            i = (l.x1 - l.x0) * n,
            o = (l.y1 - l.y0) * a;
          i > 0 && o > 0 && e.rect(t, r, i, o);
        }
        e.clip("evenodd");
        try {
          return l();
        } finally {
          e.restore();
        }
      }
      function x(e, t) {
        return {
          useBitmapCoordinateSpace: (r) =>
            e.useBitmapCoordinateSpace((e) =>
              y(
                e.context,
                e.bitmapSize.width,
                e.bitmapSize.height,
                e.horizontalPixelRatio,
                e.verticalPixelRatio,
                t,
                () => r(e),
              ),
            ),
          useMediaCoordinateSpace: (r) =>
            e.useMediaCoordinateSpace((e) =>
              y(e.context, e.mediaSize.width, e.mediaSize.height, 1, 1, t, () =>
                r(e),
              ),
            ),
        };
      }
      class T {
        draw(e) {
          this.inner.draw(x(e, this.holes()));
        }
        drawBackground(e) {
          var t, r;
          null == (t = (r = this.inner).drawBackground) ||
            t.call(r, x(e, this.holes()));
        }
        constructor(e, t) {
          ((this.inner = e), (this.holes = t));
        }
      }
      class k {
        renderer() {
          let e = this.inner.renderer();
          return e ? new T(e, this.holes) : null;
        }
        constructor(e, t) {
          ((this.inner = e),
            (this.holes = t),
            e.zOrder && (this.zOrder = () => e.zOrder()));
        }
      }
      class S {
        attached(e) {
          var t, r;
          ((this.requestUpdate = e.requestUpdate),
            null == (t = (r = this.inner).attached) || t.call(r, e));
        }
        detached() {
          var e, t;
          ((this.requestUpdate = void 0),
            null == (e = (t = this.inner).detached) || e.call(t));
        }
        updateAllViews() {
          var e, t;
          null == (e = (t = this.inner).updateAllViews) || e.call(t);
        }
        paneViews() {
          var e, t, r;
          return (
            null !=
            (r = null == (e = (t = this.inner).paneViews) ? void 0 : e.call(t))
              ? r
              : []
          ).map((e) => new k(e, this.holes));
        }
        priceAxisViews() {
          var e, t, r;
          return null !=
            (r =
              null == (e = (t = this.inner).priceAxisViews)
                ? void 0
                : e.call(t))
            ? r
            : [];
        }
        timeAxisViews() {
          var e, t, r;
          return null !=
            (r =
              null == (e = (t = this.inner).timeAxisViews) ? void 0 : e.call(t))
            ? r
            : [];
        }
        priceAxisPaneViews() {
          var e, t, r;
          return null !=
            (r =
              null == (e = (t = this.inner).priceAxisPaneViews)
                ? void 0
                : e.call(t))
            ? r
            : [];
        }
        timeAxisPaneViews() {
          var e, t, r;
          return null !=
            (r =
              null == (e = (t = this.inner).timeAxisPaneViews)
                ? void 0
                : e.call(t))
            ? r
            : [];
        }
        autoscaleInfo(e, t) {
          var r, n, a;
          return null !=
            (a =
              null == (r = (n = this.inner).autoscaleInfo)
                ? void 0
                : r.call(n, e, t))
            ? a
            : null;
        }
        hitTest(e, t) {
          var r, n, a;
          return null !=
            (a =
              null == (r = (n = this.inner).hitTest) ? void 0 : r.call(n, e, t))
            ? a
            : null;
        }
        constructor(e, t) {
          ((this.inner = e), (this.holes = t));
        }
      }
      var M = r(62347);
      class E {
        draw(e) {
          let t = this.p.series,
            r = this.p.chart;
          t &&
            r &&
            t.data().length &&
            e.useBitmapCoordinateSpace((e) => {
              let n = e.context,
                a = e.horizontalPixelRatio,
                i = e.verticalPixelRatio,
                l = Math.max(a, i),
                o = e.bitmapSize.width / a;
              for (let e of this.p.markers)
                if (
                  ("mss" === e.kind || "bos" === e.kind) &&
                  null != e.fromTime
                ) {
                  let u = (0, f.v0)(r, t, Number(e.fromTime)),
                    c = (0, f.v0)(r, t, Number(e.time)),
                    d = t.priceToCoordinate(e.price);
                  if (
                    null != u &&
                    null != c &&
                    null != d &&
                    Number.isFinite(u) &&
                    Number.isFinite(c) &&
                    Number.isFinite(d) &&
                    c > u
                  ) {
                    let t = "bear" === e.bias ? "148,163,184" : "255,204,0",
                      r = "mss" === e.kind,
                      h = Math.round(d * i) + 0.5;
                    if (
                      (n.save(),
                      n.beginPath(),
                      n.moveTo(u * a, h),
                      n.lineTo(c * a, h),
                      (n.lineWidth = +l),
                      n.setLineDash([3 * l, 3 * l]),
                      (n.strokeStyle = "rgba("
                        .concat(t, ",")
                        .concat(r ? 0.9 : 0.62, ")")),
                      n.stroke(),
                      n.setLineDash([]),
                      e.label)
                    ) {
                      let r = ((u + c) / 2) * a;
                      ((n.font = (0, s.Cl)(l, 700, o)),
                        (n.textAlign = "center"),
                        (n.textBaseline = "bottom"),
                        (n.fillStyle = "rgba(".concat(t, ",0.95)")),
                        n.fillText(e.label, r, h - 3 * l));
                    }
                    n.restore();
                  }
                }
            });
        }
        constructor(e) {
          this.p = e;
        }
      }
      class L {
        zOrder() {
          return "top";
        }
        renderer() {
          return this._renderer;
        }
        constructor(e) {
          this._renderer = new E(e);
        }
      }
      class A {
        attached(e) {
          ((this.series = e.series), (this.chart = e.chart));
        }
        detached() {
          ((this.series = null), (this.chart = null));
        }
        updateAllViews() {}
        paneViews() {
          return [this.view];
        }
        constructor(e) {
          ((this.markers = e),
            (this.series = null),
            (this.chart = null),
            (this.view = new L(this)));
        }
      }
      let N = "148,163,184",
        P = "234,179,8",
        R = (e, t) =>
          "rgba(".concat(e, ",").concat(Math.round(0.7 * t * 1e3) / 1e3, ")");
      class C {
        draw(e) {
          let t = this.p.series,
            r = this.p.spec;
          if (!t || !r || !(r.high > r.low)) return;
          let n = this.p.chart;
          e.useMediaCoordinateSpace((e) => {
            let a = e.context,
              { width: i, height: l } = e.mediaSize,
              o = null != r.from && n ? (0, f.v0)(n, t, r.from) : null,
              s = null != o && Number.isFinite(o),
              u = s ? Math.max(0, Math.min(o, i - 2)) : 0,
              c = s && o < 0,
              d = c ? Math.min(34, i / 3) : 0,
              h = (e, t) => {
                if (!c) return R(e, t);
                let r = a.createLinearGradient(0, 0, d, 0);
                return (
                  r.addColorStop(0, R(e, 0)),
                  r.addColorStop(1, R(e, t)),
                  r
                );
              },
              p = t.priceToCoordinate(r.high),
              m = t.priceToCoordinate(r.low),
              g = t.priceToCoordinate(r.equilibrium);
            if (
              null == p ||
              null == m ||
              null == g ||
              !Number.isFinite(p) ||
              !Number.isFinite(m) ||
              !Number.isFinite(g) ||
              m < 0 ||
              p > l
            )
              return;
            a.save();
            let w = Math.round(p) + 0.5,
              v = Math.round(m) + 0.5,
              b = null != r.highFrom && n ? (0, f.v0)(n, t, r.highFrom) : null,
              y = null != r.lowFrom && n ? (0, f.v0)(n, t, r.lowFrom) : null,
              x = null != b && Number.isFinite(b) ? b : u,
              T = null != y && Number.isFinite(y) ? y : u,
              k = (e) => (m === p ? x : x + ((e - p) * (T - x)) / (m - p));
            if (
              (a.beginPath(),
              a.moveTo(x, w),
              a.lineTo(i, w),
              a.lineTo(i, v),
              a.lineTo(T, v),
              a.closePath(),
              (a.fillStyle = h(N, 0.06)),
              a.fill(),
              r.ote)
            ) {
              let e = t.priceToCoordinate(r.ote.high),
                n = t.priceToCoordinate(r.ote.low);
              if (
                null != e &&
                null != n &&
                Number.isFinite(e) &&
                Number.isFinite(n)
              ) {
                let t = Math.round(Math.min(e, n)) + 0.5,
                  r = Math.round(Math.max(e, n)) + 0.5;
                (a.beginPath(),
                  a.moveTo(k(t), t),
                  a.lineTo(i, t),
                  a.lineTo(i, r),
                  a.lineTo(k(r), r),
                  a.closePath(),
                  (a.fillStyle = h(P, 0.1)),
                  a.fill(),
                  (a.strokeStyle = h(P, 0.35)),
                  (a.lineWidth = 1),
                  a.setLineDash([3, 3]),
                  a.beginPath(),
                  a.moveTo(k(t), t),
                  a.lineTo(i, t),
                  a.moveTo(k(r), r),
                  a.lineTo(i, r),
                  a.stroke(),
                  a.setLineDash([]));
              }
            }
            ((a.lineWidth = 1),
              a.setLineDash([]),
              (a.strokeStyle = h(N, 0.42)),
              a.beginPath(),
              a.moveTo(x, w),
              a.lineTo(i, w),
              a.moveTo(T, v),
              a.lineTo(i, v),
              a.stroke(),
              (a.strokeStyle = R(N, 0.5)),
              a.beginPath(),
              a.moveTo(x, w),
              a.lineTo(T, v),
              a.stroke());
            let S = Math.round(g) + 0.5;
            ((a.strokeStyle = h(N, 0.6)),
              a.setLineDash([4, 4]),
              a.beginPath(),
              a.moveTo(k(S), S),
              a.lineTo(i, S),
              a.stroke(),
              a.setLineDash([]));
            let M = (e, r, l) => {
              if (null == e || !n) return;
              let o = (0, f.v0)(n, t, e);
              if (null == o || !Number.isFinite(o) || o < u - 1 || o > i)
                return;
              let s = Math.round(r) + 0.5,
                c = l ? s - 1.5 : s + 1.5,
                d = l ? c - 7 : c + 7;
              (a.beginPath(),
                a.moveTo(o, c),
                a.lineTo(o - 4.5, d),
                a.lineTo(o + 4.5, d),
                a.closePath(),
                (a.fillStyle = R(N, 1)),
                a.fill());
            };
            (M(r.highFrom, p, !0), M(r.lowFrom, m, !1), a.restore());
          });
        }
        constructor(e) {
          this.p = e;
        }
      }
      class U {
        zOrder() {
          return "bottom";
        }
        renderer() {
          return this._r;
        }
        constructor(e) {
          this._r = new C(e);
        }
      }
      class D {
        attached(e) {
          ((this.series = e.series), (this.chart = e.chart));
        }
        detached() {
          ((this.series = null), (this.chart = null));
        }
        updateAllViews() {}
        paneViews() {
          return this._views;
        }
        update(e) {
          var t;
          ((this.spec = e), null == (t = this.chart) || t.applyOptions({}));
        }
        constructor(e) {
          ((this.spec = e),
            (this.series = null),
            (this.chart = null),
            (this._views = [new U(this)]));
        }
      }
      var z = r(57047);
      class I {
        draw(e) {
          let t = this.p.chart;
          if (!t || null == this.p.time) return;
          let r = t.timeScale().timeToCoordinate(this.p.time);
          null != r &&
            e.useBitmapCoordinateSpace((e) => {
              var t;
              let n = e.context,
                a = e.horizontalPixelRatio,
                i = r * a;
              (n.save(),
                (n.strokeStyle =
                  null != (t = this.p.color) ? t : (0, z.gG)().now),
                (n.lineWidth = Math.max(1, a)),
                n.setLineDash([4 * a, 4 * a]),
                n.beginPath(),
                n.moveTo(i, 0),
                n.lineTo(i, e.bitmapSize.height),
                n.stroke(),
                n.restore());
            });
        }
        constructor(e) {
          this.p = e;
        }
      }
      class F {
        zOrder() {
          return "bottom";
        }
        renderer() {
          return this._renderer;
        }
        constructor(e) {
          this._renderer = new I(e);
        }
      }
      class O {
        setTime(e) {
          this.time = e;
        }
        attached(e) {
          ((this.series = e.series), (this.chart = e.chart));
        }
        detached() {
          ((this.series = null), (this.chart = null));
        }
        updateAllViews() {}
        paneViews() {
          return [this.view];
        }
        constructor(e, t = null) {
          ((this.time = e),
            (this.color = t),
            (this.series = null),
            (this.chart = null),
            (this.view = new F(this)));
        }
      }
      var V = r(85269),
        B = r.n(V),
        q = r(1816),
        _ = r(57330);
      function Y(e) {
        let { size: t = 140, className: r } = e,
          a = (0, q.kj)(_.Lr);
        return (0, n.jsxs)("svg", {
          className: (0, o.cn)(B().logo, r),
          style: { width: t },
          viewBox: "0 0 1774 887",
          xmlns: "http://www.w3.org/2000/svg",
          role: "status",
          "aria-label": a("loading"),
          children: [
            (0, n.jsx)("path", {
              className: "".concat(B().draw, " ").concat(B().outer),
              d: "M772 185 L711 266 L969 266 L1096 442 L969 617 L711 618 L772 699 L1009 699 L1193 441 L1014 185 Z",
            }),
            (0, n.jsx)("path", {
              className: "".concat(B().draw, " ").concat(B().top),
              d: "M647 345 L890 345 L830 413 L596 413 Z",
            }),
            (0, n.jsx)("path", {
              className: "".concat(B().draw, " ").concat(B().bottom),
              d: "M596 470 L829 469 L890 538 L647 538 Z",
            }),
            (0, n.jsx)("circle", {
              className: "".concat(B().draw, " ").concat(B().dot),
              cx: "957",
              cy: "442",
              r: "42",
            }),
          ],
        });
      }
      var j = r(44941),
        G = r(18295),
        X = r(63618),
        W = r(68926),
        H = r(33044),
        Z = r(26549);
      function J(e, t) {
        return t && t.time === e.time
          ? {
              ...t,
              high: Math.max(t.high, e.high),
              low: Math.min(t.low, e.low),
              close: e.close,
            }
          : {
              time: e.time,
              open: e.open,
              high: e.high,
              low: e.low,
              close: e.close,
              volume: 0,
              provisional: !0,
            };
      }
      function K(e, t, r) {
        if (r >= 1) return { ...t };
        let n =
          e.close +
          (t.close - e.close) *
            (1 - Math.pow(1 - Math.min(1, Math.max(0, r)), 3));
        return {
          open: t.open,
          high: Math.max(e.high, n),
          low: Math.min(e.low, n),
          close: n,
        };
      }
      var Q = r(13358);
      let $ = -1 / 0,
        ee = 1 / 0;
      function et(e, t, r) {
        if (!e) return;
        let n = Date.parse(e);
        if (!Number.isFinite(n) || !(r >= t) || r - t > 4e3) return;
        let a = n - r,
          i = n + 999 - t,
          l = Math.max($, a),
          o = Math.min(ee, i);
        l > o ? (($ = a), (ee = i)) : (($ = l), (ee = o));
      }
      function er() {
        return (
          Date.now() +
          (!Number.isFinite($) || !Number.isFinite(ee) || ($ <= 0 && 0 <= ee)
            ? 0
            : Math.round(($ + ee) / 2))
        );
      }
      class en {
        draw(e) {
          var t;
          let r = this.p.series;
          if (!r) return;
          let n = r.dataByIndex(Number.MAX_SAFE_INTEGER, -1);
          if (!n || "number" != typeof n.close) return;
          let a = r.priceToCoordinate(n.close);
          if (null == a) return;
          let i = this.p.source.countdown(),
            l = 16 + 11 * !!i + 3,
            o = Math.round(a - 3 - 6.5);
          for (let e of this.p.avoid) {
            let t = r.priceToCoordinate(e);
            if (null != t && t + 11 > o && t - 11 < o + l) return;
          }
          let u = (0, z.gG)(),
            c = (null != (t = n.open) ? t : n.close) <= n.close ? u.up : u.down,
            d = (function (e) {
              let t = /^#?([0-9a-f]{6})$/i.exec(e.trim());
              if (!t) return "#ffffff";
              let r = parseInt(t[1], 16);
              return (0.299 * ((r >> 16) & 255) +
                0.587 * ((r >> 8) & 255) +
                0.114 * (255 & r)) /
                255 >
                0.6
                ? "#0b0b0c"
                : "#ffffff";
            })(c),
            h = (0, s.Js)();
          (e.useBitmapCoordinateSpace((e) => {
            let { context: t, bitmapSize: r, verticalPixelRatio: n } = e,
              a = r.width,
              i = r.height,
              s = Math.max(0, Math.round(o * n)),
              u = Math.min(i, Math.round((o + l) * n)),
              c = Math.round(16 * n),
              d = (e, r) => {
                let n = r < 0 ? Math.max(0, e - c) : e,
                  l = r < 0 ? e - n : Math.min(i, e + c) - e;
                if (l <= 0 || a <= 0) return;
                let o = t.getImageData(0, n, a, l).data,
                  s = (e) => {
                    for (
                      let t = e * a * 4 + 3, r = (e + 1) * a * 4;
                      t < r;
                      t += 4
                    )
                      if (o[t] > 24) return !0;
                    return !1;
                  },
                  u = 0;
                for (; u < l && s(r < 0 ? l - 1 - u : u);) u++;
                u > 0 && t.clearRect(0, r < 0 ? e - u : e, a, u);
              };
            (d(s, -1), d(u, 1));
          }),
            e.useMediaCoordinateSpace((e) => {
              let { context: t, mediaSize: r } = e,
                a = r.width - 1;
              (t.save(),
                (t.fillStyle = c),
                t.beginPath(),
                "function" == typeof t.roundRect
                  ? t.roundRect(0, o, a, l, 2)
                  : t.rect(0, o, a, l),
                t.fill(),
                (t.textBaseline = "middle"),
                (t.textAlign = "left"),
                (t.fillStyle = d),
                (t.font = "600 ".concat(10.5, "px ").concat(h)),
                t.fillText(this.p.source.format(n.close), 6, o + 3 + 6.5),
                i &&
                  ((t.globalAlpha = 0.82),
                  (t.font = "500 ".concat(9.5, "px ").concat(h)),
                  t.fillText(i, 6, o + 3 + 13 + 5.5)),
                t.restore());
            }));
        }
        constructor(e) {
          this.p = e;
        }
      }
      class ea {
        attached(e) {
          let { series: t, requestUpdate: r } = e;
          ((this.series = t), (this.requestUpdate = r));
        }
        detached() {
          ((this.series = null), (this.requestUpdate = null));
        }
        updateAllViews() {}
        priceAxisPaneViews() {
          return this.enabled ? [this.view] : [];
        }
        setEnabled(e) {
          var t;
          this.enabled !== e &&
            ((this.enabled = e),
            null == (t = this.requestUpdate) || t.call(this));
        }
        setAvoid(e) {
          var t;
          ((this.avoid = e.filter((e) => Number.isFinite(e))),
            null == (t = this.requestUpdate) || t.call(this));
        }
        tick() {
          var e;
          null == (e = this.requestUpdate) || e.call(this);
        }
        constructor(e) {
          ((this.source = e),
            (this.series = null),
            (this.avoid = []),
            (this.requestUpdate = null),
            (this.enabled = !1));
          let t = new en(this);
          this.view = { zOrder: () => "normal", renderer: () => t };
        }
      }
      var ei = r(93059),
        el = r(29711);
      let eo = {
        sl: "#bd4444",
        entry: "#777777",
        tp: "#489e53",
        ink: "#e8e8e8",
      };
      var es = r(78350),
        eu = r(91053);
      let ec = {
        tp: { faintLine: "rgba(46,189,133,0.55)" },
        entry: { faintLine: "rgba(250,202,21,0.55)" },
        sl: { faintLine: "rgba(246,70,93,0.55)" },
      };
      class ed {
        draw(e) {
          let t = this.p.series,
            r = this.p.chart;
          if (!t || !r || 0 === this.p.pills.length) return;
          let n = r.timeScale(),
            a = this.p.centerTime;
          e.useMediaCoordinateSpace((e) => {
            let r = e.context,
              i = e.mediaSize.width,
              l = e.mediaSize.height,
              o = null != a ? n.timeToCoordinate(a) : null,
              s = null != o ? Math.round(o) : Math.round(i / 2);
            for (let e of (r.save(),
            (r.lineWidth = 1),
            r.setLineDash([5, 4]),
            this.p.pills)) {
              let n = t.priceToCoordinate(e.price);
              if (null == n) continue;
              let a = Math.round(n) + 0.5;
              ((r.strokeStyle = ec[e.kind].faintLine),
                r.beginPath(),
                r.moveTo(0, a),
                r.lineTo(s, a),
                r.stroke());
            }
            (r.restore(),
              r.save(),
              (r.lineWidth = 1),
              r.setLineDash([5, 4]),
              (r.strokeStyle = "rgba(115,120,130,0.55)"),
              r.beginPath(),
              r.moveTo(s + 0.5, 0),
              r.lineTo(s + 0.5, l - 6),
              r.stroke(),
              r.restore());
          });
        }
        constructor(e) {
          this.p = e;
        }
      }
      class eh {
        zOrder() {
          return "top";
        }
        renderer() {
          return this._renderer;
        }
        constructor(e) {
          this._renderer = new ed(e);
        }
      }
      class ef {
        attached(e) {
          ((this.series = e.series), (this.chart = e.chart));
        }
        detached() {
          ((this.series = null), (this.chart = null));
        }
        updateAllViews() {}
        paneViews() {
          return [this.view];
        }
        autoscaleInfo() {
          if (0 === this.pills.length) return null;
          let e = 1 / 0,
            t = -1 / 0;
          for (let r of this.pills)
            Number.isFinite(r.price) &&
              ((e = Math.min(e, r.price)), (t = Math.max(t, r.price)));
          return Number.isFinite(e) && Number.isFinite(t)
            ? { priceRange: { minValue: e, maxValue: t } }
            : null;
        }
        constructor(e, t) {
          ((this.pills = e),
            (this.centerTime = t),
            (this.series = null),
            (this.chart = null),
            (this.view = new eh(this)));
        }
      }
      function ep(e, t) {
        let r = t.time;
        null != r &&
          em(e, {
            time: r,
            open: t.open,
            high: t.high,
            low: t.low,
            close: t.close,
          });
      }
      function em(e, t) {
        let r = e.data(),
          n = r.length ? r[r.length - 1].time : -1 / 0;
        t.time < n || e.update(t);
      }
      function eg(e) {
        let t = arguments.length > 1 && void 0 !== arguments[1] && arguments[1];
        return t ? 4 : "1D" === e ? 13 : "4H" === e ? 11 : 10;
      }
      let ew = (e) => String(e).padStart(2, "0"),
        ev = "America/New_York",
        eb = new Intl.DateTimeFormat("en-US", {
          timeZone: ev,
          year: "numeric",
          month: "short",
          day: "numeric",
          hour: "2-digit",
          minute: "2-digit",
          hour12: !1,
        });
      function ey(e) {
        let t = {};
        for (let r of eb.formatToParts(new Date(1e3 * e))) t[r.type] = r.value;
        let r = parseInt(t.hour, 10);
        return (
          24 === r && (r = 0),
          {
            month: t.month,
            day: t.day,
            hour: r,
            minute: parseInt(t.minute, 10),
          }
        );
      }
      function ex(e) {
        let t = ey(e);
        return 0 === t.hour && 0 === t.minute
          ? "".concat(t.day, " ").concat(t.month)
          : "".concat(ew(t.hour), ":").concat(ew(t.minute));
      }
      function eT(e) {
        let t = ey(e);
        return ""
          .concat(t.day, " ")
          .concat(t.month, " ")
          .concat(ew(t.hour), ":")
          .concat(ew(t.minute), " ET");
      }
      let ek = new Intl.DateTimeFormat("en-US", {
          timeZone: "UTC",
          year: "numeric",
          month: "short",
          day: "numeric",
        }),
        eS = new Intl.DateTimeFormat("en-US", {
          timeZone: ev,
          year: "numeric",
          month: "short",
          day: "numeric",
        });
      function eM(e, t) {
        let r = {};
        for (let n of null != t
          ? ek.formatToParts(new Date((e + t) * 1e3))
          : eS.formatToParts(new Date((e + 25200) * 1e3)))
          r[n.type] = n.value;
        return { day: r.day, month: r.month, year: r.year };
      }
      let eE = "unified",
        eL = "#22c55e",
        eA = "#ef4444",
        eN = "#f59e0b",
        eP = () => {
          let e = (0, z.gG)(),
            t = e.entry,
            r = e.light ? "#ffffff" : "#080808";
          return {
            entry: {
              line: t,
              accent: t,
              text: t,
              valueText: r,
              fillAlpha: 1,
              dotted: !0,
            },
            sl: {
              line: eA,
              accent: eA,
              text: eA,
              valueText: "#ffffff",
              fillAlpha: 1,
            },
            be: {
              line: eN,
              accent: eN,
              text: eN,
              valueText: "#0b0b0b",
              fillAlpha: 1,
            },
            tp: {
              line: eL,
              accent: eL,
              text: eL,
              valueText: "#ffffff",
              fillAlpha: 1,
            },
            key: { line: t, accent: t, text: t, valueText: r, fillAlpha: 1 },
            neutral: {
              line: t,
              accent: t,
              text: t,
              valueText: r,
              fillAlpha: 1,
            },
          };
        },
        eR = {
          tp: { color: "#2EBD85", textColor: "#FFFFFF" },
          entry: { color: "#FACA15", textColor: "#080808" },
          sl: { color: "#F6465D", textColor: "#FFFFFF" },
        },
        eC = new Map(),
        eU = new Map(),
        eD = (0, l.$E)(l.ny.ob),
        ez = (0, l.$E)(l.ny.fvg),
        eI = (e, t) => {
          let r = (0, l.ir)(t),
            n = "fvg" === e.type ? r.colorFvg : r.colorOb;
          return n
            ? (0, l.$E)(n)
            : ((e) => ("fvg" === e ? ez : "zone" === e ? "148,163,184" : eD))(
                e.type,
              );
        },
        eF = function (e, t) {
          var r, n, a;
          let i =
              arguments.length > 2 && void 0 !== arguments[2] && arguments[2],
            o = (0, l.ir)(t),
            s = eI(e, t),
            u = "edge" === (0, l.ir)(t).shape,
            c = u ? ("bull" === e.bias ? "top" : "bottom") : void 0;
          return i
            ? {
                style: o,
                top: e.top,
                bottom: e.bottom,
                time: null != (r = e.time) ? r : 0,
                fill: "rgba(".concat(s, ",0)"),
                border: "rgba(".concat(s, ",0.42)"),
                label: e.label,
                labelColor: "rgba(".concat(s, ",0.5)"),
                clean: !u,
                edge: c,
              }
            : {
                style: t,
                top: e.top,
                bottom: e.bottom,
                time: null != (n = e.time) ? n : 0,
                fill: "rgba(".concat(s, ",0.30)"),
                border: "rgba(".concat(s, ",0.95)"),
                fillGradient: {
                  left: "rgba(".concat(s, ",0.30)"),
                  right: "rgba(".concat(s, ",0.02)"),
                },
                label: e.primary
                  ? e.label
                    ? "ENTRY \xb7 ".concat(e.label)
                    : "ENTRY"
                  : e.label,
                labelColor:
                  null != (a = o.labelColor) ? a : "rgba(".concat(s, ",0.95)"),
                clean: !u,
                edge: c,
              };
        };
      function eO(e) {
        var t, r, l, p, m, g, w;
        let {
            symbol: y,
            timeframe: x,
            height: T = 360,
            pollMs: k,
            overlay: E = null,
            showVolume: L = !0,
            onMeta: N,
            onCandles: P,
            onApi: R,
            drawings: C = null,
            drawingsAnimate: U = !1,
            selectedDrawingId: I = null,
            clipLastN: F = 0,
            clipAfterTime: V = 0,
            fakeLive: B = null,
            zoneStyle: _,
            livePrice: $ = !1,
            marketMap: ee = !1,
            marketMapReveal: en = "none",
            onMarketMap: ec,
            topRoom: ed = 0.12,
          } = e,
          eh = (0, q.kj)(ei.Q),
          ev = (0, q.ZL)(),
          eb = a.useRef(R);
        eb.current = R;
        let ek = a.useRef(C);
        ek.current = C;
        let eS = a.useRef(I);
        eS.current = I;
        let eL = a.useRef(null);
        a.useEffect(() => {
          var e;
          null == (e = eL.current) || e.setSelected(null != I ? I : null);
        }, [I]);
        let eA =
            null != k
              ? k
              : "1D" === x
                ? 9e5
                : "4H" === x
                  ? 3e5
                  : "1H" === x
                    ? 12e4
                    : 4e3,
          eN = a.useRef(0),
          eD = a.useRef(0),
          ez = a.useRef(null),
          eO = a.useRef(null),
          eV = a.useRef(null),
          eB = a.useRef(null),
          eq = a.useRef(null),
          e_ = a.useRef(null),
          eY = a.useRef(null),
          ej = a.useRef(null),
          eG = a.useRef(null),
          eX = a.useRef(null),
          eW = a.useRef(null),
          eH = a.useRef(null),
          eZ = a.useRef(null),
          eJ = a.useRef(null),
          eK = a.useRef(null),
          eQ = a.useRef(new Map()),
          e$ = a.useRef(new Set()),
          e0 = a.useRef(new Set()),
          e1 = a.useRef(0),
          e2 = a.useCallback((e) => {
            let t = performance.now(),
              r = [];
            for (let [n, a] of eQ.current) {
              if (!n.startsWith(e)) continue;
              let i = (function (e, t) {
                if (e.dur <= 0) return 1;
                let r = (t - e.start) / e.dur;
                return r >= 1 ? 1 : r <= 0 ? 0 : (0, b.rn)(r);
              })(a, t);
              if (i >= 1) {
                eQ.current.delete(n);
                continue;
              }
              let l = a.box();
              if (!l) continue;
              let o = (function (e, t, r) {
                if (r >= 1) return null;
                let n = e.x1 - e.x0,
                  a = e.y1 - e.y0;
                switch (t) {
                  case "ltr":
                    return { x0: e.x0 + n * r, x1: e.x1, y0: e.y0, y1: e.y1 };
                  case "rtl":
                    return { x0: e.x0, x1: e.x1 - n * r, y0: e.y0, y1: e.y1 };
                  case "ttb":
                    return { x0: e.x0, x1: e.x1, y0: e.y0 + a * r, y1: e.y1 };
                }
              })(l, a.dir, i);
              o && r.push(o);
            }
            return r;
          }, []),
          e5 = a.useCallback(() => {
            if (((e1.current = 0), eQ.current.size)) {
              for (let e of e0.current)
                e.requestUpdate ? e.requestUpdate() : e0.current.delete(e);
              e1.current = requestAnimationFrame(e5);
            }
          }, []),
          e4 = a.useCallback(
            (e, t, r, n, a) => {
              let i = e$.current;
              if (t && !i.has(e)) {
                var l, o;
                let t =
                  null == (l = (o = window).matchMedia)
                    ? void 0
                    : l.call(o, "(prefers-reduced-motion: reduce)").matches;
                (eQ.current.set(e, {
                  start: performance.now(),
                  dur: t ? 0 : n,
                  dir: r,
                  box: a,
                }),
                  e1.current || (e1.current = requestAnimationFrame(e5)));
              }
              i.add(e);
            },
            [e5],
          ),
          e3 = a.useCallback(
            (e, t) => {
              let r = new S(e, () => e2(t));
              return (e0.current.add(r), r);
            },
            [e2],
          ),
          e6 = a.useCallback(() => {
            let e = eO.current,
              t = eV.current;
            if (!e || !t) return null;
            let r = e.timeScale().width();
            return {
              W: r,
              H: e.paneSize().height,
              X: (r) => (0, f.v0)(e, t, r),
              Y: (e) => {
                let r = t.priceToCoordinate(e);
                return null != r && Number.isFinite(r) ? r : null;
              },
            };
          }, []);
        (a.useEffect(
          () => () => {
            e1.current && cancelAnimationFrame(e1.current);
          },
          [],
        ),
          a.useEffect(() => {
            var e;
            if (
              (null == (e = eL.current) || e.setDrawings(null != C ? C : []),
              !(null == C ? void 0 : C.length))
            ) {
              for (let e of [...e$.current])
                e.startsWith("d:") && e$.current.delete(e);
              return;
            }
            for (let e of C)
              e4(
                "d:".concat(e.id),
                U,
                "hline" === e.kind
                  ? null != e.from
                    ? "ltr"
                    : "rtl"
                  : "mark" === e.kind || "text" === e.kind || "note" === e.kind
                    ? "ttb"
                    : "ltr",
                (function (e) {
                  switch (e.kind) {
                    case "rect":
                    case "pd":
                    case "rr":
                    case "circle":
                      return 850;
                    case "mark":
                    case "text":
                    case "note":
                      return 320;
                    default:
                      return 650;
                  }
                })(e),
                () => {
                  let t = e6();
                  return t
                    ? (function (e, t) {
                        let r = (e, r) => {
                            let n = t.X(e),
                              a = t.Y(r);
                            return null == n || null == a
                              ? null
                              : { x: n, y: a };
                          },
                          n = (e) => {
                            let t = e.filter((e) => !!e);
                            if (!t.length) return null;
                            let r = t.map((e) => e.x),
                              n = t.map((e) => e.y);
                            return {
                              x0: Math.min(...r) - 22,
                              x1: Math.max(...r) + 22,
                              y0: Math.min(...n) - 22,
                              y1: Math.max(...n) + 22,
                            };
                          };
                        switch (e.kind) {
                          case "hline": {
                            var a;
                            let r = t.Y(e.price);
                            if (null == r) return null;
                            return {
                              x0: Math.max(
                                0,
                                null != e.from && null != (a = t.X(e.from))
                                  ? a
                                  : 0,
                              ),
                              x1: t.W,
                              y0: r - 22,
                              y1: r + 22,
                            };
                          }
                          case "line": {
                            let a = n([
                              r(e.a.time, e.a.price),
                              r(e.b.time, e.b.price),
                            ]);
                            if (!a) return null;
                            return (
                              e.extendLeft && (a.x0 = 0),
                              e.extendRight && (a.x1 = t.W),
                              a
                            );
                          }
                          case "labelLine":
                          case "rect":
                          case "circle":
                            return n([
                              r(e.a.time, e.a.price),
                              r(e.b.time, e.b.price),
                            ]);
                          case "pd":
                            return n([r(e.from, e.high), r(e.to, e.low)]);
                          case "rr":
                            return n([
                              r(e.from, Math.max(e.entry, e.stop, e.target)),
                              r(e.to, Math.min(e.entry, e.stop, e.target)),
                            ]);
                          case "arrow":
                            return n(e.points.map((e) => r(e.time, e.price)));
                          case "mark":
                          case "text":
                          case "note": {
                            let t = r(e.at.time, e.at.price);
                            return t
                              ? {
                                  x0: t.x - 80,
                                  x1: t.x + 200,
                                  y0: t.y - 60,
                                  y1: t.y + 80,
                                }
                              : null;
                          }
                          default:
                            return null;
                        }
                      })(e, t)
                    : null;
                },
              );
          }, [C, U, e4, e6]));
        let e8 = a.useRef(null),
          e9 = a.useRef([]),
          e7 = a.useRef(null),
          te = a.useRef(null),
          tt = a.useRef(!1),
          tr = a.useRef(y);
        tr.current = y;
        let tn = a.useRef(x);
        tn.current = x;
        let ta = a.useRef(null),
          ti = a.useRef(!1),
          tl = a.useCallback(() => {
            var e, t;
            (null == (e = te.current) || e.setEnabled(tt.current),
              null == (t = eV.current) ||
                t.applyOptions({
                  lastValueVisible: !tt.current && !ti.current,
                }));
          }, []),
          to = a.useRef(null),
          ts = a.useRef(""),
          tu = a.useRef(null),
          tc = a.useRef(null),
          td = a.useRef([]),
          th = a.useRef(ee);
        th.current = ee;
        let tf = a.useRef(en);
        tf.current = en;
        let tp = a.useRef(ec);
        tp.current = ec;
        let tm = a.useRef(0),
          tg = a.useCallback(
            (e) => {
              let t = to.current,
                r = "".concat(x, ":").concat(e);
              if (!t || !e || ts.current === r) return;
              ts.current = r;
              let n = Math.max(60, 60 * ((0, Z.rE)(x).minutes || 15));
              t.setData(
                (function (e, t, r, n) {
                  let a = [];
                  if (!Number.isFinite(e) || e <= 0 || t <= 0) return a;
                  let i = e,
                    l = 10600;
                  for (let e = 0; e < l && a.length < r; e++)
                    n(1e3 * (i += t)) || a.push(i);
                  return a;
                })(e, n, 240, (e) => (0, u.cY)(y, e / 1e3, n)).map((e) => ({
                  time: e,
                })),
              );
            },
            [x, y],
          ),
          tw = a.useRef(E);
        tw.current = E;
        let tv = a.useRef(N),
          tb = a.useRef(P),
          ty = a.useRef(!1),
          tx = a.useRef(!1),
          tT = a.useRef(null),
          tk = a.useRef([]),
          tS = a.useRef([]),
          tM = a.useCallback(() => {
            let e = eV.current;
            if (!e) return;
            let t = tU.current,
              r = t[t.length - 1];
            if (!r) return;
            for (let t of tk.current) ep(e, t);
            let n = tT.current;
            n && (n.time < r.time || ep(e, { ...n.bar, time: n.time }));
          }, []),
          tE = a.useRef(-1),
          tL = a.useRef(0),
          tA = a.useRef(-1),
          tN = a.useRef(!1),
          tP = a.useRef(!1),
          tR = a.useRef(0),
          tC = a.useRef({ time: 0, sig: "" }),
          tU = a.useRef([]),
          tD = a.useRef(null),
          tz = a.useRef(!1),
          tI = a.useRef(!1),
          tF = a.useRef(null),
          tO = a.useRef(0),
          tV = a.useCallback(() => {
            (tO.current && cancelAnimationFrame(tO.current), (tO.current = 0));
          }, []);
        (a.useEffect(() => {
          var e;
          null == (e = tc.current) || e.setEnabled(ee);
        }, [ee]),
          a.useEffect(() => {
            var e;
            null == (e = tc.current) || e.setReveal(en);
          }, [en]),
          (tv.current = N),
          (tb.current = P));
        let [tB, tq] = a.useState(!0),
          [t_, tY] = a.useState(!1),
          [tj, tG] = a.useState(null),
          [tX, tW] = a.useState(!1),
          tH = a.useRef(!1),
          [tZ, tJ] = a.useState(null),
          tK = a.useRef([]),
          [tQ, t$] = a.useState([]),
          t0 = "1" === new URLSearchParams(window.location.search).get("debug"),
          t1 = (0, u.Xv)(y),
          t2 = a.useCallback(() => {
            let e = eV.current;
            e && e.setMarkers([]);
          }, []),
          t5 = a.useCallback(() => {
            var e, t, r;
            let n = null == (e = eO.current) ? void 0 : e.timeScale();
            if (!n) return;
            let a = tm.current;
            if (a <= 6) return void n.scrollToPosition(0, !1);
            let i = !!(null == (t = tw.current) ? void 0 : t.beginnerPills),
              l = i
                ? "1D" === x
                  ? 90
                  : "4H" === x
                    ? 130
                    : 150
                : "1D" === x
                  ? 70
                  : "4H" === x
                    ? 90
                    : 110,
              o = "1D" === x ? 44 : "4H" === x ? 52 : 60,
              s = Math.min(tH.current && !i ? o : l, a - 1),
              u = i
                ? 40
                : (null == (r = tw.current) ? void 0 : r.agentTrade)
                  ? eu.fE + 2
                  : es.nv + 3,
              c = a - 1;
            n.setVisibleLogicalRange({ from: Math.max(0, c - s), to: c + u });
          }, [x]);
        (a.useEffect(() => {
          var e, t, r;
          let n = ez.current;
          if (!n) return;
          let a = (0, z.gG)(),
            l = (0, i.R9)(n, {
              layout: {
                background: { type: i.mE.Solid, color: "transparent" },
                textColor: a.text,
                fontFamily: (0, s.Js)(),
                fontSize: 9,
                attributionLogo: !1,
              },
              localization: {
                timeFormatter: (e) =>
                  "1D" === tn.current
                    ? (function (e, t) {
                        let r = eM(e, t);
                        return ""
                          .concat(r.day, " ")
                          .concat(r.month, " ")
                          .concat(r.year);
                      })(e, ta.current)
                    : eT(e),
                priceFormatter: (e) => (0, o.$g)(e, (0, o.L4)(y)),
              },
              grid: {
                vertLines: { visible: !1 },
                horzLines: { color: a.grid },
              },
              crosshair: {
                mode: i._q.Normal,
                vertLine: {
                  color: a.cross,
                  labelBackgroundColor: a.crossLabel,
                  width: 1,
                },
                horzLine: {
                  color: a.cross,
                  labelBackgroundColor: a.crossLabel,
                },
              },
              rightPriceScale: {
                borderVisible: !1,
                scaleMargins: { top: ed, bottom: L ? 0.04 : 0.1 },
                minimumWidth: 54,
              },
              timeScale: {
                borderVisible: !1,
                timeVisible: !0,
                secondsVisible: !1,
                barSpacing: eg(x, !!(null == E ? void 0 : E.beginnerPills)),
                rightOffset: (0, h.um)(eE),
                shiftVisibleRangeOnNewBar: !1,
                minBarSpacing: 1,
                fixRightEdge: !1,
                fixLeftEdge: !1,
                tickMarkFormatter: (e, t) =>
                  (function (e, t, r, n) {
                    if ("1D" === r) {
                      let r = eM(e, n);
                      return 0 === t ? r.year : 1 === t ? r.month : r.day;
                    }
                    if (null != n) {
                      if (0 === t) return eM(e, n).year;
                      if (t <= 2 || (((e + n) % 86400) + 86400) % 86400 == 0) {
                        let t = eM(e, n);
                        return "".concat(t.day, " ").concat(t.month);
                      }
                      let r = ey(e);
                      return "".concat(ew(r.hour), ":").concat(ew(r.minute));
                    }
                    return ex(e);
                  })(e, t, tn.current, ta.current),
              },
              handleScroll: {
                mouseWheel: !0,
                pressedMouseMove: !0,
                horzTouchDrag: !0,
                vertTouchDrag: !0,
              },
              handleScale: {
                mouseWheel: !0,
                pinch: !0,
                axisPressedMouseMove: { time: !0, price: !0 },
              },
              height: T,
            }),
            c = l.addCandlestickSeries({
              upColor: a.up,
              downColor: a.down,
              borderUpColor: a.up,
              borderDownColor: a.down,
              wickUpColor: a.upWick,
              wickDownColor: a.downWick,
              lastValueVisible: !0,
              priceLineVisible: !0,
              priceLineWidth: 1,
              priceLineStyle: i.Sc.Dashed,
              priceLineColor: a.priceLine,
              priceFormat: {
                type: "price",
                precision: (0, o.L4)(y),
                minMove: 1 / Math.pow(10, (0, o.L4)(y)),
              },
            });
          if (L) {
            let e = l.addHistogramSeries({
              priceFormat: { type: "volume" },
              priceScaleId: "vol",
              color: a.volume,
            });
            (l
              .priceScale("vol")
              .applyOptions({ scaleMargins: { top: 0.86, bottom: 0 } }),
              (eB.current = e));
          }
          ((eO.current = l),
            (eV.current = c),
            null == (e = eb.current) || e.call(eb, { chart: l, series: c }),
            (to.current = l.addLineSeries({
              priceScaleId: "",
              lastValueVisible: !1,
              priceLineVisible: !1,
              crosshairMarkerVisible: !1,
            })),
            (ts.current = ""));
          let d = new O(null);
          (c.attachPrimitive(d), (e7.current = d));
          let p = new ea({
            countdown: () => {
              if (!tt.current) return null;
              let e = er(),
                t = tr.current;
              return (0, u.re)(t, new Date(e))
                ? (function (e) {
                    let t = Math.max(0, Math.floor(e / 1e3)),
                      r = Math.floor(t / 3600),
                      n = Math.floor((t % 3600) / 60),
                      a = t % 60,
                      i = (e) => String(e).padStart(2, "0");
                    return r > 0
                      ? "".concat(i(r), ":").concat(i(n), ":").concat(i(a))
                      : "".concat(i(n), ":").concat(i(a));
                  })(
                    1e3 *
                      (function (e, t, r) {
                        let n = 60 * t;
                        if (null != r && Number.isFinite(r) && t <= 1440)
                          return Math.floor((e + r) / n) * n - r + n;
                        let a = (0, u.U_)(e, t);
                        for (let e of [a + n, a + n - 3600, a + n + 3600])
                          if (
                            e > a &&
                            (0, u.U_)(e, t) !== a &&
                            (0, u.U_)(e - 1, t) === a
                          )
                            return e;
                        return a + n;
                      })(
                        Math.floor(e / 1e3),
                        (0, Z.rE)(tn.current).minutes || 15,
                        ta.current,
                      ) -
                      e,
                  )
                : null;
            },
            format: (e) => (0, o.$g)(e, (0, o.L4)(tr.current)),
          });
          (c.attachPrimitive(p), (te.current = p));
          let m = new f.NH();
          (c.attachPrimitive(e3(m, "d:")),
            m.setDrawings(null != (t = ek.current) ? t : []),
            m.setSelected(null != (r = eS.current) ? r : null),
            (eL.current = m));
          let g = new G.D1();
          (g.setMarketOpen(!(0, W.by)(Date.now(), y)),
            c.attachPrimitive(g),
            (tu.current = g));
          let w = new X.oc();
          ((w.onMap = (e) => {
            var t;
            return null == (t = tp.current) ? void 0 : t.call(tp, e);
          }),
            c.attachPrimitive(w),
            w.setReveal(tf.current),
            w.setEntries(td.current),
            w.setEnabled(th.current),
            (tc.current = w));
          let v = new ResizeObserver((e) => {
            var t;
            let r = null == (t = e[0]) ? void 0 : t.contentRect.width;
            if (r) {
              l.applyOptions({ width: Math.floor(r) });
              let e = r < 480;
              e !== tH.current && ((tH.current = e), tW(e));
            }
          });
          (v.observe(n),
            (tH.current = n.clientWidth < 480),
            tW(tH.current),
            l.applyOptions({ width: n.clientWidth }));
          let b = () => {
            ty.current = !0;
          };
          return (
            n.addEventListener("wheel", b, { passive: !0 }),
            n.addEventListener("mousedown", b),
            n.addEventListener("touchstart", b, { passive: !0 }),
            () => {
              var e;
              (v.disconnect(),
                n.removeEventListener("wheel", b),
                n.removeEventListener("mousedown", b),
                n.removeEventListener("touchstart", b),
                null == (e = eb.current) || e.call(eb, null),
                l.remove(),
                (eO.current = null),
                (eV.current = null),
                (eB.current = null),
                (eq.current = null),
                (e_.current = null),
                (eY.current = null),
                (eG.current = null),
                (e7.current = null),
                (te.current = null),
                (tu.current = null),
                (to.current = null));
            }
          );
        }, []),
          a.useEffect(() => {
            var e;
            null == (e = tu.current) ||
              e.setMarketOpen(!(0, W.by)(Date.now(), y));
          }, [y]),
          a.useEffect(() => {
            var e;
            null == (e = eO.current) ||
              e
                .priceScale("right")
                .applyOptions({
                  scaleMargins: { top: ed, bottom: L ? 0.04 : 0.1 },
                });
          }, [ed, L]),
          a.useEffect(() => {
            var e;
            null == (e = eO.current) || e.applyOptions({ height: T });
          }, [T]),
          a.useEffect(() => {
            var e, t, r, n;
            let a;
            ((ty.current = !1), (tx.current = !1));
            let i =
                F > 0 || V > 0
                  ? ""
                      .concat(y, "|")
                      .concat(x, "|clip")
                      .concat(F, "|cut")
                      .concat(V)
                  : "".concat(y, "|").concat(x),
              l = eC.get(i);
            ((ta.current = null != (n = eU.get(i)) ? n : null),
              (tm.current = 0),
              (tN.current = !1),
              (tP.current = !1),
              (eN.current = 0),
              (eD.current = 0),
              (tR.current = 0),
              (tU.current = []));
            let o = !0,
              s = function (e) {
                var t, r, n, a, l, s, c, d, h, f, p, m, g;
                let w =
                  arguments.length > 1 &&
                  void 0 !== arguments[1] &&
                  arguments[1];
                if (!o || !eV.current) return;
                w &&
                  ((ta.current = null != (s = e.grid) ? s : null),
                  eU.set(i, ta.current));
                let v = e.candles;
                if (V > 0) {
                  let e = v.filter((e) => e.time <= V);
                  v = e.length >= 2 ? e : v.slice(0, Math.min(2, v.length));
                }
                if (
                  (F > 0 &&
                    "cache" !== e.source &&
                    (v = v.slice(0, Math.max(2, v.length - F))),
                  "cache" !== e.source && e.candles.length > v.length)
                ) {
                  let t =
                    null !=
                    (d = null == (c = v[v.length - 1]) ? void 0 : c.time)
                      ? d
                      : 0;
                  tS.current = e.candles.filter((e) => e.time > t);
                }
                if (v.length < 2) return;
                let b = w && (null != (h = e.frozenSince) ? h : 0) > 0;
                (w && (tI.current = b), b && (tD.current = null));
                let T = (null == (t = tD.current) ? void 0 : t.opened)
                  ? tD.current.time
                  : 0;
                if (tD.current) {
                  let e = (function (e, t, r, n) {
                    if (!t || 0 === e.length || r - t.at > 15e3)
                      return { candles: e, state: null };
                    let a = e[e.length - 1],
                      i = a.time;
                    return t.time === i
                      ? {
                          candles: [...e.slice(0, -1), J(t, a)],
                          state: { ...t, open: a.open, opened: !1 },
                        }
                      : t.opened && t.time > i
                        ? { candles: [...e, J(t)], state: t }
                        : { candles: e, state: null };
                  })(v, tD.current, Date.now(), (0, Z.rE)(x).minutes);
                  ((v = e.candles), (tD.current = e.state));
                }
                let k = T > 0 && !v.some((e) => e.time === T),
                  S = tR.current,
                  M = v[v.length - 1].time,
                  E = b && tU.current.some((e) => e.time > M),
                  L = w && !tP.current;
                if (!L && tN.current && M < S && !k && !E) return;
                let A = v;
                if (!L && tN.current && tU.current.length) {
                  let e = v[0].time,
                    t = new Set(v.map((e) => e.time)),
                    r = tU.current.filter(
                      (r) =>
                        r.time > e &&
                        !t.has(r.time) &&
                        r.time !== T &&
                        !(b && r.time > M),
                    );
                  r.length &&
                    (A = [...v, ...r].sort((e, t) => e.time - t.time));
                }
                (tV(),
                  (tF.current = null),
                  (tU.current = A),
                  null == (r = tb.current) || r.call(tb, A));
                let N = A.map((e) => ({
                    time: e.time,
                    open: e.open,
                    high: e.high,
                    low: e.low,
                    close: e.close,
                  })),
                  P = A.map((e) => ({
                    time: e.time,
                    value: e.volume,
                    color:
                      e.close >= e.open
                        ? "rgba(255,204,0,0.16)"
                        : "rgba(124,111,78,0.18)",
                  })),
                  R = A[A.length - 1].time,
                  C = N.reduce((e, t) => (t.time > S ? e + 1 : e), 0),
                  U = "init";
                if (!tN.current || L)
                  (eV.current.setData(N),
                    eB.current && eB.current.setData(P),
                    (tN.current = !0),
                    w && (tP.current = !0),
                    L && (tx.current = !1),
                    (U = L ? "fresh-setData" : "initial-setData"));
                else {
                  let e = null == (f = eO.current) ? void 0 : f.timeScale(),
                    t = null == e ? void 0 : e.getVisibleLogicalRange(),
                    r = tm.current - 1,
                    n = !t || t.to >= r;
                  if (C > 0) {
                    if (
                      (eV.current.setData(N),
                      eB.current && eB.current.setData(P),
                      e && t)
                    ) {
                      let r = n && 1 === C ? 1 : 0;
                      e.setVisibleLogicalRange({
                        from: t.from + r,
                        to: t.to + r,
                      });
                    }
                    U = n
                      ? "setData+".concat(C, "↦")
                      : "setData+".concat(C, "∅");
                  } else {
                    let r = N.length >= 2 ? N[N.length - 2] : null,
                      n = r
                        ? ""
                            .concat(r.open, "|")
                            .concat(r.high, "|")
                            .concat(r.low, "|")
                            .concat(r.close)
                        : "";
                    if (
                      (r &&
                        tC.current.time === r.time &&
                        tC.current.sig !== n) ||
                      k ||
                      E
                    )
                      (eV.current.setData(N),
                        eB.current && eB.current.setData(P),
                        e && t && e.setVisibleLogicalRange(t),
                        (U = E
                          ? "frozen-drop→setData"
                          : k
                            ? "live-drop→setData"
                            : "confirm→setData"));
                    else
                      try {
                        for (let e = 0; e < N.length; e++)
                          N[e].time >= tR.current &&
                            (eV.current.update(N[e]),
                            eB.current && eB.current.update(P[e]));
                        U = "update";
                      } catch (r) {
                        (eV.current.setData(N),
                          eB.current && eB.current.setData(P),
                          e && t && e.setVisibleLogicalRange(t),
                          (U = "update→setData(recover)"));
                      }
                  }
                }
                (tg(R), tM());
                {
                  let t = new Date().toLocaleTimeString("en-GB", {
                      hour12: !1,
                    }),
                    r = [
                      ""
                        .concat(t, " src=")
                        .concat(e.source, " n=")
                        .concat(A.length, " ") +
                        "new=".concat(C, " ").concat(U, " ") +
                        "prev=".concat(S ? ex(S) : "—", " data=").concat(ex(R)),
                      ...tK.current,
                    ].slice(0, 8);
                  ((tK.current = r), t0 && t$(r));
                }
                tR.current = A[A.length - 1].time;
                {
                  let e = A.length >= 2 ? A[A.length - 2] : null;
                  tC.current = e
                    ? {
                        time: e.time,
                        sig: ""
                          .concat(e.open, "|")
                          .concat(e.high, "|")
                          .concat(e.low, "|")
                          .concat(e.close),
                      }
                    : { time: 0, sig: "" };
                }
                eC.set(i, A);
                let D = A[A.length - 1],
                  z = null != (p = null == D ? void 0 : D.close) ? p : 0,
                  I = Math.max(
                    null != (m = null == D ? void 0 : D.time) ? m : 0,
                    null != (g = null == (n = tT.current) ? void 0 : n.time)
                      ? g
                      : 0,
                  );
                (null == (a = e7.current) || a.setTime(I || null),
                  (tm.current = A.length),
                  ty.current || tx.current || (t5(), (tx.current = !0)),
                  t2(),
                  tG(A.length),
                  null == (l = tv.current) ||
                    l.call(tv, {
                      source: e.source,
                      last: z,
                      updatedAt: e.updatedAt,
                      lastCandleTime: I,
                      count: A.length,
                    }),
                  tJ({
                    source: e.source,
                    count: A.length,
                    lastCandleIso: I ? eT(I) : "—",
                    polling: (0, u.Xv)(y).open,
                  }),
                  w && tq(!1));
              },
              c = async () => {
                try {
                  let e = Date.now(),
                    t = await fetch(
                      "/api/market/candles?symbol="
                        .concat(encodeURIComponent(y), "&interval=")
                        .concat(x),
                      { cache: "no-store" },
                    );
                  if ((et(t.headers.get("date"), e, Date.now()), !t.ok))
                    return !1;
                  let r = await t.json();
                  if (
                    !o ||
                    (tY("unavailable" === r.source),
                    (eD.current =
                      "number" == typeof r.nextRefreshMs ? r.nextRefreshMs : 0),
                    !r.candles || r.candles.length < 2)
                  )
                    return !1;
                  return (
                    (eN.current = r.updatedAt ? Date.now() - r.updatedAt : 0),
                    s(r, !0),
                    !0
                  );
                } catch (e) {
                  return !1;
                }
              };
            (null == (e = eO.current) ||
              e
                .timeScale()
                .applyOptions({
                  barSpacing: eg(x, !!(null == E ? void 0 : E.beginnerPills)),
                }),
              null == (t = eV.current) || t.setData([]),
              null == (r = eB.current) || r.setData([]),
              l && l.length >= 2
                ? (s(
                    {
                      symbol: y,
                      interval: x,
                      candles: l,
                      source: "cache",
                      updatedAt: Date.now(),
                      marketOpen: t1.open,
                      session: t1.label,
                    },
                    !1,
                  ),
                  tq(!1))
                : tq(!0),
              (async () => {
                let e = await c();
                for (let t = 0; !e && o && t < 5; t++) {
                  let r = Math.max(
                    500 * (t + 1),
                    Math.min(eD.current + 250, 9e3),
                  );
                  if ((await new Promise((e) => setTimeout(e, r)), !o)) return;
                  e = await c();
                }
                o && tq(!1);
              })());
            let d = () => {
                "visible" === document.visibilityState &&
                  ((0, u.re)(y) || 0 === tm.current) &&
                  c();
              },
              h = () => {
                let e = !tz.current && eN.current > 3e3,
                  t = tz.current ? Math.max(eA, 1e4) : eA;
                a = setTimeout(
                  async () => {
                    eN.current = 0;
                    let e = 0 === tm.current;
                    ("visible" === document.visibilityState &&
                      ((0, u.re)(y) || e) &&
                      (await c()),
                      h());
                  },
                  Math.max(
                    0 === tm.current ? 12e3 : e ? 1200 : t,
                    Math.min(eD.current > 0 ? eD.current + 250 : 0, 12 * eA),
                  ),
                );
              };
            (h(), document.addEventListener("visibilitychange", d));
            let f = (e) => {
              e.persisted && d();
            };
            return (
              window.addEventListener("pageshow", f),
              window.addEventListener("focus", d),
              () => {
                ((o = !1),
                  clearTimeout(a),
                  document.removeEventListener("visibilitychange", d),
                  window.removeEventListener("pageshow", f),
                  window.removeEventListener("focus", d));
              }
            );
          }, [y, x, eA, t2, t5, F, V, tM]));
        let t4 = $ && 0 === F && 0 === V && !B;
        (a.useEffect(() => {
          let e, t;
          if (((tD.current = null), (tz.current = !1), !t4)) return;
          let r = (0, Z.rE)(x).minutes || 15,
            n = !0,
            a = 2e3,
            i = 0,
            l = null,
            o = (e, o, s) => {
              var c, d, h, f;
              if (!(0, u.re)(y, new Date(o)) || tI.current) return;
              let p = eV.current,
                m = tU.current,
                g = m[m.length - 1];
              if (!p || !g || !tN.current) return;
              let w = (function (e, t, r, n, a, i) {
                if (!e || !(t > 0)) return null;
                let l = (function (e, t, r) {
                    if (null == r || !Number.isFinite(r) || t > 1440)
                      return (0, u.U_)(e, t);
                    let n = Math.max(60, Math.round(60 * t));
                    return Math.floor((e + r) / n) * n - r;
                  })(Math.floor(r / 1e3), n, i),
                  o = e.time;
                if (l === o) {
                  var s, c, d;
                  let n = a && a.time === l ? a : null;
                  return {
                    time: l,
                    open: e.open,
                    high: Math.max(
                      e.high,
                      t,
                      null != (s = null == n ? void 0 : n.high) ? s : t,
                    ),
                    low: Math.min(
                      e.low,
                      t,
                      null != (c = null == n ? void 0 : n.low) ? c : t,
                    ),
                    close: t,
                    at: r,
                    opened: null != (d = null == n ? void 0 : n.opened) && d,
                  };
                }
                if (l < o) return null;
                let h = l - o <= 60 * n;
                if (h && t === e.close) return null;
                let f = h ? e.close : t;
                return {
                  time: l,
                  open: f,
                  high: Math.max(f, t),
                  low: Math.min(f, t),
                  close: t,
                  at: r,
                  opened: !0,
                };
              })(g, e, o, r, tD.current, ta.current);
              if (!w) return;
              tD.current = w;
              let v = w.time !== g.time,
                b = J(w, v ? void 0 : g),
                x = null == (c = eO.current) ? void 0 : c.timeScale(),
                T = v
                  ? null == x
                    ? void 0
                    : x.getVisibleLogicalRange()
                  : null,
                k = !!T && T.to >= tm.current - 1;
              (v
                ? ((tC.current = {
                    time: g.time,
                    sig: ""
                      .concat(g.open, "|")
                      .concat(g.high, "|")
                      .concat(g.low, "|")
                      .concat(g.close),
                  }),
                  (tU.current = [...m, b]))
                : (tU.current = [...m.slice(0, -1), b]),
                tV());
              let S = b.time,
                M = { open: b.open, high: b.high, low: b.low, close: b.close },
                E = tF.current,
                L = v
                  ? { open: b.open, high: b.open, low: b.open, close: b.open }
                  : E && E.time === S
                    ? E
                    : {
                        open: g.open,
                        high: g.high,
                        low: g.low,
                        close: g.close,
                      },
                A = (e) => {
                  ((tF.current = { time: S, ...e }),
                    em(p, {
                      time: S,
                      open: e.open,
                      high: e.high,
                      low: e.low,
                      close: e.close,
                    }));
                };
              if (
                null == (d = (h = window).matchMedia)
                  ? void 0
                  : d.call(h, "(prefers-reduced-motion: reduce)").matches
              )
                A(M);
              else {
                A(K(L, M, 0));
                let e =
                    null != s
                      ? Math.round(Math.min(220, Math.max(60, 0.7 * s)))
                      : Math.round(Math.min(1200, Math.max(450, 0.5 * a))),
                  t = performance.now(),
                  r = 0,
                  n = (a) => {
                    let i = Math.min(1, (a - t) / e);
                    if (i < 1 && a - r < 30) {
                      tO.current = requestAnimationFrame(n);
                      return;
                    }
                    ((r = a),
                      eV.current === p &&
                        (A(K(L, M, i)),
                        (tO.current = i < 1 ? requestAnimationFrame(n) : 0)));
                  };
                tO.current = requestAnimationFrame(n);
              }
              v &&
                ((tR.current = b.time),
                (tm.current = tU.current.length),
                x &&
                  T &&
                  k &&
                  x.setVisibleLogicalRange({ from: T.from + 1, to: T.to + 1 }),
                tg(b.time),
                null == (f = e7.current) || f.setTime(b.time));
              let N = tU.current.length;
              ((e) => {
                let r = performance.now();
                if (r - i >= 250) {
                  ((i = r), e());
                  return;
                }
                ((l = e),
                  t ||
                    (t = setTimeout(
                      () => {
                        ((t = void 0), (i = performance.now()));
                        let e = l;
                        ((l = null), n && (null == e || e()));
                      },
                      250 - (r - i),
                    )));
              })(() => {
                var t;
                return null == (t = tv.current)
                  ? void 0
                  : t.call(tv, {
                      source: "live",
                      last: e,
                      updatedAt: o,
                      lastCandleTime: b.time,
                      count: N,
                    });
              });
              let P = new Date().toLocaleTimeString("en-GB", { hour12: !1 }),
                R = [
                  ""
                    .concat(P, " live ")
                    .concat(e, " ")
                    .concat(v ? "opened" : "moved", " ")
                    .concat(ex(b.time)),
                  ...tK.current,
                ].slice(0, 8);
              ((tK.current = R), t0 && t$(R));
            },
            s = (0, Q.bZ)(y, (e, t) => {
              var r;
              n &&
                "visible" === document.visibilityState &&
                tN.current &&
                !tI.current &&
                (0, u.re)(y) &&
                ((tz.current = !0),
                o(e, t, null != (r = (0, Q.LS)(y)) ? r : 250));
            }),
            c = async () => {
              if ((0, Q.NN)(y)) {
                n && (e = setTimeout(c, 3e3));
                return;
              }
              if (
                "visible" === document.visibilityState &&
                (0, u.re)(y) &&
                tN.current &&
                !tI.current
              )
                try {
                  let e = Date.now(),
                    t = await fetch(
                      "/api/market/live?symbol=".concat(encodeURIComponent(y)),
                      { cache: "no-store" },
                    );
                  if ((et(t.headers.get("date"), e, Date.now()), t.ok)) {
                    let e = await t.json();
                    ((tz.current = null != e.everyMs),
                      (a = null != e.everyMs ? Math.max(2e3, e.everyMs) : 6e4),
                      n && null != e.price && null != e.at && o(e.price, e.at));
                  }
                } catch (e) {}
              n && (e = setTimeout(c, a));
            };
          return (
            (e = setTimeout(c, 600)),
            () => {
              ((n = !1),
                s(),
                clearTimeout(e),
                t && clearTimeout(t),
                tV(),
                (tF.current = null),
                (tD.current = null),
                (tz.current = !1));
            }
          );
        }, [t4, y, x, tg, t0, tV]),
          a.useEffect(() => {
            let e;
            if (((tt.current = t4), tl(), !t4)) return;
            let t = !0,
              r = () => {
                var n;
                t &&
                  ("visible" === document.visibilityState &&
                    (null == (n = te.current) || n.tick()),
                  (e = setTimeout(r, 1e3 - (er() % 1e3) + 5)));
              };
            return (
              r(),
              () => {
                ((t = !1), clearTimeout(e));
              }
            );
          }, [t4, tl]));
        let t3 = a.useRef(B);
        t3.current = B;
        let t6 = B
            ? [
                null != (t = B.runId) ? t : "",
                B.amplitude,
                B.bound,
                B.stepMs,
                null != (r = B.anchor) ? r : "",
                null != (l = B.target) ? l : "",
                null != (p = B.targetAfterSec) ? p : "",
                null != (m = B.targetGlideSec) ? m : "",
                null != (g = B.revealSeconds) ? g : "",
                null != (w = B.startedAt) ? w : "",
              ].join("|")
            : "",
          t8 = a.useRef(null);
        (a.useEffect(() => {
          var e, t;
          let r = t3.current;
          (null == r ? void 0 : r.runNonce) &&
            null != r.runTarget &&
            (null == (e = t8.current) ||
              e.runNow(r.runTarget, null != (t = r.runGlideSec) ? t : 7));
        }, [null == B ? void 0 : B.runNonce]),
          a.useEffect(() => {
            if (!t6) return;
            let e = t3.current;
            if (!e) return;
            let t = 0,
              r = 0,
              n = () => {
                var a, i, l, o, s, u, h, f;
                t = requestAnimationFrame(n);
                let p = performance.now(),
                  m = eV.current,
                  g = tU.current;
                if (!m || g.length < 2) return;
                let w = g[g.length - 1],
                  v = tS.current;
                if (e.revealSeconds && v.length > 0) {
                  let t = 1e3 * e.revealSeconds,
                    n = (function (e, t, r, n) {
                      let a,
                        i,
                        l,
                        o =
                          arguments.length > 4 && void 0 !== arguments[4]
                            ? arguments[4]
                            : r;
                      if (0 === e.length || r <= 0)
                        return {
                          closed: [],
                          forming: null,
                          index: 0,
                          finished: !0,
                        };
                      let s = Math.max(0, t),
                        u = Math.max(1, Math.min(r, o));
                      if (s < u) ((a = 0), (i = s), (l = u));
                      else {
                        let e = s - u;
                        ((a = 1 + Math.floor(e / r)),
                          (i = e - (a - 1) * r),
                          (l = r));
                      }
                      return a >= e.length
                        ? {
                            closed: e.slice(),
                            forming: null,
                            index: e.length,
                            finished: !0,
                          }
                        : {
                            closed: e.slice(0, a),
                            forming: (function (e, t) {
                              let r = (function (e, t) {
                                let r =
                                    e.close >= e.open
                                      ? [e.open, e.low, e.high, e.close]
                                      : [e.open, e.high, e.low, e.close],
                                  n = [],
                                  a = 0;
                                for (let e = 1; e < r.length; e++) {
                                  let t = Math.abs(r[e] - r[e - 1]);
                                  (n.push(t), (a += t));
                                }
                                if (a <= 0)
                                  return {
                                    price: e.close,
                                    high: e.open,
                                    low: e.open,
                                  };
                                let i = Math.max(0, Math.min(1, t)) * a,
                                  l = 0,
                                  o = r[0],
                                  s = r[0];
                                for (let e = 0; e < n.length; e++) {
                                  if (l + n[e] <= i) {
                                    ((l += n[e]),
                                      (o = Math.max(o, r[e + 1])),
                                      (s = Math.min(s, r[e + 1])));
                                    continue;
                                  }
                                  let t = n[e] > 0 ? (i - l) / n[e] : 1,
                                    a =
                                      r[e] +
                                      (r[e + 1] - r[e]) *
                                        Math.max(0, Math.min(1, t));
                                  return {
                                    price: a,
                                    high: Math.max(o, a),
                                    low: Math.min(s, a),
                                  };
                                }
                                return {
                                  price: r[r.length - 1],
                                  high: o,
                                  low: s,
                                };
                              })(e, t);
                              return {
                                time: e.time,
                                open: e.open,
                                high: r.high,
                                low: r.low,
                                close: r.price,
                              };
                            })(
                              e[a],
                              (function (e, t, r) {
                                let n =
                                  arguments.length > 3 &&
                                  void 0 !== arguments[3]
                                    ? arguments[3]
                                    : 0.5;
                                if (t <= 0) return 1;
                                let a = Math.max(1, r),
                                  i = Math.floor(e / a),
                                  l = e - i * a,
                                  o = a * n,
                                  s = Math.max(1, a - o),
                                  u = Math.min(1, (i * a) / t),
                                  c = Math.min(1, ((i + 1) * a) / t);
                                if (l <= o) return u;
                                let d = Math.min(1, (l - o) / s);
                                return (
                                  u +
                                  (c - u) *
                                    (d < 0.5
                                      ? 2 * d * d
                                      : 1 - (-2 * d + 2) ** 2 / 2)
                                );
                              })(i, l, n),
                            ),
                            index: a,
                            finished: !1,
                          };
                    })(
                      v,
                      Math.max(0, Date.now() - (e.startedAt || Date.now())),
                      t,
                      e.stepMs,
                    );
                  if (n.index !== tE.current)
                    for (let e of ((tE.current = n.index),
                    (tk.current = n.closed.slice(-200)),
                    tk.current))
                      ep(m, e);
                  let a =
                    null !=
                    (o =
                      null != (l = n.forming)
                        ? l
                        : n.closed[n.closed.length - 1])
                      ? o
                      : null;
                  if (
                    (a &&
                      ((tT.current = { time: a.time, bar: a }),
                      null == (s = e7.current) || s.setTime(a.time),
                      a.time !== tL.current &&
                        ((tL.current = a.time),
                        null == (u = tv.current) ||
                          u.call(tv, {
                            source: "live",
                            last: a.close,
                            updatedAt: Date.now(),
                            lastCandleTime: a.time,
                            count: g.length + n.closed.length,
                          }))),
                    e.touchLevels)
                  ) {
                    let t = (function (e, t) {
                      var r = e.forming ? [...e.closed, e.forming] : e.closed;
                      let n = [],
                        a = "SELL" === t.direction,
                        i = "BUY" === t.direction,
                        l = 0;
                      for (let e of r) {
                        if (d(e, t.stopLoss, a)) {
                          n.push({ kind: "sl", price: t.stopLoss });
                          break;
                        }
                        for (; l < t.targets.length && d(e, t.targets[l], i);)
                          (n.push({ kind: "tp", price: t.targets[l] }),
                            (l += 1));
                        if (l >= t.targets.length) break;
                      }
                      return n;
                    })(n, e.touchLevels);
                    if (tA.current < 0) tA.current = t.length;
                    else {
                      for (let e = tA.current; e < t.length; e++)
                        null == (f = t3.current) ||
                          null == (h = f.onTouch) ||
                          h.call(f, t[e].kind, t[e].price);
                      tA.current = t.length;
                    }
                  }
                  if (p - r < 33) return;
                  ((r = p), n.forming && ep(m, n.forming));
                  return;
                }
                null != t8.current ||
                  (t8.current = (function (e, t) {
                    let r,
                      n =
                        arguments.length > 2 && void 0 !== arguments[2]
                          ? arguments[2]
                          : Math.random,
                      a = !1,
                      i = "snap",
                      l = !1,
                      o = 0,
                      s = 0,
                      u = 0,
                      d = 0,
                      h = 0,
                      f = 0,
                      p = 0,
                      m = 0,
                      g = 0,
                      w = 0,
                      v = 0,
                      b = 0,
                      y = null,
                      x = 0,
                      T = null,
                      k = 0,
                      S = Math.max(1, e.stepMs),
                      M = 0.5 * S,
                      E = Math.max(1, S - M),
                      L = e.bound * t,
                      A = (e) => {
                        ((i = "wander"), (p = e), (m = s), (g = s), (w = e));
                      };
                    return {
                      runNow(e, t) {
                        T = { target: e, glideMs: Math.max(200, 1e3 * t) };
                      },
                      frame(N, P) {
                        var R, C, U, D;
                        (!a &&
                          ((a = !0),
                          (h = P.close),
                          (s = P.close),
                          (u = P.high),
                          (d = P.low),
                          (r = P.time),
                          (o = null != (R = e.anchor) ? R : P.close),
                          (f = N),
                          (k = N),
                          (null == e.anchor || Math.abs(o - h) < 0.02 * t) &&
                            A(N)),
                          P.time !== r &&
                            ((r = P.time),
                            (u = P.high),
                            (d = P.low),
                            ("snap" === i || "wander" === i) &&
                              ((s = P.close), (o = P.close), A(N))),
                          T &&
                            ((y = T.target),
                            (x = T.glideMs),
                            (T = null),
                            (v = s),
                            (b = N),
                            (i = "run"),
                            (l = !1)));
                        let z = N - k;
                        (z > 400 && ((f += z), (p += z), (w += z), (b += z)),
                          (k = N));
                        let I = !1;
                        if ("snap" === i)
                          ((s = h + (o - h) * c((N - f) / 1100)),
                            N - f >= 1100 && ((s = o), A(N)));
                        else if ("wander" === i) {
                          let r = null != (C = e.target) ? C : null,
                            a = Math.max(
                              0,
                              (null != (U = e.targetAfterSec) ? U : 0) * 1e3,
                            );
                          if (null != r && N - p >= a)
                            ((y = r),
                              (x = Math.max(
                                200,
                                (null != (D = e.targetGlideSec) ? D : 5) * 1e3,
                              )),
                              (i = "run"),
                              (v = s),
                              (b = N));
                          else {
                            N >= w + S &&
                              ((m = s),
                              (g = (() => {
                                let r = (n() - 0.5) * 2 * e.amplitude * t,
                                  a = (o - g) * 0.12;
                                return Math.max(
                                  o - L,
                                  Math.min(o + L, g + r + a),
                                );
                              })()),
                              (w = N));
                            let r = N - w;
                            s = r <= M ? m : m + (g - m) * c((r - M) / E);
                          }
                        }
                        if ("run" === i) {
                          let e = null != y ? y : s,
                            t = Math.max(200, x);
                          ((s = v + (e - v) * c((N - b) / t)),
                            N - b >= t && ((i = "done"), (s = e)));
                        }
                        return (
                          "done" !== i || l || ((l = !0), (I = !0)),
                          (u = Math.max(u, P.high, s)),
                          (d = Math.min(d, P.low, s)),
                          {
                            phase: i,
                            landed: I,
                            bar: {
                              open: P.open,
                              high: u,
                              low: d,
                              close: s,
                              time: P.time,
                            },
                          }
                        );
                      },
                    };
                  })(
                    e,
                    (function (e) {
                      var t, r;
                      let n =
                          arguments.length > 1 && void 0 !== arguments[1]
                            ? arguments[1]
                            : 20,
                        a = e.slice(-n),
                        i = a.length
                          ? a.reduce((e, t) => e + (t.high - t.low), 0) /
                            a.length
                          : 0;
                      if (i > 0) return i;
                      let l = Math.abs(
                        null !=
                          (r = null == (t = e[e.length - 1]) ? void 0 : t.close)
                          ? r
                          : 0,
                      );
                      return l > 0 ? 4e-4 * l : 1e-4;
                    })(g),
                  ));
                let b = t8.current.frame(p, w);
                if (
                  (b.landed &&
                    (null == (i = t3.current) ||
                      null == (a = i.onTarget) ||
                      a.call(i)),
                  p - r < 33)
                )
                  return;
                ((r = p), (tT.current = { time: w.time, bar: b.bar }));
                let { open: y, high: x, low: T, close: k } = b.bar;
                em(m, { time: w.time, open: y, high: x, low: T, close: k });
              };
            return (
              (t = requestAnimationFrame(n)),
              () => {
                (cancelAnimationFrame(t),
                  (t8.current = null),
                  (tT.current = null));
                let e = tk.current.length > 0;
                tk.current = [];
                let r = eV.current,
                  n = tU.current,
                  a = n[n.length - 1];
                if (r && e && n.length >= 2) {
                  var i;
                  (r.setData(
                    n.map((e) => ({
                      time: e.time,
                      open: e.open,
                      high: e.high,
                      low: e.low,
                      close: e.close,
                    })),
                  ),
                    null == (i = e7.current) || i.setTime(a.time));
                } else
                  r &&
                    a &&
                    em(r, {
                      time: a.time,
                      open: a.open,
                      high: a.high,
                      low: a.low,
                      close: a.close,
                    });
              }
            );
          }, [t6, y, x]));
        let [t9, t7] = a.useState(0);
        return (
          a.useEffect(
            () =>
              (0, z.tw)(() => {
                var e, t, r;
                let n = (0, z.gG)();
                (null == (e = eO.current) ||
                  e.applyOptions({
                    layout: { textColor: n.text },
                    grid: { horzLines: { color: n.grid } },
                    crosshair: {
                      vertLine: {
                        color: n.cross,
                        labelBackgroundColor: n.crossLabel,
                      },
                      horzLine: {
                        color: n.cross,
                        labelBackgroundColor: n.crossLabel,
                      },
                    },
                  }),
                  null == (t = eV.current) ||
                    t.applyOptions({
                      upColor: n.up,
                      downColor: n.down,
                      borderUpColor: n.up,
                      borderDownColor: n.down,
                      wickUpColor: n.upWick,
                      wickDownColor: n.downWick,
                      priceLineColor: n.priceLine,
                    }),
                  null == (r = eB.current) ||
                    r.applyOptions({ color: n.volume }),
                  t7((e) => e + 1));
              }),
            [],
          ),
          a.useEffect(() => {
            var e, t, r, n, a, l, s, u, c, d, f, p;
            let m = eV.current;
            if (!m) return;
            for (let t of (eq.current &&
              (m.detachPrimitive(eq.current), (eq.current = null)),
            e_.current && (m.detachPrimitive(e_.current), (e_.current = null)),
            eY.current && (m.detachPrimitive(eY.current), (eY.current = null)),
            eG.current && (m.detachPrimitive(eG.current), (eG.current = null)),
            (td.current = []),
            null == (e = tc.current) || e.setEntries([]),
            eX.current && (m.detachPrimitive(eX.current), (eX.current = null)),
            eW.current && (m.detachPrimitive(eW.current), (eW.current = null)),
            eH.current && (m.detachPrimitive(eH.current), (eH.current = null)),
            eZ.current && (m.detachPrimitive(eZ.current), (eZ.current = null)),
            e8.current && (m.detachPrimitive(e8.current), (e8.current = null)),
            eK.current && (m.detachPrimitive(eK.current), (eK.current = null)),
            eJ.current && (m.detachPrimitive(eJ.current), (eJ.current = null)),
            e9.current))
              try {
                m.removePriceLine(t);
              } catch (e) {}
            e9.current = [];
            let g = (0, o.L4)(y),
              w = (e) => (0, o.$g)(e, g),
              b = (e) =>
                null == E ? void 0 : E.levels.find((t) => t.kind === e),
              T = !1,
              k = [];
            E || (e$.current.clear(), eQ.current.clear());
            let S = !!(null == E ? void 0 : E.revealNew);
            if (E) {
              let e = [],
                t = b("entry"),
                o = b("sl"),
                y = b("be"),
                L = b("tp1"),
                N = b("tp2");
              if ((T = null != (r = E.trade) ? r : !!((o || y) && L))) {
                (y
                  ? e.push({
                      price: y.price,
                      name: "BE",
                      value: w(y.price),
                      ...eP().be,
                    })
                  : o &&
                    e.push({
                      price: o.price,
                      name: "SL",
                      value: w(o.price),
                      ...eP().sl,
                    }),
                  t &&
                    !(y && (0, el.in)(y.price, t.price, g)) &&
                    e.push({
                      price: t.price,
                      name: "Entry",
                      value: w(t.price),
                      ...eP().entry,
                    }));
                let r = !!L && !!N && (0, el.in)(L.price, N.price, g);
                (L &&
                  e.push({
                    price: L.price,
                    name: r ? "TP" : "TP1",
                    value: w(L.price),
                    ...eP().tp,
                  }),
                  N &&
                    !r &&
                    e.push({
                      price: N.price,
                      name: "TP2",
                      value: w(N.price),
                      ...eP().tp,
                    }));
              } else
                t &&
                  e.push({
                    price: t.price,
                    name: "Price",
                    value: w(t.price),
                    ...eP().neutral,
                  });
              k = T ? e.map((e) => e.price) : [];
              let P =
                "15m" === x
                  ? (null != (n = E.liquidity) ? n : [])
                      .filter((e) => !!e.time && (!ee || e.admin))
                      .map((e) => ({
                        price: e.price,
                        side: e.side,
                        label: (0, H.zz)(e.label, e.timeframe),
                        time: e.time,
                        state: e.state,
                        touches: e.touches,
                        external: e.external,
                        chartMinutes: (0, Z.rE)(x).minutes,
                        levelMinutes: e.timeframe
                          ? (0, Z.rE)(e.timeframe).minutes
                          : void 0,
                      }))
                  : [];
              if (E.plannedOnly)
                for (let t of e) {
                  let e = "Entry" === t.name && !!E.entryReached;
                  ((t.name = "Plan ".concat(t.name)),
                    (t.line = (function (e, t) {
                      let r = e.match(/rgba?\(([^)]+)\)/);
                      if (r) {
                        let e = r[1].split(",").map((e) => e.trim()),
                          t = e.length > 3 ? Number(e[3]) : 1;
                        return "rgba("
                          .concat(e[0], ",")
                          .concat(e[1], ",")
                          .concat(e[2], ",")
                          .concat((Number.isFinite(t) ? t : 1) * 0.4, ")");
                      }
                      let n = e.trim().replace("#", "");
                      if (6 === n.length) {
                        let e = parseInt(n, 16);
                        return "rgba("
                          .concat((e >> 16) & 255, ",")
                          .concat((e >> 8) & 255, ",")
                          .concat(255 & e, ",")
                          .concat(0.4, ")");
                      }
                      return e;
                    })(t.line, 0.4)),
                    (t.accent =
                      eo[
                        "Plan Entry" === t.name
                          ? "entry"
                          : "Plan SL" === t.name
                            ? "sl"
                            : "tp"
                      ]),
                    (t.valueText = (0, z.gG)().light
                      ? (0, z.gG)().badgeInk
                      : eo.ink),
                    (t.text = (0, z.gG)().light
                      ? (0, z.gG)().badgeInk
                      : eo.ink),
                    (t.fillAlpha = 1),
                    (t.reached = e),
                    (t.noRule = !0));
                }
              if (
                E.agentTrade &&
                E.levels.some((e) => "entry" === e.kind) &&
                E.levels.some((e) => "sl" === e.kind)
              ) {
                let e = (e) => {
                    var t;
                    return null == (t = E.levels.find((t) => t.kind === e))
                      ? void 0
                      : t.price;
                  },
                  t = ""
                    .concat(e("entry"), ":")
                    .concat(e("sl"), ":")
                    .concat(e("tp1"), ":")
                    .concat(e("tp2"), ":")
                    .concat(+(null != (a = E.agentTrade) && !!a.pending));
                if (ej.current !== t) {
                  ej.current = t;
                  let e = !!(null == (c = E.agentTrade) ? void 0 : c.draw),
                    r = eO.current,
                    n = m.data().length,
                    a =
                      null == r
                        ? void 0
                        : r.timeScale().getVisibleLogicalRange();
                  if (r && a && n) {
                    let t = n - 1 + eu.fE + 2 - a.to;
                    if (t > 0.5) {
                      let n = performance.now(),
                        i = () => {
                          let l = e
                              ? Math.min(1, (performance.now() - n) / 560)
                              : 1,
                            o =
                              l < 0.5
                                ? 4 * l * l * l
                                : 1 - Math.pow(-2 * l + 2, 3) / 2;
                          (r
                            .timeScale()
                            .setVisibleLogicalRange({
                              from: a.from + t * o,
                              to: a.to + t * o,
                            }),
                            l < 1 && requestAnimationFrame(i));
                        };
                      e ? requestAnimationFrame(i) : i();
                    }
                  }
                }
                let r = new eu.n$({
                  entry: e("entry"),
                  stop: e("sl"),
                  tp1: e("tp1"),
                  tp2: e("tp2"),
                  startTime: E.signalAt,
                  pending: !!(null == (l = E.agentTrade) ? void 0 : l.pending),
                  shape: null == (s = E.agentTrade) ? void 0 : s.shape,
                  draw: null == (u = E.agentTrade) ? void 0 : u.draw,
                });
                (m.attachPrimitive(r), (eY.current = r));
              } else if (E.beginnerPills && E.beginnerPills.pills.length) {
                let e = new ef(
                  E.beginnerPills.pills,
                  E.beginnerPills.centerTime,
                );
                for (let t of (m.attachPrimitive(e),
                (e8.current = e),
                E.beginnerPills.pills)) {
                  let e = eR[t.kind],
                    r = m.createPriceLine({
                      price: t.price,
                      color: e.color,
                      lineWidth: 1,
                      lineStyle: i.Sc.Dashed,
                      lineVisible: !1,
                      axisLabelVisible: !0,
                      axisLabelColor: e.color,
                      axisLabelTextColor: e.textColor,
                      title: t.title.toUpperCase(),
                    });
                  e9.current.push(r);
                }
              } else if (e.length) {
                let t = e3(new h.Gu(e, tH.current, eE), "lv:");
                for (let r of (m.attachPrimitive(t), (eq.current = t), e))
                  e4(
                    "lv:".concat(r.name, ":").concat(r.price),
                    S,
                    "rtl",
                    550,
                    () => {
                      let e = e6(),
                        t = null == e ? void 0 : e.Y(r.price);
                      return e && null != t
                        ? { x0: 0, x1: e.W, y0: t - 16, y1: t + 16 }
                        : null;
                    },
                  );
              }
              if (!E.plannedOnly && !E.agentTrade) {
                let e = (0, es.zZ)(E.levels, E.signalAt);
                if (e) {
                  let t = e3(new es._3(e), "pb:");
                  (m.attachPrimitive(t), (e_.current = t));
                  let r = E.signalAt;
                  e4("pb:".concat(null != r ? r : 0), S, "ltr", 700, () => {
                    var e;
                    let t = e6();
                    return t
                      ? {
                          x0: Math.max(
                            0,
                            null != r && null != (e = t.X(r)) ? e : 0,
                          ),
                          x1: t.W,
                          y0: 0,
                          y1: t.H,
                        }
                      : null;
                  });
                }
              }
              let R = ee ? [] : E.zones;
              if (
                (ee &&
                  ((td.current = (null != (f = E.zones) ? f : [])
                    .filter((e) => e.primary)
                    .map((e) => ({
                      top: e.top,
                      bottom: e.bottom,
                      type: e.type,
                      time: e.time,
                      bias: e.bias,
                      rgb: eI(e, _),
                    }))),
                  null == (d = tc.current) || d.setEntries(td.current)),
                R && R.length)
              ) {
                let e = e3(new v(R.map((e) => eF(e, _, !e.primary))), "zn:");
                for (let t of (m.attachPrimitive(e), (eG.current = e), R))
                  e4(
                    "zn:"
                      .concat(t.type, ":")
                      .concat(t.top, ":")
                      .concat(t.bottom, ":")
                      .concat(null != (p = t.time) ? p : ""),
                    S,
                    "ltr",
                    850,
                    () => {
                      var e;
                      let r = e6();
                      if (!r) return null;
                      let n = r.Y(Math.max(t.top, t.bottom)),
                        a = r.Y(Math.min(t.top, t.bottom));
                      return null == n || null == a
                        ? null
                        : {
                            x0: Math.max(
                              0,
                              (null != t.time && null != (e = r.X(t.time))
                                ? e
                                : 0) - 2,
                            ),
                            x1: r.W,
                            y0: n - 22,
                            y1: a + 8,
                          };
                    },
                  );
              }
              if (E.range && !ee) {
                let e = e3(new D({ ...E.range }), "rg:");
                (m.attachPrimitive(e), (eK.current = e));
                let t = E.range;
                e4(
                  "rg:".concat(t.high, ":").concat(t.low),
                  S,
                  "ttb",
                  900,
                  () => {
                    var e;
                    let r = e6();
                    if (!r) return null;
                    let n = r.Y(t.high),
                      a = r.Y(t.low);
                    return null == n || null == a
                      ? null
                      : {
                          x0: Math.max(
                            0,
                            (null != t.from && null != (e = r.X(t.from))
                              ? e
                              : 0) - 2,
                          ),
                          x1: r.W,
                          y0: n - 24,
                          y1: a + 24,
                        };
                  },
                );
              }
              if (E.markers && E.markers.length && !ee) {
                let e = e3(
                  new A(
                    E.markers.map((e) => ({
                      time: e.time,
                      price: e.price,
                      kind: "choch" === e.kind ? "mss" : e.kind,
                      bias: e.bias,
                      label: "bos" === e.kind ? void 0 : e.label,
                      fromTime: null != e.fromTime ? e.fromTime : void 0,
                    })),
                  ),
                  "mk:",
                );
                for (let t of (m.attachPrimitive(e),
                (eJ.current = e),
                E.markers)) {
                  let e =
                    ("bos" === t.kind || "mss" === t.kind) &&
                    null != t.fromTime &&
                    t.fromTime !== t.time;
                  e4(
                    "mk:".concat(t.kind, ":").concat(t.time),
                    S,
                    e ? "ltr" : "ttb",
                    e ? 550 : 320,
                    () => {
                      let r = e6();
                      if (!r) return null;
                      let n = r.Y(t.price),
                        a = r.X(t.time);
                      if (null == n || null == a) return null;
                      if (e) {
                        var i;
                        let e = null != (i = r.X(t.fromTime)) ? i : a;
                        return {
                          x0: Math.min(e, a) - 4,
                          x1: Math.max(e, a) + 40,
                          y0: n - 20,
                          y1: n + 20,
                        };
                      }
                      return { x0: a - 20, x1: a + 70, y0: n - 46, y1: n + 46 };
                    },
                  );
                }
              }
              if (E.adminZones && E.adminZones.length) {
                let e = new v(E.adminZones.map((e) => eF(e, _)));
                (m.attachPrimitive(e), (eW.current = e));
              }
              if (E.tradeZones && E.tradeZones.length) {
                let e = new v(
                  E.tradeZones.map((e) => {
                    var t;
                    return {
                      top: e.top,
                      bottom: e.bottom,
                      time: null != (t = e.time) ? t : 0,
                      fill:
                        "reward" === e.tone
                          ? "rgba(38, 166, 154, 0.22)"
                          : "rgba(239, 83, 80, 0.22)",
                      border:
                        "reward" === e.tone
                          ? "rgba(38, 166, 154, 0.85)"
                          : "rgba(239, 83, 80, 0.85)",
                      fillGradient:
                        e.fillLeft && e.fillRight
                          ? { left: e.fillLeft, right: e.fillRight }
                          : void 0,
                      label: void 0,
                    };
                  }),
                );
                (m.attachPrimitive(e), (eX.current = e));
              }
              if ("15m" === x && P.length) {
                let t = e3(
                  new M.Pw(
                    P,
                    e.map((e) => e.price),
                  ),
                  "lq:",
                );
                for (let e of (m.attachPrimitive(t), (eZ.current = t), P))
                  e4(
                    "lq:".concat(e.price, ":").concat(e.side),
                    S,
                    "ltr",
                    650,
                    () => {
                      var t;
                      let r = e6();
                      if (!r) return null;
                      let n = r.Y(e.price);
                      return null == n
                        ? null
                        : {
                            x0: Math.max(
                              0,
                              (null != (t = r.X(e.time)) ? t : 0) - 14,
                            ),
                            x1: r.W,
                            y0: n - 20,
                            y1: n + 20,
                          };
                    },
                  );
              }
            }
            ((ti.current = T),
              null == (t = te.current) || t.setAvoid(k),
              tl(),
              t2());
          }, [E, t2, y, x, tX, _, ee, t9, tl]),
          (0, n.jsxs)("div", {
            className: "relative w-full",
            dir: "ltr",
            children: [
              (0, n.jsx)("div", {
                ref: ez,
                className: "w-full",
                style: { height: T },
              }),
              tB &&
                (0, n.jsxs)("div", {
                  className: "absolute inset-0",
                  children: [
                    (0, n.jsx)(j.u, {}),
                    (0, n.jsx)("div", {
                      className:
                        "absolute inset-0 flex items-center justify-center",
                      children: (0, n.jsx)(Y, { size: 120 }),
                    }),
                  ],
                }),
              !tB &&
                t_ &&
                (0, n.jsxs)("div", {
                  dir: ev,
                  className:
                    "pointer-events-none absolute right-2 top-2 z-10 flex items-center gap-1.5 rounded-full border border-amber-500/40 bg-black/70 px-2.5 py-1 text-[10.5px] font-medium text-amber-400",
                  children: [
                    (0, n.jsx)("span", {
                      className:
                        "h-1.5 w-1.5 animate-pulse rounded-full bg-amber-500",
                    }),
                    eh("chart.degraded"),
                  ],
                }),
              t0 &&
                tZ &&
                (0, n.jsxs)("div", {
                  className:
                    "pointer-events-none absolute left-2 top-2 z-10 max-w-[92%] rounded-md border border-white/10 bg-black/80 px-2.5 py-1.5 font-mono text-[10px] leading-relaxed text-gold/90",
                  children: [
                    (0, n.jsxs)("div", {
                      children: [
                        "src: ",
                        tZ.source,
                        " \xb7 candles: ",
                        tZ.count,
                        " \xb7 ",
                        x,
                      ],
                    }),
                    (0, n.jsxs)("div", {
                      children: ["last(ET): ", tZ.lastCandleIso],
                    }),
                    (0, n.jsxs)("div", {
                      children: [
                        "session: ",
                        t1.label,
                        " \xb7 open: ",
                        String(t1.open),
                      ],
                    }),
                    (0, n.jsx)("div", {
                      className:
                        "mt-1 border-t border-white/10 pt-1 text-white/70",
                      children: "poll log (newest first):",
                    }),
                    tQ.map((e, t) =>
                      (0, n.jsx)(
                        "div",
                        {
                          className: "whitespace-nowrap text-white/80",
                          children: e,
                        },
                        t,
                      ),
                    ),
                  ],
                }),
              !tB &&
                (0, n.jsx)("div", {
                  className:
                    "pointer-events-none absolute bottom-0 right-0 z-10 px-1 py-0.5 font-mono text-[9px] leading-none tracking-wide text-muted-foreground/70",
                  children: "ET",
                }),
              t1.open &&
                !tB &&
                0 === tj &&
                (0, n.jsxs)("div", {
                  className:
                    "pointer-events-none absolute inset-0 flex flex-col items-center justify-center gap-1.5",
                  children: [
                    (0, n.jsx)("span", {
                      className:
                        "rounded-full border border-white/10 bg-card/80 px-3 py-1 text-xs font-semibold text-foreground/80",
                      children: t_
                        ? "Market data unavailable"
                        : "Awaiting market data",
                    }),
                    (0, n.jsx)("span", {
                      className: "text-[11px] text-muted-foreground",
                      children: t_
                        ? "Try another market. The feed is being restored."
                        : "Live feed will resume automatically",
                    }),
                  ],
                }),
            ],
          })
        );
      }
    },
    85269: (e) => {
      e.exports = {
        logo: "exunu-loader_logo__s_aQj",
        draw: "exunu-loader_draw__uyZYy",
        professionalLoader: "exunu-loader_professionalLoader__T_CnP",
        outer: "exunu-loader_outer__D9b6Q",
        top: "exunu-loader_top__TBVQ0",
        bottom: "exunu-loader_bottom__qOygD",
        dot: "exunu-loader_dot__pzKLQ",
      };
    },
    91053: (e, t, r) => {
      "use strict";
      r.d(t, { B4: () => c, fE: () => o, n$: () => T });
      var n = r(27330),
        a = r(11959),
        i = r(20955),
        l = r(57047);
      let o = 26,
        s = {
          approach: [
            [0, 0],
            [0.45, 0.7],
            [0.62, 0.48],
            [1, 1],
          ],
          first: [
            [0, 0],
            [0.4, 0.62],
            [0.56, 0.38],
            [1, 1],
          ],
          second: [
            [0, 0],
            [0.2, -0.26],
            [0.58, 0.64],
            [0.72, 0.44],
            [1, 1],
          ],
        },
        u = (e, t, r) =>
          s[r].map((r) => {
            let [n, a] = r;
            return {
              time: e.time + (t.time - e.time) * n,
              price: e.price + (t.price - e.price) * a,
            };
          });
      function c(e) {
        var t, r;
        let n,
          { entry: a, stop: i, iv: l, lastTime: s } = e,
          c = null != (t = e.tp2) ? t : e.tp1;
        if (
          !Number.isFinite(a) ||
          !Number.isFinite(i) ||
          i === a ||
          null == c ||
          !(l > 0)
        )
          return null;
        let d = i > a,
          h = null != e.tp2 ? e.tp1 : void 0;
        n = e.pending
          ? s + 5 * l
          : null == e.signalAt
            ? s
            : Math.min(s, Math.floor(e.signalAt / l) * l);
        let f = s + (e.pending ? o : o - 2) * l,
          p = f - n,
          m = { time: n + p * (e.pending ? 0.03 : 0.02), price: a },
          g = { time: n + 0.56 * p, price: null != h ? h : a + (c - a) * 0.5 },
          w = { time: f - 0.04 * p, price: c },
          v = e.pending
            ? [
                ...u(
                  { time: s, price: null != (r = e.lastClose) ? r : a },
                  m,
                  "approach",
                ),
                ...u(m, g, "first").slice(1),
                ...u(g, w, "second").slice(1),
              ]
            : [...u(m, g, "first"), ...u(g, w, "second").slice(1)];
        return {
          left: n,
          right: f,
          mid: n + 0.5 * p,
          entry: a,
          stop: i,
          tp1: h,
          far: c,
          sell: d,
          path: v,
        };
      }
      let d = () => (0, l.gG)().tradeRed,
        h = () => (0, l.gG)().tradeGreen,
        f = (e, t) => "rgba(".concat(e, ",").concat(t, ")"),
        p = function (e) {
          let t =
              arguments.length > 1 && void 0 !== arguments[1]
                ? arguments[1]
                : 0,
            r =
              arguments.length > 2 && void 0 !== arguments[2]
                ? arguments[2]
                : 1;
          return Math.min(r, Math.max(t, e));
        };
      function m(e, t, r) {
        var n;
        if (!e) return { entry: 1, risk: 1, reward: 1, path: t, done: !0 };
        let i = e.dur > 0 ? (0, a.rn)(p((r - e.at) / e.dur)) : 1,
          l = e.stage,
          o = (e) => (l > e ? 1 : l === e ? i : 0),
          s =
            l > 3
              ? t
              : 3 === l
                ? p((null != (n = e.leg) ? n : 0) + i, 0, t)
                : 0;
        return { entry: o(0), risk: o(1), reward: o(2), path: s, done: l > 3 };
      }
      function g(e, t, r, n, a) {
        let i = Math.round(n) + 0.5;
        (e.save(),
          (e.strokeStyle = a),
          (e.lineWidth = 1),
          e.beginPath(),
          e.moveTo(t, i),
          e.lineTo(r, i),
          e.stroke(),
          e.restore());
      }
      let w = (e, t, r) => t + Math.sign(e.yE - t || 1) * r;
      function v(e, t, r, n, a, i, l) {
        let o =
            arguments.length > 7 && void 0 !== arguments[7]
              ? arguments[7]
              : "left",
          s = arguments.length > 8 && void 0 !== arguments[8] && arguments[8];
        (e.save(), (e.font = i), (e.letterSpacing = "0.5px"));
        let u = e.measureText(t).width,
          c = Math.max(9, 1.85 * l),
          d = Math.max(3, 0.7 * l),
          h = u + 2 * d,
          p = "left" === o ? r : r - h,
          m = Math.round(n - c / 2);
        (e.beginPath(),
          e.roundRect(p, m, h, c, c / 2),
          (e.fillStyle = f(a, 0.16)),
          e.fill(),
          (e.fillStyle = s ? f(a, 0.78) : "rgb(".concat(a, ")")),
          (e.textBaseline = "middle"),
          (e.textAlign = "left"),
          e.fillText(t, p + d, m + c / 2 + 0.5),
          e.restore());
      }
      class b {
        draw(e) {
          let t = this.p,
            r = t.geo();
          if (!r || !t.spec) return;
          let n = m(t.spec.draw, r.path.length - 1, performance.now());
          (n.done || t.keepAnimating(),
            e.useMediaCoordinateSpace((e) => {
              let { context: t, mediaSize: a } = e;
              "fill" === this.layer
                ? this.fills(t, r, n)
                : this.ink(t, r, n, a.width);
            }));
        }
        fills(e, t, r) {
          let n = t.x1 - t.x0,
            a = (r, a, i) => {
              if (a <= 0) return;
              let o = t.yE + (r - t.yE) * a;
              if (0.5 > Math.abs(o - t.yE)) return;
              let s = e.createLinearGradient(0, t.yE, 0, o),
                [u, c] = (0, l.gG)().tradeFill;
              (s.addColorStop(0, f(i, u)),
                s.addColorStop(1, f(i, c)),
                (e.fillStyle = s),
                e.fillRect(t.x0, Math.min(t.yE, o), n, Math.abs(o - t.yE)));
            };
          (a(t.yS, r.risk, d()), a(t.yT2, r.reward, h()));
        }
        ink(e, t, r, n) {
          let a = this.p.spec,
            o = t.x1 - t.x0,
            s = i.t3 * (0, i.tT)(n),
            u = (0, l.gG)().trade;
          (r.entry > 0 && g(e, t.x0, t.x0 + o * r.entry, t.yE, f(u, 0.5)),
            r.risk > 0 &&
              g(e, t.x0, t.x1, t.yE + (t.yS - t.yE) * r.risk, f(d(), 0.95)),
            r.reward > 0 &&
              g(e, t.x0, t.x1, t.yE + (t.yT2 - t.yE) * r.reward, f(h(), 0.95)));
          let c =
            null != t.yT1 &&
            r.reward > 0 &&
            Math.abs(t.yT1 - t.yE) <= Math.abs((t.yT2 - t.yE) * r.reward);
          c && null != t.yT1 && g(e, t.x0, t.x1, t.yT1, f(h(), 0.38));
          let p = (0, i.Cl)(1, 700, n),
            m = 1.45 * s,
            b = t.x0 + 0.7 * s;
          if (
            (r.risk >= 1 && v(e, "SL", b, w(t, t.yS, m), d(), p, s),
            c && null != t.yT1 && v(e, "TP1", b, w(t, t.yT1, m), h(), p, s),
            r.reward >= 1 &&
              v(e, null != a.tp2 ? "TP2" : "TP1", b, w(t, t.yT2, m), h(), p, s),
            r.reward >= 1)
          ) {
            var y, x;
            let r =
              Math.abs(
                (null != (x = null != (y = a.tp2) ? y : a.tp1) ? x : a.entry) -
                  a.entry,
              ) / Math.abs(a.stop - a.entry);
            v(
              e,
              "R:R 1:".concat(r.toFixed(1)),
              t.x1 - 0.7 * s,
              t.yE + Math.sign(t.yT2 - t.yE || -1) * m,
              u,
              p,
              s,
              "right",
              !0,
            );
          }
          if (r.path > 0 && t.path.length > 1) {
            let n = Math.floor(r.path),
              a = r.path - n,
              i = t.path.slice(0, n + 1);
            if (n < t.path.length - 1 && a > 0) {
              let e = t.path[n],
                r = t.path[n + 1];
              i.push({ x: e.x + (r.x - e.x) * a, y: e.y + (r.y - e.y) * a });
            }
            let l = r.path >= t.path.length - 1,
              o = l
                ? (function (e, t) {
                    if (e.length < 2) return e;
                    let r = e[e.length - 2],
                      n = e[e.length - 1],
                      a = Math.hypot(n.x - r.x, n.y - r.y);
                    if (a <= 4) return e;
                    let i = (a - 4) / a;
                    return [
                      ...e.slice(0, -1),
                      { x: r.x + (n.x - r.x) * i, y: r.y + (n.y - r.y) * i },
                    ];
                  })(i, 4)
                : i;
            if (
              (e.save(),
              (e.lineJoin = "round"),
              (e.lineCap = "round"),
              (e.strokeStyle = f(u, 0.9)),
              (e.lineWidth = 1.5),
              e.beginPath(),
              o.forEach((t, r) =>
                r ? e.lineTo(t.x, t.y) : e.moveTo(t.x, t.y),
              ),
              e.stroke(),
              (e.fillStyle = f(u, 0.95)),
              e.beginPath(),
              e.arc(i[0].x, i[0].y, 2, 0, 2 * Math.PI),
              e.fill(),
              l)
            ) {
              let r = t.path.length;
              (!(function (e, t, r, n, a) {
                let i = Math.atan2(t.y - r.y, t.x - r.x),
                  l = t.x - 7 * Math.cos(i),
                  o = t.y - 7 * Math.sin(i);
                (e.beginPath(),
                  e.moveTo(t.x, t.y),
                  e.lineTo(l + 3.4 * Math.sin(i), o - 3.4 * Math.cos(i)),
                  e.lineTo(l - a * Math.sin(i), o + a * Math.cos(i)),
                  e.closePath());
              })(e, t.path[r - 1], t.path[r - 2], 7, 3.4),
                e.fill());
            }
            e.restore();
          }
        }
        constructor(e, t) {
          ((this.p = e), (this.layer = t));
        }
      }
      class y {
        price() {
          var e;
          let t = this.p.spec;
          if (t)
            return "entry" === this.which
              ? t.entry
              : "sl" === this.which
                ? t.stop
                : "tp1" === this.which
                  ? null != t.tp2
                    ? t.tp1
                    : void 0
                  : null != (e = t.tp2)
                    ? e
                    : t.tp1;
        }
        coordinate() {
          var e;
          let t = this.price(),
            r =
              null != t
                ? null == (e = this.p.series)
                  ? void 0
                  : e.priceToCoordinate(t)
                : null;
          return null != r ? r : -1e3;
        }
        text() {
          var e, t;
          let r = this.price(),
            n =
              null != (t = null == (e = this.p.spec) ? void 0 : e.decimals)
                ? t
                : 2;
          return null != r
            ? r.toLocaleString("en-US", {
                minimumFractionDigits: n,
                maximumFractionDigits: n,
              })
            : "";
        }
        textColor() {
          return "entry" === this.which
            ? "#f4f4f5"
            : "sl" === this.which
              ? "#ffffff"
              : "#04140a";
        }
        backColor() {
          return "entry" === this.which
            ? "#3f3f46"
            : "sl" === this.which
              ? "rgb(".concat(d(), ")")
              : "rgb(".concat(h(), ")");
        }
        visible() {
          var e, t;
          let r = this.p.spec;
          if (!r || null == this.price()) return !1;
          let n = m(r.draw, 1, performance.now());
          if ("entry" === this.which) return n.entry >= 1;
          if ("sl" === this.which) return n.risk >= 1;
          if ("tp2" === this.which) return n.reward >= 1;
          let a = Math.abs((null != (e = r.tp2) ? e : r.entry) - r.entry);
          return (
            a > 0 &&
            Math.abs((null != (t = r.tp1) ? t : r.entry) - r.entry) <=
              a * n.reward
          );
        }
        tickVisible() {
          return !1;
        }
        constructor(e, t) {
          ((this.p = e), (this.which = t));
        }
      }
      class x {
        zOrder() {
          return "fill" === this.layer ? "bottom" : "top";
        }
        renderer() {
          return this.r;
        }
        constructor(e, t) {
          ((this.layer = t), (this.r = new b(e, t)));
        }
      }
      class T {
        attached(e) {
          ((this.series = e.series),
            (this.chart = e.chart),
            (this.requestUpdate = e.requestUpdate),
            this.keepAnimating());
        }
        detached() {
          (this.raf &&
            "function" == typeof cancelAnimationFrame &&
            cancelAnimationFrame(this.raf),
            (this.raf = 0),
            (this.series = null),
            (this.chart = null),
            (this.requestUpdate = void 0));
        }
        paneViews() {
          return this.views;
        }
        priceAxisViews() {
          return this.axis;
        }
        update(e) {
          ((this.spec = e), this.keepAnimating());
        }
        autoscaleInfo() {
          let e = this.spec;
          if (!e) return null;
          let t = [e.entry, e.stop, e.tp1, e.tp2].filter(
            (e) => null != e && Number.isFinite(e),
          );
          return t.length
            ? {
                priceRange: {
                  minValue: Math.min(...t),
                  maxValue: Math.max(...t),
                },
              }
            : null;
        }
        keepAnimating() {
          !this.raf &&
            this.requestUpdate &&
            "function" == typeof requestAnimationFrame &&
            (this.raf = requestAnimationFrame(() => {
              var e;
              ((this.raf = 0),
                null == (e = this.requestUpdate) || e.call(this));
            }));
        }
        shape() {
          let e = this.spec,
            t = this.series;
          if (!e) return null;
          if (e.shape) return e.shape;
          if (!t) return null;
          let r = t.data(),
            n = r.length;
          if (!n) return null;
          let a = Number(r[n - 1].time),
            i = n > 1 ? a - Number(r[n - 2].time) : 0;
          return c({
            entry: e.entry,
            stop: e.stop,
            tp1: e.tp1,
            tp2: e.tp2,
            pending: e.pending,
            signalAt: e.startTime,
            lastTime: a,
            lastClose: r[n - 1].close,
            iv: i > 0 ? i : 900,
          });
        }
        geo() {
          let e = this.shape(),
            t = this.chart,
            r = this.series;
          if (!e || !t || !r) return null;
          let a = (e) => (0, n.v0)(t, r, e),
            i = (e) => {
              let t = r.priceToCoordinate(e);
              return null != t && Number.isFinite(t) ? t : null;
            },
            l = a(e.left),
            o = a(e.right),
            s = a(e.mid),
            u = i(e.entry),
            c = i(e.stop),
            d = i(e.far);
          if (
            null == l ||
            null == o ||
            null == s ||
            null == u ||
            null == c ||
            null == d
          )
            return null;
          let h = null != e.tp1 ? i(e.tp1) : null,
            f = [];
          for (let t of e.path) {
            let e = a(t.time),
              r = i(t.price);
            if (null == e || null == r) return null;
            f.push({ x: e, y: r });
          }
          return {
            x0: l,
            x1: o,
            xm: s,
            yE: u,
            yS: c,
            yT1: h,
            yT2: d,
            sell: e.sell,
            path: f,
          };
        }
        constructor(e) {
          ((this.spec = e),
            (this.series = null),
            (this.chart = null),
            (this.raf = 0),
            (this.views = [new x(this, "fill"), new x(this, "ink")]),
            (this.axis = [
              new y(this, "entry"),
              new y(this, "sl"),
              new y(this, "tp1"),
              new y(this, "tp2"),
            ]));
        }
      }
    },
    93059: (e, t, r) => {
      "use strict";
      r.d(t, { Q: () => n });
      let n = {
        "page.title": {
          en: "AI Analysis",
          ar: "التحليل بالذكاء الاصطناعي",
          fr: "Analyse IA",
        },
        "page.risk": {
          en: "Trading involves risk. Past performance does not guarantee future results.",
          ar: "ينطوي التداول على مخاطر، والأداء السابق لا يضمن النتائج المستقبلية.",
          fr: "Le trading comporte des risques. Les performances pass\xe9es ne pr\xe9jugent pas des performances futures.",
        },
        "side.BUY": { en: "BUY", ar: "شراء", fr: "ACHAT" },
        "side.SELL": { en: "SELL", ar: "بيع", fr: "VENTE" },
        pips: { en: "{pips} pips", ar: "{pips} نقطة", fr: "{pips} pips" },
        "pips.unit": { en: "PIPS", ar: "نقطة", fr: "PIPS" },
        close: { en: "Close", ar: "إغلاق", fr: "Fermer" },
        "toast.paused": {
          en: "AI analysis is paused for maintenance. Please check back soon.",
          ar: "التحليل بالذكاء الاصطناعي متوقف مؤقتًا للصيانة. يُرجى العودة بعد قليل.",
          fr: "L’analyse IA est en pause pour maintenance. Revenez un peu plus tard.",
        },
        "toast.failed": {
          en: "Analysis failed",
          ar: "تعذّر إكمال التحليل",
          fr: "\xc9chec de l’analyse",
        },
        "toast.saveFailed": {
          en: "Could not save",
          ar: "تعذّر الحفظ",
          fr: "Enregistrement impossible",
        },
        "toast.tradeUpdated": {
          en: "Trade updated. {summary}",
          ar: "تم تحديث الصفقة. {summary}",
          fr: "Trade mis \xe0 jour. {summary}",
        },
        "toast.unreachable": {
          en: "Could not reach the server.",
          ar: "تعذّر الاتصال بالخادم.",
          fr: "Impossible de joindre le serveur.",
        },
        "toast.tradeWithdrawn": {
          en: "EXUNU withdrew this trade. It no longer applies.",
          ar: "سحبت EXUNU هذه الصفقة، ولم تعد قائمة.",
          fr: "EXUNU a retir\xe9 ce trade, il ne s’applique plus.",
        },
        "toast.tradeClosed": {
          en: "Trade closed at {price} \xb7 {pips} pips",
          ar: "أُغلقت الصفقة عند {price} \xb7 {pips} نقطة",
          fr: "Trade cl\xf4tur\xe9 \xe0 {price} \xb7 {pips} pips",
        },
        "age.justNow": { en: "just now", ar: "الآن", fr: "\xe0 l’instant" },
        "age.min": {
          en: { other: "{count} min ago" },
          ar: {
            one: "منذ دقيقة",
            two: "منذ دقيقتين",
            few: "منذ {count} دقائق",
            other: "منذ {count} دقيقة",
          },
          fr: { one: "il y a {count} min", other: "il y a {count} min" },
        },
        "age.h": {
          en: { other: "{count}h ago" },
          ar: {
            one: "منذ ساعة",
            two: "منذ ساعتين",
            few: "منذ {count} ساعات",
            other: "منذ {count} ساعة",
          },
          fr: { one: "il y a {count} h", other: "il y a {count} h" },
        },
        "age.d": {
          en: { other: "{count}d ago" },
          ar: {
            one: "منذ يوم",
            two: "منذ يومين",
            few: "منذ {count} أيام",
            many: "منذ {count} يومًا",
            other: "منذ {count} يوم",
          },
          fr: { one: "il y a {count} jour", other: "il y a {count} jours" },
        },
        "agent.scanning": {
          en: "Scanning the chart",
          ar: "يفحص الرسم البياني",
          fr: "Analyse du graphique",
        },
        "agent.nothing": {
          en: "Nothing valid in my scope on this scan",
          ar: "لا شيء صالح ضمن نطاقي في هذا الفحص",
          fr: "Rien de valable dans mon p\xe9rim\xe8tre sur cette analyse",
        },
        "bar.selectPair": {
          en: "Select pair",
          ar: "اختر الزوج",
          fr: "Choisir la paire",
        },
        "bar.timeframe": {
          en: "Timeframe",
          ar: "الإطار الزمني",
          fr: "Unit\xe9 de temps",
        },
        "bar.recommended": {
          en: "Recommended",
          ar: "موصى به",
          fr: "Recommand\xe9e",
        },
        "pair.EUR/USD": {
          en: "Euro / U.S. Dollar",
          ar: "اليورو / الدولار الأمريكي",
          fr: "Euro / dollar am\xe9ricain",
        },
        "pair.XAU/USD": {
          en: "Gold / U.S. Dollar",
          ar: "الذهب / الدولار الأمريكي",
          fr: "Or / dollar am\xe9ricain",
        },
        "pair.GBP/USD": {
          en: "British Pound / U.S. Dollar",
          ar: "الجنيه الإسترليني / الدولار الأمريكي",
          fr: "Livre sterling / dollar am\xe9ricain",
        },
        "pair.USD/JPY": {
          en: "U.S. Dollar / Japanese Yen",
          ar: "الدولار الأمريكي / الين الياباني",
          fr: "Dollar am\xe9ricain / yen japonais",
        },
        "pair.GBP/JPY": {
          en: "British Pound / Japanese Yen",
          ar: "الجنيه الإسترليني / الين الياباني",
          fr: "Livre sterling / yen japonais",
        },
        "pair.NAS100": {
          en: "Nasdaq 100 Index",
          ar: "مؤشر ناسداك 100",
          fr: "Indice Nasdaq 100",
        },
        "pair.US30": {
          en: "Dow Jones 30 Index",
          ar: "مؤشر داو جونز 30",
          fr: "Indice Dow Jones 30",
        },
        "pair.USTEC": {
          en: "Nasdaq 100 Index",
          ar: "مؤشر ناسداك 100",
          fr: "Indice Nasdaq 100",
        },
        "pair.US500": {
          en: "S&P 500 Index",
          ar: "مؤشر إس آند بي 500",
          fr: "Indice S&P 500",
        },
        "pair.BTC/USD": {
          en: "Bitcoin / U.S. Dollar",
          ar: "البيتكوين / الدولار الأمريكي",
          fr: "Bitcoin / dollar am\xe9ricain",
        },
        "status.live": {
          en: "Live • {time}",
          ar: "مباشر • {time}",
          fr: "En direct • {time}",
        },
        "status.updated": {
          en: "Updated • {time}",
          ar: "آخر تحديث • {time}",
          fr: "Mis \xe0 jour • {time}",
        },
        "chart.degraded": {
          en: "Live data degraded. Reconnecting…",
          ar: "البيانات المباشرة متقطعة. جارٍ إعادة الاتصال…",
          fr: "Donn\xe9es en direct d\xe9grad\xe9es. Reconnexion…",
        },
        "status.delayed": {
          en: "Delayed {age} • {time}",
          ar: "متأخر {age} • {time}",
          fr: "Retard de {age} • {time}",
        },
        "status.underMinute": {
          en: "under a minute",
          ar: "أقل من دقيقة",
          fr: "moins d’une minute",
        },
        "status.min": {
          en: { other: "{count} min" },
          ar: {
            one: "دقيقة",
            two: "دقيقتين",
            few: "{count} دقائق",
            other: "{count} دقيقة",
          },
          fr: { one: "{count} min", other: "{count} min" },
        },
        "status.h": {
          en: { other: "{count} h" },
          ar: {
            one: "ساعة",
            two: "ساعتين",
            few: "{count} ساعات",
            other: "{count} ساعة",
          },
          fr: { one: "{count} h", other: "{count} h" },
        },
        "session.newYork": {
          en: "New York Session",
          ar: "جلسة نيويورك",
          fr: "Session de New York",
        },
        "session.london": {
          en: "London Session",
          ar: "جلسة لندن",
          fr: "Session de Londres",
        },
        "session.asia": {
          en: "Asian Session",
          ar: "جلسة آسيا",
          fr: "Session asiatique",
        },
        "session.sydney": {
          en: "Sydney Session",
          ar: "جلسة سيدني",
          fr: "Session de Sydney",
        },
        "session.closed": {
          en: "Market Closed",
          ar: "السوق مغلق",
          fr: "March\xe9 ferm\xe9",
        },
        "ready.status": { en: "Ready", ar: "جاهز", fr: "Pr\xeat" },
        "ready.agents": {
          en: "Four AI agents standing by",
          ar: "الوكلاء الأربعة بانتظارك",
          fr: "Quatre agents IA pr\xeats",
        },
        "ready.title": {
          en: "Ready for AI Analysis",
          ar: "جاهز للتحليل بالذكاء الاصطناعي",
          fr: "Pr\xeat pour l’analyse IA",
        },
        "ready.brand": { en: "EXUNU AI", ar: "EXUNU AI", fr: "EXUNU AI" },
        "ready.analyst": {
          en: "Your personal market analyst",
          ar: "محلّلك الشخصي للسوق",
          fr: "Votre analyste de march\xe9 personnel",
        },
        "ready.readOn": {
          en: "Get a full market read on {asset}",
          ar: "احصل على قراءة كاملة لسوق {asset}",
          fr: "Une lecture compl\xe8te du march\xe9 sur {asset}",
        },
        "ready.view": {
          en: "Multi-timeframe analysis, key levels, and a clear view of the next move.",
          ar: "تحليل على عدة فريمات، والمستويات المهمة، ورؤية واضحة للحركة القادمة.",
          fr: "Analyse sur plusieurs unit\xe9s de temps, niveaux cl\xe9s et une vision claire du prochain mouvement.",
        },
        "ready.analyzeNow": {
          en: "Analyze {asset} Now",
          ar: "حلّل {asset} الآن",
          fr: "Analyser {asset} maintenant",
        },
        "ready.desc": {
          en: "Four agents analyze the market and build one trade setup: entry, stop loss and target.",
          ar: "يحلّل أربعة وكلاء السوق ويبنون إعداد صفقة واحدًا: الدخول ووقف الخسارة والهدف.",
          fr: "Quatre agents analysent le march\xe9 et construisent un setup de trade\xa0: entr\xe9e, stop loss et objectif.",
        },
        "ready.start": {
          en: "Start AI Analysis",
          ar: "ابدأ التحليل بالذكاء الاصطناعي",
          fr: "Lancer l’analyse IA",
        },
        "paused.title": {
          en: "Analysis Paused",
          ar: "التحليل متوقف مؤقتًا",
          fr: "Analyse en pause",
        },
        "paused.desc": {
          en: "The EXUNU AI is paused for maintenance. It will be back shortly. Check again soon.",
          ar: "الذكاء الاصطناعي في EXUNU متوقف مؤقتًا للصيانة، وسيعود قريبًا. تحقّق مرة أخرى بعد قليل.",
          fr: "L’IA d’EXUNU est en pause pour maintenance. Elle sera bient\xf4t de retour. Revenez un peu plus tard.",
        },
        "paused.pill": { en: "Paused", ar: "متوقف", fr: "En pause" },
        "paused.mark": {
          en: "Analysis paused",
          ar: "التحليل متوقف مؤقتًا",
          fr: "Analyse en pause",
        },
        "panel.title": {
          en: "Analyzing the market...",
          ar: "جارٍ تحليل السوق...",
          fr: "Analyse du march\xe9...",
        },
        "panel.desc": {
          en: "Our AI agents are scanning key market data in real-time to identify high-probability setups.",
          ar: "يفحص وكلاء الذكاء الاصطناعي بيانات السوق الرئيسية لحظة بلحظة لاكتشاف الإعدادات عالية الاحتمال.",
          fr: "Nos agents IA analysent en temps r\xe9el les donn\xe9es cl\xe9s du march\xe9 pour rep\xe9rer les setups \xe0 forte probabilit\xe9.",
        },
        "panel.completed": { en: "Completed", ar: "اكتمل", fr: "Termin\xe9" },
        "panel.queued": { en: "Queued", ar: "في الانتظار", fr: "En attente" },
        "panel.thinking": { en: "Thinking…", ar: "يفكّر…", fr: "R\xe9flexion…" },
        "hero.buy": { en: "Buy", ar: "شراء", fr: "Achat" },
        "hero.sell": { en: "Sell", ar: "بيع", fr: "Vente" },
        "hero.live": {
          en: "Live signal",
          ar: "إشارة مباشرة",
          fr: "Signal en direct",
        },
        "hero.close": {
          en: "Close this trade",
          ar: "أغلق هذه الصفقة",
          fr: "Cl\xf4turer ce trade",
        },
        "poi.ob": {
          en: "Order Block Entry",
          ar: "دخول من منطقة OB",
          fr: "Entr\xe9e sur order block",
        },
        "poi.fvg": {
          en: "Fair Value Gap Entry",
          ar: "دخول من فجوة FVG",
          fr: "Entr\xe9e sur fair value gap",
        },
        "poi.breaker": {
          en: "Breaker Entry",
          ar: "دخول من Breaker",
          fr: "Entr\xe9e sur breaker",
        },
        "poi.inversion": {
          en: "Inverse FVG Entry",
          ar: "دخول من FVG معكوسة",
          fr: "Entr\xe9e sur FVG invers\xe9",
        },
        "poi.structural": {
          en: "Structural Entry — No Institutional POI",
          ar: "دخول هيكلي — بلا POI مؤسسية",
          fr: "Entr\xe9e structurelle — sans POI institutionnel",
        },
        "poi.market": {
          en: "Market Entry — No Institutional POI",
          ar: "دخول بسعر السوق — بلا POI مؤسسية",
          fr: "Entr\xe9e au march\xe9 — sans POI institutionnel",
        },
        "level.entry": {
          en: "ENTRY PRICE",
          ar: "سعر الدخول",
          fr: "PRIX D’ENTR\xc9E",
        },
        "level.breakeven": { en: "BREAKEVEN", ar: "التعادل", fr: "BREAKEVEN" },
        "level.sl": {
          en: "STOP LOSS (SL)",
          ar: "وقف الخسارة (SL)",
          fr: "STOP LOSS (SL)",
        },
        "level.tp1": {
          en: "TAKE PROFIT (TP1)",
          ar: "جني الأرباح (TP1)",
          fr: "TAKE PROFIT (TP1)",
        },
        "level.tp2": {
          en: "TAKE PROFIT (TP2)",
          ar: "جني الأرباح (TP2)",
          fr: "TAKE PROFIT (TP2)",
        },
        "copy.label": {
          en: "Copy {label}",
          ar: "نسخ {label}",
          fr: "Copier {label}",
        },
        "copy.failed": {
          en: "Could not copy",
          ar: "تعذّر النسخ",
          fr: "Copie impossible",
        },
        "band.risk": { en: "Risk", ar: "المخاطرة", fr: "Risque" },
        "band.stop": { en: "Stop", ar: "الوقف", fr: "Stop" },
        "band.be": { en: "BE", ar: "تعادل", fr: "BE" },
        "band.rr": { en: "RR", ar: "RR", fr: "RR" },
        "band.noRisk": { en: "NO RISK", ar: "بلا مخاطرة", fr: "SANS RISQUE" },
        "band.reward": { en: "Reward", ar: "العائد", fr: "Gain" },
        "stage.tracking": { en: "Tracking", ar: "قيد المتابعة", fr: "Suivi" },
        "stage.tp1Reached": {
          en: "TP1 Reached",
          ar: "تم بلوغ TP1",
          fr: "TP1 atteint",
        },
        "stage.runningToTp2": {
          en: "Running to TP2",
          ar: "مستمرة نحو TP2",
          fr: "Cap sur TP2",
        },
        "stage.targetComplete": {
          en: "Target Complete",
          ar: "اكتمل الهدف",
          fr: "Objectif accompli",
        },
        "stage.bothReached": {
          en: "Both targets reached",
          ar: "تم بلوغ الهدفين",
          fr: "Deux objectifs atteints",
        },
        "stage.tradeComplete": {
          en: "Trade complete",
          ar: "اكتملت الصفقة",
          fr: "Trade termin\xe9",
        },
        "stage.stoppedOut": {
          en: "Stopped Out",
          ar: "أُغلقت بالوقف",
          fr: "Stopp\xe9",
        },
        "stage.slHit": {
          en: "Stop loss hit",
          ar: "ضُرب وقف الخسارة",
          fr: "Stop loss touch\xe9",
        },
        "stage.tradeClosed": {
          en: "Trade closed",
          ar: "أُغلقت الصفقة",
          fr: "Trade cl\xf4tur\xe9",
        },
        "stage.targetReached": {
          en: "Target reached",
          ar: "تم بلوغ الهدف",
          fr: "Objectif atteint",
        },
        "stage.breakeven": { en: "Breakeven", ar: "تعادل", fr: "Breakeven" },
        "stage.stoppedAtEntry": {
          en: "Stopped at entry",
          ar: "أُغلقت عند الدخول",
          fr: "Stopp\xe9 \xe0 l’entr\xe9e",
        },
        "track.stop": { en: "Stop", ar: "الوقف", fr: "Stop" },
        "track.entry": { en: "Entry", ar: "الدخول", fr: "Entr\xe9e" },
        "track.breakeven": { en: "Breakeven", ar: "التعادل", fr: "Breakeven" },
        "track.open": {
          en: "\xb7 Open {time}",
          ar: "\xb7 مفتوحة منذ {time}",
          fr: "\xb7 Depuis {time}",
        },
        "track.to": {
          en: "to {name}",
          ar: "حتى {name}",
          fr: "jusqu’\xe0 {name}",
        },
        "track.openResult": {
          en: "Open result {pips} pips",
          ar: "النتيجة الحالية {pips} نقطة",
          fr: "R\xe9sultat en cours\xa0: {pips} pips",
        },
        "track.starting": {
          en: "Starting tracking",
          ar: "جارٍ بدء المتابعة",
          fr: "D\xe9marrage du suivi",
        },
        "track.firstPrice": {
          en: "Tracking starts with the first live price",
          ar: "تبدأ المتابعة مع أول سعر مباشر",
          fr: "Le suivi d\xe9marre avec le premier prix en direct",
        },
        "elapsed.m": { en: "{m}m", ar: "{m} د", fr: "{m} min" },
        "elapsed.hm": {
          en: "{h}h {m}m",
          ar: "{h} س {m} د",
          fr: "{h} h {m} min",
        },
        "elapsed.dh": { en: "{d}d {h}h", ar: "{d} ي {h} س", fr: "{d} j {h} h" },
        "wait.notify": {
          en: "We'll send you a notification as soon as the trade is ready.",
          ar: "سنرسل إليك إشعارًا فور جاهزية الصفقة.",
          fr: "Nous vous enverrons une notification d\xe8s que le trade sera pr\xeat.",
        },
        "wait.marketClosed": {
          en: "Market closed",
          ar: "السوق مغلق",
          fr: "March\xe9 ferm\xe9",
        },
        "wait.session.closed": {
          en: "The FX market is closed. It reopens Sunday at 17:00 ET.",
          ar: "سوق الفوركس مغلق، ويُفتح من جديد يوم الأحد الساعة 17:00 ET.",
          fr: "Le march\xe9 des changes est ferm\xe9. Il rouvre dimanche \xe0 17\xa0h, heure de New York.",
        },
        "wait.session.asian": {
          en: "The Asian session often gives no trade. The AI takes one here only when the setup is strong enough to stand on its own.",
          ar: "غالبًا لا تعطي الجلسة الآسيوية صفقة، ولا يأخذ الذكاء الاصطناعي صفقة فيها إلا إذا كان الإعداد قويًا بما يكفي وحده.",
          fr: "La session asiatique ne donne souvent aucun trade. L’IA n’en prend un ici que si le setup est assez solide \xe0 lui seul.",
        },
        "wait.noTrade": {
          en: "No trade yet",
          ar: "لا صفقة بعد",
          fr: "Pas encore de trade",
        },
        "wait.newAnalysis": {
          en: "New Analysis",
          ar: "تحليل جديد",
          fr: "Nouvelle analyse",
        },
        "wait.closed": { en: "Closed", ar: "مغلق", fr: "Ferm\xe9" },
        "wait.live": { en: "Live", ar: "مباشر", fr: "En direct" },
        "wait.notifOn": {
          en: "Notifications on",
          ar: "الإشعارات مفعّلة",
          fr: "Alertes activ\xe9es",
        },
        "wait.notifBlocked": {
          en: "Notifications blocked",
          ar: "الإشعارات محظورة",
          fr: "Alertes bloqu\xe9es",
        },
        "wait.notifyMe": { en: "Notify me", ar: "أعلِمني", fr: "M’avertir" },
        "wait.allowNotif": {
          en: "Allow notifications for EXUNU in your browser's settings.",
          ar: "اسمح بإشعارات EXUNU من إعدادات متصفحك.",
          fr: "Autorisez les notifications d’EXUNU dans les param\xe8tres de votre navigateur.",
        },
        "wait.aiWriting": {
          en: "The EXUNU AI is writing",
          ar: "الذكاء الاصطناعي في EXUNU يكتب",
          fr: "L’IA d’EXUNU \xe9crit",
        },
        "wait.byline": { en: "EXUNU AI", ar: "EXUNU AI", fr: "EXUNU AI" },
        "wait.asking": { en: "Writing…", ar: "يكتب…", fr: "R\xe9daction…" },
        "wait.ask": {
          en: "Ask the agents",
          ar: "اسأل الوكلاء",
          fr: "Parler aux agents",
        },
        "wait.drawn.buy": { en: "Buy", ar: "شراء", fr: "Achat" },
        "wait.drawn.sell": { en: "Sell", ar: "بيع", fr: "Vente" },
        "wait.drawn.ob": { en: "order block", ar: "الـ OB", fr: "order block" },
        "wait.drawn.fvg": {
          en: "fair-value gap",
          ar: "الـ FVG",
          fr: "fair value gap",
        },
        "wait.drawn.head.price": {
          en: "{side} plan, waiting for price",
          ar: "خطة {side}، بانتظار السعر",
          fr: "Plan {side}, en attente du prix",
        },
        "wait.drawn.head.confirmation": {
          en: "{side} plan, price is at the zone",
          ar: "خطة {side}، السعر عند المنطقة",
          fr: "Plan {side}, le prix est sur la zone",
        },
        "wait.drawn.head.order": {
          en: "{side} plan, waiting for the entry price",
          ar: "خطة {side}، بانتظار سعر الدخول",
          fr: "Plan {side}, en attente du prix d’entr\xe9e",
        },
        "wait.drawn.head.tomorrow": {
          en: "No new trade today",
          ar: "لا صفقة جديدة اليوم",
          fr: "Plus de trade aujourd’hui",
        },
        "wait.drawn.head.no_zone": {
          en: "Waiting for a zone",
          ar: "بانتظار منطقة",
          fr: "En attente d’une zone",
        },
        "wait.drawn.head.withheld": {
          en: "Watching the market",
          ar: "نراقب السوق",
          fr: "Le march\xe9 est surveill\xe9",
        },
        "wait.drawn.bull": { en: "bullish", ar: "صاعدة", fr: "haussi\xe8re" },
        "wait.drawn.bear": { en: "bearish", ar: "هابطة", fr: "baissi\xe8re" },
        "wait.drawn.head.read": {
          en: "Watching a {dir} zone",
          ar: "نراقب منطقة {dir}",
          fr: "Zone {dir} sous surveillance",
        },
        "wait.drawn.head.read_at": {
          en: "Price is in a {dir} zone",
          ar: "السعر داخل منطقة {dir}",
          fr: "Le prix est dans une zone {dir}",
        },
        "wait.drawn.line.read": {
          en: "The chart drew a {dir} zone ({zone}) at {range}. Watching how price reacts if it comes back to it.",
          ar: "رسم الشارت منطقة {dir} ({zone}) عند {range}. نراقب كيف يتفاعل السعر إذا عاد إليها.",
          fr: "Le graphique a trac\xe9 une zone {dir} ({zone}) \xe0 {range}. On observe la r\xe9action du prix s’il y revient.",
        },
        "wait.drawn.line.read_at": {
          en: "Price is in the {dir} zone ({zone}) at {range}. Watching how it reacts there.",
          ar: "السعر الآن داخل المنطقة ({zone}) عند {range}. نراقب كيف يتفاعل معها.",
          fr: "Le prix est dans la zone {dir} ({zone}) \xe0 {range}. On observe sa r\xe9action.",
        },
        "wait.drawn.head.session": {
          en: "No new trade until {to} New York",
          ar: "لا صفقة جديدة قبل {to} بتوقيت نيويورك",
          fr: "Pas de nouveau trade avant {to} (New York)",
        },
        "wait.drawn.line.session": {
          en: "No new trade opens on this pair in the {session} session ({from}–{to} New York). The engine trades it again from {to}.",
          ar: "لا تُفتح صفقة جديدة على هذا الزوج خلال جلسة {session} ({from}–{to} بتوقيت نيويورك). يعود المحرك للتداول عليه من الساعة {to}.",
          fr: "Aucun nouveau trade ne s’ouvre sur cette paire pendant la session {session} ({from}–{to}, New York). Le moteur la retrade d\xe8s {to}.",
        },
        "wait.drawn.head.reopen": {
          en: "No new trade until {to} New York",
          ar: "لا صفقة جديدة قبل {to} بتوقيت نيويورك",
          fr: "Pas de nouveau trade avant {to} (New York)",
        },
        "wait.drawn.line.reopen": {
          en: "The market has just reopened. No new trade opens until {to} New York, when the first session after the open ends.",
          ar: "افتتح السوق للتو. لا تُفتح صفقة جديدة قبل الساعة {to} بتوقيت نيويورك، عند انتهاء أول جلسة بعد الافتتاح.",
          fr: "Le march\xe9 vient de rouvrir. Aucun nouveau trade ne s’ouvre avant {to} (New York), \xe0 la fin de la premi\xe8re session apr\xe8s l’ouverture.",
        },
        "wait.drawn.line.session_nypm": {
          en: "No new trade opens on this pair in New York's afternoon ({from}–{to} New York). The engine trades it again from {to}.",
          ar: "لا تُفتح صفقة جديدة على هذا الزوج في فترة ما بعد ظهر نيويورك ({from}–{to} بتوقيت نيويورك). يعود المحرك للتداول عليه من الساعة {to}.",
          fr: "Aucun nouveau trade ne s’ouvre sur cette paire l’apr\xe8s-midi \xe0 New York ({from}–{to}, New York). Le moteur la retrade d\xe8s {to}.",
        },
        "wait.drawn.line.session_nypm_break": {
          en: "No new trade opens on this pair in New York's afternoon ({from}–{to} New York), and the market takes its daily break from {to} to {open}. The engine trades it again from {open}.",
          ar: "لا تُفتح صفقة جديدة على هذا الزوج في فترة ما بعد ظهر نيويورك ({from}–{to} بتوقيت نيويورك)، ثم يأخذ السوق استراحته اليومية من الساعة {to} إلى {open}. يعود المحرك للتداول عليه من الساعة {open}.",
          fr: "Aucun nouveau trade ne s’ouvre sur cette paire l’apr\xe8s-midi \xe0 New York ({from}–{to}, New York), puis le march\xe9 fait sa pause quotidienne de {to} \xe0 {open}. Le moteur la retrade d\xe8s {open}.",
        },
        "wait.drawn.head.session_week": {
          en: "No new trade before the weekend",
          ar: "لا صفقة جديدة قبل عطلة نهاية الأسبوع",
          fr: "Pas de nouveau trade avant le week-end",
        },
        "wait.drawn.line.session_nypm_week": {
          en: "No new trade opens on this pair in New York's afternoon ({from}–{to} New York), and the market closes for the weekend at {to}. The engine trades it again after the market reopens.",
          ar: "لا تُفتح صفقة جديدة على هذا الزوج في فترة ما بعد ظهر نيويورك ({from}–{to} بتوقيت نيويورك)، ويُغلق السوق لعطلة نهاية الأسبوع عند الساعة {to}. يعود المحرك للتداول عليه بعد إعادة افتتاح السوق.",
          fr: "Aucun nouveau trade ne s’ouvre sur cette paire l’apr\xe8s-midi \xe0 New York ({from}–{to}, New York), et le march\xe9 ferme pour le week-end \xe0 {to}. Le moteur la retrade apr\xe8s la r\xe9ouverture du march\xe9.",
        },
        "wait.drawn.line.session_week": {
          en: "No new trade opens on this pair in the {session} session ({from}–{to} New York), and the market closes for the weekend first. The engine trades it again after the market reopens.",
          ar: "لا تُفتح صفقة جديدة على هذا الزوج خلال جلسة {session} ({from}–{to} بتوقيت نيويورك)، ويُغلق السوق قبلها لعطلة نهاية الأسبوع. يعود المحرك للتداول عليه بعد إعادة افتتاح السوق.",
          fr: "Aucun nouveau trade ne s’ouvre sur cette paire pendant la session {session} ({from}–{to}, New York), et le march\xe9 ferme d’abord pour le week-end. Le moteur la retrade apr\xe8s la r\xe9ouverture du march\xe9.",
        },
        "wait.drawn.line.held": {
          en: "The {side} order at {entry} is cancelled: it does not fill in these hours.",
          ar: "أُلغي أمر {side} عند {entry}: لا يُنفَّذ في هذه الساعات.",
          fr: "L’ordre ({side}) \xe0 {entry} est annul\xe9\xa0: il ne s’ex\xe9cute pas \xe0 ces heures.",
        },
        "wait.drawn.session.asia": { en: "Asia", ar: "آسيا", fr: "Asie" },
        "wait.drawn.session.london": {
          en: "London",
          ar: "لندن",
          fr: "Londres",
        },
        "wait.drawn.session.newyork": {
          en: "New York",
          ar: "نيويورك",
          fr: "New York",
        },
        "wait.drawn.line.price": {
          en: "When price comes back to the {zone} at {range}, the trade opens after a strong rejection or an engulfing candle there.",
          ar: "عندما يعود السعر إلى {zone} عند {range} تُفتح الصفقة بعد شمعة رفض قوية أو شمعة ابتلاعية هناك.",
          fr: "Quand le prix revient sur le {zone} \xe0 {range}, le trade s’ouvre apr\xe8s un fort rejet ou une bougie englobante.",
        },
        "wait.drawn.line.price_mid": {
          en: "The {zone} at {range} is large: when price reaches its middle ({mid}), the trade opens after a strong rejection or an engulfing candle from there.",
          ar: "{zone} عند {range} كبير: عندما يصل السعر إلى منتصفه ({mid}) تُفتح الصفقة بعد شمعة رفض قوية أو شمعة ابتلاعية من هناك.",
          fr: "Le {zone} \xe0 {range} est large\xa0: quand le prix atteint son milieu ({mid}), le trade s’ouvre apr\xe8s un fort rejet ou une bougie englobante \xe0 partir de l\xe0.",
        },
        "wait.drawn.line.confirmation": {
          en: "Price is at the {zone} ({range}). The trade opens only after a strong rejection or an engulfing candle there.",
          ar: "السعر الآن عند {zone} ({range}). لا تُفتح الصفقة إلا بعد شمعة رفض قوية أو شمعة ابتلاعية هناك.",
          fr: "Le prix est sur le {zone} ({range}). Le trade ne s’ouvre qu’apr\xe8s un fort rejet ou une bougie englobante.",
        },
        "wait.drawn.line.order": {
          en: "The confirmation came at the {zone}; the entry waits at {entry}, where a stop beyond the zone fits.",
          ar: "جاء التأكيد عند {zone}، والدخول ينتظر عند {entry} حيث يتسع الوقف خلف المنطقة.",
          fr: "La confirmation est venue sur le {zone} ; l’entr\xe9e attend \xe0 {entry}, l\xe0 o\xf9 un stop au-del\xe0 de la zone tient.",
        },
        "wait.drawn.line.tomorrow": {
          en: "Today's first loss closed at its stop. The engine starts again tomorrow (New York).",
          ar: "أُغلقت أول خسارة اليوم عند وقفها. يعود المحرك للتداول غدًا (بتوقيت نيويورك).",
          fr: "La premi\xe8re perte du jour a touch\xe9 son stop. Le moteur reprend demain (New York).",
        },
        "wait.drawn.line.tomorrow_quiet": {
          en: "No new trade today. The engine starts again tomorrow (New York).",
          ar: "لا صفقة جديدة اليوم. يعود المحرك للتداول غدًا (بتوقيت نيويورك).",
          fr: "Plus de nouveau trade aujourd’hui. Le moteur reprend demain (New York).",
        },
        "wait.drawn.line.tomorrow_n": {
          en: "Today's losses reached the day's limit ({count}). The engine starts again tomorrow (New York).",
          ar: "بلغت خسائر اليوم الحدّ المحدد ({count}). يعود المحرك للتداول غدًا (بتوقيت نيويورك).",
          fr: "Les pertes du jour ont atteint la limite fix\xe9e ({count}). Le moteur reprend demain (New York).",
        },
        "wait.drawn.line.no_zone": {
          en: "No order block or fair-value gap is drawn in the allowed direction yet.",
          ar: "لم يُرسم بعد أي OB أو FVG في الاتجاه المسموح.",
          fr: "Aucun order block ni fair value gap n’est encore trac\xe9 dans le sens autoris\xe9.",
        },
        "wait.drawn.line.withheld": {
          en: "When a plan is ready it appears here, with its levels drawn on the chart.",
          ar: "عندما تجهز الخطة تظهر هنا، مع مستوياتها مرسومة على الشارت.",
          fr: "Quand un plan est pr\xeat, il appara\xeet ici, ses niveaux trac\xe9s sur le graphique.",
        },
        "wait.drawn.head.left": {
          en: "{side} plan, price has left the zone",
          ar: "خطة {side}، السعر غادر المنطقة",
          fr: "Plan {side}, le prix a quitt\xe9 la zone",
        },
        "wait.drawn.line.left": {
          en: "Price reached the {zone} ({range}) at {time} New York and moved away. Nothing opens away from it: the trade opens only if price comes back and a strong rejection or an engulfing candle confirms it there.",
          ar: "وصل السعر إلى {zone} ({range}) الساعة {time} بتوقيت نيويورك ثم ابتعد عنها. لا تُفتح صفقة بعيدًا عنها: تُفتح فقط إذا عاد السعر إليها وأكّدتها شمعة رفض قوية أو شمعة ابتلاعية هناك.",
          fr: "Le prix a atteint le {zone} ({range}) \xe0 {time} (New York) puis s’en est \xe9loign\xe9. Rien ne s’ouvre loin de la zone\xa0: le trade ne s’ouvre que si le prix y revient et qu’un fort rejet ou une bougie englobante le confirme.",
        },
        "wait.drawn.trend.buy": {
          en: "With the trend: buys only while 15m candles close above the trend line ({ema}). A close under it turns the plan to a sell{to}.",
          ar: "مع الترند: الشراء فقط ما دامت شموع الـ15 دقيقة تُغلق فوق خط الترند ({ema}). إغلاق تحته يحوّل الخطة إلى بيع{to}.",
          fr: "Avec la tendance\xa0: achats seulement tant que les bougies 15m cl\xf4turent au-dessus de la ligne de tendance ({ema}). Une cl\xf4ture en dessous fait passer le plan \xe0 la vente{to}.",
        },
        "wait.drawn.trend.sell": {
          en: "With the trend: sells only while 15m candles close under the trend line ({ema}). A close above it turns the plan to a buy{to}.",
          ar: "مع الترند: البيع فقط ما دامت شموع الـ15 دقيقة تُغلق تحت خط الترند ({ema}). إغلاق فوقه يحوّل الخطة إلى شراء{to}.",
          fr: "Avec la tendance\xa0: ventes seulement tant que les bougies 15m cl\xf4turent sous la ligne de tendance ({ema}). Une cl\xf4ture au-dessus fait passer le plan \xe0 l’achat{to}.",
        },
        "wait.drawn.trend.to": {
          en: " from the {zone} at {range}",
          ar: " من {zone} عند {range}",
          fr: " depuis le {zone} \xe0 {range}",
        },
        "wait.drawn.missed": {
          en: "The last trade's entry ({entry}) has passed: no chasing.",
          ar: "فات دخول الصفقة السابقة ({entry}): لا تلحق بها.",
          fr: "L’entr\xe9e du dernier trade ({entry}) est pass\xe9e\xa0: on ne la poursuit pas.",
        },
        "wait.drawn.head.running": {
          en: "{side} trade running",
          ar: "صفقة {side} جارية",
          fr: "Trade {side} en cours",
        },
        "wait.drawn.line.running": {
          en: "It opened at {entry} at {time} and its entry has passed: it is not to be chased. The next plan comes once it closes.",
          ar: "فُتحت عند {entry} الساعة {time} وفات دخولها، فلا تلحق بها. الخطة التالية تأتي بعد إغلاقها.",
          fr: "Il a ouvert \xe0 {entry} \xe0 {time} et son entr\xe9e est pass\xe9e\xa0: on ne le poursuit pas. Le prochain plan viendra \xe0 sa cl\xf4ture.",
        },
        "wait.drawn.line.running_mine": {
          en: "You already received it at {entry} ({time}): a trade is given once. It is in your History.",
          ar: "استلمتها من قبل عند {entry} (الساعة {time})، والصفقة تُعطى مرة واحدة. تجدها في السجل.",
          fr: "Vous l’avez d\xe9j\xe0 re\xe7u \xe0 {entry} ({time})\xa0: un trade n’est donn\xe9 qu’une fois. Il est dans votre historique.",
        },
        "signal.givenAt": {
          en: "Given at {time}",
          ar: "أُعطيت الساعة {time}",
          fr: "Donn\xe9 \xe0 {time}",
        },
        "wait.plan.title": { en: "Plan", ar: "الخطة", fr: "Plan" },
        "wait.plan.entry": { en: "Entry", ar: "الدخول", fr: "Entr\xe9e" },
        "wait.plan.sl": { en: "Stop", ar: "الوقف", fr: "Stop" },
        "wait.plan.tp1": { en: "TP1", ar: "TP1", fr: "TP1" },
        "wait.plan.tp2": { en: "TP2", ar: "TP2", fr: "TP2" },
        "wait.plan.note": {
          en: "Final levels are set at the close of the confirming candle and can differ a little.",
          ar: "تُحدَّد المستويات النهائية عند إغلاق شمعة التأكيد وقد تختلف قليلًا.",
          fr: "Les niveaux d\xe9finitifs sont fix\xe9s \xe0 la cl\xf4ture de la bougie de confirmation et peuvent varier un peu.",
        },
        "wait.head.awaiting_sweep": {
          en: "Waiting for one more move",
          ar: "بانتظار حركة أخرى",
          fr: "En attente d’un autre mouvement",
        },
        "wait.head.awaiting_shift": {
          en: "Waiting for confirmation",
          ar: "بانتظار التأكيد",
          fr: "En attente de confirmation",
        },
        "wait.head.awaiting_zone": {
          en: "Waiting for a safe entry price",
          ar: "بانتظار سعر دخول آمن",
          fr: "En attente d’un prix d’entr\xe9e s\xfbr",
        },
        "wait.head.awaiting_retrace": {
          en: "Waiting for the pullback",
          ar: "بانتظار الارتداد",
          fr: "En attente du pullback",
        },
        "wait.head.ready": {
          en: "Final confirmation next",
          ar: "التأكيد النهائي هو التالي",
          fr: "Confirmation finale \xe0 venir",
        },
        "wait.head.none": {
          en: "Waiting for a clear direction",
          ar: "بانتظار اتجاه واضح",
          fr: "En attente d’une direction claire",
        },
        "wait.line.awaiting_sweep": {
          en: "The AI is waiting for one more move before it enters.",
          ar: "ينتظر الذكاء الاصطناعي حركة أخرى قبل أن يدخل.",
          fr: "L’IA attend un autre mouvement avant d’entrer.",
        },
        "wait.line.awaiting_shift": {
          en: "The AI is waiting for confirmation that the move is real.",
          ar: "ينتظر الذكاء الاصطناعي تأكيدًا على أن الحركة حقيقية.",
          fr: "L’IA attend la confirmation que le mouvement est r\xe9el.",
        },
        "wait.line.awaiting_zone": {
          en: "The direction is confirmed. The AI is waiting for a safe entry price.",
          ar: "تأكّد الاتجاه، وينتظر الذكاء الاصطناعي سعر دخول آمنًا.",
          fr: "La direction est confirm\xe9e. L’IA attend un prix d’entr\xe9e s\xfbr.",
        },
        "wait.line.awaiting_retrace": {
          en: "The AI is waiting for price to come back to the entry.",
          ar: "ينتظر الذكاء الاصطناعي عودة السعر إلى نقطة الدخول.",
          fr: "L’IA attend que le prix revienne \xe0 l’entr\xe9e.",
        },
        "wait.line.ready": {
          en: "Price is at the entry. The AI is waiting for a final confirmation.",
          ar: "السعر عند نقطة الدخول، وينتظر الذكاء الاصطناعي تأكيدًا نهائيًا.",
          fr: "Le prix est \xe0 l’entr\xe9e. L’IA attend une derni\xe8re confirmation.",
        },
        "wait.line.sideways": {
          en: "{asset} is moving sideways. The AI is waiting for a clear direction.",
          ar: "يتحرك {asset} عرضيًا، وينتظر الذكاء الاصطناعي اتجاهًا واضحًا.",
          fr: "{asset} \xe9volue lat\xe9ralement. L’IA attend une direction claire.",
        },
        "wait.line.none": {
          en: "{asset} has no clear direction yet. The AI is waiting for one.",
          ar: "{asset} بلا اتجاه واضح بعد، والذكاء الاصطناعي ينتظر ظهوره.",
          fr: "{asset} n’a pas encore de direction claire. L’IA en attend une.",
        },
        "wait.gold": { en: "Gold", ar: "الذهب", fr: "L’or" },
        "expired.title": {
          en: "Analysis expired.",
          ar: "انتهت صلاحية التحليل.",
          fr: "Analyse expir\xe9e.",
        },
        "expired.update": {
          en: "The plan for this pair has changed since this read. Run a new analysis to see the latest.",
          ar: "تغيّرت خطة هذا الزوج منذ هذه القراءة. شغّل تحليلًا جديدًا لترى الأحدث.",
          fr: "Le plan de cette paire a chang\xe9 depuis cette lecture. Lancez une nouvelle analyse pour voir la plus r\xe9cente.",
        },
        "expired.clock": {
          en: "The market has moved on since this read. Run a new analysis to see where it stands now.",
          ar: "تحرّك السوق منذ هذه القراءة. شغّل تحليلًا جديدًا لترى أين يقف الآن.",
          fr: "Le march\xe9 a \xe9volu\xe9 depuis cette lecture. Lancez une nouvelle analyse pour voir o\xf9 il en est.",
        },
        "expired.running": {
          en: "Running…",
          ar: "جارٍ التشغيل…",
          fr: "En cours…",
        },
        "expired.run": {
          en: "Run new analysis",
          ar: "شغّل تحليلًا جديدًا",
          fr: "Lancer une nouvelle analyse",
        },
        "expiry.endsIn": {
          en: "PRO ends in {time}",
          ar: "ينتهي PRO خلال {time}",
          fr: "PRO expire dans {time}",
        },
        "expiry.hint": {
          en: "Renew to keep your signals running",
          ar: "جدّد اشتراكك لتستمر إشاراتك",
          fr: "Renouvelez pour garder vos signaux actifs",
        },
        "expiry.renew": { en: "Renew", ar: "تجديد", fr: "Renouveler" },
        "expiry.underMinute": {
          en: "under a minute",
          ar: "أقل من دقيقة",
          fr: "moins d’une minute",
        },
        "expiry.days": {
          en: { one: "{count} day", other: "{count} days" },
          ar: {
            one: "يوم واحد",
            two: "يومين",
            few: "{count} أيام",
            many: "{count} يومًا",
            other: "{count} يوم",
          },
          fr: { one: "{count} jour", other: "{count} jours" },
        },
        "expiry.hours": {
          en: { one: "{count} hour", other: "{count} hours" },
          ar: {
            one: "ساعة واحدة",
            two: "ساعتين",
            few: "{count} ساعات",
            other: "{count} ساعة",
          },
          fr: { one: "{count} heure", other: "{count} heures" },
        },
        "expiry.daysHours": {
          en: "{days} {hours}",
          ar: "{days} و{hours}",
          fr: "{days} et {hours}",
        },
        "expiry.minutes": {
          en: { other: "{count} min" },
          ar: {
            one: "دقيقة واحدة",
            two: "دقيقتين",
            few: "{count} دقائق",
            other: "{count} دقيقة",
          },
          fr: { one: "{count} min", other: "{count} min" },
        },
        "newAnalysis.title": {
          en: "NEW ANALYSIS",
          ar: "تحليل جديد",
          fr: "NOUVELLE ANALYSE",
        },
        "newAnalysis.subtitle": {
          en: "This signal leaves the screen",
          ar: "ستغادر هذه الإشارة الشاشة",
          fr: "Ce signal quitte l’\xe9cran",
        },
        "newAnalysis.desc": {
          en: "It stays in your History and is settled against the market at its own target or stop.",
          ar: "تبقى في سجلّك وتُحسم مع السوق عند هدفها أو وقفها.",
          fr: "Il reste dans votre Historique et sera cl\xf4tur\xe9 par le march\xe9, \xe0 son objectif ou \xe0 son stop.",
        },
        "newAnalysis.confirm": {
          en: "Run a new analysis",
          ar: "شغّل تحليلًا جديدًا",
          fr: "Lancer une nouvelle analyse",
        },
        "newAnalysis.keep": {
          en: "Keep this signal",
          ar: "احتفظ بهذه الإشارة",
          fr: "Garder ce signal",
        },
        "closeTrade.title": {
          en: "CLOSE THIS TRADE",
          ar: "إغلاق هذه الصفقة",
          fr: "CL\xd4TURER CE TRADE",
        },
        "closeTrade.atMarket": {
          en: "Closes at the current market price",
          ar: "تُغلق بسعر السوق الحالي",
          fr: "Cl\xf4ture au prix actuel du march\xe9",
        },
        "closeTrade.nowAt": {
          en: "Closes now at",
          ar: "تُغلق الآن عند",
          fr: "Cl\xf4ture imm\xe9diate \xe0",
        },
        "closeTrade.desc": {
          en: "The trade is taken off at the live price and recorded in your History as a manual close with the pips it closed on. This cannot be undone.",
          ar: "تُغلق الصفقة بالسعر المباشر وتُسجَّل في سجلّك إغلاقًا يدويًا بالنقاط التي أُغلقت عليها. لا يمكن التراجع عن ذلك.",
          fr: "Le trade est cl\xf4tur\xe9 au prix en direct et enregistr\xe9 dans votre Historique comme cl\xf4ture manuelle, avec les pips de sa cl\xf4ture. Cette action est irr\xe9versible.",
        },
        "closeTrade.closing": {
          en: "Closing…",
          ar: "جارٍ الإغلاق…",
          fr: "Cl\xf4ture…",
        },
        "closeTrade.confirm": {
          en: "Close the trade",
          ar: "أغلق الصفقة",
          fr: "Cl\xf4turer le trade",
        },
        "closeTrade.keep": {
          en: "Keep it running",
          ar: "أبقِها مفتوحة",
          fr: "Le garder ouvert",
        },
        "result.done": {
          en: "TRADE DONE",
          ar: "اكتملت الصفقة",
          fr: "TRADE TERMIN\xc9",
        },
        "result.breakeven": { en: "BREAKEVEN", ar: "تعادل", fr: "BREAKEVEN" },
        "result.lost": {
          en: "TRADE LOST",
          ar: "صفقة خاسرة",
          fr: "TRADE PERDU",
        },
        "result.restAtBe": {
          en: "Take profit 1 reached. Then your stop at entry closed the trade with no loss.",
          ar: "تم بلوغ جني الأرباح الأول (TP1)، ثم أغلق وقفك عند الدخول الصفقة دون خسارة.",
          fr: "Take profit 1 atteint. Votre stop \xe0 l’entr\xe9e a ensuite cl\xf4tur\xe9 le trade sans perte.",
        },
        "result.stoppedAfterTp1": {
          en: "Take profit 1 reached. The trade was then stopped out; your TP1 result stands.",
          ar: "تم بلوغ جني الأرباح الأول (TP1)، ثم أُغلقت الصفقة بالوقف، وتبقى نتيجة TP1 محسوبة لك.",
          fr: "Take profit 1 atteint. Le trade a ensuite \xe9t\xe9 stopp\xe9 ; votre r\xe9sultat TP1 est conserv\xe9.",
        },
        "result.win": {
          en: "Great job! Your trade hit the target.",
          ar: "أحسنت! بلغت صفقتك الهدف.",
          fr: "Bravo ! Votre trade a atteint l’objectif.",
        },
        "result.even": {
          en: "Your stop was at entry. The trade closed with no loss.",
          ar: "كان وقفك عند سعر الدخول، فأُغلقت الصفقة دون خسارة.",
          fr: "Votre stop \xe9tait \xe0 l’entr\xe9e. Le trade s’est cl\xf4tur\xe9 sans perte.",
        },
        "result.loss": {
          en: "Your trade hit the stop loss.",
          ar: "بلغت صفقتك وقف الخسارة.",
          fr: "Votre trade a touch\xe9 le stop loss.",
        },
        "result.entry": { en: "ENTRY", ar: "الدخول", fr: "ENTR\xc9E" },
        "result.be": { en: "BE", ar: "التعادل", fr: "BE" },
        "result.hitPrice": {
          en: "HIT PRICE",
          ar: "سعر التنفيذ",
          fr: "PRIX DE SORTIE",
        },
        "result.pipsGained": {
          en: "PIPS GAINED",
          ar: "النقاط المكتسبة",
          fr: "PIPS GAGN\xc9S",
        },
        "result.pips": { en: "PIPS", ar: "النقاط", fr: "PIPS" },
        "result.pipsLost": {
          en: "PIPS LOST",
          ar: "النقاط المفقودة",
          fr: "PIPS PERDUS",
        },
        "result.pipsValue": {
          en: "{pips} PIPS",
          ar: "{pips} نقطة",
          fr: "{pips} PIPS",
        },
        "result.saving": {
          en: "Saving…",
          ar: "جارٍ الحفظ…",
          fr: "Enregistrement…",
        },
        "result.view": {
          en: "View Results",
          ar: "عرض النتائج",
          fr: "Voir les r\xe9sultats",
        },
        "cancelled.title": {
          en: "TRADE CANCELLED",
          ar: "أُلغيت الصفقة",
          fr: "TRADE ANNUL\xc9",
        },
        "cancelled.closedTitle": {
          en: "CLOSED BY EXUNU",
          ar: "أغلقتها EXUNU",
          fr: "CL\xd4TUR\xc9 PAR EXUNU",
        },
        "cancelled.sub": {
          en: "Position Closed Early",
          ar: "أُغلق المركز مبكرًا",
          fr: "Position cl\xf4tur\xe9e par anticipation",
        },
        "cancelled.closedSub": {
          en: "Closed at the market price",
          ar: "أُغلقت بسعر السوق",
          fr: "Cl\xf4tur\xe9 au prix du march\xe9",
        },
        "cancelled.desc": {
          en: "EXUNU closed this setup early after market conditions changed.",
          ar: "أغلقت EXUNU هذا الإعداد مبكرًا بعد تغيّر ظروف السوق.",
          fr: "EXUNU a cl\xf4tur\xe9 ce setup par anticipation apr\xe8s un changement des conditions de march\xe9.",
        },
        "cancelled.closedDesc": {
          en: "EXUNU closed this trade for every member holding it, at the market price.",
          ar: "أغلقت EXUNU هذه الصفقة لكل عضو يحملها، بسعر السوق.",
          fr: "EXUNU a cl\xf4tur\xe9 ce trade au prix du march\xe9 pour tous les membres qui le d\xe9tenaient.",
        },
        "cancelled.entry": { en: "Entry", ar: "الدخول", fr: "Entr\xe9e" },
        "cancelled.cancelledAt": {
          en: "Cancelled At",
          ar: "أُلغيت عند",
          fr: "Annul\xe9 \xe0",
        },
        "cancelled.closedAt": {
          en: "Closed At",
          ar: "أُغلقت عند",
          fr: "Cl\xf4tur\xe9 \xe0",
        },
        "cancelled.reason": { en: "Reason", ar: "السبب", fr: "Motif" },
        "cancelled.closedBy": {
          en: "Closed By",
          ar: "أغلقها",
          fr: "Cl\xf4tur\xe9 par",
        },
        "cancelled.result": { en: "Result", ar: "النتيجة", fr: "R\xe9sultat" },
        "cancelled.view": {
          en: "View Details",
          ar: "عرض التفاصيل",
          fr: "Voir les d\xe9tails",
        },
        "reason.marketChanged": {
          en: "Market conditions changed",
          ar: "تغيّرت ظروف السوق",
          fr: "Conditions de march\xe9 modifi\xe9es",
        },
        "reason.structure": {
          en: "Structure invalidated",
          ar: "لم يعد الهيكل صالحًا",
          fr: "Structure invalid\xe9e",
        },
        "reason.momentum": {
          en: "Momentum weakened",
          ar: "ضعف الزخم",
          fr: "Momentum affaibli",
        },
        "reason.news": {
          en: "News risk",
          ar: "مخاطر الأخبار",
          fr: "Risque li\xe9 aux annonces",
        },
        "reason.liquidity": {
          en: "Liquidity objective changed",
          ar: "تغيّر هدف السيولة",
          fr: "Objectif de liquidit\xe9 modifi\xe9",
        },
        "reason.manual": {
          en: "Manual risk intervention",
          ar: "تدخّل يدوي لإدارة المخاطر",
          fr: "Intervention manuelle sur le risque",
        },
        "reason.other": { en: "Other", ar: "سبب آخر", fr: "Autre" },
        "voice.mic": {
          en: "Speak to EXUNU",
          ar: "تحدّث مع EXUNU",
          fr: "Parler \xe0 EXUNU",
        },
        "voice.again": {
          en: "Speak to EXUNU again",
          ar: "تحدّث مع EXUNU مرة أخرى",
          fr: "Parler \xe0 nouveau \xe0 EXUNU",
        },
        "voice.close": { en: "Close", ar: "إغلاق", fr: "Fermer" },
        "voice.unsupported": {
          en: "This browser cannot listen. Use Chrome on a computer.",
          ar: "هذا المتصفح لا يستطيع الاستماع. استعمل Chrome على الكمبيوتر.",
          fr: "Ce navigateur ne peut pas \xe9couter. Utilisez Chrome sur un ordinateur.",
        },
        "voice.blocked": {
          en: "The microphone is blocked for this site.",
          ar: "الميكروفون محجوب عن هذا الموقع.",
          fr: "Le micro est bloqu\xe9 pour ce site.",
        },
        "voice.noMic": {
          en: "No microphone was found.",
          ar: "لم يُعثر على ميكروفون.",
          fr: "Aucun micro trouv\xe9.",
        },
        "voice.network": {
          en: "Listening needs the internet, and it could not be reached.",
          ar: "الاستماع يحتاج إلى الإنترنت، وتعذّر الاتصال.",
          fr: "L’\xe9coute a besoin d’internet, et la connexion a \xe9chou\xe9.",
        },
        "voice.language": {
          en: "This browser cannot listen in this language.",
          ar: "هذا المتصفح لا يستطيع الاستماع بهذه اللغة.",
          fr: "Ce navigateur ne peut pas \xe9couter dans cette langue.",
        },
        "voice.noKey": {
          en: "EXUNU’s voice is not set up yet: add the ElevenLabs key in Admin → System Settings.",
          ar: "صوت EXUNU غير مُعدّ بعد: أضف مفتاح ElevenLabs في الأدمن ← إعدادات النظام.",
          fr: "La voix d’EXUNU n’est pas encore configur\xe9e\xa0: ajoutez la cl\xe9 ElevenLabs dans Admin → Param\xe8tres syst\xe8me.",
        },
        "voice.failed": {
          en: "EXUNU could not speak: {reason}",
          ar: "تعذّر على EXUNU الكلام: {reason}",
          fr: "EXUNU n’a pas pu parler\xa0: {reason}",
        },
      };
    },
  },
]);
