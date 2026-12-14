# Hub Central IoT — Backend

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp config.yaml config.local.yaml
# edite config.local.yaml com seus dados reais (broker MQTT, bridge Hue, devices Tuya)
```

## Rodando

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Documentação interativa (Swagger) fica em `http://<ip-do-hub>:8000/docs`.

## Pendências conhecidas (próximos passos)

- [ ] Instalar e configurar o Mosquitto (broker MQTT) na mesma rede
- [ ] Rodar `tinytuya wizard` para extrair `device_id`/`local_key` de cada
      dispositivo Tuya e preencher em `config.local.yaml`
- [ ] Parear a Hue Bridge (apertar botão físico) e rodar
      `HueIntegration.create_app_key()` uma vez para gerar o `app_key`
- [ ] Completar o parsing de payload em `integrations/mqtt_devices.py`
      conforme os dispositivos reais forem sendo testados (Tasmota/ESPHome
      têm variações entre firmwares/versões)
- [ ] Adicionar autenticação simples na API (nem que seja um token fixo,
      já que é só rede local — mas evita que qualquer coisa na rede
      controle os dispositivos)
