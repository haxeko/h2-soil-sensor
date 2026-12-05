# H2 Soil Sensor - Matter over Thread (ESP32-H2), ESP-IDF + esp-matter
cmake_minimum_required(VERSION 3.5)

if(NOT DEFINED ENV{ESP_MATTER_PATH})
    message(FATAL_ERROR "Please set ESP_MATTER_PATH to the path of esp-matter repo (source esp-matter/export.sh)")
endif(NOT DEFINED ENV{ESP_MATTER_PATH})

# Firmware version: PROJECT_VER is shown as SoftwareVersionString, PROJECT_VER_NUMBER is the Matter
# SoftwareVersion (must increase for every OTA image). Number = major*10000 + minor*100 + patch.
set(PROJECT_VER "3.1.0")
set(PROJECT_VER_NUMBER 30100)

set(ESP_MATTER_PATH $ENV{ESP_MATTER_PATH})
set(MATTER_SDK_PATH ${ESP_MATTER_PATH}/connectedhomeip/connectedhomeip)

include($ENV{IDF_PATH}/tools/cmake/project.cmake)

set(EXTRA_COMPONENT_DIRS
    "${ESP_MATTER_PATH}/examples/common"
    "${MATTER_SDK_PATH}/config/esp32/components"
    "${ESP_MATTER_PATH}/components")

project(h2_soil_sensor)

idf_build_set_property(CXX_COMPILE_OPTIONS "-std=gnu++17;-Os;-DCHIP_HAVE_CONFIG_H;-Wno-overloaded-virtual" APPEND)
idf_build_set_property(C_COMPILE_OPTIONS "-Os" APPEND)
# RISC-V: project_include.cmake sets -Wno-format but not the dependent flags
idf_build_set_property(COMPILE_OPTIONS "-Wno-format-nonliteral;-Wno-format-security" APPEND)
