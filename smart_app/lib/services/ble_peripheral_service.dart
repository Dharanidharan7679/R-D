import 'package:flutter_ble_peripheral/flutter_ble_peripheral.dart';
import 'package:flutter/foundation.dart';

class BlePeripheralService {
  final FlutterBlePeripheral _blePeripheral = FlutterBlePeripheral();
  bool _isAdvertising = false;

  bool get isAdvertising => _isAdvertising;

  Future<void> startAdvertising({String deviceName = "My_SmartWatch"}) async {
    if (_isAdvertising) return;

    try {
      final AdvertiseData advertiseData = AdvertiseData(
        includeDeviceName: true,
      );

      final AdvertiseSettings advertiseSettings = AdvertiseSettings(
        advertiseMode: AdvertiseMode.advertiseModeBalanced,
        txPowerLevel: AdvertiseTxPower.advertiseTxPowerMedium,
        connectable: true,
      );

      await _blePeripheral.start(
        advertiseData: advertiseData,
        advertiseSettings: advertiseSettings,
      );
      
      _isAdvertising = true;
      debugPrint("Started advertising as BLE Peripheral");
    } catch (e) {
      debugPrint("Failed to start advertising: $e");
    }
  }

  Future<void> stopAdvertising() async {
    if (!_isAdvertising) return;

    try {
      await _blePeripheral.stop();
      _isAdvertising = false;
      debugPrint("Stopped advertising as BLE Peripheral");
    } catch (e) {
      debugPrint("Failed to stop advertising: $e");
    }
  }
}

