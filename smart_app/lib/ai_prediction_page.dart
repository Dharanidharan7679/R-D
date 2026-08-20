import 'package:flutter/material.dart';
import 'package:cloud_firestore/cloud_firestore.dart';

class AIPredictionPage extends StatelessWidget {
  final String deviceId;

  const AIPredictionPage({
    super.key,
    required this.deviceId,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0F172A),

      appBar: AppBar(
        title: const Text(
          'AI Stress Analysis',
          style: TextStyle(
            color: Colors.white,
            fontWeight: FontWeight.bold,
          ),
        ),
        backgroundColor: Colors.transparent,
        iconTheme: const IconThemeData(
          color: Colors.white,
        ),
      ),

      body: StreamBuilder<QuerySnapshot<Map<String, dynamic>>>(
        stream: FirebaseFirestore.instance
            .collection('users')
            .doc(deviceId)
            .collection('ai_predictions')
            .orderBy(
              'timestamp',
              descending: true,
            )
            .limit(1)
            .snapshots(),

        builder: (context, snapshot) {

          // ----------------------------------------------------
          // LOADING
          // ----------------------------------------------------

          if (snapshot.connectionState ==
              ConnectionState.waiting) {

            return const Center(
              child: CircularProgressIndicator(
                color: Colors.cyanAccent,
              ),
            );
          }

          // ----------------------------------------------------
          // ERROR
          // ----------------------------------------------------

          if (snapshot.hasError) {

            return Center(
              child: Padding(
                padding: const EdgeInsets.all(20),

                child: Text(
                  'Firebase Error:\n\n${snapshot.error}',
                  textAlign: TextAlign.center,

                  style: const TextStyle(
                    color: Colors.redAccent,
                    fontSize: 16,
                  ),
                ),
              ),
            );
          }

          // ----------------------------------------------------
          // NO DATA
          // ----------------------------------------------------

          if (!snapshot.hasData ||
              snapshot.data!.docs.isEmpty) {

            return const Center(
              child: Text(
                'No AI prediction found in Firebase.',
                textAlign: TextAlign.center,

                style: TextStyle(
                  color: Colors.white,
                  fontSize: 18,
                ),
              ),
            );
          }

          // ----------------------------------------------------
          // GET LATEST DOCUMENT
          // ----------------------------------------------------

          final document =
              snapshot.data!.docs.first;

          final data = document.data();

          // ----------------------------------------------------
          // READ VALUES
          // ----------------------------------------------------

          final double stress =
              (data['predicted_stress'] as num?)
                      ?.toDouble() ??
                  0.0;

          final String level =
              data['stress_level']?.toString() ??
                  'Unknown';

          final double heartRate =
              (data['heart_rate'] as num?)
                      ?.toDouble() ??
                  0.0;

          final double systolicBP =
              (data['systolic_bp'] as num?)
                      ?.toDouble() ??
                  0.0;

          final double diastolicBP =
              (data['diastolic_bp'] as num?)
                      ?.toDouble() ??
                  0.0;

          final double activity =
              (data['activity_steps'] as num?)
                      ?.toDouble() ??
                  0.0;

          final double calories =
              (data['calories'] as num?)
                      ?.toDouble() ??
                  0.0;

          final List<dynamic> topFeatures =
              data['top_contributing_features']
                      is List
                  ? data[
                      'top_contributing_features'
                    ]
                  : [];

          // ----------------------------------------------------
          // DISPLAY
          // ----------------------------------------------------

          return SingleChildScrollView(
            padding: const EdgeInsets.all(20),

            child: Column(
              crossAxisAlignment:
                  CrossAxisAlignment.stretch,

              children: [

                const Text(
                  'AI Stress Prediction',
                  textAlign: TextAlign.center,

                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 25,
                    fontWeight: FontWeight.bold,
                  ),
                ),

                const SizedBox(height: 25),

                // ------------------------------------------------
                // STRESS SCORE
                // ------------------------------------------------

                Card(
                  color: const Color(0xFF1E293B),

                  shape: RoundedRectangleBorder(
                    borderRadius:
                        BorderRadius.circular(20),
                  ),

                  child: Padding(
                    padding:
                        const EdgeInsets.all(25),

                    child: Column(
                      children: [

                        const Text(
                          'Predicted Stress Score',
                          style: TextStyle(
                            color: Colors.white70,
                            fontSize: 18,
                          ),
                        ),

                        const SizedBox(height: 15),

                        Text(
                          stress.toStringAsFixed(2),

                          style: const TextStyle(
                            color: Colors.cyanAccent,
                            fontSize: 48,
                            fontWeight: FontWeight.bold,
                          ),
                        ),

                        const SizedBox(height: 10),

                        Text(
                          level.toUpperCase(),

                          style: TextStyle(
                            color: level
                                        .toLowerCase() ==
                                    'high'
                                ? Colors.redAccent
                                : Colors.orangeAccent,

                            fontSize: 22,

                            fontWeight:
                                FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),

                const SizedBox(height: 25),

                const Text(
                  'Live Health Measurements',

                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                  ),
                ),

                const SizedBox(height: 10),

                _healthCard(
                  'Heart Rate',
                  '${heartRate.toStringAsFixed(0)} BPM',
                ),

                _healthCard(
                  'Systolic BP',
                  '${systolicBP.toStringAsFixed(0)} mmHg',
                ),

                _healthCard(
                  'Diastolic BP',
                  '${diastolicBP.toStringAsFixed(0)} mmHg',
                ),

                _healthCard(
                  'Activity',
                  '${activity.toStringAsFixed(0)} steps',
                ),

                _healthCard(
                  'Calories',
                  '${calories.toStringAsFixed(0)} kcal',
                ),

                const SizedBox(height: 25),

                const Text(
                  'Top AI Contributing Features',

                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                  ),
                ),

                const SizedBox(height: 10),

                if (topFeatures.isEmpty)

                  const Text(
                    'No SHAP explanation available.',

                    style: TextStyle(
                      color: Colors.white70,
                    ),
                  )

                else

                  ...topFeatures.map(
                    (item) {

                      final String feature =
                          item['feature']
                                  ?.toString() ??
                              'Unknown';

                      final String direction =
                          item['direction']
                                  ?.toString() ??
                              '';

                      final double shapValue =
                          (item['shap_value']
                                      as num?)
                                  ?.toDouble() ??
                              0.0;

                      return Card(
                        color:
                            const Color(0xFF1E293B),

                        child: ListTile(

                          title: Text(
                            feature,
                            style:
                                const TextStyle(
                              color: Colors.white,
                              fontWeight:
                                  FontWeight.bold,
                            ),
                          ),

                          subtitle: Text(
                            '$direction stress',

                            style:
                                const TextStyle(
                              color: Colors.white70,
                            ),
                          ),

                          trailing: Text(
                            shapValue
                                .toStringAsFixed(4),

                            style:
                                const TextStyle(
                              color:
                                  Colors.cyanAccent,
                              fontWeight:
                                  FontWeight.bold,
                            ),
                          ),
                        ),
                      );
                    },
                  ),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _healthCard(
    String title,
    String value,
  ) {
    return Card(
      color: const Color(0xFF1E293B),

      child: ListTile(
        title: Text(
          title,
          style: const TextStyle(
            color: Colors.white70,
          ),
        ),

        trailing: Text(
          value,
          style: const TextStyle(
            color: Colors.white,
            fontWeight: FontWeight.bold,
          ),
        ),
      ),
    );
  }
}