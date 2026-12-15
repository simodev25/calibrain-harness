(self.webpackChunk_N_E = self.webpackChunk_N_E || []).push([
  [1390],
  {
    7202: (e, t, a) => {
      "use strict";
      a.d(t, { F: () => i });
      var n = a(64269),
        r = a(26549);
      let s = (e) => e.charAt(0).toUpperCase() + e.slice(1);
      function i(e) {
        var t, a, i, l;
        let o = e.plan && "REPLANNING" !== e.plan.state ? e.plan : null,
          c = null != (t = e.pendingZone) ? t : null,
          d = e.marketStatus,
          u = (t) => (0, n.$g)(t, (0, r.xf)(e.symbol).decimals),
          p =
            null !=
            (i =
              null != (a = null == o ? void 0 : o.direction)
                ? a
                : null == d
                  ? void 0
                  : d.direction)
              ? i
              : c
                ? "bull" === c.bias
                  ? "BUY"
                  : "SELL"
                : null,
          m = "BUY" === p || ("SELL" !== p && null),
          h = [];
        p && h.push({ k: "Direction", v: p });
        let x = o ? o.zone : c;
        x &&
          h.push({
            k: "Entry zone",
            v: ""
              .concat(u(Math.min(x.top, x.bottom)), " – ")
              .concat(u(Math.max(x.top, x.bottom))),
          });
        let f = null;
        if (o) {
          let e =
            null != o.drawLabel &&
            null != o.drawPrice &&
            1e-9 > Math.abs(o.drawPrice - o.takeProfit1);
          (h.push({
            k: "Target",
            v: e
              ? "".concat(s(o.drawLabel), " ").concat(u(o.takeProfit1))
              : u(o.takeProfit1),
          }),
            (f = o.takeProfit1));
        } else
          (null == d ? void 0 : d.drawLabel) &&
            (h.push({
              k: "Target",
              v:
                null != d.drawPrice
                  ? "".concat(s(d.drawLabel), " ").concat(u(d.drawPrice))
                  : s(d.drawLabel),
            }),
            (f = null != (l = d.drawPrice) ? l : null));
        let g = o
          ? o.invalidationPrice
          : c
            ? "bull" === c.bias
              ? c.bottom
              : c.top
            : null;
        return (
          null != g &&
            null != m &&
            (h.push({
              k: "Invalid on",
              v: ""
                .concat(e.timeframe, " close ")
                .concat(m ? "below" : "above", " ")
                .concat(u(g)),
            }),
            (null == o ? void 0 : o.drawLabel) &&
              null != o.drawPrice &&
              h.push({
                k: "Also invalid on",
                v: ""
                  .concat(s(o.drawLabel), " ")
                  .concat(u(o.drawPrice), " reached first"),
                id: "draw-taken",
              }),
            h.push({
              k: "Also invalid on",
              v: "a ".concat(e.timeframe, " Turn against the idea"),
              id: "turn",
            })),
          {
            facts: h,
            bull: m,
            locked: null != o,
            levels: {
              zone: x
                ? {
                    top: Math.max(x.top, x.bottom),
                    bottom: Math.min(x.top, x.bottom),
                  }
                : null,
              invalidation: null != g && null != m ? g : null,
              target: f,
            },
          }
        );
      }
    },
    12395: (e, t, a) => {
      "use strict";
      a.d(t, { O: () => h, i: () => m });
      var n = a(95155);
      a(12115);
      var r = a(64269),
        s = a(20820),
        i = a(52973),
        l = a(26549),
        o = a(1816),
        c = a(93059),
        d = a(7560),
        u = a(37208),
        p = a.n(u);
      function m(e) {
        let {
            symbol: t,
            decimals: a,
            direction: s,
            entry: d,
            level: u,
            hitPrice: m,
            pips: h,
            outcome: x,
            breakeven: f = !1,
            restAtBreakeven: g = !1,
            stoppedAfterTp1: b = !1,
            className: v,
            children: y,
            footer: w,
          } = e,
          j = "tp" === x,
          k = !j && f,
          N = (0, o.kj)(c.Q),
          _ = "en" !== (0, o.Ym)(),
          M = (e) => (0, r.$g)(e, a),
          R = (0, l.xf)(t),
          C = "pair.".concat(t),
          S = _ && C in c.Q ? N(C) : R.name,
          L = "BUY" === s;
        return (0, n.jsxs)("section", {
          className: (0, r.cn)(
            p().resultCard,
            j ? p().win : k ? p().even : p().loss,
            v,
          ),
          children: [
            y,
            (0, n.jsx)("img", {
              src: j
                ? "/icons/accept-check.svg"
                : k
                  ? "/icons/breakeven-move.png"
                  : "/icons/reject-x.svg",
              alt: "",
              "aria-hidden": !0,
              className: p().emblem,
            }),
            (0, n.jsx)("div", {
              className: p().title,
              children: N(
                j ? "result.done" : k ? "result.breakeven" : "result.lost",
              ),
            }),
            (0, n.jsx)("div", {
              className: p().subtitle,
              children: N(
                j && g
                  ? "result.restAtBe"
                  : j && b
                    ? "result.stoppedAfterTp1"
                    : j
                      ? "result.win"
                      : k
                        ? "result.even"
                        : "result.loss",
              ),
            }),
            (0, n.jsxs)("div", {
              className: p().plates,
              children: [
                (0, n.jsxs)("div", {
                  className: (0, r.cn)(p().plate, p().pairRow),
                  children: [
                    (0, n.jsx)(i.o, { symbol: t, size: 34 }),
                    (0, n.jsxs)("div", {
                      className: p().pairName,
                      children: [
                        (0, n.jsx)("div", {
                          className: p().pairSymbol,
                          children: t,
                        }),
                        (0, n.jsx)("div", {
                          className: p().pairFull,
                          children: S,
                        }),
                      ],
                    }),
                    (0, n.jsx)("div", {
                      className: (0, r.cn)(
                        p().side,
                        L ? p().sideBuy : p().sideSell,
                      ),
                      children:
                        "BUY" === s || "SELL" === s ? N("side.".concat(s)) : s,
                    }),
                  ],
                }),
                (0, n.jsxs)("div", {
                  className: p().stats,
                  children: [
                    (0, n.jsxs)("div", {
                      className: (0, r.cn)(p().plate, p().stat),
                      children: [
                        (0, n.jsx)("div", {
                          className: p().statLabel,
                          children: N("result.entry"),
                        }),
                        (0, n.jsx)("div", {
                          className: p().statValue,
                          children: M(d),
                        }),
                      ],
                    }),
                    (0, n.jsxs)("div", {
                      className: (0, r.cn)(p().plate, p().stat),
                      children: [
                        (0, n.jsx)("div", {
                          className: p().statLabel,
                          children: j ? "TP" : k ? N("result.be") : "SL",
                        }),
                        (0, n.jsx)("div", {
                          className: p().statValue,
                          children: M(u),
                        }),
                      ],
                    }),
                    (0, n.jsxs)("div", {
                      className: (0, r.cn)(p().plate, p().stat),
                      children: [
                        (0, n.jsx)("div", {
                          className: p().statLabel,
                          children: N("result.hitPrice"),
                        }),
                        (0, n.jsx)("div", {
                          className: p().statValue,
                          children: M(m),
                        }),
                      ],
                    }),
                  ],
                }),
                (0, n.jsxs)("div", {
                  className: (0, r.cn)(p().plate, p().pipsBox),
                  children: [
                    (0, n.jsx)("div", {
                      className: p().pipsLabel,
                      children: N(
                        j
                          ? "result.pipsGained"
                          : k
                            ? "result.pips"
                            : "result.pipsLost",
                      ),
                    }),
                    (0, n.jsx)("div", {
                      className: p().pipsValue,
                      children: N("result.pipsValue", {
                        pips: "".concat(h > 0 ? "+" : "").concat(h),
                      }),
                    }),
                  ],
                }),
              ],
            }),
            w,
          ],
        });
      }
      function h(e) {
        var t;
        let {
            result: a,
            outcome: r,
            hitPrice: i,
            pips: l,
            partialThenStopped: u = !1,
            saving: h = !1,
            share: x,
            onViewResults: f,
            onClose: g,
          } = e,
          b = "tp" === r,
          v = (e, t) => Math.abs(e - t) <= 1e-9 * Math.max(1, Math.abs(t)),
          y = !!a.breakeven && v(a.stopLoss, a.entry),
          w = !b && !!a.breakeven && v(i, a.breakeven.previousStopLoss),
          j = !b && y && !w,
          k = b && u && y,
          N = (0, o.kj)(c.Q);
        return (0, n.jsx)("div", {
          className: p().overlay,
          onClick: g,
          children: (0, n.jsx)("div", {
            onClick: (e) => e.stopPropagation(),
            role: "dialog",
            "aria-modal": "true",
            children: (0, n.jsx)(m, {
              symbol: a.symbol,
              decimals: null != (t = a.decimals) ? t : 5,
              direction: a.direction,
              entry: a.entry,
              level: b
                ? a.takeProfit1
                : w
                  ? a.breakeven.previousStopLoss
                  : a.stopLoss,
              hitPrice: i,
              pips: l,
              outcome: r,
              breakeven: j,
              restAtBreakeven: k,
              stoppedAfterTp1: b && u && !y,
              footer: (0, n.jsxs)("div", {
                className: p().actions,
                children: [
                  x && (0, n.jsx)(d.k, { target: x, className: p().share }),
                  (0, n.jsx)("button", {
                    type: "button",
                    className: p().button,
                    disabled: h,
                    onClick: f,
                    children: N(h ? "result.saving" : "result.view"),
                  }),
                ],
              }),
              children: (0, n.jsx)("button", {
                type: "button",
                className: p().close,
                "aria-label": N("close"),
                onClick: g,
                children: (0, n.jsx)(s.X, { size: 14, strokeWidth: 2.4 }),
              }),
            }),
          }),
        });
      }
    },
    12609: (e, t, a) => {
      "use strict";
      a.d(t, { Cc: () => eH, _H: () => eT, Gm: () => eL, Y7: () => eS });
      var n = a(95155),
        r = a(12115),
        s = a(52619),
        i = a.n(s),
        l = a(34486),
        o = a(64269),
        c = a(68926),
        d = a(13786),
        u = a(56425),
        p = a(78295),
        m = a(6826),
        h = a(80745),
        x = a(24877),
        f = a(20820),
        g = a(87965),
        b = a(52973),
        v = a(94873),
        y = a.n(v);
      let w = {
          bright: "var(--plate-text, #e4e4e8)",
          body: "var(--panel-muted, #9a9aa1)",
          label: "#6b6b72",
          faint: "#5d5d63",
        },
        j = "text-[11px] font-medium uppercase leading-none tracking-[0.16em]",
        k = y().rise;
      function N(e) {
        let { className: t } = e;
        return (0, n.jsx)("span", {
          className: (0, o.cn)(y().dot, t),
          "aria-hidden": !0,
        });
      }
      function _(e) {
        let { className: t } = e;
        return (0, n.jsx)("span", {
          className: (0, o.cn)(y().shimmer, t),
          "aria-hidden": !0,
        });
      }
      function M(e) {
        let { children: t, className: a } = e;
        return (0, n.jsxs)("div", {
          className: (0, o.cn)(j, "flex items-center gap-1.5 text-[10.5px]", a),
          style: { color: w.faint },
          children: [(0, n.jsx)(f.sU, { className: "h-3 w-3 shrink-0" }), t],
        });
      }
      var R = a(85221),
        C = a(78430),
        S = a.n(C),
        L = a(67941),
        P = a.n(L);
      let A = (e) => {
        let t = 0.22 * e;
        return "M0 "
          .concat(-e, "Q")
          .concat(t, " ")
          .concat(-t, " ")
          .concat(e, " 0Q")
          .concat(t, " ")
          .concat(t, " 0 ")
          .concat(e, "Q")
          .concat(-t, " ")
          .concat(t, " ")
          .concat(-e, " 0Q")
          .concat(-t, " ")
          .concat(-t, " 0 ")
          .concat(-e, "Z");
      };
      function F(e) {
        let {
            label: t,
            onClick: a,
            radius: s = 16,
            height: i = 56,
            tone: l = "silver",
            className: c,
            disabled: d,
          } = e,
          u = r.useRef(null),
          [p, m] = r.useState(0);
        r.useEffect(() => {
          let e = u.current;
          if (!e) return;
          let t = new ResizeObserver((t) => {
            var a, n, r;
            let [s] = t;
            return m(
              Math.round(
                null !=
                  (r =
                    null == (n = s.borderBoxSize) || null == (a = n[0])
                      ? void 0
                      : a.inlineSize)
                  ? r
                  : e.getBoundingClientRect().width,
              ),
            );
          });
          return (t.observe(e), () => t.disconnect());
        }, []);
        let h = Math.min(s, i / 2),
          x = i - 16,
          f = h >= i / 2 ? x / 2 : Math.max(5, h - 6);
        return (0, n.jsxs)("button", {
          ref: u,
          type: "button",
          onClick: a,
          disabled: d,
          className: (0, o.cn)(P().btn, "gold" === l && P().gold, c),
          style: {
            height: i,
            borderRadius: h,
            paddingLeft: Math.max(18, Math.min(h, 26)),
          },
          children: [
            (0, n.jsx)("span", { className: P().ring, "aria-hidden": !0 }),
            p > 0 &&
              (0, n.jsx)("svg", {
                className: P().light,
                viewBox: "0 0 ".concat(p, " ").concat(i),
                preserveAspectRatio: "none",
                "aria-hidden": !0,
                children: R.I.map((e, t) =>
                  (0, n.jsx)(
                    "rect",
                    {
                      className: S().ebL,
                      x: "0.75",
                      y: "0.75",
                      width: p - 1.5,
                      height: i - 1.5,
                      rx: Math.max(0, h - 0.75),
                      pathLength: "1000",
                      style: {
                        "--o": e.offset,
                        strokeOpacity: e.opacity,
                        strokeDasharray: "".concat(e.dash, " ").concat(e.gap),
                        strokeWidth: 1.5,
                      },
                    },
                    t,
                  ),
                ),
              }),
            (0, n.jsx)("span", { className: P().label, children: t }),
            (0, n.jsx)("span", {
              className: P().disc,
              style: { width: x, height: x, borderRadius: f },
              "aria-hidden": !0,
              children: (0, n.jsxs)("svg", {
                viewBox: "0 0 147 147",
                className: P().stars,
                children: [
                  (0, n.jsx)("g", {
                    transform: "translate(64 71.4)",
                    children: (0, n.jsx)("path", {
                      className: (0, o.cn)(S().ebS, S().ebSBig),
                      d: A(21.5),
                    }),
                  }),
                  (0, n.jsx)("g", {
                    transform: "translate(87.6 47.8)",
                    children: (0, n.jsx)("path", {
                      className: (0, o.cn)(S().ebS, S().ebSTr),
                      d: A(12),
                    }),
                  }),
                  (0, n.jsx)("g", {
                    transform: "translate(87.6 95.1)",
                    children: (0, n.jsx)("path", {
                      className: (0, o.cn)(S().ebS, S().ebSBr),
                      d: A(12),
                    }),
                  }),
                ],
              }),
            }),
          ],
        });
      }
      var E = a(36869),
        T = a(93409),
        O = a(58811),
        I = a(36107),
        H = a(51617),
        q = a(1816),
        z = a(71941);
      function V(e) {
        let { children: t, className: a, from: r = "assistant", ...s } = e;
        return (0, n.jsx)("div", {
          "data-from": r,
          "data-slot": "message-bubble",
          className: (0, o.cn)(
            "w-fit max-w-[88%] rounded-[16px] px-3.5 py-2.5 text-[13.5px] leading-[1.55] duration-200 animate-in fade-in-0",
            "system" !== r &&
              "zoom-in-[0.97] slide-in-from-bottom-1 motion-reduce:animate-none",
            "user" === r &&
              "ms-auto origin-bottom-right rounded-ee-[5px] bg-foreground font-medium text-background rtl:origin-bottom-left",
            "assistant" === r &&
              "origin-bottom-left rounded-ss-[5px] bg-[#141416] text-[#e4e4e8] shadow-[inset_0_0_0_1px_rgba(255,255,255,0.07)] rtl:origin-bottom-right",
            "system" === r &&
              "mx-auto max-w-full bg-transparent px-0 py-1 text-center text-[11.5px] text-[#8e8e95]",
            a,
          ),
          ...s,
          children: t,
        });
      }
      let B = [2.8, 2.15, 1.55, 1.2],
        W = [1.4, 1.22, 1.1, 1.04];
      function D(e, t, a) {
        var n;
        return null === t ? 1 : null != (n = a[Math.abs(e - t)]) ? n : 1;
      }
      function U(e) {
        var t;
        let {
            className: a,
            messages: s,
            stickToBottom: i = !0,
            header: l,
            viewportClassName: c,
            listClassName: d,
            ...u
          } = e,
          p = (0, q.kj)(z.f),
          m = (0, q.ZL)(),
          [h, x] = r.useState(null),
          [f, g] = r.useState(),
          [b, v] = r.useState([]),
          y = r.useRef(new Map()),
          w = r.useRef(null),
          j = r.useRef(!0),
          k = s.filter((e) => {
            var t;
            return (
              (null != (t = e.from) ? t : e.bare ? "system" : "user") === "user"
            );
          }),
          N = r.useRef(k);
        N.current = k;
        let _ = s.map((e) => e.id).join("|");
        r.useEffect(() => {
          let e = w.current;
          if (!e) return;
          let t = 0,
            a = () => {
              let t,
                a = e.getBoundingClientRect(),
                n = a.top + e.clientHeight / 2,
                r = [],
                s = 1 / 0;
              for (let i of N.current) {
                let l = y.current.get(i.id);
                if (!l) continue;
                let o = l.getBoundingClientRect();
                o.bottom > a.top &&
                  o.top < a.top + e.clientHeight &&
                  r.push(i.id);
                let c = Math.abs(o.top + o.height / 2 - n);
                c < s && ((s = c), (t = i.id));
              }
              (g(t),
                v((e) =>
                  e.length === r.length && e.every((e, t) => e === r[t])
                    ? e
                    : r,
                ),
                (j.current =
                  e.scrollHeight - e.scrollTop - e.clientHeight < 48));
            },
            n = () => {
              (cancelAnimationFrame(t), (t = requestAnimationFrame(a)));
            },
            r = new ResizeObserver(n);
          for (let t of (r.observe(e), y.current.values())) r.observe(t);
          return (
            e.addEventListener("scroll", n, { passive: !0 }),
            a(),
            () => {
              (cancelAnimationFrame(t),
                r.disconnect(),
                e.removeEventListener("scroll", n));
            }
          );
        }, [_]);
        let M = null == (t = k.at(-1)) ? void 0 : t.id,
          R = r.useRef(M);
        return (
          r.useLayoutEffect(() => {
            let e = w.current;
            e &&
              i &&
              (M !== R.current && ((R.current = M), (j.current = !0)),
              j.current && (e.scrollTop = e.scrollHeight));
          }, [s, i, M]),
          (0, n.jsx)(H.Kq, {
            delayDuration: 0,
            children: (0, n.jsxs)("section", {
              className: (0, o.cn)(
                "relative flex h-60 w-full overflow-hidden",
                a,
              ),
              "data-slot": "message-scroller",
              ...u,
              children: [
                k.length > 1 &&
                  (0, n.jsx)("nav", {
                    "aria-label": p("scroller.questions"),
                    className:
                      "absolute inset-y-0 start-1 z-10 flex w-6 flex-col justify-center gap-0.5 py-2",
                    onPointerLeave: () => x(null),
                    children: k.map((e, t) => {
                      var a;
                      let r = e.id === f || b.includes(e.id) || t === h;
                      return (0, n.jsxs)(
                        H.bL,
                        {
                          open: t === h,
                          children: [
                            (0, n.jsx)(H.l9, {
                              asChild: !0,
                              children: (0, n.jsx)("button", {
                                type: "button",
                                "aria-current": e.id === f ? "true" : void 0,
                                "aria-label": p("scroller.jump", {
                                  q: null != (a = e.preview) ? a : "",
                                }),
                                className:
                                  "flex h-2.5 w-full items-center rounded-sm border-0 bg-transparent p-0 outline-none focus-visible:ring-2 focus-visible:ring-[#FFCC00]/50",
                                onBlur: () => x(null),
                                onClick: () =>
                                  ((e) => {
                                    let t = w.current,
                                      a = y.current.get(e.id);
                                    if (!t || !a) return;
                                    let n = t.getBoundingClientRect(),
                                      r = a.getBoundingClientRect();
                                    t.scrollTo({
                                      top:
                                        t.scrollTop +
                                        r.top -
                                        n.top -
                                        t.clientHeight / 2 +
                                        r.height / 2,
                                      behavior: window.matchMedia(
                                        "(prefers-reduced-motion: reduce)",
                                      ).matches
                                        ? "auto"
                                        : "smooth",
                                    });
                                  })(e),
                                onFocus: () => x(t),
                                onPointerEnter: () => x(t),
                                children: (0, n.jsx)("span", {
                                  "aria-hidden": !0,
                                  className: (0, o.cn)(
                                    "block h-0.5 w-2.5 origin-left rounded-full transition-[transform,background-color,opacity] duration-200 rtl:origin-right [transition-timing-function:cubic-bezier(0.23,1,0.32,1)] will-change-transform",
                                    r
                                      ? "bg-[#FFCC00] opacity-100"
                                      : "bg-white/25 opacity-80",
                                  ),
                                  style: {
                                    transform: "scaleX("
                                      .concat(D(t, h, B), ") scaleY(")
                                      .concat(D(t, h, W), ")"),
                                  },
                                }),
                              }),
                            }),
                            (0, n.jsx)(H.ZL, {
                              children: (0, n.jsxs)(H.UC, {
                                side: "rtl" === m ? "left" : "right",
                                sideOffset: 10,
                                className:
                                  "z-[100] w-max max-w-[min(15rem,calc(100vw-5rem))] rounded-[10px] bg-[#141416] px-3 py-2.5 shadow-[0_12px_32px_-8px_rgba(0,0,0,0.65)] ring-1 ring-white/10 animate-in fade-in-0 zoom-in-95",
                                children: [
                                  (0, n.jsxs)("span", {
                                    className:
                                      "mb-1 flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[1.1px] text-[#FFCC00] rtl:tracking-normal",
                                    children: [
                                      (0, n.jsx)("span", {
                                        className:
                                          "h-1.5 w-1.5 rounded-full bg-[#FFCC00]",
                                        "aria-hidden": !0,
                                      }),
                                      p("scroller.question", { n: t + 1 }),
                                    ],
                                  }),
                                  (0, n.jsx)("span", {
                                    dir: "auto",
                                    className:
                                      "line-clamp-3 block text-[12.5px] leading-[1.45] text-[#e4e4e8]",
                                    children: e.preview,
                                  }),
                                ],
                              }),
                            }),
                          ],
                        },
                        e.id,
                      );
                    }),
                  }),
                (0, n.jsxs)("div", {
                  ref: w,
                  className: (0, o.cn)(
                    "h-full min-w-0 flex-1 overflow-y-auto overscroll-contain py-4 pe-1 [mask-image:linear-gradient(to_bottom,transparent,#000_1.25rem,#000_calc(100%-1.25rem),transparent)] [scrollbar-width:none] [&::-webkit-scrollbar]:hidden",
                    k.length > 1 ? "ps-8" : "ps-1",
                    c,
                  ),
                  "data-slot": "message-scroller-viewport",
                  children: [
                    l,
                    (0, n.jsx)("div", {
                      className: (0, o.cn)("flex flex-col gap-3", d),
                      children: s.map((e) => {
                        var t;
                        return (0, n.jsx)(
                          "div",
                          {
                            ref: (t) => {
                              t
                                ? y.current.set(e.id, t)
                                : y.current.delete(e.id);
                            },
                            "data-message-id": e.id,
                            children: e.bare
                              ? e.content
                              : (0, n.jsx)(V, {
                                  from: null != (t = e.from) ? t : "user",
                                  children: e.content,
                                }),
                          },
                          e.id,
                        );
                      }),
                    }),
                  ],
                }),
              ],
            }),
          })
        );
      }
      var G = a(46361),
        Q = a(88582),
        Y = a(60418);
      function Z(e) {
        let t = arguments.length > 1 && void 0 !== arguments[1] && arguments[1],
          a =
            arguments.length > 2 && void 0 !== arguments[2]
              ? arguments[2]
              : "en",
          n = (0, Q.tJ)(e, t),
          r = new Date(n),
          s = 0 === r.getHours() && 0 === r.getMinutes(),
          i = "en" === a;
        return {
          at: n,
          clock: s
            ? (0, Y.Nj)(z.f, a)("chat.midnight")
            : i
              ? r.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
              : (0, Y.i$)(a, { hour: "2-digit", minute: "2-digit" }).format(r),
          date: i
            ? r.toLocaleDateString([], { day: "numeric", month: "long" })
            : (0, Y.i$)(a, { day: "numeric", month: "long" }).format(r),
        };
      }
      let X = (e) => String(e).padStart(2, "0");
      function $(e, t, a) {
        let [r, s = ""] = e.split("{left}");
        return (0, n.jsxs)(n.Fragment, {
          children: [
            r,
            (0, n.jsx)("span", {
              className: a,
              style: { color: O.VR.text100 },
              children: t,
            }),
            s,
          ],
        });
      }
      function K(e) {
        let { left: t, total: a, size: r = 14 } = e,
          s = r >= 16 ? 2.4 : 2.1,
          i = (r - s) / 2,
          l = 2 * Math.PI * i,
          o = a > 0 ? Math.max(0, Math.min(1, t / a)) : 0;
        return (0, n.jsxs)("svg", {
          width: r,
          height: r,
          viewBox: "0 0 ".concat(r, " ").concat(r),
          className: "shrink-0 -rotate-90",
          "aria-hidden": !0,
          children: [
            (0, n.jsx)("circle", {
              cx: r / 2,
              cy: r / 2,
              r: i,
              fill: "none",
              stroke: "#2a2a2f",
              strokeWidth: s,
            }),
            o > 0 &&
              (0, n.jsx)("circle", {
                cx: r / 2,
                cy: r / 2,
                r: i,
                fill: "none",
                stroke: O.VR.gold,
                strokeWidth: s,
                strokeLinecap: "round",
                strokeDasharray: ""
                  .concat(Math.max(0.01, l * o), " ")
                  .concat(l),
              }),
          ],
        });
      }
      function J(e) {
        let { left: t, total: a } = e,
          r = (0, q.kj)(z.f);
        if (!a) return null;
        let s = r("chat.leftOfTotal", { left: t, total: a });
        return (0, n.jsxs)("span", {
          className:
            "ms-0.5 inline-flex h-8 shrink-0 select-none items-center gap-1.5 px-1 text-[13px] tabular-nums",
          style: { color: "var(--panel-muted, #8e8e95)" },
          title: s,
          "aria-label": s,
          role: "img",
          children: [
            (0, n.jsx)(K, { left: t, total: a, size: 15 }),
            (0, n.jsx)("span", {
              children: $(r("chat.left"), t, "font-medium"),
            }),
          ],
        });
      }
      function ee(e) {
        let { left: t, total: a } = e,
          s = (0, q.kj)(z.f),
          i = (0, q.Ym)(),
          [l, o] = r.useState(null);
        if ((r.useEffect(() => o(Z(Date.now(), !1, i).clock), [i]), !a))
          return null;
        let c = Math.round((Math.max(0, Math.min(a, t)) / a) * 20);
        return (0, n.jsxs)("div", {
          className: "mt-4 w-full px-1",
          children: [
            (0, n.jsxs)("div", {
              className:
                "flex items-baseline justify-between gap-3 text-[12.5px] tabular-nums",
              children: [
                (0, n.jsx)("span", {
                  style: { color: O.VR.text400 },
                  children: $(
                    s("chat.leftOfTotal", { total: a }),
                    t,
                    "font-semibold",
                  ),
                }),
                l &&
                  (0, n.jsx)("span", {
                    className: "shrink-0 text-[12px]",
                    style: { color: O.VR.text500 },
                    children: s("chat.resetsAt", { time: l }),
                  }),
              ],
            }),
            (0, n.jsx)("div", {
              className: "mt-2 flex gap-[3px]",
              "aria-hidden": !0,
              children: Array.from({ length: 20 }, (e, t) =>
                (0, n.jsx)(
                  "span",
                  {
                    className: "h-[6px] flex-1 rounded-[2px]",
                    style:
                      t < c
                        ? {
                            background: O.VR.gold,
                            opacity: 0.55 + ((t + 1) / Math.max(c, 1)) * 0.45,
                          }
                        : { background: "#212125" },
                  },
                  t,
                ),
              ),
            }),
          ],
        });
      }
      function et() {
        let e = (0, q.kj)(z.f);
        return (0, n.jsx)("p", {
          className:
            "shrink-0 px-6 pb-[max(env(safe-area-inset-bottom),14px)] pt-2 text-center text-[11.5px] tracking-[0.01em] rtl:tracking-normal",
          style: { color: O.VR.text500 },
          children: e("chat.smallPrint"),
        });
      }
      var ea = a(8075),
        en = a.n(ea);
      let er = (e) => {
        let { ch: t } = e;
        return (0, n.jsx)("span", { className: en().roll, children: t });
      };
      function es(e) {
        var t;
        let { text: a, className: r, style: s } = e,
          i = /^[\d:]+$/.test(a);
        return (0, n.jsx)("span", {
          dir: i ? "ltr" : void 0,
          className: (0, o.cn)(en().figures, "tabular-nums", r),
          style: s,
          "aria-hidden": !0,
          children: (null != (t = a.match(/\d+|\D/g)) ? t : []).map((e, t) =>
            /\d/.test(e)
              ? (0, n.jsx)(
                  "span",
                  {
                    dir: "ltr",
                    className: "inline-flex",
                    children: [...e].map((e, a) =>
                      (0, n.jsx)(
                        er,
                        { ch: e },
                        "".concat(t, "-").concat(a, "-").concat(e),
                      ),
                    ),
                  },
                  "n".concat(t),
                )
              : " " === e
                ? (0, n.jsx)("span", { className: "w-[0.3em]" }, "s".concat(t))
                : (0, n.jsx)(
                    "span",
                    {
                      className: /[a-z\u0600-\u06ff]/.test(e)
                        ? "ms-[0.06em] text-[0.62em] font-medium"
                        : "px-[0.04em]",
                      style: { color: O.VR.text500 },
                      children: e,
                    },
                    "s".concat(t),
                  ),
          ),
        });
      }
      function ei(e) {
        let {
            resting: t,
            perDay: a,
            lead: s = !1,
            onBack: i,
            className: l,
          } = e,
          c = (0, q.kj)(z.f),
          d = (0, q.Ym)(),
          u = (function (e, t, a) {
            let [n, s] = r.useState(null),
              [i, l] = r.useState(null);
            r.useEffect(() => {
              let a,
                n = () => {
                  (s(Date.now()),
                    (a = setTimeout(n, 1008 - (Date.now() % 1e3))));
                };
              return (l(Z(Date.now(), e, t)), n(), () => clearTimeout(a));
            }, [e, t]);
            let o = null !== i && null !== n && n >= i.at;
            return (
              r.useEffect(() => {
                o && (null == a || a());
              }, [o, a]),
              null === i || null === n
                ? null
                : { ...i, left: Math.max(0, i.at - n) }
            );
          })(t, d, i);
        return (0, n.jsx)("div", {
          role: "status",
          className: (0, o.cn)(
            "flex min-h-[22px] flex-wrap items-center justify-center gap-x-2 gap-y-1 text-center text-[13px]",
            en().fadeIn,
            l,
          ),
          style: { color: O.VR.text400 },
          children:
            u &&
            (0, n.jsxs)(n.Fragment, {
              children: [
                s &&
                  (0, n.jsx)("span", {
                    className: "w-full sm:w-auto",
                    style: { color: O.VR.text200 },
                    children: t
                      ? c("chat.restingUntil", { date: u.date })
                      : a
                        ? c("chat.usedToday", { count: a })
                        : c("chat.usedTodayAll"),
                  }),
                (0, n.jsx)("span", {
                  children: c(t ? "chat.backIn" : "chat.nextIn"),
                }),
                (0, n.jsx)(es, {
                  text: (function (e) {
                    let t =
                        arguments.length > 1 && void 0 !== arguments[1]
                          ? arguments[1]
                          : "en",
                      a = Math.max(0, Math.floor(e / 1e3)),
                      n = Math.floor(a / 86400),
                      r = Math.floor(a / 3600),
                      s = Math.floor(a / 60) % 60;
                    if (!n)
                      return ""
                        .concat(X(r), ":")
                        .concat(X(s), ":")
                        .concat(X(a % 60));
                    let i = (0, Y.Nj)(z.f, t);
                    return ""
                      .concat(n)
                      .concat(i("chat.unitD"), " ")
                      .concat(X(r % 24))
                      .concat(i("chat.unitH"), " ")
                      .concat(X(s))
                      .concat(i("chat.unitM"));
                  })(u.left, d),
                  className: "font-medium",
                  style: { color: O.VR.text100 },
                }),
                (0, n.jsx)("span", {
                  className: "sr-only",
                  children: t
                    ? c("chat.srOn", { date: u.date })
                    : c("chat.srAt", { clock: u.clock }),
                }),
              ],
            }),
        });
      }
      var el = a(62020);
      let eo = {
          reading: "chat.reading",
          thinking: "chat.thinking",
          searching: "chat.searching",
          writing: "chat.writing",
        },
        ec = 'url("data:image/svg+xml,'.concat(
          encodeURIComponent(
            "<svg xmlns='http://www.w3.org/2000/svg' width='140' height='140'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/><feColorMatrix type='saturate' values='0'/></filter><rect width='100%' height='100%' filter='url(#n)'/></svg>",
          ),
          '")',
        );
      function ed(e) {
        let { className: t } = e,
          a = (0, q.kj)(z.f);
        return (0, n.jsxs)("span", {
          className: (0, o.cn)(
            "relative inline-flex h-[18px] items-center overflow-hidden rounded-[5px] px-[7px] text-[10px] font-bold uppercase leading-none tracking-[0.18em] rtl:tracking-normal",
            en().drift,
            t,
          ),
          style: {
            background:
              "linear-gradient(90deg,#FFCC00 0%,#FFCC00 12%,#FFE680 24%,#FFCC00 36%,#FFCC00 55%,#FFE680 68%,#FFCC00 80%,#FFCC00 100%)",
            color: "#14141a",
            boxShadow: "inset 0 0 0 1px rgba(255,255,255,.28)",
          },
          children: [
            (0, n.jsx)("span", {
              className: "relative z-[1]",
              children: a("chat.agents"),
            }),
            (0, n.jsx)("span", {
              "aria-hidden": !0,
              className: (0, o.cn)("pointer-events-none absolute", en().grain),
              style: {
                inset: -24,
                backgroundImage: ec,
                backgroundSize: "140px 140px",
                mixBlendMode: "overlay",
                opacity: 0.32,
              },
            }),
          ],
        });
      }
      let eu = [
          "M510 393 L463 465 L716 465 L826 633 L715 791 L462 792 L511 862 L762 862 L917 627 L760 393 Z",
          "M400 528 H625 L572 588 H354 Z",
          "M349 658 H568 L619 721 H394 Z",
        ],
        ep = { cx: 687, cy: 629, r: 41 };
      function em(e) {
        let {
            size: t = 36,
            color: a = O.VR.gold,
            outline: r = !1,
            className: s,
          } = e,
          i = r
            ? {
                fill: "none",
                stroke: a,
                strokeWidth: 22,
                strokeLinejoin: "round",
              }
            : { fill: a };
        return (0, n.jsxs)("svg", {
          viewBox: "325 320 620 620",
          width: t,
          height: t,
          className: (0, o.cn)("shrink-0", s),
          "aria-hidden": !0,
          children: [
            eu.map((e) => (0, n.jsx)("path", { d: e, ...i }, e)),
            (0, n.jsx)("circle", { ...ep, ...i }),
          ],
        });
      }
      function eh(e) {
        let { look: t, size: a = 36, className: r } = e;
        return (0, n.jsx)("span", {
          className: (0, o.cn)("block", en().appear, r),
          style: { width: a, height: a },
          children: (() => {
            switch (t) {
              case "dotsDim":
                return (0, n.jsx)(I.GX, {
                  state: "rest",
                  nodes: !1,
                  size: a,
                  style: { opacity: 0.62 },
                });
              case "solid":
                return (0, n.jsx)(em, { size: a });
              case "outline":
                return (0, n.jsx)(em, { size: a, outline: !0 });
              case "white":
                return (0, n.jsx)(em, { size: a, color: "#ececee" });
              default:
                return (0, n.jsx)(I.GX, { state: "rest", nodes: !1, size: a });
            }
          })(),
        });
      }
      function ex(e) {
        let { phase: t, at: a, lens: r, rest: s = "solid", resting: i } = e,
          l = (0, q.kj)(z.f),
          c = (0, q.Ym)(),
          d = "done" !== t,
          u = d
            ? (0, n.jsx)(I.GX, {
                state: "searching" === t ? "reading" : t,
                nodes: !1,
                size: 36,
              })
            : i
              ? (0, n.jsx)("span", {
                  className: (0, o.cn)("block", en().appear),
                  children: (0, n.jsx)(I.GX, {
                    state: "waiting",
                    nodes: !1,
                    size: 36,
                  }),
                })
              : (0, n.jsx)(eh, { look: s });
        return (0, n.jsxs)("div", {
          className: "flex items-center gap-3",
          children: [
            (0, n.jsx)("span", {
              className: "-my-1 block h-9 w-9 shrink-0",
              children: u,
            }),
            (0, n.jsxs)("div", {
              className: "min-w-0 leading-tight",
              children: [
                (0, n.jsxs)("div", {
                  className: "flex items-center gap-2",
                  children: [
                    (0, n.jsx)("span", {
                      className: "text-[14px] font-semibold tracking-[-0.1px]",
                      style: { color: O.VR.text100 },
                      children: "EXUNU",
                    }),
                    (0, n.jsx)(ed, {}),
                  ],
                }),
                (0, n.jsx)("div", {
                  className: "mt-[4px] text-[11.5px]",
                  style: { color: d ? O.VR.text300 : O.VR.text500 },
                  children: d
                    ? (0, n.jsx)(el.i, {
                        text: l(eo[t]),
                        orb: !1,
                        stagger: 0.045,
                      })
                    : null != i
                      ? i
                      : ""
                          .concat(l("chat.answered", { time: (0, G.nR)(a, c) }))
                          .concat(r ? " \xb7 ".concat(r) : ""),
                }),
              ],
            }),
          ],
        });
      }
      function ef(e) {
        var t;
        let { line: a, live: s, followUp: l, lens: o } = e,
          c = (0, q.kj)(z.f),
          d = (0, q.Ym)(),
          { text: u, typing: p } = (function (e, t) {
            let [a, n] = r.useState(() => (t ? 0 : e.length)),
              s = r.useMemo(
                () =>
                  window.matchMedia("(prefers-reduced-motion: reduce)").matches,
                [],
              ),
              i = r.useRef(e.length);
            i.current = e.length;
            let l = r.useRef(a);
            l.current = a;
            let o = !s && a < e.length;
            r.useEffect(() => {
              if (!o) return;
              let e = 0,
                t = performance.now(),
                a = 0,
                r = (s) => {
                  let o = Math.min(64, s - t);
                  t = s;
                  let c = i.current - l.current;
                  if (c > 0) {
                    let e = Math.floor(
                      (a += (Math.max(70, (1e3 * c) / 4200) * o) / 1e3),
                    );
                    e > 0 && ((a -= e), n((t) => Math.min(i.current, t + e)));
                  }
                  e = requestAnimationFrame(r);
                };
              return (
                (e = requestAnimationFrame(r)),
                () => cancelAnimationFrame(e)
              );
            }, [o]);
            let c = s ? e.length : Math.min(a, e.length);
            return { text: e.slice(0, c), typing: o };
          })(a.text, s),
          m =
            s && !a.text
              ? a.searching
                ? "searching"
                : l || a.limit
                  ? "thinking"
                  : "reading"
              : s || p
                ? "writing"
                : "done",
          h =
            a.limit && !a.muted
              ? c("chat.resting", { clock: Z(a.at, !1, d).clock })
              : void 0;
        return (0, n.jsxs)(n.Fragment, {
          children: [
            (0, n.jsx)(ex, { phase: m, at: a.at, lens: o, resting: h }),
            u &&
              (0, n.jsx)("div", {
                className: "mt-2.5 text-[15.5px] leading-[1.75]",
                style: { color: a.muted ? O.VR.text400 : O.VR.text100 },
                children: (0, n.jsx)(G.Fn, {
                  text: u,
                  streaming: "writing" === m,
                }),
              }),
            "done" === m &&
              !!(null == (t = a.sources) ? void 0 : t.length) &&
              (0, n.jsx)(G.jp, { list: a.sources }),
            "done" === m &&
              a.app &&
              (0, n.jsxs)(i(), {
                href: "/app",
                className:
                  "mt-4 inline-flex h-10 items-center gap-2 rounded-[12px] bg-[#FFCC00] px-4 text-[14px] font-semibold text-[#0b0b0d] transition-colors hover:bg-[#ffd633] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FFCC00]/50",
                children: [
                  (0, n.jsx)(f.FI, {
                    className: "h-[17px] w-[17px]",
                    strokeWidth: 2,
                  }),
                  c("chat.appCta"),
                ],
              }),
            "done" === m &&
              a.note &&
              (0, n.jsx)("p", {
                className: "mt-3 text-[12px] leading-[1.5]",
                style: { color: O.VR.text500 },
                children: a.note,
              }),
          ],
        });
      }
      var eg = a(84342),
        eb = a.n(eg);
      function ev(e) {
        let { quiet: t = !1 } = e;
        return (0, n.jsxs)("div", {
          "aria-hidden": !0,
          className: (0, o.cn)(eb().root, t && eb().quiet),
          children: [
            (0, n.jsx)("span", { className: eb().haloWash }),
            (0, n.jsx)("span", { className: eb().haloCore }),
            (0, n.jsx)("span", { className: eb().vignette }),
            (0, n.jsx)("span", { className: eb().dust }),
            (0, n.jsx)("span", { className: eb().grain }),
          ],
        });
      }
      var ey = a(98029);
      let ew = "mx-auto w-full max-w-[720px] px-4 sm:px-6";
      function ej(e) {
        let { children: t } = e;
        return (0, n.jsxs)("span", {
          className: "relative inline-block pb-2",
          style: { color: O.VR.text100 },
          children: [
            t,
            (0, n.jsx)("svg", {
              className:
                "absolute -bottom-1 -start-[5%] h-[20px] w-[110%] rtl:-scale-x-100",
              viewBox: "0 0 140 24",
              fill: "none",
              preserveAspectRatio: "none",
              "aria-hidden": !0,
              children: (0, n.jsx)("path", {
                d: "M6 16 Q 70 24, 134 14",
                stroke: O.VR.gold,
                strokeWidth: "3",
                strokeLinecap: "round",
                fill: "none",
              }),
            }),
          ],
        });
      }
      function ek(e) {
        let { chat: t, open: a, onOpenChange: s } = e,
          i = (0, q.kj)(z.f),
          l = (0, q.Ym)(),
          c = (0, G.mK)(),
          d = (e) => {
            var t;
            return e
              ? null == (t = c.find((t) => t.id === e))
                ? void 0
                : t.name
              : void 0;
          },
          u = t.lines.length > 0,
          p = t.story,
          [m, h] = r.useState(null),
          [x, v] = r.useState(12);
        r.useEffect(() => {
          a && v(new Date().getHours());
        }, [a]);
        let y = (0, G.ie)(t.lines, t.busy, {
            member: (e) =>
              (0, n.jsx)("div", {
                className: (0, o.cn)("flex justify-end", en().fadeIn),
                children: (0, n.jsxs)("div", {
                  className:
                    "max-w-[85%] rounded-[16px] px-4 py-2.5 text-[15.5px] leading-[1.6]",
                  style: { background: O.VR.raised, color: O.VR.text100 },
                  dir: (0, ey.b)(e.text),
                  children: [
                    e.image &&
                      (0, n.jsx)(G.ze, {
                        src: e.image,
                        className: "mb-2 max-w-[260px]",
                      }),
                    !e.image &&
                      e.pictured &&
                      (0, n.jsx)("span", {
                        className: "mb-1 block text-[12.5px]",
                        style: { color: O.VR.text400 },
                        children: i("chat.pictureAttached"),
                      }),
                    (0, n.jsx)("span", {
                      className: "whitespace-pre-wrap",
                      children: e.text,
                    }),
                  ],
                }),
              }),
            agent: (e, a, r) => {
              var s;
              return (0, n.jsx)("div", {
                className: en().fadeIn,
                children: (0, n.jsx)(ef, {
                  line: e,
                  live: r,
                  followUp: a > 1,
                  lens: d(null == (s = t.lines[a - 1]) ? void 0 : s.mode),
                }),
              });
            },
            waiting: (e) => {
              var a;
              return (0, n.jsx)("div", {
                className: en().fadeIn,
                role: "status",
                children: (0, n.jsx)(ef, {
                  line: t.lines[e],
                  live: !0,
                  followUp: e > 1,
                  lens: d(null == (a = t.lines[e - 1]) ? void 0 : a.mode),
                }),
              });
            },
            stage: (e) =>
              (0, n.jsxs)("div", {
                className: (0, o.cn)(
                  "mx-auto max-w-[460px] px-2 text-center",
                  en().fadeIn,
                ),
                children: [
                  (0, n.jsxs)("div", {
                    className:
                      "flex items-center justify-center gap-1.5 text-[11.5px] font-medium",
                    style: { color: O.VR.text500 },
                    children: [
                      (0, n.jsx)("span", {
                        className: "h-[5px] w-[5px] rounded-full",
                        style: { background: O.VR.gold },
                        "aria-hidden": !0,
                      }),
                      i("chat.cardChanged", { time: (0, G.nR)(e.at, l) }),
                    ],
                  }),
                  (0, n.jsx)("p", {
                    className: "mt-1 text-[13.5px] leading-[1.55]",
                    style: { color: O.VR.text300 },
                    children: e.text,
                  }),
                ],
              }),
          }),
          w = t.canAsk
            ? (0, n.jsx)(O.VA, {
                lenses: c,
                lens: m,
                onLensChange: h,
                busy: t.busy,
                onStop: t.stop,
                onSend: (e, a, n) => void t.ask(e, a, n),
                autoFocus: a,
                placeholder: u
                  ? i("chat.followUp")
                  : i("chat.howHelp", {
                      asset: "Gold" === p.asset ? i("chat.gold") : p.asset,
                    }),
                context: u
                  ? void 0
                  : {
                      icon: (0, n.jsx)(b.o, { symbol: p.pair, size: 20 }),
                      label: p.pair,
                      note: p.timeframe,
                    },
                tools: u
                  ? (0, n.jsx)(J, { left: t.left, total: t.perDay })
                  : void 0,
                footer: u ? i("chat.smallPrint") : void 0,
              })
            : (0, n.jsxs)(n.Fragment, {
                children: [
                  (0, n.jsx)(ei, {
                    resting: t.resting,
                    perDay: t.perDay,
                    lead: !u,
                    onBack: t.refresh,
                  }),
                  u &&
                    (0, n.jsx)("p", {
                      className: "mt-4 text-center text-xs",
                      style: { color: O.VR.text500 },
                      children: i("chat.smallPrint"),
                    }),
                ],
              }),
          j =
            "flex h-8 items-center gap-1.5 rounded-[8px] px-2 text-[13px] font-medium text-[#8e8e95] transition-colors hover:bg-[#1f1f23] hover:text-[#ececee] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FFCC00]/40";
        return (0, n.jsx)(T.bL, {
          open: a,
          onOpenChange: s,
          children: (0, n.jsxs)(T.ZL, {
            children: [
              (0, n.jsx)(T.hJ, {
                className: (0, o.cn)(
                  en().overlay,
                  "fixed inset-0 z-[80] bg-[rgba(4,4,5,0.72)] backdrop-blur-[14px]",
                ),
              }),
              (0, n.jsxs)(T.UC, {
                translate: "no",
                "aria-describedby": void 0,
                onOpenAutoFocus: (e) => e.preventDefault(),
                className: (0, o.cn)(
                  en().focus,
                  "fixed inset-0 z-[80] flex flex-col overflow-hidden outline-none",
                  "sm:m-auto sm:h-[min(860px,calc(100dvh-56px))] sm:w-[min(980px,calc(100vw-56px))] sm:rounded-[20px] sm:shadow-[0_0_0_1px_rgba(255,255,255,0.07),0_60px_160px_-30px_rgba(0,0,0,0.95)]",
                ),
                style: {
                  fontFamily: g.PANEL_FONT,
                  WebkitFontSmoothing: "antialiased",
                  background: O.VR.page,
                },
                children: [
                  (0, n.jsx)(T.hE, {
                    className: "sr-only",
                    children: i("chat.title"),
                  }),
                  (0, n.jsx)(ev, { quiet: u }),
                  (0, n.jsxs)("header", {
                    className:
                      "flex shrink-0 items-center gap-2 px-3 pb-2 pt-[max(env(safe-area-inset-top),12px)] sm:px-4 sm:pt-3",
                    children: [
                      (0, n.jsxs)("div", {
                        className:
                          "flex min-w-0 items-center gap-2 px-2 text-[13.5px] font-medium",
                        style: { color: O.VR.text200 },
                        children: [
                          (0, n.jsx)(b.o, { symbol: p.pair, size: 20 }),
                          (0, n.jsxs)("span", {
                            className: "truncate",
                            children: [
                              p.pair,
                              (0, n.jsxs)("span", {
                                style: { color: O.VR.text500 },
                                children: [" \xb7 ", p.timeframe],
                              }),
                            ],
                          }),
                        ],
                      }),
                      (0, n.jsxs)("div", {
                        className: "ms-auto flex shrink-0 items-center gap-1",
                        children: [
                          u &&
                            (0, n.jsxs)("button", {
                              type: "button",
                              onClick: t.reset,
                              className: j,
                              "aria-label": i("chat.newChat"),
                              title: i("chat.newChat"),
                              children: [
                                (0, n.jsx)(f.Hb, { className: "h-4 w-4" }),
                                (0, n.jsx)("span", {
                                  className: "hidden sm:inline",
                                  children: i("chat.newChat"),
                                }),
                              ],
                            }),
                          (0, n.jsx)(T.bm, {
                            className: j,
                            "aria-label": i("chat.close"),
                            title: i("chat.close"),
                            children: (0, n.jsx)(f.X, {
                              className: "h-[18px] w-[18px]",
                            }),
                          }),
                        ],
                      }),
                    ],
                  }),
                  u
                    ? (0, n.jsxs)(n.Fragment, {
                        children: [
                          (0, n.jsx)("div", {
                            className: "relative flex min-h-0 flex-1",
                            children: (0, n.jsx)("div", {
                              className:
                                "mx-auto flex h-full min-h-0 w-full max-w-[720px] flex-1",
                              children: (0, n.jsx)(U, {
                                className: "h-auto min-h-0 flex-1 px-4 sm:px-5",
                                viewportClassName: "pe-2 pt-6 pb-10 sm:ps-1",
                                listClassName: "gap-7",
                                messages: y,
                              }),
                            }),
                          }),
                          (0, n.jsx)("div", {
                            className: (0, o.cn)(
                              ew,
                              "shrink-0 pb-[max(env(safe-area-inset-bottom),14px)]",
                            ),
                            children: w,
                          }),
                        ],
                      })
                    : (0, n.jsxs)(n.Fragment, {
                        children: [
                          (0, n.jsx)("div", {
                            className:
                              "flex min-h-0 flex-1 flex-col overflow-y-auto",
                            children: (0, n.jsxs)("div", {
                              className: (0, o.cn)(
                                ew,
                                "my-auto flex flex-col items-center py-8",
                              ),
                              children: [
                                (0, n.jsxs)("div", {
                                  className: (0, o.cn)(
                                    "mb-8 w-full text-center sm:mb-10",
                                    en().fadeIn,
                                  ),
                                  children: [
                                    (0, n.jsx)(I.GX, {
                                      state: "idle",
                                      size: 96,
                                      label: i("chat.title"),
                                      className: "mx-auto mb-5",
                                    }),
                                    (0, n.jsxs)("h1", {
                                      className:
                                        "text-[30px] font-light leading-tight tracking-[-0.6px] sm:text-[38px] sm:tracking-[-0.9px] rtl:tracking-normal sm:rtl:tracking-normal",
                                      style: { color: O.VR.text200 },
                                      children: [
                                        i(
                                          x < 12
                                            ? "chat.morning"
                                            : x < 18
                                              ? "chat.afternoon"
                                              : "chat.evening",
                                        ),
                                        t.name
                                          ? (0, n.jsxs)(n.Fragment, {
                                              children: [
                                                i("chat.nameComma"),
                                                (0, n.jsx)(ej, {
                                                  children: t.name,
                                                }),
                                              ],
                                            })
                                          : null,
                                      ],
                                    }),
                                  ],
                                }),
                                (0, n.jsxs)("div", {
                                  className: (0, o.cn)("w-full", en().fadeIn),
                                  style: { animationDelay: "60ms" },
                                  children: [
                                    w,
                                    t.canAsk &&
                                      (0, n.jsx)(ee, {
                                        left: t.left,
                                        total: t.perDay,
                                      }),
                                  ],
                                }),
                              ],
                            }),
                          }),
                          (0, n.jsx)(et, {}),
                        ],
                      }),
                ],
              }),
            ],
          }),
        });
      }
      function eN(e) {
        let { result: t, trigger: a } = e,
          s = (0, E.l9)(t),
          [i, l] = r.useState(!1),
          o = r.useRef(null),
          c = r.useCallback(() => {
            let e = "agents-".concat(Date.now());
            (window.history.pushState({ agents: e }, ""),
              (o.current = e),
              l(!0));
          }, []),
          d = r.useCallback(() => {
            var e;
            (l(!1),
              o.current &&
                (null == (e = window.history.state) ? void 0 : e.agents) ===
                  o.current &&
                window.history.back(),
              (o.current = null));
          }, []);
        return (r.useEffect(() => {
          if (!i) return;
          let e = () => {
            ((o.current = null), l(!1));
          };
          return (
            window.addEventListener("popstate", e),
            () => window.removeEventListener("popstate", e)
          );
        }, [i]),
        s.available)
          ? (0, n.jsxs)(n.Fragment, {
              children: [
                a({
                  props: {
                    type: "button",
                    onClick: c,
                    "aria-haspopup": "dialog",
                    "aria-expanded": i,
                  },
                  busy: s.busy,
                  asked: s.lines.some((e) => "member" === e.role),
                  asset: s.story.asset,
                }),
                (0, n.jsx)(ek, {
                  chat: s,
                  open: i,
                  onOpenChange: (e) => (e ? c() : d()),
                }),
              ],
            })
          : null;
      }
      let e_ = new Map(),
        eM = new Map();
      var eR = a(93059);
      a(14490);
      let eC = [
        "awaiting_sweep",
        "awaiting_shift",
        "awaiting_zone",
        "awaiting_retrace",
        "ready",
      ];
      function eS(e, t) {
        let a = (0, p.gM)(e);
        if (eC.includes(a))
          return {
            head: t("wait.head.".concat(a)),
            line: t("wait.line.".concat(a)),
          };
        let n =
            "no_direction" === a &&
            !!e.dealingRange &&
            e.dealingRange.high > e.dealingRange.low,
          r = "XAU/USD" === e.symbol ? t("wait.gold") : e.symbol;
        return {
          head: t("wait.head.none"),
          line: t(n ? "wait.line.sideways" : "wait.line.none", { asset: r }),
        };
      }
      function eL(e, t) {
        var a;
        let n = e.drawnWait;
        if (!n) return null;
        let r = (t) => (0, o.$g)(t, e.decimals);
        if ("running" === n && e.drawnRunning) {
          let a = e.drawnRunning,
            n = (0, c.cf)(Date.parse(a.issuedAt));
          return {
            head: t("wait.drawn.head.running", {
              side: t(
                "SELL" === a.direction ? "wait.drawn.sell" : "wait.drawn.buy",
              ),
            }),
            line: t(
              a.mine
                ? "wait.drawn.line.running_mine"
                : "wait.drawn.line.running",
              { entry: r(a.entry), time: n },
            ),
          };
        }
        let s = e.drawnHeldOrder
          ? " ".concat(
              t("wait.drawn.line.held", {
                side: t(
                  "SELL" === e.drawnHeldOrder.direction
                    ? "wait.drawn.sell"
                    : "wait.drawn.buy",
                ),
                entry: r(e.drawnHeldOrder.entry),
              }),
            )
          : "";
        if ("session" === n && e.drawnSession) {
          let a = e.drawnSession,
            { from: n, to: r } = (0, d.w_)(a);
          if ("week" === e.drawnSessionClose)
            return {
              head: t("wait.drawn.head.session_week"),
              line:
                ("nypm" === a
                  ? t("wait.drawn.line.session_nypm_week", { from: n, to: r })
                  : t("wait.drawn.line.session_week", {
                      session: t("wait.drawn.session.".concat(a)),
                      from: n,
                      to: r,
                    })) + s,
            };
          let i =
            "break" === e.drawnSessionClose && e.drawnSessionResume
              ? (0, c.cf)(Date.parse(e.drawnSessionResume)).replace(/ ET$/, "")
              : null;
          return {
            head: t("wait.drawn.head.session", { to: null != i ? i : r }),
            line:
              ("nypm" === a
                ? i
                  ? t("wait.drawn.line.session_nypm_break", {
                      from: n,
                      to: r,
                      open: i,
                    })
                  : t("wait.drawn.line.session_nypm", { from: n, to: r })
                : t("wait.drawn.line.session", {
                    session: t("wait.drawn.session.".concat(a)),
                    from: n,
                    to: r,
                  })) + s,
          };
        }
        if ("reopen" === n && e.drawnReopenUntil) {
          let a = (0, c.cf)(Date.parse(e.drawnReopenUntil)).replace(/ ET$/, "");
          return {
            head: t("wait.drawn.head.reopen", { to: a }),
            line: t("wait.drawn.line.reopen", { to: a }) + s,
          };
        }
        let i = e.plannedLevels,
          l = e.pendingZone,
          u = t(
            (null == l ? void 0 : l.type) === "fvg"
              ? "wait.drawn.fvg"
              : "wait.drawn.ob",
          ),
          p = l ? "".concat(r(l.bottom), " – ").concat(r(l.top)) : "";
        if ("read" === n || "read_at" === n) {
          let e = t(
            (null == l ? void 0 : l.bias) === "bear"
              ? "wait.drawn.bear"
              : "wait.drawn.bull",
          );
          return {
            head: t("wait.drawn.head.".concat(n), { dir: e }),
            line: t("wait.drawn.line.".concat(n), {
              dir: e,
              zone: u,
              range: p,
            }),
          };
        }
        let m = t(
            (null == i ? void 0 : i.direction) === "SELL"
              ? "wait.drawn.sell"
              : "wait.drawn.buy",
          ),
          h =
            "confirmation" === n && e.drawnZoneLeftAt
              ? (0, c.cf)(Date.parse(e.drawnZoneLeftAt)).replace(/ ET$/, "")
              : null,
          x = t(h ? "wait.drawn.head.left" : "wait.drawn.head.".concat(n), {
            side: m,
          }),
          f =
            "tomorrow" === n && (null != (a = e.drawnDayLosses) ? a : 1) > 1
              ? e.drawnDayLosses
              : null,
          g =
            "price" === n && null != e.drawnZoneMiddle
              ? r(e.drawnZoneMiddle)
              : null,
          b = "tomorrow" === n && !!e.drawnDayQuiet,
          v = h
            ? t("wait.drawn.line.left", { zone: u, range: p, time: h })
            : b
              ? t("wait.drawn.line.tomorrow_quiet")
              : f
                ? t("wait.drawn.line.tomorrow_n", { count: f })
                : g
                  ? t("wait.drawn.line.price_mid", {
                      zone: u,
                      range: p,
                      mid: g,
                    })
                  : t("wait.drawn.line.".concat(n), {
                      zone: u,
                      range: p,
                      entry: i ? r(i.entry) : "",
                    });
        null != e.drawnMissedEntry &&
          (v = ""
            .concat(
              t("wait.drawn.missed", { entry: r(e.drawnMissedEntry) }),
              " ",
            )
            .concat(v));
        let y =
          "price" === n || "confirmation" === n
            ? (function (e, t, a) {
                let n = e.drawnTrend;
                if (!n) return null;
                let r = n.turnsTo
                  ? t("wait.drawn.trend.to", {
                      zone: t(
                        "fvg" === n.turnsTo.type
                          ? "wait.drawn.fvg"
                          : "wait.drawn.ob",
                      ),
                      range: ""
                        .concat(a(n.turnsTo.bottom), " – ")
                        .concat(a(n.turnsTo.top)),
                    })
                  : "";
                return t(
                  "bear" === n.side
                    ? "wait.drawn.trend.sell"
                    : "wait.drawn.trend.buy",
                  { ema: a(n.ema), to: r },
                );
              })(e, t, r)
            : null;
        return (y && (v = "".concat(v, " ").concat(y)), { head: x, line: v });
      }
      function eP(e) {
        let { result: t } = e,
          a = (0, q.kj)(eR.Q),
          r = t.plannedLevels;
        if (!(null == r ? void 0 : r.shown)) return null;
        let s = [
          { label: a("wait.plan.entry"), value: r.entry, tone: w.bright },
          { label: a("wait.plan.sl"), value: r.stopLoss, tone: "#f87171" },
          { label: a("wait.plan.tp1"), value: r.takeProfit1, tone: "#4ade80" },
          ...(null != r.takeProfit2 && r.takeProfit2 !== r.takeProfit1
            ? [
                {
                  label: a("wait.plan.tp2"),
                  value: r.takeProfit2,
                  tone: "#4ade80",
                },
              ]
            : []),
        ];
        return (0, n.jsxs)("div", {
          className: (0, o.cn)(k, "mt-7 max-w-[340px]"),
          "data-wait-plan": "",
          children: [
            (0, n.jsxs)("div", {
              className: (0, o.cn)(j, "flex items-center gap-2"),
              style: { color: w.label },
              children: [
                (0, n.jsx)("span", {
                  style: { color: w.bright },
                  children: a("wait.plan.title"),
                }),
                (0, n.jsx)("span", {
                  className: "text-[#3b3b40]",
                  children: "/",
                }),
                a(
                  "SELL" === r.direction ? "wait.drawn.sell" : "wait.drawn.buy",
                ),
              ],
            }),
            (0, n.jsx)("div", {
              className:
                "mt-3 grid grid-cols-2 gap-x-6 border-t border-white/[0.06]",
              children: s.map((e) => {
                let a;
                return (0, n.jsxs)(
                  "div",
                  {
                    className:
                      "flex items-baseline justify-between gap-3 border-b border-white/[0.06] py-2.5",
                    children: [
                      (0, n.jsx)("span", {
                        className: "text-[12.5px]",
                        style: { color: w.label },
                        children: e.label,
                      }),
                      (0, n.jsx)("span", {
                        dir: "ltr",
                        className: "text-[14px] font-medium tabular-nums",
                        style: { color: e.tone },
                        children: ((a = e.value), (0, o.$g)(a, t.decimals)),
                      }),
                    ],
                  },
                  e.label,
                );
              }),
            }),
            (0, n.jsx)("p", {
              className: "mt-3 text-[12px] leading-[1.5]",
              style: { color: w.label, textWrap: "pretty" },
              children: a("wait.plan.note"),
            }),
          ],
        });
      }
      let eA =
        "flex h-11 min-w-0 flex-1 items-center justify-center gap-2 rounded-full bg-[#141416] text-[13px] font-medium text-[#b9b9c0] transition-colors hover:bg-[#1a1a1d] hover:text-white focus-visible:text-white focus-visible:outline-none disabled:cursor-default disabled:opacity-60";
      function eF(e) {
        let { className: t } = e;
        return (0, n.jsxs)("svg", {
          viewBox: "0 0 24 24",
          fill: "none",
          stroke: "currentColor",
          strokeWidth: "1.9",
          strokeLinecap: "round",
          strokeLinejoin: "round",
          className: t,
          "aria-hidden": !0,
          children: [
            (0, n.jsx)("path", {
              d: "M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9",
            }),
            (0, n.jsx)("path", { d: "M10.3 21a1.94 1.94 0 0 0 3.4 0" }),
          ],
        });
      }
      function eE(e) {
        let { className: t } = e,
          { state: a, busy: r, toggle: s } = (0, h.NL)(),
          l = (0, q.kj)(eR.Q),
          o = "on" === a,
          c = l(
            o
              ? "wait.notifOn"
              : "blocked" === a
                ? "wait.notifBlocked"
                : "wait.notifyMe",
          ),
          d = (0, n.jsxs)(n.Fragment, {
            children: [
              o
                ? (0, n.jsx)(f.aJ, { className: "h-4 w-4 text-white" })
                : (0, n.jsx)(eF, { className: "h-4 w-4" }),
              (0, n.jsx)("span", { className: "truncate", children: c }),
            ],
          });
        return "unsupported" === a || "needs-install" === a
          ? (0, n.jsx)(i(), {
              href: "/app",
              className: t,
              title: l("wait.notify"),
              children: d,
            })
          : (0, n.jsx)("button", {
              type: "button",
              onClick: () => void s(),
              disabled: r || "loading" === a || "blocked" === a,
              "aria-pressed": o,
              className: t,
              title: l("blocked" === a ? "wait.allowNotif" : "wait.notify"),
              children: d,
            });
      }
      function eT(e) {
        let { result: t, onStartNew: a, onWords: s } = e,
          i = (function (e) {
            var t;
            let a = (0, q.kj)(eR.Q),
              s = "en" !== (0, q.Ym)(),
              i = r.useMemo(() => (0, u.F)(e), [e]),
              l = r.useMemo(() => eL(e, a), [e, a]),
              o = r.useMemo(
                () => (null != l ? l : s ? eS(e, a) : null),
                [l, s, e, a],
              ),
              c = r.useMemo(() => (0, p.HS)(e), [e]),
              d = e.marketStatus,
              h = (null == d ? void 0 : d.headlineFrom) === "closed",
              f =
                (null == d ? void 0 : d.headlineFrom) === "admin" &&
                !!d.headline,
              g =
                s && (h || (null == d ? void 0 : d.headlineFrom) === "session")
                  ? a(h ? "wait.session.closed" : "wait.session.asian")
                  : null,
              b =
                (null == d ? void 0 : d.headline) &&
                d.headlineFrom &&
                "engine" !== d.headlineFrom
                  ? null != g
                    ? g
                    : d.headline
                  : null,
              { brief: v, loading: y } = (function (e, t, a) {
                let n = (0, q.Ym)(),
                  s = r.useMemo(
                    () =>
                      JSON.stringify({
                        card: (0, E.kY)(e),
                        steps: t.steps.map((e) => {
                          let { title: t, detail: a, state: n } = e;
                          return { title: t, detail: a, state: n };
                        }),
                        ...("en" !== n ? { locale: n } : {}),
                      }),
                    [e, t, n],
                  ),
                  [i, l] = r.useState(() => {
                    var e;
                    return null != (e = e_.get(s)) ? e : null;
                  }),
                  [o, c] = r.useState(() => a && !e_.has(s));
                return (
                  r.useEffect(() => {
                    if (!a) {
                      (l(null), c(!1));
                      return;
                    }
                    if (e_.has(s)) {
                      var e;
                      (l(null != (e = e_.get(s)) ? e : null), c(!1));
                      return;
                    }
                    let t = !0;
                    (l(null), c(!0));
                    let n = eM.get(s);
                    n ||
                      ((n = fetch("/api/wait-brief", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: s,
                      })
                        .then((e) => (e.ok ? e.json() : { brief: null }))
                        .then((e) => {
                          var t;
                          return null != (t = e.brief) ? t : null;
                        })
                        .catch(() => null)
                        .then((e) => (e_.set(s, e), eM.delete(s), e))),
                      eM.set(s, n));
                    let r = window.setTimeout(() => {
                      t && c(!1);
                    }, 1e4);
                    return (
                      n.then((e) => {
                        (window.clearTimeout(r), t && (l(e), c(!1)));
                      }),
                      () => {
                        ((t = !1), window.clearTimeout(r));
                      }
                    );
                  }, [s, a]),
                  { brief: i, loading: o }
                );
              })(e, c, !h && !f && !l);
            return {
              s: i,
              closed: h,
              title: a(h ? "wait.marketClosed" : "wait.noTrade"),
              status:
                h || f
                  ? null
                  : null != (t = null == v ? void 0 : v.status)
                    ? t
                    : o
                      ? o.head
                      : (0, p.sL)(e),
              line: v
                ? v.line
                : l && !f
                  ? l.line
                  : b
                    ? (0, n.jsx)(x.s, { text: b })
                    : o
                      ? o.line
                      : i.line,
              lineText: v
                ? v.line
                : l && !f
                  ? l.line
                  : b
                    ? (0, m.sM)(b)
                    : o
                      ? o.line
                      : i.line,
              byAI: !!v,
              writing: y,
              button: (0, m.sM)(
                (null == d ? void 0 : d.buttonText) || a("wait.newAnalysis"),
              ),
            };
          })(t),
          l = (0, q.kj)(eR.Q),
          c = r.useRef(s);
        return (
          (c.current = s),
          r.useEffect(() => {
            var e;
            i.writing ||
              null == (e = c.current) ||
              e.call(c, { title: i.title, status: i.status, line: i.lineText });
          }, [i.writing, i.title, i.status, i.lineText]),
          (0, n.jsxs)("div", {
            className:
              "card-surface signal-card relative flex flex-col px-5 pb-5 pt-5 sm:px-6 sm:pt-6 xl:h-full",
            style: { fontFamily: g.PANEL_FONT },
            children: [
              (0, n.jsxs)("div", {
                className: (0, o.cn)(
                  j,
                  "flex items-center justify-between gap-3",
                ),
                style: { color: w.label },
                children: [
                  (0, n.jsxs)("span", {
                    className: "flex min-w-0 items-center",
                    children: [
                      (0, n.jsx)(b.o, {
                        symbol: i.s.pair,
                        size: 20,
                        className: "me-2.5",
                      }),
                      (0, n.jsx)("span", {
                        style: { color: w.bright },
                        children: i.s.pair,
                      }),
                      (0, n.jsx)("span", {
                        className: "px-2 text-[#3b3b40]",
                        children: "/",
                      }),
                      i.s.timeframe,
                    ],
                  }),
                  (0, n.jsxs)("span", {
                    className: "flex items-center gap-2",
                    style: { color: i.closed ? void 0 : w.bright },
                    children: [
                      !i.closed && (0, n.jsx)(N, {}),
                      l(i.closed ? "wait.closed" : "wait.live"),
                    ],
                  }),
                ],
              }),
              (0, n.jsxs)("div", {
                className: "mt-10",
                children: [
                  (0, n.jsxs)("h2", {
                    className:
                      "text-[36px] font-semibold leading-[1.05] tracking-[-1.5px] sm:text-[40px] sm:tracking-[-1.7px] rtl:tracking-normal sm:rtl:tracking-normal",
                    children: [
                      (0, n.jsxs)("span", {
                        className: "block text-white",
                        children: [i.title, "."],
                      }),
                      i.writing
                        ? (0, n.jsx)(_, {
                            className: "mt-3 h-[30px] w-[72%] rounded-[8px]",
                          })
                        : i.status &&
                          (0, n.jsxs)(
                            "span",
                            {
                              dir: "auto",
                              className: (0, o.cn)(k, "block rtl:text-right"),
                              style: { color: "#6f6f76" },
                              children: [i.status, "."],
                            },
                            i.byAI ? "ai" : "own",
                          ),
                    ],
                  }),
                  i.writing
                    ? (0, n.jsxs)("span", {
                        role: "status",
                        "aria-label": l("wait.aiWriting"),
                        className:
                          "mt-5 flex max-w-[340px] flex-col gap-2.5 py-1.5",
                        children: [
                          (0, n.jsx)(_, {
                            className: "h-2.5 w-[90%] rounded-full",
                          }),
                          (0, n.jsx)(_, {
                            className: "h-2.5 w-[58%] rounded-full",
                          }),
                        ],
                      })
                    : (0, n.jsx)(
                        "p",
                        {
                          dir: "auto",
                          className: (0, o.cn)(
                            k,
                            "mt-5 max-w-[340px] text-[14.5px] leading-[1.6] rtl:text-right",
                          ),
                          style: { color: w.body, textWrap: "pretty" },
                          children: i.line,
                        },
                        i.byAI ? "ai" : "own",
                      ),
                  i.byAI &&
                    (0, n.jsx)(M, {
                      className: "mt-4",
                      children: l("wait.byline"),
                    }),
                  !i.writing && !i.closed && (0, n.jsx)(eP, { result: t }),
                ],
              }),
              (0, n.jsxs)("div", {
                className: "mt-8",
                children: [
                  (0, n.jsxs)("div", {
                    className: "flex gap-2",
                    children: [
                      (0, n.jsx)(eE, { className: eA }),
                      (0, n.jsx)(eN, {
                        result: t,
                        trigger: (e) =>
                          (0, n.jsxs)("button", {
                            ...e.props,
                            className: eA,
                            children: [
                              (0, n.jsx)(f.oF, { className: "h-4 w-4" }),
                              (0, n.jsx)("span", {
                                className: "truncate",
                                children: e.busy
                                  ? l("wait.asking")
                                  : l("wait.ask"),
                              }),
                            ],
                          }),
                      }),
                    ],
                  }),
                  a &&
                    (0, n.jsx)(F, {
                      label: i.button,
                      onClick: a,
                      radius: 999,
                      className: "mt-3",
                    }),
                ],
              }),
            ],
          })
        );
      }
      let eO = "#f5b544";
      function eI() {
        return (0, n.jsx)(l.P.svg, {
          viewBox: "0 0 300 420",
          "aria-hidden": !0,
          className:
            "pointer-events-none absolute -end-[30px] top-1/2 h-[260px] w-auto -translate-y-1/2 rtl:-scale-x-100 sm:h-[300px] xl:-end-[44px] xl:h-[340px]",
          style: {
            maskImage:
              "linear-gradient(90deg, transparent 0%, #000 40%), linear-gradient(180deg, #000 60%, transparent 98%)",
            WebkitMaskImage:
              "linear-gradient(90deg, transparent 0%, #000 40%), linear-gradient(180deg, #000 60%, transparent 98%)",
            maskComposite: "intersect",
            WebkitMaskComposite: "source-in",
          },
          initial: { opacity: 0 },
          animate: { opacity: 0.34 },
          transition: { duration: 0.5, ease: "easeOut" },
          children: (0, n.jsxs)("g", {
            fill: "none",
            stroke: eO,
            strokeWidth: "4",
            strokeLinecap: "round",
            strokeLinejoin: "round",
            children: [
              (0, n.jsx)("path", {
                d: "M44 26 H256 Q270 26 270 40 V46 Q270 60 256 60 H44 Q30 60 30 46 V40 Q30 26 44 26 Z",
              }),
              (0, n.jsx)("path", { d: "M52 60 V72 H248 V60" }),
              (0, n.jsx)("path", {
                d: "M44 394 H256 Q270 394 270 380 V374 Q270 360 256 360 H44 Q30 360 30 374 V380 Q30 394 44 394 Z",
              }),
              (0, n.jsx)("path", { d: "M52 360 V348 H248 V360" }),
              (0, n.jsx)("path", {
                d: "M58 72 V190 C50 198 50 222 58 230 V348 M70 72 V190 C78 198 78 222 70 230 V348",
              }),
              (0, n.jsx)("path", {
                d: "M230 72 V190 C222 198 222 222 230 230 V348 M242 72 V190 C250 198 250 222 242 230 V348",
              }),
              (0, n.jsx)("path", {
                d: "M92 72 C92 150 140 172 144 210 C140 248 92 270 92 348 M208 72 C208 150 160 172 156 210 C160 248 208 270 208 348",
              }),
              (0, n.jsx)("path", {
                d: "M106 92 C108 128 120 148 132 164",
                strokeWidth: "2.5",
                opacity: "0.75",
              }),
              (0, n.jsx)("path", {
                d: "M96 346 C104 322 128 302 150 300 C172 302 196 322 204 346",
              }),
              (0, n.jsx)("path", {
                d: "M118 336 C128 324 140 318 150 317",
                strokeWidth: "2.5",
                opacity: "0.65",
              }),
              (0, n.jsxs)(l.P.g, {
                stroke: "none",
                fill: eO,
                initial: { opacity: 1 },
                animate: { opacity: 0 },
                transition: {
                  duration: 1.4,
                  ease: [0.65, 0, 0.35, 1],
                  delay: 0.5,
                },
                children: [
                  (0, n.jsx)("circle", { cx: "150", cy: "232", r: "2.6" }),
                  (0, n.jsx)("circle", { cx: "150", cy: "254", r: "2.3" }),
                  (0, n.jsx)("circle", { cx: "150", cy: "276", r: "2" }),
                ],
              }),
            ],
          }),
        });
      }
      function eH(e) {
        let {
            result: t,
            ageLabel: a,
            reason: r = "clock",
            onRefresh: s,
            refreshing: i = !1,
          } = e,
          l = (0, u.F)(t),
          c = (0, q.kj)(eR.Q);
        return (0, n.jsxs)("div", {
          className:
            "card-surface signal-card relative flex flex-col overflow-hidden px-5 pb-5 pt-5 sm:px-6 sm:pt-6 xl:h-full",
          style: { fontFamily: g.PANEL_FONT },
          children: [
            (0, n.jsx)(eI, {}),
            (0, n.jsx)("div", {
              className: (0, o.cn)(
                j,
                "relative flex min-h-[24px] items-center gap-3",
              ),
              style: { color: w.label },
              children: (0, n.jsxs)("span", {
                className: "flex min-w-0 items-center",
                children: [
                  (0, n.jsx)(b.o, {
                    symbol: l.pair,
                    size: 20,
                    className: "me-2.5",
                  }),
                  (0, n.jsx)("span", {
                    style: { color: w.bright },
                    children: l.pair,
                  }),
                  (0, n.jsx)("span", {
                    className: "px-2 text-[#3b3b40]",
                    children: "/",
                  }),
                  l.timeframe,
                ],
              }),
            }),
            (0, n.jsxs)("div", {
              className: "relative mt-10",
              children: [
                (0, n.jsxs)("h2", {
                  className:
                    "text-[36px] font-semibold leading-[1.05] tracking-[-1.5px] sm:text-[40px] sm:tracking-[-1.7px] rtl:tracking-normal sm:rtl:tracking-normal",
                  children: [
                    (0, n.jsx)("span", {
                      className: "block text-white",
                      children: c("expired.title"),
                    }),
                    (0, n.jsxs)("span", {
                      className: (0, o.cn)(k, "block"),
                      style: { color: "#6f6f76" },
                      children: [a.charAt(0).toUpperCase() + a.slice(1), "."],
                    }),
                  ],
                }),
                (0, n.jsx)("p", {
                  className: (0, o.cn)(
                    k,
                    "mt-5 max-w-[340px] text-[14.5px] leading-[1.6]",
                  ),
                  style: { color: w.body, textWrap: "pretty" },
                  children: c(
                    "update" === r ? "expired.update" : "expired.clock",
                  ),
                }),
              ],
            }),
            (0, n.jsx)("div", {
              className: "relative mt-8",
              children: (0, n.jsx)(F, {
                label: c(i ? "expired.running" : "expired.run"),
                onClick: s,
                disabled: i,
                radius: 999,
              }),
            }),
          ],
        });
      }
    },
    14490: (e, t, a) => {
      "use strict";
      a.d(t, { $y: () => l, n4: () => s });
      var n = a(95155),
        r = a(20243);
      function s() {
        return (0, n.jsxs)("div", {
          className:
            "card-surface signal-card flex flex-col gap-2.5 p-3 sm:p-5 xl:h-full",
          children: [
            (0, n.jsxs)("div", {
              className: "flex flex-col items-center gap-3 pb-2.5 pt-5",
              children: [
                (0, n.jsx)(r.E, {
                  className: "h-[66px] w-[66px] rounded-full",
                }),
                (0, n.jsx)(r.E, { className: "h-6 w-44 max-w-full" }),
                (0, n.jsx)(r.E, { className: "h-2.5 w-24" }),
              ],
            }),
            (0, n.jsx)("div", {
              className:
                "grid grid-cols-2 gap-2.5 md:grid-cols-4 xl:grid-cols-2",
              children: [0, 1, 2, 3].map((e) =>
                (0, n.jsx)(r.E, { className: "h-[86px] rounded-[14px]" }, e),
              ),
            }),
            (0, n.jsx)(r.E, { className: "h-[62px] rounded-[14px]" }),
            (0, n.jsx)(r.E, { className: "h-[150px] rounded-[14px]" }),
          ],
        });
      }
      function i() {
        return (0, n.jsxs)("div", {
          className:
            "card-surface signal-card flex flex-col px-5 pb-5 pt-5 sm:px-6 sm:pt-6 xl:h-full",
          children: [
            (0, n.jsxs)("div", {
              className: "flex items-center justify-between",
              children: [
                (0, n.jsx)(r.E, { className: "h-3 w-28" }),
                (0, n.jsx)(r.E, { className: "h-3 w-12" }),
              ],
            }),
            (0, n.jsxs)("div", {
              className: "mt-14 xl:my-auto",
              children: [
                (0, n.jsx)(r.E, { className: "h-9 w-56" }),
                (0, n.jsx)(r.E, { className: "mt-2.5 h-9 w-44" }),
                (0, n.jsx)(r.E, { className: "mt-6 h-4 w-72" }),
                (0, n.jsx)(r.E, { className: "mt-2 h-4 w-48" }),
              ],
            }),
            (0, n.jsxs)("div", {
              className: "mt-10",
              children: [
                (0, n.jsx)(r.E, { className: "h-12 w-full rounded-none" }),
                (0, n.jsx)(r.E, {
                  className: "mt-4 h-12 w-full rounded-[12px]",
                }),
              ],
            }),
          ],
        });
      }
      function l() {
        return (0, n.jsx)(i, {});
      }
    },
    20243: (e, t, a) => {
      "use strict";
      a.d(t, { E: () => s });
      var n = a(95155),
        r = a(64269);
      function s(e) {
        let { className: t, ...a } = e;
        return (0, n.jsx)("div", {
          className: (0, r.cn)("animate-pulse rounded-lg bg-overlay/[0.06]", t),
          ...a,
        });
      }
    },
    22286: (e, t, a) => {
      "use strict";
      a.d(t, { c: () => m });
      var n = a(95155),
        r = a(12115),
        s = a(41220),
        i = a(78672),
        l = a.n(i),
        o = a(87965),
        c = a(52973),
        d = a(1816),
        u = a(93059),
        p = a(46655);
      function m(e) {
        let { symbol: t, onRun: a, loading: i = !1, voice: m } = e,
          h = (0, d.kj)(u.Q),
          x = h("ready.readOn", { asset: t }),
          f = (function (e) {
            let t = r.useRef(null);
            return (
              r.useLayoutEffect(() => {
                let e = t.current;
                if (!e) return;
                let a = -1,
                  n = () => {
                    let t = e.clientWidth;
                    if (
                      t === a ||
                      0 === t ||
                      ((a = t),
                      (e.style.fontSize = ""),
                      (e.style.whiteSpace = ""),
                      e.scrollWidth <= t)
                    )
                      return;
                    let n =
                      (parseFloat(getComputedStyle(e).fontSize) * t) /
                      e.scrollWidth;
                    n >= 16
                      ? (e.style.fontSize = "".concat(
                          Math.floor(10 * n) / 10,
                          "px",
                        ))
                      : ((e.style.fontSize = "".concat(16, "px")),
                        (e.style.whiteSpace = "normal"));
                  };
                n();
                let r = new ResizeObserver(n);
                return (r.observe(e), () => r.disconnect());
              }, [e]),
              t
            );
          })(x);
        return (0, n.jsxs)("div", {
          className:
            "card-surface signal-card flex flex-col p-4 [container-type:inline-size] sm:p-5 xl:h-full",
          style: { fontFamily: o.PANEL_FONT },
          children: [
            (0, n.jsxs)(o.Plate, {
              className: "flex items-center gap-3 px-3.5 py-2.5",
              children: [
                (0, n.jsx)(s.f, {
                  className: "shrink-0",
                  style: { width: 26, height: 26 },
                }),
                (0, n.jsxs)("span", {
                  className: "flex min-w-0 flex-1 flex-col gap-[3px]",
                  children: [
                    (0, n.jsx)("span", {
                      className:
                        "text-[13.5px] font-medium leading-none tracking-[-0.1px] text-white",
                      children: h("ready.brand"),
                    }),
                    (0, n.jsx)("span", {
                      className:
                        "truncate text-[12px] leading-none rtl:py-[0.35em] rtl:-my-[0.35em]",
                      style: { color: o.PANEL_MUTED },
                      children: h("ready.analyst"),
                    }),
                  ],
                }),
                (0, n.jsx)(c.o, { symbol: t, size: 22 }),
              ],
            }),
            (0, n.jsx)("h2", {
              ref: f,
              className:
                "mt-5 overflow-hidden whitespace-nowrap font-semibold leading-[1.14] tracking-[-0.04em] text-white [font-size:min(26px,5.5cqi)] rtl:tracking-normal",
              children: x,
            }),
            (0, n.jsx)("p", {
              className: "mt-2 text-[13.5px] leading-[1.5] sm:text-[14px]",
              style: { color: o.PANEL_MUTED },
              children: h("ready.view"),
            }),
            (0, n.jsxs)("div", {
              className: m ? "mt-6 flex items-center gap-2.5" : "mt-6",
              children: [
                (0, n.jsxs)("button", {
                  type: "button",
                  onClick: a,
                  disabled: i,
                  className: m
                    ? "".concat(l().btn, " min-w-0 flex-1")
                    : l().btn,
                  children: [
                    (0, n.jsx)("span", {
                      "aria-hidden": !0,
                      className: "".concat(l().blob, " ").concat(l().violet),
                    }),
                    (0, n.jsx)("span", {
                      "aria-hidden": !0,
                      className: "".concat(l().blob, " ").concat(l().gold),
                    }),
                    (0, n.jsx)("span", {
                      "aria-hidden": !0,
                      className: "".concat(l().blob, " ").concat(l().cyan),
                    }),
                    (0, n.jsx)("span", {
                      "aria-hidden": !0,
                      className: l().glass,
                    }),
                    (0, n.jsx)("span", {
                      "aria-hidden": !0,
                      className: l().comet,
                    }),
                    (0, n.jsx)("span", {
                      className: l().label,
                      children: h("ready.analyzeNow", { asset: t }),
                    }),
                  ],
                }),
                m && (0, n.jsx)(p.C, { onClick: m.onStart, label: m.label }),
              ],
            }),
          ],
        });
      }
    },
    36107: (e, t, a) => {
      "use strict";
      a.d(t, { xj: () => x, GX: () => y });
      var n = a(95155),
        r = a(12115);
      let s = [
          [510, 393],
          [463, 465],
          [716, 465],
          [826, 633],
          [715, 791],
          [462, 792],
          [511, 862],
          [762, 862],
          [917, 627],
          [760, 393],
        ],
        i = [
          [
            [400, 528],
            [625, 528],
            [572, 588],
            [354, 588],
          ],
          [
            [349, 658],
            [568, 658],
            [619, 721],
            [394, 721],
          ],
        ],
        l = { x: 687, y: 629, r: 41 },
        o = [
          [633, 213],
          [532, 240],
          [827, 246],
          [375, 320],
          [228, 462],
          [171, 622],
          [208, 787],
          [344, 876],
          [1e3, 458],
          [1074, 606],
          [1054, 748],
          [974, 835],
          [447, 974],
          [625, 1030],
          [704, 1014],
          [836, 946],
        ],
        c = [
          [
            [633, 365],
            [633, 238],
          ],
          [
            [532, 360],
            [532, 264],
          ],
          [
            [698, 363],
            [698, 252],
            [806, 252],
          ],
          [
            [493, 372],
            [493, 322],
            [398, 322],
          ],
          [
            [760, 353],
            [803, 353],
            [803, 402],
          ],
          [
            [326, 560],
            [228, 560],
            [228, 488],
          ],
          [
            [298, 622],
            [196, 622],
          ],
          [
            [312, 681],
            [208, 681],
            [208, 762],
          ],
          [
            [383, 760],
            [344, 760],
            [344, 849],
          ],
          [
            [917, 558],
            [1e3, 558],
            [1e3, 484],
          ],
          [
            [946, 607],
            [1050, 607],
          ],
          [
            [940, 676],
            [1054, 676],
            [1054, 722],
          ],
          [
            [892, 740],
            [970, 740],
            [970, 810],
          ],
          [
            [563, 900],
            [563, 969],
            [471, 969],
          ],
          [
            [624, 898],
            [624, 1003],
          ],
          [
            [704, 898],
            [704, 990],
          ],
          [
            [745, 898],
            [745, 949],
            [811, 949],
          ],
        ],
        d = {
          full: { cx: 622.5, cy: 621.5, reach: 482 },
          core: { cx: 633, cy: 627.5, reach: 292 },
        },
        u = (e, t, a) => {
          let n = !1;
          for (let r = 0, s = e.length - 1; r < e.length; s = r++) {
            let [i, l] = e[r],
              [o, c] = e[s];
            l > a != c > a && t < ((o - i) * (a - l)) / (c - l) + i && (n = !n);
          }
          return n;
        },
        p = { core: 0, node: 1, trace: 2 },
        m = (e) => {
          let { cx: t, cy: a, reach: n } = d[e];
          return (e, r) => [(e - t) / n, -(r - a) / n];
        },
        h = new Map(),
        x = ["idle", "reading", "thinking", "writing", "waiting", "rest"],
        f = 2 * Math.PI,
        g = (e) => {
          let t = 43758.5453 * Math.sin(127.1 * e);
          return t - Math.floor(t);
        },
        b = new Map();
      function v(e, t, a) {
        let n = b.get(e);
        return (
          n || b.set(e, (n = { t: 0, last: t })),
          t > n.last && ((n.t += Math.min(t - n.last, 100) * a), (n.last = t)),
          n.t
        );
      }
      function y(e) {
        let {
            state: t,
            size: a = 32,
            speed: b = 1,
            paused: y = !1,
            label: w,
            nodes: j,
            dotSize: k,
            className: N,
            style: _,
          } = e,
          M = (0, r.useRef)(null),
          R = (0, r.useRef)(null);
        ((0, r.useEffect)(
          () =>
            (R.current = (function (e) {
              var t, a, n, r;
              let b,
                {
                  state: y = "idle",
                  size: w = 32,
                  speed: j = 1,
                  label: k,
                  nodes: N,
                  dotSize: _ = 1,
                } = arguments.length > 1 && void 0 !== arguments[1]
                  ? arguments[1]
                  : {};
              for (let [t, a] of Object.entries({
                width: w,
                height: w,
                viewBox: "0 0 ".concat(w, " ").concat(w),
                fill: "currentColor",
              }))
                e.setAttribute(t, String(a));
              k
                ? (e.setAttribute("role", "img"),
                  e.setAttribute("aria-label", k),
                  e.removeAttribute("aria-hidden"))
                : (e.setAttribute("aria-hidden", "true"),
                  e.removeAttribute("role"),
                  e.removeAttribute("aria-label"));
              let M = x.includes(y) ? y : "idle",
                R = null != N ? N : w >= 48,
                C = R ? "full" : "core",
                S = w / 2,
                L = 0.9 * S,
                P = L / d[C].reach,
                A = Math.min(2.9, Math.max(1.7, 0.021 * w)),
                {
                  pts: F,
                  kind: E,
                  cover: T,
                } = ((t = A / P),
                (a = R && w >= 64),
                (n = "halftone:"
                  .concat(t.toFixed(1), ":")
                  .concat(+R, ":")
                  .concat(+a)),
                (r = () => {
                  let e = m(R ? "full" : "core"),
                    n = [],
                    r = [],
                    d = [],
                    h = (t * Math.sqrt(3)) / 2;
                  for (let a = 393 - t, o = 0; a <= 862 + t; a += h, o++)
                    for (
                      let c = 349 - t + (o % 2) * (t / 2);
                      c <= 917 + t;
                      c += t
                    ) {
                      let o = Math.min(
                        1,
                        Math.max(
                          0,
                          0.5 +
                            (function (e, t) {
                              let a = !1,
                                n = 1 / 0;
                              for (let r of [s, ...i])
                                (u(r, e, t) && (a = !0),
                                  r.forEach((a, s) => {
                                    let [i, l] = a,
                                      [o, c] = r[(s + 1) % r.length],
                                      d = o - i,
                                      u = c - l,
                                      p = Math.max(
                                        0,
                                        Math.min(
                                          1,
                                          ((e - i) * d + (t - l) * u) /
                                            (d * d + u * u),
                                        ),
                                      );
                                    n = Math.min(
                                      n,
                                      Math.hypot(i + d * p - e, l + u * p - t),
                                    );
                                  }));
                              let r = Math.hypot(e - l.x, t - l.y);
                              return (
                                r <= l.r && (a = !0),
                                (n = Math.min(n, Math.abs(r - l.r))),
                                a ? n : -n
                              );
                            })(c, a) /
                              t,
                        ),
                      );
                      o < 0.12 || (n.push(e(c, a)), r.push(p.core), d.push(o));
                    }
                  if (R)
                    for (let [t, a] of o)
                      (n.push(e(t, a)), r.push(p.node), d.push(1));
                  if (R && a)
                    for (let a of c) {
                      let s = a
                          .slice(1)
                          .reduce(
                            (e, t, n) =>
                              e + Math.hypot(t[0] - a[n][0], t[1] - a[n][1]),
                            0,
                          ),
                        i = Math.max(2, Math.round((s - 30) / t));
                      for (let t = 0; t < i; t++) {
                        let l = 14 + ((s - 40) * (t + 0.5)) / i;
                        for (let t = 1; t < a.length; t++) {
                          let [s, i] = a[t - 1],
                            [o, c] = a[t],
                            u = Math.hypot(o - s, c - i);
                          if (l <= u || t === a.length - 1) {
                            let t = Math.min(1, l / u);
                            (n.push(e(s + (o - s) * t, i + (c - i) * t)),
                              r.push(p.trace),
                              d.push(0.4));
                            break;
                          }
                          l -= u;
                        }
                      }
                    }
                  return {
                    pts: n,
                    kind: Uint8Array.from(r),
                    cover: Float32Array.from(d),
                  };
                }),
                (b = h.get(n)) || h.set(n, (b = r())),
                b),
                O = 0.46 * A * _,
                [I, H] = m(C)(l.x, l.y),
                q = R ? d.core.reach / d.full.reach : 1,
                z = F.map((e, t) => g(1.37 * t + 0.11)),
                V = F.map((e, t) => 0.3 > g(2.91 * t + 0.7)),
                B = F.map(() =>
                  e.appendChild(
                    document.createElementNS(
                      "http://www.w3.org/2000/svg",
                      "circle",
                    ),
                  ),
                ),
                W = (e) => {
                  let t =
                    -1.15 +
                    2.3 *
                      ((1 -
                        Math.cos(Math.PI * Math.min(1, (e % 2200) / 1800))) /
                        2);
                  F.forEach((a, n) => {
                    let [r, s] = a,
                      i = E[n],
                      l =
                        i === p.node
                          ? 1.45 * O
                          : i === p.trace
                            ? 0.62 * O
                            : O * Math.sqrt(T[n]),
                      o = i === p.trace ? 0.55 : 0.85,
                      c = 0;
                    if ("idle" === M)
                      ((l *=
                        0.8 +
                        0.32 *
                          (c =
                            0.5 +
                            0.5 *
                              Math.sin(
                                (f * (0.8 * r + 0.45 * s)) / 0.9 -
                                  (f * e) / 2600,
                              ))),
                        (o *= 0.6 + 0.4 * c));
                    else if ("reading" === M) {
                      let e = r - t;
                      ((l *=
                        0.78 +
                        0.62 *
                          (c =
                            e > 0
                              ? Math.exp(-((e / 0.09) ** 2))
                              : 0.6 * Math.max(0, 1 + e / 0.6) +
                                0.4 * Math.exp(-((e / 0.09) ** 2)))),
                        (o = 0.5 + 0.5 * c));
                    } else if ("thinking" === M)
                      (V[n] &&
                        (c =
                          Math.max(
                            0,
                            1 -
                              7 * Math.abs(((e / 1500 + 7.3 * z[n]) % 1) - 0.5),
                          ) ** 2),
                        (l *= 0.78 + 0.8 * c),
                        (o = 0.42 + 0.58 * c));
                    else if ("writing" === M) {
                      let t = Math.hypot(r - I, s - H) / (R ? 1 : q);
                      for (let a of [0, 0.5]) {
                        let n = ((e / 1400 + a) % 1) * 1.35;
                        c = Math.max(
                          c,
                          Math.exp(-(((t - n) / 0.1) ** 2)) * (1 - n / 1.35),
                        );
                      }
                      ((l *= 0.8 + 0.7 * c), (o = 0.45 + 0.55 * c));
                    } else
                      "waiting" === M &&
                        ((l *=
                          0.78 +
                          0.22 * (c = 0.5 - 0.5 * Math.cos((f * e) / 3400))),
                        (o = 0.35 + 0.4 * c));
                    let d = B[n];
                    (d.setAttribute("cx", (S + r * L).toFixed(2)),
                      d.setAttribute("cy", (S - s * L).toFixed(2)),
                      d.setAttribute("r", Math.max(0.45, l).toFixed(2)),
                      d.setAttribute(
                        "fill-opacity",
                        Math.min(1, o).toFixed(2),
                      ));
                  });
                },
                D = "".concat(M, "@").concat(j);
              W(v(D, performance.now(), j));
              let U =
                  "rest" === M ||
                  matchMedia("(prefers-reduced-motion: reduce)").matches,
                G = !0,
                Q = 0,
                Y = !1,
                Z = new IntersectionObserver(
                  (e) => (G = e[e.length - 1].isIntersecting),
                );
              function X(e) {
                let t = v(D, e, j);
                (G && W(t), (Q = requestAnimationFrame(X)));
              }
              Z.observe(e);
              let $ = () => {
                  (cancelAnimationFrame(Q), (Q = 0));
                },
                K = () => {
                  Q || U || Y || (Q = requestAnimationFrame(X));
                };
              return (
                K(),
                {
                  pause: $,
                  play: K,
                  destroy() {
                    ((Y = !0), $(), Z.disconnect(), e.replaceChildren());
                  },
                }
              );
            })(M.current, {
              state: t,
              size: a,
              speed: b,
              label: w,
              nodes: j,
              dotSize: k,
            })).destroy,
          [t, a, b, w, j, k],
        ),
          (0, r.useEffect)(() => {
            y ? R.current.pause() : R.current.play();
          }, [y, t, a, b, w, j, k]));
        let C = w ? { role: "img", "aria-label": w } : { "aria-hidden": !0 };
        return (0, n.jsx)("svg", {
          ref: M,
          width: a,
          height: a,
          viewBox: "0 0 ".concat(a, " ").concat(a),
          fill: "currentColor",
          className: N,
          style: { color: "#FFCC00", overflow: "visible", ..._ },
          ...C,
        });
      }
    },
    36869: (e, t, a) => {
      "use strict";
      a.d(t, { Cw: () => u, kY: () => p, l9: () => m });
      var n = a(12115),
        r = a(56425),
        s = a(7202),
        i = a(6826),
        l = a(41681),
        o = a(80745),
        c = a(1816),
        d = a(71941);
      async function u() {
        return (0, o.Hs)() &&
          "on" ===
            (await Promise.race([
              (0, o.cm)(
                "BLGAm2ZGZdtbGT7kMFJfjwRJGmHIgVtURKEXZnlz7P3dFfc8nYr72QQFeiZ09iK-7cVvl7ZUOInHQDnR4IIIKi8",
              ).catch(() => "off"),
              new Promise((e) => setTimeout(() => e("off"), 1500)),
            ]))
          ? "on"
          : "off";
      }
      function p(e) {
        let t = (0, r.F)(e),
          a = e.marketStatus,
          n =
            (null == a ? void 0 : a.headline) &&
            a.headlineFrom &&
            "engine" !== a.headlineFrom
              ? (0, i.sM)(a.headline)
              : void 0;
        return {
          symbol: e.symbol,
          timeframe: e.timeframe,
          line: t.line.slice(0, 300),
          market: t.market.label.slice(0, 40),
          facts: (0, s.F)(e)
            .facts.slice(0, 8)
            .map((e) => ({ k: e.k.slice(0, 40), v: e.v.slice(0, 120) })),
          ...(n ? { note: n.slice(0, 400) } : {}),
          closed: (null == a ? void 0 : a.headlineFrom) === "closed",
        };
      }
      function m(e) {
        var t, a, s, i;
        let o = (0, c.kj)(d.f),
          m = (0, c.Ym)(),
          [h, x] = n.useState(null),
          [f, g] = n.useState([]),
          [b, v] = n.useState(null),
          [y, w] = n.useState(!1),
          j = n.useRef(null),
          k = n.useRef(0),
          N = n.useMemo(() => (0, r.F)(e), [e]),
          _ = "symbol="
            .concat(encodeURIComponent(e.symbol), "&timeframe=")
            .concat(encodeURIComponent(e.timeframe)),
          M = n.useCallback(() => {
            var e;
            ((k.current += 1),
              null == (e = j.current) || e.abort(),
              (j.current = null),
              w(!1));
          }, []);
        n.useEffect(
          () => () => {
            var e;
            return null == (e = j.current) ? void 0 : e.abort();
          },
          [],
        );
        let R = n.useRef(N.line),
          C = n.useRef(N.line);
        C.current = N.line;
        let S = n.useRef(!0),
          L = n.useRef(null),
          P = n.useCallback(() => {
            fetch("/api/agent-chat?".concat(_), { cache: "no-store" })
              .then((e) => (e.ok ? e.json() : { available: !1 }))
              .then((e) => {
                var t, a, n;
                if (!S.current || (x(e), L.current === _)) return;
                ((L.current = _), M());
                let r =
                    null !=
                    (n = null == (t = e.conversation) ? void 0 : t.lines)
                      ? n
                      : [],
                  s =
                    r.length > 0 &&
                    (null == (a = e.conversation) ? void 0 : a.stage) !==
                      C.current;
                ((R.current = C.current),
                  g(
                    s
                      ? [
                          ...r,
                          { role: "stage", text: C.current, at: Date.now() },
                        ]
                      : r,
                  ),
                  v(_));
              })
              .catch(
                () =>
                  S.current && x((e) => (null != e ? e : { available: !1 })),
              );
          }, [_, M]);
        n.useEffect(() => {
          S.current = !0;
          try {
            for (let e = window.localStorage.length - 1; e >= 0; e--) {
              let t = window.localStorage.key(e);
              (null == t ? void 0 : t.startsWith("exunu:agents:")) &&
                window.localStorage.removeItem(t);
            }
          } catch (e) {}
          return (
            P(),
            () => {
              S.current = !1;
            }
          );
        }, [P]);
        let A = n.useCallback(() => {
          (M(),
            g([]),
            fetch("/api/agent-chat?".concat(_), { method: "DELETE" }).catch(
              () => void 0,
            ));
        }, [M, _]);
        n.useEffect(() => {
          y ||
            b !== _ ||
            R.current === N.line ||
            ((R.current = N.line),
            g((e) =>
              e.some((e) => "stage" !== e.role)
                ? [...e, { role: "stage", text: N.line, at: Date.now() }]
                : e,
            ));
        }, [y, b, _, N.line]);
        let F = null != (a = null == h ? void 0 : h.left) ? a : 0,
          E = null != (s = null == h ? void 0 : h.perDay) ? s : F,
          T = !!(null == h ? void 0 : h.resting),
          O = !!(null == h ? void 0 : h.told),
          I = !!(null == h ? void 0 : h.available) && !T && (F > 0 || !O),
          H = n.useCallback(
            async function (t) {
              let a =
                  arguments.length > 1 && void 0 !== arguments[1]
                    ? arguments[1]
                    : null,
                n =
                  arguments.length > 2 && void 0 !== arguments[2]
                    ? arguments[2]
                    : null,
                r = (
                  t.trim() || (a ? "What do you see in this chart?" : "")
                ).slice(0, 500);
              if (!r || y || !I) return;
              let s = f.filter((e) => "stage" !== e.role),
                i = s
                  .filter((e, t) => {
                    var a;
                    return (
                      !e.muted &&
                      e.text &&
                      !e.limit &&
                      !(null == (a = s[t + 1]) ? void 0 : a.limit)
                    );
                  })
                  .slice(-8)
                  .map((e) => {
                    let { role: t, text: a, image: n, pictured: r } = e;
                    return {
                      role: t,
                      text: ""
                        .concat(n || r ? "[picture attached] " : "")
                        .concat(a)
                        .slice(0, 1500),
                    };
                  }),
                c = ++k.current,
                d = Date.now();
              w(!0);
              let h = 0 === F;
              g((e) => [
                ...e,
                {
                  role: "member",
                  text: r,
                  image: null == a ? void 0 : a.url,
                  mode: n,
                  at: d,
                },
                { role: "agent", text: "", at: d, ...(h ? { limit: !0 } : {}) },
              ]);
              let b = function (e) {
                  let t =
                      arguments.length > 1 &&
                      void 0 !== arguments[1] &&
                      arguments[1],
                    a =
                      arguments.length > 2 && void 0 !== arguments[2]
                        ? arguments[2]
                        : {};
                  k.current === c &&
                    g((n) => {
                      var r;
                      let s = n[n.length - 1];
                      if (!s || "agent" !== s.role) return n;
                      let i = (null == (r = a.sources) ? void 0 : r.length)
                        ? a.sources
                        : void 0;
                      return [
                        ...n.slice(0, -1),
                        {
                          ...s,
                          text: e,
                          muted: t,
                          at: Date.now(),
                          searching: !!a.searching && !e,
                          sources: i,
                          note: a.note,
                          ...(a.app ? { app: !0 } : {}),
                        },
                      ];
                    });
                },
                v = new AbortController();
              j.current = v;
              let N = "",
                _ = "";
              try {
                let t = await u(),
                  s = await fetch("/api/agent-chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                      question: r,
                      history: i,
                      card: p(e),
                      ...(n ? { mode: n } : {}),
                      ...(a
                        ? { image: { mediaType: a.mediaType, data: a.data } }
                        : {}),
                      tz: Intl.DateTimeFormat().resolvedOptions().timeZone,
                      ...("en" !== m ? { locale: m } : {}),
                      alerts: t,
                    }),
                    signal: v.signal,
                  });
                if (!s.ok || !s.body) {
                  let e = await s.json().catch(() => ({}));
                  (b(e.error || o("chat.sorry"), !0),
                    "daily" === e.reason &&
                      x((e) => (e ? { ...e, left: 0, told: !0 } : e)),
                    "monthly" === e.reason &&
                      x((e) => (e ? { ...e, resting: !0 } : e)));
                  return;
                }
                let d = Number(s.headers.get("X-Questions-Left"));
                Number.isFinite(d) && x((e) => (e ? { ...e, left: d } : e));
                let f = "today" === s.headers.get("X-Agents-Limit");
                f !== h &&
                  k.current === c &&
                  g((e) => {
                    let t = e[e.length - 1];
                    return (null == t ? void 0 : t.role) === "agent"
                      ? [...e.slice(0, -1), { ...t, limit: f }]
                      : e;
                  });
                let y = s.body.getReader(),
                  w = new TextDecoder();
                for (;;) {
                  let { done: e, value: t } = await y.read();
                  if (e) break;
                  _ += w.decode(t, { stream: !0 });
                  let a = (0, l.JN)(_);
                  ((N = a.text), b(N, !1, a));
                }
                N.trim()
                  ? f && x((e) => (e ? { ...e, left: 0, told: !0 } : e))
                  : b(o("chat.sorry"), !0);
              } catch (e) {
                v.signal.aborted
                  ? b(N ? "".concat(N, " …") : o("chat.stopped"), !N)
                  : b(o("chat.dropped"), !0);
              } finally {
                k.current === c && ((j.current = null), w(!1));
              }
            },
            [y, I, F, f, m, e, o],
          ),
          q = n.useCallback(() => {
            var e;
            return null == (e = j.current) ? void 0 : e.abort();
          }, []);
        return {
          available: !!(null == h ? void 0 : h.available),
          name: null != (i = null == h ? void 0 : h.name) ? i : null,
          lines: f,
          busy: y,
          ask: H,
          stop: q,
          reset: A,
          canAsk: I,
          left: F,
          perDay: E,
          resting: T,
          told: O,
          refresh: P,
          story: N,
          closed:
            (null == (t = e.marketStatus) ? void 0 : t.headlineFrom) ===
            "closed",
        };
      }
    },
    37208: (e) => {
      e.exports = {
        overlay: "trade-result-popup_overlay__XWb6P",
        resultCard: "trade-result-popup_resultCard__lZM0E",
        win: "trade-result-popup_win__QbKlH",
        loss: "trade-result-popup_loss__JH_NI",
        even: "trade-result-popup_even__0LItN",
        close: "trade-result-popup_close__rK_Km",
        emblem: "trade-result-popup_emblem__SE8o1",
        title: "trade-result-popup_title__k8lz3",
        subtitle: "trade-result-popup_subtitle__si4Ht",
        plates: "trade-result-popup_plates__oGIv_",
        plate: "trade-result-popup_plate__M205s",
        pairRow: "trade-result-popup_pairRow__5Bq7D",
        pairName: "trade-result-popup_pairName__qqQEm",
        pairSymbol: "trade-result-popup_pairSymbol__rRdzv",
        pairFull: "trade-result-popup_pairFull__SNfRP",
        side: "trade-result-popup_side__FOsp8",
        sideBuy: "trade-result-popup_sideBuy__k5TL5",
        sideSell: "trade-result-popup_sideSell__o1LnX",
        stats: "trade-result-popup_stats__gCNm4",
        stat: "trade-result-popup_stat__SnFXq",
        statLabel: "trade-result-popup_statLabel__HqBg4",
        statValue: "trade-result-popup_statValue__FiawB",
        pipsBox: "trade-result-popup_pipsBox__wS_X_",
        pipsLabel: "trade-result-popup_pipsLabel__jVNMH",
        pipsValue: "trade-result-popup_pipsValue__V5onB",
        button: "trade-result-popup_button__K0GBL",
        actions: "trade-result-popup_actions__aDGf8",
        share: "trade-result-popup_share__SusGt",
        inline: "trade-result-popup_inline__vBcA8",
      };
    },
    39918: (e, t, a) => {
      "use strict";
      a.d(t, { Wb: () => F, ke: () => P, n4: () => g.n4 });
      var n = a(95155),
        r = a(88661),
        s = a.n(r),
        i = a(12115),
        l = a(71408),
        o = a(34486),
        c = a(30895),
        d = a(26549),
        u = a(64269);
      let p = {
        ob: { label: "Order Block Entry", institutional: !0 },
        fvg: { label: "Fair Value Gap Entry", institutional: !0 },
        breaker: { label: "Breaker Entry", institutional: !0 },
        inversion: { label: "Inverse FVG Entry", institutional: !0 },
        structural: {
          label: "Structural Entry — No Institutional POI",
          institutional: !1,
        },
        market: {
          label: "Market Entry — No Institutional POI",
          institutional: !1,
        },
      };
      var m = a(29711),
        h = a(68926),
        x = a(5609),
        f = a(12609),
        g = a(14490),
        b = a(2893),
        v = a(86659),
        y = a(7560),
        w = a(60418),
        j = a(1816),
        k = a(93059);
      let N = {
        missed: { en: "Missed", ar: "فاتتك", fr: "Manqu\xe9" },
        launchedAt: {
          en: "Launched {time}",
          ar: "أُطلقت {time}",
          fr: "Lanc\xe9 {time}",
        },
        now: { en: "Now", ar: "الآن", fr: "Actuel" },
        pips: { en: "{pips} pips", ar: "{pips} نقطة", fr: "{pips} pips" },
        note: {
          en: "You weren't handed this trade, so it isn't in your History. If you follow it now, it's at your own responsibility and it won't be counted.",
          ar: "لم تُسلَّم لك هذه الصفقة، لذلك ليست في سجلك. إن دخلتها الآن فعلى مسؤوليتك، ولن تُحتسب لك.",
          fr: "Ce trade ne vous a pas \xe9t\xe9 remis, il n’est donc pas dans votre historique. Si vous le suivez maintenant, c’est sous votre responsabilit\xe9 et il ne sera pas comptabilis\xe9.",
        },
      };
      var _ = a(78672),
        M = a.n(_),
        R = a(27063);
      let C = {
          up: v.oH.green,
          down: v.oH.red,
          flat: "var(--panel-muted, #8a8a92)",
        },
        S = "#f59e0b";
      function L(e) {
        let { className: t, strokeWidth: a } = e;
        return (0, n.jsx)(x.sEF, {
          className: (0, u.cn)(t, "rtl:-scale-x-100"),
          strokeWidth: a,
        });
      }
      function P(e) {
        var t, a, r;
        let {
            result: s,
            saving: c,
            saved: x,
            onSave: b,
            livePrice: w,
            onStartNew: N,
            onCloseTrade: _,
            share: M,
            freshness: C,
            instant: S = !1,
            compact: L = !1,
            onWords: P,
            grade: F,
          } = e,
          E =
            "BUY" === s.direction
              ? "buy"
              : "SELL" === s.direction
                ? "sell"
                : "wait",
          T = (0, j.kj)(k.Q),
          I = (0, j.Ym)(),
          [H, q] = i.useState(S);
        if (
          (i.useEffect(() => {
            if (S) return;
            let e = setTimeout(() => q(!0), 1500);
            return () => clearTimeout(e);
          }, [S]),
          !H)
        )
          return "wait" === E
            ? (0, n.jsx)(g.$y, {})
            : (0, n.jsxs)(n.Fragment, {
                children: [
                  (0, n.jsx)(g.n4, {}),
                  (0, n.jsx)("img", {
                    src: "sell" === E ? "/bear.svg" : "/bull.svg",
                    alt: "",
                    "aria-hidden": !0,
                    className: "hidden",
                  }),
                ],
              });
        let z = s.decimals,
          V = (0, d.xf)(s.symbol).pip || 1e-4,
          D = (e, t) => Math.abs(e - t) / V,
          U = D(s.entry, s.stopLoss),
          G = D(s.takeProfit2, s.entry),
          Q = s.riskReward;
        if (null == C ? void 0 : C.stale)
          return (0, n.jsx)(f.Cc, {
            result: s,
            ageLabel: C.ageLabel,
            reason: C.reason,
            onRefresh: C.onRefresh,
            refreshing: C.refreshing,
          });
        if ("wait" === E)
          return (0, n.jsx)(f._H, { result: s, onStartNew: N, onWords: P });
        let Y = x && null != w ? (0, m.VA)(s, w, V) : null,
          Z = Y ? { ...Y, price: w } : null,
          X = s.issuedAt ? Date.parse(s.issuedAt) : NaN,
          $ =
            Number.isFinite(X) && Date.parse(s.createdAt) - X > 6e4
              ? (0, h.cf)(X)
              : null,
          K = (r = s.poiClass) && r in p ? { cls: r, ...p[r] } : null,
          J = K && "en" !== I ? { ...K, label: T("poi.".concat(K.cls)) } : K,
          ea = A(
            {
              entry: s.entry,
              stopLoss: s.stopLoss,
              takeProfit1: s.takeProfit1,
              takeProfit2: s.takeProfit2,
              decimals: z,
              pip: V,
              previousStopLoss: s.breakeven
                ? s.breakeven.previousStopLoss
                : null,
            },
            T,
          );
        return (0, n.jsxs)(v.ir, {
          sell: "sell" === E,
          compact: L,
          children: [
            (0, n.jsx)(v.P9, {
              pair: s.symbol,
              sell: "sell" === E,
              poi: J,
              compact: L,
            }),
            (0, n.jsxs)("div", {
              className: (0, u.cn)(
                "relative flex flex-col gap-2.5",
                L ? "mt-4" : "mt-5",
              ),
              children: [
                (0, n.jsx)(W, { levels: ea, icons: !0, palette: B }),
                (0, n.jsx)(O, { riskPips: U, rr: Q, rewardPips: G }),
                F &&
                  (0, n.jsx)(R.c, {
                    grade: F,
                    withheld: !!s.drawnWithheldFromMembers,
                    className: "px-1",
                  }),
                (0, n.jsx)(l.N, {
                  mode: "wait",
                  initial: !1,
                  children:
                    x && Z
                      ? (0, n.jsx)(
                          o.P.div,
                          {
                            initial: { opacity: 0 },
                            animate: { opacity: 1 },
                            exit: { opacity: 0 },
                            transition: {
                              duration: 0.35,
                              ease: [0.22, 1, 0.36, 1],
                            },
                            children: (0, n.jsx)(et, {
                              plan: s,
                              price: Z.price,
                              pips: Z.pips,
                              decimals: z,
                              pip: V,
                              since: null != (t = s.issuedAt) ? t : s.createdAt,
                              givenAt: $,
                            }),
                          },
                          "tracking",
                        )
                      : (0, n.jsx)(
                          o.P.div,
                          {
                            initial: { opacity: 0 },
                            animate: { opacity: 1 },
                            exit: { opacity: 0 },
                            transition: { duration: 0.25 },
                            children: (0, n.jsx)(ee, {
                              plan: s,
                              decimals: z,
                              saving: c,
                              since: null != (a = s.issuedAt) ? a : s.createdAt,
                              givenAt: $,
                            }),
                          },
                          "arming",
                        ),
                }),
                (_ || M) &&
                  (0, n.jsxs)("div", {
                    className: "mt-1 flex items-center gap-2",
                    children: [
                      M &&
                        (0, n.jsx)(y.k, {
                          target: M,
                          className:
                            "flex h-12 shrink-0 items-center justify-center gap-2 rounded-full bg-white/[0.09] px-5 text-[15px] font-semibold text-[#ececee] transition-[background-color,transform] hover:bg-white/[0.13] active:scale-[0.985]",
                        }),
                      _ &&
                        (0, n.jsx)("div", {
                          className: "min-w-0 flex-1",
                          children: (0, n.jsx)(v.y, { onClick: _ }),
                        }),
                    ],
                  }),
              ],
            }),
          ],
        });
      }
      function A(e, t) {
        let a = e.decimals,
          n = (t, a) => Math.abs(t - a) / e.pip,
          r = n(e.entry, e.stopLoss),
          s = n(e.takeProfit1, e.entry),
          i = n(e.takeProfit2, e.entry),
          l = [
            {
              label: t("level.entry"),
              value: (0, u.$g)(e.entry, a),
              copy: e.entry.toFixed(a),
              Icon: L,
              iconTone: "gold",
            },
            null != e.previousStopLoss
              ? {
                  label: t("level.breakeven"),
                  labelColor: S,
                  value: (0, u.$g)(e.stopLoss, a),
                  valueColor: S,
                  copy: e.stopLoss.toFixed(a),
                  sub: (0, u.$g)(e.previousStopLoss, a),
                  subColor: S,
                  Icon: x.j6S,
                  iconTone: "gold",
                }
              : {
                  label: t("level.sl"),
                  labelColor: v.oH.red,
                  value: (0, u.$g)(e.stopLoss, a),
                  copy: e.stopLoss.toFixed(a),
                  sub: t("pips", { pips: "-".concat(r.toFixed(1)) }),
                  subColor: v.oH.red,
                  Icon: x.j6S,
                  iconTone: "error",
                },
            {
              label: t("level.tp1"),
              labelColor: v.oH.green,
              value: (0, u.$g)(e.takeProfit1, a),
              copy: e.takeProfit1.toFixed(a),
              sub: t("pips", { pips: "+".concat(s.toFixed(1)) }),
              subColor: v.oH.green,
              Icon: x.L$k,
              iconTone: "success",
            },
            ...((0, m.in)(e.takeProfit1, e.takeProfit2, a)
              ? []
              : [
                  {
                    label: t("level.tp2"),
                    labelColor: v.oH.green,
                    value: (0, u.$g)(e.takeProfit2, a),
                    copy: e.takeProfit2.toFixed(a),
                    sub: t("pips", { pips: "+".concat(i.toFixed(1)) }),
                    subColor: v.oH.green,
                    Icon: x.L$k,
                    iconTone: "success",
                  },
                ]),
          ];
        return ((l[0] = { ...l[0], sub: "\xa0" }), l);
      }
      function F(e) {
        var t;
        let { trade: a, livePrice: r, onRun: s, busy: l = !1 } = e,
          o = (0, j.kj)(k.Q),
          c = (0, j.kj)(N),
          p = (0, j.Ym)(),
          m = (0, d.xf)(a.pair),
          h = m.decimals,
          x = m.pip || 1e-4,
          f = "SELL" === a.direction,
          g = null != (t = a.takeProfit2) ? t : a.takeProfit1,
          b = A(
            {
              entry: a.entry,
              stopLoss: a.stopLoss,
              takeProfit1: a.takeProfit1,
              takeProfit2: g,
              decimals: h,
              pip: x,
              previousStopLoss: a.stopAtEntry ? a.previousStopLoss : null,
            },
            o,
          ),
          y = Math.abs(a.entry - a.stopLoss) / x,
          _ = Math.abs(g - a.entry) / x,
          R = i.useMemo(() => {
            let e = new Date(a.at),
              t = new Date().toDateString() === e.toDateString();
            return (0, w.i$)(
              p,
              t
                ? { hour: "2-digit", minute: "2-digit", hourCycle: "h23" }
                : {
                    weekday: "short",
                    hour: "2-digit",
                    minute: "2-digit",
                    hourCycle: "h23",
                  },
            ).format(e);
          }, [a.at, p]),
          C = null != r ? ((r - a.entry) / x) * (f ? -1 : 1) : null;
        return (0, n.jsxs)(v.ir, {
          sell: f,
          children: [
            (0, n.jsx)(v.P9, {
              pair: a.pair,
              sell: f,
              poi: null,
              tag: (0, n.jsx)("span", {
                "data-missed": !0,
                className:
                  "-my-1 ms-1 inline-flex h-5 items-center rounded-full px-2.5 text-[11.5px] font-[650] normal-case leading-none tracking-[-0.01em] text-[#14141a] rtl:tracking-normal",
                style: {
                  background:
                    "linear-gradient(90deg,#cfae55 0%,#e3c878 15%,#fff0c4 40%,#f6e0a0 60%,#dcbb63 85%,#c9a84f 100%)",
                },
                children: c("missed"),
              }),
            }),
            (0, n.jsxs)("div", {
              className: "relative mt-5 flex flex-col gap-2.5",
              children: [
                (0, n.jsx)(W, { levels: b, icons: !0, palette: B }),
                (0, n.jsx)(O, { riskPips: y, rr: a.riskReward, rewardPips: _ }),
                (0, n.jsxs)("div", {
                  className:
                    "rounded-[14px] border border-white/[0.15] px-4 py-3",
                  style: { background: E },
                  children: [
                    (0, n.jsxs)("div", {
                      className:
                        "flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1 text-[12px]",
                      children: [
                        (0, n.jsx)("span", {
                          className: "text-[#c9cacd]",
                          children: c("launchedAt", { time: R }),
                        }),
                        null != r &&
                          null != C &&
                          (0, n.jsxs)("span", {
                            className: "tabular-nums",
                            children: [
                              (0, n.jsx)("span", {
                                className: "text-[#c9cacd]",
                                children: c("now"),
                              }),
                              " ",
                              (0, n.jsx)("span", {
                                className: "font-semibold text-white",
                                children: (0, u.$g)(r, h),
                              }),
                              " ",
                              (0, n.jsx)("span", {
                                className: "font-semibold",
                                style: {
                                  color: C >= 0 ? v.oH.green : v.oH.red,
                                },
                                children: c("pips", {
                                  pips: ""
                                    .concat(C >= 0 ? "+" : "−")
                                    .concat(Math.abs(C).toFixed(1)),
                                }),
                              }),
                            ],
                          }),
                      ],
                    }),
                    (0, n.jsx)("p", {
                      className:
                        "mt-2 text-[12.5px] leading-[1.5] text-[#a9aab0]",
                      children: c("note"),
                    }),
                  ],
                }),
                (0, n.jsx)("div", {
                  className: "mt-1",
                  children: (0, n.jsxs)("button", {
                    type: "button",
                    onClick: s,
                    disabled: l,
                    className: M().btn,
                    children: [
                      (0, n.jsx)("span", {
                        "aria-hidden": !0,
                        className: "".concat(M().blob, " ").concat(M().violet),
                      }),
                      (0, n.jsx)("span", {
                        "aria-hidden": !0,
                        className: "".concat(M().blob, " ").concat(M().gold),
                      }),
                      (0, n.jsx)("span", {
                        "aria-hidden": !0,
                        className: "".concat(M().blob, " ").concat(M().cyan),
                      }),
                      (0, n.jsx)("span", {
                        "aria-hidden": !0,
                        className: M().glass,
                      }),
                      (0, n.jsx)("span", {
                        "aria-hidden": !0,
                        className: M().comet,
                      }),
                      (0, n.jsx)("span", {
                        className: M().label,
                        children: o("ready.start"),
                      }),
                    ],
                  }),
                }),
              ],
            }),
          ],
        });
      }
      let E = "var(--card-box, rgba(18,19,22,0.55))",
        T = (e, t) =>
          "color-mix(in srgb, "
            .concat(e, " ")
            .concat(Math.round(1e3 * t) / 10, "%, transparent)");
      function O(e) {
        let { riskPips: t, rr: a, rewardPips: r } = e,
          s = (0, j.kj)(k.Q),
          i =
            "text-[9.5px] font-semibold uppercase tracking-[0.14em] text-[#c9cacd] rtl:tracking-normal",
          l =
            "mt-1.5 whitespace-nowrap text-[length:clamp(15px,4.4vw,17px)] font-bold leading-none tabular-nums";
        return (0, n.jsxs)("div", {
          "data-signal-part": "band",
          className:
            "grid grid-cols-3 items-center rounded-[14px] border border-white/[0.15] px-4 py-3",
          style: { background: E },
          children: [
            (0, n.jsxs)("div", {
              children: [
                (0, n.jsx)("div", {
                  className: i,
                  children: s(t > 0 ? "band.risk" : "band.stop"),
                }),
                (0, n.jsx)("div", {
                  className: l,
                  style: { color: t > 0 ? v.oH.red : S },
                  children:
                    t > 0
                      ? (0, n.jsxs)(n.Fragment, {
                          children: [
                            t.toFixed(1),
                            (0, n.jsx)("span", {
                              className: "ms-1 text-[11px] font-bold",
                              children: s("pips.unit"),
                            }),
                          ],
                        })
                      : s("band.be"),
                }),
              ],
            }),
            (0, n.jsxs)("div", {
              className: "border-x border-white/[0.2] text-center",
              children: [
                (0, n.jsx)("div", { className: i, children: s("band.rr") }),
                (0, n.jsx)("div", {
                  className: (0, u.cn)(l, "text-white"),
                  children:
                    t > 0
                      ? (0, n.jsx)(b.T, {
                          children: "1 : ".concat(a.toFixed(1)),
                        })
                      : s("band.noRisk"),
                }),
              ],
            }),
            (0, n.jsxs)("div", {
              className: "text-end",
              children: [
                (0, n.jsx)("div", { className: i, children: s("band.reward") }),
                (0, n.jsxs)("div", {
                  className: l,
                  style: { color: v.oH.green },
                  children: [
                    r.toFixed(1),
                    (0, n.jsx)("span", {
                      className: "ms-1 text-[11px] font-bold",
                      children: s("pips.unit"),
                    }),
                  ],
                }),
              ],
            }),
          ],
        });
      }
      function I(e) {
        let { value: t, label: a, className: r } = e,
          [s, l] = i.useState(!1),
          o = (0, j.kj)(k.Q);
        return (0, n.jsx)("button", {
          type: "button",
          "aria-label": o("copy.label", { label: a }),
          title: o("copy.label", { label: a }),
          onClick: async (e) => {
            e.stopPropagation();
            try {
              (await navigator.clipboard.writeText(t),
                l(!0),
                window.setTimeout(() => l(!1), 1400));
            } catch (e) {
              c.toast.error(o("copy.failed"));
            }
          },
          className: (0, u.cn)(
            "grid h-6 w-6 shrink-0 place-items-center rounded-md text-muted-foreground transition-colors hover:bg-overlay/[0.07] hover:text-foreground",
            r,
          ),
          children: s
            ? (0, n.jsx)(x.Srz, {
                className: "h-[13px] w-[13px] text-bull",
                strokeWidth: 2.2,
              })
            : (0, n.jsx)(x.TdU, {
                className: "h-[13px] w-[13px]",
                strokeWidth: 1.9,
              }),
        });
      }
      let H = {
        gold: { hi: "rgba(255,204,0,0.42)", shine: "rgba(255,243,176,0.72)" },
        error: { hi: "rgba(239,68,68,0.42)", shine: "rgba(255,192,192,0.72)" },
        success: {
          hi: "rgba(34,197,94,0.42)",
          shine: "rgba(169,240,198,0.72)",
        },
      };
      function q(e) {
        let {
            tone: t = "gold",
            delay: a = 0,
            colors: r,
            className: s,
            children: i,
          } = e,
          l = null != r ? r : H[t];
        return (0, n.jsx)("div", {
          className: (0, u.cn)("lv", s),
          style: {
            "--lv-hi": l.hi,
            "--lv-shine": l.shine,
            animationDelay: "".concat(a, "s"),
          },
          children: i,
        });
      }
      function z() {
        return (0, n.jsx)(s(), {
          id: "3da2509f04b0681f",
          children:
            '@property --lv-angle{syntax:"<angle>";initial-value:0deg;inherits:false}.lv{--lv-bg:#0c0c0e;--lv-subtle:#1a1818;--lv-pct:20%;position:relative;display:flex;flex:1;border:1px solid transparent;border-radius:13px;color:inherit;background:linear-gradient(var(--lv-bg),var(--lv-bg))padding-box,conic-gradient(from var(--lv-angle),transparent,var(--lv-hi)var(--lv-pct),var(--lv-shine)calc(var(--lv-pct)*2),var(--lv-hi)calc(var(--lv-pct)*3),transparent calc(var(--lv-pct)*4))border-box;box-shadow:inset 0 0 0 1px var(--lv-subtle);animation:lv-angle 10s linear infinite}@keyframes lv-angle{to{--lv-angle:360deg}}@media(prefers-reduced-motion:reduce){.lv{animation:none}}html[data-theme="light"] .lv:not(.keep-dark *){--lv-bg:#f7f8fa;--lv-subtle:#e9ebef;--lv-shine:var(--lv-hi)!important}',
        });
      }
      let V = { gold: "#ffcc00", error: "#ef4444", success: "#22c55e" },
        B = {
          gold: { icon: V.gold, ...H.gold },
          error: {
            icon: v.oH.red,
            hi: T(v.oH.red, 0.42),
            shine: "rgba(255,196,200,0.72)",
          },
          success: {
            icon: v.oH.green,
            hi: T(v.oH.green, 0.42),
            shine: "rgba(178,255,226,0.72)",
          },
        };
      function W(e) {
        let { levels: t, icons: a = !1, palette: r } = e;
        return (0, n.jsxs)("div", {
          "data-signal-part": "levels",
          className: "grid flex-1 grid-cols-2 gap-2 xl:grid-cols-1",
          children: [
            (0, n.jsx)(z, {}),
            t.map((e, s) => {
              var i, l, o, c, d;
              let p = t.length % 2 == 1 && s === t.length - 1;
              return (0, n.jsx)(
                q,
                {
                  tone: null != (i = e.iconTone) ? i : "gold",
                  colors:
                    null == r
                      ? void 0
                      : r[null != (l = e.iconTone) ? l : "gold"],
                  delay: -2.5 * s,
                  className: (0, u.cn)(p && "col-span-2 xl:col-span-1"),
                  children: (0, n.jsxs)("div", {
                    className:
                      "relative flex w-full flex-col justify-between gap-1.5 px-2.5 py-2.5 sm:gap-2 sm:px-3 sm:py-3 xl:flex-row xl:items-center xl:px-4 xl:py-4",
                    children: [
                      (0, n.jsx)("span", {
                        className: (0, u.cn)(
                          "text-[9px] font-semibold uppercase tracking-[0.09em] sm:text-[9.5px] xl:text-[11px] rtl:tracking-normal",
                          !e.labelColor && "text-muted-foreground",
                        ),
                        style: e.labelColor ? { color: e.labelColor } : void 0,
                        children:
                          a && e.Icon
                            ? (0, n.jsxs)("span", {
                                className: "inline-flex items-center gap-1.5",
                                children: [
                                  (0, n.jsx)("span", {
                                    className: "shrink-0",
                                    style: {
                                      color:
                                        null !=
                                        (d =
                                          null == r
                                            ? void 0
                                            : r[
                                                null != (o = e.iconTone)
                                                  ? o
                                                  : "gold"
                                              ].icon)
                                          ? d
                                          : V[
                                              null != (c = e.iconTone)
                                                ? c
                                                : "gold"
                                            ],
                                    },
                                    children: (0, n.jsx)(e.Icon, {
                                      className: "h-3.5 w-3.5",
                                      strokeWidth: 2,
                                    }),
                                  }),
                                  e.label,
                                ],
                              })
                            : e.label,
                      }),
                      e.copy &&
                        (0, n.jsx)(I, {
                          value: e.copy,
                          label: e.label,
                          className: "absolute end-1.5 top-1.5 xl:hidden",
                        }),
                      (0, n.jsxs)("span", {
                        className:
                          "flex flex-col items-start gap-1 xl:flex-row xl:items-baseline xl:gap-2.5",
                        children: [
                          e.sub &&
                            (0, n.jsx)("span", {
                              className:
                                "order-2 text-[10px] font-semibold tabular-nums sm:text-[10.5px] xl:order-none",
                              style: { color: e.subColor },
                              children: e.sub,
                            }),
                          (0, n.jsx)("span", {
                            style: e.valueColor
                              ? { color: e.valueColor }
                              : void 0,
                            className:
                              "font-mono text-[17px] font-bold leading-none tracking-tight tabular-nums sm:text-[21px]",
                            children: e.value,
                          }),
                          e.copy &&
                            (0, n.jsx)(I, {
                              value: e.copy,
                              label: e.label,
                              className: "order-3 hidden self-center xl:grid",
                            }),
                        ],
                      }),
                    ],
                  }),
                },
                e.label,
              );
            }),
          ],
        });
      }
      function D(e) {
        let t =
            arguments.length > 1 && void 0 !== arguments[1]
              ? arguments[1]
              : 900,
          a =
            arguments.length > 2 && void 0 !== arguments[2] ? arguments[2] : 0,
          [n, r] = i.useState(a),
          s = i.useRef(a),
          l = i.useRef(0);
        return (
          i.useEffect(() => {
            var a, n, i;
            if (
              null !=
                (i =
                  null == (a = (n = window).matchMedia)
                    ? void 0
                    : a.call(n, "(prefers-reduced-motion: reduce)").matches) &&
              i
            )
              return void r(e);
            let o = performance.now(),
              c = s.current,
              d = (a) => {
                let n = Math.min(1, Math.max(0, (a - o) / t)),
                  i = c + (e - c) * (1 - Math.pow(1 - n, 3));
                ((s.current = i),
                  r(i),
                  n < 1 && (l.current = requestAnimationFrame(d)));
              };
            return (
              (l.current = requestAnimationFrame(d)),
              () => cancelAnimationFrame(l.current)
            );
          }, [e, t]),
          n
        );
      }
      let U = {
        running: { head: "stage.tracking" },
        tp1: {
          head: "stage.tracking",
          badge: "stage.tp1Reached",
          note: "stage.runningToTp2",
        },
        tp2: {
          head: "stage.targetComplete",
          badge: "stage.bothReached",
          note: "stage.tradeComplete",
        },
        stopped: {
          head: "stage.stoppedOut",
          badge: "stage.slHit",
          note: "stage.tradeClosed",
        },
      };
      function G(e) {
        let [t, a] = i.useState(() => Date.now());
        return (
          i.useEffect(() => {
            let t = window.setInterval(() => a(Date.now()), e);
            return () => window.clearInterval(t);
          }, [e]),
          t
        );
      }
      function Q(e, t) {
        if (!Number.isFinite(e) || e < 0) return null;
        let a = Math.floor(e / 6e4);
        if (a < 60) return t("elapsed.m", { m: a });
        let n = Math.floor(a / 60);
        return n < 24
          ? t("elapsed.hm", { h: n, m: String(a % 60).padStart(2, "0") })
          : t("elapsed.dh", { d: Math.floor(n / 24), h: n % 24 });
      }
      let Y = "#cfcfd2",
        Z = (e) =>
          Math.abs(e.stopLoss - e.entry) <=
          1e-9 * Math.max(1, Math.abs(e.entry));
      function X(e, t, a, n) {
        return [
          ...(a
            ? [
                {
                  key: "be",
                  name: n("track.breakeven"),
                  price: e.entry,
                  color: S,
                },
              ]
            : [
                {
                  key: "sl",
                  name: n("track.stop"),
                  price: e.stopLoss,
                  color: v.oH.red,
                },
                {
                  key: "entry",
                  name: n("track.entry"),
                  price: e.entry,
                  color: "#c2c2c6",
                },
              ]),
          {
            key: "tp1",
            name: t ? "TP" : "TP1",
            price: e.takeProfit1,
            color: v.oH.green,
          },
          ...(t
            ? []
            : [
                {
                  key: "tp2",
                  name: "TP2",
                  price: e.takeProfit2,
                  color: v.oH.green,
                },
              ]),
        ];
      }
      let $ = "linear-gradient(180deg, "
        .concat(E, " 0%, ")
        .concat(E, " 55%, var(--card-box-0, rgba(18,19,22,0)) 100%)");
      function K() {
        return (0, n.jsx)("span", {
          "aria-hidden": !0,
          className:
            "pointer-events-none absolute inset-0 rounded-t-[14px] p-px",
          style: {
            background:
              "linear-gradient(180deg, var(--card-edge, rgba(255,255,255,0.15)) 0%, var(--card-edge, rgba(255,255,255,0.15)) 50%, var(--card-edge-0, rgba(255,255,255,0)) 100%)",
            WebkitMask:
              "linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0)",
            WebkitMaskComposite: "xor",
            maskComposite: "exclude",
          },
        });
      }
      function J(e) {
        let { className: t, children: a } = e;
        return (0, n.jsx)("span", {
          className: (0, u.cn)(
            "select-none rounded-[4px] text-transparent animate-[shimmer_2s_linear_infinite] motion-reduce:animate-none",
            t,
          ),
          style: {
            backgroundImage:
              "linear-gradient(90deg, var(--bone-a, rgba(255,255,255,0.055)) 0%, var(--bone-b, rgba(255,255,255,0.13)) 50%, var(--bone-a, rgba(255,255,255,0.055)) 100%)",
            backgroundSize: "200% 100%",
          },
          children: a,
        });
      }
      function ee(e) {
        let { plan: t, decimals: a, saving: r, since: s, givenAt: i } = e,
          l = (0, j.kj)(k.Q),
          o = G(3e4),
          c = s ? Q(o - Date.parse(s), l) : null,
          d = (0, m.in)(t.takeProfit1, t.takeProfit2, a),
          p = X(t, d, Z(t), l),
          h = (e) => ((e + 0.5) / p.length) * 100;
        return (0, n.jsxs)("div", {
          role: "status",
          "aria-busy": "true",
          "aria-label": l(r ? "track.starting" : "track.firstPrice"),
          className: "relative rounded-t-[14px] px-3 pb-6 pt-3.5 sm:px-4",
          style: { background: $ },
          children: [
            (0, n.jsx)(K, {}),
            (0, n.jsxs)("div", {
              "aria-hidden": !0,
              className: "flex items-center justify-between gap-2",
              children: [
                (0, n.jsxs)("div", {
                  className:
                    "flex min-w-0 items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.16em] rtl:tracking-normal",
                  children: [
                    (0, n.jsx)(J, {
                      className: "h-1.5 w-1.5 shrink-0 rounded-full",
                    }),
                    (0, n.jsx)(J, {
                      className: "shrink-0",
                      children: l("stage.tracking"),
                    }),
                    i
                      ? (0, n.jsxs)(J, {
                          className: "truncate",
                          children: ["\xb7 ", l("signal.givenAt", { time: i })],
                        })
                      : c &&
                        (0, n.jsx)(J, {
                          className: "truncate",
                          children: l("track.open", { time: c }),
                        }),
                  ],
                }),
                (0, n.jsxs)(J, {
                  className:
                    "shrink-0 whitespace-nowrap rounded-md px-2 py-1 font-mono text-[13px] font-bold leading-none tabular-nums",
                  children: [
                    (0, n.jsx)(b.T, { children: "+00.0" }),
                    (0, n.jsx)("span", {
                      className: "ms-1 text-[9.5px]",
                      children: l("pips.unit"),
                    }),
                  ],
                }),
              ],
            }),
            (0, n.jsxs)("div", {
              "aria-hidden": !0,
              className: "relative -mx-1 mt-5 h-4 rtl:-scale-x-100",
              children: [
                (0, n.jsx)("span", {
                  className:
                    "absolute top-1/2 h-[2px] -translate-y-1/2 rounded-full bg-white/[0.07]",
                  style: {
                    left: "".concat(h(0), "%"),
                    right: "".concat(100 - h(p.length - 1), "%"),
                  },
                }),
                p.map((e, t) =>
                  (0, n.jsx)(
                    "span",
                    {
                      className:
                        "absolute top-1/2 h-[14px] w-[14px] -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white/[0.1] bg-[#0c0d0f]",
                      style: { left: "".concat(h(t), "%") },
                    },
                    e.key,
                  ),
                ),
              ],
            }),
            (0, n.jsx)("div", {
              "aria-hidden": !0,
              className: "-mx-1 mt-2 grid",
              style: {
                gridTemplateColumns: "repeat(".concat(
                  p.length,
                  ", minmax(0, 1fr))",
                ),
              },
              children: p.map((e) =>
                (0, n.jsxs)(
                  "div",
                  {
                    className: "text-center",
                    children: [
                      (0, n.jsx)("div", {
                        className:
                          "text-[9.5px] font-semibold uppercase tracking-[0.12em] rtl:tracking-normal",
                        children: (0, n.jsx)(J, { children: e.name }),
                      }),
                      (0, n.jsx)("div", {
                        className:
                          "mt-1 whitespace-nowrap font-mono text-[11.5px] font-semibold tabular-nums",
                        children: (0, n.jsx)(J, {
                          children: (0, u.$g)(e.price, a),
                        }),
                      }),
                    ],
                  },
                  e.key,
                ),
              ),
            }),
            (0, n.jsx)("div", {
              "aria-hidden": !0,
              className:
                "mt-3.5 text-center text-[11px] uppercase tracking-[0.12em] rtl:tracking-normal",
              children: (0, n.jsxs)(J, {
                className: "font-bold",
                children: [
                  l("pips", { pips: "00.0" }),
                  " ",
                  l("track.to", { name: d ? "TP" : "TP1" }),
                ],
              }),
            }),
          ],
        });
      }
      function et(e) {
        var t, a, r;
        let {
            plan: s,
            price: l,
            pips: o,
            decimals: c,
            pip: d = 0,
            since: p,
            givenAt: h,
          } = e,
          x = (0, j.kj)(k.Q),
          f = G(3e4),
          g = p ? Q(f - Date.parse(p), x) : null,
          y = D(o),
          w = C[y > m.T7 ? "up" : y < -m.T7 ? "down" : "flat"],
          [N, _] = i.useState(l);
        i.useEffect(() => {
          _((e) => (0, m.qe)(s.direction, e, l));
        }, [l, s.direction]);
        let M = null != (t = (0, m.P3)(s, N)) ? t : "running",
          R =
            "stopped" === (null != (a = (0, m.P3)(s, l)) ? a : "running")
              ? "stopped"
              : M,
          L = (0, m.in)(s.takeProfit1, s.takeProfit2, c),
          P = Z(s),
          A =
            "stopped" === R && P
              ? {
                  head: "stage.breakeven",
                  badge: "stage.stoppedAtEntry",
                  note: "stage.tradeClosed",
                }
              : (function (e, t) {
                  let a = U[e];
                  return t && ("tp1" === e || "tp2" === e)
                    ? {
                        head: "stage.targetComplete",
                        badge: "stage.targetReached",
                        note: "stage.tradeComplete",
                      }
                    : a;
                })(R, L),
          F = "tp1" === R || "tp2" === R,
          E =
            "running" === R
              ? s.takeProfit1
              : "tp1" !== R || L
                ? null
                : s.takeProfit2,
          O =
            null != E && d > 0
              ? {
                  pips: Math.max(
                    0,
                    ((E - l) * ("SELL" === s.direction ? -1 : 1)) / d,
                  ),
                  name: "running" === R ? (L ? "TP" : "TP1") : "TP2",
                }
              : null,
          I = "stopped" === R && P,
          H = I ? S : "stopped" === R ? v.oH.red : F ? v.oH.green : w,
          q = X(s, L, P, x),
          z = q.length - 1,
          V = 0;
        for (let e = 0; e < z; e++) {
          let t =
            null != (r = (0, m.i6)(q[e].price, q[e + 1].price, l)) ? r : 1;
          if (t <= 0 || ((V = e + t), t < 1)) break;
        }
        let B = +!P,
          W = D(V, 900, B),
          J = (e) => ((e + 0.5) / q.length) * 100,
          ee = "running" === R ? B + 1 : "tp1" !== R || L ? null : B + 2;
        return (0, n.jsxs)("div", {
          "data-signal-part": "tracking",
          className: "relative rounded-t-[14px] px-3 pb-6 pt-3.5 sm:px-4",
          style: { background: $ },
          children: [
            (0, n.jsx)(K, {}),
            (0, n.jsxs)("div", {
              className: "flex items-center justify-between gap-2",
              children: [
                (0, n.jsxs)("div", {
                  className:
                    "flex min-w-0 items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.16em] rtl:tracking-normal",
                  children: [
                    (0, n.jsxs)("span", {
                      className:
                        "relative grid h-1.5 w-1.5 shrink-0 place-items-center",
                      children: [
                        "running" === R &&
                          (0, n.jsx)("span", {
                            className:
                              "absolute inset-0 animate-ping rounded-full motion-reduce:animate-none",
                            style: { backgroundColor: H, opacity: 0.45 },
                          }),
                        (0, n.jsx)("span", {
                          className: "h-1.5 w-1.5 rounded-full",
                          style: { backgroundColor: H },
                        }),
                      ],
                    }),
                    (0, n.jsx)("span", {
                      className: "shrink-0",
                      style: {
                        color:
                          "tp2" === R || "stopped" === R
                            ? H
                            : "var(--plate-text, #f4f4f5)",
                      },
                      children: x(A.head),
                    }),
                    h
                      ? (0, n.jsxs)("span", {
                          "data-track-open": !0,
                          className: "truncate text-[#9d9ea2]",
                          children: ["\xb7 ", x("signal.givenAt", { time: h })],
                        })
                      : g &&
                        (0, n.jsx)("span", {
                          "data-track-open": !0,
                          className: "truncate text-[#9d9ea2]",
                          children: x("track.open", { time: g }),
                        }),
                  ],
                }),
                (0, n.jsxs)("span", {
                  "aria-label": x("track.openResult", {
                    pips: ""
                      .concat(0.05 > Math.abs(o) ? "" : o > 0 ? "+" : "−")
                      .concat(Math.abs(o).toFixed(1)),
                  }),
                  className:
                    "shrink-0 whitespace-nowrap rounded-md px-2 py-1 font-mono text-[13px] font-bold leading-none tabular-nums",
                  style: { color: w, background: T(w, 0.12) },
                  children: [
                    (0, n.jsxs)(b.T, {
                      children: [
                        0.05 > Math.abs(y) ? "" : y > 0 ? "+" : "−",
                        Math.abs(y).toFixed(1),
                      ],
                    }),
                    (0, n.jsx)("span", {
                      className: "ms-1 text-[9.5px]",
                      children: x("pips.unit"),
                    }),
                  ],
                }),
              ],
            }),
            A.badge &&
              (0, n.jsxs)("div", {
                className:
                  "mt-3 flex items-center gap-2 rounded-[8px] px-2.5 py-2",
                style: {
                  backgroundColor: I
                    ? "rgba(245,158,11,0.10)"
                    : "stopped" === R
                      ? T(v.oH.red, 0.1)
                      : T(v.oH.green, 0.08),
                },
                children: [
                  (0, n.jsx)(ea, { tone: H, hit: "stopped" !== R || I }),
                  (0, n.jsx)("span", {
                    className:
                      "text-[10px] font-bold uppercase tracking-[0.08em] sm:text-[10.5px] rtl:tracking-normal",
                    style: { color: H },
                    children: x(A.badge),
                  }),
                  A.note &&
                    (0, n.jsx)("span", {
                      className:
                        "ms-auto text-[9.5px] font-semibold uppercase tracking-[0.08em] text-muted-foreground sm:text-[10px] rtl:tracking-normal",
                      children: x(A.note),
                    }),
                ],
              }),
            (0, n.jsxs)("div", {
              className: "relative -mx-1 mt-5 h-4 rtl:-scale-x-100",
              children: [
                (0, n.jsx)("span", {
                  className:
                    "absolute top-1/2 h-[2px] -translate-y-1/2 rounded-full bg-white/[0.1]",
                  style: {
                    left: "".concat(J(0), "%"),
                    right: "".concat(100 - J(z), "%"),
                  },
                }),
                null != ee &&
                  W >= B &&
                  (0, n.jsx)("span", {
                    className: "absolute top-1/2 h-[2px] -translate-y-1/2",
                    style: {
                      left: "".concat(J(W), "%"),
                      width: "".concat(Math.max(0, J(ee) - J(W)), "%"),
                      backgroundImage: "linear-gradient(90deg, "
                        .concat(T(v.oH.green, 0.42), ", ")
                        .concat(T(v.oH.green, 0.06), ")"),
                    },
                  }),
                (0, n.jsx)("span", {
                  className:
                    "absolute top-1/2 h-[3px] -translate-y-1/2 rounded-full",
                  style: {
                    left: "".concat(J(Math.min(B, W)), "%"),
                    width: "".concat(Math.abs(J(W) - J(B)), "%"),
                    backgroundImage: "linear-gradient("
                      .concat(W >= B ? 90 : 270, "deg, ")
                      .concat(T(H, 0.55), ", ")
                      .concat(H, ")"),
                  },
                }),
                q.map((e, t) => {
                  let a;
                  return (0, n.jsx)(
                    "span",
                    {
                      className:
                        "absolute top-1/2 h-[14px] w-[14px] -translate-x-1/2 -translate-y-1/2 rounded-full border-2",
                      style: {
                        left: "".concat(J(t), "%"),
                        borderColor: "entry" === e.key ? Y : e.color,
                        backgroundColor:
                          "entry" === e.key
                            ? Y
                            : "be" === (a = e.key) ||
                                ("tp1" === a && "running" !== M) ||
                                ("tp2" === a && "tp2" === M) ||
                                ("sl" === a && "stopped" === R)
                              ? e.color
                              : "var(--card-disc, #0b0d0c)",
                      },
                    },
                    e.key,
                  );
                }),
                (0, n.jsxs)("span", {
                  className:
                    "absolute top-1/2 h-[11px] w-[11px] -translate-x-1/2 -translate-y-1/2",
                  style: { left: "".concat(J(W), "%") },
                  children: [
                    "running" === R &&
                      (0, n.jsx)("span", {
                        className:
                          "absolute inset-0 animate-ping rounded-full bg-white/50 motion-reduce:animate-none",
                      }),
                    (0, n.jsx)("span", {
                      className: "absolute inset-0 rounded-full",
                      style: {
                        background: "var(--now-dot, #ffffff)",
                        boxShadow:
                          "var(--now-dot-glow, 0 0 0 2px rgba(255,255,255,0.14), 0 0 10px rgba(255,255,255,0.45))",
                      },
                    }),
                  ],
                }),
              ],
            }),
            (0, n.jsx)("div", {
              className: "-mx-1 mt-2 grid",
              style: {
                gridTemplateColumns: "repeat(".concat(
                  q.length,
                  ", minmax(0, 1fr))",
                ),
              },
              children: q.map((e) =>
                (0, n.jsxs)(
                  "div",
                  {
                    className: "text-center",
                    children: [
                      (0, n.jsx)("div", {
                        className:
                          "text-[9.5px] font-semibold uppercase tracking-[0.12em] rtl:tracking-normal",
                        style: { color: e.color },
                        children: e.name,
                      }),
                      (0, n.jsx)("div", {
                        className:
                          "mt-1 whitespace-nowrap font-mono text-[11.5px] font-semibold tabular-nums text-[#f4f4f5]",
                        children: (0, u.$g)(e.price, c),
                      }),
                    ],
                  },
                  e.key,
                ),
              ),
            }),
            O &&
              (0, n.jsxs)("div", {
                "data-track-left": !0,
                className:
                  "mt-3.5 text-center text-[11px] uppercase tracking-[0.12em] rtl:tracking-normal",
                children: [
                  (0, n.jsx)("span", {
                    className: "font-bold text-white",
                    children: x("pips", { pips: O.pips.toFixed(1) }),
                  }),
                  (0, n.jsxs)("span", {
                    className: "font-medium text-[#d0d1d3]",
                    children: [" ", x("track.to", { name: O.name })],
                  }),
                ],
              }),
          ],
        });
      }
      function ea(e) {
        let { tone: t, hit: a } = e;
        return (0, n.jsxs)("svg", {
          viewBox: "0 0 24 24",
          className: "h-[15px] w-[15px] shrink-0",
          "aria-hidden": !0,
          children: [
            (0, n.jsx)("circle", { cx: "12", cy: "12", r: "9", fill: t }),
            (0, n.jsx)("path", {
              d: a ? "M8.2 12.2l2.6 2.6 5-5.4" : "M9 9l6 6M15 9l-6 6",
              fill: "none",
              stroke: "#0b0b0c",
              strokeWidth: "2.1",
              strokeLinecap: "round",
              strokeLinejoin: "round",
            }),
          ],
        });
      }
    },
    41220: (e, t, a) => {
      "use strict";
      a.d(t, { f: () => s });
      var n = a(95155),
        r = a(12115);
      function s(e) {
        let { className: t, style: a } = e,
          s = r.useId().replace(/[^a-zA-Z0-9]/g, ""),
          i = "goldGradient-".concat(s),
          l = "goldGlow-".concat(s),
          o = "url(#".concat(i, ")"),
          c = {
            fill: "none",
            stroke: "url(#".concat(i, ")"),
            strokeWidth: 14,
            strokeLinecap: "round",
            strokeLinejoin: "round",
            filter: "url(#".concat(l, ")"),
          };
        return (0, n.jsxs)("svg", {
          viewBox: "0 0 1254 1254",
          className: t,
          style: a,
          xmlns: "http://www.w3.org/2000/svg",
          children: [
            (0, n.jsxs)("defs", {
              children: [
                (0, n.jsxs)("linearGradient", {
                  id: i,
                  x1: "320",
                  y1: "180",
                  x2: "930",
                  y2: "1010",
                  gradientUnits: "userSpaceOnUse",
                  children: [
                    (0, n.jsx)("stop", { offset: "0%", stopColor: "#FFE45A" }),
                    (0, n.jsx)("stop", { offset: "38%", stopColor: "#FFCC00" }),
                    (0, n.jsx)("stop", { offset: "70%", stopColor: "#FFC400" }),
                    (0, n.jsx)("stop", {
                      offset: "100%",
                      stopColor: "#F6B900",
                    }),
                  ],
                }),
                (0, n.jsxs)("filter", {
                  id: l,
                  x: "-40%",
                  y: "-40%",
                  width: "180%",
                  height: "180%",
                  children: [
                    (0, n.jsx)("feGaussianBlur", {
                      in: "SourceAlpha",
                      stdDeviation: "5",
                      result: "blur",
                    }),
                    (0, n.jsx)("feColorMatrix", {
                      in: "blur",
                      type: "matrix",
                      values:
                        "1 0 0 0 1  0 0.78 0 0 0.72  0 0 0.02 0 0  0 0 0 0.55 0",
                      result: "cglow",
                    }),
                    (0, n.jsxs)("feMerge", {
                      children: [
                        (0, n.jsx)("feMergeNode", { in: "cglow" }),
                        (0, n.jsx)("feMergeNode", { in: "SourceGraphic" }),
                      ],
                    }),
                  ],
                }),
              ],
            }),
            (0, n.jsx)("g", {
              children: [
                "M633 365 V238",
                "M532 360 V264",
                "M698 363 V256 Q698 252 704 252 H806",
                "M398 322 H486 Q493 322 493 329 V372",
                "M760 353 H803 V402",
                "M228 488 V554 Q228 560 235 560 H326",
                "M196 622 H298",
                "M312 681 H215 Q208 681 208 688 V762",
                "M383 760 H350 Q344 760 344 767 V849",
                "M1000 484 V558 H917",
                "M1050 607 H946",
                "M940 676 H1054 V722",
                "M892 740 H970 V810",
                "M563 900 V969 H471",
                "M624 898 V1003",
                "M704 898 V990",
                "M745 898 V943 Q745 949 752 949 H811",
              ].map((e) => (0, n.jsx)("path", { d: e, ...c }, e)),
            }),
            (0, n.jsx)("g", {
              children: [
                [633, 213, 26],
                [532, 240, 26],
                [827, 246, 27],
                [375, 320, 27],
                [228, 462, 27],
                [171, 622, 27],
                [208, 787, 27],
                [344, 876, 26],
                [1e3, 458, 27],
                [1074, 606, 27],
                [1054, 748, 27],
                [974, 835, 27],
                [447, 974, 27],
                [625, 1030, 27],
                [704, 1014, 27],
                [836, 946, 27],
              ].map((e, t) => {
                let [a, r, s] = e;
                return (0, n.jsx)(
                  "circle",
                  {
                    cx: a,
                    cy: r,
                    r: s,
                    fill: o,
                    filter: "url(#".concat(l, ")"),
                  },
                  t,
                );
              }),
            }),
            (0, n.jsxs)("g", {
              filter: "url(#".concat(l, ")"),
              children: [
                (0, n.jsx)("path", {
                  fill: o,
                  d: "M510 393 L463 465 L716 465 L826 633 L715 791 L462 792 L511 862 L762 862 L917 627 L760 393 Z",
                }),
                (0, n.jsx)("path", {
                  fill: o,
                  d: "M400 528 H625 L572 588 H354 Z",
                }),
                (0, n.jsx)("path", {
                  fill: o,
                  d: "M349 658 H568 L619 721 H394 Z",
                }),
                (0, n.jsx)("circle", {
                  fill: o,
                  cx: "687",
                  cy: "629",
                  r: "41",
                }),
              ],
            }),
          ],
        });
      }
    },
    46655: (e, t, a) => {
      "use strict";
      a.d(t, { C: () => v, X: () => _ });
      var n = a(95155),
        r = a(12115),
        s = a(34486),
        i = a(71408),
        l = a(20820),
        o = a(87965),
        c = a(86659);
      let d = Math.sqrt(3),
        u = {
          orb: 190,
          seated: 140,
          corner: 26,
          crest: 87.3,
          crestRound: 9,
          centre: 10,
          foot: 70.6,
        },
        p = (d / 2) * u.crest - u.centre,
        m = { analyzing: u.foot + 14, trade: u.foot + 20, wait: u.foot + 6 },
        h = (e) => Math.round(100 * e) / 100,
        x = [
          [
            [176, 0],
            [418, 0],
            [598, 257],
            [418, 515],
            [176, 515],
            [115, 432],
            [374, 432],
            [500, 257],
            [374, 81],
            [115, 81],
          ],
          [
            [52, 160],
            [295, 160],
            [234, 229],
            [0, 229],
          ],
          [
            [0, 285],
            [234, 285],
            [295, 354],
            [51, 354],
          ],
        ],
        f = { x: 360.5, y: 256, r: 42 };
      function g(e, t, a) {
        let n = document.createElement("canvas");
        n.width = n.height = e;
        let r = n.getContext("2d"),
          s = e / 2,
          i = r.createRadialGradient(s, s, 0, s, s, s);
        return (
          i.addColorStop(0, t),
          i.addColorStop(0.28, a),
          i.addColorStop(1, "rgba(255,170,0,0)"),
          (r.fillStyle = i),
          r.fillRect(0, 0, e, e),
          n
        );
      }
      function b(e) {
        let {
            state: t,
            level: a,
            size: s = 260,
            points: i = 4200,
            halo: l = 1,
            className: o,
            style: c,
          } = e,
          d = r.useRef(null),
          u = r.useRef(t);
        u.current = t;
        let p = r.useRef(a);
        p.current = a;
        let m = r.useRef(l);
        return (
          (m.current = l),
          r.useEffect(() => {
            let e = d.current,
              t = null == e ? void 0 : e.getContext("2d");
            if (!e || !t) return;
            let a = Math.min(2, window.devicePixelRatio || 1);
            ((e.width = Math.round(s * a)), (e.height = Math.round(s * a)));
            let n = (function (e, t) {
                let a =
                  arguments.length > 2 && void 0 !== arguments[2]
                    ? arguments[2]
                    : 7;
                if ("undefined" == typeof document) return [];
                let n = new Path2D(
                    "M176 0H418L598 257L418 515H176L115 432H374L500 257L374 81H115ZM52 160H295L234 229H0ZM0 285H234L295 354H51ZM318.5 256a42 42 0 1 0 84 0a42 42 0 1 0 -84 0Z",
                  ),
                  r = document.createElement("canvas").getContext("2d");
                if (!r) return [];
                let s = a,
                  i = () => ((s = (16807 * s) % 0x7fffffff) - 1) / 0x7ffffffe,
                  l = Math.hypot(299.5, 257.5),
                  o = [],
                  c = (e, t, a, n) =>
                    o.push({
                      x: e - 299.5,
                      y: t - 257.5,
                      z: a,
                      ph: i() * Math.PI * 2,
                      r: n ? 0.55 + 0.35 * i() : 0.6 + 0.6 * i(),
                      b: n ? 0.8 + 0.2 * i() : 0.3 + 0.3 * i(),
                      d: Math.hypot(e - 299.5, t - 257.5) / l,
                      edge: n,
                    });
                for (let e of [-t, t]) {
                  for (let t of x)
                    for (let a = 0; a < t.length; a++) {
                      let [n, r] = t[a],
                        [s, l] = t[(a + 1) % t.length],
                        o = Math.max(
                          1,
                          Math.round(Math.hypot(s - n, l - r) / 3.6),
                        );
                      for (let t = 0; t < o; t++) {
                        let a = (t + 0.3 * i()) / o;
                        c(
                          n + (s - n) * a,
                          r + (l - r) * a,
                          e + (i() - 0.5) * 3,
                          !0,
                        );
                      }
                    }
                  let t = Math.round((2 * Math.PI * f.r) / 3.6);
                  for (let a = 0; a < t; a++) {
                    let n = ((a + 0.3 * i()) / t) * Math.PI * 2;
                    c(
                      f.x + Math.cos(n) * f.r,
                      f.y + Math.sin(n) * f.r,
                      e + (i() - 0.5) * 3,
                      !0,
                    );
                  }
                }
                let d = Math.sqrt(
                  144987.94999999998 / Math.max(1, Math.max(0, e - o.length)),
                );
                for (let e = d / 2; e < 515; e += d)
                  for (let a = d / 2; a < 599; a += d) {
                    let s = a + (i() - 0.5) * d * 0.8,
                      l = e + (i() - 0.5) * d * 0.8;
                    r.isPointInPath(n, s, l) && c(s, l, (2 * i() - 1) * t, !1);
                  }
                return o;
              })(i, 30),
              r = g(48, "rgba(255,246,214,1)", "rgba(255,204,0,0.85)"),
              l = g(48, "rgba(255,226,140,0.9)", "rgba(214,150,0,0.6)"),
              o = (s * a * 0.76) / 599,
              c = 0.75 * a,
              h = (s * a) / 2,
              b = (s * a) / 2,
              v = 0,
              y = 0,
              w = 0,
              j = 0,
              k = 0,
              N = 0,
              _ = performance.now(),
              M = (a) => {
                let s = Math.min(0.05, (a - _) / 1e3);
                _ = a;
                let i = a / 1e3,
                  d = u.current,
                  x =
                    "speaking" === d || "listening" === d
                      ? Math.max(0, Math.min(1, p.current()))
                      : 0;
                ((y += (x - y) * (x > y ? 0.45 : 0.16)),
                  (w += (y - w) * 0.06),
                  (j += (("listening" === d) - j) * 0.08),
                  (k += (("thinking" === d) - k) * 0.06));
                let f = 0.42 * Math.sin((N += s * (0.34 - 0.12 * w))),
                  g = 0.1 * Math.sin(0.71 * N + 1.3),
                  R = Math.cos(f),
                  C = Math.sin(f),
                  S = Math.cos(g),
                  L = Math.sin(g),
                  P = 1 + 0.07 * w + 0.008 * Math.sin(1.4 * i),
                  A = k > 0.01 ? ((0.55 * i) % 1.6) - 0.3 : -9;
                t.clearRect(0, 0, e.width, e.height);
                let F = (0.11 + 0.12 * w + 0.05 * j) * m.current,
                  E = t.createRadialGradient(h, b, 0, h, b, 0.5 * e.width);
                for (let a of (E.addColorStop(
                  0,
                  "rgba(255,190,0,".concat(F, ")"),
                ),
                E.addColorStop(0.55, "rgba(255,170,0,".concat(0.25 * F, ")")),
                E.addColorStop(1, "rgba(255,170,0,0)"),
                (t.fillStyle = E),
                t.fillRect(0, 0, e.width, e.height),
                (t.globalCompositeOperation = "lighter"),
                n)) {
                  let e =
                      0.5 * Math.sin(7.3 * i + 5 * a.ph) +
                      0.5 * Math.sin(11.1 * i + 3 * a.ph),
                    n = a.edge ? 0.35 : 1,
                    s =
                      1 +
                      y * n * (0.05 + 0.14 * a.d) * (0.6 + 0.4 * e) +
                      0.012 * j * Math.sin(5 * i + a.ph),
                    d = a.x * s * P,
                    u = a.y * s * P,
                    p =
                      a.z * (1 + 0.5 * y * n * e) +
                      y * n * 30 * Math.sin(9 * i + 7 * a.ph),
                    m = d * R + p * C,
                    x = -d * C + p * R,
                    f = u * S - x * L,
                    g = u * L + x * S,
                    v = 900 / (900 - g);
                  ((d = h + m * v * o), (u = b + f * v * o));
                  let w = Math.max(0, Math.min(1, 0.5 + (p = g) / 120)),
                    N = a.edge
                      ? 0.9 + 0.1 * Math.sin(2.3 * i + 9 * a.ph)
                      : 0.7 + 0.3 * Math.sin(2.3 * i + 9 * a.ph),
                    _ = a.b * (0.62 + 0.38 * w) * N * (1.15 + 0.25 * y);
                  if (A > -9) {
                    let e = (a.x + 299.5) / 599;
                    _ += 0.9 * k * Math.exp(-((e - A) ** 2) / 0.006);
                  }
                  if (_ <= 0.02) continue;
                  let M =
                      a.r *
                      v *
                      o *
                      (a.edge ? 2.6 : 2.4) *
                      (1 + (a.edge ? 0.35 : 0.8) * y) *
                      (0.9 + 0.2 * w),
                    F = Math.max(c, M);
                  ((t.globalAlpha = Math.min(
                    1,
                    _ * (M < c ? 0.75 + (M / c) * 0.25 : 1),
                  )),
                    t.drawImage(w > 0.45 ? r : l, d - F, u - F, 2 * F, 2 * F));
                }
                ((t.globalAlpha = 1),
                  (t.globalCompositeOperation = "source-over"),
                  (v = requestAnimationFrame(M)));
              };
            return (
              (v = requestAnimationFrame(M)),
              () => cancelAnimationFrame(v)
            );
          }, [s, i]),
          (0, n.jsx)("canvas", {
            ref: d,
            "aria-hidden": !0,
            className: o,
            style: { width: s, height: s, display: "block", ...c },
          })
        );
      }
      function v(e) {
        let { onClick: t, label: a } = e;
        return (0, n.jsx)("button", {
          type: "button",
          onClick: t,
          "aria-label": a,
          title: a,
          className:
            "grid h-[58px] w-[58px] shrink-0 place-items-center rounded-[16px] text-[#141000] outline-none transition-transform active:scale-95 focus-visible:ring-2 focus-visible:ring-[#FFCC00]/60",
          style: {
            background:
              "radial-gradient(120% 120% at 30% 22%, #fff3b8 0%, #ffd84d 26%, #ffcc00 52%, #c99700 100%)",
            boxShadow:
              "inset 0 0 0 1px rgba(255,255,255,0.35), inset 0 -6px 12px rgba(120,80,0,0.35), 0 10px 24px -10px rgba(255,204,0,0.55)",
          },
          children: (0, n.jsx)(l.GO, {
            className: "h-[22px] w-[22px]",
            strokeWidth: 2.2,
          }),
        });
      }
      let y = [0.22, 1, 0.36, 1],
        w = (e) => 1 - Math.pow(1 - Math.min(1, Math.max(0, e)), 3.2),
        j = "opacity 0.45s ease 0.22s",
        k = "opacity 0.2s ease",
        N =
          "\n[data-voice-stage] .card-surface{background:none!important;box-shadow:none!important;border-color:transparent!important}\n[data-voice-stage] .card-surface.signal-card::before{display:none!important}\n[data-voice-stage] [data-side]{border-radius:0!important;box-shadow:none!important}\n[data-voice-stage] [data-side]::before{display:none!important}\n[data-voice-stage] [data-side]>[data-card-rim]{display:none!important}\n[data-voice-stage] [data-side] [data-card-hero]{padding-top:".concat(
            Math.round(m.trade),
            "px!important}\n",
          );
      function _(e) {
        let {
            orb: t,
            level: a,
            step: x,
            centered: f = !1,
            side: g = null,
            fill: v = !1,
            children: _,
            onClose: M,
            closeLabel: R,
            onListen: C,
            listenLabel: S,
          } = e,
          L = "vs".concat(r.useId().replace(/[^a-zA-Z0-9_-]/g, "")),
          P = r.useRef(null),
          A = r.useRef(null),
          F = r.useRef(null),
          E = r.useRef(null),
          T = r.useRef(null),
          O = r.useRef(null),
          I = r.useRef(null),
          H = r.useRef(null),
          q = r.useRef(null),
          z = r.useRef(null),
          V = r.useRef(null),
          B = r.useRef(null),
          W = r.useRef(null),
          D = r.useRef(null);
        r.useLayoutEffect(() => {
          var e, t;
          let a =
            null !=
            (t = null == (e = P.current) ? void 0 : e.closest(".card-hold"))
              ? t
              : null;
          return (
            (A.current = a),
            null == a || a.setAttribute("data-bare", ""),
            () => {
              (null == a || a.removeAttribute("data-bare"), (A.current = null));
            }
          );
        }, []);
        let [U, G] = r.useState(null);
        r.useLayoutEffect(() => {
          let e = P.current;
          if (!e) return;
          let t = () => {
              let t = e.clientWidth,
                a = v ? e.clientHeight : 0;
              G((e) => (e && e.w === t && e.h === a ? e : { w: t, h: a }));
            },
            a = new ResizeObserver(t);
          return (a.observe(e), t(), () => a.disconnect());
        }, [v]);
        let Q = Math.max(u.orb + 120, U ? (v ? U.h : U.w) : 0),
          Y = r.useRef(Q);
        Y.current = Q;
        let Z = +!f,
          X = r.useRef({ from: Z, to: Z, t0: 0 });
        r.useEffect(() => {
          let e = X.current;
          if (e.to === Z) return;
          let t = performance.now();
          ((e.from = e.t0
            ? e.from + (e.to - e.from) * w((t - e.t0) / 900)
            : e.to),
            (e.to = Z),
            (e.t0 = t));
        }, [Z]);
        let $ = r.useRef(""),
          K = r.useCallback((e) => {
            var t, a, n, r, s, i, l;
            let o = P.current;
            if (!o) return;
            let c = o.offsetWidth,
              m = (null != (l = A.current) ? l : o).offsetHeight;
            if (!c || !m) return;
            let x = X.current,
              f = (function (e, t) {
                let a = Math.min(1, Math.max(0, e));
                return {
                  shoulder: p * a,
                  markY: t / 2 + (p + u.centre - t / 2) * a,
                  scale: 1 + (u.seated / u.orb - 1) * a,
                };
              })(
                x.t0 ? x.from + (x.to - x.from) * w((e - x.t0) / 900) : x.to,
                Y.current,
              ),
              g = (function (e, t, a, n) {
                let r = Math.max(0, Math.min(u.corner, e / 2, (t - a) / 2)),
                  s = Math.max(t, a + 2 * r),
                  i =
                    "L "
                      .concat(h(e - r), " ")
                      .concat(h(a), " A ")
                      .concat(h(r), " ")
                      .concat(h(r), " 0 0 1 ")
                      .concat(h(e), " ")
                      .concat(h(a + r), " L ")
                      .concat(h(e), " ")
                      .concat(h(s - r), " A ")
                      .concat(h(r), " ")
                      .concat(h(r), " 0 0 1 ")
                      .concat(h(e - r), " ")
                      .concat(h(s), " ") +
                    "L "
                      .concat(h(r), " ")
                      .concat(h(s), " A ")
                      .concat(h(r), " ")
                      .concat(h(r), " 0 0 1 0 ")
                      .concat(h(s - r), " L 0 ")
                      .concat(h(a + r), " A ")
                      .concat(h(r), " ")
                      .concat(h(r), " 0 0 1 ")
                      .concat(h(r), " ")
                      .concat(h(a), " Z"),
                  l = (d / 2) * u.crest - (n - a),
                  o = e / 2 - r - 1;
                if (l < 0.75 || o <= u.crest / 2)
                  return "M ".concat(h(r), " ").concat(h(a), " ").concat(i);
                let c = e / 2,
                  p = a - l,
                  m = Math.min(u.crest / 2 + l / d, o),
                  x = Math.min(u.crestRound, 0.45 * l),
                  f = [
                    [r, a],
                    [c - m, a],
                    [c - u.crest / 2, p],
                    [c + u.crest / 2, p],
                    [c + m, a],
                    [e - r, a],
                  ],
                  g = "M ".concat(h(r), " ").concat(h(a), " ");
                for (let e = 1; e <= 4; e++)
                  g += (function (e, t, a, n) {
                    let r = [e[0] - t[0], e[1] - t[1]],
                      s = [a[0] - t[0], a[1] - t[1]],
                      i = Math.hypot(r[0], r[1]) || 1,
                      l = Math.hypot(s[0], s[1]) || 1,
                      o = Math.min(n, i / 2, l / 2),
                      c = [t[0] + (r[0] / i) * o, t[1] + (r[1] / i) * o],
                      d = [t[0] + (s[0] / l) * o, t[1] + (s[1] / l) * o];
                    return "L "
                      .concat(h(c[0]), " ")
                      .concat(h(c[1]), " Q ")
                      .concat(h(t[0]), " ")
                      .concat(h(t[1]), " ")
                      .concat(h(d[0]), " ")
                      .concat(h(d[1]), " ");
                  })(f[e - 1], f[e], f[e + 1], x);
                return "".concat(g).concat(i);
              })(c, m, f.shoulder, f.markY),
              b = ""
                .concat(g, "|")
                .concat(f.markY.toFixed(2), "|")
                .concat(f.scale.toFixed(4));
            b !== $.current &&
              (($.current = b),
              F.current &&
                (F.current.style.clipPath = 'path("'.concat(g, '")')),
              E.current && (E.current.style.height = "".concat(m, "px")),
              T.current &&
                (T.current.style.height = "".concat(f.shoulder + 16, "px")),
              O.current &&
                O.current.style.setProperty(
                  "--mark-y",
                  "".concat(f.markY.toFixed(2), "px"),
                ),
              I.current && (I.current.style.height = "".concat(m, "px")),
              null == (t = H.current) || t.setAttribute("d", g),
              null == (a = q.current) || a.setAttribute("d", g),
              null == (n = z.current) || n.setAttribute("d", g),
              null == (r = V.current) || r.setAttribute("y2", String(m)),
              null == (s = B.current) ||
                s.setAttribute("y1", f.shoulder.toFixed(2)),
              null == (i = B.current) ||
                i.setAttribute("y2", (f.shoulder + 230).toFixed(2)),
              W.current &&
                (W.current.style.transform = "translate("
                  .concat((c / 2 - u.orb / 2).toFixed(2), "px, ")
                  .concat((f.markY - u.orb / 2).toFixed(2), "px) scale(")
                  .concat(f.scale.toFixed(4), ")")),
              D.current &&
                (D.current.style.top = "".concat(
                  (f.shoulder + 12).toFixed(2),
                  "px",
                )));
          }, []);
        (r.useLayoutEffect(() => {
          K(performance.now());
        }),
          r.useEffect(() => {
            let e = 0,
              t = (a) => {
                (K(a), (e = requestAnimationFrame(t)));
              };
            return (
              (e = requestAnimationFrame(t)),
              () => cancelAnimationFrame(e)
            );
          }, [K]));
        let J = g ? c.g2[g] : null,
          ee = r.useRef(J);
        J && (ee.current = J);
        let et = null != J ? J : ee.current,
          ea = r.useRef({ centered: f, step: x }),
          en = r.useRef(0);
        (ea.current.step !== x || ea.current.centered !== f) &&
          ((en.current = ea.current.centered && !f ? 0.2 : 0),
          (ea.current = { centered: f, step: x }));
        let er = f ? 0 : p + ("analyzing" === x ? m.analyzing : g ? 0 : m.wait);
        return (0, n.jsxs)("div", {
          ref: P,
          "data-voice-stage": "",
          className: "keep-dark relative flex flex-col xl:h-full",
          style: { fontFamily: o.PANEL_FONT },
          children: [
            (0, n.jsx)("style", { children: N }),
            (0, n.jsxs)("div", {
              ref: F,
              className: "relative grid min-h-0 flex-1 grid-cols-1",
              children: [
                (0, n.jsx)("div", {
                  ref: E,
                  "aria-hidden": !0,
                  className: "pointer-events-none absolute inset-x-0 top-0",
                  style: {
                    background:
                      "linear-gradient(180deg, rgb(var(--overlay) / 0.015), rgb(var(--overlay) / 0) 38%), hsl(var(--card))",
                  },
                  children: (0, n.jsx)("div", {
                    ref: T,
                    className: "absolute inset-x-0 top-0",
                    style: {
                      background: et ? "rgb(".concat(et.glow, ")") : void 0,
                      opacity: +!!g,
                      transition: g ? j : k,
                    },
                    children: (0, n.jsx)("div", {
                      className: "absolute inset-0",
                      style: {
                        backgroundImage:
                          "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E\")",
                        backgroundSize: "180px 180px",
                        mixBlendMode: "overlay",
                        opacity: 0.22,
                      },
                    }),
                  }),
                }),
                (0, n.jsx)(
                  s.P.div,
                  {
                    "aria-hidden": !0,
                    className: "pointer-events-none self-start [grid-area:1/1]",
                    initial: !1,
                    animate: { height: f ? Q : 0 },
                    transition: f
                      ? { duration: 0.8, ease: y }
                      : { duration: 0.6, ease: y, delay: 0.2 },
                  },
                  U ? "measured" : "unmeasured",
                ),
                (0, n.jsx)(i.N, {
                  mode: "wait",
                  initial: !1,
                  children: (0, n.jsx)(
                    s.P.div,
                    {
                      className:
                        "relative z-[1] flex min-h-0 flex-col [grid-area:1/1]",
                      style: { paddingTop: er },
                      initial: { opacity: 0, y: 14 },
                      animate: {
                        opacity: 1,
                        y: 0,
                        transition: {
                          duration: 0.45,
                          ease: y,
                          delay: en.current,
                        },
                      },
                      exit: {
                        opacity: 0,
                        y: -8,
                        transition: { duration: 0.2 },
                      },
                      children: _,
                    },
                    x,
                  ),
                }),
                (0, n.jsx)("div", {
                  ref: O,
                  "aria-hidden": !0,
                  className: "pointer-events-none absolute inset-0 z-[2]",
                  style: {
                    opacity: +!!g,
                    transition: g ? j : k,
                    background:
                      "radial-gradient(circle at 50% var(--mark-y, 76px), rgba(9,9,11,0.5) 0px, rgba(9,9,11,0.46) 38.5px, rgba(9,9,11,0) 84px)",
                  },
                }),
              ],
            }),
            (0, n.jsxs)("svg", {
              ref: I,
              "aria-hidden": !0,
              className:
                "pointer-events-none absolute left-0 top-0 z-[3] w-full",
              style: { overflow: "visible" },
              children: [
                (0, n.jsxs)("defs", {
                  children: [
                    (0, n.jsx)("clipPath", {
                      id: "".concat(L, "-cut"),
                      children: (0, n.jsx)("path", { ref: H }),
                    }),
                    (0, n.jsxs)("linearGradient", {
                      ref: V,
                      id: "".concat(L, "-hair"),
                      gradientUnits: "userSpaceOnUse",
                      x1: "0",
                      y1: "0",
                      x2: "0",
                      y2: "600",
                      children: [
                        (0, n.jsx)("stop", {
                          offset: "0",
                          style: { stopColor: "rgb(var(--overlay) / 0.22)" },
                        }),
                        (0, n.jsx)("stop", {
                          offset: "0.16",
                          style: { stopColor: "rgb(var(--overlay) / 0.085)" },
                        }),
                        (0, n.jsx)("stop", {
                          offset: "0.52",
                          style: { stopColor: "rgb(var(--overlay) / 0.035)" },
                        }),
                        (0, n.jsx)("stop", {
                          offset: "1",
                          style: { stopColor: "rgb(var(--overlay) / 0.075)" },
                        }),
                      ],
                    }),
                    (0, n.jsxs)("linearGradient", {
                      ref: B,
                      id: "".concat(L, "-rim"),
                      gradientUnits: "userSpaceOnUse",
                      x1: "0",
                      y1: "0",
                      x2: "0",
                      y2: "230",
                      children: [
                        (0, n.jsx)("stop", {
                          offset: "0",
                          style: {
                            stopColor: et
                              ? "rgb(".concat(et.rim, ")")
                              : "transparent",
                          },
                        }),
                        (0, n.jsx)("stop", {
                          offset: "0.304",
                          style: {
                            stopColor: et
                              ? "rgba(".concat(et.rim, ",0.5)")
                              : "transparent",
                          },
                        }),
                        (0, n.jsx)("stop", {
                          offset: "1",
                          style: { stopColor: "rgb(var(--overlay) / 0.13)" },
                        }),
                      ],
                    }),
                  ],
                }),
                (0, n.jsx)("path", {
                  ref: q,
                  fill: "none",
                  stroke: "url(#".concat(L, "-hair)"),
                  strokeWidth: 2,
                  clipPath: "url(#".concat(L, "-cut)"),
                  style: {
                    opacity: +!g,
                    transition: g
                      ? "opacity 0.3s ease 0.2s"
                      : "opacity 0.4s ease",
                  },
                }),
                (0, n.jsx)("path", {
                  ref: z,
                  fill: "none",
                  stroke: "url(#".concat(L, "-rim)"),
                  strokeWidth: 3,
                  clipPath: "url(#".concat(L, "-cut)"),
                  style: { opacity: +!!g, transition: g ? j : k },
                }),
              ],
            }),
            (0, n.jsx)("div", {
              ref: W,
              className: "pointer-events-none absolute left-0 top-0 z-[4]",
              style: {
                width: u.orb,
                height: u.orb,
                transformOrigin: "50% 50%",
              },
              children: (0, n.jsx)("button", {
                type: "button",
                onClick: C,
                disabled: !C,
                "aria-label": C ? S : void 0,
                "aria-hidden": !C || void 0,
                tabIndex: C ? 0 : -1,
                className:
                  "block rounded-full focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/30 ".concat(
                    C ? "pointer-events-auto cursor-pointer" : "cursor-default",
                  ),
                style: { width: u.orb, height: u.orb },
                children: (0, n.jsx)(b, { state: t, level: a, size: u.orb }),
              }),
            }),
            (0, n.jsx)("button", {
              ref: D,
              type: "button",
              onClick: M,
              "aria-label": R,
              className:
                "absolute end-3 z-[5] grid h-8 w-8 place-items-center rounded-full text-white/50 transition-colors hover:bg-white/[0.06] hover:text-white",
              style: { top: 12 },
              children: (0, n.jsx)(l.X, { className: "h-4 w-4" }),
            }),
          ],
        });
      }
    },
    56425: (e, t, a) => {
      "use strict";
      a.d(t, { F: () => r });
      var n = a(78295);
      function r(e) {
        let t,
          a = e.marketStatus,
          r = "XAU/USD" === e.symbol ? "Gold" : e.symbol,
          s = e.plan,
          i = (0, n.gM)(e),
          l =
            (null == s ? void 0 : s.direction) === "BUY" ||
            (null == a ? void 0 : a.direction) === "BUY" ||
            (null == a ? void 0 : a.drawSide) === "buy"
              ? "up"
              : (null == s ? void 0 : s.direction) === "SELL" ||
                  (null == a ? void 0 : a.direction) === "SELL" ||
                  (null == a ? void 0 : a.drawSide) === "sell"
                ? "down"
                : null,
          o =
            "no_direction" === i &&
            !!e.dealingRange &&
            e.dealingRange.high > e.dealingRange.low;
        switch (i) {
          case "awaiting_sweep":
            t = "The AI is waiting for one more move before it enters.";
            break;
          case "awaiting_shift":
            t = "The AI is waiting for confirmation that the move is real.";
            break;
          case "awaiting_zone":
            t =
              "The direction is confirmed. The AI is waiting for a safe entry price.";
            break;
          case "awaiting_retrace":
            t = "The AI is waiting for price to come back to the entry.";
            break;
          case "ready":
            t =
              "Price is at the entry. The AI is waiting for a final confirmation.";
            break;
          default:
            t = o
              ? "".concat(
                  r,
                  " is moving sideways. The AI is waiting for a clear direction.",
                )
              : "".concat(
                  r,
                  " has no clear direction yet. The AI is waiting for one.",
                );
        }
        let c =
          i && "no_direction" !== i
            ? "up" !== l && (l || (null == a ? void 0 : a.htf) !== "bullish")
              ? "down" !== l &&
                (l || (null == a ? void 0 : a.htf) !== "bearish")
                ? { label: "No clear trend", tone: "flat" }
                : { label: "Downtrend", tone: "down" }
              : { label: "Uptrend", tone: "up" }
            : { label: o ? "Sideways" : "No clear trend", tone: "flat" };
        return {
          asset: r,
          pair: e.symbol,
          timeframe: e.timeframe,
          line: t,
          market: c,
        };
      }
    },
    60426: (e) => {
      e.exports = {
        card: "signal-hero_card__qiuyK",
        foot: "signal-hero_foot__SgOia",
        rim: "signal-hero_rim__K3Q8i",
        glow: "signal-hero_glow__jOAXp",
        grain: "signal-hero_grain__GlPMM",
        beams: "signal-hero_beams__pcoKg",
        stars: "signal-hero_stars__ROjHY",
        star: "signal-hero_star__i5rr2",
        twinkle: "signal-hero_twinkle__n_WSs",
      };
    },
    62020: (e, t, a) => {
      "use strict";
      a.d(t, { i: () => l });
      var n = a(95155);
      a(12115);
      var r = a(64269),
        s = a(98029);
      let i = /[؀-ࣿﭐ-﷿ﹰ-﻿]/;
      function l(e) {
        let {
            text: t = "Generating",
            className: a,
            stagger: l = 0.05,
            orb: o = !0,
          } = e,
          c = (0, s.b)(t),
          d = [];
        if (i.test(t)) {
          let e = 0;
          for (let a of t.split(/(\s+)/))
            (a && d.push({ s: a, at: e }), (e += Array.from(a).length));
        } else Array.from(t).forEach((e, t) => d.push({ s: e, at: t }));
        return (0, n.jsxs)("span", {
          className: (0, r.cn)("loader-wrapper", a),
          dir: c,
          "aria-label": t,
          children: [
            d.map((e) => {
              let { s: t, at: a } = e;
              return (0, n.jsx)(
                "span",
                {
                  className: "loader-letter",
                  style: { animationDelay: "".concat(a * l, "s") },
                  "aria-hidden": !0,
                  children: t,
                },
                "".concat(t, "-").concat(a),
              );
            }),
            o &&
              (0, n.jsx)("span", {
                className: "loader",
                "aria-hidden": !0,
                style:
                  "rtl" === c
                    ? {
                        left: "auto",
                        right: "1.1em",
                        margin: "-1.2em -1.2em 0 0",
                      }
                    : void 0,
              }),
          ],
        });
      }
    },
    67941: (e) => {
      e.exports = {
        btn: "glow-button_btn__MdtGt",
        gold: "glow-button_gold__rsFJH",
        ring: "glow-button_ring__Bhp0D",
        light: "glow-button_light__qRHIr",
        label: "glow-button_label__LEOaX",
        disc: "glow-button_disc__XGZav",
        stars: "glow-button_stars__fPZZd",
      };
    },
    75748: (e, t, a) => {
      "use strict";
      a.d(t, { X: () => n });
      let n = {
        "standby.violet": { en: "Market", ar: "السوق", fr: "March\xe9" },
        "standby.ice": { en: "Liquidity", ar: "السيولة", fr: "Liquidit\xe9" },
        "standby.emerald": { en: "Structure", ar: "الهيكل", fr: "Structure" },
        "standby.amber": { en: "Signal", ar: "الإشارة", fr: "Signal" },
        "tile.violet": {
          en: "Analyzes higher timeframe bias",
          ar: "يحلّل اتجاه الإطار الزمني الأعلى",
          fr: "Analyse la tendance de fond",
        },
        "tile.ice": {
          en: "Identifies key liquidity levels",
          ar: "يحدّد مستويات السيولة الرئيسية",
          fr: "Rep\xe8re les niveaux de liquidit\xe9 cl\xe9s",
        },
        "tile.emerald": {
          en: "Confirms shifts in market structure",
          ar: "يؤكّد تحوّلات هيكل السوق",
          fr: "Confirme les changements de structure",
        },
        "tile.amber": {
          en: "Generates the final trade setup",
          ar: "يبني إعداد الصفقة النهائي",
          fr: "G\xe9n\xe8re le setup final",
        },
        "tile.amberSub": {
          en: "(Entry / SL / TP)",
          ar: "(الدخول / SL / TP)",
          fr: "(Entr\xe9e / SL / TP)",
        },
        "board.live": { en: "LIVE", ar: "مباشر", fr: "EN DIRECT" },
        "agent.liquidity": {
          en: "Liquidity Agent",
          ar: "وكيل السيولة",
          fr: "Agent Liquidit\xe9",
        },
        "agent.structure": {
          en: "Structure Agent",
          ar: "وكيل الهيكل",
          fr: "Agent Structure",
        },
        "agent.fvgob": {
          en: "FVG / OB Agent",
          ar: "وكيل FVG / OB",
          fr: "Agent FVG / OB",
        },
        "agent.pd": {
          en: "Premium & Discount Agent",
          ar: "وكيل البريميوم والديسكاونت",
          fr: "Agent Premium & Discount",
        },
        "agent.signal": {
          en: "Signal Agent",
          ar: "وكيل الإشارة",
          fr: "Agent Signal",
        },
        "phase.liquidity": {
          en: "Mapping liquidity",
          ar: "يرسم خريطة السيولة",
          fr: "Cartographie la liquidit\xe9",
        },
        "phase.structure": {
          en: "Reading market structure",
          ar: "يقرأ هيكل السوق",
          fr: "Lit la structure du march\xe9",
        },
        "phase.fvgob": {
          en: "Framing FVGs & order blocks",
          ar: "يحدّد مناطق FVG وOB",
          fr: "D\xe9limite les FVG et order blocks",
        },
        "phase.pd": {
          en: "Measuring premium & discount",
          ar: "يقيس البريميوم والديسكاونت",
          fr: "Mesure premium et discount",
        },
        "phase.signal": {
          en: "Framing the entry",
          ar: "يحدّد الدخول",
          fr: "D\xe9finit l’entr\xe9e",
        },
        "searching.liquidity": {
          en: "Scanning swing highs & lows for resting liquidity",
          ar: "يمسح القمم والقيعان بحثًا عن سيولة متراكمة",
          fr: "Scrute les sommets et creux \xe0 la recherche de liquidit\xe9 accumul\xe9e",
        },
        "searching.structure": {
          en: "Tracking market structure for BOS / CHoCH shifts",
          ar: "يتتبّع هيكل السوق بحثًا عن تحوّلات BOS / CHoCH",
          fr: "Suit la structure du march\xe9 \xe0 l’aff\xfbt d’un BOS / CHoCH",
        },
        "searching.fvgob": {
          en: "Searching the range for imbalances & order blocks",
          ar: "يبحث في النطاق عن اختلالات وكتل أوامر",
          fr: "Cherche des d\xe9s\xe9quilibres et des order blocks dans le range",
        },
        "searching.pd": {
          en: "Measuring the dealing range for premium / discount",
          ar: "يقيس نطاق التداول لتحديد البريميوم والديسكاونت",
          fr: "Mesure le dealing range pour situer premium et discount",
        },
        "searching.signal": {
          en: "Locating the optimal entry, stop and target",
          ar: "يحدّد أفضل نقطة دخول ووقف خسارة وهدف",
          fr: "Cherche l’entr\xe9e, le stop et l’objectif optimaux",
        },
        "empty.liquidity": {
          en: "No untapped liquidity pool stands out in this window. Nothing worth chasing",
          ar: "لا يبرز أي تجمّع سيولة لم يُمَسّ في هذه النافذة. لا شيء يستحق الملاحقة",
          fr: "Aucun pool de liquidit\xe9 intact ne ressort sur cette p\xe9riode. Rien \xe0 aller chercher",
        },
        "empty.structure": {
          en: "Structure is intact. No BOS or CHoCH on this leg yet",
          ar: "الهيكل متماسك. لا BOS ولا CHoCH في هذه الموجة بعد",
          fr: "La structure est intacte. Pas encore de BOS ni de CHoCH sur cette jambe",
        },
        "empty.fvgob": {
          en: "No clean fair-value gap in this range. The imbalances are already filled",
          ar: "لا توجد فجوة قيمة عادلة واضحة في هذا النطاق. الاختلالات امتلأت بالفعل",
          fr: "Aucun fair value gap net dans ce range. Les d\xe9s\xe9quilibres sont d\xe9j\xe0 combl\xe9s",
        },
        "empty.pd": {
          en: "The dealing range is too tight to split into premium and discount",
          ar: "نطاق التداول أضيق من أن يُقسَم إلى بريميوم وديسكاونت",
          fr: "Le dealing range est trop \xe9troit pour \xeatre scind\xe9 en premium et discount",
        },
        "empty.signal": {
          en: "No A+ entry lines up yet. I would rather wait than force a trade",
          ar: "لا يتوفر دخول بجودة A+ بعد. الانتظار أفضل من فرض صفقة",
          fr: "Aucune entr\xe9e A+ ne se pr\xe9sente encore. Mieux vaut attendre que forcer un trade",
        },
        "empty.none": {
          en: "Nothing valid here",
          ar: "لا شيء صالح هنا",
          fr: "Rien de valable ici",
        },
        "line.liqBoth": {
          en: "Key liquidity identified above and below.",
          ar: "رُصدت سيولة رئيسية فوق السعر وتحته.",
          fr: "Liquidit\xe9 cl\xe9 rep\xe9r\xe9e au-dessus et en dessous.",
        },
        "line.liqAbove": {
          en: "Key liquidity identified above price.",
          ar: "رُصدت سيولة رئيسية فوق السعر.",
          fr: "Liquidit\xe9 cl\xe9 rep\xe9r\xe9e au-dessus du prix.",
        },
        "line.liqBelow": {
          en: "Key liquidity identified below price.",
          ar: "رُصدت سيولة رئيسية تحت السعر.",
          fr: "Liquidit\xe9 cl\xe9 rep\xe9r\xe9e sous le prix.",
        },
        "line.shiftBull": {
          en: "Bullish structure shift detected.",
          ar: "رُصد تحوّل صاعد في هيكل السوق.",
          fr: "Changement de structure haussier d\xe9tect\xe9.",
        },
        "line.shiftBear": {
          en: "Bearish structure shift detected.",
          ar: "رُصد تحوّل هابط في هيكل السوق.",
          fr: "Changement de structure baissier d\xe9tect\xe9.",
        },
        "line.swept": {
          en: "Liquidity swept. Waiting for the structure to turn.",
          ar: "سُحبت السيولة. بانتظار انعطاف الهيكل.",
          fr: "Liquidit\xe9 balay\xe9e. En attente d’un retournement de structure.",
        },
        "line.fvg": {
          en: "Relevant fair-value gap identified.",
          ar: "رُصدت فجوة قيمة عادلة (FVG) مهمّة.",
          fr: "Fair value gap pertinent rep\xe9r\xe9.",
        },
        "line.ob": {
          en: "Relevant order block identified.",
          ar: "رُصدت كتلة أوامر (OB) مهمّة.",
          fr: "Order block pertinent rep\xe9r\xe9.",
        },
        "line.pd": {
          en: "Price is trading in a key premium/discount area.",
          ar: "يتداول السعر في منطقة بريميوم/ديسكاونت رئيسية.",
          fr: "Le prix \xe9volue dans une zone premium/discount cl\xe9.",
        },
        "line.setup": {
          en: "Upgrade to PRO to unlock the direction, entry, stop loss and target of this setup.",
          ar: "ترقَّ إلى PRO لتكشف الاتجاه والدخول ووقف الخسارة والهدف لهذا الإعداد.",
          fr: "Passez \xe0 PRO pour d\xe9bloquer la direction, l’entr\xe9e, le stop loss et l’objectif de ce setup.",
        },
        "line.waiting": {
          en: "Upgrade to PRO to unlock the direction, entry, stop loss and target of this plan.",
          ar: "ترقَّ إلى PRO لتكشف الاتجاه والدخول ووقف الخسارة والهدف لهذه الخطة.",
          fr: "Passez \xe0 PRO pour d\xe9bloquer la direction, l’entr\xe9e, le stop loss et l’objectif de ce plan.",
        },
        "line.closed": {
          en: "Market closed. No bars to read until it opens.",
          ar: "السوق مغلق. لا شموع للقراءة حتى يفتح.",
          fr: "March\xe9 ferm\xe9. Aucune bougie \xe0 lire avant l’ouverture.",
        },
        "line.none": {
          en: "Upgrade to PRO to unlock this pair's trade plan.",
          ar: "ترقَّ إلى PRO لتكشف خطة الصفقة لهذا الزوج.",
          fr: "Passez \xe0 PRO pour d\xe9bloquer le plan de trade de cette paire.",
        },
        "cta.unlockFull": {
          en: "Unlock Full Access",
          ar: "فتح الوصول الكامل",
          fr: "D\xe9bloquer l’acc\xe8s complet",
        },
        "cta.unlockPro": {
          en: "Unlock PRO",
          ar: "فتح PRO",
          fr: "D\xe9bloquer PRO",
        },
        "cta.renewPro": {
          en: "Renew PRO",
          ar: "تجديد PRO",
          fr: "Renouveler PRO",
        },
        "how.button": {
          en: "See how it works",
          ar: "شاهد كيف يعمل",
          fr: "Voir comment \xe7a marche",
        },
        "state.locked.status": {
          en: "Locked",
          ar: "مقفل",
          fr: "Verrouill\xe9",
        },
        "state.locked.meaning": {
          en: "PRO access required",
          ar: "يتطلب وصول PRO",
          fr: "Acc\xe8s PRO requis",
        },
        "state.locked.eyebrow": {
          en: "PRO Access",
          ar: "وصول PRO",
          fr: "Acc\xe8s PRO",
        },
        "state.locked.title": { en: "Locked", ar: "مقفل", fr: "Verrouill\xe9" },
        "state.locked.text": {
          en: "See every level the agents mark and every setup they take.",
          ar: "شاهد كل مستوى يحدّده الوكلاء وكل إعداد يتخذونه.",
          fr: "Voyez chaque niveau que marquent les agents et chaque setup qu’ils prennent.",
        },
        "state.pending.status": {
          en: "In review",
          ar: "قيد المراجعة",
          fr: "En cours d’examen",
        },
        "state.pending.meaning": {
          en: "We are verifying your details",
          ar: "نتحقق من بياناتك",
          fr: "Nous v\xe9rifions vos informations",
        },
        "state.pending.title": {
          en: "Your request is under review",
          ar: "طلبك قيد المراجعة",
          fr: "Votre demande est en cours d’examen",
        },
        "state.pending.text": {
          en: "We're verifying your details. You'll get PRO access the moment it's approved.",
          ar: "نتحقق من بياناتك، وستحصل على وصول PRO فور الموافقة على طلبك.",
          fr: "Nous v\xe9rifions vos informations. Vous aurez l’acc\xe8s PRO d\xe8s l’approbation de votre demande.",
        },
        "state.pending.cta": {
          en: "View status",
          ar: "عرض الحالة",
          fr: "Voir le statut",
        },
        "state.rejected.status": {
          en: "Rejected",
          ar: "مرفوض",
          fr: "Refus\xe9e",
        },
        "state.rejected.meaning": {
          en: "Your request was not approved",
          ar: "لم تتم الموافقة على طلبك",
          fr: "Votre demande n’a pas \xe9t\xe9 approuv\xe9e",
        },
        "state.rejected.title": {
          en: "Your request was rejected",
          ar: "رُفض طلبك",
          fr: "Votre demande a \xe9t\xe9 refus\xe9e",
        },
        "state.rejected.text": {
          en: "Open the unlock page to see the reason and submit again.",
          ar: "افتح صفحة فتح الوصول لمعرفة السبب وإعادة الإرسال.",
          fr: "Ouvrez la page de d\xe9blocage pour voir le motif et soumettre \xe0 nouveau.",
        },
        "state.rejected.cta": {
          en: "Submit Again",
          ar: "إعادة الإرسال",
          fr: "Soumettre \xe0 nouveau",
        },
        "state.expired.status": { en: "Expired", ar: "منتهٍ", fr: "Expir\xe9" },
        "state.expired.meaning": {
          en: "Your subscription has ended",
          ar: "انتهى اشتراكك",
          fr: "Votre abonnement a pris fin",
        },
        "state.expired.title": {
          en: "Your PRO subscription expired",
          ar: "انتهى اشتراكك في PRO",
          fr: "Votre abonnement PRO a expir\xe9",
        },
        "state.expired.text": {
          en: "Renew to keep your AI analysis access.",
          ar: "جدّد اشتراكك لتحتفظ بالتحليل بالذكاء الاصطناعي.",
          fr: "Renouvelez pour conserver votre acc\xe8s \xe0 l’analyse IA.",
        },
        "live.title": {
          en: "A setup is live",
          ar: "هناك إعداد نشط",
          fr: "Un setup est en cours",
        },
        "live.on": { en: "on {pair}", ar: "على {pair}", fr: "sur {pair}" },
        "pro.title": {
          en: "What you get with PRO",
          ar: "ما تحصل عليه مع PRO",
          fr: "Ce que vous obtenez avec PRO",
        },
        "pro.sub": {
          en: "One subscription, both instruments, every session.",
          ar: "اشتراك واحد، والأداتان كلتاهما، وكل الجلسات.",
          fr: "Un abonnement, les deux instruments, toutes les sessions.",
        },
        "pro.aiSignals": {
          en: "AI signals",
          ar: "إشارات الذكاء الاصطناعي",
          fr: "Signaux IA",
        },
        "pro.unlimited": {
          en: "Unlimited",
          ar: "غير محدودة",
          fr: "Illimit\xe9s",
        },
        "pro.setups": { en: "Setups", ar: "الإعدادات", fr: "Setups" },
        "pro.buyAndSell": {
          en: "Buy and sell",
          ar: "شراء وبيع",
          fr: "Achat et vente",
        },
        "pro.charts": { en: "Charts", ar: "الرسوم البيانية", fr: "Graphiques" },
        "pro.live": { en: "Live", ar: "مباشرة", fr: "En direct" },
        "pro.history": {
          en: "Signal history",
          ar: "سجل الإشارات",
          fr: "Historique des signaux",
        },
        "pro.full": { en: "Full", ar: "كامل", fr: "Complet" },
        "pro.support": { en: "Support", ar: "الدعم", fr: "Assistance" },
        "pro.priority": { en: "Priority", ar: "أولوية", fr: "Prioritaire" },
        "pro.lockedNote": {
          en: "All PRO features unlock as soon as your access is approved.",
          ar: "تُفتح جميع مزايا PRO فور الموافقة على وصولك.",
          fr: "Toutes les fonctionnalit\xe9s PRO se d\xe9bloquent d\xe8s l’approbation de votre acc\xe8s.",
        },
        "locked.risk": {
          en: "Trading involves risk. Past performance does not guarantee future results.",
          ar: "ينطوي التداول على مخاطر، والأداء السابق لا يضمن النتائج المستقبلية.",
          fr: "Le trading comporte des risques. Les performances pass\xe9es ne pr\xe9jugent pas des performances futures.",
        },
        "preview.ready": { en: "Ready", ar: "جاهز", fr: "Pr\xeat" },
        "preview.standingBy": {
          en: "Four AI agents standing by",
          ar: "الوكلاء الأربعة بانتظارك",
          fr: "Quatre agents IA pr\xeats",
        },
        "preview.title": {
          en: "See the engine's read on {symbol}",
          ar: "شاهد قراءة المحرّك لزوج {symbol}",
          fr: "D\xe9couvrez la lecture du moteur sur {symbol}",
        },
        "preview.lead": {
          en: "The same agents PRO runs, on the same closed bars. Liquidity, structure, zones and the dealing range go on the chart. The trade plan stays sealed until you unlock.",
          ar: "الوكلاء أنفسهم الذين يعملون في PRO، على الشموع المغلقة نفسها. تُرسم السيولة والهيكل والمناطق ونطاق التداول على الرسم البياني، وتبقى خطة الصفقة مختومة حتى تفتح الوصول.",
          fr: "Les m\xeames agents que PRO, sur les m\xeames bougies cl\xf4tur\xe9es. Liquidit\xe9, structure, zones et dealing range s’affichent sur le graphique. Le plan de trade reste scell\xe9 jusqu’\xe0 ce que vous d\xe9bloquiez l’acc\xe8s.",
        },
        "preview.start": {
          en: "Start AI Analysis",
          ar: "ابدأ التحليل بالذكاء الاصطناعي",
          fr: "Lancer l’analyse IA",
        },
        "preview.notRun": { en: "Not run", ar: "لم يُشغَّل", fr: "Non lanc\xe9e" },
        "preview.tryAgain": {
          en: "Try again",
          ar: "حاول مرة أخرى",
          fr: "R\xe9essayer",
        },
        "preview.unreachable": {
          en: "The agents could not be reached. Please try again.",
          ar: "تعذّر الوصول إلى الوكلاء. حاول مرة أخرى.",
          fr: "Impossible de joindre les agents. Veuillez r\xe9essayer.",
        },
        "preview.complete": {
          en: "Analysis complete",
          ar: "اكتمل التحليل",
          fr: "Analyse termin\xe9e",
        },
        "preview.completeSub": {
          en: "{symbol} \xb7 {timeframe} \xb7 {time}. Five agents read the closed bars and reported below.",
          ar: "{symbol} \xb7 {timeframe} \xb7 {time}. قرأ خمسة وكلاء الشموع المغلقة وعرضوا نتائجهم أدناه.",
          fr: "{symbol} \xb7 {timeframe} \xb7 {time}. Cinq agents ont lu les bougies cl\xf4tur\xe9es et livrent leurs conclusions ci-dessous.",
        },
        "preview.refund": {
          en: "14-day refund",
          ar: "استرداد خلال 14 يومًا",
          fr: "Remboursement sous 14 jours",
        },
        "preview.noAutoRenew": {
          en: "No auto-renewal",
          ar: "دون تجديد تلقائي",
          fr: "Sans reconduction",
        },
        "preview.planSealed": {
          en: "Trade plan sealed",
          ar: "خطة الصفقة مختومة",
          fr: "Plan de trade scell\xe9",
        },
        "preview.plan": {
          en: "Trade plan",
          ar: "خطة الصفقة",
          fr: "Plan de trade",
        },
        "preview.valuesSealed": {
          en: { other: "{count} values sealed" },
          ar: {
            zero: "لا قيم مختومة",
            one: "قيمة واحدة مختومة",
            two: "قيمتان مختومتان",
            few: "{count} قيم مختومة",
            many: "{count} قيمة مختومة",
            other: "{count} قيمة مختومة",
          },
          fr: {
            one: "{count} valeur scell\xe9e",
            other: "{count} valeurs scell\xe9es",
          },
        },
        "preview.nothingSealed": {
          en: "Nothing sealed",
          ar: "لا شيء مختوم",
          fr: "Rien de scell\xe9",
        },
        "preview.pro": { en: "Pro", ar: "PRO", fr: "Pro" },
        "preview.remaining": {
          en: {
            one: "{count} preview left today",
            other: "{count} previews left today",
          },
          ar: {
            one: "بقيت معاينة واحدة اليوم",
            two: "بقيت معاينتان اليوم",
            few: "بقيت {count} معاينات اليوم",
            many: "بقيت {count} معاينة اليوم",
            other: "بقيت {count} معاينة اليوم",
          },
          fr: {
            one: "Il vous reste {count} aper\xe7u aujourd’hui",
            other: "Il vous reste {count} aper\xe7us aujourd’hui",
          },
        },
        "preview.runAgain": {
          en: "Run again",
          ar: "شغّل مرة أخرى",
          fr: "Relancer",
        },
        "preview.lastToday": {
          en: "That was today's last preview. PRO has no limit.",
          ar: "كانت هذه آخر معاينة لك اليوم. لا حدود في PRO.",
          fr: "C’\xe9tait votre dernier aper\xe7u du jour. PRO n’a pas de limite.",
        },
        "row.Direction": { en: "Direction", ar: "الاتجاه", fr: "Direction" },
        "row.Entry": { en: "Entry", ar: "الدخول", fr: "Entr\xe9e" },
        "row.Stop loss": {
          en: "Stop loss",
          ar: "وقف الخسارة",
          fr: "Stop loss",
        },
        "row.Take profit": {
          en: "Take profit",
          ar: "جني الأرباح",
          fr: "Take profit",
        },
        "row.Take profit 1": {
          en: "Take profit 1",
          ar: "جني الأرباح 1",
          fr: "Take profit 1",
        },
        "row.Take profit 2": {
          en: "Take profit 2",
          ar: "جني الأرباح 2",
          fr: "Take profit 2",
        },
        "row.Risk / reward": {
          en: "Risk / reward",
          ar: "المخاطرة / العائد",
          fr: "Rapport gain/risque",
        },
        "row.AI reasoning": {
          en: "AI reasoning",
          ar: "استدلال الذكاء الاصطناعي",
          fr: "Raisonnement de l’IA",
        },
        "tag.ENTRY": { en: "ENTRY", ar: "الدخول", fr: "ENTR\xc9E" },
        "server.note": {
          en: "Unlock PRO to reveal the complete trade plan.",
          ar: "افتح PRO لتكشف خطة الصفقة كاملة.",
          fr: "D\xe9bloquez PRO pour r\xe9v\xe9ler le plan de trade complet.",
        },
        "server.closed": {
          en: "The market is closed. Nothing was analysed and nothing is claimed.",
          ar: "السوق مغلق. لم يُحلَّل شيء ولا ندّعي شيئًا.",
          fr: "Le march\xe9 est ferm\xe9. Rien n’a \xe9t\xe9 analys\xe9 et rien n’est affirm\xe9.",
        },
        "server.unsupported": {
          en: "Unsupported pair.",
          ar: "زوج غير مدعوم.",
          fr: "Paire non prise en charge.",
        },
        "server.signIn": {
          en: "Please sign in to run a preview.",
          ar: "سجّل الدخول لتشغيل معاينة.",
          fr: "Connectez-vous pour lancer un aper\xe7u.",
        },
        "server.hasPro": {
          en: "You already have PRO. Run the full analysis.",
          ar: "لديك PRO بالفعل. شغّل التحليل الكامل.",
          fr: "Vous avez d\xe9j\xe0 PRO. Lancez l’analyse compl\xe8te.",
        },
        "server.off": {
          en: "The preview is turned off right now.",
          ar: "المعاينة متوقفة حاليًا.",
          fr: "L’aper\xe7u est d\xe9sactiv\xe9 pour le moment.",
        },
        "server.paused": {
          en: "Analysis is paused right now. Please check back soon.",
          ar: "التحليل متوقف مؤقتًا. عُد إلينا قريبًا.",
          fr: "L’analyse est en pause pour le moment. Revenez un peu plus tard.",
        },
        "server.disabled": {
          en: "This instrument is currently disabled.",
          ar: "هذه الأداة معطّلة حاليًا.",
          fr: "Cet instrument est actuellement d\xe9sactiv\xe9.",
        },
        "server.noData": {
          en: "Live market data is unavailable right now. Please try again shortly.",
          ar: "بيانات السوق المباشرة غير متاحة الآن. حاول مرة أخرى بعد قليل.",
          fr: "Les donn\xe9es de march\xe9 en direct sont indisponibles pour le moment. R\xe9essayez dans un instant.",
        },
        "server.capUsed": {
          en: {
            one: "You've used today's {count} preview. PRO has no limit.",
            other: "You've used today's {count} previews. PRO has no limit.",
          },
          ar: {
            one: "استخدمت معاينة اليوم الوحيدة. لا حدود في PRO.",
            two: "استخدمت معاينتَي اليوم. لا حدود في PRO.",
            few: "استخدمت معاينات اليوم الـ{count}. لا حدود في PRO.",
            many: "استخدمت معاينات اليوم الـ{count}. لا حدود في PRO.",
            other: "استخدمت معاينات اليوم الـ{count}. لا حدود في PRO.",
          },
          fr: {
            one: "Limite du jour atteinte\xa0: {count} aper\xe7u. PRO n’a pas de limite.",
            other:
              "Limite du jour atteinte\xa0: {count} aper\xe7us. PRO n’a pas de limite.",
          },
        },
      };
    },
    78295: (e, t, a) => {
      "use strict";
      a.d(t, { HS: () => d, gM: () => o, sL: () => u });
      var n = a(64269),
        r = a(26549),
        s = a(7202);
      let i = [
          "Market Context",
          "Liquidity Mapping",
          "Structure Validation",
          "Execution Planning",
        ],
        l = ["Direction", "Price move", "Confirmation", "Entry price"];
      function o(e) {
        var t;
        let a = e.plan;
        return (null == a ? void 0 : a.state) === "ENTRY_ACTIVE" ||
          (null == a ? void 0 : a.state) === "CONFIRMATION_PENDING"
          ? "ready"
          : (null == a ? void 0 : a.zoneTouchedAt)
            ? "awaiting_retrace"
            : null == (t = e.marketStatus)
              ? void 0
              : t.stage;
      }
      let c = { done: "Complete", now: "In progress", next: "Up next" };
      function d(e) {
        var t, a;
        let d = e.marketStatus,
          u = o(e),
          p =
            !!(null == d ? void 0 : d.phases) &&
            d.phases.join("|") !== i.join("|"),
          m = (null == d ? void 0 : d.stepDone) != null,
          h = p || m,
          x = p && (null == d ? void 0 : d.phases) ? d.phases : l,
          f = Math.max(
            0,
            Math.min(
              4,
              Math.round(
                null != (t = null == d ? void 0 : d.stepDone)
                  ? t
                  : (function (e) {
                      switch (e) {
                        case "awaiting_sweep":
                          return 1;
                        case "awaiting_shift":
                          return 2;
                        case "awaiting_zone":
                        case "awaiting_retrace":
                        case "ready":
                          return 3;
                        default:
                          return 0;
                      }
                    })(u),
              ),
            ),
          ),
          g = (e) => (e < f ? "done" : e === f ? "now" : "next");
        if (h)
          return {
            steps: x.map((e, t) => ({
              title: e,
              detail: c[g(t)],
              state: g(t),
            })),
            done: f,
            custom: h,
          };
        let b = (t) => (0, n.$g)(t, (0, r.xf)(e.symbol).decimals),
          v = (0, s.F)(e),
          y = v.levels.zone,
          w = y
            ? ""
                .concat(b(Math.min(y.top, y.bottom)), " – ")
                .concat(b(Math.max(y.top, y.bottom)))
            : null,
          j = !0 === v.bull ? "up" : !1 === v.bull ? "down" : null,
          k = null != (a = null == d ? void 0 : d.structureShift) ? a : null,
          N =
            "no_direction" === u &&
            !!e.dealingRange &&
            e.dealingRange.high > e.dealingRange.low,
          _ =
            f > 1
              ? (null == k ? void 0 : k.sweepLevel) != null
                ? "Price made its move at ".concat(b(k.sweepLevel))
                : "Price made its move"
              : (null == d ? void 0 : d.awaitingSweepPrice) != null
                ? "Waiting for price to reach ".concat(
                    b(d.awaitingSweepPrice),
                    " first",
                  )
                : "Waiting for one more move before the entry",
          M = "down" === j ? "below" : "up" === j ? "above" : "beyond",
          R = [
            "down" === j
              ? "Downtrend: sellers are in control"
              : "up" === j
                ? "Uptrend: buyers are in control"
                : N
                  ? "Price is moving sideways in a range"
                  : "Looking for a clear direction",
            _,
            f > 2
              ? (null == k ? void 0 : k.breakLevel) != null
                ? "Confirmed with a close "
                    .concat(M, " ")
                    .concat(b(k.breakLevel))
                : "The move is confirmed"
              : (null == k ? void 0 : k.structureLevel) != null
                ? "Waiting for a close "
                    .concat(M, " ")
                    .concat(b(k.structureLevel))
                : "Waiting for proof that the move is real",
            "ready" === u
              ? "Price is in the entry zone; final confirmation next"
              : "awaiting_retrace" === u
                ? w
                  ? "Waiting for price back at ".concat(w)
                  : "Waiting for price to come back to the entry"
                : f >= 3
                  ? w
                    ? "Waiting for price at ".concat(w)
                    : "Waiting for a safe entry price"
                  : "Set once the move is confirmed",
          ];
        return {
          steps: x.map((e, t) => {
            var a;
            return {
              title: e,
              detail: null != (a = R[t]) ? a : c[g(t)],
              state: g(t),
            };
          }),
          done: f,
          custom: h,
        };
      }
      function u(e) {
        switch (o(e)) {
          case "awaiting_sweep":
            return "Waiting for one more move";
          case "awaiting_shift":
            return "Waiting for confirmation";
          case "awaiting_zone":
            return "Waiting for a safe entry price";
          case "awaiting_retrace":
            return "Waiting for the pullback";
          case "ready":
            return "Final confirmation next";
          default:
            return "Waiting for a clear direction";
        }
      }
    },
    78430: (e) => {
      e.exports = {
        eb: "unlimited-access-button_eb__Q7MnH",
        ebRing: "unlimited-access-button_ebRing__I9B3g",
        ebRingA: "unlimited-access-button_ebRingA__V8e5L",
        ebRingB: "unlimited-access-button_ebRingB__SAssC",
        ebLight: "unlimited-access-button_ebLight__rbKbW",
        ebL: "unlimited-access-button_ebL__QyWWd",
        ebRun: "unlimited-access-button_ebRun__qys77",
        ebLabel: "unlimited-access-button_ebLabel__xkV2T",
        ebDisc: "unlimited-access-button_ebDisc__1KSjg",
        ebStars: "unlimited-access-button_ebStars__IdU0f",
        ebS: "unlimited-access-button_ebS__LJ9pL",
        ebSBig: "unlimited-access-button_ebSBig__ENXta",
        ebBig: "unlimited-access-button_ebBig__j6zC9",
        ebSTr: "unlimited-access-button_ebSTr__UAuf9",
        ebTr: "unlimited-access-button_ebTr__jEw8G",
        ebSBr: "unlimited-access-button_ebSBr__PIMvi",
        ebBr: "unlimited-access-button_ebBr__KtLUI",
        gold: "unlimited-access-button_gold__yqtEw",
        pro: "unlimited-access-button_pro__k7rdR",
        fill: "unlimited-access-button_fill__yNfWz",
      };
    },
    78672: (e) => {
      e.exports = {
        btn: "start-button_btn__so4PZ",
        blob: "start-button_blob__tKGBP",
        violet: "start-button_violet___5j7C",
        pathA: "start-button_pathA__sApnI",
        gold: "start-button_gold__i3Mq5",
        pathB: "start-button_pathB__7kyz_",
        cyan: "start-button_cyan__OXWNO",
        pathC: "start-button_pathC__WOeR2",
        glass: "start-button_glass__KU5Ra",
        comet: "start-button_comet__QiBbX",
        turn: "start-button_turn__Wtz8f",
        label: "start-button_label__XAQxY",
      };
    },
    80745: (e, t, a) => {
      "use strict";
      a.d(t, { Hs: () => o, cm: () => c, NL: () => d });
      var n = a(12115),
        r = a(30926);
      let s = (0, r.createServerReference)(
          "405d349c68dc711b70815c45159f457c7b2a419e0e",
          r.callServer,
          void 0,
          r.findSourceMapURL,
          "hasPushSubscriptionAction",
        ),
        i = (0, r.createServerReference)(
          "40d35c8c4c4fb0533aeb38e76473f54776d3e1af88",
          r.callServer,
          void 0,
          r.findSourceMapURL,
          "unsubscribePushAction",
        ),
        l = (0, r.createServerReference)(
          "40933851930088ff63a5dbb28c3d16791243ebf371",
          r.callServer,
          void 0,
          r.findSourceMapURL,
          "subscribePushAction",
        );
      function o() {
        var e, t;
        return (
          (null == (e = (t = window).matchMedia)
            ? void 0
            : e.call(t, "(display-mode: standalone)").matches) ||
          !0 === navigator.standalone
        );
      }
      async function c(e) {
        if (!("serviceWorker" in navigator) || !("PushManager" in window) || !e)
          return "unsupported";
        if (
          (function () {
            var e, t;
            if ("undefined" == typeof navigator) return !1;
            let a = navigator.userAgent;
            return (
              !!(
                /iPad|iPhone|iPod/.test(a) ||
                (a.includes("Mac") && "ontouchend" in document)
              ) &&
              !(
                (null == (e = (t = window).matchMedia)
                  ? void 0
                  : e.call(t, "(display-mode: standalone)").matches) ||
                !0 === navigator.standalone
              )
            );
          })()
        )
          return "needs-install";
        if ("denied" === Notification.permission) return "blocked";
        try {
          let e = await navigator.serviceWorker.register("/sw.js"),
            t = await e.pushManager.getSubscription(),
            a = !!t && (await s(t.endpoint));
          return t && a ? "on" : "off";
        } catch (e) {
          return "unsupported";
        }
      }
      function d() {
        let [e, t] = n.useState("loading"),
          [a, r] = n.useState(!1),
          s =
            "BLGAm2ZGZdtbGT7kMFJfjwRJGmHIgVtURKEXZnlz7P3dFfc8nYr72QQFeiZ09iK-7cVvl7ZUOInHQDnR4IIIKi8";
        n.useEffect(() => {
          let e = !0;
          return (
            c(s).then((a) => {
              e && t(a);
            }),
            () => {
              e = !1;
            }
          );
        }, [s]);
        let o = n.useCallback(async () => {
          if (
            a ||
            "loading" === e ||
            "unsupported" === e ||
            "needs-install" === e
          )
            return !1;
          r(!0);
          try {
            var n, o, c, d, u, p;
            let a = await navigator.serviceWorker.register("/sw.js");
            if ("on" === e) {
              let e = await a.pushManager.getSubscription();
              return (
                e &&
                  (await i(e.endpoint), await e.unsubscribe().catch(() => {})),
                t("off"),
                !0
              );
            }
            let r = await Notification.requestPermission();
            if ("granted" !== r)
              return (t("denied" === r ? "blocked" : "off"), !0);
            let m =
                null != (c = await a.pushManager.getSubscription())
                  ? c
                  : await a.pushManager.subscribe({
                      userVisibleOnly: !0,
                      applicationServerKey: (function (e) {
                        let t = atob(
                            (e + "=".repeat((4 - (e.length % 4)) % 4))
                              .replace(/-/g, "+")
                              .replace(/_/g, "/"),
                          ),
                          a = new ArrayBuffer(t.length),
                          n = new Uint8Array(a);
                        for (let e = 0; e < t.length; e++)
                          n[e] = t.charCodeAt(e);
                        return a;
                      })(s),
                    }),
              h = m.toJSON(),
              x = await l({
                endpoint: null != (d = h.endpoint) ? d : m.endpoint,
                p256dh:
                  null != (u = null == (n = h.keys) ? void 0 : n.p256dh)
                    ? u
                    : "",
                auth:
                  null != (p = null == (o = h.keys) ? void 0 : o.auth) ? p : "",
                ua: navigator.userAgent,
              });
            return (t(x.ok ? "on" : "off"), !0);
          } catch (e) {
            return (t("off"), !0);
          } finally {
            r(!1);
          }
        }, [a, e, s]);
        return { state: e, busy: a, toggle: o };
      }
    },
    83304: (e, t, a) => {
      "use strict";
      a.d(t, { U$: () => x, hF: () => h, tr: () => g });
      var n = a(95155),
        r = a(88661),
        s = a.n(r),
        i = a(12115),
        l = a(1816),
        o = a(75748);
      let c = {
          blue: ["#8b29ff", "#4229ff", "#18d5bd", "#1a5cff", "#111116"],
          gold: ["#ffcc00", "#ff4a29", "#aa1616", "#ffe96b", "#161108"],
          green: ["#00d977", "#06b4ff", "#067f5e", "#11f0a0", "#101415"],
          pink: ["#ff31d7", "#8627ff", "#26d8ff", "#d919ff", "#111116"],
          ice: ["#67e8f9", "#22d3ee", "#06b6d4", "#0e7490", "#08131a"],
          emerald: ["#86efac", "#4ade80", "#22c55e", "#15803d", "#08140c"],
          violet: ["#c4b5fd", "#a78bfa", "#8b5cf6", "#5b21b6", "#0d0a18"],
          rose: ["#f9a8d4", "#f472b6", "#ec4899", "#9d174d", "#180810"],
          amber: ["#fde68a", "#fbbf24", "#f59e0b", "#b45309", "#171004"],
        },
        d = [
          "blue",
          "gold",
          "green",
          "pink",
          "ice",
          "emerald",
          "violet",
          "rose",
          "amber",
        ],
        u = ["violet", "ice", "emerald", "amber"],
        p = {
          violet: "standby.violet",
          ice: "standby.ice",
          emerald: "standby.emerald",
          amber: "standby.amber",
        };
      function m(e, t, a) {
        let n = e.getContext("2d");
        if (!n) return;
        n.clearRect(0, 0, 34, 34);
        for (let e = 0; e < 34; e += 4)
          for (let r = 0; r < 34; r += 4) {
            let s = r + 2 - 17,
              i = e + 2 - 17,
              l = Math.sqrt(s * s + i * i);
            if (l > 16) continue;
            let o =
              Math.abs(
                Math.floor(
                  2 *
                    (Math.sin(3 * Math.atan2(i, s) + 0.055 * a) +
                      Math.cos((r - e) * 0.22 + 0.04 * a)) +
                    0.18 * l +
                    0.015 * a,
                ),
              ) % t.length;
            (l > 12 && o === t.length - 1 && (o = 1),
              (n.fillStyle = t[o]),
              n.fillRect(r, e, 4, 4));
          }
        ((n.globalAlpha = 0.22), (n.fillStyle = "#ffffff"));
        let r = 10 + 3 * Math.sin(0.04 * a),
          s = 9 + 2 * Math.cos(0.035 * a);
        (n.fillRect(r, s, 4, 4),
          n.fillRect(r + 4, s + 4, 4, 4),
          (n.globalAlpha = 1));
      }
      function h(e) {
        let { k: t, size: a = 36, animate: r = !1, className: s } = e,
          l = i.useRef(null),
          o = 40 + 18 * Math.max(0, d.indexOf(t));
        return (
          i.useEffect(() => {
            if (!r) {
              l.current && m(l.current, c[t], o);
              return;
            }
            let e = 0,
              a = 0,
              n = () => {
                (a++,
                  l.current && m(l.current, c[t], o + a),
                  (e = requestAnimationFrame(n)));
              };
            return (
              (e = requestAnimationFrame(n)),
              () => cancelAnimationFrame(e)
            );
          }, [r, t, o]),
          (0, n.jsx)("span", {
            className: s,
            style: {
              width: a,
              height: a,
              display: "inline-block",
              borderRadius: "50%",
              overflow: "hidden",
            },
            children: (0, n.jsx)("canvas", {
              width: 34,
              height: 34,
              ref: l,
              style: {
                width: "100%",
                height: "100%",
                display: "block",
                imageRendering: "pixelated",
              },
            }),
          })
        );
      }
      function x(e) {
        let {
            size: t = 42,
            className: a,
            animate: r = !1,
            pyramid: d = !1,
            labels: h = !1,
            activeIndex: x = null,
          } = e,
          f = (0, l.kj)(o.X),
          g = i.useRef([]);
        i.useEffect(() => {
          if (!r)
            return void g.current.forEach((e, t) => {
              e && m(e, c[u[t]], 40 + 18 * t);
            });
          let e = 0,
            t = 0,
            a = () => {
              (t++,
                g.current.forEach((e, a) => {
                  e && m(e, c[u[a]], t + 18 * a);
                }),
                (e = requestAnimationFrame(a)));
            };
          return (
            (e = requestAnimationFrame(a)),
            () => cancelAnimationFrame(e)
          );
        }, [r]);
        let b = (e) =>
            (0, n.jsx)("span", {
              className: "ao-orb",
              style: {
                opacity: null == x || x === e ? 1 : 0.34,
                transform: x === e ? "scale(1.14)" : "scale(1)",
                transition:
                  "opacity .35s ease, transform .35s cubic-bezier(.34,1.56,.64,1)",
                width: t,
                height: t,
                display: "block",
                flex: "0 0 auto",
                borderRadius: "50%",
                overflow: "hidden",
                position: "relative",
              },
              children: (0, n.jsx)("canvas", {
                width: 34,
                height: 34,
                ref: (t) => {
                  g.current[e] = t;
                },
                style: {
                  width: "100%",
                  height: "100%",
                  display: "block",
                  imageRendering: "pixelated",
                },
              }),
            }),
          v = (e) =>
            h
              ? (0, n.jsxs)(
                  "span",
                  {
                    style: {
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                      gap: 7,
                      minWidth: 0,
                    },
                    children: [
                      b(e),
                      (0, n.jsx)("span", {
                        style: {
                          fontSize: 10.5,
                          lineHeight: 1,
                          fontWeight: 500,
                          letterSpacing: "-0.1px",
                          color: x === e ? "#fff" : "rgba(255,255,255,0.55)",
                          whiteSpace: "nowrap",
                          transition: "color .35s ease",
                        },
                        children: f(p[u[e]]),
                      }),
                    ],
                  },
                  u[e],
                )
              : (0, n.jsx)(
                  "span",
                  { style: { display: "contents" }, children: b(e) },
                  u[e],
                );
        return (0, n.jsxs)("div", {
          style: d
            ? void 0
            : {
                display: "flex",
                alignItems: "flex-start",
                gap: Math.round(t * (h ? 0.62 : 0.4)),
              },
          className: "jsx-d5de5728e1319cc8 " + (a || ""),
          children: [
            d
              ? (0, n.jsxs)("div", {
                  style: {
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    gap: Math.round(0.34 * t),
                  },
                  className: "jsx-d5de5728e1319cc8",
                  children: [
                    v(0),
                    (0, n.jsxs)("div", {
                      style: { display: "flex", gap: Math.round(0.4 * t) },
                      className: "jsx-d5de5728e1319cc8",
                      children: [v(1), v(2), v(3)],
                    }),
                  ],
                })
              : u.map((e, t) => v(t)),
            (0, n.jsx)(s(), {
              id: "d5de5728e1319cc8",
              children:
                '.ao-orb.jsx-d5de5728e1319cc8::after{content:"";position:absolute;inset:0;border-radius:50%;background:radial-gradient(circle at 31%25%,rgba(255,255,255,.22),transparent 26%),linear-gradient(90deg,transparent,rgba(255,255,255,.1),transparent);transform:translatex(-120%);animation:ao-shine 2.8s ease-in-out infinite;pointer-events:none;mix-blend-mode:screen}.ao-orb.jsx-d5de5728e1319cc8:nth-child(2)::after{animation-delay:.5s}.ao-orb.jsx-d5de5728e1319cc8:nth-child(3)::after{animation-delay:1s}.ao-orb.jsx-d5de5728e1319cc8:nth-child(4)::after{animation-delay:1.5s}@keyframes ao-shine{0%,45%{transform:translatex(-140%)}78%,100%{transform:translatex(140%)}}@media(prefers-reduced-motion:reduce){.ao-orb.jsx-d5de5728e1319cc8::after{animation:none}}',
            }),
          ],
        });
      }
      let f = {
        violet: {
          bright: "#9d56f5",
          deep: "#391768",
          face: "#0e0716",
          glow: "rgba(144,69,240,0.45)",
          tint: "#e1c8ff",
          desc: "tile.violet",
        },
        ice: {
          bright: "#22d3ee",
          deep: "#0d4c5c",
          face: "#05121a",
          glow: "rgba(34,211,238,0.40)",
          tint: "#c9f4fc",
          desc: "tile.ice",
        },
        emerald: {
          bright: "#34d67e",
          deep: "#14532d",
          face: "#05140c",
          glow: "rgba(52,214,126,0.38)",
          tint: "#c9f7db",
          desc: "tile.emerald",
        },
        amber: {
          bright: "#fbbf24",
          deep: "#6b3b06",
          face: "#17100a",
          glow: "rgba(251,191,36,0.36)",
          tint: "#fdeec2",
          desc: "tile.amber",
          sub: "tile.amberSub",
        },
      };
      function g(e) {
        let { className: t, animate: a = !1 } = e,
          r = (0, l.kj)(o.X),
          s = "ar" === (0, l.Ym)(),
          d = i.useRef([]);
        return (
          i.useEffect(() => {
            if (!a)
              return void d.current.forEach((e, t) => {
                e && m(e, c[u[t]], 40 + 18 * t);
              });
            let e = 0,
              t = 0,
              n = () => {
                (t++,
                  d.current.forEach((e, a) => {
                    e && m(e, c[u[a]], t + 18 * a);
                  }),
                  (e = requestAnimationFrame(n)));
              };
            return (
              (e = requestAnimationFrame(n)),
              () => cancelAnimationFrame(e)
            );
          }, [a]),
          (0, n.jsx)("div", {
            className: t,
            style: {
              display: "grid",
              gridTemplateColumns: "repeat(4, minmax(0, 1fr))",
              gap: 8,
              alignItems: "start",
            },
            children: u.map((e, t) => {
              let a = f[e];
              return (0, n.jsxs)(
                "div",
                {
                  style: { width: "100%", textAlign: "center", minWidth: 0 },
                  children: [
                    (0, n.jsxs)("div", {
                      style: { position: "relative", marginBottom: 13 },
                      children: [
                        (0, n.jsx)("div", {
                          style: {
                            width: "100%",
                            aspectRatio: "1 / 1",
                            borderRadius: "20%",
                            background: "linear-gradient(180deg, "
                              .concat(a.bright, " 0%, ")
                              .concat(a.deep, " 25%, ")
                              .concat(a.deep, " 75%, ")
                              .concat(a.bright, " 100%)"),
                            padding: 1.5,
                            display: "flex",
                          },
                          children: (0, n.jsx)("div", {
                            style: {
                              width: "100%",
                              height: "100%",
                              borderRadius: "19%",
                              backgroundColor: a.face,
                              boxShadow: "inset 0 0 14px 2px ".concat(a.glow),
                              display: "grid",
                              placeItems: "center",
                            },
                            children: (0, n.jsx)("canvas", {
                              width: 34,
                              height: 34,
                              ref: (e) => {
                                d.current[t] = e;
                              },
                              style: {
                                width: "50%",
                                height: "50%",
                                display: "block",
                                imageRendering: "pixelated",
                              },
                            }),
                          }),
                        }),
                        (0, n.jsx)("span", {
                          style: {
                            position: "absolute",
                            bottom: 0,
                            left: "50%",
                            transform: "translate(-50%, 50%)",
                            background: "linear-gradient(180deg, "
                              .concat(a.bright, " 0%, ")
                              .concat(a.deep, " 50%, ")
                              .concat(a.bright, " 100%)"),
                            padding: 1,
                            borderRadius: 100,
                            whiteSpace: "nowrap",
                            maxWidth: "100%",
                            display: "block",
                          },
                          children: (0, n.jsx)("span", {
                            style: {
                              display: "block",
                              backgroundColor: a.face,
                              borderRadius: 100,
                              padding: s ? "2px 6px" : "3.05px 6px 1.95px",
                            },
                            children: (0, n.jsx)("span", {
                              style: {
                                display: "block",
                                backgroundImage:
                                  "linear-gradient(180deg, #ffffff 0%, ".concat(
                                    a.tint,
                                    " 100%)",
                                  ),
                                WebkitBackgroundClip: "text",
                                backgroundClip: "text",
                                WebkitTextFillColor: "transparent",
                                color: "transparent",
                                fontSize: s ? 8 : 7,
                                fontWeight: 700,
                                letterSpacing: s ? 0 : "0.3px",
                                lineHeight: 1.15,
                                textTransform: "uppercase",
                              },
                              children: r(p[e]),
                            }),
                          }),
                        }),
                      ],
                    }),
                    (0, n.jsxs)("div", {
                      style: { minHeight: 38 },
                      children: [
                        (0, n.jsx)("p", {
                          style: {
                            margin: 0,
                            fontSize: 8.8,
                            fontWeight: 400,
                            lineHeight: 1.35,
                            color: "#98989f",
                          },
                          children: r(a.desc),
                        }),
                        a.sub &&
                          (0, n.jsx)("p", {
                            style: {
                              margin: "2px 0 0",
                              fontSize: 7.8,
                              fontWeight: 400,
                              lineHeight: 1.3,
                              color: "#6f6f78",
                            },
                            children: r(a.sub),
                          }),
                      ],
                    }),
                  ],
                },
                e,
              );
            }),
          })
        );
      }
    },
    83428: (e, t, a) => {
      "use strict";
      a.d(t, { b: () => i });
      var n = a(95155);
      let r = {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      };
      function s(e) {
        return e.replace(/[&<>"']/g, (e) => r[e]);
      }
      function i(e) {
        let { text: t, className: a, figureClassName: r, figureColor: i } = e;
        return (0, n.jsx)("span", {
          className: a,
          translate: "no",
          dangerouslySetInnerHTML: {
            __html: (function (e) {
              let t =
                  arguments.length > 1 && void 0 !== arguments[1]
                    ? arguments[1]
                    : {},
                a = [
                  t.className ? ' class="'.concat(s(t.className), '"') : "",
                  t.color ? ' style="color:'.concat(s(t.color), '"') : "",
                ].join("");
              return e
                .split(/(\d[\d.,]*\d|\d)/g)
                .map((e) =>
                  /\d/.test(e)
                    ? "<span".concat(a, ">").concat(s(e), "</span>")
                    : s(e),
                )
                .join("");
            })(t, { className: r, color: i }),
          },
        });
      }
    },
    84342: (e) => {
      e.exports = {
        root: "backdrop_root__Qrv8M",
        quiet: "backdrop_quiet__JJnvP",
        haloWash: "backdrop_haloWash__HEYA8",
        haloCore: "backdrop_haloCore__ide4l",
        vignette: "backdrop_vignette__c32h7",
        grain: "backdrop_grain__C18Ch",
        dust: "backdrop_dust__NuOmZ",
      };
    },
    85221: (e, t, a) => {
      "use strict";
      a.d(t, { I: () => n });
      let n = Array.from({ length: 16 }, (e, t) => {
        var a;
        let n = t + 1,
          r =
            (((a = n / 16) >= 0.19
              ? 24 + (130 * (1 - a)) / 0.81
              : 260 - (106 * a) / 0.19) /
              2366.2) *
            1e3;
        return {
          offset: -(439.5 - r),
          opacity: 1 / (17 - n),
          dash: 2 * r,
          gap: 500 - 2 * r,
        };
      });
    },
    86659: (e, t, a) => {
      "use strict";
      a.d(t, {
        P9: () => x,
        g2: () => p,
        ir: () => h,
        oH: () => u,
        y: () => f,
      });
      var n = a(95155),
        r = a(12115),
        s = a(64269),
        i = a(52973),
        l = a(1816),
        o = a(93059),
        c = a(60426),
        d = a.n(c);
      let u = {
          green: "var(--card-green, #03f59f)",
          red: "var(--card-red, #fb2a3a)",
          gold: "var(--card-gold, #fdd543)",
        },
        p = {
          buy: {
            glow: "0,184,98",
            rim: "4,239,148",
            beam: "rgba(5,250,159,0.2)",
            tone: u.green,
          },
          sell: {
            glow: "196,26,38",
            rim: "255,64,78",
            beam: "rgba(255,72,86,0.2)",
            tone: u.red,
          },
        },
        m = (() => {
          let e = 0x1352899,
            t = () =>
              (e = (1664525 * e + 0x3c6ef35f) % 0x100000000) / 0x100000000;
          return Array.from({ length: 110 }, () => {
            let e = t();
            return {
              x: 1.5 + 97 * t(),
              y: 2 + 96 * t(),
              size: e < 0.14 ? 2.3 : e < 0.5 ? 1.7 : 1.15,
              t: 2 + 3 * t(),
              dl: -(5 * t()),
              white: 0.18 > t(),
            };
          }).filter((e) => !(e.x > 22 && e.x < 78 && e.y > 3 && e.y < 23));
        })();
      function h(e) {
        let { sell: t, compact: a = !1, className: r, children: i } = e,
          l = p[t ? "sell" : "buy"];
        return (0, n.jsxs)("div", {
          "data-side": t ? "sell" : "buy",
          className: (0, s.cn)(
            "signal-card",
            d().card,
            "flex flex-col px-3 pb-7 sm:px-5 xl:h-full",
            r,
          ),
          style: {
            "--g": l.glow,
            "--rim": l.rim,
            ...(a ? { "--lit": "150px", "--beams": "104px" } : {}),
          },
          children: [
            (0, n.jsx)("span", { "aria-hidden": !0, className: d().glow }),
            (0, n.jsx)("span", { "aria-hidden": !0, className: d().grain }),
            (0, n.jsx)("span", { "aria-hidden": !0, className: d().foot }),
            (0, n.jsx)("span", {
              "aria-hidden": !0,
              "data-card-rim": "",
              className: d().rim,
            }),
            (0, n.jsx)("svg", {
              "aria-hidden": !0,
              className: d().beams,
              viewBox: "0 0 100 30",
              preserveAspectRatio: "none",
              children: (0, n.jsxs)("g", {
                fill: l.beam,
                children: [
                  (0, n.jsx)("polygon", { points: "0,0 9.7,0 0,19" }),
                  (0, n.jsx)("polygon", { points: "90.3,0 100,0 100,19" }),
                  !a &&
                    (0, n.jsxs)(n.Fragment, {
                      children: [
                        (0, n.jsx)("polygon", {
                          points: "20,0 25.5,0 12.5,25.3 12.5,14.8",
                        }),
                        (0, n.jsx)("polygon", {
                          points: "74.5,0 80,0 87.5,14.8 87.5,25.3",
                        }),
                      ],
                    }),
                ],
              }),
            }),
            (0, n.jsx)("div", {
              "aria-hidden": !0,
              "data-card-stars": !0,
              className: d().stars,
              children: m.map((e, t) =>
                (0, n.jsx)(
                  "span",
                  {
                    className: d().star,
                    style: {
                      left: "".concat(e.x, "%"),
                      top: "".concat(e.y, "%"),
                      width: e.size,
                      height: e.size,
                      background: e.white ? "#ffffff" : l.tone,
                      boxShadow:
                        e.size > 2
                          ? "0 0 5px ".concat(
                              e.white ? "rgba(255,255,255,0.55)" : l.tone,
                            )
                          : void 0,
                      "--t": "".concat(e.t, "s"),
                      "--dl": "".concat(e.dl, "s"),
                    },
                  },
                  t,
                ),
              ),
            }),
            i,
          ],
        });
      }
      function x(e) {
        let { pair: t, sell: a, poi: s, tag: c, compact: d = !1 } = e,
          u = p[a ? "sell" : "buy"],
          [m, h] = r.useState(!1),
          x = (0, l.kj)(o.Q),
          f = (0, n.jsxs)(n.Fragment, {
            children: [
              t.replace("/", ""),
              (0, n.jsx)("span", {
                className: d ? "ms-2" : "ms-3",
                style: { color: u.tone },
                children: x(a ? "hero.sell" : "hero.buy"),
              }),
            ],
          }),
          g = (0, n.jsxs)(n.Fragment, {
            children: [
              (0, n.jsx)("span", {
                "aria-hidden": !0,
                className: "h-1.5 w-1.5 shrink-0 rounded-full",
                style: { background: u.tone },
              }),
              x("hero.live"),
              c,
            ],
          }),
          b = s && !s.institutional ? s.label : null;
        return d
          ? (0, n.jsxs)("div", {
              className: "relative flex items-center gap-3 pt-4",
              children: [
                (0, n.jsx)("img", {
                  src: a ? "/bear.svg" : "/bull.svg",
                  alt: "",
                  "aria-hidden": !0,
                  draggable: !1,
                  onLoad: () => h(!0),
                  className:
                    "pointer-events-none absolute -end-[18px] top-1/2 w-[150px] -translate-y-1/2 transition-opacity duration-300 rtl:-scale-x-100 sm:w-[190px]",
                  style: {
                    opacity: 0.3 * !!m,
                    maskImage:
                      "linear-gradient(90deg, transparent 0%, #000 38%), linear-gradient(180deg, #000 48%, transparent 92%)",
                    WebkitMaskImage:
                      "linear-gradient(90deg, transparent 0%, #000 38%), linear-gradient(180deg, #000 48%, transparent 92%)",
                    maskComposite: "intersect",
                    WebkitMaskComposite: "source-in",
                  },
                }),
                (0, n.jsx)(i.o, {
                  symbol: t,
                  size: 44,
                  className:
                    "relative shrink-0 drop-shadow-[0_6px_14px_rgba(0,0,0,0.35)]",
                }),
                (0, n.jsxs)("div", {
                  className: "relative min-w-0",
                  children: [
                    (0, n.jsx)("h2", {
                      className:
                        "truncate text-[21px] font-bold uppercase leading-none tracking-[-0.2px] text-white",
                      children: f,
                    }),
                    (0, n.jsx)("div", {
                      className:
                        "mt-2 flex items-center gap-2 text-[10.5px] font-semibold uppercase tracking-[0.22em] text-[#d0d6d4] rtl:tracking-normal",
                      children: g,
                    }),
                    b &&
                      (0, n.jsx)("div", {
                        className:
                          "mt-1.5 text-[10px] font-semibold uppercase tracking-[0.12em] text-[#8a8a92] rtl:tracking-normal",
                        children: b,
                      }),
                  ],
                }),
              ],
            })
          : (0, n.jsxs)("div", {
              "data-card-hero": "",
              className:
                "relative flex flex-col items-center px-2 pt-6 text-center",
              children: [
                (0, n.jsx)("img", {
                  src: a ? "/bear.svg" : "/bull.svg",
                  alt: "",
                  "aria-hidden": !0,
                  draggable: !1,
                  onLoad: () => h(!0),
                  className:
                    "pointer-events-none absolute -end-[26px] top-1/2 w-[210px] -translate-y-1/2 transition-opacity duration-300 rtl:-scale-x-100 sm:w-[300px] xl:-end-[54px] xl:w-[340px]",
                  style: {
                    opacity: 0.32 * !!m,
                    maskImage:
                      "linear-gradient(90deg, transparent 0%, #000 38%), linear-gradient(180deg, #000 48%, transparent 92%)",
                    WebkitMaskImage:
                      "linear-gradient(90deg, transparent 0%, #000 38%), linear-gradient(180deg, #000 48%, transparent 92%)",
                    maskComposite: "intersect",
                    WebkitMaskComposite: "source-in",
                  },
                }),
                (0, n.jsx)(i.o, {
                  symbol: t,
                  size: 58,
                  className:
                    "relative drop-shadow-[0_8px_18px_rgba(0,0,0,0.35)]",
                }),
                (0, n.jsx)("h2", {
                  className:
                    "relative mt-4 text-[27px] font-bold uppercase leading-none tracking-[-0.2px] text-white",
                  children: f,
                }),
                (0, n.jsx)("div", {
                  className:
                    "relative mt-3 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.26em] text-[#d0d6d4] rtl:tracking-normal",
                  children: g,
                }),
                b &&
                  (0, n.jsx)("div", {
                    className:
                      "relative mt-2 text-[10px] font-semibold uppercase tracking-[0.12em] text-[#8a8a92] rtl:tracking-normal",
                    children: b,
                  }),
              ],
            });
      }
      function f(e) {
        let { onClick: t } = e,
          a = (0, l.kj)(o.Q);
        return (0, n.jsxs)("button", {
          type: "button",
          onClick: t,
          className:
            "flex h-12 w-full items-center justify-center gap-2.5 rounded-full text-[15px] font-semibold text-white transition-[filter,transform] hover:brightness-110 active:scale-[0.985]",
          style: { background: "#ef4444" },
          children: [
            (0, n.jsxs)("svg", {
              viewBox: "0 0 24 24",
              className: "h-[18px] w-[18px]",
              fill: "none",
              stroke: "currentColor",
              strokeWidth: 2.4,
              strokeLinecap: "round",
              strokeLinejoin: "round",
              "aria-hidden": !0,
              children: [
                (0, n.jsx)("path", { d: "M18 6L6 18" }),
                (0, n.jsx)("path", { d: "M6 6l12 12" }),
              ],
            }),
            a("hero.close"),
          ],
        });
      }
    },
    90124: (e, t, a) => {
      "use strict";
      a.d(t, { Lp: () => f, ph: () => g, xA: () => y });
      var n = a(95155),
        r = a(12115),
        s = a(83428),
        i = a(34486),
        l = a(71408),
        o = a(94709),
        c = a(62020),
        d = a(90062),
        u = a(64269),
        p = a(60418),
        m = a(1816),
        h = a(93059),
        x = a(75748);
      function f(e, t) {
        let a = d.Nl.find((t) => t.id === e.id);
        return "en" !== t && a && e.name === a.name
          ? (0, p.Tl)(x.X, t, "agent.".concat(e.id))
          : e.name;
      }
      function g() {
        return (0, n.jsx)("span", {
          className:
            "shrink-0 rounded-[4px] px-[5px] py-[2px] text-[8.5px] font-semibold uppercase leading-none tracking-[0.13em]",
          style: {
            background:
              "linear-gradient(180deg,#ffdf6b 0%,#ffcc00 45%,#dda600 100%)",
            color: "#151004",
            boxShadow: "inset 0 1px 0 rgba(255,255,255,0.38)",
          },
          children: "PRO",
        });
      }
      let b = (0, u.cn)(
        "bg-[linear-gradient(to_right,hsl(var(--muted-foreground))_40%,hsl(var(--foreground))_60%,hsl(var(--muted-foreground))_80%)]",
        "bg-[length:200%_auto] bg-clip-text text-transparent animate-[shimmer_4s_infinite_linear]",
      );
      function v() {
        return (0, n.jsx)("svg", {
          viewBox: "0 0 24 24",
          fill: "none",
          stroke: "currentColor",
          strokeWidth: "2.4",
          className: "h-3 w-3",
          children: (0, n.jsx)(i.P.path, {
            d: "M20 6L9 17l-5-5",
            strokeLinecap: "round",
            strokeLinejoin: "round",
            initial: { pathLength: 0, opacity: 0 },
            animate: { pathLength: 1, opacity: 1 },
            transition: { duration: 0.45, ease: "easeOut" },
          }),
        });
      }
      function y(e) {
        let {
            detail: t = "",
            scanning: a = !1,
            agentIdx: p = 0,
            agentOrder: x = [],
            agents: y = d.Nl,
            proBadgeFor: w,
            hideCompleted: j = !1,
            maxRows: k,
            typeMs: N = 18,
            voice: _ = !1,
          } = e,
          M = (function (e) {
            let t =
                arguments.length > 1 && void 0 !== arguments[1]
                  ? arguments[1]
                  : 18,
              [a, n] = r.useState("");
            return (
              r.useEffect(() => {
                if ((n(""), !e)) return;
                let a = 0,
                  r = setInterval(() => {
                    ((a += 1),
                      n(e.slice(0, a)),
                      a >= e.length && clearInterval(r));
                  }, t);
                return () => clearInterval(r);
              }, [e, t]),
              a
            );
          })(t, N),
          R = (0, m.kj)(h.Q),
          C = (0, m.Ym)(),
          S = x.length ? x : y.map((e, t) => t),
          L = S.indexOf(p),
          P = S.map((e, t) => ({
            gi: e,
            state: t < L ? "done" : t === L ? "active" : "queued",
          })),
          A = { active: 0, queued: 1, done: 2 },
          F = [...P]
            .filter((e) => !(j && "done" === e.state))
            .filter((e) => !(_ && "queued" === e.state))
            .sort(
              (e, t) =>
                A[e.state] - A[t.state] ||
                (_ ? S.indexOf(t.gi) - S.indexOf(e.gi) : 0),
            )
            .slice(0, k && k > 0 ? k : void 0),
          E = [0.5, 0.32, 0.22, 0.15];
        return (0, n.jsxs)("div", {
          className: (0, u.cn)(
            "flex h-full flex-col p-0",
            !_ && "card-surface signal-card",
          ),
          children: [
            (0, n.jsxs)("div", {
              className: (0, u.cn)(
                "px-5 pb-[18px] pt-[18px]",
                _ && "pt-1 text-center",
              ),
              children: [
                (0, n.jsx)("h2", {
                  className: (0, u.cn)(
                    "text-[19px] font-normal leading-[1.15] tracking-[-1px] text-white rtl:tracking-normal",
                    _ && "text-[21px]",
                  ),
                  children:
                    "ar" === C
                      ? (0, n.jsx)("span", {
                          className: b,
                          children: R("panel.title"),
                        })
                      : (0, n.jsx)(c.i, { text: R("panel.title"), orb: !1 }),
                }),
                (0, n.jsx)("p", {
                  className:
                    "mt-1.5 text-[13px] font-light leading-[1.45] tracking-[-0.2px] text-[#c9c9c9] rtl:tracking-normal",
                  children: R("panel.desc"),
                }),
              ],
            }),
            (0, n.jsx)("div", {
              className: "h-px",
              style: {
                background: "rgba(var(--ov-rgb, 255,255,255),0.12)",
                WebkitMaskImage:
                  "linear-gradient(to right, transparent, #000 8%, #000 92%, transparent)",
                maskImage:
                  "linear-gradient(to right, transparent, #000 8%, #000 92%, transparent)",
              },
            }),
            (0, n.jsx)("div", {
              className: "flex-1 space-y-1.5 overflow-y-auto px-3 py-3",
              children: F.map((e, t) => {
                let { gi: r, state: c } = e,
                  d = y[r];
                if (!d) return null;
                let p = "active" === c;
                return (0, n.jsxs)(
                  i.P.div,
                  {
                    layout: !0,
                    initial: { opacity: 0, y: 10 },
                    animate: {
                      opacity:
                        _ && "done" === c
                          ? E[Math.min(E.length - 1, Math.max(0, t - 1))]
                          : 1,
                      y: 0,
                    },
                    transition: {
                      layout: { type: "spring", stiffness: 320, damping: 32 },
                      opacity: {
                        duration: _ ? 0.7 : 0.35,
                        delay: _ ? 0 : 0.05 * t,
                      },
                      y: { duration: 0.35, delay: 0.05 * t, ease: "easeOut" },
                    },
                    className:
                      "relative isolate overflow-hidden rounded-xl p-[1.5px] [transform:translateZ(0)]",
                    children: [
                      p &&
                        (0, n.jsx)("span", {
                          className:
                            "pointer-events-none absolute left-1/2 top-1/2 z-0 aspect-square w-[145%] -translate-x-1/2 -translate-y-1/2",
                          children: (0, n.jsx)("span", {
                            className:
                              "block h-full w-full animate-[spin_3s_linear_infinite] rounded-full",
                            style: {
                              backgroundImage: (function (e) {
                                let { deep: t, bright: a } = e;
                                return "conic-gradient(from 0deg, transparent 0deg, "
                                  .concat(t, " 40deg, ")
                                  .concat(a, " 90deg, ")
                                  .concat(
                                    t,
                                    " 140deg, transparent 190deg, transparent 360deg)",
                                  );
                              })(d.accent),
                            },
                          }),
                        }),
                      (0, n.jsxs)("div", {
                        className: (0, u.cn)(
                          "relative z-10 flex items-start gap-3.5 rounded-[10.5px] bg-background px-3.5 transition-colors duration-500 [transform:translateZ(0)]",
                          p ? "py-3.5" : "py-3",
                        ),
                        children: [
                          (0, n.jsx)(o.H, {
                            id: d.id,
                            orb: d.key,
                            size: 46,
                            active: p,
                            className: (0, u.cn)(
                              "-my-1",
                              "queued" === c && "opacity-40",
                            ),
                          }),
                          (0, n.jsxs)("div", {
                            className: "min-w-0 flex-1",
                            children: [
                              (0, n.jsxs)("div", {
                                className: "flex items-center gap-2",
                                children: [
                                  (0, n.jsx)("span", {
                                    className: (0, u.cn)(
                                      "truncate text-[14px] font-normal leading-[1.2] tracking-[-0.5px] rtl:tracking-normal",
                                      p
                                        ? b
                                        : "queued" === c
                                          ? "text-white/30"
                                          : "text-[#d0d0d0]",
                                    ),
                                    children: f(d, C),
                                  }),
                                  w === d.id && (0, n.jsx)(g, {}),
                                ],
                              }),
                              (0, n.jsx)("div", {
                                className:
                                  "mt-1 text-[12.5px] font-light leading-[1.45] tracking-[-0.3px]",
                                children: (0, n.jsx)(l.N, {
                                  mode: "wait",
                                  initial: !1,
                                  children:
                                    "done" === c
                                      ? (0, n.jsxs)(
                                          i.P.span,
                                          {
                                            initial: { opacity: 0 },
                                            animate: { opacity: 1 },
                                            exit: { opacity: 0 },
                                            transition: { duration: 0.25 },
                                            className:
                                              "inline-flex items-center gap-1.5 text-bull/75",
                                            children: [
                                              (0, n.jsx)(v, {}),
                                              R("panel.completed"),
                                            ],
                                          },
                                          "done",
                                        )
                                      : "queued" === c
                                        ? (0, n.jsx)(
                                            i.P.span,
                                            {
                                              initial: { opacity: 0 },
                                              animate: { opacity: 1 },
                                              exit: { opacity: 0 },
                                              transition: { duration: 0.25 },
                                              className: "text-white/25",
                                              children: R("panel.queued"),
                                            },
                                            "queued",
                                          )
                                        : (0, n.jsxs)(
                                            i.P.span,
                                            {
                                              initial: { opacity: 0 },
                                              animate: { opacity: 1 },
                                              exit: { opacity: 0 },
                                              transition: { duration: 0.25 },
                                              className: "text-[#c9c9c9]",
                                              dir: "auto",
                                              children: [
                                                (0, n.jsx)(s.b, {
                                                  text: M,
                                                  className: a
                                                    ? "italic text-white/40"
                                                    : void 0,
                                                  figureClassName:
                                                    "font-normal text-gold/90",
                                                }),
                                                (0, n.jsx)(i.P.span, {
                                                  "aria-hidden": !0,
                                                  className:
                                                    "ms-[2px] inline-block h-[0.9em] w-[1.5px] translate-y-[2px] rounded-full bg-gold/80 align-baseline",
                                                  animate: {
                                                    opacity: [1, 0.08, 1],
                                                  },
                                                  transition: {
                                                    duration: 0.85,
                                                    repeat: 1 / 0,
                                                    ease: "easeInOut",
                                                  },
                                                }),
                                              ],
                                            },
                                            "active",
                                          ),
                                }),
                              }),
                            ],
                          }),
                        ],
                      }),
                    ],
                  },
                  r,
                );
              }),
            }),
            !_ &&
              (0, n.jsx)("div", {
                className: "h-px",
                style: {
                  background: "rgba(var(--ov-rgb, 255,255,255),0.12)",
                  WebkitMaskImage:
                    "linear-gradient(to right, transparent, #000 8%, #000 92%, transparent)",
                  maskImage:
                    "linear-gradient(to right, transparent, #000 8%, #000 92%, transparent)",
                },
              }),
            !_ &&
              (0, n.jsx)("div", {
                className: "flex items-center px-5 py-[17px]",
                children: (0, n.jsx)("span", {
                  className: (0, u.cn)(
                    "text-[14px] font-normal tracking-[-0.4px] rtl:tracking-normal",
                    b,
                  ),
                  children: R("panel.thinking"),
                }),
              }),
          ],
        });
      }
    },
    94709: (e, t, a) => {
      "use strict";
      a.d(t, { H: () => o });
      var n = a(95155),
        r = a(12115),
        s = a(83304),
        i = a(64269);
      let l = {
        liquidity: {
          c1: "#0e7490",
          c2: "#0891b2",
          c3: "#22d3ee",
          c4: "#67e8f9",
          ambient: "#083344",
          data: "#0e7490",
          track: "#04161d",
          arc: "#22d3ee",
          inner: "#06b6d4",
        },
        structure: {
          c1: "#15803d",
          c2: "#16a34a",
          c3: "#22c55e",
          c4: "#86efac",
          ambient: "#0a2e14",
          data: "#15803d",
          track: "#04150a",
          arc: "#4ade80",
          inner: "#22c55e",
        },
        fvgob: {
          c1: "#5b21b6",
          c2: "#6d28d9",
          c3: "#8b5cf6",
          c4: "#c4b5fd",
          ambient: "#2e1065",
          data: "#5b21b6",
          track: "#100823",
          arc: "#a78bfa",
          inner: "#8b5cf6",
        },
        pd: {
          c1: "#9d174d",
          c2: "#be185d",
          c3: "#ec4899",
          c4: "#f9a8d4",
          ambient: "#500724",
          data: "#9d174d",
          track: "#1c0410",
          arc: "#f472b6",
          inner: "#ec4899",
        },
        signal: {
          c1: "#b45309",
          c2: "#d97706",
          c3: "#f59e0b",
          c4: "#fde68a",
          ambient: "#451a03",
          data: "#b45309",
          track: "#180d02",
          arc: "#fbbf24",
          inner: "#f59e0b",
        },
      };
      function o(e) {
        var t;
        let { id: a, orb: o, size: c = 40, active: d = !1, className: u } = e,
          p = null != (t = l[a]) ? t : l.signal,
          m = r.useId().replace(/[^a-zA-Z0-9]/g, "");
        return (0, n.jsxs)("span", {
          className: (0, i.cn)("exu-hud relative block shrink-0", u),
          "data-live": d ? "1" : "0",
          style: {
            width: c,
            height: c,
            "--hud-1": p.c1,
            "--hud-2": p.c2,
            "--hud-3": p.c3,
            "--hud-4": p.c4,
          },
          "aria-hidden": !0,
          children: [
            (0, n.jsxs)("svg", {
              viewBox: "0 0 350 350",
              className: "absolute inset-0 h-full w-full",
              children: [
                (0, n.jsxs)("defs", {
                  children: [
                    (0, n.jsxs)("filter", {
                      id: "gs-".concat(m),
                      x: "-20%",
                      y: "-20%",
                      width: "140%",
                      height: "140%",
                      children: [
                        (0, n.jsx)("feGaussianBlur", {
                          stdDeviation: "3.5",
                          result: "blur",
                        }),
                        (0, n.jsx)("feComposite", {
                          in: "SourceGraphic",
                          in2: "blur",
                          operator: "over",
                        }),
                      ],
                    }),
                    (0, n.jsxs)("filter", {
                      id: "gl-".concat(m),
                      x: "-20%",
                      y: "-20%",
                      width: "140%",
                      height: "140%",
                      children: [
                        (0, n.jsx)("feGaussianBlur", {
                          stdDeviation: "1.5",
                          result: "blur",
                        }),
                        (0, n.jsx)("feComposite", {
                          in: "SourceGraphic",
                          in2: "blur",
                          operator: "over",
                        }),
                      ],
                    }),
                  ],
                }),
                (0, n.jsx)("circle", {
                  className: "hud-spin-slow",
                  cx: "175",
                  cy: "175",
                  r: "165",
                  stroke: p.ambient,
                  strokeWidth: "1",
                  fill: "none",
                  strokeDasharray: "1 8",
                }),
                (0, n.jsx)("circle", {
                  className: "hud-spin-rev hud-flow",
                  cx: "175",
                  cy: "175",
                  r: "145",
                  stroke: p.data,
                  strokeWidth: "2.5",
                  fill: "none",
                  strokeDasharray: "150 50 250 111",
                  filter: "url(#gl-".concat(m, ")"),
                }),
                (0, n.jsx)("circle", {
                  cx: "175",
                  cy: "175",
                  r: "120",
                  stroke: p.track,
                  strokeWidth: "12",
                  fill: "none",
                }),
                (0, n.jsxs)("g", {
                  className: "hud-spin-mech",
                  filter: "url(#gs-".concat(m, ")"),
                  children: [
                    (0, n.jsx)("circle", {
                      cx: "175",
                      cy: "175",
                      r: "120",
                      stroke: p.arc,
                      strokeWidth: "12",
                      fill: "none",
                      strokeDasharray: "210 543",
                      strokeDashoffset: "-380",
                      strokeLinecap: "butt",
                    }),
                    (0, n.jsx)("circle", {
                      cx: "175",
                      cy: "175",
                      r: "120",
                      stroke: p.arc,
                      strokeWidth: "12",
                      fill: "none",
                      strokeDasharray: "160 593",
                      strokeDashoffset: "-50",
                      strokeLinecap: "butt",
                    }),
                  ],
                }),
                (0, n.jsx)("circle", {
                  className: "hud-spin-slow hud-flow",
                  cx: "175",
                  cy: "175",
                  r: "95",
                  stroke: p.inner,
                  strokeWidth: "1.5",
                  fill: "none",
                  strokeDasharray: "100 150 250 96",
                  filter: "url(#gl-".concat(m, ")"),
                }),
              ],
            }),
            (0, n.jsx)("span", {
              className:
                "absolute left-1/2 top-1/2 flex -translate-x-1/2 -translate-y-1/2",
              children: (0, n.jsx)(s.hF, {
                k: o,
                size: Math.round(0.44 * c),
                animate: d,
              }),
            }),
          ],
        });
      }
    },
    94873: (e) => {
      e.exports = {
        dot: "mono_dot__cYTGC",
        "mono-ping": "mono_mono-ping__MXkX_",
        rise: "mono_rise__sPgdu",
        "mono-rise": "mono_mono-rise__AH3nd",
        shimmer: "mono_shimmer__lxgKv",
        "mono-shimmer": "mono_mono-shimmer__ze2uY",
      };
    },
  },
]);
