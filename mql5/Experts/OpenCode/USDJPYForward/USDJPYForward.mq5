// USDJPYForward : Tokyo Nikkei v0.1 avec filtre dollar, sous le garde partage des 2 %.
// Regles figees reprises de mql5/releases/TokyoNikkei-v0.1-filtre-dollar/ ; ce fichier
// ne modifie ni les seuils, ni l'heure, ni le stop, ni la duree, ni le filtre.
// Sur graphique, le garde partage est OBLIGATOIRE et le compte est epingle.
#property strict
#property version   "1.01"
#property description "USDJPYForward: Tokyo Nikkei v0.1 + filtre dollar, graphique USDJPY.pro M15."

#include <Trade/Trade.mqh>
#include <OpenCode/SharedStopBudgetV3.mqh>
#include "TokyoRules.mqh"

input group "Regles figees (valeurs verifiees dans OnInit)"
input int             InpStopPips = 20;        // stop en pips
input int             InpHoldMinutes = 15;     // sortie N minutes apres l'execution
input string          InpIndexSymbol = "JP225.pro";
input string          InpControlEUR = "EURUSD.pro";
input string          InpControlGBP = "GBPUSD.pro";

input group "Risque"
input double          InpRiskPercent = 0.50;   // perte nominale demandee au stop, % d'equite
input double          InpMaxLots = 10.0;       // plafond de securite (notionnel <= 10x)
input bool            InpSharedStopBudget = true;  // garde partage ; desactivation possible en Testeur seulement

input group "Execution"
input ulong           InpMagic = 2026122401;
input bool            InpAllowChart = false;   // opt-in graphique DEMO

CTrade            g_trade;
CSharedStopBudget g_shared_budget;

datetime g_seen_day = 0;
long     g_start_ms = 0, g_signal_ms = 0, g_fx_last_ms = 0;
bool     g_decided = true;
double   g_fx_open = 0.0, g_fx_last = 0.0;
// Taux EUR/USD du jour, lu au changement de jour. Le plafond de notionnel ne doit pas
// lire de cotation pendant la fenetre : cela perturberait le cache de ticks du filtre dollar.
double   g_eurusd_bid = 0.0;
int      g_observed = 0, g_fx_gaps = 0, g_jp_gaps = 0, g_timing_gaps = 0;
int      g_agreed = 0, g_keep = 0, g_skip = 0, g_missing = 0, g_unsynced = 0;
int      g_sent = 0, g_opened = 0, g_errors = 0, g_close_errors = 0, g_closed_races = 0;

bool IsTester()
  {
   return (bool)MQLInfoInteger(MQL_TESTER);
  }

// Le garde ne peut etre desactive qu'en Testeur : sur graphique il s'applique toujours.
bool GuardRequired()
  {
   return InpSharedStopBudget || !IsTester();
  }

// Compte autorise pour l'execution sur graphique : demo OANDA, EUR, hedging, magic et
// parametres qualifies. Hors de ce cadre l'EA refuse de s'initialiser.
bool ChartAuthorised()
  {
   return AccountInfoInteger(ACCOUNT_LOGIN)==62644067 &&
          AccountInfoString(ACCOUNT_SERVER)=="OANDATMS-MT5" &&
          AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO &&
          AccountInfoInteger(ACCOUNT_MARGIN_MODE)==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING &&
          AccountInfoString(ACCOUNT_CURRENCY)=="EUR" &&
          InpMagic==2026122401 && InpRiskPercent<=0.50 && InpMaxLots<=10.0 &&
          InpStopPips==20 && InpHoldMinutes==15 &&
          InpIndexSymbol=="JP225.pro" && InpControlEUR=="EURUSD.pro" && InpControlGBP=="GBPUSD.pro";
  }

