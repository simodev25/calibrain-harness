#include "TokyoResidual.mqh"

input bool InpResidual=false;
const string tr_eur="EURUSD.pro",tr_gbp="GBPUSD.pro";
int tr_keep=0,tr_skip=0,tr_missing=0,tr_unsynced=0;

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

bool TRGate(const int direction,const long start,const long finish,const double usd0,const double usd1)
  {
   MqlTick e0,g0,e1,g1;
   if(!TRLastQuote(tr_eur,start,e0) || !TRLastQuote(tr_gbp,start,g0) ||
      !TRLastQuote(tr_eur,finish,e1) || !TRLastQuote(tr_gbp,finish,g1))
     { tr_missing++; PrintFormat("TR_DECISION missing side=%d",direction); return false; }
   if(!TRAligned(start,e0.time_msc,g0.time_msc) || !TRAligned(finish,e1.time_msc,g1.time_msc))
     { tr_unsynced++; PrintFormat("TR_DECISION unsynced side=%d",direction); return false; }
   const double em0=(e0.bid+e0.ask)/2,em1=(e1.bid+e1.ask)/2,gm0=(g0.bid+g0.ask)/2,gm1=(g1.bid+g1.ask)/2;
   double value=0;
   if(!TRResidual(usd0,usd1,em0,em1,gm0,gm1,value))
     { tr_missing++; PrintFormat("TR_DECISION missing side=%d",direction); return false; }
   const bool ok=direction*value>0;
   PrintFormat("TR_DECISION %s side=%d anchors=%I64d,%I64d ticks=%I64d,%I64d,%I64d,%I64d mids=%.8f,%.8f,%.8f,%.8f usd=%.8f,%.8f residual=%.12f",
               ok ? "keep" : "skip",direction,start,finish,e0.time_msc,g0.time_msc,e1.time_msc,g1.time_msc,
               em0,gm0,em1,gm1,usd0,usd1,value);
   if(ok) tr_keep++; else tr_skip++;
   return ok;
  }
