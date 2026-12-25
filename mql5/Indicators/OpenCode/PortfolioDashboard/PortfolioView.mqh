#ifndef PORTFOLIO_DASHBOARD_VIEW
#define PORTFOLIO_DASHBOARD_VIEW

#include <Canvas\Canvas.mqh>
#include "PortfolioLayout.mqh"

const uint PD_BG=0xFF101722, PD_CARD=0xFF192635, PD_LINE=0xFF304156;
const uint PD_INK=0xFFF0F5F9, PD_MUTED=0xFFADBCCE, PD_TEAL=0xFF5BE0CB;
const uint PD_AMBER=0xFFF9C876, PD_CORAL=0xFFFF9A8D;

struct PDCard { string label,value,tone; };
struct PDRow { string name,positions,pending,net,target,action,tone,risk_amount,risk_pct; double pct; };
struct PDAlert { string text,tone; };
struct PDFrame
  {
   long stamp;
   string state,note,run_id;
   PDCard cards[];
   PDRow rows[];
   PDAlert alerts[];
  };

uint PDTone(const string tone)
  {
   if(tone=="danger") return PD_CORAL;
   if(tone=="warning") return PD_AMBER;
   return PD_TEAL;
  }

bool PDKnownTone(const string tone) { return tone=="ok" || tone=="warning" || tone=="danger"; }

string PDRiskLabel(const PDRow &r)
  {
   return r.risk_pct=="—" ? r.risk_amount : r.risk_amount+" · "+r.risk_pct;
  }

bool PDUInt(const string value,const int limit,int &out)
  {
   out=0;
   const int n=StringLen(value);
   if(n<1 || n>6) return false;
   for(int i=0;i<n;i++)
     {
      const int c=StringGetCharacter(value,i);
      if(c<48 || c>57) return false;
      out=out*10+c-48;
     }
   return out<=limit;
  }

bool PDDecimal(const string text,double &value)
  {
   int digits=0,points=0;
   if(StringLen(text)>16) return false;
   for(int i=0;i<StringLen(text);i++)
     {
      const int c=StringGetCharacter(text,i);
      if(c==46) points++;
      else if(c>=48 && c<=57) digits++;
      else return false;
     }
   if(digits==0 || points>1) return false;
   value=StringToDouble(text);
   return MathIsValidNumber(value) && value>=0 && value<=2.00001;
  }

bool PDParseFrame(const string text,PDFrame &f)
  {
   string lines[], row[];
   const int n=StringSplit(text,10,lines);
   if(n<2 || StringSplit(lines[0],9,row)!=10 || (row[0]!="PO_DASHBOARD_V1" && row[0]!="PO_DASHBOARD_V2") ||
       row[1]!=(string)PD_LOGIN || row[2]!=PD_SERVER || StringLen(row[3])!=13) return false;
   const bool has_risk=row[0]=="PO_DASHBOARD_V2";
   for(int i=0;i<13;i++) if(StringGetCharacter(row[3],i)<48 || StringGetCharacter(row[3],i)>57) return false;
   f.stamp=StringToInteger(row[3]);
   f.state=row[4];
   f.note=row[8];
   f.run_id=row[9];
   int cards,robots,alerts;
   if(!PDUInt(row[5],3,cards) || !PDUInt(row[6],128,robots) || !PDUInt(row[7],128,alerts)) return false;
   if(f.state=="observed") { if(cards!=3 || robots==0 || f.run_id=="") return false; }
   else if(f.state!="unavailable" || cards+robots+alerts!=0) return false;
   const int footer=1+cards+robots+alerts;
   if(footer>=n || lines[footer]!="end" || n>footer+2 || (n==footer+2 && lines[footer+1]!="")) return false;
   if(ArrayResize(f.cards,cards)!=cards || ArrayResize(f.rows,robots)!=robots || ArrayResize(f.alerts,alerts)!=alerts)
      return false;
   int index=1;
   for(int i=0;i<cards;i++,index++)
     {
      if(StringSplit(lines[index],9,row)!=4 || row[0]!="kpi" || !PDKnownTone(row[3])) return false;
      f.cards[i].label=row[1]; f.cards[i].value=row[2]; f.cards[i].tone=row[3];
     }
   double combined=0.0;
   for(int i=0;i<robots;i++,index++)
     {
      int p,q;
      if(StringSplit(lines[index],9,row)!=(has_risk ? 11 : 9) || row[0]!="robot" || row[1]=="" || !PDUInt(row[2],500,p) ||
         !PDUInt(row[3],500,q) || !PDDecimal(row[6],f.rows[i].pct) || !PDKnownTone(row[8])) return false;
      if(has_risk && (row[9]=="" || row[10]=="" || (row[9]=="Inconnu")!=(row[10]=="—"))) return false;
      for(int p2=0;p2<i;p2++) if(f.rows[p2].name==row[1]) return false;
      f.rows[i].name=row[1]; f.rows[i].positions=row[2]; f.rows[i].pending=row[3]; f.rows[i].net=row[4];
      f.rows[i].target=row[5]; f.rows[i].action=row[7]; f.rows[i].tone=row[8];
      f.rows[i].risk_amount=has_risk ? row[9] : "Inconnu";
      f.rows[i].risk_pct=has_risk ? row[10] : "—";
      combined+=f.rows[i].pct;
     }
   if(combined>2.00001) return false;
   for(int i=0;i<alerts;i++,index++)
     {
      if(StringSplit(lines[index],9,row)!=3 || row[0]!="alert" || !PDKnownTone(row[2])) return false;
      f.alerts[i].text=row[1]; f.alerts[i].tone=row[2];
     }
   return true;
  }

