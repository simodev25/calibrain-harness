#ifndef SBG3_MQH
#define SBG3_MQH

#include "SharedStopBudgetMathV3.mqh"

// Version 3: the allocation table follows the robot registry (1 to 8 robots).
// It lives beside SBG2 and never reads or writes the SBG2 exchange files.
#ifdef SBG_GATE_TESTER_ONLY
const string SBG_DIR="SBGGateFixture\\";
const string SBG_MARKER="SBGGateFixture\\test-commissioned-v3.bin";
#else
const string SBG_DIR="PortfolioObserver\\dashboard-v1\\";
const string SBG_MARKER="PortfolioObserver\\dashboard-v1.shared-stop-v3-62644067-commissioned.bin";
#endif
const string SBG_BUDGET_FILE="shared-stop-budget-v3.tsv";
const string SBG_JOURNAL_FILE="shared-stop-journal-v3.bin";
const long SBG_LOGIN=62644067;
const string SBG_SERVER="OANDATMS-MT5";
const long SBG_SEAL=202612240301;
const int SBG_JOURNAL_HEADER=48;
#define SBG_MAX_TRACKED 64

struct SBGPacket
  {
   long stamp,broker_stamp;
   int count;
   long magic[9];
   string symbol[9];
   int units[9];
   ulong fingerprint;
  };

bool SBGDemo(void)
  {
#ifdef SBG_GATE_TESTER_ONLY
   // Compile-time only: this artifact cannot admit an order outside the Strategy Tester.
   return MQLInfoInteger(MQL_TESTER) && AccountInfoString(ACCOUNT_CURRENCY)=="EUR" &&
          AccountInfoInteger(ACCOUNT_MARGIN_MODE)==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
#else
   return !MQLInfoInteger(MQL_TESTER) && TerminalInfoInteger(TERMINAL_CONNECTED) &&
          AccountInfoInteger(ACCOUNT_LOGIN)==SBG_LOGIN && AccountInfoString(ACCOUNT_SERVER)==SBG_SERVER &&
          AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO &&
          AccountInfoInteger(ACCOUNT_MARGIN_MODE)==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING &&
          AccountInfoString(ACCOUNT_CURRENCY)=="EUR";
#endif
  }

void SBGLogConfigured(const long magic,const string symbol)
  {
   PrintFormat("SBG_MODE configured shared=4.00%% registry=SBG3 login=%I64d symbol=%s magic=%I64d eligible=%d terminal=%d ea=%d",
               AccountInfoInteger(ACCOUNT_LOGIN),symbol,magic,(int)SBGDemo(),
               (int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED),(int)MQLInfoInteger(MQL_TRADE_ALLOWED));
  }

bool SBGCommissioned(void)
  {
   const int f=FileOpen(SBG_MARKER,FILE_READ|FILE_BIN|FILE_SHARE_READ);
   if(f==INVALID_HANDLE) return false;
   const bool commissioned=FileSize(f)==8 && FileReadLong(f)==SBG_SEAL;
   FileClose(f);
   return commissioned;
  }

bool SBGTradeAllowed(void)
  {
#ifdef SBG_GATE_TESTER_ONLY
   return MQLInfoInteger(MQL_TESTER)!=0;
#else
   return TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) && MQLInfoInteger(MQL_TRADE_ALLOWED) &&
          AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) && AccountInfoInteger(ACCOUNT_TRADE_EXPERT);
#endif
  }

bool SBGBrokerReady(const string symbol)
  {
   const datetime last=TimeCurrent(), server=TimeTradeServer();
   MqlTick tick;
   return last>86400 && server>=last && server-last<=60 && SymbolInfoTick(symbol,tick) &&
          tick.time>0 && server>=tick.time && server-tick.time<=60 &&
          HistorySelect(last-86400,server) && SBGDemo();
  }

bool SBGDigits(const string text,const int minimum,const int maximum)
  {
   const int length=StringLen(text);
   if(length<minimum || length>maximum) return false;
   for(int i=0;i<length;i++)
      if(StringGetCharacter(text,i)<48 || StringGetCharacter(text,i)>57) return false;
   return true;
  }

