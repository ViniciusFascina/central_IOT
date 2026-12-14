# Central IoT

App mobile + hub para centralizar e controlar os dispositivos IoT da rede
doméstica (Tuya, Philips Hue, e dispositivos MQTT como Tasmota/ESPHome/
Zigbee2MQTT), tudo em rede local, sem depender de nuvem.

## Estrutura

- `hub/` — backend Python (FastAPI + MQTT + integrações), roda 24/7
  (ex: Raspberry Pi). Veja `hub/README.md`.
- `app/` — app mobile Flutter (Android/iOS), fala apenas com o hub via
  REST/WebSocket. Veja `app/README.md`.

## Arquitetura

```
[Tuya / Hue / MQTT devices]
            │
            ▼
      hub/ (Python)  ←── única fonte de verdade, único ponto que fala
      FastAPI + MQTT      com os protocolos específicos de cada fabricante
            │
      REST + WebSocket
            │
            ▼
      app/ (Flutter)  ←── só conversa com o hub, nunca direto com os
                            dispositivos
```

## Próximos passos gerais

1. Instalar Mosquitto (broker MQTT) no Raspberry Pi (ou onde o hub for rodar)
2. Rodar o hub (`hub/README.md`) e confirmar que consegue enxergar seus
   dispositivos Tuya/Hue já existentes
3. Rodar o app apontando pro IP do hub e validar o fluxo ponta a ponta com
   pelo menos um dispositivo real
4. A partir daí: autenticação básica, tela de configurações, cores, e
   eventualmente automações (regras tipo "se X então Y")
