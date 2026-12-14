"""Entrypoint do hub central.

Roda com: uvicorn app.main:app --host 0.0.0.0 --port 8000
(a partir da pasta hub/, com o ambiente virtual ativado)
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

import yaml
from fastapi import FastAPI

from .api import devices as devices_api
from .db import DeviceStore
from .models import Device, DeviceCommand
from .mqtt_client import MQTTBridge
from .integrations.mqtt_devices import MQTTDeviceIntegration
from .integrations.hue import HueIntegration
from .integrations.tuya import TuyaIntegration, TuyaDeviceConfig
from .integrations.magic_home import MagicHomeIntegration, MagicHomeDeviceConfig

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("hub")

CONFIG_PATH = "config.local.yaml"  # copie config.yaml -> config.local.yaml e preencha


def load_config() -> dict:
    try:
        with open(CONFIG_PATH) as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logger.warning(
            "%s não encontrado, usando config.yaml de exemplo (preencha os "
            "dados reais antes de usar em produção)", CONFIG_PATH
        )
        with open("config.yaml") as f:
            return yaml.safe_load(f)


config = load_config()
store = DeviceStore(config["database"]["path"])
devices_api.device_store = store

mqtt_bridge = MQTTBridge(
    host=config["mqtt"]["broker_host"],
    port=config["mqtt"]["broker_port"],
    username=config["mqtt"].get("username"),
    password=config["mqtt"].get("password"),
)

mqtt_integration = MQTTDeviceIntegration(
    bridge=mqtt_bridge,
    base_topics=config["mqtt"]["base_topics"],
    on_update=lambda device: _handle_device_update(device),
)

tuya_config = [TuyaDeviceConfig(**d) for d in config["tuya"]["devices"]]
tuya_integration = TuyaIntegration(tuya_config)

magic_home_config = [MagicHomeDeviceConfig(**d) for d in config.get("magic_home", {}).get("devices", [])]
magic_home_integration = MagicHomeIntegration(magic_home_config)

hue_integration = HueIntegration(
    bridge_ip=config["hue"]["bridge_ip"],
    app_key=config["hue"].get("app_key"),
    on_update=lambda device: _handle_device_update(device),
)

_main_loop: asyncio.AbstractEventLoop | None = None


def _handle_device_update(device: Device) -> None:
    """Chamado de threads diferentes (paho-mqtt roda em thread própria) —
    por isso agenda o broadcast de volta na main loop do asyncio."""
    store.upsert(device)
    if _main_loop is not None:
        asyncio.run_coroutine_threadsafe(
            devices_api.broadcast_device_update(device), _main_loop
        )


def _send_command(device: Device, command: DeviceCommand) -> None:
    if device.source.value == "hue":
        light_id = device.id.removeprefix("hue-")
        asyncio.run_coroutine_threadsafe(
            hue_integration.set_state(
                light_id, power=command.power, brightness=command.brightness
            ),
            _main_loop,
        )
    elif device.source.value == "tuya":
        device_id = device.id.removeprefix("tuya-")
        if command.power is not None:
            tuya_integration.set_power(device_id, command.power)
    elif device.source.value == "mqtt":
        mqtt_integration.send_command(device, power=command.power)
    elif device.source.value == "magic_home":
        ip = magic_home_integration.ip_for_device_id(device.id)
        if ip is None:
            logger.warning("IP não encontrado para %s", device.id)
            return
        if command.power is not None:
            magic_home_integration.set_power(ip, command.power)
        if command.rgb is not None:
            magic_home_integration.set_rgb(ip, *command.rgb)
        elif command.brightness is not None:
            magic_home_integration.set_brightness(ip, command.brightness)


devices_api.send_command_callback = _send_command


async def _polling_loop() -> None:
    """Consulta periodicamente as integrações que não têm push nativo
    (Tuya local e Magic Home), diferente de MQTT/Hue que empurram
    updates em tempo real via callback."""
    while True:
        for device in tuya_integration.poll_all():
            _handle_device_update(device)
        for device in magic_home_integration.poll_all():
            _handle_device_update(device)
        await asyncio.sleep(15)  # ajuste o intervalo conforme necessário


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _main_loop
    _main_loop = asyncio.get_event_loop()

    try:
        mqtt_bridge.connect()
        mqtt_integration.start()
    except Exception as e:
        logger.warning(
            "MQTT não conectado (%s) — normal se o Mosquitto ainda não "
            "estiver instalado/rodando. Dispositivos Tuya e Magic Home "
            "continuam funcionando normalmente.", e
        )

    try:
        await hue_integration.start()
    except RuntimeError as e:
        logger.warning("Hue não inicializada: %s", e)

    polling_task = asyncio.create_task(_polling_loop())

    yield

    polling_task.cancel()
    try:
        mqtt_bridge.disconnect()
    except Exception:
        pass


app = FastAPI(title="Central IoT Hub", lifespan=lifespan)
app.include_router(devices_api.router)