ulong SBGFingerprint(const SBGPacket &allocation)
  {
   // FNV-1a 64 over "magic<TAB>symbol<TAB>units<LF>" in file order.
   ulong hash=0xCBF29CE484222325;
   for(int i=0;i<allocation.count;i++)
     {
      const string row=IntegerToString(allocation.magic[i])+"\t"+allocation.symbol[i]+"\t"+
                       IntegerToString(allocation.units[i])+"\n";
      for(int k=0;k<StringLen(row);k++)
        {
         hash^=(ulong)StringGetCharacter(row,k);
         hash*=0x100000001B3;
        }
     }
   return hash;
  }

int SBGFind(const SBGPacket &allocation,const long magic,const string symbol)
  {
   for(int i=0;i<allocation.count;i++)
      if(allocation.magic[i]==magic && allocation.symbol[i]==symbol) return i;
   return -1;
  }

bool SBGParse(const string wire,const long now_ms,const long broker_now_ms,SBGPacket &allocation)
  {
   allocation.count=0;
   string lines[],row[];
   if(StringLen(wire)<1 || StringLen(wire)>1024 || StringGetCharacter(wire,StringLen(wire)-1)!=10) return false;
   const int total=StringSplit(wire,10,lines);
   if(total<4 || StringSplit(lines[0],9,row)!=9 || row[0]!="SBG3" || row[1]!="62644067" || row[2]!=SBG_SERVER ||
      row[3]!="EUR" || !SBGDigits(row[4],13,13) || row[5]!="4000000" ||
      (row[6]!="neutral" && row[6]!="scored") || !SBGDigits(row[7],13,13) || !SBGDigits(row[8],1,1)) return false;
   const int count=(int)StringToInteger(row[8]);
   const bool neutral=row[6]=="neutral";
   const long stamp=StringToInteger(row[4]), broker_stamp=StringToInteger(row[7]);
   int low,high;
   if(!SBGUnitBounds(count,low,high) || !((total==count+3 && lines[count+2]=="") || total==count+2) ||
      lines[count+1]!="END") return false;
   if(stamp<1000000000000 || broker_stamp<1000000000000 || stamp>now_ms || now_ms-stamp>90000 ||
      broker_stamp>broker_now_ms || broker_now_ms-broker_stamp>90000) return false;
   long sum=0;
   for(int i=0;i<count;i++)
     {
      if(StringSplit(lines[i+1],9,row)!=3 || !SBGDigits(row[0],10,10) || StringGetCharacter(row[0],0)==48 ||
         StringLen(row[1])<1 || StringLen(row[1])>63 || !SBGDigits(row[2],1,7) || StringGetCharacter(row[2],0)==48)
         return false;
      const long magic=StringToInteger(row[0]);
      const int units=(int)StringToInteger(row[2]);
      if(units<low || units>high || (neutral && units!=SBGNeutralUnits(count))) return false;
      for(int k=0;k<i;k++) if(allocation.magic[k]==magic && allocation.symbol[k]==row[1]) return false;
      allocation.magic[i]=magic; allocation.symbol[i]=row[1]; allocation.units[i]=units;
      sum+=units;
     }
   if(sum>SBG_CAP_UNITS) return false;
   allocation.count=count; allocation.stamp=stamp; allocation.broker_stamp=broker_stamp;
   allocation.fingerprint=SBGFingerprint(allocation);
   return true;
  }

bool SBGRead(SBGPacket &allocation)
  {
   const int h=FileOpen(SBG_DIR+SBG_BUDGET_FILE,FILE_READ|FILE_BIN|FILE_SHARE_READ);
   if(h==INVALID_HANDLE) return false;
   const ulong size=FileSize(h);
   uchar bytes[];
   bool read=false;
   if(size>0 && size<=1024 && ArrayResize(bytes,(int)size)==(int)size)
      read=FileReadArray(h,bytes,0,(int)size)==(uint)size;
   FileClose(h);
   // TimeCurrent is the broker timestamp of the OnTick, not the wall-clock based TimeTradeServer.
   return read && SBGParse(CharArrayToString(bytes,0,(int)size,CP_UTF8),(long)TimeGMT()*1000,
                           (long)TimeCurrent()*1000,allocation);
  }

