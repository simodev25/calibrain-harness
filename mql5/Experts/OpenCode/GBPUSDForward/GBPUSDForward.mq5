#property strict
#property version   "1.15"
#property description "GBPUSD: confirmation de cassure, M15 ou M5."
#property description "GBPUSDForward: graphique GBPUSD.pro M15, OANDA DEMO 62644067."

#include <Trade/Trade.mqh>
#include <OpenCode/SharedStopBudget.mqh>

// Regles figees (piste A de pistes.md) : valeurs verifiees dans OnInit.
input double          InpTargetMultiple = 1.5;     // TP = x le risque
input int             InpTimeoutSeconds = 28800;   // sortie forcee : 8 h depuis le fill
input int             InpCancelAfterSeconds = 7200;// ordres valables 10:15 -> 12:15 NY
input int             InpMaxFillsPerSession = 2;
input double          InpDailyHaltPct = 1.5;       // halte si pertes realisees >= x % equite
input int             InpMinRangeSpreadMult = 2;   // range >= x * demi-spread plancher
input int             InpRealArmHourNY = 11;       // arming des ordres reels (heure NY)

input group "Risque"
input double          InpRiskPercent = 0.75;       // perte au stop en % d'equite
input double          InpMaxLots = 15.0;           // plafond de securite
input bool            InpSharedStopBudget=false;   // garde partagé démo (opt-in)

input group "Plafond de sortie NY (variante)"
input bool            InpUseExitCapNY = true;      // plafonner la sortie a HH:MM NY le jour du fill
input int             InpExitCapHourNY = 16;
input int             InpExitCapMinuteNY = 45;

input group "Session"
input int             InpSessionHourNY = 9;        // ouverture New York (9:30)
input int             InpSessionMinuteNY = 30;
input ulong           InpMagic = 2026122108;
input bool            InpAllowChart = false;  // Opt-in graphique DEMO

CTrade   g_trade;
CSharedStopBudget g_shared_budget;

// Pas des bougies du graphique : 900 s en M15, 300 s en M5.
int      g_bar_seconds = 900;
int      g_range_bars = 3;

// --- etat de la seance du jour ---
datetime g_session_date = 0;      // jour UTC vrai de la seance
datetime g_open_stamp = 0;        // stamp SERVEUR de l'ouverture NY
datetime g_range_done = 0;        // stamp serveur : fin de la derniere bougie du range (10:15)
datetime g_arm_stamp = 0;         // stamp serveur : 11:00 NY
datetime g_cancel_ts = 0;         // stamp serveur : annulation des ordres
bool     g_range_valid = false;
bool     g_ordered = false;
bool     g_real_armed = false;
int      g_fills_today = 0;
double   g_day_start_equity = 0.0;
bool     g_halted_logged = false;
bool     g_forward_manage_only = false;
double   g_range_high = 0.0, g_range_low = 0.0;
datetime g_entry_bar_open = 0;    // stamp serveur de la bougie de fill (timeout)

struct SideOrder
{
   bool   placed;                  // stop-order envoye au courtier
   bool   consumed;                // fill (reel ou fantome) ou expiré
   double price;
   double sl;
   double tp;
};
SideOrder g_long, g_short;

