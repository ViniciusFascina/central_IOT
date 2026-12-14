import 'package:dio/dio.dart';
import '../models/device.dart';

/// Fala com a API REST do hub. Troque [baseUrl] pelo IP do hub na sua
/// rede local (ex: Raspberry Pi), ou torne configurável na tela de
/// ajustes do app.
class HubApiService {
  final Dio _dio;

  HubApiService({String baseUrl = 'http://192.168.1.10:8000'})
      : _dio = Dio(BaseOptions(baseUrl: baseUrl));

  Future<List<Device>> fetchDevices() async {
    final response = await _dio.get('/devices');
    return (response.data as List)
        .map((json) => Device.fromJson(json))
        .toList();
  }

  Future<void> sendCommand(String deviceId,
      {bool? power, int? brightness, int? colorTemp}) async {
    await _dio.post('/devices/$deviceId/command', data: {
      if (power != null) 'power': power,
      if (brightness != null) 'brightness': brightness,
      if (colorTemp != null) 'color_temp': colorTemp,
    });
  }
}
