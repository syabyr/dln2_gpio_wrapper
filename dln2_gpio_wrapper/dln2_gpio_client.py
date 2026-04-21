#!/usr/bin/env python3
"""
DLN2 GPIO client using libusb (pyusb).
"""

import struct

try:
    import usb.core
    import usb.util
except ModuleNotFoundError:
    usb = None


VID = 0x1D50
PID = 0x6170

DLN2_MODULE_GPIO = 0x01
DLN2_HANDLE_EVENT = 0
DLN2_HANDLE_GPIO = 2


def DLN2_CMD(cmd, module):
    return (cmd & 0xFF) | ((module & 0xFF) << 8)


DLN2_GPIO_GET_PIN_COUNT = DLN2_CMD(0x01, DLN2_MODULE_GPIO)
DLN2_GPIO_SET_DEBOUNCE = DLN2_CMD(0x04, DLN2_MODULE_GPIO)
DLN2_GPIO_PIN_GET_VAL = DLN2_CMD(0x0B, DLN2_MODULE_GPIO)
DLN2_GPIO_PIN_SET_OUT_VAL = DLN2_CMD(0x0C, DLN2_MODULE_GPIO)
DLN2_GPIO_PIN_GET_OUT_VAL = DLN2_CMD(0x0D, DLN2_MODULE_GPIO)
DLN2_GPIO_CONDITION_MET_EV = DLN2_CMD(0x0F, DLN2_MODULE_GPIO)
DLN2_GPIO_PIN_ENABLE = DLN2_CMD(0x10, DLN2_MODULE_GPIO)
DLN2_GPIO_PIN_DISABLE = DLN2_CMD(0x11, DLN2_MODULE_GPIO)
DLN2_GPIO_PIN_SET_DIRECTION = DLN2_CMD(0x13, DLN2_MODULE_GPIO)
DLN2_GPIO_PIN_GET_DIRECTION = DLN2_CMD(0x14, DLN2_MODULE_GPIO)
DLN2_GPIO_PIN_SET_EVENT_CFG = DLN2_CMD(0x1E, DLN2_MODULE_GPIO)

GPIO_EVENT_NONE = 0
GPIO_EVENT_CHANGE = 1
GPIO_EVENT_LEVEL_HIGH = 2
GPIO_EVENT_LEVEL_LOW = 3


def find_device():
    if usb is None:
        raise ModuleNotFoundError("pyusb is required to use dln2_gpio_wrapper")
    dev = usb.core.find(idVendor=VID, idProduct=PID)
    if dev is None:
        raise ValueError("DLN2 device not found (VID:PID 1d50:6170)")
    return dev


