import struct

from dln2_gpio_wrapper.dln2_gpio import GPIO
from dln2_gpio_wrapper.dln2_gpio_client import (
    DLN2_GPIO_CONDITION_MET_EV,
    DLN2_GPIO_PIN_GET_VAL,
    Dln2Usb,
    GPIO_EVENT_CHANGE,
)


class FakeUsbClient:
    def __init__(self):
        self.calls = []
        self.events = []

    def gpio_get_pin_count(self):
        self.calls.append(("get_pin_count",))
        return 29

    def gpio_pin_enable(self, pin):
        self.calls.append(("pin_enable", pin))

    def gpio_pin_disable(self, pin):
        self.calls.append(("pin_disable", pin))

    def gpio_pin_set_direction(self, pin, is_output):
        self.calls.append(("set_direction", pin, bool(is_output)))

    def gpio_pin_get_direction(self, pin):
        self.calls.append(("get_direction", pin))
        return False

    def gpio_pin_get_val(self, pin):
        self.calls.append(("get_val", pin))
        return 1

    def gpio_pin_set_out_val(self, pin, value):
        self.calls.append(("set_out", pin, value))

    def gpio_pin_get_out_val(self, pin):
        self.calls.append(("get_out", pin))
        return 1

    def gpio_pin_set_event_cfg(self, pin, event_type, period):
        self.calls.append(("set_event_cfg", pin, event_type, period))

    def poll_event(self, timeout_ms=0):
        self.calls.append(("poll_event", timeout_ms))
        if self.events:
            return self.events.pop(0)
        return None

    def close(self):
        self.calls.append(("close",))


def test_gpio_high_level_read_write_and_event(monkeypatch):
    fake_client = FakeUsbClient()
    fake_client.events.append({"pin": 2, "value": 1})

    monkeypatch.setattr("dln2_gpio_wrapper.dln2_gpio.find_device", lambda: object())
    monkeypatch.setattr(
        "dln2_gpio_wrapper.dln2_gpio.Dln2Usb",
        lambda dev, debug=False: fake_client,
    )

    with GPIO() as gpio:
        assert gpio.get_pin_count() == 29
        gpio.enable_pin(2)
        gpio.set_direction(2, GPIO.DIRECTION_IN)
        assert gpio.read(2) == 1
        gpio.set_event(2, GPIO_EVENT_CHANGE)
        event = gpio.poll_event(timeout_ms=100)

    assert event == {"pin": 2, "value": 1}
    assert fake_client.calls[:6] == [
        ("get_pin_count",),
        ("pin_enable", 2),
        ("set_direction", 2, False),
        ("get_val", 2),
        ("set_event_cfg", 2, GPIO_EVENT_CHANGE, 0),
        ("poll_event", 100),
    ]


def test_gpio_toggle_uses_output_readback(monkeypatch):
    fake_client = FakeUsbClient()

    monkeypatch.setattr("dln2_gpio_wrapper.dln2_gpio.find_device", lambda: object())
    monkeypatch.setattr(
        "dln2_gpio_wrapper.dln2_gpio.Dln2Usb",
        lambda dev, debug=False: fake_client,
    )

    with GPIO() as gpio:
        gpio.toggle(25)

    assert ("get_out", 25) in fake_client.calls
    assert ("set_out", 25, 0) in fake_client.calls


def test_low_level_client_parses_interleaved_event_before_response():
    class StubDln2Usb(Dln2Usb):
        def __init__(self):
            self.debug = False
            self.echo = 1
            self._event_queue = []
            self._reads = [
                struct.pack(
                    "<HHHHHBHB",
                    14,
                    DLN2_GPIO_CONDITION_MET_EV,
                    0,
                    0,
                    1,
                    0,
                    2,
                    1,
                ),
                struct.pack(
                    "<HHHHH",
                    13,
                    DLN2_GPIO_PIN_GET_VAL,
                    1,
                    2,
                    0,
                )
                + struct.pack("<HB", 2, 1),
            ]

        def _setup(self):
            pass

        def _send_raw(self, data):
            self.sent = data

        def _read_raw(self, size=512, timeout_ms=2000):
            if not self._reads:
                return None
            return self._reads.pop(0)

    client = StubDln2Usb()
    assert client.gpio_pin_get_val(2) == 1
    assert client.poll_event(timeout_ms=0) == {
        "id": DLN2_GPIO_CONDITION_MET_EV,
        "echo": 0,
        "handle": 0,
        "count": 1,
        "type": 0,
        "pin": 2,
        "value": 1,
    }
