#property strict
#property version   "1.00"
#property description "DE30Forward: EURUSDForward v1.14 transpose a 9:00 Berlin, TP 3R, jamais lundi."
#property description "CANDIDAT SOUS LA BARRE (PF 1,11 hors echantillon) - observation demo uniquement."
#property description "Testeur de strategies exclusivement, ou graphique demo avec InpAllowChart=true."

#include <Trade/Trade.mqh>
#include <OpenCode/SharedStopBudgetV3.mqh>

input int             InpRangeBars = 9;            // bougies du range (9 en M5 = 45 min)
input double          InpTargetMultiple = 3.0;     // TP = 3R (figure au protocole DE30)
input int             InpTimeoutSeconds = 28800;   // sortie forcee : 8 h depuis le fill
input int             InpCancelAfterSeconds = 7200;// ordres valables 9:45 -> 11:45 Berlin
input int             InpMaxFillsPerSession = 2;
input double          InpDailyHaltPct = 1.5;
input int             InpMinRangeSpreadMult = 2;
input int             InpRealArmHourBER = 10;      // arming des ordres reels (heure Berlin)
input int             InpRealArmMinuteBER = 30;

input group "Risque"
input double          InpRiskPercent = 0.75;
input double          InpMaxLots = 12.0;
input bool            InpSharedStopBudget=false;   // garde partage demo (opt-in)

input group "Plafond de sortie Berlin"
input bool            InpUseExitCapBER = true;
input int             InpExitCapHourBER = 17;
input int             InpExitCapMinuteBER = 30;

input group "Mode graphique (forward demo)"
input bool            InpAllowChart = false;

input group "Session"
input int             InpSessionHourBER = 9;       // ouverture Francfort (9:00)
input int             InpSessionMinuteBER = 0;
input ulong           InpMagic = 2026122407;

CTrade   g_trade;
CSharedStopBudget g_shared_budget;

int      g_bar_seconds = 300;   // M5

datetime g_session_date = 0;    // jour Berlin de la seance
datetime g_open_stamp = 0;      // stamp serveur (Varsovie) de l'ouverture Berlin
datetime g_range_done = 0;
datetime g_arm_stamp = 0;
datetime g_cancel_ts = 0;
bool     g_range_valid = false;
bool     g_ordered = false;
bool     g_real_armed = false;
int      g_fills_today = 0;
double   g_day_start_equity = 0.0;
bool     g_halted_logged = false;
bool     g_skip_day = false;    // lundi : jour ecoute
double   g_range_high = 0.0, g_range_low = 0.0;

struct SideOrder
{
   bool   placed;
   bool   consumed;
   double price;
   double sl;
   double tp;
};
SideOrder g_long, g_short;

struct GhostSide
{
   bool   active;
   bool   filled;
   double entry;
   double sl;
   double tp;
};
GhostSide  g_ghost_long, g_ghost_short;
int        g_ghost_dir = 0;
datetime   g_ghost_fill_time = 0;
int        g_ghost_fills_today = 0;

// carnet virtuel desactive : le DE30Forward transcrit le rejeu a ordres reels uniquement
// (review 2026-12-24 : le fantome et les ordres reels ne doivent pas agir sur les memes niveaux).
#define USE_GHOST false

bool IsTester()
{
   return (bool)MQLInfoInteger(MQL_TESTER);
}

