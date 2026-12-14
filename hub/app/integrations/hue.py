"""Integração com a Philips Hue Bridge (API local, sem depender da nuvem).

Usa aiohue (assíncrono). Na primeira execução, se `app_key` não estiver
configurado, é necessário rodar o pareamento apertando o botão físico
da bridge e chamando `create_app_key()` uma vez, salvando o resultado
no config.yaml.
"""

from __future__ import annotations

import logging
from typing import Callable

from aiohue import HueBridgeV2

from ..models import Device, DeviceState, DeviceType, DeviceSource

logger = logging.getLogger("hub.integrations.hue")


class HueIntegration:
    def __init__(self, bridge_ip: str, app_key: str | None,
                 on_update: Callable[[Device], None]):
        self.bridge_ip = bridge_ip
        self.app_key = app_key
        self.on_update = on_update
        self.bridge: HueBridgeV2 | None = None

    @staticmethod
    async def create_app_key(bridge_ip: str) -> str:
        """Rodar uma vez, com o botão físico da bridge pressionado nos
        últimos 30s, para gerar o app_key e colocar no config.yaml."""
        async with HueBridgeV2(bridge_ip, "") as bridge:
            return await bridge.create_user("central_iot_hub")

    async def start(self) -> None:
        if not self.app_key:
            raise RuntimeError(
                "hue.app_key não configurado. Rode HueIntegration.create_app_key() "
                "uma vez com o botão da bridge pressionado."
            )
        self.bridge = HueBridgeV2(self.bridge_ip, self.app_key)
        await self.bridge.initialize()

        for light in self.bridge.lights:
            self._emit_light(light)

        # Assina eventos em tempo real (server-sent events da bridge)
        self.bridge.subscribe(self._on_bridge_event)

    def _emit_light(self, light) -> None:
        device = Device(
            id=f"hue-{light.id}",
            name=light.metadata.name,
            type=DeviceType.LIGHT,
            source=DeviceSource.HUE,
            state=DeviceState(
                online=True,
                power=light.on.on,
                brightness=int(light.dimming.brightness) if light.dimming else None,
            ),
        )
        self.on_update(device)

    def _on_bridge_event(self, event_type, item) -> None:
        if hasattr(item, "on"):
            self._emit_light(item)

    async def set_state(self, light_id: str, power: bool | None = None,
                         brightness: int | None = None) -> None:
        if self.bridge is None:
            return
        controller = self.bridge.lights
        if power is not None:
            await controller.set_state(id=light_id, on=power)
        if brightness is not None:
            await controller.set_state(id=light_id, brightness=brightness)
