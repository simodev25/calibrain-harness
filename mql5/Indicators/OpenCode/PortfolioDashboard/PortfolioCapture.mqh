#ifndef PORTFOLIO_DASHBOARD_CAPTURE
#define PORTFOLIO_DASHBOARD_CAPTURE

const long PD_LOGIN=62644067;
const string PD_SERVER="OANDATMS-MT5";
const string PD_FOLDER="PortfolioObserver\\dashboard-v1";
enum PDCaptureState { PD_CAPTURE_WAITING, PD_CAPTURE_READY, PD_CAPTURE_FAILED };

bool PDAccount(const bool connected=true)
  {
   return AccountInfoInteger(ACCOUNT_LOGIN)==PD_LOGIN && AccountInfoString(ACCOUNT_SERVER)==PD_SERVER &&
          AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO &&
          (!connected || TerminalInfoInteger(TERMINAL_CONNECTED));
  }

string PDJson(string value)
  {
   StringReplace(value,"\\","\\\\");
   StringReplace(value,"\"","\\\"");
   StringReplace(value,"\n","\\n");
   StringReplace(value,"\r","\\r");
   StringReplace(value,"\t","\\t");
   for(int i=0;i<StringLen(value);i++)
      if(StringGetCharacter(value,i)<32) StringSetCharacter(value,i,32);
   return "\""+value+"\"";
  }

string PDNumber(const double value)
  {
   if(!MathIsValidNumber(value)) return "null";
   return DoubleToString(value,10);
  }

void PDAdd(string &array_body,const string item)
  {
   if(array_body!="") array_body+=",";
   array_body+=item;
  }

void PDSymbol(string &symbols[],const string symbol)
  {
   if(symbol=="") return;
   for(int i=0;i<ArraySize(symbols);i++) if(symbols[i]==symbol) return;
   const int n=ArraySize(symbols);
   if(ArrayResize(symbols,n+1)==n+1) symbols[n]=symbol;
  }

string PDQuote(const string symbol,const MqlTick &tick)
  {
   if(tick.time_msc<=0 || !MathIsValidNumber(tick.bid) || !MathIsValidNumber(tick.ask) ||
      tick.bid<=0 || tick.ask<tick.bid) return "";
   const string base=SymbolInfoString(symbol,SYMBOL_CURRENCY_BASE);
   const string quote=SymbolInfoString(symbol,SYMBOL_CURRENCY_PROFIT);
   if(base=="" || quote=="") return "";
   return "{\"base\":"+PDJson(base)+",\"quote\":"+PDJson(quote)+",\"bid\":"+PDNumber(tick.bid)+
          ",\"ask\":"+PDNumber(tick.ask)+",\"time_msc\":"+
          (string)tick.time_msc+"}";
  }

string PDRunID()
  {
   // Namespace only, not a credential: bind reports to this chart and terminal run.
   const string path=TerminalInfoString(TERMINAL_DATA_PATH);
   uint hash=2166136261;
   for(int i=0;i<StringLen(path);i++) hash=(hash^StringGetCharacter(path,i))*16777619;
   return (string)hash+"-"+(string)ChartID()+"-"+(string)TimeGMT()+"-"+(string)GetTickCount64();
  }

bool PDSameTickets(ulong &before[],const bool positions)
  {
   const int count=ArraySize(before);
   if(count!=(positions ? PositionsTotal() : OrdersTotal())) return false;
   ulong after[];
   if(ArrayResize(after,count)!=count) return false;
   for(int i=0;i<count;i++)
     {
      after[i]=positions ? PositionGetTicket(i) : OrderGetTicket(i);
      if(after[i]==0) return false;
     }
   if(count>0) { ArraySort(before); ArraySort(after); }
   for(int i=0;i<count;i++) if(before[i]!=after[i] || (i>0 && before[i]==before[i-1])) return false;
   return count==(positions ? PositionsTotal() : OrdersTotal());
  }

string PDDealAmount(const ulong ticket,const ENUM_DEAL_PROPERTY_DOUBLE property)
  {
   double value;
   return HistoryDealGetDouble(ticket,property,value) ? PDNumber(value) : "null";
  }