int OnInit()
{
   if(!IsTester() && !InpAllowChart)
   {
      Print("BLOCKED: DE30Forward requires the MT5 Strategy Tester, or InpAllowChart=true.");
      return INIT_FAILED;
   }
   if(_Symbol != "DE30.pro" || _Period != PERIOD_M5)
   {
      Print("Symbole/période non supportés : DE30.pro M5 requis (range = 9 bougies M5).");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(InpRangeBars != 9 || InpTargetMultiple != 3.0 || InpTimeoutSeconds != 28800 ||
      InpCancelAfterSeconds != 7200 || InpMaxFillsPerSession != 2 ||
      InpDailyHaltPct != 1.5 || InpMinRangeSpreadMult != 2 ||
      InpRealArmHourBER != 10 || InpRealArmMinuteBER != 30 ||
      InpExitCapHourBER != 17 || InpExitCapMinuteBER != 30 ||
      InpSessionHourBER != 9 || InpSessionMinuteBER != 0 ||
      InpRiskPercent <= 0.0 || InpRiskPercent > 5.0 || InpMaxLots <= 0.0)
   {
      Print("Parametres invalides.");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(!IsTester() && InpAllowChart)
   {
      if((ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE)
         != ACCOUNT_TRADE_MODE_DEMO)
      {
         Print("BLOCKED: InpAllowChart exige un compte DEMO.");
         return INIT_FAILED;
      }
      if(AccountInfoString(ACCOUNT_SERVER) != "OANDATMS-MT5")
      {
         Print("BLOCKED: InpAllowChart exige le serveur OANDATMS-MT5.");
         return INIT_FAILED;
      }
      if(AccountInfoInteger(ACCOUNT_LOGIN) != 62644067)
      {
         Print("BLOCKED: InpAllowChart exige le compte DEMO 62644067.");
         return INIT_FAILED;
      }
      if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED))
         Print("DE30FORWARD: Auto-trade desactive dans le terminal ; aucun ordre ne partira.");
   }
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetAsyncMode(false);
   if(!g_trade.SetTypeFillingBySymbol(_Symbol))
   {
      Print("Politique de remplissage non supportee.");
      return INIT_FAILED;
   }
   PrintFormat("DE30FORWARD: TP=%.1fR lundi-ecoute, risque %.2f%%, magic %I64u.",
               InpTargetMultiple, InpRiskPercent, InpMagic);
   if(InpSharedStopBudget) SBGLogConfigured((long)InpMagic,_Symbol);
   return INIT_SUCCEEDED;
}

// --------------------------------------------------- fuseaux : serveur = Europe/Warsaw ----
datetime LastSunday(const int year, const int month, const int hour)
{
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
   return (utc >= start && utc < end) ? 2 : 1;
}

datetime ServerToUtc(const datetime stamp)
{
   return WarsawOffset(stamp - 7200) == 2 ? stamp - 7200 : stamp - 3600;
}

datetime UtcToServer(const datetime utc)
{
   return utc + WarsawOffset(utc) * 3600;
}

// ------------------------------------------------------------- utilitaires ---
double SpreadPrice()
{
   return (double)SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) * _Point;
}

double EngineHalfSpread()
{
   // protocole : hs = 0,5 * max(2,0 unites, spread de la M5 close precedente)
   double s = (double)iSpread(_Symbol, PERIOD_M5, 1) * _Point;
   if(s <= 0.0)
      s = SpreadPrice();
   return 0.5 * MathMax(s, 2.0);
}

double TickPrice(const double value)
{
   double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tick <= 0.0) return NormalizeDouble(value, _Digits);
   return NormalizeDouble(MathRound(value / tick) * tick, _Digits);
}

double Target(const double entry, const double stop)
{
   return TickPrice(entry + InpTargetMultiple * (entry - stop));
}

datetime ExitDeadline(const datetime fill_stamp)
{
   datetime deadline = fill_stamp + InpTimeoutSeconds;
   datetime utc = ServerToUtc(deadline);
   // plafond 17:30 Berlin le jour du fill (jamais plus tard)
   if(InpUseExitCapBER)
   {
      datetime fill_utc = ServerToUtc(fill_stamp);
      datetime cap_utc = fill_utc - (fill_utc % 86400) + (InpExitCapHourBER - WarsawOffset(fill_utc)) * 3600
                       + InpExitCapMinuteBER * 60;
      datetime cap_server = UtcToServer(cap_utc);
      if(cap_server > fill_stamp && cap_server < deadline)
         deadline = cap_server;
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

bool OwnPendingsExist()
{
   for(int i = OrdersTotal() - 1; i >= 0; --i)
   {
      ulong ticket = OrderGetTicket(i);
      if(ticket == 0 || OrderGetInteger(ORDER_MAGIC) != (long)InpMagic)
         continue;
      if(OrderGetString(ORDER_SYMBOL) != _Symbol)
         continue;
      return true;
   }
   return false;
}

void DeleteOwnPendings()
{
   for(int i = OrdersTotal() - 1; i >= 0; --i)
   {
      ulong ticket = OrderGetTicket(i);
      if(ticket == 0 || OrderGetInteger(ORDER_MAGIC) != (long)InpMagic)
         continue;
      if(OrderGetString(ORDER_SYMBOL) != _Symbol)
         continue;
      if(g_trade.OrderDelete(ticket) && g_trade.ResultRetcode() == TRADE_RETCODE_DONE)
      {
         ENUM_ORDER_TYPE type = (ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);
         if(type == ORDER_TYPE_BUY_STOP) g_long.placed = false;
         if(type == ORDER_TYPE_SELL_STOP) g_short.placed = false;
      }
      else
         PrintFormat("DE30FORWARD: annulation refusee %I64u (%u)", ticket, g_trade.ResultRetcode());
   }
}

double RealizedProfitToday(const datetime day_start_utc)
{
   datetime stamp_start = UtcToServer(day_start_utc);
   double profit = 0.0;
   if(!HistorySelect(stamp_start, TimeCurrent()))
      return 0.0;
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
   double notional_per_lot = entry / tick_size * tick_value;
   if(!MathIsValidNumber(notional_per_lot) || notional_per_lot <= 0.0)
      return 0.0;
   double max_notional_lots = 10.0 * AccountInfoDouble(ACCOUNT_EQUITY) / notional_per_lot;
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
         PrintFormat("DE30FORWARD: halte journaliere (realise %.2f <= -%.2f).", realized, limit);
         g_halted_logged = true;
      }
      return true;
   }
   return false;
}

