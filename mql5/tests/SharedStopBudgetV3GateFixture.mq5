// Strategy Tester only: exercises the v3 production gate with a simulated broker book and a 4-robot registry.
#property strict
#property version "1.000"
#define SBG_GATE_TESTER_ONLY
#include <Trade/Trade.mqh>
#include <OpenCode/SharedStopBudgetV3.mqh>

CTrade lab_trade,removed_trade;
bool tried=false,passed=false;
const long REMOVED=2026122499;

bool Expect(const bool ok,const string label)
  {
   if(!ok) { Print("SBG_GATE_FAIL ",label); ExpertRemove(); }
   return ok;
  }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER) || _Symbol!="EURUSD.pro") return INIT_FAILED;
   lab_trade.SetAsyncMode(false);
   lab_trade.SetExpertMagicNumber(2026122007);
   removed_trade.SetAsyncMode(false);
   removed_trade.SetExpertMagicNumber(REMOVED);
   return lab_trade.SetTypeFillingBySymbol(_Symbol) && removed_trade.SetTypeFillingBySymbol(_Symbol) ?
          INIT_SUCCEEDED : INIT_FAILED;
  }

bool FixtureBudget()
  {
   const long stamp=(long)TimeGMT()*1000, broker=(long)TimeCurrent()*1000;
   const string wire="SBG3\t62644067\tOANDATMS-MT5\tEUR\t"+(string)stamp+"\t2000000\tneutral\t"+(string)broker+"\t4\n"
                     "2026122010\tGOLD.pro\t500000\n2026122007\tEURUSD.pro\t500000\n"
                     "2026122108\tGBPUSD.pro\t500000\n2026122401\tUSDJPY.pro\t500000\nEND\n";
   const int f=FileOpen(SBG_DIR+SBG_BUDGET_FILE,FILE_WRITE|FILE_BIN|FILE_ANSI);
   if(f==INVALID_HANDLE) return false;
   const bool written=FileWriteString(f,wire)==(uint)StringLen(wire);
   FileClose(f);
   return written;
  }

