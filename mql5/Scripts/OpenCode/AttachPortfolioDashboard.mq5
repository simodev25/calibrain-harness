// One-shot helper for the existing OANDA TMS demo. Never changes an EA or submits trades.
#property version "1.000"

bool ExpectedDemo()
  {
   return TerminalInfoInteger(TERMINAL_CONNECTED) && AccountInfoInteger(ACCOUNT_LOGIN)==62644067 &&
          AccountInfoString(ACCOUNT_SERVER)=="OANDATMS-MT5" &&
          AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO;
  }

bool HasDashboard(const long chart)
  {
   for(int i=0;i<ChartIndicatorsTotal(chart,0);i++)
     {
      const string name=ChartIndicatorName(chart,0,i);
      if(StringFind(name,"PortfolioDashboard")==0) return true;
     }
   return false;
  }

void OnStart()
  {
   for(int i=0;i<40 && !IsStopped() && !ExpectedDemo();i++) Sleep(250);
   if(IsStopped() || !ExpectedDemo()) { Print("PD_ATTACH: compte démo attendu non confirmé."); return; }
   for(long chart=ChartFirst();chart>=0;chart=ChartNext(chart))
      if(HasDashboard(chart)) { PrintFormat("PD_ATTACH: panneau déjà présent, chart=%I64d",chart); return; }

   string symbol="";
   const string candidates[]={"AUDUSD.pro","USDJPY.pro","EURUSD.pro"};
   for(int i=0;i<ArraySize(candidates);i++)
      if(SymbolInfoInteger(candidates[i],SYMBOL_SELECT)) { symbol=candidates[i]; break; }
   if(symbol=="") { Print("PD_ATTACH: aucun symbole prévu déjà sélectionné."); return; }
   if(!ExpectedDemo()) return;
   const int handle=iCustom(symbol,PERIOD_M15,"OpenCode\\PortfolioDashboard\\PortfolioDashboard");
   if(handle==INVALID_HANDLE) { PrintFormat("PD_ATTACH: chargement impossible, erreur=%d",GetLastError()); return; }

   const long chart=ChartOpen(symbol,PERIOD_M15);
   if(chart==0) { PrintFormat("PD_ATTACH: ouverture du graphique impossible, erreur=%d",GetLastError()); return; }
   if(ChartSymbol(chart)!=symbol || ChartPeriod(chart)!=PERIOD_M15 || !ExpectedDemo()) return;
   ResetLastError();
   if(!ChartIndicatorAdd(chart,0,handle))
     { PrintFormat("PD_ATTACH: ajout refusé, chart=%I64d erreur=%d",chart,GetLastError()); return; }
   ChartRedraw(chart);
   if(HasDashboard(chart)) PrintFormat("PD_ATTACH_OK: %s M15 chart=%I64d",symbol,chart);
   else PrintFormat("PD_ATTACH: ajout non confirmé, chart=%I64d",chart);
  }
