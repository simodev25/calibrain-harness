// Temporary Strategy Tester fixture. There is deliberately no chart mode.
#property strict
#property version "1.000"
#include <Trade/Trade.mqh>
#include "JapanHolidays.mqh"

input bool InpStop=true;
#include "ResidualGate.mqh"
const ulong nk_magic=2026122317;
const string nk_symbol="JP225.pro";
CTrade nk_trade;
datetime seen_day=0;
long start_ms=0, signal_ms=0, flat_ms=0, fx_last_ms=0;
bool decided=true;
double fx_open=0,fx_last=0;
int observed=0,fx_gaps=0,jp_gaps=0,timing_gaps=0,agreed=0,sent=0,opened=0,errors=0,close_errors=0,closed_races=0;

datetime LastSundayAtThree(const int year,const int month)
  {
   MqlDateTime t={}; t.year=year; t.mon=month; t.day=31; t.hour=3;
   const datetime finish=StructToTime(t);
   TimeToStruct(finish,t);
   return finish-86400*t.day_of_week;
  }

bool TokyoAnchors(const datetime day,long &start,long &signal)
  {
   MqlDateTime t;
   TimeToStruct(day,t);
   if(t.day_of_week==0 || t.day_of_week==6 || (t.mon==1 && t.day<=3) || (t.mon==12 && t.day==31)) return false;
   const int key=t.year*10000+t.mon*100+t.day;
   for(int i=0;i<ArraySize(cabinet_holidays);i++) if(cabinet_holidays[i]==key) return false;
   const bool summer=day>=LastSundayAtThree(t.year,3) && day<LastSundayAtThree(t.year,10);
   // The Tokyo morning windows always lie on the same calendar date in Warsaw.
   const int shift=summer ? 7 : 8;
   start=((long)day+(9-shift)*3600+15*60)*1000;
   signal=start+900000;
   return true;
  }

int Signal(const double fx,const double jp)
  {
   if(fx>0 && jp>0) return 1;
   if(fx<0 && jp<0) return -1;
   return 0;
  }

bool SelfTest()
  {
   long lo,hi;
   return TokyoAnchors(D'2026.01.05 00:00',lo,hi) && lo==(long)D'2026.01.05 01:15'*1000 && hi-lo==900000 &&
          TokyoAnchors(D'2026.07.01 00:00',lo,hi) && lo==(long)D'2026.07.01 02:15'*1000 &&
          !TokyoAnchors(D'2026.05.06 00:00',lo,hi) && !TokyoAnchors(D'2026.01.02 00:00',lo,hi) &&
          Signal(7,3)==1 && Signal(-7,-3)==-1 && Signal(7,-3)==0 && Signal(0,3)==0;
  }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) ||
      _Symbol!="USDJPY.pro" || (_Period!=PERIOD_M5 && _Period!=PERIOD_M15) || _Digits!=3 ||
      AccountInfoString(ACCOUNT_CURRENCY)!="USD" || SymbolInfoString(_Symbol,SYMBOL_CURRENCY_BASE)!="USD" ||
      SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT)!="JPY" ||
      SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE)!=100000 || !SelfTest()) return INIT_FAILED;
   if(!SymbolSelect(nk_symbol,true) || StringFind(SymbolInfoString(nk_symbol,SYMBOL_DESCRIPTION),"Japan 225 Futures")!=0)
      return INIT_FAILED;
   if(InpResidual && (!SymbolSelect(tr_eur,true) || !SymbolSelect(tr_gbp,true) ||
      SymbolInfoString(tr_eur,SYMBOL_CURRENCY_BASE)!="EUR" || SymbolInfoString(tr_eur,SYMBOL_CURRENCY_PROFIT)!="USD" ||
      SymbolInfoString(tr_gbp,SYMBOL_CURRENCY_BASE)!="GBP" || SymbolInfoString(tr_gbp,SYMBOL_CURRENCY_PROFIT)!="USD"))
      return INIT_FAILED;
   nk_trade.SetAsyncMode(false);
   nk_trade.SetExpertMagicNumber(nk_magic);
   nk_trade.SetDeviationInPoints(20);
   PrintFormat("NK_SELF_TEST_PASS protected=%d symbol_info=%s",(int)InpStop,SymbolInfoString(nk_symbol,SYMBOL_DESCRIPTION));
   return nk_trade.SetTypeFillingBySymbol(_Symbol) ? INIT_SUCCEEDED : INIT_FAILED;
  }

double Lots(const ENUM_ORDER_TYPE kind,const double entry,const double virtual_stop)
  {
   const double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   const double maximum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX), eq=AccountInfoDouble(ACCOUNT_EQUITY);
   double usd=0;
   if(step<=0 || minimum<=0 || maximum<minimum || eq<=0 ||
      !OrderCalcProfit(kind,_Symbol,1.0,entry,virtual_stop,usd) || !MathIsValidNumber(usd) || usd>=0) return 0;
   const double rounded=NormalizeDouble(MathFloor(MathMin(MathMin(eq*0.005/(-usd),eq*10/100000.0),maximum)/step)*step,8);
   return rounded>=minimum ? rounded : 0;
  }

