#property copyright "OpenCode"
#property version "1.030"
#property description "Vigie des robots — lecture seule, sans commandes"
#property indicator_chart_window
#property indicator_plots 0

#include "PortfolioCapture.mqh"
#include "PortfolioView.mqh"

input datetime InpHistoryFromServer=D'2026.12.20 00:00';  // Début de lecture en heure serveur

CPortfolioCapture g_capture;
CPortfolioDashboard g_dashboard;
ulong g_last_capture=0;

int OnInit()
  {
   g_capture.Start(InpHistoryFromServer);
   g_dashboard.Start(ChartID());
   if(!EventSetTimer(2)) return INIT_FAILED;
   g_dashboard.Render(PD_FOLDER,g_capture.State(),g_capture.RunID(),g_capture.RecoveryFloor());
   return INIT_SUCCEEDED;
  }

int OnCalculate(const int rates_total,const int prev_calculated,const int begin,const double &price[])
  {
   return rates_total;
  }

void OnTimer()
  {
   const ulong now=GetTickCount64();
   if(g_last_capture==0 || now-g_last_capture>=30000)
     {
      g_capture.Publish(PD_FOLDER);
      g_last_capture=now;
     }
   g_dashboard.Render(PD_FOLDER,g_capture.State(),g_capture.RunID(),g_capture.RecoveryFloor());
  }

void OnChartEvent(const int id,const long &lparam,const double &dparam,const string &sparam)
  {
   if(id==CHARTEVENT_CHART_CHANGE)
      g_dashboard.Render(PD_FOLDER,g_capture.State(),g_capture.RunID(),g_capture.RecoveryFloor());
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   g_capture.Stop();
   g_dashboard.Destroy();
  }
