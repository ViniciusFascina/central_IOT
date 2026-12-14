enum DeviceType { light, switchType, sensor }

enum DeviceSource { hue, tuya, mqtt }

class DeviceState {
  final bool online;
  final bool? power;
  final int? brightness;
  final int? colorTemp;

  DeviceState({
    required this.online,
    this.power,
    this.brightness,
    this.colorTemp,
  });

  factory DeviceState.fromJson(Map<String, dynamic> json) {
    return DeviceState(
      online: json['online'] ?? true,
      power: json['power'],
      brightness: json['brightness'],
      colorTemp: json['color_temp'],
    );
  }
}

class Device {
  final String id;
  final String name;
  final DeviceType type;
  final DeviceSource source;
  final DeviceState state;

  Device({
    required this.id,
    required this.name,
    required this.type,
    required this.source,
    required this.state,
  });

  factory Device.fromJson(Map<String, dynamic> json) {
    return Device(
      id: json['id'],
      name: json['name'],
      type: _typeFromString(json['type']),
      source: _sourceFromString(json['source']),
      state: DeviceState.fromJson(json['state']),
    );
  }

  Device copyWith({DeviceState? state}) {
    return Device(
      id: id,
      name: name,
      type: type,
      source: source,
      state: state ?? this.state,
    );
  }

  static DeviceType _typeFromString(String value) {
    switch (value) {
      case 'light':
        return DeviceType.light;
      case 'switch':
        return DeviceType.switchType;
      default:
        return DeviceType.sensor;
    }
  }

  static DeviceSource _sourceFromString(String value) {
    switch (value) {
      case 'hue':
        return DeviceSource.hue;
      case 'tuya':
        return DeviceSource.tuya;
      default:
        return DeviceSource.mqtt;
    }
  }
}