bool Nikkei(double &signed_move,double &op,double &cl)
  {
   MqlRates bars[];
   const datetime start=(datetime)(start_ms/1000);
   if(CopyRates(nk_symbol,PERIOD_M1,start,start+840,bars)!=15) return false;
   for(int i=0;i<15;i++)
      if(bars[i].time!=start+60*i || bars[i].tick_volume<=0 || bars[i].open<=0 || bars[i].close<=0) return false;
   op=bars[0].open; cl=bars[14].close; signed_move=cl-op;
   return true;
  }

void CloseWhenDue(const MqlTick &q)
  {
   if(flat_ms<=0 || q.time_msc<flat_ms) return;
   if(!PositionSelect(_Symbol)) { flat_ms=0; return; }
   if(PositionGetInteger(POSITION_MAGIC)!=(long)nk_magic) return;
   const bool sent_close=nk_trade.PositionClose((ulong)PositionGetInteger(POSITION_TICKET));
   const uint code=nk_trade.ResultRetcode();
   if(sent_close && code==TRADE_RETCODE_DONE) flat_ms=0;
   else if(code==TRADE_RETCODE_POSITION_CLOSED)
     { closed_races++; flat_ms=0; Print("NK_CLOSE_ALREADY_DONE"); }
   else { close_errors++; PrintFormat("NK_CLOSE_FAILURE %u",code); }
  }

void OnTick()
  {
   if(!MQLInfoInteger(MQL_TESTER)) return;
   MqlTick q;
   if(!SymbolInfoTick(_Symbol,q) || q.bid<=0 || q.ask<q.bid) return;
   CloseWhenDue(q);
   const datetime day=q.time-q.time%86400;
   if(day!=seen_day)
     {
      seen_day=day;
      decided=!TokyoAnchors(day,start_ms,signal_ms);
      fx_open=0;fx_last=0;fx_last_ms=0;
     }
   if(decided || q.time_msc<start_ms) return;
   if(q.time_msc<signal_ms)
     {
      if(fx_open==0 && q.time_msc<=start_ms+5000) fx_open=(q.bid+q.ask)/2;
      fx_last=(q.bid+q.ask)/2; fx_last_ms=q.time_msc;
      return;
     }
   if(q.time_msc<signal_ms+1000) return;
   decided=true;
   observed++;
   if(fx_open<=0 || fx_last_ms<signal_ms-5000) { fx_gaps++; Print("NK_GAP fx"); return; }
   if(q.time_msc>signal_ms+5000) { timing_gaps++; Print("NK_GAP entry"); return; }
   double mv=0,op=0,cl=0;
   if(!Nikkei(mv,op,cl)) { jp_gaps++; Print("NK_GAP jp"); return; }
   const int direction=Signal(fx_last-fx_open,mv);
   if(direction==0) return;
   agreed++;
   const double entry=direction>0 ? q.ask : q.bid;
   const double virtual_sl=NormalizeDouble(entry-direction*0.20,_Digits);
   const ENUM_ORDER_TYPE kind=direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   const double min_dist=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point;
   const double lots=Lots(kind,entry,virtual_sl);
   PrintFormat("NK_SIGNAL side=%d jp=%.2f/%.2f fx=%.4f/%.4f bid=%.3f ask=%.3f lots=%.2f",
               direction,op,cl,fx_open,fx_last,q.bid,q.ask,lots);
   if(InpResidual && !TRGate(direction,start_ms,signal_ms,fx_open,fx_last)) return;
   if(lots<=0 || PositionSelect(_Symbol) ||
      (InpStop && (direction>0 ? q.bid-virtual_sl : virtual_sl-q.ask)<=min_dist))
     { errors++; Print("NK_OPEN_REFUSED bounds"); return; }
   sent++;
   const bool ok=nk_trade.PositionOpen(_Symbol,kind,lots,entry,InpStop ? virtual_sl : 0,0,"TokyoNikkeiNativeLab");
   const uint code=nk_trade.ResultRetcode();
   if(ok && (code==TRADE_RETCODE_DONE || code==TRADE_RETCODE_DONE_PARTIAL) && PositionSelect(_Symbol) &&
      PositionGetInteger(POSITION_MAGIC)==(long)nk_magic)
     {
      const long fill=PositionGetInteger(POSITION_TIME_MSC);
      flat_ms=fill+900000;
      opened++;
     }
   else { errors++; PrintFormat("NK_OPEN_REFUSED %u",code); }
  }

double OnTester()
  {
   PrintFormat("NK_COUNTS protected=%d observed=%d fx_gaps=%d jp_gaps=%d timing_gaps=%d agreed=%d sent=%d opened=%d errors=%d close_errors=%d closed_races=%d",
               (int)InpStop,observed,fx_gaps,jp_gaps,timing_gaps,agreed,sent,opened,errors,close_errors,closed_races);
   PrintFormat("TR_COUNTS filter=%d keep=%d skip=%d missing=%d unsynced=%d",
               (int)InpResidual,tr_keep,tr_skip,tr_missing,tr_unsynced);
   return TesterStatistics(STAT_PROFIT);
  }
