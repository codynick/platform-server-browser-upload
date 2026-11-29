#ifndef CODYNICK_SOIL_ID104_H
#define CODYNICK_SOIL_ID104_H
#include <Arduino.h>
#include <Wire.h>
// ID104 only. Missing, timed-out or invalid gadget readings are zero.
void init_Soil_Moisture(char) { Wire.begin(); }
float get_soil_moisture_value(uint8_t) {
#if defined(WIRE_HAS_TIMEOUT)
  Wire.clearWireTimeoutFlag();
  Wire.setWireTimeout(25000UL, true);
#endif
  const uint8_t count = Wire.requestFrom((uint8_t)104, (uint8_t)1);
  int value = -1;
  if (count == 1 && Wire.available() >= 1) value = Wire.read();
  while (Wire.available()) Wire.read();
#if defined(WIRE_HAS_TIMEOUT)
  if (Wire.getWireTimeoutFlag()) { value = -1; Wire.clearWireTimeoutFlag(); }
#endif
  return value >= 0 && value <= 100 ? (float)value : 0.0f;
}
#endif