// --- carnet virtuel (phase fantome 10:15 -> 12:15) ---
struct GhostSide
{
   bool   active;                  // stop-order virtuel encore valide
   bool   filled;                  // le cote est consomme (fill fantome)
   double entry;
   double sl;
   double tp;
};
GhostSide  g_ghost_long, g_ghost_short;
int        g_ghost_dir = 0;       // +1 long, -1 short, 0 aucune position fantome
datetime   g_ghost_fill_time = 0;
int        g_ghost_fills_today = 0;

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
   if(!IsTester())
   {
      if(!InpAllowChart)
      {
         Print("BLOCKED: GBPUSDForward exige InpAllowChart=true.");
         return INIT_FAILED;
      }
      if(AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO ||
         AccountInfoString(ACCOUNT_SERVER) != "OANDATMS-MT5" ||
         AccountInfoInteger(ACCOUNT_LOGIN) != 62644067)
      {
         Print("BLOCKED: GBPUSDForward exige le compte DEMO OANDATMS-MT5 62644067.");
         return INIT_FAILED;
      }
      if(_Period != PERIOD_M15 || InpRiskPercent != 1.0 || InpMagic != 2026122108)
      {
         Print("BLOCKED: GBPUSDForward sur graphique exige M15, risque 1.00% et magic 2026122108.");
         return INIT_PARAMETERS_INCORRECT;
      }
   }
   if(_Symbol != "GBPUSD.pro" || (_Period != PERIOD_M15 && _Period != PERIOD_M5))
   {
      Print("Symbole/période non supportes : GBPUSD.pro M15 ou M5 requis.");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(!InpUseExitCapNY || InpTargetMultiple != 1.5 || InpTimeoutSeconds != 28800 ||
      InpCancelAfterSeconds != 7200 || InpMaxFillsPerSession != 2 ||
      InpDailyHaltPct != 1.5 || InpMinRangeSpreadMult != 2 ||
      InpRealArmHourNY != 11 ||
      InpExitCapHourNY != 16 || InpExitCapMinuteNY != 45 ||
      InpSessionHourNY != 9 || InpSessionMinuteNY != 30 ||
      InpRiskPercent <= 0.0 || InpRiskPercent > 5.0 || InpMaxLots <= 0.0)
   {
      Print("Parametres invalides.");
      return INIT_PARAMETERS_INCORRECT;
   }
   g_bar_seconds = (_Period == PERIOD_M5) ? 300 : 900;
   g_range_bars = 2700 / g_bar_seconds;
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetAsyncMode(false);
   if(!g_trade.SetTypeFillingBySymbol(_Symbol))
   {
      Print("Politique de remplissage non supportee.");
      return INIT_FAILED;
   }
   if(!IsTester())
      PrintFormat("GBPUSDFORWARD v1.15: compte DEMO 62644067 (OANDATMS-MT5), risque %.2f%%, "
                  "magic %I64u, Auto-trade terminal=%d, EA=%d.", InpRiskPercent, InpMagic,
                  (int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED), (int)MQLInfoInteger(MQL_TRADE_ALLOWED));
   PrintFormat("GBPUSDForward v1.15: risque=%.2f%% TP=%.2fx timeout=%ds maxFills=%d halt=%.2f%% arm=%02d:00 NY.",
               InpRiskPercent, InpTargetMultiple, InpTimeoutSeconds,
               InpMaxFillsPerSession, InpDailyHaltPct, InpRealArmHourNY);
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
   if(InpUseExitCapNY)
   {
      // Plafond quotidien : HH:MM NY le jour du fill, jamais plus tot que le fill.
      datetime cap_fill_utc = ServerToUtc(fill_stamp);
      int cap_off = UsDst(cap_fill_utc) ? -4 : -5;
      datetime cap_pseudo = cap_fill_utc + cap_off * 3600;
      MqlDateTime cf;
      TimeToStruct(cap_pseudo, cf);
      cap_pseudo = cap_pseudo - (cf.hour * 3600 + cf.min * 60 + cf.sec)
                 + InpExitCapHourNY * 3600 + InpExitCapMinuteNY * 60;
      datetime cap_utc = cap_pseudo - cap_off * 3600;
      datetime cap_server = cap_utc + WarsawOffset(cap_utc) * 3600;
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
         PrintFormat("EURUSDGHOST: annulation refusee %I64u (%u)", ticket, g_trade.ResultRetcode());
   }
}

double RealizedProfitToday(const datetime day_start_utc)
{
   // toutes les operations du jour : profits + swaps + commissions (IN et OUT)
   datetime stamp_start = day_start_utc + WarsawOffset(day_start_utc) * 3600;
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
         PrintFormat("EURUSDGHOST: halte journaliere (realise %.2f <= -%.2f).", realized, limit);
         g_halted_logged = true;
      }
      return true;
   }
   return false;
}