void PlaceSide(const bool is_long, SideOrder &order)
{
   double lots = LotsForStopRisk(order.price, order.sl);
   if(lots <= 0.0)
   {
      order.consumed = true;
      return;
   }
   const ENUM_ORDER_TYPE side = is_long ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   if(InpSharedStopBudget)
   {
      // Bracket a deux stops pendings : wants_pending=true -> le recensement
      // tolere la jambe opposee et partage la part (0,20 % par jambe, comme
      // EURUSDForward). Avec false, la seconde jambe serait refusee.
      lots=g_shared_budget.Begin((long)InpMagic,_Symbol,side,true,order.price,order.sl,lots);
      if(lots<=0.0) return;   // budget refuse : la place restera a reessayer, aucun ordre envoye
   }
   bool sent = is_long
               ? g_trade.BuyStop(lots, order.price, _Symbol, order.sl, order.tp,
                                  ORDER_TIME_SPECIFIED, g_cancel_ts, "DE30F-long")
               : g_trade.SellStop(lots, order.price, _Symbol, order.sl, order.tp,
                                   ORDER_TIME_SPECIFIED, g_cancel_ts, "DE30F-short");
   uint code = g_trade.ResultRetcode();
   if(InpSharedStopBudget) g_shared_budget.Complete(code,g_trade.ResultOrder(),g_trade.ResultDeal());
   order.placed = sent && (code == TRADE_RETCODE_PLACED || code == TRADE_RETCODE_DONE);
   if(!order.placed)
   {
      order.consumed = true;
      PrintFormat("DE30FORWARD: %s non place (%u)", is_long ? "achat" : "vente", code);
   }
}

void PlaceSessionOrders()
{
   double hs = EngineHalfSpread();
   if(hs <= 0.0 || (g_range_high - g_range_low) < InpMinRangeSpreadMult * hs)
   {
      PrintFormat("DE30FORWARD %s: range trop etroit - jour ecoute.", TimeToString(g_session_date));
      g_ordered = true;
      return;
   }
   double long_entry = TickPrice(g_range_high + 2.0 * hs);
   double long_sl = TickPrice(g_range_low + hs);
   double short_entry = TickPrice(g_range_low - 2.0 * hs);
   double short_sl = TickPrice(g_range_high - hs);
   double long_tp = Target(long_entry, long_sl);
   double short_tp = Target(short_entry, short_sl);
   if(LotsForStopRisk(long_entry, long_sl) <= 0.0)
   {
      PrintFormat("DE30FORWARD %s: volume sous le minimum - jour ecoute.", TimeToString(g_session_date));
      g_ordered = true;
      return;
   }
   if(!USE_GHOST)
   {
      g_ghost_long.active = false;  g_ghost_long.filled = false;
      g_ghost_short.active = false; g_ghost_short.filled = false;
   }
   else
   {
      g_ghost_long.active = true;   g_ghost_long.filled = false;
      g_ghost_short.active = true;  g_ghost_short.filled = false;
   }
   g_ghost_long.entry = long_entry;  g_ghost_long.sl = long_sl;  g_ghost_long.tp = long_tp;
   g_ghost_short.entry = short_entry;  g_ghost_short.sl = short_sl;  g_ghost_short.tp = short_tp;
   g_ghost_dir = 0;
   g_ghost_fill_time = 0;
   g_long.price = long_entry; g_long.sl = long_sl; g_long.tp = long_tp;
   g_long.placed = false; g_long.consumed = false;
   g_short.price = short_entry; g_short.sl = short_sl; g_short.tp = short_tp;
   g_short.placed = false; g_short.consumed = false;
   PrintFormat("DE30FORWARD %s: range [%.1f-%.1f] hs=%.2f buy %.1f sl %.1f tp %.1f | sell %.1f sl %.1f tp %.1f",
               TimeToString(g_session_date), g_range_low, g_range_high, hs,
               g_long.price, g_long.sl, g_long.tp,
               g_short.price, g_short.sl, g_short.tp);
   g_ordered = true;
}

