// Strategy Tester only: exercises the production gate with a simulated broker book.
#property strict
#property version "1.000"
#define SBG_GATE_TESTER_ONLY
#include <Trade/Trade.mqh>
#include <OpenCode/SharedStopBudget.mqh>

CTrade lab_trade;
bool tried=false,passed=false;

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
   return lab_trade.SetTypeFillingBySymbol(_Symbol) ? INIT_SUCCEEDED : INIT_FAILED;
  }

bool FixtureBudget()
  {
   const long stamp=(long)TimeGMT()*1000, broker=(long)TimeCurrent()*1000;
   const string wire="SBG2\t62644067\tOANDATMS-MT5\tEUR\t"+(string)stamp+"\t2000000\tneutral\t"+(string)broker+"\n"
                     "2026122010\tGOLD.pro\t666666\n2026122007\tEURUSD.pro\t666666\n2026122108\tGBPUSD.pro\t666666\nEND\n";
   const int f=FileOpen(SBG_DIR+"shared-stop-budget.tsv",FILE_WRITE|FILE_BIN|FILE_ANSI);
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
   const string journal_path=SBG_DIR+"shared-stop-journal.bin";
   CSBGJournal initialize;
   if(!Expect(initialize.Open(journal_path,true),"initialize_journal") || !Expect(FixtureBudget(),"fresh_budget")) return;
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
   const double ea_share=AccountInfoDouble(ACCOUNT_EQUITY)*.00666666;
   if(!Expect(selling && ask_ticket>0 && OrderSelect(bid_ticket) && SBGCurrentOrder(bid_risk) &&
              OrderSelect(ask_ticket) && SBGCurrentOrder(ask_risk) &&
              bid_risk<=ea_share/2+1e-8 && ask_risk<=ea_share/2+1e-8,"both_pending_risks_within_share") ||
      !Expect(gate.Begin(owner,_Symbol,ORDER_TYPE_BUY,true,buy,buy_sl,1.0)==0,"duplicate_rejected") ||
      !Expect(lab_trade.OrderDelete(bid_ticket) && lab_trade.ResultRetcode()==TRADE_RETCODE_DONE,"cancel_confirmed") ||
      !Expect(gate.Begin(owner,_Symbol,ORDER_TYPE_BUY,true,buy,buy_sl,1.0)>0,"confirmed_cancel_returns_headroom"))
     { delete gate; return; }
   gate.Complete(TRADE_RETCODE_TIMEOUT,0,0); // An ambiguous result must not free a new slot.
   delete gate;
   CSharedStopBudget restarted;
   if(!Expect(restarted.Begin(owner,_Symbol,ORDER_TYPE_BUY,true,buy,buy_sl,1.0)==0,"uncertain_request_survives_reload") ||
      !Expect(lab_trade.OrderDelete(ask_ticket) && lab_trade.ResultRetcode()==TRADE_RETCODE_DONE,"exit_management_separate")) return;
   passed=true;
   PrintFormat("SBG_GATE_PASS two guarded stops %.2f and %.2f lots; duplicate, cancellation, timeout after reload",first,second);
   ExpertRemove();
  }

double OnTester() { return passed ? 1.0 : -1.0; }