void PlaceSessionOrders()
{
   // Niveaux miroirs du moteur scelle, calcules une fois par seance (10:15) :
   //  long : level = high + hs ; touch = bid >= level + hs (= high + 2hs) ;
   //         fill demande ask -> BuyStop a high + 2hs ; SL = low + hs (trigger) ;
   //         target = level + 1.5*(level - stop) ; TP = target + hs (trigger).
   //  short: level = low - hs ; touch = bid <= low - 2hs -> SellStop a low - 2hs ;
   //         SL = high - hs + s (trigger ask) ; TP = low - 2hs - 1.5*(w+hs) + s.
   double hs = EngineHalfSpread();
   if(hs <= 0.0 || (g_range_high - g_range_low) < InpMinRangeSpreadMult * hs)
   {
      PrintFormat("EURUSDGHOST %s: range trop etroit (%.2f < %.2f) - jour ecoute.",
                  TimeToString(g_session_date), g_range_high - g_range_low,
                  InpMinRangeSpreadMult * hs);
      g_ordered = true;
      return;
   }
   double width = g_range_high - g_range_low;
   double s = SpreadPrice();
   double long_entry = TickPrice(g_range_high + 2.0 * hs + s);
   double long_sl = TickPrice(g_range_low + hs);
   double short_entry = TickPrice(g_range_low - 2.0 * hs);
   double short_sl = TickPrice(g_range_high - hs + s);
   double long_tp = Target(long_entry, long_sl);
   double short_tp = Target(short_entry, short_sl);
   if(LotsForStopRisk(long_entry, long_sl) <= 0.0)
   {
      PrintFormat("EURUSDGHOST %s: volume sous le minimum - jour ecoute.", TimeToString(g_session_date));
      g_ordered = true;
      return;
   }
   // --- carnet virtuel : les deux stop-orders sont simules, jamais envoyes ---
   g_ghost_long.active = true;   g_ghost_long.filled = false;
   g_ghost_long.entry = long_entry;  g_ghost_long.sl = long_sl;  g_ghost_long.tp = long_tp;
   g_ghost_short.active = true;  g_ghost_short.filled = false;
   g_ghost_short.entry = short_entry; g_ghost_short.sl = short_sl; g_ghost_short.tp = short_tp;
   g_ghost_dir = 0;
   g_ghost_fill_time = 0;
   // --- cotes reels : armes seulement a 11:00 NY (InpRealArmHourNY) ---
   g_long.price = long_entry; g_long.sl = long_sl; g_long.tp = long_tp;
   g_long.placed = false; g_long.consumed = false;
   g_short.price = short_entry; g_short.sl = short_sl; g_short.tp = short_tp;
   g_short.placed = false; g_short.consumed = false;
   PrintFormat("EURUSDGHOST %s: range [%.2f-%.2f] hs=%.3f buy %.2f sl %.2f tp %.2f | sell %.2f sl %.2f tp %.2f",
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
   for(int k = 0; k < g_range_bars; ++k)
   {
      datetime expected = g_open_stamp + k * g_bar_seconds;
      int shift = iBarShift(_Symbol, PERIOD_CURRENT, expected, true);
      if(shift < 0)
         return;                                   // donnee manquante: jour ecoute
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
   // Stop-order virtuel touche : fill au niveau de l'ordre (aucun envoi).
   g_ghost_dir = dir;
   g_ghost_fill_time = stamp_now;
   if(dir > 0)
   {
      g_ghost_long.filled = true;
      g_ghost_long.active = false;
      g_long.consumed = true;         // le cote est consomme pour le reel aussi
      PrintFormat("EURUSDGHOST %s: FANTOME long %.2f sl %.2f tp %.2f.",
                  TimeToString(stamp_now), g_ghost_long.entry, g_ghost_long.sl, g_ghost_long.tp);
   }
   else
   {
      g_ghost_short.filled = true;
      g_ghost_short.active = false;
      g_short.consumed = true;        // le cote est consomme pour le reel aussi
      PrintFormat("EURUSDGHOST %s: FANTOME short %.2f sl %.2f tp %.2f.",
                  TimeToString(stamp_now), g_ghost_short.entry, g_ghost_short.sl, g_ghost_short.tp);
   }
}

void GhostExit(const int dir, const double price, const datetime stamp_now, const string reason)
{
   if(dir > 0)
      PrintFormat("EURUSDGHOST %s: FANTOME long sorti %.2f (%s).", TimeToString(stamp_now), price, reason);
   else
      PrintFormat("EURUSDGHOST %s: FANTOME short sorti %.2f (%s).", TimeToString(stamp_now), price, reason);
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
   // --- position fantome : SL prioritaire (cas conservateur), TP, echeance ---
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
      return;                     // le slot est bloque tant que le fantome vit
   }
   if(stamp_now >= g_cancel_ts || stamp_now >= g_arm_stamp)
      return;                     // pas de nouveau fantome apres armement dans la variante
   // --- stop-orders virtuels en attente ---
   if(g_ghost_long.active && ask >= g_ghost_long.entry)
      GhostFill(1, stamp_now);
   else if(g_ghost_short.active && bid <= g_ghost_short.entry)
      GhostFill(-1, stamp_now);
}

// ------------------------------------------------------------------- OnTick ---

void ReconcileState()
{
   // Mode graphique : le terminal peut redemarrer en cours de seance. Les
   // ordres en attente et la position survivent au redemarrage, l'etat interne
   // non. Sans rapprochement, l'arming reposerait un doublon de chaque
   // stop-order et le quota de fills repartirait de zero. Au Testeur, aucune
   // position ni ordre ne survit au changement de jour (plafond 16:45) :
   // cette fonction n'y a donc aucun effet.
   bool resumed = false;
   datetime day_start_utc = g_session_date;
   datetime stamp_start = day_start_utc + WarsawOffset(day_start_utc) * 3600;
   const bool history_ready = HistorySelect(stamp_start, TimeCurrent());
   if(history_ready)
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
   if(!IsTester() && (resumed || !history_ready || g_fills_today > 0))
      g_forward_manage_only = true;
   if(resumed)
   {
      // Reprise conservatrice : gerer ce qui existe (position, ordres vivants,
      // echeances) mais ne plus creer de nouveau carnet ni armer de nouveaux
      // ordres jusqu'a la fin de la seance.
      g_ordered = true;
      g_real_armed = true;
   }
   // Reprise de la base d'equite du jour : equite courante moins le realise du
   // jour moins le flottant de la position ouverte, pour que la halte
   // journaliere garde son sens apres un redemarrage.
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
      if(!IsTester())
         floating = PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
   }
   g_day_start_equity = AccountInfoDouble(ACCOUNT_EQUITY) - realized - floating;
}