class Dln2Usb:
    def __init__(self, dev, debug=False):
        self.dev = dev
        self.debug = bool(debug)
        self.echo = 1
        self._event_queue = []
        self._setup()

    def _setup(self):
        if usb is None:
            raise ModuleNotFoundError("pyusb is required to use dln2_gpio_wrapper")

        try:
            self.dev.set_configuration()
        except Exception:
            pass

        cfg = self.dev.get_active_configuration()
        intf = cfg[(0, 0)]
        ep_out = None
        ep_in = None
        for ep in intf.endpoints():
            if (
                usb.util.endpoint_direction(ep.bEndpointAddress)
                == usb.util.ENDPOINT_OUT
                and usb.util.endpoint_type(ep.bmAttributes)
                == usb.util.ENDPOINT_TYPE_BULK
            ):
                ep_out = ep
            if (
                usb.util.endpoint_direction(ep.bEndpointAddress)
                == usb.util.ENDPOINT_IN
                and usb.util.endpoint_type(ep.bmAttributes)
                == usb.util.ENDPOINT_TYPE_BULK
            ):
                ep_in = ep

        if not ep_in or not ep_out:
            raise RuntimeError("Could not find bulk IN/OUT endpoints on DLN2 interface")

        self.ep_out = ep_out.bEndpointAddress
        self.ep_in = ep_in.bEndpointAddress
        self.interface = intf.bInterfaceNumber

        if self.dev.is_kernel_driver_active(self.interface):
            try:
                self.dev.detach_kernel_driver(self.interface)
            except Exception:
                pass

        usb.util.claim_interface(self.dev, self.interface)

    def close(self):
        try:
            usb.util.release_interface(self.dev, self.interface)
        except Exception:
            pass
        try:
            self.dev.attach_kernel_driver(self.interface)
        except Exception:
            pass

    def _send_raw(self, data):
        self.dev.write(self.ep_out, data, timeout=2000)

    def _read_raw(self, size=512, timeout_ms=2000):
        try:
            return bytes(self.dev.read(self.ep_in, size, timeout=timeout_ms))
        except usb.core.USBError as exc:
            if getattr(exc, "errno", None) == 110 or "timed out" in str(exc).lower():
                return None
            raise

    def _build_hdr(self, cmd_id, payload=b"", handle=DLN2_HANDLE_GPIO):
        size = 8 + len(payload)
        hdr = struct.pack(
            "<HHHH", size, cmd_id, self.echo & 0xFFFF, handle & 0xFFFF
        )
        self.echo = (self.echo + 1) & 0xFFFF
        return hdr + payload

    def _parse_packet(self, raw):
        if raw is None:
            return None
        if len(raw) < 8:
            raise RuntimeError("Short packet from device")

        size, msg_id, echo, handle = struct.unpack("<HHHH", raw[:8])
        if handle == DLN2_HANDLE_EVENT:
            payload = raw[8:size]
            return {
                "kind": "event",
                "size": size,
                "id": msg_id,
                "echo": echo,
                "handle": handle,
                "data": payload,
            }

        if len(raw) < 10:
            raise RuntimeError("Short response from device")
        result = struct.unpack("<H", raw[8:10])[0]
        payload = raw[10:size]
        return {
            "kind": "response",
            "size": size,
            "id": msg_id,
            "echo": echo,
            "handle": handle,
            "result": result,
            "data": payload,
        }

    def _decode_event(self, packet):
        if packet["id"] != DLN2_GPIO_CONDITION_MET_EV:
            return packet
        if len(packet["data"]) < 6:
            raise RuntimeError("GPIO event packet too short")
        count, event_type, pin, value = struct.unpack("<HBHB", packet["data"][:6])
        return {
            "id": packet["id"],
            "echo": packet["echo"],
            "handle": packet["handle"],
            "count": count,
            "type": event_type,
            "pin": pin,
            "value": value,
        }

    def _queue_event_packet(self, packet):
        self._event_queue.append(self._decode_event(packet))

    def send_cmd(self, cmd_id, payload=b""):
        pkt = self._build_hdr(cmd_id, payload)
        expected_echo = struct.unpack("<H", pkt[4:6])[0]
        if self.debug:
            print(
                "[DLN.debug] OUT cmd=0x%04x len=%d pkt=%s"
                % (cmd_id, len(payload), pkt.hex())
            )
        self._send_raw(pkt)

        while True:
            raw = self._read_raw(1024, timeout_ms=2000)
            packet = self._parse_packet(raw)
            if packet is None:
                raise RuntimeError("Timed out waiting for response")
            if self.debug:
                print("[DLN.debug] IN raw=%s" % (raw.hex(),))
            if packet["kind"] == "event":
                self._queue_event_packet(packet)
                continue
            if packet["echo"] != expected_echo:
                raise RuntimeError(
                    "Unexpected response echo=%d expected=%d"
                    % (packet["echo"], expected_echo)
                )
            return packet

    def poll_event(self, timeout_ms=0):
        if self._event_queue:
            return self._event_queue.pop(0)
        raw = self._read_raw(1024, timeout_ms=timeout_ms)
        packet = self._parse_packet(raw)
        if packet is None:
            return None
        if packet["kind"] == "event":
            return self._decode_event(packet)
        raise RuntimeError("Received response while polling for GPIO event")

    def gpio_get_pin_count(self):
        resp = self.send_cmd(DLN2_GPIO_GET_PIN_COUNT)
        if resp["result"] != 0:
            raise RuntimeError("GPIO get_pin_count failed: result=%d" % resp["result"])
        if len(resp["data"]) < 2:
            raise RuntimeError("GPIO get_pin_count response too short")
        return struct.unpack("<H", resp["data"][:2])[0]

    def gpio_pin_enable(self, pin):
        resp = self.send_cmd(DLN2_GPIO_PIN_ENABLE, struct.pack("<H", int(pin)))
        if resp["result"] != 0:
            raise RuntimeError("GPIO pin_enable failed: result=%d" % resp["result"])
        return resp

    def gpio_pin_disable(self, pin):
        resp = self.send_cmd(DLN2_GPIO_PIN_DISABLE, struct.pack("<H", int(pin)))
        if resp["result"] != 0:
            raise RuntimeError("GPIO pin_disable failed: result=%d" % resp["result"])
        return resp

    def gpio_pin_set_direction(self, pin, is_output):
        resp = self.send_cmd(
            DLN2_GPIO_PIN_SET_DIRECTION,
            struct.pack("<HB", int(pin), 1 if is_output else 0),
        )
        if resp["result"] != 0:
            raise RuntimeError("GPIO set_direction failed: result=%d" % resp["result"])
        return resp

    def gpio_pin_get_direction(self, pin):
        resp = self.send_cmd(DLN2_GPIO_PIN_GET_DIRECTION, struct.pack("<H", int(pin)))
        if resp["result"] != 0:
            raise RuntimeError("GPIO get_direction failed: result=%d" % resp["result"])
        if len(resp["data"]) < 3:
            raise RuntimeError("GPIO get_direction response too short")
        _, direction = struct.unpack("<HB", resp["data"][:3])
        return bool(direction)

    def gpio_pin_get_val(self, pin):
        resp = self.send_cmd(DLN2_GPIO_PIN_GET_VAL, struct.pack("<H", int(pin)))
        if resp["result"] != 0:
            raise RuntimeError("GPIO get_val failed: result=%d" % resp["result"])
        if len(resp["data"]) < 3:
            raise RuntimeError("GPIO get_val response too short")
        _, value = struct.unpack("<HB", resp["data"][:3])
        return value

    def gpio_pin_set_out_val(self, pin, value):
        resp = self.send_cmd(
            DLN2_GPIO_PIN_SET_OUT_VAL,
            struct.pack("<HB", int(pin), 1 if value else 0),
        )
        if resp["result"] != 0:
            raise RuntimeError("GPIO set_out_val failed: result=%d" % resp["result"])
        return resp

    def gpio_pin_get_out_val(self, pin):
        resp = self.send_cmd(DLN2_GPIO_PIN_GET_OUT_VAL, struct.pack("<H", int(pin)))
        if resp["result"] != 0:
            raise RuntimeError("GPIO get_out_val failed: result=%d" % resp["result"])
        if len(resp["data"]) < 3:
            raise RuntimeError("GPIO get_out_val response too short")
        _, value = struct.unpack("<HB", resp["data"][:3])
        return value

    def gpio_pin_set_event_cfg(self, pin, event_type, period=0):
        resp = self.send_cmd(
            DLN2_GPIO_PIN_SET_EVENT_CFG,
            struct.pack("<HBH", int(pin), int(event_type), int(period)),
        )
        if resp["result"] != 0:
            raise RuntimeError("GPIO set_event_cfg failed: result=%d" % resp["result"])
        return resp
