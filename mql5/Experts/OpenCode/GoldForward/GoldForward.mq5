#property strict
#property version   "1.11"
#property description "GoldForward: GoldDuo en mode graphique, compte demo uniquement."
#property description "Forward uniquement : InpAllowChart=true, sinon Testeur de strategies."
#property description "Entrees M15 et M5 11:00-11:45 NY, une position a la fois, priorite M15."
#property description "Plafond de sortie 16:45 NY, parametrable via InpUseExitCapNY."

#include <Trade/Trade.mqh>
#include <OpenCode/SharedStopBudget.mqh>

// Regles figees (piste A de pistes.md) : valeurs verifiees dans OnInit.
input int             InpRangeBars = 3;            // bougies M15 du range
input double          InpTargetMultiple = 1.5;     // TP = x le risque
input int             InpTimeoutSeconds = 28800;   // sortie forcee : 8 h depuis le fill
input int             InpCancelAfterSeconds = 7200;// ordres valables 10:15 -> 12:15 NY
input int             InpMaxFillsPerSession = 2;
input double          InpDailyHaltPct = 1.5;       // halte si pertes realisees >= x % equite
input int             InpMinRangeSpreadMult = 2;   // range >= x * demi-spread plancher
input int             InpRealArmHourNY = 11;       // arming des ordres reels (heure NY)

input group "Risque"
input double          InpRiskPercent = 0.75;        // perte au stop en % d'equite
input double          InpMaxLots = 15.0;           // plafond de securite
input bool            InpSharedStopBudget=false;   // garde partage demo (opt-in)

input group "Session"
input int             InpSessionHourNY = 9;        // ouverture New York (9:30)
input int             InpSessionMinuteNY = 30;
input group "Plafond de sortie NY (variante)"
input bool            InpUseExitCapNY = true;      // plafonner la sortie a HH:MM NY le jour du fill
input int             InpExitCapHourNY = 16;
input int             InpExitCapMinuteNY = 45;

input group "Mode graphique (forward demo)"
input bool            InpAllowChart = false;       // autoriser l'execution sur graphique (demo uniquement)
input ulong           InpMagic = 2026122010;

CTrade   g_trade;
CSharedStopBudget g_shared_budget;

// --- etat de la seance du jour ---
datetime g_session_date = 0;      // jour UTC vrai de la seance
datetime g_open_stamp = 0;        // stamp SERVEUR de l'ouverture NY
datetime g_arm_stamp = 0;
int g_fills_today = 0;
double g_day_start_equity = 0;
bool g_halted_logged = false;

bool IsTester()
{
   return (bool)MQLInfoInteger(MQL_TESTER);
}

// --------------------------------------------------- fuseaux et DST ---------
// Serveur OANDA TMS = Europe/Warsaw (UTC+1 hiver, UTC+2 ete, DST UE).
// Le moteur scelle travaille en UTC vrai : l'EA convertit.

datetime LastSunday(const int year, const int month, const int hour)
{
   // dernier dimanche du mois, a l'heure "hour" UTC
   int y = year, m = month + 1;
   if(m > 12) { m = 1; ++y; }
   MqlDateTime dt;
   dt.year = y; dt.mon = m; dt.day = 1;
   dt.hour = hour; dt.min = 0; dt.sec = 0;
   datetime next_first = StructToTime(dt);
   datetime last_day = next_first - 86400;
   MqlDateTime f;
   TimeToStruct(last_day, f);
   return last_day - f.day_of_week * 86400;
}

int WarsawOffset(const datetime utc)
{
   // DST UE : dernier dimanche de mars 01:00 UTC -> dernier dimanche d'octobre 01:00 UTC
   MqlDateTime t;
   TimeToStruct(utc, t);
   datetime start = LastSunday(t.year, 3, 1);
   datetime end = LastSunday(t.year, 10, 1);
   return (utc >= start && utc < end) ? 2 : 1;   // heures
}

