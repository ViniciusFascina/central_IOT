"""Schemas Pydantic usados pela API e pelo cache de estado dos dispositivos."""

from enum import Enum
from typing import Optional
from pydantic import BaseModel


class DeviceType(str, Enum):
    LIGHT = "light"
    SWITCH = "switch"
    SENSOR = "sensor"


class DeviceSource(str, Enum):
    HUE = "hue"
    TUYA = "tuya"
    MQTT = "mqtt"  # zigbee2mqtt / tasmota / esphome
    MAGIC_HOME = "magic_home"


class DeviceState(BaseModel):
    online: bool = True
    power: Optional[bool] = None          # ligado/desligado
    brightness: Optional[int] = None       # 0-100
    color_temp: Optional[int] = None       # mired ou kelvin, a definir por integração
    rgb: Optional[tuple[int, int, int]] = None
    extra: dict = {}                       # campos específicos de cada integração


class Device(BaseModel):
    id: str                                # id único interno (ex: "hue-3", "tuya-tomada_sala")
    name: str
    type: DeviceType
    source: DeviceSource
    state: DeviceState


class DeviceCommand(BaseModel):
    power: Optional[bool] = None
    brightness: Optional[int] = None
    color_temp: Optional[int] = None
    rgb: Optional[tuple[int, int, int]] = None
