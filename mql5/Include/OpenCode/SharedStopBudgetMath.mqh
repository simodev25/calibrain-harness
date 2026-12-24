#ifndef SBG_MATH_MQH
#define SBG_MATH_MQH

#ifdef __MQL5__
#define SBG_VALID MathIsValidNumber
#define SBG_FLOOR MathFloor
#define SBG_ABS MathAbs
#else
#include <cmath>
#define SBG_VALID std::isfinite
#define SBG_FLOOR std::floor
#define SBG_ABS std::abs
#endif

const int SBG_CAP_UNITS=2000000;
const int SBG_NEUTRAL_UNITS=666666;

bool SBGCompatibleStop(const bool pending,const bool candidate_buy,const bool working_buy)
  {
   return pending && candidate_buy!=working_buy;
  }

bool SBGClockValid(const long anchor_ms,const long now_ms,const long elapsed_ms)
  {
   return anchor_ms>0 && now_ms>=anchor_ms && elapsed_ms>=0 && now_ms-anchor_ms+2000>=elapsed_ms;
  }

double SBGWorkingVolume(const double initial,const double remaining)
  {
   // The current remainder can update ahead of the position on the terminal.
   if(!SBG_VALID(initial) || !SBG_VALID(remaining) || initial<=0 || remaining<0 || remaining>initial) return 0;
   return initial;
  }

bool SBGVolumeReconciled(const double filled,const double from_order,const double opened,
                         const double closed,const double live)
  {
   return SBG_VALID(filled) && SBG_VALID(from_order) && SBG_VALID(opened) &&
          SBG_VALID(closed) && SBG_VALID(live) && filled>0 && from_order>0 &&
          opened>=from_order && closed>=0 && live>=0 &&
          SBG_ABS(filled-from_order)<1e-8 && SBG_ABS(opened-closed-live)<1e-8;
  }

double SBGRoom(const double equity,const double total,const double owned,const int units)
  {
   if(!SBG_VALID(equity) || !SBG_VALID(total) || !SBG_VALID(owned) || equity<=0 ||
      total<0 || owned<0 || owned>total+1e-8 || units<466666 || units>866666) return 0;
   const double global_room=equity*0.02-total;
   const double local_room=equity*units/100000000.0-owned;
   const double room=global_room<local_room ? global_room : local_room;
   return room>0 ? room : 0;
  }

double SBGAdmissionRoom(const double equity,const double total,const double owned,const int units,const bool split)
  {
   const double room=SBGRoom(equity,total,owned,units);
   if(!split || room<=0) return room;
   // EUR/USD can arm two opposite stops. Keep half available for each side.
   const double one_side=equity*units/200000000.0;
   return room<one_side ? room : one_side;
  }

double SBGVolume(const double equity,const double total,const double owned,const int units,
                 const double maximum,const double loss_per_lot,const double minimum,const double step,
                 const bool split=false)
  {
   if(!SBG_VALID(maximum) || !SBG_VALID(loss_per_lot) || !SBG_VALID(minimum) || !SBG_VALID(step) ||
      maximum<=0 || loss_per_lot<=0 || minimum<=0 || step<=0) return 0;
   const double room=SBGAdmissionRoom(equity,total,owned,units,split);
   if(room<=0) return 0;
   const double budget_volume=room/loss_per_lot;
   const double cap=budget_volume<maximum ? budget_volume : maximum;
   const double lots=SBG_FLOOR(cap/step+1e-10)*step;
   return (lots+1e-12>=minimum && lots<=maximum+1e-12 && lots*loss_per_lot<=room+1e-8) ? lots : 0;
  }

#undef SBG_VALID
#undef SBG_FLOOR
#undef SBG_ABS
#endif