datetime ServerToUtc(const datetime stamp)
{
   // heure ambiguë d'automne (02:xx serveur) : premire occurrence = heure d'ete
   return WarsawOffset(stamp - 7200) == 2 ? stamp - 7200 : stamp - 3600;
}

datetime NthSunday(const int year, const int month, const int nth, const int hour)
{
   MqlDateTime dt;
   dt.year = year; dt.mon = month; dt.day = 1;
   dt.hour = hour; dt.min = 0; dt.sec = 0;
   datetime first = StructToTime(dt);
   MqlDateTime f;
   TimeToStruct(first, f);
   int shift = (7 - f.day_of_week) % 7;
   return first + (shift + 7 * (nth - 1)) * 86400;
}

bool UsDst(const datetime utc)
{
   // 2e dimanche de mars 07:00 UTC -> 1er dimanche de novembre 06:00 UTC
   MqlDateTime t;
   TimeToStruct(utc, t);
   return (utc >= NthSunday(t.year, 3, 2, 7) && utc < NthSunday(t.year, 11, 1, 6));
}

int OnInit()
{
   if(!IsTester() && !InpAllowChart)
   {
      Print("BLOCKED: execution sur graphique refusee. Charger la version Testeur, ou mettre "
            "InpAllowChart=true (compte demo uniquement).");
      return INIT_FAILED;
   }
   if(!IsTester() &&
      (AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO ||
       AccountInfoString(ACCOUNT_SERVER) != "OANDATMS-MT5" ||
       AccountInfoInteger(ACCOUNT_LOGIN) != 62644067))
   {
      Print("BLOCKED: GoldForward exige le compte DEMO OANDATMS-MT5 62644067.");
      return INIT_FAILED;
   }
   if(_Symbol != "GOLD.pro" || _Period != PERIOD_M15)
   {
      Print("Symbole/période non supportes : GOLD.pro M15 requis.");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(InpRangeBars != 3 || InpTargetMultiple != 1.5 || InpTimeoutSeconds != 28800 ||
      InpCancelAfterSeconds != 7200 || InpMaxFillsPerSession != 2 ||
      InpDailyHaltPct != 1.5 || InpMinRangeSpreadMult != 2 ||
      InpRealArmHourNY != 11 ||
      InpSessionHourNY != 9 || InpSessionMinuteNY != 30 ||
      (InpRiskPercent != 0.75 && InpRiskPercent != 1.0) || InpMaxLots <= 0.0 ||
      InpExitCapHourNY != 16 || InpExitCapMinuteNY != 45)
   {
      Print("Parametres invalides.");
      return INIT_PARAMETERS_INCORRECT;
   }
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetAsyncMode(false);
   if(!g_trade.SetTypeFillingBySymbol(_Symbol))
   {
      Print("Politique de remplissage non supportee.");
      return INIT_FAILED;
   }
   PrintFormat("NY45GHOST v1.12 TESTEUR: risque=%.2f%% TP=%.2fx timeout=%ds maxFills=%d halt=%.2f%% arm=%02d:00 NY.",
               InpRiskPercent, InpTargetMultiple, InpTimeoutSeconds,
               InpMaxFillsPerSession, InpDailyHaltPct, InpRealArmHourNY);
   if(!IsTester())
      PrintFormat("GOLDFORWARD v1.11: compte DEMO 62644067 (OANDATMS-MT5), risque %.2f%%, "
                  "magic %I64u, Auto-trade terminal=%d, EA=%d.", InpRiskPercent, InpMagic,
                  (int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED), (int)MQLInfoInteger(MQL_TRADE_ALLOWED));
   Print("DUO_INIT");
   if(InpSharedStopBudget) SBGLogConfigured((long)InpMagic,_Symbol);
   return INIT_SUCCEEDED;
}

// ------------------------------------------------------------- utilitaires ---
double SpreadPrice()
{
   return (double)SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) * _Point;
}

