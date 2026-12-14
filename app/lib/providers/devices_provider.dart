import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../models/device.dart';
import '../services/hub_api_service.dart';
import '../services/websocket_service.dart';

final hubApiServiceProvider = Provider((ref) => HubApiService());
final webSocketServiceProvider = Provider((ref) => WebSocketService());

final devicesProvider =
    StateNotifierProvider<DevicesNotifier, AsyncValue<List<Device>>>((ref) {
  return DevicesNotifier(
    ref.read(hubApiServiceProvider),
    ref.read(webSocketServiceProvider),
  );
});

class DevicesNotifier extends StateNotifier<AsyncValue<List<Device>>> {
  final HubApiService _api;
  final WebSocketService _ws;

  DevicesNotifier(this._api, this._ws) : super(const AsyncValue.loading()) {
    _init();
  }

  Future<void> _init() async {
    try {
      final devices = await _api.fetchDevices();
      state = AsyncValue.data(devices);
    } catch (e, st) {
      state = AsyncValue.error(e, st);
    }

    _ws.connect();
    _ws.deviceUpdates.listen(_onDeviceUpdate);
  }

  void _onDeviceUpdate(Device updated) {
    final current = state.valueOrNull;
    if (current == null) return;

    final index = current.indexWhere((d) => d.id == updated.id);
    final newList = [...current];
    if (index >= 0) {
      newList[index] = updated;
    } else {
      newList.add(updated);
    }
    state = AsyncValue.data(newList);
  }

  Future<void> togglePower(Device device) async {
    final newPower = !(device.state.power ?? false);
    await _api.sendCommand(device.id, power: newPower);
    // o estado "de verdade" chega via WebSocket quando o dispositivo
    // confirmar a mudança — aqui não fazemos update otimista de propósito,
    // para o app sempre refletir o estado real do dispositivo.
  }

  @override
  void dispose() {
    _ws.dispose();
    super.dispose();
  }
}
