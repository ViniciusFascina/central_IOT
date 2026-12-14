import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'screens/home_screen.dart';

void main() {
  runApp(const ProviderScope(child: CentralIotApp()));
}

class CentralIotApp extends StatelessWidget {
  const CentralIotApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Central IoT',
      theme: ThemeData(
        colorSchemeSeed: Colors.teal,
        useMaterial3: true,
      ),
      home: const HomeScreen(),
    );
  }
}
