/*
 * Fake sensor of the zephyr-ci driver fixture: always reports 21.5 degrees.
 *
 * SPDX-License-Identifier: Apache-2.0
 */

#define DT_DRV_COMPAT catie_sensor_sixtron

#include <errno.h>
#include <zephyr/device.h>
#include <zephyr/drivers/sensor.h>

static int sensor_sixtron_sample_fetch(const struct device *dev, enum sensor_channel chan)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(chan);
	return 0;
}

static int sensor_sixtron_channel_get(const struct device *dev, enum sensor_channel chan,
				      struct sensor_value *val)
{
	ARG_UNUSED(dev);
	if (chan != SENSOR_CHAN_AMBIENT_TEMP) {
		return -ENOTSUP;
	}
	val->val1 = 21;
	val->val2 = 500000;
	return 0;
}

static DEVICE_API(sensor, sensor_sixtron_api) = {
	.sample_fetch = sensor_sixtron_sample_fetch,
	.channel_get = sensor_sixtron_channel_get,
};

#define SENSOR_SIXTRON_DEFINE(n)                                                                   \
	SENSOR_DEVICE_DT_INST_DEFINE(n, NULL, NULL, NULL, NULL, POST_KERNEL,                       \
				     CONFIG_SENSOR_INIT_PRIORITY, &sensor_sixtron_api);

DT_INST_FOREACH_STATUS_OKAY(SENSOR_SIXTRON_DEFINE)
