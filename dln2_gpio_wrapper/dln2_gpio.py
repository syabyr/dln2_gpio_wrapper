#!/usr/bin/env python3
"""
High-level GPIO wrapper for the DLN2 GPIO firmware.
"""

from .dln2_gpio_client import (
    Dln2Usb,
    GPIO_EVENT_CHANGE,
    GPIO_EVENT_LEVEL_HIGH,
    GPIO_EVENT_LEVEL_LOW,
    GPIO_EVENT_NONE,
    find_device,
)


class GPIO:
    DIRECTION_IN = "in"
    DIRECTION_OUT = "out"

    def __init__(self, debug=False):
        self.debug = bool(debug)
        self._client = None

    def open(self):
        if self._client is not None:
            return self
        dev = find_device()
        self._client = Dln2Usb(dev, debug=self.debug)
        return self

    def close(self):
        if self._client is None:
            return
        try:
            self._client.close()
        except Exception:
            pass
        self._client = None

    def _require_client(self):
        if self._client is None:
            raise RuntimeError("GPIO is not open")
        return self._client

    def get_pin_count(self):
        return self._require_client().gpio_get_pin_count()

    def enable_pin(self, pin):
        self._require_client().gpio_pin_enable(pin)

    def disable_pin(self, pin):
        self._require_client().gpio_pin_disable(pin)

    def set_direction(self, pin, direction):
        if direction not in (self.DIRECTION_IN, self.DIRECTION_OUT):
            raise ValueError("direction must be 'in' or 'out'")
        self._require_client().gpio_pin_set_direction(pin, direction == self.DIRECTION_OUT)

    def get_direction(self, pin):
        is_output = self._require_client().gpio_pin_get_direction(pin)
        return self.DIRECTION_OUT if is_output else self.DIRECTION_IN

    def read(self, pin):
        return self._require_client().gpio_pin_get_val(pin)

    def write(self, pin, value):
        self._require_client().gpio_pin_set_out_val(pin, value)

    def toggle(self, pin):
        value = self.read_output(pin)
        new_value = 0 if value else 1
        self.write(pin, new_value)
        return new_value

    def read_output(self, pin):
        return self._require_client().gpio_pin_get_out_val(pin)

    def set_event(self, pin, event_type=GPIO_EVENT_CHANGE, period=0):
        self._require_client().gpio_pin_set_event_cfg(pin, event_type, period)

    def clear_event(self, pin):
        self._require_client().gpio_pin_set_event_cfg(pin, GPIO_EVENT_NONE, 0)

    def poll_event(self, timeout_ms=0):
        return self._require_client().poll_event(timeout_ms=timeout_ms)

    def __enter__(self):
        return self.open()

    def __exit__(self, exc_type, exc, tb):
        self.close()
