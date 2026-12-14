import 'dart:async';
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';
import '../models/device.dart';

/// Mantém uma conexão WebSocket aberta com o hub para receber updates
/// de estado em tempo real (evita ter que ficar dando polling na REST API).
class WebSocketService {
  final String wsUrl;
  WebSocketChannel? _channel;
  final _controller = StreamController<Device>.broadcast();

  WebSocketService({String wsUrl = 'ws://192.168.1.10:8000/ws'})
      : wsUrl = wsUrl;

  Stream<Device> get deviceUpdates => _controller.stream;

  void connect() {
    _channel = WebSocketChannel.connect(Uri.parse(wsUrl));
    _channel!.stream.listen(
      (message) {
        final json = jsonDecode(message);
        _controller.add(Device.fromJson(json));
      },
      onError: (_) => _scheduleReconnect(),
      onDone: _scheduleReconnect,
    );
  }

  void _scheduleReconnect() {
    Future.delayed(const Duration(seconds: 5), connect);
  }

  void dispose() {
    _channel?.sink.close();
    _controller.close();
  }
}
