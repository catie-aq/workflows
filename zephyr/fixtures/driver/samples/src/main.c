/*
 * Sample of the zephyr-ci driver fixture: reads the fake sensor.
 *
 * SPDX-License-Identifier: Apache-2.0
 */

#include <zephyr/device.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/kernel.h>

/* Fails to build if the binding of the module under test was not found. */
BUILD_ASSERT(DT_HAS_COMPAT_STATUS_OKAY(catie_sensor_sixtron),
	     "catie,sensor-sixtron binding not found: module not detected");

int main(void)
{
	const struct device *const dev = DEVICE_DT_GET_ONE(catie_sensor_sixtron);
	struct sensor_value temp;

	if (!device_is_ready(dev)) {
		printk("Device %s is not ready\n", dev->name);
		return 1;
	}

	sensor_sample_fetch(dev);
	sensor_channel_get(dev, SENSOR_CHAN_AMBIENT_TEMP, &temp);
	printk("Temperature: %d.%06d\n", temp.val1, temp.val2);
	return 0;
}
