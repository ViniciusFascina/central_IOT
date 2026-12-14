import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../models/device.dart';
import '../providers/devices_provider.dart';
import 'device_detail_screen.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final devicesAsync = ref.watch(devicesProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Meus Dispositivos')),
      body: devicesAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (err, _) => Center(
          child: Text('Não foi possível conectar ao hub.\n$err',
              textAlign: TextAlign.center),
        ),
        data: (devices) {
          if (devices.isEmpty) {
            return const Center(child: Text('Nenhum dispositivo encontrado.'));
          }
          return ListView.builder(
            itemCount: devices.length,
            itemBuilder: (context, index) {
              final device = devices[index];
              return _DeviceTile(device: device);
            },
          );
        },
      ),
    );
  }
}

class _DeviceTile extends ConsumerWidget {
  final Device device;
  const _DeviceTile({required this.device});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final isOn = device.state.power ?? false;

    return ListTile(
      leading: Icon(
        device.type == DeviceType.light ? Icons.lightbulb : Icons.power,
        color: device.state.online
            ? (isOn ? Colors.amber : Colors.grey)
            : Colors.red.shade200,
      ),
      title: Text(device.name),
      subtitle: Text(device.state.online ? device.source.name : 'offline'),
      trailing: Switch(
        value: isOn,
        onChanged: device.state.online
            ? (_) => ref.read(devicesProvider.notifier).togglePower(device)
            : null,
      ),
      onTap: () {
        Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => DeviceDetailScreen(device: device)),
        );
      },
    );
  }
}
