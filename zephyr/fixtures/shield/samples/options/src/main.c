/*
 * Copyright (c) 2026 CATIE
 * SPDX-License-Identifier: Apache-2.0
 */

#include <zephyr/kernel.h>
#include <zephyr/version.h>

BUILD_ASSERT(KERNEL_VERSION_NUMBER == ZEPHYR_VERSION(4, 4, 1),
	     "Not Zephyr 4.4.1: input zephyr-revision not applied.");

int main(void)
{
	return 0;
}
