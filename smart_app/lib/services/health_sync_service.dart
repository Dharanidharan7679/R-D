import 'package:flutter/foundation.dart';
import 'package:health/health.dart';
import 'package:smart_app/services/firebase_service.dart';

class HealthSyncService {
  final Health _health = Health();
  final FirebaseService _firebaseService = FirebaseService();

  // Define the types of data we want to fetch
  final List<HealthDataType> _dataTypes = [
    HealthDataType.HEART_RATE,
    HealthDataType.STEPS,
    HealthDataType.BLOOD_OXYGEN, // SpO2
    HealthDataType.SLEEP_ASLEEP,
    HealthDataType.BLOOD_PRESSURE_SYSTOLIC,
    HealthDataType.BLOOD_PRESSURE_DIASTOLIC,
    HealthDataType.ACTIVE_ENERGY_BURNED,
    HealthDataType.DISTANCE_DELTA,
    HealthDataType.WEIGHT,
    HealthDataType.HEIGHT,
    HealthDataType.BODY_FAT_PERCENTAGE,
    HealthDataType.BODY_TEMPERATURE,
    HealthDataType.RESTING_HEART_RATE,
    HealthDataType.FLIGHTS_CLIMBED,
    HealthDataType.WATER,
    HealthDataType.BASAL_ENERGY_BURNED,
  ];

  Future<bool> authorize() async {
    // Check if we have permissions
    bool? hasPermissions = await _health.hasPermissions(_dataTypes);
    
    if (hasPermissions != true) {
      // Request permissions
      bool authorized = await _health.requestAuthorization(_dataTypes);
      return authorized;
    }
    return true;
  }

  Future<Map<String, dynamic>> syncHistoricalData(String deviceId, String watchName) async {
    bool authorized = await authorize();
    if (!authorized) {
      debugPrint("Health API Authorization failed or denied.");
      return {};
    }

    // Fetch data from the last 24 hours
    final now = DateTime.now();
    final yesterday = now.subtract(const Duration(hours: 24));
    
    Map<String, dynamic> aggregatedData = {
      'steps': 0,
      'heartRate': '--',
      'spo2': '--',
      'sleep': '--',
      'calories': '--',
      'distance': '--',
      'bloodPressure': '--',
      'error': null,
      'successMessage': null,
    };

    try {
      // Fetch health data
      List<HealthDataPoint> healthData = await _health.getHealthDataFromTypes(
        types: _dataTypes,
        startTime: yesterday,
        endTime: now,
      );

      debugPrint("Successfully fetched ${healthData.length} historical records.");

      if (healthData.isEmpty) {
        aggregatedData['error'] = "No historical data found in Google Fit! Make sure your watch is synced to Fit.";
        return aggregatedData;
      }

      int totalSteps = 0;
      int latestHr = 0;
      double latestSpo2 = 0.0;
      int totalSleepMinutes = 0;
      double totalCalories = 0.0;
      double totalDistance = 0.0;
      int latestSystolic = 0;
      int latestDiastolic = 0;

      // We collect all the futures to await them properly
      List<Future<void>> pushTasks = [];

      for (var point in healthData) {
        // Queue the push task
        pushTasks.add(_firebaseService.pushHealthRecord(point, deviceId, watchName));
        
        if (point.type == HealthDataType.STEPS) {
          totalSteps += (point.value as NumericHealthValue).numericValue.toInt();
        } else if (point.type == HealthDataType.HEART_RATE) {
          latestHr = (point.value as NumericHealthValue).numericValue.toInt();
        } else if (point.type == HealthDataType.BLOOD_OXYGEN) {
          latestSpo2 = (point.value as NumericHealthValue).numericValue.toDouble() * 100.0;
        } else if (point.type == HealthDataType.SLEEP_ASLEEP) {
          totalSleepMinutes += (point.value as NumericHealthValue).numericValue.toInt();
        } else if (point.type == HealthDataType.ACTIVE_ENERGY_BURNED) {
          totalCalories += (point.value as NumericHealthValue).numericValue.toDouble();
        } else if (point.type == HealthDataType.DISTANCE_DELTA) {
          totalDistance += (point.value as NumericHealthValue).numericValue.toDouble();
        } else if (point.type == HealthDataType.BLOOD_PRESSURE_SYSTOLIC) {
          latestSystolic = (point.value as NumericHealthValue).numericValue.toInt();
        } else if (point.type == HealthDataType.BLOOD_PRESSURE_DIASTOLIC) {
          latestDiastolic = (point.value as NumericHealthValue).numericValue.toInt();
        }
      }

      // Wait for all Firebase pushes to complete
      await Future.wait(pushTasks);

      aggregatedData['steps'] = totalSteps;
      if (latestHr > 0) aggregatedData['heartRate'] = latestHr.toString();
      if (latestSpo2 > 0) aggregatedData['spo2'] = "${latestSpo2.toStringAsFixed(1)}%";
      if (totalSleepMinutes > 0) {
        int hours = totalSleepMinutes ~/ 60;
        int mins = totalSleepMinutes % 60;
        aggregatedData['sleep'] = "${hours}h ${mins}m";
      }
      if (totalCalories > 0) aggregatedData['calories'] = "${totalCalories.toInt()} kcal";
      if (totalDistance > 0) aggregatedData['distance'] = "${(totalDistance / 1000).toStringAsFixed(2)} km";
      if (latestSystolic > 0 && latestDiastolic > 0) {
        aggregatedData['bloodPressure'] = "$latestSystolic/$latestDiastolic";
      }
      
      aggregatedData['successMessage'] = "Successfully synced ${healthData.length} records to Firebase!";

    } catch (e) {
      debugPrint("Error fetching/pushing health data: $e");
      aggregatedData['error'] = "Firebase or Health error: $e";
    }
    
    return aggregatedData;
  }
}

