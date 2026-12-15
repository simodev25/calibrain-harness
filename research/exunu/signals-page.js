(self.webpackChunk_N_E = self.webpackChunk_N_E || []).push([
  [5609, 5833, 6567, 8710],
  {
    908: (e) => {
      e.exports = {
        svg: "orbit-ring_svg__ydqUM",
        l: "orbit-ring_l__5t_RI",
        run: "orbit-ring_run__MK_AP",
      };
    },
    1027: (e) => {
      e.exports = {
        root: "performance_root__T40Nq",
        light: "performance_light__DXhlD",
        head: "performance_head__LXOY1",
        title: "performance_title__9UDwc",
        headBtns: "performance_headBtns__eLX__",
        circleBtn: "performance_circleBtn__bs_YZ",
        pills: "performance_pills__gXw0l",
        pill: "performance_pill__L1CaM",
        on: "performance_on__TcTxY",
        dash: "performance_dash__7pfGv",
        row1: "performance_row1__bod0O",
        row2: "performance_row2__g_3Q_",
        kfBox: "performance_kfBox___NoK_",
        bpBox: "performance_bpBox__mmMHi",
        kfGrid: "performance_kfGrid__ElexU",
        deskOnly: "performance_deskOnly__D781t",
        section: "performance_section__XZcWp",
        sectionTitle: "performance_sectionTitle__C6ceh",
        sectionNote: "performance_sectionNote__0U12m",
        periodEmpty: "performance_periodEmpty__jli_T",
        periodIcon: "performance_periodIcon__0vdLV",
        periodTitle: "performance_periodTitle__8URJh",
        periodPicks: "performance_periodPicks__dfwYu",
        periodText: "performance_periodText__BmpKY",
        card: "performance_card__LTbDJ",
        label: "performance_label__ETfie",
        cardTitle: "performance_cardTitle__2J_W1",
        figure: "performance_figure__Vaod6",
        unit: "performance_unit__gwg8s",
        pct: "performance_pct__nmT7V",
        gain: "performance_gain__Js_KH",
        loss: "performance_loss__C9R34",
        badge: "performance_badge__EuCXe",
        up: "performance_up__YdrkP",
        down: "performance_down__aGZJ3",
        gauge: "performance_gauge__ZCe1Z",
        gaugeLosses: "performance_gaugeLosses___HqIQ",
        gaugeFill: "performance_gaugeFill__fUyXd",
        gaugeText: "performance_gaugeText__gQm96",
        onFill: "performance_onFill__DSyaJ",
        onTrack: "performance_onTrack__UPmTy",
        line: "performance_line__IuO_R",
        lineTrack: "performance_lineTrack__WRNqc",
        lineFill: "performance_lineFill__vA5pX",
        podium: "performance_podium__9ptYM",
        place: "performance_place__jLtwg",
        disc: "performance_disc__WMVnk",
        discBig: "performance_discBig__aRhQQ",
        rank: "performance_rank__UL2Ez",
        gold: "performance_gold__Aksas",
        silver: "performance_silver__ICYwz",
        bronze: "performance_bronze__U_g_K",
        placeName: "performance_placeName__QKjCW",
        placeFigure: "performance_placeFigure__xJ2c6",
        rows: "performance_rows__VvEYg",
        row: "performance_row__oPnop",
        avatar: "performance_avatar__S83_N",
        rowName: "performance_rowName__xbItE",
        rowSub: "performance_rowSub__Mw8Lg",
        rowFigure: "performance_rowFigure__EqvLr",
        fine: "performance_fine__O_w7d",
        hero: "performance_hero__NWTLY",
        heroBody: "performance_heroBody__aVAvu",
        totalLabel: "performance_totalLabel__q8Yry",
        totalFigure: "performance_totalFigure__l_JDH",
        totalSub: "performance_totalSub__605QP",
        boxTitle: "performance_boxTitle__I0oCF",
        kfFigure: "performance_kfFigure__i1AqM",
        kfSub: "performance_kfSub__XwbNa",
        kfDot: "performance_kfDot__Twolf",
        bpPlate: "performance_bpPlate__KzD6P",
        phoneOnly: "performance_phoneOnly__Mpap4",
      };
    },
    1384: (e, t, r) => {
      "use strict";
      r.d(t, { bZ: () => l });
      let n = !1,
        a = new WeakSet();
      function l(e) {
        n && e.preventDefault();
      }
      !(function (e) {
        a.has(e) ||
          (a.add(e),
          e.addEventListener("pointerdown", () => (n = !0), {
            capture: !0,
            passive: !0,
          }),
          e.addEventListener("keydown", () => (n = !1), { capture: !0 }));
      })(window);
    },
    1816: (e, t, r) => {
      "use strict";
      r.d(t, {
        LocaleProvider: () => u,
        Ym: () => d,
        ZL: () => f,
        j5: () => m,
        kj: () => h,
        ox: () => p,
        yo: () => v,
      });
      var n = r(95155),
        a = r(12115),
        l = r(20063),
        i = r(66218),
        s = r(60418);
      let o = a.createContext("en"),
        c = a.createContext("en");
      function u(e) {
        let { locale: t, children: r } = e,
          u = (0, s._d)(t, (0, l.usePathname)()),
          d = (0, s.Rw)(u);
        return (
          a.useLayoutEffect(() => {
            let e = document.documentElement;
            return (
              e.lang !== u && (e.lang = u),
              e.dir !== d && (e.dir = d),
              () => {
                ((e.lang = "en"), (e.dir = "ltr"));
              }
            );
          }, [u, d]),
          (0, n.jsx)(c.Provider, {
            value: t,
            children: (0, n.jsx)(o.Provider, {
              value: u,
              children: (0, n.jsx)(i.FX, { dir: d, children: r }),
            }),
          })
        );
      }
      let d = () => a.useContext(o),
        p = () => a.useContext(c),
        f = () => (0, s.Rw)(d());
      function m() {
        let e = d();
        return a.useCallback((t) => (0, s.MF)(e, t), [e]);
      }
      function h(e) {
        let t = d();
        return a.useMemo(() => (0, s.Nj)(e, t), [e, t]);
      }
      let g = () => () => {};
      function x() {
        var e, t;
        let r =
          null ==
          (e = new RegExp("(?:^|;\\s*)".concat(s.CL, "=([^;]*)")).exec(
            document.cookie,
          ))
            ? void 0
            : e[1];
        return (0, s.Zd)(r)
          ? r
          : (0, s.YQ)(
              (null == (t = navigator.languages) ? void 0 : t.length)
                ? navigator.languages
                : [navigator.language],
            );
      }
      function v() {
        return a.useSyncExternalStore(g, x, () => "en");
      }
    },
    2893: (e, t, r) => {
      "use strict";
      r.d(t, { T: () => l });
      var n = r(95155);
      r(12115);
      var a = r(64269);
      function l(e) {
        let { children: t, className: r } = e;
        return (0, n.jsx)("bdi", {
          dir: "ltr",
          className: (0, a.cn)(r),
          children: t,
        });
      }
    },
    3240: (e, t, r) => {
      "use strict";
      r.d(t, { Z: () => n });
      let n = {
        "side.BUY": { en: "BUY", ar: "شراء", fr: "ACHAT" },
        "side.SELL": { en: "SELL", ar: "بيع", fr: "VENTE" },
        "side.buy": { en: "Buy", ar: "شراء", fr: "Achat" },
        "side.sell": { en: "Sell", ar: "بيع", fr: "Vente" },
        pips: { en: "{n} pips", ar: "{n} نقطة", fr: "{n} pips" },
        pipsUnit: { en: "pips", ar: "نقطة", fr: "pips" },
        "dur.lt1m": { en: "<1m", ar: "أقل من دقيقة", fr: "<1 min" },
        "dur.m": { en: "{m}m", ar: "{m} د", fr: "{m} min" },
        "dur.h": { en: "{h}h", ar: "{h} س", fr: "{h} h" },
        "dur.hm": { en: "{h}h {m}m", ar: "{h} س {m} د", fr: "{h} h {m} min" },
        "dur.d": { en: "{d}d", ar: "{d} ي", fr: "{d} j" },
        "dur.dh": { en: "{d}d {h}h", ar: "{d} ي {h} س", fr: "{d} j {h} h" },
        "day.today": { en: "Today", ar: "اليوم", fr: "Aujourd’hui" },
        "day.yesterday": { en: "Yesterday", ar: "أمس", fr: "Hier" },
        "outcome.tp2": { en: "TP2 hit", ar: "تحقق TP2", fr: "TP2 atteint" },
        "outcome.tp": { en: "TP hit", ar: "تحقق الهدف", fr: "TP atteint" },
        "outcome.tp1": { en: "TP1 hit", ar: "تحقق TP1", fr: "TP1 atteint" },
        "outcome.sl": { en: "SL hit", ar: "تفعّل SL", fr: "SL touch\xe9" },
        "outcome.be": { en: "Breakeven", ar: "تعادل", fr: "Breakeven" },
        "outcome.desk": {
          en: "Closed by EXUNU",
          ar: "أغلقتها EXUNU",
          fr: "Cl\xf4tur\xe9 par EXUNU",
        },
        "outcome.you": {
          en: "Closed by you",
          ar: "أغلقتها بنفسك",
          fr: "Cl\xf4tur\xe9 par vous",
        },
        "outcome.closed": { en: "Closed", ar: "مغلقة", fr: "Cl\xf4tur\xe9" },
        "level.entry": { en: "Entry", ar: "الدخول", fr: "Entr\xe9e" },
        "level.breakeven": { en: "Breakeven", ar: "التعادل", fr: "Breakeven" },
        "level.stop": { en: "Stop loss", ar: "وقف الخسارة", fr: "Stop loss" },
        "level.tp1": {
          en: "Take profit 1",
          ar: "جني الأرباح 1",
          fr: "Take profit 1",
        },
        "level.tp2": {
          en: "Take profit 2",
          ar: "جني الأرباح 2",
          fr: "Take profit 2",
        },
        "detail.atEntry": {
          en: "at entry",
          ar: "عند الدخول",
          fr: "\xe0 l’entr\xe9e",
        },
        "detail.away": { en: "{n}p", ar: "{n} نقطة", fr: "{n} pips" },
        "detail.result": { en: "Result", ar: "النتيجة", fr: "R\xe9sultat" },
        "detail.tp1Reached": {
          en: "Take profit 1 reached.",
          ar: "تحقق جني الأرباح 1.",
          fr: "Take profit 1 atteint.",
        },
        "detail.tp1ReachedAway": {
          en: "Take profit 1 reached ({away}).",
          ar: "تحقق جني الأرباح 1 ({away}).",
          fr: "Take profit 1 atteint ({away}).",
        },
        "detail.thenBe": {
          en: "Then the stop at entry (breakeven) closed the trade with no loss — the TP1 result stands.",
          ar: "ثم أغلق وقف الخسارة عند الدخول (التعادل) الصفقة دون خسارة — نتيجة TP1 قائمة.",
          fr: "Puis le stop \xe0 l’entr\xe9e (breakeven) a cl\xf4tur\xe9 le trade sans perte — le r\xe9sultat TP1 est acquis.",
        },
        "detail.thenSl": {
          en: "Then the trade was stopped out — the TP1 result stands.",
          ar: "ثم أُغلقت الصفقة عند وقف الخسارة — نتيجة TP1 قائمة.",
          fr: "Puis le trade a \xe9t\xe9 stopp\xe9 — le r\xe9sultat TP1 est acquis.",
        },
        "detail.stillRunning": {
          en: "Still running to Take profit 2.",
          ar: "ما زالت مستمرة نحو جني الأرباح 2.",
          fr: "Toujours en route vers le Take profit 2.",
        },
        "detail.opened": {
          en: "Opened {stamp}",
          ar: "فُتحت {stamp}",
          fr: "Ouvert le {stamp}",
        },
        "detail.runSameDay": {
          en: "{day} \xb7 {from} → {to}",
          ar: "{day} \xb7 {from} ← {to}",
          fr: "{day} \xb7 {from} → {to}",
        },
        "detail.runSpan": {
          en: "{fromDay} {from} → {toDay} {to}",
          ar: "{fromDay} {from} ← {toDay} {to}",
          fr: "{fromDay} {from} → {toDay} {to}",
        },
        "detail.target": {
          en: "Target {ratio}",
          ar: "الهدف {ratio}",
          fr: "Objectif {ratio}",
        },
        "detail.closedAt": {
          en: "Closed at",
          ar: "سعر الإغلاق",
          fr: "Cl\xf4tur\xe9 \xe0",
        },
        "detail.closedBy": {
          en: "Closed by",
          ar: "أغلقها",
          fr: "Cl\xf4tur\xe9 par",
        },
        "detail.reason": { en: "Reason", ar: "السبب", fr: "Motif" },
        "detail.note": { en: "Note", ar: "ملاحظة", fr: "Note" },
        "detail.byExunuTp1": {
          en: "EXUNU, after Take profit 1, for every member on this trade",
          ar: "EXUNU، بعد جني الأرباح 1، لجميع الأعضاء في هذه الصفقة",
          fr: "EXUNU, apr\xe8s le Take profit 1, pour tous les membres de ce trade",
        },
        "detail.byExunu": {
          en: "EXUNU, for every member on this trade",
          ar: "EXUNU، لجميع الأعضاء في هذه الصفقة",
          fr: "EXUNU, pour tous les membres de ce trade",
        },
        "detail.byYouTp1": {
          en: "Closed manually by you, after Take profit 1",
          ar: "أغلقتها يدويًا بنفسك بعد جني الأرباح 1",
          fr: "Cl\xf4tur\xe9 manuellement par vous, apr\xe8s le Take profit 1",
        },
        "detail.byYou": {
          en: "Closed manually by you",
          ar: "أغلقتها يدويًا بنفسك",
          fr: "Cl\xf4tur\xe9 manuellement par vous",
        },
      };
    },
    5609: (e, t, r) => {
      "use strict";
      r.d(t, {
        Abk: () => rl,
        BK0: () => rr,
        D3D: () => tc,
        E$n: () => tP,
        HeartIcon: () => t8,
        IJR: () => rt,
        InstagramIcon: () => t5,
        JJ0: () => ru,
        JMY: () => tQ,
        JNd: () => rc,
        K$s: () => tn,
        L$k: () => tx,
        LinkedinIcon: () => t3,
        MailIcon: () => t6,
        MaintenanceIcon: () => t9,
        O4: () => ro,
        QBv: () => t0,
        Qfk: () => ri,
        QtG: () => tR,
        RFk: () => e7,
        Srz: () => tN,
        SwT: () => e9,
        TdU: () => tA,
        TwitterIcon: () => t2,
        U7e: () => tJ,
        UsH: () => e5,
        Vmr: () => tj,
        XAi: () => t1,
        XFE: () => to,
        YQm: () => tK,
        YoutubeIcon: () => t4,
        Zes: () => e8,
        aOS: () => tl,
        ePe: () => rs,
        gqV: () => rn,
        id: () => re,
        j6S: () => tg,
        kDU: () => t$,
        mo0: () => t7,
        o4l: () => te,
        okO: () => ra,
        osr: () => e1,
        sD6: () => e3,
        sEF: () => th,
        sZC: () => ta,
        vc9: () => eK,
      });
      var n = r(95155);
      r(12115);
      var a = r(67546),
        l = r(21219),
        i = r(15233),
        s = r(71078),
        o = r(51797),
        c = r(51915),
        u = r(37489),
        d = r(7769),
        p = r(24287),
        f = r(8768),
        m = r(36337),
        h = r(48136),
        g = r(42510),
        x = r(35821),
        v = r(89448),
        b = r(15279),
        y = r(96059),
        k = r(33065),
        w = r(17349),
        A = r(88307),
        j = r(36834),
        N = r(10874),
        _ = r(10111),
        S = r(88006),
        L = r(93884),
        P = r(36766),
        R = r(5330),
        E = r(28781),
        T = r(53866),
        C = r(61619),
        M = r(45748),
        U = r(65361),
        I = r(40116),
        O = r(60043),
        z = r(98498),
        D = r(83053),
        F = r(3005),
        B = r(46408),
        q = r(93216),
        Y = r(24772),
        W = r(21336),
        V = r(36778),
        H = r(52882),
        G = r(49438),
        X = r(63397),
        Z = r(8443),
        J = r(58998),
        Q = r(41715),
        $ = r(40313),
        K = r(78710),
        ee = r(7720),
        et = r(29632),
        er = r(39059),
        en = r(88453),
        ea = r(43569),
        el = r(9252),
        ei = r(9554),
        es = r(34065),
        eo = r(66716),
        ec = r(17918),
        eu = r(63676),
        ed = r(78207),
        ep = r(26503),
        ef = r(70642),
        em = r(76414),
        eh = r(27980),
        eg = r(29672),
        ex = r(36622),
        ev = r(33186),
        eb = r(12525),
        ey = r(16557),
        ek = r(30955),
        ew = r(28968),
        eA = r(45516),
        ej = r(63924),
        eN = r(69096),
        e_ = r(10194),
        eS = r(63909),
        eL = r(50090),
        eP = r(51472),
        eR = r(56200),
        eE = r(92302),
        eT = r(88125),
        eC = r(35380),
        eM = r(23761),
        eU = r(6956),
        eI = r(88592),
        eO = r(13364),
        ez = r(45945),
        eD = r(64910),
        eF = r(95108),
        eB = r(72019),
        eq = r(24268),
        eY = r(46696),
        eW = r(52704),
        eV = r(48873),
        eH = r(40707),
        eG = r(15240),
        eX = r(50742),
        eZ = r(64269),
        eJ = r(81115);
      function eQ(e) {
        let t = (t) => {
          let { className: r, ...a } = t;
          return (0, n.jsx)(e, {
            "aria-hidden": !0,
            className: (0, eZ.cn)(
              "inline-block h-5 w-5 shrink-0 align-[-0.125em]",
              r,
            ),
            ...a,
          });
        };
        return ((t.displayName = "ExunuIcon"), t);
      }
      function e$(e) {
        let t = (t) => {
          let { className: r, strokeWidth: a, ...l } = t;
          return (0, n.jsx)(e, {
            "aria-hidden": !0,
            className: (0, eZ.cn)(
              "inline-block h-5 w-5 shrink-0 align-[-0.125em]",
              r,
            ),
            ...l,
          });
        };
        return ((t.displayName = "ExunuBrandIcon"), t);
      }
      let eK = (e) => {
        let { className: t, strokeWidth: r, ...a } = e;
        return (0, n.jsxs)("svg", {
          "aria-hidden": !0,
          viewBox: "0 0 48 48",
          fill: "currentColor",
          className: (0, eZ.cn)(
            "inline-block h-5 w-5 shrink-0 align-[-0.125em]",
            t,
          ),
          ...a,
          children: [
            (0, n.jsx)("rect", {
              x: "2",
              y: "15",
              width: "6",
              height: "20",
              rx: "3",
            }),
            (0, n.jsx)("rect", {
              x: "12",
              y: "20",
              width: "6",
              height: "10",
              rx: "3",
            }),
            (0, n.jsx)("rect", {
              x: "21",
              y: "3",
              width: "6",
              height: "17",
              rx: "3",
            }),
            (0, n.jsx)("rect", {
              x: "21",
              y: "27",
              width: "6",
              height: "18",
              rx: "3",
            }),
            (0, n.jsx)("rect", {
              x: "30",
              y: "20",
              width: "6",
              height: "10",
              rx: "3",
            }),
            (0, n.jsx)("rect", {
              x: "40",
              y: "14",
              width: "6",
              height: "21",
              rx: "3",
            }),
          ],
        });
      };
      eK.displayName = "ExunuIcon";
      let e0 = eQ(a.A),
        e1 = (e) => {
          let { className: t, strokeWidth: r, ...a } = e;
          return (0, n.jsxs)("svg", {
            "aria-hidden": !0,
            viewBox: "0 0 48 48",
            fill: "currentColor",
            className: (0, eZ.cn)(
              "inline-block h-5 w-5 shrink-0 align-[-0.125em]",
              t,
            ),
            ...a,
            children: [
              (0, n.jsx)("rect", {
                x: "10",
                y: "6",
                width: "28",
                height: "6",
                rx: "3",
                opacity: ".45",
              }),
              (0, n.jsx)("rect", {
                x: "7",
                y: "16",
                width: "34",
                height: "6",
                rx: "3",
                opacity: ".7",
              }),
              (0, n.jsx)("rect", {
                x: "4",
                y: "26",
                width: "40",
                height: "18",
                rx: "6",
              }),
            ],
          });
        };
      e1.displayName = "ExunuIcon";
      let e2 = eQ(l.A),
        e5 = (e) => {
          let { className: t, strokeWidth: r, ...a } = e;
          return (0, n.jsxs)("svg", {
            "aria-hidden": !0,
            viewBox: "0 0 48 48",
            fill: "currentColor",
            className: (0, eZ.cn)(
              "inline-block h-5 w-5 shrink-0 align-[-0.125em]",
              t,
            ),
            ...a,
            children: [
              (0, n.jsx)("rect", {
                x: "4",
                y: "26",
                width: "6",
                height: "18",
                rx: "3",
              }),
              (0, n.jsx)("rect", {
                x: "14",
                y: "35",
                width: "6",
                height: "9",
                rx: "3",
              }),
              (0, n.jsx)("rect", {
                x: "24",
                y: "18",
                width: "6",
                height: "26",
                rx: "3",
              }),
              (0, n.jsx)("rect", {
                x: "34",
                y: "6",
                width: "6",
                height: "38",
                rx: "3",
              }),
            ],
          });
        };
      e5.displayName = "ExunuIcon";
      let e3 = (e) => {
        let { className: t, strokeWidth: r, ...a } = e;
        return (0, n.jsxs)("svg", {
          "aria-hidden": !0,
          viewBox: "0 0 48 48",
          fill: "currentColor",
          className: (0, eZ.cn)(
            "inline-block h-5 w-5 shrink-0 align-[-0.125em]",
            t,
          ),
          ...a,
          children: [
            (0, n.jsx)("circle", { cx: "7", cy: "31", r: "3" }),
            (0, n.jsx)("circle", { cx: "15", cy: "25", r: "3" }),
            (0, n.jsx)("circle", { cx: "23", cy: "33", r: "3" }),
            (0, n.jsx)("circle", { cx: "31", cy: "23", r: "3" }),
            (0, n.jsx)("circle", { cx: "40", cy: "14", r: "4.5" }),
            (0, n.jsx)("rect", {
              x: "4",
              y: "41",
              width: "40",
              height: "4",
              rx: "2",
            }),
          ],
        });
      };
      ((e3.displayName = "ExunuIcon"), eQ(i.A));
      let e4 = eQ(s.A),
        e6 = eQ(o.A),
        e8 = eQ(c.A),
        e9 = eQ(u.A),
        e7 = (e) => {
          let { className: t, strokeWidth: r, ...a } = e;
          return (0, n.jsx)(eJ.CR, {
            fit: "mark",
            className: (0, eZ.cn)(
              "inline-block h-5 w-5 shrink-0 align-[-0.125em]",
              t,
            ),
            ...a,
          });
        };
      e7.displayName = "ExunuIcon";
      let te = eQ(d.A),
        tt = eQ(p.A),
        tr = eQ(f.A);
      eQ(m.A);
      let tn = eQ(h.A),
        ta = eQ(g.A),
        tl = eQ(x.A),
        ti = (e) => {
          let { className: t, strokeWidth: r, ...a } = e;
          return (0, n.jsxs)("svg", {
            "aria-hidden": !0,
            viewBox: "0 0 48 48",
            fill: "currentColor",
            className: (0, eZ.cn)(
              "inline-block h-5 w-5 shrink-0 align-[-0.125em]",
              t,
            ),
            ...a,
            children: [
              (0, n.jsx)("rect", {
                x: "2",
                y: "8",
                width: "30",
                height: "20",
                rx: "7",
              }),
              (0, n.jsx)("path", { d: "M9 26h8l-8 8z" }),
              (0, n.jsx)("rect", {
                x: "20",
                y: "22",
                width: "26",
                height: "18",
                rx: "7",
                opacity: ".55",
              }),
            ],
          });
        };
      ti.displayName = "ExunuIcon";
      let ts = eQ(v.A),
        to = eQ(b.A),
        tc = eQ(y.A),
        tu = eQ(k.A),
        td = eQ(w.A),
        tp = eQ(A.A),
        tf = eQ(j.A),
        tm = eQ(N.A),
        th = eQ(_.A),
        tg = eQ(S.A),
        tx = eQ(L.A),
        tv = eQ(P.A),
        tb = eQ(p.A),
        ty = eQ(R.A),
        tk = eQ(k.A),
        tw = eQ(E.A),
        tA = eQ(T.A),
        tj = eQ(C.A),
        tN = eQ(M.A),
        t_ = eQ(U.A),
        tS = eQ(I.A),
        tL = eQ(O.A),
        tP = eQ(z.A),
        tR = (e) => {
          let { className: t, strokeWidth: r = 1.7, ...a } = e;
          return (0, n.jsx)("svg", {
            "aria-hidden": !0,
            viewBox: "0 0 24 24",
            fill: "none",
            className: (0, eZ.cn)(
              "inline-block h-5 w-5 shrink-0 align-[-0.125em]",
              t,
            ),
            ...a,
            children: (0, n.jsx)("path", {
              d: "M12 12s-2-3.4-4.4-3.4a3.4 3.4 0 100 6.8C10 15.4 12 12 12 12zm0 0s2 3.4 4.4 3.4a3.4 3.4 0 000-6.8C14 8.6 12 12 12 12z",
              stroke: "currentColor",
              strokeWidth: r,
              strokeLinecap: "round",
              strokeLinejoin: "round",
            }),
          });
        };
      tR.displayName = "ExunuIcon";
      let tE = eQ(D.A),
        tT = eQ(w.A),
        tC = eQ(p.A),
        tM = eQ(A.A),
        tU = eQ(F.A),
        tI = eQ(B.A),
        tO = eQ(v.A),
        tz = eQ(q.A),
        tD = eQ(p.A),
        tF = eQ(Y.A),
        tB = eQ(W.A),
        tq = eQ(l.A),
        tY = eQ(V.A),
        tW = eQ(H.A),
        tV = eQ(P.A),
        tH = eQ(G.A),
        tG = eQ(B.A),
        tX = eQ(w.A),
        tZ = eQ(v.A);
      (eQ(X.A), eQ(U.A), eQ(Z.A), eQ(J.A), eQ(E.A), eQ(F.A), eQ(v.A), eQ(A.A));
      let tJ = eQ(w.A);
      (eQ(Q.A),
        eQ(q.A),
        eQ($.A),
        eQ(p.A),
        eQ(K.A),
        eQ(ee.A),
        eQ(w.A),
        eQ(Z.A),
        eQ(l.A),
        eQ(V.A),
        eQ(H.A),
        eQ(p.A),
        eQ(et.A),
        eQ(er.A),
        eQ(en.A),
        eQ(ea.A),
        eQ(el.A),
        eQ(ei.A),
        eQ(es.A));
      let tQ = eQ(eo.A);
      (eQ(ec.A),
        eQ(N.A),
        eQ(eu.A),
        eQ(p.A),
        eQ(Z.A),
        eQ(ed.A),
        eQ(ep.A),
        eQ(ef.A));
      let t$ = eQ(em.A);
      (eQ(s.A),
        eQ(b.A),
        eQ(eh.A),
        eQ(eg.A),
        eQ(ex.A),
        eQ(ev.A),
        eQ(l.A),
        eQ(q.A),
        eQ(U.A),
        eQ(l.A),
        eQ(ec.A),
        eQ(eb.A),
        eQ(ey.A),
        eQ(w.A),
        eQ(Q.A),
        eQ(ek.A),
        eQ(o.A),
        eQ(k.A),
        eQ(ew.A),
        eQ($.A),
        eQ(q.A),
        eQ(D.A),
        eQ(w.A),
        eQ(A.A),
        eQ(v.A),
        eQ(eA.A),
        eQ(o.A),
        eQ(U.A),
        eQ(v.A));
      let tK = eQ(k.A),
        t0 = eQ(ew.A);
      (eQ(k.A),
        eQ(ew.A),
        eQ(ej.A),
        eQ(l.A),
        eQ(l.A),
        eQ(w.A),
        eQ(eN.A),
        eQ(j.A),
        eQ(N.A),
        eQ(e_.A),
        eQ(g.A));
      let t1 = eQ(eS.A);
      (eQ(u.A), eQ(z.A));
      let t2 = e$(eX.CHo),
        t5 = e$(eX.$Vu),
        t3 = e$(eX.LnC),
        t4 = e$(eX.knw),
        t6 = eQ(eL.A),
        t8 = eQ(eP.A);
      eQ(U.A);
      let t9 = eQ(X.A);
      eQ(eR.A);
      let t7 = eQ(eE.A),
        re = eQ(eT.A),
        rt = eQ(eC.A);
      eQ(eM.A);
      let rr = eQ(eU.A),
        rn = eQ(eI.A),
        ra = eQ(eO.A),
        rl = eQ(F.A);
      (eQ(K.A), eQ(ez.A), eQ(eD.A), eQ(eF.A));
      let ri = eQ(j.A);
      (eQ(j.A), eQ(B.A), eQ(eB.A), eQ(eq.A));
      let rs = eQ(eY.A);
      (eQ(eW.A), eQ($.A));
      let ro = eQ(j.A),
        rc = eQ(M.A);
      (eQ(eU.A), eQ(et.A), eQ(er.A), eQ(ea.A), eQ(eV.A), eQ(eH.A));
      let ru = {
        Signals: eK,
        GetApp: eQ(eG.A),
        Dashboard: e0,
        History: e1,
        Performance: e2,
        WeeklyStats: e3,
        MyPerformance: e5,
        Saved: e4,
        Alerts: e6,
        Settings: e8,
        Unlock: e9,
        ProAccess: e7,
        Logout: te,
        Admin: tt,
        Users: tr,
        Inbox: tn,
        Megaphone: ta,
        Messages: tl,
        Support: ti,
        Brain: ts,
        Bell: to,
        ChevronDown: tc,
        Trend: tu,
        Volatility: td,
        KeyLevel: tp,
        Session: tf,
        NextUpdate: tm,
        Entry: th,
        StopLoss: tg,
        TakeProfit: tx,
        RiskReward: tv,
        Confidence: tb,
        PositionSize: ty,
        Profit: tk,
        Affiliate: tw,
        Copy: tA,
        Check: tN,
        HighProbability: t_,
        ArrowUpRight: tS,
        ArrowDownRight: tL,
        Pause: tP,
        Infinity: tR,
        Accuracy: tE,
        Realtime: tT,
        Shield: tC,
        TargetBoard: tM,
        PropFirm: tU,
        DataCollection: tI,
        Processing: tO,
        SignalGen: tz,
        RiskValidation: tD,
        DocSearch: tF,
        Expand: tB,
        PriceAction: tq,
        Indicators: tY,
        Sentiment: tW,
        RiskMgmt: tV,
        MarketStructure: tH,
        Liquidity: tG,
        Momentum: tX,
        AiSignal: tZ,
        Lock: t1,
      };
    },
    6259: (e, t, r) => {
      "use strict";
      r.d(t, {
        SQ: () => u,
        _2: () => d,
        lp: () => p,
        mB: () => f,
        rI: () => o,
        ty: () => c,
      });
      var n = r(95155),
        a = r(12115),
        l = r(37738),
        i = r(64269),
        s = r(1384);
      let o = l.bL,
        c = l.l9;
      l.YJ;
      let u = a.forwardRef((e, t) => {
        let { className: r, sideOffset: a = 8, onCloseAutoFocus: o, ...c } = e;
        return (0, n.jsx)(l.ZL, {
          children: (0, n.jsx)(l.UC, {
            ref: t,
            sideOffset: a,
            onCloseAutoFocus: (e) => {
              (null == o || o(e), e.defaultPrevented || (0, s.bZ)(e));
            },
            className: (0, i.cn)(
              "z-50 min-w-[14rem] overflow-hidden rounded-xl border border-overlay/10 bg-popover p-1.5 text-popover-foreground shadow-glow-lg data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0 data-[state=closed]:zoom-out-95 data-[state=open]:zoom-in-95",
              r,
            ),
            ...c,
          }),
        });
      });
      u.displayName = l.UC.displayName;
      let d = a.forwardRef((e, t) => {
        let { className: r, inset: a, ...s } = e;
        return (0, n.jsx)(l.q7, {
          ref: t,
          className: (0, i.cn)(
            "relative flex cursor-pointer select-none items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-foreground/90 outline-none transition-colors focus:bg-overlay/[0.06] focus:text-foreground data-[disabled]:pointer-events-none data-[disabled]:opacity-50 [&_svg]:size-4 [&_svg]:text-muted-foreground",
            a && "pl-8",
            r,
          ),
          ...s,
        });
      });
      d.displayName = l.q7.displayName;
      let p = a.forwardRef((e, t) => {
        let { className: r, ...a } = e;
        return (0, n.jsx)(l.JU, {
          ref: t,
          className: (0, i.cn)(
            "px-3 py-1.5 text-xs font-medium text-muted-foreground",
            r,
          ),
          ...a,
        });
      });
      p.displayName = l.JU.displayName;
      let f = a.forwardRef((e, t) => {
        let { className: r, ...a } = e;
        return (0, n.jsx)(l.wv, {
          ref: t,
          className: (0, i.cn)("my-1 h-px bg-overlay/[0.07]", r),
          ...a,
        });
      });
      f.displayName = l.wv.displayName;
    },
    6826: (e, t, r) => {
      "use strict";
      r.d(t, { FQ: () => s, fb: () => c, pW: () => l, sM: () => o });
      let n = /^#[0-9a-fA-F]{3,8}$/,
        a = {
          sans: "var(--font-sans), ui-sans-serif, system-ui, sans-serif",
          serif: 'Georgia, "Times New Roman", serif',
          mono: 'ui-monospace, "SF Mono", Menlo, monospace',
          rounded: '"SF Pro Rounded", "Segoe UI", system-ui, sans-serif',
          condensed: '"Arial Narrow", "Roboto Condensed", sans-serif',
        },
        l = {
          sans: "Sans",
          serif: "Serif",
          mono: "Mono",
          rounded: "Rounded",
          condensed: "Condensed",
        },
        i = (e, t, r) => {
          let n = Number(e);
          return Number.isFinite(n) ? Math.min(r, Math.max(t, n)) : null;
        };
      function s(e) {
        let t = [],
          r = 0;
        for (; r < e.length;) {
          var l;
          let s = e.indexOf("[[", r);
          if (s < 0) {
            t.push({ text: e.slice(r) });
            break;
          }
          let o = e.indexOf("]]", s + 2),
            c = o < 0 ? null : e.slice(s + 2, o),
            u = null != (l = null == c ? void 0 : c.lastIndexOf("|")) ? l : -1;
          if (o < 0 || null == c || u <= 0) {
            (t.push({ text: e.slice(r, s + 2) }), (r = s + 2));
            continue;
          }
          s > r && t.push({ text: e.slice(r, s) });
          let d = c.slice(0, u);
          (t.push({
            text: d,
            style: (function (e) {
              let t,
                r,
                l = {},
                s = 1,
                o = !1,
                c = !1,
                u = 0;
              for (let d of e.split(";")) {
                let e = d.trim();
                if (!e) continue;
                let p = e.indexOf(":"),
                  f = (p < 0 ? e : e.slice(0, p)).trim().toLowerCase(),
                  m = p < 0 ? "" : e.slice(p + 1).trim();
                switch (f) {
                  case "c":
                    n.test(m) && (t = m);
                    break;
                  case "bg":
                    n.test(m) && ((l.backgroundColor = m), (o = !0));
                    break;
                  case "bd":
                    n.test(m) && ((r = m), (o = !0));
                    break;
                  case "bw": {
                    let e = i(m, 0, 8);
                    null != e && (s = e);
                    break;
                  }
                  case "r": {
                    let e = i(m, 0, 40);
                    null != e && ((l.borderRadius = e), (o = !0));
                    break;
                  }
                  case "pad": {
                    let [e, t] = m.split("-"),
                      r = i(e, 0, 40),
                      n = null != t ? i(t, 0, 40) : r;
                    null != r &&
                      null != n &&
                      ((l.padding = "".concat(r, "px ").concat(n, "px")),
                      (o = !0));
                    break;
                  }
                  case "s": {
                    let e = i(m, 6, 64);
                    null != e && (l.fontSize = e);
                    break;
                  }
                  case "b":
                    l.fontWeight = 700;
                    break;
                  case "i":
                    l.fontStyle = "italic";
                    break;
                  case "u":
                    l.textDecoration = "underline";
                    break;
                  case "up":
                    l.textTransform = "uppercase";
                    break;
                  case "op": {
                    let e = i(m, 0.05, 1);
                    null != e && (l.opacity = e);
                    break;
                  }
                  case "glow": {
                    let e = i(m, 0, 40);
                    null != e && (u = e);
                    break;
                  }
                  case "f": {
                    let e = a[m.toLowerCase()];
                    e && (l.fontFamily = e);
                    break;
                  }
                  case "fade":
                    c = !0;
                }
              }
              if (
                (t && (l.color = t),
                r && (l.border = "".concat(s, "px solid ").concat(r)),
                o &&
                  (null == l.padding && (l.padding = "1px 7px"),
                  null == l.borderRadius && (l.borderRadius = 7),
                  (l.display = "inline-block"),
                  (l.lineHeight = 1.25)),
                u > 0 &&
                  (l.textShadow = "0 0 "
                    .concat(u, "px ")
                    .concat(null != t ? t : "rgba(255,255,255,0.75)")),
                c)
              ) {
                let e = null != t ? t : "#c9c9c9";
                ((l.backgroundImage = "linear-gradient(90deg, "
                  .concat(e, ", ")
                  .concat(
                    (function (e) {
                      let t = e.replace("#", ""),
                        r = parseInt(
                          3 === t.length
                            ? t
                                .split("")
                                .map((e) => e + e)
                                .join("")
                            : t.slice(0, 6),
                          16,
                        );
                      return "rgba("
                        .concat((r >> 16) & 255, ",")
                        .concat((r >> 8) & 255, ",")
                        .concat(255 & r, ",0)");
                    })(e),
                    ")",
                  )),
                  (l.WebkitBackgroundClip = "text"),
                  (l.backgroundClip = "text"),
                  (l.color = "transparent"));
              }
              return Object.keys(l).length ? l : void 0;
            })(c.slice(u + 1)),
          }),
            (r = o + 2));
        }
        return t.filter((e) => e.text.length > 0);
      }
      function o(e) {
        return s(e)
          .map((e) => e.text)
          .join("");
      }
      function c(e) {
        let t = [],
          r = 0;
        for (; r < e.length;) {
          let n = e.indexOf("[[", r);
          if (n < 0) break;
          let a = e.indexOf("]]", n + 2);
          if (a < 0) break;
          let l = e.slice(n + 2, a),
            i = l.lastIndexOf("|");
          (i > 0 && t.push({ raw: e.slice(n, a + 2), text: l.slice(0, i) }),
            (r = a + 2));
        }
        return t;
      }
    },
    7560: (e, t, r) => {
      "use strict";
      r.d(t, { k: () => m });
      var n = r(95155),
        a = r(12115),
        l = r(47650),
        i = r(20820),
        s = r(1816);
      let o = {
        "level.entry": { en: "Entry", ar: "الدخول", fr: "Entr\xe9e" },
        "level.stop": { en: "Stop loss", ar: "وقف الخسارة", fr: "Stop loss" },
        "level.tp1": { en: "Target 1", ar: "الهدف 1", fr: "Objectif 1" },
        "level.tp2": { en: "Target 2", ar: "الهدف 2", fr: "Objectif 2" },
        "level.tp": { en: "Target", ar: "الهدف", fr: "Objectif" },
        pips: { en: "pips", ar: "نقطة", fr: "pips" },
        "side.BUY": { en: "Buy", ar: "شراء", fr: "Achat" },
        "side.SELL": { en: "Sell", ar: "بيع", fr: "Vente" },
        "state.live": {
          en: "Live trade",
          ar: "صفقة جارية",
          fr: "Trade en cours",
        },
        "state.tp1": {
          en: "Target 1 reached",
          ar: "تحقق الهدف 1",
          fr: "Objectif 1 atteint",
        },
        "state.tp2": {
          en: "Target 2 reached",
          ar: "تحقق الهدف 2",
          fr: "Objectif 2 atteint",
        },
        "state.tp": {
          en: "Target reached",
          ar: "تحقق الهدف",
          fr: "Objectif atteint",
        },
        "state.closedTp1": {
          en: "Closed at Target 1",
          ar: "أُغلقت عند الهدف 1",
          fr: "Cl\xf4tur\xe9 \xe0 l’objectif 1",
        },
        "state.tp1ThenStop": {
          en: "Target 1 reached, rest stopped",
          ar: "تحقق الهدف 1 ثم توقف الباقي",
          fr: "Objectif 1 atteint, reste stopp\xe9",
        },
        "state.sl": {
          en: "Stop loss reached",
          ar: "تفعّل وقف الخسارة",
          fr: "Stop loss touch\xe9",
        },
        "state.be": {
          en: "Closed at breakeven",
          ar: "أُغلقت عند التعادل",
          fr: "Cl\xf4tur\xe9 au point mort",
        },
        "state.closed": {
          en: "Closed at market",
          ar: "أُغلقت بسعر السوق",
          fr: "Cl\xf4tur\xe9 au march\xe9",
        },
        "state.cancelled": {
          en: "Cancelled by EXUNU",
          ar: "ألغتها EXUNU",
          fr: "Annul\xe9 par EXUNU",
        },
        riskReward: {
          en: "Risk to reward",
          ar: "المخاطرة مقابل العائد",
          fr: "Risque / rendement",
        },
        "chart.be": { en: "Breakeven", ar: "التعادل", fr: "Point mort" },
        "chart.close": { en: "Closed", ar: "الإغلاق", fr: "Cl\xf4ture" },
        "chart.cancel": { en: "Cancelled", ar: "الإلغاء", fr: "Annulation" },
        verify: {
          en: "Verify this trade",
          ar: "تحقّق من الصفقة",
          fr: "V\xe9rifier ce trade",
        },
        member: { en: "EXUNU member", ar: "عضو في EXUNU", fr: "Membre EXUNU" },
        "page.title": {
          en: "{pair} {side} \xb7 {result}",
          ar: "{pair} {side} \xb7 {result}",
          fr: "{pair} {side} \xb7 {result}",
        },
        "page.desc": {
          en: "Shared by {name} from their trade history on EXUNU.",
          ar: "شاركها {name} من سجل صفقاته على EXUNU.",
          fr: "Partag\xe9 par {name} depuis son historique de trades sur EXUNU.",
        },
        "page.sharedBy": {
          en: "Shared by",
          ar: "شاركها",
          fr: "Partag\xe9 par",
        },
        "page.memberId": {
          en: "Member ID {id}",
          ar: "رقم العضوية {id}",
          fr: "ID membre {id}",
        },
        "page.ctaButton": {
          en: "Create your account",
          ar: "أنشئ حسابك",
          fr: "Cr\xe9ez votre compte",
        },
        "page.record": {
          en: "Read from this member’s trade history on EXUNU, as it stands now.",
          ar: "مأخوذة من سجل صفقات هذا العضو في EXUNU، كما هي الآن.",
          fr: "Lu dans l’historique de trades de ce membre sur EXUNU, tel qu’il est maintenant.",
        },
        "page.opened": { en: "Opened", ar: "فُتحت", fr: "Ouvert" },
        "page.closed": { en: "Closed", ar: "أُغلقت", fr: "Cl\xf4tur\xe9" },
        "page.duration": { en: "Held", ar: "المدة", fr: "Dur\xe9e" },
        "page.timeframe": {
          en: "Timeframe",
          ar: "الإطار الزمني",
          fr: "Unit\xe9 de temps",
        },
        "page.cta": {
          en: "Get signals like this",
          ar: "احصل على إشارات مثلها",
          fr: "Recevez des signaux comme celui-ci",
        },
        "page.ctaSub": {
          en: "EXUNU reads price action, liquidity and structure, then gives you the entry, the stop and the targets.",
          ar: "يقرأ EXUNU حركة السعر والسيولة وهيكل السوق، ثم يعطيك الدخول والوقف والأهداف.",
          fr: "EXUNU lit l’action des prix, la liquidit\xe9 et la structure, puis vous donne l’entr\xe9e, le stop et les objectifs.",
        },
        "page.risk": {
          en: "Trading carries risk. A past result does not promise a future one.",
          ar: "التداول ينطوي على مخاطر. النتيجة الماضية لا تضمن نتيجة قادمة.",
          fr: "Le trading comporte des risques. Un r\xe9sultat pass\xe9 ne garantit pas un r\xe9sultat futur.",
        },
        button: { en: "Share", ar: "مشاركة", fr: "Partager" },
        "sheet.title": {
          en: "Share your trade",
          ar: "شارك صفقتك",
          fr: "Partagez votre trade",
        },
        "sheet.sub": {
          en: "Its QR opens this trade on EXUNU, with your name and member ID. Never your email.",
          ar: "رمز QR فيها يفتح هذه الصفقة على EXUNU باسمك ورقم عضويتك، دون بريدك أبدًا.",
          fr: "Son QR ouvre ce trade sur EXUNU, avec votre nom et votre ID membre. Jamais votre e-mail.",
        },
        "sheet.preparing": {
          en: "Preparing your card…",
          ar: "نجهّز بطاقتك…",
          fr: "Pr\xe9paration de votre carte…",
        },
        "sheet.share": { en: "Share", ar: "مشاركة", fr: "Partager" },
        "sheet.download": {
          en: "Download image",
          ar: "تنزيل الصورة",
          fr: "T\xe9l\xe9charger l’image",
        },
        "sheet.copy": {
          en: "Copy link",
          ar: "نسخ الرابط",
          fr: "Copier le lien",
        },
        "sheet.copied": {
          en: "Link copied",
          ar: "نُسخ الرابط",
          fr: "Lien copi\xe9",
        },
        "sheet.close": { en: "Close", ar: "إغلاق", fr: "Fermer" },
        "sheet.failed": {
          en: "Could not prepare this trade's card.",
          ar: "تعذّر تجهيز بطاقة هذه الصفقة.",
          fr: "Impossible de pr\xe9parer la carte de ce trade.",
        },
        "sheet.notYet": {
          en: "This trade is still being recorded. Try again in a minute.",
          ar: "ما زالت هذه الصفقة تُسجَّل. حاول بعد دقيقة.",
          fr: "Ce trade est encore en cours d’enregistrement. R\xe9essayez dans une minute.",
        },
        "sheet.retry": {
          en: "Try again",
          ar: "حاول مرة أخرى",
          fr: "R\xe9essayer",
        },
        "sheet.text": {
          en: "My {pair} trade on EXUNU",
          ar: "صفقتي على {pair} في EXUNU",
          fr: "Mon trade {pair} sur EXUNU",
        },
      };
      var c = r(30926);
      let u = (0, c.createServerReference)(
        "403499bec8c5f6f15f72057bc2f7099be962af331a",
        c.callServer,
        void 0,
        c.findSourceMapURL,
        "shareTradeAction",
      );
      var d = r(91448),
        p = r.n(d);
      function f(e) {
        let { className: t } = e;
        return (0, n.jsxs)("svg", {
          viewBox: "0 0 24 24",
          className: t,
          fill: "none",
          stroke: "currentColor",
          strokeWidth: 2.2,
          strokeLinecap: "round",
          strokeLinejoin: "round",
          "aria-hidden": !0,
          children: [
            (0, n.jsx)("path", { d: "M12 15V3.5" }),
            (0, n.jsx)("path", { d: "M7.5 8 12 3.5 16.5 8" }),
            (0, n.jsx)("path", {
              d: "M5 13.5V18a2.5 2.5 0 0 0 2.5 2.5h9A2.5 2.5 0 0 0 19 18v-4.5",
            }),
          ],
        });
      }
      function m(e) {
        let { target: t, className: r, children: l } = e,
          i = (0, s.kj)(o),
          [c, u] = a.useState(!1);
        return (0, n.jsxs)(n.Fragment, {
          children: [
            (0, n.jsx)("button", {
              type: "button",
              className: r,
              onClick: (e) => {
                (e.stopPropagation(), u(!0));
              },
              children:
                null != l
                  ? l
                  : (0, n.jsxs)(n.Fragment, {
                      children: [
                        (0, n.jsx)(f, { className: p().glyph }),
                        i("button"),
                      ],
                    }),
            }),
            c && (0, n.jsx)(g, { target: t, onClose: () => u(!1) }),
          ],
        });
      }
      let h = (e) => new Promise((t) => setTimeout(t, e));
      function g(e) {
        let { target: t, onClose: r } = e,
          c = (0, s.kj)(o),
          d = a.useRef(t),
          [m, g] = a.useState({ kind: "loading" }),
          [x, v] = a.useState(!1),
          [b, y] = a.useState(0),
          [k, w] = a.useState(null);
        (a.useEffect(() => w(document.body), []),
          a.useEffect(() => {
            let e = !1,
              t = "";
            return (
              (async () => {
                g({ kind: "loading" });
                try {
                  let r = await u(d.current);
                  for (
                    let t = 0;
                    (r.ok ? !r.settled : !!r.pending) && t < 4 && !e;
                    t++
                  )
                    (await h(2500), (r = await u(d.current)));
                  if (e) return;
                  if (!r.ok) return g({ kind: "failed", notYet: !!r.pending });
                  let n = await fetch(r.image, { cache: "no-store" });
                  if (!n.ok) throw Error(String(n.status));
                  let a = await n.blob();
                  if (e) return;
                  ((t = URL.createObjectURL(a)),
                    g({
                      kind: "ready",
                      code: r.code,
                      url: r.url,
                      pair: r.pair,
                      file: new File(
                        [a],
                        "exunu-trade-".concat(r.code, ".png"),
                        { type: "image/png" },
                      ),
                      preview: t,
                    }));
                } catch (t) {
                  e || g({ kind: "failed" });
                }
              })(),
              () => {
                ((e = !0), t && URL.revokeObjectURL(t));
              }
            );
          }, [b]),
          a.useEffect(() => {
            let e = (e) => "Escape" === e.key && r();
            return (
              window.addEventListener("keydown", e),
              () => window.removeEventListener("keydown", e)
            );
          }, [r]));
        let A = "ready" === m.kind ? m : null,
          j = async () => {
            if (A) {
              try {
                await navigator.clipboard.writeText(A.url);
              } catch (t) {
                let e = document.createElement("textarea");
                ((e.value = A.url),
                  (e.style.position = "fixed"),
                  (e.style.opacity = "0"),
                  document.body.appendChild(e),
                  e.select(),
                  document.execCommand("copy"),
                  e.remove());
              }
              (v(!0), window.setTimeout(() => v(!1), 1800));
            }
          },
          N = async () => {
            if (!A) return;
            let e = c("sheet.text", { pair: A.pair }).replace(/[⁦-⁩]/g, ""),
              t = { files: [A.file], text: "".concat(e, "\n").concat(A.url) };
            try {
              var r, n;
              if (
                null == (r = (n = navigator).canShare) ? void 0 : r.call(n, t)
              )
                return await navigator.share(t);
              if ("function" == typeof navigator.share)
                return await navigator.share({ text: e, url: A.url });
            } catch (e) {
              if ((null == e ? void 0 : e.name) === "AbortError") return;
            }
            await j();
          };
        return k
          ? (0, l.createPortal)(
              (0, n.jsx)("div", {
                className: p().overlay,
                onClick: r,
                children: (0, n.jsxs)("section", {
                  className: p().card,
                  onClick: (e) => e.stopPropagation(),
                  role: "dialog",
                  "aria-modal": "true",
                  "aria-labelledby": "share-trade-title",
                  children: [
                    (0, n.jsx)("button", {
                      type: "button",
                      className: p().close,
                      "aria-label": c("sheet.close"),
                      onClick: r,
                      children: (0, n.jsx)(i.X, { size: 14, strokeWidth: 2.4 }),
                    }),
                    (0, n.jsx)("h2", {
                      id: "share-trade-title",
                      className: p().title,
                      children: c("sheet.title"),
                    }),
                    (0, n.jsx)("p", {
                      className: p().sub,
                      children: c("sheet.sub"),
                    }),
                    (0, n.jsx)("div", {
                      className: p().frame,
                      "aria-busy": "loading" === m.kind,
                      children: A
                        ? (0, n.jsx)("img", {
                            src: A.preview,
                            alt: "",
                            className: p().preview,
                          })
                        : "failed" === m.kind
                          ? (0, n.jsxs)("div", {
                              className: p().note,
                              children: [
                                (0, n.jsx)("span", {
                                  children: c(
                                    m.notYet ? "sheet.notYet" : "sheet.failed",
                                  ),
                                }),
                                (0, n.jsx)("button", {
                                  type: "button",
                                  className: p().retry,
                                  onClick: () => y((e) => e + 1),
                                  children: c("sheet.retry"),
                                }),
                              ],
                            })
                          : (0, n.jsxs)("div", {
                              className: p().note,
                              children: [
                                (0, n.jsx)("span", {
                                  className: p().pulse,
                                  "aria-hidden": !0,
                                }),
                                (0, n.jsx)("span", {
                                  children: c("sheet.preparing"),
                                }),
                              ],
                            }),
                    }),
                    (0, n.jsxs)("div", {
                      className: p().actions,
                      children: [
                        (0, n.jsxs)("button", {
                          type: "button",
                          className: p().primary,
                          disabled: !A,
                          onClick: N,
                          children: [
                            (0, n.jsx)(f, { className: p().glyph }),
                            c("sheet.share"),
                          ],
                        }),
                        (0, n.jsxs)("div", {
                          className: p().pair,
                          children: [
                            (0, n.jsx)("button", {
                              type: "button",
                              className: p().secondary,
                              disabled: !A,
                              onClick: () => {
                                if (!A) return;
                                let e = document.createElement("a");
                                ((e.href = A.preview),
                                  (e.download = A.file.name),
                                  document.body.appendChild(e),
                                  e.click(),
                                  e.remove());
                              },
                              children: c("sheet.download"),
                            }),
                            (0, n.jsxs)("button", {
                              type: "button",
                              className: p().secondary,
                              disabled: !A,
                              onClick: j,
                              children: [
                                x
                                  ? (0, n.jsx)(i.aJ, {
                                      size: 15,
                                      strokeWidth: 2.4,
                                    })
                                  : (0, n.jsx)(i.QR, {
                                      size: 15,
                                      strokeWidth: 2.2,
                                    }),
                                x ? c("sheet.copied") : c("sheet.copy"),
                              ],
                            }),
                          ],
                        }),
                      ],
                    }),
                  ],
                }),
              }),
              k,
            )
          : null;
      }
    },
    10278: (e, t, r) => {
      "use strict";
      r.d(t, { GW: () => g, fE: () => x });
      var n = r(95155),
        a = r(12115),
        l = r(26549),
        i = r(54795),
        s = r(52973),
        o = r(6259),
        c = r(69169),
        u = r(19199),
        d = r.n(u),
        p = r(64269),
        f = r(1816),
        m = r(93059);
      function h(e, t, r, n) {
        let a = "pair.".concat(e);
        return r && a in m.Q ? n(a) : t;
      }
      let g = ["15m", "1H", "4H", "1D"];
      function x(e) {
        let t = (0, i.y)();
        return (0, n.jsx)(v, { ...e, pairs: t });
      }
      function v(e) {
        let {
            pair: t,
            onPairChange: r,
            timeframe: i,
            onTimeframeChange: u,
            timeframes: g,
            pairs: x,
          } = e,
          v = (0, l.xf)(t),
          b = (0, f.kj)(m.Q),
          y = "en" !== (0, f.Ym)(),
          k = a.useMemo(
            () =>
              [...x].sort(
                (e, t) => Number(!!t.recommended) - Number(!!e.recommended),
              ),
            [x],
          ),
          w = (0, n.jsx)(o.SQ, {
            align: "start",
            sideOffset: 6,
            className: d().menu,
            children: k.map((e) => {
              let a = e.symbol === t;
              return (0, n.jsxs)(
                o._2,
                {
                  onClick: () => r(e.symbol),
                  className: (0, p.cn)(d().item, a && d().itemOn),
                  children: [
                    (0, n.jsx)(s.o, { symbol: e.symbol, size: 28, plain: !0 }),
                    (0, n.jsxs)("div", {
                      className: d().names,
                      children: [
                        (0, n.jsx)("div", {
                          className: d().title,
                          children: e.symbol,
                        }),
                        (0, n.jsx)("div", {
                          className: d().what,
                          children: h(e.symbol, e.name, y, b),
                        }),
                      ],
                    }),
                    e.recommended &&
                      (0, n.jsx)("span", {
                        className: d().flag,
                        children: b("bar.recommended"),
                      }),
                    (0, n.jsx)("span", {
                      className: d().markSlot,
                      children: a && (0, n.jsx)(c.Y, { s: d() }),
                    }),
                  ],
                },
                e.symbol,
              );
            }),
          });
        return (0, n.jsxs)("div", {
          className: d().row,
          children: [
            (0, n.jsxs)(o.rI, {
              children: [
                (0, n.jsx)(o.ty, {
                  asChild: !0,
                  children: (0, n.jsxs)("button", {
                    className: "".concat(d().card, " ").concat(d().pair),
                    "aria-label": b("bar.selectPair"),
                    children: [
                      (0, n.jsx)("span", {
                        className: d().logo,
                        children: (0, n.jsx)(s.o, {
                          symbol: v.symbol,
                          size: 26,
                          plain: !0,
                        }),
                      }),
                      (0, n.jsxs)("span", {
                        className: d().names,
                        children: [
                          (0, n.jsx)("span", {
                            className: d().title,
                            children: v.symbol,
                          }),
                          (0, n.jsx)("span", {
                            className: d().what,
                            children: h(v.symbol, v.name, y, b).split(" / ")[0],
                          }),
                        ],
                      }),
                      (0, n.jsx)("svg", {
                        className: d().chevron,
                        viewBox: "0 0 12 8",
                        fill: "none",
                        stroke: "currentColor",
                        strokeWidth: 1.75,
                        strokeLinecap: "round",
                        strokeLinejoin: "round",
                        "aria-hidden": !0,
                        children: (0, n.jsx)("path", { d: "M1 1.5l5 5 5-5" }),
                      }),
                    ],
                  }),
                }),
                w,
              ],
            }),
            (0, n.jsx)("div", {
              className: "".concat(d().card, " ").concat(d().tfGroup),
              role: "group",
              "aria-label": b("bar.timeframe"),
              children: g.map((e) =>
                (0, n.jsx)(
                  "button",
                  {
                    type: "button",
                    onClick: () => u(e),
                    "aria-pressed": e === i,
                    className: ""
                      .concat(d().tfBtn, " ")
                      .concat(e === i ? d().tfActive : ""),
                    children: e,
                  },
                  e,
                ),
              ),
            }),
          ],
        });
      }
    },
    15482: (e, t, r) => {
      "use strict";
      r.d(t, {
        H$: () => f,
        KF: () => u,
        VU: () => b,
        c5: () => h,
        cf: () => m,
        iR: () => v,
        nt: () => _,
        ok: () => x,
        sX: () => p,
        wY: () => g,
        wf: () => d,
      });
      var n = r(26549),
        a = r(19217),
        l = r(29711),
        i = r(68926),
        s = r(60418),
        o = r(3240);
      let c = (e) => Math.round(10 * e) / 10;
      function u(e) {
        var t, r;
        return null !=
          (r = null == (t = e.breakeven) ? void 0 : t.previousStopLoss)
          ? r
          : e.stopLoss;
      }
      function d(e) {
        var t, r;
        if (e.tp2Removed || e.closedOnTp1) return !0;
        let a =
          null != (r = null == (t = n.eS[e.pair]) ? void 0 : t.decimals)
            ? r
            : 5;
        return (
          null == e.takeProfit2 ||
          !e.takeProfit2 ||
          (0, l.in)(e.takeProfit1, e.takeProfit2, a)
        );
      }
      function p(e) {
        switch (e.status) {
          case "TP2_HIT":
            return d(e)
              ? { price: e.takeProfit1, kind: "tp1" }
              : { price: e.takeProfit2, kind: "tp2" };
          case "TP1_HIT":
            return e.partialThenStopped
              ? {
                  price: e.takeProfit1,
                  kind: "tp1",
                  rest: { price: e.stopLoss, kind: (0, a.yA)(e) ? "be" : "sl" },
                }
              : { price: e.takeProfit1, kind: "tp1" };
          case "SL_HIT":
            return (0, a.Jb)(e)
              ? { price: e.entry, kind: "be" }
              : { price: e.stopLoss, kind: "sl" };
          case "CLOSED":
            return e.manualClose
              ? { price: e.manualClose.closePrice, kind: "close" }
              : null;
          case "CANCELLED":
            return e.cancellation
              ? { price: e.cancellation.cancellationPrice, kind: "cancel" }
              : null;
          default:
            return null;
        }
      }
      function f(e) {
        var t, r, n, a, l, i, s;
        return "PENDING" === e.status || "WAITING" === e.status
          ? null
          : "CLOSED" === e.status
            ? null !=
              (a =
                null != (n = null == (t = e.manualClose) ? void 0 : t.closedAt)
                  ? n
                  : e.resolvedAt)
              ? a
              : null
            : "CANCELLED" === e.status
              ? null !=
                (i =
                  null !=
                  (l = null == (r = e.cancellation) ? void 0 : r.cancelledAt)
                    ? l
                    : e.resolvedAt)
                ? i
                : null
              : null != (s = e.resolvedAt)
                ? s
                : null;
      }
      function m(e) {
        let t = f(e),
          r = Date.parse(e.analysisTime),
          n = t ? Date.parse(t) : NaN;
        return Number.isFinite(r) && Number.isFinite(n) && !(n < r)
          ? n - r
          : null;
      }
      function h(e) {
        let t =
          arguments.length > 1 && void 0 !== arguments[1] ? arguments[1] : "en";
        if (null == e || !Number.isFinite(e) || e < 0) return "—";
        let r = Math.floor(e / 6e4);
        if (r < 1) return (0, s.Tl)(o.Z, t, "dur.lt1m");
        if (r < 60) return (0, s.Tl)(o.Z, t, "dur.m", { m: r });
        let n = Math.floor(r / 60);
        if (n < 24)
          return r % 60
            ? (0, s.Tl)(o.Z, t, "dur.hm", { h: n, m: r % 60 })
            : (0, s.Tl)(o.Z, t, "dur.h", { h: n });
        let a = Math.floor(n / 24);
        return n % 24
          ? (0, s.Tl)(o.Z, t, "dur.dh", { d: a, h: n % 24 })
          : (0, s.Tl)(o.Z, t, "dur.d", { d: a });
      }
      function g(e, t) {
        let r = (function (e) {
          let t = (function (e, t) {
            let r = (function (e) {
              let t = n.eS[e];
              return t && Number.isFinite(t.pip) && t.pip > 0 ? t.pip : null;
            })(e.pair);
            return null != r &&
              Number.isFinite(t) &&
              Number.isFinite(e.entry) &&
              t
              ? c(("SELL" === e.direction ? e.entry - t : t - e.entry) / r)
              : null;
          })(e, u(e));
          return null == t || t >= 0 ? null : -t;
        })(e);
        return null == t || !Number.isFinite(t) || null == r || r <= 0
          ? null
          : c(t / r);
      }
      function x(e) {
        return null == e
          ? "—"
          : ""
              .concat(e > 0 ? "+" : e < 0 ? "−" : "")
              .concat(Math.abs(e).toFixed(1), "R");
      }
      function v(e) {
        let t = Math.abs(e).toLocaleString("en-US", {
          minimumFractionDigits: 1,
          maximumFractionDigits: 1,
        });
        return "".concat(e > 0 ? "+" : e < 0 ? "−" : "").concat(t);
      }
      function b(e) {
        let t = [...e].sort(
            (e, t) =>
              (Date.parse(t.analysisTime) || 0) -
              (Date.parse(e.analysisTime) || 0),
          ),
          r = [];
        for (let e of t) {
          let t = (0, i.SQ)(e.analysisTime) || "unknown",
            n = r[r.length - 1];
          n && n.key === t ? n.rows.push(e) : r.push({ key: t, rows: [e] });
        }
        return r;
      }
      let y = new Intl.DateTimeFormat("en-US", {
          timeZone: "UTC",
          weekday: "short",
          month: "short",
          day: "numeric",
        }),
        k = new Intl.DateTimeFormat("en-US", {
          timeZone: "UTC",
          weekday: "short",
          month: "short",
          day: "numeric",
          year: "numeric",
        }),
        w = (0, s.i$)("ar", {
          timeZone: "UTC",
          weekday: "long",
          month: "long",
          day: "numeric",
        }),
        A = (0, s.i$)("ar", {
          timeZone: "UTC",
          weekday: "long",
          month: "long",
          day: "numeric",
          year: "numeric",
        }),
        j = (0, s.i$)("fr", {
          timeZone: "UTC",
          weekday: "long",
          month: "long",
          day: "numeric",
        }),
        N = (0, s.i$)("fr", {
          timeZone: "UTC",
          weekday: "long",
          month: "long",
          day: "numeric",
          year: "numeric",
        });
      function _(e, t) {
        let r =
          arguments.length > 2 && void 0 !== arguments[2] ? arguments[2] : "en";
        if (e === t) return (0, s.Tl)(o.Z, r, "day.today");
        if (
          e ===
          (function (e) {
            let [t, r, n] = e.split("-").map(Number);
            return new Date(Date.UTC(t, r - 1, n - 1, 12))
              .toISOString()
              .slice(0, 10);
          })(t)
        )
          return (0, s.Tl)(o.Z, r, "day.yesterday");
        let [n, a, l] = e.split("-").map(Number);
        if (!n || !a || !l) return "";
        let i = new Date(Date.UTC(n, a - 1, l, 12)),
          c = String(n) === t.slice(0, 4);
        if ("ar" === r) return (c ? w : A).format(i);
        if ("fr" === r) {
          let e;
          return (
            (e = (c ? j : N).format(i)).charAt(0).toLocaleUpperCase("fr-FR") +
            e.slice(1)
          );
        }
        return (c ? y : k).format(i);
      }
    },
    19199: (e) => {
      e.exports = {
        row: "signal-control-bar_row__pw3aE",
        card: "signal-control-bar_card__Q816y",
        pair: "signal-control-bar_pair__BPM55",
        logo: "signal-control-bar_logo__2I3u0",
        names: "signal-control-bar_names___v4eY",
        title: "signal-control-bar_title__oHB1e",
        what: "signal-control-bar_what__I5gI_",
        chevron: "signal-control-bar_chevron__nDIYs",
        tfGroup: "signal-control-bar_tfGroup__0k2kD",
        tfBtn: "signal-control-bar_tfBtn__B_l59",
        tfActive: "signal-control-bar_tfActive__ULmg_",
        menu: "signal-control-bar_menu__8kS16",
        item: "signal-control-bar_item__Lf_zU",
        itemOn: "signal-control-bar_itemOn__Ucs6m",
        flag: "signal-control-bar_flag__k5Ocb",
        markSlot: "signal-control-bar_markSlot__fayvv",
        check: "signal-control-bar_check__HJUlk",
        tile1: "signal-control-bar_tile1__5q6CR",
        tile2: "signal-control-bar_tile2__AWhod",
        tick: "signal-control-bar_tick__osZq8",
      };
    },
    19217: (e, t, r) => {
      "use strict";
      r.d(t, {
        Jb: () => i,
        Ve: () => a,
        f2: () => n,
        mG: () => l,
        yA: () => s,
      });
      let n =
        "Move your SL to breakeven and secure the position. Have a great trade! \uD83D\uDCB8";
      function a(e, t, r, n) {
        var a;
        let l = r.entry;
        return {
          ...e,
          stopLoss: l,
          breakeven: {
            price: l,
            previousStopLoss: r.stopLoss,
            movedAt: t,
            ...(n ? { barAtMove: n } : {}),
          },
          levels:
            ((a = e.levels),
            a.map((e) =>
              "sl" === e.kind
                ? { ...e, kind: "be", price: l, label: "Breakeven" }
                : e,
            )),
          riskReward: 0,
        };
      }
      function l(e) {
        if (!e.breakeven || !e.createdAt) return !1;
        let t = Date.parse(e.breakeven.movedAt),
          r = Date.parse(e.createdAt);
        return Number.isFinite(t) && Number.isFinite(r) && t < r - 1e3;
      }
      function i(e) {
        return "SL_HIT" === e.status && s(e);
      }
      function s(e) {
        return (
          !!Number.isFinite(e.entry) &&
          !!Number.isFinite(e.stopLoss) &&
          Math.abs(e.stopLoss - e.entry) <=
            1e-9 * Math.max(1, Math.abs(e.entry))
        );
      }
    },
    20063: (e, t, r) => {
      "use strict";
      var n = r(47260);
      (r.o(n, "usePathname") &&
        r.d(t, {
          usePathname: function () {
            return n.usePathname;
          },
        }),
        r.o(n, "useRouter") &&
          r.d(t, {
            useRouter: function () {
              return n.useRouter;
            },
          }),
        r.o(n, "useSearchParams") &&
          r.d(t, {
            useSearchParams: function () {
              return n.useSearchParams;
            },
          }));
    },
    20820: (e, t, r) => {
      "use strict";
      r.d(t, {
        $U: () => tB,
        AJ: () => tH,
        Do: () => eZ,
        F1: () => eJ,
        FE: () => tR,
        FI: () => tz,
        FW: () => ty,
        G5: () => tf,
        GO: () => t2,
        Gr: () => e7,
        Gv: () => tX,
        HD: () => ts,
        Hb: () => tJ,
        Jl: () => e1,
        Jp: () => tI,
        Kq: () => tO,
        LM: () => tp,
        MA: () => tD,
        MY: () => tv,
        Md: () => t5,
        NF: () => tF,
        Oe: () => e9,
        Ot: () => th,
        PI: () => tE,
        Pj: () => tb,
        QR: () => e6,
        Qp: () => eX,
        R0: () => tg,
        TB: () => t_,
        Tx: () => e4,
        Ud: () => tT,
        VH: () => eQ,
        Vn: () => tA,
        We: () => t0,
        X: () => tU,
        XI: () => tn,
        X_: () => tt,
        Xs: () => tP,
        a4: () => tG,
        aJ: () => eK,
        bO: () => tl,
        bl: () => tu,
        c_: () => e5,
        e9: () => tk,
        eM: () => tw,
        eP: () => tW,
        f2: () => ta,
        fr: () => e0,
        gE: () => tm,
        gH: () => eH,
        hc: () => eW,
        iU: () => tY,
        kU: () => te,
        kV: () => ti,
        kl: () => tL,
        kr: () => td,
        nk: () => eG,
        nt: () => tS,
        oF: () => tx,
        ox: () => tj,
        qz: () => tr,
        rW: () => tq,
        s6: () => e$,
        sO: () => tc,
        sU: () => tN,
        uW: () => tM,
        vE: () => tV,
        vj: () => tQ,
        wV: () => tK,
        wt: () => t$,
        xv: () => tZ,
        y1: () => t1,
        y5: () => e8,
        yQ: () => e2,
        yd: () => eV,
        zD: () => e3,
        zT: () => to,
        zW: () => tC,
      });
      var n = r(95155);
      r(12115);
      var a = r(55606),
        l = r(88125),
        i = r(56701),
        s = r(60043),
        o = r(29632),
        c = r(39059),
        u = r(34080),
        d = r(40116),
        p = r(21219),
        f = r(93216),
        m = r(89448),
        h = r(72062),
        g = r(45748),
        x = r(83053),
        v = r(6956),
        b = r(96059),
        y = r(49537),
        k = r(36834),
        w = r(72019),
        A = r(99200),
        j = r(53866),
        N = r(85881),
        _ = r(65361),
        S = r(52704),
        L = r(15233),
        P = r(77540),
        R = r(78710),
        E = r(45945),
        T = r(95343),
        C = r(8443),
        M = r(48136),
        U = r(25923),
        I = r(9015),
        O = r(49438),
        z = r(93925),
        D = r(36778),
        F = r(10874),
        B = r(63909),
        q = r(58998),
        Y = r(7769),
        W = r(50090),
        V = r(91038),
        H = r(42510),
        G = r(78207),
        X = r(12299),
        Z = r(35821),
        J = r(13948),
        Q = r(79484),
        $ = r(74623),
        K = r(18430),
        ee = r(89731),
        et = r(57218),
        er = r(88307),
        en = r(34065),
        ea = r(56200),
        el = r(51915),
        ei = r(24287),
        es = r(88006),
        eo = r(89182),
        ec = r(9554),
        eu = r(33065),
        ed = r(28968),
        ep = r(45516),
        ef = r(36766),
        em = r(95108),
        eh = r(57703),
        eg = r(28702),
        ex = r(63924),
        ev = r(36337),
        eb = r(8768),
        ey = r(51691),
        ek = r(46408),
        ew = r(43569),
        eA = r(35380),
        ej = r(17349),
        eN = r(23761),
        e_ = r(27980),
        eS = r(88495),
        eL = r(86830),
        eP = r(49128),
        eR = r(46696),
        eE = r(86302),
        eT = r(32187),
        eC = r(3907),
        eM = r(88453),
        eU = r(68704),
        eI = r(24268),
        eO = r(43240),
        ez = r(41715),
        eD = r(6998),
        eF = r(71903),
        eB = r(10258),
        eq = r(64269);
      function eY(e) {
        let t = (t) => {
          let { className: r, size: a, ...l } = t;
          return (0, n.jsx)(e, {
            "aria-hidden": !0,
            className: (0, eq.cn)(
              null == a && "inline-block h-5 w-5 shrink-0",
              r,
            ),
            ...(null != a ? { width: a, height: a } : {}),
            ...l,
          });
        };
        return ((t.displayName = "Icon"), t);
      }
      eY(a.A);
      let eW = eY(l.A),
        eV = eY(i.A),
        eH = eY(s.A),
        eG = eY(o.A),
        eX = eY(c.A),
        eZ = eY(u.A),
        eJ = eY(d.A),
        eQ = eY(p.A);
      eY(f.A);
      let e$ = eY(m.A);
      eY(h.A);
      let eK = eY(g.A),
        e0 = eY(x.A),
        e1 = eY(v.A),
        e2 = eY(b.A),
        e5 = eY(y.A),
        e3 = eY(k.A),
        e4 = eY(w.A);
      eY(A.A);
      let e6 = eY(j.A),
        e8 = eY(N.A),
        e9 = eY(_.A),
        e7 = eY(S.A),
        te = eY(L.A),
        tt = eY(P.A),
        tr = eY(R.A),
        tn = eY(E.A),
        ta = eY(T.A);
      eY(C.A);
      let tl = eY(M.A),
        ti = eY(U.A),
        ts = eY(I.A),
        to = eY(O.A),
        tc = eY(z.A),
        tu = eY(D.A),
        td = eY(F.A),
        tp = eY(B.A),
        tf = eY(q.A);
      eY(Y.A);
      let tm = eY(W.A),
        th = eY(V.A),
        tg = eY(H.A);
      eY(G.A);
      let tx = eY(X.A),
        tv = eY(Z.A);
      (eY(J.A), eY(Q.A), eY($.A), eY(K.A));
      let tb = eY(ee.A),
        ty = eY(et.A);
      eY(er.A);
      let tk = eY(F.A),
        tw = eY(en.A),
        tA = eY(ea.A);
      (eY(ea.A), eY(el.A), eY(ei.A), eY(es.A));
      let tj = eY(ei.A),
        tN = eY(_.A);
      eY(eo.A);
      let t_ = eY(ec.A),
        tS = eY(eu.A),
        tL = eY(ed.A),
        tP = eY(ep.A),
        tR = eY(ef.A);
      eY(x.A);
      let tE = eY(em.A),
        tT = eY(eh.A);
      (eY(eg.A), eY(ex.A), eY(ev.A));
      let tC = eY(eb.A),
        tM = eY(ey.A);
      eY(ek.A);
      let tU = eY(ew.A),
        tI = eY(eA.A),
        tO = eY(ej.A);
      eY(a.A);
      let tz = eY(en.A),
        tD = eY(eN.A),
        tF = eY(e_.A),
        tB = eY(eS.A);
      eY(eL.A);
      let tq = eY(v.A),
        tY = eY(eP.A);
      eY(eR.A);
      let tW = eY(eR.A);
      eY(eE.A);
      let tV = eY(eT.A),
        tH = eY(eC.A),
        tG = eY(eM.A),
        tX = eY(T.A);
      eY(eU.A);
      let tZ = eY(eI.A),
        tJ = eY(eO.A),
        tQ = eY(ez.A),
        t$ = eY(es.A),
        tK = eY(ei.A);
      eY(es.A);
      let t0 = eY(er.A),
        t1 = eY(ev.A),
        t2 = eY(eD.A),
        t5 = eY(eF.A);
      (eY(eB.A), eY(eL.A));
    },
    24877: (e, t, r) => {
      "use strict";
      r.d(t, { s: () => i });
      var n = r(95155),
        a = r(12115),
        l = r(6826);
      function i(e) {
        let { text: t } = e,
          r = (0, l.FQ)(t);
        return 1 !== r.length || r[0].style
          ? (0, n.jsx)(n.Fragment, {
              children: r.map((e, t) =>
                e.style
                  ? (0, n.jsx)("span", { style: e.style, children: e.text }, t)
                  : (0, n.jsx)(a.Fragment, { children: e.text }, t),
              ),
            })
          : (0, n.jsx)(n.Fragment, { children: r[0].text });
      }
    },
    27063: (e, t, r) => {
      "use strict";
      r.d(t, { q: () => f, c: () => m });
      var n = r(95155);
      let a = ["rej", "far", "ag1h", "mo", "agpdc", "bare", "inopp"],
        l = {
          rej: "Confirmed by a rejection, not an engulfing candle",
          far: "Closed in the zone's far half",
          ag1h: "Against the last 1H break of structure",
          mo: "Beyond New York's midnight open (a buy under it, a sell over it)",
          agpdc: "Against the previous trading day's candle",
          bare: "A plain gap the chart's map never drew",
          inopp: "Entry inside a live opposite 1H zone",
        };
      function i(e) {
        return (
          !!e &&
          "object" == typeof e &&
          ("A" === e.grade || "B" === e.grade) &&
          "number" == typeof e.score &&
          Number.isFinite(e.score) &&
          !!e.flags &&
          "object" == typeof e.flags &&
          a.every((t) => "boolean" == typeof e.flags[t])
        );
      }
      let s = (e) =>
          "Grade "
            .concat(e.grade, " \xb7 ")
            .concat(e.score, "/")
            .concat(a.length),
        o = (e) => a.filter((t) => e.flags[t]).map((e) => l[e]),
        c = (e) => {
          let t = o(e);
          return ""
            .concat(s(e))
            .concat(
              t.length
                ? ": ".concat(t.join("; "))
                : ": no reading on the better side",
              ". Information only: it changes no trade.",
            );
        };
      var u = r(87965),
        d = r(64269);
      let p = (e) =>
        "A" === e.grade ? "var(--card-gold, #fdd543)" : u.PANEL_MUTED;
      function f(e) {
        let { grade: t, className: r } = e;
        return i(t)
          ? (0, n.jsxs)("span", {
              "data-drawn-grade": t.grade,
              title: c(t),
              "aria-label": s(t),
              className: (0, d.cn)(
                "inline-flex h-[18px] shrink-0 items-center gap-0.5 rounded-full px-1.5 text-[10.5px] font-semibold leading-none tabular",
                r,
              ),
              style: {
                color: p(t),
                background: "rgba(var(--ov-rgb, 255,255,255),0.06)",
              },
              children: [
                t.grade,
                (0, n.jsx)("span", {
                  className: "font-normal",
                  style: { color: u.PANEL_FAINT },
                  children: t.score,
                }),
              ],
            })
          : null;
      }
      function m(e) {
        let { grade: t, withheld: r = !1, className: a } = e;
        if (!i(t)) return null;
        let l = o(t);
        return (0, n.jsxs)("details", {
          "data-drawn-grade": t.grade,
          className: (0, d.cn)("group text-[12px] leading-[1.45]", a),
          children: [
            (0, n.jsxs)("summary", {
              title: c(t),
              className:
                "flex cursor-pointer list-none items-center gap-1.5 select-none [&::-webkit-details-marker]:hidden",
              style: { color: u.PANEL_FAINT },
              children: [
                (0, n.jsx)("span", {
                  className: "font-semibold tabular",
                  style: { color: p(t) },
                  children: s(t),
                }),
                (0, n.jsx)("span", { children: "\xb7 admin only" }),
                r &&
                  (0, n.jsx)("span", {
                    "data-members-withheld": "",
                    children: "\xb7 not sent to members",
                  }),
                (0, n.jsx)("svg", {
                  viewBox: "0 0 12 12",
                  className:
                    "h-3 w-3 transition-transform duration-200 group-open:rotate-180",
                  "aria-hidden": !0,
                  children: (0, n.jsx)("path", {
                    d: "M3 4.5 6 7.5 9 4.5",
                    fill: "none",
                    stroke: "currentColor",
                    strokeWidth: "1.4",
                    strokeLinecap: "round",
                    strokeLinejoin: "round",
                  }),
                }),
              ],
            }),
            (0, n.jsx)("ul", {
              className: "mt-1.5 space-y-0.5 ps-1",
              style: { color: u.PANEL_MUTED },
              children: l.length
                ? l.map((e) => (0, n.jsxs)("li", { children: ["\xb7 ", e] }, e))
                : (0, n.jsx)("li", {
                    children: "\xb7 No reading on the better side",
                  }),
            }),
            (0, n.jsx)("p", {
              className: "mt-1 ps-1",
              style: { color: u.PANEL_FAINT },
              children: r
                ? "Members were not sent this trade (Gold: strong trades only, in AI Control). The engine ran it as every trade."
                : "Information only: the grade changes no trade.",
            }),
          ],
        });
      }
    },
    30895: (e, t, r) => {
      "use strict";
      (r.r(t), r.d(t, { AppToaster: () => k, toast: () => b }));
      var n = r(95155),
        a = r(12115),
        l = r(43184);
      (r(87287), r(23745));
      var i = r(36822);
      function s(e) {
        return () =>
          (0, n.jsx)("svg", {
            viewBox: "0 0 24 24",
            fill: "none",
            stroke: "currentColor",
            strokeWidth: "1.8",
            strokeLinecap: "round",
            strokeLinejoin: "round",
            "aria-hidden": !0,
            children: (0, n.jsx)("path", { d: e }),
          });
      }
      let o = s(
          "M9 12.75 11.25 15 15 9.75M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z",
        ),
        c = s(
          "m9.75 9.75 4.5 4.5m0-4.5-4.5 4.5M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z",
        ),
        u = s(
          "m11.25 11.25.041-.02a.75.75 0 0 1 1.063.852l-.708 2.836a.75.75 0 0 0 1.063.853l.041-.021M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Zm-9-3.75h.008v.008H12V8.25Z",
        ),
        d = s("M6 18 18 6M6 6l12 12"),
        p = s(
          "M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126ZM12 15.75h.008v.008H12v-.008Z",
        ),
        f = null,
        m = [];
      function h(e, t) {
        let r = {};
        r.id = e.show({
          ...t,
          actionsSlot: (0, n.jsx)(l.Button, {
            icon: d,
            attributes: { "aria-label": "Dismiss" },
            onClick: () => {
              r.id && e.hide(r.id);
            },
          }),
        });
      }
      function g(e) {
        f ? h(f, e) : (m.push(e), (0, i.b)());
      }
      let x = (e) => (0, n.jsx)("span", { dir: "auto", children: e });
      function v(e, t, r) {
        return {
          ...((null == t ? void 0 : t.description)
            ? { title: x(e), text: x(t.description) }
            : { text: x(e) }),
          position: "top",
          timeout: "short",
          ...r,
        };
      }
      let b = {
        success: (e, t) => g(v(e, t, { icon: o, color: "positive" })),
        error: (e, t) =>
          g(v(e, t, { icon: c, color: "critical", timeout: "long" })),
        info: (e, t) => g(v(e, t, { icon: u, color: "neutral" })),
        warning: (e, t) =>
          g(v(e, t, { icon: p, color: "neutral", timeout: "long" })),
        message: (e, t) => g(v(e, t, { icon: u, color: "neutral" })),
      };
      function y() {
        let e = (0, l.useToast)();
        return (
          a.useEffect(() => {
            for (f = e; m.length;) h(e, m.shift());
            return () => {
              f === e && (f = null);
            };
          }, [e]),
          null
        );
      }
      function k() {
        let [e] = a.useState(
          () =>
            "undefined" != typeof document &&
            "rtl" === document.documentElement.dir,
        );
        return (0, n.jsx)("div", {
          className: "app-toasts",
          children: (0, n.jsx)(l.Reshaped, {
            theme: "slate",
            defaultColorMode: "dark",
            defaultRTL: e,
            children: (0, n.jsx)(y, {}),
          }),
        });
      }
    },
    36822: (e, t, r) => {
      "use strict";
      r.d(t, { b: () => l, d: () => i });
      let n = !1,
        a = new Set();
      function l() {
        if (!n) {
          for (let e of ((n = !0), [...a])) e();
          a.clear();
        }
      }
      function i(e) {
        return n
          ? (e(), () => {})
          : (a.add(e),
            () => {
              a.delete(e);
            });
      }
    },
    40775: (e, t, r) => {
      "use strict";
      function n(e, t) {
        let { takeProfit1: r, takeProfit2: n } = e;
        return null != n && !!Number.isFinite(n) && n !== r && t === r;
      }
      function a(e, t, r, n) {
        return i(e, t, r, n);
      }
      function l(e, t, r, n, a) {
        return i(e, t, r, a);
      }
      function i(e, t, r, n) {
        return Math.round((("BUY" === e ? r - t : t - r) / n) * 10) / 10;
      }
      function s(e, t, r) {
        var n, a;
        let l = [
          t.takeProfit1,
          t.takeProfit2,
          t.stopLoss,
          null != (a = t.previousStopLoss)
            ? a
            : null == (n = t.breakeven)
              ? void 0
              : n.previousStopLoss,
        ];
        return null != r && l.some((e) => null != e && e === r)
          ? r
          : "tp" === e
            ? t.takeProfit1
            : t.stopLoss;
      }
      r.d(t, {
        Ce: () => a,
        En: () => n,
        Kx: () => s,
        Le: () => i,
        am: () => l,
      });
    },
    43630: (e, t, r) => {
      "use strict";
      r.d(t, {
        Fn: () => f,
        K1: () => h,
        Q$: () => s,
        iY: () => m,
        kB: () => c,
        lS: () => p,
        nL: () => u,
        uG: () => d,
      });
      var n = r(95155);
      r(12115);
      var a = r(85221),
        l = r(908),
        i = r.n(l);
      let s = "linear-gradient(135deg,#ffe27a 0%,#ffcc00 52%,#cca000 100%)",
        o = {
          gold: "var(--ring-gold, 255,214,80)",
          purple: "var(--ring-purple, 168,113,249)",
          grey: "var(--ring-silver, 255,255,255)",
        },
        c = "var(--lit-bg, #0c0c0c)",
        u = 16;
      function d(e) {
        let { tone: t, on: r = !0, radius: a = u, width: l = 2 } = e,
          i = o[t],
          s = {
            WebkitMask:
              "linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0)",
            WebkitMaskComposite: "xor",
            maskComposite: "exclude",
          };
        return (0, n.jsxs)(n.Fragment, {
          children: [
            (0, n.jsx)("span", {
              "aria-hidden": !0,
              className: "pointer-events-none absolute inset-0",
              style: {
                ...s,
                borderRadius: a,
                padding: l,
                background:
                  "conic-gradient(from 0deg at 50% 50%,rgba(var(--ring-rgb),0.095) 0deg,rgba(var(--ring-rgb),0.092) 30deg,rgba(var(--ring-rgb),0.089) 59deg,rgba(var(--ring-rgb),0.083) 69deg,rgba(var(--ring-rgb),0.098) 76deg,rgba(var(--ring-rgb),0.116) 81deg,rgba(var(--ring-rgb),0.123) 92deg,rgba(var(--ring-rgb),0.132) 101deg,rgba(var(--ring-rgb),0.123) 103deg,rgba(var(--ring-rgb),0.077) 110deg,rgba(var(--ring-rgb),0.058) 126deg,rgba(var(--ring-rgb),0.046) 150deg,rgba(var(--ring-rgb),0.037) 187deg,rgba(var(--ring-rgb),0.040) 210deg,rgba(var(--ring-rgb),0.046) 238deg,rgba(var(--ring-rgb),0.064) 252deg,rgba(var(--ring-rgb),0.104) 256deg,rgba(var(--ring-rgb),0.153) 262deg,rgba(var(--ring-rgb),0.218) 272deg,rgba(var(--ring-rgb),0.260) 281deg,rgba(var(--ring-rgb),0.245) 283deg,rgba(var(--ring-rgb),0.184) 295deg,rgba(var(--ring-rgb),0.132) 307deg,rgba(var(--ring-rgb),0.110) 330deg,rgba(var(--ring-rgb),0.095) 360deg)".replace(
                    /var\(--ring-rgb\)/g,
                    i,
                  ),
                opacity: +!!r,
                transition: "opacity 300ms ease",
              },
            }),
            (0, n.jsx)("span", {
              "aria-hidden": !0,
              className: "pointer-events-none absolute inset-0",
              style: {
                ...s,
                borderRadius: a,
                padding: l / 2,
                background:
                  "conic-gradient(from 0deg at 50% 50%,rgba(var(--ring-rgb),0.050) 0deg,rgba(var(--ring-rgb),0.049) 30deg,rgba(var(--ring-rgb),0.047) 59deg,rgba(var(--ring-rgb),0.044) 69deg,rgba(var(--ring-rgb),0.052) 76deg,rgba(var(--ring-rgb),0.061) 81deg,rgba(var(--ring-rgb),0.065) 92deg,rgba(var(--ring-rgb),0.070) 101deg,rgba(var(--ring-rgb),0.065) 103deg,rgba(var(--ring-rgb),0.040) 110deg,rgba(var(--ring-rgb),0.031) 126deg,rgba(var(--ring-rgb),0.024) 150deg,rgba(var(--ring-rgb),0.019) 187deg,rgba(var(--ring-rgb),0.021) 210deg,rgba(var(--ring-rgb),0.024) 238deg,rgba(var(--ring-rgb),0.034) 252deg,rgba(var(--ring-rgb),0.055) 256deg,rgba(var(--ring-rgb),0.081) 262deg,rgba(var(--ring-rgb),0.115) 272deg,rgba(var(--ring-rgb),0.137) 281deg,rgba(var(--ring-rgb),0.129) 283deg,rgba(var(--ring-rgb),0.097) 295deg,rgba(var(--ring-rgb),0.070) 307deg,rgba(var(--ring-rgb),0.058) 330deg,rgba(var(--ring-rgb),0.050) 360deg)".replace(
                    /var\(--ring-rgb\)/g,
                    i,
                  ),
                opacity: +!!r,
                transition: "opacity 300ms ease",
              },
            }),
          ],
        });
      }
      function p(e) {
        let {
            tone: t,
            on: r = !0,
            radius: l = u,
            width: s = 2,
            stroke: o,
            path: c,
          } = e,
          d =
            null != o
              ? o
              : "gold" === t
                ? "var(--orbit-gold, #ffd633)"
                : "purple" === t
                  ? "var(--orbit-purple, #cdb0ff)"
                  : "var(--orbit-silver, #e7e8ec)",
          p = s / 2,
          f = a.I.map((e, t) => {
            let r = {
              className: i().l,
              pathLength: 1e3,
              strokeWidth: s,
              style: {
                stroke: d,
                "--o": e.offset,
                strokeOpacity: e.opacity,
                strokeDasharray: "".concat(e.dash, " ").concat(e.gap),
              },
            };
            return c
              ? (0, n.jsx)("path", { d: c, ...r }, t)
              : (0, n.jsx)(
                  "rect",
                  {
                    x: "0",
                    y: "0",
                    width: "100%",
                    height: "100%",
                    rx: Math.max(0, l - p),
                    ...r,
                  },
                  t,
                );
          });
        return (0, n.jsx)("span", {
          "aria-hidden": !0,
          className: "pointer-events-none absolute",
          style: {
            inset: p,
            opacity: r ? ("silver" === t ? 0.48 : 0.8) : 0,
            transition: "opacity 300ms ease",
          },
          children: (0, n.jsx)("svg", { className: i().svg, children: f }),
        });
      }
      function f(e, t, r) {
        let n = Math.min(e, t) / 2,
          [a, l, i, s] = r.map((e) => Math.max(0, Math.min(e, n))),
          o = (e) => Number(e.toFixed(2));
        return [
          "M ".concat(o(a), " 0"),
          "H ".concat(o(e - l)),
          l
            ? "A "
                .concat(o(l), " ")
                .concat(o(l), " 0 0 1 ")
                .concat(o(e), " ")
                .concat(o(l))
            : "L ".concat(o(e), " 0"),
          "V ".concat(o(t - i)),
          i
            ? "A "
                .concat(o(i), " ")
                .concat(o(i), " 0 0 1 ")
                .concat(o(e - i), " ")
                .concat(o(t))
            : "L ".concat(o(e), " ").concat(o(t)),
          "H ".concat(o(s)),
          s
            ? "A "
                .concat(o(s), " ")
                .concat(o(s), " 0 0 1 0 ")
                .concat(o(t - s))
            : "L 0 ".concat(o(t)),
          "V ".concat(o(a)),
          a
            ? "A ".concat(o(a), " ").concat(o(a), " 0 0 1 ").concat(o(a), " 0")
            : "L 0 0",
          "Z",
        ].join(" ");
      }
      function m(e) {
        let { on: t, radius: r = u } = e;
        return (0, n.jsx)("span", {
          "aria-hidden": !0,
          className: "pointer-events-none absolute inset-0",
          style: {
            borderRadius: r,
            background:
              "var(--lit-wash, linear-gradient(180deg,#1c1508 0%,#141008 58%,#100d07 100%))",
            opacity: +!!t,
            transition: "opacity 300ms ease",
          },
        });
      }
      function h(e) {
        return {
          boxShadow: e
            ? "var(--lit-shadow-on, 0 0 0 1px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.10))"
            : "var(--lit-shadow-off, 0 0 0 1px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.03))",
          transition: "box-shadow 300ms ease",
        };
      }
    },
    54795: (e, t, r) => {
      "use strict";
      r.d(t, { y: () => c });
      var n = r(12115),
        a = r(26549),
        l = r(30926);
      let i = (0, l.createServerReference)(
          "0021f117e83a204f803aca8485fdfc7fec43fb1af1",
          l.callServer,
          void 0,
          l.findSourceMapURL,
          "getEnabledInstruments",
        ),
        s = "exunu:enabled-instruments",
        o = null;
      function c() {
        let [e, t] = n.useState(() => o);
        return (
          n.useEffect(() => {
            let e = !0;
            if (null == o) {
              let e = (function () {
                try {
                  let e = localStorage.getItem(s);
                  if (!e) return null;
                  let t = JSON.parse(e);
                  return Array.isArray(t)
                    ? t.filter((e) => "string" == typeof e)
                    : null;
                } catch (e) {
                  return null;
                }
              })();
              e && t(e);
            }
            return (
              i()
                .then((r) => {
                  o = r;
                  try {
                    localStorage.setItem(s, JSON.stringify(r));
                  } catch (e) {}
                  e && t(r);
                })
                .catch(() => {}),
              () => {
                e = !1;
              }
            );
          }, []),
          n.useMemo(
            () => (e ? a.Ox.filter((t) => e.includes(t.symbol)) : []),
            [e],
          )
        );
      }
    },
    57330: (e, t, r) => {
      "use strict";
      r.d(t, { Lr: () => o, NI: () => a, cB: () => s, td: () => l });
      var n = r(12115);
      let a = (e) => "\x01".concat(e, "\x02");
      function l(e, t) {
        let r = e.split(/\u0001(\w+)\u0002/);
        return n.createElement(
          n.Fragment,
          null,
          ...r.map((e, r) => {
            var n;
            return r % 2 ? (null != (n = t[e]) ? n : null) : e;
          }),
        );
      }
      let i = new WeakMap();
      function s(e, t, r) {
        for (let n of (function (e) {
          let t = i.get(e);
          if (t) return t;
          for (let [r, n] of ((t = []), Object.entries(e))) {
            if (!r.startsWith("err.")) continue;
            let e = "string" == typeof n.en ? n.en : n.en.other,
              a = [],
              l = e
                .split(/(\{\w+\})/)
                .map((e) => {
                  let t = /^\{(\w+)\}$/.exec(e);
                  return t
                    ? (a.push(t[1]), "(.+?)")
                    : e.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
                })
                .join("");
            t.push({ key: r, re: new RegExp("^".concat(l, "$")), names: a });
          }
          return (i.set(e, t), t);
        })(e)) {
          let e = n.re.exec(r);
          if (!e) continue;
          let a = {};
          return (
            n.names.forEach((t, r) => (a[t] = e[r + 1])),
            t(n.key, n.names.length ? a : void 0)
          );
        }
        return r;
      }
      let o = {
        "guide.title": {
          en: "How It Works",
          ar: "كيف تعمل المنصة",
          fr: "Comment \xe7a marche",
        },
        "guide.sub": {
          en: "From sign-up to your first AI signal in five simple steps.",
          ar: "من التسجيل إلى أول إشارة بالذكاء الاصطناعي في خمس خطوات بسيطة.",
          fr: "De l’inscription \xe0 votre premier signal IA, en cinq \xe9tapes simples.",
        },
        "guide.step1.title": {
          en: "Join Our Partner Broker",
          ar: "انضم إلى الوسيط الشريك",
          fr: "Rejoignez notre courtier partenaire",
        },
        "guide.step1.text": {
          en: "Register with our partner broker using our affiliate link. This verifies you as an eligible partner user.",
          ar: "سجّل لدى الوسيط الشريك عبر رابط الإحالة الخاص بنا، فيُثبت ذلك أنك مستخدم مؤهَّل لدى الشريك.",
          fr: "Inscrivez-vous chez notre courtier partenaire via notre lien d’affiliation. Vous \xeates ainsi reconnu comme utilisateur partenaire \xe9ligible.",
        },
        "guide.step2.title": {
          en: "Verify Your ID",
          ar: "أكّد معرّفك",
          fr: "Confirmez votre identifiant",
        },
        "guide.step2.text": {
          en: "Upload a screenshot of your broker account ID so we can match your account.",
          ar: "ارفع لقطة شاشة لمعرّف حسابك لدى الوسيط لنطابق حسابك.",
          fr: "Envoyez une capture d’\xe9cran de l’identifiant de votre compte chez le courtier, pour que nous puissions le rattacher \xe0 votre compte.",
        },
        "guide.step3.title": {
          en: "Deposit at Least {amount}",
          ar: "أودِع {amount} على الأقل",
          fr: "D\xe9posez au moins {amount}",
        },
        "guide.step3.text": {
          en: "Fund your broker account with a minimum of {amount} and upload proof, or unlock instantly by paying with crypto (USDT / BTC).",
          ar: "موّل حسابك لدى الوسيط بمبلغ {amount} على الأقل وارفع الإثبات، أو افتح الوصول فورًا بالدفع بالعملات الرقمية (USDT / BTC).",
          fr: "Alimentez votre compte chez le courtier d’au moins {amount} et envoyez la preuve, ou d\xe9bloquez l’acc\xe8s imm\xe9diatement en payant en crypto (USDT / BTC).",
        },
        "guide.step4.title": {
          en: "Get Approved",
          ar: "احصل على الموافقة",
          fr: "Obtenez la validation",
        },
        "guide.step4.text": {
          en: "Our team verifies your submission and activates your AI access, usually within 24 hours.",
          ar: "يتحقق فريقنا من طلبك ويفعّل وصولك إلى الذكاء الاصطناعي، عادةً خلال 24 ساعة.",
          fr: "Notre \xe9quipe v\xe9rifie votre demande et active votre acc\xe8s IA, g\xe9n\xe9ralement sous 24 heures.",
        },
        "guide.step5.title": {
          en: "Start AI Analysis",
          ar: "ابدأ التحليل بالذكاء الاصطناعي",
          fr: "Lancez l’analyse IA",
        },
        "guide.step5.text": {
          en: "Pick a pair and timeframe, run the AI agents and get instant signals with reasoning.",
          ar: "اختر الزوج والإطار الزمني، وشغّل وكلاء الذكاء الاصطناعي لتحصل على إشارات فورية مع أسبابها.",
          fr: "Choisissez une paire et une unit\xe9 de temps, lancez les agents IA et recevez des signaux instantan\xe9s, avec leur justification.",
        },
        "guide.benefits": {
          en: "What you get",
          ar: "ما الذي تحصل عليه",
          fr: "Ce que vous obtenez",
        },
        "guide.benefit1.title": {
          en: "Clear signals",
          ar: "إشارات واضحة",
          fr: "Des signaux clairs",
        },
        "guide.benefit1.text": {
          en: "BUY / SELL with entry, two take-profits and a stop-loss.",
          ar: "شراء / بيع مع نقطة الدخول وهدفين لجني الأرباح ووقف للخسارة.",
          fr: "ACHAT / VENTE avec l’entr\xe9e, deux take profits et un stop loss.",
        },
        "guide.benefit2.title": {
          en: "Defined levels",
          ar: "مستويات محددة",
          fr: "Des niveaux d\xe9finis",
        },
        "guide.benefit2.text": {
          en: "Every signal includes exact entry, stop-loss and risk/reward.",
          ar: "كل إشارة تتضمن نقطة الدخول الدقيقة ووقف الخسارة ونسبة المخاطرة إلى العائد.",
          fr: "Chaque signal indique l’entr\xe9e exacte, le stop loss et le rapport gain/risque.",
        },
        "guide.benefit3.title": {
          en: "Transparent reasoning",
          ar: "أسباب واضحة",
          fr: "Un raisonnement transparent",
        },
        "guide.benefit3.text": {
          en: "Trend, momentum, support/resistance and volatility, explained.",
          ar: "الاتجاه والزخم والدعم والمقاومة والتقلب، مشروحة بوضوح.",
          fr: "Tendance, momentum, supports/r\xe9sistances et volatilit\xe9, expliqu\xe9s.",
        },
        "guide.markets": {
          en: "Supported markets",
          ar: "الأسواق المدعومة",
          fr: "March\xe9s couverts",
        },
        "guide.kind.forex": { en: "forex", ar: "فوركس", fr: "forex" },
        "guide.kind.metal": { en: "metal", ar: "معادن", fr: "m\xe9tal" },
        "guide.kind.crypto": { en: "crypto", ar: "عملات رقمية", fr: "crypto" },
        "guide.kind.index": { en: "index", ar: "مؤشرات", fr: "indice" },
        "guide.ready": {
          en: "Ready to unlock AI analysis?",
          ar: "هل أنت مستعد لفتح التحليل بالذكاء الاصطناعي؟",
          fr: "Pr\xeat \xe0 d\xe9bloquer l’analyse IA ?",
        },
        "guide.readySub": {
          en: "Complete the steps and start trading with clarity.",
          ar: "أكمل الخطوات وابدأ التداول بوضوح.",
          fr: "Suivez les \xe9tapes et tradez en toute clart\xe9.",
        },
        "guide.unlock": {
          en: "Unlock Access",
          ar: "فتح الوصول",
          fr: "D\xe9bloquer l’acc\xe8s",
        },
        "alerts.title": { en: "Alerts", ar: "التنبيهات", fr: "Alertes" },
        "alerts.sub": {
          en: "All your trading alerts in one place",
          ar: "كل تنبيهات التداول في مكان واحد",
          fr: "Toutes vos alertes de trading au m\xeame endroit",
        },
        "alerts.empty": {
          en: "No alerts yet",
          ar: "لا تنبيهات بعد",
          fr: "Aucune alerte pour l’instant",
        },
        "alerts.emptySub": {
          en: "Run an AI analysis and save a signal, alerts will appear here as trades develop.",
          ar: "شغّل تحليلًا بالذكاء الاصطناعي واحفظ إشارة، وستظهر التنبيهات هنا مع تطور الصفقات.",
          fr: "Lancez une analyse IA et enregistrez un signal\xa0: les alertes appara\xeetront ici \xe0 mesure que les trades \xe9voluent.",
        },
        "alerts.goSignals": {
          en: "Go to Signals",
          ar: "الذهاب إلى الإشارات",
          fr: "Aller aux signaux",
        },
        "alerts.end": {
          en: "You've reached the end",
          ar: "وصلت إلى النهاية",
          fr: "Vous avez tout vu",
        },
        "alerts.close": { en: "Close", ar: "إغلاق", fr: "Fermer" },
        "alerts.group.Today": { en: "Today", ar: "اليوم", fr: "Aujourd’hui" },
        "alerts.group.Yesterday": { en: "Yesterday", ar: "أمس", fr: "Hier" },
        "alerts.group.Earlier": {
          en: "Earlier",
          ar: "في وقت سابق",
          fr: "Plus t\xf4t",
        },
        "alerts.kind.newBuy": {
          en: "New BUY Signal",
          ar: "إشارة شراء جديدة",
          fr: "Nouveau signal d’ACHAT",
        },
        "alerts.kind.newSell": {
          en: "New SELL Signal",
          ar: "إشارة بيع جديدة",
          fr: "Nouveau signal de VENTE",
        },
        "alerts.kind.forming": {
          en: "Setup Forming",
          ar: "إعداد قيد التشكل",
          fr: "Setup en formation",
        },
        "alerts.kind.breakeven": {
          en: "Closed at Breakeven",
          ar: "أُغلقت عند نقطة التعادل",
          fr: "Cl\xf4tur\xe9 \xe0 breakeven",
        },
        "alerts.kind.stopHit": {
          en: "Stop Loss Hit",
          ar: "تم ضرب وقف الخسارة",
          fr: "Stop loss touch\xe9",
        },
        "alerts.kind.profit": {
          en: "Signal Closed in Profit",
          ar: "أُغلقت الإشارة على ربح",
          fr: "Signal cl\xf4tur\xe9 gagnant",
        },
        "alerts.kind.tp1": {
          en: "Take Profit 1 Hit",
          ar: "تم بلوغ الهدف الأول",
          fr: "Take profit 1 atteint",
        },
        "alerts.detail.confidence": {
          en: "{n}% Confidence",
          ar: "ثقة {n}%",
          fr: "{n}% de confiance",
        },
        "alerts.detail.awaiting": {
          en: "Awaiting confirmation",
          ar: "بانتظار التأكيد",
          fr: "En attente de confirmation",
        },
        "alerts.detail.pips": {
          en: "{pips} Pips",
          ar: "{pips} نقطة",
          fr: "{pips} pips",
        },
        "alerts.detail.tp1": {
          en: "TP1 Reached",
          ar: "تم بلوغ الهدف الأول",
          fr: "TP1 atteint",
        },
        "alerts.ago.now": { en: "just now", ar: "الآن", fr: "\xe0 l’instant" },
        "alerts.ago.min": {
          en: { other: "{count} min ago" },
          ar: {
            one: "قبل دقيقة",
            two: "قبل دقيقتين",
            few: "قبل {count} دقائق",
            many: "قبل {count} دقيقة",
            other: "قبل {count} دقيقة",
          },
          fr: { one: "il y a {count} min", other: "il y a {count} min" },
        },
        "alerts.ago.hours": {
          en: { one: "{count} hour ago", other: "{count} hours ago" },
          ar: {
            one: "قبل ساعة",
            two: "قبل ساعتين",
            few: "قبل {count} ساعات",
            many: "قبل {count} ساعة",
            other: "قبل {count} ساعة",
          },
          fr: { one: "il y a {count} heure", other: "il y a {count} heures" },
        },
        "alerts.ago.yesterday": {
          en: "Yesterday, {time}",
          ar: "أمس، {time}",
          fr: "Hier \xe0 {time}",
        },
        "alerts.ago.day": {
          en: "{day}, {time}",
          ar: "{day}، {time}",
          fr: "{day} \xe0 {time}",
        },
        "alerts.row.direction": { en: "Direction", ar: "الاتجاه", fr: "Sens" },
        "alerts.row.entry": {
          en: "Entry Price",
          ar: "سعر الدخول",
          fr: "Prix d’entr\xe9e",
        },
        "alerts.row.breakeven": {
          en: "Breakeven",
          ar: "نقطة التعادل",
          fr: "Breakeven",
        },
        "alerts.row.stop": {
          en: "Stop Loss",
          ar: "وقف الخسارة",
          fr: "Stop loss",
        },
        "alerts.row.tp1": {
          en: "Take Profit 1",
          ar: "الهدف الأول",
          fr: "Take profit 1",
        },
        "alerts.row.tp2": {
          en: "Take Profit 2",
          ar: "الهدف الثاني",
          fr: "Take profit 2",
        },
        "alerts.row.rr": {
          en: "Risk / Reward",
          ar: "المخاطرة / العائد",
          fr: "Risque / gain",
        },
        "alerts.row.noRisk": {
          en: "No risk",
          ar: "بلا مخاطرة",
          fr: "Sans risque",
        },
        "alerts.row.timeframe": {
          en: "Timeframe",
          ar: "الإطار الزمني",
          fr: "Unit\xe9 de temps",
        },
        "alerts.dir.BUY": { en: "BUY", ar: "شراء", fr: "ACHAT" },
        "alerts.dir.SELL": { en: "SELL", ar: "بيع", fr: "VENTE" },
        "alerts.dir.WATCH": {
          en: "WATCH",
          ar: "مراقبة",
          fr: "\xc0 SURVEILLER",
        },
        "alerts.pair.Euro / U.S. Dollar": {
          en: "Euro / U.S. Dollar",
          ar: "اليورو / الدولار الأمريكي",
          fr: "Euro / dollar am\xe9ricain",
        },
        "alerts.pair.Gold / U.S. Dollar": {
          en: "Gold / U.S. Dollar",
          ar: "الذهب / الدولار الأمريكي",
          fr: "Or / dollar am\xe9ricain",
        },
        "sub.title": { en: "Subscription", ar: "الاشتراك", fr: "Abonnement" },
        "sub.sub": {
          en: "Your current plan and access level.",
          ar: "خطتك الحالية ومستوى وصولك.",
          fr: "Votre formule actuelle et votre niveau d’acc\xe8s.",
        },
        "sub.proPlan": { en: "Pro Plan", ar: "خطة PRO", fr: "Formule PRO" },
        "sub.freePlan": {
          en: "Free Plan",
          ar: "الخطة المجانية",
          fr: "Formule gratuite",
        },
        "sub.proHead": {
          en: "Pro: Full Access",
          ar: "PRO: وصول كامل",
          fr: "PRO\xa0: acc\xe8s complet",
        },
        "sub.freeHead": {
          en: "Free: Limited Access",
          ar: "مجاني: وصول محدود",
          fr: "Gratuit\xa0: acc\xe8s limit\xe9",
        },
        "sub.proText": {
          en: "You have full access to EXUNU's AI market analysis suite.",
          ar: "لديك وصول كامل إلى أدوات EXUNU لتحليل السوق بالذكاء الاصطناعي.",
          fr: "Vous avez un acc\xe8s complet \xe0 la suite d’analyse de march\xe9 par IA d’EXUNU.",
        },
        "sub.freeText": {
          en: "Unlock the full AI analysis suite by completing verification.",
          ar: "افتح أدوات التحليل الكاملة بالذكاء الاصطناعي بإكمال التحقق.",
          fr: "D\xe9bloquez la suite compl\xe8te d’analyse IA en terminant la v\xe9rification.",
        },
        "sub.leftBefore": {
          en: "",
          ar: "المتبقي: ",
          fr: "Temps restant\xa0: ",
        },
        "sub.leftAfter": { en: "", ar: "", fr: "" },
        "sub.expires": {
          en: "Expires {date}",
          ar: "ينتهي في {date}",
          fr: "Expire le {date}",
        },
        "sub.lifetime": {
          en: "Lifetime access. Never expires.",
          ar: "وصول مدى الحياة، لا ينتهي أبدًا.",
          fr: "Acc\xe8s \xe0 vie. N’expire jamais.",
        },
        "sub.renewSoon": {
          en: "Your PRO access will expire soon. Renew to keep access.",
          ar: "سينتهي وصولك إلى PRO قريبًا. جدّد اشتراكك لتحافظ عليه.",
          fr: "Votre acc\xe8s PRO expire bient\xf4t. Renouvelez-le pour le conserver.",
        },
        "sub.feature1": {
          en: "Unlimited AI market analysis",
          ar: "تحليل غير محدود للسوق بالذكاء الاصطناعي",
          fr: "Analyse de march\xe9 IA illimit\xe9e",
        },
        "sub.feature2": {
          en: "Multi-timeframe institutional read",
          ar: "قراءة مؤسسية على عدة أطر زمنية",
          fr: "Lecture institutionnelle sur plusieurs unit\xe9s de temps",
        },
        "sub.feature3": {
          en: "Live trade levels: entry, stop loss, targets",
          ar: "مستويات الصفقة مباشرةً: الدخول، وقف الخسارة، الأهداف",
          fr: "Niveaux de trade en direct\xa0: entr\xe9e, stop loss, objectifs",
        },
        "sub.feature4": {
          en: "Save and revisit your analyses",
          ar: "احفظ تحليلاتك وارجع إليها",
          fr: "Enregistrez vos analyses et revenez-y",
        },
        "sub.feature5": {
          en: "Priority support",
          ar: "دعم ذو أولوية",
          fr: "Assistance prioritaire",
        },
        "sub.renew": { en: "Renew PRO", ar: "جدّد PRO", fr: "Renouveler PRO" },
        "sub.renewAccess": {
          en: "Renew PRO Access",
          ar: "جدّد وصول PRO",
          fr: "Renouveler l’acc\xe8s PRO",
        },
        "sub.unlockAccess": {
          en: "Unlock PRO Access",
          ar: "افتح وصول PRO",
          fr: "D\xe9bloquer l’acc\xe8s PRO",
        },
        "sub.billing": { en: "Billing", ar: "الفوترة", fr: "Facturation" },
        "sub.billingText": {
          en: "Unlock PRO with our partner broker, or pay once by card or crypto for the term you choose. Nothing renews by itself. Manage your access from the {link} page.",
          ar: "افتح PRO عبر الوسيط الشريك، أو ادفع مرة واحدة بالبطاقة أو بالعملات الرقمية للمدة التي تختارها. لا شيء يتجدد تلقائيًا. أدِر وصولك من صفحة {link}.",
          fr: "D\xe9bloquez PRO via notre courtier partenaire, ou payez une seule fois par carte ou en crypto pour la dur\xe9e de votre choix. Rien ne se renouvelle automatiquement. G\xe9rez votre acc\xe8s depuis la page {link}.",
        },
        "sub.cd.days": {
          en: { other: "{count} days" },
          ar: {
            one: "يوم واحد",
            two: "يومان",
            few: "{count} أيام",
            many: "{count} يومًا",
            other: "{count} يوم",
          },
          fr: { one: "{count} jour", other: "{count} jours" },
        },
        "sub.cd.hours": {
          en: { other: "{count} hours" },
          ar: {
            one: "ساعة واحدة",
            two: "ساعتان",
            few: "{count} ساعات",
            many: "{count} ساعة",
            other: "{count} ساعة",
          },
          fr: { one: "{count} heure", other: "{count} heures" },
        },
        "sub.cd.minutes": {
          en: { other: "{count} min" },
          ar: {
            one: "دقيقة واحدة",
            two: "دقيقتان",
            few: "{count} دقائق",
            many: "{count} دقيقة",
            other: "{count} دقيقة",
          },
          fr: { one: "{count} min", other: "{count} min" },
        },
        "sub.cd.and": { en: "{a} {b}", ar: "{a} و{b}", fr: "{a} et {b}" },
        "sub.cd.lifetime": { en: "Lifetime", ar: "مدى الحياة", fr: "\xc0 vie" },
        "sub.cd.locked": { en: "Locked", ar: "مقفل", fr: "Verrouill\xe9" },
        "status.label": {
          en: "Access Status",
          ar: "حالة الوصول",
          fr: "Statut de l’acc\xe8s",
        },
        "status.approved": { en: "Approved", ar: "مقبول", fr: "Approuv\xe9" },
        "status.approvedText": {
          en: "You have access to all AI analysis features.",
          ar: "لديك وصول إلى كل ميزات التحليل بالذكاء الاصطناعي.",
          fr: "Vous avez acc\xe8s \xe0 toutes les fonctionnalit\xe9s d’analyse IA.",
        },
        "status.pending": {
          en: "Pending Review",
          ar: "قيد المراجعة",
          fr: "En cours d’examen",
        },
        "status.pendingText": {
          en: "Your submission is being verified. This usually takes up to 24 hours.",
          ar: "نتحقق من طلبك الآن، وعادةً ما يستغرق ذلك حتى 24 ساعة.",
          fr: "Votre demande est en cours de v\xe9rification. Cela prend g\xe9n\xe9ralement jusqu’\xe0 24 heures.",
        },
        "status.rejected": { en: "Rejected", ar: "مرفوض", fr: "Refus\xe9" },
        "status.rejectedText": {
          en: "Your submission was not approved. Please review and try again.",
          ar: "لم تتم الموافقة على طلبك. راجعه وحاول مرة أخرى.",
          fr: "Votre demande n’a pas \xe9t\xe9 approuv\xe9e. V\xe9rifiez-la et r\xe9essayez.",
        },
        "status.locked": { en: "Locked", ar: "مقفل", fr: "Verrouill\xe9" },
        "status.lockedText": {
          en: "Complete the unlock steps to activate AI analysis.",
          ar: "أكمل خطوات فتح الوصول لتفعيل التحليل بالذكاء الاصطناعي.",
          fr: "Suivez les \xe9tapes de d\xe9blocage pour activer l’analyse IA.",
        },
        "promo.active": {
          en: "AI Access Active",
          ar: "وصول الذكاء الاصطناعي مفعّل",
          fr: "Acc\xe8s IA actif",
        },
        "promo.activeText": {
          en: "You have full access to all AI analysis features.",
          ar: "لديك وصول كامل إلى كل ميزات التحليل بالذكاء الاصطناعي.",
          fr: "Vous avez un acc\xe8s complet \xe0 toutes les fonctionnalit\xe9s d’analyse IA.",
        },
        "promo.unlock": {
          en: "Unlock AI Access",
          ar: "افتح وصول الذكاء الاصطناعي",
          fr: "D\xe9bloquer l’acc\xe8s IA",
        },
        "promo.unlockText": {
          en: "Join our partner broker using our affiliate link, verify your ID and get access to AI-powered trading analysis.",
          ar: "انضم إلى الوسيط الشريك عبر رابط الإحالة الخاص بنا، وأكّد معرّفك، واحصل على تحليل التداول المدعوم بالذكاء الاصطناعي.",
          fr: "Rejoignez notre courtier partenaire via notre lien d’affiliation, confirmez votre identifiant et acc\xe9dez \xe0 l’analyse de trading par IA.",
        },
        "promo.join": { en: "Join Now", ar: "انضم الآن", fr: "Rejoindre" },
        "promo.steps": {
          en: "Start the unlock steps",
          ar: "ابدأ خطوات فتح الوصول",
          fr: "Commencer le d\xe9blocage",
        },
        "welcome.back": {
          en: "Welcome back,",
          ar: "أهلًا بعودتك،",
          fr: "Bon retour,",
        },
        "welcome.userId": {
          en: "User ID:",
          ar: "معرّف المستخدم:",
          fr: "ID utilisateur\xa0:",
        },
        "welcome.copyId": {
          en: "Copy user ID",
          ar: "نسخ معرّف المستخدم",
          fr: "Copier l’ID utilisateur",
        },
        "verifyLink.verified": {
          en: "Your email is verified. Everything is unlocked.",
          ar: "تم تأكيد بريدك الإلكتروني. كل شيء متاح الآن.",
          fr: "Votre e-mail est v\xe9rifi\xe9. Tout est d\xe9bloqu\xe9.",
        },
        "verifyLink.expired": {
          en: "That verification link has expired. Send a new one from the banner.",
          ar: "انتهت صلاحية رابط التأكيد هذا. أرسل رابطًا جديدًا من الشريط في الأعلى.",
          fr: "Ce lien de v\xe9rification a expir\xe9. Demandez-en un nouveau depuis la banni\xe8re.",
        },
        "verifyLink.invalid": {
          en: "That verification link is no longer valid. Send a new one from the banner.",
          ar: "رابط التأكيد هذا لم يعد صالحًا. أرسل رابطًا جديدًا من الشريط في الأعلى.",
          fr: "Ce lien de v\xe9rification n’est plus valide. Demandez-en un nouveau depuis la banni\xe8re.",
        },
        "ann.title": { en: "Announcements", ar: "الإعلانات", fr: "Annonces" },
        "ann.empty": {
          en: "No announcements right now.",
          ar: "لا إعلانات في الوقت الحالي.",
          fr: "Aucune annonce pour le moment.",
        },
        "ann.dismiss": { en: "Dismiss", ar: "إغلاق", fr: "Fermer" },
        "ann.copy": { en: "Copy", ar: "نسخ", fr: "Copier" },
        "ann.copied": { en: "Copied", ar: "تم النسخ", fr: "Copi\xe9" },
        "ann.skip": { en: "Skip for now", ar: "تخطَّ الآن", fr: "Plus tard" },
        "offer.sheet.badge": {
          en: "One-time special offer",
          ar: "عرض خاص لمرة واحدة",
          fr: "Offre sp\xe9ciale unique",
        },
        "offer.sheet.title": {
          en: "*Get PRO for {price}* instead of {oldPrice}",
          ar: "*احصل على PRO بـ\xa0{price}* بدلًا من\xa0{oldPrice}",
          fr: "*PRO \xe0 {price}* au lieu de {oldPrice}",
        },
        "offer.sheet.titleOnly": {
          en: "*Get PRO for {price}* for your first month",
          ar: "*احصل على PRO بـ\xa0{price}* لأول شهر",
          fr: "*PRO \xe0 {price}* pour votre premier mois",
        },
        "offer.sheet.body": {
          en: "Subscribe before {date} and pay *only {price} for your first month*. You'll only see this once.",
          ar: "اشترك قبل {date} وادفع *{price} فقط لأول شهر*. لن ترى هذا العرض إلا مرة واحدة.",
          fr: "Abonnez-vous avant le {date} et ne payez *que {price} pour votre premier mois*. Vous ne verrez cette offre qu’une seule fois.",
        },
        "offer.sheet.bodyOpen": {
          en: "Pay *only {price} for your first month* of PRO. You'll only see this once.",
          ar: "ادفع *{price} فقط لأول شهر* في PRO. لن ترى هذا العرض إلا مرة واحدة.",
          fr: "Ne payez *que {price} pour votre premier mois* de PRO. Vous ne verrez cette offre qu’une seule fois.",
        },
        "offer.sheet.cta": {
          en: "Get the offer",
          ar: "احصل على العرض",
          fr: "Profiter de l’offre",
        },
        "offer.sheet.note": {
          en: "One payment \xb7 No auto-renewal \xb7 The offer price is for your first month only.",
          ar: "دفعة واحدة \xb7 بلا تجديد تلقائي \xb7 سعر العرض لأول شهر فقط.",
          fr: "Paiement unique \xb7 Sans reconduction \xb7 Le prix de l’offre ne vaut que pour le premier mois.",
        },
        "ann.content": {
          en: "announcement-content",
          ar: "محتوى الإعلان",
          fr: "Contenu de l’annonce",
        },
        "ann.type.info": { en: "Info", ar: "معلومة", fr: "Info" },
        "ann.type.promotion": { en: "Promotion", ar: "عرض", fr: "Promotion" },
        "ann.type.feature": {
          en: "Feature",
          ar: "ميزة جديدة",
          fr: "Nouveaut\xe9",
        },
        "ann.type.maintenance": {
          en: "Maintenance",
          ar: "صيانة",
          fr: "Maintenance",
        },
        "ann.type.warning": { en: "Warning", ar: "تنبيه", fr: "Attention" },
        "ann.type.affiliate": {
          en: "Affiliate",
          ar: "برنامج الإحالة",
          fr: "Affiliation",
        },
        "ann.type.custom": { en: "Notice", ar: "إشعار", fr: "Avis" },
        "ann.unit.d": { en: "d", ar: "ي", fr: "j" },
        "ann.unit.h": { en: "h", ar: "س", fr: "h" },
        "ann.unit.m": { en: "m", ar: "د", fr: "m" },
        "ann.unit.s": { en: "s", ar: "ث", fr: "s" },
        "gate.title": {
          en: "This needs PRO access",
          ar: "هذه الميزة تتطلب وصول PRO",
          fr: "Cette fonction n\xe9cessite l’acc\xe8s PRO",
        },
        "gate.text": {
          en: "Please upgrade to unlock it. The full engine, every pair, every session.",
          ar: "قم بالترقية لفتحها: المحرك الكامل، كل الأزواج، كل الجلسات.",
          fr: "Passez \xe0 PRO pour la d\xe9bloquer\xa0: le moteur complet, toutes les paires, toutes les sessions.",
        },
        "gate.only": { en: "PRO only", ar: "PRO فقط", fr: "PRO uniquement" },
        "gate.upgrade": {
          en: "Upgrade to PRO",
          ar: "الترقية إلى PRO",
          fr: "Passer \xe0 PRO",
        },
        "gate.notNow": { en: "Not now", ar: "ليس الآن", fr: "Pas maintenant" },
        "accessGate.pending": {
          en: "Your access is pending review",
          ar: "وصولك قيد المراجعة",
          fr: "Votre acc\xe8s est en cours d’examen",
        },
        "accessGate.rejected": {
          en: "Your submission was rejected",
          ar: "تم رفض طلبك",
          fr: "Votre demande a \xe9t\xe9 refus\xe9e",
        },
        "accessGate.locked": {
          en: "AI Analysis is locked",
          ar: "التحليل بالذكاء الاصطناعي مقفل",
          fr: "L’analyse IA est verrouill\xe9e",
        },
        "accessGate.pendingText": {
          en: "We're verifying your submission. This usually takes up to 24 hours, we'll notify you once approved.",
          ar: "نتحقق من طلبك الآن. يستغرق ذلك عادةً حتى 24 ساعة، وسنخبرك فور الموافقة.",
          fr: "Nous v\xe9rifions votre demande. Cela prend g\xe9n\xe9ralement jusqu’\xe0 24 heures ; nous vous pr\xe9viendrons d\xe8s qu’elle sera approuv\xe9e.",
        },
        "accessGate.rejectedText": {
          en: "Your submission wasn't approved. Please re-check your account ID and deposit proof, then submit again.",
          ar: "لم تتم الموافقة على طلبك. راجع معرّف حسابك وإثبات الإيداع، ثم أرسل الطلب من جديد.",
          fr: "Votre demande n’a pas \xe9t\xe9 approuv\xe9e. V\xe9rifiez l’identifiant de votre compte et votre preuve de d\xe9p\xf4t, puis renvoyez-la.",
        },
        "accessGate.lockedText": {
          en: "Complete the unlock steps (join our partner broker via our link, verify your ID and deposit, or pay with crypto) to activate AI-powered analysis.",
          ar: "أكمل خطوات فتح الوصول (انضم إلى الوسيط الشريك عبر رابطنا، وأكّد معرّفك وإيداعك، أو ادفع بالعملات الرقمية) لتفعيل التحليل المدعوم بالذكاء الاصطناعي.",
          fr: "Suivez les \xe9tapes de d\xe9blocage (rejoignez notre courtier partenaire via notre lien, confirmez votre identifiant et votre d\xe9p\xf4t, ou payez en crypto) pour activer l’analyse par IA.",
        },
        "accessGate.status": {
          en: "View status",
          ar: "عرض الحالة",
          fr: "Voir le statut",
        },
        "accessGate.unlock": {
          en: "Unlock AI Access",
          ar: "افتح وصول الذكاء الاصطناعي",
          fr: "D\xe9bloquer l’acc\xe8s IA",
        },
        "lock.feature": {
          en: "This feature",
          ar: "هذه الميزة",
          fr: "Cette fonction",
        },
        "lock.expired": {
          en: "Your PRO access has expired",
          ar: "انتهى وصولك إلى PRO",
          fr: "Votre acc\xe8s PRO a expir\xe9",
        },
        "lock.expiredText": {
          en: "{feature} is part of PRO. Renew to continue using EXUNU.",
          ar: "{feature} جزء من PRO. جدّد اشتراكك لتواصل استخدام EXUNU.",
          fr: "{feature} fait partie de PRO. Renouvelez pour continuer \xe0 utiliser EXUNU.",
        },
        "lock.renew": { en: "Renew PRO", ar: "جدّد PRO", fr: "Renouveler PRO" },
        "lock.locked": {
          en: "PRO access required",
          ar: "يتطلب وصول PRO",
          fr: "Acc\xe8s PRO requis",
        },
        "lock.lockedText": {
          en: "{feature} is part of PRO. Unlock full access to continue.",
          ar: "{feature} جزء من PRO. افتح الوصول الكامل للمتابعة.",
          fr: "{feature} fait partie de PRO. D\xe9bloquez l’acc\xe8s complet pour continuer.",
        },
        "lock.unlock": {
          en: "Unlock PRO",
          ar: "افتح PRO",
          fr: "D\xe9bloquer PRO",
        },
        "lock.pending": {
          en: "Your request is under review",
          ar: "طلبك قيد المراجعة",
          fr: "Votre demande est en cours d’examen",
        },
        "lock.pendingText": {
          en: "We are verifying your details. PRO unlocks automatically once approved.",
          ar: "نتحقق من بياناتك الآن، وسيُفتح PRO تلقائيًا فور الموافقة.",
          fr: "Nous v\xe9rifions vos informations. PRO se d\xe9bloque automatiquement d\xe8s l’approbation.",
        },
        "lock.status": {
          en: "View status",
          ar: "عرض الحالة",
          fr: "Voir le statut",
        },
        "lock.rejected": {
          en: "Your request was rejected",
          ar: "تم رفض طلبك",
          fr: "Votre demande a \xe9t\xe9 refus\xe9e",
        },
        "lock.rejectedText": {
          en: "Please review your details and submit again to unlock PRO.",
          ar: "راجع بياناتك وأرسلها من جديد لفتح PRO.",
          fr: "V\xe9rifiez vos informations et renvoyez votre demande pour d\xe9bloquer PRO.",
        },
        "lock.retry": {
          en: "Try again",
          ar: "حاول مرة أخرى",
          fr: "R\xe9essayer",
        },
        loading: { en: "Loading", ar: "جارٍ التحميل…", fr: "Chargement" },
        "ring.confidence": { en: "Confidence", ar: "الثقة", fr: "Confiance" },
        "supportFaq.approval.q": {
          en: "How long does approval take?",
          ar: "كم تستغرق الموافقة؟",
          fr: "Combien de temps prend la validation ?",
        },
        "supportFaq.approval.a": {
          en: "Most submissions are reviewed within 24 hours. You'll see your status update on the Unlock Access page and your dashboard.",
          ar: "تُراجَع معظم الطلبات خلال 24 ساعة، وسترى تحديث حالتك في صفحة فتح الوصول وفي لوحتك.",
          fr: "La plupart des demandes sont examin\xe9es sous 24 heures. Votre statut se met \xe0 jour sur la page D\xe9bloquer l’acc\xe8s et sur votre tableau de bord.",
        },
        "supportFaq.rejected.q": {
          en: "My submission was rejected, what now?",
          ar: "تم رفض طلبي، فماذا أفعل الآن؟",
          fr: "Ma demande a \xe9t\xe9 refus\xe9e, que faire ?",
        },
        "supportFaq.rejected.a": {
          en: "Open Unlock Access to see the reason, fix the issue (for example a clearer screenshot or correct affiliate account), and re-submit.",
          ar: "افتح صفحة فتح الوصول لمعرفة السبب، وعالج المشكلة (مثل لقطة شاشة أوضح أو حساب إحالة صحيح)، ثم أعد إرسال الطلب.",
          fr: "Ouvrez D\xe9bloquer l’acc\xe8s pour conna\xeetre le motif, corrigez le probl\xe8me (par exemple une capture d’\xe9cran plus nette ou le bon compte affili\xe9), puis renvoyez votre demande.",
        },
        "supportFaq.password.q": {
          en: "Do you store my broker password?",
          ar: "هل تحتفظون بكلمة مرور حسابي لدى الوسيط؟",
          fr: "Conservez-vous mon mot de passe chez le courtier ?",
        },
        "supportFaq.password.a": {
          en: "Never. We only store the screenshots you upload for verification. We never ask for your broker password or trading credentials.",
          ar: "أبدًا. نحتفظ فقط بلقطات الشاشة التي ترفعها للتحقق، ولا نطلب أبدًا كلمة مرور حسابك لدى الوسيط أو بيانات دخولك للتداول.",
          fr: "Jamais. Nous ne conservons que les captures d’\xe9cran que vous envoyez pour la v\xe9rification. Nous ne demandons jamais votre mot de passe chez le courtier ni vos identifiants de trading.",
        },
        "supportFaq.market.q": {
          en: "What does the market status on the chart mean?",
          ar: "ماذا تعني حالة السوق على الرسم البياني؟",
          fr: "Que signifie le statut du march\xe9 sur le graphique ?",
        },
        "supportFaq.market.a": {
          en: "We only ever show real market data. When the market is closed (e.g. weekends) the chart freezes on the last real candle and displays a countdown to the next open; if a live feed is briefly delayed, you'll see a 'Delayed' tag until it refreshes.",
          ar: "لا نعرض إلا بيانات سوق حقيقية. عندما يكون السوق مغلقًا (في عطلة نهاية الأسبوع مثلًا) يتوقف الرسم البياني عند آخر شمعة حقيقية ويعرض عدًّا تنازليًا حتى الافتتاح التالي، وإذا تأخر البث المباشر قليلًا سترى وسم \xabمتأخر\xbb حتى يتحدّث.",
          fr: "Nous n’affichons que des donn\xe9es de march\xe9 r\xe9elles. Quand le march\xe9 est ferm\xe9 (le week-end par exemple), le graphique se fige sur la derni\xe8re bougie r\xe9elle et affiche un compte \xe0 rebours jusqu’\xe0 la prochaine ouverture ; si le flux en direct est momentan\xe9ment ralenti, une \xe9tiquette \xab\xa0Retard\xa0\xbb s’affiche jusqu’\xe0 son actualisation.",
        },
      };
    },
    57993: (e, t, r) => {
      "use strict";
      r.d(t, { XW: () => l, z9: () => a });
      let n = [15, 60, 240, 1440];
      function a(e) {
        return e >= 1440 ? 9e5 : e >= 240 ? 3e5 : e >= 60 ? 12e4 : 1e4;
      }
      function l(e, t) {
        let r = Math.max(1, Math.floor(t)),
          l =
            (6 *
              (function (e) {
                let t =
                  arguments.length > 1 && void 0 !== arguments[1]
                    ? arguments[1]
                    : 10;
                return Math.max(1, Math.floor((e * t) / 60));
              })(
                (function (e) {
                  let t = Math.max(1, Math.floor(e)),
                    r = Math.min(12, Math.floor(0.4 * t));
                  return Math.max(1, t - r);
                })(e),
              ) -
              r * (n.reduce((e, t) => e + 6e4 / a(t), 0) + 0.1 * n.length)) /
            2 /
            r;
        if (!(l > 0)) return null;
        let i = Math.max(2e3, 500 * Math.ceil(6e4 / l / 500));
        return i > 1e4 ? null : i;
      }
    },
    68497: (e, t, r) => {
      "use strict";
      r.d(t, { JM: () => a, j_: () => i });
      var n = r(25959);
      let a = "exunu:selected-pair";
      function l(e) {
        try {
          window.localStorage.setItem("exunu:sidebar-collapsed", e ? "1" : "0");
        } catch (e) {}
      }
      let i = (0, n.v)((e) => ({
        sidebarOpen: !1,
        openSidebar: () => e({ sidebarOpen: !0 }),
        closeSidebar: () => e({ sidebarOpen: !1 }),
        toggleSidebar: () => e((e) => ({ sidebarOpen: !e.sidebarOpen })),
        sidebarCollapsed: !1,
        setSidebarCollapsed: (t) => {
          (l(t), e({ sidebarCollapsed: t }));
        },
        toggleSidebarCollapsed: () =>
          e((e) => {
            let t = !e.sidebarCollapsed;
            return (l(t), { sidebarCollapsed: t });
          }),
        selectedPair: "EUR/USD",
        selectedTimeframe: "15m",
        selectedMode: "intraday",
        setPair: (t) => {
          try {
            window.localStorage.setItem(a, t);
          } catch (e) {}
          e({ selectedPair: t });
        },
        setTimeframe: (t) => e({ selectedTimeframe: t, selectedMode: null }),
        setMode: (t) => e({ selectedMode: t }),
        analysis: {
          active: !1,
          agentIdx: 0,
          progress: 0,
          agentProgress: 0,
          detail: "",
          scanning: !1,
        },
        setAnalysis: (t) => e((e) => ({ analysis: { ...e.analysis, ...t } })),
        selectedUiMode: null,
        setUiMode: (t) => {
          e({ selectedUiMode: t });
          try {
            window.localStorage.setItem("exunu:ui-mode", t);
          } catch (e) {}
        },
      }));
    },
    69169: (e, t, r) => {
      "use strict";
      r.d(t, { Y: () => i, t: () => l });
      var n = r(95155),
        a = r(12115);
      function l(e) {
        let { s: t } = e,
          r = a.useId().replace(/[^a-zA-Z0-9_-]/g, "");
        return (0, n.jsxs)("svg", {
          className: t.art,
          viewBox: "0 0 300 300",
          preserveAspectRatio: "xMaxYMin meet",
          "aria-hidden": !0,
          focusable: "false",
          children: [
            (0, n.jsxs)("defs", {
              children: [
                (0, n.jsxs)("linearGradient", {
                  id: "pm".concat(r),
                  x1: "300",
                  y1: "0",
                  x2: "90",
                  y2: "210",
                  gradientUnits: "userSpaceOnUse",
                  children: [
                    (0, n.jsx)("stop", { offset: "0", className: t.sFar }),
                    (0, n.jsx)("stop", { offset: "1", className: t.sNear }),
                  ],
                }),
                (0, n.jsxs)("radialGradient", {
                  id: "pf".concat(r),
                  cx: "300",
                  cy: "0",
                  r: "300",
                  gradientUnits: "userSpaceOnUse",
                  children: [
                    (0, n.jsx)("stop", { offset: "0.35", stopColor: "#fff" }),
                    (0, n.jsx)("stop", { offset: "1", stopColor: "#000" }),
                  ],
                }),
                (0, n.jsx)("mask", {
                  id: "pk".concat(r),
                  maskUnits: "userSpaceOnUse",
                  x: "0",
                  y: "0",
                  width: "300",
                  height: "300",
                  children: (0, n.jsx)("rect", {
                    width: "300",
                    height: "300",
                    fill: "url(#pf".concat(r, ")"),
                  }),
                }),
                (0, n.jsxs)("linearGradient", {
                  id: "pw".concat(r),
                  x1: "0",
                  y1: "0",
                  x2: "0",
                  y2: "200",
                  gradientUnits: "userSpaceOnUse",
                  children: [
                    (0, n.jsx)("stop", {
                      offset: "0",
                      stopColor: "#fff",
                      stopOpacity: "0.55",
                    }),
                    (0, n.jsx)("stop", {
                      offset: "0.55",
                      stopColor: "#fff",
                      stopOpacity: "0.35",
                    }),
                    (0, n.jsx)("stop", {
                      offset: "1",
                      stopColor: "#fff",
                      stopOpacity: "0",
                    }),
                  ],
                }),
              ],
            }),
            (0, n.jsxs)("g", {
              mask: "url(#pk".concat(r, ")"),
              children: [
                (0, n.jsx)("polygon", {
                  points: "150,0 300,0 300,300 -150,300",
                  fill: "url(#pm".concat(r, ")"),
                }),
                (0, n.jsx)("path", {
                  className: t.pipe,
                  d: "M340 60 L246 154 A26 26 0 0 0 246 190 L340 284",
                }),
              ],
            }),
            (0, n.jsx)("path", {
              d: "M232 -20 L160 52 A22 22 0 0 0 160 84 L230 154",
              fill: "none",
              stroke: "url(#pw".concat(r, ")"),
              strokeWidth: "1.3",
              strokeLinecap: "round",
            }),
          ],
        });
      }
      function i(e) {
        let { s: t } = e,
          r = a.useId().replace(/[^a-zA-Z0-9_-]/g, "");
        return (0, n.jsx)("span", {
          className: t.check,
          "aria-hidden": !0,
          children: (0, n.jsxs)("svg", {
            viewBox: "0 0 24 24",
            children: [
              (0, n.jsxs)("defs", {
                children: [
                  (0, n.jsxs)("linearGradient", {
                    id: "pt".concat(r),
                    x1: "0",
                    y1: "1.5",
                    x2: "0",
                    y2: "22.5",
                    gradientUnits: "userSpaceOnUse",
                    children: [
                      (0, n.jsx)("stop", { offset: "0", className: t.tile1 }),
                      (0, n.jsx)("stop", { offset: "1", className: t.tile2 }),
                    ],
                  }),
                  (0, n.jsxs)("radialGradient", {
                    id: "ph".concat(r),
                    cx: "17.25",
                    cy: "5.7",
                    r: "11",
                    gradientUnits: "userSpaceOnUse",
                    children: [
                      (0, n.jsx)("stop", {
                        offset: "0",
                        stopColor: "#fff",
                        stopOpacity: "0.55",
                      }),
                      (0, n.jsx)("stop", {
                        offset: "0.6",
                        stopColor: "#fff",
                        stopOpacity: "0",
                      }),
                    ],
                  }),
                ],
              }),
              (0, n.jsxs)("g", {
                transform: "rotate(-8 12 12)",
                children: [
                  (0, n.jsx)("rect", {
                    x: "1.5",
                    y: "1.5",
                    width: "21",
                    height: "21",
                    rx: "5.75",
                    fill: "url(#pt".concat(r, ")"),
                  }),
                  (0, n.jsx)("rect", {
                    x: "1.5",
                    y: "1.5",
                    width: "21",
                    height: "21",
                    rx: "5.75",
                    fill: "url(#ph".concat(r, ")"),
                  }),
                  (0, n.jsx)("path", {
                    className: t.tick,
                    d: "M6.4 12.4l3.6 3.6 7.6-7.8",
                    transform: "translate(12 12) scale(0.7) translate(-12 -12)",
                    fill: "none",
                    strokeWidth: "3.1",
                    strokeLinecap: "round",
                    strokeLinejoin: "round",
                  }),
                ],
              }),
            ],
          }),
        });
      }
    },
    72351: (e) => {
      e.exports = {
        overlay: "new-analysis-popup_overlay__POCo0",
        card: "new-analysis-popup_card__fwM54",
        close: "new-analysis-popup_close__yxk_r",
        hero: "new-analysis-popup_hero__rhkAp",
        statusRing: "new-analysis-popup_statusRing__1Xht9",
        title: "new-analysis-popup_title__waC31",
        subtitle: "new-analysis-popup_subtitle__pB1hM",
        desc: "new-analysis-popup_desc__qRmg_",
        actions: "new-analysis-popup_actions__ELvLv",
        button: "new-analysis-popup_button__CwP80",
        secondary: "new-analysis-popup_secondary__h24mx",
      };
    },
    77076: (e, t, r) => {
      "use strict";
      r.d(t, {
        VO: () => m,
        Zn: () => g,
        jd: () => p,
        mQ: () => u,
        oG: () => l,
        rC: () => f,
        tG: () => h,
        ui: () => d,
      });
      var n = r(98734),
        a = r(26549);
      let l = ["TP1_HIT", "TP2_HIT", "SL_HIT", "EXPIRED", "CANCELLED"],
        i = n.ai().finite().positive(),
        s = n.Ik({
          direction: n.k5(["BUY", "SELL"]),
          entry: i,
          stopLoss: i,
          takeProfit1: i,
          takeProfit2: i.optional(),
          riskReward: n.ai().finite().min(0).max(99),
          confidence: n.ai().int().min(0).max(100),
        }),
        o = {
          amplitude: 0.16,
          bound: 0.32,
          stepMs: 1200,
          snapToEntry: !0,
          outcome: "none",
          outcomeAfterSec: 8,
          outcomeGlideSec: 7,
          liveCandles: !0,
        },
        c = n.Ik({
          amplitude: n.ai().finite().min(0.005).max(1),
          bound: n.ai().finite().min(0.02).max(5),
          stepMs: n.ai().int().min(120).max(1e4),
          snapToEntry: n.zM(),
          outcome: n.k5(["none", "tp1", "tp2", "sl"]),
          outcomeAfterSec: n.ai().finite().min(0).max(600),
          outcomeGlideSec: n.ai().finite().min(0.5).max(600),
          liveCandles: n.zM().optional(),
        });
      function u(e) {
        var t;
        return { ...o, ...(null != (t = e.fakeWalk) ? t : {}) };
      }
      function d(e, t) {
        var r;
        return e && "none" !== t
          ? "tp1" === t
            ? e.takeProfit1
            : "tp2" === t
              ? null != (r = e.takeProfit2)
                ? r
                : null
              : e.stopLoss
          : null;
      }
      function p(e) {
        return "none" === e ? null : "sl" === e ? "sl" : "tp";
      }
      (n.Ik({
        enabled: n.zM().optional(),
        pair: n
          .Yj()
          .refine((e) => !!a.eS[e], "Unknown pair")
          .optional(),
        timeframe: n
          .Yj()
          .refine(a.bk, "Timeframe not offered (15m, 1H, 4H, 1D)")
          .optional(),
        signal: s.nullable().optional(),
        hideLastCandles: n.ai().int().min(0).max(5e3).optional(),
        hideAfterTime: n
          .ai()
          .int()
          .min(0x386d4380)
          .max(0xf4865700)
          .nullable()
          .optional(),
        signalAtTime: n
          .ai()
          .int()
          .min(0x386d4380)
          .max(0xf4865700)
          .nullable()
          .optional(),
        fakeLive: n.zM().optional(),
        fakeWalk: c.optional(),
      }),
        n
          .Ik({
            pair: n.Yj().refine((e) => !!a.eS[e], "Unknown pair"),
            timeframe: n
              .Yj()
              .refine(a.bk, "Timeframe not offered (15m, 1H, 4H, 1D)")
              .default("15m"),
            direction: n.k5(["BUY", "SELL"]),
            entry: i,
            stopLoss: i,
            takeProfit1: i,
            takeProfit2: i.optional(),
            riskReward: n.ai().finite().min(0).max(99).default(2),
            confidence: n.ai().int().min(0).max(100).default(85),
            status: n.k5(l),
            analysisTime: n
              .Yj()
              .refine((e) => Number.isFinite(Date.parse(e)), "Invalid date"),
            drawLabel: n.Yj().max(80).default(""),
            cancellationReason: n.Yj().max(120).optional(),
            cancellationPrice: i.optional(),
          })
          .refine(
            (e) => "CANCELLED" !== e.status || null != e.cancellationPrice,
            {
              message: "A cancelled trade needs the price it was cancelled at",
              path: ["cancellationPrice"],
            },
          )
          .refine(
            (e) =>
              "BUY" === e.direction
                ? e.stopLoss < e.entry
                : e.stopLoss > e.entry,
            {
              message: "A BUY stops below its entry and a SELL stops above it",
              path: ["stopLoss"],
            },
          )
          .refine(
            (e) =>
              "BUY" === e.direction
                ? e.takeProfit1 > e.entry
                : e.takeProfit1 < e.entry,
            {
              message:
                "A BUY targets above its entry and a SELL targets below it",
              path: ["takeProfit1"],
            },
          )
          .refine(
            (e) =>
              null == e.takeProfit2 ||
              ("BUY" === e.direction
                ? e.takeProfit2 >= e.takeProfit1
                : e.takeProfit2 <= e.takeProfit1),
            {
              message: "Take profit 2 must be beyond take profit 1",
              path: ["takeProfit2"],
            },
          )
          .refine(
            (e) => {
              var t;
              let r = null == (t = a.eS[e.pair]) ? void 0 : t.pip;
              return (
                !(r && Number.isFinite(r)) ||
                (Math.abs(e.takeProfit1 - e.entry) >= r &&
                  Math.abs(e.entry - e.stopLoss) >= r)
              );
            },
            {
              message:
                "Entry, stop and target are less than one pip apart for this pair",
              path: ["takeProfit1"],
            },
          ));
      let f = "exunu:demo-popup-seen";
      function m(e, t) {
        return (
          !!Number.isFinite(e) &&
          (null == t.baseline || t.baseline !== e) &&
          (null == t.stored || !(t.stored >= e))
        );
      }
      function h(e) {
        var t;
        let r = e.signal;
        if (!r) return null;
        let n = (0, a.xf)(e.pair),
          l = "BUY" === r.direction,
          i = l ? "bullish" : "bearish";
        return {
          id: "demo-".concat(e.updatedAt),
          symbol: e.pair,
          timeframe: e.timeframe,
          direction: r.direction,
          confidence: r.confidence,
          entry: r.entry,
          takeProfit1: r.takeProfit1,
          takeProfit2: null != (t = r.takeProfit2) ? t : r.takeProfit1,
          stopLoss: r.stopLoss,
          riskReward: r.riskReward,
          htfBias: i,
          trend: i,
          setupName: l ? "Bullish Reversal Setup" : "Bearish Reversal Setup",
          headline: l
            ? "Liquidity swept below equilibrium. Displacement confirms buyers in control."
            : "Liquidity swept above equilibrium. Displacement confirms sellers in control.",
          decimals: n.decimals,
          insights: [
            l
              ? "Price swept sell-side liquidity and reclaimed the range."
              : "Price swept buy-side liquidity and rejected the range high.",
            "A clean displacement leg left an unmitigated imbalance at entry.",
            "Targets sit at the next untapped liquidity pools.",
          ],
          confluences: [],
          zones: [],
          entryZone: null,
          levels: [
            { kind: "entry", price: r.entry, label: "ENTRY" },
            { kind: "sl", price: r.stopLoss, label: "SL" },
            { kind: "tp1", price: r.takeProfit1, label: "TP1" },
            ...(null != r.takeProfit2 && r.takeProfit2 !== r.takeProfit1
              ? [{ kind: "tp2", price: r.takeProfit2, label: "TP2" }]
              : []),
          ],
          markers: [],
          ote: null,
          createdAt: e.updatedAt,
        };
      }
      function g(e, t) {
        var r;
        let n = e.signal;
        if (!n) return null;
        let l = (0, a.xf)(e.pair);
        return {
          pair: e.pair,
          timeframe: e.timeframe,
          direction: n.direction,
          entry: n.entry,
          stopLoss: n.stopLoss,
          takeProfit1: n.takeProfit1,
          takeProfit2: null != (r = n.takeProfit2) ? r : n.takeProfit1,
          decimals: l.decimals,
          cancelledAt: t,
          cancellationPrice: n.entry,
          cancellationPips: 0,
          cancellationReason: "Market conditions changed",
        };
      }
    },
    80629: (e, t, r) => {
      "use strict";
      r.d(t, {
        ChartCardSkeleton: () => d,
        ControlBarSkeleton: () => u,
        LockedRailSkeleton: () => x,
        RailCardSkeleton: () => g,
      });
      var n = r(95155);
      r(12115);
      var a = r(20243),
        l = r(64269),
        i = r(87965),
        s = r(90062),
        o = r(44941),
        c = r(14490);
      function u() {
        return (0, n.jsxs)("div", {
          className: "flex items-stretch gap-2",
          children: [
            (0, n.jsxs)("div", {
              className:
                "flex h-[46px] min-w-0 grow-[376] basis-0 items-center gap-2.5 rounded-[12px] border border-white/[0.09] bg-[#0c0c0d] ps-[6px] pe-[14px]",
              children: [
                (0, n.jsx)("span", {
                  className: "grid h-8 w-8 shrink-0 place-items-center",
                  children: (0, n.jsx)(a.E, {
                    className: "h-[26px] w-[26px] rounded-[6px]",
                  }),
                }),
                (0, n.jsxs)("div", {
                  className: "flex min-w-0 flex-1 flex-col gap-1.5",
                  children: [
                    (0, n.jsx)(a.E, { className: "h-[11px] w-16" }),
                    (0, n.jsx)(a.E, { className: "h-[9px] w-9" }),
                  ],
                }),
                (0, n.jsx)(a.E, { className: "h-[7px] w-[11px] shrink-0" }),
              ],
            }),
            (0, n.jsx)("div", {
              className:
                "flex h-[46px] min-w-0 grow-[450] basis-0 items-stretch gap-1 rounded-[12px] border border-white/[0.09] bg-[#0c0c0d] p-1",
              children: [0, 1, 2, 3].map((e) =>
                (0, n.jsx)(
                  "div",
                  {
                    className:
                      "flex min-w-0 flex-1 items-center justify-center",
                    children:
                      0 === e
                        ? (0, n.jsx)(a.E, {
                            className: "h-full w-full rounded-[9px]",
                          })
                        : (0, n.jsx)(a.E, { className: "h-[11px] w-5" }),
                  },
                  e,
                ),
              ),
            }),
          ],
        });
      }
      function d(e) {
        let { height: t = null, xlTall: r = !1 } = e,
          l = t && t > 0 ? Math.max(400, Math.round(t)) : null;
        return (0, n.jsxs)("div", {
          className:
            "relative -mx-3 overflow-hidden rounded-none bg-background pb-2 sm:mx-0 sm:rounded-[var(--radius)] sm:pb-3",
          children: [
            l
              ? (0, n.jsx)("div", {
                  dir: "ltr",
                  className: "relative h-chart-phone sm:h-[var(--ch)]",
                  style: { "--ch": "".concat(l, "px") },
                  children: (0, n.jsx)(o.u, {}),
                })
              : (0, n.jsx)("div", {
                  dir: "ltr",
                  className: "relative h-chart-phone sm:h-[520px] ".concat(
                    r ? "xl:h-[566px]" : "",
                  ),
                  children: (0, n.jsx)(o.u, {}),
                }),
            (0, n.jsxs)("div", {
              className: "mt-1.5 flex h-[14px] items-center gap-2 px-2.5",
              children: [
                (0, n.jsxs)("span", {
                  className: "flex items-center gap-1.5",
                  children: [
                    (0, n.jsx)(a.E, {
                      className: "h-[6px] w-[6px] shrink-0 rounded-full",
                    }),
                    (0, n.jsx)(a.E, {
                      className: "h-[10px] w-[86px] rounded-[3px]",
                    }),
                  ],
                }),
                (0, n.jsx)("span", {
                  className: "h-2.5 w-px shrink-0 bg-white/[0.22]",
                }),
                (0, n.jsxs)("span", {
                  className: "flex items-center gap-1",
                  children: [
                    (0, n.jsx)(a.E, {
                      className: "h-3 w-3 shrink-0 rounded-full",
                    }),
                    (0, n.jsx)(a.E, {
                      className: "h-[10px] w-[98px] rounded-[3px]",
                    }),
                  ],
                }),
              ],
            }),
          ],
        });
      }
      let p = {
        background: "rgba(var(--ov-rgb, 255,255,255),0.12)",
        WebkitMaskImage:
          "linear-gradient(to right, transparent, #000 8%, #000 92%, transparent)",
        maskImage:
          "linear-gradient(to right, transparent, #000 8%, #000 92%, transparent)",
      };
      function f(e) {
        let { active: t = !1 } = e;
        return (0, n.jsx)("div", {
          className: "relative overflow-hidden rounded-xl p-[1.5px]",
          children: (0, n.jsxs)("div", {
            className:
              "relative flex items-start gap-3.5 rounded-[10.5px] bg-background px-3.5 ".concat(
                t ? "py-3.5" : "py-3",
              ),
            children: [
              (0, n.jsx)(a.E, {
                className: "-my-1 h-[46px] w-[46px] shrink-0 rounded-full",
              }),
              (0, n.jsxs)("div", {
                className: "min-w-0 flex-1",
                children: [
                  (0, n.jsx)(a.E, {
                    className: "h-[17px] w-[132px] max-w-full rounded-[3px]",
                  }),
                  (0, n.jsx)(a.E, {
                    className: "mt-1 h-[18px] rounded-[3px] ".concat(
                      t ? "w-[210px]" : "w-[150px]",
                      " max-w-[86%]",
                    ),
                  }),
                ],
              }),
            ],
          }),
        });
      }
      function m() {
        return (0, n.jsxs)("div", {
          className: "card-surface signal-card flex h-full flex-col p-0",
          children: [
            (0, n.jsxs)("div", {
              className: "px-5 pb-[18px] pt-[18px]",
              children: [
                (0, n.jsx)(a.E, {
                  className: "h-[22px] w-[196px] max-w-full rounded-[3px]",
                }),
                (0, n.jsxs)("div", {
                  className: "mt-1.5",
                  children: [
                    (0, n.jsx)("div", {
                      className: "flex h-[19px] items-center",
                      children: (0, n.jsx)(a.E, {
                        className: "h-[12px] w-full rounded-[3px]",
                      }),
                    }),
                    (0, n.jsx)("div", {
                      className: "flex h-[19px] items-center",
                      children: (0, n.jsx)(a.E, {
                        className: "h-[12px] w-[72%] rounded-[3px]",
                      }),
                    }),
                  ],
                }),
              ],
            }),
            (0, n.jsx)("div", { className: "h-px", style: p }),
            (0, n.jsx)("div", {
              className: "flex-1 space-y-1.5 px-3 py-3",
              children: s.Nl.map((e, t) =>
                (0, n.jsx)(f, { active: 0 === t }, e.id),
              ),
            }),
            (0, n.jsx)("div", { className: "h-px", style: p }),
            (0, n.jsx)("div", {
              className: "flex items-center px-5 py-[17px]",
              children: (0, n.jsx)("div", {
                className: "flex h-[21px] items-center",
                children: (0, n.jsx)(a.E, {
                  className: "h-[14px] w-[74px] rounded-[3px]",
                }),
              }),
            }),
          ],
        });
      }
      function h(e) {
        let { className: t } = e;
        return (0, n.jsxs)("div", {
          className: (0, l.cn)(
            "card-surface signal-card flex flex-col p-4 [container-type:inline-size] sm:p-5 xl:h-full",
            t,
          ),
          style: { fontFamily: i.PANEL_FONT },
          children: [
            (0, n.jsxs)(i.Plate, {
              className: "flex items-center gap-3 px-3.5 py-2.5",
              children: [
                (0, n.jsx)(a.E, {
                  className: "h-[26px] w-[26px] shrink-0 rounded-full",
                }),
                (0, n.jsxs)("span", {
                  className: "flex min-w-0 flex-1 flex-col gap-[6px] py-px",
                  children: [
                    (0, n.jsx)(a.E, { className: "h-[11px] w-[74px]" }),
                    (0, n.jsx)(a.E, {
                      className: "h-[10px] w-[118px] max-w-full",
                    }),
                  ],
                }),
                (0, n.jsx)(a.E, {
                  className: "h-[22px] w-[22px] shrink-0 rounded-full",
                }),
              ],
            }),
            (0, n.jsx)(a.E, {
              className: "mt-5 h-[calc(min(26px,5.5cqi)*1.14)] w-[86%]",
            }),
            (0, n.jsxs)("div", {
              className: "mt-2 space-y-[7px] py-[3.5px] sm:py-[4.5px]",
              children: [
                (0, n.jsx)(a.E, { className: "h-[13px] w-full" }),
                (0, n.jsx)(a.E, { className: "h-[13px] w-[62%]" }),
              ],
            }),
            (0, n.jsx)(a.E, {
              className: "mt-6 h-[58px] w-full rounded-[16px]",
            }),
          ],
        });
      }
      function g(e) {
        let { next: t = "loading", className: r } = e;
        return "signal" === t
          ? (0, n.jsx)(c.n4, {})
          : "wait" === t
            ? (0, n.jsx)(c.$y, {})
            : "loading" === t
              ? (0, n.jsx)(m, {})
              : (0, n.jsx)(h, { className: r });
      }
      function x(e) {
        let { className: t } = e;
        return (0, n.jsxs)("div", {
          className: (0, l.cn)(
            "card-surface signal-card flex flex-col justify-center gap-6 px-5 py-7 sm:px-7 xl:h-full",
            t,
          ),
          style: { fontFamily: i.PANEL_FONT },
          children: [
            (0, n.jsxs)(i.Plate, {
              className: "flex items-center gap-3 px-3.5 py-2.5",
              children: [
                (0, n.jsx)(a.E, {
                  className: "h-[18px] w-[18px] shrink-0 rounded-[5px]",
                }),
                (0, n.jsxs)("span", {
                  className: "flex min-w-0 flex-col gap-[6px] py-px",
                  children: [
                    (0, n.jsx)(a.E, { className: "h-[11px] w-[44px]" }),
                    (0, n.jsx)(a.E, { className: "h-[10px] w-[96px]" }),
                  ],
                }),
              ],
            }),
            (0, n.jsxs)("div", {
              className: "flex items-center justify-between gap-3 xl:hidden",
              children: [
                (0, n.jsxs)("div", {
                  className: "min-w-0 flex-1",
                  children: [
                    (0, n.jsx)(a.E, {
                      className: "h-[26px] w-[196px] max-w-full sm:h-[28px]",
                    }),
                    (0, n.jsx)(a.E, {
                      className: "mt-3 h-[13px] w-full max-w-[220px]",
                    }),
                    (0, n.jsx)(a.E, {
                      className: "mt-[9px] h-[13px] w-[70%] max-w-[160px]",
                    }),
                  ],
                }),
                (0, n.jsx)(a.E, {
                  className:
                    "h-[104px] w-[118px] shrink-0 rounded-[22px] sm:h-[120px] sm:w-[136px]",
                }),
              ],
            }),
            (0, n.jsxs)("div", {
              className: "hidden flex-col items-center xl:flex",
              children: [
                (0, n.jsx)(a.E, {
                  className: "h-[132px] w-[150px] rounded-[26px]",
                }),
                (0, n.jsx)(a.E, {
                  className: "mt-4 h-[29px] w-[220px] max-w-full",
                }),
                (0, n.jsx)(a.E, {
                  className: "mt-3.5 h-[13px] w-[280px] max-w-full",
                }),
                (0, n.jsx)(a.E, {
                  className: "mt-[9px] h-[13px] w-[200px] max-w-full",
                }),
              ],
            }),
            (0, n.jsx)("div", {
              className: "grid w-full grid-cols-4 items-start gap-2",
              children: Array.from({ length: 4 }).map((e, t) =>
                (0, n.jsxs)(
                  "div",
                  {
                    className: "min-w-0",
                    children: [
                      (0, n.jsx)(a.E, {
                        className: "aspect-square w-full rounded-[20%]",
                      }),
                      (0, n.jsxs)("div", {
                        className:
                          "mt-[13px] flex h-[38px] flex-col items-center gap-[6px] pt-[2px]",
                        children: [
                          (0, n.jsx)(a.E, { className: "h-[8px] w-[86%]" }),
                          (0, n.jsx)(a.E, { className: "h-[8px] w-[60%]" }),
                        ],
                      }),
                    ],
                  },
                  t,
                ),
              ),
            }),
            (0, n.jsx)(a.E, { className: "h-[63px] w-full rounded-full" }),
            (0, n.jsx)(a.E, { className: "-mt-1 h-14 w-full rounded-full" }),
          ],
        });
      }
    },
    81115: (e, t, r) => {
      "use strict";
      r.d(t, { CR: () => i });
      var n = r(95155);
      r(12115);
      var a = r(64269);
      let l = [
        "M184.1 135.8L0 282.6L0 418.1L581.9 1000L1163.8 418.1L1163.8 282.6L979.7 135.8L979.7 341.2L581.9 739L184.1 341.2Z",
        "M362.9 0L517.8 0L517.8 183.9L362.9 307.4Z",
        "M800.9 0L646 0L646 183.9L800.9 307.4Z",
        "M486.6 399.7A95.3 95.3 0 1 0 677.2 399.7A95.3 95.3 0 1 0 486.6 399.7Z",
      ];
      function i(e) {
        let {
          className: t,
          style: r,
          fill: i = "currentColor",
          fit: s = "box",
        } = e;
        return (0, n.jsx)("svg", {
          viewBox:
            "mark" === s
              ? "0 -81.9 1163.8 1163.8"
              : "-164.13 -246.03 1492.05 1492.05",
          className: (0, a.cn)("inline-block shrink-0", t),
          style: r,
          xmlns: "http://www.w3.org/2000/svg",
          "aria-hidden": !0,
          children: (0, n.jsx)("g", {
            fill: i,
            children: l.map((e, t) => (0, n.jsx)("path", { d: e }, t)),
          }),
        });
      }
    },
    85860: (e, t, r) => {
      "use strict";
      r.d(t, { bm: () => v, g5: () => y });
      var n = r(95155),
        a = r(12115),
        l = r(27330),
        i = r(11959),
        s = r(94709),
        o = r(43630),
        c = r(98029);
      let u = (e, t, r) => (e < t ? t : e > r ? r : e);
      function d(e) {
        let t = Math.max(0, 0.18 * e);
        return { top: Math.min(18, t), bottom: Math.min(56, t) };
      }
      class p {
        attached(e) {
          this.requestUpdate = e.requestUpdate;
        }
        detached() {
          this.requestUpdate = null;
        }
        set(e) {
          var t;
          let r = this.band;
          r !== e &&
            ((r && e && r.min === e.min && r.max === e.max) ||
              ((this.band = e),
              null == (t = this.requestUpdate) || t.call(this)));
        }
        autoscaleInfo() {
          let e = this.band;
          return e &&
            Number.isFinite(e.min) &&
            Number.isFinite(e.max) &&
            !(e.max <= 0)
            ? { priceRange: { minValue: e.min, maxValue: e.max } }
            : null;
        }
        constructor() {
          ((this.band = null), (this.requestUpdate = null));
        }
      }
      let f = "M0 0 L18 8 L9.5 9.5 L8 18 Z";
      function m(e) {
        let { style: t, accent: r, mirror: a = !1 } = e,
          l = a ? { transform: "scaleX(-1)" } : {},
          i = (e) =>
            (0, n.jsx)("svg", {
              width: h.w,
              height: h.h,
              viewBox: "-2 -2 25 25",
              style: {
                filter:
                  "drop-shadow(0 1px 1px rgba(0,0,0,.6)) drop-shadow(0 3px 7px rgba(0,0,0,.4))",
                ...l,
              },
              "aria-hidden": !0,
              children: e,
            });
        switch (t) {
          case "bars":
            return i(
              (0, n.jsxs)("g", {
                fill: r,
                stroke: "rgba(255,255,255,.55)",
                strokeWidth: 0.8,
                strokeLinejoin: "round",
                children: [
                  (0, n.jsx)("path", { d: "M0 0 L5.9 2.6 L2.6 5.9 Z" }),
                  (0, n.jsx)("path", {
                    d: "M7.4 3.3 L12.2 5.4 L5.4 12.2 L3.3 7.4 Z",
                  }),
                  (0, n.jsx)("path", {
                    d: "M13.7 6.1 L18 8 L9.5 9.5 L8 18 L6.1 13.7 Z",
                  }),
                ],
              }),
            );
          case "solid":
            return i(
              (0, n.jsx)("path", {
                d: f,
                fill: r,
                stroke: "#ffffff",
                strokeWidth: 1.5,
                strokeLinejoin: "round",
              }),
            );
          case "glass":
            return i(
              (0, n.jsx)("path", {
                d: f,
                fill: "rgba(8,10,14,.62)",
                stroke: r,
                strokeWidth: 1.5,
                strokeLinejoin: "round",
              }),
            );
          case "core":
            return i(
              (0, n.jsxs)(n.Fragment, {
                children: [
                  (0, n.jsx)("path", {
                    d: f,
                    fill: r,
                    stroke: "rgba(255,255,255,.7)",
                    strokeWidth: 1.2,
                    strokeLinejoin: "round",
                  }),
                  (0, n.jsx)("circle", {
                    cx: 7.2,
                    cy: 7.2,
                    r: 2.1,
                    fill: "#05070a",
                  }),
                ],
              }),
            );
          default:
            return i(
              (0, n.jsxs)(n.Fragment, {
                children: [
                  (0, n.jsx)("circle", {
                    cx: 0,
                    cy: 0,
                    r: 6.4,
                    fill: "none",
                    stroke: r,
                    strokeWidth: 1,
                    strokeDasharray: "1 3",
                    opacity: 0.9,
                  }),
                  (0, n.jsx)("path", {
                    d: f,
                    fill: "rgba(8,10,14,.62)",
                    stroke: r,
                    strokeWidth: 1.5,
                    strokeLinejoin: "round",
                  }),
                ],
              }),
            );
        }
      }
      let h = { w: 21, h: 21 },
        g = (2 * h.w) / 25,
        x = { x: 24, y: 24 },
        v = 2600,
        b = [
          [0, 34],
          [15, 52],
          [40, 86],
          [60, 74],
          [85, 48],
          [100, 32],
        ];
      function y(e) {
        let t,
          r,
          { api: f, target: v, onArrive: y, mouse: k } = e,
          w = a.useRef(null),
          A = a.useRef(null),
          j = a.useRef(null),
          N = a.useRef([]),
          _ = a.useRef(null),
          S = a.useRef(null),
          L = a.useRef(null),
          [P, R] = a.useState({ w: 0, h: 0 }),
          [E, T] = a.useState(!1),
          C = a.useRef(!1),
          M = k ? { x: E ? -x.x : x.x, y: x.y } : { x: 0, y: 0 },
          U = M.x,
          I = M.y,
          O = a.useRef(M);
        O.current = M;
        let z = a.useRef(null),
          D = a.useRef(null),
          F = a.useRef(-1),
          B = a.useRef(null),
          q = a.useRef(f);
        q.current = f;
        let Y = a.useRef(y);
        Y.current = y;
        let [W, V] = a.useState(-1),
          H = a.useRef({ w: 0, h: 0 }),
          G = a.useRef(null);
        return (
          a.useEffect(() => {
            if (!f) return;
            let e = new p();
            return (
              f.series.attachPrimitive(e),
              (G.current = e),
              () => {
                G.current = null;
                try {
                  f.series.detachPrimitive(e);
                } catch (e) {}
              }
            );
          }, [f]),
          a.useEffect(() => {
            var e, t;
            if (!v) return;
            let r = A.current;
            if (!r) return;
            let n = 0,
              a = !1,
              s =
                null == (e = (t = window).matchMedia)
                  ? void 0
                  : e.call(t, "(prefers-reduced-motion: reduce)").matches;
            D.current = null;
            let o = (e) => {
              var t, c;
              if (a) return;
              let p = q.current,
                f = B.current;
              if (p && (!f || f.id !== v.id)) {
                let e = (function (e, t) {
                  var r, n;
                  let { chart: a, series: i } = e,
                    s = a.timeScale(),
                    o = i.data(),
                    c = o[o.length - 1];
                  if ("roam" === t.x) {
                    if (!o.length) return null;
                    let e = s.getVisibleLogicalRange(),
                      n = e ? Math.max(0, Math.floor(e.from)) : 0,
                      a = e
                        ? Math.min(o.length - 1, Math.ceil(e.to))
                        : o.length - 1,
                      l = Math.max(1, a - n + 1),
                      i = Math.abs(Math.floor(null != (r = t.seed) ? r : 0)),
                      c = Math.max(3, Math.floor(l / 6)),
                      u = n + (i % Math.max(1, l - c)),
                      d = i % 2 == 0,
                      p = null,
                      f = d ? -1 / 0 : 1 / 0;
                    for (let e = u; e < Math.min(a + 1, u + c); e++) {
                      let t = o[e],
                        r = d
                          ? null == t
                            ? void 0
                            : t.high
                          : null == t
                            ? void 0
                            : t.low;
                      null != r &&
                        (d ? r > f : r < f) &&
                        ((f = r), (p = t.time));
                    }
                    return null != p && Number.isFinite(f)
                      ? { price: f, time: p, edge: null, reveal: !1 }
                      : null;
                  }
                  if (!Number.isFinite(t.price)) return null;
                  if ("right" === t.x)
                    return {
                      price: t.price,
                      time: null,
                      edge: "right",
                      reveal: !0,
                    };
                  if ("inview" === t.x) {
                    if (!o.length || null == t.time) return null;
                    let e = s.getVisibleLogicalRange(),
                      r = e ? Math.max(0, Math.ceil(e.from) + 1) : 0,
                      c = e
                        ? Math.min(o.length - 1, Math.floor(e.to))
                        : o.length - 1,
                      u = (0, l.st)(i, t.time),
                      d =
                        null != t.until ? (0, l.st)(i, t.until) : o.length - 1;
                    if (null == u || null == d) return null;
                    let p = Math.max(Math.ceil(u), r);
                    if (p > Math.min(Math.floor(d), c)) return null;
                    let f = i.priceToCoordinate(t.price),
                      m = a.paneSize().height;
                    if (null == f || !Number.isFinite(f) || f < 0 || f > m)
                      return null;
                    let h = null == (n = o[p]) ? void 0 : n.time;
                    return null != h
                      ? {
                          price: t.price,
                          time: h,
                          edge: null,
                          reveal: !1,
                          still: !0,
                        }
                      : null;
                  }
                  if ("last" === t.x)
                    return c
                      ? { price: t.price, time: c.time, edge: null, reveal: !0 }
                      : null;
                  if ("wick" === t.x) {
                    if (!o.length) return null;
                    let e = s.getVisibleLogicalRange(),
                      r = e ? Math.max(0, Math.floor(e.from)) : 0,
                      n = e
                        ? Math.min(o.length - 1, Math.ceil(e.to))
                        : o.length - 1;
                    if (null != t.time) {
                      let e = (0, l.st)(i, t.time);
                      if (null != e && e >= r && e <= n)
                        return {
                          price: t.price,
                          time: t.time,
                          edge: null,
                          reveal: !0,
                        };
                    }
                    let a = null,
                      c = 1 / 0,
                      u = 1 / 0,
                      d = -1 / 0;
                    for (let e = r; e <= n; e++) {
                      let r = o[e];
                      ((null == r ? void 0 : r.low) != null &&
                        r.low < u &&
                        (u = r.low),
                        (null == r ? void 0 : r.high) != null &&
                          r.high > d &&
                          (d = r.high));
                      let n =
                        "buy" === t.side
                          ? null == r
                            ? void 0
                            : r.high
                          : null == r
                            ? void 0
                            : r.low;
                      if (null == n) continue;
                      let l = Math.abs(n - t.price);
                      l < c && ((c = l), (a = r.time));
                    }
                    let p = (d - u) * 0.002;
                    return t.price < u - p || t.price > d + p
                      ? null
                      : null != a
                        ? { price: t.price, time: a, edge: null, reveal: !0 }
                        : null;
                  }
                  return null != t.time
                    ? { price: t.price, time: t.time, edge: null, reveal: !0 }
                    : c
                      ? { price: t.price, time: c.time, edge: null, reveal: !0 }
                      : null;
                })(p, v.at);
                e &&
                  ((B.current = f = { id: v.id, anchor: e }),
                  e.still ||
                    (function (e, t) {
                      if (null == t.time) return;
                      let { chart: r, series: n } = e,
                        a = r.timeScale(),
                        i = a.getVisibleLogicalRange(),
                        s = n.data();
                      if (!i || !s.length) return;
                      let o = (0, l.st)(n, Number(t.time));
                      if (null == o) return;
                      let c = (function (e, t, r) {
                        let n =
                            arguments.length > 3 && void 0 !== arguments[3]
                              ? arguments[3]
                              : 6,
                          a = e.to - e.from,
                          l = Math.min(n, Math.max(0, (a - 1) / 2));
                        return t >= e.from + l && t <= e.to - l
                          ? null
                          : (t < e.from + l ? t - l + a : t + l) - r;
                      })(i, o, s.length - 1);
                      null != c && a.scrollToPosition(c, !0);
                    })(p, e),
                  null == (t = G.current) ||
                    t.set(
                      e.reveal
                        ? (function (e, t) {
                            let r = e.chart.paneSize().height;
                            if (!(r > 0) || !Number.isFinite(t)) return null;
                            let n = d(r),
                              a = e.series.priceToCoordinate(t),
                              l = null != a && Number.isFinite(a) ? a : r / 2,
                              i = e.series.coordinateToPrice(l + n.bottom),
                              s = e.series.coordinateToPrice(l - n.top);
                            return {
                              min:
                                null != i && Number.isFinite(i)
                                  ? Math.min(i, t)
                                  : t,
                              max:
                                null != s && Number.isFinite(s)
                                  ? Math.max(s, t)
                                  : t,
                            };
                          })(p, e.price)
                        : null,
                    ));
              }
              let m =
                p && f && f.id === v.id
                  ? (function (e, t, r) {
                      let { chart: n, series: a } = e,
                        i = n.timeScale(),
                        s = i.width(),
                        o = n.paneSize().height;
                      if (!(s > 0) || !(o > 0)) return null;
                      let c = a.priceToCoordinate(t.price);
                      if (null == c || !Number.isFinite(c)) return null;
                      let p = null;
                      if (
                        ("right" === t.edge
                          ? (p = s - 48)
                          : null != t.time &&
                            ((null != (p = i.timeToCoordinate(t.time)) &&
                              Number.isFinite(p)) ||
                              (p = (0, l.v0)(n, a, Number(t.time)))),
                        null == p || !Number.isFinite(p))
                      ) {
                        let e = a.data(),
                          t = e[e.length - 1],
                          r = t ? i.timeToCoordinate(t.time) : null;
                        p = null != r ? r : 0.5 * s;
                      }
                      let f = d(o),
                        m = { x: u(p, 8, s - 8), y: u(c, f.top, o - f.bottom) },
                        h = n.chartElement();
                      if (r && h) {
                        let e = h.getBoundingClientRect(),
                          t = r.getBoundingClientRect();
                        ((m.x += e.left - t.left), (m.y += e.top - t.top));
                      }
                      return m;
                    })(p, f.anchor, w.current)
                  : null;
              if (!m) {
                (z.current || (r.style.opacity = "0"),
                  F.current !== v.id && ((F.current = v.id), Y.current(v.id)),
                  (n = requestAnimationFrame(o)));
                return;
              }
              z.current || (z.current = { x: m.x + 90, y: m.y + 70 });
              let h = D.current;
              h
                ? (h.to.x !== m.x || h.to.y !== m.y) && (h.to = m)
                : ((h = (0, i.ae)(z.current, m, e, !!v.drag)),
                  s
                    ? (h = { ...h, dur: 0 })
                    : null != v.dur && v.dur >= 0
                      ? (h = { ...h, dur: v.dur })
                      : v.pace &&
                        v.pace > 0 &&
                        (h = { ...h, dur: h.dur * v.pace }),
                  (D.current = h));
              let { p: g, done: b } = (0, i.yv)(h, e);
              ((z.current = g),
                (r.style.transform = "translate3d("
                  .concat(g.x.toFixed(2), "px, ")
                  .concat(g.y.toFixed(2), "px, 0)")),
                (r.style.opacity = "1"));
              let y = j.current,
                A = w.current;
              if (y && A) {
                let t = O.current,
                  r = (function (e, t, r, n, a, l, i) {
                    let s = Math.min(2, window.devicePixelRatio || 1),
                      o = t.clientWidth,
                      c = t.clientHeight,
                      u = Math.round(o * s),
                      d = Math.round(c * s);
                    (e.width !== u || e.height !== d) &&
                      ((e.width = u), (e.height = d));
                    let p = e.getContext("2d");
                    if (!p) return 0;
                    for (
                      p.setTransform(s, 0, 0, s, 0, 0),
                        p.clearRect(0, 0, o, c),
                        r.push({ x: n.x, y: n.y, t: a });
                      r.length > 2 && a - r[0].t > 160;
                    )
                      r.shift();
                    if (i || r.length < 2) return 0;
                    let f = r[0],
                      m = r[r.length - 1],
                      h = m.x - f.x,
                      g = m.y - f.y,
                      x = Math.hypot(h, g),
                      v = x / Math.max(16, m.t - f.t);
                    if (x < 4) return v;
                    let b = h / x,
                      y = g / x,
                      k = -y,
                      w = (function (e) {
                        let t = /^#?([0-9a-f]{6})$/i.exec(e.trim());
                        if (!t) return "255,255,255";
                        let r = parseInt(t[1], 16);
                        return ""
                          .concat((r >> 16) & 255, ",")
                          .concat((r >> 8) & 255, ",")
                          .concat(255 & r);
                      })(l),
                      A = Math.min(1, x / 90);
                    (p.save(), (p.lineCap = "round"), (p.lineJoin = "round"));
                    let j = p.createLinearGradient(
                      f.x - 4e3,
                      f.y,
                      m.x - 4e3,
                      m.y,
                    );
                    (j.addColorStop(0, "rgba(0,0,0,0)"),
                      j.addColorStop(1, "rgba(0,0,0,1)"),
                      (p.strokeStyle = j),
                      (p.lineWidth = 22.4),
                      (p.shadowColor = "rgba("
                        .concat(w, ",")
                        .concat(0.5 * A, ")")),
                      (p.shadowBlur = 14 * s),
                      (p.shadowOffsetX = 4e3 * s),
                      p.beginPath(),
                      p.moveTo(r[0].x - 4e3, r[0].y));
                    for (let e = 1; e < r.length; e++)
                      p.lineTo(r[e].x - 4e3, r[e].y);
                    for (let [e, t, r, n] of (p.stroke(),
                    p.restore(),
                    p.save(),
                    (p.globalCompositeOperation = "lighter"),
                    (p.lineCap = "round"),
                    [
                      [0, 1.25, 0.75, 1.6],
                      [0.32, 1, 0.45, 1],
                      [-0.34, 0.9, 0.42, 1],
                      [0.6, 0.7, 0.25, 0.8],
                      [-0.62, 0.62, 0.22, 0.8],
                    ])) {
                      let a = k * e * 16,
                        l = b * e * 16,
                        i = m.x - 16 * b * 0.4 + a,
                        o = m.y - 16 * y * 0.4 + l,
                        c = i - b * x * t,
                        u = o - y * x * t,
                        d = p.createLinearGradient(c, u, i, o);
                      (d.addColorStop(0, "rgba(255,255,255,0)"),
                        d.addColorStop(
                          0.6,
                          "rgba(".concat(w, ",").concat(0.5 * r * A, ")"),
                        ),
                        d.addColorStop(
                          1,
                          "rgba(255,255,255,".concat(r * A, ")"),
                        ),
                        (p.strokeStyle = d),
                        (p.lineWidth = n),
                        (p.shadowColor = "rgba("
                          .concat(w, ",")
                          .concat(0.8 * A, ")")),
                        (p.shadowBlur = 6 * s),
                        p.beginPath(),
                        p.moveTo(c, u),
                        p.lineTo(i, o),
                        p.stroke());
                    }
                    return (p.restore(), v);
                  })(
                    y,
                    A,
                    N.current,
                    { x: g.x + t.x, y: g.y + t.y },
                    e,
                    v.accent,
                    !!s,
                  ),
                  n = _.current;
                n &&
                  (n.style.filter =
                    r > 0.3
                      ? "blur(".concat(
                          Math.min(1.4, 0.55 * r).toFixed(2),
                          "px)",
                        )
                      : "");
              }
              let P = S.current,
                E = w.current;
              if (P && E) {
                let e = P.offsetWidth,
                  t = k ? x.x : 0,
                  r = g.x + t + 16 + 3 + e > E.clientWidth - 8;
                r !== C.current && ((C.current = r), T(r));
                let n = L.current,
                  a = null != (c = null == n ? void 0 : n.offsetHeight) ? c : 0;
                n &&
                  (n.offsetWidth !== H.current.w || a !== H.current.h) &&
                  ((H.current = { w: n.offsetWidth, h: a }), R(H.current));
              }
              (b &&
                F.current !== v.id &&
                ((F.current = v.id), v.drag || V(v.id), Y.current(v.id)),
                (n = requestAnimationFrame(o)));
            };
            return (
              (n = requestAnimationFrame(o)),
              () => {
                ((a = !0), cancelAnimationFrame(n));
              }
            );
          }, [v, k]),
          a.useEffect(() => {
            if (!v) {
              var e, t;
              ((z.current = null),
                (D.current = null),
                (B.current = null),
                null == (e = G.current) || e.set(null),
                A.current && (A.current.style.opacity = "0"),
                (N.current = []));
              let r = j.current;
              (null == r ||
                null == (t = r.getContext("2d")) ||
                t.clearRect(0, 0, r.width, r.height),
                _.current && (_.current.style.filter = ""));
            }
          }, [v]),
          (0, n.jsxs)("div", {
            ref: w,
            dir: "ltr",
            className:
              "pointer-events-none absolute inset-0 z-20 overflow-hidden",
            "aria-hidden": !0,
            children: [
              (0, n.jsx)("canvas", {
                ref: j,
                className: "pointer-events-none absolute inset-0 h-full w-full",
              }),
              (0, n.jsx)("div", {
                ref: A,
                "data-agent-cursor": v ? v.agent : "off",
                className: "absolute left-0 top-0 will-change-transform",
                style: { opacity: 0, transition: "opacity 260ms ease" },
                children:
                  v &&
                  (0, n.jsxs)(n.Fragment, {
                    children: [
                      W === v.id &&
                        (0, n.jsx)(
                          "span",
                          {
                            className:
                              "exu-cursor-click absolute block rounded-full",
                            style: { borderColor: v.accent, left: 0, top: 0 },
                          },
                          W,
                        ),
                      k &&
                        (() => {
                          let e = E
                            ? { left: -(h.w - g), top: -g, mirror: !0 }
                            : { left: -g, top: -g, mirror: !1 };
                          return (0, n.jsx)("span", {
                            className: "absolute block",
                            style: { left: e.left, top: e.top, zIndex: 2 },
                            children: (0, n.jsx)(m, {
                              style: k,
                              accent: v.accent,
                              mirror: e.mirror,
                            }),
                          });
                        })(),
                      (0, n.jsx)("span", {
                        ref: _,
                        className: "absolute block",
                        style: {
                          left: U - 16,
                          top: I - 16,
                          width: 32,
                          height: 32,
                        },
                        children: (0, n.jsx)(s.H, {
                          id: v.agent,
                          orb: v.orb,
                          size: 32,
                          active: !0,
                        }),
                      }),
                      (0, n.jsxs)("span", {
                        ref: S,
                        "data-flipped": E ? "1" : "0",
                        className: "absolute flex flex-col gap-[5px] ".concat(
                          E ? "items-end" : "items-start",
                        ),
                        style: {
                          left: E ? void 0 : U + 16 + 3,
                          right: E ? -(U - 16 - 3) : void 0,
                          top: I - (P.h || 22),
                        },
                        children: [
                          (0, n.jsxs)("span", {
                            ref: L,
                            className:
                              "relative inline-flex items-center whitespace-nowrap px-3 py-[5px] text-[12.5px] font-semibold leading-none",
                            style: {
                              borderRadius: E
                                ? "999px 999px 0 999px"
                                : "999px 999px 999px 0",
                              background:
                                ((t = v.accent),
                                "linear-gradient(90deg,".concat(
                                  b
                                    .map((e) => {
                                      let [r, n] = e;
                                      return "color-mix(in srgb, #fff "
                                        .concat(n, "%, ")
                                        .concat(t, ") ")
                                        .concat(r, "%");
                                    })
                                    .join(","),
                                  ")",
                                )),
                              boxShadow:
                                "inset 0 0 0 1px rgba(255,255,255,.28)",
                              color: "#14141a",
                            },
                            children: [
                              P.w > 0 &&
                                (0, n.jsx)(o.lS, {
                                  tone: "silver",
                                  stroke: "#ffffff",
                                  width: 1,
                                  path: (0, o.Fn)(
                                    P.w - 1,
                                    P.h - 1,
                                    ((r = P.h),
                                    E
                                      ? [r / 2, r / 2, 0, r / 2]
                                      : [r / 2, r / 2, r / 2, 0]),
                                  ),
                                }),
                              (0, n.jsx)("span", {
                                className: "relative",
                                dir: (0, c.b)(v.name),
                                children: v.name,
                              }),
                            ],
                          }),
                          v.doing &&
                            (0, n.jsxs)("span", {
                              dir: (0, c.b)(v.doing),
                              className:
                                "whitespace-nowrap text-[11px] italic leading-none text-white/70",
                              style: {
                                textShadow:
                                  "var(--hud-doing-shadow, 0 1px 4px #05070A, 0 0 8px #05070A, 0 0 2px #05070A)",
                              },
                              children: [v.doing, "…"],
                            }),
                        ],
                      }),
                    ],
                  }),
              }),
            ],
          })
        );
      }
    },
    86818: (e, t, r) => {
      "use strict";
      r.d(t, { AiAnalysisClient: () => e3 });
      var n = r(95155),
        a = r(12115),
        l = r(20063),
        i = r(34486),
        s = r(71408),
        o = r(30895),
        c = r(77076),
        u = r(30926);
      let d = (0, u.createServerReference)(
        "009ae23c651aae54a2513c9b53c4c6d18aafa601a9",
        u.callServer,
        void 0,
        u.findSourceMapURL,
        "getDemoStudioAction",
      );
      var p = r(90062),
        f = r(48583),
        m = r(33044),
        h = r(60418);
      let g = {
          "cursor.scanning": { en: "Scanning", ar: "يفحص", fr: "Analyse" },
          "cursor.draw": {
            en: "Drawing {name}",
            ar: "يرسم {name}",
            fr: "Trace {name}",
          },
          "cursor.mark": {
            en: "Marking {name}",
            ar: "يحدد {name}",
            fr: "Marque {name}",
          },
          "cursor.markSweep": {
            en: "Marking {name} sweep",
            ar: "يحدد سحب {name}",
            fr: "Marque le sweep de {name}",
          },
          "cursor.place": {
            en: "Placing {name}",
            ar: "يضع {name}",
            fr: "Place {name}",
          },
          "cursor.range": {
            en: "Drawing range",
            ar: "يرسم النطاق",
            fr: "Trace le range",
          },
          "cursor.entryZone": {
            en: "Drawing entry zone",
            ar: "يرسم منطقة الدخول",
            fr: "Trace la zone d’entr\xe9e",
          },
          "cursor.leg": {
            en: "Measuring the leg",
            ar: "يقيس الموجة",
            fr: "Mesure la jambe",
          },
          "cursor.path": {
            en: "Drawing the path",
            ar: "يرسم المسار",
            fr: "Trace le chemin",
          },
          "cursor.obj.entry": { en: "entry", ar: "الدخول", fr: "l’entr\xe9e" },
          "cursor.obj.breaker": {
            en: "breaker",
            ar: "البريكر",
            fr: "le breaker",
          },
        },
        x = { liquidity: 0, markers: 1, zones: 2, range: 3, levels: 4 },
        v = { entry: 0, sl: 1, be: 1, tp1: 2, tp2: 3 },
        b = { liquidity: 0, markers: 0, zones: 0, range: 0, levels: 0 };
      function y(e, t) {
        var r, n, a, l, i;
        let s = (e) => {
            var r;
            return (0, m.mU)(null != (r = e.timeframe) ? r : "15m", t);
          },
          o = "BUY" === e.direction || "SELL" === e.direction,
          c = (null != (r = e.liquidityTargets) ? r : [])
            .filter(s)
            .slice()
            .sort((e, t) => {
              var r, n;
              return (
                (null != (r = e.time) ? r : 0) - (null != (n = t.time) ? n : 0)
              );
            }),
          u = (null != (n = e.markers) ? n : [])
            .slice()
            .sort((e, t) => e.time - t.time),
          d = o ? e.entryZone : e.pendingZone,
          p = (null != (a = e.zones) ? a : []).filter(s),
          f =
            d &&
            s(d) &&
            !(null != (l = e.zones) ? l : []).some(
              (e) => e.top === d.top && e.bottom === d.bottom,
            )
              ? [...p, d]
              : p,
          h =
            e.dealingRange && s(e.dealingRange)
              ? {
                  high: e.dealingRange.high,
                  low: e.dealingRange.low,
                  equilibrium: e.dealingRange.equilibrium,
                  from: e.dealingRange.from,
                  highFrom: e.dealingRange.highFrom,
                  lowFrom: e.dealingRange.lowFrom,
                  ote: e.ote,
                  bias:
                    "SELL" === e.direction
                      ? "bear"
                      : "BUY" === e.direction
                        ? "bull"
                        : null,
                }
              : null,
          g = !o && e.plannedLevels ? e.plannedLevels : null,
          x = g
            ? [
                { kind: "entry", price: g.entry, label: "Plan entry" },
                { kind: "sl", price: g.stopLoss, label: "Plan SL" },
                { kind: "tp1", price: g.takeProfit1, label: "Plan TP1" },
                ...(null != g.takeProfit2 && g.takeProfit2 !== g.takeProfit1
                  ? [{ kind: "tp2", price: g.takeProfit2, label: "Plan TP2" }]
                  : []),
              ]
            : [],
          b = (e) => {
            var t;
            return null != (t = v[e]) ? t : 9;
          };
        return {
          liquidity: c,
          markers: u,
          zones: f,
          range: h,
          levels: (o ? (null != (i = e.levels) ? i : []) : x)
            .slice()
            .sort((e, t) => b(e.kind) - b(t.kind)),
          plannedOnly: !o && x.length > 0,
        };
      }
      var k = r(85860),
        w = r(90124),
        A = r(68497),
        j = r(26549),
        N = r(54795),
        _ = r(91053),
        S = r(10278),
        L = r(94941),
        P = r(80629),
        R = r(22286),
        E = r(1816),
        T = r(93059);
      function C(e) {
        let { className: t, style: r } = e,
          l = a.useId().replace(/:/g, ""),
          i = (0, E.kj)(T.Q);
        return (0, n.jsxs)("svg", {
          viewBox: "0 0 200 200",
          className: t,
          style: r,
          role: "img",
          "aria-label": i("paused.mark"),
          xmlns: "http://www.w3.org/2000/svg",
          children: [
            (0, n.jsxs)("defs", {
              children: [
                (0, n.jsxs)("linearGradient", {
                  id: "bar-".concat(l),
                  x1: "0",
                  y1: "0",
                  x2: "0",
                  y2: "1",
                  children: [
                    (0, n.jsx)("stop", { offset: "0", stopColor: "#FBE24E" }),
                    (0, n.jsx)("stop", { offset: "0.5", stopColor: "#F5B909" }),
                    (0, n.jsx)("stop", { offset: "1", stopColor: "#B47F05" }),
                  ],
                }),
                (0, n.jsxs)("filter", {
                  id: "glow-".concat(l),
                  x: "-40%",
                  y: "-40%",
                  width: "180%",
                  height: "180%",
                  children: [
                    (0, n.jsx)("feGaussianBlur", {
                      stdDeviation: "3.2",
                      result: "b",
                    }),
                    (0, n.jsxs)("feMerge", {
                      children: [
                        (0, n.jsx)("feMergeNode", { in: "b" }),
                        (0, n.jsx)("feMergeNode", { in: "SourceGraphic" }),
                      ],
                    }),
                  ],
                }),
              ],
            }),
            (0, n.jsxs)("g", {
              filter: "url(#glow-".concat(l, ")"),
              children: [
                (0, n.jsx)("rect", {
                  x: "63",
                  y: "52",
                  width: "27",
                  height: "96",
                  rx: "9",
                  fill: "url(#bar-".concat(l, ")"),
                }),
                (0, n.jsx)("rect", {
                  x: "110",
                  y: "52",
                  width: "27",
                  height: "96",
                  rx: "9",
                  fill: "url(#bar-".concat(l, ")"),
                }),
                (0, n.jsx)("rect", {
                  x: "69",
                  y: "58",
                  width: "6",
                  height: "84",
                  rx: "3",
                  fill: "#FBE24E",
                  opacity: "0.6",
                }),
                (0, n.jsx)("rect", {
                  x: "116",
                  y: "58",
                  width: "6",
                  height: "84",
                  rx: "3",
                  fill: "#FBE24E",
                  opacity: "0.6",
                }),
              ],
            }),
            [
              { x: 40, y: 34, s: 9 },
              { x: 165, y: 44, s: 12 },
              { x: 26, y: 120, s: 7 },
              { x: 176, y: 150, s: 8 },
              { x: 150, y: 168, s: 10 },
            ].map((e, t) =>
              (0, n.jsx)(
                M,
                {
                  cx: e.x,
                  cy: e.y,
                  size: e.s,
                  fill: t % 2 ? "#F5B909" : "#FBE24E",
                },
                t,
              ),
            ),
          ],
        });
      }
      function M(e) {
        let { cx: t, cy: r, size: a, fill: l } = e,
          i = Math.max(1.4, 0.28 * a);
        return (0, n.jsxs)("g", {
          fill: l,
          children: [
            (0, n.jsx)("rect", {
              x: t - i / 2,
              y: r - a,
              width: i,
              height: 2 * a,
              rx: i / 2,
            }),
            (0, n.jsx)("rect", {
              x: t - a,
              y: r - i / 2,
              width: 2 * a,
              height: i,
              rx: i / 2,
            }),
          ],
        });
      }
      function U() {
        let e = (0, E.kj)(T.Q);
        return (0, n.jsxs)("div", {
          className:
            "card-surface signal-card flex flex-col justify-center gap-6 px-5 py-7 sm:px-7 xl:h-full xl:justify-between",
          children: [
            (0, n.jsxs)("div", {
              className: "flex items-center justify-between gap-3",
              children: [
                (0, n.jsxs)("div", {
                  className: "min-w-0 text-start",
                  children: [
                    (0, n.jsx)("h2", {
                      className:
                        "text-[22px] font-normal leading-[1.1] tracking-[-1.2px] text-white sm:text-[26px] sm:tracking-[-1.4px] rtl:tracking-normal sm:rtl:tracking-normal",
                      children: e("paused.title"),
                    }),
                    (0, n.jsx)("p", {
                      className:
                        "mt-2 text-[13.5px] font-light leading-relaxed tracking-[-0.2px] text-[#c9c9c9] sm:text-[14px] rtl:tracking-normal",
                      children: e("paused.desc"),
                    }),
                  ],
                }),
                (0, n.jsx)("div", {
                  className:
                    "h-[132px] w-[132px] shrink-0 sm:h-[148px] sm:w-[148px] xl:hidden",
                  children: (0, n.jsx)(C, {
                    style: { width: "100%", height: "100%" },
                  }),
                }),
              ],
            }),
            (0, n.jsx)("div", {
              className: "my-auto hidden flex-col items-center gap-9 xl:flex",
              children: (0, n.jsx)(C, { style: { width: 200, height: 200 } }),
            }),
            (0, n.jsxs)("div", {
              className:
                "flex h-[52px] items-center justify-center gap-2.5 rounded-full border border-gold/25 bg-gold/[0.06] text-[15px] font-bold uppercase tracking-[0.08em] text-gold/90 rtl:tracking-normal",
              role: "status",
              children: [
                (0, n.jsxs)("span", {
                  className: "grid grid-cols-2 gap-[3px]",
                  children: [
                    (0, n.jsx)("span", {
                      className: "h-3.5 w-[3px] rounded-sm bg-gold/90",
                    }),
                    (0, n.jsx)("span", {
                      className: "h-3.5 w-[3px] rounded-sm bg-gold/90",
                    }),
                  ],
                }),
                e("paused.pill"),
              ],
            }),
          ],
        });
      }
      var I = r(46655);
      let O = (e) =>
        Math.min(
          800,
          Math.round(((e.outputLatency || 0) + (e.baseLatency || 0)) * 1e3) +
            150,
        );
      function z(e) {
        return e
          .normalize("NFKC")
          .replace(/[ً-ٰٟـ]/g, "")
          .replace(/[أإآٱ]/g, "ا")
          .replace(/ة/g, "ه")
          .replace(/[ىئ]/g, "ي")
          .replace(/ؤ/g, "و")
          .replace(/[٠-٩]/g, (e) => String(e.charCodeAt(0) - 1632))
          .replace(/[۰-۹]/g, (e) => String(e.charCodeAt(0) - 1776))
          .replace(RegExp("(?<![\\d.,])1\\s*[/⁄∕]\\s*4(?![\\d])", "g"), " ربع ")
          .toLowerCase()
          .replace(/[’`]/g, "'")
          .replace(RegExp("[^\\p{L}\\p{N}'/]+", "gu"), " ")
          .trim();
      }
      let D = (e) =>
          RegExp(
            "(?<![\\p{L}\\p{N}])[وبلف]?(?:ال|ل)?(?:".concat(e, ")(?![\\p{L}])"),
            "u",
          ),
        F = [
          {
            pair: "XAU/USD",
            patterns: [
              D("[ذد]هب"),
              D("[جقغ]ولد"),
              /\bgold\b/u,
              /\bxau(?:\s*\/?\s*usd)?\b/u,
              RegExp("(?<![\\p{L}])(?:de\\s+)?l'or(?![\\p{L}])", "u"),
            ],
          },
          {
            pair: "EUR/USD",
            patterns: [
              D("يورو"),
              /\beuro(?:s)?\b/u,
              /\beur(?:\s*\/?\s*usd)?\b/u,
              /\beurusd\b/u,
              RegExp("(?<![\\p{L}])l'euro(?![\\p{L}])", "u"),
            ],
          },
          {
            pair: "GBP/JPY",
            patterns: [
              RegExp(
                "(?<![\\p{L}\\p{N}])[وبلف]?(?:ال)?(?:باوند|جنيه)\\s*(?:ال)?ين(?![\\p{L}])",
                "u",
              ),
              /\bpound\s*yen\b/u,
              /\bguppy\b/u,
              /\bgbp\s*\/?\s*jpy\b/u,
              /\blivre[\s-]*yen\b/u,
            ],
          },
          {
            pair: "GBP/USD",
            patterns: [
              D("باوند"),
              D("[إا]سترليني"),
              /\bpound\b/u,
              /\bcable\b/u,
              /\bgbp(?:\s*\/?\s*usd)?\b/u,
              RegExp("(?<![\\p{L}])la\\s+livre(?![\\p{L}])", "u"),
            ],
          },
          {
            pair: "BTC/USD",
            patterns: [
              D("بي?تكوين"),
              /\bbitcoin\b/u,
              /\bbtc(?:\s*\/?\s*usd)?\b/u,
            ],
          },
          {
            pair: "USTEC",
            patterns: [
              D("نا[سز]دا[كق]"),
              /\bnasdaq\b/u,
              /\bustec\b/u,
              /\bnas\s*100\b/u,
              /\bus\s*100\b/u,
            ],
          },
          {
            pair: "US500",
            patterns: [
              RegExp(
                "(?<![\\p{L}\\p{N}])[وبلف]?(?:ال)?[إا]س\\s*[آا]ند\\s*بي(?![\\p{L}])",
                "u",
              ),
              /\bs\s*p\s*500\b/u,
              /\bs\s*and\s*p\b/u,
              /\bspx\b/u,
              /\bus\s*500\b/u,
            ],
          },
          {
            pair: "US30",
            patterns: [
              D("داو(?:s*جونز)?"),
              /\bdow(?:\s*jones)?\b/u,
              /\bus\s*30\b/u,
            ],
          },
        ],
        B = [
          {
            tf: "4H",
            patterns: [
              RegExp(
                "(?<![\\p{L}\\p{N}])(?:ال)?(?:اربعه?|4)\\s*ساع(?:ات|ه)(?![\\p{L}])",
                "u",
              ),
              /\b(?:4|four)[\s-]*(?:h|hr|hrs|hour|hours)\b/u,
              /\bh4\b/u,
              /\b(?:4|quatre)[\s-]*heures?\b/u,
            ],
          },
          {
            tf: "15m",
            patterns: [
              RegExp(
                "(?<![\\p{L}\\p{N}])(?:ال)?ربع\\s*(?:ال)?ساعه(?![\\p{L}])",
                "u",
              ),
              RegExp(
                "(?<![\\p{L}\\p{N}])(?:15|خمسه?\\s*عشره?|خمستعشر|خمسطعشر|خمسطعش|خمستاشر)\\s*(?:دقيقه|دقايق|د)(?![\\p{L}])",
                "u",
              ),
              /\b(?:15|fifteen)[\s-]*(?:m|min|mins|minute|minutes)\b/u,
              RegExp(
                "(?<![\\p{L}])(?:a\\s+)?(?:quarter|ربع)(?:\\s+of\\s+an)?[\\s-]*(?:hour|h)\\b",
                "u",
              ),
              /\bm15\b/u,
              /\bquinze[\s-]*minutes?\b/u,
              /\bquart\s+d'heure\b/u,
            ],
          },
          {
            tf: "1H",
            patterns: [
              RegExp("(?<![\\p{L}\\p{N}])(?:ال)?ساعه(?![\\p{L}])", "u"),
              /\b(?:1|one|an)[\s-]*(?:h|hr|hour)\b/u,
              /\bhourly\b/u,
              /\bh1\b/u,
              /\b(?:1|une)[\s-]*heure\b/u,
            ],
          },
          {
            tf: "1D",
            patterns: [
              RegExp("(?<![\\p{L}])(?:ال)?يومي(?![\\p{L}])", "u"),
              RegExp("(?<![\\p{L}])فريم\\s*(?:ال)?يوم(?![\\p{L}])", "u"),
              /\bdaily\b/u,
              /\b(?:1|one)[\s-]*(?:d|day)\b/u,
              /\bd1\b/u,
              /\b(?:journalier|quotidien)\b/u,
            ],
          },
        ],
        q = [
          D(
            "حلل|حللي|حللها|تحليل|افحص|راقب|شوف|تشوف|انظر|ابحث|ادرس|اعطني|اعطيني|عطني",
          ),
          D("صفقه|صفقات|اشاره|اشارات|شارت|فريم|سيجنال|ترند|سوق"),
          D("ماذا تري|ايش تري|شو تري"),
          /\b(?:analy[sz]e|analy[sz]ing|analysis|check|scan|look at|trade|signal|setup|chart|market)\b/u,
          RegExp(
            "(?<![\\p{L}])(?:analyser|analysez|analyse|regarde[rz]?|v[\xe9e]rifie[rz]?|graphique|march[\xe9e])(?![\\p{L}])",
            "u",
          ),
        ],
        Y = [
          D("شكرا|مشكور|تسلم|يعطيك العافيه"),
          /\b(?:thanks|thank you|cheers)\b/u,
          /\bmerci\b/u,
        ],
        W = [
          D("كيف حالك|كيف الحال|كيفك|شلونك|اخبارك|كيف انت"),
          /\bhow are you\b|\bhow's it going\b/u,
          RegExp(
            "(?<![\\p{L}])(?:comment (?:\xe7a|ca) va|comment vas[- ]tu|comment allez[- ]vous)(?![\\p{L}])",
            "u",
          ),
        ],
        V = [
          D(
            "مرحبا|مرحبه|مرحبتين|اهلا|اهلين|هلا|هاي|سلام|السلام عليكم|صباح الخير|مساء الخير|اكزونو",
          ),
          /\b(?:hello|hi|hey|good (?:morning|afternoon|evening)|exunu)\b/u,
          /\b(?:bonjour|bonsoir|salut|coucou)\b/u,
        ],
        H = {
          goodbye: {
            marks: [
              "اللقاء",
              "السلامه",
              "وداعا",
              "باي",
              "bye",
              "goodbye",
              "later",
              "revoir",
              "bientot",
              "bient\xf4t",
              "ciao",
            ],
            with: ["الي", "مع", "see", "you", "au", "a", "\xe0"],
          },
          thanks: {
            marks: [
              "شكرا",
              "شكر",
              "مشكور",
              "تسلم",
              "يعطيك",
              "thanks",
              "thank",
              "cheers",
              "merci",
            ],
            with: [
              "العافيه",
              "جزيلا",
              "كثيرا",
              "you",
              "so",
              "much",
              "very",
              "a",
              "lot",
              "beaucoup",
              "bien",
            ],
          },
          howAreYou: {
            marks: ["حالك", "كيفك", "شلونك", "اخبارك", "how", "comment"],
            with: [
              "كيف",
              "الحال",
              "انت",
              "are",
              "you",
              "doing",
              "is",
              "it",
              "going",
              "\xe7a",
              "ca",
              "va",
              "vas",
              "tu",
              "allez",
              "vous",
            ],
          },
          greeting: {
            marks: [
              "مرحبا",
              "مرحبه",
              "مرحبتين",
              "اهلا",
              "اهلين",
              "هلا",
              "هاي",
              "هلو",
              "هالو",
              "سلام",
              "السلام",
              "صباح",
              "مساء",
              "hello",
              "hi",
              "hey",
              "morning",
              "afternoon",
              "evening",
              "bonjour",
              "bonsoir",
              "salut",
              "coucou",
            ],
            with: ["عليكم", "الخير", "النور", "good", "there"],
          },
        },
        G = [
          "اكزونو",
          "اكسونو",
          "exunu",
          "يا",
          "سيدي",
          "لك",
          "sir",
          "monsieur",
        ],
        X = ["goodbye", "thanks", "howAreYou", "greeting"];
      function Z(e) {
        if (/[؀-ۿݐ-ݿ]/u.test(e)) return "ar";
        let t = e.toLowerCase();
        return /[àâçéèêëîïôûùüÿœ]/u.test(t) ||
          RegExp(
            "(?<![\\p{L}])(?:bonjour|bonsoir|salut|merci|analyser|analysez|regarde|graphique|l'or|quinze|heures?|monsieur|s'il|vous)(?![\\p{L}])",
            "u",
          ).test(t)
          ? "fr"
          : "en";
      }
      function J() {
        let e = Object.freeze(
          Object.defineProperties(["d{1,3}(?:,d{3})+(?:.d+)?|d+(?:.d+)?"], {
            raw: {
              value: Object.freeze([
                "\\d{1,3}(?:,\\d{3})+(?:\\.\\d+)?|\\d+(?:\\.\\d+)?",
              ]),
            },
          }),
        );
        return (
          (J = function () {
            return e;
          }),
          e
        );
      }
      let Q = {
          "XAU/USD": { ar: "الذهب", en: "gold", fr: "l'or" },
          "EUR/USD": {
            ar: "اليورو دولار",
            en: "euro dollar",
            fr: "l'euro-dollar",
          },
          "GBP/USD": {
            ar: "الباوند دولار",
            en: "pound dollar",
            fr: "la livre-dollar",
          },
          "GBP/JPY": { ar: "الباوند ين", en: "pound yen", fr: "la livre-yen" },
          "BTC/USD": { ar: "البيتكوين", en: "bitcoin", fr: "le bitcoin" },
          USTEC: { ar: "الناسداك", en: "the Nasdaq", fr: "le Nasdaq" },
          US500: { ar: "الإس آند بي", en: "the S&P 500", fr: "le S&P 500" },
          US30: { ar: "الداو جونز", en: "the Dow Jones", fr: "le Dow Jones" },
        },
        $ = (e, t) => {
          var r, n;
          return null != (n = null == (r = Q[e]) ? void 0 : r[t]) ? n : e;
        },
        K = [
          "صفر",
          "واحد",
          "اثنين",
          "ثلاثة",
          "أربعة",
          "خمسة",
          "ستة",
          "سبعة",
          "ثمانية",
          "تسعة",
        ],
        ee = [
          "عشرة",
          "أحد عشر",
          "اثني عشر",
          "ثلاثة عشر",
          "أربعة عشر",
          "خمسة عشر",
          "ستة عشر",
          "سبعة عشر",
          "ثمانية عشر",
          "تسعة عشر",
        ],
        et = [
          "",
          "",
          "عشرين",
          "ثلاثين",
          "أربعين",
          "خمسين",
          "ستين",
          "سبعين",
          "ثمانين",
          "تسعين",
        ],
        er = [
          "",
          "مئة",
          "مئتين",
          "ثلاثمئة",
          "أربعمئة",
          "خمسمئة",
          "ستمئة",
          "سبعمئة",
          "ثمانمئة",
          "تسعمئة",
        ];
      function en(e) {
        let t = [],
          r = Math.floor(e / 100),
          n = e % 100;
        return (
          r && t.push(er[r]),
          n >= 20
            ? t.push(
                n % 10
                  ? "".concat(K[n % 10], " و").concat(et[Math.floor(n / 10)])
                  : et[Math.floor(n / 10)],
              )
            : n >= 10
              ? t.push(ee[n - 10])
              : n > 0 && t.push(K[n]),
          t
        );
      }
      function ea(e) {
        let t = Math.trunc(Math.abs(e));
        if (0 === t) return K[0];
        if (t >= 1e6) return String(t);
        let r = Math.floor(t / 1e3),
          n = [];
        return (
          1 === r
            ? n.push("ألف")
            : 2 === r
              ? n.push("ألفين")
              : r >= 3 && r <= 10
                ? n.push("".concat(10 === r ? "عشرة" : K[r], " آلاف"))
                : r > 10 &&
                  n.push(
                    ""
                      .concat(en(r).join(" و"), " ")
                      .concat(
                        r % 100 >= 11 ? "ألفًا" : r % 100 >= 3 ? "آلاف" : "ألف",
                      ),
                  ),
          n.push(...en(t % 1e3)),
          (e < 0 ? "سالب " : "") + n.join(" و")
        );
      }
      function el(e, t) {
        let r = Number(e.replace(/,/g, ""));
        if (!Number.isFinite(r)) return e;
        if (Math.abs(r) >= 1e3)
          return "ar" === t ? ea(r) : String(Math.trunc(r));
        let [n, a = ""] = e.replace(/,/g, "").split(".");
        if ("ar" !== t) return a ? "".concat(n, ".").concat(a) : n;
        let l = ea(Number(n));
        return a
          ? ""
              .concat(l, " فاصلة ")
              .concat([...a].map((e) => K[Number(e)]).join(" "))
          : l;
      }
      function ei(e, t, r) {
        return el(e.toFixed(Math.max(0, Math.min(t, 5))), r);
      }
      let es = { ar: "إلى", en: "to", fr: "\xe0" },
        eo = { ar: "و", en: "and", fr: "et" },
        ec = String.raw(J());
      function eu(e, t) {
        let r = "ar" === t ? "،" : ",";
        return e
          .replace(/[​-‏‪-‮⁦-⁩؜]/g, "")
          .replace(/\s*\((?:[A-Z]{2,5}(?:\s*\+\s*[A-Z]{2,5})?)\)/g, "")
          .replace(
            RegExp("(".concat(ec, ")[–-](").concat(ec, ")"), "g"),
            "$1 ".concat(es[t], " $2"),
          )
          .replace(/\s\+\s/g, " ".concat(eo[t], " "))
          .replace(
            RegExp("(?<![\\d.,])(\\d{1,2}):(\\d{2})(?![\\d])", "g"),
            (e, r, n) =>
              "ar" === t
                ? "الساعة "
                    .concat(ea(Number(r)))
                    .concat(
                      Number(n) ? " و".concat(ea(Number(n)), " دقيقة") : "",
                    )
                : e,
          )
          .replace(/\s*[—–·]\s*/g, "".concat(r, " "))
          .replace(RegExp(ec, "g"), (e) => el(e, t))
          .replace(/\s+([،,.])/g, "$1")
          .replace(/\s+/g, " ")
          .trim();
      }
      let ed = {
        "15m": {
          ar: "ربع ساعة",
          en: "the fifteen-minute chart",
          fr: "le graphique quinze minutes",
        },
        "1H": {
          ar: "الساعة",
          en: "the one-hour chart",
          fr: "le graphique une heure",
        },
        "4H": {
          ar: "أربع ساعات",
          en: "the four-hour chart",
          fr: "le graphique quatre heures",
        },
        "1D": {
          ar: "اليومي",
          en: "the daily chart",
          fr: "le graphique journalier",
        },
      };
      function ep(e) {
        return "ar" === e
          ? "عذرًا سيدي، تعذّر التحليل الآن. حاول مرة أخرى بعد قليل."
          : "fr" === e
            ? "D\xe9sol\xe9 monsieur, l'analyse n'a pas pu \xeatre faite. R\xe9essayez dans un instant."
            : "Sorry sir, the analysis could not be made right now. Please try again in a moment.";
      }
      function ef(e) {
        return "ar" === e
          ? "أهلًا بك سيدي. ماذا تريد أن أحلّل؟"
          : "fr" === e
            ? "Bonjour, monsieur. Que voulez-vous que j'analyse ?"
            : "Hello, sir. What would you like me to analyze?";
      }
      function em(e) {
        return "ar" === e
          ? "بخير، شكرًا لك سيدي. ماذا تريد أن أحلّل؟"
          : "fr" === e
            ? "Tr\xe8s bien, merci, monsieur. Que voulez-vous que j'analyse ?"
            : "Very well, thank you, sir. What would you like me to analyze?";
      }
      function eh(e) {
        return "ar" === e
          ? "العفو سيدي، في خدمتك."
          : "fr" === e
            ? "Avec plaisir, monsieur."
            : "My pleasure, sir.";
      }
      function eg(e) {
        return "ar" === e
          ? "عذرًا سيدي، لم أفهم طلبك. قل مثلًا: حلّل الذهب على ربع ساعة."
          : "fr" === e
            ? "Pardon, monsieur, je n'ai pas compris. Dites par exemple : analyse l'or en quinze minutes."
            : "Sorry, sir, I didn't catch that. Say, for example: analyze gold on the fifteen-minute chart.";
      }
      function ex(e) {
        return "ar" === e
          ? "انتهى التحليل يا سيدي."
          : "fr" === e
            ? "L'analyse est termin\xe9e, monsieur."
            : "The analysis is done, sir.";
      }
      let ev = ["analyze", "reply", "end"],
        eb = [
          "XAU/USD",
          "EUR/USD",
          "GBP/USD",
          "GBP/JPY",
          "BTC/USD",
          "USTEC",
          "US500",
          "US30",
        ],
        ey = ["15m", "1H", "4H", "1D"],
        ek = ["ar", "en", "fr"];
      function ew(e) {
        let t = (function (e) {
          var t;
          let r = z(e).split(" ").filter(Boolean);
          if (!r.length) return null;
          let n = (e) =>
              G.includes(e) ||
              X.some((t) => H[t].marks.includes(e) || H[t].with.includes(e)),
            a = new Set();
          for (let e of r) {
            let t = n(e)
              ? e
              : e.startsWith("و") && n(e.slice(1))
                ? e.slice(1)
                : null;
            if (!t) return null;
            for (let e of X) H[e].marks.includes(t) && a.add(e);
          }
          return null != (t = X.find((e) => a.has(e))) ? t : null;
        })(e);
        if (!t) return null;
        let r = Z(e);
        if ("goodbye" === t)
          return {
            action: "end",
            pair: null,
            timeframe: null,
            language: r,
            reply:
              "ar" === r
                ? "في أمان الله يا سيدي."
                : "fr" === r
                  ? "Au revoir, monsieur."
                  : "Goodbye, sir.",
          };
        let n = "greeting" === t ? ef(r) : "howAreYou" === t ? em(r) : eh(r);
        return {
          action: "reply",
          pair: null,
          timeframe: null,
          language: r,
          reply: n,
        };
      }
      var eA = r(36869),
        ej = r(64269),
        eN = r(12609),
        e_ = r(39918);
      let eS = (0, u.createServerReference)(
          "7859463ebd7ac76ce46c066976eb0c20eedd4f7118",
          u.callServer,
          void 0,
          u.findSourceMapURL,
          "runAnalysisAction",
        ),
        eL = (0, u.createServerReference)(
          "40dfd35dcfc8a04460b46b13f464e1bea158420787",
          u.callServer,
          void 0,
          u.findSourceMapURL,
          "saveAnalysisAction",
        ),
        eP = (0, u.createServerReference)(
          "607064ea17c9b4640592e3721d201f7f7cc247d4d2",
          u.callServer,
          void 0,
          u.findSourceMapURL,
          "discardActiveSignalAction",
        ),
        eR = (0, u.createServerReference)(
          "400c8c0798fbd780dbd13cad1ef7f4952bfc77cb5b",
          u.callServer,
          void 0,
          u.findSourceMapURL,
          "resolveTradeOutcomeAction",
        ),
        eE = (0, u.createServerReference)(
          "601ef91fad95cef35ff1865ed17b4f6648dd4cf05e",
          u.callServer,
          void 0,
          u.findSourceMapURL,
          "getSignalBreakevenAction",
        ),
        eT = (0, u.createServerReference)(
          "6030fccaf73aba5df4217b3b2f4995f70f23db26c0",
          u.callServer,
          void 0,
          u.findSourceMapURL,
          "getSignalLevelsEditAction",
        ),
        eC = (0, u.createServerReference)(
          "70e07feb3e9fac7702f369229dea956e9fba1447ad",
          u.callServer,
          void 0,
          u.findSourceMapURL,
          "getSignalCancellationAction",
        ),
        eM = (0, u.createServerReference)(
          "40a5b071debea31d21e6eb32f3f27285fb91401ba0",
          u.callServer,
          void 0,
          u.findSourceMapURL,
          "closeTradeAction",
        );
      var eU = r(19217);
      let eI = (0, u.createServerReference)(
        "609758622c6f6654d105aca4a322edb964cf06e0ee",
        u.callServer,
        void 0,
        u.findSourceMapURL,
        "getSetupVersionAction",
      );
      var eO = r(40775),
        ez = r(12395),
        eD = r(20820),
        eF = r(92790),
        eB = r.n(eF),
        eq = r(68926),
        eY = r(2893);
      let eW = {
        "Market conditions changed": "reason.marketChanged",
        "Structure invalidated": "reason.structure",
        "Momentum weakened": "reason.momentum",
        "News risk": "reason.news",
        "Liquidity objective changed": "reason.liquidity",
        "Manual risk intervention": "reason.manual",
        Other: "reason.other",
      };
      function eV(e) {
        var t, r, a;
        let { cancellation: l, onViewDetails: i, onClose: s } = e,
          o = (0, E.kj)(T.Q),
          c = (0, E.Ym)(),
          u = null != (r = l.decimals) ? r : 5,
          d = (e) => (0, ej.$g)(e, u),
          p = (0, eq.xN)(l.cancelledAt, !1, c),
          f = "closed" === l.kind,
          m =
            (null == (t = l.cancellationMessage) ? void 0 : t.trim()) ||
            o(f ? "cancelled.closedDesc" : "cancelled.desc"),
          h = eW[l.cancellationReason]
            ? o(eW[l.cancellationReason])
            : l.cancellationReason;
        return (0, n.jsx)("div", {
          className: eB().overlay,
          onClick: s,
          children: (0, n.jsxs)("section", {
            className: eB().card,
            onClick: (e) => e.stopPropagation(),
            role: "dialog",
            "aria-modal": "true",
            children: [
              (0, n.jsx)("button", {
                type: "button",
                className: eB().close,
                "aria-label": o("close"),
                onClick: s,
                children: (0, n.jsx)(eD.X, { size: 14, strokeWidth: 2.4 }),
              }),
              (0, n.jsx)("div", {
                className: eB().hero,
                children: (0, n.jsx)("div", {
                  className: eB().statusRing,
                  children: (0, n.jsx)("div", {
                    className: f ? eB().stopMark : eB().banMark,
                  }),
                }),
              }),
              (0, n.jsx)("div", {
                className: eB().title,
                children: o(f ? "cancelled.closedTitle" : "cancelled.title"),
              }),
              (0, n.jsx)("div", {
                className: eB().subtitle,
                children: o(f ? "cancelled.closedSub" : "cancelled.sub"),
              }),
              (0, n.jsx)("div", {
                className: eB().desc,
                dir: "auto",
                children: m,
              }),
              (0, n.jsxs)("div", {
                className: eB().plates,
                children: [
                  (0, n.jsxs)("div", {
                    className: (0, ej.cn)(eB().plate, eB().tradeBox),
                    children: [
                      (0, n.jsxs)("div", {
                        className: eB().tradeHead,
                        children: [
                          (0, n.jsx)("span", {
                            className: eB().pair,
                            children: l.pair,
                          }),
                          (0, n.jsx)("span", {
                            className: (0, ej.cn)(
                              eB().side,
                              "BUY" === l.direction ? eB().buy : eB().sell,
                            ),
                            children: o("side.".concat(l.direction)),
                          }),
                        ],
                      }),
                      (0, n.jsxs)("div", {
                        className: eB().row,
                        children: [
                          (0, n.jsx)("span", {
                            children: o("cancelled.entry"),
                          }),
                          (0, n.jsx)("b", { children: d(l.entry) }),
                        ],
                      }),
                      (0, n.jsxs)("div", {
                        className: eB().row,
                        children: [
                          (0, n.jsx)("span", {
                            children: o(
                              f
                                ? "cancelled.closedAt"
                                : "cancelled.cancelledAt",
                            ),
                          }),
                          (0, n.jsx)("b", { children: d(l.cancellationPrice) }),
                        ],
                      }),
                      (0, n.jsxs)("div", {
                        className: eB().row,
                        children: [
                          (0, n.jsx)("span", {
                            children: o(
                              f ? "cancelled.closedBy" : "cancelled.reason",
                            ),
                          }),
                          (0, n.jsx)("b", {
                            dir: "auto",
                            children: f ? "EXUNU" : h,
                          }),
                        ],
                      }),
                    ],
                  }),
                  (0, n.jsxs)("div", {
                    className: (0, ej.cn)(eB().plate, eB().pipsBox),
                    children: [
                      (0, n.jsx)("div", {
                        className: eB().pipsLabel,
                        children: o("cancelled.result"),
                      }),
                      (0, n.jsxs)("div", {
                        className: (0, ej.cn)(
                          eB().pipsValue,
                          f && l.cancellationPips > 0 && eB().pipsUp,
                          f && l.cancellationPips < 0 && eB().pipsDown,
                        ),
                        children: [
                          (0, n.jsx)(eY.T, {
                            children:
                              ((a = l.cancellationPips),
                              ""
                                .concat(a > 0 ? "+" : a < 0 ? "" : "+")
                                .concat(a.toFixed(1))),
                          }),
                          " ",
                          (0, n.jsx)("span", {
                            style: { fontSize: "0.73em" },
                            children: o("pips.unit"),
                          }),
                        ],
                      }),
                    ],
                  }),
                ],
              }),
              (0, n.jsx)("div", { className: eB().stamp, children: p }),
              (0, n.jsx)("button", {
                type: "button",
                className: eB().button,
                onClick: i,
                children: o("cancelled.view"),
              }),
            ],
          }),
        });
      }
      var eH = r(4736),
        eG = r(57993),
        eX = r(72351),
        eZ = r.n(eX);
      function eJ(e) {
        let { onConfirm: t, onClose: r } = e,
          a = (0, E.kj)(T.Q);
        return (0, n.jsx)("div", {
          className: eZ().overlay,
          onClick: r,
          children: (0, n.jsxs)("section", {
            className: eZ().card,
            onClick: (e) => e.stopPropagation(),
            role: "alertdialog",
            "aria-modal": "true",
            children: [
              (0, n.jsx)("button", {
                type: "button",
                className: eZ().close,
                "aria-label": a("close"),
                onClick: r,
                children: (0, n.jsx)(eD.X, { size: 14, strokeWidth: 2.4 }),
              }),
              (0, n.jsx)("div", {
                className: eZ().hero,
                children: (0, n.jsx)("div", {
                  className: eZ().statusRing,
                  children: (0, n.jsxs)("svg", {
                    viewBox: "0 0 24 24",
                    width: "24",
                    height: "24",
                    fill: "none",
                    stroke: "#ffcc00",
                    strokeWidth: "2.1",
                    strokeLinecap: "round",
                    strokeLinejoin: "round",
                    "aria-hidden": !0,
                    children: [
                      (0, n.jsx)("path", { d: "M12 3.4v8" }),
                      (0, n.jsx)("path", { d: "M18.4 6.6a9 9 0 1 1-12.8 0" }),
                    ],
                  }),
                }),
              }),
              (0, n.jsx)("div", {
                className: eZ().title,
                children: a("newAnalysis.title"),
              }),
              (0, n.jsx)("div", {
                className: eZ().subtitle,
                children: a("newAnalysis.subtitle"),
              }),
              (0, n.jsx)("div", {
                className: eZ().desc,
                children: a("newAnalysis.desc"),
              }),
              (0, n.jsxs)("div", {
                className: eZ().actions,
                children: [
                  (0, n.jsx)("button", {
                    type: "button",
                    className: eZ().button,
                    onClick: t,
                    children: a("newAnalysis.confirm"),
                  }),
                  (0, n.jsx)("button", {
                    type: "button",
                    className: eZ().secondary,
                    onClick: r,
                    children: a("newAnalysis.keep"),
                  }),
                ],
              }),
            ],
          }),
        });
      }
      function eQ(e) {
        let { pips: t, busy: r, onConfirm: a, onClose: l } = e,
          i = (0, E.kj)(T.Q),
          s = null == t ? "#ffcc00" : t >= 0 ? "#22c55e" : "#ef4444";
        return (0, n.jsx)("div", {
          className: eZ().overlay,
          onClick: r ? void 0 : l,
          children: (0, n.jsxs)("section", {
            className: eZ().card,
            onClick: (e) => e.stopPropagation(),
            role: "alertdialog",
            "aria-modal": "true",
            children: [
              (0, n.jsx)("button", {
                type: "button",
                className: eZ().close,
                "aria-label": i("close"),
                onClick: l,
                disabled: r,
                children: (0, n.jsx)(eD.X, { size: 14, strokeWidth: 2.4 }),
              }),
              (0, n.jsx)("div", {
                className: eZ().hero,
                children: (0, n.jsx)("div", {
                  className: eZ().statusRing,
                  children: (0, n.jsxs)("svg", {
                    viewBox: "0 0 24 24",
                    width: "24",
                    height: "24",
                    fill: "none",
                    stroke: "#ffcc00",
                    strokeWidth: "2.1",
                    strokeLinecap: "round",
                    strokeLinejoin: "round",
                    "aria-hidden": !0,
                    children: [
                      (0, n.jsx)("path", { d: "M12 3.4v8" }),
                      (0, n.jsx)("path", { d: "M18.4 6.6a9 9 0 1 1-12.8 0" }),
                    ],
                  }),
                }),
              }),
              (0, n.jsx)("div", {
                className: eZ().title,
                children: i("closeTrade.title"),
              }),
              (0, n.jsx)("div", {
                className: eZ().subtitle,
                children:
                  null == t
                    ? i("closeTrade.atMarket")
                    : (0, n.jsxs)(n.Fragment, {
                        children: [
                          i("closeTrade.nowAt"),
                          " ",
                          (0, n.jsx)("span", {
                            style: { color: s },
                            children: i("pips", {
                              pips: ""
                                .concat(t > 0 ? "+" : "")
                                .concat(t.toFixed(1)),
                            }),
                          }),
                        ],
                      }),
              }),
              (0, n.jsx)("div", {
                className: eZ().desc,
                children: i("closeTrade.desc"),
              }),
              (0, n.jsxs)("div", {
                className: eZ().actions,
                children: [
                  (0, n.jsx)("button", {
                    type: "button",
                    className: eZ().button,
                    onClick: a,
                    disabled: r,
                    children: i(
                      r ? "closeTrade.closing" : "closeTrade.confirm",
                    ),
                  }),
                  (0, n.jsx)("button", {
                    type: "button",
                    className: eZ().secondary,
                    onClick: l,
                    disabled: r,
                    children: i("closeTrade.keep"),
                  }),
                ],
              }),
            ],
          }),
        });
      }
      r(15482);
      var e$ = r(29711),
        eK = r(75748);
      let e0 = [150, 210],
        e1 = [150, 220],
        e2 = [90, 160],
        e5 = "exunu:voice-resume";
      function e3(e) {
        var t, r, u, m, v, C, M, D, H, G, X;
        let {
            recent: J,
            userId: Q,
            expiryMinutes: K = 0,
            analysisPaused: ee = !1,
            isAdmin: et = !1,
            aiOnly: er = !1,
            initialDemo: en = null,
            agentTexts: ea = null,
            zoneStyle: el,
            launched: es = [],
          } = e,
          eo = (0, l.useSearchParams)(),
          ec = (0, l.useRouter)(),
          ev = (0, E.kj)(T.Q),
          eb = (0, E.kj)(g),
          ey = (0, E.kj)(eK.X),
          ek = (0, E.Ym)(),
          { selectedPair: eD, setPair: eF, setTimeframe: eB } = (0, A.j_)(),
          eY = (0, A.j_)((e) => e.setAnalysis),
          eW = (0, A.j_)((e) => e.analysis),
          eX = (0, N.y)(),
          eZ = a.useMemo(() => (0, p.OG)(ea), [ea]);
        a.useEffect(() => {
          eX.length && !eX.some((e) => e.symbol === eD) && eF(eX[0].symbol);
        }, [eX, eD, eF]);
        let e3 = er ? "lab" : "live",
          te = "exunu:active-signal:".concat(e3, ":").concat(Q),
          tt = a.useCallback(
            (e) =>
              "exunu:last-analysis:".concat(e3, ":").concat(Q, ":").concat(e),
            [Q, e3],
          ),
          [tr, tn] = a.useState("idle"),
          [ta, tl] = a.useState(null),
          [ti, ts] = a.useState("panel");
        a.useLayoutEffect(() => {
          try {
            if ("1" === eo.get("run")) return;
            let e = eo.get("pair"),
              t = localStorage.getItem(te),
              r = t ? JSON.parse(t) : null;
            if (
              ((null == r ? void 0 : r.result) &&
                e &&
                r.result.symbol !== e &&
                (r = null),
              !(null == r ? void 0 : r.result))
            ) {
              let t = e || localStorage.getItem(A.JM) || "",
                n = t ? localStorage.getItem(tt(t)) : null;
              r = n ? JSON.parse(n) : null;
            }
            if (!(null == r ? void 0 : r.result)) return;
            let n = r.result.direction;
            ts("BUY" === n || "SELL" === n ? "signal" : "wait");
          } catch (e) {}
        }, [te]);
        let [to, tc] = a.useState(0),
          [tu, td] = a.useState(0),
          tp = a.useRef(0);
        tp.current = tu;
        let [tf, tm] = a.useState(null),
          [th, tg] = a.useState(null),
          [tx, tv] = a.useState(() => Date.now());
        a.useEffect(() => {
          let e = setInterval(() => tv(Date.now()), 3e4);
          return () => clearInterval(e);
        }, []);
        let [tb, ty] = a.useState(!1),
          [tk, tw] = a.useState(!1),
          [, tA] = a.useState(J),
          [tj, tN] = a.useState(!1),
          [t_, tS] = a.useState(null),
          [tL, tP] = a.useState(null),
          [tR, tE] = a.useState(null),
          [tT, tC] = a.useState(!1),
          [tM, tU] = a.useState(!1),
          [tI, tO] = a.useState(!1),
          tz = a.useRef(!1),
          tD = a.useRef(!1),
          [tF, tB] = a.useState(!1),
          tq = a.useRef(!1),
          tY = (function (e, t) {
            let [r, n] = a.useState(t);
            return (
              a.useEffect(() => {
                if (!e) return;
                let t = !0,
                  r = setInterval(async () => {
                    try {
                      let e = await d();
                      t && e.ok && n(e.state);
                    } catch (e) {}
                  }, 6e3);
                return () => {
                  ((t = !1), clearInterval(r));
                };
              }, [e]),
              e ? r : null
            );
          })(et, en),
          tW = !!(et && (null == tY ? void 0 : tY.enabled)),
          tV = a.useMemo(() => (tW && tY ? (0, c.tG)(tY) : null), [tW, tY]),
          tH =
            tW && null != (m = null == tY ? void 0 : tY.signalAtTime)
              ? m
              : void 0,
          tG = tW && !tV,
          tX = a.useRef(tG);
        tX.current = tG;
        let tZ = a.useRef(!1),
          tJ = a.useRef(null),
          [tQ, t$] = a.useState(null),
          [tK, t0] = a.useState([]),
          t1 = a.useRef(0),
          t2 = a.useRef(null),
          [t5, t3] = a.useState("loading"),
          t4 = a.useCallback((e) => {
            let t = ++t1.current;
            (t3("loading" === e ? "loading" : "panel"),
              tn("preparing"),
              setTimeout(() => {
                t === t1.current && tn((t) => ("preparing" === t ? e : t));
              }, 900));
          }, []),
          [t6, t8] = a.useState("15m"),
          t9 = a.useCallback(
            (e) => {
              e !== t6 &&
                (t8(e), eB(e), ("idle" === tr || "result" === tr) && t4(tr));
            },
            [t6, tr, eB, t4],
          ),
          t7 = "exunu:launched-shown:".concat(Q);
        a.useEffect(() => {
          try {
            var e, t;
            let r = eo.get("pair"),
              n =
                r || "1" === eo.get("run")
                  ? null
                  : (() => {
                      if (er || !es.length) return null;
                      try {
                        var e, t;
                        let r = new Set(
                            JSON.parse(localStorage.getItem(t7) || "[]"),
                          ),
                          n = localStorage.getItem(te),
                          a = n ? JSON.parse(n).result : void 0,
                          l =
                            a &&
                            ("BUY" === a.direction || "SELL" === a.direction)
                              ? a.symbol
                              : null,
                          i = (function (e, t, r) {
                            var n, a;
                            let l = e.filter((e) => !t.has(e.ruleId));
                            return null != (a = l.find((e) => e.open))
                              ? a
                              : r
                                ? null
                                : null != (n = l[0])
                                  ? n
                                  : null;
                          })(es, r, l),
                          s = i && j.eS[i.pair] ? i : null,
                          o =
                            null !=
                            (t =
                              null != (e = null == s ? void 0 : s.pair)
                                ? e
                                : localStorage.getItem(A.JM))
                              ? t
                              : eD;
                        for (let e of es) e.pair === o && r.add(e.ruleId);
                        return (
                          localStorage.setItem(
                            t7,
                            JSON.stringify([...r].slice(-50)),
                          ),
                          s
                        );
                      } catch (e) {
                        return null;
                      }
                    })(),
              a = r || (null == n ? void 0 : n.pair) || null;
            if (a && j.eS[a]) a !== eD && eF(a);
            else {
              let e = localStorage.getItem(A.JM);
              e && j.eS[e] && e !== eD && eF(e);
            }
            let l = "1" === eo.get("run") ? null : localStorage.getItem(te),
              i = l ? JSON.parse(l) : null;
            if ((null == i ? void 0 : i.result) && (0, eU.mG)(i.result)) {
              localStorage.removeItem(te);
              try {
                localStorage.removeItem(tt(i.result.symbol));
              } catch (e) {}
              i = null;
            }
            if (
              ("1" === eo.get("run") ||
              ((null == i ? void 0 : i.result) && a && i.result.symbol !== a)
                ? localStorage.removeItem(te)
                : (null == i ? void 0 : i.result) &&
                  (rs(i.result),
                  ty(!!i.saved),
                  tg(null != (e = i.at) ? e : null),
                  tn("result")),
              "1" !== eo.get("run") &&
                !(
                  (null == i ? void 0 : i.result) &&
                  (!a || i.result.symbol === a)
                ))
            ) {
              let e = a || localStorage.getItem(A.JM) || eD,
                r = e ? localStorage.getItem(tt(e)) : null,
                n = r ? JSON.parse(r) : null;
              if ((null == n ? void 0 : n.result) && (0, eU.mG)(n.result))
                localStorage.removeItem(tt(n.result.symbol));
              else if (
                (null == n ? void 0 : n.result) &&
                n.result.symbol === e
              ) {
                (rs(n.result), ty(!1), tg(null != (t = n.at) ? t : null));
                let e = n.result.timeframe;
                (e && e !== t6 && (t8(e), eB(e)), tn("result"));
              }
            }
          } catch (e) {}
          tN(!0);
        }, [te]);
        let re = a.useCallback(
            (e, t) => {
              try {
                if (e && e.id.startsWith("demo-")) return;
                if (e) {
                  let r = Date.now();
                  (localStorage.setItem(
                    te,
                    JSON.stringify({
                      result: e,
                      pair: e.symbol,
                      saved: t,
                      at: r,
                    }),
                  ),
                    localStorage.setItem(
                      tt(e.symbol),
                      JSON.stringify({ result: e, at: r }),
                    ));
                } else localStorage.removeItem(te);
              } catch (e) {}
            },
            [te, tt],
          ),
          rt = a.useCallback(
            (e) => {
              if (e !== eD) {
                eF(e);
                try {
                  let t = new URL(window.location.href);
                  (t.searchParams.set("pair", e),
                    t.searchParams.delete("run"),
                    window.location.assign(t.toString()));
                } catch (e) {}
              }
            },
            [eD, eF],
          ),
          rr = a.useRef(!1),
          rn = a.useRef(null),
          [ra, rl] = a.useState(!1),
          ri = a.useRef(null),
          rs = a.useCallback((e) => {
            ((ri.current = e), tl(e));
          }, []),
          ro = a.useCallback(
            (e) => {
              var t, r, n, a, l, i, s;
              if (e !== t1.current) return;
              let o = rn.current;
              if (!rr.current || !o) return;
              rn.current = null;
              let c =
                ((r = ri.current),
                (n = null != (t = tJ.current) ? t : 0),
                r && r.symbol === o.symbol && n > 0
                  ? {
                      ...o,
                      liquidityTargets: (function (e) {
                        let { prev: t, next: r, price: n } = e;
                        if (!t.length) return r;
                        let a = Math.max(4e-4 * Math.abs(n), Number.EPSILON),
                          l = [...r],
                          i = { buy: 0, sell: 0 };
                        for (let e of [...t].sort(
                          (e, t) =>
                            Math.abs(e.price - n) - Math.abs(t.price - n),
                        ))
                          !(
                            "swept" === e.state ||
                            ("buy" === e.side ? n > e.price : n < e.price) ||
                            l.some(
                              (t) =>
                                e.side === t.side &&
                                Math.abs(e.price - t.price) <= a,
                            )
                          ) &&
                            (i[e.side] >= 4 ||
                              ((i[e.side] += 1),
                              l.push({ ...e, primary: !1 })));
                        return l;
                      })({
                        prev: null != (a = r.liquidityTargets) ? a : [],
                        next: null != (l = o.liquidityTargets) ? l : [],
                        price: n,
                      }),
                      zones: (function (e) {
                        let { prev: t, next: r, price: n } = e;
                        if (!t.length) return r;
                        let a = Math.max(4e-4 * Math.abs(n), Number.EPSILON),
                          l = [...r],
                          i = 0;
                        for (let e of t)
                          !(
                            ("bull" === e.bias ? n < e.bottom : n > e.top) ||
                            l.some(
                              (t) =>
                                e.type === t.type &&
                                Math.abs(e.top - t.top) <= a &&
                                Math.abs(e.bottom - t.bottom) <= a,
                            )
                          ) &&
                            (i >= 4 || ((i += 1), l.push(e)));
                        return l;
                      })({
                        prev: null != (i = r.zones) ? i : [],
                        next: null != (s = o.zones) ? s : [],
                        price: n,
                      }),
                    }
                  : o);
              (rs(c), tg(Date.now()), rl(!0), tn("result"), re(c, !1));
            },
            [re, rs],
          ),
          rc = a.useRef([]),
          [ru, rd] = a.useState([]),
          [rp, rf] = a.useState(0),
          rm = a.useRef(null),
          [rh, rg] = a.useState(null),
          [rx, rv] = a.useState(null),
          [rb, ry] = a.useState(null),
          rk = a.useRef(null),
          rw = a.useCallback((e) => {
            rk.current = e;
          }, []),
          [rA, rj] = a.useState(f.C3),
          rN = a.useRef(0),
          r_ = a.useRef(null),
          rS = a.useCallback((e) => {
            let t = r_.current;
            t && t.id === e && t.resolve();
          }, []),
          rL = a.useRef(t6);
        ((rL.current = t6), a.useEffect(() => tm(null), [t6, eD]));
        let rP = a.useMemo(() => (0, p.vZ)(ru).ordered.slice(0, rp), [ru, rp]);
        (a.useEffect(() => {
          var e, t;
          let r;
          if ("loading" !== tr) {
            (eY({ active: !1 }), rv(null), ry(null));
            return;
          }
          let n = (0, p.vZ)(rc.current),
            a = n.synthetic,
            l = a && !er,
            i = a ? eZ.map((e, t) => ({ agentIdx: t })) : n.events,
            s = (e, t) => {
              var r, n;
              return (
                "en" !== ek &&
                (null == (r = eZ[e]) ? void 0 : r[t]) ===
                  (null ==
                  (n = p.Nl.find((t) => {
                    var r;
                    return t.id === (null == (r = eZ[e]) ? void 0 : r.id);
                  }))
                    ? void 0
                    : n[t])
              );
            },
            o = eZ.map((e, t) =>
              s(t, "searchingPool")
                ? ey("searching.".concat(e.id))
                : (0, p._Z)(e.searchingPool) || e.searching,
            ),
            c = eZ.map((e, t) =>
              s(t, "emptyPool")
                ? ey("empty.".concat(e.id))
                : (0, p._Z)(e.emptyPool),
            ),
            u = {};
          i.forEach((e) => {
            var t;
            return (u[e.agentIdx] = (null != (t = u[e.agentIdx]) ? t : 0) + 1);
          });
          let d = {},
            m = {},
            v = 0,
            A = !1;
          for (let e of (rf(0),
          rv(b),
          rj(f.C3),
          ry(null),
          ["/bull.svg", "/bear.svg"]))
            new Image().src = e;
          (t0([...new Set(i.map((e) => e.agentIdx))]),
            tm(null),
            eY({
              active: !0,
              agentIdx:
                null != (t = null == (e = i[0]) ? void 0 : e.agentIdx) ? t : 0,
              progress: 0,
              agentProgress: 0,
              detail: "",
              scanning: !0,
            }));
          let N = (e, t) => e + Math.random() * (t - e),
            S = (e) =>
              new Promise((t) => {
                r = setTimeout(t, e);
              }),
            L = (e, t, r, n, a, l) =>
              new Promise((i) => {
                var s;
                let o = ++rN.current,
                  c = () => {
                    var e;
                    ((null == (e = r_.current) ? void 0 : e.id) === o &&
                      (r_.current = null),
                      clearTimeout(u),
                      i());
                  },
                  u = setTimeout(c, k.bm);
                r_.current = { id: o, resolve: c };
                let d = null != (s = eZ[e]) ? s : eZ[0];
                ry({
                  id: o,
                  agent: d.id,
                  orb: d.key,
                  name: (0, w.Lp)(d, ek),
                  accent: d.accent.bright,
                  at: t,
                  drag: r,
                  doing: n,
                  pace: a,
                  dur: l,
                });
              }),
            P = async (e, t, r) => {
              for (let n of t) {
                if (A) return;
                let t = (function (e) {
                  var t;
                  let r =
                      arguments.length > 1 && void 0 !== arguments[1]
                        ? arguments[1]
                        : "en",
                    n = (e, t) =>
                      (0, h.Tl)(g, r, e, null == t ? void 0 : { name: t }),
                    a = (e) =>
                      "en" === r
                        ? e
                        : "entry" === e.toLowerCase()
                          ? n("cursor.obj.entry")
                          : "breaker" === e
                            ? n("cursor.obj.breaker")
                            : e,
                    l = null != (t = e.label.trim().split(/\s+/)[0]) ? t : "";
                  switch (e.layer) {
                    case "markers":
                      return n("cursor.mark", l.toUpperCase());
                    case "levels": {
                      let t = /^plan\s+(\S+)/i.exec(e.label);
                      return n("cursor.place", a(t ? t[1] : l));
                    }
                    case "zones": {
                      let e = l.toLowerCase();
                      return n(
                        "cursor.draw",
                        a(
                          "orderblock" === e
                            ? "OB"
                            : "fvg" === e
                              ? "FVG"
                              : "breaker" === e
                                ? "breaker"
                                : l,
                        ),
                      );
                    }
                    case "range":
                      return n("cursor.range");
                    default:
                      return n("cursor.draw", l);
                  }
                })(n, ek);
                if (
                  (await L(e, n.at, !1, t, 0.8),
                  A || (r(n), n.to && (await L(e, n.to, !0, t, 0.8), A)))
                )
                  return;
                await S(N(...e2));
              }
            },
            R = async (e, t) => {
              var r, n, a, l;
              let i = (e) => {
                  var r;
                  return null == (r = t.levels.find((t) => t.kind === e))
                    ? void 0
                    : r.price;
                },
                s = i("entry"),
                o = null != (n = i("sl")) ? n : i("be"),
                c = i("tp1"),
                u = i("tp2"),
                d = tp.current,
                p =
                  (null !=
                  (a = null == (r = j.Uf[rL.current]) ? void 0 : r.minutes)
                    ? a
                    : 15) * 60;
              if (
                null == s ||
                null == o ||
                null == c ||
                !(d > 0) ||
                !t.plannedOnly
              )
                return !1;
              let f = (0, _.B4)({
                entry: s,
                stop: o,
                tp1: c,
                tp2: u,
                pending: t.plannedOnly,
                lastTime: d,
                lastClose: null != (l = tJ.current) ? l : void 0,
                iv: p,
              });
              if (!f) return !1;
              let m = (e) => tm({ shape: f, draw: e }),
                h = (e, t) => ({ price: e, time: t }),
                g = eb("cursor.place", {
                  name: "en" === ek ? "entry" : eb("cursor.obj.entry"),
                }),
                x = eb("cursor.draw", { name: "SL" }),
                v = eb("cursor.draw", { name: "TP" }),
                b = eb("cursor.path");
              if (
                (m({ stage: -1, at: 0, dur: 0 }),
                await S(620),
                A ||
                  (await L(e, h(s, f.left), !1, g, 0.8), A) ||
                  (m({ stage: 0, at: performance.now(), dur: 650 }),
                  await L(e, h(s, f.right), !0, g, void 0, 650),
                  A) ||
                  (await L(e, h(s, f.mid), !1, x, 0.8), A) ||
                  (m({ stage: 1, at: performance.now(), dur: 760 }),
                  await L(e, h(f.stop, f.mid), !0, x, void 0, 760),
                  A) ||
                  (await L(e, h(s, f.mid), !1, v, 0.8), A) ||
                  (m({ stage: 2, at: performance.now(), dur: 960 }),
                  await L(e, h(f.far, f.mid), !0, v, void 0, 960),
                  A))
              )
                return !0;
              let y = f.path,
                k = f.right - f.left || 1,
                w = [f.stop, f.far, ...y.map((e) => e.price)],
                P = Math.max(...w) - Math.min(...w) || 1,
                R = y
                  .slice(1)
                  .map((e, t) =>
                    Math.hypot(
                      (e.time - y[t].time) / k,
                      (1.4 * (e.price - y[t].price)) / P,
                    ),
                  ),
                E = R.reduce((e, t) => e + t, 0) || 1;
              if ((await L(e, h(y[0].price, y[0].time), !1, b, 0.8), A))
                return !0;
              for (let t = 0; t < y.length - 1; t++) {
                let r = Math.round(
                  Math.min(720, Math.max(170, (2700 * R[t]) / E)),
                );
                if (
                  (m({ stage: 3, leg: t, at: performance.now(), dur: r }),
                  await L(
                    e,
                    h(y[t + 1].price, y[t + 1].time),
                    !0,
                    b,
                    void 0,
                    r,
                  ),
                  A)
                )
                  return !0;
              }
              return (m({ stage: 4, at: 0, dur: 0 }), await S(N(...e2)), !0);
            },
            E = async (e, t) => {
              var r, n, a, l, i;
              let s = rk.current,
                o = s ? (0, f.Tj)(s) : null,
                c = [];
              if (o && 0 === e)
                for (let e of o.liquidity) {
                  let t = e.equal
                    ? "buy" === e.side
                      ? "EQH"
                      : "EQL"
                    : "buy" === e.side
                      ? "BSL"
                      : "SSL";
                  c.push({
                    family: "liquidity",
                    at: {
                      price: e.price,
                      time: e.fromTime,
                      x: "inview",
                      until:
                        null != (n = null == (r = e.sweep) ? void 0 : r.time)
                          ? n
                          : null,
                    },
                    doing: e.sweep
                      ? eb("cursor.markSweep", { name: t })
                      : eb("cursor.draw", { name: t }),
                  });
                }
              else if (o && 1 === e)
                for (let e of o.structure)
                  c.push({
                    family: "structure",
                    at: {
                      price: e.price,
                      time: e.fromTime,
                      x: "inview",
                      until: e.toTime,
                    },
                    doing: eb("cursor.mark", {
                      name:
                        "ind" === e.type
                          ? "IND"
                          : "choch" === e.kind
                            ? "CHOCH"
                            : "BOS",
                    }),
                  });
              else if (o && 2 === e)
                for (let e of o.zones)
                  c.push({
                    family: "zones",
                    at: {
                      price: Math.max(e.top, e.bottom),
                      time: e.fromTime,
                      x: "inview",
                    },
                    doing: eb("cursor.draw", {
                      name:
                        "ob+fvg" === e.kind
                          ? "OB + FVG"
                          : "ob" === e.kind
                            ? "OB"
                            : "FVG",
                    }),
                  });
              for (let t of c) {
                if (A || (await L(e, t.at, !1, t.doing, 0.8), A)) return;
                (rj((e) => ({ ...e, [t.family]: e[t.family] + 1 })),
                  await S(N(...e2)));
              }
              if (!A) {
                if (2 === e && t) {
                  let r = t.zones.find((e) => e.primary);
                  if (r) {
                    let n = Math.max(r.top, r.bottom);
                    if (
                      (await L(
                        e,
                        null != r.time
                          ? { price: n, time: r.time, x: "inview" }
                          : { price: n, x: "last" },
                        !1,
                        eb("cursor.entryZone"),
                        0.8,
                      ),
                      A)
                    )
                      return;
                    rv((e) => ({
                      ...(null != e ? e : b),
                      zones: t.zones.length,
                    }));
                  }
                }
                if (3 === e) {
                  let r = null != (l = null == s ? void 0 : s.range) ? l : null,
                    n = r
                      ? (0, f.Qe)(r, 0.5)
                      : null !=
                          (i =
                            null == t || null == (a = t.range)
                              ? void 0
                              : a.equilibrium)
                        ? i
                        : null;
                  null != n &&
                    (await L(
                      e,
                      { price: n, x: "last" },
                      !1,
                      eb("cursor.leg"),
                      0.8,
                    ));
                }
              }
            };
          return (
            (async () => {
              await S(100);
              for (let j = 0; j < i.length; j++) {
                var e, t, r, n, f, h, g, k;
                if (A) return;
                let _ = i[j],
                  T = _.agentIdx;
                (eY({
                  agentIdx: T,
                  progress: Math.round((j / i.length) * 100),
                  agentProgress: Math.round(
                    ((null != (e = d[T]) ? e : 0) / (u[T] || 1)) * 100,
                  ),
                  detail: null != (t = o[T]) ? t : ev("agent.scanning"),
                  scanning: !0,
                }),
                  ry((e) => {
                    var t;
                    let r = null != (t = eZ[T]) ? t : eZ[0];
                    return e && e.agent !== r.id
                      ? {
                          ...e,
                          id: ++rN.current,
                          agent: r.id,
                          orb: r.key,
                          name: (0, w.Lp)(r, ek),
                          accent: r.accent.bright,
                          drag: !0,
                          doing: eb("cursor.scanning"),
                        }
                      : e;
                  }),
                  await S(N(...e0)));
                let C = !l || T >= 2;
                if (l && T <= 2 && !rk.current) {
                  let e = Date.now();
                  for (; !rk.current && Date.now() - e < 2500;) {
                    if (A) return;
                    await S(100);
                  }
                }
                if (C && !rm.current && !tX.current) {
                  let e = Date.now(),
                    t = 0;
                  for (; !rm.current && Date.now() - e < 9e4;) {
                    if (
                      A ||
                      ((t += 1) % 4 == 0 &&
                        eY({
                          detail:
                            (s(T, "searchingPool")
                              ? o[T]
                              : (0, p._Z)(eZ[T].searchingPool)) ||
                            o[T] ||
                            ev("agent.scanning"),
                          scanning: !0,
                        }),
                      await L(
                        T,
                        { price: 0, x: "roam", seed: 7919 * t + T },
                        !1,
                        eb("cursor.scanning"),
                      ),
                      A)
                    )
                      return;
                    await S(520 + N(0, 400));
                  }
                }
                if (A) return;
                let M =
                    a &&
                    null !=
                      (r = (0, p.zg)(e7(rm.current, er), tJ.current, ek)[T])
                      ? r
                      : null,
                  U =
                    l &&
                    null !=
                      (f = (0, p.Dz)(
                        rk.current,
                        tJ.current,
                        rm.current &&
                          null !=
                            (n = y(rm.current, rL.current).zones.find(
                              (e) => e.primary,
                            ))
                          ? n
                          : null,
                        ek,
                      )[T])
                      ? f
                      : null,
                  I = null != U ? U : M,
                  O = _.drawing
                    ? (0, p.gS)(_.drawing, tJ.current, ea, ek)
                    : (null != (h = null != I ? I : c[T]) ? h : "") ||
                      ev("agent.nothing"),
                  z = Date.now();
                if (
                  (eY({
                    agentIdx: T,
                    progress: Math.round(((j + 1) / i.length) * 100),
                    agentProgress: Math.round(
                      (((null != (g = d[T]) ? g : 0) + 1) / (u[T] || 1)) * 100,
                    ),
                    detail: O,
                    scanning: !1,
                  }),
                  _.drawing &&
                    (await P(
                      T,
                      [
                        (function (e, t) {
                          let r = {
                            agentIdx: t,
                            layer: "levels",
                            label: e.kind,
                          };
                          switch (e.kind) {
                            case "hline":
                              return {
                                ...r,
                                at:
                                  null != e.from
                                    ? { price: e.price, time: e.from }
                                    : { price: e.price, x: "last" },
                              };
                            case "line":
                            case "labelLine":
                            case "rect":
                            case "circle":
                              return {
                                ...r,
                                at: { price: e.a.price, time: e.a.time },
                                to: { price: e.b.price, time: e.b.time },
                              };
                            case "pd":
                              return {
                                ...r,
                                at: { price: e.high, time: e.from },
                                to: { price: e.low, time: e.to },
                              };
                            case "rr":
                              return {
                                ...r,
                                at: { price: e.entry, time: e.from },
                                to: { price: e.target, time: e.to },
                              };
                            case "arrow": {
                              let t = e.points[0],
                                n = e.points[e.points.length - 1];
                              if (!t)
                                return { ...r, at: { price: 0, x: "last" } };
                              return {
                                ...r,
                                at: { price: t.price, time: t.time },
                                to:
                                  n && n !== t
                                    ? { price: n.price, time: n.time }
                                    : void 0,
                              };
                            }
                            case "mark":
                            case "text":
                            case "note":
                              return {
                                ...r,
                                at: { price: e.at.price, time: e.at.time },
                              };
                            default:
                              return { ...r, at: { price: 0, x: "last" } };
                          }
                        })(_.drawing, T),
                      ],
                      () => {
                        rf((v += 1));
                      },
                    ),
                    A))
                )
                  return;
                if (!m[T] && (rm.current || (l && T <= 1))) {
                  m[T] = !0;
                  let e = e7(rm.current, er),
                    t = e ? y(e, rL.current) : null;
                  if (
                    (l && T <= 3
                      ? await E(T, t)
                      : t &&
                        ((T === x.levels && (await R(T, t))) ||
                          (await P(
                            T,
                            (function (e, t) {
                              switch (t) {
                                case x.liquidity:
                                  return e.liquidity.map((e) => ({
                                    agentIdx: t,
                                    layer: "liquidity",
                                    at: {
                                      price: e.price,
                                      time: e.time,
                                      x: "wick",
                                      side: e.side,
                                    },
                                    label: ""
                                      .concat(e.label, " ")
                                      .concat(e.price),
                                  }));
                                case x.markers:
                                  return e.markers.map((e) => {
                                    let r =
                                      ("mss" === e.kind || "bos" === e.kind) &&
                                      null != e.fromTime &&
                                      e.fromTime !== e.time;
                                    return {
                                      agentIdx: t,
                                      layer: "markers",
                                      at: {
                                        price: e.price,
                                        time: r ? e.fromTime : e.time,
                                      },
                                      to: r
                                        ? { price: e.price, time: e.time }
                                        : void 0,
                                      label: ""
                                        .concat(e.kind.toUpperCase(), " ")
                                        .concat(e.price),
                                    };
                                  });
                                case x.zones:
                                  return e.zones.map((e) => {
                                    let r = Math.max(e.top, e.bottom),
                                      n = Math.min(e.top, e.bottom);
                                    return {
                                      agentIdx: t,
                                      layer: "zones",
                                      at:
                                        null != e.time
                                          ? { price: r, time: e.time }
                                          : { price: r, x: "last" },
                                      to: { price: n, x: "last" },
                                      label: ""
                                        .concat(e.type, " ")
                                        .concat(n, "–")
                                        .concat(r),
                                    };
                                  });
                                case x.range:
                                  return e.range
                                    ? [
                                        {
                                          agentIdx: t,
                                          layer: "range",
                                          at:
                                            null != e.range.from
                                              ? {
                                                  price: e.range.high,
                                                  time: e.range.from,
                                                }
                                              : {
                                                  price: e.range.high,
                                                  x: "last",
                                                },
                                          to:
                                            null != e.range.from
                                              ? {
                                                  price: e.range.low,
                                                  time: e.range.from,
                                                }
                                              : {
                                                  price: e.range.low,
                                                  x: "last",
                                                },
                                          label: "range "
                                            .concat(e.range.low, "–")
                                            .concat(e.range.high),
                                        },
                                      ]
                                    : [];
                                case x.levels:
                                  return e.levels.map((e) => ({
                                    agentIdx: t,
                                    layer: "levels",
                                    at: { price: e.price, x: "right" },
                                    label: ""
                                      .concat(e.label, " ")
                                      .concat(e.price),
                                  }));
                                default:
                                  return [];
                              }
                            })(t, T),
                            (e) =>
                              rv((t) => {
                                var r, n;
                                return (
                                  (r = null != t ? t : b),
                                  (n = e.layer),
                                  { ...r, [n]: r[n] + 1 }
                                );
                              }),
                          ))),
                    A)
                  )
                    return;
                  t &&
                    rv((e) =>
                      (function (e, t, r) {
                        let n = {
                            liquidity: e.liquidity.length,
                            markers: e.markers.length,
                            zones: e.zones.length,
                            range: +!!e.range,
                            levels: e.levels.length,
                          },
                          a = { ...t };
                        for (let e of Object.keys(n))
                          x[e] <= r && (a[e] = Math.max(a[e], n[e]));
                        return a;
                      })(t, null != e ? e : b, T),
                    );
                }
                if (A) return;
                d[T] = (null != (k = d[T]) ? k : 0) + 1;
                let D = 9 * O.length + 180 - (Date.now() - z);
                await S(Math.max(N(...e1), D));
              }
              if (!A) {
                if (((rr.current = !0), ry(null), tX.current)) {
                  (eY({
                    active: !1,
                    agentIdx: 0,
                    progress: 100,
                    agentProgress: 100,
                    detail: "",
                    scanning: !1,
                  }),
                    tn("idle"));
                  return;
                }
                ro(t1.current);
              }
            })(),
            () => {
              ((A = !0),
                r && clearTimeout(r),
                (r_.current = null),
                eY({ active: !1 }),
                ry(null));
            }
          );
        }, [tr]),
          a.useEffect(() => {
            let e = !0,
              t = tW ? "demo" : "level";
            return (
              (async () => {
                try {
                  let r = await fetch(
                    "/api/chart-plan?pair="
                      .concat(encodeURIComponent(eD), "&timeframe=")
                      .concat(encodeURIComponent(t6), "&scope=")
                      .concat(t),
                    { cache: "no-store" },
                  );
                  if (!r.ok) return;
                  let n = await r.json();
                  e &&
                    Array.isArray(n.drawings) &&
                    ((rc.current = n.drawings), rd(n.drawings));
                } catch (e) {}
              })(),
              () => {
                e = !1;
              }
            );
          }, [eD, t6, tW]));
        let rR = a.useCallback(
          async (e, t) => {
            var r, n, a;
            if (ee) return void o.toast.error(ev("toast.paused"));
            let l = "string" == typeof e ? e : eD,
              i = "string" == typeof t ? t : t6,
              s = ++t1.current;
            (tn("loading"),
              rj(f.C3),
              window.matchMedia("(min-width: 1280px)").matches ||
                null == (n = nt.current) ||
                null == (r = n.closest("main")) ||
                r.scrollTo({ top: 0, behavior: "smooth" }),
              ty(!1),
              rs(null),
              (rr.current = !1),
              (rn.current = null),
              (rm.current = null),
              rg(null));
            try {
              if (tW && tV) {
                ((rn.current = tV), (rm.current = tV), rg(tV), ro(s));
                return;
              }
              if (tG) return;
              let e =
                  t2.current && t2.current.symbol === l
                    ? t2.current.plan
                    : null,
                t = await eS(l, i, e, er ? { aiOnly: !0 } : null);
              if (s !== t1.current) return;
              if (!t.ok || !t.result) {
                (o.toast.error(null != (a = t.error) ? a : ev("toast.failed")),
                  tn("idle"));
                return;
              }
              ((rn.current = t.result),
                (rm.current = t.result),
                rg(t.result),
                ro(s));
            } catch (e) {
              if (s !== t1.current) return;
              (o.toast.error(
                e instanceof Error ? e.message : ev("toast.failed"),
              ),
                tn("idle"));
            }
          },
          [eD, t6, ro, ee, tW, tV, tG, er, rs, ev],
        );
        a.useEffect(() => {
          if (!tj || tZ.current) return;
          let e = eo.get("pair"),
            t = e && j.eS[e] ? e : void 0;
          "1" === eo.get("run")
            ? ((tZ.current = !0), t && eF(t), rR(null != t ? t : eD, t6))
            : t && "idle" === tr && eF(t);
        }, [tj]);
        let rE = et && !er,
          rT = a.useRef(!1),
          rC = a.useRef(ek),
          rM = a.useRef(""),
          rU = a.useRef(""),
          rI = (e) => ((rU.current = e), rD.say(e)),
          rO = (e, t) => {
            if (ee) {
              (rD.setStep("done"),
                rI(ep(rC.current)),
                o.toast.error(ev("toast.paused")));
              return;
            }
            (t !== t6 && (t8(t), eB(t)),
              rI(
                (function (e, t, r) {
                  var n, a;
                  let l =
                    null != (a = null == (n = ed[t]) ? void 0 : n[r]) ? a : t;
                  return "ar" === r
                    ? "حاضر سيدي، أحلّل "
                        .concat($(e, "ar"), " على ")
                        .concat(l, ".")
                    : "fr" === r
                      ? "Tout de suite, monsieur : j'analyse "
                          .concat($(e, "fr"), " sur ")
                          .concat(l, ".")
                      : "Right away, sir: "
                          .concat($(e, "en"), " on ")
                          .concat(l, ".");
                })(e, t, rC.current),
              ),
              rR(e, t),
              (rT.current = !0));
          },
          rz = (e, t, r) => {
            let n = t.language;
            if (((rC.current = n), "analyze" !== t.action)) {
              var a;
              return void rI(
                ((a = t.reply || eg(n)),
                eu(
                  "ar" === n
                    ? a.replace(/\bEXUNU\b/gi, "إكزونو")
                    : a.replace(/\bEXUNU\b/g, "Exunu"),
                  n,
                )),
              ).then(() => {
                if ("end" === t.action) return void rD.close();
                rD.listenAgain(
                  r ? { windowMs: e6, closeWhenSilent: !1 } : void 0,
                );
              });
            }
            rM.current = e;
            let l = t.pair && eX.some((e) => e.symbol === t.pair) ? t.pair : eD,
              i = t.timeframe && S.GW.includes(t.timeframe) ? t.timeframe : t6;
            if (l !== eD) {
              try {
                sessionStorage.setItem(
                  e5,
                  JSON.stringify({
                    heard: e,
                    pair: l,
                    tf: i,
                    lang: n,
                    at: Date.now(),
                  }),
                );
              } catch (e) {}
              rt(l);
              return;
            }
            rO(l, i);
          },
          rD = (function (e) {
            let { onRequest: t, onProblem: r } = e,
              [n, l] = a.useState(!1),
              [i, s] = a.useState("listening"),
              [o, c] = a.useState(""),
              [u, d] = a.useState("idle"),
              [p, f] = a.useState(!1),
              m = a.useRef(!1),
              h = a.useRef("listening"),
              g = a.useRef(null),
              x = a.useRef(0),
              v = a.useRef(new AbortController()),
              b = a.useRef(Promise.resolve()),
              y = a.useRef(0),
              k = a.useRef(!1),
              w = a.useRef(null),
              A = a.useRef(null),
              j = a.useRef(null),
              N = a.useRef(null),
              _ = a.useRef(null),
              S = a.useRef(null),
              L = a.useRef(null),
              P = a.useRef(0),
              R = a.useCallback(() => P.current, []),
              E = a.useRef(t);
            E.current = t;
            let T = a.useRef(r);
            ((T.current = r),
              a.useEffect(() => {
                var e;
                f(
                  !!(window.AudioContext || window.webkitAudioContext) &&
                    !!(null == (e = navigator.mediaDevices)
                      ? void 0
                      : e.getUserMedia) &&
                    "undefined" != typeof MediaRecorder,
                );
              }, []));
            let C = () =>
                "listening" === h.current
                  ? "listening"
                  : "done" === h.current
                    ? "idle"
                    : "thinking",
              M = a.useCallback((e) => {
                ((h.current = e), s(e), 0 === y.current && d(C()));
              }, []),
              U = a.useCallback(() => {
                let e = w.current;
                if (!e) {
                  var t;
                  let r =
                    null != (t = window.AudioContext)
                      ? t
                      : window.webkitAudioContext;
                  if (!r) return null;
                  let n = (e = new r()).createAnalyser();
                  ((n.fftSize = 1024),
                    n.connect(e.destination),
                    (w.current = e),
                    (A.current = n));
                }
                return (
                  "suspended" === e.state && e.resume().catch(() => {}),
                  e
                );
              }, []),
              I = a.useCallback(() => {
                let e = j.current;
                if (
                  ((j.current = null),
                  N.current === (null == e ? void 0 : e.analyser) &&
                    (N.current = null),
                  e)
                ) {
                  try {
                    e.source.disconnect();
                  } catch (e) {}
                  e.stream.getTracks().forEach((e) => e.stop());
                }
              }, []),
              z = a.useCallback(() => {
                let e = L.current;
                if (((L.current = null), e)) {
                  ((e.recorder.ondataavailable = null),
                    (e.recorder.onstop = null));
                  try {
                    "inactive" !== e.recorder.state && e.recorder.stop();
                  } catch (e) {}
                }
              }, []),
              D = a.useCallback(
                async (e) => {
                  var t, r;
                  if (j.current) return !0;
                  let n = U();
                  if (
                    !n ||
                    !(null == (t = navigator.mediaDevices)
                      ? void 0
                      : t.getUserMedia)
                  )
                    return (T.current("unsupported"), !1);
                  try {
                    let t = await navigator.mediaDevices.getUserMedia({
                      audio: {
                        echoCancellation: !0,
                        noiseSuppression: !0,
                        autoGainControl: !0,
                      },
                    });
                    if (
                      e !== x.current ||
                      !m.current ||
                      "listening" !== h.current
                    )
                      return (t.getTracks().forEach((e) => e.stop()), !1);
                    let r = n.createMediaStreamSource(t),
                      a = n.createAnalyser();
                    return (
                      (a.fftSize = 1024),
                      r.connect(a),
                      (j.current = { stream: t, analyser: a, source: r }),
                      (N.current = a),
                      !0
                    );
                  } catch (t) {
                    let e = null != (r = null == t ? void 0 : t.name) ? r : "";
                    return (
                      T.current(
                        "NotAllowedError" === e || "SecurityError" === e
                          ? "blocked"
                          : "NotFoundError" === e ||
                              "NotReadableError" === e ||
                              "OverconstrainedError" === e
                            ? "no-mic"
                            : "unsupported",
                      ),
                      et.current(),
                      !1
                    );
                  }
                },
                [U],
              ),
              F = a.useCallback(async (e, t) => {
                let r = new AbortController(),
                  n = () => r.abort();
                t.addEventListener("abort", n, { once: !0 });
                let a = setTimeout(n, 15e3);
                try {
                  let n = await fetch("/api/voice/hear", {
                    method: "POST",
                    headers: { "Content-Type": e.type || "audio/webm" },
                    body: e,
                    signal: r.signal,
                  });
                  if (!n.ok) {
                    let e = "";
                    try {
                      var l;
                      e = null != (l = (await n.json()).error) ? l : "";
                    } catch (e) {}
                    return (
                      t.aborted ||
                        T.current({
                          status: n.status,
                          reason: e || String(n.status),
                        }),
                      null
                    );
                  }
                  let a = await n.json();
                  return "string" == typeof a.text ? a.text.trim() : "";
                } catch (e) {
                  return (t.aborted || T.current("network"), null);
                } finally {
                  (clearTimeout(a), t.removeEventListener("abort", n));
                }
              }, []),
              B = a.useRef(() => {}),
              q = a.useCallback(() => {
                let e = L.current;
                if (!e || "listening" !== h.current) return;
                ((L.current = null),
                  g.current && clearTimeout(g.current),
                  (g.current = null));
                let t = x.current,
                  r = v.current.signal;
                (M("working"),
                  (e.recorder.onstop = () => {
                    (I(),
                      t === x.current &&
                        F(
                          new Blob(e.chunks, {
                            type: e.type || e.recorder.mimeType || "audio/webm",
                          }),
                          r,
                        ).then((e) => {
                          if (t === x.current && !r.aborted) {
                            if (null === e) return void et.current();
                            if (!e) {
                              ((h.current = "listening"),
                                s("listening"),
                                d("listening"),
                                B.current(15e3, !0));
                              return;
                            }
                            (c(e), E.current(e, r));
                          }
                        }));
                  }));
                try {
                  e.recorder.stop();
                } catch (e) {
                  I();
                }
              }, [F, M, I]),
              Y = a.useRef(q);
            Y.current = q;
            let W = a.useCallback(
              (e, t) => {
                let r = x.current;
                (g.current && clearTimeout(g.current),
                  (g.current = setTimeout(() => {
                    var e;
                    if (
                      ((g.current = null),
                      m.current &&
                        "listening" === h.current &&
                        (null == (e = L.current) ? void 0 : e.speechAt) == null)
                    ) {
                      if ((z(), t)) return void et.current();
                      (I(), (h.current = "done"), s("done"), d("idle"));
                    }
                  }, e)),
                  D(r).then((e) => {
                    var t;
                    let n,
                      a = j.current;
                    if (
                      !e ||
                      !a ||
                      r !== x.current ||
                      "listening" !== h.current ||
                      L.current
                    )
                      return;
                    let l =
                      "undefined" == typeof MediaRecorder
                        ? ""
                        : null !=
                            (t = [
                              "audio/webm;codecs=opus",
                              "audio/webm",
                              "audio/mp4",
                              "audio/ogg;codecs=opus",
                            ].find((e) => {
                              try {
                                return MediaRecorder.isTypeSupported(e);
                              } catch (e) {
                                return !1;
                              }
                            }))
                          ? t
                          : "";
                    try {
                      n = new MediaRecorder(
                        a.stream,
                        l ? { mimeType: l, audioBitsPerSecond: 48e3 } : void 0,
                      );
                    } catch (e) {
                      (T.current("unsupported"), et.current());
                      return;
                    }
                    let i = {
                      recorder: n,
                      chunks: [],
                      type: n.mimeType || l,
                      openedAt: performance.now(),
                      noiseSum: 0,
                      noiseN: 0,
                      on: 0.02,
                      off: 0.012,
                      loudSince: null,
                      lastLoud: 0,
                      speechAt: null,
                    };
                    ((n.ondataavailable = (e) => {
                      e.data && e.data.size && i.chunks.push(e.data);
                    }),
                      (L.current = i));
                    try {
                      n.start(250);
                    } catch (e) {
                      ((L.current = null),
                        T.current("unsupported"),
                        et.current());
                    }
                  }));
              },
              [z, D, I],
            );
            ((B.current = W),
              a.useEffect(() => {
                if (!n) return;
                let e = 0,
                  t = new Float32Array(1024),
                  r = (e) => {
                    e.getFloatTimeDomainData(t);
                    let r = 0;
                    for (let e = 0; e < t.length; e++) r += t[e] * t[e];
                    return Math.sqrt(r / t.length);
                  },
                  a = () => {
                    let t = N.current,
                      n = 0;
                    t && (n = Math.min(1, r(t) * (t === A.current ? 3.4 : 7)));
                    let l = P.current;
                    P.current = l + (n - l) * (n > l ? 0.55 : 0.14);
                    let i = L.current,
                      s = j.current;
                    if (i && s && "listening" === h.current) {
                      let e = r(s.analyser),
                        t = performance.now();
                      if (t - i.openedAt < 300)
                        ((i.noiseSum += e), (i.noiseN += 1));
                      else {
                        if (i.noiseN) {
                          let e = Math.min(0.015, i.noiseSum / i.noiseN);
                          ((i.on = Math.max(0.02, 3.2 * e)),
                            (i.off = Math.max(0.012, 2 * e)),
                            (i.noiseN = 0));
                        }
                        if (
                          (e > i.on
                            ? (null == i.loudSince && (i.loudSince = t),
                              null == i.speechAt &&
                                t - i.loudSince >= 160 &&
                                (i.speechAt = t),
                              (i.lastLoud = t))
                            : (i.loudSince = null),
                          null != i.speechAt)
                        ) {
                          let r = t - i.lastLoud;
                          ((e < i.off && r >= 900) || t - i.speechAt > 15e3) &&
                            Y.current();
                        }
                      }
                    }
                    e = requestAnimationFrame(a);
                  };
                return (
                  (e = requestAnimationFrame(a)),
                  () => {
                    (cancelAnimationFrame(e), (P.current = 0));
                  }
                );
              }, [n]));
            let V = a.useCallback((e, t) => {
                let r = new AbortController(),
                  n = () => r.abort();
                t.addEventListener("abort", n, { once: !0 });
                let a = setTimeout(n, 6e4),
                  l = () => {
                    (clearTimeout(a), t.removeEventListener("abort", n));
                  };
                return fetch("/api/voice/speak", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ text: e }),
                  signal: r.signal,
                })
                  .then(async (e) => {
                    if (e.ok) return (clearTimeout(a), e);
                    let t = "";
                    try {
                      var r;
                      t = null != (r = (await e.json()).error) ? r : "";
                    } catch (e) {}
                    return (
                      l(),
                      k.current ||
                        ((k.current = !0),
                        T.current({
                          status: e.status,
                          reason: t || String(e.status),
                        })),
                      null
                    );
                  })
                  .catch(() => (l(), null));
              }, []),
              H = a.useCallback(
                (e, t, r, n) =>
                  new Promise((a) => {
                    let l = e.body;
                    if (!l) return void a();
                    let i = new Audio();
                    i.preload = "auto";
                    let s = new MediaSource(),
                      o = URL.createObjectURL(s);
                    i.src = o;
                    let c = null;
                    try {
                      (c = t.createMediaElementSource(i)).connect(r);
                    } catch (e) {
                      c = null;
                    }
                    let u = l.getReader(),
                      p = !1,
                      f = () => {
                        if (!p) {
                          ((p = !0), u.cancel().catch(() => {}));
                          try {
                            i.pause();
                          } catch (e) {}
                          (i.removeAttribute("src"), URL.revokeObjectURL(o));
                          try {
                            null == c || c.disconnect();
                          } catch (e) {}
                          (S.current === m && (S.current = null),
                            N.current === r && (N.current = null),
                            a());
                        }
                      },
                      m = { stop: f };
                    ((S.current = m),
                      (i.onended = () => setTimeout(f, O(t))),
                      (i.onerror = f),
                      (i.onplaying = () => {
                        if (n !== x.current) return f();
                        ((N.current = r), d("speaking"));
                      }),
                      s.addEventListener(
                        "sourceopen",
                        async () => {
                          let e;
                          try {
                            e = s.addSourceBuffer("audio/mpeg");
                          } catch (e) {
                            f();
                            return;
                          }
                          let t = (t) =>
                              new Promise((r, n) => {
                                (e.addEventListener("updateend", () => r(), {
                                  once: !0,
                                }),
                                  e.addEventListener(
                                    "error",
                                    () => n(Error("append")),
                                    { once: !0 },
                                  ),
                                  e.appendBuffer(t));
                              }),
                            r = !1,
                            a = () =>
                              new Promise((e, t) => {
                                let r = setTimeout(() => e(null), 15e3);
                                u.read().then(
                                  (t) => {
                                    (clearTimeout(r), e(t));
                                  },
                                  (e) => {
                                    (clearTimeout(r), t(e));
                                  },
                                );
                              });
                          try {
                            for (;;) {
                              let e = await a();
                              if (p) return;
                              if (n !== x.current) return f();
                              if (!e) {
                                u.cancel().catch(() => {});
                                break;
                              }
                              if (e.done) break;
                              e.value &&
                                e.value.byteLength &&
                                (await t(e.value),
                                r || ((r = !0), i.play().catch(() => f())));
                            }
                          } catch (e) {}
                          (() => {
                            if (!p) {
                              if (!r) return f();
                              try {
                                "open" !== s.readyState ||
                                  e.updating ||
                                  s.endOfStream();
                              } catch (e) {
                                f();
                              }
                            }
                          })();
                        },
                        { once: !0 },
                      ));
                  }),
                [],
              ),
              G = a.useCallback(async (e, t, r, n) => {
                let a;
                try {
                  a = await t.decodeAudioData(await e.arrayBuffer());
                } catch (e) {
                  return;
                }
                n === x.current &&
                  (await new Promise((e) => {
                    let n = t.createBufferSource();
                    ((n.buffer = a),
                      n.connect(r),
                      (_.current = n),
                      (N.current = r),
                      d("speaking"),
                      (n.onended = () => {
                        (_.current === n && (_.current = null),
                          setTimeout(() => {
                            (N.current === r && (N.current = null), e());
                          }, O(t)));
                      }));
                    try {
                      n.start();
                    } catch (t) {
                      e();
                    }
                  }));
              }, []),
              X = a.useCallback(
                async (e, t) => {
                  let r = await e,
                    n = w.current,
                    a = A.current;
                  if (!r || !n || !a || t !== x.current) {
                    var l;
                    null == r ||
                      null == (l = r.body) ||
                      l.cancel().catch(() => {});
                    return;
                  }
                  ("suspended" === n.state &&
                    (await n.resume().catch(() => {})),
                    "undefined" != typeof MediaSource &&
                    (() => {
                      try {
                        return MediaSource.isTypeSupported("audio/mpeg");
                      } catch (e) {
                        return !1;
                      }
                    })() &&
                    r.body
                      ? await H(r, n, a, t)
                      : await G(r, n, a, t));
                },
                [H, G],
              ),
              Z = a.useCallback(
                (e) => {
                  let t = e.trim(),
                    r = x.current;
                  if (!t || !m.current) return Promise.resolve();
                  let n = V(t, v.current.signal);
                  y.current += 1;
                  let a = b.current
                    .then(() => X(n, r))
                    .catch(() => {})
                    .finally(() => {
                      r === x.current &&
                        ((y.current = Math.max(0, y.current - 1)),
                        d(y.current ? "thinking" : C()));
                    });
                  return ((b.current = a), a);
                },
                [V, X],
              ),
              J = a.useCallback(() => {
                var e;
                ((x.current += 1),
                  v.current.abort(),
                  (v.current = new AbortController()),
                  (b.current = Promise.resolve()),
                  (y.current = 0),
                  (k.current = !1),
                  g.current && clearTimeout(g.current),
                  (g.current = null));
                let t = _.current;
                if (((_.current = null), t))
                  try {
                    t.stop();
                  } catch (e) {}
                (null == (e = S.current) || e.stop(),
                  (S.current = null),
                  z(),
                  (N.current = null),
                  I());
              }, [z, I]),
              Q = a.useCallback(() => {
                if (!p) return void T.current("unsupported");
                (J(),
                  U(),
                  c(""),
                  (m.current = !0),
                  l(!0),
                  (h.current = "listening"),
                  s("listening"),
                  d("listening"),
                  W(15e3, !0));
              }, [p, J, U, W]),
              $ = a.useCallback(
                (e) => {
                  (J(),
                    U(),
                    c(e),
                    (m.current = !0),
                    l(!0),
                    (h.current = "working"),
                    s("working"),
                    d("thinking"));
                },
                [J, U],
              ),
              K = a.useCallback(
                (e) => {
                  var t, r;
                  m.current &&
                    (c(""),
                    (h.current = "listening"),
                    s("listening"),
                    d("listening"),
                    W(
                      null != (t = null == e ? void 0 : e.windowMs) ? t : 15e3,
                      null == (r = null == e ? void 0 : e.closeWhenSilent) || r,
                    ));
                },
                [W],
              ),
              ee = a.useCallback(() => {
                (J(),
                  (m.current = !1),
                  l(!1),
                  (h.current = "listening"),
                  s("listening"),
                  d("idle"));
              }, [J]),
              et = a.useRef(ee);
            return (
              (et.current = ee),
              a.useEffect(
                () => () => {
                  var e, t, r, n;
                  ((x.current += 1), v.current.abort());
                  try {
                    null == (n = _.current) || n.stop();
                  } catch (e) {}
                  null == (e = S.current) || e.stop();
                  let a = L.current;
                  L.current = null;
                  try {
                    a && "inactive" !== a.recorder.state && a.recorder.stop();
                  } catch (e) {}
                  (null == (t = j.current) ||
                    t.stream.getTracks().forEach((e) => e.stop()),
                    null == (r = w.current) || r.close().catch(() => {}));
                },
                [],
              ),
              {
                supported: p,
                open: n,
                step: i,
                heard: o,
                orb: u,
                level: R,
                start: Q,
                resume: $,
                listenAgain: K,
                close: ee,
                setStep: M,
                say: Z,
              }
            );
          })({
            locale: ek,
            onProblem: (e) => {
              "object" == typeof e
                ? o.toast.error(
                    503 === e.status
                      ? ev("voice.noKey")
                      : ev("voice.failed", { reason: e.reason }),
                  )
                : o.toast.error(
                    ev(
                      "unsupported" === e
                        ? "voice.unsupported"
                        : "blocked" === e
                          ? "voice.blocked"
                          : "no-mic" === e
                            ? "voice.noMic"
                            : "network" === e
                              ? "voice.network"
                              : "voice.language",
                    ),
                  );
            },
            onRequest: (e, t) => {
              rT.current = !1;
              let r = "result" === tr && !!ta,
                n = ew(e);
              if (n) return void rz(e, n, r);
              e8(
                {
                  heard: e.slice(0, 400),
                  pair: eD,
                  timeframe: t6,
                  pairs: eX.map((e) => e.symbol),
                  ...(r && ta
                    ? (function (e) {
                        let t = (t) => (0, ej.$g)(t, e.decimals),
                          r = (e) =>
                            "number" == typeof e && Number.isFinite(e) && e > 0,
                          n =
                            "BUY" === e.direction || "SELL" === e.direction
                              ? e.direction
                              : null,
                          a = [
                            ...new Set(
                              [e.takeProfit1, e.takeProfit2].filter(r).map(t),
                            ),
                          ].slice(0, 2),
                          l =
                            n && r(e.entry) && r(e.stopLoss)
                              ? {
                                  side: n,
                                  entry: t(e.entry),
                                  stop: t(e.stopLoss),
                                  targets: a,
                                }
                              : null;
                        return {
                          card: (0, eA.kY)(e),
                          ...(l ? { trade: l } : {}),
                        };
                      })(ta)
                    : {}),
                  ...(rM.current ? { last: rM.current.slice(0, 400) } : {}),
                  ...(rU.current ? { said: rU.current.slice(0, 400) } : {}),
                },
                t,
              ).then((n) => {
                t.aborted ||
                  rz(
                    e,
                    null != n
                      ? n
                      : (function (e) {
                          let t = ew(e);
                          if (t) return t;
                          let r = Z(e),
                            n = (function (e) {
                              let t = z(e),
                                r = (function (e) {
                                  var t, r;
                                  let n = z(e),
                                    a = null,
                                    l = 1 / 0;
                                  for (let e of F)
                                    for (let t of e.patterns) {
                                      let r = t.exec(n);
                                      r &&
                                        r.index < l &&
                                        ((l = r.index), (a = e.pair));
                                    }
                                  return {
                                    pair: a,
                                    timeframe:
                                      null !=
                                      (r =
                                        null ==
                                        (t = B.find((e) =>
                                          e.patterns.some((e) => e.test(n)),
                                        ))
                                          ? void 0
                                          : t.tf)
                                        ? r
                                        : null,
                                  };
                                })(e);
                              return r.pair ||
                                r.timeframe ||
                                q.some((e) => e.test(t))
                                ? { kind: "analyze", ...r }
                                : Y.some((e) => e.test(t))
                                  ? { kind: "thanks" }
                                  : W.some((e) => e.test(t))
                                    ? { kind: "howAreYou" }
                                    : V.some((e) => e.test(t))
                                      ? { kind: "greeting" }
                                      : { kind: "unclear" };
                            })(e);
                          if ("analyze" === n.kind)
                            return {
                              action: "analyze",
                              pair: n.pair,
                              timeframe: n.timeframe,
                              language: r,
                              reply: "",
                            };
                          let a =
                            "greeting" === n.kind
                              ? ef(r)
                              : "howAreYou" === n.kind
                                ? em(r)
                                : "thanks" === n.kind
                                  ? eh(r)
                                  : eg(r);
                          return {
                            action: "reply",
                            pair: null,
                            timeframe: null,
                            language: r,
                            reply: a,
                          };
                        })(e),
                    r,
                  );
              });
            },
          });
        (a.useEffect(() => {
          var e, t, r;
          if (!tj || !rE) return;
          let n = null;
          try {
            ((n = JSON.parse(sessionStorage.getItem(e5) || "null")),
              sessionStorage.removeItem(e5));
          } catch (e) {
            n = null;
          }
          let a = (null == n ? void 0 : n.pair) && j.eS[n.pair] ? n.pair : null;
          if (
            !n ||
            !a ||
            a !== eo.get("pair") ||
            !n.at ||
            Date.now() - n.at > 6e4
          )
            return;
          let l = n.tf && S.GW.includes(n.tf) ? n.tf : t6;
          ((rC.current =
            "ar" === n.lang || "en" === n.lang || "fr" === n.lang
              ? n.lang
              : Z(null != (e = n.heard) ? e : "")),
            (rM.current = null != (t = n.heard) ? t : ""),
            rD.resume(null != (r = n.heard) ? r : ""),
            rO(a, l));
        }, [tj]),
          a.useEffect(() => {
            if (
              !rD.open ||
              "working" !== rD.step ||
              !rT.current ||
              "loading" === tr ||
              "preparing" === tr
            )
              return;
            let e = rC.current;
            "result" === tr && ta
              ? ((rT.current = !1),
                rD.setStep("done"),
                rI(
                  (function (e, t) {
                    var r, n, a;
                    let l = (function (e, t) {
                      let r = (function (e, t) {
                        if ("BUY" !== e.direction && "SELL" !== e.direction)
                          return null;
                        let r = e.direction,
                          n = (r) => ei(r, e.decimals, t),
                          a =
                            Number.isFinite(e.takeProfit2) &&
                            e.takeProfit2 > 0 &&
                            n(e.takeProfit2) !== n(e.takeProfit1);
                        if ("ar" === t) {
                          let t = a
                            ? "والهدف الأول "
                                .concat(n(e.takeProfit1), "، والهدف الثاني ")
                                .concat(n(e.takeProfit2))
                            : "والهدف ".concat(n(e.takeProfit1));
                          return "الصفقة جاهزة: "
                            .concat("BUY" === r ? "شراء" : "بيع", " ")
                            .concat($(e.symbol, "ar"), " من ")
                            .concat(n(e.entry), "، والوقف عند ")
                            .concat(n(e.stopLoss), "، ")
                            .concat(t, ".");
                        }
                        if ("fr" === t) {
                          let t = a
                            ? "premier objectif "
                                .concat(n(e.takeProfit1), ", second objectif ")
                                .concat(n(e.takeProfit2))
                            : "objectif ".concat(n(e.takeProfit1));
                          return "Le trade est pr\xeat : "
                            .concat("BUY" === r ? "achat" : "vente", " ")
                            .concat(
                              ((e) => {
                                let t = $(e, "fr");
                                return t.startsWith("le ")
                                  ? "du ".concat(t.slice(3))
                                  : "de ".concat(t);
                              })(e.symbol),
                              " \xe0 ",
                            )
                            .concat(n(e.entry), ", stop \xe0 ")
                            .concat(n(e.stopLoss), ", ")
                            .concat(t, ".");
                        }
                        let l = a
                          ? "first target "
                              .concat(n(e.takeProfit1), ", second target ")
                              .concat(n(e.takeProfit2))
                          : "target ".concat(n(e.takeProfit1));
                        return "The trade is ready: "
                          .concat("BUY" === r ? "buy" : "sell", " ")
                          .concat($(e.symbol, "en"), " from ")
                          .concat(n(e.entry), ", stop at ")
                          .concat(n(e.stopLoss), ", ")
                          .concat(l, ".");
                      })(e, t);
                      return r ? "".concat(ex(t), " ").concat(r) : null;
                    })(e, t);
                    if (l) return l;
                    let i =
                        (null == (r = e.marketStatus)
                          ? void 0
                          : r.headlineFrom) === "closed",
                      s = (0, h.Nj)(T.Q, t),
                      o = i
                        ? null
                        : null != (n = (0, eN.Gm)(e, s))
                          ? n
                          : (0, eN.Y7)(e, s),
                      c =
                        "running" === e.drawnWait && e.drawnRunning
                          ? e.drawnRunning.entry
                          : null,
                      u =
                        null == c && e.plannedLevels
                          ? e.plannedLevels.entry
                          : null;
                    return (function (e, t) {
                      var r;
                      if (e.closed)
                        return "ar" === t
                          ? "السوق مغلق الآن يا سيدي."
                          : "fr" === t
                            ? "Le march\xe9 est ferm\xe9 pour le moment, monsieur."
                            : "The market is closed right now, sir.";
                      let n =
                          "ar" === t
                            ? e.running
                              ? "لا صفقة جديدة الآن."
                              : "لا صفقة الآن."
                            : "fr" === t
                              ? e.running
                                ? "Pas de nouveau trade pour l'instant."
                                : "Pas de trade pour l'instant."
                              : e.running
                                ? "No new trade right now."
                                : "No trade right now.",
                        a = (null != (r = e.head) ? r : "")
                          .trim()
                          .replace(/[.。!؟?]+$/u, ""),
                        l =
                          null != e.entry && Number.isFinite(e.entry)
                            ? ei(e.entry, e.decimals, t)
                            : null,
                        i = l
                          ? e.running
                            ? " "
                                .concat(
                                  "ar" === t
                                    ? "من"
                                    : "fr" === t
                                      ? "depuis"
                                      : "from",
                                  " ",
                                )
                                .concat(l)
                            : ""
                                .concat(
                                  "ar" === t
                                    ? "، والدخول المخطط عند"
                                    : "fr" === t
                                      ? ", entr\xe9e pr\xe9vue \xe0"
                                      : ", planned entry at",
                                  " ",
                                )
                                .concat(l)
                          : "",
                        s = a ? " ".concat(a).concat(i, ".") : "";
                      return eu("".concat(ex(t), " ").concat(n).concat(s), t);
                    })(
                      {
                        closed: i,
                        head:
                          null != (a = null == o ? void 0 : o.head) ? a : null,
                        entry: null != c ? c : u,
                        running: null != c,
                        decimals: e.decimals,
                      },
                      t,
                    );
                  })(ta, e),
                ).then(() =>
                  rD.listenAgain({ windowMs: e6, closeWhenSilent: !1 }),
                ))
              : "idle" === tr &&
                ((rT.current = !1),
                rD.setStep("done"),
                rI(ep(e)).then(() => rD.listenAgain()));
          }, [tr, ta, rD.open, rD.step]));
        let rF = async () => {
            if (!ta) return;
            tw(!0);
            let e = await eL(ta);
            if ((tw(!1), e.ok)) {
              ty(!0);
              let e = ri.current;
              (re(e && e.id === ta.id ? e : ta, !0),
                tA((e) => [
                  { ...ta, userId: "", savedAt: new Date().toISOString() },
                  ...e,
                ]));
            } else {
              var t;
              o.toast.error(null != (t = e.error) ? t : ev("toast.saveFailed"));
            }
          },
          rB = (e) => {
            ((null == e ? void 0 : e.release) &&
              !er &&
              ta &&
              ("BUY" === ta.direction || "SELL" === ta.direction) &&
              !tW &&
              eP(ta.symbol, ta.timeframe),
              (t2.current = null),
              re(null, !1));
            try {
              ta && !tW && localStorage.removeItem(tt(ta.symbol));
            } catch (e) {}
            (tg(null),
              rs(null),
              ty(!1),
              tS(null),
              tP(null),
              tE(null),
              (tz.current = !1),
              (tD.current = !1),
              tB(!1),
              t4("idle"));
          },
          rq = () => {
            (tU(!1),
              o.toast.info(ev("toast.tradeWithdrawn")),
              rB(),
              ec.refresh());
          };
        (a.useEffect(() => {
          ((tz.current = !1),
            (tD.current = !1),
            tB(!1),
            (tq.current = !1),
            tS(null),
            tP(null),
            tE(null));
        }, [null == ta ? void 0 : ta.id]),
          a.useEffect(() => {
            t2.current = (null == ta ? void 0 : ta.plan)
              ? { plan: ta.plan, symbol: ta.symbol }
              : null;
          }, [ta]));
        let rY = a.useCallback(
            (e, t, r) => {
              var n;
              if (!ta || tz.current) return;
              let a =
                  (null == (n = (0, j.xf)(ta.symbol)) ? void 0 : n.pip) || 1e-4,
                l = (0, eO.Kx)(e, ta, t);
              if (
                "tp" === e &&
                (0, eO.En)(ta, l) &&
                !(null == r ? void 0 : r.partialThenStopped)
              ) {
                ((tD.current = !0), tB(!0));
                return;
              }
              tz.current = !0;
              let i = ta.direction,
                s = (null == r ? void 0 : r.partialThenStopped)
                  ? (0, eO.am)(i, ta.entry, ta.takeProfit1, ta.stopLoss, a)
                  : (0, eO.Le)(i, ta.entry, l, a);
              (tP({
                price: l,
                pips: s,
                partial: !!(null == r ? void 0 : r.partialThenStopped),
              }),
                tS(e));
            },
            [ta],
          ),
          rW = a.useRef(!1);
        a.useEffect(() => {
          tW && tY && tV
            ? ((rW.current = !0),
              tY.pair !== eD && j.eS[tY.pair] && eF(tY.pair),
              tY.timeframe !== t6 && (t8(tY.timeframe), eB(tY.timeframe)),
              "result" === tr &&
              (null == ta ? void 0 : ta.id.startsWith("demo-")) &&
              ta.id !== tV.id
                ? (rs(tV), tg(Date.now()))
                : tj &&
                  ("result" !== tr ||
                    (null == ta ? void 0 : ta.id) !== tV.id) &&
                  (rs(tV), tg(Date.now()), tn("result")))
            : tW && tY && !tV
              ? ((rW.current = !0),
                tY.pair !== eD && j.eS[tY.pair] && eF(tY.pair),
                tY.timeframe !== t6 && (t8(tY.timeframe), eB(tY.timeframe)),
                (null == ta ? void 0 : ta.id.startsWith("demo-")) &&
                  (rs(null), tg(null), tn("idle")),
                tS(null),
                tP(null),
                tE(null),
                (tz.current = !1),
                (tD.current = !1),
                tB(!1))
              : rW.current &&
                !tW &&
                ((rW.current = !1),
                ((null == ta ? void 0 : ta.id.startsWith("demo-")) ||
                  "result" === tr) &&
                  (rs(null), tg(null), tn("idle")),
                tS(null),
                tP(null),
                tE(null),
                (tz.current = !1),
                (tD.current = !1),
                tB(!1));
        }, [
          tW,
          null == tV ? void 0 : tV.id,
          null == tY ? void 0 : tY.pair,
          null == tY ? void 0 : tY.timeframe,
          tj,
        ]);
        let rV = a.useRef(
            (null == en ? void 0 : en.popup) && !en.popup.onEnter
              ? en.popup.nonce
              : null,
          ),
          rH = a.useRef(tY);
        rH.current = tY;
        let rG = a.useRef(tV);
        rG.current = tV;
        let rX = a.useRef(!1);
        ((rX.current =
          "result" === tr && !!ta && ta.id === (null == tV ? void 0 : tV.id)),
          a.useEffect(() => {
            var e;
            if (
              !tW ||
              !(null == tY ? void 0 : tY.popup) ||
              !tV ||
              !(0, c.VO)(tY.popup.nonce, {
                baseline: rV.current,
                stored: (() => {
                  try {
                    let e = localStorage.getItem(c.rC),
                      t = e ? Number(e) : NaN;
                    return Number.isFinite(t) ? t : null;
                  } catch (e) {
                    return null;
                  }
                })(),
              })
            )
              return;
            rV.current = tY.popup.nonce;
            let t = tY.popup.nonce,
              r = tY.popup.kind,
              n = Math.max(
                0,
                (null != (e = tY.popup.delaySeconds) ? e : 0) * 1e3,
              ),
              a = 0;
            rX.current || (rs(tV), tg(Date.now()), tn("result"), (a = 500));
            let l = !1,
              i = setTimeout(
                () => {
                  l = !0;
                  let e = rH.current,
                    n = rG.current;
                  if ((null == e ? void 0 : e.enabled) && n) {
                    var a;
                    try {
                      localStorage.setItem(c.rC, String(t));
                    } catch (e) {}
                    if ("cancelled" === r)
                      ((tz.current = !0),
                        tS(null),
                        tP(null),
                        tE((0, c.Zn)(e, new Date().toISOString())));
                    else {
                      ((tz.current = !0), tE(null));
                      let e = (0, eO.Kx)(r, n),
                        t =
                          (null == (a = (0, j.xf)(n.symbol))
                            ? void 0
                            : a.pip) || 1e-4;
                      (tP({
                        price: e,
                        pips: (0, eO.Le)(n.direction, n.entry, e, t),
                      }),
                        tS(r));
                    }
                  }
                },
                Math.max(n, a),
              );
            return () => {
              var e;
              (clearTimeout(i),
                l ||
                  rV.current !== (null == (e = tY.popup) ? void 0 : e.nonce) ||
                  (rV.current = null));
            };
          }, [null == tY || null == (t = tY.popup) ? void 0 : t.nonce, tW]));
        let rZ = "result" === tr && !!ta && !!tV && ta.id === tV.id,
          rJ = a.useRef(
            null !=
              (v = null == en || null == (r = en.fakeRun) ? void 0 : r.nonce)
              ? v
              : null,
          ),
          [rQ, r$] = a.useState(null);
        a.useEffect(() => {
          let e = null == tY ? void 0 : tY.fakeRun;
          if (
            !tW ||
            !e ||
            !(null == tY ? void 0 : tY.signal) ||
            rJ.current === e.nonce
          )
            return;
          rJ.current = e.nonce;
          let t = (0, c.ui)(tY.signal, e.target),
            r = (0, c.jd)(e.target);
          null != t &&
            r &&
            ((tz.current = !1),
            (tD.current = !1),
            tB(!1),
            r$({ kind: r, price: t, seconds: e.seconds, nonce: e.nonce }));
        }, [null == tY || null == (u = tY.fakeRun) ? void 0 : u.nonce, tW]);
        let rK = a.useMemo(() => {
            var e, t, r;
            if (!tW || !(null == tY ? void 0 : tY.fakeLive)) return null;
            let n = (0, c.mQ)(tY),
              a = tY.signal,
              l = rZ && !!a,
              i = l ? (0, c.ui)(a, n.outcome) : null;
            return {
              amplitude: n.amplitude,
              bound: n.bound,
              stepMs: n.stepMs,
              anchor: l && n.snapToEntry && a ? a.entry : null,
              target: i,
              targetAfterSec: n.outcomeAfterSec,
              targetGlideSec: n.outcomeGlideSec,
              revealSeconds:
                !1 === n.liveCandles
                  ? 0
                  : (null != (t = null == (e = j.Uf[t6]) ? void 0 : e.minutes)
                      ? t
                      : 15) * 60,
              startedAt: (null == tY ? void 0 : tY.updatedAt)
                ? Date.parse(tY.updatedAt)
                : void 0,
              touchLevels:
                l && a
                  ? {
                      direction: a.direction,
                      stopLoss: a.stopLoss,
                      targets:
                        null != a.takeProfit2 && a.takeProfit2 !== a.takeProfit1
                          ? [a.takeProfit1, a.takeProfit2]
                          : [a.takeProfit1],
                    }
                  : null,
              onTouch: (e, t) => rY(e, t),
              runId: ""
                .concat(
                  null != (r = null == tV ? void 0 : tV.id) ? r : "none",
                  ":",
                )
                .concat(l ? "armed" : "idle"),
              runNonce: l ? (null == rQ ? void 0 : rQ.nonce) : void 0,
              runTarget: l ? (null == rQ ? void 0 : rQ.price) : void 0,
              runGlideSec: null == rQ ? void 0 : rQ.seconds,
              onTarget: () => {
                if (rQ) return void rY(rQ.kind, rQ.price);
                let e = (0, c.jd)(n.outcome);
                e && null != i && rY(e, i);
              },
            };
          }, [tW, tY, rZ, null == tV ? void 0 : tV.id, rY, rQ, t6]),
          r0 = a.useCallback(
            (e) => {
              if (
                ((tJ.current = e),
                t$((t) => (t === e ? t : e)),
                tW ||
                  !ta ||
                  tz.current ||
                  ("BUY" !== ta.direction && "SELL" !== ta.direction))
              )
                return;
              let t = "BUY" === ta.direction,
                r = t ? e >= ta.takeProfit1 : e <= ta.takeProfit1,
                n = t ? e <= ta.stopLoss : e >= ta.stopLoss,
                a =
                  null != ta.takeProfit2 && ta.takeProfit2 !== ta.takeProfit1
                    ? ta.takeProfit2
                    : null,
                l = null != a && (t ? e >= a : e <= a);
              if ((r || n) && tq.current) {
                if (n && !r && ta.breakeven) {
                  let e = Date.parse(ta.breakeven.movedAt) / 1e3,
                    t = 900 * Math.floor(Date.now() / 1e3 / 900);
                  if (!Number.isFinite(e) || t <= e) return;
                }
                l
                  ? rY("tp", a)
                  : n && tD.current
                    ? rY("tp", ta.takeProfit1, { partialThenStopped: !0 })
                    : rY(r ? "tp" : "sl");
              }
            },
            [ta, rY, tW],
          );
        (a.useEffect(() => {
          if (
            tW ||
            er ||
            !ta ||
            ("BUY" !== ta.direction && "SELL" !== ta.direction) ||
            ta.plan
          )
            return;
          let e = !0,
            t = async () => {
              if (e && !tz.current)
                try {
                  let t = await eR({
                    symbol: ta.symbol,
                    timeframe: "15m",
                    direction: ta.direction,
                    entry: ta.entry,
                    takeProfit: ta.takeProfit1,
                    takeProfit2: ta.takeProfit2,
                    stopLoss: ta.stopLoss,
                    sinceMs: (() => {
                      let e = Date.parse(ta.createdAt),
                        t = null != th ? th : void 0;
                      return Number.isFinite(e) && e > 0
                        ? null != t
                          ? Math.min(t, e)
                          : e
                        : t;
                    })(),
                    ...(ta.breakeven
                      ? {
                          breakevenMovedMs: Date.parse(ta.breakeven.movedAt),
                          previousStopLoss: ta.breakeven.previousStopLoss,
                          ...(ta.breakeven.barAtMove
                            ? { barAtMove: ta.breakeven.barAtMove }
                            : {}),
                        }
                      : {}),
                  });
                  if (
                    (e && t.ok && (tq.current = !0),
                    !e || !t.ok || !t.outcome || tz.current)
                  )
                    return;
                  rY(
                    t.outcome,
                    t.hitPrice,
                    t.partialThenStopped ? { partialThenStopped: !0 } : void 0,
                  );
                } catch (e) {}
            };
          t();
          let r = setInterval(t, 8e3),
            n = () => {
              "visible" === document.visibilityState && t();
            };
          return (
            window.addEventListener("focus", n),
            document.addEventListener("visibilitychange", n),
            () => {
              ((e = !1),
                clearInterval(r),
                window.removeEventListener("focus", n),
                document.removeEventListener("visibilitychange", n));
            }
          );
        }, [ta, th, tW, er, rY]),
          a.useEffect(() => {
            if (
              tW ||
              er ||
              !ta ||
              ("BUY" !== ta.direction && "SELL" !== ta.direction) ||
              ta.breakeven ||
              tR ||
              t_
            )
              return;
            let e = !0,
              t = async () => {
                if (e)
                  try {
                    let t = (await eE(ta.symbol, ta.timeframe)).breakeven;
                    if (
                      !e ||
                      !t ||
                      t.direction !== ta.direction ||
                      t.createdAt !== ta.createdAt
                    )
                      return;
                    let r = (0, eU.Ve)(
                      { ...ta, entry: t.price },
                      t.movedAt,
                      { entry: t.price, stopLoss: t.previousStopLoss },
                      t.barAtMove,
                    );
                    (rs(r), re(r, tb));
                  } catch (e) {}
              };
            t();
            let r = setInterval(t, 15e3),
              n = () => {
                "visible" === document.visibilityState && t();
              };
            return (
              window.addEventListener("focus", n),
              document.addEventListener("visibilitychange", n),
              () => {
                ((e = !1),
                  clearInterval(r),
                  window.removeEventListener("focus", n),
                  document.removeEventListener("visibilitychange", n));
              }
            );
          }, [ta, tR, t_, tW, er, rs, re, tb]));
        let r1 = a.useRef(!1);
        (a.useEffect(() => {
          r1.current &&
            ta &&
            ta.takeProfit2 === ta.takeProfit1 &&
            ((r1.current = !1), rY("tp", ta.takeProfit1));
        }, [ta, rY]),
          a.useEffect(() => {
            if (
              tW ||
              er ||
              !ta ||
              ("BUY" !== ta.direction && "SELL" !== ta.direction) ||
              tR ||
              t_
            )
              return;
            let e = !0,
              t = async () => {
                if (e)
                  try {
                    let { edit: t } = await eT(ta.symbol, ta.timeframe);
                    if (
                      !e ||
                      !t ||
                      t.direction !== ta.direction ||
                      t.createdAt !== ta.createdAt ||
                      (ta.levelsEditedAt &&
                        Date.parse(ta.levelsEditedAt) >= Date.parse(t.at))
                    )
                      return;
                    let r = {
                      ...ta,
                      entry: t.entry,
                      stopLoss: t.stopLoss,
                      takeProfit1: t.takeProfit1,
                      takeProfit2: t.takeProfit2,
                      riskReward: t.riskReward,
                      levels: t.levels,
                      levelsEditedAt: t.at,
                    };
                    (rs(r),
                      re(r, tb),
                      o.toast.success(
                        ev("toast.tradeUpdated", { summary: t.summary }),
                      ),
                      t.closedAtTp && (r1.current = !0));
                  } catch (e) {}
              };
            t();
            let r = setInterval(t, 15e3),
              n = () => {
                "visible" === document.visibilityState && t();
              };
            return (
              window.addEventListener("focus", n),
              document.addEventListener("visibilitychange", n),
              () => {
                ((e = !1),
                  clearInterval(r),
                  window.removeEventListener("focus", n),
                  document.removeEventListener("visibilitychange", n));
              }
            );
          }, [ta, tR, t_, tW, er, rs, re, tb, ev]));
        let [r2, r5] = a.useState(0);
        (a.useEffect(() => {
          if (
            tW ||
            !ta ||
            ("BUY" !== ta.direction && "SELL" !== ta.direction) ||
            tR
          )
            return;
          let e = !0,
            t = async () => {
              if (e)
                try {
                  let t = await eC(ta.symbol, ta.timeframe, e9(ta));
                  if (!e) return;
                  if (t.withdrawn) {
                    ((e = !1), r5((e) => e + 1));
                    return;
                  }
                  if (!t.cancelled) return;
                  ((tz.current = !0), tS(null), tP(null), tE(t.cancelled));
                } catch (e) {}
            };
          t();
          let r = setInterval(t, 15e3),
            n = () => {
              "visible" === document.visibilityState && t();
            };
          return (
            window.addEventListener("focus", n),
            document.addEventListener("visibilitychange", n),
            () => {
              ((e = !1),
                clearInterval(r),
                window.removeEventListener("focus", n),
                document.removeEventListener("visibilitychange", n));
            }
          );
        }, [ta, tR, tW]),
          a.useEffect(() => {
            r2 && rq();
          }, [r2]));
        let r3 = "loading" === tr || "preparing" === tr,
          r4 =
            "listening" !== rD.step || ("result" === tr && ta)
              ? "loading" === tr
                ? "analyzing"
                : "result" === tr && ta
                  ? "result"
                  : "heard"
              : "listening",
          r6 = a.useRef(null),
          [r8, r9] = a.useState(!1),
          [r7, ne] = a.useState(null);
        a.useLayoutEffect(() => {
          let e = window.matchMedia("(min-width: 1280px)"),
            t = () => r9(e.matches);
          return (
            t(),
            e.addEventListener("change", t),
            () => e.removeEventListener("change", t)
          );
        }, []);
        let nt = a.useRef(null),
          [nr, nn] = a.useState(null);
        (a.useLayoutEffect(() => {
          if (!r8) return void nn(null);
          let e = 0,
            t = () => {
              let r = nt.current,
                n = null == r ? void 0 : r.closest("main");
              if (!r || !n) {
                e = requestAnimationFrame(t);
                return;
              }
              let a = r.getBoundingClientRect(),
                l = a.top - n.getBoundingClientRect().top + n.scrollTop,
                i = r.closest("main > div"),
                s = i
                  ? Math.max(0, i.getBoundingClientRect().bottom - a.bottom)
                  : 12;
              nn(Math.max(560, Math.round(n.clientHeight - l - s)));
            };
          t();
          let r = new ResizeObserver(t),
            n = () => {
              var e;
              let t = null == (e = nt.current) ? void 0 : e.closest("main");
              t ? r.observe(t) : requestAnimationFrame(n);
            };
          return (
            n(),
            window.addEventListener("resize", t),
            () => {
              (cancelAnimationFrame(e),
                r.disconnect(),
                window.removeEventListener("resize", t));
            }
          );
        }, [r8]),
          a.useLayoutEffect(() => {
            if (!r8) return void ne(null);
            let e = null,
              t = 0,
              r = () => {
                let n = r6.current;
                if (!n) {
                  t = requestAnimationFrame(r);
                  return;
                }
                (ne(n.offsetHeight),
                  (e = new ResizeObserver((e) => {
                    var t;
                    let r = null == (t = e[0]) ? void 0 : t.contentRect.height;
                    r && r > 0 && ne(r);
                  })).observe(n));
              };
            return (
              r(),
              () => {
                (cancelAnimationFrame(t), null == e || e.disconnect());
              }
            );
          }, [r8]));
        let na = a.useMemo(() => {
            let e = "preparing" === tr || "loading" === tr,
              t = null != rh && (null != rx || e),
              r = null != rx ? rx : b,
              n = t ? rh : null != ta ? ta : rh;
            if (!n || "idle" === tr) return null;
            let a = "BUY" === n.direction || "SELL" === n.direction,
              l = y(e7(n, er), t6),
              i = t
                ? {
                    liquidity: l.liquidity.slice(0, r.liquidity),
                    markers: l.markers.slice(0, r.markers),
                    zones: l.zones.slice(0, r.zones),
                    range: r.range > 0 ? l.range : null,
                    levels: l.levels.slice(0, r.levels),
                    plannedOnly: l.plannedOnly,
                  }
                : l,
              s = !t || i.levels.length >= l.levels.length,
              o = a ? null : n.plan;
            return {
              revealNew: t,
              trade:
                l.levels.some((e) => "sl" === e.kind || "be" === e.kind) &&
                l.levels.some((e) => "tp1" === e.kind),
              levels: l.plannedOnly
                ? tf
                  ? l.levels
                  : s
                    ? i.levels
                    : []
                : i.levels,
              agentTrade: l.plannedOnly
                ? {
                    pending: !0,
                    shape: null == tf ? void 0 : tf.shape,
                    draw: null == tf ? void 0 : tf.draw,
                  }
                : void 0,
              plannedOnly: l.plannedOnly,
              entryReached:
                s &&
                !!(null == o ? void 0 : o.zoneTouchedAt) &&
                "REPLANNING" !== o.state,
              signalAt:
                null != tH
                  ? tH
                  : (null == ta ? void 0 : ta.issuedAt) &&
                      Number.isFinite(Date.parse(ta.issuedAt))
                    ? Math.floor(Date.parse(ta.issuedAt) / 1e3)
                    : null != th
                      ? Math.floor(th / 1e3)
                      : void 0,
              range: i.range,
              zones: i.zones,
              adminZones: n.adminZones,
              markers: i.markers,
              liquidity: i.liquidity,
            };
          }, [ta, rh, rx, t6, tr, th, tH, er, tf]),
          [nl, ni] = a.useState(es);
        a.useEffect(() => {
          if (er) return;
          let e = !0,
            t = async () => {
              if ("visible" === document.visibilityState)
                try {
                  let t = await fetch("/api/signals/launched", {
                    cache: "no-store",
                  });
                  if (!t.ok) return;
                  let r = await t.json();
                  e && Array.isArray(r.trades) && ni(r.trades);
                } catch (e) {}
            },
            r = setInterval(t, 6e4);
          return (
            document.addEventListener("visibilitychange", t),
            () => {
              ((e = !1),
                clearInterval(r),
                document.removeEventListener("visibilitychange", t));
            }
          );
        }, [er]);
        let ns =
            !!ta &&
            ta.symbol === eD &&
            ("BUY" === ta.direction || "SELL" === ta.direction),
          no =
            er || tW
              ? null
              : null != (C = nl.find((e) => e.pair === eD))
                ? C
                : null,
          [nc, nu] = a.useState(() => new Set());
        a.useEffect(() => {
          no &&
            ns &&
            (null == ta ? void 0 : ta.direction) === no.direction &&
            (nc.has(no.ruleId) || nu((e) => new Set(e).add(no.ruleId)));
        }, [no, ns, null == ta ? void 0 : ta.direction, nc]);
        let nd = no && !nc.has(no.ruleId) ? no : null,
          [np, nf] = a.useState({}),
          nm = a.useRef(np);
        nm.current = np;
        let nh = a.useRef(tr);
        nh.current = tr;
        let ng = a.useRef(new Set()),
          nx = a.useCallback(
            async (e) => {
              if (ng.current.has(e.ruleId)) return;
              (ng.current.add(e.ruleId),
                nf((t) => {
                  var r, n;
                  return {
                    ...t,
                    [e.ruleId]: {
                      at: Date.now(),
                      busy: !0,
                      missed:
                        null !=
                          (n = null == (r = t[e.ruleId]) ? void 0 : r.missed) &&
                        n,
                    },
                  };
                }));
              let t = null;
              try {
                let r =
                    t2.current && t2.current.symbol === e.pair
                      ? t2.current.plan
                      : null,
                  n = await eS(e.pair, e.timeframe, r, { auto: !0 }),
                  a = n.ok ? n.result : void 0;
                a &&
                  a.symbol === e.pair &&
                  ("BUY" === a.direction || "SELL" === a.direction) &&
                  (t = a);
              } catch (e) {}
              if (
                (ng.current.delete(e.ruleId), t && "loading" !== nh.current)
              ) {
                (rs(t),
                  tg(Date.now()),
                  ty(!1),
                  rl(!0),
                  tn("result"),
                  re(t, !1));
                let e = t.timeframe;
                e && j.Uf[e] && e !== rL.current && (t8(e), eB(e));
              }
              nf((r) => ({
                ...r,
                [e.ruleId]: { at: Date.now(), busy: !1, missed: !t },
              }));
            },
            [rs, re, eB],
          ),
          nv = nd ? np[nd.ruleId] : void 0,
          nb =
            tj &&
            !!(null == nd ? void 0 : nd.open) &&
            !nv &&
            !ns &&
            !ee &&
            "1" !== eo.get("run") &&
            ("idle" === tr || "result" === tr);
        (a.useEffect(() => {
          nb && nd && "loading" !== nh.current && nx(nd);
        }, [nb, nd, nx]),
          a.useEffect(() => {
            if (!(null == nd ? void 0 : nd.open) || ns || ee) return;
            let e = setInterval(() => {
              let e = nm.current[nd.ruleId];
              !e ||
                e.busy ||
                !e.missed ||
                Date.now() - e.at < 6e4 ||
                ("idle" !== nh.current && "result" !== nh.current) ||
                ("visible" === document.visibilityState && nx(nd));
            }, 15e3);
            return () => clearInterval(e);
          }, [nd, ns, ee, nx]));
        let ny =
            !ns && (nb || (!!(null == nv ? void 0 : nv.busy) && !nv.missed)),
          [nk, nw] = a.useState(null),
          nA =
            !!nd &&
            !ns &&
            !ny &&
            ("idle" === tr || ("result" === tr && nk !== nd.ruleId));
        a.useEffect(() => {
          tj &&
            !tW &&
            ta &&
            ta.symbol !== eD &&
            (rs(null), rg(null), tg(null), tn("idle"));
        }, [tj, eD, ta, tW, rs]);
        let [nj, nN] = a.useState(0);
        a.useEffect(() => {
          let e = !0,
            t = () => {
              eI(eD, "15m")
                .then((t) => {
                  e && nN(t);
                })
                .catch(() => {});
            };
          t();
          let r = setInterval(t, 3e4);
          return () => {
            ((e = !1), clearInterval(r));
          };
        }, [eD]);
        let n_ = a.useMemo(() => {
            var e, t;
            if (!to) return null;
            let r =
                null != (t = null == (e = j.Uf[t6]) ? void 0 : e.minutes)
                  ? t
                  : 15,
              n = Math.max(9e4, 3 * (0, eG.z9)(r)),
              a = tx - to;
            return a > n ? a : null;
          }, [to, tx, t6]),
          nS =
            tW &&
            ((null != (M = null == tY ? void 0 : tY.hideLastCandles) ? M : 0) >
              0 ||
              (null != (D = null == tY ? void 0 : tY.hideAfterTime) ? D : 0) >
                0 ||
              (!!(null == tY ? void 0 : tY.fakeLive) &&
                !1 !== (0, c.mQ)(tY).liveCandles)),
          nL = nS && tu > 0 ? 1e3 * tu : to,
          nP = !nS && (0, eq.by)(tx, eD) ? tx : nL,
          nR = null != th ? Math.max(0, tx - th) : null,
          nE =
            (null == ta ? void 0 : ta.direction) === "BUY" ||
            (null == ta ? void 0 : ta.direction) === "SELL",
          nT = null != th && tx - th > (K > 0 ? K : 15) * 6e4,
          nC = !er && !tW && !nE && null != th && ((nj > 0 && nj > th) || nT),
          nM = a.useRef(rF);
        nM.current = rF;
        let nU =
          !tW &&
          !er &&
          !!ta &&
          ("BUY" === ta.direction || "SELL" === ta.direction) &&
          !t_ &&
          !tR &&
          !nC;
        a.useEffect(() => {
          "result" !== tr || !nU || tb || tk || nM.current();
        }, [tr, nU, null == ta ? void 0 : ta.id, tb, tk]);
        let nI = a.useMemo(() => {
            if (!ta || null == tQ) return null;
            let e = (0, e$.VA)(ta, tQ, (0, j.xf)(ta.symbol).pip || 1e-4);
            return e ? e.pips : null;
          }, [ta, tQ]),
          nO = async () => {
            if (!ta) return;
            tO(!0);
            let e = await eM({
              symbol: ta.symbol,
              timeframe: ta.timeframe,
            }).catch(() => ({ ok: !1, error: ev("toast.unreachable") }));
            if ((tO(!1), !e.ok)) {
              let t = await eC(ta.symbol, ta.timeframe, e9(ta)).catch(
                () => null,
              );
              return (null == t ? void 0 : t.withdrawn)
                ? void rq()
                : void o.toast.error(e.error);
            }
            (tU(!1),
              o.toast.success(
                ev("toast.tradeClosed", {
                  price: e.closePrice.toFixed(ta.decimals),
                  pips: ""
                    .concat(e.closePips > 0 ? "+" : "")
                    .concat(e.closePips.toFixed(1)),
                }),
              ),
              rB(),
              ec.refresh());
          },
          nz =
            null == nR
              ? null
              : nR < 6e4
                ? ev("age.justNow")
                : nR < 36e5
                  ? ev("age.min", { count: Math.floor(nR / 6e4) })
                  : nR < 864e5
                    ? ev("age.h", { count: Math.floor(nR / 36e5) })
                    : ev("age.d", { count: Math.floor(nR / 864e5) });
        return tj
          ? (0, n.jsxs)("div", {
              className: "space-y-2",
              children: [
                (0, n.jsxs)(
                  i.P.div,
                  {
                    initial: { opacity: 0 },
                    animate: { opacity: 1 },
                    className: "space-y-2",
                    children: [
                      (0, n.jsxs)("div", {
                        translate: "no",
                        children: [
                          (0, n.jsx)(S.fE, {
                            pair: eD,
                            onPairChange: rt,
                            timeframe: t6,
                            onTimeframeChange: t9,
                            timeframes: S.GW,
                          }),
                          (0, n.jsx)("div", {
                            className: "mt-2 h-px",
                            style: {
                              background:
                                "rgba(var(--ov-rgb, 255,255,255),0.16)",
                              WebkitMaskImage:
                                "linear-gradient(to right, transparent, #000 4%, #000 96%, transparent)",
                              maskImage:
                                "linear-gradient(to right, transparent, #000 4%, #000 96%, transparent)",
                            },
                          }),
                        ],
                      }),
                      (0, n.jsxs)("div", {
                        ref: nt,
                        translate: "no",
                        className:
                          "!mt-2.5 grid grid-cols-1 items-start gap-2 xl:grid-cols-[minmax(0,1fr)_1px_minmax(0,420px)] xl:gap-3",
                        children: [
                          "preparing" === tr
                            ? (0, n.jsx)(P.ChartCardSkeleton, {
                                height: r8 && r7 ? r7 - 12 - 26 : null,
                              })
                            : (0, n.jsx)(L.d, {
                                zoneStyle: el,
                                symbol: eD,
                                timeframe: t6,
                                overlay: nA
                                  ? (function (e, t, r) {
                                      if (
                                        !t ||
                                        "loading" === r ||
                                        "preparing" === r
                                      )
                                        return null;
                                      let n = [
                                        {
                                          kind: "entry",
                                          price: t.entry,
                                          label: "ENTRY",
                                        },
                                        t.stopAtEntry
                                          ? {
                                              kind: "be",
                                              price: t.stopLoss,
                                              label: "BE",
                                            }
                                          : {
                                              kind: "sl",
                                              price: t.stopLoss,
                                              label: "SL",
                                            },
                                        {
                                          kind: "tp1",
                                          price: t.takeProfit1,
                                          label: "TP1",
                                        },
                                        ...(null != t.takeProfit2
                                          ? [
                                              {
                                                kind: "tp2",
                                                price: t.takeProfit2,
                                                label: "TP2",
                                              },
                                            ]
                                          : []),
                                      ];
                                      return {
                                        ...(null != e
                                          ? e
                                          : { zones: [], markers: [] }),
                                        trade: !0,
                                        levels: n,
                                        plannedOnly: !1,
                                        agentTrade: void 0,
                                        entryReached: !1,
                                        signalAt: Math.floor(
                                          Date.parse(t.at) / 1e3,
                                        ),
                                      };
                                    })(null, nd, tr)
                                  : nC && "result" === tr
                                    ? null
                                    : na,
                                hideAdminPlan: er,
                                marketMap: !er,
                                marketMapReveal:
                                  "loading" === tr
                                    ? rA
                                    : "result" !== tr || !ta || nC || nA
                                      ? "none"
                                      : "all",
                                onMarketMap: rw,
                                revealDrawings:
                                  tG || ("result" === tr && !nC && !nA),
                                drawingsOverride: "loading" === tr ? rP : null,
                                cursor: "loading" === tr ? rb : null,
                                onCursorArrive: rS,
                                scope: tW ? "demo" : "level",
                                clipLastN:
                                  tW &&
                                  null !=
                                    (H =
                                      null == tY ? void 0 : tY.hideLastCandles)
                                    ? H
                                    : 0,
                                clipAfterTime:
                                  tW &&
                                  null !=
                                    (G = null == tY ? void 0 : tY.hideAfterTime)
                                    ? G
                                    : 0,
                                fakeLive: rK,
                                analyzing: "loading" === tr,
                                beam: (null != (X = eZ[eW.agentIdx])
                                  ? X
                                  : eZ[0]
                                ).accent.bright,
                                matchHeight: r8 ? r7 : null,
                                showProfitTool: !!ta,
                                onPrice: r0,
                                onUpdated: (e) => tc((t) => Math.max(t, e)),
                                onCandleTime: td,
                                showStatus: !0,
                                updatedLabel: nL ? (0, eq.cf)(nL) : void 0,
                                staleMs: nS ? null : n_,
                                sessionLabel: nL ? (0, eq.ml)(nP, eD) : void 0,
                                marketClosed: !!nL && (0, eq.by)(nP, eD),
                              }),
                          (0, n.jsx)("div", {
                            "aria-hidden": !0,
                            className: "hidden self-stretch bg-border xl:block",
                          }),
                          (0, n.jsx)("aside", {
                            ref: r6,
                            className:
                              "xl:flex xl:flex-col xl:items-stretch xl:min-h-[calc(100dvh-15.5625rem)] xl:[&>*]:min-h-0 xl:[&>*]:flex-1",
                            style: r8 && nr ? { minHeight: nr } : void 0,
                            children: (0, n.jsx)(e4, {
                              fill: r8,
                              children: (0, n.jsx)(s.N, {
                                mode: "wait",
                                initial: !1,
                                children: (0, n.jsx)(
                                  i.P.div,
                                  {
                                    className:
                                      "xl:flex xl:min-h-0 xl:flex-1 xl:flex-col xl:[&>*]:min-h-0 xl:[&>*]:flex-1",
                                    initial: {
                                      opacity: 0,
                                      y: 12,
                                      filter: "blur(6px)",
                                    },
                                    animate: {
                                      opacity: 1,
                                      y: 0,
                                      filter: "blur(0px)",
                                      transition: {
                                        duration: 0.42,
                                        ease: [0.22, 1, 0.36, 1],
                                      },
                                    },
                                    exit: {
                                      opacity: 0,
                                      y: -8,
                                      filter: "blur(4px)",
                                      transition: {
                                        duration: 0.18,
                                        ease: [0.4, 0, 1, 1],
                                      },
                                    },
                                    children: rD.open
                                      ? (0, n.jsx)(I.X, {
                                          orb: rD.orb,
                                          level: rD.level,
                                          step: r4,
                                          centered:
                                            "listening" === r4 ||
                                            "heard" === r4,
                                          side:
                                            "result" === r4 && ta
                                              ? "BUY" === ta.direction
                                                ? "buy"
                                                : "SELL" === ta.direction
                                                  ? "sell"
                                                  : null
                                              : null,
                                          fill: r8,
                                          onClose: rD.close,
                                          closeLabel: ev("voice.close"),
                                          onListen:
                                            "done" === rD.step
                                              ? () =>
                                                  rD.listenAgain({
                                                    windowMs: e6,
                                                    closeWhenSilent: !1,
                                                  })
                                              : void 0,
                                          listenLabel: ev("voice.again"),
                                          children:
                                            "analyzing" === r4
                                              ? (0, n.jsx)(w.xA, {
                                                  voice: !0,
                                                  agents: eZ,
                                                  detail: eW.detail,
                                                  scanning: eW.scanning,
                                                  agentIdx: eW.agentIdx,
                                                  agentOrder: tK,
                                                  typeMs: 9,
                                                })
                                              : "result" === r4 && ta
                                                ? (0, n.jsx)("div", {
                                                    className:
                                                      "flex min-h-0 flex-1 flex-col [&>*]:flex-1",
                                                    children: (0, n.jsx)(
                                                      e_.ke,
                                                      {
                                                        result: ta,
                                                        grade: et
                                                          ? ta.drawnGrade
                                                          : void 0,
                                                        instant: !0,
                                                        saving: tk,
                                                        saved: tb,
                                                        onSave: rF,
                                                        livePrice: tQ,
                                                        onStartNew: () => {
                                                          (rD.close(), rB());
                                                        },
                                                      },
                                                    ),
                                                  })
                                                : null,
                                        })
                                      : "preparing" === tr
                                        ? (0, n.jsx)(P.RailCardSkeleton, {
                                            next: t5,
                                          })
                                        : "loading" === tr
                                          ? (0, n.jsx)(w.xA, {
                                              agents: eZ,
                                              detail: eW.detail,
                                              scanning: eW.scanning,
                                              agentIdx: eW.agentIdx,
                                              agentOrder: tK,
                                              typeMs: 9,
                                            })
                                          : ny
                                            ? (0, n.jsx)(e_.n4, {})
                                            : nA && nd
                                              ? (0, n.jsx)(e_.Wb, {
                                                  trade: nd,
                                                  livePrice: tQ,
                                                  busy:
                                                    r3 ||
                                                    !!(null == nv
                                                      ? void 0
                                                      : nv.busy),
                                                  onRun: () => {
                                                    (nw(nd.ruleId), rR());
                                                  },
                                                })
                                              : ta && "result" === tr
                                                ? (0, n.jsx)(e_.ke, {
                                                    result: ta,
                                                    grade: et
                                                      ? ta.drawnGrade
                                                      : void 0,
                                                    instant: ra,
                                                    saving: tk,
                                                    saved: tb,
                                                    onSave: rF,
                                                    livePrice: tQ,
                                                    onCloseTrade: nU
                                                      ? () => tU(!0)
                                                      : void 0,
                                                    share:
                                                      nU && tF
                                                        ? {
                                                            pair: ta.symbol,
                                                            timeframe:
                                                              ta.timeframe,
                                                            analysisTime:
                                                              ta.createdAt,
                                                            resultId: ta.id,
                                                            seen: "tp1",
                                                          }
                                                        : void 0,
                                                    onStartNew: () => {
                                                      tW ||
                                                      !ta ||
                                                      ("BUY" !== ta.direction &&
                                                        "SELL" !==
                                                          ta.direction) ||
                                                      t_ ||
                                                      tR
                                                        ? rB()
                                                        : tC(!0);
                                                    },
                                                    freshness:
                                                      nz && nC
                                                        ? {
                                                            ageLabel: nz,
                                                            stale: !0,
                                                            reason:
                                                              nj > 0 &&
                                                              null != th &&
                                                              nj > th
                                                                ? "update"
                                                                : "clock",
                                                            onRefresh: () =>
                                                              rR(),
                                                            refreshing: r3,
                                                          }
                                                        : null,
                                                  })
                                                : ee
                                                  ? (0, n.jsx)(U, {})
                                                  : (0, n.jsx)(R.c, {
                                                      symbol: eD,
                                                      onRun: () => rR(),
                                                      loading: r3,
                                                      voice:
                                                        rE && rD.supported
                                                          ? {
                                                              onStart: rD.start,
                                                              label:
                                                                ev("voice.mic"),
                                                            }
                                                          : void 0,
                                                    }),
                                  },
                                  rD.open
                                    ? "voice"
                                    : "preparing" === tr
                                      ? "preparing"
                                      : "loading" === tr
                                        ? "loading"
                                        : ny
                                          ? "delivering"
                                          : nA
                                            ? "missed:".concat(
                                                null == nd ? void 0 : nd.ruleId,
                                              )
                                            : ta && "result" === tr
                                              ? "result"
                                              : "idle",
                                ),
                              }),
                            }),
                          }),
                        ],
                      }),
                    ],
                  },
                  "surface",
                ),
                (0, n.jsx)("p", {
                  className:
                    "pt-2 text-center text-[12.5px] text-muted-foreground/70",
                  children: ev("page.risk"),
                }),
                tM &&
                  ta &&
                  (0, n.jsx)(eQ, {
                    pips: nI,
                    busy: tI,
                    onConfirm: nO,
                    onClose: () => !tI && tU(!1),
                  }),
                tT &&
                  (0, n.jsx)(eJ, {
                    onConfirm: () => {
                      (tC(!1), rB({ release: !0 }));
                    },
                    onClose: () => tC(!1),
                  }),
                t_ &&
                  ta &&
                  tL &&
                  !tR &&
                  (0, n.jsx)(ez.O, {
                    result: ta,
                    outcome: t_,
                    hitPrice: tL.price,
                    pips: tL.pips,
                    partialThenStopped: !!tL.partial,
                    saving: tk,
                    share:
                      tW || er
                        ? void 0
                        : {
                            pair: ta.symbol,
                            timeframe: ta.timeframe,
                            analysisTime: ta.createdAt,
                            resultId: ta.id,
                            seen: "end",
                          },
                    onViewResults: async () => {
                      (tb || (await rF()), tS(null), rB(), ec.push("/history"));
                    },
                    onClose: () => {
                      (tS(null), rB());
                    },
                  }),
                tR &&
                  (0, n.jsx)(eV, {
                    cancellation: tR,
                    onViewDetails: () => {
                      (rB(), ec.push("/history"));
                    },
                    onClose: () => rB(),
                  }),
              ],
            })
          : (0, n.jsx)(eH.DF, { rail: ti });
      }
      function e4(e) {
        let { fill: t, children: r } = e,
          l = a.useRef(null),
          [s, o] = a.useState(null);
        return (
          a.useEffect(() => {
            let e = l.current;
            if (!e || t) return;
            let r = new ResizeObserver(() => o(e.offsetHeight));
            return (r.observe(e), o(e.offsetHeight), () => r.disconnect());
          }, [t]),
          (0, n.jsx)(i.P.div, {
            className:
              "card-surface signal-card card-hold xl:flex xl:min-h-0 xl:flex-1 xl:flex-col",
            animate: t || null == s ? void 0 : { height: s },
            transition: { type: "spring", stiffness: 240, damping: 30 },
            children: (0, n.jsx)("div", {
              ref: l,
              className: "xl:flex xl:min-h-0 xl:flex-1 xl:flex-col",
              children: r,
            }),
          })
        );
      }
      let e6 = 12e4;
      async function e8(e, t) {
        let r = new AbortController(),
          n = () => r.abort(),
          a = setTimeout(n, 12e3);
        t.addEventListener("abort", n, { once: !0 });
        try {
          let t,
            n = await (0, eA.Cw)();
          try {
            t = Intl.DateTimeFormat().resolvedOptions().timeZone || void 0;
          } catch (e) {
            t = void 0;
          }
          let a = await fetch("/api/voice/understand", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ ...e, alerts: n, ...(t ? { tz: t } : {}) }),
            signal: r.signal,
          });
          if (!a.ok) return null;
          return (function (e) {
            if (
              !e ||
              "object" != typeof e ||
              !ev.includes(e.action) ||
              !ek.includes(e.language)
            )
              return null;
            let t = eb.includes(e.pair) ? e.pair : null,
              r = ey.includes(e.timeframe) ? e.timeframe : null,
              n = "string" == typeof e.reply ? e.reply.trim() : "";
            return "analyze" === e.action || n
              ? "analyze" === e.action
                ? {
                    action: "analyze",
                    pair: t,
                    timeframe: r,
                    language: e.language,
                    reply: "",
                  }
                : {
                    action: e.action,
                    pair: t,
                    timeframe: r,
                    language: e.language,
                    reply: n,
                  }
              : null;
          })((await a.json()).decision);
        } catch (e) {
          return null;
        } finally {
          (clearTimeout(a), t.removeEventListener("abort", n));
        }
      }
      function e9(e) {
        var t, r;
        return {
          direction: e.direction,
          entry: e.entry,
          stopLoss: e.stopLoss,
          takeProfit1: e.takeProfit1,
          takeProfit2: e.takeProfit2,
          issuedAt: null != (t = e.issuedAt) ? t : e.createdAt,
          drawnTradeId: null != (r = e.drawnTradeId) ? r : null,
        };
      }
      function e7(e, t) {
        return !e ||
          t ||
          "BUY" === e.direction ||
          "SELL" === e.direction ||
          !e.plannedLevels ||
          e.plannedLevels.shown
          ? e
          : { ...e, plannedLevels: null };
      }
    },
    91448: (e) => {
      e.exports = {
        overlay: "share-trade_overlay__KhMDa",
        card: "share-trade_card__GliAe",
        close: "share-trade_close__X_geP",
        title: "share-trade_title__q_Ggy",
        sub: "share-trade_sub__oSdet",
        frame: "share-trade_frame__VuDm7",
        preview: "share-trade_preview__rPOOi",
        note: "share-trade_note__VysvO",
        pulse: "share-trade_pulse__ZzVKl",
        retry: "share-trade_retry__aQKyw",
        actions: "share-trade_actions__5OU1J",
        pair: "share-trade_pair__qeRoD",
        primary: "share-trade_primary__TI0Pi",
        secondary: "share-trade_secondary__OOZH2",
        glyph: "share-trade_glyph__2ZFtm",
      };
    },
    92790: (e) => {
      e.exports = {
        overlay: "trade-cancelled-popup_overlay__6FeJb",
        card: "trade-cancelled-popup_card__pPOTd",
        close: "trade-cancelled-popup_close__ZDHNH",
        hero: "trade-cancelled-popup_hero__M7XPK",
        statusRing: "trade-cancelled-popup_statusRing__VHmoI",
        banMark: "trade-cancelled-popup_banMark__GC_7n",
        stopMark: "trade-cancelled-popup_stopMark__BnFvX",
        title: "trade-cancelled-popup_title__1T59w",
        subtitle: "trade-cancelled-popup_subtitle__bHbyS",
        desc: "trade-cancelled-popup_desc__hXi7H",
        plates: "trade-cancelled-popup_plates__gU4UG",
        plate: "trade-cancelled-popup_plate__5q_9q",
        tradeBox: "trade-cancelled-popup_tradeBox__Wpt6W",
        tradeHead: "trade-cancelled-popup_tradeHead__PqLnt",
        pair: "trade-cancelled-popup_pair__w8NYS",
        side: "trade-cancelled-popup_side__Xe9UO",
        buy: "trade-cancelled-popup_buy__Ey_Ly",
        sell: "trade-cancelled-popup_sell__uu6K1",
        row: "trade-cancelled-popup_row__H3OzV",
        pipsBox: "trade-cancelled-popup_pipsBox__Zr1JQ",
        pipsLabel: "trade-cancelled-popup_pipsLabel__U5UDx",
        pipsValue: "trade-cancelled-popup_pipsValue__v3gst",
        pipsUp: "trade-cancelled-popup_pipsUp__6_w5p",
        pipsDown: "trade-cancelled-popup_pipsDown__hDXxB",
        stamp: "trade-cancelled-popup_stamp___RzP0",
        button: "trade-cancelled-popup_button__n9J0b",
      };
    },
    94941: (e, t, r) => {
      "use strict";
      r.d(t, { d: () => d });
      var n = r(95155),
        a = r(12115),
        l = r(81895),
        i = r(85860),
        s = r(1816),
        o = r(64269),
        c = r(93059);
      let u = {
        "New York Session": "session.newYork",
        "London Session": "session.london",
        "Asian Session": "session.asia",
        "Sydney Session": "session.sydney",
        "Market Closed": "session.closed",
      };
      function d(e) {
        let {
            symbol: t,
            timeframe: r,
            overlay: s = null,
            onCandles: o,
            height: c = 520,
            matchHeight: u = null,
            showProfitTool: d = !1,
            onPrice: f,
            onUpdated: m,
            onCandleTime: h,
            updatedLabel: g,
            staleMs: x = null,
            sessionLabel: v,
            marketClosed: b = !1,
            showStatus: y = !1,
            revealDrawings: k = !0,
            drawingsOverride: w = null,
            fillHeight: A = !1,
            analyzing: j = !1,
            beam: N = "#ffd13f",
            footer: _,
            scope: S = "level",
            hideAdminPlan: L = !1,
            clipLastN: P = 0,
            clipAfterTime: R = 0,
            fakeLive: E = null,
            header: T,
            zoneStyle: C,
            marketMap: M = !1,
            marketMapReveal: U = "none",
            onMarketMap: I,
            cursor: O = null,
            onCursorArrive: z,
          } = e,
          D = (function (e, t) {
            let r =
                arguments.length > 2 && void 0 !== arguments[2]
                  ? arguments[2]
                  : "level",
              [n, l] = a.useState([]);
            return (
              a.useEffect(() => {
                let n = !0;
                l([]);
                let a = async () => {
                  try {
                    let a = await fetch(
                      "/api/chart-plan?pair="
                        .concat(encodeURIComponent(e), "&timeframe=")
                        .concat(encodeURIComponent(t), "&scope=")
                        .concat(r),
                      { cache: "no-store" },
                    );
                    if (!a.ok) return;
                    let i = await a.json();
                    n && Array.isArray(i.drawings) && l(i.drawings);
                  } catch (e) {}
                };
                a();
                let i = setInterval(a, 6e4);
                return () => {
                  ((n = !1), clearInterval(i));
                };
              }, [e, t, r]),
              n
            );
          })(t, r, S),
          [F, B] = a.useState(null),
          q = a.useRef(z);
        q.current = z;
        let Y = a.useCallback((e) => {
            var t;
            return null == (t = q.current) ? void 0 : t.call(q, e);
          }, []),
          W = a.useMemo(
            () => (L ? [] : null != w ? w : k ? D : []),
            [D, w, k, L],
          ),
          [V, H] = a.useState(
            () => window.matchMedia("(max-width: 639px)").matches,
          );
        a.useLayoutEffect(() => {
          let e = window.matchMedia("(max-width: 639px)"),
            t = () => H(e.matches);
          return (
            t(),
            e.addEventListener("change", t),
            () => e.removeEventListener("change", t)
          );
        }, []);
        let [G, X] = a.useState(350);
        a.useLayoutEffect(() => {
          let e = () =>
            X(
              (function () {
                if ("undefined" == typeof document) return 350;
                let e = document.createElement("div");
                ((e.className = "h-chart-phone"),
                  (e.style.cssText =
                    "position:absolute;visibility:hidden;pointer-events:none;width:0;"),
                  document.body.appendChild(e));
                let t = e.offsetHeight;
                return (e.remove(), t > 0 ? t : 350);
              })(),
            );
          e();
          let t = window.matchMedia("(orientation: portrait)");
          return (
            t.addEventListener("change", e),
            () => t.removeEventListener("change", e)
          );
        }, []);
        let Z = 55 * !!T,
          J = y || g ? 26 : 0,
          Q = V
            ? A
              ? Math.max(360, Math.round(c - Z - J))
              : G
            : u && u > 0
              ? Math.max(400, Math.round(u - 12 - Z - J))
              : c;
        return (0, n.jsx)(p, {
          header: T,
          analyzing: j,
          beam: N,
          footer: _,
          showStatus: y,
          updatedLabel: g,
          staleMs: x,
          sessionLabel: v,
          marketClosed: b,
          above: (0, n.jsx)(i.g5, {
            api: F,
            target: O,
            onArrive: Y,
            mouse: "hud",
          }),
          bleed: !0,
          children: (0, n.jsx)(l.C, {
            zoneStyle: C,
            marketMap: M && 0 === W.length,
            marketMapReveal: U,
            onMarketMap: I,
            symbol: t,
            timeframe: r,
            height: Q,
            overlay: s,
            onCandles: o,
            drawings: W,
            drawingsAnimate: null != w,
            showVolume: !1,
            clipLastN: P,
            clipAfterTime: R,
            fakeLive: E,
            livePrice: !0,
            onApi: B,
            onMeta: (e) => {
              (Number.isFinite(e.updatedAt) && (null == m || m(e.updatedAt)),
                Number.isFinite(e.lastCandleTime) &&
                  (null == h || h(e.lastCandleTime)),
                Number.isFinite(e.last) &&
                  e.last > 0 &&
                  (null == f || f(e.last)));
            },
          }),
        });
      }
      function p(e) {
        let {
            children: t,
            header: r,
            analyzing: a = !1,
            beam: l = "#ffd13f",
            footer: i,
            showStatus: d = !1,
            updatedLabel: p,
            staleMs: f = null,
            sessionLabel: m,
            marketClosed: h = !1,
            above: g,
            bleed: x = !1,
          } = e,
          v = (0, s.kj)(c.Q);
        return (0, n.jsxs)("div", {
          className: (0, o.cn)(
            "relative overflow-hidden bg-background pb-2 sm:pb-3",
            x
              ? "-mx-3 rounded-none sm:mx-0 sm:rounded-[var(--radius)]"
              : "rounded-[var(--radius)]",
          ),
          children: [
            r && (0, n.jsx)("div", { className: "relative z-10", children: r }),
            r &&
              (0, n.jsx)("div", {
                className: "my-2 h-px",
                style: {
                  background: "rgba(var(--ov-rgb, 255,255,255),0.16)",
                  WebkitMaskImage:
                    "linear-gradient(to right, transparent, #000 8%, #000 92%, transparent)",
                  maskImage:
                    "linear-gradient(to right, transparent, #000 8%, #000 92%, transparent)",
                },
              }),
            (0, n.jsxs)("div", {
              className: "relative",
              dir: "ltr",
              children: [
                t,
                a &&
                  (0, n.jsx)("div", {
                    className:
                      "pointer-events-none absolute inset-0 z-10 flex overflow-hidden",
                    style: {
                      WebkitMaskImage:
                        "radial-gradient(ellipse 78% 78% at 50% 50%, #000 42%, rgba(0,0,0,0.45) 76%, transparent 100%)",
                      maskImage:
                        "radial-gradient(ellipse 78% 78% at 50% 50%, #000 42%, rgba(0,0,0,0.45) 76%, transparent 100%)",
                    },
                    children: Array.from({ length: 22 }).map((e, t) =>
                      (0, n.jsx)(
                        "span",
                        {
                          className: "chart-wave-slice h-full flex-1",
                          style: {
                            animationDelay: "".concat(0.05 * t, "s"),
                            background:
                              "radial-gradient(ellipse 62% 96% at 50% 50%, ".concat(
                                l,
                                "24, transparent 72%)",
                              ),
                            marginInline: "-3%",
                          },
                        },
                        t,
                      ),
                    ),
                  }),
                g,
              ],
            }),
            i
              ? (0, n.jsx)("div", { className: "mt-2 px-2.5", children: i })
              : d || p
                ? (0, n.jsx)("div", {
                    className:
                      "mt-1.5 flex min-h-[14px] items-center gap-2 whitespace-nowrap px-2.5 text-[10.5px] font-normal tracking-[-0.3px] text-white/50",
                    children: p
                      ? (0, n.jsxs)(n.Fragment, {
                          children: [
                            (0, n.jsxs)("span", {
                              className: "flex items-center gap-1.5",
                              children: [
                                (0, n.jsx)("span", {
                                  className: h
                                    ? "h-[6px] w-[6px] rounded-full bg-white/30"
                                    : null != f
                                      ? "h-[6px] w-[6px] rounded-full bg-[#e0a33a]"
                                      : "h-[6px] w-[6px] rounded-full bg-[#11c987]",
                                }),
                                (0, n.jsx)("span", {
                                  className:
                                    null == f || h
                                      ? "tabular-nums"
                                      : "tabular-nums text-[#e0a33a]",
                                  children: h
                                    ? v("status.updated", { time: p })
                                    : null != f
                                      ? v("status.delayed", {
                                          age: (function (e, t) {
                                            let r = Math.round(e / 6e4);
                                            return r < 1
                                              ? t("status.underMinute")
                                              : r < 60
                                                ? t("status.min", { count: r })
                                                : t("status.h", {
                                                    count: Math.round(r / 60),
                                                  });
                                          })(f, v),
                                          time: p,
                                        })
                                      : v("status.live", { time: p }),
                                }),
                              ],
                            }),
                            m &&
                              (0, n.jsxs)(n.Fragment, {
                                children: [
                                  (0, n.jsx)("span", {
                                    className: "h-2.5 w-px bg-white/[0.22]",
                                  }),
                                  (0, n.jsxs)("span", {
                                    className: "flex items-center gap-1",
                                    children: [
                                      (0, n.jsxs)("svg", {
                                        viewBox: "0 0 36 36",
                                        fill: "none",
                                        className:
                                          "h-3 w-3 text-white opacity-[0.45]",
                                        children: [
                                          (0, n.jsx)("circle", {
                                            cx: "18",
                                            cy: "18",
                                            r: "14.4",
                                            stroke: "currentColor",
                                            strokeWidth: "3.15",
                                          }),
                                          (0, n.jsx)("path", {
                                            d: "M18 9.4V18L24.2 21.4",
                                            stroke: "currentColor",
                                            strokeWidth: "3.15",
                                            strokeLinecap: "round",
                                            strokeLinejoin: "round",
                                          }),
                                        ],
                                      }),
                                      (0, n.jsx)("span", {
                                        children: u[m] ? v(u[m]) : m,
                                      }),
                                    ],
                                  }),
                                ],
                              }),
                          ],
                        })
                      : (0, n.jsxs)(n.Fragment, {
                          children: [
                            (0, n.jsxs)("span", {
                              className: "flex items-center gap-1.5",
                              children: [
                                (0, n.jsx)("span", {
                                  className:
                                    "h-[6px] w-[6px] shrink-0 animate-pulse rounded-full bg-white/[0.08]",
                                }),
                                (0, n.jsx)("span", {
                                  className:
                                    "h-[10px] w-[86px] animate-pulse rounded-[3px] bg-white/[0.08]",
                                }),
                              ],
                            }),
                            (0, n.jsx)("span", {
                              className: "h-2.5 w-px shrink-0 bg-white/[0.22]",
                            }),
                            (0, n.jsxs)("span", {
                              className: "flex items-center gap-1",
                              children: [
                                (0, n.jsx)("span", {
                                  className:
                                    "h-3 w-3 shrink-0 animate-pulse rounded-full bg-white/[0.08]",
                                }),
                                (0, n.jsx)("span", {
                                  className:
                                    "h-[10px] w-[98px] animate-pulse rounded-[3px] bg-white/[0.08]",
                                }),
                              ],
                            }),
                          ],
                        }),
                  })
                : null,
          ],
        });
      }
    },
  },
]);