void OnTick()
  {
   if(!MQLInfoInteger(MQL_TESTER) || tried) return;
   MqlDateTime now;
   TimeToStruct(TimeCurrent(),now);
   if(now.hour<12) return;
   tried=true;
   CSBGJournal initialize;
   if(!Expect(initialize.Open(SBG_DIR+SBG_JOURNAL_FILE,true),"initialize_journal") || !Expect(FixtureBudget(),"fresh_budget")) return;
   initialize.Release();
   MqlTick tick;
   if(!Expect(SymbolInfoTick(_Symbol,tick),"quote")) return;
   const double buy=NormalizeDouble(tick.ask+0.002,_Digits), sell=NormalizeDouble(tick.bid-0.002,_Digits);
   const double buy_sl=NormalizeDouble(buy-0.005,_Digits), sell_sl=NormalizeDouble(sell+0.005,_Digits);
   const long owner=2026122007;
   CSharedStopBudget *gate=new CSharedStopBudget;
   if(!Expect(gate.Begin(owner,_Symbol,ORDER_TYPE_BUY,true,buy,buy_sl,1.0)==0,"uncommissioned_cannot_dispatch"))
     { delete gate; return; }
   const int marker=FileOpen(SBG_MARKER,FILE_WRITE|FILE_BIN);
   if(!Expect(marker!=INVALID_HANDLE,"commissioning_marker_open")) { delete gate; return; }
   const bool marked=FileWriteLong(marker,SBG_SEAL)==8;
   FileClose(marker);
   if(!Expect(marked,"commissioning_marker_write")) { delete gate; return; }
   const double first=gate.Begin(owner,_Symbol,ORDER_TYPE_BUY,true,buy,buy_sl,1.0);
   if(!Expect(first>0,"first_size") || !Expect(gate.Begin(owner,_Symbol,ORDER_TYPE_SELL,true,sell,sell_sl,1.0)==0,
                                               "second_request_waits_for_first")) { delete gate; return; }
   const bool buying=lab_trade.BuyStop(first,buy,_Symbol,buy_sl,0);
   const ulong bid_ticket=lab_trade.ResultOrder();
   gate.Complete(lab_trade.ResultRetcode(),bid_ticket,lab_trade.ResultDeal());
   if(!Expect(buying && bid_ticket>0,"first_simulated_stop")) { delete gate; return; }
   const double second=gate.Begin(owner,_Symbol,ORDER_TYPE_SELL,true,sell,sell_sl,1.0);
   if(!Expect(second>0,"opposite_side_keeps_a_share")) { delete gate; return; }
   const bool selling=lab_trade.SellStop(second,sell,_Symbol,sell_sl,0);
   const ulong ask_ticket=lab_trade.ResultOrder();
   gate.Complete(lab_trade.ResultRetcode(),ask_ticket,lab_trade.ResultDeal());
   double bid_risk,ask_risk;
   const double ea_share=AccountInfoDouble(ACCOUNT_EQUITY)*.005;
   if(!Expect(selling && ask_ticket>0 && OrderSelect(bid_ticket) && SBGCurrentOrder(bid_risk) &&
              OrderSelect(ask_ticket) && SBGCurrentOrder(ask_risk) &&
              bid_risk<=ea_share/2+1e-8 && ask_risk<=ea_share/2+1e-8,"both_pending_risks_within_four_robot_share") ||
      !Expect(gate.Begin(owner,_Symbol,ORDER_TYPE_BUY,true,buy,buy_sl,1.0)==0,"duplicate_rejected") ||
      !Expect(lab_trade.OrderDelete(bid_ticket) && lab_trade.ResultRetcode()==TRADE_RETCODE_DONE,"cancel_confirmed"))
     { delete gate; return; }
   // A robot that is no longer in the registry cannot open, but its open risk still counts.
   CSharedStopBudget *absent=new CSharedStopBudget;
   const bool refused=absent.Begin(REMOVED,_Symbol,ORDER_TYPE_BUY,false,tick.ask,NormalizeDouble(tick.bid-0.005,_Digits),1.0)==0;
   delete absent;
   if(!Expect(refused,"absent_robot_refused")) { delete gate; return; }
   double per_lot,step;
   const double stop=NormalizeDouble(tick.bid-0.005,_Digits);
   if(!Expect(SBGLoss(_Symbol,ORDER_TYPE_BUY,1.0,tick.ask,stop,per_lot) && SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP,step),
              "removed_robot_loss")) { delete gate; return; }
   const double removed_lots=MathFloor((AccountInfoDouble(ACCOUNT_EQUITY)*.016/per_lot)/step)*step;
   if(!Expect(removed_lots>0 && removed_trade.Buy(removed_lots,_Symbol,0,stop,0) &&
              removed_trade.ResultRetcode()==TRADE_RETCODE_DONE,"removed_robot_position")) { delete gate; return; }
   double total,owned;
   ulong ids[],orders[];
   double volumes[];
   if(!Expect(SBGCensus(owner,_Symbol,ORDER_TYPE_BUY,true,total,owned,ids,orders,volumes),"census_with_removed_robot"))
     { delete gate; return; }
   const double equity=AccountInfoDouble(ACCOUNT_EQUITY);
   const double room=SBGAdmissionRoom(equity,total,owned,500000,true);
   const double third=gate.Begin(owner,_Symbol,ORDER_TYPE_BUY,true,buy,buy_sl,1.0);
   double third_risk;
   if(!Expect(room<ea_share/2-1e-6,"removed_robot_risk_reduces_room") ||
      !Expect(third>0 && SBGLoss(_Symbol,ORDER_TYPE_BUY,third,buy,buy_sl,third_risk) && third_risk<=room+1e-8,
              "headroom_respects_removed_robot_exposure")) { delete gate; return; }
   gate.Complete(TRADE_RETCODE_TIMEOUT,0,0); // An ambiguous result must not free a new slot.
   delete gate;
   CSharedStopBudget restarted;
   if(!Expect(restarted.Begin(owner,_Symbol,ORDER_TYPE_BUY,true,buy,buy_sl,1.0)==0,"uncertain_request_survives_reload") ||
      !Expect(lab_trade.OrderDelete(ask_ticket) && lab_trade.ResultRetcode()==TRADE_RETCODE_DONE,"exit_management_separate") ||
      !Expect(removed_trade.PositionClose(_Symbol) && removed_trade.ResultRetcode()==TRADE_RETCODE_DONE,
              "removed_robot_exit_independent")) return;
   passed=true;
   PrintFormat("SBG_GATE_PASS v3 4 robots: stops %.2f and %.2f lots; absent robot refused; removed robot risk counted (room %.2f, %.2f lots)",
               first,second,room,third);
   ExpertRemove();
  }

double OnTester() { return passed ? 1.0 : -1.0; }