double EngineHalfSpread()
{
   double s = SpreadPrice();
   double price = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   return 0.5 * MathMax(s, price * 1.0 / 10000.0);
}

double TickPrice(const double value)
{
   double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tick <= 0.0) return NormalizeDouble(value, _Digits);
   return NormalizeDouble(MathRound(value / tick) * tick, _Digits);
}

// TP : 1,5 x la distance réelle entre le prix demandé et le SL
double Target(const double entry, const double stop)
{
   return TickPrice(entry + InpTargetMultiple * (entry - stop));
}

// Echeance de sortie : fill + 8 h. Si elle tombe apres la fermeture hebdo
// (vendredi >= 16:45 NY), elle est ramenee a vendredi 16:45 NY (regle
// pre-enregistree). Sinon, sortie au premier tick executable apres l'echeance.
datetime ExitDeadline(const datetime fill_stamp)
{
   datetime deadline = fill_stamp + InpTimeoutSeconds;
   datetime utc = ServerToUtc(deadline);
   int ny_off = UsDst(utc) ? -4 : -5;
   datetime ny_pseudo = utc + ny_off * 3600;      // horloge NY encodee comme UTC
   MqlDateTime t;
   TimeToStruct(ny_pseudo, t);
   if(t.day_of_week == 5 && (t.hour > 16 || (t.hour == 16 && t.min >= 45)))
   {
      datetime ny_1645 = ny_pseudo - ((t.hour - 16) * 3600 + (t.min - 45) * 60 + t.sec);
      datetime utc_cap = ny_1645 - ny_off * 3600;
      deadline = utc_cap + WarsawOffset(utc_cap) * 3600;
   }
   return deadline;
}

bool OwnPosition(ulong &ticket, datetime &entry_time)
{
   ticket = 0; entry_time = 0;
   for(int i = PositionsTotal() - 1; i >= 0; --i)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0 || PositionGetInteger(POSITION_MAGIC) != (long)InpMagic)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol)
         continue;
      ticket = t;
      entry_time = (datetime)PositionGetInteger(POSITION_TIME);
      return true;
   }
   return false;
}

double RealizedProfitToday(const datetime day_start_utc)
{
   // toutes les operations du jour : profits + swaps + commissions (IN et OUT)
   datetime stamp_start = day_start_utc + WarsawOffset(day_start_utc) * 3600;
   double profit = 0.0;
   if(!HistorySelect(stamp_start, TimeCurrent()))
      return -DBL_MAX;
   for(int i = HistoryDealsTotal() - 1; i >= 0; --i)
   {
      ulong ticket = HistoryDealGetTicket(i);
      if(ticket == 0 || HistoryDealGetInteger(ticket, DEAL_MAGIC) != (long)InpMagic)
         continue;
      if(HistoryDealGetString(ticket, DEAL_SYMBOL) != _Symbol)
         continue;
      profit += HistoryDealGetDouble(ticket, DEAL_PROFIT)
              + HistoryDealGetDouble(ticket, DEAL_SWAP)
              + HistoryDealGetDouble(ticket, DEAL_COMMISSION)
              + HistoryDealGetDouble(ticket, DEAL_FEE);
   }
   return profit;
}

double LotsForStopRisk(const double entry, const double stop)
{
   double tick_size = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double tick_value = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tick_size <= 0.0 || tick_value <= 0.0)
      return 0.0;
   double risk_money = AccountInfoDouble(ACCOUNT_EQUITY) * InpRiskPercent / 100.0;
   double loss_per_lot = MathAbs(entry - stop) / tick_size * tick_value;
   if(loss_per_lot <= 0.0)
      return 0.0;
   double lots = risk_money / loss_per_lot;
   double max_notional_lots = 10.0 * AccountInfoDouble(ACCOUNT_EQUITY)
                            / (entry * SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE));
   lots = MathMin(lots, max_notional_lots);
   lots = MathMin(lots, InpMaxLots);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(step > 0.0)
      lots = MathFloor(lots / step) * step;
   if(lots < vmin)
      return 0.0;
   return lots;
}

