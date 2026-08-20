import 'package:flutter/foundation.dart';
import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:health/health.dart';

class FirebaseService {
  static final FirebaseService _instance = FirebaseService._internal();

  factory FirebaseService() => _instance;

  FirebaseService._internal();

  final FirebaseFirestore _db = FirebaseFirestore.instance;

  // ============================================================
  // REAL-TIME SENSOR DATA
  // ============================================================

  Future<void> pushSensorData(
    String deviceId,
    String watchName,
    Map<String, dynamic> metrics,
  ) async {
    try {
      final Map<String, dynamic> payload = {
        'timestamp': FieldValue.serverTimestamp(),
        'device_id': deviceId,
        'watch_name': watchName,
      };

      // --------------------------------------------------------
      // Existing fields
      // --------------------------------------------------------

      _addIfPresent(
        payload,
        'heartRate',
        metrics['heartRate'],
      );

      _addIfPresent(
        payload,
        'stress',
        metrics['stress'],
      );

      _addIfPresent(
        payload,
        'activity',
        metrics['activity'],
      );

      // --------------------------------------------------------
      // New wearable health fields
      // --------------------------------------------------------

      _addIfPresent(
        payload,
        'spo2',
        metrics['spo2'],
      );

      _addIfPresent(
        payload,
        'systolicBP',
        metrics['systolicBP'],
      );

      _addIfPresent(
        payload,
        'diastolicBP',
        metrics['diastolicBP'],
      );

      _addIfPresent(
        payload,
        'hrv',
        metrics['hrv'],
      );

      _addIfPresent(
        payload,
        'sleepHours',
        metrics['sleepHours'],
      );

      _addIfPresent(
        payload,
        'calories',
        metrics['calories'],
      );

      // Calcium is kept as an optional future field.
      // It will only be stored when your app actually
      // receives a real calcium measurement.
      _addIfPresent(
        payload,
        'calcium',
        metrics['calcium'],
      );

      // --------------------------------------------------------
      // Store additional metrics if they exist
      // --------------------------------------------------------

      const Set<String> knownFields = {
        'heartRate',
        'stress',
        'activity',
        'spo2',
        'systolicBP',
        'diastolicBP',
        'hrv',
        'sleepHours',
        'calories',
        'calcium',
      };

      for (final entry in metrics.entries) {
        if (!knownFields.contains(entry.key) &&
            entry.value != null) {
          payload[entry.key] = entry.value;
        }
      }

      // --------------------------------------------------------
      // Save to Firebase
      // --------------------------------------------------------

      await _db
          .collection('users')
          .doc(deviceId)
          .collection('health_data')
          .add(payload);

      debugPrint('Data pushed to Firebase successfully.');
      debugPrint('Saved fields: ${payload.keys.toList()}');
    } catch (e) {
      debugPrint('Failed to push data to Firebase: $e');
    }
  }

  // ============================================================
  // HELPER FUNCTION
  // ============================================================

  void _addIfPresent(
    Map<String, dynamic> payload,
    String fieldName,
    dynamic value,
  ) {
    if (value != null) {
      payload[fieldName] = value;
    }
  }

  // ============================================================
  // HISTORICAL HEALTH DATA
  // ============================================================

  Future<void> pushHealthRecord(
    HealthDataPoint point,
    String deviceId,
    String watchName,
  ) async {
    try {
      await _db
          .collection('users')
          .doc(deviceId)
          .collection('health_data_historical')
          .add({
        'type': point.typeString,
        'value': point.value.toString(),
        'unit': point.unitString,
        'date_from': point.dateFrom.toIso8601String(),
        'date_to': point.dateTo.toIso8601String(),
        'source': point.sourceId,
        'watch_name': watchName,
        'timestamp': FieldValue.serverTimestamp(),
      });

      debugPrint('Historical health record saved successfully.');
    } catch (e) {
      debugPrint('Failed to push health record: $e');
      throw Exception('Firebase Error: $e');
    }
  }

  // ============================================================
  // RAW BLE DATA
  // ============================================================

  Future<void> pushRawBleDump(
    String deviceId,
    String watchName,
    String serviceUuid,
    String charUuid,
    String hexData,
  ) async {
    try {
      await _db.collection('raw_ble_dumps').add({
        'device_id': deviceId,
        'watch_name': watchName,
        'service_uuid': serviceUuid,
        'characteristic_uuid': charUuid,
        'hex_payload': hexData,
        'timestamp': FieldValue.serverTimestamp(),
      });

      debugPrint('Raw BLE data saved successfully.');
    } catch (e) {
      debugPrint('Failed to push raw BLE dump: $e');
    }
  }
}