// Exclusive owner for one magic/symbol in this terminal. Held until EA deinit;
// its presence never gates stop management, cancellation or timed exits.
class CSBGExecutionOwner
  {
private:
   int handle;
   string path;

public:
   CSBGExecutionOwner(void):handle(INVALID_HANDLE) {}
   ~CSBGExecutionOwner(void) { Release(); }
   bool Acquire(const string requested)
     {
      if(handle!=INVALID_HANDLE) return requested==path;
      handle=FileOpen(requested,FILE_READ|FILE_WRITE|FILE_BIN);
      if(handle==INVALID_HANDLE) return false;
      path=requested;
      return true;
     }
   void Release(void) { if(handle!=INVALID_HANDLE) { FileClose(handle);handle=INVALID_HANDLE; } }
  };

// Exclusive terminal-local file. Its in-flight flag survives disposal, crashes and reboots.
class CSBGJournal
  {
private:
   int  handle;
   long state,stamp,broker_stamp,count;
   ulong fingerprint;

   bool WriteLong(const long value) { return FileWriteLong(handle,value)==8; }
   bool Flush(void)
     {
      ResetLastError();
      FileFlush(handle);
      return GetLastError()==0;
     }
   bool Flag(const long value)
     {
      if(handle==INVALID_HANDLE || !FileSeek(handle,8,SEEK_SET) || !WriteLong(value) || !Flush()) return false;
      state=value;
      return true;
     }
   bool WriteTickets(const ulong &tickets[])
     {
      ulong buffer[SBG_MAX_TRACKED];
      ArrayInitialize(buffer,0);
      const int size=ArraySize(tickets);
      if(size>SBG_MAX_TRACKED) return false;
      for(int i=0;i<size;i++)
        {
         if(tickets[i]==0) return false;
         buffer[i]=tickets[i];
        }
      return FileWriteArray(handle,buffer,0,SBG_MAX_TRACKED)==SBG_MAX_TRACKED;
     }
   bool ReadTickets(ulong &tickets[])
     {
      ulong buffer[SBG_MAX_TRACKED];
      if(FileReadArray(handle,buffer,0,SBG_MAX_TRACKED)!=SBG_MAX_TRACKED) return false;
      int size=0;
      while(size<SBG_MAX_TRACKED && buffer[size]!=0) size++;
      for(int i=size;i<SBG_MAX_TRACKED;i++) if(buffer[i]!=0) return false;
      return ArrayResize(tickets,size)==size && (size==0 || ArrayCopy(tickets,buffer,0,0,size)==size);
     }

public:
   CSBGJournal(void):handle(INVALID_HANDLE),state(1),stamp(0),broker_stamp(0),count(0),fingerprint(0) {}
   ~CSBGJournal(void) { Release(); }
   bool Open(const string path,const bool initialize=false)
     {
      if(handle!=INVALID_HANDLE) return false;
      const bool existed=FileIsExist(path);
      if(!existed && !initialize) return false;
      // No FILE_SHARE flags; a second EA cannot read/write the reservation while this handle is held.
      handle=FileOpen(path,FILE_READ|FILE_WRITE|FILE_BIN);
      if(handle==INVALID_HANDLE) return false;
      if(FileSize(handle)==0 && !existed && initialize)
        {
         ulong empty[];
         if(!(WriteLong(SBG_SEAL) && WriteLong(0) && WriteLong(0) && WriteLong(0) &&
              WriteLong(0) && WriteLong(0) && WriteTickets(empty) && WriteTickets(empty) && Flush()))
           { Release(); return false; }
        }
      if(FileSize(handle)!=SBG_JOURNAL_HEADER+16*SBG_MAX_TRACKED || !FileSeek(handle,0,SEEK_SET)) { Release(); return false; }
      ResetLastError();
      const long seal=FileReadLong(handle);
      state=FileReadLong(handle); stamp=FileReadLong(handle); broker_stamp=FileReadLong(handle);
      count=FileReadLong(handle); fingerprint=(ulong)FileReadLong(handle);
      if(seal!=SBG_SEAL || (state!=0 && state!=1) || stamp<0 || broker_stamp<0 || count<0 || count>SBG_MAX_ROBOTS ||
         GetLastError()!=0)
        { Release(); return false; }
      return true;
     }
   void Release(void) { if(handle!=INVALID_HANDLE) { FileClose(handle);handle=INVALID_HANDLE; } }
   bool Uncertain(void) const { return state!=0; }
   bool MarkUncertain(void) { return state==0 && Flag(1); }
   bool ReleaseProven(void) { return state==1 && Flag(0); }
   bool Track(ulong &positions[],ulong &orders[])
     {
      return handle!=INVALID_HANDLE && FileSeek(handle,SBG_JOURNAL_HEADER,SEEK_SET) && ReadTickets(positions) && ReadTickets(orders);
     }
   bool Store(const ulong &positions[],const ulong &orders[])
     {
      // The persisted uncertainty flag must precede any modification to the exposure records.
      return handle!=INVALID_HANDLE && state==1 && FileSeek(handle,SBG_JOURNAL_HEADER,SEEK_SET) &&
             WriteTickets(positions) && WriteTickets(orders) && Flush();
     }
   bool Sequence(const SBGPacket &next)
     {
      if(handle==INVALID_HANDLE || next.stamp<stamp || next.count<1) return false;
      // Same issue time with another table (robot list or shares) is a rewritten allocation.
      if(next.stamp==stamp)
         return next.broker_stamp==broker_stamp && next.count==count && next.fingerprint==fingerprint;
      if(!FileSeek(handle,16,SEEK_SET) || !WriteLong(next.stamp) || !WriteLong(next.broker_stamp) ||
         !WriteLong(next.count) || !WriteLong((long)next.fingerprint) || !Flush()) return false;
      stamp=next.stamp; broker_stamp=next.broker_stamp; count=next.count; fingerprint=next.fingerprint;
      return true;
     }
  };

