#ifndef TOKYO_RULES_MQH
#define TOKYO_RULES_MQH

#include "JapanHolidays.mqh"
#include "JapanHolidays2027.mqh"

// Regles figees de Tokyo Nikkei v0.1 + filtre dollar, reprises telles quelles du
// dossier de recherche mql5/releases/TokyoNikkei-v0.1-filtre-dollar/.
// Ce fichier est aussi compile en C++ pour les tests des regles.
// Seule extension : la table des feries couvre 2027 (fichier separe) et la
// couverture est bornee, pour ne jamais supposer qu'un jour hors table est ouvert.

// Dernier jour couvert par les tables de feries, au format AAAAMMJJ.
// Au-dela, TokyoAnchors refuse d'ouvrir plutot que de supposer un jour ferie.
#define TOKYO_CALENDAR_LAST_KEY 20271231

#ifdef __cplusplus
#include <cmath>
#include <ctime>
#define TR_LOG std::log
#define TR_VALID std::isfinite
#define ArraySize(x) ((int)(sizeof(x)/sizeof((x)[0])))
using datetime = long long;
struct MqlDateTime
  {
   int year,mon,day,hour,min,sec,day_of_week,day_of_year;
  };

inline long long TRDaysFromCivil(long long y,unsigned m,unsigned d)
  {
   y-=m<=2;
   const long long era=(y>=0 ? y : y-399)/400;
   const unsigned yoe=(unsigned)(y-era*400);
   const unsigned doy=(153*(m+(m>2 ? -3 : 9))+2)/5+d-1;
   const unsigned doe=yoe*365+yoe/4-yoe/100+doy;
   return era*146097+(long long)doe-719468;
  }

inline void TRCivilFromDays(long long z,long long &y,unsigned &m,unsigned &d)
  {
   z+=719468;
   const long long era=(z>=0 ? z : z-146096)/146097;
   const unsigned doe=(unsigned)(z-era*146097);
   const unsigned yoe=(doe-doe/1460+doe/36524-doe/146096)/365;
   y=(long long)yoe+era*400;
   const unsigned doy=doe-(365*yoe+yoe/4-yoe/100);
   const unsigned mp=(5*doy+2)/153;
   d=doy-(153*mp+2)/5+1;
   m=mp+(mp<10 ? 3 : -9);
   y+=(m<=2);
  }

// MQL normalise les dates invalides (par exemple le 31 fevrier) ; on reproduit
// ce comportement en continu pour que LastSundayAtThree reste identique.
inline void TimeToStruct(datetime t,MqlDateTime &dt)
  {
   long long days=t/86400,rem=t%86400;
   if(rem<0) { rem+=86400;days-=1; }
   long long y;
   unsigned m,d;
   TRCivilFromDays(days,y,m,d);
   dt.year=(int)y; dt.mon=(int)m; dt.day=(int)d;
   dt.hour=(int)(rem/3600); dt.min=(int)((rem%3600)/60); dt.sec=(int)(rem%60);
   dt.day_of_week=(int)(((days%7)+11)%7);   // 1970-01-01 = jeudi (4)
   dt.day_of_year=0;
  }

inline datetime StructToTime(const MqlDateTime &dt)
  {
   return TRDaysFromCivil(dt.year,(unsigned)dt.mon,(unsigned)dt.day)*86400+
          (long long)dt.hour*3600+dt.min*60+dt.sec;
  }
#else
#define TR_LOG MathLog
#define TR_VALID MathIsValidNumber
#endif

// Jour civil en temps serveur : MQL utilise StructToTime, le test C++ le calendrier.
#ifdef __cplusplus
inline datetime TROrdinal(const int year,const int month,const int day)
  {
   return TRDaysFromCivil(year,(unsigned)month,(unsigned)day)*86400;
  }
#else
datetime TROrdinal(const int year,const int month,const int day)
  {
   MqlDateTime t={}; t.year=year;t.mon=month;t.day=day;
   return StructToTime(t);
  }
#endif

datetime LastSundayAtThree(const int year,const int month)
  {
   MqlDateTime t={}; t.year=year;t.mon=month;t.day=31;t.hour=3;
   const datetime finish=StructToTime(t);
   TimeToStruct(finish,t);
   return finish-86400*t.day_of_week;
  }

// 09:15 -> 09:30 Tokyo, converties en heure serveur (Varsovie).
bool TokyoAnchors(const datetime day,long &start,long &signal)
  {
   MqlDateTime t;
   TimeToStruct(day,t);
   if(t.day_of_week==0 || t.day_of_week==6 || (t.mon==1 && t.day<=3) || (t.mon==12 && t.day==31)) return false;
   const int key=t.year*10000+t.mon*100+t.day;
   if(key>TOKYO_CALENDAR_LAST_KEY) return false;   // hors couverture : refus, jamais d'ouverture supposee
   for(int i=0;i<ArraySize(cabinet_holidays);i++) if(cabinet_holidays[i]==key) return false;
   for(int i=0;i<ArraySize(cabinet_holidays_2027);i++) if(cabinet_holidays_2027[i]==key) return false;
   const bool summer=day>=LastSundayAtThree(t.year,3) && day<LastSundayAtThree(t.year,10);
   // Les fenetres du matin de Tokyo tombent toujours le meme jour calendaire a Varsovie.
   const int shift=summer ? 7 : 8;
   start=((long)day+(9-shift)*3600+15*60)*1000;
   signal=start+900000;
   return true;
  }

// Confirmation : USD/JPY et le Nikkei doivent aller dans le meme sens.
int TokyoSignal(const double fx,const double jp)
  {
   if(fx>0 && jp>0) return 1;
   if(fx<0 && jp<0) return -1;
   return 0;
  }

// Dernier tick strictement avant chaque borne, retard <= 5 s, ecart EUR/GBP <= 2 s.
bool TRAligned(const long anchor,const long a,const long b)
  {
   return a>=anchor-5000 && b>=anchor-5000 && a<anchor && b<anchor && a-b<=2000 && b-a<=2000;
  }

// Residu dollar : log(USDJPY) + (log(EURUSD) + log(GBPUSD)) / 2.
bool TRResidual(const double u0,const double u1,const double e0,const double e1,
                const double g0,const double g1,double &value)
  {
   value=0;
   if(u0<=0 || u1<=0 || e0<=0 || e1<=0 || g0<=0 || g1<=0 ||
      !TR_VALID(u0) || !TR_VALID(u1) || !TR_VALID(e0) || !TR_VALID(e1) || !TR_VALID(g0) || !TR_VALID(g1)) return false;
   value=TR_LOG(u1/u0)+(TR_LOG(e1/e0)+TR_LOG(g1/g0))/2.0;
   return TR_VALID(value);
  }

#endif
