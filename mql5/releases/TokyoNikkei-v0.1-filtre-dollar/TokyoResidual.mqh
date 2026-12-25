#ifndef TOKYO_RESIDUAL_MQH
#define TOKYO_RESIDUAL_MQH
#ifdef __cplusplus
#include <cmath>
#define TR_LOG std::log
#define TR_VALID std::isfinite
#else
#define TR_LOG MathLog
#define TR_VALID MathIsValidNumber
#endif

bool TRAligned(const long anchor,const long a,const long b)
  {
   return a>=anchor-5000 && b>=anchor-5000 && a<anchor && b<anchor && a-b<=2000 && b-a<=2000;
  }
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