class CPortfolioCapture
  {
private:
   datetime         m_start;
   PDCaptureState   m_state;
   long             m_recovery_floor;
   string           m_run_id;
   int              m_lock;

   bool Write(const string directory,const string payload)
     {
      const string target=directory+"\\native.json";
      const string temp=directory+"\\native-"+(string)ChartID()+".tmp";
      const int file=FileOpen(temp,FILE_WRITE|FILE_BIN);
      if(file==INVALID_HANDLE) return false;
      uchar bytes[];
      const int n=StringToCharArray(payload,bytes,0,WHOLE_ARRAY,CP_UTF8)-1;
      bool written=false;
      if(n>0 && n<=4194304 && FileWriteArray(file,bytes,0,n)==(uint)n) written=true;
      FileClose(file);
      if(written && PDAccount(false) && FileMove(temp,0,target,FILE_REWRITE)) return true;
      FileDelete(temp);
      return false;
     }

   bool Unavailable(const string directory)
     {
      if(!PDAccount(false)) return false;
      return Write(directory,"{\"version\":1,\"account\":{\"login\":"+(string)PD_LOGIN+
                   ",\"server\":"+PDJson(PD_SERVER)+",\"mode\":\"demo\"},\"run_id\":"+
                   PDJson(m_run_id)+",\"history_status\":\"unavailable\"}");
     }

public:
                     CPortfolioCapture(void):m_start(D'2026.12.20 00:00'),m_state(PD_CAPTURE_WAITING),
                       m_recovery_floor(0),m_lock(INVALID_HANDLE) {}
   void              Start(const datetime since) { m_start=since; m_run_id=PDRunID(); }
   PDCaptureState    State(void) const { return m_state; }
   long              RecoveryFloor(void) const { return m_recovery_floor; }
   string            RunID(void) const { return m_run_id; }
   void              Stop(void) { if(m_lock!=INVALID_HANDLE) FileClose(m_lock); m_lock=INVALID_HANDLE; }

   bool Publish(const string directory)
     {
      const PDCaptureState last=m_state;
      m_state=PD_CAPTURE_FAILED;
      if(!PDAccount()) { if(m_lock!=INVALID_HANDLE) Unavailable(directory); return false; }
      if(m_lock==INVALID_HANDLE) m_lock=FileOpen(directory+"\\collector.lock",FILE_READ|FILE_WRITE|FILE_BIN);
      if(m_lock==INVALID_HANDLE) return false; // another attached instance owns this terminal's stream
      const string currency=AccountInfoString(ACCOUNT_CURRENCY);
      const double equity=AccountInfoDouble(ACCOUNT_EQUITY);
      const long mode=AccountInfoInteger(ACCOUNT_MARGIN_MODE);
      const datetime server=TimeCurrent();
      if(server<=m_start || !MathIsValidNumber(equity) || !HistorySelect(m_start,server))
        { Unavailable(directory); return false; }
      const int deals=HistoryDealsTotal(), orders=HistoryOrdersTotal(), positions=PositionsTotal(), pending=OrdersTotal();
      if(deals>5000 || orders>5000 || positions>500 || pending>500)
        { Unavailable(directory); return false; }

      string symbols[], fx[];
      const int watched=MathMin(SymbolsTotal(true),256);
      for(int i=0;i<watched;i++)
        {
         const string s=SymbolName(i,true);
         long method;
         if(SymbolInfoInteger(s,SYMBOL_TRADE_CALC_MODE,method) &&
            (method==SYMBOL_CALC_MODE_FOREX || method==SYMBOL_CALC_MODE_FOREX_NO_LEVERAGE)) PDSymbol(fx,s);
        }
      string ds="", os="", ps="", qs="", contracts="", quotes="";
      ulong position_tickets[], order_tickets[];
      if(ArrayResize(position_tickets,positions)!=positions || ArrayResize(order_tickets,pending)!=pending)
        { Unavailable(directory); return false; }
      for(int i=deals-1;i>=0;i--)
        {
         const ulong t=HistoryDealGetTicket(i);
         if(t==0) { Unavailable(directory); return false; }
         long stamp,type,entry,magic,id,ord;
         string s;
         double volume,price;
         if(!HistoryDealGetInteger(t,DEAL_TIME_MSC,stamp) || !HistoryDealGetInteger(t,DEAL_TYPE,type) ||
            !HistoryDealGetInteger(t,DEAL_ENTRY,entry) || !HistoryDealGetInteger(t,DEAL_MAGIC,magic) ||
            !HistoryDealGetInteger(t,DEAL_POSITION_ID,id) || !HistoryDealGetInteger(t,DEAL_ORDER,ord) ||
            !HistoryDealGetString(t,DEAL_SYMBOL,s) || !HistoryDealGetDouble(t,DEAL_VOLUME,volume) ||
            !HistoryDealGetDouble(t,DEAL_PRICE,price) || stamp<=0)
           { Unavailable(directory); return false; }
         // The last broker second is not yet a complete integration boundary.
         if(stamp>=(long)server*1000) continue;
         PDSymbol(symbols,s);
         PDAdd(ds,"{\"ticket\":"+(string)t+",\"order\":"+(string)ord+
               ",\"position_id\":"+(string)id+",\"time_msc\":"+(string)stamp+",\"entry\":"+(string)entry+
               ",\"type\":"+(string)type+",\"magic\":"+(string)magic+",\"symbol\":"+PDJson(s)+
               ",\"volume\":"+PDNumber(volume)+",\"price\":"+PDNumber(price)+
               ",\"profit\":"+PDDealAmount(t,DEAL_PROFIT)+",\"commission\":"+PDDealAmount(t,DEAL_COMMISSION)+
               ",\"swap\":"+PDDealAmount(t,DEAL_SWAP)+",\"fee\":"+PDDealAmount(t,DEAL_FEE)+"}");
        }
      for(int i=0;i<orders;i++)
        {
         const ulong t=HistoryOrderGetTicket(i);
         if(t==0) { Unavailable(directory); return false; }
         string s;
         long pid,magic;
         double stop;
         if(!HistoryOrderGetString(t,ORDER_SYMBOL,s) || s=="" || !HistoryOrderGetInteger(t,ORDER_POSITION_ID,pid) ||
            !HistoryOrderGetInteger(t,ORDER_MAGIC,magic)) { Unavailable(directory); return false; }
         PDAdd(os,"{\"ticket\":"+(string)t+",\"position_id\":"+(string)pid+",\"magic\":"+(string)magic+
               ",\"symbol\":"+PDJson(s)+",\"sl\":"+(HistoryOrderGetDouble(t,ORDER_SL,stop) ? PDNumber(stop) : "null")+"}");
        }
      for(int i=0;i<positions;i++)
        {
         const ulong t=PositionGetTicket(i);
         if(t==0) { Unavailable(directory); return false; }
         position_tickets[i]=t;
         const string s=PositionGetString(POSITION_SYMBOL);
         PDSymbol(symbols,s);
         PDAdd(ps,"{\"ticket\":"+(string)t+",\"identifier\":"+(string)PositionGetInteger(POSITION_IDENTIFIER)+
               ",\"magic\":"+(string)PositionGetInteger(POSITION_MAGIC)+",\"type\":"+(string)PositionGetInteger(POSITION_TYPE)+
               ",\"symbol\":"+PDJson(s)+",\"volume\":"+PDNumber(PositionGetDouble(POSITION_VOLUME))+
               ",\"price_open\":"+PDNumber(PositionGetDouble(POSITION_PRICE_OPEN))+
               ",\"sl\":"+PDNumber(PositionGetDouble(POSITION_SL))+"}");
        }
      for(int i=0;i<pending;i++)
        {
         const ulong t=OrderGetTicket(i);
         if(t==0) { Unavailable(directory); return false; }
         order_tickets[i]=t;
         const string s=OrderGetString(ORDER_SYMBOL);
         PDSymbol(symbols,s);
         PDAdd(qs,"{\"ticket\":"+(string)t+",\"magic\":"+(string)OrderGetInteger(ORDER_MAGIC)+
               ",\"type\":"+(string)OrderGetInteger(ORDER_TYPE)+",\"symbol\":"+PDJson(s)+
               ",\"volume_current\":"+PDNumber(OrderGetDouble(ORDER_VOLUME_CURRENT))+
               ",\"price_open\":"+PDNumber(OrderGetDouble(ORDER_PRICE_OPEN))+
               ",\"sl\":"+PDNumber(OrderGetDouble(ORDER_SL))+"}");
        }
      for(int i=0;i<ArraySize(fx);i++) PDSymbol(symbols,fx[i]);
      for(int i=0;i<ArraySize(symbols);i++)
        {
         const string s=symbols[i];
         const string profit=SymbolInfoString(s,SYMBOL_CURRENCY_PROFIT);
         long method;
         double size;
         if(StringLen(profit)==3 && SymbolInfoInteger(s,SYMBOL_TRADE_CALC_MODE,method) &&
            SymbolInfoDouble(s,SYMBOL_TRADE_CONTRACT_SIZE,size) && MathIsValidNumber(size) && size>0)
            PDAdd(contracts,PDJson(s)+":{\"profit_currency\":"+PDJson(profit)+",\"mode\":"+
                  (string)method+",\"size\":"+PDNumber(size)+"}");
         MqlTick tick;
         if(SymbolInfoTick(s,tick))
           {
            const string value=PDQuote(s,tick);
            if(value!="") PDAdd(quotes,PDJson(s)+":"+value);
           }
        }
      const long stamp=(long)TimeGMT()*1000;
      if(!PDAccount() || currency!=AccountInfoString(ACCOUNT_CURRENCY) || mode!=AccountInfoInteger(ACCOUNT_MARGIN_MODE) ||
         !PDSameTickets(position_tickets,true) || !PDSameTickets(order_tickets,false))
        { Unavailable(directory); return false; }

      const string document="{\"version\":1,\"account\":{\"login\":"+(string)PD_LOGIN+
        ",\"server\":"+PDJson(PD_SERVER)+",\"mode\":\"demo\"},\"run_id\":"+PDJson(m_run_id)+",\"captured_utc_ms\":"+(string)stamp+
        ",\"server_now_ms\":"+(string)((long)server*1000)+",\"history_status\":\"not_attested\",\"snapshot\":{\"currency\":"+
        PDJson(currency)+",\"equity\":"+PDNumber(equity)+",\"hedging\":"+
        (mode==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING ? "true" : "false")+
        ",\"deals\":["+ds+"],\"orders\":["+os+"],\"positions\":["+ps+"],\"pending\":["+qs+
        "],\"history_coverage\":null,\"contracts\":{"+contracts+"},\"conversions\":{},\"quotes\":{"+quotes+"}}}";
      if(!Write(directory,document)) return false;
      if(last!=PD_CAPTURE_READY) m_recovery_floor=stamp;
      m_state=PD_CAPTURE_READY;
      return true;
     }
  };

#endif