bool SBGPositive(const double value) { return MathIsValidNumber(value) && value>0; }

bool SBGLoss(const string symbol,const ENUM_ORDER_TYPE side,const double lots,const double price,
             const double stop,double &loss)
  {
   loss=0;
   double point;
   if(!SBGPositive(lots) || !SBGPositive(price) || !SBGPositive(stop) ||
      !SymbolInfoDouble(symbol,SYMBOL_POINT,point) || !SBGPositive(point)) return false;
   const bool buy=side==ORDER_TYPE_BUY;
   if((!buy && side!=ORDER_TYPE_SELL) || (buy ? stop>=price : stop<=price)) return false;
   // Conservative price buffer (20 broker points). Stops and gaps still are not guaranteed fills.
   const double worst=price+(buy ? 20 : -20)*point;
   if(!SBGPositive(worst)) return false;
   double profit;
   if(!OrderCalcProfit(side,symbol,lots,worst,stop,profit) || !MathIsValidNumber(profit) || profit>=0) return false;
   loss=-profit;
   return true;
  }

bool SBGCurrentPosition(double &loss)
  {
   const string symbol=PositionGetString(POSITION_SYMBOL);
   const long type=PositionGetInteger(POSITION_TYPE);
   MqlTick quote;
   const datetime now=TimeTradeServer();
   if(!SymbolInfoTick(symbol,quote) || quote.time<=0 || now<quote.time || now-quote.time>60 ||
      !SBGPositive(quote.bid) || !SBGPositive(quote.ask) || quote.ask<quote.bid) return false;
   const double stop=PositionGetDouble(POSITION_SL), open=PositionGetDouble(POSITION_PRICE_OPEN);
   if(!SBGPositive(open)) return false;
   if(type==POSITION_TYPE_BUY && stop<quote.bid)
      return SBGLoss(symbol,ORDER_TYPE_BUY,PositionGetDouble(POSITION_VOLUME),MathMax(open,quote.bid),stop,loss);
   if(type==POSITION_TYPE_SELL && stop>quote.ask)
      return SBGLoss(symbol,ORDER_TYPE_SELL,PositionGetDouble(POSITION_VOLUME),MathMin(open,quote.ask),stop,loss);
   return false;
  }