bool SelfTest()
  {
   long lo,hi;
   if(!TokyoAnchors(TROrdinal(2026,1,5),lo,hi) ||
      lo!=(long)(TROrdinal(2026,1,5)+1*3600+15*60)*1000 || hi-lo!=900000) return false;
   if(!TokyoAnchors(TROrdinal(2026,7,1),lo,hi) ||
      lo!=(long)(TROrdinal(2026,7,1)+2*3600+15*60)*1000) return false;
   if(TokyoAnchors(TROrdinal(2026,1,4),lo,hi)) return false;
   if(TokyoAnchors(TROrdinal(2026,5,6),lo,hi)) return false;
   if(TokyoAnchors(TROrdinal(2026,1,2),lo,hi)) return false;
   if(TokyoAnchors(TROrdinal(2026,12,31),lo,hi)) return false;
   if(TokyoAnchors(TROrdinal(2027,1,11),lo,hi)) return false;   // ferie 2027
   if(TokyoAnchors(TROrdinal(2027,3,22),lo,hi)) return false;   // jour de remplacement 2027
   if(TokyoAnchors(TROrdinal(2028,1,4),lo,hi)) return false;    // hors couverture du calendrier
   if(TokyoSignal(7,3)!=1 || TokyoSignal(-7,-3)!=-1 || TokyoSignal(7,-3)!=0 || TokyoSignal(0,3)!=0) return false;
   if(!TRAligned(10000,9000,9000) || !TRAligned(10000,9000,7000)) return false;
   if(TRAligned(10000,10000,9000) || TRAligned(10000,4999,5000) || TRAligned(10000,9000,6000)) return false;
   double v=0;
   if(!TRResidual(150.0,150.3,1.10,1.1005,1.30,1.3005,v) || v<=0) return false;
   if(!TRResidual(150.3,150.0,1.1005,1.10,1.3005,1.30,v) || v>=0) return false;
   return !TRResidual(0,150.3,1.10,1.10,1.30,1.30,v);
  }

int OnInit()
  {
   if(InpStopPips!=20 || InpHoldMinutes!=15 || InpRiskPercent<=0.0 || InpMaxLots<=0.0 ||
      _Symbol!="USDJPY.pro" || _Period!=PERIOD_M15 || _Digits!=3 ||
      SymbolInfoString(_Symbol,SYMBOL_CURRENCY_BASE)!="USD" ||
      SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT)!="JPY" ||
      SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE)!=100000 || !SelfTest()) return INIT_FAILED;
   if(!IsTester())
     {
      if(!InpAllowChart)
        {
         Print("USDJPYForward refuse sur graphique : mettre InpAllowChart=true (compte demo uniquement).");
         return INIT_FAILED;
        }
      if(!ChartAuthorised())
        {
         Print("USDJPYForward refuse : compte, magic ou parametres hors du cadre qualifie.");
         return INIT_FAILED;
        }
      if(!InpSharedStopBudget)
         Print("USDJPYForward : garde partage force sur graphique, InpSharedStopBudget ignore.");
     }
   if(!SymbolSelect(InpIndexSymbol,true) ||
      StringFind(SymbolInfoString(InpIndexSymbol,SYMBOL_DESCRIPTION),"Japan 225 Futures")!=0) return INIT_FAILED;
   if(!SymbolSelect(InpControlEUR,true) || !SymbolSelect(InpControlGBP,true) ||
      SymbolInfoString(InpControlEUR,SYMBOL_CURRENCY_BASE)!="EUR" ||
      SymbolInfoString(InpControlEUR,SYMBOL_CURRENCY_PROFIT)!="USD" ||
      SymbolInfoString(InpControlGBP,SYMBOL_CURRENCY_BASE)!="GBP" ||
      SymbolInfoString(InpControlGBP,SYMBOL_CURRENCY_PROFIT)!="USD") return INIT_FAILED;
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetAsyncMode(false);
   g_trade.SetDeviationInPoints(20);   // valeur du banc de reference
   if(!g_trade.SetTypeFillingBySymbol(_Symbol))
     {
      Print("Politique de remplissage non supportee.");
      return INIT_FAILED;
     }
   if(!IsTester())
      PrintFormat("USDJPYFORWARD v1.01: compte DEMO %I64d (%s), risque %.2f%%, magic %I64u, "
                  "Auto-trade terminal=%d, EA=%d.",
                  AccountInfoInteger(ACCOUNT_LOGIN),AccountInfoString(ACCOUNT_SERVER),InpRiskPercent,InpMagic,
                  (int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED),(int)MQLInfoInteger(MQL_TRADE_ALLOWED));
   PrintFormat("USDJPYForward v1.01: stop=%dp hold=%dmin un ordre par jour bancaire, filtre dollar.",
               InpStopPips,InpHoldMinutes);
   if(GuardRequired()) SBGLogConfigured((long)InpMagic,_Symbol);
   return INIT_SUCCEEDED;
  }

