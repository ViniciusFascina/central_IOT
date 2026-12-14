"""Integração com dispositivos Tuya via modo LOCAL (sem depender da nuvem Tuya).

Requer que cada dispositivo já tenha sido "extraído" com o wizard do
tinytuya (comando `tinytuya wizard` no terminal, usando suas credenciais
de developer da Tuya IoT Platform) para obter device_id + local_key.
Depois disso o controle é 100% local, via rede.

Nem todo dispositivo Tuya suporta modo local (a maioria dos
plugues/lâmpadas suporta; alguns sensores dependem só da nuvem) —
vale confirmar dispositivo por dispositivo.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import tinytuya

from ..models import Device, DeviceState, DeviceType, DeviceSource

logger = logging.getLogger("hub.integrations.tuya")


@dataclass
class TuyaDeviceConfig:
    name: str
    device_id: str
    local_key: str
    ip: str
    version: str = "3.4"


class TuyaIntegration:
    def __init__(self, devices_config: list[TuyaDeviceConfig]):
        self.devices_config = devices_config
        self._clients: dict[str, tinytuya.OutletDevice] = {}

        for cfg in devices_config:
            client = tinytuya.OutletDevice(cfg.device_id, cfg.ip, cfg.local_key)
            client.set_version(float(cfg.version))
            self._clients[cfg.device_id] = client

    def poll_all(self) -> list[Device]:
        """Consulta o status atual de todos os dispositivos Tuya configurados.

        Tuya local não tem push nativo confiável como MQTT, então aqui
        fazemos polling periódico (chamar isso a cada N segundos a partir
        do loop principal, ex: com um scheduler simples ou APScheduler).
        """
        devices = []
        for cfg in self.devices_config:
            client = self._clients[cfg.device_id]
            try:
                status = client.status()
                dps = status.get("dps", {})
                device = Device(
                    id=f"tuya-{cfg.device_id}",
                    name=cfg.name,
                    type=DeviceType.SWITCH,
                    source=DeviceSource.TUYA,
                    state=DeviceState(
                        online=True,
                        power=dps.get("1"),  # DP 1 é on/off na maioria dos plugues
                        extra=dps,
                    ),
                )
            except Exception:
                logger.exception("Falha consultando dispositivo Tuya %s", cfg.name)
                device = Device(
                    id=f"tuya-{cfg.device_id}",
                    name=cfg.name,
                    type=DeviceType.SWITCH,
                    source=DeviceSource.TUYA,
                    state=DeviceState(online=False),
                )
            devices.append(device)
        return devices

    def set_power(self, device_id: str, power: bool) -> None:
        client = self._clients.get(device_id)
        if client is None:
            logger.warning("Dispositivo Tuya %s não encontrado", device_id)
            return
        client.set_status(power, switch=1)