bool SBGCurrentOrder(double &loss)
  {
   long type=OrderGetInteger(ORDER_TYPE);
   ENUM_ORDER_TYPE side;
   if(type==ORDER_TYPE_BUY_LIMIT || type==ORDER_TYPE_BUY_STOP) side=ORDER_TYPE_BUY;
   else if(type==ORDER_TYPE_SELL_LIMIT || type==ORDER_TYPE_SELL_STOP) side=ORDER_TYPE_SELL;
   else return false; // no approximation of unknown order types, including stop-limit
   const double reserved=SBGWorkingVolume(OrderGetDouble(ORDER_VOLUME_INITIAL),OrderGetDouble(ORDER_VOLUME_CURRENT));
   return SBGLoss(OrderGetString(ORDER_SYMBOL),side,reserved,
                  OrderGetDouble(ORDER_PRICE_OPEN),OrderGetDouble(ORDER_SL),loss);
  }

bool SBGTickets(const bool positions,ulong &tickets[])
  {
   const int count=positions ? PositionsTotal() : OrdersTotal();
   if(count<0 || count>512 || ArrayResize(tickets,count)!=count) return false;
   for(int i=0;i<count;i++)
     {
      tickets[i]=positions ? PositionGetTicket(i) : OrderGetTicket(i);
      if(tickets[i]==0) return false;
     }
   if(count>0) ArraySort(tickets);
   for(int i=1;i<count;i++) if(tickets[i]==tickets[i-1]) return false;
   return (positions ? PositionsTotal() : OrdersTotal())==count;
  }

bool SBGSame(ulong &a[],ulong &b[])
  {
   if(ArraySize(a)!=ArraySize(b)) return false;
   for(int i=0;i<ArraySize(a);i++) if(a[i]!=b[i]) return false;
   return true;
  }

bool SBGContains(const ulong &values[],const ulong wanted)
  {
   for(int i=0;i<ArraySize(values);i++) if(values[i]==wanted) return true;
   return false;
  }

bool SBGRemember(ulong &values[],const ulong id)
  {
   if(id==0) return false;
   if(SBGContains(values,id)) return true;
   const int count=ArraySize(values);
   if(count>=SBG_MAX_TRACKED || ArrayResize(values,count+1)!=count+1) return false;
   values[count]=id;
   return true;
  }

bool SBGHistoryVolumes(const ulong id,const ulong order,double &from_order,double &entries,double &exits)
  {
   if(!HistorySelectByPosition(id)) return false;
   const int count=HistoryDealsTotal();
   from_order=0; entries=0; exits=0;
   for(int i=0;i<count;i++)
     {
      const ulong deal=HistoryDealGetTicket(i);
      if(deal==0 || (ulong)HistoryDealGetInteger(deal,DEAL_POSITION_ID)!=id) return false;
      const long type=HistoryDealGetInteger(deal,DEAL_TYPE);
      if(type!=DEAL_TYPE_BUY && type!=DEAL_TYPE_SELL) return false;
      const double volume=HistoryDealGetDouble(deal,DEAL_VOLUME);
      const long entry=HistoryDealGetInteger(deal,DEAL_ENTRY);
      if(!SBGPositive(volume)) return false;
      if(entry==DEAL_ENTRY_IN)
        {
         if((ulong)HistoryDealGetInteger(deal,DEAL_ORDER)==order) from_order+=volume;
         entries+=volume;
        }
      else if(entry==DEAL_ENTRY_OUT || entry==DEAL_ENTRY_OUT_BY) exits+=volume;
      else return false;
     }
   return SBGPositive(entries) && MathIsValidNumber(exits);
  }

bool SBGPositionFlat(const ulong id)
  {
   double unused,entries,exits;
   return SBGHistoryVolumes(id,0,unused,entries,exits) && exits>0 && MathAbs(entries-exits)<1e-8;
  }

bool SBGOrderSettled(const ulong ticket,const ulong &positions[],const double &live_volumes[])
  {
   if(!HistoryOrderSelect(ticket)) return false;
   long state,position;
   if(!HistoryOrderGetInteger(ticket,ORDER_STATE,state) ||
      !HistoryOrderGetInteger(ticket,ORDER_POSITION_ID,position) || position<0) return false;
   const bool removed=state==ORDER_STATE_CANCELED || state==ORDER_STATE_EXPIRED || state==ORDER_STATE_REJECTED;
   if(!removed && state!=ORDER_STATE_FILLED) return false;
   double initial,remaining;
   if(!HistoryOrderGetDouble(ticket,ORDER_VOLUME_INITIAL,initial) ||
      !HistoryOrderGetDouble(ticket,ORDER_VOLUME_CURRENT,remaining) || SBGWorkingVolume(initial,remaining)<=0) return false;
   if(removed && position==0) return remaining==initial;
   if(position<=0) return false;
   const double filled=removed ? initial-remaining : initial;
   double from_order,opened,closed,live=0;
   if(!SBGHistoryVolumes((ulong)position,ticket,from_order,opened,closed)) return false;
   for(int i=0;i<ArraySize(positions);i++) if(positions[i]==(ulong)position) live=live_volumes[i];
   return SBGVolumeReconciled(filled,from_order,opened,closed,live);
  }

