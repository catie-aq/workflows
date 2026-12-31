/*
 * Copyright (c) 2026 CATIE
 * SPDX-License-Identifier: Apache-2.0
 */

#include <zephyr/kernel.h>
#include <zephyr/version.h>

BUILD_ASSERT(KERNEL_VERSION_NUMBER == ZEPHYR_VERSION(4, 4, 0),
	     "Not Zephyr 4.4.0: input zephyr-image-tag not applied.");

int main(void)
{
	return 0;
}