// Positions ouvertes du robot sur ce symbole (le compte est en hedging : le symbole
// seul ne suffit pas, le magic est obligatoire).
int OwnPositions()
  {
   int count=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      if(PositionGetTicket(i)==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=_Symbol) continue;
      if(PositionGetInteger(POSITION_MAGIC)!=(long)InpMagic) continue;
      count++;
     }
   return count;
  }

// Un ordre au plus par jour bancaire japonais : on interroge l'historique du compte,
// donc un redemarrage ne peut pas rejouer la seance. Historique illisible = refus.
bool DayAlreadyTraded(const datetime day_start)
  {
   if(!HistorySelect(day_start,TimeCurrent())) return true;
   for(int i=HistoryDealsTotal()-1;i>=0;i--)
     {
      const ulong ticket=HistoryDealGetTicket(i);
      if(ticket==0) continue;
      if(HistoryDealGetInteger(ticket,DEAL_MAGIC)!=(long)InpMagic) continue;
      if(HistoryDealGetString(ticket,DEAL_SYMBOL)!=_Symbol) continue;
      if(HistoryDealGetInteger(ticket,DEAL_ENTRY)==DEAL_ENTRY_IN) return true;
     }
   return false;
  }

// Plafond de notionnel : 10x l'equite, exprime dans la devise du compte.
// USDJPY.pro a un contrat de 100 000 USD ; en compte EUR le notionnel se convertit
// avec EUR/USD, et on retient le taux le plus bas (bid) pour surestimer le notionnel.
// Le taux est lu au changement de jour, hors de la fenetre de decision : une lecture de
// cotation pendant la fenetre perturbe le cache de ticks du filtre dollar.
void RefreshNotionalRate()
  {
   const string currency=AccountInfoString(ACCOUNT_CURRENCY);
   if(currency=="USD") { g_eurusd_bid=1.0; return; }   // aucune lecture inutile
   g_eurusd_bid=0.0;
   if(currency!="EUR") return;
   MqlTick fx;
   if(SymbolInfoTick(InpControlEUR,fx) && fx.bid>0 && MathIsValidNumber(fx.bid)) g_eurusd_bid=fx.bid;
  }

double NotionalCapLots()
  {
   const double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq<=0 || g_eurusd_bid<=0) return 0;
   return eq*10.0*g_eurusd_bid/100000.0;
  }

double Lots(const ENUM_ORDER_TYPE kind,const double entry,const double stop)
  {
   const double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   const double broker_max=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),eq=AccountInfoDouble(ACCOUNT_EQUITY);
   double usd=0;
   if(step<=0 || minimum<=0 || broker_max<minimum || eq<=0 ||
      !OrderCalcProfit(kind,_Symbol,1.0,entry,stop,usd) || !MathIsValidNumber(usd) || usd>=0) return 0;
   const double cap=NotionalCapLots();
   if(cap<=0) return 0;
   const double budget=eq*InpRiskPercent/100.0;
   const double allowed=MathMin(MathMin(budget/(-usd),cap),MathMin(InpMaxLots,broker_max));
   const double rounded=NormalizeDouble(MathFloor(allowed/step)*step,8);
   return rounded>=minimum ? rounded : 0;
  }

bool Nikkei(double &signed_move,double &op,double &cl)
  {
   MqlRates bars[];
   const datetime start=(datetime)(g_start_ms/1000);
   if(CopyRates(InpIndexSymbol,PERIOD_M1,start,start+840,bars)!=15) return false;
   for(int i=0;i<15;i++)
      if(bars[i].time!=start+60*i || bars[i].tick_volume<=0 || bars[i].open<=0 || bars[i].close<=0) return false;
   op=bars[0].open; cl=bars[14].close; signed_move=cl-op;
   return true;
  }

bool TRLastQuote(const string symbol,const long at,MqlTick &result)
  {
   MqlTick available[];
   const int count=CopyTicksRange(symbol,available,COPY_TICKS_INFO,(ulong)(at-5000),(ulong)(at-1));
   for(int i=count-1;i>=0;i--)
      if(available[i].time_msc>=at-5000 && available[i].time_msc<at && available[i].bid>0 &&
         available[i].ask>=available[i].bid && MathIsValidNumber(available[i].bid+available[i].ask))
        { result=available[i]; return true; }
   return false;
  }