bool SBGReconciled(const ulong &prior_p[],const ulong &prior_o[],const ulong &positions[],const ulong &orders[],
                   const double &live_volumes[])
  {
   if(ArraySize(positions)!=ArraySize(live_volumes)) return false;
   for(int i=0;i<ArraySize(prior_p);i++)
      if(!SBGContains(positions,prior_p[i]) && !SBGPositionFlat(prior_p[i])) return false;
   for(int i=0;i<ArraySize(prior_o);i++)
      if(!SBGContains(orders,prior_o[i]) && !SBGOrderSettled(prior_o[i],positions,live_volumes)) return false;
   return true;
  }

bool SBGCensus(const long magic,const string symbol,const ENUM_ORDER_TYPE candidate_side,const bool wants_pending,
               double &total,double &owned,ulong &position_ids[],ulong &orders[],double &live_volumes[])
  {
   ulong positions[],p_after[],o_after[];
   if(!SBGTickets(true,positions) || !SBGTickets(false,orders)) return false;
   if(ArraySize(positions)>=SBG_MAX_TRACKED || ArraySize(orders)>=SBG_MAX_TRACKED) return false;
   if(ArrayResize(live_volumes,ArraySize(positions))!=ArraySize(positions)) return false;
   ArrayResize(position_ids,0);
   total=0; owned=0;
   for(int i=0;i<ArraySize(positions);i++)
     {
      double loss;
      if(!PositionSelectByTicket(positions[i]) || !SBGCurrentPosition(loss)) return false;
      const long id=PositionGetInteger(POSITION_IDENTIFIER);
      if(id<=0 || SBGContains(position_ids,(ulong)id) || !SBGRemember(position_ids,(ulong)id)) return false;
      live_volumes[i]=PositionGetDouble(POSITION_VOLUME);
      total+=loss;
      if(PositionGetInteger(POSITION_MAGIC)==magic && PositionGetString(POSITION_SYMBOL)==symbol) return false;
     }
   for(int i=0;i<ArraySize(orders);i++)
     {
      double loss;
      if(!OrderSelect(orders[i]) || !SBGCurrentOrder(loss)) return false;
      total+=loss;
      if(OrderGetInteger(ORDER_MAGIC)==magic && OrderGetString(ORDER_SYMBOL)==symbol)
        {
         const long type=OrderGetInteger(ORDER_TYPE);
         const bool buy=type==ORDER_TYPE_BUY_STOP || type==ORDER_TYPE_BUY_LIMIT;
         if(!SBGCompatibleStop(wants_pending,candidate_side==ORDER_TYPE_BUY,buy)) return false;
         owned+=loss;
        }
     }
   return MathIsValidNumber(total) && SBGTickets(true,p_after) && SBGTickets(false,o_after) &&
          SBGSame(positions,p_after) && SBGSame(orders,o_after);
  }

bool SBGRejected(const uint retcode,const ulong order,const ulong deal)
  {
   if(order!=0 || deal!=0) return false;
   return retcode==TRADE_RETCODE_REJECT || retcode==TRADE_RETCODE_INVALID ||
          retcode==TRADE_RETCODE_INVALID_VOLUME || retcode==TRADE_RETCODE_INVALID_PRICE ||
          retcode==TRADE_RETCODE_INVALID_STOPS || retcode==TRADE_RETCODE_INVALID_FILL ||
          retcode==TRADE_RETCODE_INVALID_EXPIRATION ||
          retcode==TRADE_RETCODE_CLIENT_DISABLES_AT || retcode==TRADE_RETCODE_SERVER_DISABLES_AT ||
          retcode==TRADE_RETCODE_NO_MONEY || retcode==TRADE_RETCODE_MARKET_CLOSED ||
          retcode==TRADE_RETCODE_TRADE_DISABLED || retcode==TRADE_RETCODE_REQUOTE || retcode==TRADE_RETCODE_PRICE_OFF;
  }

