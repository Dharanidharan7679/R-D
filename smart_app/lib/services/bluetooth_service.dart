import 'package:flutter/foundation.dart';
import 'dart:async';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';

class AppBluetoothService {
  // Singleton pattern
  static final AppBluetoothService _instance = AppBluetoothService._internal();
  factory AppBluetoothService() => _instance;
  AppBluetoothService._internal();

  BluetoothDevice? connectedDevice;
  // StreamSubscription<List<ScanResult>>? _scanSubscription;

  // Stream for UI updates on scanned devices
  Stream<List<ScanResult>> get scanResults => FlutterBluePlus.scanResults;

  // Get already connected system devices (paired and active watches)
  Future<List<BluetoothDevice>> get systemDevices async {
    return await FlutterBluePlus.systemDevices(const []);
  }

  Future<void> startScan() async {
    // Check if Bluetooth is supported by hardware
    if (await FlutterBluePlus.isSupported == false) {
      debugPrint("Bluetooth not supported by this device");
      return;
    }

    // Turn on bluetooth if possible
    if (await FlutterBluePlus.adapterState.first == BluetoothAdapterState.off) {
      await FlutterBluePlus.turnOn();
    }

    await FlutterBluePlus.startScan(timeout: const Duration(seconds: 15));
  }

  Future<void> stopScan() async {
    await FlutterBluePlus.stopScan();
  }

  Future<void> connectToDevice(BluetoothDevice device) async {
    // Stop scanning before connecting to avoid Android BLE stack lockups
    await stopScan();
    
    try {
      debugPrint("Attempting to connect to ${device.remoteId}...");
      // Explicitly set autoConnect: false and a timeout
      await device.connect(
        license: License.nonprofit,
        timeout: const Duration(seconds: 15),
        autoConnect: false,
      );
      
      connectedDevice = device;
      debugPrint("Successfully connected to ${device.platformName}");
    } catch (e) {
      debugPrint("Failed to connect: $e");
      // Disconnect immediately on failure to clean up resources
      await device.disconnect();
      rethrow; // Rethrow to let the UI know connection failed
    }
  }

  Future<void> disconnect() async {
    if (connectedDevice != null) {
      await connectedDevice!.disconnect();
      connectedDevice = null;
    }
  }
}