bool DailyHalted()
{
   double realized = RealizedProfitToday(g_session_date);
   double limit = g_day_start_equity * InpDailyHaltPct / 100.0;
   if(realized <= -limit)
   {
      if(!g_halted_logged)
      {
         PrintFormat("NY45GHOST: halte journaliere (realise %.2f <= -%.2f).", realized, limit);
         g_halted_logged = true;
      }
      return true;
   }
   return false;
}

// Injected only into the separate tester variant by run_ny45_duo.py.
datetime DailyExitDeadline(const datetime entered)
{
   datetime original = ExitDeadline(entered);
   if(!InpUseExitCapNY)
      return original;
   datetime utc = ServerToUtc(entered);
   int ny_offset = UsDst(utc) ? 4 : 5;
   MqlDateTime day;
   TimeToStruct(utc - ny_offset*3600, day);
   day.hour = InpExitCapHourNY;
   day.min = InpExitCapMinuteNY;
   day.sec = 0;
   datetime limit_utc = StructToTime(day) + ny_offset*3600;
   datetime limit = limit_utc + WarsawOffset(limit_utc)*3600;
   return (limit > entered && limit < original) ? limit : original;
}

void CloseAtCutoff(const ulong ticket, const datetime now, const datetime due)
{
   static ulong last_refused = 0;
   bool sent = g_trade.PositionClose(ticket);
   uint code = g_trade.ResultRetcode();
   if(sent && code == TRADE_RETCODE_DONE)
      PrintFormat("DUO_CUTOFF_DONE deal=%I64u due=%s at=%s", g_trade.ResultDeal(),
                  TimeToString(due, TIME_DATE|TIME_SECONDS), TimeToString(now, TIME_DATE|TIME_SECONDS));
   else if(ticket != last_refused)
   {
      last_refused = ticket;
      PrintFormat("DUO_CUTOFF_REFUSED ticket=%I64u retcode=%u at=%s", ticket, code,
                  TimeToString(now, TIME_DATE|TIME_SECONDS));
   }
}

// Appended to the pinned Ghost utility layer by run_ny45_duo.py.
struct DuoSide
{
   double entry, sl, tp;
   bool shadow_filled, consumed, armed;
};

struct DuoEngine
{
   DuoSide buy, sell;
   datetime cutoff, ghost_deadline;
   bool prepared, valid;
   int ghost;
};

DuoEngine g_m15, g_m5;
datetime g_duo_exit = 0;
bool g_uncertain = false;

void ResetEngine(DuoEngine &engine, const int seconds)
{
   ZeroMemory(engine);
   engine.cutoff = g_open_stamp + InpRangeBars * seconds + InpCancelAfterSeconds;
}

void SetSide(DuoSide &side, const double entry, const double stop)
{
   side.entry = TickPrice(entry);
   side.sl = TickPrice(stop);
   side.tp = Target(side.entry, side.sl);
}

void PrepareEngine(DuoEngine &engine, const ENUM_TIMEFRAMES tf)
{
   double high = 0, low = 0;
   for(int i = 0; i < InpRangeBars; ++i)
   {
      int shift = iBarShift(_Symbol, tf, g_open_stamp + i * PeriodSeconds(tf), true);
      if(shift <= 0)
         return;
      double hi = iHigh(_Symbol, tf, shift), lo = iLow(_Symbol, tf, shift);
      if(lo <= 0 || hi < lo)
         return;
      high = i == 0 ? hi : MathMax(high, hi);
      low = i == 0 ? lo : MathMin(low, lo);
   }
   engine.prepared = true;
   double hs = EngineHalfSpread(), spread = SpreadPrice();
   if(hs <= 0 || high - low < InpMinRangeSpreadMult * hs)
      return;
   SetSide(engine.buy, high + 2*hs + spread, low + hs);
   SetSide(engine.sell, low - 2*hs, high - hs + spread);
   engine.valid = LotsForStopRisk(engine.buy.entry, engine.buy.sl) > 0;
}