datetime g_confirm_bar = 0;

void ConfirmDispatch(const bool is_long, SideOrder &order, const MqlTick &tick,
                     const datetime signal_open, const double close)
{
   const double entry = is_long ? tick.ask : tick.bid;
   if(order.consumed || (is_long ? tick.bid <= order.sl : tick.ask >= order.sl))
      return;
   double lots = LotsForStopRisk(entry, order.sl);
   if(lots <= 0.0)
      return;
   if(InpSharedStopBudget)
   {
      const ENUM_ORDER_TYPE side=is_long ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
      lots=g_shared_budget.Begin((long)InpMagic,_Symbol,side,false,entry,order.sl,lots);
      if(lots<=0.0) return;
   }
   const double tp = Target(entry, order.sl);
   order.consumed = true;
   PrintFormat("GBP_CLOSE_SIGNAL %s %s %.5f %.5f %.5f %.5f",
               TimeToString(signal_open, TIME_DATE | TIME_MINUTES), is_long ? "buy" : "sell",
               close, entry, order.sl, tp);
   bool sent = is_long ? g_trade.Buy(lots, _Symbol, entry, order.sl, tp, "GBP-close-long")
                        : g_trade.Sell(lots, _Symbol, entry, order.sl, tp, "GBP-close-short");
   if(InpSharedStopBudget)
      g_shared_budget.Complete(g_trade.ResultRetcode(),g_trade.ResultOrder(),g_trade.ResultDeal());
   PrintFormat("GBP_CLOSE_SEND %s %u", sent ? "true" : "false", g_trade.ResultRetcode());
}

void ConfirmTick(const datetime now, const bool has_pos, const bool ghost_open)
{
   if(!g_range_valid || now < g_arm_stamp || now >= g_cancel_ts)
      return;
   const datetime bar_open = iTime(_Symbol, PERIOD_CURRENT, 0);
   if(bar_open < g_arm_stamp || bar_open >= g_cancel_ts ||
      bar_open > now || now >= bar_open + g_bar_seconds || bar_open == g_confirm_bar)
      return;
   g_confirm_bar = bar_open;
   if(has_pos || ghost_open || g_fills_today >= InpMaxFillsPerSession || DailyHalted())
      return;
   const datetime signal_open = bar_open - g_bar_seconds;
   if(signal_open < g_arm_stamp)
      return;
   const int shift = iBarShift(_Symbol, PERIOD_CURRENT, signal_open, true);
   if(shift < 1)
      return;
   const double close = iClose(_Symbol, PERIOD_CURRENT, shift);
   MqlTick tick;
   if(close <= 0.0 || !SymbolInfoTick(_Symbol, tick) || tick.bid <= 0.0 || tick.ask < tick.bid)
      return;
   if(close > g_range_high && tick.bid > g_range_high)
      ConfirmDispatch(true, g_long, tick, signal_open, close);
   else if(close < g_range_low && tick.bid < g_range_low)
      ConfirmDispatch(false, g_short, tick, signal_open, close);
}

