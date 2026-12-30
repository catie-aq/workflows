# Copyright (c) 2026 CATIE
# SPDX-License-Identifier: Apache-2.0

# Builds only with the options that internal.yml gives (zephyr-shield-options).

cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(options)

if(NOT DEFINED ZEPHYR_ZEPHYR_OMRON_2SMPB_02E_MODULE_DIR)
  message(FATAL_ERROR "The module zephyr_omron-2smpb-02e is missing: input dependencies not applied.")
endif()

target_sources(app PRIVATE src/main.c)