class CSharedStopBudget
  {
private:
   CSBGJournal journal;
   CSBGExecutionOwner execution_owner;
   bool awaiting,pending,clock_failed;
   long magic,anchor_wall,last_wall;
   ulong anchor_ticks;
   double reserved_lots;
   string symbol;
   ENUM_ORDER_TYPE side,expected_type;
   bool reserve_split;
   datetime last_report;
   ulong active_positions[],active_orders[];

   bool ClockOK(void)
     {
      if(clock_failed) return false;
      const ulong ticks=GetTickCount64();
      const long wall=(long)TimeGMT()*1000;
      if(anchor_wall==0) { anchor_wall=wall; anchor_ticks=ticks; }
      clock_failed=wall<last_wall || ticks<anchor_ticks || !SBGClockValid(anchor_wall,wall,(long)(ticks-anchor_ticks));
      last_wall=wall;
      return !clock_failed;
     }

   double Deny(const string reason)
     {
      journal.Release();
      const datetime now=TimeCurrent();
      if(last_report==0 || now-last_report>=30)
        { last_report=now; Print("SBG entrée refusée : ",reason); }
      return 0;
     }

   bool RecordVisible(const uint code,const ulong order,const ulong deal)
     {
      double loss;
      if(pending && (code==TRADE_RETCODE_PLACED || code==TRADE_RETCODE_DONE) && order>0 && OrderSelect(order))
        {
         const long expected=expected_type;
         return OrderGetInteger(ORDER_MAGIC)==magic && OrderGetString(ORDER_SYMBOL)==symbol &&
                OrderGetInteger(ORDER_TYPE)==expected && MathAbs(OrderGetDouble(ORDER_VOLUME_INITIAL)-reserved_lots)<1e-8 &&
                SBGCurrentOrder(loss) && SBGRemember(active_orders,order);
        }
      if(code!=TRADE_RETCODE_DONE || deal==0 || !HistoryDealSelect(deal) ||
         HistoryDealGetInteger(deal,DEAL_MAGIC)!=magic || HistoryDealGetString(deal,DEAL_SYMBOL)!=symbol ||
         HistoryDealGetInteger(deal,DEAL_ENTRY)!=DEAL_ENTRY_IN) return false;
      const long id=HistoryDealGetInteger(deal,DEAL_POSITION_ID), opening=HistoryDealGetInteger(deal,DEAL_ORDER);
      if(id<=0 || opening<=0 || (order>0 && order!=(ulong)opening)) return false;
      double from_order,opened,closed;
      if(!SBGHistoryVolumes((ulong)id,(ulong)opening,from_order,opened,closed)) return false;
      for(int i=0;i<PositionsTotal();i++)
        {
         if(PositionGetTicket(i) && PositionGetInteger(POSITION_IDENTIFIER)==id &&
            PositionGetInteger(POSITION_MAGIC)==magic && PositionGetString(POSITION_SYMBOL)==symbol)
            return SBGVolumeReconciled(reserved_lots,from_order,opened,closed,PositionGetDouble(POSITION_VOLUME)) &&
                   SBGCurrentPosition(loss) && SBGRemember(active_positions,(ulong)id);
        }
      return false;
     }

public:
   CSharedStopBudget(void):awaiting(false),pending(false),clock_failed(false),magic(0),anchor_wall(0),last_wall(0),
                           anchor_ticks(0),reserved_lots(0),side(ORDER_TYPE_BUY),expected_type(WRONG_VALUE),
                           reserve_split(false),last_report(0) {}

   double Begin(const long owner,const string instrument,const ENUM_ORDER_TYPE direction,const bool wants_pending,
                const double price,const double stop,const double maximum,
                const ENUM_ORDER_TYPE declared_type=WRONG_VALUE,const int reserve_split_mode=-1)
     {
      if(awaiting) return 0;
      if(!SBGDemo()) return Deny("compte non compatible");
      if(!SBGTradeAllowed()) return Deny("Auto-trading non autorisé");
      if(!SBGCommissioned()) return Deny("journal non commissionné ou marqueur perdu");
      if(!execution_owner.Acquire(SBG_DIR+"shared-stop-owner-v3-"+IntegerToString(owner)+"-"+instrument+".lck"))
         return Deny("une autre instance possède ce robot");
      if(!journal.Open(SBG_DIR+SBG_JOURNAL_FILE)) return Deny("verrou occupé ou journal illisible");
      if(journal.Uncertain()) return Deny("ordre incertain non rapproché : aucune nouvelle entrée");
      SBGPacket allocation;
      if(!ClockOK() || !SBGRead(allocation) || !journal.Sequence(allocation))
         return Deny("allocation absente, périmée ou régressive");
      const int row=SBGFind(allocation,owner,instrument);
      if(row<0) return Deny("robot absent du registre");
      if(!SBGBrokerReady(instrument)) return Deny("historique ou flux broker non prêt");
      double total,owned,minimum,step,broker_max,minimum_loss;
      double live_volumes[];
      if(!SBGCensus(owner,instrument,direction,wants_pending,total,owned,active_positions,active_orders,live_volumes))
         return Deny("exposition non vérifiable, robot déjà engagé ou stop manquant");
      ulong prior_p[],prior_o[];
      if(!journal.Track(prior_p,prior_o) || !SBGReconciled(prior_p,prior_o,active_positions,active_orders,live_volumes))
         return Deny("disparition sans confirmation broker : aucune nouvelle entrée");
      if(!SymbolInfoDouble(instrument,SYMBOL_VOLUME_MIN,minimum) ||
         !SymbolInfoDouble(instrument,SYMBOL_VOLUME_STEP,step) ||
         !SymbolInfoDouble(instrument,SYMBOL_VOLUME_MAX,broker_max) || !SBGPositive(broker_max) ||
         !SBGLoss(instrument,direction,minimum,price,stop,minimum_loss)) return Deny("risque au stop non calculable");
      const int units=allocation.units[row];
      reserve_split=(reserve_split_mode<0) ? wants_pending : (reserve_split_mode!=0);
      const double equity=AccountInfoDouble(ACCOUNT_EQUITY);
      const double lots=NormalizeDouble(SBGVolume(equity,total,owned,units,MathMin(maximum,broker_max),
                                                  minimum_loss/minimum,minimum,step,reserve_split),8);
      double actual;
      if(!SBGPositive(lots) || !SBGLoss(instrument,direction,lots,price,stop,actual) ||
         actual>SBGAdmissionRoom(MathMin(equity,AccountInfoDouble(ACCOUNT_EQUITY)),total,owned,units,reserve_split)+1e-8)
         return Deny("aucun volume autorisé dans le budget restant");
      if(!SBGDemo() || !journal.MarkUncertain()) return Deny("réservation durable impossible");
      SBGPacket latest;
      if(!SBGDemo() || !SBGTradeAllowed() || !ClockOK() || !SBGRead(latest) || latest.stamp!=allocation.stamp ||
         !journal.Sequence(latest))
        {
         // No request was issued. A failed reset still leaves the journal closed to entries.
         if(!journal.ReleaseProven()) Print("SBG_RECONCILIATION_REQUIRED : abandon avant envoi non persisté");
         return Deny("allocation ou compte changé avant envoi");
        }
      expected_type=(declared_type==WRONG_VALUE) ? (direction==ORDER_TYPE_BUY ? ORDER_TYPE_BUY_STOP :
                                                   ORDER_TYPE_SELL_STOP) : declared_type;
      awaiting=true; pending=wants_pending; side=direction; magic=owner; symbol=instrument; reserved_lots=lots;
      return lots;
     }

   void Complete(const uint code,const ulong order,const ulong deal)
     {
      if(!awaiting) return;
      const bool proven=SBGDemo() && (SBGRejected(code,order,deal) || RecordVisible(code,order,deal));
      if(!proven || !journal.Store(active_positions,active_orders) || !journal.ReleaseProven())
         PrintFormat("SBG_RECONCILIATION_REQUIRED magic=%I64d symbol=%s retcode=%u order=%I64u deal=%I64u",
                     magic,symbol,code,order,deal);
      awaiting=false;
      journal.Release();
     }
  };

#endif
