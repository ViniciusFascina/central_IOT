"""Integração com controladores de LED Magic Home / Zengge (flux_led).

Protocolo 100% local por natureza, sem conta na nuvem nem chave de
pareamento — só precisa do IP na rede. Descubra o IP com:

    flux_led -s

A biblioteca `flux_led` é síncrona (bloqueante), então — assim como na
integração Tuya — fazemos polling periódico a partir do loop principal
em vez de esperar push em tempo real.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from flux_led import WifiLedBulb

from ..models import Device, DeviceState, DeviceType, DeviceSource

logger = logging.getLogger("hub.integrations.magic_home")


@dataclass
class MagicHomeDeviceConfig:
    name: str
    ip: str
    # id opcional (MAC reportado pelo scan, ex: "C890A83ABD99") — só
    # usado como parte do id interno do dispositivo, não é obrigatório
    # para controle, já que falamos direto com o IP.
    id: str | None = None


class MagicHomeIntegration:
    def __init__(self, devices_config: list[MagicHomeDeviceConfig]):
        self.devices_config = devices_config
        self._bulbs: dict[str, WifiLedBulb] = {}

        self._ip_by_device_id: dict[str, str] = {}
        for cfg in devices_config:
            # WifiLedBulb já conecta e faz o refreshState inicial no __init__
            self._bulbs[cfg.ip] = WifiLedBulb(cfg.ip)
            self._ip_by_device_id[self._device_id(cfg)] = cfg.ip

    def _device_id(self, cfg: MagicHomeDeviceConfig) -> str:
        suffix = cfg.id or cfg.ip.replace(".", "-")
        return f"magichome-{suffix}"

    def ip_for_device_id(self, device_id: str) -> str | None:
        return self._ip_by_device_id.get(device_id)

    def poll_all(self) -> list[Device]:
        """Consulta o status atual de todos os controladores configurados."""
        devices = []
        for cfg in self.devices_config:
            bulb = self._bulbs[cfg.ip]
            try:
                bulb.refreshState()
                r, g, b = bulb.getRgb()
                device = Device(
                    id=self._device_id(cfg),
                    name=cfg.name,
                    type=DeviceType.LIGHT,
                    source=DeviceSource.MAGIC_HOME,
                    state=DeviceState(
                        online=True,
                        power=bulb.isOn(),
                        brightness=int(bulb.brightness / 255 * 100) if bulb.brightness is not None else None,
                        rgb=(r, g, b),
                        extra={"raw_state": bulb.raw_state},
                    ),
                )
            except Exception:
                logger.exception("Falha consultando controlador Magic Home %s", cfg.name)
                device = Device(
                    id=self._device_id(cfg),
                    name=cfg.name,
                    type=DeviceType.LIGHT,
                    source=DeviceSource.MAGIC_HOME,
                    state=DeviceState(online=False),
                )
            devices.append(device)
        return devices

    def set_power(self, ip: str, power: bool) -> None:
        bulb = self._bulbs.get(ip)
        if bulb is None:
            logger.warning("Controlador Magic Home %s não encontrado", ip)
            return
        bulb.turnOn() if power else bulb.turnOff()

    def set_rgb(self, ip: str, r: int, g: int, b: int) -> None:
        bulb = self._bulbs.get(ip)
        if bulb is None:
            logger.warning("Controlador Magic Home %s não encontrado", ip)
            return
        bulb.setRgb(r, g, b)

    def set_brightness(self, ip: str, brightness_pct: int) -> None:
        """brightness_pct: 0-100. Mantém a cor atual, só reaplica com brilho novo."""
        bulb = self._bulbs.get(ip)
        if bulb is None:
            logger.warning("Controlador Magic Home %s não encontrado", ip)
            return
        r, g, b = bulb.getRgb()
        brightness_255 = round(brightness_pct / 100 * 255)
        bulb.setRgb(r, g, b, brightness=brightness_255)