void ClearArmed(DuoEngine &engine)
{
   engine.buy.armed = false;
   engine.sell.armed = false;
}

void StartShadow(DuoEngine &engine, DuoSide &side, const int direction, const datetime now)
{
   engine.ghost = direction;
   engine.ghost_deadline = ExitDeadline(now);
   side.shadow_filled = true;
   side.consumed = true;
   ClearArmed(engine);
}

bool ShadowTick(DuoEngine &engine, const datetime now, const MqlTick &tick)
{
   if(engine.ghost != 0)
   {
      if(now >= engine.ghost_deadline ||
         (engine.ghost > 0 && (tick.bid <= engine.buy.sl || tick.bid >= engine.buy.tp)) ||
         (engine.ghost < 0 && (tick.ask >= engine.sell.sl || tick.ask <= engine.sell.tp)))
         engine.ghost = 0;
      return true;
   }
   if(now >= engine.cutoff)
      return false;
   if(!engine.buy.shadow_filled && tick.ask >= engine.buy.entry)
      StartShadow(engine, engine.buy, 1, now);
   else if(!engine.sell.shadow_filled && tick.bid <= engine.sell.entry)
      StartShadow(engine, engine.sell, -1, now);
   return engine.ghost != 0;
}

int StepEngine(DuoEngine &engine, const ENUM_TIMEFRAMES tf, const datetime now,
               const MqlTick &tick, const bool occupied)
{
   if(now >= engine.cutoff)
      return 0;
   if(!engine.prepared)
   {
      if(now >= g_open_stamp + InpRangeBars * PeriodSeconds(tf))
         PrepareEngine(engine, tf);
      return 0;
   }
   if(!engine.valid)
      return 0;
   if(occupied)
      ClearArmed(engine);
   if(!occupied && now >= g_arm_stamp && engine.ghost == 0)
   {
      if(engine.buy.armed && !engine.buy.consumed && tick.ask >= engine.buy.entry)
         return 1;
      if(engine.sell.armed && !engine.sell.consumed && tick.bid <= engine.sell.entry)
         return -1;
   }
   if(ShadowTick(engine, now, tick) || occupied || now < g_arm_stamp)
      return 0;
   engine.buy.armed = !engine.buy.consumed && tick.ask < engine.buy.entry;
   engine.sell.armed = !engine.sell.consumed && tick.bid > engine.sell.entry;
   return 0;
}

void ConsumeSignal(DuoEngine &engine, const int direction, const datetime now)
{
   if(direction > 0)
      StartShadow(engine, engine.buy, direction, now);
   else if(direction < 0)
      StartShadow(engine, engine.sell, direction, now);
}