// Filtre dollar : meme sens que le signal, sinon abstention.
bool DollarGate(const int direction,const double usd0,const double usd1)
  {
   MqlTick e0,g0,e1,g1;
   if(!TRLastQuote(InpControlEUR,g_start_ms,e0) || !TRLastQuote(InpControlGBP,g_start_ms,g0) ||
      !TRLastQuote(InpControlEUR,g_signal_ms,e1) || !TRLastQuote(InpControlGBP,g_signal_ms,g1))
     { g_missing++; PrintFormat("TR_DECISION missing side=%d",direction); return false; }
   if(!TRAligned(g_start_ms,e0.time_msc,g0.time_msc) || !TRAligned(g_signal_ms,e1.time_msc,g1.time_msc))
     { g_unsynced++; PrintFormat("TR_DECISION unsynced side=%d",direction); return false; }
   const double em0=(e0.bid+e0.ask)/2,em1=(e1.bid+e1.ask)/2,gm0=(g0.bid+g0.ask)/2,gm1=(g1.bid+g1.ask)/2;
   double value=0;
   if(!TRResidual(usd0,usd1,em0,em1,gm0,gm1,value))
     { g_missing++; PrintFormat("TR_DECISION missing side=%d",direction); return false; }
   const bool ok=direction*value>0;
   PrintFormat("TR_DECISION %s side=%d anchors=%I64d,%I64d ticks=%I64d,%I64d,%I64d,%I64d "
               "mids=%.8f,%.8f,%.8f,%.8f usd=%.8f,%.8f residual=%.12f",
               ok ? "keep" : "skip",direction,g_start_ms,g_signal_ms,e0.time_msc,g0.time_msc,e1.time_msc,g1.time_msc,
               em0,gm0,em1,gm1,usd0,usd1,value);
   if(ok) g_keep++; else g_skip++;
   return ok;
  }

// La sortie ne depend jamais du garde : stop, duree et fermeture restent seuls maitres.
// L'echeance est derivee de l'heure d'execution enregistree par le courtier, donc elle
// survit a un redemarrage, a une confirmation tardive et a une position tierce sur le
// meme symbole (compte hedging).
void CloseDuePositions(const long now_ms)
  {
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      if(PositionGetTicket(i)==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=_Symbol) continue;
      if(PositionGetInteger(POSITION_MAGIC)!=(long)InpMagic) continue;
      const long filled=PositionGetInteger(POSITION_TIME_MSC)>0 ? (long)PositionGetInteger(POSITION_TIME_MSC)
                                                                : (long)PositionGetInteger(POSITION_TIME)*1000;
      if(filled<=0 || now_ms<filled+(long)InpHoldMinutes*60000) continue;
      const bool sent_close=g_trade.PositionClose((ulong)PositionGetInteger(POSITION_TICKET));
      const uint code=g_trade.ResultRetcode();
      if(sent_close && code==TRADE_RETCODE_DONE) continue;
      if(code==TRADE_RETCODE_POSITION_CLOSED)
        { g_closed_races++; Print("NK_CLOSE_ALREADY_DONE"); continue; }
      g_close_errors++;
      PrintFormat("NK_CLOSE_FAILURE %u",code);
     }
  }