void CheckRangeDone(const datetime stamp_now)
{
   if(stamp_now < g_range_done)
      return;
   double high = 0.0, low = 0.0;
   for(int k = 0; k < InpRangeBars; ++k)
   {
      datetime expected = g_open_stamp + k * g_bar_seconds;
      int shift = iBarShift(_Symbol, PERIOD_CURRENT, expected, true);
      if(shift < 0)
         return;
      double hi = iHigh(_Symbol, PERIOD_CURRENT, shift);
      double lo = iLow(_Symbol, PERIOD_CURRENT, shift);
      if(hi == 0.0 || lo == 0.0)
         return;
      high = (k == 0) ? hi : MathMax(high, hi);
      low = (k == 0) ? lo : MathMin(low, lo);
   }
   g_range_high = high;
   g_range_low = low;
   g_range_valid = true;
   PlaceSessionOrders();
}

// ----------------------------------------------------------- carnet virtuel ---

void GhostFill(const int dir, const datetime stamp_now)
{
   g_ghost_dir = dir;
   g_ghost_fill_time = stamp_now;
   if(dir > 0)
   {
      g_ghost_long.filled = true;
      g_ghost_long.active = false;
      g_long.consumed = true;
      PrintFormat("DE30FORWARD %s: FANTOME long %.1f sl %.1f tp %.1f.", TimeToString(stamp_now),
                  g_ghost_long.entry, g_ghost_long.sl, g_ghost_long.tp);
   }
   else
   {
      g_ghost_short.filled = true;
      g_ghost_short.active = false;
      g_short.consumed = true;
      PrintFormat("DE30FORWARD %s: FANTOME short %.1f sl %.1f tp %.1f.", TimeToString(stamp_now),
                  g_ghost_short.entry, g_ghost_short.sl, g_ghost_short.tp);
   }
}

void GhostExit(const int dir, const double price, const datetime stamp_now, const string reason)
{
   PrintFormat("DE30FORWARD %s: FANTOME %s sorti %.1f (%s).", TimeToString(stamp_now),
               dir > 0 ? "long" : "short", price, reason);
   g_ghost_dir = 0;
   g_ghost_fill_time = 0;
   ++g_ghost_fills_today;
}

void GhostTick(const datetime stamp_now)
{
   if(!g_range_valid)
      return;
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if(g_ghost_dir != 0)
   {
      int dir = g_ghost_dir;
      if(dir > 0)
      {
         if(bid <= g_ghost_long.sl)
            GhostExit(dir, g_ghost_long.sl, stamp_now, "SL virtuel");
         else if(bid >= g_ghost_long.tp)
            GhostExit(dir, g_ghost_long.tp, stamp_now, "TP virtuel");
      }
      else
      {
         if(ask >= g_ghost_short.sl)
            GhostExit(dir, g_ghost_short.sl, stamp_now, "SL virtuel");
         else if(ask <= g_ghost_short.tp)
            GhostExit(dir, g_ghost_short.tp, stamp_now, "TP virtuel");
      }
      if(g_ghost_dir != 0 && stamp_now >= ExitDeadline(g_ghost_fill_time))
         GhostExit(dir, dir > 0 ? bid : ask, stamp_now, "echeance virtuelle");
      return;
   }
   if(stamp_now >= g_cancel_ts)
      return;
   if(g_ghost_long.active && ask >= g_ghost_long.entry)
      GhostFill(1, stamp_now);
   else if(g_ghost_short.active && bid <= g_ghost_short.entry)
      GhostFill(-1, stamp_now);
}

// ------------------------------------------------------------------- OnTick ---