void SendDuo(const int lane, const int m15, const int m5, const double sl, const double tp,
             const double price, const datetime now)
{
   int direction = lane == 15 ? m15 : m5;
   if(direction*(price-sl) <= 0 || direction*(tp-price) <= 0)
   {
      Print("DUO_REJECT invalid price bracket");
      return;
   }
   double lots = LotsForStopRisk(price, sl);
   if(lots <= 0)
   {
      Print("DUO_REJECT invalid volume");
      return;
   }
   const ENUM_ORDER_TYPE side = direction > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   if(InpSharedStopBudget)
   {
      lots=g_shared_budget.Begin((long)InpMagic,_Symbol,side,false,price,sl,lots);
      if(lots<=0.0) return;
   }
   bool sent = g_trade.PositionOpen(_Symbol, side,
                                    lots, price, sl, tp, lane == 15 ? "Duo-M15" : "Duo-M5");
   uint code = g_trade.ResultRetcode();
   if(InpSharedStopBudget) g_shared_budget.Complete(code,g_trade.ResultOrder(),g_trade.ResultDeal());
   if(code == TRADE_RETCODE_PLACED || code == TRADE_RETCODE_DONE_PARTIAL ||
      code == TRADE_RETCODE_TIMEOUT || code == TRADE_RETCODE_CONNECTION ||
      (code == TRADE_RETCODE_DONE && (!sent || g_trade.ResultOrder() == 0)))
   {
      g_uncertain = true;
      PrintFormat("DUO_UNCERTAIN retcode=%u", code);
      return;
   }
   if(!sent || code != TRADE_RETCODE_DONE)
   {
      PrintFormat("DUO_REJECT retcode=%u", code);
      return;
   }
   ++g_fills_today;
   g_duo_exit = 0;
   PrintFormat("DUO_FILL order=%I64u lane=%d m15=%d m5=%d at=%s",
               g_trade.ResultOrder(), lane, m15, m5,
               TimeToString(now, TIME_DATE|TIME_SECONDS));
}

void OnTick()
{
   datetime now = TimeCurrent(), utc = ServerToUtc(now);
   MqlDateTime day;
   if(!TimeToStruct(utc, day))
      return;
   day.hour = 0; day.min = 0; day.sec = 0;
   datetime key = StructToTime(day);
   if(key != g_session_date)
   {
      g_session_date = key;
      int ny_offset = UsDst(utc) ? 4 : 5;
      datetime open_utc = key + (InpSessionHourNY + ny_offset)*3600 + InpSessionMinuteNY*60;
      g_open_stamp = open_utc + WarsawOffset(open_utc)*3600;
      g_arm_stamp = g_open_stamp + (InpRealArmHourNY*60 - InpSessionHourNY*60 - InpSessionMinuteNY)*60;
      g_fills_today = 0;
      g_day_start_equity = AccountInfoDouble(ACCOUNT_EQUITY);
      g_halted_logged = false;
      ResetEngine(g_m15, 900);
      g_m15.cutoff = g_open_stamp + 8100;
      ResetEngine(g_m5, 300);
   }
   ulong ticket;
   datetime entered;
   bool occupied = OwnPosition(ticket, entered);
   if(occupied)
   {
      if(g_duo_exit == 0)
         g_duo_exit = DailyExitDeadline(entered);
      if(now >= g_duo_exit)
         CloseAtCutoff(ticket, now, g_duo_exit);
   }
   else
      g_duo_exit = 0;
   if(now < g_open_stamp + 900 || now >= g_m15.cutoff)
      return;
   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick) || tick.bid <= 0 || tick.ask < tick.bid)
      return;
   bool blocked = occupied || g_uncertain || g_fills_today >= InpMaxFillsPerSession;
   int m15 = StepEngine(g_m15, PERIOD_M15, now, tick, blocked);
   int m5 = StepEngine(g_m5, PERIOD_M5, now, tick, blocked);
   if(m15 == 0 && m5 == 0)
      return;
   ConsumeSignal(g_m15, m15, now);
   ConsumeSignal(g_m5, m5, now);
   if(DailyHalted())
      return;
   ClearArmed(g_m15);
   ClearArmed(g_m5);
   if(m15 != 0)
      SendDuo(15, m15, m5, m15 > 0 ? g_m15.buy.sl : g_m15.sell.sl,
              m15 > 0 ? g_m15.buy.tp : g_m15.sell.tp, m15 > 0 ? tick.ask : tick.bid, now);
   else
      SendDuo(5, m15, m5, m5 > 0 ? g_m5.buy.sl : g_m5.sell.sl,
              m5 > 0 ? g_m5.buy.tp : g_m5.sell.tp, m5 > 0 ? tick.ask : tick.bid, now);
}