class CPortfolioDashboard
  {
private:
   CCanvas           m_canvas;
   long              m_chart;
   string            m_name,m_signature;
   int               m_w,m_h;
   long              m_last_stamp;
   bool              m_made;
   string            m_layout_trace;
#ifdef PD_INTERNAL_VISUAL_TEST
   int               m_preview_limit;
#endif

   void Font(const int pixels,const bool bold=false)
     {
      // Positive MQL5 sizes are physical pixels; negative tenths of a point follow system scale.
      if(!m_canvas.FontSet("Segoe UI",pixels,bold ? FW_BOLD : FW_NORMAL))
         m_canvas.FontSet("Arial",pixels,bold ? FW_BOLD : FW_NORMAL);
     }

   int MeasuredLine(void)
     {
      return MathMax(1,(int)m_canvas.TextHeight("ÉMgj 0,00 %"));
     }

   void Text(const int x,const int y,string text,const int width,const int bottom,const uint tone)
     {
      if(width<12 || y<0 || y>=bottom || x<0 || x+width>m_w) return;
      if((int)m_canvas.TextWidth(text)>width)
        {
         while(StringLen(text)>0 && (int)m_canvas.TextWidth(text+"…")>width)
            text=StringSubstr(text,0,StringLen(text)-1);
         text+="…";
        }
      if((int)m_canvas.TextWidth(text)>width ||
         y+MathMax(MeasuredLine(),(int)m_canvas.TextHeight(text))>MathMin(bottom,m_canvas.Height())) return;
      m_canvas.TextOut(x,y,text,tone);
     }

   bool Height(const int wanted)
     {
      const int height=MathMin(wanted,m_h);
      if(m_canvas.Height()==height) return true;
      if(m_canvas.Resize(m_w,height)) return true;
      Destroy();
      return false;
     }

   bool Fit(void)
     {
      int w=MathMin(1120,(int)ChartGetInteger(m_chart,CHART_WIDTH_IN_PIXELS,0)-24);
#ifdef PD_INTERNAL_VISUAL_TEST
      if(m_preview_limit>0) w=MathMin(w,m_preview_limit);
#endif
      const int h=MathMin(620,(int)ChartGetInteger(m_chart,CHART_HEIGHT_IN_PIXELS,0)-26);
      if(w<220 || h<105) { Destroy(); return false; }
      if(!m_made)
        {
         if(!m_canvas.CreateBitmapLabel(m_chart,0,m_name,12,12,w,h,COLOR_FORMAT_XRGB_NOALPHA)) return false;
         m_made=true;
         ObjectSetInteger(m_chart,m_name,OBJPROP_SELECTABLE,false);
         ObjectSetInteger(m_chart,m_name,OBJPROP_SELECTED,false);
         ObjectSetInteger(m_chart,m_name,OBJPROP_HIDDEN,true);
         ObjectSetInteger(m_chart,m_name,OBJPROP_BACK,false);
         m_signature="";
        }
      else if(w!=m_w || h!=m_h)
        {
         if(!m_canvas.Resize(w,h)) { Destroy(); return false; }
         m_signature="";
        }
      m_w=w; m_h=h;
      return true;
     }

   bool Notice(const string detail,const bool preview)
     {
      Font(24,true); const int title_h=MeasuredLine();
      Font(14); const int small_h=MeasuredLine();
      Font(18,true); const int notice_h=MeasuredLine();
      const int status_y=12+title_h+6, reason_y=status_y+small_h+12;
      if(!Height(reason_y+notice_h+14)) return false;
      const int bottom=m_canvas.Height(), width=m_w-36;
      m_canvas.Erase(PD_BG);
      m_canvas.FillRectangle(0,0,m_w-1,2,PD_TEAL);
      Font(24,true); Text(18,12,"VIGIE DES ROBOTS",width,status_y,PD_INK);
      Font(14); Text(18,status_y,preview ? "APERÇU FICTIF" : "OANDA DÉMO  ·  LECTURE SEULE",width,reason_y,PD_TEAL);
      Font(18,true); Text(18,reason_y,detail,width,bottom,PD_AMBER);
      return true;
     }

   bool Draw(PDFrame &f,const string state,const string detail,const bool preview,const int age)
     {
      if(state!="observed") return Notice(detail,preview);
      if(m_w<440) return Notice("Élargis le graphique pour lire les risques",preview);

      const bool compact=m_w<760;
      const int title_size=compact ? 24 : 30, value_size=compact ? 23 : 30;
      const int body_size=compact ? 16 : 18, name_size=compact ? 17 : 19;
      const int small_size=compact ? 13 : 15, label_size=compact ? 13 : 15;
      PDTextMetrics metrics;
      Font(title_size,true); metrics.title=MeasuredLine();
      Font(small_size); metrics.small=MeasuredLine();
      Font(label_size,true); metrics.label=MeasuredLine();
      Font(value_size,true); metrics.value=MeasuredLine();
      Font(body_size); metrics.body=MeasuredLine();
      Font(name_size,true); metrics.name=MeasuredLine();
      const int margin=18,gap=10,width=m_w-2*margin,cardW=(width-gap)/2;
      const int xRobot=margin+8,xRisk=margin+width*(compact ? 34 : 31)/100;
      const int xShare=margin+width*(compact ? 72 : 69)/100,right=m_w-margin-8;
      const int risk_width=xShare-xRisk-8;
      bool stacked_risk=false;
      Font(body_size);
      for(int i=0;i<ArraySize(f.rows);i++)
         if((int)m_canvas.TextWidth(PDRiskLabel(f.rows[i]))>risk_width) { stacked_risk=true; break; }
      PDLayout layout;
      if(!PDBuildLayout(m_h,ArraySize(f.rows),ArraySize(f.alerts)>0,metrics,layout,stacked_risk))
         return Notice("Agrandis le graphique pour afficher la vigie",preview);
      if(!Height(layout.bottom)) return false;

      m_canvas.Erase(PD_BG);
      m_canvas.FillRectangle(0,0,m_w-1,2,PD_TEAL);
      Font(title_size,true);
      Text(margin,layout.title_y,"VIGIE DES ROBOTS",width,layout.status_y,PD_INK);
      Font(small_size);
      const bool age_on_right=m_w>=620;
      Text(margin,layout.status_y,preview ? "APERÇU FICTIF" : "OANDA DÉMO  ·  LECTURE SEULE",
           width-(age_on_right ? 218 : 0),layout.risks_y,PD_TEAL);
      if(age_on_right) Text(m_w-margin-206,layout.status_y,"Données : il y a "+(string)age+" s",206,layout.risks_y,PD_MUTED);

      for(int i=0;layout.show_cards && i<2;i++)
        {
         const int x=margin+i*(cardW+gap);
         PDCard card=f.cards[i+1]; // V1 wire: the hypothetical budget is index 0, never an observed risk.
         m_canvas.FillRectangle(x,layout.risks_y,x+cardW-1,layout.risks_bottom-1,PD_CARD);
         m_canvas.FillRectangle(x,layout.risks_y,x+3,layout.risks_bottom-1,PDTone(card.tone));
         Font(label_size,true);
         const string label=compact ? (i==0 ? "Positions : risque" : "Ordres : risque") : card.label;
         Text(x+10,layout.risk_label_y,label,cardW-20,layout.value_y,PD_MUTED);
         Font(value_size,true);
         Text(x+10,layout.value_y,card.value,cardW-20,layout.risks_bottom,PD_INK);
        }

      m_canvas.FillRectangle(margin,layout.table_y,m_w-margin-1,layout.rows_y-1,PD_CARD);
      Font(label_size,true);
      Text(xRobot,layout.table_y+5,"ROBOT",xRisk-xRobot-8,layout.rows_y,PD_MUTED);
      Text(xRisk,layout.table_y+5,compact ? "AU STOP" : "RISQUE ENGAGÉ",risk_width,layout.rows_y,PD_MUTED);
      Text(xShare,layout.table_y+5,"PART SIMULÉE",right-xShare,layout.rows_y,PD_MUTED);

      for(int i=0;i<layout.visible;i++)
        {
         const int y=layout.rows_y+i*layout.row_h,bottom=y+layout.row_h;
         const int primary=y+layout.primary_y, detail_y=y+layout.detail_y;
         const int risk_bottom=y+layout.risk_pct_y;
         if(i%2==0) m_canvas.FillRectangle(margin,y,m_w-margin-1,bottom-1,PD_CARD);
         Font(name_size,true); Text(xRobot,primary,f.rows[i].name,xRisk-xRobot-8,risk_bottom,PD_INK);
         Font(body_size);
         const uint risk_tone=f.rows[i].risk_pct=="—" ? PD_AMBER : PD_INK;
         Text(xRisk,primary,stacked_risk ? f.rows[i].risk_amount : PDRiskLabel(f.rows[i]),risk_width,risk_bottom,risk_tone);
         if(stacked_risk && f.rows[i].risk_pct!="—")
            Text(xRisk,risk_bottom,f.rows[i].risk_pct,risk_width,detail_y,risk_tone);
         Text(xShare,primary,f.rows[i].target,right-xShare,risk_bottom,PD_TEAL);
         string score=f.rows[i].action;
         if(score=="Données insuffisantes") score=compact ? "Indisponible" : "Score indisponible";
         const string metadata=f.rows[i].positions+" pos. / "+f.rows[i].pending+" ord. · Net "+f.rows[i].net+" · "+score;
         Text(xRobot,detail_y,metadata,right-xRobot,bottom,PDTone(f.rows[i].tone));
        }
      Font(small_size);
      if(layout.visible<ArraySize(f.rows))
         Text(margin,layout.more_y,"+"+(string)(ArraySize(f.rows)-layout.visible)+" robot(s) · agrandir le graphique",
              width,layout.simulation_y,PD_MUTED);
      Font(body_size);
      Text(margin,layout.simulation_y,"SIMULATION UNIQUEMENT  ·  "+f.cards[0].value+" partagé, non appliqué",
           width,layout.alert_y,PD_MUTED);
      if(layout.show_alerts)
        {
         const int y=layout.alert_y,bottom=layout.footer_y-5;
         m_canvas.FillRectangle(margin,y,m_w-margin-1,bottom-1,PD_CARD);
         m_canvas.FillRectangle(margin,y,margin+3,bottom-1,PDTone(f.alerts[0].tone));
         Text(margin+9,y+5,"CALENDRIER  ·  "+f.alerts[0].text,width-18,bottom,PD_INK);
        }

      Font(small_size);
      const string hidden_calendar=(!layout.show_alerts && ArraySize(f.alerts)>0) ? "Calendrier masqué · " : "";
      Text(margin,layout.footer_y,hidden_calendar+f.note+(age_on_right ? "" : " · "+(string)age+" s"),width,layout.bottom,PD_MUTED);
      const string proof=StringFormat("%dx%d · lignes %d/%d · hauteurs titre %d, ligne %d, bloc %d",
            m_w,m_canvas.Height(),layout.visible,ArraySize(f.rows),metrics.title,metrics.body,layout.row_h);
      if(!preview && proof!=m_layout_trace)
        {
         Print("VIGIE 1.03 · mise en page : ",proof);
         m_layout_trace=proof;
        }
      return true;
     }

   bool Present(const string body,const string failed,const bool preview,const string expected_run="",const long floor=0)
     {
      if(!Fit()) return false;
      PDFrame frame;
      const bool parsed=body!="" && PDParseFrame(body,frame);
      const long now=(long)TimeGMT()*1000;
      string state=parsed ? frame.state : "unavailable";
      string detail=parsed ? frame.note : (body=="" ? failed : "Rapport illisible");
      int age=0;
      if(parsed && state=="observed")
        {
         if(!preview && (frame.run_id!=expected_run || frame.stamp<floor))
           { state="unavailable"; detail="En attente du rapport de cette collecte"; }
         else if(frame.stamp<m_last_stamp || frame.stamp>now)
           { state="unavailable"; detail="Horodatage du rapport incohérent"; }
         else if(now-frame.stamp>120000)
           { state="unavailable"; detail="Rapport périmé · attendre l’actualisation"; }
         else { m_last_stamp=frame.stamp; age=(int)((now-frame.stamp)/1000); }
        }
      const string signature=state+"|"+detail+"|"+(string)age+"|"+body;
      if(signature==m_signature) return parsed && state=="observed";
      if(!Draw(frame,state,detail,preview,age)) return false;
      m_canvas.Update(true);
      m_signature=signature;
      return parsed && state=="observed";
     }

public:
                     CPortfolioDashboard(void):m_chart(0),m_w(0),m_h(0),m_last_stamp(0),m_made(false) {}
   void Start(const long chart)
     {
      m_chart=chart;
      const string prefix="PO_VIGIE_"+(string)chart+"_"+(string)GetTickCount64()+"_"+(string)GetMicrosecondCount();
      m_name=prefix;
      for(int suffix=1;ObjectFind(chart,m_name)>=0;suffix++) m_name=prefix+"_"+(string)suffix;
     }
   string            ObjectName(void) const { return m_name; }
   void              Destroy(void) { if(m_made) m_canvas.Destroy(); m_made=false; m_signature=""; }

   bool Render(const string directory,const PDCaptureState collecting,const string expected_run,const long floor)
     {
      if(!PDAccount(false)) return Present("","Compte non autorisé",false);
      if(!PDAccount()) return Present("","MT5 déconnecté · données non affichées",false);
      if(collecting==PD_CAPTURE_FAILED) return Present("","Collecte MT5 indisponible · données masquées",false);
      if(collecting==PD_CAPTURE_WAITING) return Present("","En attente de la collecte MT5",false);
      const int file=FileOpen(directory+"\\panel.tsv",FILE_READ|FILE_BIN|FILE_SHARE_READ|FILE_SHARE_WRITE);
      if(file==INVALID_HANDLE)
         return Present("","Collecte MT5 active · analyse en attente",false);
      uchar bytes[];
      const ulong size=FileSize(file);
      bool valid=false;
      if(size>0 && size<=65536 && ArrayResize(bytes,(int)size)==(int)size)
         valid=FileReadArray(file,bytes,0,(int)size)==(uint)size;
      FileClose(file);
      if(!PDAccount()) return Present("","Compte déconnecté ou changé",false);
      return Present(valid ? CharArrayToString(bytes,0,(int)size,CP_UTF8) : "","Rapport illisible",false,expected_run,floor);
     }

#ifdef PD_INTERNAL_VISUAL_TEST
   bool Preview(const string fixture,const int limit=0)
     {
      m_preview_limit=limit;
      return Present(fixture,"Aperçu absent",true);
     }
#endif
  };

#endif