void ReconcileState()
{
   bool resumed = false;
   datetime day_start_utc = g_session_date;
   datetime stamp_start = UtcToServer(day_start_utc);
   if(HistorySelect(stamp_start, TimeCurrent()))
   {
      for(int i = HistoryDealsTotal() - 1; i >= 0; --i)
      {
         ulong deal = HistoryDealGetTicket(i);
         if(deal == 0 || HistoryDealGetInteger(deal, DEAL_MAGIC) != (long)InpMagic)
            continue;
         if(HistoryDealGetString(deal, DEAL_SYMBOL) != _Symbol)
            continue;
         if((ENUM_DEAL_ENTRY)HistoryDealGetInteger(deal, DEAL_ENTRY) == DEAL_ENTRY_IN)
            ++g_fills_today;
      }
   }
   for(int i = OrdersTotal() - 1; i >= 0; --i)
   {
      ulong ticket = OrderGetTicket(i);
      if(ticket == 0 || OrderGetInteger(ORDER_MAGIC) != (long)InpMagic)
         continue;
      if(OrderGetString(ORDER_SYMBOL) != _Symbol)
         continue;
      ENUM_ORDER_TYPE type = (ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);
      if(type == ORDER_TYPE_BUY_STOP)
         g_long.placed = true;
      else if(type == ORDER_TYPE_SELL_STOP)
         g_short.placed = true;
      resumed = true;
   }
   ulong pticket;
   datetime pentry;
   if(OwnPosition(pticket, pentry))
   {
      ENUM_POSITION_TYPE ptype = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
      if(ptype == POSITION_TYPE_BUY)
         g_long.consumed = true;
      else
         g_short.consumed = true;
      resumed = true;
   }
   if(resumed)
   {
      g_ordered = true;
      g_real_armed = true;
   }
   double realized = RealizedProfitToday(day_start_utc);
   double floating = 0.0;
   if(OwnPosition(pticket, pentry))
   {
      double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double entry = PositionGetDouble(POSITION_PRICE_OPEN);
      long ptype = PositionGetInteger(POSITION_TYPE);
      double lots = PositionGetDouble(POSITION_VOLUME);
      long dir = (ptype == POSITION_TYPE_BUY) ? 1 : -1;
      floating = dir * (bid - entry) * lots * SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
   }
   g_day_start_equity = AccountInfoDouble(ACCOUNT_EQUITY) - realized - floating;
}

