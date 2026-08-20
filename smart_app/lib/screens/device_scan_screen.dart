// ignore_for_file: use_build_context_synchronously
import 'package:flutter/material.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';
import 'package:smart_app/services/bluetooth_service.dart';
import 'package:smart_app/screens/dashboard_screen.dart';
import 'package:smart_app/services/ble_peripheral_service.dart';

class DeviceScanScreen extends StatefulWidget {
  const DeviceScanScreen({super.key});

  @override
  State<DeviceScanScreen> createState() => _DeviceScanScreenState();
}

class _DeviceScanScreenState extends State<DeviceScanScreen> {
  final AppBluetoothService _bluetoothService = AppBluetoothService();
  final BlePeripheralService _blePeripheralService = BlePeripheralService();
  List<BluetoothDevice> _systemDevices = [];
  bool _isBroadcasting = false;

  @override
  void initState() {
    super.initState();
    _loadSystemDevices();
  }

  Future<void> _loadSystemDevices() async {
    final devices = await _bluetoothService.systemDevices;
    if (mounted) {
      setState(() {
        _systemDevices = devices;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0F172A), // Deep futuristic dark background
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        centerTitle: true,
        title: const Text(
          'Radar Scan',
          style: TextStyle(
            color: Colors.white,
            fontWeight: FontWeight.bold,
            letterSpacing: 1.5,
          ),
        ),
        actions: [
          IconButton(
            icon: Icon(
              _isBroadcasting ? Icons.cell_tower : Icons.cell_tower_outlined,
              color: _isBroadcasting ? Colors.cyanAccent : Colors.grey.shade600,
            ),
            tooltip: _isBroadcasting ? 'Stop Broadcasting' : 'Broadcast as Watch',
            onPressed: () async {
              if (_isBroadcasting) {
                await _blePeripheralService.stopAdvertising();
              } else {
                await _blePeripheralService.startAdvertising(deviceName: "My_SmartWatch");
              }
              setState(() {
                _isBroadcasting = _blePeripheralService.isAdvertising;
              });
              if (!context.mounted) return;
              ScaffoldMessenger.of(context).showSnackBar(
                SnackBar(
                  content: Text(_isBroadcasting ? 'Broadcasting as "My_SmartWatch"' : 'Broadcast Stopped'),
                  backgroundColor: _isBroadcasting ? Colors.cyan.shade800 : Colors.grey.shade800,
                  behavior: SnackBarBehavior.floating,
                ),
              );
            },
          )
        ],
      ),
      body: SafeArea(
        child: Column(
          children: [
            const SizedBox(height: 10),
            // Radar Animation Placeholder / Title
            Container(
              padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 16),
              child: Column(
                children: [
                  Icon(Icons.radar, size: 80, color: Colors.cyanAccent.withValues(alpha: 0.2)),
                  const SizedBox(height: 16),
                  Text(
                    'Searching for Wearables...',
                    style: TextStyle(color: Colors.cyanAccent.shade100, fontSize: 16, fontWeight: FontWeight.w500),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 10),

            // Already Connected
            if (_systemDevices.isNotEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
                child: Row(
                  children: [
                    const Icon(Icons.link, color: Colors.greenAccent, size: 20),
                    const SizedBox(width: 8),
                    Text(
                      'Paired Devices (${_systemDevices.length})',
                      style: const TextStyle(fontWeight: FontWeight.bold, color: Colors.greenAccent, fontSize: 16),
                    ),
                  ],
                ),
              ),
            if (_systemDevices.isNotEmpty)
              ListView.builder(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: _systemDevices.length,
                itemBuilder: (context, index) {
                  final device = _systemDevices[index];
                  final String deviceName = device.advName.isNotEmpty ? device.advName : (device.platformName.isNotEmpty ? device.platformName : 'Unknown Device');
                  return _buildDeviceCard(
                    deviceName: deviceName,
                    deviceId: device.remoteId.toString(),
                    iconColor: Colors.greenAccent,
                    onTap: () => _connectAndNavigate(device),
                  );
                },
              ),

            // Scanned Devices
            const Padding(
              padding: EdgeInsets.symmetric(horizontal: 20, vertical: 16),
              child: Row(
                children: [
                  Icon(Icons.bluetooth_searching, color: Colors.white70, size: 20),
                  SizedBox(width: 8),
                  Text(
                    'Available Devices',
                    style: TextStyle(fontWeight: FontWeight.bold, color: Colors.white70, fontSize: 16),
                  ),
                ],
              ),
            ),
            Expanded(
              child: StreamBuilder<List<ScanResult>>(
                stream: _bluetoothService.scanResults,
                builder: (context, snapshot) {
                  if (snapshot.hasData && snapshot.data!.isNotEmpty) {
                    return ListView.builder(
                      itemCount: snapshot.data!.length,
                      itemBuilder: (context, index) {
                        final result = snapshot.data![index];
                        final deviceName = result.device.advName.isNotEmpty ? result.device.advName : (result.device.platformName.isNotEmpty ? result.device.platformName : (result.advertisementData.advName.isNotEmpty ? result.advertisementData.advName : 'Unknown Device'));
                        return _buildDeviceCard(
                          deviceName: deviceName,
                          deviceId: result.device.remoteId.toString(),
                          iconColor: Colors.cyanAccent,
                          onTap: () => _connectAndNavigate(result.device),
                        );
                      },
                    );
                  } else {
                    return Center(
                      child: Text(
                        'No devices found yet.\nPress Scan below.',
                        textAlign: TextAlign.center,
                        style: TextStyle(color: Colors.grey.shade500, fontSize: 14),
                      ),
                    );
                  }
                },
              ),
            ),

            // Scan Button
            Padding(
              padding: const EdgeInsets.all(24.0),
              child: Container(
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(30),
                  boxShadow: [
                    BoxShadow(
                      color: Colors.cyanAccent.withValues(alpha: 0.2),
                      blurRadius: 20,
                      offset: const Offset(0, 5),
                    )
                  ],
                ),
                child: ElevatedButton.icon(
                  onPressed: () {
                    _bluetoothService.startScan();
                  },
                  icon: const Icon(Icons.search, color: Color(0xFF0F172A)),
                  label: const Text(
                    'START SCAN',
                    style: TextStyle(color: Color(0xFF0F172A), fontWeight: FontWeight.bold, letterSpacing: 1.2),
                  ),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.cyanAccent,
                    minimumSize: const Size(double.infinity, 56),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(30),
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDeviceCard({required String deviceName, required String deviceId, required Color iconColor, required VoidCallback onTap}) {
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.2),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.white.withValues(alpha: 0.2)),
      ),
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
        leading: Container(
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            color: iconColor.withValues(alpha: 0.2),
            shape: BoxShape.circle,
          ),
          child: Icon(Icons.watch_outlined, color: iconColor),
        ),
        title: Text(
          deviceName,
          style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
        ),
        subtitle: Text(
          deviceId,
          style: TextStyle(color: Colors.white.withValues(alpha: 0.2), fontSize: 12),
        ),
        trailing: Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
          decoration: BoxDecoration(
            color: iconColor.withValues(alpha: 0.2),
            borderRadius: BorderRadius.circular(20),
          ),
          child: Text(
            'Connect',
            style: TextStyle(color: iconColor, fontWeight: FontWeight.bold, fontSize: 12),
          ),
        ),
        onTap: onTap,
      ),
    );
  }

  Future<void> _connectAndNavigate(BluetoothDevice device) async {
    try {
      // Show loading indicator in a dialog
      showDialog(
        context: context,
        barrierDismissible: false,
        builder: (context) => const Center(child: CircularProgressIndicator()),
      );

      await _bluetoothService.connectToDevice(device);
      
      if (!context.mounted) return;
      
      Navigator.pop(context); // Close loading dialog
      Navigator.of(context).push(
        MaterialPageRoute(
          builder: (context) => DashboardScreen(device: device),
        ),
      );
    } catch (e) {
      if (!context.mounted) return;
      
      Navigator.pop(context); // Close loading dialog
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Failed to connect: $e')),
      );
    }
  }
}





