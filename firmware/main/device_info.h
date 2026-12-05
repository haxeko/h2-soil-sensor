/*
 * Matter Basic Information shown by controllers (Apple Home, Google Home, Home Assistant):
 * manufacturer "Haxeko", product "Soil Moisture Sensor", serial number = the chip's MAC address,
 * software version = PROJECT_VER / PROJECT_VER_NUMBER from firmware/CMakeLists.txt.
 */
#pragma once

#ifdef __cplusplus
extern "C" {
#endif

/** Register the device instance info provider; call before esp_matter::start(). */
void device_info_init(void);

/** Serial number string (MAC address, "AA:BB:CC:DD:EE:FF"). */
const char *device_info_serial(void);

#ifdef __cplusplus
}
#endif
