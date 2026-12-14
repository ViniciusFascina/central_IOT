"""Rotas HTTP/WebSocket expostas para o app Flutter.

O app nunca fala MQTT/Tuya/Hue diretamente — só conversa com esta API.
"""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException

from ..db import DeviceStore
from ..models import Device, DeviceCommand

router = APIRouter()

# injetados por main.py na inicialização
device_store: DeviceStore | None = None
connected_websockets: list[WebSocket] = []
# callback preenchido por main.py: recebe (device_id, DeviceCommand)
send_command_callback = None


@router.get("/devices", response_model=list[Device])
def list_devices():
    return device_store.all()


@router.get("/devices/{device_id}", response_model=Device)
def get_device(device_id: str):
    device = device_store.get(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Dispositivo não encontrado")
    return device


@router.post("/devices/{device_id}/command")
def send_command(device_id: str, command: DeviceCommand):
    device = device_store.get(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Dispositivo não encontrado")
    if send_command_callback is None:
        raise HTTPException(status_code=503, detail="Hub ainda inicializando")
    send_command_callback(device, command)
    return {"status": "ok"}


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Envia updates de estado em tempo real para o app (evita polling)."""
    await websocket.accept()
    connected_websockets.append(websocket)
    try:
        while True:
            # não esperamos nada do cliente, só mantemos a conexão viva
            await websocket.receive_text()
    except WebSocketDisconnect:
        connected_websockets.remove(websocket)


async def broadcast_device_update(device: Device) -> None:
    payload = device.model_dump_json()
    stale = []
    for ws in connected_websockets:
        try:
            await ws.send_text(payload)
        except Exception:
            stale.append(ws)
    for ws in stale:
        connected_websockets.remove(ws)
