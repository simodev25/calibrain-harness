// Strategy Tester only. No entry, exit or order methods are used by this harness.
#property strict
#property version "1.000"
#include <OpenCode/SharedStopBudget.mqh>
bool Check(const bool condition,const string tag)
  {
   if(!condition) Print("SBG_SELF_TEST_FAIL ",tag);
   return condition;
  }

int OnInit()
  {
   if(!Check(MQLInfoInteger(MQL_TESTER) && !SBGDemo(),"tester_is_not_demo")) return INIT_FAILED;
   const long stamp=1797977700000;
   const long broker=1797981300000;
   const string wire="SBG2\t62644067\tOANDATMS-MT5\tEUR\t1797977700000\t2000000\tneutral\t1797981300000\n"
                     "2026122010\tGOLD.pro\t666666\n2026122007\tEURUSD.pro\t666666\n"
                     "2026122108\tGBPUSD.pro\t666666\nEND\n";
   SBGPacket allocation;
   if(!Check(SBGParse(wire,stamp+1000,broker+1000,allocation),"neutral") ||
      !Check(!SBGParse(wire,stamp+91000,broker+1000,allocation),"expired") ||
      !Check(!SBGParse(wire,stamp+1000,broker+91000,allocation),"restart_cannot_replay_venue_expired_budget") ||
      !Check(!SBGParse(StringSubstr(wire,0,StringLen(wire)-1),stamp,broker,allocation),"truncated") ||
      !Check(MathAbs(SBGVolume(10000,0,0,666666,1.0,100,.01,.01)-.66)<1e-8,"first_stop") ||
      !Check(SBGVolume(10000,198,66,666666,1.0,100,.01,.01)==0,"second_stop_no_capacity") ||
      !Check(MathAbs(SBGVolume(10000,132,0,666666,1.0,100,.01,.01)-.66)<1e-8,"confirmed_cancel") ||
      !Check(!SBGRejected(TRADE_RETCODE_TIMEOUT,0,0),"timeout_keeps_reservation") ||
      !Check(SBGRejected(TRADE_RETCODE_INVALID_STOPS,0,0),"confirmed_refusal") ||
      !Check(SBGRejected(TRADE_RETCODE_INVALID_EXPIRATION,0,0),"confirmed_expiry_parameter_refusal") ||
      !Check(SBGRejected(TRADE_RETCODE_CLIENT_DISABLES_AT,0,0),"local_autotrade_off_is_not_a_fill") ||
      !Check(!SBGRejected(TRADE_RETCODE_CLIENT_DISABLES_AT,123,0),"reject_cannot_clear_a_returned_ticket") ||
      !Check(!SBGRejected(TRADE_RETCODE_REJECT,123,0),"rejection_with_ticket_uncertain")) return INIT_FAILED;

   const string file="SBGQualification\\journal-"+(string)GetTickCount64()+".bin";
   CSBGExecutionOwner owner,duplicate;
   if(!Check(owner.Acquire(file+".owner"),"execution_owner") ||
      !Check(!duplicate.Acquire(file+".owner"),"duplicate_execution_owner")) return INIT_FAILED;
   owner.Release();
   if(!Check(duplicate.Acquire(file+".owner"),"execution_replaced_after_release")) return INIT_FAILED;
   duplicate.Release();
   CSBGJournal first,second,after_restart;
   ulong positions[]={101}, orders[]={202}, carried_p[], carried_o[], empty[];
   double live[]={1.0}, no_live[];
   if(!Check(!first.Open(file),"missing_journal_does_not_reset_reservations") ||
      !Check(first.Open(file,true),"construct_file_lock") ||
      !Check(!second.Open(file),"exclusive_lock") ||
      !Check(first.Sequence(allocation),"initial_sequence") ||
      !Check(first.MarkUncertain(),"persist_before_send") ||
      !Check(first.Store(positions,orders),"persist_tracked_exposure")) return INIT_FAILED;
   first.Release();
   if(!Check(after_restart.Open(file) && after_restart.Uncertain(),"restart_keeps_uncertain") ||
      !Check(after_restart.Track(carried_p,carried_o) && SBGSame(positions,carried_p) &&
             SBGSame(orders,carried_o),"restart_retains_tickets") ||
      !Check(!SBGReconciled(empty,carried_o,empty,empty,no_live),"unconfirmed_pending_removal") ||
      !Check(!SBGReconciled(carried_p,empty,empty,empty,no_live),"unconfirmed_position_removal") ||
      !Check(SBGReconciled(carried_p,carried_o,positions,orders,live),"still_visible_after_restart") ||
      !Check(after_restart.ReleaseProven(),"release_only_after_confirmation")) return INIT_FAILED;
   allocation.stamp--;
   if(!Check(!after_restart.Sequence(allocation),"restart_refuses_rewind")) return INIT_FAILED;
   after_restart.Release();
   Print("SBG_SELF_TEST_PASS wire, stop capacity, exclusive file lock, uncertain restart, confirmed release, replay");
   return INIT_SUCCEEDED;
  }

double OnTester() { return 1.0; }
