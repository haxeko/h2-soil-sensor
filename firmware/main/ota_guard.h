/*
 * Rollback guard for Matter OTA updates (CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE).
 *
 * A freshly installed image boots in state PENDING_VERIFY. It is confirmed only when it proves
 * it works: Matter started AND (if the device is commissioned) Thread connectivity came up.
 * If that does not happen within OTA_GUARD_TIMEOUT_S, or the image crashes/reboots before being
 * confirmed, the bootloader returns to the previous firmware automatically.
 */
#pragma once

#ifdef __cplusplus
extern "C" {
#endif

/** Call right after esp_matter::start() succeeded. */
void ota_guard_start(bool commissioned);

/** Call when Thread connectivity is established (Matter event). */
void ota_guard_thread_up(void);

#ifdef __cplusplus
}
#endif
