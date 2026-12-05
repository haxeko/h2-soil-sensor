#include "device_info.h"

#include <cstdio>
#include <cstring>

#include "esp_log.h"
#include "esp_mac.h"
#include "esp_matter_providers.h"
#include "platform/DeviceInstanceInfoProvider.h"
#include "sdkconfig.h"

using namespace chip;

static const char *TAG = "device_info";

#define VENDOR_NAME   "Haxeko"
#define PRODUCT_NAME  "Soil Moisture Sensor"
#define PART_NUMBER   "H2-SOIL-V3"
#define HW_VERSION    3
#define HW_VERSION_STR "v3"

static char s_serial[18];

static CHIP_ERROR copy_str(char *buf, size_t size, const char *s)
{
    size_t n = strlen(s);
    if (n + 1 > size) {
        return CHIP_ERROR_BUFFER_TOO_SMALL;
    }
    memcpy(buf, s, n + 1);
    return CHIP_NO_ERROR;
}

/* "Dec  5 2026" -> 2026-12-05 (date the firmware was built = date it was programmed) */
static void build_date(uint16_t &y, uint8_t &m, uint8_t &d)
{
    static const char *months = "JanFebMarAprMayJunJulAugSepOctNovDec";
    char mon[4] = {0};
    int day = 1, year = 2026;
    sscanf(__DATE__, "%3s %d %d", mon, &day, &year);
    const char *p = strstr(months, mon);
    m = p ? (uint8_t)((p - months) / 3 + 1) : 1;
    d = (uint8_t)day;
    y = (uint16_t)year;
}

class HaxekoDeviceInstanceInfo : public DeviceLayer::DeviceInstanceInfoProvider {
public:
    CHIP_ERROR GetVendorName(char *buf, size_t size) override { return copy_str(buf, size, VENDOR_NAME); }
    CHIP_ERROR GetVendorId(uint16_t &id) override
    {
        id = CONFIG_DEVICE_VENDOR_ID;
        return CHIP_NO_ERROR;
    }
    CHIP_ERROR GetProductName(char *buf, size_t size) override { return copy_str(buf, size, PRODUCT_NAME); }
    CHIP_ERROR GetProductId(uint16_t &id) override
    {
        id = CONFIG_DEVICE_PRODUCT_ID;
        return CHIP_NO_ERROR;
    }
    CHIP_ERROR GetPartNumber(char *buf, size_t size) override { return copy_str(buf, size, PART_NUMBER); }
    CHIP_ERROR GetProductURL(char *buf, size_t size) override { return CHIP_ERROR_NOT_IMPLEMENTED; }
    CHIP_ERROR GetProductLabel(char *buf, size_t size) override { return copy_str(buf, size, PRODUCT_NAME); }
    CHIP_ERROR GetSerialNumber(char *buf, size_t size) override { return copy_str(buf, size, s_serial); }
    CHIP_ERROR GetManufacturingDate(uint16_t &y, uint8_t &m, uint8_t &d) override
    {
        build_date(y, m, d);
        return CHIP_NO_ERROR;
    }
    CHIP_ERROR GetHardwareVersion(uint16_t &v) override
    {
        v = HW_VERSION;
        return CHIP_NO_ERROR;
    }
    CHIP_ERROR GetHardwareVersionString(char *buf, size_t size) override
    {
        return copy_str(buf, size, HW_VERSION_STR);
    }
    CHIP_ERROR GetRotatingDeviceIdUniqueId(MutableByteSpan &span) override
    {
        return CHIP_ERROR_NOT_IMPLEMENTED;   /* rotating device ID is disabled */
    }
};

static HaxekoDeviceInstanceInfo s_info;

void device_info_init(void)
{
    uint8_t mac[6] = {0};
    if (esp_read_mac(mac, ESP_MAC_BASE) != ESP_OK) {
        esp_efuse_mac_get_default(mac);
    }
    snprintf(s_serial, sizeof(s_serial), "%02X:%02X:%02X:%02X:%02X:%02X", mac[0], mac[1], mac[2], mac[3], mac[4],
             mac[5]);
    esp_matter::set_custom_device_instance_info_provider(&s_info);
    ESP_LOGI(TAG, "%s %s, serial %s, HW %s", VENDOR_NAME, PRODUCT_NAME, s_serial, HW_VERSION_STR);
}

const char *device_info_serial(void)
{
    return s_serial;
}
