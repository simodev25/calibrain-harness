// Strategy Tester only: verify the native parser with no orders or chart changes.
#property strict
#property version "1.000"
#include "..\Indicators\OpenCode\PortfolioDashboard\PortfolioCapture.mqh"
#include "..\Indicators\OpenCode\PortfolioDashboard\PortfolioView.mqh"

bool Check(const bool ok,const string label)
  {
   if(!ok) Print("PD_WIRE_FIXTURE_FAIL ",label);
   return ok;
  }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER)) return INIT_FAILED;
   const string header="\t62644067\tOANDATMS-MT5\t1797977700000\tobserved\t3\t1\t0\tnote\t1-2-3-4\n";
   const string body="kpi\tBUDGET THÉORIQUE\t2,00 %\tok\nkpi\tPOSITIONS\t0,30 %\tok\nkpi\tORDRES\t0,20 %\tok\n"
                     "robot\tEURUSDForward\t1\t1\t—\t0,667 % neutre\t0.66666667\tscore en attente\twarning";
   const string end="\nend\n";
   PDFrame f;
   if(!Check(PDParseFrame("PO_DASHBOARD_V1"+header+body+end,f) && ArraySize(f.rows)==1 &&
             f.rows[0].risk_amount=="Inconnu" && f.rows[0].risk_pct=="—","v1_not_zero") ||
      !Check(PDParseFrame("PO_DASHBOARD_V2"+header+body+"\t50,00 €\t0,50 %"+end,f) &&
             f.rows[0].risk_amount=="50,00 €" && f.rows[0].risk_pct=="0,50 %" &&
             f.rows[0].target=="0,667 % neutre","v2_exact_risk_and_separate_target") ||
      !Check(!PDParseFrame("PO_DASHBOARD_V2"+header+body+"\t50,00 €"+end,f),"v2_truncated") ||
      !Check(!PDParseFrame("PO_DASHBOARD_V2"+header+body+"\t\t0,50 %"+end,f),"v2_empty_amount") ||
      !Check(PDParseFrame("PO_DASHBOARD_V2\t62644067\tOANDATMS-MT5\t1797977700000\tunavailable\t0\t0\t0\tnote\t-\nend\n",f) &&
             ArraySize(f.rows)==0,"v2_unavailable_clears_rows")) return INIT_FAILED;
   Print("PD_WIRE_FIXTURE_PASS V1 unknown, V2 exposure and separate target, truncation, unavailable");
   return INIT_SUCCEEDED;
  }

double OnTester() { return 1.0; }