void OnTick()
  {
   MqlTick q;
   if(!SymbolInfoTick(_Symbol,q) || q.bid<=0 || q.ask<q.bid) return;
   CloseDuePositions(q.time_msc);
   const datetime day=q.time-q.time%86400;
   if(day!=g_seen_day)
     {
      g_seen_day=day;
      g_decided=!TokyoAnchors(day,g_start_ms,g_signal_ms);
      // Apres un redemarrage, l'historique du compte tranche : une seance deja traitee reste traitee.
      if(!g_decided && DayAlreadyTraded(g_seen_day)) g_decided=true;
      RefreshNotionalRate();
      g_fx_open=0; g_fx_last=0; g_fx_last_ms=0;
     }
   if(g_decided || q.time_msc<g_start_ms) return;
   if(q.time_msc<g_signal_ms)
     {
      if(g_fx_open==0 && q.time_msc<=g_start_ms+5000) g_fx_open=(q.bid+q.ask)/2;
      g_fx_last=(q.bid+q.ask)/2; g_fx_last_ms=q.time_msc;
      return;
     }
   if(q.time_msc<g_signal_ms+1000) return;
   g_decided=true;
   g_observed++;
   if(g_fx_open<=0 || g_fx_last_ms<g_signal_ms-5000) { g_fx_gaps++; Print("NK_GAP fx"); return; }
   if(q.time_msc>g_signal_ms+5000) { g_timing_gaps++; Print("NK_GAP entry"); return; }
   double mv=0,op=0,cl=0;
   if(!Nikkei(mv,op,cl)) { g_jp_gaps++; Print("NK_GAP jp"); return; }
   const int direction=TokyoSignal(g_fx_last-g_fx_open,mv);
   if(direction==0) return;
   g_agreed++;
   const double entry=direction>0 ? q.ask : q.bid;
   // 1 pip vaut 10 points sur USDJPY.pro (3 decimales) : 20 pips = 0,20.
   const double stop=NormalizeDouble(entry-direction*(double)InpStopPips*10.0*_Point,_Digits);
   const ENUM_ORDER_TYPE kind=direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   const double min_dist=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point;
   double lots=Lots(kind,entry,stop);
   PrintFormat("NK_SIGNAL side=%d jp=%.2f/%.2f fx=%.4f/%.4f bid=%.3f ask=%.3f lots=%.2f",
               direction,op,cl,g_fx_open,g_fx_last,q.bid,q.ask,lots);
   if(!DollarGate(direction,g_fx_open,g_fx_last)) return;
   if(lots<=0 || OwnPositions()>0 || (direction>0 ? q.bid-stop : stop-q.ask)<=min_dist)
     { g_errors++; Print("NK_OPEN_REFUSED bounds"); return; }
   // Le signal est le premier tick de la fenetre : si la lecture des autres symboles a
   // fait sortir de la fenetre, on abandonne au lieu d'envoyer tard.
   if((long)TimeCurrent()*1000>g_signal_ms+5000)
     { g_timing_gaps++; Print("NK_OPEN_REFUSED fenetre depassee"); return; }
   if(DayAlreadyTraded(g_seen_day))
     { g_errors++; Print("NK_OPEN_REFUSED jour deja traite"); return; }
   if(GuardRequired())
     {
      lots=g_shared_budget.Begin((long)InpMagic,_Symbol,kind,false,entry,stop,lots);
      if(lots<=0.0) return;
     }
   double loss=0;
   if(!OrderCalcProfit(kind,_Symbol,lots,entry,stop,loss) || !MathIsValidNumber(loss)) loss=0;
   PrintFormat("NK_SENT side=%d entry=%.3f stop=%.3f lots=%.2f loss=%.2f equity=%.2f",
               direction,entry,stop,lots,loss,AccountInfoDouble(ACCOUNT_EQUITY));
   g_sent++;
   const bool ok=g_trade.PositionOpen(_Symbol,kind,lots,entry,stop,0,"TokyoNikkei");
   const uint code=g_trade.ResultRetcode();
   if(GuardRequired()) g_shared_budget.Complete(code,g_trade.ResultOrder(),g_trade.ResultDeal());
   if(ok && (code==TRADE_RETCODE_DONE || code==TRADE_RETCODE_DONE_PARTIAL)) g_opened++;
   else { g_errors++; PrintFormat("NK_OPEN_REFUSED %u",code); }
  }

void Counts()
  {
   PrintFormat("NK_COUNTS observed=%d fx_gaps=%d jp_gaps=%d timing_gaps=%d agreed=%d keep=%d skip=%d "
               "missing=%d unsynced=%d sent=%d opened=%d errors=%d close_errors=%d closed_races=%d",
               g_observed,g_fx_gaps,g_jp_gaps,g_timing_gaps,g_agreed,g_keep,g_skip,g_missing,g_unsynced,
               g_sent,g_opened,g_errors,g_close_errors,g_closed_races);
  }

void OnDeinit(const int reason)
  {
   Counts();
  }

double OnTester()
  {
   Counts();
   return TesterStatistics(STAT_PROFIT);
  }
