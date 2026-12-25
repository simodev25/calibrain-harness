#ifndef PORTFOLIO_DASHBOARD_LAYOUT
#define PORTFOLIO_DASHBOARD_LAYOUT

struct PDTextMetrics { int title,small,label,value,body,name; };

struct PDLayout
  {
   int title_y,status_y,risks_y,risk_label_y,value_y,risks_bottom;
   int table_y,rows_y,row_h,primary_y,risk_pct_y,detail_y,visible,more_y,simulation_y,alert_y,footer_y,bottom;
   bool show_cards,show_alerts;
  };

// Exclusive vertical boundaries; font metrics, not nominal point sizes, determine the gaps.
bool PDBuildLayout(const int height,const int rows,const bool alerts,const PDTextMetrics &m,PDLayout &d,
                   const bool stacked_risk=false)
  {
   d.title_y=12;
   d.status_y=d.title_y+m.title+6;
   d.risks_y=d.status_y+m.small+14;
   d.risk_label_y=d.risks_y+10;
   d.value_y=d.risk_label_y+m.label+5;
   d.risks_bottom=d.value_y+m.value+11;
   d.table_y=d.risks_bottom+14;
   d.rows_y=d.table_y+m.body+12;
   d.primary_y=5;
   d.risk_pct_y=d.primary_y+(m.name>m.body ? m.name : m.body)+3;
   d.detail_y=d.risk_pct_y+(stacked_risk ? m.body+3 : 0);
   d.row_h=d.detail_y+m.body+6;
   d.show_cards=true;
   d.show_alerts=alerts;
   int alert_height=alerts ? m.body+16 : 0;
   const int footer_height=8+m.body+10+m.small+12;
   int room=height-d.rows_y-footer_height-alert_height;
   const int one_row=d.row_h+(rows>1 ? m.small+6 : 0);
   // The calendar and overview should not displace the last complete robot.
   if(rows>0 && room<one_row && d.show_alerts)
     {
      d.show_alerts=false;
      room+=alert_height;
      alert_height=0;
     }
   if(rows>0 && room<one_row)
     {
      d.show_cards=false;
      d.table_y=d.risks_y;
      d.rows_y=d.table_y+m.body+12;
      room=height-d.rows_y-footer_height-alert_height;
     }
   if(room<0) return false;
   d.visible=rows;
   if(rows>room/d.row_h)
     {
      room-=m.small+6;
      if(room<d.row_h) return false;
      d.visible=room/d.row_h;
     }
   d.more_y=d.rows_y+d.row_h*d.visible+8;
   d.simulation_y=d.more_y+(d.visible<rows ? m.small+6 : 0);
   d.alert_y=d.simulation_y+m.body+10;
   d.footer_y=d.alert_y+alert_height;
   d.bottom=d.footer_y+m.small+12;
   return d.bottom<=height;
  }

#endif
