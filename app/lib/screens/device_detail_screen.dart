import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../models/device.dart';
import '../providers/devices_provider.dart';

class DeviceDetailScreen extends ConsumerWidget {
  final Device device;
  const DeviceDetailScreen({super.key, required this.device});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final api = ref.read(hubApiServiceProvider);

    return Scaffold(
      appBar: AppBar(title: Text(device.name)),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Fonte: ${device.source.name}'),
            const SizedBox(height: 8),
            Text('Status: ${device.state.online ? "online" : "offline"}'),
            const SizedBox(height: 24),
            if (device.type == DeviceType.light) ...[
              const Text('Brilho'),
              Slider(
                value: (device.state.brightness ?? 0).toDouble(),
                min: 0,
                max: 100,
                divisions: 20,
                label: '${device.state.brightness ?? 0}%',
                onChanged: device.state.online
                    ? (value) {
                        api.sendCommand(device.id, brightness: value.toInt());
                      }
                    : null,
              ),
            ],
          ],
        ),
      ),
    );
  }
}
