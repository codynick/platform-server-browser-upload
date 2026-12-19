#ifndef CODY_TRIM_BAR_H
#define CODY_TRIM_BAR_H
#include "CodyTrimCommand.h"
static uint16_t trimBarMask=0;
static bool trimWrite(const TrimCommand &c) {
 Wire.beginTransmission((uint8_t)101);
 if(c.kind=='B'){Wire.write(c.state);Wire.write((uint8_t)0);Wire.write((uint8_t)0xB0);}
 else {
  const uint16_t bits=c.activeLow?((~c.mask)&0x03FFu):c.mask;
  Wire.write((uint8_t)(bits>>8));Wire.write((uint8_t)bits);Wire.write((uint8_t)0xBA);
 }
 const bool ok=Wire.endTransmission()==0;
 // Original receive callback delays 5 ms per byte; loop refreshes every 10 ms.
 delay(25);
 if(ok&&c.kind!='B')trimBarMask=c.mask;
 return ok;
}
static bool trimRead(uint16_t &value) {
 if(Wire.requestFrom((uint8_t)101,(uint8_t)2)!=2||Wire.available()<2){while(Wire.available())Wire.read();return false;}
 value=((uint16_t)Wire.read()<<8);value|=(uint8_t)Wire.read();return true;
}
#endif
