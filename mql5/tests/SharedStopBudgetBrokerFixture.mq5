// Strategy Tester only: places simulated EUR/USD orders, never a chart trade.
#property strict
#property version "1.000"
#include <Trade/Trade.mqh>
#include <OpenCode/SharedStopBudget.mqh>

const long FIXTURE_MAGIC=2026122007;
CTrade fixture_trade;
ulong fill_orders[];
int stage=0;

bool Expect(const bool ok,const string label)
  {
   if(ok) return true;
   stage=-1;
   PrintFormat("SBG_BROKER_FIXTURE_FAIL %s retcode=%u last=%d",label,fixture_trade.ResultRetcode(),GetLastError());
   ExpertRemove();
   return false;
  }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER) || _Symbol!="EURUSD.pro") return INIT_FAILED;
   fixture_trade.SetAsyncMode(false);
   fixture_trade.SetExpertMagicNumber(FIXTURE_MAGIC);
   return fixture_trade.SetTypeFillingBySymbol(_Symbol) ? INIT_SUCCEEDED : INIT_FAILED;
  }

bool Stops(const double distance,ulong &buy,ulong &sell)
  {
   if(!MQLInfoInteger(MQL_TESTER)) return false;
   MqlTick tick;
   if(!SymbolInfoTick(_Symbol,tick)) return false;
   const double min_volume=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   const double above=NormalizeDouble(tick.ask+distance,_Digits), below=NormalizeDouble(tick.bid-distance,_Digits);
   const double sl_gap=MathMax(10*distance,0.008);
   if(!fixture_trade.BuyStop(min_volume,above,_Symbol,NormalizeDouble(above-sl_gap,_Digits),0)) return false;
   const uint buy_code=fixture_trade.ResultRetcode();
   if(buy_code!=TRADE_RETCODE_PLACED && buy_code!=TRADE_RETCODE_DONE) return false;
   buy=fixture_trade.ResultOrder();
   if(!OrderSelect(buy) || OrderGetInteger(ORDER_TYPE)!=ORDER_TYPE_BUY_STOP) return false;
   if(!fixture_trade.SellStop(min_volume,below,_Symbol,NormalizeDouble(below+sl_gap,_Digits),0)) return false;
   const uint sell_code=fixture_trade.ResultRetcode();
   if(sell_code!=TRADE_RETCODE_PLACED && sell_code!=TRADE_RETCODE_DONE) return false;
   sell=fixture_trade.ResultOrder();
   return buy>0 && sell>0 && buy!=sell && OrderSelect(sell) && OrderGetInteger(ORDER_TYPE)==ORDER_TYPE_SELL_STOP;
  }

bool Remove(const ulong ticket)
  {
   return MQLInfoInteger(MQL_TESTER) && fixture_trade.OrderDelete(ticket) && fixture_trade.ResultRetcode()==TRADE_RETCODE_DONE;
  }

bool Observe(const ENUM_ORDER_TYPE side,const long owner,double &total,double &owned,ulong &positions[],ulong &orders[],double &volumes[])
  {
   return SBGCensus(owner,_Symbol,side,true,total,owned,positions,orders,volumes);
  }

void OnTick()
  {
   if(!MQLInfoInteger(MQL_TESTER) || stage<0 || stage>=2) return;
   MqlDateTime now;
   TimeToStruct(TimeCurrent(),now);
   double total,owned,volumes[];
   ulong positions[],orders[];
   if(stage==0)
     {
      if(now.hour<12) return;
      const double stops_level=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point;
      ulong buy,sell;
      double buy_loss,sell_loss;
      if(!Expect(Stops(MathMax(.002,stops_level+10*_Point),buy,sell),"two_simulated_stops") ||
         !Expect(OrderSelect(buy) && SBGCurrentOrder(buy_loss),"buy_risk") ||
         !Expect(OrderSelect(sell) && SBGCurrentOrder(sell_loss),"sell_risk") ||
         !Expect(Observe(ORDER_TYPE_BUY,0,total,owned,positions,orders,volumes) &&
                 ArraySize(orders)==2 && MathAbs(total-buy_loss-sell_loss)<1e-8,"both_count") ||
         !Expect(!Observe(ORDER_TYPE_BUY,FIXTURE_MAGIC,total,owned,positions,orders,volumes),"same_side_blocked") ||
         !Expect(Remove(buy),"confirmed_cancel") ||
         !Expect(Observe(ORDER_TYPE_BUY,FIXTURE_MAGIC,total,owned,positions,orders,volumes) &&
                 ArraySize(orders)==1 && MathAbs(owned-sell_loss)<1e-8 &&
                 SBGOrderSettled(buy,positions,volumes),"only_confirmed_cancel_frees_risk") ||
         !Expect(Remove(sell),"cleanup_first_pair")) return;
      if(!Expect(Stops(MathMax(.00010,stops_level+4*_Point),buy,sell),"two_close_simulated_stops") ||
         !Expect(SBGRemember(fill_orders,buy) && SBGRemember(fill_orders,sell),"track_both")) return;
      Print("SBG_BROKER_FIXTURE_CANCEL_PASS two simultaneous stops, duplicate refusal, confirmed cancellation");
      stage=1;
     }
   else if(Observe(ORDER_TYPE_BUY,0,total,owned,positions,orders,volumes) && ArraySize(orders)==0 &&
           ArraySize(positions)==2)
     {
      ulong no_prior_positions[];
      if(!Expect(total>0 && SBGReconciled(no_prior_positions,fill_orders,positions,orders,volumes),
                 "both_stop_fills_reconciled")) return;
      stage=2;
      Print("SBG_BROKER_FIXTURE_PASS two simulated fills reconciled with the broker book");
      ExpertRemove();
     }
  }

double OnTester() { return stage==2 ? 1.0 : -1.0; }
