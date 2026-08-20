import 'package:cloud_firestore/cloud_firestore.dart';

class AIPredictionService {
  final FirebaseFirestore _firestore =
      FirebaseFirestore.instance;

  // ============================================================
  // GET LATEST AI PREDICTION
  // ============================================================

  Future<Map<String, dynamic>?> getLatestPrediction(
    String deviceId,
  ) async {
    try {
      final snapshot = await _firestore
          .collection('users')
          .doc(deviceId)
          .collection('ai_predictions')
          .orderBy('timestamp', descending: true)
          .limit(1)
          .get();

      if (snapshot.docs.isEmpty) {
        return null;
      }

      return snapshot.docs.first.data();
    } catch (e) {
      print('Error reading AI prediction: $e');
      return null;
    }
  }

  // ============================================================
  // GET CURRENT / LATEST HEALTH DATA
  // ============================================================

  Future<Map<String, dynamic>?> getLatestHealthData(
    String deviceId,
  ) async {
    try {
      final snapshot = await _firestore
          .collection('users')
          .doc(deviceId)
          .collection('health_data')
          .orderBy('timestamp', descending: true)
          .limit(1)
          .get();

      if (snapshot.docs.isEmpty) {
        return null;
      }

      return snapshot.docs.first.data();
    } catch (e) {
      print('Error reading current health data: $e');
      return null;
    }
  }
}