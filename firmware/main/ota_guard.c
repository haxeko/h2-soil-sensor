#include "ota_guard.h"

#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_system.h"
#include "esp_timer.h"

static const char *TAG = "ota_guard";

#define OTA_GUARD_TIMEOUT_S      600   /* commissioned image must reach Thread within 10 min */
#define OTA_GUARD_UNCOMMISSIONED 30    /* not commissioned: confirm after 30 s of stable run */

static esp_timer_handle_t s_timer;
static bool s_pending;
static bool s_commissioned;

static void confirm(const char *why)
{
    if (!s_pending) {
        return;
    }
    s_pending = false;
    if (s_timer) {
        esp_timer_stop(s_timer);
    }
    esp_err_t err = esp_ota_mark_app_valid_cancel_rollback();
    ESP_LOGI(TAG, "new firmware confirmed (%s): %s", why, esp_err_to_name(err));
}

static void on_timer(void *arg)
{
    if (!s_pending) {
        return;
    }
    if (!s_commissioned) {
        confirm("stable run, not commissioned");
        return;
    }
    ESP_LOGE(TAG, "new firmware did not reach Thread in %d s -> reboot, bootloader rolls back",
             OTA_GUARD_TIMEOUT_S);
    esp_ota_mark_app_invalid_rollback_and_reboot();
}

void ota_guard_start(bool commissioned)
{
    esp_ota_img_states_t st;
    const esp_partition_t *run = esp_ota_get_running_partition();
    if (esp_ota_get_state_partition(run, &st) != ESP_OK || st != ESP_OTA_IMG_PENDING_VERIFY) {
        return;   /* normal boot: nothing to verify */
    }
    s_pending = true;
    s_commissioned = commissioned;
    ESP_LOGW(TAG, "running a new OTA image (%s), waiting for %s", run->label,
             commissioned ? "Thread connectivity" : "a stable run");
    const esp_timer_create_args_t a = {.callback = on_timer, .name = "ota_guard"};
    if (esp_timer_create(&a, &s_timer) == ESP_OK) {
        esp_timer_start_once(s_timer,
                             (uint64_t)(commissioned ? OTA_GUARD_TIMEOUT_S : OTA_GUARD_UNCOMMISSIONED) * 1000000ULL);
    }
}

void ota_guard_thread_up(void)
{
    confirm("Thread connected");
}
