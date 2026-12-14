"""Integração para dispositivos que já falam MQTT nativamente:
Zigbee2MQTT, Tasmota e ESPHome.

Cada um tem uma convenção de tópicos ligeiramente diferente, então esta
integração normaliza tudo para o formato interno `Device`/`DeviceState`.

Este é um esqueleto inicial — o parsing de payload de cada firmware
(Tasmota manda JSON em .../STATE, Zigbee2MQTT manda JSON no tópico do
device, ESPHome varia por componente) precisa ser completado conforme
você for testando com os dispositivos reais.
"""

from __future__ import annotations

import json
import logging
from typing import Callable

from ..models import Device, DeviceState, DeviceType, DeviceSource
from ..mqtt_client import MQTTBridge

logger = logging.getLogger("hub.integrations.mqtt")


class MQTTDeviceIntegration:
    def __init__(self, bridge: MQTTBridge, base_topics: dict[str, str],
                 on_update: Callable[[Device], None]):
        self.bridge = bridge
        self.base_topics = base_topics
        self.on_update = on_update

    def start(self) -> None:
        z2m_prefix = self.base_topics.get("zigbee2mqtt", "zigbee2mqtt")
        self.bridge.subscribe(f"{z2m_prefix}/+", self._on_zigbee2mqtt_message)

        tasmota_prefix = self.base_topics.get("tasmota", "tasmota")
        self.bridge.subscribe(f"{tasmota_prefix}/+/STATE", self._on_tasmota_message)

        # ESPHome: normalmente um tópico por entidade, ex: esphome/<device>/<entity>/state
        esphome_prefix = self.base_topics.get("esphome", "esphome")
        self.bridge.subscribe(f"{esphome_prefix}/+/+/state", self._on_esphome_message)

    def _on_zigbee2mqtt_message(self, topic: str, payload: bytes) -> None:
        device_name = topic.split("/")[-1]
        if device_name in ("bridge",):
            return  # mensagens de status do próprio zigbee2mqtt, ignorar por ora

        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            logger.warning("Payload não-JSON em %s: %r", topic, payload)
            return

        device = Device(
            id=f"z2m-{device_name}",
            name=device_name,
            type=DeviceType.LIGHT if "brightness" in data else DeviceType.SWITCH,
            source=DeviceSource.MQTT,
            state=DeviceState(
                online=True,
                power=data.get("state") == "ON" if "state" in data else None,
                brightness=data.get("brightness"),
                extra=data,
            ),
        )
        self.on_update(device)

    def _on_tasmota_message(self, topic: str, payload: bytes) -> None:
        device_name = topic.split("/")[1]
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            return

        power = data.get("POWER")
        device = Device(
            id=f"tasmota-{device_name}",
            name=device_name,
            type=DeviceType.SWITCH,
            source=DeviceSource.MQTT,
            state=DeviceState(
                online=True,
                power=(power == "ON") if power is not None else None,
                extra=data,
            ),
        )
        self.on_update(device)

    def _on_esphome_message(self, topic: str, payload: bytes) -> None:
        # topic: esphome/<device>/<entity>/state
        parts = topic.split("/")
        device_name, entity = parts[1], parts[2]
        value = payload.decode(errors="ignore")

        device = Device(
            id=f"esphome-{device_name}-{entity}",
            name=f"{device_name} {entity}",
            type=DeviceType.SENSOR,
            source=DeviceSource.MQTT,
            state=DeviceState(online=True, extra={"value": value}),
        )
        self.on_update(device)

    def send_command(self, device: Device, power: bool | None = None) -> None:
        """Publica um comando de volta pro dispositivo MQTT correto."""
        if device.id.startswith("z2m-"):
            name = device.id.removeprefix("z2m-")
            topic = f"{self.base_topics.get('zigbee2mqtt', 'zigbee2mqtt')}/{name}/set"
            payload = json.dumps({"state": "ON" if power else "OFF"})
            self.bridge.publish(topic, payload)
        elif device.id.startswith("tasmota-"):
            name = device.id.removeprefix("tasmota-")
            topic = f"{self.base_topics.get('tasmota', 'tasmota')}/{name}/cmnd/POWER"
            self.bridge.publish(topic, "ON" if power else "OFF")
        else:
            logger.warning("Não sei como enviar comando para %s", device.id)