void OnTick()
{
   datetime stamp_now = TimeCurrent();
   datetime utc_now = ServerToUtc(stamp_now);
   // ouverture Berlin 9:00 -> UTC 7:00 (ete UE) / 8:00 (hiver UE)
   datetime open_utc = (utc_now - (utc_now % 86400)) + (InpSessionHourBER - WarsawOffset(utc_now)) * 3600
                     + InpSessionMinuteBER * 60;
   MqlDateTime d;
   TimeToStruct(open_utc, d);
   d.hour = 0; d.min = 0; d.sec = 0;
   datetime day_key = StructToTime(d);
   if(day_key != g_session_date)
   {
      g_session_date = day_key;
      g_open_stamp = UtcToServer(open_utc);
      g_range_done = g_open_stamp + InpRangeBars * g_bar_seconds;
      // geometrie fidele au rejeu, testeur ET graphique demo : ordres actifs des la fin du range
      g_arm_stamp = g_range_done;
      g_cancel_ts = g_range_done + InpCancelAfterSeconds;
      g_ordered = false;
      g_range_valid = false;
      g_real_armed = false;
      g_fills_today = 0;
      g_ghost_fills_today = 0;
      g_halted_logged = false;
      g_day_start_equity = AccountInfoDouble(ACCOUNT_EQUITY);
      g_long.placed = false; g_long.consumed = false;
      g_long.price = 0.0; g_long.sl = 0.0; g_long.tp = 0.0;
      g_short.placed = false; g_short.consumed = false;
      g_short.price = 0.0; g_short.sl = 0.0; g_short.tp = 0.0;
      g_ghost_long.active = false; g_ghost_long.filled = false;
      g_ghost_long.entry = 0.0; g_ghost_long.sl = 0.0; g_ghost_long.tp = 0.0;
      g_ghost_short.active = false; g_ghost_short.filled = false;
      g_ghost_short.entry = 0.0; g_ghost_short.sl = 0.0; g_ghost_short.tp = 0.0;
      g_ghost_dir = 0;
      g_ghost_fill_time = 0;
      // lundi = jour ecoute (regle figee du protocole DE30)
      MqlDateTime bd;
      TimeToStruct(open_utc, bd);
      g_skip_day = (bd.day_of_week == 1);
      if(g_skip_day)
      {
         g_ordered = true;
         PrintFormat("DE30FORWARD %s: lundi - jour ecoute.", TimeToString(g_session_date));
      }
      ReconcileState();
   }
   bool ghost_open = (g_ghost_dir != 0);
   ulong pticket;
   datetime pentry;
   bool has_pos = OwnPosition(pticket, pentry);
   if(has_pos && stamp_now >= ExitDeadline(pentry))
   {
      if(g_trade.PositionClose(pticket) && g_trade.ResultRetcode() == TRADE_RETCODE_DONE)
         PrintFormat("DE30FORWARD: sortie forcee (echeance) sur ticket %I64u.", pticket);
   }
   if(has_pos && OwnPendingsExist())
   {
      DeleteOwnPendings();
      if(!g_long.consumed)
         g_long.placed = false;
      if(!g_short.consumed)
         g_short.placed = false;
   }
   if(!has_pos && stamp_now >= g_cancel_ts && OwnPendingsExist())
   {
      DeleteOwnPendings();
      if(g_range_valid)
      {
         g_long.consumed = true;
         g_short.consumed = true;
      }
   }
   if(g_skip_day)
      return;   // lundi : aucune construction de range, aucun ordre
   if(USE_GHOST && (ghost_open || (g_range_valid && stamp_now >= g_range_done)))
      GhostTick(stamp_now);
   ghost_open = (g_ghost_dir != 0);
   if(ghost_open && OwnPendingsExist())
   {
      DeleteOwnPendings();
      if(!g_long.consumed)
         g_long.placed = false;
      if(!g_short.consumed)
         g_short.placed = false;
   }
   if(!g_real_armed && g_range_valid && !ghost_open
      && stamp_now >= g_arm_stamp && stamp_now < g_cancel_ts)
   {
      g_real_armed = true;
      if(!g_long.consumed && !g_ghost_long.filled)
         PlaceSide(true, g_long);
      if(!g_short.consumed && !g_ghost_short.filled)
         PlaceSide(false, g_short);
   }
   if(g_real_armed && !has_pos && !ghost_open && g_range_valid && !DailyHalted()
      && g_fills_today < InpMaxFillsPerSession && stamp_now < g_cancel_ts)
   {
      if(!g_long.placed && !g_long.consumed)
      {
         double lots_long = LotsForStopRisk(g_long.price, g_long.sl);
         if(lots_long > 0.0)
            PlaceSide(true, g_long);
         else
            g_long.consumed = true;
      }
      if(!g_short.placed && !g_short.consumed)
      {
         double lots_short = LotsForStopRisk(g_short.price, g_short.sl);
         if(lots_short > 0.0)
            PlaceSide(false, g_short);
         else
            g_short.consumed = true;
      }
   }
   if(!g_ordered && !has_pos && !ghost_open && !DailyHalted()
      && g_fills_today < InpMaxFillsPerSession && stamp_now < g_cancel_ts)
      CheckRangeDone(stamp_now);
}

void OnTradeTransaction(const MqlTradeTransaction &trans, const MqlTradeRequest &request,
                        const MqlTradeResult &result)
{
   if(trans.type != TRADE_TRANSACTION_DEAL_ADD)
      return;
   ulong deal = trans.deal;
   if(deal == 0)
      return;
   if(!HistoryDealSelect(deal))
      return;
   if(HistoryDealGetInteger(deal, DEAL_MAGIC) != (long)InpMagic
      || HistoryDealGetString(deal, DEAL_SYMBOL) != _Symbol
      || (ENUM_DEAL_ENTRY)HistoryDealGetInteger(deal, DEAL_ENTRY) != DEAL_ENTRY_IN)
      return;
   ++g_fills_today;
   ENUM_DEAL_TYPE dtype = (ENUM_DEAL_TYPE)HistoryDealGetInteger(deal, DEAL_TYPE);
   if(dtype == DEAL_TYPE_BUY)
      g_long.consumed = true;
   else if(dtype == DEAL_TYPE_SELL)
      g_short.consumed = true;
   PrintFormat("DE30FORWARD: fill reel %d/%d cette seance (cote %s).", g_fills_today,
               InpMaxFillsPerSession, dtype == DEAL_TYPE_BUY ? "long" : "short");
}
