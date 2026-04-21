"""
DLN2 GPIO Wrapper - A Python library for interfacing with DLN2 GPIO adapters.
"""

__version__ = "0.1.0"
__author__ = "IPM Group"
__email__ = "ipm.grp@googlemail.com"
__license__ = "Apache 2.0"

from .dln2_gpio import GPIO
from .dln2_gpio_client import (
    Dln2Usb,
    GPIO_EVENT_CHANGE,
    GPIO_EVENT_LEVEL_HIGH,
    GPIO_EVENT_LEVEL_LOW,
    GPIO_EVENT_NONE,
    find_device,
)

__all__ = [
    "GPIO",
    "Dln2Usb",
    "find_device",
    "GPIO_EVENT_NONE",
    "GPIO_EVENT_CHANGE",
    "GPIO_EVENT_LEVEL_HIGH",
    "GPIO_EVENT_LEVEL_LOW",
    "__version__",
]