void OnTick()
{
   datetime stamp_now = TimeCurrent();             // heure serveur (Warsaw)
   datetime utc_now = ServerToUtc(stamp_now);      // UTC vrai
   // --- nouvelle seance (jour UTC vrai de l'ouverture NY) ---
   datetime open_utc = 0;
   int ny_off = UsDst(utc_now) ? -4 : -5;
   {
      MqlDateTime t;
      TimeToStruct(utc_now, t);
      MqlDateTime o = t;
      o.hour = InpSessionHourNY - ny_off;
      o.min = InpSessionMinuteNY;
      o.sec = 0;
      open_utc = StructToTime(o);
   }
   MqlDateTime d;
   TimeToStruct(open_utc, d);
   d.hour = 0; d.min = 0; d.sec = 0;
   datetime day_key = StructToTime(d);
   if(day_key != g_session_date)
   {
      g_confirm_bar = 0;
      const bool first_tick = (g_session_date == 0);
      g_session_date = day_key;
      g_open_stamp = open_utc + WarsawOffset(open_utc) * 3600;
      g_range_done = g_open_stamp + g_range_bars * g_bar_seconds;
      g_arm_stamp = g_open_stamp + (datetime)((InpRealArmHourNY * 60
                  - (InpSessionHourNY * 60 + InpSessionMinuteNY)) * 60);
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
      g_forward_manage_only = !IsTester() && first_tick && stamp_now >= g_open_stamp;
      ReconcileState();
      if(g_forward_manage_only)
         Print("GBPUSDFORWARD: reprise prudente, aucune nouvelle entree avant la prochaine seance.");
   }
   bool ghost_open = (g_ghost_dir != 0);
   // --- gestion de la position reelle (sortie forcee 8 h depuis le fill) ---
   ulong pticket;
   datetime pentry;
   bool has_pos = OwnPosition(pticket, pentry);
   if(has_pos && stamp_now >= ExitDeadline(pentry))
   {
      if(g_trade.PositionClose(pticket) && g_trade.ResultRetcode() == TRADE_RETCODE_DONE)
         PrintFormat("EURUSDGHOST: sortie forcee (echeance) sur ticket %I64u.", pticket);
   }
   // --- le slot reel est occupe : aucun fill tant qu'une position est ouverte ---
   if(has_pos && OwnPendingsExist())
   {
      DeleteOwnPendings();
      if(!g_long.consumed)
         g_long.placed = false;
      if(!g_short.consumed)
         g_short.placed = false;
   }
   // --- annulation en fin de validite ---
   if(!has_pos && stamp_now >= g_cancel_ts && OwnPendingsExist())
   {
      DeleteOwnPendings();
      if(g_range_valid)
      {
         g_long.consumed = true;
         g_short.consumed = true;
      }
   }
   if(!IsTester() && g_forward_manage_only)
      return;
   // --- carnet virtuel (10:15 -> 12:15, bloque le slot tant qu'il vit) ---
   if(ghost_open || (g_range_valid && stamp_now >= g_range_done))
      GhostTick(stamp_now);
   ghost_open = (g_ghost_dir != 0);
   // --- le slot est bloque par le fantome : retirer les ordres reels vivants ---
   if(ghost_open && OwnPendingsExist())
   {
      DeleteOwnPendings();
      if(!g_long.consumed)
         g_long.placed = false;
      if(!g_short.consumed)
         g_short.placed = false;
   }
   ConfirmTick(stamp_now, has_pos, ghost_open);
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
   datetime fill_time = (datetime)HistoryDealGetInteger(deal, DEAL_TIME);
   g_entry_bar_open = fill_time - (fill_time % g_bar_seconds);
   ENUM_DEAL_TYPE dtype = (ENUM_DEAL_TYPE)HistoryDealGetInteger(deal, DEAL_TYPE);
   if(dtype == DEAL_TYPE_BUY)
      g_long.consumed = true;
   else if(dtype == DEAL_TYPE_SELL)
      g_short.consumed = true;
   PrintFormat("EURUSDGHOST: fill reel %d/%d cette seance (cote %s).", g_fills_today,
               InpMaxFillsPerSession, dtype == DEAL_TYPE_BUY ? "long" : "short");
}
