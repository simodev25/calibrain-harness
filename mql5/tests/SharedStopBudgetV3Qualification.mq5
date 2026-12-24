// Strategy Tester only. No entry, exit or order methods are used by this harness.
#property strict
#property version "1.000"
#include <OpenCode/SharedStopBudgetV3.mqh>
bool Check(const bool condition,const string tag)
  {
   if(!condition) Print("SBG_SELF_TEST_FAIL ",tag);
   return condition;
  }

const long STAMP=1797977700000;
const long BROKER=1797981300000;

string Wire(const string mode,const int count,const string rows)
  {
   return "SBG3\t62644067\tOANDATMS-MT5\tEUR\t"+IntegerToString(STAMP)+"\t4000000\t"+mode+"\t"+
          IntegerToString(BROKER)+"\t"+IntegerToString(count)+"\n"+rows+"END\n";
  }

string Row(const long magic,const string symbol,const int units)
  {
   return IntegerToString(magic)+"\t"+symbol+"\t"+IntegerToString(units)+"\n";
  }

bool Parsed(const string wire)
  {
   SBGPacket probe;
   return SBGParse(wire,STAMP+1000,BROKER+1000,probe);
  }

int OnInit()
  {
   if(!Check(MQLInfoInteger(MQL_TESTER) && !SBGDemo(),"tester_is_not_demo")) return INIT_FAILED;
   const string three=Wire("neutral",3,Row(2026122010,"GOLD.pro",1333333)+Row(2026122007,"EURUSD.pro",1333333)+
                                     Row(2026122108,"GBPUSD.pro",1333334));
   const string four_rows=Row(2026122010,"GOLD.pro",1000000)+Row(2026122007,"EURUSD.pro",1000000)+
                          Row(2026122108,"GBPUSD.pro",1000000)+Row(2026122401,"USDJPY.pro",1000000);
   const string four=Wire("neutral",4,four_rows);
   const string five_rows=Row(2026122010,"GOLD.pro",800000)+Row(2026122007,"EURUSD.pro",800000)+
                          Row(2026122108,"GBPUSD.pro",800000)+Row(2026122401,"USDJPY.pro",800000)+
                          Row(2026122407,"DE30.pro",800000);
   const string five=Wire("neutral",5,five_rows);
   const string low=Wire("scored",4,Row(2026122010,"GOLD.pro",700000)+Row(2026122007,"EURUSD.pro",1300000)+
                                     Row(2026122108,"GBPUSD.pro",1000000)+Row(2026122401,"USDJPY.pro",1000000));
   const string below=Wire("scored",4,Row(2026122010,"GOLD.pro",349999)+Row(2026122007,"EURUSD.pro",650000)+
                                       Row(2026122108,"GBPUSD.pro",500000)+Row(2026122401,"USDJPY.pro",500000));
   string nine_rows="";
   for(int i=0;i<9;i++) nine_rows+=Row(2026122400+i,"SYM"+IntegerToString(i),222222);
   const string sbg2="SBG2\t62644067\tOANDATMS-MT5\tEUR\t"+IntegerToString(STAMP)+"\t2000000\tneutral\t"+
                     IntegerToString(BROKER)+"\n"+Row(2026122010,"GOLD.pro",666666)+
                     Row(2026122007,"EURUSD.pro",666666)+Row(2026122108,"GBPUSD.pro",666666)+"END\n";
   SBGPacket allocation,four_robots,five_robots;
   if(!Check(SBGParse(three,STAMP+1000,BROKER+1000,allocation) && allocation.count==3,"three_robots") ||
      !Check(SBGParse(four,STAMP+1000,BROKER+1000,four_robots) && four_robots.count==4 &&
             SBGFind(four_robots,2026122401,"USDJPY.pro")==3 && four_robots.units[3]==1000000,"four_robots") ||
      !Check(SBGFind(four_robots,2026122499,"USDJPY.pro")==-1 && SBGFind(four_robots,2026122401,"GOLD.pro")==-1,
             "absent_robot") ||
      !Check(SBGParse(five,STAMP+1000,BROKER+1000,five_robots) && five_robots.count==5 &&
             SBGFind(five_robots,2026122407,"DE30.pro")==4 && five_robots.units[4]==400000,"five_robots") ||
      !Check(SBGFind(five_robots,2026122407,"EURUSD.pro")==-1 && SBGFind(five_robots,2026122007,"DE30.pro")==-1,
             "de30_neutral") ||
      !Check(Parsed(low),"four_robot_low_bound") ||
      !Check(!Parsed(below),"below_four_robot_bound") ||
      !Check(!Parsed(Wire("scored",9,nine_rows)),"nine_rows") ||
      !Check(!Parsed(Wire("neutral",4,Row(2026122010,"GOLD.pro",1000000)+Row(2026122007,"EURUSD.pro",1000000)+
                                       Row(2026122108,"GBPUSD.pro",1000000)+Row(2026122401,"USDJPY.pro",800000))),
             "neutral_not_uniform") ||
      !Check(!Parsed(sbg2),"sbg2_refused") ||
      !Check(!Parsed(Wire("neutral",4,Row(2026122010,"GOLD.pro",1000000)+Row(2026122010,"GOLD.pro",1000000)+
                                       Row(2026122108,"GBPUSD.pro",1000000)+Row(2026122401,"USDJPY.pro",1000000))),
             "duplicate_row") ||
      !Check(!Parsed(Wire("scored",4,Row(2026122010,"GOLD.pro",1300000)+Row(2026122007,"EURUSD.pro",1300000)+
                                      Row(2026122108,"GBPUSD.pro",1300000)+Row(2026122401,"USDJPY.pro",100000))),
             "over_cap") ||
      !Check(!Parsed(Wire("neutral",3,Row(2026122010,"GOLD.pro",1333333)+Row(2026122007,"EURUSD.pro",1333333))),
             "count_mismatch") ||
      !Check(!SBGParse(three,STAMP+91000,BROKER+1000,allocation),"expired") ||
      !Check(!SBGParse(three,STAMP+1000,BROKER+91000,allocation),"restart_cannot_replay_venue_expired_budget") ||
      !Check(!SBGParse(StringSubstr(three,0,StringLen(three)-1),STAMP,BROKER,allocation),"truncated") ||
      !Check(SBGParse(three,STAMP+1000,BROKER+1000,allocation),"three_robots_again") ||
      !Check(MathAbs(SBGVolume(10000,0,0,allocation.units[0],1.0,100,.01,.01)-1.33)<1e-8,"first_stop") ||
      !Check(SBGVolume(10000,398,132,allocation.units[1],1.0,100,.01,.01)==0,"second_stop_no_capacity") ||
      !Check(MathAbs(SBGVolume(10000,0,0,four_robots.units[1],1.,100.,.01,.01,true)-.50)<1e-8,"four_robot_half_share") ||
      !Check(MathAbs(SBGVolume(10000,0,0,five_robots.units[4],1.,100.,.01,.01)-.80)<1e-8,"five_robot_share") ||
      !Check(!SBGRejected(TRADE_RETCODE_TIMEOUT,0,0),"timeout_keeps_reservation") ||
      !Check(SBGRejected(TRADE_RETCODE_INVALID_STOPS,0,0),"confirmed_refusal") ||
      !Check(!SBGRejected(TRADE_RETCODE_REJECT,123,0),"rejection_with_ticket_uncertain")) return INIT_FAILED;

   const string file="SBGQualificationV3\\journal-"+(string)GetTickCount64()+".bin";
   CSBGExecutionOwner owner,duplicate;
   if(!Check(owner.Acquire(file+".owner"),"execution_owner") ||
      !Check(!duplicate.Acquire(file+".owner"),"duplicate_execution_owner")) return INIT_FAILED;
   owner.Release();
   duplicate.Release();
   // An SBG2-sized journal (56-byte header) must never be adopted by the v3 guard.
   const string old_file=file+".v2";
   const int legacy=FileOpen(old_file,FILE_WRITE|FILE_BIN);
   bool wrote=legacy!=INVALID_HANDLE;
   if(wrote)
     {
      wrote=FileWriteLong(legacy,202612230203)==8;
      for(int i=0;i<6+2*SBG_MAX_TRACKED && wrote;i++) wrote=FileWriteLong(legacy,0)==8;
      FileClose(legacy);
     }
   CSBGJournal legacy_journal,first,second,after_restart;
   if(!Check(wrote && !legacy_journal.Open(old_file),"v2_journal_refused")) return INIT_FAILED;
   ulong positions[]={101}, orders[]={202}, carried_p[], carried_o[], empty[];
   double live[]={1.0}, no_live[];
   if(!Check(!first.Open(file),"missing_journal_does_not_reset_reservations") ||
      !Check(first.Open(file,true),"construct_file_lock") ||
      !Check(!second.Open(file),"exclusive_lock") ||
      !Check(first.Sequence(four_robots),"initial_sequence") ||
      !Check(first.MarkUncertain(),"persist_before_send") ||
      !Check(first.Store(positions,orders),"persist_tracked_exposure")) return INIT_FAILED;
   first.Release();
   SBGPacket other_table;
   if(!Check(SBGParse(low,STAMP+1000,BROKER+1000,other_table),"other_table_parsed")) return INIT_FAILED;
   if(!Check(after_restart.Open(file) && after_restart.Uncertain(),"restart_keeps_uncertain") ||
      !Check(after_restart.Track(carried_p,carried_o) && SBGSame(positions,carried_p) &&
             SBGSame(orders,carried_o),"restart_retains_tickets") ||
      !Check(after_restart.Sequence(four_robots),"same_table_same_stamp") ||
      !Check(!after_restart.Sequence(other_table),"same_stamp_other_table") ||
      !Check(!SBGReconciled(empty,carried_o,empty,empty,no_live),"unconfirmed_pending_removal") ||
      !Check(!SBGReconciled(carried_p,empty,empty,empty,no_live),"unconfirmed_position_removal") ||
      !Check(SBGReconciled(carried_p,carried_o,positions,orders,live),"still_visible_after_restart") ||
      !Check(after_restart.ReleaseProven(),"release_only_after_confirmation")) return INIT_FAILED;
   four_robots.stamp--;
   if(!Check(!after_restart.Sequence(four_robots),"restart_refuses_rewind")) return INIT_FAILED;
   after_restart.Release();
   Print("SBG_SELF_TEST_PASS v3 registry table, bounds, absent robot, fingerprint, journal v3, uncertain restart");
   return INIT_SUCCEEDED;
  }

double OnTester() { return 1.0; }
