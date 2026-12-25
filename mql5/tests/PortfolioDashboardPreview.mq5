// Isolated chart qualification only. No account data or trade methods.
#property version "1.000"
#define PD_INTERNAL_VISUAL_TEST
#include "..\Indicators\OpenCode\PortfolioDashboard\PortfolioCapture.mqh"
#include "..\Indicators\OpenCode\PortfolioDashboard\PortfolioView.mqh"

CPortfolioDashboard view;
CPortfolioDashboard stale_view;

string ReadPreview(const string name)
  {
   int h=FileOpen(name,FILE_READ|FILE_BIN);
   if(h==INVALID_HANDLE) return "";
   uchar bytes[];
   int n=(int)FileSize(h);
   bool ok=n>0 && n<=65536 && ArrayResize(bytes,n)==n && FileReadArray(h,bytes,0,n)==(uint)n;
   FileClose(h);
   return ok ? CharArrayToString(bytes,0,n,CP_UTF8) : "";
  }

void OnStart()
  {
   if(StringFind(TerminalInfoString(TERMINAL_DATA_PATH),"vigie-mql5-")<0 || !FileIsExist("pd-preview.enabled"))
      return;
   Print("PD_PREVIEW_START ",TerminalInfoString(TERMINAL_DATA_PATH));
   const string fresh=ReadPreview("pd-preview.tsv"),expired=ReadPreview("pd-expired.tsv");
   if(fresh=="" || expired=="") return;
   const long chart=ChartID();
   const int w=MathMin(1160,(int)ChartGetInteger(chart,CHART_WIDTH_IN_PIXELS,0));
   const int h=MathMin(720,(int)ChartGetInteger(chart,CHART_HEIGHT_IN_PIXELS,0));
   view.Start(chart);
   const string object=view.ObjectName();
   bool wide=view.Preview(fresh) && ObjectFind(chart,object)>=0 &&
      ObjectGetInteger(chart,object,OBJPROP_SELECTABLE)==0 && ObjectsTotal(chart,-1,OBJ_BUTTON)==0;
   wide=ChartScreenShot(chart,"pd-wide.png",w,h,ALIGN_LEFT) && wide;
   ObjectFind(chart,object); // synchronous chart barrier for the queued screenshot
   bool narrow=view.Preview(fresh,530) && ObjectGetInteger(chart,object,OBJPROP_XSIZE)<=530 &&
      ObjectsTotal(chart,-1,OBJ_BUTTON)==0;
   narrow=ChartScreenShot(chart,"pd-narrow.png",MathMin(w,570),h,ALIGN_LEFT) && narrow;
   ObjectFind(chart,object);
   view.Destroy();
   stale_view.Start(chart);
   const string stale_object=stale_view.ObjectName();
   bool stale=!stale_view.Preview(expired) && ObjectFind(chart,stale_object)>=0;
   stale=ChartScreenShot(chart,"pd-expired.png",MathMin(w,650),MathMin(h,260),ALIGN_LEFT) && stale;
   ObjectFind(chart,stale_object);
   stale_view.Destroy();
   const bool retired=ObjectFind(chart,object)<0 && ObjectFind(chart,stale_object)<0;
   const int report=FileOpen("pd-proof.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(report!=INVALID_HANDLE)
     {
      FileWrite(report,"wide="+(string)(int)wide+" narrow="+(string)(int)narrow+
                 " stale="+(string)(int)stale+" retired="+(string)(int)retired+
                 " width="+(string)w+" height="+(string)h);
      FileClose(report);
     }
  }
