"""Cliente MQTT do hub.

Responsável por:
- conectar no broker (Mosquitto);
- assinar os tópicos de zigbee2mqtt/tasmota/esphome;
- traduzir mensagens recebidas em atualizações de `Device` (via callback);
- publicar comandos vindos da API para os dispositivos.

Mantido simples de propósito: cada integração MQTT específica (zigbee2mqtt,
tasmota, esphome) fica em app/integrations/mqtt_devices.py, este arquivo só
cuida da conexão/roteamento genérico.
"""

from __future__ import annotations

import logging
from typing import Callable

import paho.mqtt.client as mqtt

logger = logging.getLogger("hub.mqtt")

# Assinatura do callback chamado sempre que uma mensagem chega em um tópico assinado
OnMessageCallback = Callable[[str, bytes], None]


class MQTTBridge:
    def __init__(self, host: str, port: int = 1883, username: str | None = None,
                 password: str | None = None):
        self.host = host
        self.port = port
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        if username:
            self.client.username_pw_set(username, password)

        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self._subscriptions: dict[str, OnMessageCallback] = {}

    def connect(self) -> None:
        logger.info("Conectando ao broker MQTT em %s:%s", self.host, self.port)
        self.client.connect(self.host, self.port, keepalive=60)
        self.client.loop_start()

    def disconnect(self) -> None:
        self.client.loop_stop()
        self.client.disconnect()

    def subscribe(self, topic_filter: str, callback: OnMessageCallback) -> None:
        """Assina um tópico (aceita wildcards + e #) e associa um callback."""
        self._subscriptions[topic_filter] = callback
        self.client.subscribe(topic_filter)

    def publish(self, topic: str, payload: str, qos: int = 0, retain: bool = False) -> None:
        self.client.publish(topic, payload, qos=qos, retain=retain)

    # --- callbacks internos do paho-mqtt ---

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        logger.info("MQTT conectado (reason_code=%s)", reason_code)
        for topic_filter in self._subscriptions:
            client.subscribe(topic_filter)

    def _on_message(self, client, userdata, msg):
        for topic_filter, callback in self._subscriptions.items():
            if mqtt.topic_matches_sub(topic_filter, msg.topic):
                try:
                    callback(msg.topic, msg.payload)
                except Exception:
                    logger.exception("Erro processando mensagem de %s", msg.topic)
