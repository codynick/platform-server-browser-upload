#ifndef CODY_TRIM_COMMAND_H
#define CODY_TRIM_COMMAND_H
#include <stdint.h>
struct TrimCommand { char kind; uint16_t mask; uint8_t state; bool activeLow; };
static bool trimParse(const uint8_t *p, uint16_t current, TrimCommand &out) {
 out.kind=(char)p[0];out.mask=current;out.state=0;out.activeLow=false;
 if(p[0]=='R')return true;
 if(p[0]=='B'){if(p[1]!='0'&&p[1]!='1')return false;out.state=p[1]-'0';return true;}
 if(p[0]!='L'&&p[0]!='S')return false;
 if(p[1]<'0'||p[1]>'9'||p[2]<'0'||p[2]>'9')return false;
 const uint8_t n=(p[1]-'0')*10+p[2]-'0';
 const uint8_t pol=p[p[0]=='L'?3:4];
 if(pol!='H'&&pol!='L')return false;out.activeLow=pol=='L';
 if(p[0]=='L'){if(n>10)return false;out.mask=(1u<<n)-1u;return true;}
 if(n<1||n>10||(p[3]!='0'&&p[3]!='1'))return false;
 const uint16_t bit=1u<<(n-1);
 out.mask=p[3]=='1'?(current|bit):(current&~bit);return true;
}
#endif
