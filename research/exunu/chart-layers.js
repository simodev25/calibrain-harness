"use strict";
(self.webpackChunk_N_E = self.webpackChunk_N_E || []).push([
  [4894],
  {
    11959: (e, t, l) => {
      l.d(t, { ae: () => r, rn: () => n, yv: () => o });
      let i = (e, t, l) => (e < t ? t : e > l ? l : e);
      function n(e) {
        return -(Math.cos(Math.PI * e) - 1) / 2;
      }
      function r(e, t, l, n) {
        let r =
            arguments.length > 4 && void 0 !== arguments[4]
              ? arguments[4]
              : Math.random,
          o = Math.hypot(t.x - e.x, t.y - e.y),
          a = n ? 0 : (0.5 > r() ? -1 : 1) * Math.min(48, 0.16 * o);
        return {
          from: e,
          to: t,
          start: l,
          dur: n ? i(220 + 1.3 * o, 260, 1300) : i(200 + 1.1 * o, 240, 1500),
          bend: a,
          drag: n,
        };
      }
      function o(e, t) {
        let l = e.dur <= 0 ? 1 : (t - e.start) / e.dur;
        if (l >= 1) return { p: { x: e.to.x, y: e.to.y }, done: !0 };
        let r = i(l, 0, 1),
          o = e.drag
            ? n(r)
            : r < 0.5
              ? 4 * r * r * r
              : 1 - Math.pow(-2 * r + 2, 3) / 2,
          a = e.to.x - e.from.x,
          s = e.to.y - e.from.y,
          c = Math.hypot(a, s) || 1,
          h = (e.from.x + e.to.x) / 2 + (-s / c) * e.bend,
          u = (e.from.y + e.to.y) / 2 + (a / c) * e.bend,
          d = 1 - o,
          f = d * d * e.from.x + 2 * d * o * h + o * o * e.to.x,
          m = d * d * e.from.y + 2 * d * o * u + o * o * e.to.y;
        if (!e.drag) {
          let e = 0.7 * Math.sin(Math.PI * r);
          ((f += e * Math.sin(41 * r)), (m += e * Math.cos(37 * r)));
        }
        return { p: { x: f, y: m }, done: !1 };
      }
    },
    18295: (e, t, l) => {
      l.d(t, { D1: () => b });
      var i = l(13786),
        n = l(20955),
        r = l(57047);
      let o = { asia: "ASIA", london: "LONDON", newyork: "NEW YORK" },
        a = r.Wj.idleFill,
        s = r.Wj.idleInk,
        c = r.Wj.liveTrack,
        h = r.Wj.liveFill,
        u = r.Wj.liveOnFill,
        d = r.Wj.liveAhead,
        f = new Intl.DateTimeFormat("en-US", {
          timeZone: "America/New_York",
          hour: "2-digit",
          minute: "2-digit",
          hour12: !1,
        });
      class m {
        draw(e) {
          let t = (0, r.gG)();
          ((a = t.idleFill),
            (s = t.idleInk),
            (c = t.liveTrack),
            (h = t.liveFill),
            (u = t.liveOnFill),
            (d = t.liveAhead));
          try {
            this.paint(e);
          } catch (e) {}
        }
        paint(e) {
          var t, l, r;
          let m = this.p.chart,
            p = this.p.series;
          if (!m || !p) return;
          let b = m.timeScale(),
            g = p.data();
          if (g.length < 2) return;
          let x = (function (e) {
              let t = 1 / 0;
              for (let l = Math.max(1, e.length - 40); l < e.length; l++) {
                let i = e[l].time - e[l - 1].time;
                i > 0 && i < t && (t = i);
              }
              return Number.isFinite(t) ? t : 900;
            })(g),
            y = g[g.length - 1].time,
            v = (function (e) {
              let t = {};
              for (let l of f.formatToParts(new Date(e))) t[l.type] = l.value;
              return {
                hour: (parseInt(t.hour, 10) || 0) % 24,
                minute: parseInt(t.minute, 10) || 0,
              };
            })(1e3 * y),
            w = y - (3600 * v.hour + 60 * v.minute),
            T = b.timeToCoordinate(g[g.length - 1].time);
          if (null == T) return;
          let M = b.options().barSpacing,
            S = b.getVisibleLogicalRange(),
            k = Math.max(
              0,
              Math.floor(null != (t = null == S ? void 0 : S.from) ? t : 0),
            ),
            C = Math.min(
              g.length - 1,
              Math.ceil(
                null != (l = null == S ? void 0 : S.to) ? l : g.length - 1,
              ),
            );
          if (C <= k) return;
          let P = g[k].time,
            z = g[C].time,
            B = Math.floor((P - w) / 86400) - 1,
            I = Math.ceil((z - w) / 86400) + 1,
            F = [];
          for (let e = B; e <= I; e++)
            for (let t of i.oW) F.push(w + 86400 * e + 3600 * t);
          if ((F.sort((e, t) => e - t), F.length < 2)) return;
          let W = null != (r = this.p.nowSec) ? r : Date.now() / 1e3,
            A = this.p.marketOpen
              ? F.findIndex(
                  (e, t) => t < F.length - 1 && W >= e && W < F[t + 1],
                )
              : -1;
          e.useBitmapCoordinateSpace((e) => {
            let t = e.context,
              l = e.horizontalPixelRatio,
              r = e.verticalPixelRatio,
              f = e.bitmapSize.height,
              m = e.bitmapSize.width,
              p = m / l,
              b = Math.round((p <= 700 ? 9 : 11) * r),
              g = Math.round(2 * l),
              v = Math.round(f - 4 * r),
              S = v - b;
            if (S < 0) return;
            let k = (e) => (T + ((e - y) / x) * M) * l - (M * l) / 2;
            (t.save(), (t.font = (0, n.Cl)(r, 600, p)));
            try {
              t.letterSpacing = "".concat(0.5 * r, "px");
            } catch (e) {}
            ((t.textAlign = "center"), (t.textBaseline = "middle"));
            let C = (e, l) => {
              let i = Math.min(g, (l - e) / 2);
              (t.beginPath(),
                t.moveTo(e + i, S),
                t.lineTo(l - i, S),
                t.quadraticCurveTo(l, S, l, S + i),
                t.lineTo(l, v - i),
                t.quadraticCurveTo(l, v, l - i, v),
                t.lineTo(e + i, v),
                t.quadraticCurveTo(e, v, e, v - i),
                t.lineTo(e, S + i),
                t.quadraticCurveTo(e, S, e + i, S),
                t.closePath());
            };
            for (let e = 0; e < F.length - 1; e++) {
              let n = F[e],
                r = F[e + 1],
                f = k(n) + 1,
                p = k(r) - 1;
              if (p < -2 || f > m + 2 || p - f < 2) continue;
              let b = (0, i.rt)(((((n - w) / 3600) % 24) + 24) % 24),
                g = e === A,
                x = o[b],
                y = (f + p) / 2,
                T = p - f > t.measureText(x).width + 10 * l;
              if ((C(f, p), (t.fillStyle = g ? c : a), t.fill(), !g)) {
                T && ((t.fillStyle = s), t.fillText(x, y, (S + v) / 2));
                continue;
              }
              let M = Math.max(f, Math.min(p, k(W)));
              if (
                (t.save(),
                C(f, p),
                t.clip(),
                (t.fillStyle = h),
                t.fillRect(f, S, M - f, v - S),
                t.restore(),
                T)
              )
                for (let e of [
                  { a: f, b: M, ink: u },
                  { a: M, b: p, ink: d },
                ])
                  e.b - e.a < 0.5 ||
                    (t.save(),
                    t.beginPath(),
                    t.rect(e.a, S, e.b - e.a, v - S),
                    t.clip(),
                    (t.fillStyle = e.ink),
                    t.fillText(x, y, (S + v) / 2),
                    t.restore());
            }
            t.restore();
          });
        }
        constructor(e) {
          this.p = e;
        }
      }
      class p {
        zOrder() {
          return "top";
        }
        renderer() {
          return this._renderer;
        }
        constructor(e) {
          this._renderer = new m(e);
        }
      }
      class b {
        setMarketOpen(e) {
          this.marketOpen = e;
        }
        setNow(e) {
          this.nowSec = e;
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
        constructor() {
          ((this.series = null),
            (this.chart = null),
            (this.marketOpen = !0),
            (this.nowSec = null),
            (this.view = new p(this)));
        }
      }
    },
    20955: (e, t, l) => {
      l.d(t, { Cl: () => s, Js: () => r, t3: () => o, tT: () => a });
      let i = "Inter, ui-sans-serif, system-ui, sans-serif",
        n = null;
      function r() {
        if (n) return n;
        if ("undefined" == typeof document) return i;
        let e = getComputedStyle(document.documentElement)
          .getPropertyValue("--font-sans")
          .trim();
        return e ? (n = "".concat(e, ", ").concat(i)) : i;
      }
      let o = 8.5;
      function a(e) {
        return Math.max(0.6, Math.min(1, e / 640));
      }
      function s() {
        let e =
            arguments.length > 0 && void 0 !== arguments[0] ? arguments[0] : 1,
          t =
            arguments.length > 1 && void 0 !== arguments[1]
              ? arguments[1]
              : 700,
          l = arguments.length > 2 ? arguments[2] : void 0,
          i = o * (null == l ? 1 : a(l));
        return ""
          .concat(t, " ")
          .concat(i * e, "px ")
          .concat(r());
      }
    },
    27330: (e, t, l) => {
      l.d(t, { NH: () => u, Pi: () => s, st: () => a, v0: () => o });
      var i = l(82280),
        n = l(57047);
      function r(e) {
        let t = e.data();
        if (t.length < 2) return 0;
        let l = Number(t[t.length - 2].time),
          i = Number(t[t.length - 1].time);
        return i - l > 0 ? i - l : 0;
      }
      function o(e, t, l) {
        let i = e.timeScale();
        if (!t.data().length) {
          let e = i.timeToCoordinate(l);
          return null == e ? null : e;
        }
        let n = a(t, l);
        return null == n
          ? null
          : (function (e, t) {
              if (!Number.isFinite(t)) return null;
              let l = Math.floor(t),
                i = e.logicalToCoordinate(l);
              if (null == i) return null;
              let n = t - l;
              if (0 === n) return i;
              let r = e.logicalToCoordinate(l + 1);
              return null == r ? null : i + (r - i) * n;
            })(i, n);
      }
      function a(e, t) {
        let l,
          i = e.data();
        if (!i.length) return null;
        let n = i.length,
          o = Number(i[0].time),
          a = Number(i[n - 1].time),
          s = r(e) || 60;
        if (t <= o) l = (t - o) / s;
        else if (t >= a) l = n - 1 + (t - a) / s;
        else {
          let e = 0,
            r = n - 1;
          for (; e < r;) {
            let l = (e + r + 1) >> 1;
            Number(i[l].time) <= t ? (e = l) : (r = l - 1);
          }
          let o = Number(i[e].time),
            a = e + 1 < n ? Number(i[e + 1].time) : o + s;
          l = e + (a > o ? (t - o) / (a - o) : 0);
        }
        return l;
      }
      function s(e, t, l) {
        let i = e.timeScale(),
          n = t.data();
        if (!n.length) {
          let e = i.coordinateToTime(l);
          return null == e ? null : Number(e);
        }
        let o = i.coordinateToLogical(l);
        if (null == o) return null;
        let a = n.length,
          s = r(t) || 60;
        if (o <= 0) return Number(n[0].time) + o * s;
        if (o >= a - 1) return Number(n[a - 1].time) + (o - (a - 1)) * s;
        let c = Math.floor(o),
          h = Number(n[c].time),
          u = Number(n[c + 1].time);
        return h + (o - c) * (u - h);
      }
      class c {
        draw(e) {
          let t = this.p.series,
            l = this.p.chart;
          t &&
            l &&
            e.useBitmapCoordinateSpace((e) => {
              let r = e.context,
                a = e.horizontalPixelRatio,
                s = e.verticalPixelRatio,
                c = e.bitmapSize.width,
                h = (e) => {
                  let i = o(l, t, e);
                  return null == i ? null : i * a;
                },
                u = (e) => {
                  let l = t.priceToCoordinate(e);
                  return null == l ? null : l * s;
                },
                d = (e) => {
                  let t = h(e.time),
                    l = u(e.price);
                  return null == t || null == l ? null : { x: t, y: l };
                };
              for (let e of [...this.p.drawings].sort((e, t) => e.z - t.z)) {
                let l = e.id === this.p.selectedId;
                r.save();
                try {
                  (0, i.KG)(r, (0, n.oP)(e), {
                    px: d,
                    X: h,
                    Y: u,
                    rightEdge: c,
                    hr: a,
                    vr: s,
                    selected: l,
                    bars: t.data(),
                  });
                } catch (e) {
                } finally {
                  r.restore();
                }
              }
            });
        }
        constructor(e) {
          this.p = e;
        }
      }
      class h {
        renderer() {
          return new c(this.p);
        }
        constructor(e) {
          this.p = e;
        }
      }
      class u {
        attached(e) {
          ((this.series = e.series),
            (this.chart = e.chart),
            (this.requestUpdate = e.requestUpdate));
        }
        detached() {
          ((this.series = null),
            (this.chart = null),
            (this.requestUpdate = void 0));
        }
        paneViews() {
          return [this.view];
        }
        setDrawings(e) {
          var t;
          ((this.drawings = e),
            null == (t = this.requestUpdate) || t.call(this));
        }
        setSelected(e) {
          var t;
          ((this.selectedId = e),
            null == (t = this.requestUpdate) || t.call(this));
        }
        constructor() {
          ((this.drawings = []),
            (this.selectedId = null),
            (this.series = null),
            (this.chart = null),
            (this.view = new h(this)));
        }
      }
    },
    57047: (e, t, l) => {
      l.d(t, {
        I: () => c,
        Iw: () => u,
        Wj: () => i,
        gG: () => s,
        oP: () => d,
        tw: () => h,
        zB: () => a,
      });
      let i = {
          light: !1,
          text: "rgba(255,255,255,0.42)",
          grid: "rgba(255,255,255,0.03)",
          cross: "rgba(217,178,76,0.3)",
          crossLabel: "#332d1c",
          up: "#ffcc00",
          down: "#787b86",
          upWick: "rgba(255,204,0,0.7)",
          downWick: "rgba(120,123,134,0.7)",
          priceLine: "rgba(255,204,0,0.55)",
          volume: "rgba(255,255,255,0.10)",
          ink: "220,224,232",
          faint: "150,158,172",
          bull: "52,211,153",
          bear: "240,92,108",
          ob: "96,165,250",
          fvg: "148,163,184",
          obInk: "147,197,253",
          fvgInk: "186,193,206",
          tagBg: "rgba(11,11,13,0.92)",
          glow: "lighter",
          spark: "255,255,255",
          trade: "255,255,255",
          tradeRed: "246,70,93",
          tradeGreen: "46,189,133",
          tradeFill: [0.015, 0.2],
          idleFill: "rgba(255,255,255,0.045)",
          idleInk: "rgba(184,185,187,0.70)",
          liveTrack: "rgba(208,163,77,0.22)",
          liveFill: "rgba(208,163,77,0.92)",
          liveOnFill: "#0d0c0a",
          liveAhead: "rgba(212,172,98,0.92)",
          now: "rgba(255,255,255,0.16)",
          entry: "#f3f4f6",
          sweptTagBg: "rgba(11,15,25,0.8)",
          badgeInk: "#e8e8e8",
        },
        n = {
          light: !0,
          text: "rgba(17,20,27,0.68)",
          grid: "rgba(17,20,27,0.06)",
          cross: "rgba(17,20,27,0.35)",
          crossLabel: "#11141b",
          up: "#e8ac00",
          down: "#6b7180",
          upWick: "#d49c00",
          downWick: "#6b7180",
          priceLine: "rgba(190,140,0,0.85)",
          volume: "rgba(17,20,27,0.08)",
          ink: "30,35,45",
          faint: "82,89,102",
          bull: "4,140,94",
          bear: "214,36,48",
          ob: "37,99,235",
          fvg: "71,85,105",
          obInk: "29,64,175",
          fvgInk: "51,65,85",
          tagBg: "rgba(255,255,255,0.96)",
          glow: "source-over",
          spark: "17,20,27",
          trade: "17,20,27",
          tradeRed: "225,29,72",
          tradeGreen: "5,150,105",
          tradeFill: [0.04, 0.27],
          idleFill: "rgba(17,20,27,0.05)",
          idleInk: "rgba(45,51,63,0.92)",
          liveTrack: "rgba(232,172,0,0.2)",
          liveFill: "rgba(232,172,0,0.95)",
          liveOnFill: "#14110a",
          liveAhead: "rgba(150,105,0,0.95)",
          now: "rgba(17,20,27,0.3)",
          entry: "#11141b",
          sweptTagBg: "rgba(255,255,255,0.94)",
          badgeInk: "#11141b",
        },
        r = 0,
        o = () =>
          0 === r &&
          "undefined" != typeof document &&
          "light" === document.documentElement.getAttribute("data-theme");
      function a(e) {
        r++;
        try {
          return e();
        } finally {
          r--;
        }
      }
      let s = () => (o() ? n : i);
      function c(e) {
        let t = o();
        return e
          .split(",")
          .map((e) => {
            let l = Number(e);
            return Math.round(t ? 0.62 * l : l + (255 - l) * 0.38);
          })
          .join(",");
      }
      function h(e) {
        if (
          "undefined" == typeof MutationObserver ||
          "undefined" == typeof document
        )
          return () => {};
        let t = new MutationObserver(e);
        return (
          t.observe(document.documentElement, {
            attributes: !0,
            attributeFilter: ["data-theme"],
          }),
          () => t.disconnect()
        );
      }
      function u(e) {
        if (!o()) return e;
        let t = -1,
          l = -1,
          i = -1,
          n = 1,
          r = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(e.trim()),
          a =
            /^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)\s*)?\)$/i.exec(
              e.trim(),
            );
        if (r) {
          let e =
            3 === r[1].length ? [...r[1]].map((e) => e + e).join("") : r[1];
          [t, l, i] = [0, 2, 4].map((t) => parseInt(e.slice(t, t + 2), 16));
        } else {
          if (!a) return e;
          (([t, l, i] = [a[1], a[2], a[3]].map(Number)),
            (n = null != a[4] ? Number(a[4]) : 1));
        }
        return t > 200 && l > 200 && i > 200
          ? "rgba(17,20,27,".concat(n, ")")
          : e;
      }
      function d(e) {
        if (!o()) return e;
        let t = (e) => {
            if (!e) return e;
            let t = u(e);
            return t === e ? e : e.trim().startsWith("#") ? "#11141b" : t;
          },
          l = e.textColor,
          i = {
            color: t(e.color),
            labelColor: t(e.labelColor),
            textColor: t(l),
          };
        return i.color === e.color &&
          i.labelColor === e.labelColor &&
          i.textColor === l
          ? e
          : { ...e, ...i };
      }
    },
    58760: (e, t, l) => {
      l.d(t, { Gu: () => g, Ss: () => n, um: () => r });
      var i = l(20955);
      let n = 96;
      function r(e) {
        return {
          rail: 24,
          paired: 34,
          notch: 38,
          gutter: 52,
          capsule: 30,
          dimension: 20,
          unified: 26,
        }[e];
      }
      let o = {
          rail: !0,
          paired: !1,
          notch: !0,
          gutter: !1,
          capsule: !0,
          dimension: !0,
          unified: !0,
        },
        a = {
          radius: 3,
          padX: 5,
          divider: 1.5,
          minValueW: 44,
          ink: "#e8e8e8",
          tracking: "0.2px",
          font: (e) => "600 ".concat(e ? 9.5 : 10.5, "px ").concat((0, i.Js)()),
          height: (e) => (e ? 15 : 17),
          tickW: 6,
          tickGap: 4,
        };
      function s(e, t, l, i, n, r) {
        let o = Math.min(r, n / 2, i / 2);
        (e.beginPath(),
          e.moveTo(t + o, l),
          e.arcTo(t + i, l, t + i, l + n, o),
          e.arcTo(t + i, l + n, t, l + n, o),
          e.arcTo(t, l + n, t, l, o),
          e.arcTo(t, l, t + i, l, o),
          e.closePath());
      }
      function c(e, t) {
        let l = e.match(/rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)/i);
        if (l)
          return "rgba("
            .concat(Math.round(+l[1]), ",")
            .concat(Math.round(+l[2]), ",")
            .concat(Math.round(+l[3]), ",")
            .concat(t, ")");
        let i = e.replace("#", ""),
          n = parseInt(i.slice(0, 2), 16),
          r = parseInt(i.slice(2, 4), 16),
          o = parseInt(i.slice(4, 6), 16);
        return Number.isFinite(n) && Number.isFinite(r) && Number.isFinite(o)
          ? "rgba(".concat(n, ",").concat(r, ",").concat(o, ",").concat(t, ")")
          : e;
      }
      function h(e) {
        let t = e ? 18 : 22;
        return {
          pillH: t,
          tail: e ? 6 : 8,
          th: e ? 4 : 5,
          padX: e ? 9 : 13,
          labelGap: e ? 3 : 4,
          radius: 2,
          tagH: t,
          minGap: t + 5,
          valueFont: "700 ".concat(e ? 11 : 13, "px ").concat((0, i.Js)()),
          labelFont: (e) => (0, i.Cl)(1, 800, e),
        };
      }
      function u(e, t, l, i) {
        let { tagH: n, minGap: r } = h(i),
          o = [];
        for (let l of t) {
          let t = e.priceToCoordinate(l.price);
          null != t && o.push({ spec: l, y: t, py: t });
        }
        if (0 === o.length) return o;
        o.sort((e, t) => e.y - t.y);
        let a = n / 2 + 2,
          s = l - n / 2 - 2;
        for (let e = 1; e < o.length; e++)
          o[e].py - o[e - 1].py < r && (o[e].py = o[e - 1].py + r);
        for (let e = o.length - 1; e >= 0; e--)
          (o[e].py > s && (o[e].py = s),
            e > 0 && o[e].py - o[e - 1].py < r && (o[e - 1].py = o[e].py - r));
        return (o[0].py < a && (o[0].py = a), o);
      }
      function d(e, t, l) {
        let i = e.letterSpacing;
        try {
          e.letterSpacing = t;
        } catch (e) {}
        l();
        try {
          e.letterSpacing = null != i ? i : "0px";
        } catch (e) {}
      }
      class f {
        draw(e) {
          let t = this.p.series;
          t &&
            0 !== this.p.levels.length &&
            e.useMediaCoordinateSpace((e) => {
              let l = e.context,
                i = e.mediaSize.width,
                n = e.mediaSize.height,
                r = this.p.compact,
                o = h(r),
                f = u(t, this.p.levels, n, r);
              if (0 === f.length) return;
              let m = this.p.display;
              (l.save(),
                "rail" === m &&
                  ((l.fillStyle = "rgba(255,255,255,0.13)"),
                  l.fillRect(i - 5, 0, 5, n)));
              let b = 96;
              if ("gutter" === m) {
                let e = 0,
                  t = 0;
                for (let n of ((l.font = o.labelFont(i)),
                d(l, "0.5px", () => {
                  for (let t of f)
                    e = Math.max(
                      e,
                      l.measureText(t.spec.name.toUpperCase()).width,
                    );
                }),
                (l.font = o.valueFont),
                f))
                  t = Math.max(t, l.measureText(n.spec.value).width);
                ((b = Math.min(0.5 * i, Math.max(96, e + t + 2.6 * o.padX))),
                  (l.fillStyle = "rgba(255,255,255,0.05)"),
                  l.fillRect(i - b, 0, b, n));
              }
              for (let e of f) {
                var g;
                let t = e.spec,
                  n = null != (g = t.accent) ? g : "#ffcc00",
                  h = e.py;
                l.font = o.labelFont(i);
                let u = 0;
                (d(l, "0.5px", () => {
                  u = l.measureText(t.name.toUpperCase()).width;
                }),
                  (l.font = o.valueFont));
                let f = l.measureText(t.value).width,
                  x = "unified" === m ? t.name : t.name.toUpperCase(),
                  y = r ? 15 : 17,
                  v = Math.round(h) + 0.5,
                  w = function (e) {
                    let r =
                      arguments.length > 1 && void 0 !== arguments[1]
                        ? arguments[1]
                        : 0.6;
                    if (t.noRule) return;
                    let o = Math.max(0, e);
                    (t.hasTargetMarker &&
                      (o = Math.min(o, Math.max(0, i - 48 - 8 - 6))),
                      l.save(),
                      (l.lineWidth = 1),
                      l.setLineDash(t.dotted ? [1.5, 4] : [6, 5]),
                      (l.lineCap = t.dotted ? "round" : "butt"),
                      (l.strokeStyle = c(n, r)),
                      l.beginPath(),
                      l.moveTo(0, v),
                      l.lineTo(o, v),
                      l.stroke(),
                      l.restore());
                  },
                  T = (e, t, n) => {
                    ((l.font = o.labelFont(i)),
                      (l.textAlign = t),
                      (l.textBaseline = "middle"),
                      (l.fillStyle = n),
                      d(l, "0.5px", () => l.fillText(x, e, h + 0.5)));
                  };
                if ("paired" === m) {
                  let e = u + f + 2.2 * o.padX,
                    r = i - 3 - e;
                  (w(r - 6),
                    (l.fillStyle = n),
                    s(l, r, h - y / 2, e, y, 3),
                    l.fill());
                  let a = p(n) ? "#0b0b0b" : "#ffffff";
                  (T(
                    r + 0.7 * o.padX,
                    "left",
                    c("#0b0b0b" === a ? "#000000" : "#ffffff", 0.75),
                  ),
                    (l.font = o.valueFont),
                    (l.textAlign = "right"),
                    (l.fillStyle = a),
                    l.fillText(t.value, r + e - 0.7 * o.padX, h + 0.5));
                } else if ("unified" === m) {
                  let e = a.height(r);
                  l.font = a.font(r);
                  let o = 0;
                  d(l, a.tracking, () => {
                    o = l.measureText(t.name).width;
                  });
                  let s = p(n) ? "#0b0b0b" : a.ink,
                    u = t.reached ? a.tickW + a.tickGap : 0,
                    f = o + u + 2 * a.padX,
                    m = i - a.divider - f;
                  w(m - 6);
                  let b = Math.round(h - e / 2),
                    g = b + e,
                    x = a.radius;
                  if (
                    ((l.fillStyle = n),
                    l.beginPath(),
                    l.moveTo(m + x, b),
                    l.lineTo(m + f, b),
                    l.lineTo(m + f, g),
                    l.lineTo(m + x, g),
                    l.arcTo(m, g, m, g - x, x),
                    l.lineTo(m, b + x),
                    l.arcTo(m, b, m + x, b, x),
                    l.closePath(),
                    l.fill(),
                    t.reached)
                  ) {
                    let e = m + a.padX;
                    (l.save(),
                      (l.strokeStyle = c(s, 0.95)),
                      (l.lineWidth = 1.2),
                      (l.lineCap = "round"),
                      (l.lineJoin = "round"),
                      l.beginPath(),
                      l.moveTo(e, h + 0.3),
                      l.lineTo(e + 2.1, h + 2.4),
                      l.lineTo(e + a.tickW, h - 2.4),
                      l.stroke(),
                      l.restore());
                  }
                  ((l.font = a.font(r)),
                    (l.textAlign = "left"),
                    (l.textBaseline = "middle"),
                    (l.fillStyle = s),
                    d(l, a.tracking, () =>
                      l.fillText(t.name, m + a.padX + u, h + 0.5),
                    ));
                } else if ("notch" === m) {
                  (w(i - o.tail - 2, 0.7),
                    l.beginPath(),
                    l.moveTo(i - o.tail, h),
                    l.lineTo(i, h - o.th),
                    l.lineTo(i, h + o.th),
                    l.closePath(),
                    (l.fillStyle = n),
                    l.fill());
                  let e = i - o.tail - 5;
                  if ((T(e, "right", n), t.reached)) {
                    let t = e - u - 11;
                    (l.save(),
                      (l.strokeStyle = c("#ffcc00", 0.95)),
                      (l.lineWidth = 1.5),
                      (l.lineCap = "round"),
                      (l.lineJoin = "round"),
                      l.beginPath(),
                      l.moveTo(t, h),
                      l.lineTo(t + 2.6, h + 2.9),
                      l.lineTo(t + 7.2, h - 3.1),
                      l.stroke(),
                      l.restore());
                  }
                } else if ("gutter" === m) {
                  let e = i - b;
                  (w(e - 4, 0.45),
                    (l.fillStyle = "rgba(255,255,255,0.06)"),
                    l.fillRect(e, h - y / 2, b, y),
                    (l.fillStyle = n),
                    l.fillRect(e, h - y / 2, 3, y),
                    T(e + 10, "left", n),
                    (l.font = o.valueFont),
                    (l.textAlign = "right"),
                    (l.fillStyle = "rgba(244,244,245,0.98)"),
                    l.fillText(t.value, i - 10, h + 0.5));
                } else if ("capsule" === m) {
                  let e = u + 2 * o.padX + 10,
                    t = i - 14 - e;
                  (w(t - 5),
                    (l.fillStyle = "rgba(12,12,14,0.94)"),
                    s(l, t, h - y / 2, e, y, y / 2),
                    l.fill(),
                    (l.strokeStyle = c(n, 0.75)),
                    (l.lineWidth = 1),
                    l.stroke(),
                    l.beginPath(),
                    l.arc(t + 0.7 * o.padX, h, 3, 0, 2 * Math.PI),
                    (l.fillStyle = n),
                    l.fill(),
                    T(t + 0.7 * o.padX + 8, "left", n));
                } else if ("dimension" === m)
                  (w(i - 2, 0.55),
                    (l.fillStyle = "rgba(9,9,11,0.7)"),
                    l.fillRect(4, h - y / 2, u + 8, y),
                    T(8, "left", n),
                    (l.fillStyle = n),
                    l.fillRect(i - 3, h - 4, 3, 8));
                else {
                  let e = i - 5 - o.labelGap - 3;
                  (w(e - u - o.padX),
                    (l.fillStyle = n),
                    l.fillRect(i - 5, h - 2, 5, 4),
                    (l.fillStyle = "rgba(9,9,11,0.78)"),
                    l.fillRect(e - u - o.padX / 2, h - y / 2, u + o.padX, y),
                    T(e, "right", n));
                }
              }
              l.restore();
            });
        }
        constructor(e) {
          this.p = e;
        }
      }
      class m {
        draw(e) {
          let t = this.p.series;
          t &&
            0 !== this.p.levels.length &&
            e.useMediaCoordinateSpace((e) => {
              let l = e.context,
                i = e.mediaSize.width,
                n = e.mediaSize.height,
                r = this.p.compact,
                o = h(r),
                s = u(t, this.p.levels, n, r);
              if (0 === s.length) return;
              l.save();
              let c = i - 2,
                f = o.pillH,
                m = o.radius,
                b = 0 + c / 2,
                g = "unified" === this.p.display;
              for (let e of s) {
                var x;
                let t = e.spec,
                  n = null != (x = t.accent) ? x : "#ffcc00",
                  s = g
                    ? p(n)
                      ? "#0b0b0b"
                      : a.ink
                    : t.valueText || (p(n) ? "#080808" : "#ffffff"),
                  h = g ? a.height(r) : f,
                  u = Math.round(e.py - h / 2),
                  y = Math.max(h, f);
                if (
                  ((l.fillStyle = "#080808"),
                  l.fillRect(0, Math.round(e.py - y / 2), i, y),
                  g)
                ) {
                  l.font = a.font(r);
                  let i = 0;
                  d(l, a.tracking, () => {
                    i = l.measureText(t.value).width;
                  });
                  let o = Math.max(a.minValueW, i + 2 * a.padX),
                    c = a.radius,
                    f = u + h;
                  (l.beginPath(),
                    l.moveTo(0, u),
                    l.lineTo(0 + o - c, u),
                    l.arcTo(0 + o, u, 0 + o, u + c, c),
                    l.lineTo(0 + o, f - c),
                    l.arcTo(0 + o, f, 0 + o - c, f, c),
                    l.lineTo(0, f),
                    l.closePath(),
                    (l.fillStyle = n),
                    l.fill(),
                    (l.textBaseline = "middle"),
                    (l.textAlign = "center"),
                    (l.fillStyle = s),
                    d(l, a.tracking, () =>
                      l.fillText(t.value, 0 + o / 2, e.py + 0.5),
                    ));
                  continue;
                }
                (l.beginPath(),
                  l.moveTo(0 + m, u),
                  l.lineTo(0 + c - m, u),
                  l.arcTo(0 + c, u, 0 + c, u + m, m),
                  l.lineTo(0 + c, u + f - m),
                  l.arcTo(0 + c, u + f, 0 + c - m, u + f, m),
                  l.lineTo(0 + m, u + f),
                  l.arcTo(0, u + f, 0, u + f - m, m),
                  l.lineTo(0, u + m),
                  l.arcTo(0, u, 0 + m, u, m),
                  l.closePath(),
                  (l.fillStyle = n),
                  l.fill(),
                  (l.font = o.valueFont),
                  (l.textBaseline = "middle"),
                  (l.textAlign = "center"),
                  (l.fillStyle = s),
                  l.fillText(t.value, b, e.py + 0.5));
              }
              l.restore();
            });
        }
        constructor(e) {
          this.p = e;
        }
      }
      function p(e) {
        let t = e.replace("#", ""),
          l = parseInt(t.slice(0, 2), 16);
        return (
          (0.299 * l +
            0.587 * parseInt(t.slice(2, 4), 16) +
            0.114 * parseInt(t.slice(4, 6), 16)) /
            255 >
          0.62
        );
      }
      class b {
        zOrder() {
          return "top";
        }
        renderer() {
          return this.r;
        }
        constructor(e) {
          this.r = e;
        }
      }
      class g {
        attached(e) {
          ((this.series = e.series), (this.chart = e.chart));
        }
        detached() {
          ((this.series = null), (this.chart = null));
        }
        updateAllViews() {}
        paneViews() {
          return [this.paneView];
        }
        priceAxisPaneViews() {
          return o[this.display] ? [this.axisView] : [];
        }
        autoscaleInfo() {
          if (0 === this.levels.length) return null;
          let e = 1 / 0,
            t = -1 / 0;
          for (let l of this.levels)
            Number.isFinite(l.price) &&
              ((e = Math.min(e, l.price)), (t = Math.max(t, l.price)));
          return Number.isFinite(e) && Number.isFinite(t)
            ? { priceRange: { minValue: e, maxValue: t } }
            : null;
        }
        constructor(e, t = !1, l = "rail") {
          ((this.levels = e),
            (this.compact = t),
            (this.display = l),
            (this.series = null),
            (this.chart = null),
            (this.paneView = new b(new f(this))),
            (this.axisView = new b(new m(this))));
        }
      }
    },
    62347: (e, t, l) => {
      l.d(t, { A6: () => h, Pw: () => p });
      var i = l(20955),
        n = l(57047);
      function r(e, t, l, i, n, r) {
        if (!n || !r || r <= n) return t;
        let o = Math.ceil(r / n),
          a = "buy" === l,
          s = null,
          c = 0,
          h = 0;
        for (let t of e) {
          if (Number(t.time) < i) continue;
          if (h >= o) break;
          (h++, null != t.high && null != t.low && (c += t.high - t.low));
          let e = a ? t.high : t.low;
          null != e && (null == s || (a ? e > s : e < s)) && (s = e);
        }
        return null == s || 0 === h
          ? t
          : Math.abs(s - t) <= (c / h) * 0.75
            ? s
            : t;
      }
      let o = "255,204,0",
        a = "176,180,188",
        s = (e, t) => "rgba(".concat(e, ",").concat(t, ")"),
        c = Math.round(1.32 * i.t3) / 2;
      function h(e, t) {
        return t.some((t) => Number.isFinite(t) && Math.abs(t - e) <= c);
      }
      class u {
        draw(e) {
          let t = this.p.series,
            l = this.p.chart;
          if (!t || !l || 0 === this.p.levels.length) return;
          let c = l.timeScale(),
            u = t.data();
          e.useMediaCoordinateSpace((e) => {
            let d = e.context,
              f = e.mediaSize.width,
              m = e.mediaSize.height,
              p = (0, i.tT)(f),
              b = this.p.blocked
                .map((e) => t.priceToCoordinate(e))
                .filter((e) => null != e && Number.isFinite(e));
            for (let e of this.p.levels) {
              if (!e.time) continue;
              let g = (function (e, t) {
                let { series: l, chart: i, bars: n, width: o } = t;
                if (!e.time) return null;
                let a = r(
                    n,
                    e.price,
                    e.side,
                    e.time,
                    e.chartMinutes,
                    e.levelMinutes,
                  ),
                  s = l.priceToCoordinate(a);
                if (null == s || !Number.isFinite(s)) return null;
                let c = i.timeScale(),
                  h = c.timeToCoordinate(e.time);
                if (null == h || !Number.isFinite(h)) return null;
                let u = "buy" === e.side,
                  d = null,
                  f = !1;
                for (let t of n)
                  if (
                    t.time > e.time &&
                    (u
                      ? null != t.high && t.high > a
                      : null != t.low && t.low < a)
                  ) {
                    f = !0;
                    let e = c.timeToCoordinate(t.time);
                    null != e && Number.isFinite(e) && (d = e);
                    break;
                  }
                let m = Math.max(0, h),
                  p = f ? (null != d ? Math.min(d, o - 6) : -1 / 0) : o - 6;
                return { y: s, xStart: m, xEnd: p, visible: p > m + 0.5 };
              })(e, { series: t, chart: l, bars: u, width: f });
              if (!g) continue;
              let { y: x } = g,
                y = c.timeToCoordinate(e.time);
              if (null == y || !Number.isFinite(y)) continue;
              let v = h(x, b);
              if (x < 0 || x > m) continue;
              let w = y >= 0 && y <= f,
                T = Math.round(x) + 0.5,
                M = "buy" === e.side,
                S = "swept" === e.state,
                k = M ? o : a,
                C = !0 === e.external,
                P = 2 * p,
                z = S
                  ? M
                    ? 0.3
                    : 0.28
                  : C
                    ? M
                      ? 0.6
                      : 0.56
                    : M
                      ? 0.42
                      : 0.4,
                B = S ? [2, 4] : [3, 4],
                I = C && !S ? 0.9 : 0.7,
                { xStart: F, xEnd: W } = g;
              v ||
                e.merged ||
                !g.visible ||
                (d.save(),
                (d.lineWidth = I),
                d.setLineDash(B),
                (d.strokeStyle = s(k, z)),
                d.beginPath(),
                d.moveTo(F, T),
                d.lineTo(W, T),
                d.stroke(),
                d.restore());
              let A = S ? 0.5 : 1,
                N = (C ? 9 : 8) * p,
                R = (C ? 5.5 : 5) * p,
                O = (C ? 2 : 1.7) * p;
              if (!w) continue;
              if (e.label && !e.merged) {
                let t = i.t3 * p;
                (d.save(), (d.font = (0, i.Cl)(1, 700, f)));
                let l = d.measureText(e.label).width,
                  r = M ? T - P - R - 3 * p : T + P + R + 3 * p;
                ((d.textAlign = "center"),
                  (d.textBaseline = M ? "bottom" : "top"),
                  (d.fillStyle = (0, n.gG)().sweptTagBg),
                  d.fillRect(
                    y - l / 2 - 3 * p,
                    M ? r - 1.06 * t : r - 0.26 * t,
                    l + 6 * p,
                    1.32 * t,
                  ),
                  (d.fillStyle = s(k, S ? 0.6 : 1)),
                  d.fillText(e.label, y, r),
                  d.restore());
              }
              let L = M ? T - P : T + P;
              (d.save(),
                (d.globalAlpha = A),
                (function (e, t, l, i, n, r, o, a) {
                  let s = i / 2,
                    c = r ? l + n : l - n;
                  (e.beginPath(),
                    e.moveTo(t, l),
                    e.lineTo(t + s, c),
                    e.lineTo(t - s, c),
                    e.closePath(),
                    (e.fillStyle = o),
                    (e.strokeStyle = o),
                    (e.lineJoin = "round"),
                    (e.lineCap = "round"),
                    (e.lineWidth = a),
                    e.stroke(),
                    e.fill());
                })(d, y, L, N, R, !M, s(k, 1), O),
                d.restore());
            }
          });
        }
        constructor(e) {
          this.p = e;
        }
      }
      class d {
        zOrder() {
          return "top";
        }
        renderer() {
          return this._r;
        }
        constructor(e) {
          this._r = new u(e);
        }
      }
      class f {
        draw(e) {
          let t = this.p.series;
          t &&
            0 !== this.p.levels.length &&
            e.useMediaCoordinateSpace((e) => {
              let l = e.context,
                n = e.mediaSize.width,
                c = e.mediaSize.height,
                h = t.priceFormatter(),
                u = t.data();
              for (let e of (l.save(),
              (l.font = "600 8px ".concat((0, i.Js)())),
              (l.textBaseline = "middle"),
              (l.textAlign = "left"),
              this.p.levels)) {
                let i = r(
                    u,
                    e.price,
                    e.side,
                    e.time,
                    e.chartMinutes,
                    e.levelMinutes,
                  ),
                  d = t.priceToCoordinate(i);
                if (
                  null == d ||
                  !Number.isFinite(d) ||
                  d < 5 ||
                  d > c - 5 ||
                  this.p.blocked.some((e) => {
                    let l = t.priceToCoordinate(e);
                    return (
                      null != l && Number.isFinite(l) && 11 > Math.abs(l - d)
                    );
                  })
                )
                  continue;
                let f = "buy" === e.side ? o : a,
                  m = h.format(i),
                  p = l.measureText(m).width,
                  b = Math.round(d - 5.5);
                ((l.fillStyle = "#0b0b0c"),
                  l.fillRect(0, b, Math.min(n, p + 6), 11),
                  (l.fillStyle = s(f, "swept" === e.state ? 0.6 : 1)),
                  l.fillText(m, 3, d + 0.5));
              }
              l.restore();
            });
        }
        constructor(e) {
          this.p = e;
        }
      }
      class m {
        zOrder() {
          return "top";
        }
        renderer() {
          return this._r;
        }
        constructor(e) {
          this._r = new f(e);
        }
      }
      class p {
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
        priceAxisPaneViews() {
          return [this.axisView];
        }
        constructor(e, t = []) {
          ((this.levels = e),
            (this.blocked = t),
            (this.series = null),
            (this.chart = null),
            (this.view = new d(this)),
            (this.axisView = new m(this)));
        }
      }
    },
    63618: (e, t, l) => {
      l.d(t, { oc: () => q });
      var i = l(48583);
      function n(e, t) {
        let l =
            arguments.length > 2 && void 0 !== arguments[2]
              ? arguments[2]
              : 0.6,
          i = -1,
          n = 0,
          r = 1 / 0;
        return (
          e.forEach((e, o) => {
            var a, s;
            if (
              ((a = e.kind),
              (s = t.type),
              "ob+fvg" !== a &&
                s &&
                "zone" !== s &&
                "bpr" !== s &&
                ("fvg" === s ? "fvg" !== a : "ob" !== a))
            )
              return;
            let c = (function (e, t) {
              let l = Math.max(e.top, e.bottom),
                i = Math.min(e.top, e.bottom),
                n = Math.max(t.top, t.bottom),
                r = Math.min(t.top, t.bottom),
                o = Math.min(l, n) - Math.max(i, r),
                a = Math.max(l, n) - Math.min(i, r);
              return a > 0 ? Math.max(0, o) / a : +(l === n && i === r);
            })(e, t);
            if (c < l) return;
            let h = null != t.time ? Math.abs(e.fromTime - t.time) : 0;
            (c > n + 1e-9 || (1e-9 >= Math.abs(c - n) && h < r)) &&
              ((i = o), (n = c), (r = h));
          }),
          i
        );
      }
      var r = l(11959),
        o = l(20955),
        a = l(27330),
        s = l(57047);
      let c = s.Wj.ink,
        h = s.Wj.faint,
        u = s.Wj.bull,
        d = s.Wj.bear,
        f = s.Wj.fvg,
        m = s.Wj.ob,
        p = s.Wj.fvgInk,
        b = s.Wj.obInk,
        g = s.Wj.tagBg,
        x = s.Wj.glow,
        y = s.Wj.spark;
      function v() {
        let e = (0, s.gG)();
        ((c = e.ink),
          (h = e.faint),
          (u = e.bull),
          (d = e.bear),
          (f = e.fvg),
          (m = e.ob),
          (p = e.fvgInk),
          (b = e.obInk),
          (g = e.tagBg),
          (x = e.glow),
          (y = e.spark));
      }
      let w = s.I,
        T = (e) => ("fvg" === e || "bpr" === e ? "fvg" : "ob"),
        M = {
          fvg: "FVG",
          bpr: "BPR",
          orderblock: "OB",
          breaker: "BREAKER",
          zone: "ZONE",
        },
        S = (e) => {
          var t, l;
          return "en:"
            .concat(null != (t = e.type) ? t : "", ":")
            .concat(e.top, ":")
            .concat(e.bottom, ":")
            .concat(null != (l = e.time) ? l : "");
        };
      function k(e, t, l, i, n) {
        var r;
        let o = arguments.length > 5 && void 0 !== arguments[5] && arguments[5],
          a =
            null != (r = t.word)
              ? r
              : "ob+fvg" === t.kind
                ? "OB + FVG"
                : "ob" === t.kind
                  ? "OB"
                  : "FVG",
          s = o ? "ENTRY \xb7 ".concat(a) : a;
        e.ctx.font = e.font(8, 700);
        let c = e.ctx.measureText(s).width / e.hr;
        return { label: s, tw: c, inside: n >= 13 && i - l > c + 24 };
      }
      function C(e, t) {
        let l = e.series,
          i = e.chart;
        if (!l || !i) return null;
        let n = l.data();
        if (!n.length) return null;
        let r = t.context,
          s = t.horizontalPixelRatio,
          c = t.verticalPixelRatio,
          h = Math.max(s, c),
          u = t.bitmapSize.width / s,
          d = (0, o.tT)(u),
          f = i.timeScale().logicalToCoordinate(n.length - 1 + 13);
        return {
          ctx: r,
          hr: s,
          vr: c,
          pr: h,
          W: u,
          zoneEnd: null != f && Number.isFinite(f) ? Math.min(u, f) : u,
          X: (e) => {
            let t = (0, a.v0)(i, l, e);
            return null != t && Number.isFinite(t) ? t : null;
          },
          Y: (e) => {
            let t = l.priceToCoordinate(e);
            return null != t && Number.isFinite(t) ? t : null;
          },
          font: function (e) {
            let t =
              arguments.length > 1 && void 0 !== arguments[1]
                ? arguments[1]
                : 700;
            return ""
              .concat(t, " ")
              .concat(e * d * h, "px ")
              .concat((0, o.Js)());
          },
        };
      }
      function P(e, t, l, i, n, r, o) {
        let a = arguments.length > 7 && void 0 !== arguments[7] && arguments[7],
          { ctx: s, hr: c, vr: h, pr: u } = e;
        s.font = e.font(8, 650);
        let d = s.measureText(t).width / c + 9,
          f =
            "center" === r
              ? l - d / 2
              : "right" === r || "end" === r
                ? l - d
                : l,
          m =
            "middle" === o
              ? i - 6.5
              : "bottom" === o || "alphabetic" === o || "ideographic" === o
                ? i - 13
                : i;
        (!(function (e, t, l, i, n, r) {
          let o = Math.max(0, Math.min(r, n / 2, i / 2));
          (e.beginPath(),
            e.moveTo(t + o, l),
            e.arcTo(t + i, l, t + i, l + n, o),
            e.arcTo(t + i, l + n, t, l + n, o),
            e.arcTo(t, l + n, t, l, o),
            e.arcTo(t, l, t + i, l, o),
            e.closePath());
        })(s, f * c, m * h, d * c, 13 * h, 3 * u),
          (s.fillStyle = g),
          s.fill(),
          (s.textAlign = "center"),
          (s.textBaseline = "middle"),
          (s.fillStyle = "rgba(".concat(n, ",").concat(a ? 0.72 : 0.96, ")")),
          s.fillText(t, (f + d / 2) * c, (m + 6.5 + 0.5) * h));
      }
      function z(e, t, l, i, n) {
        let r =
            arguments.length > 5 && void 0 !== arguments[5] ? arguments[5] : [],
          { ctx: o, hr: a, vr: s, pr: c } = e,
          h = Math.round(i * s) + 0.5;
        (o.beginPath(),
          o.moveTo(t * a, h),
          o.lineTo(l * a, h),
          (o.lineWidth = Math.max(1, Math.round(c))),
          o.setLineDash(r.map((e) => e * c)),
          (o.strokeStyle = n),
          o.stroke(),
          o.setLineDash([]));
      }
      function B(e, t, l, i, n, r) {
        if (t <= 0) return;
        if (t >= 1) return void r();
        let { ctx: o, hr: a } = e;
        (o.save(),
          n
            ? (o.globalAlpha = Math.max(0, (t - 0.45) / 0.55))
            : (o.beginPath(),
              o.rect(
                Math.floor(l * a) - 2,
                0,
                Math.max(0, (i - l) * t * a) + 4,
                o.canvas.height,
              ),
              o.clip()),
          r(),
          o.restore());
      }
      function I(e, t, l, i, n, r) {
        if (!(r > 0.01) || !(i > 4)) return;
        let { ctx: o, hr: a, vr: s, pr: c } = e,
          h = t * a,
          u = l * s,
          d = i * a;
        for (let [e, t, l, i] of (o.save(),
        (o.globalCompositeOperation = x),
        (o.lineCap = "round"),
        [
          [0, 1, 0.9, 2],
          [-2.5, 0.72, 0.45, 1],
          [2.5, 0.62, 0.4, 1],
          [-5, 0.42, 0.22, 1],
          [5, 0.36, 0.2, 1],
        ])) {
          let a = u + e * s,
            f = h - d * t,
            m = o.createLinearGradient(f, a, h, a);
          (m.addColorStop(0, "rgba(".concat(n, ",0)")),
            m.addColorStop(
              0.7,
              "rgba(".concat(n, ",").concat(0.45 * l * r, ")"),
            ),
            m.addColorStop(1, "rgba(".concat(y, ",").concat(l * r, ")")),
            (o.strokeStyle = m),
            (o.lineWidth = i * c),
            (o.shadowColor = "rgba(".concat(n, ",").concat(0.85 * r, ")")),
            (o.shadowBlur = (0 === e ? 10 : 5) * c),
            o.beginPath(),
            o.moveTo(f, a),
            o.lineTo(h, a),
            o.stroke());
        }
        let f = 9 * c;
        o.shadowBlur = 0;
        let m = o.createRadialGradient(h, u, 0, h, u, f);
        (m.addColorStop(0, "rgba(".concat(y, ",").concat(0.6 * r, ")")),
          m.addColorStop(1, "rgba(".concat(n, ",0)")),
          (o.fillStyle = m),
          o.beginPath(),
          o.arc(h, u, f, 0, 2 * Math.PI),
          o.fill(),
          o.restore());
      }
      let F = (e) => (e > 0 && e < 1 ? Math.sin(Math.PI * e) : 0),
        W = (e) => Math.min(140, Math.max(24, 0.35 * e)),
        A = (e, t, l) => e + (t - e) * l;
      class N {
        draw(e) {
          (v(),
            this.p.shown() &&
              e.useBitmapCoordinateSpace((e) => {
                let t = C(this.p, e);
                if (!t) return;
                let { ctx: l, hr: i, vr: n } = t,
                  r = performance.now();
                for (let e of (l.save(), this.p.paintZones(r))) {
                  var o;
                  let r = e.k,
                    a = t.Y(e.top),
                    s = t.Y(e.bottom);
                  if (r <= 0 || null == a || null == s) continue;
                  let c = Math.max(0, null != (o = t.X(e.fromTime)) ? o : 0),
                    h = t.zoneEnd;
                  if (c >= h) continue;
                  let u = e.rgb,
                    d = Math.min(a, s),
                    f = Math.max(1, Math.abs(s - a)),
                    m = "fvg" === e.kind,
                    p = k(t, e, c, h, f, e.entry);
                  B(t, r, c, h, !1, () => {
                    ((l.fillStyle = "rgba("
                      .concat(u, ",")
                      .concat(m ? 0.14 : 0.19, ")")),
                      l.fillRect(c * i, d * n, (h - c) * i, f * n),
                      f >= 9 &&
                        z(
                          t,
                          c,
                          p.inside ? h - p.tw - 14 : h,
                          d + f / 2,
                          "rgba(".concat(u, ",0.55)"),
                          [2, 3],
                        ));
                  });
                }
                l.restore();
              }));
        }
        constructor(e) {
          this.p = e;
        }
      }
      class R {
        draw(e) {
          v();
          let t = this.p.shown();
          if (!t) return;
          let l = "lines" === this.part,
            i = !l;
          e.useBitmapCoordinateSpace((e) => {
            let n = C(this.p, e);
            if (!n) return;
            let { ctx: r, hr: o, vr: a, pr: s, W: f } = n,
              m = performance.now();
            if (
              (r.save(),
              t.liquidity.forEach((e, t) => {
                var a;
                let s = this.p.progress("liquidity", t, m),
                  u = n.Y(e.price);
                if (s <= 0 || null == u) return;
                let d = Math.max(0, null != (a = n.X(e.fromTime)) ? a : 0),
                  p = "buy" === e.side;
                if (!e.sweep) {
                  if (d >= f - 8) return;
                  let t = e.equal
                    ? p
                      ? "EQUAL HIGHS"
                      : "EQUAL LOWS"
                    : p
                      ? "BUY SIDE LIQUIDITY"
                      : "SELL SIDE LIQUIDITY";
                  (i && I(n, A(d, f - 2, s), u, W(f - 2 - d), c, F(s)),
                    B(n, s, d, f - 2, i, () => {
                      (l &&
                        z(n, d, f - 2, u, "rgba(".concat(c, ",0.42)"), [4, 3]),
                        i &&
                          P(
                            n,
                            t,
                            (d + f) / 2,
                            p ? u - 3 : u + 3,
                            h,
                            "center",
                            p ? "bottom" : "top",
                            !0,
                          ));
                    }));
                  return;
                }
                let b = e.sweep,
                  g = n.X(b.time);
                null == g ||
                  g <= d ||
                  (i && I(n, A(d, g, s), u, W(g - d), c, F(s)),
                  B(n, s, d, g, i, () => {
                    r.font = n.font(8.5);
                    let e = "SWEEP",
                      t = r.measureText(e).width / o,
                      a = (d + g) / 2;
                    g - d > t + 24
                      ? (l &&
                          (z(
                            n,
                            d,
                            a - t / 2 - 8,
                            u,
                            "rgba(".concat(c, ",0.58)"),
                          ),
                          z(
                            n,
                            a + t / 2 + 8,
                            g,
                            u,
                            "rgba(".concat(c, ",0.58)"),
                          )),
                        i && P(n, e, a, u, c, "center", "middle"))
                      : (l && z(n, d, g, u, "rgba(".concat(c, ",0.58)")),
                        i &&
                          P(
                            n,
                            e,
                            a,
                            p ? u - 3 : u + 3,
                            c,
                            "center",
                            p ? "bottom" : "top",
                          ));
                  }));
              }),
              t.structure.forEach((e, t) => {
                let h = this.p.progress("structure", t, m),
                  f = n.Y(e.price),
                  p = n.X(e.fromTime),
                  b = n.X(e.toTime);
                if (h <= 0 || null == f || null == p || null == b || b <= p)
                  return;
                if ("ind" === e.type) {
                  let t = "bull" === e.dir;
                  (i && I(n, A(p, b, h), f, W(b - p), c, F(h)),
                    B(n, h, p, b, i, () => {
                      l
                        ? z(n, p, b, f, "rgba(".concat(c, ",0.45)"), [2, 3])
                        : P(
                            n,
                            "IND",
                            (p + b) / 2,
                            t ? f + 3 : f - 3,
                            c,
                            "center",
                            t ? "top" : "bottom",
                            !0,
                          );
                    }));
                  return;
                }
                let g = "bull" === e.dir;
                i &&
                  I(
                    n,
                    A(p, b, h),
                    f,
                    W(b - p),
                    "bos" === e.kind ? (g ? u : d) : c,
                    F(h),
                  );
                let x = "bos" === e.kind ? ("bull" === e.dir ? u : d) : c;
                B(n, h, p, b, i, () => {
                  if (l) {
                    (z(
                      n,
                      p,
                      b,
                      f,
                      "rgba("
                        .concat(x, ",")
                        .concat("bos" === e.kind ? 0.85 : 0.8, ")"),
                    ),
                      r.beginPath(),
                      r.moveTo(Math.round(p * o) + 0.5, f * a),
                      r.lineTo(Math.round(p * o) + 0.5, (f + (g ? 6 : -6)) * a),
                      (r.lineWidth = Math.max(1, Math.round(s))),
                      (r.strokeStyle = "rgba("
                        .concat(x, ",")
                        .concat("bos" === e.kind ? 0.85 : 0.8, ")")),
                      r.stroke());
                    return;
                  }
                  P(
                    n,
                    "choch" === e.kind ? "CHOCH" : "BOS",
                    (p + b) / 2,
                    g ? f - 3 : f + 3,
                    x,
                    "center",
                    g ? "bottom" : "top",
                  );
                });
              }),
              i)
            )
              for (let e of this.p.paintZones(m)) {
                var p;
                let t = e.k,
                  l = n.Y(e.top),
                  i = n.Y(e.bottom);
                if (t <= 0 || null == l || null == i) continue;
                let s = Math.max(0, null != (p = n.X(e.fromTime)) ? p : 0),
                  c = n.zoneEnd;
                if (s >= c) continue;
                let h = Math.min(l, i),
                  u = Math.max(1, Math.abs(i - l)),
                  d = k(n, e, s, c, u, e.entry),
                  f = e.rgb,
                  m = F(t);
                if (m > 0) {
                  let e = A(s, c, t);
                  (!(function (e, t, l, i, n, r) {
                    if (!(r > 0.01)) return;
                    let { ctx: o, hr: a, vr: s, pr: c } = e,
                      h = t * a;
                    (o.save(), (o.globalCompositeOperation = x));
                    let u = o.createLinearGradient(0, l * s, 0, i * s);
                    (u.addColorStop(
                      0,
                      "rgba(".concat(n, ",").concat(0.35 * r, ")"),
                    ),
                      u.addColorStop(
                        0.5,
                        "rgba(".concat(y, ",").concat(0.75 * r, ")"),
                      ),
                      u.addColorStop(
                        1,
                        "rgba(".concat(n, ",").concat(0.35 * r, ")"),
                      ),
                      (o.strokeStyle = u),
                      (o.lineWidth = 2 * c),
                      (o.shadowColor = "rgba("
                        .concat(n, ",")
                        .concat(0.9 * r, ")")),
                      (o.shadowBlur = 12 * c),
                      o.beginPath(),
                      o.moveTo(h, l * s),
                      o.lineTo(h, i * s),
                      o.stroke(),
                      o.restore());
                  })(n, e, h, h + u, f, m),
                    I(n, e, h, W(c - s), f, 0.8 * m),
                    I(n, e, h + u, W(c - s), f, 0.8 * m));
                }
                B(n, t, s, c, !0, () => {
                  if (
                    ((r.font = n.font(8, 700)),
                    (r.textAlign = "right"),
                    (r.fillStyle = "rgba(".concat(e.ink, ",0.95)")),
                    d.inside)
                  )
                    ((r.textBaseline = "middle"),
                      r.fillText(d.label, (c - 7) * o, (h + u / 2 + 0.5) * a));
                  else {
                    let t = "bear" !== e.dir;
                    ((r.textBaseline = t ? "bottom" : "top"),
                      r.fillText(
                        d.label,
                        (c - 3) * o,
                        (t ? h - 3 : h + u + 3) * a,
                      ));
                  }
                });
              }
            r.restore();
          });
        }
        constructor(e, t) {
          ((this.p = e), (this.part = t));
        }
      }
      class O {
        zOrder() {
          return this.z;
        }
        renderer() {
          return this.r;
        }
        constructor(e, t) {
          ((this.r = e), (this.z = t));
        }
      }
      let L = ["liquidity", "structure", "zones"];
      function U(e, t) {
        var l, i;
        return "zones" === e
          ? "zn:"
              .concat(t.kind, ":")
              .concat(t.top, ":")
              .concat(t.bottom, ":")
              .concat(t.fromTime)
          : "structure" === e
            ? "st:".concat(t.type, ":").concat(t.price, ":").concat(t.toTime)
            : "lq:"
                .concat(t.side, ":")
                .concat(t.price, ":")
                .concat(t.fromTime, ":")
                .concat(
                  null != (i = null == (l = t.sweep) ? void 0 : l.time)
                    ? i
                    : "",
                );
      }
      class q {
        setEnabled(e) {
          var t, l;
          this.enabled !== e &&
            ((this.enabled = e),
            (this.key = ""),
            e
              ? this.refresh()
              : ((this.map = null),
                (this.families = null),
                null == (l = this.onMap) || l.call(this, null)),
            null == (t = this.requestUpdate) || t.call(this));
        }
        setReveal(e) {
          var t;
          let l = this.reveal;
          ((this.reveal = e),
            ("none" === e || ("object" == typeof e && "object" != typeof l)) &&
              (this.seen.clear(), this.anims.clear(), this.entrySeen.clear()),
            "none" !== e && this.sync("object" == typeof l),
            null == (t = this.requestUpdate) || t.call(this));
        }
        setExternalMap(e) {
          var t, l;
          ((this.external = null != e),
            (this.key = ""),
            e
              ? ((this.map = e),
                (this.families = (0, i.Tj)(e)),
                "all" === this.reveal && this.sync(!1),
                null == (l = this.onMap) || l.call(this, e))
              : this.refresh(),
            null == (t = this.requestUpdate) || t.call(this));
        }
        shown() {
          return "none" === this.reveal ? null : this.families;
        }
        setEntries(e) {
          var t, l, i;
          if (
            e.length === this.entries.length &&
            e.every(
              (e, t) =>
                e.top === this.entries[t].top &&
                e.bottom === this.entries[t].bottom &&
                e.type === this.entries[t].type &&
                e.time === this.entries[t].time &&
                e.rgb === this.entries[t].rgb,
            )
          )
            return;
          this.entries = e.slice();
          let n =
              null == (t = (l = window).matchMedia)
                ? void 0
                : t.call(l, "(prefers-reduced-motion: reduce)").matches,
            r = "object" == typeof this.reveal,
            o = performance.now();
          for (let e of this.entries) {
            let t = S(e);
            this.entrySeen.has(t) ||
              (this.entrySeen.add(t), r && !n && this.anims.set(t, o));
          }
          (this.anims.size &&
            !this.raf &&
            "undefined" != typeof requestAnimationFrame &&
            (this.raf = requestAnimationFrame(this.tick)),
            null == (i = this.requestUpdate) || i.call(this));
        }
        entryIndexes() {
          var e;
          let t = new Set(),
            l = null == (e = this.families) ? void 0 : e.zones;
          if (!(null == l ? void 0 : l.length)) return t;
          for (let e of this.entries) {
            let i = n(l, e);
            i >= 0 && t.add(i);
          }
          return t;
        }
        entryProgress(e, t) {
          if ("none" === this.reveal) return 0;
          let l = this.anims.get(S(e));
          if (null == l) return 1;
          let i = (t - l) / 950;
          return i >= 1 ? 1 : i <= 0 ? 0.001 : (0, r.rn)(i);
        }
        paintZones(e) {
          v();
          let t = this.shown();
          if (!t) return [];
          let l = new Map(),
            i = [];
          for (let e of this.entries) {
            let r = n(t.zones, e);
            r >= 0 && !l.has(r) ? l.set(r, e) : r < 0 && i.push(e);
          }
          let r = t.zones.map((t, i) => {
            var n;
            let r = l.get(i),
              o =
                null != (n = null == r ? void 0 : r.rgb)
                  ? n
                  : "fvg" === t.kind
                    ? f
                    : m;
            return {
              kind: t.kind,
              dir: t.dir,
              top: t.top,
              bottom: t.bottom,
              fromTime: t.fromTime,
              k: Math.max(
                this.progress("zones", i, e),
                r ? this.entryProgress(r, e) : 0,
              ),
              entry: !!r,
              rgb: o,
              ink: (null == r ? void 0 : r.rgb)
                ? w(r.rgb)
                : "fvg" === t.kind
                  ? p
                  : b,
            };
          });
          for (let t of i) {
            var o, a;
            let l = T(t.type),
              i = null != (o = t.rgb) ? o : "fvg" === l ? f : m;
            r.push({
              kind: l,
              word: t.type ? M[t.type] : void 0,
              dir: "bear" === t.bias ? "bear" : "bull",
              top: t.top,
              bottom: t.bottom,
              fromTime: null != (a = t.time) ? a : 0,
              k: this.entryProgress(t, e),
              entry: !0,
              rgb: i,
              ink: w(i),
            });
          }
          return r;
        }
        progress(e, t, l) {
          var i;
          let n = this.reveal;
          if ("none" === n || ("all" !== n && t >= n[e])) return 0;
          let o = null == (i = this.families) ? void 0 : i[e],
            a = null == o ? void 0 : o[t];
          if (!a) return 0;
          let s = this.anims.get(U(e, a));
          if (null == s) return 1;
          let c = (l - s) / 950;
          return c >= 1 ? 1 : c <= 0 ? 0.001 : (0, r.rn)(c);
        }
        sync(e) {
          var t, l;
          let i = this.reveal,
            n = this.families;
          if ("none" === i || !n) return;
          let r =
              null == (t = (l = window).matchMedia)
                ? void 0
                : t.call(l, "(prefers-reduced-motion: reduce)").matches,
            o = performance.now();
          for (let t of L) {
            let l = n[t],
              a = "all" === i ? l.length : Math.min(l.length, i[t]);
            for (let i = 0; i < a; i++) {
              let n = U(t, l[i]);
              this.seen.has(n) ||
                (this.seen.add(n), e && !r && this.anims.set(n, o));
            }
          }
          this.anims.size &&
            !this.raf &&
            "undefined" != typeof requestAnimationFrame &&
            (this.raf = requestAnimationFrame(this.tick));
        }
        refresh() {
          var e, t;
          if (!this.enabled || !this.series || this.external) return;
          let l = this.series.data(),
            n = l.length;
          if (n < 2) {
            this.map &&
              ((this.map = null),
              (this.families = null),
              (this.key = ""),
              null == (t = this.onMap) || t.call(this, null));
            return;
          }
          let r = l[n - 2],
            o = ""
              .concat(n, ":")
              .concat(Number(l[0].time), ":")
              .concat(Number(r.time), ":")
              .concat(r.close);
          if (o === this.key) return;
          this.key = o;
          let a = [];
          for (let e of l)
            null != e.open &&
              null != e.high &&
              null != e.low &&
              null != e.close &&
              a.push({
                time: Number(e.time),
                open: e.open,
                high: e.high,
                low: e.low,
                close: e.close,
                volume: 0,
              });
          ((this.map = (0, i.lp)(a)),
            (this.families = (0, i.Tj)(this.map)),
            "all" === this.reveal && this.sync(!1),
            null == (e = this.onMap) || e.call(this, this.map));
        }
        attached(e) {
          ((this.series = e.series),
            (this.chart = e.chart),
            (this.requestUpdate = e.requestUpdate),
            this.refresh());
        }
        detached() {
          (this.raf && cancelAnimationFrame(this.raf),
            (this.raf = 0),
            (this.series = null),
            (this.chart = null),
            (this.requestUpdate = void 0));
        }
        updateAllViews() {
          this.refresh();
        }
        paneViews() {
          return this.views;
        }
        constructor() {
          ((this.series = null),
            (this.chart = null),
            (this.map = null),
            (this.families = null),
            (this.onMap = null),
            (this.enabled = !1),
            (this.external = !1),
            (this.reveal = "none"),
            (this.entries = []),
            (this.entrySeen = new Set()),
            (this.seen = new Set()),
            (this.anims = new Map()),
            (this.raf = 0),
            (this.key = ""),
            (this.tick = () => {
              var e;
              this.raf = 0;
              let t = performance.now();
              for (let [e, l] of this.anims)
                t - l >= 950 && this.anims.delete(e);
              (null == (e = this.requestUpdate) || e.call(this),
                this.anims.size &&
                  (this.raf = requestAnimationFrame(this.tick)));
            }),
            (this.views = [
              new O(new N(this), "bottom"),
              new O(new R(this, "lines"), "bottom"),
              new O(new R(this, "names"), "top"),
            ]));
        }
      }
    },
    78350: (e, t, l) => {
      l.d(t, { _3: () => o, nv: () => i, zZ: () => a });
      let i = 12;
      class n {
        span(e) {
          let t = this.p.chart,
            l = this.p.series,
            n = this.p.spec;
          if (!t || !l || !n || null == n.startTime) return null;
          let r = l.data();
          if (!r.length) return null;
          let o = n.startTime,
            a = -1;
          for (let e = r.length - 1; e >= 0; e--) {
            let t = r[e].time;
            if ("number" == typeof t && t <= o) {
              a = e;
              break;
            }
          }
          a < 0 && (a = 0);
          let s = t.timeScale(),
            c = s.logicalToCoordinate(a),
            h = s.logicalToCoordinate(r.length - 1 + i);
          return null == c || null == h ? null : { x0: c * e, x1: h * e };
        }
        draw(e) {
          let t = this.p.spec,
            l = this.p.series;
          t &&
            l &&
            e.useBitmapCoordinateSpace((e) => {
              let {
                  context: i,
                  bitmapSize: n,
                  horizontalPixelRatio: r,
                  verticalPixelRatio: o,
                } = e,
                a = this.span(r);
              if (!a) return;
              let s = Math.max(0, a.x0),
                c = Math.min(n.width, a.x1);
              if (c <= s) return;
              let h = (e) => {
                  let t = l.priceToCoordinate(e);
                  return null != t && Number.isFinite(t) ? t * o : null;
                },
                u = h(t.entry),
                d = h(t.stop),
                f = h(t.target);
              if (null == u) return;
              i.save();
              let m = (e, t) => {
                if (null == e) return;
                let l = Math.max(0, Math.min(u, e)),
                  r = Math.min(n.height, Math.max(u, e));
                r <= l ||
                  ((i.fillStyle = "rgba(".concat(t, ",").concat(0.1, ")")),
                  i.fillRect(s, l, c - s, r - l));
              };
              (m(d, "239,68,68"), m(f, "34,197,94"), i.restore());
            });
        }
        constructor(e) {
          this.p = e;
        }
      }
      class r {
        zOrder() {
          return "bottom";
        }
        renderer() {
          return this._r;
        }
        constructor(e) {
          this._r = new n(e);
        }
      }
      class o {
        attached(e) {
          ((this.series = e.series), (this.chart = e.chart));
        }
        detached() {
          ((this.series = null), (this.chart = null));
        }
        paneViews() {
          return this._views;
        }
        update(e) {
          this.spec = e;
        }
        constructor(e) {
          ((this.spec = e),
            (this.series = null),
            (this.chart = null),
            (this._views = [new r(this)]));
        }
      }
      function a(e, t) {
        let l = (t) => {
            var l;
            return null == (l = e.find((e) => e.kind === t)) ? void 0 : l.price;
          },
          i = l("entry"),
          n = l("sl"),
          r = l("tp1"),
          o = l("tp2");
        if (null == i || null == n || n === i) return null;
        let a = n < i,
          s = [r, o].filter((e) => null != e && Number.isFinite(e));
        if (!s.length) return null;
        let c = a ? Math.max(...s) : Math.min(...s);
        return (a ? c > i : c < i)
          ? { entry: i, stop: n, target: c, startTime: t }
          : null;
      }
    },
    82280: (e, t, l) => {
      l.d(t, { KG: () => p });
      var i = l(62347),
        n = l(20955),
        r = l(57047);
      function o(e, t) {
        let l = e.replace("#", ""),
          i = parseInt(
            3 === l.length
              ? l
                  .split("")
                  .map((e) => e + e)
                  .join("")
              : l.slice(0, 6),
            16,
          );
        return "rgba("
          .concat((i >> 16) & 255, ",")
          .concat((i >> 8) & 255, ",")
          .concat(255 & i, ",")
          .concat(t, ")");
      }
      let a = {
          serif: 'Georgia, "Times New Roman", serif',
          mono: 'ui-monospace, "SF Mono", Menlo, monospace',
          rounded: '"SF Pro Rounded", "Segoe UI", system-ui, sans-serif',
          condensed: '"Arial Narrow", "Roboto Condensed", sans-serif',
        },
        s = (e) => {
          var t;
          return null != (t = e && "sans" !== e ? a[e] : void 0)
            ? t
            : (0, n.Js)();
        };
      function c(e, t, l, i, n, r) {
        let o = Math.max(0, Math.min(r, Math.min(i, n) / 2));
        if ((e.beginPath(), o <= 0)) return void e.rect(t, l, i, n);
        (e.moveTo(t + o, l),
          e.arcTo(t + i, l, t + i, l + n, o),
          e.arcTo(t + i, l + n, t, l + n, o),
          e.arcTo(t, l + n, t, l, o),
          e.arcTo(t, l, t + i, l, o),
          e.closePath());
      }
      function h(e, t, l, i, n, r, o, a, s) {
        let h = Math.max(0, Math.min(r, Math.min(i, n) / 2));
        if (!o) return void c(e, t, l, i, n, h);
        let u =
            "t" === o || "b" === o
              ? t + i / 2
              : "tl" === o || "bl" === o
                ? t + 0.24 * i
                : "tr" === o || "br" === o
                  ? t + 0.76 * i
                  : "l" === o
                    ? t
                    : t + i,
          d =
            "l" === o || "r" === o
              ? l + n / 2
              : "t" === o || "tl" === o || "tr" === o
                ? l
                : l + n,
          f =
            "t" === o || "tl" === o || "tr" === o
              ? "top"
              : "b" === o || "bl" === o || "br" === o
                ? "bottom"
                : "l" === o
                  ? "left"
                  : "right",
          m = (t, l, i, n, r, o, c) => {
            if (c) {
              let c = i - t,
                h = n - l,
                f = Math.hypot(c, h) || 1,
                m = c / f,
                p = h / f,
                b = (u - t) * m + (d - l) * p,
                g = Math.min(s / 2, f / 2 - 1),
                x = t + m * (b = Math.max(g, Math.min(f - g, b))),
                y = l + p * b;
              (e.lineTo(x - m * g, y - p * g),
                e.lineTo(x + r * a, y + o * a),
                e.lineTo(x + m * g, y + p * g));
            }
            e.lineTo(i, n);
          };
        (e.beginPath(),
          e.moveTo(t + h, l),
          m(t + h, l, t + i - h, l, 0, -1, "top" === f),
          e.arcTo(t + i, l, t + i, l + h, h),
          m(t + i, l + h, t + i, l + n - h, 1, 0, "right" === f),
          e.arcTo(t + i, l + n, t + i - h, l + n, h),
          m(t + i - h, l + n, t + h, l + n, 0, 1, "bottom" === f),
          e.arcTo(t, l + n, t, l + n - h, h),
          m(t, l + n - h, t, l + h, -1, 0, "left" === f),
          e.arcTo(t, l, t + h, l, h),
          e.closePath());
      }
      function u(e, t, l, i, n, r, a, s) {
        let c =
            arguments.length > 8 && void 0 !== arguments[8] ? arguments[8] : 1,
          [h, u, d, f] =
            "down" === s
              ? [t, l, t, l + n]
              : "up" === s
                ? [t, l + n, t, l]
                : "right" === s
                  ? [t, l, t + i, l]
                  : [t + i, l, t, l],
          m = e.createLinearGradient(h, u, d, f),
          p = Math.min(1, Math.max(0.05, c));
        return (
          m.addColorStop(0, o(r, a)),
          p < 1 && m.addColorStop(1 - p, o(r, a)),
          m.addColorStop(1, o(r, 0.03 * a)),
          m
        );
      }
      function d(e, t, l) {
        e.setLineDash(t.dashed ? [6 * l, 5 * l] : []);
      }
      function f(e, t, l) {
        l && ((e.shadowColor = o(t, 0.9)), (e.shadowBlur = 10));
      }
      function m(e, t, l, i, n) {
        if (!i) return;
        let { vr: r } = n;
        ((e.font = "600 ".concat(n.size, "px ").concat(s(n.font))),
          (e.textAlign = "center"),
          (e.textBaseline = "middle"));
        let a = e.measureText(i).width + 8 * r * 2,
          h = n.size + 5 * r * 2;
        if (n.bg || n.border) {
          var u, d, f, m;
          let i = null != (u = n.cardOpacity) ? u : 0.92;
          (n.glow &&
            ((e.shadowColor = o(
              null != (f = null != (d = n.border) ? d : n.bg) ? f : n.color,
              0.8,
            )),
            (e.shadowBlur = n.glow * r)),
            c(
              e,
              t - a / 2,
              l - h / 2,
              a,
              h,
              (null != (m = n.radius) ? m : 6) * r,
            ),
            n.bg && ((e.fillStyle = o(n.bg, i)), e.fill()),
            (e.shadowBlur = 0),
            n.border &&
              ((e.lineWidth = 1.4 * r),
              (e.strokeStyle = o(n.border, i)),
              e.stroke()));
        } else
          n.glow &&
            ((e.shadowColor = o(n.color, 0.85)), (e.shadowBlur = n.glow * r));
        ((e.fillStyle = n.color),
          e.fillText(i, t, l + 0.5 * r),
          (e.shadowBlur = 0));
      }
      function p(e, t, l) {
        var a, p;
        let {
          px: b,
          X: g,
          Y: x,
          rightEdge: y,
          hr: v,
          vr: w,
          selected: T,
          bars: M,
          tradeYs: S,
        } = l;
        switch (t.kind) {
          case "arrow":
            !(function (e, t, l, i, r, a) {
              var s, c, h, u;
              let m = t.points.map(l).filter(Boolean);
              if (m.length < 2) return;
              let p = (null != (s = t.width) ? s : 2.5) * i,
                b = null != (c = t.opacity) ? c : 1;
              if (t.fade) {
                let l = m[0],
                  i = m[m.length - 1],
                  n = e.createLinearGradient(l.x, l.y, i.x, i.y);
                (n.addColorStop(0, o(t.color, 0.06 * b)),
                  n.addColorStop(0.55, o(t.color, 0.45 * b)),
                  n.addColorStop(1, o(t.color, b)),
                  (e.strokeStyle = n));
              } else e.strokeStyle = o(t.color, b);
              ((e.lineWidth = p),
                (e.lineJoin = "round"),
                (e.lineCap = "round"),
                d(e, t, i),
                f(e, t.color, a));
              let g = m[m.length - 1],
                x = m[m.length - 2],
                y = Math.atan2(g.y - x.y, g.x - x.x),
                v = Math.max(9 * i, 3.4 * p),
                w = g.x - Math.cos(y) * v * 0.6,
                T = g.y - Math.sin(y) * v * 0.6,
                M = [...m.slice(0, -1), { x: w, y: T }];
              if (
                (e.beginPath(),
                e.moveTo(M[0].x, M[0].y),
                t.smooth && M.length > 2)
              ) {
                for (let t = 1; t < M.length - 1; t++) {
                  let l = (M[t].x + M[t + 1].x) / 2,
                    i = (M[t].y + M[t + 1].y) / 2;
                  e.quadraticCurveTo(M[t].x, M[t].y, l, i);
                }
                e.lineTo(M[M.length - 1].x, M[M.length - 1].y);
              } else
                for (let t = 1; t < M.length; t++) e.lineTo(M[t].x, M[t].y);
              (e.stroke(),
                e.setLineDash([]),
                (e.fillStyle = o(t.color, b)),
                e.beginPath(),
                e.moveTo(g.x, g.y),
                e.lineTo(
                  g.x - Math.cos(y - Math.PI / 7) * v,
                  g.y - Math.sin(y - Math.PI / 7) * v,
                ),
                e.lineTo(
                  g.x - Math.cos(y + Math.PI / 7) * v,
                  g.y - Math.sin(y + Math.PI / 7) * v,
                ),
                e.closePath(),
                e.fill(),
                t.label &&
                  ((e.font = "700 "
                    .concat((null != (h = t.labelSize) ? h : 11) * r, "px ")
                    .concat((0, n.Js)())),
                  (e.fillStyle = o(
                    null != (u = t.labelColor) ? u : t.color,
                    b,
                  )),
                  (e.textAlign = "left"),
                  (e.textBaseline = "bottom"),
                  e.fillText(t.label, m[0].x + 4 * i, m[0].y - 6 * r)));
            })(e, t, b, v, w, T);
            break;
          case "rect":
            !(function (e, t, l, i, r, a) {
              var s, c, h, m, p, b, g;
              let x = l(t.a),
                y = l(t.b);
              if (!x || !y) return;
              let v = Math.min(x.x, y.x),
                w = Math.min(x.y, y.y),
                T = Math.abs(y.x - x.x),
                M = Math.abs(y.y - x.y);
              if (T < 1 || M < 1) return;
              let S = Math.max(
                  0,
                  Math.min((null != (s = t.radius) ? s : 0) * i, T / 2, M / 2),
                ),
                k = () => {
                  (e.beginPath(),
                    "function" == typeof e.roundRect
                      ? e.roundRect(v, w, T, M, S)
                      : e.rect(v, w, T, M));
                };
              ((e.fillStyle = t.fade
                ? u(
                    e,
                    v,
                    w,
                    T,
                    M,
                    t.color,
                    null != (c = t.opacity) ? c : 0.16,
                    t.fade,
                    t.fadeSize,
                  )
                : o(t.color, null != (h = t.opacity) ? h : 0.16)),
                k(),
                e.fill());
              let C = t.borderSides,
                P = Array.isArray(C) && C.length < 4;
              (!1 !== t.border && P
                ? ((e.strokeStyle = o(t.color, 0.9)),
                  (e.lineWidth = (null != (m = t.width) ? m : 1.5) * i),
                  d(e, t, i),
                  f(e, t.color, a),
                  e.beginPath(),
                  C.includes("top") && (e.moveTo(v, w), e.lineTo(v + T, w)),
                  C.includes("bottom") &&
                    (e.moveTo(v, w + M), e.lineTo(v + T, w + M)),
                  C.includes("left") && (e.moveTo(v, w), e.lineTo(v, w + M)),
                  C.includes("right") &&
                    (e.moveTo(v + T, w), e.lineTo(v + T, w + M)),
                  e.stroke())
                : !1 !== t.border
                  ? ((e.strokeStyle = o(t.color, 0.9)),
                    (e.lineWidth = (null != (p = t.width) ? p : 1.5) * i),
                    d(e, t, i),
                    f(e, t.color, a),
                    k(),
                    e.stroke())
                  : a &&
                    ((e.strokeStyle = o(t.color, 0.5)),
                    (e.lineWidth = +i),
                    e.setLineDash([4 * i, 4 * i]),
                    k(),
                    e.stroke()),
                (e.shadowBlur = 0),
                t.label &&
                  ((e.font = "700 "
                    .concat((null != (b = t.labelSize) ? b : 11.5) * r, "px ")
                    .concat((0, n.Js)())),
                  (e.fillStyle = null != (g = t.labelColor) ? g : t.color),
                  (e.textAlign = "center"),
                  (e.textBaseline = "middle"),
                  e.fillText(
                    t.label.toUpperCase(),
                    v + T / 2,
                    w + M / 2,
                    T - 8 * i,
                  )));
            })(e, t, b, v, w, T);
            break;
          case "rr":
            !(function (e, t, l, i, r, a, s) {
              var c, h, d, m;
              let p = l(Math.min(t.from, t.to)),
                b = l(Math.max(t.from, t.to)),
                g = i(t.entry),
                x = i(t.stop),
                y = i(t.target);
              if (null == p || null == b || null == g || null == x || null == y)
                return;
              let v = b - p;
              if (v < 1) return;
              let w = null != (c = t.opacity) ? c : 0.15,
                T = Math.min(g, y),
                M = Math.abs(y - g),
                S = Math.min(g, x),
                k = Math.abs(x - g);
              ((e.fillStyle = t.fade
                ? u(e, p, T, v, M, "#10b981", w, t.fade, t.fadeSize)
                : o("#10b981", w)),
                e.fillRect(p, T, v, M),
                (e.fillStyle = t.fade
                  ? u(e, p, S, v, k, "#ef4444", 0.9 * w, t.fade, t.fadeSize)
                  : o("#ef4444", 0.9 * w)),
                e.fillRect(p, S, v, k));
              let C = (l, i, n) => {
                var o;
                ((e.strokeStyle = i),
                  (e.lineWidth = (null != (o = t.width) ? o : 1.5) * r),
                  e.setLineDash(n ? [5 * r, 4 * r] : []),
                  e.beginPath(),
                  e.moveTo(p, l),
                  e.lineTo(b, l),
                  e.stroke());
              };
              if (
                (!1 !== t.border
                  ? (f(e, "#10b981", s),
                    C(y, "rgba(16,185,129,.95)", !0),
                    (e.shadowBlur = 0),
                    C(x, "rgba(239,68,68,.95)", !0),
                    C(g, o(t.color || "#e8b40b", 0.95), !1))
                  : s && C(g, o(t.color || "#e8b40b", 0.35), !0),
                !1 === t.showLabels)
              )
                return;
              ((e.textBaseline = "middle"),
                (e.textAlign = "right"),
                (e.font = "700 "
                  .concat((null != (h = t.labelSize) ? h : 10.5) * a, "px ")
                  .concat((0, n.Js)())));
              let P = 6 * r;
              ((e.fillStyle = "rgba(16,185,129,1)"),
                e.fillText("TARGET", b - P, y + (y < g ? -8 * a : 8 * a)),
                (e.fillStyle = "rgba(239,68,68,1)"),
                e.fillText("STOP LOSS", b - P, x + (x > g ? 8 * a : -8 * a)),
                (e.fillStyle = o(
                  null != (m = null != (d = t.labelColor) ? d : t.color)
                    ? m
                    : "#e8b40b",
                  1,
                )),
                e.fillText(
                  t.label ? t.label.toUpperCase() : "ENTRY",
                  b - P,
                  g - 8 * a,
                ));
            })(e, t, g, x, v, w, T);
            break;
          case "pd":
            !(function (e, t, l, i, r, a, s) {
              var c, h, u, d, m, p, b;
              let g = l(Math.min(t.from, t.to)),
                x = l(Math.max(t.from, t.to)),
                y = Math.max(t.high, t.low),
                v = Math.min(t.high, t.low),
                w = i(y),
                T = i(v),
                M = i((y + v) / 2);
              if (null == g || null == x || null == w || null == T || null == M)
                return;
              let S = x - g;
              if (S < 1) return;
              let k = null != (u = t.opacity) ? u : 0.12,
                C = t.color || "#ef4444",
                P = t.discountColor || "#22c55e";
              ((e.fillStyle = o(C, k)),
                e.fillRect(g, w, S, Math.max(0, M - w)),
                (e.fillStyle = o(P, k)),
                e.fillRect(g, M, S, Math.max(0, T - M)));
              let z = (l, i) => {
                var n;
                ((e.strokeStyle = i),
                  (e.lineWidth = (null != (n = t.width) ? n : 1.5) * r),
                  e.setLineDash(!1 === t.dashed ? [] : [5 * r, 4 * r]),
                  e.beginPath(),
                  e.moveTo(g, l),
                  e.lineTo(x, l),
                  e.stroke());
              };
              (f(e, C, s),
                z(w, o(C, 0.95)),
                (e.shadowBlur = 0),
                z(T, o(P, 0.95)),
                !1 !== t.showEq && z(M, "rgba(229,231,235,0.75)"));
              let B = null != (d = t.labelOpacity) ? d : 0.9;
              if (B <= 0.02) return;
              let I = (null != (m = t.labelSize) ? m : 11.5) * a;
              ((e.font = "700 ".concat(I, "px ").concat((0, n.Js)())),
                (e.textBaseline = "middle"));
              let F = 8 * r,
                W = null != (p = t.textAlign) ? p : "right",
                A = "left" === W ? g + F : "center" === W ? (g + x) / 2 : x - F;
              ((e.textAlign =
                "left" === W ? "left" : "center" === W ? "center" : "right"),
                (e.fillStyle = o(C, B)),
                e.fillText(
                  (
                    (null == (c = t.premiumLabel) ? void 0 : c.trim()) ||
                    "PREMIUM"
                  ).toUpperCase(),
                  A,
                  (w + M) / 2,
                ),
                (e.fillStyle = o(P, B)),
                e.fillText(
                  (
                    (null == (h = t.discountLabel) ? void 0 : h.trim()) ||
                    "DISCOUNT"
                  ).toUpperCase(),
                  A,
                  (M + T) / 2,
                ),
                !1 !== t.showEq &&
                  ((e.fillStyle = "rgba(229,231,235,".concat(B, ")")),
                  e.fillText(
                    (
                      (null == (b = t.eqLabel) ? void 0 : b.trim()) ||
                      "EQUILIBRIUM"
                    ).toUpperCase(),
                    A,
                    M - 0.75 * I,
                  )));
            })(e, t, g, x, v, w, T);
            break;
          case "line":
            !(function (e, t, l, i, r, a, s) {
              var c, h, u, m, p;
              let b = l(t.a),
                g = l(t.b);
              if (!b || !g) return;
              let [x, y] = b.x <= g.x ? [b, g] : [g, b],
                v = y.x - x.x,
                w = y.y - x.y,
                T = x.x,
                M = x.y,
                S = y.x,
                k = y.y;
              if (v > 0.5) {
                let e = w / v;
                (t.extendLeft && ((M = x.y - x.x * e), (T = 0)),
                  t.extendRight && ((k = y.y + (i - y.x) * e), (S = i)));
              }
              let C = null != (c = t.opacity) ? c : 1;
              if (t.fade) {
                let l = e.createLinearGradient(T, M, S, k),
                  i = "right" === t.fade,
                  n = Math.min(
                    1,
                    Math.max(0.05, null != (h = t.fadeSize) ? h : 1),
                  ),
                  r = o(t.color, C),
                  a = o(t.color, 0.03 * C);
                (l.addColorStop(0, i ? r : a),
                  n < 1 && l.addColorStop(i ? 1 - n : n, r),
                  l.addColorStop(1, i ? a : r),
                  (e.strokeStyle = l));
              } else e.strokeStyle = o(t.color, C);
              if (
                ((e.lineWidth = (null != (u = t.width) ? u : 1.5) * r),
                (e.lineCap = "round"),
                d(e, t, r),
                f(e, t.color, s),
                e.beginPath(),
                e.moveTo(T, M),
                e.lineTo(S, k),
                e.stroke(),
                (e.shadowBlur = 0),
                t.label)
              ) {
                e.save();
                let l = Math.atan2(k - M, S - T),
                  i = (T + S) / 2,
                  r = (M + k) / 2;
                (e.translate(i, r),
                  e.rotate(l),
                  (e.font = "700 "
                    .concat((null != (m = t.labelSize) ? m : 10.5) * a, "px ")
                    .concat((0, n.Js)())),
                  (e.fillStyle = o(
                    null != (p = t.labelColor) ? p : t.color,
                    C,
                  )),
                  (e.textAlign = "center"));
                let s = "below" === t.labelPos;
                ((e.textBaseline = s ? "top" : "bottom"),
                  e.fillText(t.label.toUpperCase(), 0, s ? 5 * a : -5 * a),
                  e.restore());
              }
            })(e, t, b, y, v, w, T);
            break;
          case "hline":
            !(function (e, t, l, i, r, o, a, s, c) {
              var h, u, m, p, b;
              let g =
                  arguments.length > 9 &&
                  void 0 !== arguments[9] &&
                  arguments[9],
                x = i(t.price);
              if (null == x) return;
              let y =
                  null != t.from
                    ? Math.max(0, null != (h = l(t.from)) ? h : 0)
                    : 0,
                v = r;
              if (null != t.from)
                for (let e of c) {
                  let i = e.time;
                  if (
                    i > t.from &&
                    null != e.high &&
                    null != e.low &&
                    e.high > t.price &&
                    e.low < t.price
                  ) {
                    let e = l(i);
                    v = null != e ? Math.min(e, r) : y;
                    break;
                  }
                }
              if (
                (v > y + 0.5 &&
                  !g &&
                  ((e.strokeStyle = t.color),
                  (e.lineWidth = (null != (u = t.width) ? u : 1.5) * o),
                  d(e, { dashed: null == (m = t.dashed) || m }, o),
                  f(e, t.color, s),
                  e.beginPath(),
                  e.moveTo(y, x),
                  e.lineTo(v, x),
                  e.stroke(),
                  (e.shadowBlur = 0)),
                t.label)
              ) {
                ((e.font = "700 "
                  .concat((null != (p = t.labelSize) ? p : 10.5) * a, "px ")
                  .concat((0, n.Js)())),
                  (e.fillStyle = null != (b = t.labelColor) ? b : t.color),
                  (e.textAlign = "left"));
                let l = "below" === t.labelPos;
                ((e.textBaseline = l ? "top" : "bottom"),
                  e.fillText(
                    t.label.toUpperCase(),
                    y + 8 * o,
                    l ? x + 4 * a : x - 4 * a,
                  ));
              }
            })(
              e,
              t,
              g,
              x,
              y,
              v,
              w,
              T,
              M,
              ((a = x(t.price)),
              null != a &&
                !!(null == S ? void 0 : S.length) &&
                (0, i.A6)(a, S)),
            );
            break;
          case "text":
            let k = b(t.at);
            k &&
              (e.translate(k.x, k.y),
              t.rotation && e.rotate((t.rotation * Math.PI) / 180),
              (e.font = ""
                .concat(t.bold ? 700 : 500, " ")
                .concat(t.size * w, "px ")
                .concat((0, n.Js)())),
              (e.fillStyle = o(t.color, null != (p = t.opacity) ? p : 1)),
              (e.textAlign = "center"),
              (e.textBaseline = "middle"),
              f(e, t.color, T),
              e.fillText(t.text, 0, 0));
            break;
          case "mark":
            !(function (e, t, l, i, r) {
              var a, s, c, h, u;
              let d = l(t.at);
              if (!d) return;
              let m = (null != (a = t.size) ? a : 26) * i,
                p = null != (s = t.opacity) ? s : 1,
                b = null != (c = t.stretch) ? c : 1;
              (e.translate(d.x, d.y),
                t.rotation && e.rotate((t.rotation * Math.PI) / 180),
                r
                  ? f(e, t.color, !0)
                  : t.glow &&
                    ((e.shadowColor = o(t.color, 0.85)),
                    (e.shadowBlur = t.glow * i)));
              let g =
                null != t.width
                  ? Math.max(0.5, t.width) * i
                  : Math.max(2, 0.11 * m);
              if (
                ((e.strokeStyle = o(t.color, p)),
                (e.lineWidth = g),
                (e.lineCap = "round"),
                (e.lineJoin = "round"),
                !1 === t.dashed
                  ? e.setLineDash([])
                  : e.setLineDash([0.17 * m, 0.15 * m]),
                e.beginPath(),
                e.moveTo(-(0.55 * m) * b, 0),
                e.lineTo(0.12 * m, 0),
                e.stroke(),
                e.setLineDash([]),
                (e.fillStyle = o(t.color, p)),
                e.beginPath(),
                e.moveTo(0.56 * m, 0),
                e.lineTo(0.08 * m, -(0.27 * m)),
                e.quadraticCurveTo(0.3 * m, 0, 0.08 * m, 0.27 * m),
                e.closePath(),
                e.fill(),
                (e.lineWidth = Math.max(1, 0.5 * g)),
                e.stroke(),
                t.rotation && e.rotate((-t.rotation * Math.PI) / 180),
                t.label)
              ) {
                e.shadowBlur = 0;
                let l = (null != (h = t.labelSize) ? h : 11) * i;
                ((e.font = "600 ".concat(l, "px ").concat((0, n.Js)())),
                  (e.textAlign = "center"),
                  (e.textBaseline = "top"),
                  (e.fillStyle = o(
                    null != (u = t.labelColor) ? u : t.color,
                    Math.min(1, p),
                  )),
                  e.fillText(t.label, 0, 0.58 * m + 4 * i));
              }
            })(e, t, b, w, T);
            break;
          case "labelLine":
            !(function (e, t, l, i, n, a) {
              var c, h, u, p, b, g;
              let x = l(t.a),
                y = l(t.b);
              if (!x || !y) return;
              let v = null != (c = t.opacity) ? c : 1;
              if (
                (a
                  ? f(e, t.color, !0)
                  : t.glow &&
                    ((e.shadowColor = o(t.color, 0.85)),
                    (e.shadowBlur = t.glow * n)),
                t.fade)
              ) {
                let l = e.createLinearGradient(x.x, x.y, y.x, y.y),
                  i = "right" === t.fade;
                (l.addColorStop(0, o(t.color, i ? v : 0.05 * v)),
                  l.addColorStop(1, o(t.color, i ? 0.05 * v : v)),
                  (e.strokeStyle = l));
              } else e.strokeStyle = o(t.color, v);
              ((e.lineWidth = (null != (h = t.width) ? h : 1.6) * i),
                (e.lineCap = "round"),
                d(e, t, i));
              let w = (null != (u = t.textSize) ? u : 12) * n;
              e.font = "600 ".concat(w, "px ").concat(s(t.font));
              let T = t.text ? e.measureText(t.text).width + 16 * n : 0,
                M = t.text ? T / 2 + 4 * n : 0,
                S = Math.hypot(y.x - x.x, y.y - x.y);
              if (S > 2 * M + 2) {
                let t = (y.x - x.x) / S,
                  l = (y.y - x.y) / S,
                  i = (x.x + y.x) / 2,
                  n = (x.y + y.y) / 2;
                (e.beginPath(),
                  e.moveTo(x.x, x.y),
                  e.lineTo(i - t * M, n - l * M),
                  e.moveTo(i + t * M, n + l * M),
                  e.lineTo(y.x, y.y),
                  e.stroke());
              }
              (e.setLineDash([]),
                (e.shadowBlur = 0),
                m(e, (x.x + y.x) / 2, (x.y + y.y) / 2, t.text, {
                  color: o(
                    (0, r.Iw)(null != (p = t.textColor) ? p : "#ffffff"),
                    v,
                  ),
                  size: (null != (b = t.textSize) ? b : 12) * n,
                  font: t.font,
                  bg: t.cardBg,
                  border: null != (g = t.cardBorder) ? g : t.color,
                  radius: t.cardRadius,
                  cardOpacity: t.cardOpacity,
                  glow: a ? 0 : t.glow,
                  vr: n,
                }));
            })(e, t, b, v, w, T);
            break;
          case "circle":
            !(function (e, t, l, i, n, r) {
              var a, c, h, p, b, g, x, y, v;
              let w = l(t.a),
                T = l(t.b);
              if (!w || !T) return;
              let M = (w.x + T.x) / 2,
                S = (w.y + T.y) / 2,
                k = Math.abs(T.x - w.x) / 2,
                C = Math.abs(T.y - w.y) / 2,
                P = null != (a = t.opacity) ? a : 1;
              if (
                (r
                  ? f(e, t.color, !0)
                  : t.glow &&
                    ((e.shadowColor = o(t.color, 0.85)),
                    (e.shadowBlur = t.glow * n)),
                e.beginPath(),
                e.ellipse(
                  M,
                  S,
                  Math.max(1, k),
                  Math.max(1, C),
                  0,
                  0,
                  2 * Math.PI,
                ),
                t.fillOpacity)
              ) {
                if (t.fade) {
                  let l = { x: M - k, y: S - C, w: 2 * k, h: 2 * C };
                  e.fillStyle = u(
                    e,
                    l.x,
                    l.y,
                    l.w,
                    l.h,
                    t.color,
                    P * t.fillOpacity,
                    t.fade,
                  );
                } else e.fillStyle = o(t.color, P * t.fillOpacity);
                e.fill();
              }
              if (
                ((e.lineWidth = (null != (c = t.width) ? c : 2) * i),
                d(e, t, i),
                (e.strokeStyle = o(t.color, P)),
                e.stroke(),
                e.setLineDash([]),
                (e.shadowBlur = 0),
                t.text)
              ) {
                let l = null != (h = t.textPos) ? h : "below",
                  i = 6 * n,
                  r =
                    "left" === l
                      ? M - k - i - 2 * n
                      : "right" === l
                        ? M + k + i + 2 * n
                        : M,
                  a =
                    "above" === l
                      ? S - C - i - (null != (p = t.textSize) ? p : 12) * n
                      : "below" === l
                        ? S + C + i + (null != (b = t.textSize) ? b : 12) * n
                        : S,
                  c =
                    "left" === l ? "right" : "right" === l ? "left" : "center";
                t.cardBg || t.cardBorder || "center" === c
                  ? m(
                      e,
                      "left" === l
                        ? r - e.measureText(t.text).width / 2
                        : "right" === l
                          ? r + e.measureText(t.text).width / 2
                          : r,
                      a,
                      t.text,
                      {
                        color: o(null != (g = t.textColor) ? g : t.color, P),
                        size: (null != (x = t.textSize) ? x : 12) * n,
                        font: t.font,
                        bg: t.cardBg,
                        border: t.cardBorder,
                        radius: t.cardRadius,
                        cardOpacity: t.cardOpacity,
                        glow: 0,
                        vr: n,
                      },
                    )
                  : ((e.font = "600 "
                      .concat((null != (y = t.textSize) ? y : 12) * n, "px ")
                      .concat(s(t.font))),
                    (e.textAlign = c),
                    (e.textBaseline = "middle"),
                    (e.fillStyle = o(
                      null != (v = t.textColor) ? v : t.color,
                      P,
                    )),
                    e.fillText(t.text, r, a));
              }
            })(e, t, b, v, w, T);
            break;
          case "note":
            !(function (e, t, l, i, n, r) {
              var a, d, m, p, b, g, x, y, v, w, T, M, S, k, C, P, z;
              let B = l(t.at);
              if (!B) return;
              let I = (null != (a = t.w) ? a : 220) * i,
                F = 12 * i,
                W = 11 * n,
                A = (null != (d = t.titleSize) ? d : 14) * n,
                N = (null != (m = t.descSize) ? m : 12) * n,
                R = 6 * n,
                O = 1.42 * N,
                L = s(t.font),
                U = t.desc
                  ? (function (e, t, l, i, n) {
                      let r = (function (e) {
                          let t = /^#[0-9a-fA-F]{3,8}$/,
                            l = [],
                            i = 0;
                          for (; i < e.length;) {
                            var n;
                            let r = e.indexOf("[[", i);
                            if (r < 0) {
                              l.push({ text: e.slice(i) });
                              break;
                            }
                            let o = e.indexOf("]]", r + 2),
                              a = o < 0 ? null : e.slice(r + 2, o),
                              s =
                                null !=
                                (n = null == a ? void 0 : a.lastIndexOf("|"))
                                  ? n
                                  : -1;
                            if (o < 0 || null == a || s <= 0) {
                              (l.push({ text: e.slice(i, r + 2) }),
                                (i = r + 2));
                              continue;
                            }
                            r > i && l.push({ text: e.slice(i, r) });
                            let c = { text: a.slice(0, s) };
                            for (let e of a.slice(s + 1).split(";")) {
                              let l = e.trim(),
                                i = (
                                  l.includes(":")
                                    ? l.slice(0, l.indexOf(":"))
                                    : l
                                )
                                  .trim()
                                  .toLowerCase(),
                                n = l.includes(":")
                                  ? l.slice(l.indexOf(":") + 1).trim()
                                  : "";
                              "c" === i && t.test(n)
                                ? (c.color = n)
                                : "bg" === i && t.test(n)
                                  ? (c.bg = n)
                                  : "bd" === i && t.test(n)
                                    ? (c.bd = n)
                                    : "r" === i
                                      ? (c.radius = Math.min(
                                          24,
                                          Math.max(0, Number(n) || 0),
                                        ))
                                      : "s" === i
                                        ? (c.size = Math.min(
                                            48,
                                            Math.max(6, Number(n) || 0),
                                          ))
                                        : "b" === i
                                          ? (c.bold = !0)
                                          : "fade" === i &&
                                            (c.fade =
                                              "left" === n ? "left" : "right");
                            }
                            (l.push(c), (i = o + 2));
                          }
                          return l.filter((e) => e.text.length > 0);
                        })(t),
                        o = [],
                        a = [],
                        s = 0,
                        c = (t, l) => {
                          var r;
                          return (
                            (e.font = ""
                              .concat(t.bold ? 700 : 500, " ")
                              .concat(
                                (null != (r = t.size) ? r : i / 1) * 1,
                                "px ",
                              )
                              .concat(n)),
                            e.measureText(l).width + (t.bg || t.bd ? 12 : 0)
                          );
                        };
                      for (let e of r)
                        for (let t of e.text.split("\n"))
                          for (let i of (t !== e.text.split("\n")[0] &&
                            (o.push(a), (a = []), (s = 0)),
                          t.split(/(\s+)/).filter((e) => e.length))) {
                            let t = { ...e, text: i },
                              n = c(t, i);
                            (s + n > l &&
                              a.length &&
                              (o.push(a), (a = []), (s = 0)),
                              a.push(t),
                              (s += n));
                          }
                      return (a.length && o.push(a), o.length ? o : [[]]);
                    })(e, t.desc, I - 2 * F, N, L)
                  : [],
                q = t.title ? 1.2 * A : 0,
                E = U.length * O,
                G = 2 * W + q + (t.title && U.length ? R : 0) + E;
              (e.save(),
                r
                  ? f(e, t.color, !0)
                  : t.glow
                    ? ((e.shadowColor = o(
                        null != (b = null != (p = t.border) ? p : t.bg)
                          ? b
                          : t.color,
                        0.85,
                      )),
                      (e.shadowBlur = t.glow * n))
                    : ((e.shadowColor = "rgba(0,0,0,0.45)"),
                      (e.shadowBlur = 16 * n),
                      (e.shadowOffsetY = 5 * n)),
                h(
                  e,
                  B.x,
                  B.y,
                  I,
                  G,
                  (null != (g = t.radius) ? g : 12) * n,
                  t.tail,
                  (null != (x = t.tailSize) ? x : 14) * n,
                  (null != (y = t.tailWidth) ? y : 16) * i,
                ));
              let j = null != (v = t.opacity) ? v : 0.97,
                D = null != (w = t.bg) ? w : "#0f1012";
              (t.fade
                ? (e.fillStyle = u(e, B.x, B.y, I, G, D, j, t.fade))
                : (e.fillStyle = o(D, j)),
                e.fill(),
                e.restore(),
                t.border &&
                  (h(
                    e,
                    B.x,
                    B.y,
                    I,
                    G,
                    (null != (T = t.radius) ? T : 12) * n,
                    t.tail,
                    (null != (M = t.tailSize) ? M : 14) * n,
                    (null != (S = t.tailWidth) ? S : 16) * i,
                  ),
                  (e.lineWidth = 1.3 * n),
                  (e.strokeStyle = o(t.border, t.fade ? 0.85 * j : j)),
                  e.stroke()));
              let V = B.y + W;
              if (t.title) {
                ((e.font = "700 ".concat(A, "px ").concat(L)),
                  (e.textBaseline = "top"));
                let l = null != (k = t.titleAlign) ? k : "left";
                e.textAlign = l;
                let i =
                  "center" === l
                    ? B.x + I / 2
                    : "right" === l
                      ? B.x + I - F
                      : B.x + F;
                ((e.fillStyle = null != (C = t.titleColor) ? C : "#f4f4f4"),
                  e.fillText(t.title, i, V),
                  (V += q + (U.length ? R : 0)));
              }
              let X = null != (P = t.descAlign) ? P : "left";
              for (let l of U)
                ((function (e, t, l, i, n, r, a, s, h, u) {
                  let d = t.map((t) => {
                      var l;
                      return (
                        (e.font = ""
                          .concat(t.bold ? 700 : 500, " ")
                          .concat(null != (l = t.size) ? l : a, "px ")
                          .concat(s)),
                        e.measureText(t.text).width +
                          (t.bg || t.bd ? 10 * u : 0)
                      );
                    }),
                    f = d.reduce((e, t) => e + t, 0),
                    m =
                      "center" === r
                        ? l + (n - f) / 2
                        : "right" === r
                          ? l + (n - f)
                          : l;
                  ((e.textBaseline = "middle"), (e.textAlign = "left"));
                  for (let l = 0; l < t.length; l++) {
                    var p, b, g, x;
                    let n = t[l],
                      r = null != (p = n.size) ? p : a,
                      f = !!(n.bg || n.bd),
                      y = f ? 5 * u : 0,
                      v = i + 0.71 * a;
                    if (
                      (f &&
                        (c(
                          e,
                          m,
                          v - 0.72 * r,
                          d[l],
                          1.44 * r,
                          (null != (b = n.radius) ? b : 5) * u,
                        ),
                        n.bg && ((e.fillStyle = o(n.bg, 0.9)), e.fill()),
                        n.bd &&
                          ((e.lineWidth = 1.2 * u),
                          (e.strokeStyle = n.bd),
                          e.stroke())),
                      (e.font = ""
                        .concat(n.bold ? 700 : 500, " ")
                        .concat(r, "px ")
                        .concat(s)),
                      n.fade)
                    ) {
                      let t = null != (g = n.color) ? g : h,
                        i =
                          "left" === n.fade
                            ? e.createLinearGradient(m + d[l], v, m, v)
                            : e.createLinearGradient(m, v, m + d[l], v);
                      (i.addColorStop(0, t),
                        i.addColorStop(1, o(t, 0.05)),
                        (e.fillStyle = i));
                    } else e.fillStyle = null != (x = n.color) ? x : h;
                    (e.fillText(n.text, m + y, v), (m += d[l]));
                  }
                })(
                  e,
                  l,
                  B.x + F,
                  V,
                  I - 2 * F,
                  X,
                  N,
                  L,
                  null != (z = t.descColor) ? z : "#c9c9c9",
                  n,
                ),
                  (V += O));
            })(e, t, b, v, w, T);
        }
      }
    },
  },
]);
